"""Derived key-role constants behind one switch (standard library). Job 5 of "every number derived".

reports/research_key_role.md, registry reports/registry/key_role_20261228.jsonl: each value is the nested
walk-forward pick (each season 2021-26 scored at the value best on the seasons before it; the value here is the pick
on 2021-26) and passed its registered primary (protocol.verdict with the season check). Constants that did not pass,
or whose pick is today's value, are not here (no unused switch); they stand, with the curve in the report.

ON is one bare switch for all three groups, and it serves only SERVED. It is ON from 29 Dec 2026 for the two returns
gates only (returns.LEAD, returns.INFLATED; owner, option card, job 5: "Just these two (Recommended)"; round 2
re-score key_role.switch_on_returns: miss size +4.64%, z 6.89, every season ahead; close-pair pick-right 57.69% ->
59.36%, z 4.00). data/returns_params.json "lam" was refitted with the two gates on, on all the data we have, by
scripts/dev/keyrole/write_lam.py from its committed event pack (round 3, key_role.switch_on_returns_r3). RB is under
season guard on 2021 as the owner's 29 Dec line says (data/season_guard.json returns_lead_rb, kind
derived_keyrole_value: z -2.12 for returns.LEAD alone, z -1.31 with both gates on as served; watch and tell). Every other name is HELD
(today's value). Off, get() hands every reader today's value, the very object passed, so every number and sign is
identical to before. Releasing anything else is the owner's word (reports/owner_decisions.jsonl). What a switch-on
needs, per constant:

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
    gates choose the events returns_fit.fit_lam learns from, so data/returns_params.json "lam" is refitted with the
    switch on (done 29 Dec 2026: scripts/dev/keyrole/write_lam.py; --check verifies it). returns.LEAD at RB alone had
    one season clearly worse (2021, z -2.12); with both gates on, as served, RB 2021 is z -1.31, so no guard entry.
    The two passed together (key_role.joint_A, returns block) and are ON.
  - own_model.* (not wired: integration): a value recorded here moves a Base input, so a switch-on needs the
    reader wired in scripts/own_model.py by the integrator, own_model.FIELDS_VERSION bumped, data/training
    repacked, Base refitted, and a Blend rebuild (the Blend reads the Base number and the om_* fields).

GROUP B (the three passed together, key_role.joint_B, on the sound bar only: no measured gain, +0.01% miss size, z 0.45)
  - model.SHARE_WEIGHTS (the role window's weights, model.role), model.TEAM_WINDOW (model.recent_team, the team
    model's fit and targets per attempt, Matchups.factor's window) and rule1.MATCHUP_CAP (Matchups.factor's cap; 0 =
    no matchup nudge): each moves the matrix fields vol and exp_targets and what is built on them (vacated,
    qb_good, qb_up, cov_edge), which the Base model and the Blend read. A switch-on needs own_model.FIELDS_VERSION
    bumped, data/training repacked with the switch on, Base refitted, and a Blend rebuild on blend-train (the Blend
    store reads the same fields; the served Blend number was NOT scored here). The same constants are read live by
    every board number built on model.role and the team projection (expected targets, later weeks, waivers,
    trades), so they move with it. No season guard: no season fell below z -2.

GROUP C (the rule 3 values and the RB half-life passed together, key_role.joint_C, on the sound bar only: no measured
gain, -0.00% miss size, z -0.52, with 2024 clearly worse (z -2.15): a season-guard entry goes with a switch-on)
  - model.RB_CORE_SHARE, model.RANK_RATIO, model.RB_INFLATED_JUMP, model.CORE_MIN_GAMES (rule 3: which absent
    teammate makes a game's role "inflated"; model.rb_core_share(), rank_ratio(), rb_inflated_jump(),
    core_min_games()): each moves vol and exp_targets and what is built on them, as group B's do: FIELDS_VERSION bump,
    data/training repack with the switch on, Base refit, Blend rebuild (the served Blend number was NOT scored).
  - model.BIG_FAVOURITE (rule 2's "Volume risk" depth flag, model.volume_risk_spread(); display only): no stored
    field, no served number, nothing to rebuild. The flag is barely a sign at any cut (flagged players fall short of
    their number 51.0% of the time at 7 and 51.7% at 1, against 50.8% for all candidates) and a switch-on flags 3.5
    times the rows: the report recommends leaving it out of a first switch-on, or dropping the flag.
  - own_model.USAGE_HL RB (not wired: integration): as group A's own_model values.

THE WHOLE SWITCH (key_role.joint_all, run once): every served-number value of groups A, B and C together, each season
at its own nested picks, on the Base rows. Miss size +0.01% (z 0.42) but close-pair pick-right 54.34% -> 54.23%
(z -1.19, under the -1 bar): the set did NOT pass together. Leaving any one group out passes; leaving group B out
recovers the most (pick-right z +0.13), so group B is the one to leave out of a switch-on. That is HELD below: a held
name keeps today's value even with ON set, so the switch can never serve the set that failed its registered test.
Releasing a held name needs its own registered pass with the rest on (and the owner's word). The returns gates
(group A) are the only values here with a measured gain and were scored on their own rows (key_role.joint_A).
"""
from __future__ import annotations

