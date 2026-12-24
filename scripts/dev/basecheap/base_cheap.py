"""The cheap Base share in later weeks at RB/WR/TE (reports/later_weeks_base_cheap.md; offline research, numpy).

reports/later_weeks_base_avg.md: a share of own_model's (the Base's) number in the Blend's later weeks helps, and
the averaging control (the Base's OWN next-week/neutral mix, no pass for the later game) earned +0.27% of the
+0.30%. That control was a diagnostic, measured on the median only. Here it is its own registered idea, on both
bases the board serves: the median (the weeks a card shows) and the mean (the sums the decisions read).

    python scripts/dev/basecheap/base_cheap.py register     # before any score
    python scripts/dev/basecheap/base_cheap.py run          # reports/later_weeks_base_cheap.json, registry results

Inputs (this worktree's .cache, copied from the tridirect worktree's, read only there):
  .cache/tridirect/frame/research_later_weeks_rows.json.gz   the v19 frame: the Blend's median L / N / neutral and
                                                             own_model's median [L, N, neutral] ("own") per row
  .cache/blend_recheck/vals_*.json                           the Blend's point-in-time [median, mean] per origin
  .cache/research_ros_stack_mean.json.gz                     own_model's MEAN L / N / neutral per origin, built here
                                                             on this tree (scripts/dev/rosstack/mean_frame.py)
"""
from __future__ import annotations

import gzip
import json
import os
import sys
from pathlib import Path

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_k, "1")
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parents[1]
ROOT = SCRIPTS.parent
sys.path[:0] = [str(SCRIPTS), str(SCRIPTS / "dev" / "nextw"), str(SCRIPTS / "dev" / "blendrecheck"),
                str(SCRIPTS / "dev" / "tridirect")]
import protocol as P  # noqa: E402
import base_avg as BA  # noqa: E402  (the frame helpers of the first run: plateau, nested, cmp, curve)

REG = P.REGISTRY_DIR / "later_weeks_base_cheap.jsonl"
CACHE = ROOT / ".cache"
OUT = ROOT / "reports" / "later_weeks_base_cheap.json"
POS = BA.POS
SEASONS = BA.SEASONS
GRID = BA.GRID
IDEA = "later_base_cheap"
R1_FLAT = {"RB": 0.30, "WR": 0.30, "TE": 0.0}      # blend_model.R1_DERIVED's flat Base share (this week's row)
SOUND = ("own_model's next-week and neutral-game numbers are real, point-in-time numbers every build already holds; "
         "this week's served number carries a Base share (R1) and the later weeks carry none; how much of the Base "
         "belongs in a later week is measurable")

FRAME = (
    "Frame: the one of reports/later_weeks_base_avg.md (own_model FIELDS_VERSION 19; origins 2021-26 weeks 3..15, "
    "RB/WR/TE, graded weeks w0+2..w0+5 he played for the same team; the Blend's point-in-time next week N and "
    "neutral game, recipe 'later'). The same player-weeks the averaging control was scored on (median basis, a "
    "diagnostic there: +0.27%, z 4.5), so the median leg is a confirmation with a registered rule, not a fresh "
    "sample; the mean leg has never been scored. CONTROL = today's served later week on each basis, C = 0.5 x "
    "Blend N + 0.5 x Blend neutral (median basis: the Blend's medians; mean basis: its means; N missing on his bye "
    "-> the Blend's level). B = own_model's own later value on the same basis, 0.5 x own N + 0.5 x own neutral "
    "(median: own_model's served numbers; mean: its mean fit, scripts/dev/rosstack/mean_frame.py rebuilt on this "
    "tree; own N missing -> own level). Candidate = (1 - b) x C + b x B, b on 0..1 step 0.05; b = 0 scores exactly "
    "0. Nothing of the later week's own game is read: no extra model pass. ")
