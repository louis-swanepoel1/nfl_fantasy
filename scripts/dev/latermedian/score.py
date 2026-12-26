"""Later weeks on the median basis: score the pre-registered primary and record it (offline research).

    python3 scripts/dev/latermedian/score.py

Registry: reports/registry/later_median.jsonl, idea "later_median", primary "median_flat_030_rbwr" (registered
before this script existed; this script registers nothing). Output: reports/later_median.json, five registry results.

Where the numbers come from. NO RE-WALK: no model is run. The record is the saved table of round 1,
reports/later_weeks_r1_flat.json (variants.flat_030_rbwr.median, position_cells_leg_loss.median). That file keeps
each season as [percent, z] only; protocol.verdict needs gain, SE and rows per season. So:
  * "frame" source (numpy and the saved frame rows in the basecheap worktree's .cache, read only): the same paired
    comparisons are recomputed from the saved rows with round 1's own helpers, and must match the saved table;
  * "saved" source (no numpy or no inputs): each season is rebuilt from the saved [percent, z] in percent units
    (gain = percent, SE = percent / z, MAE 100), which carries the saved table's rounding.
Either way check 4 compares with the numbers recorded at registration. Running twice appends no second result.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parents[1]
ROOT = SCRIPTS.parent
sys.path[:0] = [str(SCRIPTS)]
import protocol as P  # noqa: E402

REG = P.REGISTRY_DIR / "later_median.jsonl"
SAVED = ROOT / "reports" / "later_weeks_r1_flat.json"
OUT = ROOT / "reports" / "later_median.json"
IDEA, PRIMARY = "later_median", "median_flat_030_rbwr"
DIAGS = ("median_rb_cell", "median_wr_cell", "median_ros_sum", "future_same_lean_only_held")
RECORDED = {"weekly_pct": 0.32, "weekly_z": 6.0, "pick_right_pts": 2.29}      # the registration's check 4
SOUND = ("own_model's next-week and neutral-game numbers are real, point-in-time numbers every build already holds; "
         "this week's served RB/WR number and the later weeks' mean basis already carry a flat 0.30 Base share; the "
         "same share on the later weeks' median basis is one rule for one quantity, with nothing fitted")
HONEST = ("Not a fresh sample: every figure was seen on 24-26 Dec 2026 before the registration. The only fresh "
          "evidence is weeks graded after switch-on, first in 2027.")
# The other frame's diagnostic, as recorded on branch claude/future-same-model (reports/future_same_model.md,
# registry table row lean_only_held). Read, never re-run.
FUTURE_SAME = {
    "source": "claude/future-same-model:reports/future_same_model.md, variant lean_only_held (read, not re-run)",
    "frame": "72,151 player-weeks 2021-26, weeks +1..+5 (a different frame from the primary's)",
    "n": 72151, "weekly_pct": 0.269, "weekly_z": 6.24,
    "seasons": {"2021": [0.22, 1.78], "2022": [0.43, 4.21], "2023": [0.36, 3.47], "2024": [0.35, 3.53],
                "2025": [0.12, 1.33], "2026": [0.04, 0.4]},
    "starters": [0.148, 2.1], "pick_right_pts": 1.20, "pick_right_z": 6.99, "pick_right_pairs": 222759,
    "five_week_sum_pct": 0.0, "five_week_sum_z": 0.0,
}


def from_pct(pct, z, n):
    """A season rebuilt from the saved [percent, z]: percent units, MAE 100."""
    se = None if not z else abs(pct / z)
    return {"gain": pct, "se": se, "z": z, "n": n, "mae_a": 100.0, "mae_b": 100.0 - pct, "pct": pct / 100.0}


def saved_tables(d):
    """Per-season tables in percent units from the saved JSON (the fallback source)."""
    m = d["variants"]["flat_030_rbwr"]["median"]
    cells = d["position_cells_leg_loss"]["median"]
    T = {}
    for p in ("RB", "WR"):
        T[p] = {int(s): from_pct(*v) for s, v in cells[p]["by_season"].items()}
    # rows per season of the pooled table: not saved (TE's by season is missing); any positive count serves, the
    # pooled figure is the equal-weight one of protocol.pooled either way
    T["all"] = {int(s): from_pct(v[0], v[1], T["RB"][int(s)]["n"] + T["WR"][int(s)]["n"])
                for s, v in m["weekly"]["seasons"].items()}
    T["ros"] = {int(s): from_pct(v[0], v[1], 1) for s, v in m["ros_sum"]["seasons"].items()}
    st, rst = m["weekly"]["starters"], m["ros_sum"]["starters"]
    T["moved"] = dict(from_pct(st[0], st[1], st[2]))
    T["ros_moved"] = dict(from_pct(rst[0], rst[1], rst[2]))
    T["pick"] = {k: dict(v) for k, v in m["pick_right"].items()}
    T["pick_by_season"] = None
    T["mae"] = m["mae"]
    return T


def frame_tables():
    """The same comparisons from the saved frame rows (round 1's helpers; nothing written to any cache)."""
    import numpy as np
    sys.path[:0] = [str(SCRIPTS / "dev" / "r1flat")]
    import r1_flat as R1
    if not (R1.INPUT_CACHE / "tridirect" / "frame").is_dir():
        raise FileNotFoundError("saved frame rows not found")
    BC, BA = R1._paths()
    F, rs, R, med, mean, chk = BC.load()
    y, cl, sea, pos = F["y"], F["cl"], F["s"], F["pos"]
    C = med["C"]
    b = np.array([R1.SHARE[p] for p in pos])
    v = (1 - b) * C + b * med["B"]
    assert BA.cmp(y, C, C, cl)["gain"] == 0, "the control must score exactly 0"
    assert np.array_equal(v[pos == "TE"], C[pos == "TE"]), "TE must not move"
    k2 = len(R["y"])
    pc, pn = np.bincount(R["g"], weights=C, minlength=k2), np.bincount(R["g"], weights=v, minlength=k2)
    moved = F["start"] & np.isin(pos, ("RB", "WR"))
    rmoved = R["start"] & np.isin(R["pos"], ("RB", "WR"))
    T = {"all": BA.seasons_cmp(y, C, v, cl, sea), "moved": BA.cmp(y, C, v, cl, moved),
         "ros": BA.seasons_cmp(R["y"], pc, pn, R["cl"], R["s"]), "ros_moved": BA.cmp(R["y"], pc, pn, R["cl"], rmoved)}
    for p in ("RB", "WR"):
        T[p] = BA.seasons_cmp(y, C, v, cl, sea, pos == p)
        T[p + "_pooled"] = BA.cmp(y, C, v, cl, pos == p)
    T["all_pooled"] = BA.cmp(y, C, v, cl)
    T["ros_pooled"] = BA.cmp(R["y"], pc, pn, R["cl"])
    import recheck_run as RR
    T["pick"] = RR._pick(R, pn / R["n"], pc / R["n"])
    T["pick_by_season"] = _pick_seasons(np, R, pn / R["n"], pc / R["n"])
    T["mae"] = {"weekly": [round(T["all_pooled"]["mae_a"], 4), round(T["all_pooled"]["mae_b"], 4)]}
    T["rows"] = int(len(y))
    return T


def _pick_seasons(np, R, v, base):
    """recheck_run._pick's pairs and clustering (origin week), cut by season and position."""
    from collections import defaultdict
    og = defaultdict(list)
    for i in range(len(R["y"])):
        og[(int(R["s"][i]), int(R["w0"][i]), str(R["pos"][i]))].append(i)
    pa, pb, pw = [], [], []
    for (s, w0, _), ii in sorted(og.items()):
        ii = np.array(ii)
        cv = base[ii]
        a, b = np.triu_indices(len(ii), 1)
        hi = np.maximum(cv[a], cv[b])
        ok = (hi > 0) & (np.abs(cv[a] - cv[b]) <= 0.10 * hi)
        pa.append(ii[a[ok]]); pb.append(ii[b[ok]]); pw.append(np.full(int(ok.sum()), s * 100 + w0))
    pa, pb = np.concatenate(pa), np.concatenate(pb)
    pw = np.unique(np.concatenate(pw), return_inverse=True)[1]
    sy = np.sign(R["ybar"][pa] - R["ybar"][pb])

    def hits(x):
        sv = np.sign(x[pa] - x[pb])
        return np.where((sv == 0) | (sy == 0), 0.5, (sv == sy).astype(float))
    dd_all = hits(v) - hits(base)
    out = {}
    for nm, pm in (("all", np.ones(len(pa), bool)), ("RB", R["pos"][pa] == "RB"), ("WR", R["pos"][pa] == "WR")):
        out[nm] = {}
        for s in sorted(set(int(x) for x in R["s"])):
            m = pm & (R["s"][pa] == s)
            if not m.any():
                continue
            dd = dd_all[m]
            per = np.bincount(pw[m], weights=dd, minlength=pw.max() + 1)
            nw = int((np.bincount(pw[m], minlength=pw.max() + 1) > 0).sum())
            se = float(np.sqrt((per ** 2).sum() * nw / max(nw - 1, 1)) / m.sum())
            out[nm][s] = {"pairs": int(m.sum()), "gain_pts": round(100 * float(dd.mean()), 3),
                          "z": None if se == 0 else round(float(dd.mean() / se), 2)}
    return out


def rnd(x, k):
    return None if x is None else round(x, k)


def table(per, scale):
    """{season: [percent, z, rows]} for the report."""
    return {str(s): [rnd(scale * d["gain"] / d["mae_a"], 3), rnd(d["z"], 2), d["n"]] for s, d in sorted(per.items())}


def future_same_verified():
    """Is the recorded lean_only_held line still what the other branch's report says? None: branch not readable."""
    try:
        r = subprocess.run(["git", "show", "claude/future-same-model:reports/future_same_model.md"], capture_output=True,
                           text=True, timeout=30, cwd=ROOT)
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode != 0:
        return None
    return ("weekly MAE +0.269% z 6.24 (n 72151)" in r.stdout and "pick-right +1.20 pts z 6.99 (222759 pairs)" in r.stdout)


def main():
    saved = json.loads(SAVED.read_text())
    sm = saved["variants"]["flat_030_rbwr"]["median"]
    try:
        T, source = frame_tables(), "frame"
    except (ImportError, FileNotFoundError, OSError) as e:
        T, source = saved_tables(saved), "saved"
        print("saved frame rows not used:", type(e).__name__, e)
    scale = 100.0
    reg = P.Registry(REG)
    assert reg.primary(IDEA) == PRIMARY, "the registered primary is not the one this script scores"
    for dg in DIAGS:
        assert reg.entry(IDEA, dg) is not None and reg.entry(IDEA, dg)["primary"] is False, dg

    v = P.verdict(T["all"], T["moved"], SOUND, registry_entry=reg.entry(IDEA, PRIMARY))
    p = v["pooled"]
    # THE pooled figure is protocol.verdict's: seasons weighted equally (the saved table's "pct"/"z" and the
    # registration's +0.32%, z 6.0 are this one). The row-pooled comparison (every player-week one weight, so 2026's
    # short season counts less) is shown beside it and decides nothing.
    if source == "frame":
        pooled_pct, pooled_z = rnd(100 * p["pct"], 3), p["z"]
        row_pct, row_z = rnd(100 * T["all_pooled"]["pct"], 3), rnd(T["all_pooled"]["z"], 2)
    else:                       # seasons rebuilt from rounded percents: the saved pooled line is the figure
        pooled_pct, pooled_z, row_pct, row_z = sm["weekly"]["pct"], sm["weekly"]["z"], None, None
    blocks = P.season_check(T["all"])
    cell_blocks = {pos: P.season_check(T[pos]) for pos in ("RB", "WR")}
    pick = T["pick"]["all"]

    c1 = bool(v["adopt"]) and not blocks
    c2 = not cell_blocks["RB"] and not cell_blocks["WR"]
    c3 = pick["z"] is not None and pick["z"] >= P.SOUND_Z
    rep = {"weekly_pct": [pooled_pct, RECORDED["weekly_pct"], round(pooled_pct, 2) == RECORDED["weekly_pct"]],
           "weekly_z": [pooled_z, RECORDED["weekly_z"], round(pooled_z, 1) == RECORDED["weekly_z"]],
           "pick_right_pts": [pick["gain_pts"], RECORDED["pick_right_pts"],
                              round(pick["gain_pts"], 2) == RECORDED["pick_right_pts"]]}
    if source == "frame":       # the recomputed tables must also be the saved ones
        same = {str(s): [round(100 * d["pct"], 2), d["z"]] for s, d in T["all"].items()}
        want = {s: [x[0], x[1]] for s, x in sm["weekly"]["seasons"].items()}
        rep["seasons_match_saved"] = [None, None, all(same[s][0] == want[s][0] and abs(same[s][1] - want[s][1]) < 1e-9
                                                      for s in want) and set(same) == set(want)]
        rep["pooled_matches_saved"] = [[pooled_pct, pooled_z], [sm["weekly"]["pct"], sm["weekly"]["z"]],
                                       round(pooled_pct, 2) == sm["weekly"]["pct"] and pooled_z == sm["weekly"]["z"]]
        rep["pick_right_matches_saved"] = [None, None, T["pick"] == sm["pick_right"]]
        rep["rows"] = [T["rows"], 55658, T["rows"] == 55658]
    c4 = all(x[2] for x in rep.values())
    checks = {
        "1_verdict_passes_a_path_and_no_season_below_-2": c1,
        "2_no_RB_or_WR_season_below_-2": c2,
        "3_pick_right_pooled_z_at_least_-1": bool(c3),
        "4_numbers_reproduce_the_recorded_ones": c4,
    }
    decision = "switch on" if all(checks.values()) else "stop"

    seasons = table(T["all"], scale)
    cells = {pos: {"by_season": table(T[pos], scale), "season_check": cell_blocks[pos],
                   "pooled": saved["position_cells_leg_loss"]["median"][pos]["pooled"],
                   "starters": saved["position_cells_leg_loss"]["median"][pos]["starters"],
                   "pick_right": T["pick"][pos],
                   "pick_right_by_season": None if not T["pick_by_season"] else
                   {str(s): x for s, x in T["pick_by_season"][pos].items()}} for pos in ("RB", "WR")}
    out = {
        "idea": IDEA, "primary": PRIMARY, "registry": str(REG.relative_to(ROOT)),
        "source": {"record": str(SAVED.relative_to(ROOT)), "per_season_tables": source, "re_walk": False,
                   "note": ("no model run; per-season gain, SE and rows recomputed from the saved frame rows and matched "
                            "to the saved table" if source == "frame" else
                            "no model run; seasons rebuilt from the saved [percent, z] in percent units")},
        "honesty": HONEST,
        "frame": {"rows": 55658, "player_origins": 20228, "seasons": "2021-26, origins weeks 3..15, graded w0+2..w0+5"},
        "lead": {
            "miss_size_weekly_mae": {"control": T["mae"]["weekly"][0], "candidate": T["mae"]["weekly"][1],
                                     "pooled_pct": pooled_pct, "pooled_z": pooled_z,
                                     "pooled_is": "protocol.pooled: the six seasons weighted equally",
                                     "row_pooled_pct": row_pct, "row_pooled_z": row_z,
                                     "by_season_pct_z_rows": seasons,
                                     "moved_starters_pct_z_rows": [rnd(scale * T["moved"]["gain"] / T["moved"]["mae_a"], 3),
                                                                   rnd(T["moved"]["z"], 2), T["moved"]["n"]]},
            "pick_right_close_pairs": {"all": pick, "starter_pairs": T["pick"].get("starter_pairs"),
                                       "by_season": None if not T["pick_by_season"] else
                                       {str(s): x for s, x in T["pick_by_season"]["all"].items()}},
        },
        "verdict": {"adopt": v["adopt"], "path": v["path"], "verdict": v["verdict"], "rule": v["rule"],
                    "wins_or_ties": v["wins_or_ties"], "seasons_needed": v["seasons_needed"],
                    "season_block": v["season_block"], "guard": v["guard"], "season_guard": v["season_guard"],
                    "two_se": v["two_se"], "small_win": v["small_win"], "sound_reasons": v["reasons"],
                    "registry": v["registry"], "expected_realised_pct": rnd(100 * (v["expected_realised"] or 0), 4),
                    "sound_sentence": SOUND},
        "season_check": {"pooled": blocks, "RB": cell_blocks["RB"], "WR": cell_blocks["WR"]},
        "cells": cells,
        "ros_sum": {"pooled_pct": sm["ros_sum"]["pct"], "pooled_z": sm["ros_sum"]["z"], "n": sm["ros_sum"]["n"],
                    "by_season_pct_z_rows": table(T["ros"], scale), "season_check": P.season_check(T["ros"]),
                    "moved_starters": sm["ros_sum"]["starters"]},
        "future_same_lean_only_held": dict(FUTURE_SAME, matches_branch_report=future_same_verified()),
        "checks": checks, "check4_detail": rep, "decision": decision,
        "switch_turned_on": False,
    }
    OUT.write_text(json.dumps(out, indent=1, sort_keys=True, default=str) + "\n")

    results = {
        PRIMARY: {"summary": (f"weekly MAE {pooled_pct:+.2f}% z {pooled_z} (n 55658; row-pooled {row_pct}% z {row_z}); "
                              "seasons " + ", ".join(f"{s} {x[0]:+.2f}% z {x[1]}" for s, x in seasons.items())
                              + f"; moved starters {out['lead']['miss_size_weekly_mae']['moved_starters_pct_z_rows']}; "
                              f"pick-right {pick['gain_pts']:+.2f} pts z {pick['z']} ({pick['pairs']} pairs); path {v['path']}; "
                              f"checks {list(checks.values())}; decision {decision}; source {source}, no re-walk"),
                  "verdict": out["verdict"], "checks": checks, "decision": decision, "seasons": seasons,
                  "pick_right": pick, "source": out["source"]},
        "median_rb_cell": {"summary": f"RB weekly pooled {cells['RB']['pooled']}; seasons {cells['RB']['by_season']}; "
                                      f"pick-right {cells['RB']['pick_right']}; seasons below -2: {cell_blocks['RB']}",
                           "cell": cells["RB"]},
        "median_wr_cell": {"summary": f"WR weekly pooled {cells['WR']['pooled']}; seasons {cells['WR']['by_season']}; "
                                      f"pick-right {cells['WR']['pick_right']}; seasons below -2: {cell_blocks['WR']}",
                           "cell": cells["WR"]},
        "median_ros_sum": {"summary": f"ROS sum {sm['ros_sum']['pct']:+.2f}% z {sm['ros_sum']['z']} (n {sm['ros_sum']['n']}); "
                                      f"seasons {out['ros_sum']['by_season_pct_z_rows']}; decides nothing",
                           "ros_sum": out["ros_sum"]},
        "future_same_lean_only_held": {"summary": "weekly MAE +0.27% z 6.24 (n 72151); close calls +1.20 pts z 6.99 "
                                                  "(222759 pairs); read from the other branch, not re-run; decides nothing",
                                       "recorded": out["future_same_lean_only_held"]},
    }
    wrote = 0
    for var, res in results.items():
        if reg.entry(IDEA, var)["result"] is None:          # a second run appends nothing
            reg.record(IDEA, var, json.loads(json.dumps(res, default=str)))
            wrote += 1

    print(f"source: saved table {SAVED.name}; per-season tables from the {source}; NO RE-WALK (no model run)")
    print(f"miss size: weekly MAE {T['mae']['weekly'][0]} -> {T['mae']['weekly'][1]}, {pooled_pct:+.2f}% z {pooled_z} "
          f"(seasons weighted equally; row-pooled {row_pct}% z {row_z})")
    print(f"pick-right on close pairs: {pick['gain_pts']:+.2f} points, z {pick['z']}, {pick['pairs']} pairs")
    for s, x in seasons.items():
        print(f"  {s}: {x[0]:+.2f}% z {x[1]:+.2f} n {x[2]}   RB {cells['RB']['by_season'][s][:2]}   WR {cells['WR']['by_season'][s][:2]}")
    print(f"verdict: {v['verdict']}, path {v['path']}, wins or ties {v['wins_or_ties']} of 6, registry {v['registry']}")
    for k, ok in checks.items():
        print(f"check {k}: {'PASS' if ok else 'FAIL'}")
    print("check 4 detail:", {k: x for k, x in rep.items()})
    print(f"registry results written this run: {wrote}")
    print("DECISION:", decision.upper())
    return 0


if __name__ == "__main__":
    sys.exit(main())