ON = True       # the owner's word only: on from 29 Dec 2026, serving only SERVED (owner, job 5: "Just these two (Recommended)")

# constant -> the value the nested walk picks for 2027 (today's value in the comment)
DERIVED = {
    "spikes.SNAP_STEP": 0.0,                                        # today 0.15
    "spikes.SHARE_STEP": {"WR": 0.025, "TE": 0.025, "RB": 0.03},    # today WR 0.07, TE 0.07, RB 0.12
    "returns.LEAD": {"RB": 0.10, "WR": 0.10, "TE": 0.04},           # today RB 0.30, WR 0.15, TE 0.12
    "returns.INFLATED": {"RB": 0.0125, "WR": 0.00625, "TE": 0.0125},  # today RB 0.10, WR 0.05, TE 0.05
    # not wired: integration (scripts/own_model.py is the integrator's; see the docstring)
    "own_model.KAL_RATIOS": 0.04,     # today 0.02: the ratio behind om_b_kal (RB); KAL_RATIOS[0] and the "b_kal0.02" key
    "own_model.TREND.form": 0.20,     # today 0.30: TREND["form"], the share of his level behind om_t_form_hot (WR)
    "own_model.USAGE_HL": {"RB": 1000},   # today RB 6 games (TE 6 stands): 1000 = no decay inside the usage window
    # group B (scripts/model.py: share_weights(), team_window(), matchup_cap())
    "model.SHARE_WEIGHTS": [1.2 ** i for i in range(4)],   # today [4, 3, 2, 1]: geometric, r = 1.2 (1, 1.2, 1.44, 1.728)
    "model.TEAM_WINDOW": 1,                                # today 5 games
    "rule1.MATCHUP_CAP": 0.0,                              # today 0.10 (model.MATCHUP_CAP): 0 = no matchup nudge
    # group C (scripts/model.py: volume_risk_spread())
    "model.BIG_FAVOURITE": 1.0,                            # today 7.0 points: rule 2's depth flag on any favourite
    "model.RB_CORE_SHARE": 0.05,                           # today 0.30 median carry share: nearly every back is core
    "model.RANK_RATIO": 0.5,                               # today 0.9 of the player's own usual share
    "model.RB_INFLATED_JUMP": 0.30,                        # today 0.10 carry share over his usual
    "model.CORE_MIN_GAMES": 4,                             # today 3 games with the team
}
# the names a reader asks for (scripts/spikes.py, scripts/returns.py, scripts/model.py); every other name in DERIVED
# is recorded only
WIRED = ("spikes.SNAP_STEP", "spikes.SHARE_STEP", "returns.LEAD", "returns.INFLATED",
         "model.SHARE_WEIGHTS", "model.TEAM_WINDOW", "rule1.MATCHUP_CAP", "model.BIG_FAVOURITE",
         "model.RB_CORE_SHARE", "model.RANK_RATIO", "model.RB_INFLATED_JUMP", "model.CORE_MIN_GAMES")


# the only names a switch-on serves (owner, option card 29 Dec 2026, job 5: "Just these two (Recommended)"): the two
# returns gates, the only values here with a measured gain (key_role.joint_A; round 2 key_role.switch_on_returns)
SERVED = ("returns.LEAD", "returns.INFLATED")

# held back even when ON: every other derived name. Group B because key_role.joint_all (the whole switch) failed with
# it in; the spike cuts, model.BIG_FAVOURITE, group C and the unwired own_model values because the owner's switch-on
# names only the two gates (reports/research_key_role.md, "The whole switch" and "Round 2")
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
