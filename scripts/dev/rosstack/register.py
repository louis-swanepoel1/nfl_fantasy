"""Pre-registration for the rest-of-season stack (reports/derive_ros_stack.md; reports/derivation_protocol.md).
Run once, before any score: python scripts/dev/rosstack/register.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import protocol as P

REG = P.REGISTRY_DIR / "derive_ros_stack.jsonl"
FRAME = (
    "Frame: research_later_weeks.build rows (.cache/research_later_weeks_rows.json.gz, built 23 Dec 2026), origins "
    "2021-26 weeks 2..15, RB/WR/TE, own_model (not the Blend) fitted before the origin. Members: N = own_model on next "
    "week's game (the level L on his bye), neutral = own_model on later_weeks.neutral_row, S = his season average. "
    "SEASON AVERAGE, point-in-time: the mean of his league-scoring points over the games of weeks 1..w0-1 of this "
    "season in which he played (the frame's `savg`: rows with a stat line marked played, any team). The origin "
    "week's own game is never in it. A bye or a missed game is neither a zero nor a game: it is left out. Under 2 "
    "such games the level L stands in for S. Graded: weeks w0+2..w0+5 he played for the same team. UNIT of the "
    "objective: one row per player-origin, the sum of his graded weeks against (number of graded weeks) x value; "
    "paired SEs clustered by team-season. Control: 0.5 N + 0.5 neutral (scores 0). Starters: top 24 RB/WR, top 12 "
    "TE by L among the frame's players at that origin. ")
GRID = ("Grid: weights (a on N, b on neutral, c on S) summing to 1, a and c from -0.20 to 1.20 in steps of 0.025 "
        "(half the 0.05 step, everywhere), b = 1 - a - c kept within -0.20..1.20; the legal region is all three >= 0, "
        "outside only shows the surface falls. Selection rule: plateau = every grid point whose ROS-sum loss is within "
        "1 SE (paired against the best point, clustered by team-season) of the best; the value = the coordinate-wise "
        "mean of the plateau's points, negative weights set to 0 and the three rescaled to sum to 1. ")
SPECS = [
    ("ros_stack", "stack3_nested", True,
     FRAME + GRID + "PRIMARY. One weight triple for every position and horizon. Scored nested walk-forward: each "
     "season at the plateau value of the seasons before it (2021 at the control). OBJECTIVE AND VERDICT: ROS-sum MAE, "
     "protocol.verdict sound path (pooled, 2026 and targeted rows z all >= -1), targeted rows = starters' "
     "player-origins. Proposed live weights = the rule on 2021-26. Also reported, not deciding: weekly MAE h2-5 "
     "(clustered by team-game), and pick-right on same-position, same-origin pairs whose control values are within "
     "10% (hit = the higher value had more points per graded week; SE by origin week), all pairs and starter pairs."),
    ("ros_stack", "argmin_nested", False,
     FRAME + GRID + "The same, at the lowest-loss legal grid point of the seasons before instead of the plateau value."),
    ("ros_stack", "weekly_objective", False,
     FRAME + GRID + "The same rule with the weights chosen on weekly MAE (clustered by team-game) instead of the ROS sum."),
    ("ros_stack", "by_position", False,
     FRAME + GRID + "A triple per position (RB, WR, TE), each the nested plateau value of its own rows."),
    ("ros_stack", "by_starter", False,
     FRAME + GRID + "A triple for starters and one for the rest, each the nested plateau value of its own rows."),
    ("ros_stack", "shrink_pos_mean", False,
     FRAME + GRID + "WHY-TEST (is S only a shrink toward the mean?). The same rule with S replaced by the mean of L "
     "over the frame's players of his position at that origin: a pure shrink, no information about him."),
    ("ros_stack", "scaled_control", False,
     FRAME + "WHY-TEST (is the gain a level correction, the served median against a sum?). k x control, k on a grid "
     "0.80..1.30 step 0.01, nested plateau centre (median of the k within 1 SE of the best) on the ROS sum."),
    ("ros_stack", "live_source", False,
     FRAME + GRID + "The primary's rule with S read from what a live build holds: own_model's om_ppg on the origin "
     "row (nflverse stat lines, league scoring at RB/WR and PPR at TE, games before the origin) when om_g >= 2, "
     "else L. Shows whether the live source gives the frame's gain."),
    ("ros_stack", "in_sample_2021_26", False,
     FRAME + GRID + "The plateau value on 2021-26 scored on 2021-26; reported, never adoptable (in-sample)."),
    ("ros_stack_cells", "nonstarters_only", True,
     FRAME + GRID + "SECOND IDEA, registered before any score because the earlier diagnostic (derive_next_weight.md) "
     "was level-to-worse for starters. PRIMARY of this idea. The stack for non-starters only: non-starters take the "
     "nested plateau value fitted on non-starters' rows of the seasons before, starters stay at the control. Same "
     "objective and verdict as ros_stack/stack3_nested; targeted rows = non-starters (starters score exactly 0). "
     "ORDER OF PRECEDENCE: if ros_stack/stack3_nested passes it is the proposal; this one is proposed only if that "
     "fails on the starters bar, or if it beats it on the ROS sum by more than 2 SE of the paired difference."),
    ("ros_stack_cells", "rb_te_only", False,
     FRAME + GRID + "The stack for RB and TE only (the positions the earlier diagnostic gained at), WR at the control; "
     "one triple fitted on RB and TE rows of the seasons before."),
]
if __name__ == "__main__":
    r = P.Registry(REG)
    for idea, var, prim, spec in SPECS:
        if r.entry(idea, var) is None:
            r.register(idea, var, spec, primary=prim)
    print(len(SPECS), "registered ->", REG)
