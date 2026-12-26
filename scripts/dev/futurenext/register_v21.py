"""Pre-registration of the version-21 confirmation of test A's WR result (reports/future_next_week.md; owner,
26 Dec 2026: "Re-check, then on (Recommended)"). One idea, one primary, in its own registry file because
reports/registry/future_next_week.jsonl already holds idea next_week_only's primary and its version-20 result
(protocol.Registry: one primary per idea, a variant registered once). Run once, BEFORE any version-21 score:
    python3 scripts/dev/futurenext/register_v21.py
Nothing here scores anything."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import protocol as P  # noqa: E402

REG = P.REGISTRY_DIR / "next_week_wr_on_20261226.jsonl"
IDEA, PRIMARY = "next_week_only_wr_v21", "this_week_recipe_at_plus1_wr_v21"
SPEC = (
    "CONFIRMATION, not a new idea: this re-scores the registered primary this_week_recipe_at_plus1 of idea "
    "next_week_only (reports/registry/future_next_week.jsonl, registered 2026-12-26T06:21Z, commit 90b7a182; WR "
    "result on version 20: miss size +0.344% z 3.67, close pairs +0.99 points z 2.51, five-week sum +0.216% z 4.32, "
    "7,943 week +1 rows, PASS on the small-win path) at WR ONLY on own_model FIELDS_VERSION 21 (PR 148, the WR "
    "carry-over share, merged in main 1e7a2309; version-21 stores on blend-train 79b266bf). Owner, 26 Dec 2026: "
    "'Re-check, then on (Recommended)'. FRAME, CONTROL, CANDIDATE, LOSSES: exactly that registration's "
    "(scripts/dev/futuremodel/frame.py and score.py, scripts/dev/futurenext/score_a.py `evaluate`, unedited): rolling "
    "origin 2021-26, build weeks 3..15, the WR Blend export refitted as of every (season, w0) by train_blend.fit in a "
    "version-21 tree and scored through blend_live.healthy; control = what the board serves today (week +1 = the "
    "Blend's next-week value, recipe `later`; weeks +2..+5 today's later-week method), scores exactly 0; candidate = "
    "week +1 ONLY replaced by this week's served recipe on next week's own game, no ranks (the frame's P[1]); losses "
    "(1) week +1 MAE on the median basis clustered by team-game, (2) pick-right on close pairs at week +1 "
    "(scripts/pairwise.py, control values within 10%), (3) the five-week sum on the mean basis with only week +1 "
    "changed, clustered by team-season; each pooled, season by season 2021..2026 (six seasons weighted equally, 2026 "
    "one season among them), by build-week band and for starters (top 24 WR on the version-21 control at the origin). "
    "ROWS: the same graded WR week +1 rows as the version-20 run (7,943); any row lost or gained on version 21 is "
    "counted and named, and control and candidate are always scored on identical rows. VERSION-21 INPUTS: every input "
    "that differs between version 20 and version 21 at WR is re-made in a version-21 tree (the Blend refits, the "
    "matrices' champion columns, N, the neutral game, this week's level, P[1], and own_model's own later-week numbers "
    "behind the control's 0.30 share in weeks +2..+5). A file made by the earlier run may be read only where it is "
    "shown identical on version 21 (checked column by column and recorded: the store columns and the game of a "
    "next-week row, actual points, schedules); no earlier scratch value stands in for a version-21 one. If "
    "own_model's own later-week WR numbers cannot be re-made on version 21, bar (d) is 'not confirmed' and the result "
    "is not a PASS. RULE (WR only; main's protocol.py as it stands, RULE season-guard-r3-2026-12-25): PASS needs all "
    "four: (a) protocol.verdict on loss 1 (per-season paired gains, subset = starters, the sound statement of the "
    "first registration) adopts by some path (2-SE and small-win need two thirds of seasons won or tied; sound path "
    "pooled and starters z >= -1); (b) the season check on loss 1 through protocol.season_guard: no season below z -2 "
    "passes; exactly one (2026 like any other) passes WITH a season-guard entry for it in data/season_guard.json "
    "(owner, 25 Dec 2026, 'Adopt as written (Recommended)': one season clearly worse is remembered with a guard, not "
    "a veto); two or more block. This replaces score_a.py's bars['b'] (any season blocks), which is stricter than "
    "the owner's rule; both readings are reported; (c) close pairs pooled z >= -1; (d) the five-week sum pooled and "
    "starters z >= -1. The path, the expected realised gain and every number of the version-20 result beside the "
    "version-21 one are reported. CONSEQUENCE: PASS -> data/next_week_switch.json WR true in its own PR (RB and TE "
    "stay false); FAIL or not confirmed -> the switch stays off. Nothing is tuned: no constant is chosen here. RB and "
    "TE are not re-judged (version 21 changed WR only); their stored values only complete the scorer's frame.")
DIAG = {
    "wr_v20_stored_reproduces": "the scorer run unchanged on the stored version-20 WR values must reproduce the "
                                "recorded version-20 WR result to the last digit (7,943 rows, +0.344% z 3.67), so a "
                                "difference on version 21 is the version, not the scorer.",
    "wr_v21_minus_v20_moves": "how far version 21 moved the control's and the candidate's week +1 WR numbers (mean, "
                              "p90, largest absolute move; share moved 0.05+; starter flags changed) and the share "
                              "of version-21 next-week numbers the switch moves by half a point or more.",
    "wr_v21_on_lean_base": "the same week +1 swap summed with the held median lean for weeks +2..+5 (score.py's "
                           "lean_held): the five-week sum on the median basis, as plus1_on_lean_base did on v20.",
}


def main():
    R = P.Registry(REG)
    R.register(IDEA, PRIMARY, SPEC, primary=True)
    for name, spec in DIAG.items():
        R.register(IDEA, name, "DIAGNOSTIC, never adoptable (frame, control and losses as the primary's): " + spec,
                   primary=False)
    print(P.registry_table(R) if hasattr(P, "registry_table") else "registered")


if __name__ == "__main__":
    main()
