"""Fit and test the game-script layer (scripts/script_adj.py). Offline, numpy OK.

    python scripts/fit_script_adj.py [--cache DIR] [--show-week 12]

1. Bases, walk-forward: for every player-week 2020-2026 (2026 weeks 2..CONFIRM_LAST),
   the CHOSEN design's projection (reports/design_selection.json) and our own
   ("own": every factor but Sleeper's), each fitted only on earlier weeks.
2. Holdout, season by season: for Y = 2021..2025, elasticities fitted on the
   seasons before Y (data-policy weights, Y counted as "current") are applied to
   Y. Pooled holdout rows give the gain, paired and clustered by team-game
   (stats.paired_diff). A position's layer is applied only if it is better by
   more than 2 SE and by 0.5%+; among specs that pass, the highest z wins.
3. Confirmation, untouched: elasticities fitted on 2020-2025, applied to 2026
   weeks 2..CONFIRM_LAST.
4. Production elasticities (fitted on everything up to the last finished week)
   go to data/script_adj.json; the write-up to reports/script_adj.md.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import matrix as M  # noqa: E402
import model  # noqa: E402
import script_adj as SA  # noqa: E402
import stats as ST  # noqa: E402
from model import season_share  # noqa: E402
from sources import ROOT, Fetcher  # noqa: E402

POSITIONS = ("QB", "RB", "WR", "TE", "K", "DEF")
FIRST, CURRENT, CONFIRM_LAST = 2020, 2026, 10
HOLDOUT = range(2021, 2026)
RIDGE = 0.01      # x total weight, on standardised factors (intercept unpenalised)
MIN_BASE = 3.0    # ratios on tiny projections are noise: fit and grade players projected 3+
SE_GATE, MIN_GAIN_PCT = 2.0, 0.5


def _np_wls(rows, ys, ws):
    """Same normal equations as model.wls, solved with numpy (the backtest fits
    hundreds of models; the pure-Python solver would take hours)."""
    if not rows:
        return None
    X, y, w = np.asarray(rows, float), np.asarray(ys, float), np.asarray(ws, float)
    A = (X * w[:, None]).T @ X
    b = (X * w[:, None]).T @ y
    try:
        return list(np.linalg.solve(A, b))
    except np.linalg.LinAlgError:
        return None


# ---------------------------------------------------------------------------
# 1. Walk-forward bases
# ---------------------------------------------------------------------------
def load_rows(U) -> dict:
    """(season, week) -> rows, 2020..2026 (2026 up to the last finished week cached)."""
    import gzip
    out = defaultdict(list)
    for y in range(FIRST, CURRENT):
        packed = M.PACKED / f"rows_{y}.json.gz"
        rows = json.loads(gzip.decompress(packed.read_bytes())) if packed.exists() else \
            [r for w in range(2, 19) for r in M.cached_rows(U, y, w)]
        for r in rows:
            out[(r["season"], r["week"])].append(r)
    for w in range(2, 19):
        p = U.f.cache_dir / f"matrix_rows_{CURRENT}_{w:02d}.json"
        if not p.exists():
            break
        rows = M.cached_rows(U, CURRENT, w)
        if not any(r.get("actual") is not None for r in rows):
            break
        out[(CURRENT, w)] = rows
    return out


def bases(U, choice: dict, helped: dict, cache: Path) -> list[dict]:
    if cache.exists():
        return json.loads(cache.read_text())
    model.wls = _np_wls
    by_week = load_rows(U)
    keys = sorted(by_week)
    games = {s: game_keys(U.schedule, s) for s in range(FIRST, CURRENT + 1)}
    train, out = [], []
    for i, (s, w) in enumerate(keys):
        t = time.time()
        models = M.Models(train, s, helped)
        for r in by_week[(s, w)]:
            if r.get("played") and r.get("actual") is not None:  # graded rows only
                chosen = models.predict(r, choice.get(r["pos"], "all"))[0]
                own = models.predict(r, "own")[0]
                out.append({"season": s, "week": w, "pos": r["pos"], "name": r.get("name"), "team": r.get("team"),
                            "actual": r["actual"], "sleeper": r.get("sleeper"), "chosen": chosen, "own": own,
                            "li": r.get("li"), "spread": r.get("spread"), "total": r.get("total"),
                            "opp_allowed": r.get("opp_allowed"),
                            "cluster": games[s].get((w, r.get("team"))) or ST.game_cluster(s, w, r.get("team"))})
        train.extend(by_week[(s, w)])
        print(f"bases {s} W{w}: {len(by_week[(s, w)])} rows ({time.time() - t:.1f}s)", flush=True)
    cache.write_text(json.dumps(out))
    return out


def game_keys(schedule, season):
    out = {}
    for g in schedule:
        if str(g.get("season")) == str(season) and g.get("game_type", "REG") == "REG":
            key = ST.game_cluster(season, int(g["week"]), g["home_team"], g["away_team"])
            out[(int(g["week"]), g["home_team"])] = out[(int(g["week"]), g["away_team"])] = key
    return out


# ---------------------------------------------------------------------------
# 2-3. Fitting and testing the layer
# ---------------------------------------------------------------------------
def usable(rows, pos, design):
    return [r for r in rows if r["pos"] == pos and r[design] is not None and r[design] >= MIN_BASE]


def fit_layer(rows: list[dict], design: str, names: list[str], current: int) -> dict:
    """Weighted ridge of (actual / base - 1) on the factors, rows weighted by
    base (so it minimises squared error / base) and by the data policy's season
    shares. The intercept absorbs any overall calibration and isn't applied."""
    if len(rows) < 50:
        return {}
    X = np.array([[SA.features(r["li"], r["spread"], r["total"], r["opp_allowed"])[n] for n in names] for r in rows])
    base = np.array([r[design] for r in rows])
    y = np.array([r["actual"] for r in rows]) / base - 1.0
    count = defaultdict(int)
    for r in rows:
        count[r["season"]] += 1
    w = base * np.array([season_share(r["season"], current) / count[r["season"]] for r in rows])
    w = w / w.sum()
    mu = (w[:, None] * X).sum(0)
    sd = np.sqrt((w[:, None] * (X - mu) ** 2).sum(0))
    sd[sd == 0] = 1.0
    Z = np.hstack([np.ones((len(rows), 1)), (X - mu) / sd])
    A = (Z * w[:, None]).T @ Z + np.diag([0.0] + [RIDGE] * len(names))
    beta = np.linalg.solve(A, (Z * w[:, None]).T @ y)
    coef = {n: float(beta[i + 1] / sd[i]) for i, n in enumerate(names)}
    return {"coef": coef, "intercept": float(beta[0] - sum(coef[n] * mu[i] for i, n in enumerate(names))),
            "n": len(rows)}


