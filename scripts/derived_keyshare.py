"""Key-teammate cuts, round 2: the derived values of spikes.KEY_SHARE and spikes.MATE_SHARE behind one switch.
`ON` names the constants switched on (empty: every reader gets today's value, the control). A switch changes only
on the owner's word. Standard library.

Derivation: per group (RB carries; WR+TE targets), the grid cut 0.05..0.50 with the best mean net lift per flagged
row (points minus our number, minus the no-sign baseline), picked nested walk-forward with a minimum n (RB 60,
WR/TE 100); a value is kept only where protocol.verdict adopted it. Report: reports/research_key_share.md (round 2);
numbers: reports/research_key_share.json key round2.

Only RB passed (sound path, pooled z 0.05 for KEY_SHARE and 0.49 for MATE_SHARE); WR and TE stand at today's values.
Nothing reads this yet: pointing spikes' reads of KEY_SHARE / MATE_SHARE at key_share() / mate_share() is the
switch-on step, on the owner's word.
"""

ON = frozenset()

VALUES = {
    "KEY_SHARE": {"RB": 0.5},
    "MATE_SHARE": {"RB": 0.5},
}


def value(name, today, pos):
    """Today's value, or the derived one when `name` is switched on and `pos` has one."""
    if name not in ON:
        return today
    return VALUES.get(name, {}).get(pos, today)


def key_share(pos):
    import spikes
    return value("KEY_SHARE", spikes.KEY_SHARE[pos], pos)


def mate_share(pos):
    import spikes
    return value("MATE_SHARE", spikes.MATE_SHARE[pos], pos)
