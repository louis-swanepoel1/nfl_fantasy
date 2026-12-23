"""K/DEF drop cost with no floor (reports/repl_rank_replay.md, "Next" 2): what is registered before any new score.
Research only (numpy; never imported at runtime).

    python scripts/dev/kdeffloor/reg.py                                  # before any score
    python scripts/dev/kdeffloor/replay.py --cache <.cache> --pad <scratchpad> --out <scratch> [--record]
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

import protocol  # noqa: E402

REG = ROOT / "reports" / "registry" / "kdef_no_floor.jsonl"
IDEA = "kdef_no_floor"
ARMS = [0, 1, 2, 3, 4]          # 0: no floor; 4: today (the control)
TODAY = 4
PRIMARY = 0
SECONDARY = 3
PIVOT_GAIN = 0.75               # waivers.PIVOT_GAIN (today)
STEP_BAR = 1.5                  # a K/DEF plan step must clear 1.5 points
STREAM_GAIN = 1.875             # waivers.DERIVED_R2 STREAM_GAIN (on)
PTS_PER_DOLLAR = 0.39
SHARE_CAP = 0.4                 # a switch bids at most 40% of FAAB
CONTEST_PAID = {"DEF": 8, "K": 5}

SEEN = (
    "What was seen before this registration (reports/repl_rank_replay.md, a reference arm that could adopt nothing): "
    "in the simplified K/DEF replay (one holding a position, every move a permanent switch, flat later weeks, $1 "
    "bids, one 1.5 bar) no floor scored +8.8 a team-season against rank 4 (z 4.2, 4 of 4 seasons; K +6.5, DEF +2.3 "
    "with 2026 negative) and rank 3 +0.9 (4 of 4). Nothing of the replay below has been scored. ")

RULE = (
    "Replay, closer to the live rule (this league 2023-26, 2026 to Week 15; 48 team-seasons; K and DEF each and "
    "together). Numbers: this week our K/DEF number (Stage 5's rows). Later weeks, seen from week w, the stand-in "
    "for waivers.kdef_ros_live that Redo R2 built (scripts/dev/r2/kdef.py ros_tables; the live later weeks read "
    "each game's line, which the cache can't replay point-in-time): his latest number in weeks w-3..w plus beta x "
    "(the rated line input of week k less that week's), ratings from closing lines before week w (last season at "
    "0.35), beta fitted on earlier seasons; a bye is 0. Each team-season holds one K and one DEF (best-projected "
    "on its real Week 1 roster; none: the best free agent). Free: on no other team's real roster the week before. "
    "Each week, per position: "
    "(1) SWITCH (the live 'pivot', drop mine): the free agent with the most worth, taken when (a) his weighted "
    "average over the weeks left beats mine by PIVOT_GAIN 0.75 a week (Weeks 15-17 x 1.5; the live bar, never "
    "floored) and (b) his worth to my lineup clears 1.5 weighted points, worth = this week's number less mine "
    "(unfloored) + each later week's F(his) - F(mine), F(x) = max(x, floor_k) and floor_k the rank-th best free "
    "agent's number for week k (bid_value.lineup_impact's replacement and DropCost's floor: THE ARM; no floor: "
    "F(x) = x). The bid rule: min(whole dollars of worth / 0.39, the usual contested win + 1 (DEF $9, K $6), 40% "
    "of FAAB, FAAB left), at least $1; it loses to a rival who really won him that week for the bid or more. "
    "(2) STREAM (the same in every arm; waivers.DERIVED_R2 STREAM_GAIN 1.875, on): when no switch was made and the "
    "best free agent's number this week beats my holding's by 1.875+, he is rented for the week at $1 (same rival "
    "rule) and my holding is kept; the bench player a live stream drops is not priced (the same in every arm). "
    "The K/DEF keep margin is 0 (DERIVED_R2 KDEF_KEEP): the higher number starts, which the 1.875 bar implies. "
    "Outcome: K + DEF points started a team-season + 0.39 x FAAB left of $250. ")

VERDICT = (
    "Verdict, sound-and-not-harmful path, K and DEF together, against rank 4 (the control, exactly 0): the arm "
    "passes when all three z >= -1: (a) pooled, 48 team-seasons' net points, SE by bootstrap over team-seasons; "
    "(b) 2026 alone; (c) changed decisions: on the control replay's own states (holding, FAAB) every "
    "team-week-position whose decision (switch target, rental or none, and the bid) differs from rank 4's, the "
    "realised points over the weeks left with the holding frozen after the decision, less 0.39 a dollar paid, SE "
    "by bootstrap over season-weeks. A position (K, DEF) whose own pooled or 2026 z is under -1 is left out of the "
    "wired value. Passing means wired OFF behind derived_r6 (KDEF_NO_FLOOR), never on. Beside it, never gating: "
    "each season, seasons won or tied, the nested choice (each season at the arm the other seasons chose, among "
    "4, 3 and no floor), switches and rentals a season, FAAB spent, how often a switch's first week was a loss "
    "(the dropped one outscored the new one that week), switches undone within 3 weeks, and the changed "
    "decisions split by kind (a switch only the floor makes, a switch only no floor makes, another target, "
    "another bid). ")


def register():
    r = protocol.Registry(REG)
    if (IDEA, "no_floor") in r._reg:
        print("already registered", REG)
        return
    r.register(IDEA, "no_floor", primary=True, spec="PRIMARY: no floor under a K/DEF switch's later weeks. " + SEEN + RULE + VERDICT)
    r.register(IDEA, "rank3", primary=False, spec="SECONDARY: the floor at the 3rd-best free agent, same replay and verdict legs (reported; adopts only by the owner's word).")
    r.register(IDEA, "ranks_1_2", primary=False, spec="Reported only: ranks 1 and 2 in the same replay (rank 1 failed 2026 in the simplified replay).")
    r.register(IDEA, "no_stream", primary=False, spec=(
        "Sensitivity, never gating: the same replay with no rentals (a live stream needs a bench drop cheap enough, "
        "which this replay can't price; with none, the switch is the only K/DEF move). All arms."))
    r.register(IDEA, "flat", primary=False, spec=(
        "Sensitivity, never gating: the same replay on flat later weeks (his week-w number, 0 on a bye), the "
        "simplified replay's stand-in. All arms."))
    r.register(IDEA, "dollar_bid", primary=False, spec=(
        "Sensitivity, never gating: the same replay with every switch bid at $1 (isolates the decision from what "
        "the higher no-floor worth bids). All arms."))
    print("registered", REG)


def register_ladder():
    r = protocol.Registry(REG)
    if (IDEA, "ladder") not in r._reg:
        r.register(IDEA, "ladder", primary=False, spec=(
            "Registered AFTER the first scores were seen (no floor is level here, -0.6 a season, where the simplified "
            "replay had +8.8). Diagnostic, never adoptable: no floor against rank 4 from the simplified replay to this "
            "one, a step at a time: 1 flat weeks, one 1.5 bar, $1 bids, no rentals (the simplified replay's rule on "
            "this script's rows); 2 + the 0.75-a-week switch bar; 3 + the bid rule; 4 + the stand-in later weeks; "
            "5 + rentals (= the primary)."))
        print("registered ladder")


if __name__ == "__main__":
    register()
    register_ladder()
