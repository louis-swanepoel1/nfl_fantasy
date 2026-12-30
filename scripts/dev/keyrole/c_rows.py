"""Key role, group C: the matrix rows under a rule 3 constant's value (research only; offline; nothing live changes).

    python3 scripts/dev/keyrole/c_rows.py build TAG [FAM ...]
    python3 scripts/dev/keyrole/c_rows.py ext TAG FAM=value ...
    python3 scripts/dev/keyrole/c_rows.py joint TAG '{"2022": {"model.NOISE_WEIGHT": 0.25, ...}, ...}'

b_rows.py's machinery with group C's constants: matrix.week_rows once as it is and once per variant with the
constant set in memory, the reference re-run after the variants (no state leak). A joint setting may also name group
B's constants (the whole-switch check rebuilds rows with both groups set together). Writes
.cache/research/keyrole/b_side_<TAG>_<season>.json.gz (TAG starts with C).
"""
from __future__ import annotations

import contextlib
import json
import sys
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
import b_rows as B  # noqa: E402

model = B.model
GRID = json.loads((HERE.parent / "grid_C.json").read_text())
FAMS = {"NOISE": "model.NOISE_WEIGHT", "BIGPASS": "model.BIG_PASS_GAME", "CORESH": "model.RB_CORE_SHARE",
        "RANK": "model.RANK_RATIO", "JUMP": "model.RB_INFLATED_JUMP", "COREG": "model.CORE_MIN_GAMES"}
ATTR = {"NOISE": "NOISE_WEIGHT", "BIGPASS": "BIG_PASS_GAME", "CORESH": "RB_CORE_SHARE", "RANK": "RANK_RATIO",
        "JUMP": "RB_INFLATED_JUMP", "COREG": "CORE_MIN_GAMES"}
KEY = {v: k for k, v in FAMS.items()}
INT = ("BIGPASS", "COREG")
_CORE = model.core_receivers
_B_PATCHES = B.patches


def _core_uncached(d, team, before=None):
    """model.core_receivers without its per-Data cache (the cache is keyed by team and week, not by the constant)."""
    k = (team, before or d.week)
    d._core.pop(k, None)
    out = _CORE(d, team, before)
    d._core.pop(k, None)
    return out


def patches(setting: dict):
    st = contextlib.ExitStack()
    st.enter_context(_B_PATCHES({n: v for n, v in setting.items() if n in B.KEY}))
    for name, v in setting.items():
        fam = KEY.get(name)
        if fam is None:
            continue
        st.enter_context(mock.patch.object(model, ATTR[fam], int(v) if fam in INT else v))
        if fam == "COREG":
            st.enter_context(mock.patch.object(model, "core_receivers", _core_uncached))
    return st


_KEY_B = dict(B.KEY)
B.KEY = _KEY_B                      # group B's names, for joint settings
B.patches = patches
B.GRID = GRID
B.FAMS = FAMS

if __name__ == "__main__":
    cmd, tag = sys.argv[1], sys.argv[2]
    assert tag.startswith("C"), "group C tags start with C"
    if cmd == "build":
        B.build(tag, B.variants(sys.argv[3:] or list(FAMS)))
    elif cmd == "ext":
        V = {}
        for a in sys.argv[3:]:
            f, v = a.split("=")
            v = float(v)
            assert v in GRID[FAMS[f]]["grid"], a
            V[B.vname(f, v)] = {FAMS[f]: v}
        B.build(tag, V)
    elif cmd == "joint":
        B.build(tag, {f"JOINT_{y}": s for y, s in json.loads(sys.argv[3]).items()})
