"""A Base share in later weeks at RB/WR/TE (reports/later_weeks_base_avg.md; offline research, numpy).

The lead: on the Blend frame, averaging in own_model's (the Base's) number for the later week's own game scored
+0.36% of weekly MAE (reports/later_weeks_blend_recheck.md, diagnostic `tri_direct`). Found after the scores, so it
is tested here as its own registered idea, with controls that separate "averaging two models helps" from "the later
week's game helps".

    python scripts/dev/tridirect/base_avg.py register     # before any score
    python scripts/dev/tridirect/base_avg.py frame        # .cache/tridirect/frame from the v19 own_model rows + Blend numbers
    python scripts/dev/tridirect/base_avg.py run          # reports/later_weeks_base_avg.json, registry results

Inputs (this worktree's .cache only):
  .cache/research_later_weeks_rows.json.gz   research_later_weeks.build on this tree (own_model v19): L, N, neutral,
                                             direct (own_model on week w's game as of the origin) per graded week
  .cache/blend_recheck/vals_*.json           the Blend's point-in-time level / next week / neutral per origin
                                             (scripts/dev/blendrecheck/frame.py on the v19 tree)
  .cache/tridirect/r1/r1_<POS>.npz           this week's served number as vectors (scripts/dev/redo_r1/frame.py)
"""
from __future__ import annotations

import gzip
import json
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_k, "1")
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parents[1]
ROOT = SCRIPTS.parent
sys.path[:0] = [str(SCRIPTS), str(SCRIPTS / "dev" / "nextw"), str(SCRIPTS / "dev" / "blendrecheck")]
import protocol as P  # noqa: E402
import stats as ST  # noqa: E402

REG = P.REGISTRY_DIR / "later_weeks_base_avg.jsonl"
CACHE = ROOT / ".cache"
WORK = CACHE / "tridirect"
FRAME_DIR = WORK / "frame"
ROWS = "research_later_weeks_rows.json.gz"
OUT = ROOT / "reports" / "later_weeks_base_avg.json"
POS = ("RB", "WR", "TE")
SEASONS = list(P.ADOPT_SEASONS)
GRID = np.round(np.arange(0.0, 1.0001, 0.05), 2)       # the Base share b; 0 = today's value (the control)
MIN_CELL = 300
IDEA = "later_base_share"
SOUND = ("own_model run on the later week's own game (its estimated line, opponent and volume as of the origin) is a "
         "real, point-in-time number the later-week value does not read today; how much of it carries is measurable")

FRAME = (
    "Frame: the Blend re-check frame rebuilt on this tree (own_model FIELDS_VERSION 19): research_later_weeks.build "
    "rows (origins 2021-26 weeks 2..15, RB/WR/TE, graded weeks w0+2..w0+5 he played for the same team) with the "
    "Blend's point-in-time next week N and neutral game (scripts/dev/blendrecheck/frame.py: export refitted as of "
    "each origin, scored through blend_live.healthy, recipe 'later'; origin week 2 has no export and is dropped). "
    "CONTROL = today's served later week, C = 0.5 N + 0.5 neutral on the Blend's median (both later-weeks switches "
    "are off). D = own_model's number for week w's own game as of the origin (research_later_weeks 'direct': the "
    "origin's fit on his origin row with the game inputs swapped for week w's, lines estimated where none are "
    "posted, as model.Data.lines does live). Candidate value = (1 - b) x C + b x D, b on 0..1 step 0.05; b = 0 "
    "scores exactly 0. The player-weeks are the ones the lead was found on (tri_direct, a diagnostic of the "
    "re-check): not a fresh sample; what is new is the registered rule, the walk-forward choice of b and the "
    "controls. ")
RULE = (
    "Selection: plateau centre = the median of the grid values whose weekly MAE is within 1 SE (paired against the "
    "best, clustered by target team-game) of the best. Nested walk-forward: a season's rows take the plateau centre "
    "of the seasons before it (2021 at b = 0, the control); a cell under 300 earlier rows takes the pooled centre. ")
