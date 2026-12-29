"""Derived keeper and stash values behind one switch (standard library). Off.

Job 6 of the derivation series (reports/derived_keeper.md, registry
reports/registry/derive_keeper_bars_20261229.jsonl) read the keeper and stash values from the data under the
registered rule: the nested walk-forward pick, the sound path with the season check. Only constants whose own
registered primary passed protocol.verdict AND whose nested value differs from today's are here; every other value
stands at today's with no entry (ROOKIE_COMP_PICK, UNDRAFTED_PICK, STASH_MIN_ADD and CONTENDER_P failed the sound
path; DYN_CAP derived equal to today's; MARKET_MIN_TRADES and MARKET_BOUNDS are NOT DERIVABLE, 3 pick-only trades
against a floor of 30; STASH_GAIN_1/2, FA_ROUND, list lengths and POSSIBLE_P are owner or league values).

keepers.DYN_MAX_AGE has NO entry (PM review, 29 Dec 2026): its primary passed (2-SE, z +3.15), but the value the
rule picks is a grid edge, which the registered rule forbids: 365 on the registered grid, 730 when extended, where no
held-out WR is ranked at all (the "everyone unranked" reading). The rule says 45 is too short but pins no number;
the diagnostic's 330 days (the last age at which a stale rank beats an unranked reading, z +2.36) is a variant and
cannot adopt. Today's 45 stands until the owner chooses (reports/derived_keeper.md, Job 6).

Off (ON = False), get() hands every reader today's value, the very object passed, so every field and number is as
before. Flipping ON is the owner's word only. What each entry moves:
  SERVED (applied by flipping ON):
  - keepers.STASH_SUGGEST_ADD (35.0, today 3.0): waivers.price_stashes, the one suggested keeper stash (display and
    one suggestion; no bid, drop or verdict). At 35 no stash is suggested in the replay: switching on removes the
    suggestion the owner asked for (7 Dec 2026), so it needs his word on that, not only on the switch.
  HELD (in DERIVED, read by an offline fit only; flipping ON alone changes no served number):
  - keepers.RELEVANT_PPG (bars x 0.875 at QB/RB/WR/TE, today x 1.0; K and DEF unscored, today's): the carryover
    training filter in keepers_fit.pairs, behind data/keepers_params.json (carryover and, through the prospect
    model's carryover comparator, prospect). Applied only by a refit with ON:
        python scripts/keepers_fit.py && python scripts/keepers_fit.py prospect
    0.875 is the pick of all seasons (the value the registered rule proposes for 2027). The verdict that passed
    (sound, pooled z -0.08) scores the nested path, whose seasons each picked 1.25, not 0.875. Held fixed at 0.875
    (fits still walk-forward) it scores pooled z +0.31 with ONE season clearly worse, 2023 at z -2.48: under the
    owner's rule (25 Dec 2026, one clearly worse season adopts with a season guard) switch-on adds the
    SEASON_GUARD entry below to data/season_guard.json (the derived_qbstat precedent). Not added while off.
"""
from __future__ import annotations

ON = False      # the owner's word only

SERVED = ("keepers.STASH_SUGGEST_ADD",)
HELD = ("keepers.RELEVANT_PPG",)

# constant -> the value the nested walk picks for 2027 (today's value in the comment)
DERIVED = {
    "keepers.STASH_SUGGEST_ADD": 35.0,   # today 3.0: keeper points a suggested stash adds (sound, z +0.97)
    "keepers.RELEVANT_PPG": {"QB": 8.75, "RB": 5.25, "WR": 5.25, "TE": 4.375,   # today 10, 6, 6, 5 (sound, z -0.08)
                             "K": 5.0, "DEF": 4.0},                             # K, DEF: today's (not scored)
}

# constant -> the season its fixed derived value was clearly worse in (z < protocol.SEASON_BLOCK_Z); switch-on adds
# each to data/season_guard.json (owner, 25 Dec 2026). The entry is absent from that file while the switch is off.
SEASON_GUARD = {
    "keepers.RELEVANT_PPG": {"season": 2023, "pair": "1.0->0.875", "z": -2.48,
                             "basis": "fixed at 0.875, fits walk-forward (inputs.py score)"},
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
