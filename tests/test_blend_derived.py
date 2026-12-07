"""The blend's derived inputs (blendfix2 round, reports/blendfix2_round.md): an event's flag times the player's
level (blend_model.DERIVED_X), computed by the training matrix from its own store columns and by the scorer from the
row's two fields, with the same float32 rounding. Standard library (the numpy parity check skips without numpy)."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "scripts" / "dev"), str(ROOT / "scripts" / "dev" / "bakeoff")]

import blend_live as BL  # noqa: E402
import blend_model as BM  # noqa: E402

TEST = {"t_x": ("a_flag", "lvl", None), "t_w": ("wind", "lvl", 15.0)}


def _exp(cols, pos="WR"):
    return {"pos": pos, "columns": sorted(cols), "recipes": {},
            "members": {"L2": {"kind": "linear", "b": 0.0, "clip": 6.0, "calib": None,
                               "cols": [["t_x", 0.0, 0.0, 10.0, 10.0]]}}}


class Registry(unittest.TestCase):
    def test_adopted_inputs_are_extra_inputs(self):
        """Every derived input is one of the position's extra inputs (the wf tag, export and matrix checks)."""
        for pos, d in BM.DERIVED_X.items():
            for n, (a, b, _thr) in d.items():
                self.assertIn(n, BM.INPUT_EXTRA[pos])
                self.assertNotIn(n, (a, b))

    def test_adopted_forms(self):
        """The forms adopted in the blendfix2 round (reports/blendfix2_round.md): changing one needs a new test
        and a new evaluation."""
        self.assertEqual(BM.DERIVED_X, EXPECTED)

    def test_penalties_are_the_registered_ones(self):
        try:
            import train_blend as TB
        except ImportError:
            self.skipTest("numpy")
        self.assertEqual(TB.L2_PENALTY, PENALTY)
        for pos, d in TB.L2_PENALTY.items():
            self.assertTrue(set(d) <= set(BM.DERIVED_X[pos]))

    def test_no_derived_input_at_rb(self):
        """RB's members are pooled with WR and TE in H5 on the columns all three matrices share: a derived input at
        RB too would join that pool (the RB forms were level, reports/blendfix2_round.md)."""
        self.assertNotIn("RB", BM.DERIVED_X)

    def test_not_stored_in_the_champion_group(self):
        sys.path.insert(0, str(ROOT / "tests"))
        from test_fs_champ import CH
        for pos, d in BM.DERIVED_X.items():
            for n in d:
                self.assertNotIn(n, CH.STORED.get(pos, []))


class Value(unittest.TestCase):
    def test_threshold_flag(self):
        with mock.patch.dict(BM.DERIVED_X, {"WR": TEST}):
            self.assertEqual(BM.derived_value({"wind": 15.0, "lvl": 4.0}, "WR", "t_w"), 4.0)
            self.assertEqual(BM.derived_value({"wind": 14.9, "lvl": 4.0}, "WR", "t_w"), 0.0)
            self.assertEqual(BM.derived_value({"wind": 30, "lvl": 2.5}, "WR", "t_w"), 2.5)
            self.assertIsNone(BM.derived_value({"wind": None, "lvl": 2.5}, "WR", "t_w"))

    def test_product_and_missing(self):
        with mock.patch.dict(BM.DERIVED_X, {"WR": TEST}):
            self.assertEqual(BM.derived_value({"a_flag": 1, "lvl": 7.25}, "WR", "t_x"), 7.25)
            self.assertEqual(BM.derived_value({"a_flag": 0, "lvl": 7.25}, "WR", "t_x"), 0.0)
            for r in ({"a_flag": None, "lvl": 3.0}, {"a_flag": 1}, {"a_flag": float("nan"), "lvl": 1.0},
                      {"a_flag": 1, "lvl": float("inf")}):
                self.assertIsNone(BM.derived_value(r, "WR", "t_x"), r)

    def test_float32_rounding_matches_the_matrix(self):
        try:
            import numpy as np
        except ImportError:
            self.skipTest("numpy")
        with mock.patch.dict(BM.DERIVED_X, {"WR": TEST}):
            for a, b in ((0.1, 6.536), (1.0, 16.4911), (0.3333333, 2.71828), (-0.0812, 9.137)):
                want = float(np.float32(a) * np.float32(b))
                self.assertEqual(BM.derived_value({"a_flag": a, "lvl": b}, "WR", "t_x"), want)

    def test_matrix_appends_the_same_columns(self):
        try:
            import numpy as np
            import data as D
        except ImportError:
            self.skipTest("numpy")
        X = np.array([[1.0, 6.5, 20.0], [0.0, 3.25, np.nan], [np.nan, 4.0, 15.0], [1.0, 0.123456, 14.99]],
                     np.float32)
        with mock.patch.dict(BM.DERIVED_X, {"WR": TEST}):
            X2, cols = D.add_derived(X, ["a_flag", "lvl", "wind"], "WR")
            self.assertEqual(cols, ["a_flag", "lvl", "wind", "t_x", "t_w"])
            self.assertEqual(X2.dtype, np.float32)
            for i in range(len(X)):
                row = {c: None if np.isnan(X[i, j]) else float(X[i, j]) for j, c in enumerate(["a_flag", "lvl", "wind"])}
                for j, n in ((3, "t_x"), (4, "t_w")):
                    v = BM.derived_value(row, "WR", n)
                    self.assertTrue((v is None and np.isnan(X2[i, j])) or v == float(X2[i, j]), (i, n))
        with mock.patch.dict(BM.DERIVED_X, {}, clear=True):
            X3, cols3 = D.add_derived(X, ["a_flag", "lvl", "wind"], "RB")        # none registered: unchanged
            self.assertEqual(cols3, ["a_flag", "lvl", "wind"])

    def test_scorer_reads_the_derived_input_from_its_fields(self):
        with mock.patch.dict(BM.DERIVED_X, {"WR": TEST}):
            m = BM.Blend(_exp(["t_x"]))
            mem, _ = m.member_numbers({"a_flag": 1.0, "lvl": 9.5, "pid": "x"}, champ=(0.0, 0.0))
            self.assertAlmostEqual(mem["L2"], 9.5, places=5)
            mem, _ = m.member_numbers({"a_flag": 0.0, "lvl": 9.5, "t_x": 50.0, "pid": "x"}, champ=(0.0, 0.0))
            self.assertAlmostEqual(mem["L2"], 0.0, places=6)          # computed, never a stale stored value

    def test_derive_in_place(self):
        with mock.patch.dict(BM.DERIVED_X, {"WR": TEST}):
            rows = [{"a_flag": 1, "lvl": 2.0}, {"a_flag": None, "lvl": 2.0}]
            self.assertIs(BM.derive(rows, "WR"), rows)
            self.assertEqual([r["t_x"] for r in rows], [2.0, None])
            self.assertEqual(BM.derive([{"a": 1}], "QB"), [{"a": 1}])


