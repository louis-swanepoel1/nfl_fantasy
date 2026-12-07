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
        self.assertEqual(TB.m1_columns(inputs("RB", cols)), list(range(len(cols))))   # RB: every store column
        rb = cols + list(BM.INPUT_EXTRA["RB"])          # RB's derived inputs (blend RB round): not in M1 either
        self.assertEqual(TB.m1_columns(inputs("RB", rb)), list(range(len(cols))))

    def test_matrix_and_walk_forward_file_must_carry_them(self):
        extra = list(BM.INPUT_EXTRA["WR"])
        cols = ["a"] + extra
        TB.check_inputs(inputs("WR", cols, {"inputs": {"extra": extra}}))
        TB.check_inputs(inputs("WR", cols, None))                      # no file yet: the matrix is checked
        rb = list(BM.INPUT_EXTRA["RB"])                                # RB's derived inputs (blend RB round)
        TB.check_inputs(inputs("RB", ["a"] + rb, {"inputs": {"extra": rb}}))
        with self.assertRaises(TB.WalkForwardGap):
            TB.check_inputs(inputs("RB", ["a"], {}))                   # RB's old file and matrix: rebuild
        with self.assertRaises(TB.WalkForwardGap):
            TB.check_inputs(inputs("WR", ["a"] + extra[1:], {"inputs": {"extra": extra}}))
        with self.assertRaises(TB.WalkForwardGap) as e:
            TB.check_inputs(inputs("WR", cols, {}))                    # the bake-off's frozen units: rebuild
        self.assertIn("rebuild_wf.py", str(e.exception))
        self.assertEqual(TB.wf_inputs({"inputs": {"extra": ["x"]}}), ("x",))
        self.assertEqual(TB.wf_inputs(None), ())

    def test_a_week_extended_without_the_inputs_is_refused(self):
        """Review B1: older code extends a tagged file in place, keeping the file's tag but fitting the week without
        the extra columns. Each week entry carries its own tag, so such a week is named and the file refused."""
        extra = list(BM.INPUT_EXTRA["WR"])
        cols = ["a"] + extra
        tagged = {"extra": extra}
        st = {"inputs": tagged, "weeks": {"2026|11": {"inputs": tagged}, "2026|12": {"inputs": tagged}}}
        TB.check_inputs(inputs("WR", cols, st))
        st["weeks"]["2026|13"] = {"source": "extend", "rows": 9}          # what older code writes
        with self.assertRaises(TB.WalkForwardGap) as e:
            TB.check_inputs(inputs("WR", cols, st))
        self.assertIn("2026|13", str(e.exception))
        rb = {"extra": list(BM.INPUT_EXTRA["RB"])}
        with self.assertRaises(TB.WalkForwardGap):          # RB reads its derived inputs too (blend RB round)
            TB.check_inputs(inputs("RB", ["a"] + rb["extra"], {"inputs": rb, "weeks": {"2026|13": {"source": "extend"}}}))

    def test_extend_tags_each_week_with_its_inputs(self):
        import numpy as np
        written = []
        st = {"inputs": {"extra": list(BM.INPUT_EXTRA["WR"])}, "series": {}, "weeks": {}}
        M = SimpleNamespace(test=lambda s, w: np.array([True]))
        I = SimpleNamespace(pos="WR", M=M, store=lambda: st, wf_file=lambda: Path("/x/WR.json.gz"))
        spec = {"kind": "plain", "series": "E4"}
        exp = {"recipes": {"this_week": spec, "later": spec}, "members": {}}
        model = SimpleNamespace(score=lambda rows: type("S", (dict,), {"warnings": []})({"p1": {"members": {"L2": 1.0}}}))
        with mock.patch.object(TB, "fit", lambda *a, **k: (exp, 0.0)), \
                mock.patch.object(TB.BM, "load", lambda *a, **k: model), \
                mock.patch.object(TB, "hist_rows", lambda I, idx: [{"pid": "p1"}]), \
                mock.patch.object(TB.BM, "apply_spec", lambda *a: 2.0), \
                mock.patch.object(TB, "_write_store", lambda I, s: written.append(s)):
            TB.extend("WR", 2026, 13, I=I)
        self.assertEqual(written[0]["weeks"]["2026|13"]["inputs"], {"extra": list(BM.INPUT_EXTRA["WR"])})
        self.assertIsNone(BM.wf_input_problem(written[0], "WR"))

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


def _mats(rb, wr, te):
    return {p: SimpleNamespace(cols=list(c), ci={x: i for i, x in enumerate(c)}) for p, c in
            (("RB", rb), ("WR", wr), ("TE", te))}


@unittest.skipIf(TB is None, "numpy / training libraries not installed")
class H5Pin(unittest.TestCase):
    """H5 (RB's pooled member) reads the columns all three matrices share, minus WR's and TE's extra inputs, and the
    set is pinned (blendfix2 review S4): an input added at WR/TE never enters RB's member, and any other change to
    the shared set is refused, never silently fitted."""

    def test_extra_inputs_of_wr_te_never_enter_h5(self):
        base = ["a", "b", "c"]
        extra = list(BM.INPUT_EXTRA["WR"]) + list(BM.INPUT_EXTRA["TE"])
        self.assertTrue({"qb_good", "om_qvol", "om_newqb"} <= set(extra))
        old = TB.h5_columns({"RB": base + ["qb_good", "om_qvol", "om_newqb"], "WR": base, "TE": base})
        new = TB.h5_columns({"RB": base + ["qb_good", "om_qvol", "om_newqb"], "WR": base + extra, "TE": base + extra})
        self.assertEqual(old, ["a", "b", "c"])
        self.assertEqual(new, old)                          # same list, same order
        with mock.patch.dict(BM.INPUT_EXTRA, {"WR": BM.INPUT_EXTRA["WR"] + ("zz",)}):
            self.assertEqual(TB.h5_columns({"RB": base + ["zz"], "WR": base + ["zz"], "TE": base + ["zz"]}), base)

    def test_rb_order_kept(self):
        self.assertEqual(TB.h5_columns({"RB": ["c", "a", "b", "x"], "WR": ["a", "b", "c"], "TE": ["b", "c", "a"]}),
                         ["c", "a", "b"])

    def test_pin(self):
        self.assertEqual(len(TB.H5_COLS_SHA), 16)
        com = ["a", "b"]
        TB.check_h5_columns(com, pin=TB.h5_cols_sha(com))
        with self.assertRaises(TB.WalkForwardGap):
            TB.check_h5_columns(com + ["new"], pin=TB.h5_cols_sha(com))
        with self.assertRaises(TB.WalkForwardGap):
            TB.check_h5_columns(["b", "a"], pin=TB.h5_cols_sha(com))     # order counts too

    def test_fit_h5_refuses_a_changed_shared_set(self):
        """fit_h5 checks the pin before it fits: a new column shared by all three matrices fails loudly."""
        Ms = _mats(["a", "b", "new"], ["a", "b", "new"], ["a", "b", "new"])
        I = SimpleNamespace(pos="RB", M=Ms["RB"], root=None)
        TB._POOL.clear()
        with mock.patch.object(TB.D, "Mat", side_effect=lambda p, root=None: Ms[p]), \
                mock.patch.object(TB, "H5_COLS_SHA", TB.h5_cols_sha(["a", "b"])), \
                mock.patch.object(TB, "choose", side_effect=AssertionError("fitted past the pin")):
            with self.assertRaises(TB.WalkForwardGap):
                TB.fit_h5(I, 2026, 13)


if __name__ == "__main__":
    unittest.main()
