"""Derived kicker and defense priors behind one switch (standard library).

The K/DEF priors derivation (reports/research_kdef_priors.md, registry
reports/registry/kdef_priors_20261228.jsonl) read these values from the data under the registered
rule: a nested walk-forward pick on earlier seasons, the sound path with the season check. Only
constants whose own primary passed are here; every other constant stands at today's value with no
code (no unused switch).

ON since 28 Dec 2026 (owner, reports/owner_decisions.jsonl: "On, minus the two shaky ones (Recommended)"):
every entry below is served, and team_state.SIGMA (10; playoff odds worse at 10) and kdef.RECENT_WEEKS (0; 10
team-weeks of evidence) were taken out of DERIVED, so their readers hand back today's very object (13.0 and 3).
Re-scored without them before switching on (reports/research_kdef_priors.md, "Switch-on, minus two (28 Dec 2026)";
registry reports/registry/calib_season_r3_20261228.jsonl, kdef_on_minus_two). Off (ON = False), get() hands every
reader today's value, the very object passed, so every field and number is as before. What each entry moves:
  - own_model.K_DECAY, own_model.K_TEAM_GAMES: the row field om_k_ppa (K rows only), made by own_model.add_fields
    when rows load (no data/training pack stores it): own_model.FIELDS_VERSION 22. K is not a Blend position: no
    blend-train rebuild.
  - own_model.NQ_VET_STARTS: the DEF row fields def_nq_late (a served DEF input) and def_nq_r1, made the same way
    (FIELDS_VERSION 22). At 1 only a new starter with no career start at all (picked 101+ or undrafted) is "late".
  - def_absences.CLIP, def_absences.K_SHRINK: no stored field and no served number (qb_proj.ABS_EXP is 0). CLIP
    narrows the multipliers on the QB-vs-defense card; K_SHRINK is read only by def_absences.fit_effects' window
    expectation (research), no build.
  - def_components.TEAM_GAMES, OL_WINDOW, OL_MIN_PCT, RIDGE, K: display only (the DEF cards of model.py and
    waivers.py). No stored field, no served number, no Blend store.
Standing at today's value by the owner's word (no entry; derived values in the report): team_state.SIGMA 13.0 (the
season simulation's single-game sd: playoff_prob and elim_late stay as stored) and kdef.RECENT_WEEKS 3.
Offline row caches key on state() (own_model_eval.augmented_rows): "" while off.
"""
from __future__ import annotations

ON = True       # the owner's word only (28 Dec 2026: "On, minus the two shaky ones (Recommended)")

# constant -> the value the nested walk picks for 2027 (2013-26 scored; today's value in the comment)
DERIVED = {
    "own_model.K_DECAY": 0.45,       # today 0.7: weight of a kick one season older
    "own_model.K_TEAM_GAMES": 6,     # today 16: team games behind the team's distance mix
    "own_model.NQ_VET_STARTS": 1,    # today 16: career starts from which an opposing new starter is a veteran
    "def_absences.CLIP": (0.925, 1.075),                  # today (0.75, 1.25): the absence multipliers' clip
    "def_absences.K_SHRINK": {"db": 400.0, "att": 680.0},  # today att 340: attempts of league evidence (db stands)
    "def_components.TEAM_GAMES": 20,   # today 8: a team's games looked back on
    "def_components.OL_WINDOW": 10,    # today 4: games that define the offensive line's starters
    "def_components.OL_MIN_PCT": 0.9,  # today 0.5: snap share that makes a lineman a starter in a game
    "def_components.RIDGE": 22.63,     # today 2.0: ridge (pseudo-games) on the count models' coefficients
    "def_components.K": {              # today's table x 5.657: pseudo-counts of league-average evidence
        "qb_sack": 1697.1, "qb_prs": 1697.1, "qb_p2s": 678.84, "qb_int": 3959.9,
        "qb_bad": 1697.1, "off_sack": 1697.1, "off_prs": 1697.1, "off_int": 2828.5,
        "off_fum": 33.942, "off_db": 16.971, "off_att": 16.971, "def_sack": 1697.1,
        "def_prs": 1697.1, "def_int": 2828.5, "def_ff": 33.942, "def_fr": 33.942},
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
