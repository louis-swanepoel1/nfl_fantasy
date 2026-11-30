"""Research 30 Nov 2026, item 4: a QB's later weeks (model.qb_ros), tested rolling origin (offline; numpy).

    python scripts/research_qbros.py        # writes the "qb_ros" block of reports/research_2026_11_30.json

From each origin week w0 of 2021-26, every expected starter's weeks w0+1 .. w0+5 are predicted
with what was known before w0, and graded against the points he scored in the weeks he started:
  flat        his level at w0 (own_model's walk-forward projection for w0), held
  ratio       level x clip(component(w) / component(w0), 0.75, 1.30)   (model.qb_ros, live now)
  ratio_raw   the same unclipped
  ratio_half  level x (component(w) / component(w0)) ^ 0.5
  component   the QB component model's projection for w alone (qb_proj, as of w0)
  opp         level x exp(b (x_w - x_w0)), x = the opponent's allowed-over-projection (research item 1),
              b the walk-forward multiplicative layer's latest value before w0
The component projections for later weeks are made AS OF w0: play-by-play, stats and
team-games only from before w0; the week after w0 keeps its closing lines (books post a week
ahead), later weeks get neutral lines (spread 0, total 44), as the live board has.
Also the level gap: when own_model and the component model disagree on how much better one
starter is than another in the same week, which was right more often.
"""
from __future__ import annotations

import json
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import calibrate as C  # noqa: E402
import model as M  # noqa: E402
import own_model_eval as E  # noqa: E402
import research_matchup as RM  # noqa: E402
import stats as ST  # noqa: E402

HORIZONS = (1, 2, 3, 4, 5)
OUT = RM.OUT


def asof_view(pj, s: int, w0: int):
    """qb_proj.QBProjector.as_of: only games before (s, w0); lines for w0 and w0 + 1."""
    return pj.as_of(s, w0)


def run(ctx: RM.Ctx | None = None):
    t = time.time()
    ctx = ctx or RM.Ctx()
    D, a = ctx.D, ctx.a
    pj = RM.qb_projector()
    for s in E.TARGETS:
        pj.calibration(s)
    # starters' rows by (season, week, gsis)
    rows = {}
    for i in np.where((D.pos == "QB") & ~D.qb_backup)[0]:
        r = D.rows[i]
        g = r.get("gsis") or ctx.lab.ids.get(r.get("sleeper_id") or "")
        if g and r.get("qb_start", 1.0) == 1.0:
            rows[(r["season"], r["week"], g)] = i
    # opponent factor for the "opp" method: allowed over projection, n16 k3 (prev season at half)
    tab = ctx.team_table()
    games = defaultdict(list)
    for (gs, gw, o, p), (A, Pp, _) in tab.items():
        if p == "QB":
            games[o].append((gs, gw, A, Pp))
    for x in games.values():
        x.sort()

    def oppx(o, s, w0, n=16, k=3.0):
        xs = [g for g in games.get(o, []) if (g[0] == s and g[1] < w0) or g[0] == s - 1][::-1][:n]
        A = sum((1.0 if g[0] == s else 0.5) * g[2] for g in xs)
        Pp = sum((1.0 if g[0] == s else 0.5) * g[3] for g in xs)
        ws = sum((1.0 if g[0] == s else 0.5) for g in xs)
        if not xs or Pp <= 0:
            return 0.0
        pb = Pp / ws
        return float(np.log((A + k * pb) / (Pp + k * pb)))
    x16 = ctx.resid_cols(n=16, k=3.0, tab=tab)["om_oppx"]
    _, bs = RM.mult_layer(ctx, a, x16, ("QB",))
    opp_of = {}
    for g in pj.games:
        opp_of[g] = pj.games[g][0]
    out_rows = []
    for s in E.TARGETS:
        for w0 in C.proto_weeks(s):
            starters = [(q, i) for (ys, yw, q), i in rows.items() if ys == s and yw == w0]
            if not starters:
                continue
            v = asof_view(pj, s, w0)
            b = bs.get(("QB", s, w0), 0.0)
            for q, i0 in starters:
                r0 = D.rows[i0]
                team = r0["team"]
                lvl = a[i0]
                c0 = v.project(q, team, s, w0, as_starter=True)
                if not c0 or np.isnan(lvl):
                    continue
                o0 = opp_of.get((s, w0, team))
                x0 = oppx(o0, s, w0) if o0 else 0.0
                for h in HORIZONS:
                    w = w0 + h
                    i = rows.get((s, w, q))
                    if i is None or not ctx.scored[i] or D.rows[i]["team"] != team:
                        continue
                    c = v.project(q, team, s, w, as_starter=True)
                    if not c:
                        continue
                    o = opp_of.get((s, w, team))
                    xw = oppx(o, s, w0) if o else 0.0
                    ratio = c["pts"] / c0["pts"] if c0["pts"] > 0 else 1.0
                    out_rows.append({"s": s, "w0": w0, "w": w, "h": h, "q": q, "i": int(i), "actual": float(D.actual[i]),
                                     "flat": float(lvl),
                                     "ratio": float(lvl * min(max(ratio, M.QB_WEEK_CLIP[0]), M.QB_WEEK_CLIP[1])),
                                     "ratio_raw": float(lvl * ratio), "ratio_half": float(lvl * ratio ** 0.5),
                                     "ratio_q": float(lvl * ratio ** 0.25), "ratio_3q": float(lvl * ratio ** 0.75),
                                     "component": float(c["pts"]), "opp": float(lvl * np.exp(b * (xw - x0))),
                                     "same_week": float(a[i]), "cluster": D.cluster[i]})
        RM.log(f"season {s} done ({time.time() - t:.0f}s), {len(out_rows)} rows")
    res = score(out_rows)
    res["level_gap"] = level_gap(ctx, rows)
    ctx.results["qb_ros"] = res
    old = json.loads(OUT.read_text()) if OUT.exists() else {}
    old["qb_ros"] = E._clean(res)
    OUT.write_text(json.dumps(old, indent=1, default=str))
    RM.log(json.dumps(res, indent=1, default=str)[:6000])
    return res


