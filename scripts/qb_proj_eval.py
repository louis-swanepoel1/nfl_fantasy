"""Offline evaluation of our own component QB projection (numpy; not a runtime module).

    python scripts/qb_proj_eval.py        # writes reports/qb_proj.json, prints a summary

1. Tune the few settings of qb_proj (shrink strength, opponent weight, implied-points
   weight on TDs, games looked back on) on 2025 only: MAE of the raw projection.
2. With those settings fixed, score 2025 (selection) and 2026 Weeks 2-10 (untouched),
   walk-forward, on every QB row of the decision matrix (played, projection >= 3):
     raw qb_own                    our projection as is
     qb_own recalibrated           a + b * qb_own, fitted on earlier weeks (season-weighted)
     own design                    matrix design "own" (factors, no Sleeper), as now
     own design + qb_own           the same with qb_own as one more factor
     sleeper + qb_own              ridge on Sleeper and qb_own: information Sleeper lacks?
     helped + qb_own               the chosen QB factors (helped) plus qb_own
   each against raw Sleeper (the chosen QB design) with stats.paired_diff (team-game
   clusters). Bar: more than 2 SE and at least 0.5% of error.
"""
from __future__ import annotations

import itertools
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import qb_context_eval as QE  # noqa: E402
import qb_proj as QP  # noqa: E402
from sources import FIRST_SEASON, ROOT  # noqa: E402

CURRENT = 2026
OUT = ROOT / "reports" / "qb_proj.json"
GRID = {"K_ATT": (150, 300, 600), "DEF_EXP": (0.0, 0.5, 1.0), "TD_IMPLIED_EXP": (0.0, 0.5, 1.0),
        "QB_GAMES": (8, 16)}


def build(f, league):
    ctx = QE.build_context(f, league)
    raw = {s: f.player_weeks(s, CURRENT) for s in range(FIRST_SEASON, CURRENT + 1)}
    pbp = {s: QP.pbp_games(f, s, CURRENT) for s in range(FIRST_SEASON, CURRENT + 1)}
    pj = QP.QBProjector(pbp, raw, f.schedule_all(), league["scoring_settings"],
                        starter=lambda t, s, w: ctx.expected_starter(t, s, w)[0], names=dict(ctx.names),
                        status=lambda q, s, w: ctx.status.get((s, w, q)))
    return ctx, pj


def qb_rows(season, weeks):
    rows = [r for r in QE.load_rows(season, weeks) if r["pos"] == "QB" and r.get("gsis")]
    for r in rows:
        r["_cl"] = QE.cluster(r)
    return rows


def graded(rows):
    return [r for r in rows if r.get("played") and r.get("actual") is not None
            and max(r.get("sleeper") or 0, r.get("recent") or 0) >= 3]


def attach(pj, ctx, rows):
    n = starters = 0
    for r in rows:
        p = pj.project(r["gsis"], r["team"], r["season"], r["week"])
        r["qb_own"] = p["pts"] if p else r.get("recent")
        r["_parts"] = p["parts"] if p else None
        st = ctx.expected_starter(r["team"], r["season"], r["week"])[0]
        r["_starter"] = st == r["gsis"]
        r["qb_start"] = 1.0 if r["_starter"] else 0.0   # the expected starter (qb_context), as a factor
        n += 1; starters += r["_starter"]
    return starters / max(n, 1)


def mae(rows, key):
    return float(np.mean([abs(r[key] - r["actual"]) for r in rows]))


def tune(pj, ctx, rows):
    """Grid on 2025 only (selection season): raw-projection MAE."""
    res = []
    for combo in itertools.product(*GRID.values()):
        for k, v in zip(GRID, combo):
            setattr(QP, k, v)
        pj._cal.clear()   # the calibration depends on the settings
        attach(pj, ctx, rows)
        res.append((round(mae(rows, "qb_own"), 4), dict(zip(GRID, combo))))
    res.sort(key=lambda x: x[0])
    for k, v in res[0][1].items():
        setattr(QP, k, v)
    pj._cal.clear()
    return res


def lin_fit(train, current, key):
    """actual = a + b * key, season-weighted as the matrix."""
    from model import season_share
    cnt = defaultdict(int)
    for r in train:
        cnt[r["season"]] += 1
    w = np.array([season_share(r["season"], current) / cnt[r["season"]] for r in train])
    X = np.column_stack([np.ones(len(train)), [r[key] for r in train]])
    y = np.array([r["actual"] for r in train])
    return np.linalg.solve(X.T @ (w[:, None] * X), X.T @ (w * y))


