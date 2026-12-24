"""Redo R6 (the sweep of constants no redo job re-derived): what is registered before any score.
Research only (numpy; never imported at runtime). Protocol: reports/derivation_protocol.md.

    python scripts/dev/r6/reg_r6.py                      # before any score
    python scripts/dev/r6/world.py --cache <.cache> --pad <scratchpad> --out <scratch> [--record]
    python scripts/dev/r6/facts.py --cache <.cache> --pad <scratchpad> --out <scratch> [--record]
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

import protocol  # noqa: E402

REG = ROOT / "reports" / "registry" / "redo_r6.jsonl"

WORLD = ("Data: this league 2023-26 (2026 to Week 15), RB/WR/TE (Stage 6's frames, <pad>/stage6/cuts_*.npz: this "
         "week's served number v and the points scored a, rolling origin), the league's cached matchups (rosters, "
         "starters, opponents) and transactions. A free agent in week w: a player with a row that week on no "
         "roster in week w's matchups. Today's value is the control (scores 0); every difference is paired. "
         "Sound path: pooled, 2026 and targeted z all >= -1. Minimum cell 300 player-weeks (30 team-seasons for "
         "a league-level decision); a thinner cell borrows the pooled value. ")

IDEAS = {
    "repl_rank": (
        "waivers.REPL_RANK (4): the floor under every drop cost, 'the free agent still there'. For each season, "
        "week w, position and horizon h in 1..3: floor_k = the k-th best v_w among week w's free agents whose "
        "team plays in week w+h (the code's floor on a flat later-week number). Target: the points scored in "
        "week w+h by the free agent with the best v_{w+h} among players on no roster in week w+h's matchups "
        "(free through every run of that week: obtainable at no contest). Beside it, the upper reading: the "
        "same among players on no roster in week w+h-1's matchups (before that week's runs; contested). "
        "Objective: mean squared error of floor_k against the target over cells (the target's own noise is the "
        "same for every k), and the bias. Grid k = 1..12 (whole ranks). Readings: pooled optimum with a "
        "bootstrap over season-weeks (1,000 draws), walk-forward picks (2024 from 2023, 2025 from 2023-24, 2026 "
        "from 2023-25), plateau centre (ranks within 1 SE of the best). Cells: position, horizon, weeks 1-6 / "
        "7-12 / 13-17. A cell keeps its own rank only if its optimum is over 2 SE of the difference from the "
        "pooled one. Targeted rows: cells where floor_k differs from floor_4 by 0.5+ points."),
    "block_full_gain": (
        "block_value.FULL_GAIN (2.0): P(a team adds a dropped player) = min(1, gain / G). Events: a player on "
        "roster A in week w-1's matchups and not on A in week w's, with a week-w row, not in a trade that week "
        "or the one before; one row per other team r: gain = r's best skill lineup (week w-1's roster, week-w "
        "numbers) with him less without; added = he is on r's roster in week w's matchups. Objective: Brier "
        "score of min(1, gain/G) (and log loss, clipped at 0.001), plus the ratio of expected to realised "
        "handed points, sum(P x gain) / sum(added x gain), the quantity block_value prices. Grid G = 0.5, 1, "
        "1.5, 2, 3, 4, 6, 8, 12, 16, 24, 32, 48, 64, never (P = 0); refined at half steps round the optimum. "
        "Bootstrap over dropped player-weeks. Walk-forward picks by season. Cells: r is A's opponent in week w "
        "(the block's own event), position, week bands, gain 0.5+ only. Targeted rows: gain 0.5+."),
    "slot_switch": (
        "model.SLOT_SWITCH_MIN (0.5), on a stand-in (no auto-sub slot worth in the replay: projected gap). "
        "Pairs: each league team-week's best skill lineup on v; each bench player with a number against the "
        "weakest starter whose spot he fits; gap = starter's v less his. The bar's question is whether a "
        "projected edge under x is worth a switch: realised edge (a of the higher-v player less the lower) by "
        "gap. Value of a bar x = sum of realised edges of pairs with gap >= x (pairs under the bar are left "
        "alone, which realises 0 by definition of an arbitrary pick: half the edge either way), a team-season. "
        "Grid 0 to 1.5 by 0.125. Bootstrap over team-weeks; walk-forward picks; cells by position, week band, "
        "starters' level. Targeted rows: pairs with gap under 0.5."),
    "game_length": (
        "gameclock.GAME_LENGTH (4 h): a fact check. Play-by-play 2024-25 (<pad>/pbp): each game's last play's "
        "time of day less its kickoff. A game is called final GAME_LENGTH after kickoff; the cost of too short "
        "is a game called final while it is on (a score read as final, the final-whistle build fired early), "
        "of too long a later build. Derived: the smallest quarter hour by which 99.5%+ of games have ended "
        "(walk-forward: the value 2024 picks, scored on 2025), with the share over by 3.5, 3.75, 4, 4.25 h; "
        "overtime games as their own cell."),
    "stash_inherit": (
        "good_stash.INHERIT (0.7): the fallback share of a lead's healthy number credited to his backup when "
        "the forced-Out run can't serve. Events: reports/research_stash_if_sits.json (321 events 2021-26, the "
        "lead sat, the backup's points). Derived: the ratio that minimises absolute error of ratio x lead's "
        "healthy number, by position (walk-forward ratios are in the file), against 0.7; cells RB, WR, TE "
        "(under 300 rows each: thin, stated)."),
    "claim_risk": (
        "stakes' no-history claim risk (0.25; 0.6 when trending adds pass HOT_ADDS): P(a rival claims him at a "
        "run). Data: <pad>/r2/seats.json claims (1,436 candidate rows: the top free agents at each position "
        "at a week's run, claimed or not). Derived: the claim rate, by position, rank and run, with a Wilson "
        "interval; Brier against 0.25. The trending split can't be replayed (trending adds are logged only "
        "since the ledger): named for logging."),
}


def register():
    r = protocol.Registry(REG)
    for idea, spec in IDEAS.items():
        if r.primary(idea) is None:
            r.register(idea, "derive", primary=True, spec="PRIMARY. " + (WORLD if idea in ("repl_rank", "block_full_gain", "slot_switch") else "") + spec)
    if ("repl_rank", "kdef") not in r._reg:
        if True:
            r.register("repl_rank", "kdef", primary=False, spec=(
                "Registered after the first RB/WR/TE scores were seen (so never adoptable alone; reported). The same "
                "floor replay for K and DEF on Stage 5's model rows (<pad>/stage5/kdef_rows.json: our number and the "
                "points scored, 2023-26), same target, grid, bootstrap and cells. Also added after the first scores, "
                "inside the primary's record: the like-for-like reading (target = the obtainable free agent's own "
                "number that week, the floor's basis) and the absolute-error reading; a refined FULL_GAIN grid "
                "(80, 112, 160, 192, 256); SLOT_SWITCH_MIN on every same-position pair of neighbours 2021-26 "
                "(73,458 pairs) because the league's 1,064 bench pairs can't separate bars under 0.75."))
    return r


if __name__ == "__main__":
    register()
    print("registered", REG)