METHODS = ("ratio", "ratio_raw", "ratio_3q", "ratio_half", "ratio_q", "component", "opp")


def score(rs: list[dict]) -> dict:
    """Each method against flat (+ = better), per horizon and pooled, paired, clustered by team-game;
    seasons pooled at equal weight via per-season comparisons."""
    import protocol as P
    out = {"n": len(rs), "by_h": {}, "pooled": {}, "vs_ratio": {}}
    for h in list(HORIZONS) + ["all"]:
        sub = [r for r in rs if h == "all" or r["h"] == h]
        if not sub:
            continue
        block = {"n": len(sub), "mae": {m: round(float(np.mean([abs(r[m] - r["actual"]) for r in sub])), 4)
                                         for m in ("flat",) + METHODS + ("same_week",)}}
        for m in METHODS:
            per = {}
            for s in sorted({r["s"] for r in sub}):
                ss = [r for r in sub if r["s"] == s]
                d = ST.paired_diff([r["flat"] - r["actual"] for r in ss], [r[m] - r["actual"] for r in ss],
                                   [r["cluster"] for r in ss])
                per[s] = {"gain": d["mean"], "se": d["se"], "z": d["z"], "n": d["n"], "mae_a": d["loss_a"], "mae_b": d["loss_b"],
                          "pct": d["mean"] / d["loss_a"] if d["loss_a"] else None}
            pl = P.pooled(per)
            block[m] = {"pooled_pct": pl.get("pct"), "z": pl.get("z"), "wins_or_ties": P.adopt(per)["wins_or_ties"],
                        "seasons": {s: (round(100 * d["pct"], 2) if d.get("pct") is not None else None,
                                        P._z(d)) for s, d in per.items()},
                        "verdict": P.adopt(per)["adopt"]}
        out["by_h"][h] = block
        vs = {}
        for m in ("ratio_3q", "ratio_half", "ratio_q", "component"):
            per = {}
            for s in sorted({r["s"] for r in sub}):
                ss = [r for r in sub if r["s"] == s]
                d = ST.paired_diff([r["ratio"] - r["actual"] for r in ss], [r[m] - r["actual"] for r in ss],
                                   [r["cluster"] for r in ss])
                per[s] = {"gain": d["mean"], "se": d["se"], "z": d["z"], "n": d["n"], "mae_a": d["loss_a"],
                          "mae_b": d["loss_b"]}
            pl = P.pooled(per)
            ad = P.adopt(per)
            vs[m] = {"pooled_pct": pl.get("pct"), "z": pl.get("z"), "wins_or_ties": ad["wins_or_ties"],
                     "seasons_z": {s: P._z(d) for s, d in per.items()}, "verdict": ad["adopt"], "reasons": ad["reasons"]}
        out["vs_ratio"][h] = vs
    return out


def level_gap(ctx, rows):
    """Same-week pairs of starters: own_model's ratio vs the component model's. When they disagree
    by 10%+ (log), whose ratio is closer to the actual ratio of points (sums over the pairs)?"""
    D, a = ctx.D, ctx.a
    by_w = defaultdict(list)
    comp = ctx.cols.col("qb_own")
    for (s, w, q), i in rows.items():
        if ctx.scored[i] and comp[i] > 3 and a[i] > 3:
            by_w[(s, w)].append(i)
    big, n_own, n_comp, sums = 0, 0, 0, defaultdict(float)
    for idx in by_w.values():
        for x in idx:
            for y in idx:
                if x >= y:
                    continue
                lo = np.log(a[x] / a[y])
                lc = np.log(comp[x] / comp[y])
                if abs(lo - lc) < 0.10:
                    continue
                i, j = (x, y) if lo > lc else (y, x)   # own_model rates i higher relative to j than the component
                big += 1
                act_i, act_j = D.actual[i], D.actual[j]
                sums["own_i"] += a[i]; sums["own_j"] += a[j]; sums["comp_i"] += comp[i]; sums["comp_j"] += comp[j]
                sums["act_i"] += act_i; sums["act_j"] += act_j
                # whose predicted difference is closer to the actual difference
                d_act = act_i - act_j
                d_own = a[i] - a[j]
                d_comp = (comp[i] - comp[j]) * (a[i] + a[j]) / max(comp[i] + comp[j], 1e-9)   # comp scaled to own's level
                if abs(d_own - d_act) < abs(d_comp - d_act):
                    n_own += 1
                else:
                    n_comp += 1
    r = {k: round(v / max(big, 1), 3) for k, v in sums.items()}
    return {"pairs": big, "own_closer": n_own, "comp_closer": n_comp,
            "own_closer_share": round(n_own / max(big, 1), 3),
            "mean": r, "actual_ratio": round(sums["act_i"] / max(sums["act_j"], 1e-9), 3),
            "own_ratio": round(sums["own_i"] / max(sums["own_j"], 1e-9), 3),
            "comp_ratio": round(sums["comp_i"] / max(sums["comp_j"], 1e-9), 3)}


if __name__ == "__main__":
    run()
