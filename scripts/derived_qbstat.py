"""Derived QB stat-line constants behind one switch (standard library).

The QB stat-line derivation (reports/research_qb_statline.md, registry
reports/registry/qb_statline_20261228.jsonl) read these values from the data under the registered
rule: a nested walk-forward pick on earlier seasons, the sound path with the season check. Only
constants whose own primary passed are here, and of the ones that reach the served QB number only
those the joint primary (idea qb_statline, variant joint_nested_served) supports; every other
constant stands at today's value with no code (no unused switch).

ON is one bare switch, ON by the owner's word of 28 Dec 2026 ("Switch on all six",
reports/owner_decisions.jsonl), after the registered primary passed again on this branch's Base QB (calib-season
round 4, reports/registry/calib_season_r4_20261228.jsonl, served_qb_joint_nested_on_branch: sound path, pooled
z -0.44, targeted z -0.45, pick-right z -0.16, no season 2021-26 below z -2; reports/calib_season_on.md
"Round 4, task 1"). Off, get() hands every reader today's value, the very object passed, so every field and number
is identical to before. What the switch-on needed (done in round 4, task 1):
  - qb_proj.K_GAMES, qb_proj.K_DEF, qb_proj.CAL_SEASONS, qb_proj.SEASON_WEIGHT (the four together:
    the joint primary passed with all four, and was not run on any other set): they move qb_proj's
    projection, so the stored QB row field qb_own (a served Base QB input, own_model.FEATURES['QB'])
    moves on every QB row. own_model.FIELDS_VERSION 22 covers it and data/training is repacked (the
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
    switch-on also adds a data/season_guard.json entry for it (qb_rush_k_scr_db, season 2026). No FIELDS_VERSION bump, no repack, no Blend rebuild.
  - qb_quality.PPT_EFFECT: display only (qb_quality.pts_effect -> players[].qb.pts_effect, which
    display.STRIP_QB removes from the public board). No stored field, no served number, no Blend
    store. Passed on the sound bar only, with no measured gain (z -0.62).
Offline row caches that store qb_own key on state() ("" while off): matrix.cached_rows re-makes a cached week
whose QB rows carry another stamp() (QB_STAMP_FIELD); own_model_eval's row cache keys on state() and reads the
switched-on qb_own of the 2026 weeks and the wide window's 2012-20 rows from overlay_path() (made by
scripts/dev/calibseason/r4_repack.py from the harness's 2027-value files); the 2020-25 packs carry it.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ON = True       # the owner's word only (28 Dec 2026: "Switch on all six")

# constant -> the value the nested walk picks for 2027 (2013-26 scored; today's value in the comment)
DERIVED = {
    "qb_proj.K_GAMES": 3,            # today 6: games of league-average evidence behind per-game rushing rates
    "qb_proj.K_DEF": 12800,          # today 400: dropbacks of league evidence behind opponent rates
    "qb_proj.CAL_SEASONS": 8,        # today 3: seasons behind the per-stat calibration
    "qb_proj.SEASON_WEIGHT": (1.0, 3.0, 9.0),   # today (1, 0.5, 0.25): searched as (1, d, d*d), d 3
    "qb_rush.K_SCR_DB": 12,          # today 150: dropbacks of league evidence behind his scramble rate
    "qb_quality.PPT_EFFECT": 1.0,    # today 0.63: share of the points-per-target pass-through (display)
}


# The state the committed packs were made under: data/training/rows_2020-25 hold qb_own with the six values on
# (scripts/dev/calibseason/r4_repack.py packs) and carry no stamp, so the other state would read mixed QB numbers.
PACKS_ON = True


def check_packs() -> None:
    """Refuse to read data/training under the other switch state (the packs are not stamped). Flipping ON needs the
    packs re-made (matrix.py pack under that state, or r4_repack.py packs) and PACKS_ON set with them."""
    if ON != PACKS_ON:
        raise RuntimeError(
            f"data/training/rows_2020-25 hold qb_own made with derived_qbstat {'on' if PACKS_ON else 'off'}, the "
            f"switch is {'on' if ON else 'off'}: re-make the packs under this state and set derived_qbstat.PACKS_ON")


def get(name: str, today):
    """Today's value (the very object passed) while the switch is off; else the derived value.
    A name with no derived value keeps today's."""
    if not ON:
        return today
    return DERIVED.get(name, today)


def state() -> str:
    """The cache key of the switch: "" while off (today's keys unchanged), else the values on."""
    return repr(sorted(DERIVED.items())) if ON else ""


QB_STAMP_FIELD = "qb_dq"     # a cached matrix row's switch stamp (QB rows only, only while on)


def stamp() -> str:
    """A short fingerprint of state(): "" while off."""
    st = state()
    return hashlib.sha1(st.encode()).hexdigest()[:10] if st else ""


def overlay_path(cache_dir) -> Path:
    """The switched-on qb_own of every offline QB row ({"six": {key: v}, "wide": {key: v}}), keyed on stamp()."""
    return Path(cache_dir) / "qbstat_own" / f"{stamp()}.json"


def row_key(r: dict, gsis) -> str:
    """scripts/dev/qbstat/walk.key's key: season|week|gsis|team."""
    return f"{r['season']}|{r['week']}|{gsis}|{r['team']}"


def overlay(rows: list, cache_dir, gsis_of) -> int:
    """Set qb_own on QB rows from overlay_path() while on (rows marked "_wide" read the wide map); returns the count
    set. Off: nothing (0). On with no overlay file: FileNotFoundError (an offline walk never mixes off and on)."""
    if not ON:
        return 0
    p = overlay_path(cache_dir)
    if not p.exists():
        raise FileNotFoundError(f"{p} missing: run scripts/dev/calibseason/r4_repack.py overlay")
    maps = json.loads(p.read_text())
    n = 0
    for r in rows:
        if r.get("pos") != "QB":
            continue
        v = maps["wide" if r.get("_wide") else "six"].get(row_key(r, gsis_of(r)))
        if v is not None:
            r["qb_own"] = v
            n += 1
    return n