SPECS = [
    (IDEA, "b_by_position_nested", True,
     FRAME + RULE + "PRIMARY: one b per position (RB, WR, TE), each from its own rows. Objective 1 (deciding): weekly "
     "MAE of weeks w0+2..w0+5, paired, clustered by target team-game, protocol.verdict with the sound path open, "
     "targeted rows = starters (top 24 RB/WR, top 12 TE by the Blend's level at the origin). Objective 2: ROS-sum "
     "MAE (one row per player-origin: the sum of his graded weeks against the sum of the values; clustered by "
     "team-season). Checks: pick-right on same-origin same-position pairs whose control values are within 10%, and "
     "the starters cell on both objectives. DECISION RULE, fixed now: PASSES when protocol.verdict adopts on "
     "objective 1 AND, on objective 2, pooled z >= -1 and starters z >= -1 AND pick-right (all pairs) z >= -1. If it "
     "passes it is wired behind a switch, OFF, with b per position = the 2021-26 plateau centre of its rows. If it "
     "fails nothing is wired. HOW IT IS READ, fixed now: 'the later game' only if `game_only_nested` gains with "
     "z >= 2 and the primary beats `base_later_nested` paired with z >= 2; otherwise 'model averaging'. "
     "'Averaging helps everywhere' if `this_week_control` gains with pooled z >= 2; that control is never adopted "
     "from here (this week's Base share is blend_model.R1_DERIVED's, with its own registered derivation)."),
    (IDEA, "one_b_nested", False, FRAME + RULE + "One b for every position."),
    (IDEA, "tri_direct_fixed", False,
     FRAME + "The lead as found: b = 1/3 everywhere, no fitting (now with own_model v19's D)."),
    (IDEA, "base_later_nested", False,
     FRAME + RULE + "AVERAGING CONTROL (later weeks): the same rule per position with D replaced by own_model's own "
     "later-week value, 0.5 x own N + 0.5 x own neutral (no later game in it). If this gains as much as the primary, "
     "the lead is two models averaging each other out, not the later week's game. Also reported: the primary "
     "against this variant, paired."),
    (IDEA, "game_only_nested", False,
     FRAME + RULE + "GAME CONTROL: value = C + g x (D - (0.5 x own N + 0.5 x own neutral)): the Blend's level kept, "
     "only own_model's view of week w's game (against its own next-week/neutral mix) added, g per position by the "
     "same rule on 0..1."),
    (IDEA, "this_week_control", False,
     "THIS-WEEK CONTROL. Frame: every graded RB/WR/TE row of 2021-26 with a walk-forward Blend number "
     "(scripts/dev/redo_r1/frame.py on the v19 matrices and walk-forward files). CONTROL = this week's number as "
     "served today: recipe + shift, the Base lean with blend_model.R1_DERIVED on (RB/WR base 0.30 + max 0.10 x the "
     "line term, the QB-change lean), triggered recency (WR qb 0.5), the high-line lift (clip 0.05). Candidate = "
     "(1 - b) x served + b x own_model's walk-forward number on the same row: the SAME averaging on top of what is "
     "served. " + RULE + "One b per position; weekly MAE, paired, clustered by team-game; starters = the frame's "
     "top 24 by the reference number. If averaging in the Base helps here as much as in later weeks, the lead is "
     "about averaging, not about later weeks. Never adopted from here."),
    (IDEA, "by_horizon_nested", False,
     FRAME + RULE + "b per horizon (w0+2, w0+3, w0+4 and 5 together), pooled over positions: does the Base share "
     "change with distance."),
    (IDEA, "in_sample", False,
     FRAME + "b per position at its 2021-26 pooled optimum; in sample, not a test: the ceiling."),
]


def register():
    r = P.Registry(REG)
    for idea, var, prim, spec in SPECS:
        if r.entry(idea, var) is None:
            r.register(idea, var, spec, primary=prim)
    print(len(SPECS), "registered ->", REG)


# ---------------------------------------------------------------------------------------------------------------------
def _gz(path):
    return json.loads(gzip.decompress(Path(path).read_bytes()))


