"""Pre-registration for "future weeks use this week's model" (owner, 25 Dec 2026; reports/future_same_model.md).

    python scripts/dev/futuremodel/register.py      # once, by the project manager, BEFORE any score (committed)

Workers never re-run this: they open the same file with protocol.Registry(REG) and record() each variant's result.
Offline research; standard library only here.
"""
from __future__ import annotations

import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(SCRIPTS)]
import protocol as P  # noqa: E402

REG = P.REGISTRY_DIR / "future_same_model.jsonl"
IDEA = "future_same_model"
PRIMARY = "same_model_own_game"
SOUND = ("the owner's rule of 25 Dec 2026, 'Future weeks should use the same model that is used for this week': one "
         "model for one quantity; every input of the future row is a real point-in-time number or a named stand-in "
         "the live build can make, and nothing is fitted on the scored rows")

FRAME = (
    "FRAME. Rolling origin 2021-26, build weeks w0 = 3..15, RB/WR/TE, the Blend frame of "
    "reports/later_weeks_blend_recheck.md and later_weeks_base_cheap.md (v19 tree: the Blend export refitted as of "
    "every (season, w0) by train_blend.fit and scored through blend_live.healthy, the live function; champion member "
    "= the export's own; mean = unshifted + champion mean - champion median, floored at 0). own_model FIELDS_VERSION "
    "is 19 in that tree and 20 on main: said before the run; both sides are scored on the same tree. Graded rows: "
    "week w0+h, h = 1..5 (to Week 17), that he played for the same team as at w0; actual = league-scoring points. "
    "Every variant is scored on the identical rows (a row without the primary's number is dropped for all and "
    "counted). ")
CONTROL = (
    "CONTROL = what the board serves today; it scores exactly 0. h = 1: the Blend on next week's game, recipe "
    "'later' (WR E4+s; RB and TE E6+s), the line lean, no R1 Base share, no rain. h >= 2, median basis: 0.5 x that "
    "+ 0.5 x the Blend on a neutral game (recipe 'later'). h >= 2, mean basis: the same on the means, then at RB and "
    "WR (1 - 0.30) x it + 0.30 x own_model's own later value (later_weeks.DERIVED_R1_FLAT, ON for the mean basis "
    "only: today's served sums); TE no share. Next week missing (his bye) -> the level, as live. ")
CANDIDATE = (
    "PRIMARY same_model_own_game: for every h = 1..5 the number is this week's served recipe run on week w0+h's own "
    "game: blend_live.healthy(kind 'this') with no rank scrape (ranks do not exist for a future week, so the model "
    "takes the rank-free path it already has: RB E3+s, WR E4+s, TE the unranked this_week spec) and every serve-time "
    "layer this week's row gets (blend_model.R1_DERIVED's Base share 0.30 + line term at RB/WR, the line lean, the "
    "high-line lift, the QB-change lean and triggered recency as that code computes them from the future row), both "
    "bases, no later_weeks mixing and no extra Base share on top. THE ROW for week w0+h: store columns from "
    "fs_live.live_rows on the facts cut at w0 plus week w0+h's schedule (live_replay.next_facts generalised to h); "
    "the champion's legacy columns from week w0's row re-gamed to w0+h's opponent, home/away and rest "
    "(review.regame). STAND-INS, fixed now: lines h = 1 as the existing frame (the schedule's, posted a week ahead); "
    "h >= 2 the estimated line the live build already makes for a week after next (the one model.base_later_values / "
    "matrix.live reads for that week: each side's scoring as known at w0), never the closing line; weather none "
    "(no_rain); statuses none (the row carries no statuses; the chance of playing is applied on top by the absence "
    "rule exactly as today and is not scored, rows are games he played); ranks absent; opponent strength as known "
    "at w0. RB FAMILY: the this-week family today's export serves (train_blend.picks('RB', 2026)) is used in all six "
    "seasons, refitted walk-forward, because the stored 2021-24 families hold members no exporter fits; that is a "
    "choice of family not nested in time, said now; if today's family cannot be fitted either, stop and report. "
    "Nothing else is chosen or tuned on these rows. ")
