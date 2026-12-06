"""The weekly training side of the blend's extra inputs (blendfix round, reports/blendfix_round.md): M1 reads the
matrix without the expected starter's quality columns (only L2 reads them), a matrix or walk-forward file without
them is refused, and the column guard keeps them wherever influential. Needs numpy (train_blend); skipped without
it, as the deploy gate runs with numpy hidden."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts")]

try:
    import numpy  # noqa: F401
    import train_blend as TB
except Exception:  # noqa: BLE001  (no numpy / training libraries: the deploy gate)
    TB = None

import blend_model as BM  # noqa: E402


def inputs(pos, cols, store=None):
    M = SimpleNamespace(cols=list(cols), ci={c: i for i, c in enumerate(cols)})
    return SimpleNamespace(pos=pos, M=M, store=lambda: store, wf_file=lambda: Path(f"/x/{pos}.json.gz"))


@unittest.skipIf(TB is None, "numpy / training libraries not installed")
class ExtraInputs(unittest.TestCase):
    def test_only_l2_reads_them(self):
        self.assertEqual(TB.EXTRA_MEMBERS, ("L2",))
        cols = ["a", "qb_good", "b", "om_qvol", "c", "om_newqb", "qbq_x_tsh", "qbq_x_xtgt", "d"]
        for pos in ("WR", "TE"):
            keep = TB.m1_columns(inputs(pos, cols))
            self.assertEqual([cols[j] for j in keep], ["a", "b", "c", "d"])      # the old set, in matrix order
        self.assertEqual(TB.m1_columns(inputs("RB", cols)), list(range(len(cols))))   # RB reads every column

    def test_matrix_and_walk_forward_file_must_carry_them(self):
        extra = list(BM.INPUT_EXTRA["WR"])
        cols = ["a"] + extra
        TB.check_inputs(inputs("WR", cols, {"inputs": {"extra": extra}}))
        TB.check_inputs(inputs("WR", cols, None))                      # no file yet: the matrix is checked
        TB.check_inputs(inputs("RB", ["a"], {}))                       # nothing extra at RB
        with self.assertRaises(TB.WalkForwardGap):
            TB.check_inputs(inputs("WR", ["a"] + extra[1:], {"inputs": {"extra": extra}}))
        with self.assertRaises(TB.WalkForwardGap) as e:
            TB.check_inputs(inputs("WR", cols, {}))                    # the bake-off's frozen units: rebuild
        self.assertIn("rebuild_wf.py", str(e.exception))
        self.assertEqual(TB.wf_inputs({"inputs": {"extra": ["x"]}}), ("x",))
        self.assertEqual(TB.wf_inputs(None), ())

    def test_column_guard_keeps_them_where_influential(self):
        top = {f"c{i:02d}": 1.0 - i / 100 for i in range(TB.INFLUENCE_TOP + 5)}
        inf = {rec: dict(top, qb_good=0.5, om_qvol=TB.INFLUENCE_MIN / 2) for rec in BM.RECIPES}
        I = inputs("WR", list(top) + ["qb_good", "om_qvol"])
        with mock.patch.object(TB, "influence", lambda *a, **k: inf), \
                mock.patch.object(TB, "guard_weeks", lambda *a, **k: []), \
                mock.patch.object(TB, "column_profile", lambda I, keep, cols: {c: [] for c in cols}):
            g = TB.influential(I, 2026, 13, {})
        for rec in BM.RECIPES:
            names = [c for c, _ in g["top"][rec]]
            self.assertEqual(names[:TB.INFLUENCE_TOP], [f"c{i:02d}" for i in range(TB.INFLUENCE_TOP)])
            self.assertIn("qb_good", names)            # past the top 15, kept: influential
            self.assertNotIn("om_qvol", names)         # under the floor: not
            self.assertNotIn(f"c{TB.INFLUENCE_TOP:02d}", names)
        self.assertIn("qb_good", g["cols"])


if __name__ == "__main__":
    unittest.main()