def score(rows, design, coef_by_row) -> dict:
    a, b, cl = [], [], []
    for r, coef in zip(rows, coef_by_row):
        m, _ = SA.multiplier(coef, SA.features(r["li"], r["spread"], r["total"], r["opp_allowed"]))
        a.append(r[design] - r["actual"])
        b.append(r[design] * m - r["actual"])
        cl.append(r["cluster"])
    d = ST.paired_diff(a, b, cl)
    bias_a = ST.cluster_mean([-x for x in a], cl)
    bias_b = ST.cluster_mean([-x for x in b], cl)
    pct = lambda v: round(100 * v / d["loss_a"], 2) if (v is not None and d["loss_a"]) else None  # noqa: E731
    return {"n": d["n"], "n_clusters": d["n_clusters"], "mae_base": round(d["loss_a"], 3), "mae_layer": round(d["loss_b"], 3),
            "gain_pct": pct(d["mean"]), "se_pct": pct(d["se"]), "z": None if d["z"] is None else round(d["z"], 2),
            "bias_base": [round(bias_a["mean"], 2), round(bias_a["se"] or 0, 2)],
            "bias_layer": [round(bias_b["mean"], 2), round(bias_b["se"] or 0, 2)]}


def holdout(rows, pos, design, names):
    test, coefs, by_season = [], [], {}
    for y in HOLDOUT:
        fitted = fit_layer([r for r in usable(rows, pos, design) if r["season"] < y], design, names, y)
        if not fitted:
            continue
        ys = [r for r in usable(rows, pos, design) if r["season"] == y]
        test += ys
        coefs += [fitted["coef"]] * len(ys)
        by_season[y] = {k: round(v, 3) for k, v in fitted["coef"].items()}
    return score(test, design, coefs), by_season


def confirm(rows, pos, design, names):
    fitted = fit_layer([r for r in usable(rows, pos, design) if r["season"] < CURRENT], design, names, CURRENT)
    test = [r for r in usable(rows, pos, design) if r["season"] == CURRENT and r["week"] <= CONFIRM_LAST]
    return score(test, design, [fitted["coef"]] * len(test)), fitted


