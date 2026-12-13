"""The return lean (blend_model.RET_LEAN_*, reports/research_return_points.md): this week's row of a kick or punt
returner leans toward the Base model as his return history (om_ret) grows. Wired, switched OFF. Standard library
(the research helpers' tests skip without numpy)."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "scripts" / "dev"), str(ROOT / "scripts" / "dev" / "returnpts")]

import blend_live as BL  # noqa: E402
import blend_model as BM  # noqa: E402

try:
    import numpy as np
except ImportError:      # CI has no numpy
    np = None


def _model(pos="WR"):
    spec = {"kind": "mean", "members": ["champ", "L2"], "series": "E4", "shift": 0.0}
    return BM.Blend({"pos": pos, "members": {}, "recipes": {"this_week": spec, "later": spec}})


def on(*pos):
    return mock.patch.object(BM, "RET_LEAN_POS", tuple(pos))


class Off(unittest.TestCase):
    def test_the_switch_is_on_at_wr_only(self):
        self.assertEqual(BM.RET_LEAN_POS, ("WR",))

    def test_off_changes_nothing(self):
        with on():
            self._off_changes_nothing()

    def _off_changes_nothing(self):
        big = {"om_ret": 9.0}
        for pos in ("WR", "RB", "TE"):
            self.assertEqual(BM.ret_lean_weight(big, pos), 0.0)
            for imp in (None, 22.0, 10.0, 31.0):
                self.assertEqual(BM.lean_weight_for(imp, pos, big), BM.lean_weight_for(imp, pos, {}))
        mem = {"champ": 12.0, "L2": 8.0}
        x = {"implied": 22.0, "om_ret": 9.0}
        o = BL.finish(_model(), mem, 12.5, x, "this")
        self.assertEqual(o["lean"], 0.0)
        self.assertAlmostEqual(o["median"], o["median_raw"])


class On(unittest.TestCase):
    def test_registered(self):
        self.assertEqual((BM.RET_LEAN_COL, BM.RET_LEAN_W), ("om_ret", BM.LEAN_MAX))
        self.assertAlmostEqual(BM.RET_LEAN_FULL, 40.0 / 15.0)
        self.assertIn(BM.RET_LEAN_COL, BL.ROW_KEEP)          # a fast build re-leans from the private copy

    def test_weight(self):
        full = BM.RET_LEAN_FULL
        with on("WR"):
            for v, want in ((0.0, 0.0), (full / 2, 0.25), (full, 0.5), (3 * full, 0.5), (None, 0.0),
                            (float("nan"), 0.0), (-1.0, 0.0), ("x", 0.0)):
                self.assertAlmostEqual(BM.ret_lean_weight({"om_ret": v}, "WR"), want, msg=repr(v))
            self.assertEqual(BM.ret_lean_weight({}, "WR"), 0.0)
            self.assertEqual(BM.ret_lean_weight(None, "WR"), 0.0)
            self.assertEqual(BM.ret_lean_weight({"om_ret": full}, "RB"), 0.0)      # only the listed positions
            self.assertEqual(BM.lean_weight_for(22.0, "RB", {"om_ret": full}), 0.0)

    def test_the_larger_weight_wins(self):
        full = BM.RET_LEAN_FULL
        with on("WR"):
            self.assertAlmostEqual(BM.lean_weight_for(22.0, "WR", {"om_ret": full / 2}), 0.25)
            line = BM.lean_weight(28.0, "WR")                                          # (6 - 3) / 9 x 0.5
            self.assertAlmostEqual(line, 1.0 / 6.0)
            self.assertAlmostEqual(BM.lean_weight_for(28.0, "WR", {"om_ret": full / 10}), line)
            self.assertAlmostEqual(BM.lean_weight_for(28.0, "WR", {"om_ret": full}), 0.5)
            self.assertAlmostEqual(BM.lean_weight_for(22.0, "WR", {"om_ret": 0.1, "q_swap": 1.0}), 0.5)   # QB change
            self.assertAlmostEqual(BM.lean_weight_for(34.0, "WR", {"om_ret": full}), 0.5)       # never over the maximum
            self.assertEqual(BM.lean_weight_for(22.0, "WR", None), 0.0)                # no row: the line lean only

    def test_this_week_only_and_the_guard_basis(self):
        mem = {"champ": 12.0, "L2": 8.0}
        x = {"implied": 22.0, "om_ret": BM.RET_LEAN_FULL}
        with on("WR"):
            o = BL.finish(_model(), mem, 12.5, x, "this")
            self.assertEqual(o["lean"], 0.5)
            self.assertAlmostEqual(o["median_raw"], 10.0)            # the output guard's basis stays unleaned
            self.assertAlmostEqual(o["median"], 11.0)                # half way to the Base model's 12
            self.assertEqual(BL.finish(_model(), mem, 12.5, x, "next")["lean"], 0.0)
            self.assertEqual(BL.finish(_model(), mem, 12.5, x, "neutral")["lean"], 0.0)
            self.assertEqual(BL.finish(_model("RB"), mem, 12.5, x, "this")["lean"], 0.0)

    def test_fast_equals_full(self):
        m = _model()
        row = {"implied": 22.0, "om_ret": 2.0, "qb_good_delta": 0.0, "q_swap": 0, "om_newqb": 0.0, "om_lead": None,
               "om_g": 9}
        x = {c: row.get(c) for c in BL.ROW_KEEP}
        mem = {"champ": 12.0, "L2": 8.0}
        with on("WR"):
            full = m.from_members(mem, 12.5, row, "this_week", implied=row["implied"], qb_row=row)
            fast = BL.finish(m, mem, 12.5, x, "this")
        self.assertAlmostEqual(full["lean"], 0.5 * 2.0 / BM.RET_LEAN_FULL)
        self.assertAlmostEqual(fast["median"], full["median"])
        self.assertAlmostEqual(fast["mean"], full["mean"])


@unittest.skipIf(np is None, "numpy not installed (research helpers)")
class Research(unittest.TestCase):
    """scripts/dev/returnpts/persistence.py: every history is games strictly before the game it predicts."""

    def setUp(self):
        import persistence as P
        self.P = P

    def _G(self, last_ret):
        # (week, return points, scrimmage points, return yards, pos, returns)
        g = [(w, 2.0, 5.0, 30.0, "WR", 2.0) for w in range(1, 9)]
        g.append((9, last_ret, 5.0, last_ret * 15.0, "WR", 1.0 if last_ret else 0.0))
        return {("a", 2025): g, ("b", 2025): [(w, 4.0 + w % 2, 7.0, 60.0, "WR", 3.0) for w in range(1, 10)]}

    def test_history_is_point_in_time(self):
        a = self.P.predict_slopes(self._G(2.0), lo_ret=1.0)
        b = self.P.predict_slopes(self._G(50.0), lo_ret=1.0)
        self.assertEqual(a["n"], b["n"])                    # the last game's own points never pick or move its row
        ra = self.P.turnover(self._G(0.0), 20.0)
        rb = self.P.turnover(self._G(2.0), 20.0)
        self.assertEqual(ra["k1"]["n"], rb["k1"]["n"])
        self.assertLess(ra["k1"]["any_return"], rb["k1"]["any_return"])      # the lost role shows in the outcome

    def test_lag_and_split_half(self):
        steady = [np.array([3.0, 3.1, 2.9, 3.0, 3.2, 2.8, 3.0, 3.1]), np.array([0.0, 0.1, 0.0, 0.2, 0.0, 0.1, 0.0, 0.1]),
                  np.array([6.0, 6.2, 5.9, 6.1, 6.0, 5.8, 6.1, 6.0])]
        raw, _, n = self.P.lag1(steady)
        self.assertEqual(n, 21)
        self.assertGreater(raw, 0.9)
        r, sb = self.P.split_half(steady)
        self.assertGreater(r, 0.99)
        self.assertGreaterEqual(sb, r)
        c = self.P.components(steady)
        self.assertGreater(c["true_sd"], c["game_sd"])       # players differ far more than their games do


if __name__ == "__main__":
    unittest.main()
