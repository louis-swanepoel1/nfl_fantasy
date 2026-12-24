"""R1's flat 0.30 Base share in later weeks at RB/WR, as its own registered primary
(reports/later_weeks_r1_flat.md; offline research, numpy).

reports/later_weeks_base_cheap.md scored this rule as a diagnostic ("r1_flat_030", never adoptable from there) and it
did as well as the fitted shares or better. Here it is one registered idea with a decision rule fixed before the run.
Nothing is fitted: the share is blend_model.R1_DERIVED's (this week's row), read from this-week rows in
reports/redo_r1_blend_leans.md, not from the later-week rows scored here.

    python scripts/dev/r1flat/r1_flat.py register     # before any score (done by the project manager, committed)
    python scripts/dev/r1flat/r1_flat.py run          # reports/later_weeks_r1_flat.json, registry results (worker)

Frame and helpers: scripts/dev/basecheap/base_cheap.py (load, the control C and the Base's own later value B on both
bases). The inputs live in the basecheap worktree's .cache (read only): INPUT_CACHE below.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parents[1]
ROOT = SCRIPTS.parent
sys.path[:0] = [str(SCRIPTS)]
import protocol as P  # noqa: E402

REG = P.REGISTRY_DIR / "later_weeks_r1_flat.jsonl"
OUT = ROOT / "reports" / "later_weeks_r1_flat.json"
INPUT_CACHE = Path("/home/user/nfl_fantasy/.claude/worktrees/basecheap/.cache")     # read only, never written
IDEA = "later_r1_flat"
SHARE = {"RB": 0.30, "WR": 0.30, "TE": 0.0}        # blend_model.R1_DERIVED["lean"][pos]["base"]; TE has no entry
SOUND = ("own_model's next-week and neutral-game numbers are real, point-in-time numbers every build already holds; "
         "this week's served RB/WR number carries a flat 0.30 Base share (R1, switched on by the owner) and the later "
         "weeks carry none; the same share in later weeks is one rule for one quantity, with nothing fitted")

FRAME = (
    "Frame: the one of reports/later_weeks_base_cheap.md, unchanged (own_model FIELDS_VERSION 19; origins 2021-26 "
    "weeks 3..15; RB/WR/TE; graded weeks w0+2..w0+5 he played for the same team; 55,658 player-weeks, 20,228 "
    "player-origins; the Blend's point-in-time next week N and neutral game, recipe 'later'). CONTROL = today's "
    "served later week on each basis, C = 0.5 x Blend N + 0.5 x Blend neutral (N missing on his bye -> the Blend's "
    "level); it scores exactly 0. B = own_model's own later value on the same basis, 0.5 x own N + 0.5 x own neutral "
    "(own N missing -> own level). Candidate = (1 - b) x C + b x B. Median basis: the Blend's and own_model's served "
    "medians. Mean basis: their means. No extra model pass. ")
HONEST = (
    "NOT A FRESH SAMPLE, said before the run: this exact rule was scored on these exact rows on 24 Dec 2026 as the "
    "unregistered-for-adoption diagnostic later_base_cheap / r1_flat_030 (median weekly +0.32%, z 6.0; 2026 +0.05%, "
    "z 0.4; starters +0.18%, z 1.9; mean ROS sum +0.88%, z 7.0; 2026 +0.17%, z 0.6; starters +0.55%, z 2.5; "
    "pick-right +2.29 and +2.50 points), so the pooled result is known at registration. What keeps it honest: b = "
    "0.30 was derived on THIS-week rows (reports/redo_r1_blend_leans.md), not chosen on these later-week rows, and "
    "nothing here is tuned. The run must reproduce those pooled numbers to rounding; a mismatch is a bug: stop and "
    "report, do not adopt. New at this run: the fixed decision rule, the per-position and RB/WR-starter cells, the "
    "neighbour shares. The fresh evidence is the weeks graded after a switch-on (re-check after 4 graded weeks). ")
LEGS = (
    "MEDIAN LEG: loss = weekly MAE of weeks w0+2..w0+5 on the median values, clustered by target team-game. MEAN "
    "LEG: loss = ROS-sum MAE (one row per player-origin: the sum of his graded weeks' points against the sum of the "
    "mean-basis values), clustered by team-season. Each leg also reports its other loss. Pick-right: same-origin "
    "same-position pairs whose control values are within 10% (per-graded-week averages on the leg's basis). ")
RULE = (
    "PRIMARY: b = 0.30 at RB and WR, 0 at TE, on both bases, every season alike (no walk-forward needed: nothing is "
    "chosen on these rows). TE rows are unmoved and score exactly 0 (checked). DECISION RULE, fixed now. Each leg is "
    "judged by protocol.verdict on its own loss (by season, the sound path open), targeted rows = the moved starters "
    "(top 24 RB and top 24 WR by the Blend's level at the origin). A leg passes when the verdict adopts on any path "
    "AND all of these hold: (1) pick-right z >= -1; (2) its other loss pooled z >= -1; (3) at RB and at WR "
    "separately, on the leg's loss: pooled z >= -1, 2026 z >= -1, starters (top 24 at that position) z >= -1; (4) "
    "TE starters (top 12) are reported and must score exactly 0. THE PRIMARY PASSES when both legs pass. Wiring: "
    "both pass -> one switch, OFF, 0.30 at RB/WR on both bases; one leg passes -> the same one switch, OFF, on that "
    "basis only, and the report says the other basis keeps today's value; a position failing (3) on a leg gets no "
    "share on that basis; neither passes -> nothing is wired. No switch is turned on by this job. Reported besides, "
    "never deciding: by season, by horizon (h 2..5), non-starters, the size of the move for starters, ROS sums on "
    "both bases, and the caveat rows where the control fell back to the Blend's level on a bye (live, that level "
    "now carries R1's share; the frame's does not): count them and score the primary without them.")
SPECS = [
    (IDEA, "flat_030_rbwr", True, FRAME + HONEST + LEGS + RULE),
    (IDEA, "flat_020_rbwr", False, FRAME + LEGS + "Neighbour share: b = 0.20 at RB/WR, 0 at TE. Sensitivity only."),
    (IDEA, "flat_040_rbwr", False, FRAME + LEGS + "Neighbour share: b = 0.40 at RB/WR, 0 at TE. Sensitivity only."),
    (IDEA, "flat_030_all", False,
     FRAME + LEGS + "b = 0.30 at RB, WR and TE: does TE want the share in later weeks (R1 found TE its own cell at 0 "
     "this week). Also the primary against it, paired. Diagnostic; a TE share would be its own idea."),
    (IDEA, "vs_cheap_fitted", False,
     FRAME + LEGS + "The primary against later_base_cheap / cheap_b_by_position_nested (the fitted per-position "
     "shares, nested walk-forward), paired, + = the flat share is better. Known from the earlier run (median "
     "+0.05%, z 1.6; mean 0.00%); re-run for the record."),
]


def register():
    r = P.Registry(REG)
    for idea, var, prim, spec in SPECS:
        if r.entry(idea, var) is None:
            r.register(idea, var, spec, primary=prim)
    print(len(SPECS), "registered ->", REG, "| primary:", r.primary(IDEA))


def _paths():
    """Point the reused scorers at the basecheap worktree's cache (read only; nothing here writes to a cache)."""
    sys.path[:0] = [str(SCRIPTS / "dev" / d) for d in ("basecheap", "nextw", "blendrecheck", "tridirect")]
    import base_cheap as BC
    import base_avg as BA
    BC.CACHE = BA.CACHE = INPUT_CACHE
    BA.WORK = INPUT_CACHE / "tridirect"
    BA.FRAME_DIR = BA.WORK / "frame"
    return BC, BA


