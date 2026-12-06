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

TEST = {"t_x": ("a_flag", "lvl")}


def _exp(cols, pos="WR"):
    return {"pos": pos, "columns": sorted(cols), "recipes": {},
            "members": {"L2": {"kind": "linear", "b": 0.0, "clip": 6.0, "calib": None,
                               "cols": [["t_x", 0.0, 0.0, 10.0, 10.0]]}}}


class Registry(unittest.TestCase):
    def test_adopted_inputs_are_extra_inputs(self):
        """Every derived input is one of the position's extra inputs (the wf tag, export and matrix checks)."""
        for pos, d in BM.DERIVED_X.items():
            for n, (a, b) in d.items():
                self.assertIn(n, BM.INPUT_EXTRA[pos])
                self.assertNotIn(n, (a, b))

    def test_adopted_forms(self):
        """The forms adopted in the blendfix2 round (reports/blendfix2_round.md): changing one needs a new test
        and a new evaluation."""
        self.assertEqual(BM.DERIVED_X, EXPECTED)

    def test_not_stored_in_the_champion_group(self):
        sys.path.insert(0, str(ROOT / "scripts" / "fsg"))
        import champ as CH
        for pos, d in BM.DERIVED_X.items():
            for n in d:
                self.assertNotIn(n, CH.STORED.get(pos, []))


class Value(unittest.TestCase):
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
        X = np.array([[1.0, 6.5, 2.0], [0.0, 3.25, np.nan], [np.nan, 4.0, 1.0], [1.0, 0.123456, 0.0]], np.float32)
        with mock.patch.dict(BM.DERIVED_X, {"WR": TEST}):
            X2, cols = D.add_derived(X, ["a_flag", "lvl", "z"], "WR")
            self.assertEqual(cols, ["a_flag", "lvl", "z", "t_x"])
            self.assertEqual(X2.dtype, np.float32)
            for i in range(len(X)):
                row = {"a_flag": None if np.isnan(X[i, 0]) else float(X[i, 0]), "lvl": float(X[i, 1])}
                v = BM.derived_value(row, "WR", "t_x")
                self.assertTrue((v is None and np.isnan(X2[i, 3])) or v == float(X2[i, 3]), i)
            X3, cols3 = D.add_derived(X, ["a_flag", "lvl", "z"], "RB")        # no derived inputs at RB here
            self.assertEqual(cols3, ["a_flag", "lvl", "z"])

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


EXPECTED = {}


if __name__ == "__main__":
    unittest.main()
