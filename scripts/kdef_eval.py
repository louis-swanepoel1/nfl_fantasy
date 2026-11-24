"""Offline evaluation: does opposing-QB information (and late-season elimination) improve
our defense projections? (numpy; not a runtime module)

    python scripts/kdef_eval.py [--z 2.0] [--pct 0.5]     # writes reports/kdef_qb.json

For every DEF row of the decision matrix (2020-2026), join before kickoff:
  opp_q, opp_epa    the opponent's expected starter's quality / EPA per dropback (qb_context)
  opp_new           he is new (0/1); opp_backup: he's 10%+ worse than the team's recent QB
  opp_sacks, opp_to his projected sacks and interceptions + fumbles lost (qb_proj)
  opp_qbpts         his projected fantasy points (the offence he leads)
  elim_late         the defense's own team is eliminated and it is Week 13+ (team_state)
Variant = current DefenseModel ("model") + sum c_k (z_k - mean), with c refitted each week on
every earlier row's residual (season-weighted as the matrix): walk-forward. Selection on 2025,
confirmation on 2026 Weeks 2-10. MAE gains with stats.paired_diff (team-game clusters).

Stream decisions: for every roster in the league each week, the top-projected free-agent DEF
against the roster's started DEF; stream when it projects 1.5+ more (CLAUDE.md rule 8).
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import qb_context_eval as QE  # noqa: E402
import qb_proj_eval as QPE  # noqa: E402
import stats  # noqa: E402
from sources import CACHE, FIRST_SEASON, ROOT  # noqa: E402

CURRENT = 2026
OUT = ROOT / "reports" / "kdef_qb.json"
Z = ("opp_q", "opp_epa", "opp_new", "opp_backup", "opp_sacks", "opp_to", "opp_qbpts", "elim_late")
COMBOS = [(z,) for z in Z] + [("opp_q", "opp_sacks", "opp_to"), ("opp_qbpts", "opp_sacks", "opp_to"),
                              ("opp_epa", "opp_new")]
STREAM_MARGIN = 1.5
LEAGUES = {2025: "sim_matchups_2025_{w}.json", 2026: "sleeper_league_1313900125680054272_matchups_{w}.json"}


def team_state_flag(season, week, team):
    p = CACHE / f"team_state_{season}_{week:02d}.json"
    if week < 13 or not p.exists():
        return 0.0
    st = json.loads(p.read_text()).get(team) or {}
    return 1.0 if st.get("eliminated") else 0.0


def build_rows(ctx, pj):
    rows = {}
    for s in range(FIRST_SEASON, CURRENT + 1):
        weeks = range(2, 19) if s < CURRENT else range(2, 11)
        out = []
        for r in QE.load_rows(s, weeks):
            if r["pos"] != "DEF" or r.get("model") is None:
                continue
            opp = QE.OPP.get((s, r["week"], r["team"]))
            if not opp:
                continue
            c = ctx.team_week(opp, s, r["week"])
            q = c["starter_gsis"]
            p = pj.project(q, opp, s, r["week"]) if q else None
            st = p["stats"] if p else {}
            out.append({**r, "opp": opp, "_cl": QE.cluster(r),
                        "opp_q": c["qb_quality"] - 1.0, "opp_epa": c["qb_epa"], "opp_new": float(c["new_qb"]),
                        "opp_backup": 1.0 if c["quality_delta"] < -0.1 else 0.0,
                        "opp_sacks": st.get("pass_sack", 2.3), "opp_to": st.get("pass_int", 0.7) + st.get("fum_lost", 0.2),
                        "opp_qbpts": p["pts"] if p else 15.0,
                        "elim_late": team_state_flag(s, r["week"], r["team"])})
        rows[s] = out
    return rows


def fit_c(train, current, zs):
    """Residual (actual - model) on centred z, season-weighted; returns (c, means)."""
    from model import season_share
    data = [r for r in train if r.get("played", True) and r.get("actual") is not None]
    cnt = defaultdict(int)
    for r in data:
        cnt[r["season"]] += 1
    w = np.array([season_share(r["season"], current) / cnt[r["season"]] for r in data])
    X = np.array([[r[z] for z in zs] for r in data])
    mu = (w[:, None] * X).sum(0) / w.sum()
    Xc = (X - mu) * np.sqrt(w)[:, None]
    y = np.array([r["actual"] - r["model"] for r in data]) * np.sqrt(w)
    # tiny ridge so an all-zero column (no eliminated teams yet) stays at 0
    c = np.linalg.solve(Xc.T @ Xc + 1e-6 * np.eye(len(zs)), Xc.T @ y)
    return c, mu


def walk_forward(rows, season, weeks, bar_z, bar_pct, late_only=False):
    past = [r for s in range(FIRST_SEASON, season) for r in rows[s]]
    errs = defaultdict(list)
    kept, preds = [], defaultdict(dict)
    for w in weeks:
        train = past + [r for r in rows[season] if r["week"] < w]
        test = [r for r in rows[season] if r["week"] == w and r.get("actual") is not None]
        fits = {zs: fit_c(train, season, zs) for zs in COMBOS}
        for r in test:
            errs["model"].append(r["model"] - r["actual"])
            errs["sleeper"].append((r["sleeper"] if r.get("sleeper") is not None else r["model"]) - r["actual"])
            preds["model"][(r["week"], r["sleeper_id"])] = r["model"]
            for zs, (c, mu) in fits.items():
                v = r["model"] + float(sum(ci * (r[z] - m) for ci, z, m in zip(c, zs, mu)))
                errs["+".join(zs)].append(v - r["actual"])
                preds["+".join(zs)][(r["week"], r["sleeper_id"])] = v
            kept.append(r)
    cl = [r["_cl"] for r in kept]
    out = {"n": len(kept), "model_mae": round(float(np.mean(np.abs(errs["model"]))), 3),
           "sleeper_mae": round(float(np.mean(np.abs(errs["sleeper"]))), 3),
           "model_vs_sleeper": gain(errs["sleeper"], errs["model"], cl, bar_z, bar_pct), "variants": {}}
    for zs in COMBOS:
        k = "+".join(zs)
        out["variants"][k] = gain(errs["model"], errs[k], cl, bar_z, bar_pct)
        out["variants"][k]["coef_last"] = [round(float(x), 3) for x in fit_c(past + rows[season], season, zs)[0]]
    return out, preds, kept


def gain(a, b, cl, bar_z, bar_pct):
    d = stats.paired_diff(list(map(float, a)), list(map(float, b)), cl)
    pct = 100 * d["mean"] / d["loss_a"] if d["loss_a"] else 0.0
    return {"gain": round(d["mean"], 4), "se": None if d["se"] is None else round(d["se"], 4),
            "z": None if d["z"] is None else round(d["z"], 2), "pct": round(pct, 2),
            "passes": bool(d["z"] is not None and d["z"] > bar_z and pct >= bar_pct)}


def streams(season, weeks, preds, kept):
    """Per roster-week: stream the top-projected free-agent DEF when it projects 1.5+ more
    than the roster's started DEF. Points gained = its actual minus the started DEF's actual."""
    actual = {(r["week"], r["sleeper_id"]): r["actual"] for r in kept}
    out = {}
    for name, pr in preds.items():
        gained, hits, n, cl = [], 0, 0, []
        for w in weeks:
            p = CACHE / LEAGUES[season].format(w=w)
            if not p.exists():
                continue
            m = json.loads(p.read_text())
            rostered = {x for t in m for x in (t.get("players") or [])}
            fa = [(pr[(w, d)], d) for (wk, d) in pr if wk == w and d not in rostered]
            if not fa:
                continue
            best_v, best = max(fa)
            for t in m:
                mine = next((x for x in (t.get("starters") or []) if not x.isdigit() and (w, x) in pr), None)
                if not mine:
                    continue
                if best_v >= pr[(w, mine)] + STREAM_MARGIN:
                    g = actual[(w, best)] - actual[(w, mine)]
                    gained.append(g); n += 1; hits += g > 0
                else:
                    gained.append(0.0)
                cl.append(w)
        out[name] = {"roster_weeks": len(gained), "streams": n, "stream_hit_rate": round(hits / n, 3) if n else None,
                     "points_per_roster_week": round(float(np.mean(gained)), 3) if gained else None,
                     "_g": gained, "_cl": cl}
    base = out["model"]
    for name, v in out.items():
        if name != "model" and len(v["_g"]) == len(base["_g"]):
            d = stats.cluster_mean([a - b for a, b in zip(v["_g"], base["_g"])], v["_cl"])
            v["vs_model"] = {"gain": round(d["mean"], 3), "se": None if d["se"] is None else round(d["se"], 3)}
    for v in out.values():
        v.pop("_g"); v.pop("_cl")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--z", type=float, default=2.0)
    ap.add_argument("--pct", type=float, default=0.5)
    args = ap.parse_args()
    f = QE.readonly_fetcher()
    cfg = json.loads((ROOT / "config.json").read_text())
    league = f.sleeper(f"/league/{cfg['league_id']}")
    ctx, pj = QPE.build(f, league)
    rows = build_rows(ctx, pj)
    report = {"bar": {"z": args.z, "pct": args.pct}}
    for season, weeks in ((CURRENT - 1, range(2, 19)), (CURRENT, range(2, 11))):
        res, preds, kept = walk_forward(rows, season, weeks, args.z, args.pct)
        res["streams"] = streams(season, weeks, preds, kept)
        report[str(season)] = res
        if season == CURRENT - 1:   # the late-season flag only exists from Week 13
            late, _, _ = walk_forward(rows, season, range(13, 19), args.z, args.pct)
            report["2025_weeks_13_18"] = {k: late[k] for k in ("n", "model_mae", "sleeper_mae")} | {
                "elim_late": late["variants"]["elim_late"]}
    # Pooled 2021-2024 holdout of the elimination effect (the team_state finding), for context.
    pool = {"n": 0}
    ea, eb, cls = [], [], []
    for s in range(FIRST_SEASON + 1, CURRENT - 1):
        res, preds, kept = walk_forward(rows, s, range(13, 19), args.z, args.pct)
        for r in kept:
            ea.append(r["model"] - r["actual"])
            eb.append(preds["elim_late"][(r["week"], r["sleeper_id"])] - r["actual"])
            cls.append(r["_cl"])
    report["elim_late_2021_2024_w13_18"] = gain(ea, eb, cls, args.z, args.pct) | {"n": len(ea)}
    report["applied"] = [k for k, v in report[str(CURRENT - 1)]["variants"].items()
                         if v["passes"] and report[str(CURRENT)]["variants"][k]["passes"]]
    OUT.write_text(json.dumps(report, indent=1))
    for season in (str(CURRENT - 1), str(CURRENT)):
        v = report[season]
        print(f"\n== {season}: n {v['n']} model MAE {v['model_mae']} Sleeper {v['sleeper_mae']} "
              f"model vs Sleeper {v['model_vs_sleeper']}")
        for k, x in v["variants"].items():
            print(f"  {k:28s} {x['gain']:+.4f}±{x['se']} ({x['pct']:+.2f}%){' PASS' if x['passes'] else ''} c={x['coef_last']}")
        for k, x in v["streams"].items():
            print(f"  stream {k:22s} {x}")
    print("\n2025 W13-18", report["2025_weeks_13_18"])
    print("elim 2021-24 W13-18", report["elim_late_2021_2024_w13_18"])
    print("applied (passes 2025 and 2026):", report["applied"])


if __name__ == "__main__":
    main()