def passes(s):
    return s["z"] is not None and s["z"] > SE_GATE and (s["gain_pct"] or 0) >= MIN_GAIN_PCT


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default=None, help="data cache directory (default .cache)")
    ap.add_argument("--show-week", type=int, default=None)
    args = ap.parse_args()
    f = Fetcher(Path(args.cache)) if args.cache else Fetcher()
    cfg = json.loads((ROOT / "config.json").read_text())
    league = f.sleeper(f"/league/{cfg['league_id']}")
    U = M.Universe(f, int(league["season"]), league)
    choice, helped = M.load_selection()
    rows = bases(U, choice, helped, f.cache_dir / "stats_script_bases.json")
    results, table = {}, {"positions": {}, "bounds": [SA.LOW, SA.HIGH], "choice": choice,
                          "rule": "applied only if the season-by-season holdout (2021-2025) cut error by >2 SE "
                                  f"(clustered by team-game) and 0.5%+; confirmed untouched on 2026 weeks 2-{CONFIRM_LAST}"}
    for pos in POSITIONS:
        for design in ("chosen", "own"):
            res = {}
            for spec, names in SA.SPECS.items():
                h, per_season = holdout(rows, pos, design, names)
                c, fitted = confirm(rows, pos, design, names)
                res[spec] = {"holdout": h, "confirm": c, "coef_by_season": per_season,
                             "coef_2020_2025": {k: round(v, 4) for k, v in fitted.get("coef", {}).items()}}
                print(f"{pos:<3} {design:<6} {spec:<8} holdout {h['gain_pct']:+.2f}% ± {h['se_pct']} z {h['z']} "
                      f"| 2026 {c['gain_pct']:+.2f}% ± {c['se_pct']} z {c['z']} | coef {res[spec]['coef_2020_2025']}", flush=True)
            ok = [s for s in res if passes(res[s]["holdout"])]
            pick = max(ok, key=lambda s: res[s]["holdout"]["z"]) if ok else max(res, key=lambda s: res[s]["holdout"]["z"] or -99)
            prod = fit_layer(usable(rows, pos, design), design, SA.SPECS[pick], CURRENT)
            results.setdefault(pos, {})[design] = {"pick": pick, "selected": bool(ok), "specs": res}
            table["positions"].setdefault(pos, {})[design] = {
                "spec": pick, "apply": bool(ok) and passes(res[pick]["confirm"]) and design == "chosen",
                "holdout_pass": bool(ok), "confirm_pass": passes(res[pick]["confirm"]),
                "coef": {k: round(v, 4) for k, v in prod.get("coef", {}).items()},
                "holdout": res[pick]["holdout"], "confirm": res[pick]["confirm"]}
    (ROOT / "data" / "script_adj.json").write_text(json.dumps(table, indent=1))
    import assets
    assets.note_written(ROOT / "data" / "script_adj.json")
    (ROOT / "reports" / "script_adj_results.json").write_text(json.dumps(results, indent=1))
    if args.show_week:
        show(U, table, args.show_week, choice, helped)


def show(U, table, week, choice, helped):
    """What the layer says for a coming week (forced on, whether applied or not)."""
    model.wls = _np_wls
    rows = M.cached_rows(U, CURRENT, week)
    models = M.Models(M.training_rows(U, CURRENT, week), CURRENT, helped)
    out = []
    for r in rows:
        if r["pos"] not in ("QB", "WR", "TE", "RB"):
            continue
        base = models.predict(r, choice.get(r["pos"], "all"))[0]
        if base is None:
            continue
        m, parts = SA.adjust(r["pos"], base, r.get("li"), r.get("spread"), r.get("total"), r.get("opp_allowed"),
                             table=table, force=True)
        out.append({"name": r["name"], "pos": r["pos"], "team": r["team"], "implied": r.get("implied"),
                    "spread": r.get("spread"), "total": (r.get("total") or 0) + 44, "li": r.get("li"),
                    "sleeper": r.get("sleeper"), "base": round(base, 2), "multiplier": round(m, 3),
                    "adjusted": round(base * m, 2), "parts_pct": parts})
    (U.f.cache_dir / f"stats_script_week{week}.json").write_text(json.dumps(out, indent=1))
    for o in out:
        if o["name"] in ("Caleb Williams", "Jayden Daniels", "Rome Odunze"):
            print(json.dumps(o))


if __name__ == "__main__":
    main()
