"""Redo R6 (derivation protocol, reports/redo_r6_sweep.md): the derived values of constants no earlier redo job
re-derived, behind one switch. `ON` names the values switched on (empty: every rule reads today's value, the
control; `True`: all). Each constant's owner module reads `value(name, today, key)`. A switch changes only on
the owner's word. Standard library.

    REPL_RANK        waivers: the drop cost's floor, the k-th best free agent (today 4). Derived 1 at RB, WR, TE:
                     the best free agent a week on scores what this week's best one is projected for.
    REPL_RANK_KDEF   the same for K and DEF (today 4; derived 1). Registered after the first scores: its own name,
                     so it is switched on its own.
    FULL_GAIN        block_value: P(a team adds a dropped player) = min(1, gain / FULL_GAIN) (today 2.0).
                     Derived 112 at RB, WR, TE: a dropped player was added by a given other team 3-8% of the time
                     at any gain. QB isn't measured and keeps 2.0 (owner, 23 Dec 2026: "Derived for RB/WR/TE, QB
                     stays").
    SLOT_SWITCH_MIN  model: the lineup-reshape bar (today 0.5). Derived 0: any projected edge is worth taking.
    INHERIT          good_stash: the fallback share of the lead's healthy number (today 0.7), by position.
"""
from __future__ import annotations

VALUES = {
    "REPL_RANK": {"RB": 1, "WR": 1, "TE": 1},
    "REPL_RANK_KDEF": {"K": 1, "DEF": 1},
    "FULL_GAIN": {"RB": 112.0, "WR": 112.0, "TE": 112.0},   # QB not measured: today's 2.0 (owner, 23 Dec 2026)
    "SLOT_SWITCH_MIN": 0.0,
    "INHERIT": {"RB": 0.99, "WR": 0.64, "TE": 0.33},
}
# Derived and equal to today's value (no entry needed): gameclock.GAME_LENGTH 4 h; stakes' no-history claim risk 0.25.
# On by the owner's word (23 Dec 2026, option cards): block FULL_GAIN at RB/WR/TE, good-stash INHERIT. Kept off:
# SLOT_SWITCH_MIN ("Keep 0.5"), REPL_RANK and REPL_RANK_KDEF (a season replay of adds and drops decides first).
ON: frozenset | bool = frozenset({"FULL_GAIN", "INHERIT"})


def is_on(name: str) -> bool:
    return ON is True or (isinstance(ON, (set, frozenset, tuple, list)) and name in ON)


def value(name: str, today, key=None):
    """Today's value, or the derived one when `name` is switched on. A per-key value (by position) falls back to
    today's for a key the derivation didn't cover."""
    if name not in VALUES or not is_on(name):
        return today
    v = VALUES[name]
    return v.get(key, today) if isinstance(v, dict) else v