RULE = (
    "Selection: plateau centre = the median of the grid values whose loss is within 1 SE (paired against the best, "
    "clustered) of the best. Nested walk-forward: a season's rows take the plateau centre of the seasons before it "
    "(2021 at b = 0, the control); a cell under 300 earlier rows takes the pooled centre. ")
LEGS = (
    "MEDIAN LEG: loss = weekly MAE of weeks w0+2..w0+5 on the median values, clustered by target team-game; b per "
    "position from it. MEAN LEG: loss = ROS-sum MAE (one row per player-origin: the sum of his graded weeks' points "
    "against the sum of the mean-basis values; clustered by team-season); b per position from it, chosen on "
    "player-origins. ")
SPECS = [
    (IDEA, "cheap_b_by_position_nested", True,
     FRAME + RULE + LEGS + "PRIMARY: one b per position and basis. DECISION RULE, fixed now. Each leg is judged by "
     "protocol.verdict on its own loss with the sound path open, targeted rows = starters (top 24 RB/WR, top 12 TE "
     "by the Blend's level at the origin), and needs these checks: pick-right on same-origin same-position pairs "
     "whose control values are within 10% (per-graded-week averages on that leg's basis) z >= -1; the starters "
     "cell on that leg's loss z >= -1; and the leg's OTHER loss not harmed (median leg: its ROS sum pooled and "
     "starters z >= -1; mean leg: its weekly MAE pooled z >= -1). THE PRIMARY PASSES when both legs pass. A leg "
     "that passes is wired behind one switch, OFF, with b per position = the 2021-26 plateau centre of that leg's "
     "loss; a leg that fails is not wired (that basis keeps today's value); if neither passes nothing is wired. "
     "2026 is reported per leg; the sound path's bar is 2026 z >= -1."),
    (IDEA, "r1_flat_030", False,
     FRAME + "DIAGNOSTIC (the suspected cause): R1's flat Base share (blend_model.R1_DERIVED: RB 0.30, WR 0.30, TE "
     "none) applied to the Blend's 'later' recipe, i.e. to its next-week and neutral numbers alike, which is b = "
     "0.30 at RB/WR and 0 at TE on both bases; no fitting. Read: if this scores within 1 SE of the primary (paired), "
     "later weeks simply lack R1's share and the fix could live in the Blend's recipe; reported, never adopted "
     "from here."),
    (IDEA, "one_b_nested", False, FRAME + RULE + LEGS + "One b for every position, per basis."),
    (IDEA, "median_b_on_mean", False,
     FRAME + RULE + "The median leg's nested b applied to the mean-basis values: would one table serve both bases. "
     "Scored on the mean leg's loss; also the mean leg's primary against it, paired."),
    (IDEA, "vs_direct", False,
     FRAME + "The cheap primary (median leg) against the first run's primary (later_base_share / "
     "b_by_position_nested: own_model on the later week's own game, D, with its own nested b), paired, median "
     "basis: what the extra pass per later week would still buy."),
    (IDEA, "in_sample", False, FRAME + "b per position and basis at its 2021-26 pooled optimum; the ceiling, not a test."),
]


def register():
    r = P.Registry(REG)
    for idea, var, prim, spec in SPECS:
        if r.entry(idea, var) is None:
            r.register(idea, var, spec, primary=prim)
    print(len(SPECS), "registered ->", REG)


def _gz(path):
    return json.loads(gzip.decompress(Path(path).read_bytes()))