def frame():
    """The v19 own_model rows with the Blend's level, next week and neutral (the file name derive.load reads)."""
    rs = _gz(CACHE / ROWS)
    vals = {}
    for f in sorted((CACHE / "blend_recheck").glob("vals_*.json")):
        vals.update(json.loads(f.read_text())["vals"])
    out, why, kept = [], Counter(), Counter()
    for r in rs:
        v = vals.get(f"{r['s']}|{r['w0']}|{r['key']}")
        if v is None:
            why["origin week 2 (no export)" if r["w0"] == 2 else "no Blend row"] += 1
            continue
        if not v["L"] or v["L"][0] is None or v["neu"][0] is None:
            why["no level or neutral number"] += 1
            continue
        out.append(dict(r, L=v["L"][0], neutral=v["neu"][0], N=v["N"][0] if v["N"] else None,
                        own=[r["L"], r["N"], r["neutral"]]))
        kept[r["pos"]] += r["h"] in (2, 3, 4, 5)
    FRAME_DIR.mkdir(parents=True, exist_ok=True)
    (FRAME_DIR / ROWS).write_bytes(gzip.compress(json.dumps(out).encode()))
    st = {"own_rows_v19": len(rs), "rows_kept": len(out), "dropped": dict(why), "graded_h2_5": dict(kept)}
    print(json.dumps(st))
    return st


# ---------------------------------------------------------------------------------------------------------------------
def cmean(d, cc):
    n = len(d)
    m = d.mean(axis=0)
    k = cc.max() + 1
    S = np.zeros((k,) + d.shape[1:])
    np.add.at(S, cc, d - m)
    return m, np.sqrt((S ** 2).sum(axis=0) * (k / max(k - 1, 1))) / n


def codes(a):
    return np.unique(a, return_inverse=True)[1]


def plateau(E, cc, mask):
    e = E[mask]
    mae = e.mean(axis=0)
    b = int(np.argmin(mae))
    m, se = cmean(e - e[:, [b]], codes(cc[mask]))
    inside = GRID[(m <= se) | (np.arange(len(GRID)) == b)]
    return float(np.median(inside)), float(GRID[b]), float(inside.min()), float(inside.max())


def nested(E, cc, season, cell):
    """Each row's b: the plateau centre of the seasons before it, in its cell. First season: 0 (the control)."""
    b = np.zeros(len(season))
    picks = {}
    for s in SEASONS[1:]:
        before = season < s
        if not before.any():
            continue
        pooled = plateau(E, cc, before)[0]
        for c in sorted(set(cell.tolist())):
            m = before & (cell == c)
            v = plateau(E, cc, m)[0] if m.sum() >= MIN_CELL else pooled
            b[(season == s) & (cell == c)] = v
            picks[f"{s}|{c}"] = round(v, 3)
    return b, picks


def cmp(y, a, b, cl, mask=None):
    m = np.ones(len(y), bool) if mask is None else mask
    if not m.any():
        return None
    d = ST.paired_diff((a[m] - y[m]).tolist(), (b[m] - y[m]).tolist(), cl[m].tolist())
    return {"gain": d["mean"], "se": d["se"], "z": d["z"], "n": d["n"], "mae_a": d["loss_a"], "mae_b": d["loss_b"],
            "pct": d["mean"] / d["loss_a"] if d["loss_a"] else None}


def seasons_cmp(y, a, b, cl, season, mask=None):
    out = {}
    for s in SEASONS:
        m = (season == s) if mask is None else (season == s) & mask
        c = cmp(y, a, b, cl, m)
        if c:
            out[s] = c
    return out


def short(c):
    return None if c is None else [round(100 * (c["pct"] or 0), 3), c["z"], c["n"]]


def summ(v):
    p = v["pooled"]
    return {"adopt": v["adopt"], "path": v["path"], "pct": None if p.get("pct") is None else round(100 * p["pct"], 3),
            "z": p.get("z"), "n": p.get("n"), "wins_or_ties": v["wins_or_ties"],
            "seasons": {s: [None if d["pct"] is None else round(100 * d["pct"], 2), d["z"]] for s, d in v["seasons"].items()},
            "starters": short(v["subset"]) if v["subset"] else None,
            "expected_realised_pct": None if v["expected_realised"] is None else round(100 * v["expected_realised"], 4),
            "reasons": v["reasons"], "registry": v["registry"], "watch": v["watch"]}


