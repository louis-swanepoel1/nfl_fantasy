"""Derived later-week delivery settings behind one switch (standard library). Job 7 of "every number derived".

reports/derived_later.md, registry reports/registry/derive_later_clocks_20261229.jsonl. Only constants whose
registered primary passed protocol.verdict (season rule season-guard-r3-2026-12-25) AND whose derived value differs
from today's are here. Of the nine ideas only later_delivery (joint_nested_delivered) passed: "adopt with guard",
2-SE path, weekly miss size +0.63% (z 5.97), starters +0.74% (z 4.27) for the cell-table arm (its +0.25 points of
pick-right came from each arm choosing its own close pairs and is retired; on one shared pair set it is 0), rest-of-season sums clearly worse in 2023 (z -3.35) and 2024 (z -2.31): data/season_guard.json later_delivery watches those totals. Every other
constant of the job (QB clip, neutral game, coming cut, practice day, final-report lead, return horizon, range and
odds settings) failed, was not run, is not adoptable yet or derived today's value: no entry and no code.

ON (owner, 29 Dec 2026: "Switch on anyway", chosen over keep off and re-test; reports/owner_decisions.jsonl):
all six values are served, none held. OFF (ON = False) get() hands every reader today's value, the very object passed, and delivery.TABLE
falls back to main's 5-horizon table (delivery.TABLE_TODAY), so off serves exactly today's numbers.

The values are the nested walk-forward picks for 2027 (each season 2021-26 scored at the value best on the seasons
before it). What each name moves:
  - delivery.PRIOR, delivery.STARTER_SNAP, delivery.RETURN_GAMES: the shrinkage weight and the starter and returner
    states behind the position and state cells (research only: delivery.cell); no served number reads them.
  - delivery.MIN_LEVEL, delivery.MIN_P_PLAY, delivery.HORIZONS: the population the served pooled factor is fitted on
    (level 12+, any chance of playing, not absence-priced) and where it flattens (15 weeks out). delivery.TABLE was
    refitted to these (python scripts/research_delivery.py params, 29 Dec 2026). The owner switched them on knowing
    the OBJECTIVE CONFLICT: job 7's cell arm, weekly +0.63% (z 5.97), rest-of-season sum 2.69% worse (z -5.64). What
    the board serves (reports/delivery_on.json, primary served_switch_on_walkforward): weekly +1.06% (z 9.21), sum
    1.49% worse (24.584 -> 24.950, z -2.61), pick-right 0 on one shared pair set, scored / delivered 0.993 -> 1.088;
    the sums read the factor (value, drop cost, bids, trades). Off, delivery.TABLE is main's (TABLE_TODAY).
  A season guard watches it (data/season_guard.json later_delivery, rest-of-season totals; 2023 z -3.35 and 2024 z -2.31 remembered).
No name here is a Base or Blend input: no FIELDS_VERSION bump, no data/training repack, no blend-train rebuild.
"""
from __future__ import annotations

ON = True       # the owner's word only: 29 Dec 2026 "Switch on anyway" (reports/owner_decisions.jsonl)

# constant -> the value the nested walk picks for 2027 (registry idea later_delivery; today's value in the comment)
DERIVED = {
    "delivery.PRIOR": 100000.0,                                  # today 3000.0: published points of weight on the parent
    "delivery.STARTER_SNAP": {"RB": 0.35, "WR": 0.85, "TE": 0.45},  # today RB 0.5, WR 0.65, TE 0.6
    "delivery.RETURN_GAMES": 16,                                 # today 3: team games back that make him a returner
    "delivery.MIN_LEVEL": 12.0,                                  # today 3.0: level from which a row is fitted
    "delivery.MIN_P_PLAY": 0.0,                                  # today 0.5: chance of playing from which a row is fitted
    "delivery.HORIZONS": tuple(range(1, 16)),                    # today (1, 2, 3, 4, 5): the table flattens 15 weeks out
}

# the names served while ON: all six (owner, 29 Dec 2026: "Switch on anyway")
SERVED = tuple(DERIVED)

# held back even when ON: none (the owner switched on the three that reach the served pooled factor too)
HELD = tuple(n for n in DERIVED if n not in SERVED)


def get(name: str, today):
    """Today's value (the very object passed) while the switch is off or the name is held; else the derived value.
    A name with no derived value keeps today's."""
    if not ON or name in HELD:
        return today
    return DERIVED.get(name, today)


def state() -> str:
    """The cache key of the switch: "" while off (today's keys unchanged), else the values on (held names left out)."""
    return repr(sorted((n, v) for n, v in DERIVED.items() if n not in HELD)) if ON else ""
