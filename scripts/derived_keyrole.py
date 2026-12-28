"""Derived key-role constants behind one switch (standard library). Job 5 of "every number derived".

reports/research_key_role.md, registry reports/registry/key_role_20261228.jsonl: each value is the nested
walk-forward pick (each season 2021-26 scored at the value best on the seasons before it; the value here is the pick
on 2021-26) and passed its registered primary (protocol.verdict with the season check). Constants that did not pass,
or whose pick is today's value, are not here (no unused switch); they stand, with the curve in the report.

ON is one bare switch for all three groups. Off, get() hands every reader today's value, the very object passed, so
every number and sign is identical to before. Switching on is the owner's word (reports/owner_decisions.jsonl,
24 Dec 2026: "Re-score, then ask me"). What a switch-on needs, per constant:

GROUP A
  - spikes.SNAP_STEP, spikes.SHARE_STEP (Waivers "Players to gamble on", the 'snap' and 'usage' signs; display
    only): no stored field, no served number, no FIELDS_VERSION bump, no repack, no Blend rebuild. BUT the rates the
    signs show (spikes.RATE['snap'], RATE['usage']) were measured at today's cuts and must be re-measured at these
    first: the looser cuts flag about three times the rows at a lower hit rate (still above the position's rate).
    The list is capped at spikes.MAX_ROWS and ranked by rate, so the cut mostly changes who is eligible.
    SHARE_STEP at WR and TE passed on the sound bar only, each with one season clearly worse (2023): a switch-on
    adds a data/season_guard.json entry for it (proposed in the report, not written).
  - returns.LEAD, returns.INFLATED (who counts as an absent first choice, and which teammate's role counts as
    inflated: the fill-in's later-weeks card through Returns.adjust's share factor): no stored field, no
    FIELDS_VERSION bump, no repack, no Blend rebuild (the Base and Blend numbers do not read them). The same two
    gates choose the events returns_fit.fit_lam learns from, so data/returns_params.json "lam" is refitted first
    (scripts/returns_fit.py), with the switch on. returns.LEAD at RB passed with one season clearly worse (2021):
    a season-guard entry goes with it. The two passed together (key_role.joint_A, returns block).
  - own_model.* (not wired: integration): a value recorded here moves a Base input, so a switch-on needs the
    reader wired in scripts/own_model.py by the integrator, own_model.FIELDS_VERSION bumped, data/training
    repacked, Base refitted, and a Blend rebuild (the Blend reads the Base number and the om_* fields).
"""
from __future__ import annotations

ON = False      # the owner's word only

# constant -> the value the nested walk picks for 2027 (today's value in the comment)
DERIVED = {
    "spikes.SNAP_STEP": 0.0,                                        # today 0.15
    "spikes.SHARE_STEP": {"WR": 0.025, "TE": 0.025, "RB": 0.03},    # today WR 0.07, TE 0.07, RB 0.12
    "returns.LEAD": {"RB": 0.10, "WR": 0.10, "TE": 0.04},           # today RB 0.30, WR 0.15, TE 0.12
    "returns.INFLATED": {"RB": 0.0125, "WR": 0.00625, "TE": 0.0125},  # today RB 0.10, WR 0.05, TE 0.05
    # not wired: integration (scripts/own_model.py is the integrator's; see the docstring)
    "own_model.KAL_RATIOS": 0.04,     # today 0.02: the ratio behind om_b_kal (RB); KAL_RATIOS[0] and the "b_kal0.02" key
    "own_model.TREND.form": 0.20,     # today 0.30: TREND["form"], the share of his level behind om_t_form_hot (WR)
}
# the names a reader asks for (scripts/spikes.py, scripts/returns.py); every other name in DERIVED is recorded only
WIRED = ("spikes.SNAP_STEP", "spikes.SHARE_STEP", "returns.LEAD", "returns.INFLATED")


def get(name: str, today):
    """Today's value (the very object passed) while the switch is off; else the derived value.
    A name with no derived value keeps today's."""
    if not ON:
        return today
    return DERIVED.get(name, today)


def state() -> str:
    """The cache key of the switch: "" while off (today's keys unchanged), else the values on."""
    return repr(sorted(DERIVED.items())) if ON else ""
