"""Pre-registration for the two follow-up tests of reports/future_same_model.md (owner, 26 Dec 2026: "Today's method
+ lean + 2 tests"). Two ideas, each with one primary, in reports/registry/future_next_week.jsonl. Run once, BEFORE
any scoring:  python scripts/dev/futurenext/register.py
Nothing here scores anything; the scorers record their results against these names (protocol.Registry.record)."""
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SCRIPTS))
import protocol as P  # noqa: E402

REG = P.REGISTRY_DIR / "future_next_week.jsonl"

FRAME = (
    "FRAME. The frame of idea future_same_model (reports/future_same_model.md, scripts/dev/futuremodel/frame.py and "
    "score.py): rolling origin 2021-26, build weeks w0 = 3..15, RB/WR/TE; the Blend export refitted as of every "
    "(season, w0) by train_blend.fit and scored through blend_live.healthy, the live function; graded rows are week "
    "w0+h (h = 1..5, to Week 17) that he played for the same team as at w0; actual = league-scoring points; every "
    "variant on identical rows; clusters are games (team-seasons for sums); six seasons weighted equally, 2026 one "
    "season among them. VERSION. own_model FIELDS_VERSION is 20 on main (claude/wr-carryover-share, which would make "
    "it 21 at WR, has NOT merged on 26 Dec 2026). The stored frame values are version 19; version 20 changed RB "
    "fields only (the share split by games at RB: vol, share, carry_share), so WR and TE are scored on the stored "
    "values and RB must be re-made on a version-20 tree before its verdict counts; an RB number from the version-19 "
    "values is reported as provisional and cannot adopt. RB uses today's Blend family in every season, as that frame "
    "did (stated, not nested); the stored 2025 family is a diagnostic. ")

A_IDEA, A_PRIMARY = "next_week_only", "this_week_recipe_at_plus1"
A_SPEC = (
    FRAME +
    "CONTROL (scores exactly 0): what the board serves today for every week: score.py's `control` (week +1 = the "
    "Blend's next-week value, recipe `later`; weeks +2..+5 = today's later-week method with the 0.30 Base share on the "
    "mean basis at RB and WR). CANDIDATE (the primary): week +1 ONLY is replaced by this week's served recipe on next "
    "week's own game, no ranks (the frame's P[1]: blend_live.healthy kind `this` on the next-week row); weeks +2..+5 "
    "are the control's, unchanged. LOSSES, all reported, in this order: (1) week +1 weekly MAE of the served number "
    "(median basis), paired, clustered by team-game; (2) pick-right on close pairs at week +1 (scripts/pairwise.py: "
    "same origin, position and target week, control values within 10%, median basis); (3) the five-week sum on the "
    "mean basis with only week +1 changed (one row per player-origin, clustered by team-season) and that single "
    "week's mean-basis MAE. Each pooled, season by season (2021..2026), by position, by build-week band (3-6, 7-12, "
    "13-15) and for starters (top 24 at the position on the control at the origin). RULE, decided per position (RB, "
    "WR, TE) and for all three together; a position passes only with all four: (a) protocol.verdict on loss 1 "
    "(per-season paired gains, subset = starters, the sound statement below, protocol.py's defaults as they stand "
    "today: 2-SE and small-win need two thirds of seasons won or tied, sound path pooled and starters z >= -1) "
    "adopts by some path; (b) protocol.season_check / season_blocks as protocol.py has them today: a season blocks "
    "only below z -2, 2026 like any other; (c) close pairs pooled z >= -1; (d) the five-week sum pooled and starters "
    "z >= -1. The path that adopts and the expected realised gain are reported. A position that passes may be wired "
    "behind an OFF switch (no switch is turned on by this test); a position that fails keeps today's method. The "
    "all-three result is reported but the wiring follows the per-position results. Nothing is tuned on the scored "
    "rows: no constant is chosen here. SOUND: the owner's rule of 25 Dec 2026, 'Future weeks should use the same "
    "model that is used for this week', applied to the one future week whose game and posted line are real.")
A_DIAG = {
    "plus1_on_lean_base": "the same week +1 swap scored against, and summed with, the held median lean for weeks "
                          "+2..+5 (score.py's lean_held: the owner's approved 30% Base lean on the median basis too), "
                          "to show the week +1 result does not depend on which later-week method is live.",
    "plus1_recipe_only": "week +1 with this week's rank-free recipe but today's layers (the frame's RO['N']): which "
                         "part of the candidate carries the result (RB only differs; WR and TE score 0).",
    "plus1_rb_nested_family": "RB 2025 only: the candidate with the stored (nested) RB family (the frame's PN[1]) "
                              "against today's family on the same rows.",
    "plus1_estimated_line": "week +1 with the build's own estimated line in place of the schedule's posted line "
                            "(how much of the gain needs next week's line to be posted at build time). May be "
                            "reported as not run if the week +1 estimated-line rows do not fit the budget.",
    "plus1_rb_v19": "RB on the stored version-19 values, reported beside the version-20 result (provisional if "
                    "version 20 could not be made).",
}