def _snapshot():
    return sorted((str(f), f.stat().st_mtime_ns, f.stat().st_size) for f in INPUT_CACHE.rglob("*") if f.is_file()
                  and ("tridirect/frame" in str(f) or "blend_recheck" in str(f) or f.name == "research_ros_stack_mean.json.gz"))


def run():
    import json
    import numpy as np
    BC, BA = _paths()
    import recheck_run as RR
    before = _snapshot()
    F, rs, R, med, mean, chk = BC.load()
    reg = P.Registry(REG)
    assert reg.primary(IDEA) == "flat_030_rbwr"
    POS, CUR = BA.POS, P.CURRENT
    y, cl, sea, pos = F["y"], F["cl"], F["s"], F["pos"]
    k2 = len(R["y"])
    V = {"median": med, "mean": mean}
    LOSS = {"median": "weekly", "mean": "ros_sum"}
    moved_w = F["start"] & np.isin(pos, ("RB", "WR"))            # the registered targeted rows
    moved_r = R["start"] & np.isin(R["pos"], ("RB", "WR"))

    def rsum(v):
        return np.bincount(R["g"], weights=v, minlength=k2)

    def mix(basis, share):
        b = np.array([share[p] for p in pos])
        return (1 - b) * V[basis]["C"] + b * V[basis]["B"]

    def zz(c):
        return None if c is None else c["z"]

    def evaluate(basis, v, ctrl=None, entry=None, tw=moved_w, tr=moved_r):
        """base_cheap.evaluate's logic; the targeted rows are an argument (registered: the moved starters)."""
        ctrl = V[basis]["C"] if ctrl is None else ctrl
        per = BA.seasons_cmp(y, ctrl, v, cl, sea)
        pc, pn = rsum(ctrl), rsum(v)
        rper = BA.seasons_cmp(R["y"], pc, pn, R["cl"], R["s"])
        kw = {"registry_entry": entry} if entry is not None else {}
        wv = P.verdict(per, BA.cmp(y, ctrl, v, cl, tw), SOUND, **(kw if basis == "median" else {}))
        rv = P.verdict(rper, BA.cmp(R["y"], pc, pn, R["cl"], tr), SOUND, **(kw if basis == "mean" else {}))
        cells = {p: BA.short(BA.cmp(y, ctrl, v, cl, pos == p)) for p in POS}
        cells.update({f"starters {p}": BA.short(BA.cmp(y, ctrl, v, cl, F["start"] & (pos == p))) for p in POS})
        cells.update({f"2026 {p}": BA.short(BA.cmp(y, ctrl, v, cl, (sea == CUR) & (pos == p))) for p in POS})
        cells["starters all"] = BA.short(BA.cmp(y, ctrl, v, cl, F["start"]))
        cells["starters moved"] = BA.short(BA.cmp(y, ctrl, v, cl, moved_w))
        cells["rest"] = BA.short(BA.cmp(y, ctrl, v, cl, ~F["start"]))
        cells.update({f"h{h}": BA.short(BA.cmp(y, ctrl, v, cl, F["h"] == h)) for h in (2, 3, 4, 5)})
        rcells = {p: BA.short(BA.cmp(R["y"], pc, pn, R["cl"], R["pos"] == p)) for p in POS}
        rcells.update({f"starters {p}": BA.short(BA.cmp(R["y"], pc, pn, R["cl"], R["start"] & (R["pos"] == p))) for p in POS})
        rcells.update({f"2026 {p}": BA.short(BA.cmp(R["y"], pc, pn, R["cl"], (R["s"] == CUR) & (R["pos"] == p))) for p in POS})
        rcells["starters all"] = BA.short(BA.cmp(R["y"], pc, pn, R["cl"], R["start"]))
        rcells["starters moved"] = BA.short(BA.cmp(R["y"], pc, pn, R["cl"], moved_r))
        rcells["rest"] = BA.short(BA.cmp(R["y"], pc, pn, R["cl"], ~R["start"]))
        pooled = BA.cmp(y, ctrl, v, cl)
        rpooled = BA.cmp(R["y"], pc, pn, R["cl"])
        return {"weekly": BA.summ(wv), "ros_sum": BA.summ(rv), "cells": cells, "ros_cells": rcells,
                "mae": {"weekly": [round(pooled["mae_a"], 4), round(pooled["mae_b"], 4)],
                        "ros_sum": [round(rpooled["mae_a"], 3), round(rpooled["mae_b"], 3)]},
                "pick_right": RR._pick(R, pn / R["n"], pc / R["n"])}

    out = {"idea": IDEA, "primary": "flat_030_rbwr", "share": SHARE,
           "frame": {"rows": int(len(y)), "player_origins": int(k2), "by_pos": {p: int((pos == p).sum()) for p in POS},
                     "starters": int(F["start"].sum()), "moved_starters": int(moved_w.sum()),
                     "moved_starter_origins": int(moved_r.sum()), "own_level_check_max_diff": round(float(chk), 9)}}
    prim = {b: mix(b, SHARE) for b in V}

    # ---- exact zeros -------------------------------------------------------------------------------------------------
    zero = {}
    for b in V:
        c0 = BA.cmp(y, V[b]["C"], mix(b, {p: 0.0 for p in POS}), cl)
        r0 = BA.cmp(R["y"], rsum(V[b]["C"]), rsum(mix(b, {p: 0.0 for p in POS})), R["cl"])
        te = pos == "TE"
        te_same = bool(np.array_equal(prim[b][te], V[b]["C"][te]))
        tes = BA.cmp(y, V[b]["C"], prim[b], cl, F["start"] & te)
        tesr = BA.cmp(R["y"], rsum(V[b]["C"]), rsum(prim[b]), R["cl"], R["start"] & (R["pos"] == "TE"))
        ter = BA.cmp(R["y"], rsum(V[b]["C"]), rsum(prim[b]), R["cl"], R["pos"] == "TE")
        zero[b] = {"control_weekly_gain": c0["gain"], "control_ros_gain": r0["gain"], "te_rows_identical": te_same,
                   "te_rows": int(te.sum()), "te_starter_rows": tes["n"], "te_starters_weekly_gain": tes["gain"],
                   "te_starters_ros_gain": tesr["gain"], "te_ros_gain": ter["gain"]}
        assert c0["gain"] == 0 and r0["gain"] == 0, ("control not exactly 0", b)
        assert te_same and tes["gain"] == 0 and tesr["gain"] == 0 and ter["gain"] == 0, ("TE moved", b)
    out["exact_zero"] = zero

    # ---- the reproduction gate: the 24 Dec diagnostic later_base_cheap / r1_flat_030, same rows, same rule -----------
    old = json.loads((ROOT / "reports" / "later_weeks_base_cheap.json").read_text())["variants"]["r1_flat_030"]
    gate, bad = {}, []
    for b in V:
        e = evaluate(b, prim[b], tw=F["start"], tr=R["start"])          # all starters, as the diagnostic had them
        o = old[b]
        for obj in ("weekly", "ros_sum"):
            for k in ("pct", "z", "n", "wins_or_ties", "seasons", "starters"):
                if json.loads(json.dumps(e[obj][k], default=str)) != o[obj][k]:
                    bad.append((b, obj, k, e[obj][k], o[obj][k]))
        if e["pick_right"] != o["pick_right"]:
            bad.append((b, "pick_right", e["pick_right"], o["pick_right"]))
        for k, vv in o["cells"].items():
            if e["cells"][k] != vv:
                bad.append((b, "cell", k, e["cells"][k], vv))
        for k, vv in o["ros_cells"].items():
            if e["ros_cells"][k] != vv:
                bad.append((b, "ros_cell", k, e["ros_cells"][k], vv))
        gate[b] = {"weekly": [e["weekly"]["pct"], e["weekly"]["z"]], "weekly_2026": e["weekly"]["seasons"][CUR],
                   "weekly_all_starters": e["weekly"]["starters"], "ros_sum": [e["ros_sum"]["pct"], e["ros_sum"]["z"]],
                   "ros_2026": e["ros_sum"]["seasons"][CUR], "ros_all_starters": e["ros_sum"]["starters"],
                   "pick_right": e["pick_right"]["all"]}

    def near(x, want, tol):
        return abs(x - want) <= tol
    g = gate
    quoted = [near(g["median"]["weekly"][0], 0.32, 0.005), near(g["median"]["weekly"][1], 6.0, 0.05),
              near(g["median"]["weekly_2026"][0], 0.05, 0.005), near(g["median"]["weekly_2026"][1], 0.4, 0.05),
              near(g["median"]["weekly_all_starters"][0], 0.18, 0.005), near(g["median"]["weekly_all_starters"][1], 1.9, 0.05),
              near(g["mean"]["ros_sum"][0], 0.88, 0.005), near(g["mean"]["ros_sum"][1], 7.0, 0.05),
              near(g["mean"]["ros_2026"][0], 0.17, 0.005), near(g["mean"]["ros_2026"][1], 0.6, 0.05),
              near(g["mean"]["ros_all_starters"][0], 0.55, 0.005), near(g["mean"]["ros_all_starters"][1], 2.5, 0.05),
              near(g["median"]["pick_right"]["gain_pts"], 2.29, 0.005), near(g["mean"]["pick_right"]["gain_pts"], 2.50, 0.005)]
    out["reproduction_gate"] = {"numbers": gate, "matches_saved_diagnostic_exactly": not bad, "quoted_numbers_match": all(quoted),
                                "mismatches": [str(x) for x in bad]}
    if bad or not all(quoted):
        print(json.dumps(out["reproduction_gate"], indent=1, default=str))
        raise SystemExit("REPRODUCTION GATE FAILED: a bug; nothing recorded, nothing written")
    print("reproduction gate: passed (every cell of the saved diagnostic matches exactly)")

    # ---- the variants -------------------------------------------------------------------------------------------------
    res = {}
    res["flat_030_rbwr"] = {b: evaluate(b, prim[b], entry=reg.entry(IDEA, "flat_030_rbwr")) for b in V}
    for nm, sh in (("flat_020_rbwr", {"RB": .2, "WR": .2, "TE": 0.}), ("flat_040_rbwr", {"RB": .4, "WR": .4, "TE": 0.}),
                   ("flat_030_all", {"RB": .3, "WR": .3, "TE": .3})):
        res[nm] = {b: evaluate(b, mix(b, sh), entry=reg.entry(IDEA, nm)) for b in V}
    allv = {b: mix(b, {"RB": .3, "WR": .3, "TE": .3}) for b in V}
    res["primary_vs_flat_030_all"] = {b: evaluate(b, prim[b], ctrl=allv[b]) for b in V}       # + = TE at 0 is better
    te_only = {b: mix(b, {"RB": 0., "WR": 0., "TE": .3}) for b in V}
    te_cells = {}
    for b in V:
        te_cells[b] = {"weekly": {"TE": BA.short(BA.cmp(y, V[b]["C"], te_only[b], cl, pos == "TE")),
                                  "TE 2026": BA.short(BA.cmp(y, V[b]["C"], te_only[b], cl, (pos == "TE") & (sea == CUR))),
                                  "TE starters": BA.short(BA.cmp(y, V[b]["C"], te_only[b], cl, (pos == "TE") & F["start"]))},
                       "ros_sum": {"TE": BA.short(BA.cmp(R["y"], rsum(V[b]["C"]), rsum(te_only[b]), R["cl"], R["pos"] == "TE")),
                                   "TE 2026": BA.short(BA.cmp(R["y"], rsum(V[b]["C"]), rsum(te_only[b]), R["cl"], (R["pos"] == "TE") & (R["s"] == CUR))),
                                   "TE starters": BA.short(BA.cmp(R["y"], rsum(V[b]["C"]), rsum(te_only[b]), R["cl"], (R["pos"] == "TE") & R["start"]))}}
    out["te_at_030"] = te_cells
    # the fitted per-position nested shares of later_base_cheap, rebuilt as base_cheap.run does
    GRID = BA.GRID
    Ew = np.abs(np.stack([(1 - gg) * med["C"] + gg * med["B"] for gg in GRID], axis=1) - y[:, None])
    Er = np.abs(np.stack([rsum((1 - gg) * mean["C"] + gg * mean["B"]) for gg in GRID], axis=1) - R["y"][:, None])
    b_med, pm = BA.nested(Ew, cl, sea, pos)
    b_ro, pr_ = BA.nested(Er, R["cl"], R["s"], R["pos"])
    fitted = {"median": (1 - b_med) * med["C"] + b_med * med["B"], "mean": (1 - b_ro[R["g"]]) * mean["C"] + b_ro[R["g"]] * mean["B"]}
    out["fitted_shares"] = {"median": pm, "mean": pr_}
    oldp = json.loads((ROOT / "reports" / "later_weeks_base_cheap.json").read_text())["params"]
    assert oldp["median"] == pm and oldp["mean"] == pr_, "the fitted nested shares did not rebuild"
    res["vs_cheap_fitted"] = {b: evaluate(b, prim[b], ctrl=fitted[b]) for b in V}             # + = the flat share is better
    res["cheap_fitted_alone"] = {b: evaluate(b, fitted[b]) for b in V}
    out["variants"] = res

    # ---- per-position cells on each leg's loss, by season --------------------------------------------------------------
    def leg_cmp(b, v, mask_w=None, mask_r=None, ctrl=None):
        ctrl = V[b]["C"] if ctrl is None else ctrl
        if b == "median":
            return BA.cmp(y, ctrl, v, cl, mask_w)
        return BA.cmp(R["y"], rsum(ctrl), rsum(v), R["cl"], mask_r)

    pos_cells = {}
    for b in V:
        pos_cells[b] = {}
        for p in ("RB", "WR"):
            mw, mr = pos == p, R["pos"] == p
            pos_cells[b][p] = {
                "pooled": BA.short(leg_cmp(b, prim[b], mw, mr)),
                "2026": BA.short(leg_cmp(b, prim[b], mw & (sea == CUR), mr & (R["s"] == CUR))),
                "starters": BA.short(leg_cmp(b, prim[b], mw & F["start"], mr & R["start"])),
                "rest": BA.short(leg_cmp(b, prim[b], mw & ~F["start"], mr & ~R["start"])),
                "by_season": {str(s): BA.short(leg_cmp(b, prim[b], mw & (sea == s), mr & (R["s"] == s))) for s in BA.SEASONS}}
    out["position_cells_leg_loss"] = pos_cells

    # ---- caveat rows: the control's next-week member fell back to the Blend's level (his bye / no N) -------------------
    fb_med = np.array([r["N"] is None for r in rs])
    vals = {}
    for f in sorted((INPUT_CACHE / "blend_recheck").glob("vals_*.json")):
        vals.update(json.loads(f.read_text())["vals"])
    fb_mean = np.array([not (vals[f"{r['s']}|{r['w0']}|{r['key']}"]["N"] and vals[f"{r['s']}|{r['w0']}|{r['key']}"]["N"][1] is not None)
                        for r in rs])
    cav = {}
    for b, fb in (("median", fb_med), ("mean", fb_mean)):
        fbr = np.bincount(R["g"], weights=fb.astype(float), minlength=k2) > 0
        mixed = int(((np.bincount(R["g"], weights=fb.astype(float), minlength=k2) > 0)
                     & (np.bincount(R["g"], weights=(~fb).astype(float), minlength=k2) > 0)).sum())
        cav[b] = {"rows": int(fb.sum()), "rows_rbwr": int((fb & (pos != "TE")).sum()), "player_origins": int(fbr.sum()),
                  "origins_with_both_kinds": mixed,
                  "weekly_without": BA.short(BA.cmp(y, V[b]["C"], prim[b], cl, ~fb)),
                  "weekly_only": BA.short(BA.cmp(y, V[b]["C"], prim[b], cl, fb)),
                  "weekly_without_2026": BA.short(BA.cmp(y, V[b]["C"], prim[b], cl, ~fb & (sea == CUR))),
                  "weekly_without_moved_starters": BA.short(BA.cmp(y, V[b]["C"], prim[b], cl, ~fb & moved_w)),
                  "ros_without": BA.short(BA.cmp(R["y"], rsum(V[b]["C"]), rsum(prim[b]), R["cl"], ~fbr)),
                  "ros_only": BA.short(BA.cmp(R["y"], rsum(V[b]["C"]), rsum(prim[b]), R["cl"], fbr)),
                  "ros_without_2026": BA.short(BA.cmp(R["y"], rsum(V[b]["C"]), rsum(prim[b]), R["cl"], ~fbr & (R["s"] == CUR))),
                  "ros_without_moved_starters": BA.short(BA.cmp(R["y"], rsum(V[b]["C"]), rsum(prim[b]), R["cl"], ~fbr & moved_r))}
    out["bye_fallback_rows"] = cav

    # ---- the size of the move for starters at 0.30 ---------------------------------------------------------------------
    mv = {}
    for b in V:
        mv[b] = {}
        for p in ("RB", "WR", "RB+WR"):
            mw = F["start"] & (np.isin(pos, ("RB", "WR")) if p == "RB+WR" else pos == p)
            mr = R["start"] & (np.isin(R["pos"], ("RB", "WR")) if p == "RB+WR" else R["pos"] == p)
            d = (prim[b] - V[b]["C"])[mw]
            ds = (rsum(prim[b]) - rsum(V[b]["C"]))[mr]
            full = mr & (R["n"] == 4)
            d4 = (rsum(prim[b]) - rsum(V[b]["C"]))[full]
            mv[b][p] = {"rows": int(mw.sum()), "mean_abs": round(float(np.abs(d).mean()), 3), "mean": round(float(d.mean()), 3),
                        "p95_abs": round(float(np.quantile(np.abs(d), .95)), 3), "max_abs": round(float(np.abs(d).max()), 3),
                        "level_C": round(float(V[b]["C"][mw].mean()), 3), "level_B": round(float(V[b]["B"][mw].mean()), 3),
                        "sum_mean_abs": round(float(np.abs(ds).mean()), 3), "sum_mean": round(float(ds.mean()), 3),
                        "sum_p95_abs": round(float(np.quantile(np.abs(ds), .95)), 3), "sum_max_abs": round(float(np.abs(ds).max()), 3),
                        "four_week_origins": int(full.sum()), "four_week_sum_mean_abs": round(float(np.abs(d4).mean()), 3),
                        "four_week_sum_mean": round(float(d4.mean()), 3),
                        "four_week_sum_p95_abs": round(float(np.quantile(np.abs(d4), .95)), 3),
                        "four_week_sum_max_abs": round(float(np.abs(d4).max()), 3)}
    out["moves"] = mv

    # ---- the registered decision, applied mechanically -------------------------------------------------------------------
    def ok(x):
        return x is not None and x >= -1
    P_ = res["flat_030_rbwr"]
    legs = {}
    for b in V:
        e, own, other = P_[b], LOSS[b], LOSS["mean" if b == "median" else "median"]
        w = e[own]
        pc_ = {p: {k: (pos_cells[b][p][k][1] if pos_cells[b][p][k] else None) for k in ("pooled", "2026", "starters")} for p in ("RB", "WR")}
        pos_pass = {p: bool(all(ok(v) for v in pc_[p].values())) for p in ("RB", "WR")}
        te0 = bool(zero[b]["te_rows_identical"] and zero[b]["te_starters_weekly_gain"] == 0 and zero[b]["te_starters_ros_gain"] == 0)
        lg = {"loss": own, "verdict_adopt": bool(w["adopt"]), "path": w["path"], "pooled_pct": w["pct"], "pooled_z": w["z"],
              "wins_or_ties": w["wins_or_ties"], "z_2026": w["seasons"][CUR][1], "pct_2026": w["seasons"][CUR][0],
              "moved_starters": w["starters"], "expected_realised_pct": w["expected_realised_pct"], "registry": w["registry"],
              "sound_path_reasons": w["reasons"],
              "check1_pick_right_z": e["pick_right"]["all"]["z"], "check1": ok(e["pick_right"]["all"]["z"]),
              "check2_other_loss": other, "check2_other_loss_pooled_z": e[other]["z"], "check2": ok(e[other]["z"]),
              "check3_position_z": pc_, "check3_position_pass": pos_pass, "check3": bool(all(pos_pass.values())),
              "check4_te_exactly_zero": te0}
        lg["passes"] = bool(lg["verdict_adopt"] and lg["check1"] and lg["check2"] and lg["check3"] and lg["check4_te_exactly_zero"])
        lg["positions_with_share"] = [p for p in ("RB", "WR") if lg["verdict_adopt"] and lg["check1"] and lg["check2"]
                                      and te0 and pos_pass[p]]
        legs[b] = lg
    both = bool(legs["median"]["passes"] and legs["mean"]["passes"])
    wired = {b: legs[b]["positions_with_share"] for b in V}
    passed = [b for b in V if legs[b]["passes"]]
    if both:
        implied = "both legs pass: one switch, OFF, 0.30 at RB/WR on both bases"
        readings = None
    elif not any(wired.values()):
        implied = "neither leg passes: nothing is wired"
        readings = None
    else:
        # the registered wiring has two clauses that can disagree when a leg fails only on check (3) at one position:
        # "one leg passes -> that basis only" and "a position failing (3) on a leg gets no share on that basis"
        readings = {
            "by_leg (one leg passes -> that basis only)":
                {b: (["RB", "WR"] if b in passed else []) for b in V},
            "by_position (a position failing (3) on a leg gets no share on that basis)": wired}
        same = len({json.dumps(v, sort_keys=True) for v in readings.values()}) == 1
        implied = ("one switch, OFF: " + "; ".join(f"{b} basis {'/'.join(wired[b]) if wired[b] else 'keeps today value'}" for b in V)
                   if same else "one switch, OFF; the two wiring clauses disagree, see wiring_readings (the chief of staff / owner reads the rule)")
    out["decision"] = {"legs": legs, "primary_passes": both, "legs_passed": passed, "share_by_basis_position_clause": wired,
                       "wiring_readings": readings, "wiring_implied": implied, "switch_turned_on": False}

    # ---- registry results ----------------------------------------------------------------------------------------------
    def line(e, obj):
        w = e[obj]
        st = w["starters"] or [0, None]
        return (f"{obj} MAE {e['mae'][obj][0]} -> {e['mae'][obj][1]}, {w['pct']:+.3f}% z {w['z']}, {w['wins_or_ties']} seasons, "
                f"2026 {w['seasons'][CUR]}, moved starters {st[0]:+.3f}% z {st[1]}; pick-right "
                f"{e['pick_right']['all']['gain_pts']:+.2f} pts z {e['pick_right']['all']['z']}")

    def both_legs(nm):
        return ("MEDIAN: " + line(res[nm]["median"], "weekly") + " | " + line(res[nm]["median"], "ros_sum") + " || MEAN: "
                + line(res[nm]["mean"], "ros_sum") + " | " + line(res[nm]["mean"], "weekly"))
    summaries = {
        "flat_030_rbwr": {"summary": both_legs("flat_030_rbwr"), "decision": out["decision"],
                          "reproduction_gate": "passed: every cell of later_base_cheap / r1_flat_030 matches exactly",
                          "verdict": {b: {"adopt": legs[b]["verdict_adopt"], "path": legs[b]["path"], "z": legs[b]["pooled_z"],
                                          "z_2026": legs[b]["z_2026"], "moved_starters_z": legs[b]["moved_starters"][1],
                                          "expected_realised_pct": legs[b]["expected_realised_pct"]} for b in V}},
        "flat_020_rbwr": {"summary": both_legs("flat_020_rbwr")},
        "flat_040_rbwr": {"summary": both_legs("flat_040_rbwr")},
        "flat_030_all": {"summary": both_legs("flat_030_all") + " || primary against it (+ = TE at 0 better): median "
                         + line(res["primary_vs_flat_030_all"]["median"], "weekly") + "; mean "
                         + line(res["primary_vs_flat_030_all"]["mean"], "ros_sum"), "te_at_030": te_cells},
        "vs_cheap_fitted": {"summary": "primary against the fitted nested shares (+ = flat better): median "
                            + line(res["vs_cheap_fitted"]["median"], "weekly") + "; mean " + line(res["vs_cheap_fitted"]["mean"], "ros_sum")},
    }
    assert _snapshot() == before, "an input cache file changed during the run"
    for nm, s in summaries.items():
        if reg.entry(IDEA, nm)["result"] is None:
            reg.record(IDEA, nm, s)
    OUT.write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps({"frame": out["frame"], "exact_zero": zero, "decision": out["decision"], "moves": mv,
                      "bye_fallback_rows": cav, "position_cells": pos_cells, "te_at_030": te_cells}, indent=1, default=str))
    for nm, s in summaries.items():
        print(nm, "::", s["summary"])
    for nm in res:
        for b in res[nm]:
            e = res[nm][b]
            print(nm, b, "weekly", e["weekly"]["pct"], e["weekly"]["z"], e["weekly"]["seasons"], "| ros", e["ros_sum"]["pct"],
                  e["ros_sum"]["z"], e["ros_sum"]["seasons"])
            print("   cells", e["cells"], "\n   ros", e["ros_cells"], "\n   pick", e["pick_right"])


if __name__ == "__main__":
    {"register": register, "run": run}[sys.argv[1]]()
