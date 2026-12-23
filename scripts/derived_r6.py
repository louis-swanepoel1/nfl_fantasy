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

Availability cuts (reports/availability_cuts.md; on the served chance of playing, which reads low for players who
matter: an unlisted player with a full final practice is served 92% and plays 98-99.6%):
    IN_DOUBT_P       status: an unlisted player under it is in doubt (today 0.95). Derived 0.45: between 45% and
                     95% an unlisted player sits less often than a player with no line at all.
    SLIGHT_MISS      status: an unlisted in-doubt starter under this served miss chance keeps only the star (today
                     0.10). Derived 0.55: under it he sits less often than the mildest listed starter.
    SUB_SOUND_P      status.sub_sound and waivers.plays_p (the Questionable line): "our model says he plays this
                     week" (today 0.5). Derived 0.60, the plateau centre; the same rule as 0.5 on all but one row
                     of six seasons (nobody is served 45-62%). DropCost's later weeks read the return curve: 0.5.

Spare auto-subs (reports/autosub_any.md; owner, 23 Dec 2026: "a small tab at the bottom of 'this week' ranking
auto subs"):
    AUTOSUB_ANY      model.spare_auto_subs: today nothing (None). On: the auto-subs rule 5 leaves unused are
                     ranked behind starters NOT in doubt (board.auto_sub_ranks), by max(1 - chance, miss) x the
                     sub's expected points; `miss` is the rate a no-line starter-level player on the 53 sat,
                     2021-25 (0.8%; the 3.8% of availability_cuts.md counted reserve-list players). Worth 0 to
                     0.9 points a team-season: a display list, the owner's call.
"""
from __future__ import annotations

VALUES = {
    "REPL_RANK": {"RB": 1, "WR": 1, "TE": 1},
    "REPL_RANK_KDEF": {"K": 1, "DEF": 1},
    "FULL_GAIN": 112.0,
    "SLOT_SWITCH_MIN": 0.0,
    "INHERIT": {"RB": 0.99, "WR": 0.64, "TE": 0.33},
    "IN_DOUBT_P": 0.45,
    "SLIGHT_MISS": 0.55,
    "SUB_SOUND_P": 0.60,
    "AUTOSUB_ANY": {"miss": 0.008},
}
# Derived and equal to today's value (no entry needed): gameclock.GAME_LENGTH 4 h; stakes' no-history claim risk 0.25;
# coming.P_BACK_AVAILABLE 0.5 (the return curve is calibrated; pick-right peaks at 0.5, interval 0.45 to 0.55).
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
