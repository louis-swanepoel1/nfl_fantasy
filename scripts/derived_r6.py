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

Availability cuts (reports/availability_cuts.md; on the served chance of playing, which reads low for players who
matter: an unlisted player with a full final practice is served 92% and plays 98-99.6%):
    IN_DOUBT_P       status: an unlisted player under it is in doubt (today 0.95). Derived 0.45: between 45% and
                     95% an unlisted player sits less often than a player with no line at all.
    SLIGHT_MISS      status: an unlisted in-doubt starter under this served miss chance keeps only the star (today
                     0.10). Derived 0.55: under it he sits less often than the mildest listed starter.
    SUB_SOUND_P      status.sub_sound and waivers.plays_p (the Questionable line): "our model says he plays this
                     week" (today 0.5). Derived 0.60, the plateau centre; the same rule as 0.5 on all but one row
                     of six seasons (nobody is served 45-62%). DropCost's later weeks read the return curve: 0.5.

The chance of playing, recalibrated (reports/play_chance_calib.md; owner, 23 Dec 2026: "Recalibrate the chance first"):
    PLAY_CALIB       play_calib: an RB/WR/TE's own chance from a final-report line reads the layer fitted on the
                     players fantasy teams use (data/play_calib.json) in place of the report table's number.
    PLAY_CALIB_CUTS  the cuts re-derived on that chance: SLIGHT_MISS 0.70 (no unlisted player on a roster sits as
                     often as the mildest listed one, so he keeps the star only). IN_DOUBT_P stays 0.95 (inside
                     the interval; on the recalibrated chance it stars 176 unlisted rows in six seasons, not 2,698)
                     and SUB_SOUND_P stays 0.5. Read only while PLAY_CALIB is on; and while PLAY_CALIB is on the
                     three served-scale values above are never read (they belong to the chance as served today).
    PLAYS_HURT       plays_hurt (reports/plays_hurt.md; owner, 23 Dec 2026: "Add plays-hurt discount, then both"): a
                     listed RB/WR/TE's number if he plays x (1 - d) by his final practice line
                     (data/plays_hurt.json), this week only. Read only while PLAY_CALIB is on (alone it is harmful
                     on listed starters); named, like the other two. The pair: ON = {"PLAY_CALIB", "PLAY_CALIB_CUTS",
                     "PLAYS_HURT"}.
    PLAY_CALIB_QBK   play_calib's QB/K layer (reports/play_calib_qb_k.md): a kicker's own chance reads his position's
                     layer (data/play_calib_qbk.json; K adopted on Brier, QB failed the points leg and has no
<<<<<<< HEAD
                     layer in the file). On for K (owner, 24 Dec 2026: "Switch on for K"); named; read only while
                     PLAY_CALIB is on. QB stays off (no layer in the file). QB and K keep today's slight-miss cut
                     (0.10) either way.
=======
                     layer in the file). OFF; named; read only while PLAY_CALIB is on. QB and K keep today's
                     slight-miss cut (0.10) either way.

The QB in-doubt cut (reports/registry/qb_in_doubt_cut.json; scripts/dev/qbdoubt/):
    QB_IN_DOUBT_P    status.in_doubt_p("QB"): an unlisted QB under it is in doubt (today the shared 0.95). Derived
                     0.83 (nested walk-forward pick on 2021-25; pooled optimum and plateau centre 0.83): over it an
                     expected-starter QB sits under 5% of the time, the in-doubt rule's meaning. A flag cut only: no
                     chance of playing and no projection moves. OFF; named (`ON = True` does not reach it). Read on
                     the QB's served chance, which play_calib never recalibrates, so it does not depend on
                     PLAY_CALIB; named on, it also wins over IN_DOUBT_P for a QB. SLIGHT_MISS stays 0.10 for a QB.
>>>>>>> origin/claude/qb-in-doubt
"""
from __future__ import annotations

VALUES = {
    "REPL_RANK": {"RB": 1, "WR": 1, "TE": 1},
    "REPL_RANK_KDEF": {"K": 1, "DEF": 1},
    "FULL_GAIN": {"RB": 112.0, "WR": 112.0, "TE": 112.0},   # QB not measured: today's 2.0 (owner, 23 Dec 2026)
    "SLOT_SWITCH_MIN": 0.0,
    "INHERIT": {"RB": 0.99, "WR": 0.64, "TE": 0.33},
    "IN_DOUBT_P": 0.45,
    "SLIGHT_MISS": 0.55,
    "SUB_SOUND_P": 0.60,
    "PLAY_CALIB": True,
    "PLAY_CALIB_CUTS": {"SLIGHT_MISS": 0.70},
    "PLAYS_HURT": True,
    "PLAY_CALIB_QBK": True,
    "QB_IN_DOUBT_P": 0.83,      # status.in_doubt_p("QB"); named only, off (not in ON)
}
SERVED_SCALE = ("IN_DOUBT_P", "SLIGHT_MISS", "SUB_SOUND_P")     # derived on today's served chance of playing


def named_on(name: str) -> bool:
    """Switched on by name. The play-chance switches change the scale every availability cut is read on, so
    `ON = True` (every derived constant) does not reach them: they are named, or off."""
    return isinstance(ON, (set, frozenset, tuple, list)) and name in ON


def availability_cut(name: str, today):
    """One of the availability cuts on the scale the chance is served on: with PLAY_CALIB on, the cut re-derived on
    the recalibrated chance when PLAY_CALIB_CUTS is on too, else today's value (a served-scale derived value would
    be wrong there); with PLAY_CALIB off, `value(name, today)` as before."""
    if named_on("PLAY_CALIB"):
        return VALUES["PLAY_CALIB_CUTS"].get(name, today) if named_on("PLAY_CALIB_CUTS") else today
    return value(name, today)
# Derived and equal to today's value (no entry needed): gameclock.GAME_LENGTH 4 h; stakes' no-history claim risk 0.25;
# coming.P_BACK_AVAILABLE 0.5 (the return curve is calibrated; pick-right peaks at 0.5, interval 0.45 to 0.55).
# On by the owner's word (23 Dec 2026, option cards): block FULL_GAIN at RB/WR/TE, good-stash INHERIT; the play-chance
# pair, PLAY_CALIB with its cuts and PLAYS_HURT ("Review, then on"); 24 Dec 2026: PLAY_CALIB_QBK, the kicker layer
# ("Switch on for K"). Kept off: SLOT_SWITCH_MIN ("Keep 0.5"),
# REPL_RANK and REPL_RANK_KDEF (a season replay of adds and drops decides first); the served-scale availability cuts
# (IN_DOUBT_P 0.45, SLIGHT_MISS 0.55, SUB_SOUND_P 0.60) are never read while PLAY_CALIB is on.
ON: frozenset | bool = frozenset({"FULL_GAIN", "INHERIT", "PLAY_CALIB", "PLAY_CALIB_CUTS", "PLAYS_HURT",
                                   "PLAY_CALIB_QBK"})


def is_on(name: str) -> bool:
    return ON is True or (isinstance(ON, (set, frozenset, tuple, list)) and name in ON)


def value(name: str, today, key=None):
    """Today's value, or the derived one when `name` is switched on. A per-key value (by position) falls back to
    today's for a key the derivation didn't cover."""
    if name not in VALUES or not is_on(name):
        return today
    v = VALUES[name]
    return v.get(key, today) if isinstance(v, dict) else v
