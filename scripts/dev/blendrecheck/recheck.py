"""Re-check of later_weeks.DERIVED_NEXT and DERIVED_STACK on the Blend's values (reports/later_weeks_blend_recheck.md).

    python scripts/dev/blendrecheck/recheck.py register     # before any score
    python scripts/dev/blendrecheck/recheck.py frame        # .cache frame files from frame.py's numbers
    python scripts/dev/blendrecheck/recheck.py next         # reports/later_weeks_blend_next*.json
    python scripts/dev/blendrecheck/recheck.py stack        # reports/later_weeks_blend_stack*.json

The original scripts (scripts/dev/nextw, scripts/dev/rosstack) are run unchanged on the Blend frame: this module
points their registry and output files at the re-check's own and adds the fixed-value tests. Offline, numpy.
"""
from __future__ import annotations

import gzip
import importlib.util
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parents[1]
ROOT = SCRIPTS.parent
sys.path[:0] = [str(SCRIPTS), str(SCRIPTS / "dev" / "nextw")]
import protocol as P  # noqa: E402

REG = P.REGISTRY_DIR / "later_weeks_blend_recheck.jsonl"
CACHE = ROOT / ".cache"
VALS = CACHE / "blend_recheck"
SRC = Path("/home/user/nfl_fantasy/.claude/worktrees/nextw/.cache")      # the own_model frame (read only)
REPORTS = ROOT / "reports"
NEXT_W = {"RB": 0.625, "WR": 0.625, "TE": 0.10}        # later_weeks.DERIVED_WEIGHTS as registered for this re-check
STACK_W = (0.335, 0.515, 0.15)                         # later_weeks.STACK_WEIGHTS as registered
FRAME = (
    "BLEND RE-CHECK (owner, 23 Dec 2026: 'Re-check on Blend, then on'; 'Re-check on Blend with the TE weight'). Frame: "
    "the own_model frame's player-origins and graded weeks (research_later_weeks rows, origins 2021-26 weeks 2..15, "
    "RB/WR/TE, weeks w0+2..w0+5 played for the same team, the same actuals and season average) with the level L, "
    "next week N and the neutral game replaced by the Blend's point-in-time numbers (scripts/dev/blendrecheck/"
    "frame.py): the export refitted as of each origin (train_blend.fit on the v19 matrices and walk-forward files: "
    "every member and recipe on graded rows before the origin week) and scored through blend_live.healthy. N = "
    "recipe 'later' with the line lean on week w0's row with week w0+1's game (store columns from "
    "fs_live.next_week_rows on facts cut at w0, legacy columns re-gamed); neutral = recipe 'later' on "
    "fs_live.neutral of week w0's row; L = recipe 'this_week' on week w0's row. The champion member is the export's "
    "own. Without a next-week row (his bye, or none built) L stands in for N, as later_value does live. A "
    "player-origin without a Blend neutral number or level is dropped and counted. MEDIAN basis = the shifted "
    "blend (served); MEAN basis = unshifted + champion mean - champion median, floored at 0 (the board's mean_pts). "
    "Starters: top 24 RB/WR, top 12 TE by the Blend's L among the frame's players at the origin. ")
FIXED = ("No value is fitted on this frame: the weights are the ones derived on the own_model frame (the same "
         "player-weeks and actuals, so this is a transfer test, not a fresh sample). ")
