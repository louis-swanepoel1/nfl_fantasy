"""Derived later-week delivery settings behind one switch (standard library). Job 7 of "every number derived".

reports/derived_later.md, registry reports/registry/derive_later_clocks_20261229.jsonl. Only constants whose
registered primary passed protocol.verdict (season rule season-guard-r3-2026-12-25) AND whose derived value differs
from today's are here. Of the nine ideas only later_delivery (joint_nested_delivered) passed: "adopt with guard",
2-SE path, weekly miss size +0.63% (z 5.97), starters +0.74% (z 4.27), close-pair pick-right +0.25 points (z 7.4),
one season clearly worse (2022, z -2.24: a season-guard entry is proposed in the report, not written). Every other
constant of the job (QB clip, neutral game, coming cut, practice day, final-report lead, return horizon, range and
odds settings) failed, was not run, is not adoptable yet or derived today's value: no entry and no code.

OFF (ON = False): get() hands every reader today's value, the very object passed, so every number is as before.

The values are the nested walk-forward picks for 2027 (each season 2021-26 scored at the value best on the seasons
before it). What a switch-on needs, per name:
  - delivery.PRIOR, delivery.STARTER_SNAP, delivery.RETURN_GAMES (SERVED): the shrinkage weight and the starter and
    returner states behind the position and state cells. No served number reads them: delivery.delivery() serves
    TABLE["pooled"] only; cell() is research. On, they move research_delivery.py's fit and delivery.starter(); the
    stored TABLE cells move only on a refit (python scripts/research_delivery.py params).
  - delivery.MIN_LEVEL, delivery.MIN_P_PLAY, delivery.HORIZONS (HELD): the population the pooled factor is fitted on
    and where it flattens (today 5 weeks out, derived 15). These are the only three that reach a served number, and
    they carry the OBJECTIVE CONFLICT: the same arm makes the rest-of-season sum's miss size worse, 24.48 -> 25.14,
    -2.69% (z -5.64), and scored / delivered moves from 0.999 to 1.087 (weekly MAE with zeros rewards a factor under
    the mean; the factor is read by sums: value, drop cost, bids, trades). On the sum alone today's 3 / 0.5 / 5 sit
    inside the plateau (diagnostic served_ros_sum_objective). HELD, they keep today's value even with ON set, until
    the owner settles which measure decides. HORIZONS also needs TABLE["pooled"] refitted to 15 horizons first:
    delivery() reads TABLE["pooled"][min(h, HORIZONS[-1])], and today's table stops at 5.
No name here is a Base or Blend input: no FIELDS_VERSION bump, no data/training repack, no blend-train rebuild.
"""
from __future__ import annotations

ON = False      # the owner's word only (reports/owner_decisions.jsonl); none given for derived_later yet

# constant -> the value the nested walk picks for 2027 (registry idea later_delivery; today's value in the comment)
DERIVED = {
    "delivery.PRIOR": 100000.0,                                  # today 3000.0: published points of weight on the parent
    "delivery.STARTER_SNAP": {"RB": 0.35, "WR": 0.85, "TE": 0.45},  # today RB 0.5, WR 0.65, TE 0.6
    "delivery.RETURN_GAMES": 16,                                 # today 3: team games back that make him a returner
    "delivery.MIN_LEVEL": 12.0,                                  # today 3.0: level from which a row is fitted
    "delivery.MIN_P_PLAY": 0.0,                                  # today 0.5: chance of playing from which a row is fitted
    "delivery.HORIZONS": tuple(range(1, 16)),                    # today (1, 2, 3, 4, 5): the table flattens 15 weeks out
}

# the names a switch-on serves: the three that move research cells only (no served number reads them)
SERVED = ("delivery.PRIOR", "delivery.STARTER_SNAP", "delivery.RETURN_GAMES")

# held back even when ON: the three that reach the served pooled factor (the objective conflict; HORIZONS also needs
# the table refitted to 15 horizons). Releasing one needs the owner's word on which measure decides.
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
