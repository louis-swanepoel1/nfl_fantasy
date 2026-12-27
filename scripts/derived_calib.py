"""Derived calibration and season-weight values, each part behind its own switch.

The calib-season derivation (reports/research_calib_season.md, registry
reports/registry/calib_season_20261227.jsonl) read these values from the data under the
registered rule. Only the cells that passed are here; everything else stands at today's value
with no code (KISS, no unused switches).

ON is a table, constant -> the positions that are on (a tuple), True (the whole constant) or False.
A part that is off hands every reader today's value, the same object, so every number is
byte-identical to before. Turning a part on is the owner's word (reports/owner_decisions.jsonl,
27 Dec 2026: "Range season weights (Recommended), DEF shrink 1 -> 100 (Recommended), QB shrink
1 -> 1000, WR shrink 1 -> 3"), switched step by step (reports/calib_season_on.md), and needs first:
  - own_model.RIDGE at WR moves the Blend's Base member: a FIELDS_VERSION bump and a blend-train
    rebuild (train_blend.py and blend_model.py's export spec keep today's own_model.RIDGE).
  - sim's season weights: sim_fit.py params (data/sim_params.json) and research_ranges.py
    prep/params (data/range_params.json) rerun; nothing live reads sim.fit until then.
  - matrix.RIDGE: the matrix model is a benchmark only; nothing served moves.

Standard library only.
"""
from __future__ import annotations

# owner's word only; see reports/research_calib_season.md "What the owner decides" and reports/calib_season_on.md
ON = {
    "own_model.RIDGE": ("QB", "DEF"),   # step 1 (27 Dec 2026): QB 1000, DEF 100 on; WR waits for FIELDS_VERSION
    "matrix.RIDGE": True,               # step 1: rides along (benchmark only; nothing served reads it)
    "sim.SEASON_SHARE": False,          # step 2 (28 Dec): scored, set back off by the registered stop (win-odds Brier z -2.06); owner decides
}

# One table: constant -> derived value (per position where the constant is per position).
DERIVED = {
    # own_model.RIDGE (Base ridge, per position): QB 1 -> 1000, WR 1 -> 3, DEF 1 -> 100 (Part A)
    "own_model.RIDGE": {"QB": 1000.0, "WR": 3.0, "DEF": 100.0},
    # matrix.RIDGE (the benchmark matrix model, single-position fits): QB 1000, K 10, DEF 3 (Part A)
    "matrix.RIDGE": {"QB": 1000.0, "K": 10.0, "DEF": 3.0},
    # sim.fit's season weights (spread and marginals): w = 0.9^b for b seasons back (Part B);
    # sim.fit renormalises over the seasons present, as with today's table. corr_fit keeps today's.
    "sim.SEASON_SHARE": [0.9 ** b for b in range(7)],
}


def get(name: str, today, key=None):
    """Today's value (the very object passed) when the part (or the position) is off; else the derived value.
    key: the position for a per-position constant; a position with no derived value keeps today's."""
    on = on_for(name, key)
    if not on:
        return today
    d = DERIVED[name]
    if key is None:
        return d
    return d.get(key, today)


def on_for(name: str, key=None) -> bool:
    """Is this part (and, for a per-position constant, this position) switched on? ON may be a table or a
    bare bool (True/False: every part), so a test can patch the whole switch at once."""
    sw = ON.get(name, False) if isinstance(ON, dict) else ON
    if isinstance(sw, (tuple, list, set, frozenset)):
        return key is not None and key in sw
    return bool(sw)