def load():
    import derive as DV
    DV.CACHE = BA.FRAME_DIR
    F = DV.load()
    rs = [r for r in _gz(BA.FRAME_DIR / BA.ROWS) if r["h"] in (2, 3, 4, 5) and r["s"] in SEASONS]
    assert len(rs) == len(F["y"])
    vals = {}
    for f in sorted((CACHE / "blend_recheck").glob("vals_*.json")):
        vals.update(json.loads(f.read_text())["vals"])
    om = _gz(CACHE / "research_ros_stack_mean.json.gz")
    n = len(rs)
    med = {"C": 0.5 * F["N"] + 0.5 * F["neu"],
           "B": 0.5 * np.array([r["own"][1] if r["own"][1] is not None else r["own"][0] for r in rs], float)
           + 0.5 * np.array([r["own"][2] for r in rs], float)}
    cN, cNeu, bN, bNeu = (np.zeros(n) for _ in range(4))
    chk = 0.0
    for i, r in enumerate(rs):
        v = vals[f"{r['s']}|{r['w0']}|{r['key']}"]
        cN[i] = v["N"][1] if v["N"] and v["N"][1] is not None else v["L"][1]
        cNeu[i] = v["neu"][1]
        o = om[str(r["i0"])]                       # [L mean, N mean or None, neutral mean, L served]
        chk = max(chk, abs(o[3] - r["own"][0]))
        bN[i] = o[1] if o[1] is not None else o[0]
        bNeu[i] = o[2]
    mean = {"C": 0.5 * cN + 0.5 * cNeu, "B": 0.5 * bN + 0.5 * bNeu}
    return F, rs, DV.ros_frame(F), med, mean, chk


