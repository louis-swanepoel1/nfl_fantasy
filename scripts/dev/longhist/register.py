"""Longer history (owner, 25 Dec 2026): the pre-registration, written by the project manager BEFORE any
row was rebuilt for scoring, any walk run or any score read. Standard library only.

    python3 scripts/dev/longhist/register.py      # once; a second run raises (already registered)

One idea, one primary; every other variant is a diagnostic (reported, never adoptable). Workers record
results with protocol.Registry(REG).record(IDEA, variant, result) and never add a primary.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import protocol as P  # noqa: E402

REG = P.REGISTRY_DIR / "longer_history.jsonl"
IDEA = "longer_history"
PRIMARY = "wide_equal_pooled_only"

FRAME = (
    "FRAME (fixed now). Model: Base (own_model), walked week by week as own_model_eval.walk, each week fitted only "
    "on earlier weeks; paired on identical graded rows, SEs clustered by team-game; seasons pooled with EQUAL "
    "weights (owner, 25 Dec: 'Keep seasons equal'). Scored seasons: QB, K, DEF 2013-2026 (14); RB, WR, TE "
    "2019-2026 (8). Training rows: seasons 2021-26 are scored exactly as today (training rows from 2020, today's "
    "packs), so their per-season numbers must equal the six-season harness to the last digit; a season before "
    "2021 is fitted on every earlier built season from F (QB/K/DEF F = 2012; RB/WR/TE F = 2018, no constant fill "
    "of the three PFR inputs) with model.ramp_share's six-season cut lifted; 2020 is scored on rows rebuilt with "
    "history reaching back (not as a warm-up season). Rows 2012-2019 (and the rebuilt 2020) come from a script in "
    "scripts/dev/longhist/ that calls scripts/dev/seasonwt/build_rows.py's row code, never hand-copied. Graded "
    "row: today's rule (played, actual known, level 3+) with the Sleeper term absent where no Sleeper projection "
    "exists (before 2020); the population change is reported on 2021-26. Season rule ('Widen; old seasons pooled "
    "only'): a season before 2021 counts in the pooled gain and SE only; it is not in the z < -2 season check and "
    "not in the two-thirds wins-or-ties count, which stay on 2021 onward. Measures, led with: miss size (MAE "
    "against actual fantasy points, gain in % of the control's MAE) and pick-right on close pairs (scripts/"
    "pairwise.py, pairs within 3 points among the control's top 24 at the position each week) where computable. "
    "A change whose arms need the Blend, expert ranks or Sleeper's projection cannot be scored before 2020/2021: "
    "it is re-scored on its Base-member analogue only and said so; nothing is invented. Nothing is tuned; no "
    "switch is turned on or off by any result here."
)

VARIANTS = [
    (PRIMARY, True,
     "PRIMARY. The wide adoption window with pre-2021 seasons pooled only, as FRAME. Passes when ALL hold: "
     "(1) the control against itself scores exactly 0 (gain 0, SE 0) in every scored season of the wide window at "
     "every position; (2) the 2021-26 per-season comparisons inside the wide window equal the six-season "
     "harness's exactly; (3) on the four live decisions re-scored (RB share split, later-weeks lean, QB own model, "
     "teammate-in-doubt mix; each on what is computable before 2021), pooled SE on the wide window divided by "
     "pooled SE on 2021-26 (same harness, same rows rule) is <= 0.95 for an RB/WR/TE comparison (predicted 0.87 "
     "from reports/season_weighting.md section 4) and <= 0.80 for a QB/K/DEF comparison (predicted 0.67); "
     "(4) a synthetic pre-2021 season at z < -2 never blocks alone in the patched season check, while the same "
     "season at 2021 or later does. Reported beside it for each decision, with no bar: pooled gain and z on both "
     "windows, each season's z (2026 one season among them), the path protocol.verdict returns on both windows, "
     "pick-right all pairs and close pairs on both windows. A decision whose path changes on the wide window is "
     "reported to the owner; this job changes no switch. " + FRAME),
    ("six_season_control", False,
     "Today's window and rule (2021-26, every season in the season check): the reference each wide-window figure "
     "is compared with. Must reproduce the recorded figures of each of the four decisions, or the difference is "
     "traced and stated."),
    ("wide_all_seasons_block", False,
     "Diagnostic: the wide window with every season, pre-2021 included, in the z < -2 check and the two-thirds "
     "count. Shows what 'pooled only' changed on the four decisions."),
    ("wide_pre2021_in_count", False,
     "Diagnostic: pre-2021 seasons in the two-thirds wins-or-ties count but not in the z < -2 check."),
    ("wide_decay_0.7", False,
     "Diagnostic: the wide window pooled at 0.7 a season back instead of equal (season_weighting.md predicts no "
     "precision gain: about 5.6 effective seasons of 14)."),
    ("graded_rule_no_sleeper", False,
     "Diagnostic: 2021-26 re-scored under the graded-row rule with the Sleeper term removed, against today's "
     "rule: rows gained or lost and the change in each decision's pooled gain."),
    ("rows_rebuilt_2020_25", False,
     "Diagnostic: 2020-25 training rows rebuilt on today's row code (the committed packs hold older coach and "
     "QB-quality values, season_weighting.md 2a) against the committed packs: fields that differ and their share, "
     "the cause traced to a commit or data date, and the Base control's MAE by position on both. Not adopted "
     "here: replacing the packs is its own change."),
    ("ramp_no_cut", False,
     "Diagnostic (build step 1): model.ramp_share with the six-season cut lifted behind a switch. Acceptance, not "
     "a score: with the switch on, every weight for current = 2026 and every 2026 board number is identical to "
     "the switch off (max absolute difference 0); the 2027 weights are tabulated both ways."),
    ("ramp_renorm", False,
     "Diagnostic (build step 1): past weight normalised over the seasons that exist instead of six terms. Live "
     "2026 builds have six past seasons, so it is neutral there; it changes walk-forward fits for 2021-25. If "
     "walked: Base MAE by position 2021-26 against today's weights, pooled and by season. Kept behind its own "
     "switch, off, unless identical on every 2026 number AND every walked prediction."),
    ("rescore_rb_split", False, "The RB share split (reports/rb_split_on.md) on six seasons and on the wide window, as FRAME."),
    ("rescore_later_lean", False,
     "The later-weeks lean (later_weeks.DERIVED_R1_FLAT, WR; reports/later_weeks_r1_flat_wr.json) on six seasons "
     "and on the wide window, as FRAME."),
    ("rescore_qb_own", False,
     "QB own model against the live design (own_model.switch_verdict) on six seasons and on the wide window, as FRAME."),
    ("rescore_mate_doubt", False,
     "The teammate-in-doubt mix (reports/research_teammate_doubt.md; scripts/research_teammate_doubt.py) on six "
     "seasons and on the wide window, as FRAME."),
]


def main():
    reg = P.Registry(REG)
    for variant, primary, spec in VARIANTS:
        reg.register(IDEA, variant, spec, primary=primary)
    print(P.registry_table(reg.entries()) if hasattr(P, "registry_table") else len(reg.entries()))


if __name__ == "__main__":
    main()