class Live(unittest.TestCase):
    def test_missing_cols_asks_for_the_two_fields(self):
        with mock.patch.dict(BM.DERIVED_X, {"WR": TEST}):
            m = BM.Blend(_exp(["t_x", "c"]))
            self.assertEqual(BL.missing_cols(m, {"a_flag", "lvl", "c"}), [])
            self.assertEqual(BL.missing_cols(m, {"a_flag", "c", "t_x"}), ["lvl"])


def _te(pos="TE"):
    spec = {"kind": "mean", "members": ["champ", "L2"], "series": "E6", "shift": 0.0}
    return BM.Blend({"pos": pos, "members": {}, "recipes": {"this_week": spec, "later": spec}})


class QBLean(unittest.TestCase):
    """TE's QB-change lean: this week's row of a team whose expected QB changed takes the line lean's full weight."""

    def test_registered(self):
        self.assertEqual((BM.QB_LEAN_POS, BM.QB_LEAN_W, BM.QB_LEAN_DELTA), (("TE",), 0.5, 0.08))
        self.assertEqual(BL.QB_LEAN_KINDS, ("this",))
        for c in BM.QB_LEAN_COLS:
            self.assertIn(c, BL.ROW_KEEP)       # a fast build re-leans from the private copy

    def test_qb_change(self):
        for r, want in (({"qb_good_delta": 0.08}, True), ({"qb_good_delta": -0.09}, True),
                        ({"qb_good_delta": 0.079}, False), ({"q_swap": 1}, True), ({"q_swap": 0}, False),
                        ({"om_newqb": 1.0}, True), ({}, False), (None, False),
                        ({"qb_good_delta": None, "q_swap": None, "om_newqb": float("nan")}, False)):
            self.assertEqual(BM.qb_change(r), want, r)

    def test_weight(self):
        q = {"q_swap": 1}
        self.assertEqual(BM.lean_weight_for(22.0, "TE", q), 0.5)
        self.assertEqual(BM.lean_weight_for(None, "TE", q), 0.5)
        self.assertEqual(BM.lean_weight_for(22.0, "TE", {"q_swap": 0}), 0.0)
        self.assertEqual(BM.lean_weight_for(22.0, "TE", None), 0.0)            # next week / neutral: line only
        self.assertEqual(BM.lean_weight_for(22.0, "WR", q), 0.0)               # WR prices it in its members
        self.assertEqual(BM.lean_weight_for(29.5, "TE", {}), BM.lean_weight(29.5, "TE"))

    def test_recipe_and_finish(self):
        m = _te()
        mem = {"champ": 10.0, "L2": 6.0}
        o = m.from_members(mem, 11.0, {}, implied=22.0, qb_row={"q_swap": 1})
        self.assertEqual(o["lean"], 0.5)
        self.assertAlmostEqual(o["median"], 9.0)                  # (10 + 6) / 2 = 8, half way to 10
        self.assertAlmostEqual(o["median_raw"], 8.0)
        x = {"implied": 22.0, "q_swap": 1.0}
        self.assertEqual(BL.finish(m, mem, 11.0, x, "this")["lean"], 0.5)
        self.assertEqual(BL.finish(m, mem, 11.0, x, "next")["lean"], 0.0)
        self.assertEqual(BL.finish(_te("WR"), mem, 11.0, x, "this")["lean"], 0.0)


EXPECTED = {"WR": {"qd_x": ("a_rep_qd", "om_xpts_cq", None), "qbd_x": ("qb_good_delta", "om_xpts_cq", None),
                   "qsw_x": ("q_swap", "om_xpts_cq", None), "w15_x": ("wind", "om_xpts_cq", 15.0)},
            "TE": {"qd_x": ("a_rep_qd", "om_xpts_q", None), "w15_x": ("wind", "om_xpts_q", 15.0)}}
PENALTY = {"WR": {"qd_x": 0.01}, "TE": {"qd_x": 0.01, "w15_x": 0.01}}


if __name__ == "__main__":
    unittest.main()