def curve(E, cc, mask):
    e = E[mask]
    m, se = cmean(e[:, [0]] - e, codes(cc[mask]))
    mae0 = e[:, 0].mean()
    c, best, lo, hi = plateau(E, cc, mask)
    return {"n": int(mask.sum()), "mae_ctrl": round(float(mae0), 4), "best": best, "plateau": [lo, hi], "centre": round(c, 3),
            "pct": [round(100 * float(x / mae0), 3) for x in m],
            "z": [None if q == 0 else round(float(p_ / q), 2) for p_, q in zip(m, se)]}


def run():
    import derive as DV
    import recheck_run as RR
    DV.CACHE = FRAME_DIR
    F = DV.load()
    rs = [r for r in _gz(FRAME_DIR / ROWS) if r["h"] in (2, 3, 4, 5) and r["s"] in SEASONS]
    assert len(rs) == len(F["y"])
    oL = np.array([r["own"][0] for r in rs], float)
    oN = np.array([r["own"][1] if r["own"][1] is not None else r["own"][0] for r in rs], float)
    oNeu = np.array([r["own"][2] for r in rs], float)
    reg = P.Registry(REG)
    y, cl, sea, pos = F["y"], F["cl"], F["s"], F["pos"]
    C = 0.5 * F["N"] + 0.5 * F["neu"]
    D = F["direct"]
    B = 0.5 * oN + 0.5 * oNeu
    R = DV.ros_frame(F)
    k2 = len(R["y"])
    out = {"frame": {"rows": int(len(y)), "player_origins": int(k2), "by_pos": {p: int((pos == p).sum()) for p in POS},
                     "starters": int(F["start"].sum()), "mae_ctrl": round(float(np.abs(C - y).mean()), 4),
                     "mae_direct_alone": round(float(np.abs(D - y).mean()), 4),
                     "mae_base_later_alone": round(float(np.abs(B - y).mean()), 4),
                     "corr": {p: {"C_D": round(float(np.corrcoef(C[pos == p], D[pos == p])[0, 1]), 4),
                                  "C_B": round(float(np.corrcoef(C[pos == p], B[pos == p])[0, 1]), 4),
                                  "D_B": round(float(np.corrcoef(D[pos == p], B[pos == p])[0, 1]), 4),
                                  "mean_C": round(float(C[pos == p].mean()), 3), "mean_D": round(float(D[pos == p].mean()), 3),
                                  "mean_B": round(float(B[pos == p].mean()), 3), "mean_y": round(float(y[pos == p].mean()), 3)}
                              for p in POS}}}

    def mix(third, b):
        return (1 - b) * C + b * third

    def errs(fn):
        return np.abs(np.stack([fn(g) for g in GRID], axis=1) - y[:, None])
    E_D = errs(lambda g: mix(D, g))
    E_B = errs(lambda g: mix(B, g))
    E_G = errs(lambda g: C + g * (D - B))
    hc = np.where(F["h"] >= 4, 4, F["h"])
    one = np.zeros(len(y), int)

    variants, params = {}, {}
    b, params["b_by_position_nested"] = nested(E_D, cl, sea, pos)
    variants["b_by_position_nested"] = mix(D, b)
    b, params["one_b_nested"] = nested(E_D, cl, sea, one)
    variants["one_b_nested"] = mix(D, b)
    variants["tri_direct_fixed"] = mix(D, 1 / 3)
    b, params["base_later_nested"] = nested(E_B, cl, sea, pos)
    variants["base_later_nested"] = mix(B, b)
    g, params["game_only_nested"] = nested(E_G, cl, sea, pos)
    variants["game_only_nested"] = C + g * (D - B)
    b, params["by_horizon_nested"] = nested(E_D, cl, sea, hc)
    variants["by_horizon_nested"] = mix(D, b)
    best = {p: plateau(E_D, cl, pos == p)[1] for p in POS}
    params["in_sample"] = best
    variants["in_sample"] = mix(D, np.array([best[p] for p in pos]))
    derived = {p: plateau(E_D, cl, pos == p) for p in POS}
    out["derived"] = {p: {"centre": round(v[0], 3), "best": v[1], "plateau": [v[2], v[3]]} for p, v in derived.items()}
    out["derived"]["all"] = dict(zip(("centre", "best", "lo", "hi"), plateau(E_D, cl, np.ones(len(y), bool))))
    out["params"] = params

    def ros(v, ctrl=C):
        pc = np.bincount(R["g"], weights=ctrl, minlength=k2)
        pn = np.bincount(R["g"], weights=v, minlength=k2)
        per = seasons_cmp(R["y"], pc, pn, R["cl"], R["s"])
        return per, cmp(R["y"], pc, pn, R["cl"], R["start"]), pc, pn

    def evaluate(nm, v, ctrl=C, entry=True):
        per = seasons_cmp(y, ctrl, v, cl, sea)
        sub = cmp(y, ctrl, v, cl, F["start"])
        ver = P.verdict(per, sub, SOUND, registry_entry=reg.entry(IDEA, nm)) if entry else P.verdict(per, sub, SOUND)
        rper, rsub, pc, pn = ros(v, ctrl)
        rver = P.verdict(rper, rsub, SOUND)
        cells = {p: short(cmp(y, ctrl, v, cl, pos == p)) for p in POS}
        cells.update({f"starters {p}": short(cmp(y, ctrl, v, cl, F["start"] & (pos == p))) for p in POS})
        cells["rest"] = short(cmp(y, ctrl, v, cl, ~F["start"]))
        cells.update({f"h{h}": short(cmp(y, ctrl, v, cl, F["h"] == h)) for h in (2, 3, 4, 5)})
        rcells = {p: short(cmp(R["y"], pc, pn, R["cl"], R["pos"] == p)) for p in POS}
        rcells["rest"] = short(cmp(R["y"], pc, pn, R["cl"], ~R["start"]))
        pk = RR._pick(R, pn / R["n"], pc / R["n"])
        return {"weekly": summ(ver), "ros_sum": summ(rver), "cells": cells, "ros_cells": rcells, "pick_right": pk}

    res = {}
    for nm, v in variants.items():
        res[nm] = evaluate(nm, v)
    # paired: the primary against the averaging control, and against the fixed lead
    res["primary_vs_base_later"] = evaluate("x", variants["b_by_position_nested"], ctrl=variants["base_later_nested"], entry=False)
    res["primary_vs_tri_fixed"] = evaluate("x", variants["b_by_position_nested"], ctrl=variants["tri_direct_fixed"], entry=False)
    out["curves"] = {"direct": {"all": curve(E_D, cl, np.ones(len(y), bool)), **{p: curve(E_D, cl, pos == p) for p in POS},
                                "starters": curve(E_D, cl, F["start"]), "rest": curve(E_D, cl, ~F["start"]),
                                **{f"h{h}": curve(E_D, cl, hc == h) for h in (2, 3, 4)}},
                     "base_later": {"all": curve(E_B, cl, np.ones(len(y), bool)), **{p: curve(E_B, cl, pos == p) for p in POS},
                                    "starters": curve(E_B, cl, F["start"])},
                     "game_only": {"all": curve(E_G, cl, np.ones(len(y), bool)), **{p: curve(E_G, cl, pos == p) for p in POS},
                                   "starters": curve(E_G, cl, F["start"])}}

    # ---- this-week control ------------------------------------------------------------------------------------------
    tw = this_week()
    out["this_week"] = tw["out"]
    res["this_week_control"] = tw["res"]
    v_ = P.verdict(tw["per"], tw["sub"], SOUND, registry_entry=reg.entry(IDEA, "this_week_control"))
    res["this_week_control"]["weekly"] = summ(v_)

    # ---- the registered decision ------------------------------------------------------------------------------------
    pr = res["b_by_position_nested"]
    ok = {"weekly_adopt": bool(pr["weekly"]["adopt"]), "ros_pooled_z": pr["ros_sum"]["z"], "ros_starters_z": pr["ros_sum"]["starters"][1],
          "pick_right_z": pr["pick_right"]["all"]["z"]}
    ok["passes"] = bool(ok["weekly_adopt"] and ok["ros_pooled_z"] >= -1 and ok["ros_starters_z"] >= -1
                        and (ok["pick_right_z"] is None or ok["pick_right_z"] >= -1))
    gz, pz = res["game_only_nested"]["weekly"]["z"], res["primary_vs_base_later"]["weekly"]["z"]
    ok["reading"] = "the later game" if (gz is not None and gz >= 2 and pz is not None and pz >= 2) else "model averaging"
    ok["averaging_helps_this_week"] = bool((res["this_week_control"]["weekly"]["z"] or 0) >= 2)
    out["decision"] = ok

    # ---- what moves on boards (starters' later weeks at the 2021-26 centre) -----------------------------------------
    bd = np.array([derived[p][0] for p in pos])
    newv = mix(D, bd)
    mv = {}
    for p in POS:
        m = F["start"] & (pos == p)
        d = (newv - C)[m]
        mv[p] = {"b": round(derived[p][0], 3), "mean_abs": round(float(np.abs(d).mean()), 3), "mean": round(float(d.mean()), 3),
                 "p95_abs": round(float(np.quantile(np.abs(d), .95)), 3), "max_abs": round(float(np.abs(d).max()), 3)}
        pn = np.bincount(R["g"], weights=newv, minlength=k2) / R["n"]
        pc = np.bincount(R["g"], weights=C, minlength=k2) / R["n"]
        ch = tot = 0
        for w0 in sorted(set(R["w0"][(R["s"] == P.CURRENT) & (R["pos"] == p)].tolist())):
            ii = np.where((R["s"] == P.CURRENT) & (R["pos"] == p) & (R["w0"] == w0))[0]
            a_ = set(ii[np.argsort(-pc[ii], kind="stable")][:3].tolist())
            b_ = set(ii[np.argsort(-pn[ii], kind="stable")][:3].tolist())
            ch += a_ != b_
            tot += 1
        mv[p]["origins_2026_top3_changed"] = [int(ch), int(tot)]
    out["moves"] = mv
    out["variants"] = res

    for nm in variants:
        if reg.entry(IDEA, nm)["result"] is None:
            w, r, k = res[nm]["weekly"], res[nm]["ros_sum"], res[nm]["pick_right"]["all"]
            reg.record(IDEA, nm, {"summary": f"weekly {w['pct']:+.3f}% z {w['z']}, {w['wins_or_ties']} seasons, 2026 z "
                                             f"{w['seasons'][P.CURRENT][1]}, starters {w['starters'][0]:+.3f}% z {w['starters'][1]}; "
                                             f"ROS sum {r['pct']:+.3f}% z {r['z']}, starters z {r['starters'][1]}; pick-right "
                                             f"{k['gain_pts']:+.2f} pts z {k['z']}; adopt {w['adopt']} "
                                             f"({w['path'] or w['registry'] or '; '.join(w['reasons'])})"
                                             + (f"; decision {json.dumps(ok)}" if nm == "b_by_position_nested" else "")})
    if reg.entry(IDEA, "this_week_control")["result"] is None:
        w = res["this_week_control"]["weekly"]
        reg.record(IDEA, "this_week_control", {"summary": f"this week {w['pct']:+.3f}% z {w['z']}, {w['wins_or_ties']} seasons, 2026 z "
                                                          f"{w['seasons'][P.CURRENT][1]}, starters {w['starters'][0]:+.3f}% z "
                                                          f"{w['starters'][1]}; picks {json.dumps(tw['out']['picks'])}; adopt "
                                                          f"{w['adopt']} ({w['registry'] or w['path']})"})
    OUT.write_text(json.dumps(out, indent=1, default=str))
    brief = {k: {"weekly": [v["weekly"]["pct"], v["weekly"]["z"], v["weekly"]["wins_or_ties"], v["weekly"]["seasons"].get(P.CURRENT),
                            v["weekly"]["starters"], v["weekly"]["adopt"], v["weekly"]["path"]],
                 "ros": [v["ros_sum"]["pct"], v["ros_sum"]["z"], v["ros_sum"]["starters"]] if "ros_sum" in v else None,
                 "pick": v["pick_right"]["all"] if "pick_right" in v else None, "cells": v.get("cells")} for k, v in res.items()}
    print(json.dumps({"frame": out["frame"], "derived": out["derived"], "params": params, "decision": ok, "moves": mv,
                      "brief": brief, "this_week": tw["out"]}, indent=1, default=str))


