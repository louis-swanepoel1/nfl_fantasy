"""Derived small decision bars behind one switch (standard library).

Derivation job 8 (reports/derived_bars.md; registry reports/registry/derive_small_bars_20261229.jsonl, registered
by scripts/dev/smallbars/register.py in commit e2d517c8; verdicts reports/runs/derive-small-bars/r1-verdicts.json)
read the small waiver, stakes, bid, trade, simulation-budget and spikes bars from this league's 2023-26 history under
the registered rule: a nested walk-forward pick, the sound path with protocol.season_check. Only a constant whose own
registered primary passed is in DERIVED; every other one stands at today's value with no reader here (no unused
switch).

ON since 29 Dec 2026 (owner, reports/owner_decisions.jsonl: "Switch on (Recommended)"). With ON False, get() hands
every reader today's value, the very object passed. What each entry moves when on:
  - waivers.NEIGHBOURS 12 -> 36 (idea claim_shape, primary neighbours_nested): the nearest past league claims
    waivers.BidModel.comparables reads a bid from. It moves the likely winning bid, its range and p90, so the
    suggested bid and the claim/wait/skip marks that read it. 36 against 12: +2.31 +/- 0.47 points a team-season
    (z 4.91), seasons 2023 z 0.48, 2024 z 5.51, 2025 z 2.20, 2026 z 0.51, targeted z 4.05; protocol.verdict adopt on
    the 2-SE path, no season below z -2 (no season guard); expected realised 0.69 x 2.31 = 1.59 points a
    team-season. Readings: nested pick 36, pooled optimum "all" (bootstrap 95% 36 to all), plateau centre "all";
    36 is the nested pick (the value the earlier seasons choose). No Blend input: no FIELDS_VERSION bump.

HELD (derived differently or an owner card; never served, even with ON True, and no reader): see HELD's reasons.
Offline caches that key on the switch read state(): "" while off.
"""
from __future__ import annotations

ON = True       # the owner's word only (29 Dec 2026: "Switch on (Recommended)")

# constant -> the derived value (today's value in the comment)
DERIVED = {
    "waivers.NEIGHBOURS": 36,   # today 12: nearest past claims behind a bid (claim_shape / neighbours_nested)
}

# the registered idea whose primary passed, per DERIVED entry (tests/test_derived_bars.py checks the registry)
IDEA = {
    "waivers.NEIGHBOURS": "claim_shape",
}

# constant -> why its derived reading is not served (reports/derived_bars.md)
HELD = {
    "stakes.MIN_HELP": "owner card: the primary's 'never' (+1.48, z 3.96) rests on a frozen-roster drop cost, not the "
                       "live DropCost floor, and would switch off every stream; with the live drop rule 'never' loses "
                       "1.16 (z -2.57) and the optimum 0.03 rests on 20 moves in 17 team-seasons (under 30); today's "
                       "0.005 decides as 0 to 0.01 before a week starts (registry disposition line, post hoc)",
    "stakes.LATER_MIN": "the data can't derive it: nested pick 1.0 (later_value_v2, z 1.01) changes 3 decisions in "
                        "3 team-seasons, under 30; log each board's plan steps with gain_ros and weekly gains",
    "stakes.LATER_ROS_MIN": "the twin of LATER_MIN (a tenth of it): same verdict",
    "waivers.STREAM_CHAIN": "owner card: diagnostic reads 1-2 (2nd claim +0.02, z 0.27; 3rd -0.28, z -8.2, the "
                            "held-back dollar); no registered primary",
    "waivers.CONTEST_FALLBACK": "owner card: no cost side, so points set no rate (diagnostic only)",
    "trades.MIN_CAL_TRADES": "not derived: pooled optimum 20 (+0.0029 imbalance, z 1.37, 9 trades), nested picks "
                             "20/6/6/20 score -0.001 (z -0.63); 30 trades can't place it; today's 10 is the control",
}


def get(name: str, today):
    """Today's value (the very object passed) while the switch is off, or for a name not in DERIVED; else the
    derived value. A HELD name is never in DERIVED, so it always reads today's."""
    if not ON:
        return today
    return DERIVED.get(name, today)


def served() -> dict:
    """The values served now: {} while off, else DERIVED."""
    return dict(DERIVED) if ON else {}


def state() -> str:
    """The cache key of the switch: "" while off (today's keys unchanged), else the values on."""
    return repr(sorted(DERIVED.items())) if ON else ""