def walk_forward(rows_by_season, season, weeks):
    import matrix as M
    choice, helped = M.load_selection()
    own_names = M.spec("own", "QB", helped)[2]
    helped_names = M.spec("helped", "QB", helped)[2]
    variants = {
        "raw qb_own": None,
        "qb_own recalibrated": "lin",
        "own design (now)": list(own_names),
        "own design + qb_own": list(own_names) + ["qb_own"],
        "sleeper + qb_own": ["sleeper", "qb_own"],
        "helped + qb_own": list(helped_names) + ["qb_own"],
        "helped (for reference)": list(helped_names),
        "own design + qb_start": list(own_names) + ["qb_start"],
        "own design + qb_own + qb_start": list(own_names) + ["qb_own", "qb_start"],
        "helped + qb_start": list(helped_names) + ["qb_start"],
    }
    past = [r for s in range(FIRST_SEASON + 2, season) for r in graded(rows_by_season[s])]
    errs = defaultdict(list)
    kept = []
    for w in weeks:
        train = past + [r for r in graded(rows_by_season[season]) if r["week"] < w]
        test = [r for r in graded(rows_by_season[season]) if r["week"] == w]
        fits = {}
        for lab, v in variants.items():
            if v == "lin":
                fits[lab] = lin_fit(train, season, "qb_own")
            elif v is not None:
                fits[lab] = QE.np_fit(train, ("QB",), season, v)
        for r in test:
            sl = r["sleeper"] if r.get("sleeper") is not None else (r.get("recent") or 0.0)
            errs["raw sleeper (chosen)"].append(sl - r["actual"])
            for lab, v in variants.items():
                if v is None:
                    pred = r["qb_own"]
                elif v == "lin":
                    a, b = fits[lab]
                    pred = max(a + b * r["qb_own"], 0.0)
                else:
                    pred = QE.np_predict(fits[lab], r)
                errs[lab].append(pred - r["actual"])
            kept.append(r)
    cl = [r["_cl"] for r in kept]
    ref = errs["raw sleeper (chosen)"]
    out = {"n": len(ref), "sleeper_mae": round(float(np.mean(np.abs(ref))), 4), "variants": {}}
    own = errs["own design (now)"]
    for lab in variants:
        g = QE.gain(ref, errs[lab], cl)
        g["mae"] = round(float(np.mean(np.abs(errs[lab]))), 4)
        g["vs_own_now"] = QE.gain(own, errs[lab], cl) if lab != "own design (now)" else None
        # starters only (the board projects expected starters)
        ii = [i for i, r in enumerate(kept) if r["_starter"]]
        gs = QE.gain([ref[i] for i in ii], [errs[lab][i] for i in ii], [cl[i] for i in ii])
        g["starters_only"] = {k: gs[k] for k in ("n", "gain", "se", "z", "pct")}
        if lab != "own design (now)":
            go = QE.gain([own[i] for i in ii], [errs[lab][i] for i in ii], [cl[i] for i in ii])
            g["starters_vs_own_now"] = {k: go[k] for k in ("n", "gain", "se", "z", "pct")}
        out["variants"][lab] = g
    return out


def component_check(rows):
    """Projected vs actual stat lines need Sleeper stats; here: mean projected part points
    by component on 2026, and their total vs the actual average (a bias check)."""
    parts = defaultdict(float)
    n = 0
    for r in rows:
        if r.get("_parts"):
            for k, v in r["_parts"].items():
                parts[k] += v
            n += 1
    return {"rows": n, "mean_parts": {k: round(v / max(n, 1), 3) for k, v in sorted(parts.items(), key=lambda x: -abs(x[1]))},
            "mean_projection": round(sum(r["qb_own"] for r in rows) / max(len(rows), 1), 3),
            "mean_actual": round(sum(r["actual"] for r in rows) / max(len(rows), 1), 3)}


def main():
    f = QE.readonly_fetcher()
    cfg = json.loads((ROOT / "config.json").read_text())
    league = f.sleeper(f"/league/{cfg['league_id']}")
    ctx, pj = build(f, league)
    rows = {s: qb_rows(s, range(2, 19)) for s in range(FIRST_SEASON + 2, CURRENT)}
    rows[CURRENT] = qb_rows(CURRENT, range(2, 11))
    sel = graded(rows[CURRENT - 1])
    grid = tune(pj, ctx, sel)
    chosen = grid[0][1]
    print("tuned on 2025:", grid[0], "worst", grid[-1], flush=True)
    cover = {s: round(attach(pj, ctx, rs), 3) for s, rs in rows.items()}
    report = {"bar": {"z": QE.BAR_Z, "pct": QE.BAR_PCT}, "settings": chosen,
              "grid_2025": [{"mae": m, **c} for m, c in grid], "starter_share_of_rows": cover,
              "selection_2025": walk_forward(rows, CURRENT - 1, range(2, 19)),
              "confirm_2026": walk_forward(rows, CURRENT, range(2, 11)),
              "components_2026": component_check(graded(rows[CURRENT]))}
    report["week12"] = week12(pj, league)
    OUT.write_text(json.dumps(report, indent=1))
    for k in ("selection_2025", "confirm_2026"):
        v = report[k]
        print(f"\n== {k}: n {v['n']}, raw Sleeper MAE {v['sleeper_mae']}")
        for lab, x in v["variants"].items():
            o = x["vs_own_now"]
            print(f"  {lab:24s} mae {x['mae']:.3f}  vs Sleeper {x['gain']:+.3f}±{x['se']:.3f} ({x['pct']:+.2f}%)"
                  f"{' PASS' if x['passes'] else ''}"
                  + (f" | vs own-now {o['gain']:+.3f}±{o['se']:.3f} ({o['pct']:+.2f}%){' PASS' if o['passes'] else ''}" if o else "")
                  + f" | starters vs Sleeper {x['starters_only']['gain']:+.3f}±{x['starters_only']['se']:.3f}"
                  f" ({x['starters_only']['pct']:+.2f}%)"
                  + (f" vs own {x['starters_vs_own_now']['gain']:+.3f}±{x['starters_vs_own_now']['se']:.3f}"
                     f" ({x['starters_vs_own_now']['pct']:+.2f}%)" if "starters_vs_own_now" in x else ""))
    print("\ncomponents", report["components_2026"])
    print("week 12", json.dumps(report["week12"], indent=1))


def week12(pj, league):
    from actuals import score, week_projections
    proj = week_projections(QE.readonly_fetcher(), CURRENT, 12)
    idm = QE.readonly_fetcher().id_map()
    out = {}
    week = pj.week(CURRENT, 12)
    for q, p in week.items():
        if p["name"] in ("Caleb Williams", "Jayden Daniels"):
            sp = proj.get(next((s for s, g in idm.items() if g == q), None))
            out[p["name"]] = {**p, "sleeper": score(sp, league["scoring_settings"]) if sp else None}
    return out


if __name__ == "__main__":
    main()