def this_week():
    """(1 - b) x this week's served number + b x own_model's, on every graded row with a walk-forward Blend number."""
    sys.path.insert(0, str(SCRIPTS / "dev" / "redo_r1"))
    import core as C1
    BM = C1.BM
    Fs = C1.load(WORK / "r1")
    D1 = BM.R1_DERIVED
    ys, ss, bs, cls, sts, ps = [], [], [], [], [], []
    for p in POS:
        F = Fs[p]
        ln = D1.get("lean", {}).get(p)
        lpv = (ln["base"], ln["max"], ln["max"], BM.LEAN_CENTRE, BM.LEAN_DEAD, BM.LEAN_SPAN) if ln else C1.L_TODAY
        tw = np.full(len(F["y"]), C1.T_TODAY)
        for typ, wv in (D1.get("trigger_w", {}).get(p) or {}).items():
            tw = np.where(F[f"t_{typ}"] if typ != "qb" else C1.qbflag(F, BM.QB_LEAN_DELTA), wv, tw)
        clipv = D1.get("hi_line_clip", {}).get(p)
        ys.append(F["y"]); bs.append(F["champ"]); cls.append(F["cl"]); sts.append(F["starter"])
        ss.append(C1.served(F, lp=lpv, tw=tw, hi_kw=({"clip": clipv} if clipv is not None else None)))
        ps.append(np.full(len(F["y"]), p))
    sea = np.concatenate([Fs[p]["season"] for p in POS]).astype(int)
    y, S, B, cl, st, pos = (np.concatenate(x) for x in (ys, ss, bs, cls, sts, ps))
    cl = np.char.add(np.char.add(pos, "|"), cl)
    E = np.abs(np.stack([(1 - g) * S + g * B for g in GRID], axis=1) - y[:, None])
    b, picks = nested(E, cl, sea, pos)
    v = (1 - b) * S + b * B
    per = seasons_cmp(y, S, v, cl, sea)
    sub = cmp(y, S, v, cl, st)
    cells = {p: short(cmp(y, S, v, cl, pos == p)) for p in POS}
    cells.update({f"starters {p}": short(cmp(y, S, v, cl, st & (pos == p))) for p in POS})
    fixed = {f"b={g}": {"all": short(cmp(y, S, (1 - g) * S + g * B, cl)),
                        **{p: short(cmp(y, S, (1 - g) * S + g * B, cl, pos == p)) for p in POS},
                        "starters": short(cmp(y, S, (1 - g) * S + g * B, cl, st))} for g in (0.1, 0.2, 1 / 3, 0.5)}
    out = {"rows": int(len(y)), "by_pos": {p: int((pos == p).sum()) for p in POS}, "mae_served": round(float(np.abs(S - y).mean()), 4),
           "mae_base": round(float(np.abs(B - y).mean()), 4), "picks": picks,
           "curves": {"all": curve(E, cl, np.ones(len(y), bool)), **{p: curve(E, cl, pos == p) for p in POS}, "starters": curve(E, cl, st)},
           "fixed": fixed, "corr_served_base": {p: round(float(np.corrcoef(S[pos == p], B[pos == p])[0, 1]), 4) for p in POS}}
    return {"out": out, "res": {"cells": cells}, "per": per, "sub": sub}


if __name__ == "__main__":
    {"register": register, "frame": frame, "run": run}[sys.argv[1]]()
