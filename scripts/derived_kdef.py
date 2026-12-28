"""Derived kicker and defense priors behind one switch (standard library).

The K/DEF priors derivation (reports/research_kdef_priors.md, registry
reports/registry/kdef_priors_20261228.jsonl) read these values from the data under the registered
rule: a nested walk-forward pick on earlier seasons, the sound path with the season check. Only
constants whose own primary passed are here; every other constant stands at today's value with no
code (no unused switch).

ON is one bare switch. Off, get() hands every reader today's value, the very object passed, so
every field and number is identical to before. Switching on is the owner's word
(reports/owner_decisions.jsonl, 24 Dec 2026: "Re-score, then ask me") and needs first:
  - own_model.K_DECAY, own_model.K_TEAM_GAMES: they move the stored row field om_k_ppa (K rows
    only), so own_model.FIELDS_VERSION is bumped and data/training repacked. No Blend store reads
    om_k_ppa (K is not a Blend position): no blend-train rebuild.
  - kdef.RECENT_WEEKS: no stored field. At 0 nobody is "recent": each team's kicker is the depth
    chart's first, else its only candidate, else the latest to kick for it, and waivers.py lists
    only those. The evidence is thin (reports/research_kdef_priors.md, "kdef.RECENT_WEEKS").
Offline row caches key on state() (own_model_eval.augmented_rows): "" while off.
"""
from __future__ import annotations

ON = False      # the owner's word only

# constant -> the value the nested walk picks for 2027 (2013-26 scored; today's value in the comment)
DERIVED = {
    "own_model.K_DECAY": 0.45,       # today 0.7: weight of a kick one season older
    "own_model.K_TEAM_GAMES": 6,     # today 16: team games behind the team's distance mix
    "kdef.RECENT_WEEKS": 0,          # today 3: weeks within which a kick makes him his team's kicker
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
