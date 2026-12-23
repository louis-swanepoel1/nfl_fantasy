"""Pre-registration for the NEXT_WEIGHT derivation (reports/derivation_protocol.md). Run once, before any score."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import protocol as P

REG = P.REGISTRY_DIR / "derive_next_weight.jsonl"
FRAME = ("Frame: research_later_weeks.build rows, origins 2021-26 weeks 2..15, RB/WR/TE, own_model (not the Blend) "
         "fitted before the origin; N = own_model on next week's game, neutral = later_weeks.neutral_row; graded "
         "weeks w0+2..w0+5 he played for the same team. Control: NEXT_WEIGHT 0.5 (scores 0). ")
SPECS = [
    ("next_weight", "one_weight_nested", True,
     FRAME + "PRIMARY. One weight for every position and horizon. Grid -0.20..1.20 step 0.05 (0..1 is the legal "
     "range; outside only shows the curve falls). Selection rule: plateau centre = median of grid values whose "
     "pooled weekly MAE is within 1 SE (paired vs the best, clustered by target team-game) of the best, clipped "
     "to 0..1. Scored nested walk-forward: each season at the plateau centre of the seasons before it (2021 at "
     "the control). Verdict protocol.verdict, sound path, on weekly MAE h2-5 vs the control; targeted rows = "
     "starters (top 24 RB/WR, top 12 TE by served value at the origin). Proposed live value = plateau centre on "
     "2021-26. Also reported: ROS-sum MAE (sum of graded weeks h2-5 per player-origin, clustered team-season) and "
     "pick-right on same-position, same-origin pairs whose control values are within 10%."),
    ("next_weight", "decay_by_horizon", False,
     FRAME + "A weight per horizon cell (w+2, w+3, w+4 and later), each the nested plateau centre of its cell."),
    ("next_weight", "by_position", False,
     FRAME + "A weight per position (RB, WR, TE), each the nested plateau centre of its cell."),
    ("next_weight", "by_starter", False,
     FRAME + "A weight for starters and one for the rest, each the nested plateau centre of its cell."),
    ("next_weight", "stack_season_avg", False,
     FRAME + "Weights on (next week, neutral, his season average to the origin; the level when under 2 games) on "
     "a 0.05 simplex, one set for all cells, nested: each season at the lowest-MAE weights of the seasons before."),
    ("next_weight", "tri_direct", False,
     FRAME + "(next week + own_model on week w's estimated lines + neutral) / 3, the earlier 'tri'; no fit."),
    ("next_weight", "pooled_optimum_in_sample", False,
     FRAME + "The in-sample pooled optimum on 2021-26 with a team-season bootstrap interval; reported, never "
     "adoptable (in-sample)."),
]
if __name__ == "__main__":
    r = P.Registry(REG)
    for idea, var, prim, spec in SPECS:
        if r.entry(idea, var) is None:
            r.register(idea, var, spec, primary=prim)
    print(P.registry_table(REG)[:400])