LOSSES = (
    "LOSSES. (1) Weekly MAE on the median basis, h = 1..5 pooled, paired with the control, SEs clustered by target "
    "team-game: the primary loss. (2) Pick-right on close pairs (scripts/pairwise.py): same origin, position and "
    "target week, control values within 10%, median basis. (3) Five-week sum on the mean basis (one row per "
    "player-origin: the sum of his graded weeks' points against the sum of the values; clustered by team-season): "
    "the stand-in for the rest-of-season sum, named as five weeks, not the season. Each is reported pooled, by "
    "season (2026 one of six), by position, by horizon (1, 2-3, 4-5), by week band, and for starters (top 24 at the "
    "position on the control at the origin). ")
RULE = (
    "DECISION RULE, fixed now. 'Not worse' = all of: (a) protocol.verdict on loss 1 by season, targeted rows = "
    "starters, sound path open, adopts by any path (2-SE, small win or sound: pooled and starters z >= -1); (b) "
    "protocol.season_check: no season clearly worse (z < -2); exactly ONE clearly worse season is reported as "
    "'passes only under the owner's adopt-and-guard rule of 25 Dec (a season guard on that season)', two or more "
    "block; (c) pick-right pooled z >= -1; (d) the five-week sum on the mean basis pooled z >= -1 and starters z "
    ">= -1. Per position, the same four checks on its own rows: the switch is per position, and a position that "
    "fails is NOT built on; it is reported to the owner as 'the same model costs X here' for his word (he has "
    "ruled before that a principle may be modelled when level or slightly worse). A horizon cell below z -2 is "
    "flagged and the report says which diagnostic covers it. If the primary passes, it is built behind a switch, "
    "OFF. Only this variant can adopt; every variant below is reported, run or not (a variant not run says why).")

DIAG = {
    "same_model_flat": (
        "This week's recipe and layers (as the primary) but on today's structure, no new rows: h = 1 on next week's "
        "row; h >= 2 = 0.5 x that + 0.5 x the same recipe on the neutral row (R1 Base share, no line lean on a "
        "neutral game). Says whether each week's own game (estimated lines, opponent) adds anything over holding "
        "the level flat; the cheap build if own-game rows cost too much. Primary against it, paired."),
    "recipe_only": (
        "Today's structure and today's layers, only the recipe changed to this_week's rank-free one (RB E3+s for "
        "E6+s; WR and TE unchanged, checked to score exactly 0 where the spec is the same). Isolates the RB stack a "
        "week and more ahead (reports/foundation_champion_check.md chose E6+s for RB later weeks)."),
    "lean_only_held": (
        "The held extension exactly: today's recipe and structure, + the flat 0.30 Base share on the MEDIAN basis "
        "at RB/WR for h >= 2 (later_weeks.DERIVED_R1_FLAT with 'median' in R1_FLAT_BASES); h = 1 unmoved. Answers "
        "drop / keep / fold in: compared with the primary paired, on the same rows."),
    "hold_this_week": (
        "This week's served number at the origin (recipe this_week on his own row, the rank member where the row "
        "has a rank) held flat for h = 1..5. A baseline: how much of any gain is just the level."),
    "rb_nested_family": (
        "The primary at RB with train_blend.picks(RB, season), the stored nested family, on the seasons where every "
        "member can be fitted (2025-26 expected). Sensitivity to the family choice named in the primary."),
    "own_game_closing_lines": (
        "The primary with week w0+h's real closing lines for h >= 2. NOT point-in-time, never adoptable: an upper "
        "bound on what a better line stand-in could buy."),
    "qb_k_def_same": (
        "QB, K and DEF: own_model's this-week model run on each future week's game against today's model.qb_ros / "
        "waivers.kdef_ros_live, on scripts/research_delivery.py's frame if it can be made inside the budget; "
        "otherwise reported as not run, with the inventory saying where they differ. Its own idea if it shows a "
        "gain; never adopted from here."),
}


def main():
    R = P.Registry(REG)
    R.register(IDEA, PRIMARY, FRAME + CONTROL + CANDIDATE + LOSSES + RULE + " SOUND: " + SOUND, primary=True)
    for name, spec in DIAG.items():
        R.register(IDEA, name, FRAME + CONTROL + LOSSES + "DIAGNOSTIC, never adoptable: " + spec, primary=False)
    print(P.registry_table(REG))


if __name__ == "__main__":
    main()
