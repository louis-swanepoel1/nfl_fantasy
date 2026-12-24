"""Later weeks, R1's flat 0.30 Base share at WR only, mean basis: an EXPLORATORY variant chosen after seeing round 1
(reports/later_weeks_r1_flat.md: the registered primary flat_030_rbwr failed, and that verdict stands).

Registry: reports/registry/later_weeks_r1_flat_wr.jsonl (its own file, registered before any WR-only score).
    python scripts/dev/r1flat/r1_flat_wr.py register     # done by the project manager, before scoring
    python scripts/dev/r1flat/r1_flat_wr.py run          # the scoring run (worker)
Reuses r1_flat.py's frame, legs and scorers unchanged. Research only: no live code is read or written here.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
import protocol as P          # noqa: E402
import r1_flat as R1          # noqa: E402

REG = P.REGISTRY_DIR / "later_weeks_r1_flat_wr.jsonl"
OUT = R1.ROOT / "reports" / "later_weeks_r1_flat_wr.json"
IDEA = "later_r1_flat_wr"
SHARE_WR = {"RB": 0.0, "WR": 0.30, "TE": 0.0}
SHARE_RBWR = dict(R1.SHARE)

POSTHOC = (
    "EXPLORATORY, CHOSEN AFTER SEEING ROUND 1, said before the run: this variant exists because the registered "
    "primary later_r1_flat / flat_030_rbwr FAILED on 24 Dec 2026 (median leg, check 3 at RB, 2026 z -1.6; its mean "
    "leg passed with RB 2026 at z -0.997). That verdict stands and this run does not re-open it. Dropping RB and "
    "keeping the mean basis was picked from round 1's own table, on these exact rows, so this is a post-hoc subset "
    "and NOT a fresh sample; its z values overstate the evidence and a pass here is not an adoption by the "
    "pre-registered route. Already seen at registration (round 1's WR cells, mean basis, ROS-sum MAE on WR rows): "
    "pooled +1.21% (z 5.3), 2026 +0.54% (z 0.9), WR starters +0.93% (z 2.3), six seasons positive, WR pick-right "
    "+3.02 points (z 6.1); median basis weekly on WR rows +0.43% (z 4.7), 2026 +0.34% (z 1.4), starters +0.27% "
    "(z 1.6), WR pick-right +2.93 (z 5.7). The WR cells of this run must reproduce those to rounding (a mismatch is "
    "a bug: stop and report). New at this run: only the all-rows pooled figures and protocol.verdict path with RB "
    "unmoved, and the paired comparison against RB+WR. What keeps it defensible: b = 0.30 is R1's this-week share, "
    "not tuned here; WR passed every registered check on both legs in round 1; RB's mean-leg pass rested on the SE "
    "convention (review note). The only fresh evidence is weeks graded after a switch-on. ")
RULE = (
    "PRIMARY: b = 0.30 at WR only, 0 at RB and TE, on the MEAN basis (the sums: ROS value, drop cost, waivers, "
    "bids, trades); the median basis (the shown weeks) keeps today's value. Scored on BOTH legs all the same: the "
    "mean leg decides, the median leg (the same WR-only share applied to the median values) is reported in full "
    "beside it and decides nothing. DECISION RULE, fixed now, on the mean leg: protocol.verdict on ROS-sum MAE over "
    "ALL frame rows (RB and TE rows equal the control and contribute exactly 0, so the pooled % is diluted against "
    "round 1's WR cell; any adopting path counts and the path is named), by season, sound path open, targeted rows "
    "= WR starters (top 24 by the Blend's level at the origin). It passes when the verdict adopts AND (1) pick-right "
    "on close pairs z >= -1; (2) the other loss (weekly MAE, mean basis) pooled z >= -1; (3) on WR rows alone: "
    "pooled, 2026 and starters z >= -1; (4) RB rows and TE rows are identical to the control (exactly 0). Reported "
    "besides, never deciding: the median leg with the same checks, by season, by horizon, non-starters, WR-rows-only "
    "% and MAE, size of the move for WR starters, the bye-fallback rows. Wiring whatever the result, because the "
    "chief of staff asked for the option: a WR-only setting behind the same OFF switch family "
    "(later_weeks.DERIVED_R1_FLAT stays False); if this primary fails its rule the report says the option is wired "
    "but not supported. No switch is turned on by this job. ")
SPECS = [
    (IDEA, "flat_030_wr_mean", True, R1.FRAME + POSTHOC + R1.LEGS + RULE),
    (IDEA, "flat_030_wr_median", False,
     R1.FRAME + R1.LEGS + "Post-hoc diagnostic (same caveat as the primary): b = 0.30 at WR only on the MEDIAN "
     "basis, judged as a leg in its own right (protocol.verdict on weekly MAE, targeted = WR starters; WR 2026 and "
     "starters cells). Not wired by this job; a median-basis WR share would be its own idea."),
    (IDEA, "wr_vs_rbwr", False,
     R1.FRAME + R1.LEGS + "Post-hoc diagnostic: WR-only against round 1's RB+WR (flat_030_rbwr), paired, on both "
     "bases and both losses, + = WR-only is better; pooled, 2026, and RB rows (where the two differ: this equals "
     "minus round 1's RB cell and must match it: mean ROS sum RB pooled +1.02% z 5.0 for RB+WR, 2026 -0.27% z -1.0). "
     "Says what leaving RB out gives up historically (known to be positive pooled) against what it avoids in 2026."),
]


def register():
    r = P.Registry(REG)
    for idea, var, prim, spec in SPECS:
        if r.entry(idea, var) is None:
            r.register(idea, var, spec, primary=prim)
    print(len(SPECS), "registered ->", REG, "| primary:", r.primary(IDEA))


def run():
    """Scores the frozen SPECS. evaluate / leg_cmp / mix / rsum are r1_flat.run()'s closures, copied (r1_flat.py is
    not edited); evaluate also returns the rule's path with no registry gate ("rule")."""
    import json
    import numpy as np
    BC, BA = R1._paths()
    import recheck_run as RR
    before = R1._snapshot()
    F, rs, R, med, mean, chk = BC.load()
    reg = P.Registry(REG)
    assert reg.primary(IDEA) == "flat_030_wr_mean"
    POS, CUR = BA.POS, P.CURRENT
    y, cl, sea, pos = F["y"], F["cl"], F["s"], F["pos"]
    k2 = len(R["y"])
    V = {"median": med, "mean": mean}
    LOSS = {"median": "weekly", "mean": "ros_sum"}
    OTHER = {"median": "mean", "mean": "median"}
    wr_w, wr_r = pos == "WR", R["pos"] == "WR"
    tgt_w, tgt_r = F["start"] & wr_w, R["start"] & wr_r                 # the registered targeted rows: top-24 WR
    moved_w = F["start"] & np.isin(pos, ("RB", "WR"))                   # round 1's targeted rows (gate d)
    moved_r = R["start"] & np.isin(R["pos"], ("RB", "WR"))

    def rsum(v):
        return np.bincount(R["g"], weights=v, minlength=k2)

    def mix(basis, share):
        b = np.array([share[p] for p in pos])
        return (1 - b) * V[basis]["C"] + b * V[basis]["B"]

    def evaluate(basis, v, ctrl=None, entry=None, tw=tgt_w, tr=tgt_r):
        ctrl = V[basis]["C"] if ctrl is None else ctrl
        per = BA.seasons_cmp(y, ctrl, v, cl, sea)
        pc, pn = rsum(ctrl), rsum(v)
        rper = BA.seasons_cmp(R["y"], pc, pn, R["cl"], R["s"])
        kw = {"registry_entry": entry} if entry is not None else {}
        wv = P.verdict(per, BA.cmp(y, ctrl, v, cl, tw), R1.SOUND, **(kw if basis == "median" else {}))
        rv = P.verdict(rper, BA.cmp(R["y"], pc, pn, R["cl"], tr), R1.SOUND, **(kw if basis == "mean" else {}))
        wv0 = P.verdict(per, BA.cmp(y, ctrl, v, cl, tw), R1.SOUND)       # the rule alone, no registry gate
        rv0 = P.verdict(rper, BA.cmp(R["y"], pc, pn, R["cl"], tr), R1.SOUND)
        cells = {p: BA.short(BA.cmp(y, ctrl, v, cl, pos == p)) for p in POS}
        cells.update({f"starters {p}": BA.short(BA.cmp(y, ctrl, v, cl, F["start"] & (pos == p))) for p in POS})
        cells.update({f"2026 {p}": BA.short(BA.cmp(y, ctrl, v, cl, (sea == CUR) & (pos == p))) for p in POS})
        cells["starters all"] = BA.short(BA.cmp(y, ctrl, v, cl, F["start"]))
        cells["starters moved"] = BA.short(BA.cmp(y, ctrl, v, cl, tw))
        cells["rest"] = BA.short(BA.cmp(y, ctrl, v, cl, ~F["start"]))
        cells.update({f"h{h}": BA.short(BA.cmp(y, ctrl, v, cl, F["h"] == h)) for h in (2, 3, 4, 5)})
        cells.update({f"h{h} WR": BA.short(BA.cmp(y, ctrl, v, cl, (F["h"] == h) & wr_w)) for h in (2, 3, 4, 5)})
        rcells = {p: BA.short(BA.cmp(R["y"], pc, pn, R["cl"], R["pos"] == p)) for p in POS}
        rcells.update({f"starters {p}": BA.short(BA.cmp(R["y"], pc, pn, R["cl"], R["start"] & (R["pos"] == p))) for p in POS})
        rcells.update({f"2026 {p}": BA.short(BA.cmp(R["y"], pc, pn, R["cl"], (R["s"] == CUR) & (R["pos"] == p))) for p in POS})
        rcells["starters all"] = BA.short(BA.cmp(R["y"], pc, pn, R["cl"], R["start"]))
        rcells["starters moved"] = BA.short(BA.cmp(R["y"], pc, pn, R["cl"], tr))
        rcells["rest"] = BA.short(BA.cmp(R["y"], pc, pn, R["cl"], ~R["start"]))
        pooled = BA.cmp(y, ctrl, v, cl)
        rpooled = BA.cmp(R["y"], pc, pn, R["cl"])
        return {"weekly": BA.summ(wv), "ros_sum": BA.summ(rv),
                "rule": {"weekly": {"adopt": wv0["adopt"], "path": wv0["path"], "two_se": wv0["two_se"],
                                    "small_win": wv0["small_win"], "reasons": wv0["reasons"],
                                    "expected_realised_pct": BA.summ(wv0)["expected_realised_pct"]},
                         "ros_sum": {"adopt": rv0["adopt"], "path": rv0["path"], "two_se": rv0["two_se"],
                                     "small_win": rv0["small_win"], "reasons": rv0["reasons"],
                                     "expected_realised_pct": BA.summ(rv0)["expected_realised_pct"]}},
                "cells": cells, "ros_cells": rcells,
                "mae": {"weekly": [round(pooled["mae_a"], 4), round(pooled["mae_b"], 4)],
                        "ros_sum": [round(rpooled["mae_a"], 3), round(rpooled["mae_b"], 3)]},
                "pick_right": RR._pick(R, pn / R["n"], pc / R["n"])}

    def leg_cmp(b, v, mask_w=None, mask_r=None, ctrl=None):
        ctrl = V[b]["C"] if ctrl is None else ctrl
        if b == "median":
            return BA.cmp(y, ctrl, v, cl, mask_w)
        return BA.cmp(R["y"], rsum(ctrl), rsum(v), R["cl"], mask_r)

    def loss_cmp(obj, b, v, mask_w=None, mask_r=None, ctrl=None):
        """One loss ("weekly" or "ros_sum") on basis b's values."""
        ctrl = V[b]["C"] if ctrl is None else ctrl
        if obj == "weekly":
            return BA.cmp(y, ctrl, v, cl, mask_w)
        return BA.cmp(R["y"], rsum(ctrl), rsum(v), R["cl"], mask_r)

    def full(c):
        """% and z with the MAE in points, control -> candidate."""
        return None if c is None else {"pct": round(100 * (c["pct"] or 0), 3), "z": c["z"], "n": c["n"],
                                       "mae_ctrl": round(c["mae_a"], 4), "mae_new": round(c["mae_b"], 4),
                                       "gain_pts": round(c["gain"], 5)}

    out = {"idea": IDEA, "primary": "flat_030_wr_mean", "share": SHARE_WR, "exploratory_post_hoc": True,
           "label": "chosen after seeing round 1's table on the same rows; not a fresh sample; round 1's primary "
                    "flat_030_rbwr still does not pass",
           "frame": {"rows": int(len(y)), "player_origins": int(k2), "by_pos": {p: int((pos == p).sum()) for p in POS},
                     "origins_by_pos": {p: int((R["pos"] == p).sum()) for p in POS},
                     "starters": int(F["start"].sum()), "wr_starter_rows": int(tgt_w.sum()),
                     "wr_starter_origins": int(tgt_r.sum()), "own_level_check_max_diff": round(float(chk), 9)}}
    assert out["frame"]["rows"] == 55658 and k2 == 20228, "not round 1's frame"
    cand = {b: mix(b, SHARE_WR) for b in V}
    rbwr = {b: mix(b, SHARE_RBWR) for b in V}
    old = json.loads((R1.ROOT / "reports" / "later_weeks_r1_flat.json").read_text())

    # ---- gates (a) control exactly 0, (b) RB and TE rows identical to the control --------------------------------------
    zero = {}
    for b in V:
        z0 = mix(b, {p: 0.0 for p in POS})
        zero[b] = {"control_weekly_gain": BA.cmp(y, V[b]["C"], z0, cl)["gain"],
                   "control_ros_gain": BA.cmp(R["y"], rsum(V[b]["C"]), rsum(z0), R["cl"])["gain"]}
        assert zero[b]["control_weekly_gain"] == 0 and zero[b]["control_ros_gain"] == 0, ("control not exactly 0", b)
        for p, top in (("RB", 24), ("TE", 12)):
            mw, mr = pos == p, R["pos"] == p
            same = bool(np.array_equal(cand[b][mw], V[b]["C"][mw]))
            same_sum = bool(np.array_equal(rsum(cand[b])[mr], rsum(V[b]["C"])[mr]))
            g = {"rows": int(mw.sum()), "origins": int(mr.sum()), "rows_identical": same, "sums_identical": same_sum,
                 "weekly_gain": BA.cmp(y, V[b]["C"], cand[b], cl, mw)["gain"],
                 "ros_gain": BA.cmp(R["y"], rsum(V[b]["C"]), rsum(cand[b]), R["cl"], mr)["gain"],
                 f"top{top}_starter_rows": int((mw & F["start"]).sum()), f"top{top}_starter_origins": int((mr & R["start"]).sum()),
                 "starters_weekly_gain": BA.cmp(y, V[b]["C"], cand[b], cl, mw & F["start"])["gain"],
                 "starters_ros_gain": BA.cmp(R["y"], rsum(V[b]["C"]), rsum(cand[b]), R["cl"], mr & R["start"])["gain"]}
            assert same and same_sum and all(g[k] == 0 for k in ("weekly_gain", "ros_gain", "starters_weekly_gain",
                                                               "starters_ros_gain")), (p, "moved", b)
            zero[b][p] = g
    out["exact_zero"] = zero
    rb_te_identical = True

    # ---- gate (d): round 1's RB+WR mix reproduces its saved result ------------------------------------------------------
    bad = []
    r1 = {b: evaluate(b, rbwr[b], tw=moved_w, tr=moved_r) for b in V}
    for b in V:
        o = old["variants"]["flat_030_rbwr"][b]
        for obj in ("weekly", "ros_sum"):
            for k in ("pct", "z", "n", "wins_or_ties", "seasons", "starters"):
                if json.loads(json.dumps(r1[b][obj][k], default=str)) != json.loads(json.dumps(o[obj][k], default=str)):
                    bad.append(("d", b, obj, k, r1[b][obj][k], o[obj][k]))
        if r1[b]["pick_right"] != o["pick_right"]:
            bad.append(("d", b, "pick_right"))

    def near(x, want, tol):
        return x is not None and abs(x - want) <= tol
    quoted_d = [near(r1["median"]["weekly"]["pct"], 0.32, 0.005), near(r1["median"]["weekly"]["z"], 6.0, 0.05),
                near(r1["mean"]["ros_sum"]["pct"], 0.88, 0.005), near(r1["mean"]["ros_sum"]["z"], 7.0, 0.05)]

    # ---- gate (c): the WR cells of the WR-only candidate reproduce round 1's WR cells -----------------------------------
    def wr_cells(b, v, obj=None, ctrl=None):
        obj = obj or LOSS[b]
        f = lambda mw, mr: loss_cmp(obj, b, v, mw, mr, ctrl)      # noqa: E731
        return {"pooled": f(wr_w, wr_r), "2026": f(wr_w & (sea == CUR), wr_r & (R["s"] == CUR)),
                "starters": f(tgt_w, tgt_r), "rest": f(wr_w & ~F["start"], wr_r & ~R["start"]),
                "by_season": {str(s): f(wr_w & (sea == s), wr_r & (R["s"] == s)) for s in BA.SEASONS}}
    wr_leg = {b: wr_cells(b, cand[b]) for b in V}
    pick = {b: RR._pick(R, rsum(cand[b]) / R["n"], rsum(V[b]["C"]) / R["n"]) for b in V}
    for b in V:
        o = old["position_cells_leg_loss"][b]["WR"]
        for k in ("pooled", "2026", "starters", "rest"):
            if BA.short(wr_leg[b][k]) != o[k]:
                bad.append(("c", b, k, BA.short(wr_leg[b][k]), o[k]))
        for s, vv in o["by_season"].items():
            if BA.short(wr_leg[b]["by_season"][s]) != vv:
                bad.append(("c", b, "season", s, BA.short(wr_leg[b]["by_season"][s]), vv))
        if pick[b]["WR"] != old["variants"]["flat_030_rbwr"][b]["pick_right"]["WR"]:
            bad.append(("c", b, "pick WR", pick[b]["WR"]))
        if pick[b]["RB"]["gain_pts"] != 0 or pick[b]["TE"]["gain_pts"] != 0:
            bad.append(("b", b, "pick-right moved at RB or TE"))
    s_ = {b: {k: BA.short(wr_leg[b][k]) for k in ("pooled", "2026", "starters")} for b in V}
    quoted_c = []
    for b, want, pk in (("mean", {"pooled": (1.21, 5.3), "2026": (0.54, 0.9), "starters": (0.93, 2.3)}, (3.02, 6.1)),
                        ("median", {"pooled": (0.43, 4.7), "2026": (0.34, 1.4), "starters": (0.27, 1.6)}, (2.93, 5.7))):
        for k, (pc_, z_) in want.items():
            quoted_c += [near(s_[b][k][0], pc_, 0.005), near(s_[b][k][1], z_, 0.05)]
        quoted_c += [near(pick[b]["WR"]["gain_pts"], pk[0], 0.006), near(pick[b]["WR"]["z"], pk[1], 0.05)]
    out["reproduction_gates"] = {
        "a_control_exactly_zero": True, "b_rb_te_rows_identical": rb_te_identical,
        "c_wr_cells": {"numbers": s_, "pick_right_wr": {b: pick[b]["WR"] for b in V},
                       "match_round1_json_exactly": not [x for x in bad if x[0] in ("b", "c")], "quoted_match": all(quoted_c)},
        "d_round1_rbwr": {"median_weekly": [r1["median"]["weekly"]["pct"], r1["median"]["weekly"]["z"]],
                          "mean_ros_sum": [r1["mean"]["ros_sum"]["pct"], r1["mean"]["ros_sum"]["z"]],
                          "match_round1_json_exactly": not [x for x in bad if x[0] == "d"], "quoted_match": all(quoted_d)},
        "mismatches": [str(x) for x in bad]}
    if bad or not all(quoted_c) or not all(quoted_d):
        print(json.dumps(out["reproduction_gates"], indent=1, default=str))
        raise SystemExit("REPRODUCTION GATE FAILED: a bug; nothing recorded, nothing written")
    print("gates (a)-(d): passed")

    # ---- the primary on both legs -------------------------------------------------------------------------------------
    ent = {"mean": reg.entry(IDEA, "flat_030_wr_mean"), "median": reg.entry(IDEA, "flat_030_wr_median")}
    res = {b: evaluate(b, cand[b], entry=ent[b]) for b in V}
    out["legs"] = res
    out["by_season_all_rows"] = {b: {obj: res[b][obj]["seasons"] for obj in ("weekly", "ros_sum")} for b in V}
    out["wr_rows"] = {b: {obj: {k: (full(c) if k != "by_season" else {s: full(x) for s, x in c.items()})
                                for k, c in wr_cells(b, cand[b], obj).items()} for obj in ("weekly", "ros_sum")} for b in V}
    out["all_rows"] = {b: {obj: {"pooled_all_rows_plain": full(loss_cmp(obj, b, cand[b])),
                                 "2026": full(loss_cmp(obj, b, cand[b], sea == CUR, R["s"] == CUR)),
                                 "wr_starters": full(loss_cmp(obj, b, cand[b], tgt_w, tgt_r)),
                                 "all_starters": full(loss_cmp(obj, b, cand[b], F["start"], R["start"])),
                                 "non_starters": full(loss_cmp(obj, b, cand[b], ~F["start"], ~R["start"]))}
                           for obj in ("weekly", "ros_sum")} for b in V}
    out["by_horizon_weekly"] = {b: {"all_rows": {f"h{h}": res[b]["cells"][f"h{h}"] for h in (2, 3, 4, 5)},
                                    "wr_rows": {f"h{h}": res[b]["cells"][f"h{h} WR"] for h in (2, 3, 4, 5)}} for b in V}

    # ---- caveat rows: the control's next-week member fell back to the Blend's level (as round 1) ----------------------
    fb_med = np.array([r["N"] is None for r in rs])
    vals = {}
    for f in sorted((R1.INPUT_CACHE / "blend_recheck").glob("vals_*.json")):
        vals.update(json.loads(f.read_text())["vals"])
    fb_mean = np.array([not (vals[f"{r['s']}|{r['w0']}|{r['key']}"]["N"] and vals[f"{r['s']}|{r['w0']}|{r['key']}"]["N"][1] is not None)
                        for r in rs])
    cav = {}
    for b, fb in (("median", fb_med), ("mean", fb_mean)):
        fbr = np.bincount(R["g"], weights=fb.astype(float), minlength=k2) > 0
        c_, n_ = V[b]["C"], cand[b]
        cav[b] = {"rows": int(fb.sum()), "rows_wr": int((fb & wr_w).sum()), "player_origins": int(fbr.sum()),
                  "player_origins_wr": int((fbr & wr_r).sum()),
                  "weekly_without": BA.short(BA.cmp(y, c_, n_, cl, ~fb)), "weekly_only": BA.short(BA.cmp(y, c_, n_, cl, fb)),
                  "weekly_without_wr": BA.short(BA.cmp(y, c_, n_, cl, ~fb & wr_w)),
                  "weekly_without_2026": BA.short(BA.cmp(y, c_, n_, cl, ~fb & (sea == CUR))),
                  "weekly_without_wr_starters": BA.short(BA.cmp(y, c_, n_, cl, ~fb & tgt_w)),
                  "ros_without": BA.short(BA.cmp(R["y"], rsum(c_), rsum(n_), R["cl"], ~fbr)),
                  "ros_only": BA.short(BA.cmp(R["y"], rsum(c_), rsum(n_), R["cl"], fbr)),
                  "ros_without_wr": BA.short(BA.cmp(R["y"], rsum(c_), rsum(n_), R["cl"], ~fbr & wr_r)),
                  "ros_without_2026": BA.short(BA.cmp(R["y"], rsum(c_), rsum(n_), R["cl"], ~fbr & (R["s"] == CUR))),
                  "ros_without_wr_starters": BA.short(BA.cmp(R["y"], rsum(c_), rsum(n_), R["cl"], ~fbr & tgt_r))}
    out["bye_fallback_rows"] = cav

    # ---- the size of the move for WR starters ---------------------------------------------------------------------------
    mv = {}
    for b in V:
        d = (cand[b] - V[b]["C"])[tgt_w]
        ds = (rsum(cand[b]) - rsum(V[b]["C"]))[tgt_r]
        four = tgt_r & (R["n"] == 4)
        d4 = (rsum(cand[b]) - rsum(V[b]["C"]))[four]
        mv[b] = {"rows": int(tgt_w.sum()), "mean_abs": round(float(np.abs(d).mean()), 3), "mean": round(float(d.mean()), 3),
                 "p95_abs": round(float(np.quantile(np.abs(d), .95)), 3), "max_abs": round(float(np.abs(d).max()), 3),
                 "sum_mean_abs": round(float(np.abs(ds).mean()), 3), "sum_mean": round(float(ds.mean()), 3),
                 "four_week_origins": int(four.sum()), "four_week_sum_mean_abs": round(float(np.abs(d4).mean()), 3),
                 "four_week_sum_mean": round(float(d4.mean()), 3),
                 "four_week_sum_p95_abs": round(float(np.quantile(np.abs(d4), .95)), 3),
                 "four_week_sum_max_abs": round(float(np.abs(d4).max()), 3)}
        assert mv[b] == {k: old["moves"][b]["WR"][k] for k in mv[b]}, ("WR starters' move differs from round 1", b)
    out["moves_wr_starters"] = mv

    # ---- the registered decision, applied mechanically (mean leg decides; median leg shown, decides nothing) ------------
    def ok(x):
        return x is not None and x >= -1
    legs = {}
    for b in V:
        e, own, other = res[b], LOSS[b], LOSS[OTHER[b]]
        w, rule = e[own], e["rule"][own]
        c3 = {k: wr_leg[b][k]["z"] for k in ("pooled", "2026", "starters")}
        lg = {"loss": own, "decides": b == "mean", "verdict_adopt": bool(w["adopt"]), "path": w["path"],
              "rule_adopt_without_registry_gate": bool(rule["adopt"]), "rule_path_without_registry_gate": rule["path"],
              "registry": w["registry"], "pooled_pct": w["pct"], "pooled_z": w["z"], "mae_pts": e["mae"][own],
              "wins_or_ties": w["wins_or_ties"], "seasons": w["seasons"], "pct_2026": w["seasons"][CUR][0],
              "z_2026": w["seasons"][CUR][1], "wr_starters_targeted": w["starters"],
              "expected_realised_pct": rule["expected_realised_pct"], "two_se_fails": rule["two_se"],
              "small_win_fails": rule["small_win"], "sound_path_reasons": rule["reasons"],
              "check1_pick_right_z": e["pick_right"]["all"]["z"], "check1": ok(e["pick_right"]["all"]["z"]),
              "check2_other_loss": other, "check2_other_loss_pooled_pct": e[other]["pct"],
              "check2_other_loss_pooled_z": e[other]["z"], "check2": ok(e[other]["z"]),
              "check3_wr_rows_z": c3, "check3_wr_rows_pct": {k: BA.short(wr_leg[b][k])[0] for k in c3},
              "check3": bool(all(ok(v) for v in c3.values())), "check4_rb_te_identical": rb_te_identical}
        adopt = lg["verdict_adopt"] if b == "mean" else lg["rule_adopt_without_registry_gate"]
        lg["passes"] = bool(adopt and lg["check1"] and lg["check2"] and lg["check3"] and lg["check4_rb_te_identical"])
        legs[b] = lg
    passes = legs["mean"]["passes"]
    out["decision"] = {
        "legs": legs, "primary_passes_its_rule": passes, "deciding_leg": "mean",
        "median_leg_note": "reported with the same checks; decides nothing; its verdict line carries the registry "
                           "refusal because flat_030_wr_median is a diagnostic",
        "reading": ("the exploratory WR-only mean-basis variant passes its registered rule; post-hoc, not a fresh "
                    "sample, not an adoption by the pre-registered route; round 1's primary still does not pass"
                    if passes else "the exploratory WR-only mean-basis variant fails its registered rule: wired but not supported"),
        "switch_turned_on": False}

    # ---- diagnostic: WR-only against round 1's RB+WR, paired (+ = WR-only better) ----------------------------------------
    vs, rb_w, rb_r = {}, pos == "RB", R["pos"] == "RB"
    neg_ok = True
    for b in V:
        e = evaluate(b, cand[b], ctrl=rbwr[b])
        vs[b] = {"weekly": e["weekly"], "ros_sum": e["ros_sum"], "mae": e["mae"], "pick_right": e["pick_right"], "cells": {}}
        for obj in ("weekly", "ros_sum"):
            a = loss_cmp(obj, b, cand[b], rb_w, rb_r, ctrl=rbwr[b])                       # WR-only vs RB+WR on RB rows
            r1c = loss_cmp(obj, b, rbwr[b], rb_w, rb_r)                                   # round 1's RB cell
            a26 = loss_cmp(obj, b, cand[b], rb_w & (sea == CUR), rb_r & (R["s"] == CUR), ctrl=rbwr[b])
            r26 = loss_cmp(obj, b, rbwr[b], rb_w & (sea == CUR), rb_r & (R["s"] == CUR))
            ast = loss_cmp(obj, b, cand[b], rb_w & F["start"], rb_r & R["start"], ctrl=rbwr[b])
            wrc = loss_cmp(obj, b, cand[b], wr_w, wr_r, ctrl=rbwr[b])
            for x, r_ in ((a, r1c), (a26, r26)):
                neg_ok &= bool(abs(x["gain"] + r_["gain"]) < 1e-12 and abs(x["z"] + r_["z"]) < 1e-6)
            assert wrc["gain"] == 0, "WR rows differ between WR-only and RB+WR"
            vs[b]["cells"][obj] = {"RB pooled": full(a), "RB 2026": full(a26), "RB starters": full(ast),
                                   "round1 RB pooled": full(r1c), "round1 RB 2026": full(r26), "WR rows gain": wrc["gain"],
                                   "all rows 2026": full(loss_cmp(obj, b, cand[b], sea == CUR, R["s"] == CUR, ctrl=rbwr[b])),
                                   "all rows pooled plain": full(loss_cmp(obj, b, cand[b], ctrl=rbwr[b]))}
        o = old["position_cells_leg_loss"][b]["RB"]
        own = vs[b]["cells"][LOSS[b]]
        neg_ok &= [own["round1 RB pooled"]["pct"], own["round1 RB pooled"]["z"]] == o["pooled"][:2]
        neg_ok &= [own["round1 RB 2026"]["pct"], own["round1 RB 2026"]["z"]] == o["2026"][:2]
    assert neg_ok, "wr_vs_rbwr: the RB rows are not minus round 1's RB cell"
    out["wr_vs_rbwr"] = dict(vs, rb_rows_equal_minus_round1_rb_cell=True)
    out["round1_rbwr_rerun"] = {b: {obj: {k: r1[b][obj][k] for k in ("pct", "z", "seasons", "starters", "path")}
                                    for obj in ("weekly", "ros_sum")} | {"mae": r1[b]["mae"], "pick_right": r1[b]["pick_right"]}
                                for b in V}

    # ---- frame data, NOT a board: largest moves of the mean-basis later-week sum at the latest 2026 origin ---------------
    w_last = int(R["w0"][R["s"] == CUR].max())
    first = np.full(k2, -1)
    first[R["g"][::-1]] = np.arange(len(y))[::-1]
    idx = np.where((R["s"] == CUR) & (R["w0"] == w_last))[0]
    c_sum = rsum(mean["C"])
    tabs = {}
    for nm, v in (("rb_wr", rbwr["mean"]), ("wr_only", cand["mean"])):
        n_sum = rsum(v)
        top = idx[np.argsort(-np.abs(n_sum - c_sum)[idx], kind="stable")][:15]
        tabs[nm] = [{"player_id": rs[first[j]]["key"], "pos": str(R["pos"][j]), "graded_weeks": int(R["n"][j]),
                     "starter": bool(R["start"][j]), "control_sum": round(float(c_sum[j]), 2),
                     "new_sum": round(float(n_sum[j]), 2), "delta": round(float(n_sum[j] - c_sum[j]), 2),
                     "actual_sum": round(float(R["y"][j]), 1)} for j in top]
    out["moves_2026_last_origin"] = {
        "label": "FRAME DATA, NOT A BOARD: research rows at the latest 2026 origin in the frame; sums over the graded "
                 "weeks he played (w+2..w+5), mean basis, Blend before R1; ids are the frame's keys (no names in the frame)",
        "season": CUR, "origin_week": w_last, "player_origins": int(len(idx)), **tabs}

    # ---- registry results ------------------------------------------------------------------------------------------------
    def line(e, obj, tag="WR starters"):
        w = e[obj]
        st = w["starters"] or [0, None]
        return (f"{obj} MAE {e['mae'][obj][0]} -> {e['mae'][obj][1]}, {w['pct']:+.3f}% z {w['z']}, {w['wins_or_ties']} seasons, "
                f"2026 {w['seasons'][CUR]}, {tag} {st[0]:+.3f}% z {st[1]}; pick-right "
                f"{e['pick_right']['all']['gain_pts']:+.2f} pts z {e['pick_right']['all']['z']}")
    lm, ld = legs["mean"], legs["median"]
    summaries = {
        "flat_030_wr_mean": {
            "summary": "EXPLORATORY, POST-HOC (chosen after round 1; not a fresh sample). MEAN (decides): "
                       + line(res["mean"], "ros_sum") + " | " + line(res["mean"], "weekly") + " || MEDIAN (decides nothing): "
                       + line(res["median"], "weekly") + " | " + line(res["median"], "ros_sum"),
            "decision": out["decision"], "gates": "a-d passed: control exactly 0; RB and TE rows identical to the control; "
            "WR cells equal round 1's json exactly; round 1's RB+WR re-run equals its json exactly",
            "verdict": {"adopt": lm["verdict_adopt"], "path": lm["path"], "z": lm["pooled_z"], "z_2026": lm["z_2026"],
                        "wr_starters_z": lm["wr_starters_targeted"][1], "expected_realised_pct": lm["expected_realised_pct"],
                        "passes_registered_rule": passes}},
        "flat_030_wr_median": {
            "summary": "Post-hoc diagnostic, not wired: " + line(res["median"], "weekly") + " | " + line(res["median"], "ros_sum"),
            "rule_path_without_registry_gate": ld["rule_path_without_registry_gate"], "registry": ld["registry"],
            "wr_rows_z": ld["check3_wr_rows_z"], "same_checks_hold": ld["passes"]},
        "wr_vs_rbwr": {
            "summary": "WR-only against RB+WR, paired, + = WR-only better. MEDIAN: " + line(vs["median"], "weekly", "targeted")
                       + " | " + line(vs["median"], "ros_sum", "targeted") + " || MEAN: " + line(vs["mean"], "ros_sum", "targeted")
                       + " | " + line(vs["mean"], "weekly", "targeted"),
            "rb_rows": {b: vs[b]["cells"] for b in V}, "rb_rows_equal_minus_round1_rb_cell": True},
    }
    assert R1._snapshot() == before, "an input cache file changed during the run"
    if sys.argv[2:] == ["dry"]:                    # a look before recording: nothing is written
        print("DRY RUN: nothing recorded, nothing written")
    else:
        for nm, s in summaries.items():
            if reg.entry(IDEA, nm)["result"] is None:
                reg.record(IDEA, nm, s)
        OUT.write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps({"frame": out["frame"], "decision": out["decision"], "moves": mv, "wr_rows": out["wr_rows"],
                      "all_rows": out["all_rows"], "bye": cav, "horizon": out["by_horizon_weekly"],
                      "moves_2026_last_origin": out["moves_2026_last_origin"]}, indent=1, default=str))
    for nm, s in summaries.items():
        print(nm, "::", s["summary"])
    for b in V:
        print(b, "pick", res[b]["pick_right"], "\n vs", vs[b]["cells"], vs[b]["pick_right"]["all"])


if __name__ == "__main__":
    {"register": register, "run": run}[sys.argv[1]]()