def run():
    import recheck_run as RR
    F, rs, R, med, mean, chk = load()
    reg = P.Registry(REG)
    y, cl, sea, pos = F["y"], F["cl"], F["s"], F["pos"]
    k2 = len(R["y"])
    allrow, allros = np.ones(len(y), bool), np.ones(k2, bool)
    D = F["direct"]

    def rsum(v):
        return np.bincount(R["g"], weights=v, minlength=k2)

    def E_week(V):
        return np.abs(np.stack([(1 - g) * V["C"] + g * V["B"] for g in GRID], axis=1) - y[:, None])

    def E_ros(V):
        return np.abs(np.stack([rsum((1 - g) * V["C"] + g * V["B"]) for g in GRID], axis=1) - R["y"][:, None])

    Ew = {"median": E_week(med), "mean": E_week(mean)}
    Er = {"median": E_ros(med), "mean": E_ros(mean)}
    V = {"median": med, "mean": mean}
    one_w, one_r = np.zeros(len(y), int), np.zeros(k2, int)

    def mix(basis, b):
        return (1 - b) * V[basis]["C"] + b * V[basis]["B"]

    out = {"frame": {"rows": int(len(y)), "player_origins": int(k2), "by_pos": {p: int((pos == p).sum()) for p in POS},
                     "starters": int(F["start"].sum()), "own_level_check_max_diff": round(float(chk), 9),
                     "alone": {b: {"weekly_C": round(float(np.abs(V[b]["C"] - y).mean()), 4),
                                   "weekly_B": round(float(np.abs(V[b]["B"] - y).mean()), 4),
                                   "ros_C": round(float(np.abs(rsum(V[b]["C"]) - R["y"]).mean()), 3),
                                   "ros_B": round(float(np.abs(rsum(V[b]["B"]) - R["y"]).mean()), 3),
                                   "corr": {p: round(float(np.corrcoef(V[b]["C"][pos == p], V[b]["B"][pos == p])[0, 1]), 4) for p in POS},
                                   "level": {p: [round(float(V[b]["C"][pos == p].mean()), 3), round(float(V[b]["B"][pos == p].mean()), 3),
                                                 round(float(y[pos == p].mean()), 3)] for p in POS}}
                               for b in V}}}

    # ---- the nested shares -------------------------------------------------------------------------------------------
    params, bw = {}, {}
    b_med, params["median"] = BA.nested(Ew["median"], cl, sea, pos)
    b_ro, params["mean"] = BA.nested(Er["mean"], R["cl"], R["s"], R["pos"])
    b_mean = b_ro[R["g"]]
    bw["median"], bw["mean"] = b_med, b_mean
    b1_med, params["one_b median"] = BA.nested(Ew["median"], cl, sea, one_w)
    b1_ro, params["one_b mean"] = BA.nested(Er["mean"], R["cl"], R["s"], one_r)
    derived = {"median": {p: BA.plateau(Ew["median"], cl, pos == p) for p in POS},
               "mean": {p: BA.plateau(Er["mean"], R["cl"], R["pos"] == p) for p in POS}}
    derived["median"]["all"] = BA.plateau(Ew["median"], cl, allrow)
    derived["mean"]["all"] = BA.plateau(Er["mean"], R["cl"], allros)
    out["derived"] = {b: {p: {"centre": round(v[0], 3), "best": v[1], "plateau": [v[2], v[3]]} for p, v in d.items()}
                      for b, d in derived.items()}
    out["params"] = params

    def evaluate(basis, v, ctrl=None, entry=None):
        ctrl = V[basis]["C"] if ctrl is None else ctrl
        per = BA.seasons_cmp(y, ctrl, v, cl, sea)
        sub = BA.cmp(y, ctrl, v, cl, F["start"])
        pc, pn = rsum(ctrl), rsum(v)
        rper = BA.seasons_cmp(R["y"], pc, pn, R["cl"], R["s"])
        rsub = BA.cmp(R["y"], pc, pn, R["cl"], R["start"])
        kw = {"registry_entry": entry} if entry is not None else {}
        wv = P.verdict(per, sub, SOUND, **(kw if basis == "median" else {}))
        rv = P.verdict(rper, rsub, SOUND, **(kw if basis == "mean" else {}))
        cells = {p: BA.short(BA.cmp(y, ctrl, v, cl, pos == p)) for p in POS}
        cells.update({f"starters {p}": BA.short(BA.cmp(y, ctrl, v, cl, F["start"] & (pos == p))) for p in POS})
        cells["rest"] = BA.short(BA.cmp(y, ctrl, v, cl, ~F["start"]))
        cells.update({f"h{h}": BA.short(BA.cmp(y, ctrl, v, cl, F["h"] == h)) for h in (2, 3, 4, 5)})
        rcells = {p: BA.short(BA.cmp(R["y"], pc, pn, R["cl"], R["pos"] == p)) for p in POS}
        rcells.update({f"starters {p}": BA.short(BA.cmp(R["y"], pc, pn, R["cl"], R["start"] & (R["pos"] == p))) for p in POS})
        rcells["rest"] = BA.short(BA.cmp(R["y"], pc, pn, R["cl"], ~R["start"]))
        return {"weekly": BA.summ(wv), "ros_sum": BA.summ(rv), "cells": cells, "ros_cells": rcells,
                "pick_right": RR._pick(R, pn / R["n"], pc / R["n"])}

    res = {}
    ent = reg.entry(IDEA, "cheap_b_by_position_nested")
    prim = {b: mix(b, bw[b]) for b in V}
    res["cheap_b_by_position_nested"] = {b: evaluate(b, prim[b], entry=ent) for b in V}
    r1b = np.array([R1_FLAT[p] for p in pos])
    r1 = {b: mix(b, r1b) for b in V}
    res["r1_flat_030"] = {b: evaluate(b, r1[b], entry=reg.entry(IDEA, "r1_flat_030")) for b in V}
    res["primary_vs_r1_flat"] = {b: evaluate(b, prim[b], ctrl=r1[b]) for b in V}
    res["one_b_nested"] = {"median": evaluate("median", mix("median", b1_med), entry=reg.entry(IDEA, "one_b_nested")),
                           "mean": evaluate("mean", mix("mean", b1_ro[R["g"]]), entry=reg.entry(IDEA, "one_b_nested"))}
    mom = mix("mean", b_med)
    res["median_b_on_mean"] = {"mean": evaluate("mean", mom, entry=reg.entry(IDEA, "median_b_on_mean"))}
    res["primary_vs_median_b_on_mean"] = {"mean": evaluate("mean", prim["mean"], ctrl=mom)}
    Ed = np.abs(np.stack([(1 - g) * med["C"] + g * D for g in GRID], axis=1) - y[:, None])
    bd, params["direct (first run's primary)"] = BA.nested(Ed, cl, sea, pos)
    direct = (1 - bd) * med["C"] + bd * D
    res["vs_direct"] = {"median": evaluate("median", prim["median"], ctrl=direct)}        # + = the cheap one is better
    res["direct_first_run"] = {"median": evaluate("median", direct)}
    ins = {"median": np.array([derived["median"][p][1] for p in pos]), "mean": np.array([derived["mean"][p][1] for p in pos])}
    res["in_sample"] = {b: evaluate(b, mix(b, ins[b]), entry=reg.entry(IDEA, "in_sample")) for b in V}

    out["curves"] = {
        "median weekly": {"all": BA.curve(Ew["median"], cl, allrow), **{p: BA.curve(Ew["median"], cl, pos == p) for p in POS},
                          "starters": BA.curve(Ew["median"], cl, F["start"]), "2026": BA.curve(Ew["median"], cl, sea == P.CURRENT)},
        "mean ros": {"all": BA.curve(Er["mean"], R["cl"], allros), **{p: BA.curve(Er["mean"], R["cl"], R["pos"] == p) for p in POS},
                     "starters": BA.curve(Er["mean"], R["cl"], R["start"]), "2026": BA.curve(Er["mean"], R["cl"], R["s"] == P.CURRENT)},
        "median ros": {"all": BA.curve(Er["median"], R["cl"], allros), "starters": BA.curve(Er["median"], R["cl"], R["start"])},
        "mean weekly": {"all": BA.curve(Ew["mean"], cl, allrow), "starters": BA.curve(Ew["mean"], cl, F["start"])}}

    # ---- the registered decision -------------------------------------------------------------------------------------
    def z(x):
        return -99.0 if x is None else x
    pr = res["cheap_b_by_position_nested"]
    m_, a_ = pr["median"], pr["mean"]
    legs = {
        "median": {"verdict_adopt": bool(m_["weekly"]["adopt"]), "path": m_["weekly"]["path"],
                   "pick_right_z": m_["pick_right"]["all"]["z"], "starters_z": m_["weekly"]["starters"][1],
                   "other_loss": {"ros_pooled_z": m_["ros_sum"]["z"], "ros_starters_z": m_["ros_sum"]["starters"][1]}},
        "mean": {"verdict_adopt": bool(a_["ros_sum"]["adopt"]), "path": a_["ros_sum"]["path"],
                 "pick_right_z": a_["pick_right"]["all"]["z"], "starters_z": a_["ros_sum"]["starters"][1],
                 "other_loss": {"weekly_pooled_z": a_["weekly"]["z"]}}}
    for lg in legs.values():
        lg["passes"] = bool(lg["verdict_adopt"] and z(lg["pick_right_z"]) >= -1 and z(lg["starters_z"]) >= -1
                            and all(z(v) >= -1 for v in lg["other_loss"].values()))
    ok = {"legs": legs, "passes": bool(legs["median"]["passes"] and legs["mean"]["passes"]),
          "wired_bases": [b for b in ("median", "mean") if legs[b]["passes"]]}
    out["decision"] = ok

    # ---- what moves for starters (the 2021-26 centres) ---------------------------------------------------------------
    mv = {}
    for b in V:
        bd_ = np.array([derived[b][p][0] for p in pos])
        newv = mix(b, bd_)
        mv[b] = {}
        pn, pc = rsum(newv) / R["n"], rsum(V[b]["C"]) / R["n"]
        for p in POS:
            m = F["start"] & (pos == p)
            d = (newv - V[b]["C"])[m]
            ch = tot = 0
            for w0 in sorted(set(R["w0"][(R["s"] == P.CURRENT) & (R["pos"] == p)].tolist())):
                ii = np.where((R["s"] == P.CURRENT) & (R["pos"] == p) & (R["w0"] == w0))[0]
                ch += set(ii[np.argsort(-pc[ii], kind="stable")][:3].tolist()) != set(ii[np.argsort(-pn[ii], kind="stable")][:3].tolist())
                tot += 1
            rs_ = R["start"] & (R["pos"] == p)
            dsum = (rsum(newv) - rsum(V[b]["C"]))[rs_]
            mv[b][p] = {"b": round(derived[b][p][0], 3), "mean_abs": round(float(np.abs(d).mean()), 3), "mean": round(float(d.mean()), 3),
                        "p95_abs": round(float(np.quantile(np.abs(d), .95)), 3), "max_abs": round(float(np.abs(d).max()), 3),
                        "ros_sum_mean_abs": round(float(np.abs(dsum).mean()), 3), "ros_sum_p95_abs": round(float(np.quantile(np.abs(dsum), .95)), 3),
                        "origins_2026_top3_changed": [int(ch), int(tot)]}
    out["moves"] = mv
    out["variants"] = res

    def line(e, obj):
        w = e[obj]
        st = w["starters"] or [0, None]
        return (f"{obj} {w['pct']:+.3f}% z {w['z']}, {w['wins_or_ties']} seasons, 2026 {w['seasons'][P.CURRENT]}, starters "
                f"{st[0]:+.3f}% z {st[1]}; pick-right {e['pick_right']['all']['gain_pts']:+.2f} pts z {e['pick_right']['all']['z']}")
    summaries = {
        "cheap_b_by_position_nested": "MEDIAN: " + line(m_, "weekly") + " | " + line(m_, "ros_sum") + " || MEAN: " + line(a_, "ros_sum")
        + " | " + line(a_, "weekly") + f" || decision {json.dumps(ok)}",
        "r1_flat_030": "MEDIAN: " + line(res["r1_flat_030"]["median"], "weekly") + " || MEAN: " + line(res["r1_flat_030"]["mean"], "ros_sum")
        + " || primary against it: median " + line(res["primary_vs_r1_flat"]["median"], "weekly") + "; mean "
        + line(res["primary_vs_r1_flat"]["mean"], "ros_sum"),
        "one_b_nested": "MEDIAN: " + line(res["one_b_nested"]["median"], "weekly") + " || MEAN: " + line(res["one_b_nested"]["mean"], "ros_sum"),
        "median_b_on_mean": "MEAN: " + line(res["median_b_on_mean"]["mean"], "ros_sum") + " || mean primary against it: "
        + line(res["primary_vs_median_b_on_mean"]["mean"], "ros_sum"),
        "vs_direct": "cheap against the first run's primary (+ = cheap better), median: " + line(res["vs_direct"]["median"], "weekly")
        + " | " + line(res["vs_direct"]["median"], "ros_sum"),
        "in_sample": "MEDIAN: " + line(res["in_sample"]["median"], "weekly") + " || MEAN: " + line(res["in_sample"]["mean"], "ros_sum"),
    }
    for nm, s in summaries.items():
        if reg.entry(IDEA, nm)["result"] is None:
            reg.record(IDEA, nm, {"summary": s})
    OUT.write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps({"frame": out["frame"], "derived": out["derived"], "params": params, "decision": ok, "moves": mv}, indent=1, default=str))
    for nm, s in summaries.items():
        print(nm, "::", s)
    for nm in ("cheap_b_by_position_nested", "r1_flat_030"):
        for b in V:
            e = res[nm][b]
            print(nm, b, "weekly seasons", e["weekly"]["seasons"], "ros seasons", e["ros_sum"]["seasons"])
            print("   cells", e["cells"], "ros", e["ros_cells"], "pick", e["pick_right"])


if __name__ == "__main__":
    {"register": register, "run": run}[sys.argv[1]]()
