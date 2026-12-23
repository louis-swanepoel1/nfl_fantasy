"""Redo R6 (derivation protocol, reports/redo_r6_sweep.md): the derived values of constants no earlier redo job
re-derived, behind one switch. `ON` names the values switched on (empty: every rule reads today's value, the
control; `True`: all). Each constant's owner module reads `value(name, today, key)`. A switch changes only on
the owner's word. Standard library.

    REPL_RANK        waivers: the drop cost's floor, the k-th best free agent (today 4). Derived 1 at RB, WR, TE:
                     the best free agent a week on scores what this week's best one is projected for.
    REPL_RANK_KDEF   the same for K and DEF (today 4; derived 1). Registered after the first scores: its own name,
                     so it is switched on its own.
    FULL_GAIN        block_value: P(a team adds a dropped player) = min(1, gain / FULL_GAIN) (today 2.0).
                     Derived 112: a dropped player was added by a given other team 3-8% of the time at any gain.
    SLOT_SWITCH_MIN  model: the lineup-reshape bar (today 0.5). Derived 0: any projected edge is worth taking.
    INHERIT          good_stash: the fallback share of the lead's healthy number (today 0.7), by position.
"""
from __future__ import annotations

VALUES = {
    "REPL_RANK": {"RB": 1, "WR": 1, "TE": 1},
    "REPL_RANK_KDEF": {"K": 1, "DEF": 1},
    "FULL_GAIN": 112.0,
    "SLOT_SWITCH_MIN": 0.0,
    "INHERIT": {"RB": 0.99, "WR": 0.64, "TE": 0.33},
}
# REPL_RANK and REPL_RANK_KDEF stay off (23 Dec 2026). Owner: "Replay first, then on"; the season replay failed rank 1
# at both (reports/repl_rank_replay.md: RB/WR/TE pooled z -1.04, 2026 z -1.14, no rank under 4 passes; K/DEF 2026
# z -2.37, ranks 2 and 3 pass). Neither name goes into ON without a new replay and the owner's word.
# Derived and equal to today's value (no entry needed): gameclock.GAME_LENGTH 4 h; stakes' no-history claim risk 0.25.
ON: frozenset | bool = frozenset()


def is_on(name: str) -> bool:
    return ON is True or (isinstance(ON, (set, frozenset, tuple, list)) and name in ON)


def value(name: str, today, key=None):
    """Today's value, or the derived one when `name` is switched on. A per-key value (by position) falls back to
    today's for a key the derivation didn't cover."""
    if name not in VALUES or not is_on(name):
        return today
    v = VALUES[name]
    return v.get(key, today) if isinstance(v, dict) else v
