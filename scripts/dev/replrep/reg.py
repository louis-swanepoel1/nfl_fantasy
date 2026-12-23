"""The drop-cost floor's season replay (waivers.REPL_RANK 4 -> 1; owner, 23 Dec 2026: "Replay first, then on"):
what is registered before any score. Research only (numpy; never imported at runtime).

    python scripts/dev/replrep/reg.py                                   # before any score
    python scripts/dev/replrep/replay.py --cache <.cache> --pad <scratchpad> --out <scratch> [--record]

Reads (nothing refitted): the add bar's replay inputs (scripts/dev/addbar/score.py: Stage 6's frames, Stage 10's
seats, the league's cached history) and Stage 5's K and DEF rows (<pad>/stage5/kdef_rows.json).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

import protocol  # noqa: E402

REG = ROOT / "reports" / "registry" / "repl_rank_replay.jsonl"
RANKS = [1, 2, 3, 4]
TODAY = 4
CANDIDATE = 1
BAR = 0.5
KDEF_BAR = 1.5
PTS_PER_DOLLAR = 0.39

VERDICT = (
    "Verdict (sound-and-not-harmful path; the candidate is fixed by Redo R6's derivation, rank 1, so nothing is "
    "selected on these scores): rank 1 passes when all three z are >= -1: (a) pooled, the 48 team-seasons' net "
    "points (points scored + 0.39 x FAAB left) at rank 1 less rank 4, SE by bootstrap over team-seasons; (b) "
    "2026 alone, the same over its 12 teams; (c) changed decisions: on the league's REAL rosters, every "
    "team-week whose plan step (add and drop, or none) differs between rank 1 and rank 4, the realised net over "
    "the weeks left (frozen roster, lineup re-picked each week on that week's numbers, less bid x 0.39 when the "
    "claim wins) at rank 1 less rank 4, SE by bootstrap over season-weeks. And no drop of a player kept the "
    "next season (guarded as the live rule guards a possible keeper; the unguarded count is reported). If rank 1 "
    "fails, the lowest rank under 4 that passes all three is reported; none: 4 stays. Beside it, never gating: "
    "the nested choice (each season scored at the rank the other seasons chose), ranks 2 and 3, the no-floor "
    "replay, adds, FAAB, drops who would later have started for the team and the points they'd have added. ")

SKILL = (
    "Data and replay: scripts/dev/addbar (register.py's COMMON), this league 2023-26 (2026 to Week 15), RB/WR/TE, "
    "the add bar at today's 0.5 a weighted week, bids by the tuned ladder, a rival's real winning bid beats a "
    "lower or equal one. NEW here, the floor the add bar's replay left out: for each coming week k, seen from "
    "week w, floor[pos][k] = the rank-th best projected number among free agents at the position (on no other "
    "team's real roster the week before, not on mine; fewer than rank: the last; none: 0). A lineup spot is "
    "worth at least the floor of a position it takes (lineup.slot_floors: replayed as stand-in players at the "
    "floor). The drop: the rostered skill player whose loss costs the FLOORED projected lineups least over the "
    "weeks left, this week included (Weeks 15-17 x 1.5; ties: lower number, id); never a player really kept the "
    "next season (the possible-keeper rule's stand-in; 2026 has no next season). A candidate's gain: this week "
    "the unfloored lineup with him in the drop's place less today's (the planner's lineup worth); each later "
    "week the floored lineup with him in the drop's place less the floored lineup today (DropCost.loss with "
    "add, start_week_gain); summed with the week weights from the first week he is in the lineup, over the "
    "weighted weeks from then; a row needs 0.5+. The plan step: the row with most weighted points. Ranks 1, 2, "
    "3, 4 (today) and no floor (the add bar's replay, reference). ")

KDEF = (
    "K and DEF, their own replay (Stage 5's model rows: our number, points scored; 2023-26). Each team-season "
    "holds one K and one DEF: the best-projected one on its real Week 1 roster (none: the best free agent). A "
    "later week's number, seen from week w, is flat: his week-w number (no row: his last in the 3 weeks before, "
    "0 this week), 0 in his team's bye. Free agents: on no other team's real roster the week before. floor[k] = "
    "the rank-th best free agent's number for week k. Each week the best switch is taken when its value clears "
    "1.5 weighted points: this week's number of the free agent less mine (unfloored: this week's lineup), plus "
    "each later week's max(his, floor) less max(mine, floor), Weeks 15-17 x 1.5. A switch bids $1 and loses to "
    "a rival who really won him that week for $1 or more. Outcome: K + DEF points scored a team-season plus "
    "0.39 x FAAB left of the $250 (this replay's spend only). Changed decisions: on the holdings of the rank-4 "
    "replay each week, the team-weeks whose switch differs between a rank and rank 4, realised points over the "
    "weeks left with the holding frozen after the switch, less 0.39 a dollar. Positions together and apart. ")


def register():
    r = protocol.Registry(REG)
    if ("repl_rank_replay", "skill") not in r._reg:
        r.register("repl_rank_replay", "skill", primary=True, spec="PRIMARY (RB/WR/TE: derived_r6 REPL_RANK). " + SKILL + VERDICT)
        r.register("repl_rank_replay_kdef", "kdef", primary=True, spec="PRIMARY for derived_r6 REPL_RANK_KDEF, its own switch. " + KDEF + VERDICT)
        r.register("repl_rank_replay", "unguarded", primary=False, spec=(
            "The skill replay without the kept-next-season guard: the count of drops of players kept the next season "
            "per rank (the live rule never drops a possible keeper whatever the floor; this shows what the guard does)."))
    if ("repl_rank_replay", "excl_self") not in r._reg:
        r.register("repl_rank_replay", "excl_self", primary=False, spec=(
            "Registered AFTER the first scores were seen (rank 1 removed 360 of 474 plan steps: the candidate sits in "
            "his own floor, so the best free agent's later weeks are worth 0 by construction). Diagnostic, never "
            "adoptable: the same skill replay and changed-decision leg with each candidate left out of the free-agent "
            "pool his own floor is read from (the rank-th best OTHER free agent), so his row has its own drop; ranks "
            "1-4 that way (40 = rank 4 that way) against today's rank 4 with the candidate in."))
    print("registered", REG)


if __name__ == "__main__":
    register()
