"""Derived keeper and stash values behind one switch (standard library). Off.

Job 6 of the derivation series (reports/derived_keeper.md, registry
reports/registry/derive_keeper_bars_20261229.jsonl) read the keeper and stash values from the data under the
registered rule: the nested walk-forward pick, the sound path with the season check. Only constants whose own
registered primary passed protocol.verdict AND whose nested value differs from today's are here; every other value
stands at today's with no entry (ROOKIE_COMP_PICK, UNDRAFTED_PICK, STASH_MIN_ADD and CONTENDER_P failed the sound
path; DYN_CAP derived equal to today's; MARKET_MIN_TRADES and MARKET_BOUNDS are NOT DERIVABLE, 3 pick-only trades
against a floor of 30; STASH_GAIN_1/2, FA_ROUND, list lengths and POSSIBLE_P are owner or league values).

Off (ON = False), get() hands every reader today's value, the very object passed, so every field and number is as
before. Flipping ON is the owner's word only. What each entry moves:
  SERVED (applied by flipping ON):
  - keepers.DYN_MAX_AGE (365, today 45): keepers.load_dynasty, the live WR prospect input. A dynasty page up to 365
    days old is read instead of the fill. Bites only when the weekly scrape has been broken for over 45 days; then
    the WR prospect projection, keeper rows, stash list and trade keeper values read the stale rank. The training
    pack (keepers_fit.pack_dynasty, data/training/dyn_ranks.json.gz) reads it too, but every packed season-end rank
    is 2 days old, so a repack is identical: no refit.
  - keepers.STASH_SUGGEST_ADD (35.0, today 3.0): waivers.price_stashes, the one suggested keeper stash (display and
    one suggestion; no bid, drop or verdict). At 35 no stash is suggested in the replay: switching on removes the
    suggestion the owner asked for (7 Dec 2026), so it needs his word on that, not only on the switch.
  HELD (in DERIVED, read by an offline fit only; flipping ON alone changes no served number):
  - keepers.RELEVANT_PPG (bars x 0.875 at QB/RB/WR/TE, today x 1.0; K and DEF unscored, today's): the carryover
    training filter in keepers_fit.pairs, behind data/keepers_params.json (carryover and, through the prospect
    model's carryover comparator, prospect). Applied only by a refit with ON:
        python scripts/keepers_fit.py && python scripts/keepers_fit.py prospect
No entry has a season below z -2 on its nested verdict: no season-guard entry is proposed.
"""
from __future__ import annotations

ON = False      # the owner's word only

SERVED = ("keepers.DYN_MAX_AGE", "keepers.STASH_SUGGEST_ADD")
HELD = ("keepers.RELEVANT_PPG",)

# constant -> the value the nested walk picks for 2027 (today's value in the comment)
DERIVED = {
    "keepers.DYN_MAX_AGE": 365,          # today 45: days a dynasty page stays usable (2-SE, z +3.15)
    "keepers.STASH_SUGGEST_ADD": 35.0,   # today 3.0: keeper points a suggested stash adds (sound, z +0.97)
    "keepers.RELEVANT_PPG": {"QB": 8.75, "RB": 5.25, "WR": 5.25, "TE": 4.375,   # today 10, 6, 6, 5 (sound, z -0.08)
                             "K": 5.0, "DEF": 4.0},                             # K, DEF: today's (not scored)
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