SPECS = [
    # ---- NEXT ----------------------------------------------------------------------------------------------------
    ("next_blend_fixed", "derived_fixed", True,
     FRAME + FIXED + "PRIMARY: does DERIVED_NEXT hold. Median basis. later week = w x N + (1 - w) x neutral with "
     "w = RB 0.625, WR 0.625, TE 0.10 against the control 0.5 everywhere. Objective and path as the original: weekly "
     "MAE h2-5, paired, clustered by target team-game, protocol.verdict sound path (pooled, 2026 and starters z all "
     ">= -1). Also reported, not deciding: the TE, RB and WR rows, ROS-sum MAE (per player-origin, clustered by "
     "team-season), pick-right on same-position same-origin pairs whose control values are within 10%. DECISION "
     "RULE, fixed now: 'holds' = this variant passes. The values MOVE only if next_weight_cells/cell_rule_nested "
     "passes the sound path on this frame and its 2021-26 values differ from the registered ones by 0.05 or more at "
     "a position; DERIVED_WEIGHTS then become that rule's 2021-26 values on this frame. If neither passes: stays "
     "off, not recommended."),
    ("next_blend_fixed", "te_only_fixed", False,
     FRAME + FIXED + "TE 0.10, RB and WR at the control: the TE cell alone (TE rows are the whole effect)."),
    ("next_blend_fixed", "rbwr_only_fixed", False,
     FRAME + FIXED + "RB and WR 0.625, TE at the control."),
    ("next_weight", "one_weight_nested", True,
     FRAME + "The original primary re-run unchanged on this frame (scripts/dev/nextw/derive.py: one weight, grid "
     "-0.20..1.20 step 0.05, nested plateau centre, weekly MAE, sound path, targeted starters)."),
    ("next_weight", "decay_by_horizon", False, FRAME + "As the original, on this frame."),
    ("next_weight", "by_position", False, FRAME + "As the original, on this frame."),
    ("next_weight", "by_starter", False, FRAME + "As the original, on this frame."),
    ("next_weight", "stack_season_avg", False, FRAME + "As the original, on this frame (median basis)."),
    ("next_weight", "tri_direct", False,
     FRAME + "As the original; its third member is still own_model on week w's estimated lines (no Blend number "
     "exists for it), so it is a mixed-basis curiosity here."),
    ("next_weight", "pooled_optimum_in_sample", False, FRAME + "As the original, on this frame; in sample."),
    ("next_weight_cells", "cell_rule_nested", True,
     FRAME + "PRIMARY of this idea: do the derived values MOVE. The original round-2 rule re-run unchanged on this "
     "frame (scripts/dev/nextw/derive2.py): walk-forward, a position takes its own plateau centre only if its "
     "optimum differs from the pooled one by more than 2 SE (400 team-season draws, seed 20261223), the others share "
     "the centre of the rows left; weekly MAE vs 0.5, sound path, targeted starters. See next_blend_fixed/"
     "derived_fixed for the decision rule."),
    ("next_weight_cells", "split_only_rest_at_control", False, FRAME + "As the original, on this frame."),
    # ---- STACK ---------------------------------------------------------------------------------------------------
    ("stack_blend_fixed", "stack_fixed", True,
     FRAME + FIXED + "PRIMARY: does DERIVED_STACK hold. MEAN basis. later week = 0.335 N + 0.515 neutral + 0.15 S "
     "(S = his season average over this season's games before the origin, the mean level when under 2 games) "
     "against the control 0.5 N + 0.5 neutral. Objective and path as the original: ROS-sum MAE (one row per "
     "player-origin: the sum of his graded weeks against graded weeks x value; clustered by team-season), "
     "protocol.verdict sound path, targeted rows = starters. Also reported: weekly MAE, position and starter cells, "
     "pick-right on pairs whose control values are within 10%. DECISION RULE, fixed now: 'holds' = this variant "
     "passes. The weights MOVE only if ros_stack_mean/stack3_mean_nested passes the sound path on this frame and "
     "its 2021-26 plateau value differs from the registered one by 0.025 or more on a weight; STACK_WEIGHTS then "
     "become that value rounded to 0.005. If neither passes: stays off, not recommended."),
    ("stack_blend_fixed", "stack_fixed_vs_next_on", False,
     FRAME + FIXED + "'With the TE weight' (1): the same stack against the board with DERIVED_NEXT on (control = "
     "w_pos x N + (1 - w_pos) x neutral on the mean basis, w = 0.625 / 0.625 / 0.10): what switching the stack on "
     "adds once the next-week weight is on. With both on, a stacked (mean-basis) week reads the stack's own split."),
    ("stack_blend_fixed", "stack_on_next_split", False,
     FRAME + FIXED + "'With the TE weight' (2): the season average laid on the position's own split: 0.85 x "
     "(w_pos x N + (1 - w_pos) x neutral) + 0.15 x S, against 0.5 / 0.5 and against stack_fixed (paired)."),
    ("stack_blend_fixed", "by_position_nested", False,
     FRAME + "A triple per position, each the nested plateau value of its own rows (the original grid and rule): "
     "whether TE wants its own triple on this frame."),
    ("ros_stack_mean", "stack3_mean_nested", True,
     FRAME + "PRIMARY of this idea: do the stack's weights MOVE. The original round-3 primary re-run unchanged on "
     "this frame's mean basis (scripts/dev/rosstack/derive3.py: weights a, b, c summing to 1 on the 0.025 grid, "
     "plateau value, nested walk-forward, ROS-sum MAE, sound path, targeted starters). See stack_blend_fixed/"
     "stack_fixed for the decision rule."),
    ("ros_stack_mean", "mean_control_vs_served", False, FRAME + "As the original: the mean control against the median control."),
    ("ros_stack_mean", "round1_weights_on_mean", False, FRAME + "As the original: the median frame's plateau value on the mean members."),
    ("ros_stack_mean", "nonstarters_only_mean", False, FRAME + "As the original, on this frame."),
    ("ros_stack_mean", "live_source_mean", False, FRAME + "As the original (S from own_model's om_ppg), on this frame."),
    ("ros_stack_mean", "in_sample_mean", False, FRAME + "As the original, on this frame; in sample."),
]


def register():
    r = P.Registry(REG)
    for idea, var, prim, spec in SPECS:
        if r.entry(idea, var) is None:
            r.register(idea, var, spec, primary=prim)
    print(len(SPECS), "registered ->", REG)


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "register":
        register()
    else:
        import recheck_run
        getattr(recheck_run, cmd)()
