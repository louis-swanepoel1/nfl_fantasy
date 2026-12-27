"""Rule 3's cut, derived (reports/research_out_now.md; registration reports/registry/out_now_20261227.jsonl): the
derived value of status.OUT_NOW_P behind one switch. `ON` names the constants switched on (empty: every reader
gets today's value, the control). A switch changes only on the owner's word. Standard library.

    OUT_NOW_P   status: a teammate whose ROLE chance of playing (PlayProbability.p_roles, min the off-report
                chance of being back) is under it is out this week (rule 3; today 0.5). Derived 0.8: the cut the
                nested walk-forward picks on 2021-26 for 2027 (bootstrap 95% interval 0.4-0.9). protocol.verdict on
                the registered primary (nested_wf): adopt on the sound path (pooled -0.0010 points, z -0.88;
                targeted z -0.75; no season below z -2, so no season-guard entry). Recommended: keep 0.5 (the
                walk-forward pick lost out of sample; the teammates 0.8 newly reads as out played 82% of the time).
                Read through status.out_now_p() by status.likely_out, matrix.rows_out_now and own_model.add_fields.
                Switching it on changes Base rows (rule-3 fields): a FIELDS_VERSION bump and a blend-train rebuild,
                both the owner's.

coming.SURE_OUT (0.005) is not here: it could not be derived (every value in [0, 0.11) selects the same records;
the served chance is either 0 or at least 0.109), so it stays a plain constant with no accessor.
"""
from __future__ import annotations

ON = frozenset()

VALUES = {
    "OUT_NOW_P": 0.8,
}


def named_on(name: str) -> bool:
    """Switched on by name."""
    return isinstance(ON, (set, frozenset, tuple, list)) and name in ON


def value(name: str, today):
    """Today's value, or the derived one when `name` is switched on."""
    return VALUES.get(name, today) if named_on(name) else today


def cache_tag() -> str:
    """What a row cache adds to its key: "" while nothing is on (keys stay exactly today's), else the values
    switched on. Rows built at one cut are never reused at another, with or without a FIELDS_VERSION bump
    (own_model_eval.augmented_rows, features_store._src_hash)."""
    on = sorted(n for n in VALUES if named_on(n))
    return "".join(f"|{n}={VALUES[n]}" for n in on)
