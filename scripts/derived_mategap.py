"""Mate-out gap, Stage 2: the registered vacated-usage lean on the served WR/TE number, behind a switch that is OFF.
`ON` names what is switched on (empty: every number is returned exactly as served, the control). A switch changes
only on the owner's word. Standard library. Nothing imports this module on a build path.

What it is: on a stand-in WR or TE (not the team's top-1 by prior target share, under the starters' share cap) in
the FIRST game a teammate holding 20%+ of the team's targets is known out (the two cells the Stage 1 gate opened),
    served' = max((1 - W) x served + W x V, 0),  V = (prior share + his proportional part of the known-absent
    shares) x own_model's projected team targets (team_recent tgt x om_qvol) x his PPR points a target.
Every other row is untouched.

Evidence: reports/research_mate_gap.md (Stage 2), numbers reports/research_mate_gap.json key stage2; registry
reports/registry/mate_gap.jsonl (idea mate_gap_lean, primary nested_w, registered before any score). The nested
walk-forward picks 0.1 for every season 2022-26 (2021 unchanged), the pooled optimum is 0.1 and the plateau centre
0.1; adopted on the sound path only (pooled MAE gain -0.00005 a row, z -0.17; moved rows z -0.16; no season below
z -2). The control (W 0) wins 43% of team-season resamples and 0.1 sits on the grid's lower edge: the gain is nil.

Switching on is a post-model lean on the served number (no FIELDS_VERSION bump, no blend-train rebuild). Making V
a Blend input instead (a_mate_* columns plus the V term) would change Blend inputs: owner's approval and a
training rebuild.
"""

ON = frozenset()

W = 0.1                                                  # the nested walk-forward pick for 2026 (2021-25 chose it)
CELLS = frozenset({("standin", "WR", 1), ("standin", "TE", 1)})   # seat, position, games since the key man went out
KEY_SHARE = 0.20                                         # the event: largest known-absent target share


def cell_open(pos, seat, since):
    """Whether (seat, position, games since) is one of the open cells; since counts from 1 (his first game out)."""
    return since is not None and (seat, pos, min(int(since), 3)) in CELLS


def v_number(prior, extra, team_targets, ppt):
    """V = (prior share + extra) x projected team targets x PPR points a target (catch rate inside ppt)."""
    return (prior + extra) * team_targets * ppt


def lean(served, v, pos, seat, since):
    """The served number, leaned toward V on an open cell's row when the switch is on; else served exactly."""
    if "MATE_GAP" not in ON or v is None or not cell_open(pos, seat, since):
        return served
    return max((1.0 - W) * served + W * v, 0.0)
