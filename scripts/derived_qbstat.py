"""Derived QB stat-line constants behind one switch (standard library).

The QB stat-line derivation (reports/research_qb_statline.md, registry
reports/registry/qb_statline_20261228.jsonl) read these values from the data under the registered
rule: a nested walk-forward pick on earlier seasons, the sound path with the season check. Only
constants whose own primary passed are here, and of the ones that reach the served QB number only
those the joint primary (idea qb_statline, variant joint_nested_served) supports; every other
constant stands at today's value with no code (no unused switch).

ON is one bare switch. Off, get() hands every reader today's value, the very object passed, so
every field and number is identical to before. Switching on is the owner's word
(reports/owner_decisions.jsonl, 24 Dec 2026: "Re-score, then ask me") and needs first:
  - qb_proj.K_GAMES, qb_proj.K_DEF, qb_proj.CAL_SEASONS, qb_proj.SEASON_WEIGHT (the four together:
    the joint primary passed with all four, and was not run on any other set): they move qb_proj's
    projection, so the stored QB row field qb_own (a served Base QB input, own_model.FEATURES['QB'])
    moves on every QB row. own_model.FIELDS_VERSION is bumped and data/training repacked (the
    2020-25 packs and .cache/longhist re-made, as scripts/dev/qbstat/walk.py does), then Base QB
    refitted. QB is not a Blend position and no Blend store reads qb_own: no blend-train rebuild.
    Live readers move at once: matrix.py's own QB value, model.qb_ros (QB rest of season) and the
    QB-vs-defense card's rates (def_absences._qb_rates, through qb_proj._w). QBProjector caches
    its calibration and priors per object: build the projector after the switch is set.
    SEASON_WEIGHT d 3 weights a season one back 3x and two or more back 9x this one; the curve is
    flat (plateau centre d 1.0, equal weight), so the owner may prefer to drop it from the set
    (the diagnostic joint_minus_SEASON_WEIGHT fails the pick-right bar, z -1.15).
  - qb_rush.K_SCR_DB: no stored field and no served number (no build reads qb_rush; qb_proj owns
    QB rushing). Its own primary passed with one season clearly worse (2026, z -2.1), so a
    switch-on also adds a data/season_guard.json entry for it (proposed in the report, not
    written). No FIELDS_VERSION bump, no repack, no Blend rebuild.
  - qb_quality.PPT_EFFECT: display only (qb_quality.pts_effect -> players[].qb.pts_effect, which
    display.STRIP_QB removes from the public board). No stored field, no served number, no Blend
    store. Passed on the sound bar only, with no measured gain (z -0.62).
Offline row caches that store qb_own should key on state() ("" while off).
"""
from __future__ import annotations

ON = False      # the owner's word only

# constant -> the value the nested walk picks for 2027 (2013-26 scored; today's value in the comment)
DERIVED = {
    "qb_proj.K_GAMES": 3,            # today 6: games of league-average evidence behind per-game rushing rates
    "qb_proj.K_DEF": 12800,          # today 400: dropbacks of league evidence behind opponent rates
    "qb_proj.CAL_SEASONS": 8,        # today 3: seasons behind the per-stat calibration
    "qb_proj.SEASON_WEIGHT": (1.0, 3.0, 9.0),   # today (1, 0.5, 0.25): searched as (1, d, d*d), d 3
    "qb_rush.K_SCR_DB": 12,          # today 150: dropbacks of league evidence behind his scramble rate
    "qb_quality.PPT_EFFECT": 1.0,    # today 0.63: share of the points-per-target pass-through (display)
}


def get(name: str, today):
    """Today's value (the very object passed) while the switch is off; else the derived value.
    A name with no derived value keeps today's."""
    if not ON:
        return today
    return DERIVED.get(name, today)


def state() -> str:
    """The cache key of the switch: "" while off (today's keys unchanged), else the values on."""
    return repr(sorted(DERIVED.items())) if ON else ""