B_IDEA, B_PRIMARY = "line_estimate", "nested_pick_into_own_game"
B_CANDS = (
    "CANDIDATE LINE ESTIMATES for a game in week w0+h (h = 2..5) with no posted line, each made only from facts "
    "before week w0's kickoff: E0 today's (model.Data.lines: each side's points scored and allowed, last 8 games, "
    "this season; the control). R_pts: a ridge offence/defence rating per team from game scores (this season's games "
    "before w0, last season's rating carried in as a prior with a fitted carry weight, a fitted home edge). R_mkt: "
    "the same rating solved from the POSTED lines of weeks before w0 (team implied points = total/2 -/+ spread/2). "
    "R_mix: the average of R_pts and R_mkt. Each R with a pull toward the league mean that grows with weeks ahead "
    "(shrink s^h, s on a grid of at least 7 points, extended until the curve turns). Look-ahead lines posted by "
    "sportsbooks are a candidate ONLY if a dated, point-in-time history exists in nflverse schedules; nflverse's "
    "spread_line/total_line are the closing line with no post time, so unless the worker finds dated look-aheads "
    "this candidate is reported as not available, never back-filled from closing lines. LINE ERROR, scored first "
    "and reported for every candidate and grid point: MAE of the team's implied points, spread and total against "
    "the closing line later posted, by h and by season, seasons 2016-26. NESTED PICK: for scored season Y the "
    "candidate, ridge penalty, carry weight and shrink are the ones with the lowest implied-points line MAE on "
    "seasons before Y only (2016..Y-1); the fantasy-point rows of season Y never choose anything. ")
B_SPEC = (
    FRAME + B_CANDS +
    "CONTROL (scores exactly 0): the same-model own-game values for weeks +2..+5 on today's estimated line E0 (the "
    "frame's P[h], h >= 2). CANDIDATE (the primary): the same values re-made with the nested-picked line estimate in "
    "E0's place (the frame's rows step with the new line, everything else identical). This isolates what a better "
    "line is worth to a method that reads lines. LOSSES: (1) weekly MAE weeks +2..+5, served (median) basis; (2) "
    "pick-right on close pairs, weeks +2..+5; (3) five-week sum on the mean basis (week +1 identical on both sides). "
    "Pooled, by season, by position, by weeks ahead (2-3, 4-5) and for starters. RULE: `the line estimate helps` if "
    "protocol.verdict on loss 1 (subset = starters, protocol.py's defaults as they stand, the sound statement below) "
    "adopts by some path, no season is below z -2 (protocol.season_check), close pairs z >= -1 and the sum pooled "
    "and starters z >= -1; per position and for all three. If it helps, the estimate is PROPOSED for the live "
    "readers of Data.lines on weeks with no posted line (the report names each reader and which this test covers); "
    "nothing is wired or switched by this test. SOUND: a rating built from results and posted lines known before "
    "the build is a real point-in-time estimate of a game's line, and the line error is measured against the "
    "closing line on seasons the pick never saw.")
B_DIAG = {
    "own_game_new_line_vs_today": "the primary's candidate values (same model, own game, nested-picked line) against "
                                  "what the board serves today for weeks +2..+5 (score.py's control) and against "
                                  "the held median lean: does the failed primary of future_same_model now pass? "
                                  "Its own idea if it does; never adopted from here.",
    "today_method_new_line": "(a) of the brief: today's later-week method wherever a line enters it. The worker "
                             "first lists every live reader of model.Data.lines for a week with no posted line "
                             "(RB/WR/TE later weeks read a neutral game, so this may be QB, K and DEF only) and "
                             "scores the readers this frame can score; the rest are named as not scored.",
    "each_candidate": "every candidate at its pooled-best setting fed into the own-game values, on the same rows "
                      "(R_pts, R_mkt, R_mix, with and without the pull to the mean): descriptive.",
    "closing_line_ceiling": "the frame's closing-line values (own_game_closing_lines) on the same control: the "
                            "share of the ceiling the picked estimate recovers. Not point-in-time.",
    "mkt_incl_current_week": "R_mkt also reading week w0's and w0+1's posted lines (closing lines stand in for the "
                             "line posted at build, so not strictly point-in-time): descriptive only.",
}


def main():
    R = P.Registry(REG)
    R.register(A_IDEA, A_PRIMARY, A_SPEC, primary=True)
    for name, spec in A_DIAG.items():
        R.register(A_IDEA, name, "DIAGNOSTIC, never adoptable (frame, control and losses as the primary's): " + spec,
                   primary=False)
    R.register(B_IDEA, B_PRIMARY, B_SPEC, primary=True)
    for name, spec in B_DIAG.items():
        R.register(B_IDEA, name, "DIAGNOSTIC, never adoptable (frame, candidates and losses as the primary's): " + spec,
                   primary=False)
    print(len(REG.read_text().splitlines()), "lines in", REG)


if __name__ == "__main__":
    main()
