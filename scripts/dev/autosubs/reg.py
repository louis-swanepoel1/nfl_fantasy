"""Spare auto-subs (owner, 23 Dec 2026: "Rather have a small tab at the bottom of 'this week' ranking auto subs.
Do the register and test for it"; reports/availability_cuts.md follow-up 3): what is registered before any score.
Research only (numpy in run.py; never imported at runtime).

    python scripts/dev/autosubs/reg.py                                    # before any score
    python scripts/dev/autosubs/run.py --cache <.cache> --out <scratch> [--record]
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

import protocol  # noqa: E402

REG = ROOT / "reports" / "registry" / "autosub_any.jsonl"
IDEA = "autosub_any"

FRAME = (
    "Frame (as reports/availability_cuts.md frame A/B, reused unchanged): RB/WR/TE/QB matrix rows 2021-26 of a "
    "player who played one of his last two weeks, served chance p (features.PlayProbability fitted on the seasons "
    "before, final report), value v = his points a game before the week (the board projection file leaks the "
    "outcome), listed = Questionable/Doubtful, played, points scored a. League frame L: this league's team-weeks "
    "2023-26 (cached matchups: rosters), each roster's best lineup on p x v over the season's roster_positions "
    "(K and DEF left out: no value in the frame), max_subs 2 and the sub may play first (the league's live "
    "settings 2024-26: max_subs 2, sub_start_time_eligibility 0; 2023 had no auto-subs and is replayed on the "
    "same settings, reported with and without). Synthetic frame S (the league frame has no 2021-22): every "
    "season-week 2021-26, the active rows dealt by v into 12 teams by a snake over this league's 2026 shape "
    "(QB, RB, RB, WR, WR, TE, FLEX, FLEX starters by v, then 4 bench by v at RB/WR/TE/QB), the deal order rotated "
    "by week; a secondary frame, for the six-season view. Kickoffs from nflverse games.csv (gameday + gametime, "
    "ET). EARLY game = kicks off before the Saturday of its week (Thursday, Friday, Wednesday): it locks before "
    "the Sunday teams' final reports. Sleeper's auto-sub: a starter who does not play (played = 0) is replaced by "
    "his named sub, who scores his points a (0 if he did not play). One sub per starter, one starter per sub; a "
    "sub fits the starter's spot; a sound sub = unlisted and p >= 0.5 (status.sub_sound, today's). CONTROL "
    "(today, scores 0): only starters in doubt (listed, or unlisted with 0 < p < 0.95) get a sub; pairs greedy "
    "by (not slight, (1 - p) x the sub's p x v), at most 2. Two-stage clock for every rule, control included: "
    "stage T (before the week's first early game) knows the flags of early-game players only; a pair named at "
    "stage T with an early member locks (it uses one of the 2 and its bench player for the week); stage F (final "
    "reports) knows every flag and plans what is left among players not locked. Control at stage T names subs "
    "for in-doubt early starters only. Outcome per team-week: points the named subs scored for starters who did "
    "not play (won back). Reported per team-season (team-weeks x points / team-seasons). Differences to the "
    "control paired by team-week; SE clustered by season-week (a sat starter is shared by no two teams, but a "
    "week's inactives are one draw); z = mean / SE. Legs: pooled, 2026, and changed decisions (team-weeks where "
    "the rule names a pair the control does not). Nested by season: every learned number (the no-line miss "
    "rate m0, by starter-level cell) for season Y comes from the seasons before Y (2021: frame A's 2021 "
    "itself, said). Sound path: pooled, 2026 and changed-decision z all >= -1. ")

PRIMARY = (
    "PRIMARY 'spare_guarded'. In-doubt starters first, exactly as the control at both stages (a spare never "
    "takes a sub or one of the 2 from a starter in doubt). Then the allowance LEFT goes to starters not in "
    "doubt who can still play (p > 0, not locked) and have a sound bench sub that fits and is not already a "
    "sub: every (starter, sub) pair is ranked by expected gain g = max(1 - p, m0) x the sub's p x v, where m0 "
    "is the walk-forward miss rate of a no-line starter-level player (served 1 - p is 0 for a no-line player, so "
    "the floor is what ranks them); greedy from the top, one sub per starter and one starter per sub. Ties (g "
    "equal to 3 decimals): the pair whose starter kicks off later first (his inactives come last and a manual "
    "swap has the fewest bench players left), then the sub who kicks off earlier (a manual swap could not use "
    "him), then starter id, then sub id. Kickoff order: the league lets a sub play first, so any order is "
    "allowed (were sub_start_time_eligibility set, a sub kicking off before his starter would not fit). GUARD: a "
    "spare pair is named only at stage F and only when NEITHER player's game is early, so no spare locks before "
    "the week's final reports; a spare pair locks at the earlier of the two kickoffs and is re-ranked on every "
    "build until then (a starter who becomes in doubt takes his sub back: the spare is undone at no cost while "
    "unlocked). Reported with it: spares named a team-week, how often a sub came in (control and rule), points "
    "a team-season, the three z legs, each season, 2024-26 only (the seasons the league had auto-subs), frame S "
    "2021-26; harm cases: (a) a spare whose sub scored below 0; (b) LOCK-OUT: a spare pair locked at its earlier "
    "kickoff whose bench player was, for a starter kicking off after that lock who then did not play and had no "
    "named sub, the best bench player a manager could still have swapped in by hand (his game not started at "
    "that starter's kickoff): count, and the points lost against the next best such bench player (0 if none), "
    "for an attentive manager only; (c) UNDONE: spare pairs named at stage T by the unguarded secondary that "
    "stage F's flags would have re-assigned (not possible: locked) and the points that cost. Attentive-manager "
    "view of every rule: the gain over a manager who, for each starter who does not play, swaps in by hand "
    "the best unused bench player whose game has not started at that starter's kickoff (so an auto-sub adds "
    "only where the sub played first or nobody was left).")

SECONDARY = {
    "spare_unguarded": "As the primary without the guard: spares are named at stage T over all starters (Sunday "
                       "flags unknown then); a stage-T pair with an early member locks and uses the allowance, "
                       "the rest are re-planned at stage F. The +2.7 of availability_cuts.md was this rule on a "
                       "one-stage clock; the harm (c) is measured here.",
    "spare_no_limit": "The primary with no weekly limit: the ceiling a third and fourth auto-sub would add.",
    "spare_by_pos": "The primary with m0 by position (RB, WR, TE, QB) x starter-level, walk-forward: realised "
                    "risk ranks which starter gets the spare.",
    "spare_sub_first": "The primary ranking pairs whose sub kicks off before the starter first (a manual swap "
                       "is impossible there), then by g.",
    "spare_calibrated": "Sensitivity to the chance (the recalibration is a separate job): the served p of every "
                        "player replaced by the realised play rate of his cell on the seasons before (listed x "
                        "status x practice for listed rows; band of served p x starter-level for unlisted; "
                        "reports/availability_cuts.md section 2's bands), in the lineup, the control's order and "
                        "g; flags as served. And 'spare_calibrated_flags': in doubt = listed or calibrated chance "
                        "under 0.95, control and rule both re-run on it (the control changes too; its own row).",
}

NOTE = ("AMENDMENT before any score (frame S only, a secondary frame): the 4 bench players are dealt by v minus "
        "the position's replacement v (the 12th QB, 30th RB, 30th WR, 12th TE that week), not raw v: raw v "
        "would fill every bench with quarterbacks. Also registered here: the one-stage clock (every flag known "
        "when the plan is made, availability_cuts.md's replay) is reported beside the two-stage clock for the "
        "control, the primary and spare_unguarded, to tie back to the +2.7.")


def register():
    r = protocol.Registry(REG)
    if r.primary(IDEA) is None:
        r.register(IDEA, "spare_guarded", primary=True, spec=FRAME + PRIMARY)
        for k, v in SECONDARY.items():
            r.register(IDEA, k, primary=False, spec="SECONDARY (reported only). " + v)
        r.register(IDEA, "spare_calibrated_flags", primary=False, spec="SECONDARY (reported only). See spare_calibrated.")
    if (IDEA, "frame_s_bench_note") not in r._reg:
        r.register(IDEA, "frame_s_bench_note", primary=False, spec=NOTE)
    return r


if __name__ == "__main__":
    register()
    print("registered", REG)
