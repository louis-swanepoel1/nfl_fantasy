"""reports/qb_in_doubt_cut.json from the recorded scores and board.py's board counts; nothing re-scored.

    python3 scripts/dev/qbdoubt/mkjson.py [<repo> [<folder with board_flags.json>]]

Defaults: this repo; reports/qb_in_doubt_cut/board_flags.json (committed). A "round2" block already in the
output (written by hand in round 2) is carried over unchanged.
"""
import json, sys
from pathlib import Path
R = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[3]
S = Path(sys.argv[2]) if len(sys.argv) > 2 else R / "reports" / "qb_in_doubt_cut"
d = json.loads((R / "reports/registry/qb_in_doubt_cut.json").read_text())
b = json.loads((S / "board_flags.json").read_text())
v = d["variants"]
def head(k):
    x = v[k]; f = x["flags"]; a = f["all"]["2022-26"]; st = x["stability"]
    sl = f.get("starter_level", f.get("starter-level", {})).get("2022-26") if isinstance(f, dict) else None
    return {"cut": x.get("cut") or x.get("cuts_by_season") or x.get("cuts"), "flags_2022_26": a["flagged"],
            "flagged_sat_pct": a["flagged_sat_pct"], "unflagged_sat_pct": a["unflagged_sat_pct"],
            "flags_per_sit_caught": a["flags_per_sit_caught"], "sits_caught_pct": a["sits_caught_pct"],
            "starter_level_2022_26": sl,
            "J_gain_total_2022_26": x["J"]["pooled_bootstrap"]["total"], "sound_path_z": x["sound_path_z"],
            "sound_path_ok": x["sound_path_ok"], "verdict_adopt": x["verdict"]["adopt"], "verdict_path": x["verdict"]["path"],
            "J_per_season": {s: {"total": r["total"], "z": r["z"]} for s, r in x["J"]["per_season"].items()},
            "flip_pct": st["flip_pct"], "flip_pct_2022_26": st["flip_pct_2022_26"],
            "flagged_pct_range_2022_26": st.get("flagged_pct_range_2022_26"), "flagged_by_season_starter_level": st["flagged_by_season"],
            "counterfactual_2022_26": x["counterfactual_2022_26"], "auto_sub": d["auto_sub_leg"]["variants"][k]}
keys = [k for k in v if k not in ("slight_read", "cells")]
print({k: list(v[k]["flags"].keys())[:4] for k in keys[:1]})
out = {"idea": d["idea"], "primary": d["primary"], "bar": d["bar"], "source": "reports/registry/qb_in_doubt_cut.json (scores) and scripts/dev/qbdoubt/board.py (board counts); nothing re-scored",
       "frame": d["frame"], "points_unchanged": d["points_unchanged"],
       "proposed_value": d["readings"]["proposed_2021_25_pick"],
       "three_readings": {"nested_walk_forward": {s: r["cut"] for s, r in d["readings"]["nested_walk_forward"].items()},
                          "nested_runs": {s: r.get("run") for s, r in d["readings"]["nested_walk_forward"].items()},
                          "proposed_2021_25_pick": d["readings"]["proposed_2021_25_pick"],
                          "pooled_2021_26": {k: d["readings"]["pooled_2021_26"][k] for k in ("optimum", "run", "J_optimum", "J_control", "interval_95", "interval_68", "share_boot_pick_at_or_over_0.95", "plateau", "plateau_centre", "z_optimum_vs_control", "control_in_plateau")},
                          "plateau_centre": d["readings"]["plateau_centre"]},
       "verdict": d["adoption"], "auto_sub_events": d["auto_sub_leg"]["events"], "auto_sub_thin_rule": d["auto_sub_leg"]["thin_rule"],
       "variants": {k: head(k) for k in keys},
       "healthy_base": {k: v["healthy_base"][k] for k in ("cuts_by_season", "pick_2021_25", "bar_by_season", "base_rows_2021_25")},
       "bar_sensitivity": {k: {x: v[k][x] for x in ("cuts_by_season", "pick_2021_25", "pooled_2021_26")} for k in ("bar_sensitivity@0.03", "bar_sensitivity@0.10")},
       "mapped_calib_implied_served_cuts": v["mapped_calib"]["implied_served_cuts"],
       "slight_read": {k: v["slight_read"][k] for k in ("cut", "flagged", "bands", "questionable", "questionable_starter_level", "availcuts_rule_pick", "slight_at_0.10", "disagrees_with_0.10")},
       "cells": v["cells"],
       "wired": {"switch": "derived_r6 QB_IN_DOUBT_P", "value": d["readings"]["proposed_2021_25_pick"], "on": b["switch_on_in_file"], "commits": ["8347c286", "abc03d4e"], "tests": "tests/test_qb_in_doubt.py"},
       "board": {k: b[k] for k in ("season", "week", "built_utc", "ledger_file", "options", "qbs_with_a_chance", "unlisted_can_differ", "kicked_off", "totals", "changes_vs_keep_095", "hair_trigger", "cross_check_wired_cut")},
       "board_per_roster": {g: {k: p[k] for k in ("qbs", "unlisted_can_differ", "kicked_off", "asterisks", "slight", "names")} for g, p in b["per_roster"].items()}}
out["board"]["built_sast"] = "24 Dec 2026 09:24 SAST"
_prev = R / "reports/qb_in_doubt_cut.json"  # round 2's block is written by hand (re-run, comparison, gate): kept as is
if _prev.exists() and "round2" in json.loads(_prev.read_text()):
    out["round2"] = json.loads(_prev.read_text())["round2"]
(R / "reports/qb_in_doubt_cut.json").write_text(json.dumps(out, indent=1) + "\n")
for k in keys: h = out["variants"][k]; print(k, h["flags_2022_26"], h["flagged_sat_pct"], h["unflagged_sat_pct"], h["flags_per_sit_caught"], h["sits_caught_pct"], h["starter_level_2022_26"], h["J_gain_total_2022_26"], h["flip_pct"], h["flip_pct_2022_26"], h["flagged_pct_range_2022_26"], h["counterfactual_2022_26"])
