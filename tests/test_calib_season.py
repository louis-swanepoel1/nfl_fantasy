"""The calib-season selection rule (scripts/dev/calibseason/rule.py): synthetic curves. Standard library only."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "dev" / "calibseason"))

import rule as R  # noqa: E402

GRID = [0.03, 0.1, 0.3, 1, 3, 10, 30, 100, 300]


def se_const(se):
    return lambda best, v: se


class TestRule(unittest.TestCase):
    def test_sharp_curve_takes_the_lowest(self):
        curve = {v: abs(i - 6) * 1.0 for i, v in enumerate(GRID)}          # best at 30, steep
        r = R.pick(GRID, curve, se_const(0.1), today=1)
        self.assertEqual((r["pick"], r["kind"], r["flat"], r["inert"], r["edge"]), (30, "lowest", False, False, False))
        self.assertEqual(r["plateau"], [30])

    def test_flat_curve_takes_the_plateau_centre_not_the_lowest(self):
        # five of nine values within 1 SE of the best (the best is the plateau's last value): centre, not best
        curve = dict(zip(GRID, [5, 5, 0.09, 0.08, 0.07, 0.06, 0.0, 5, 5]))
        r = R.pick(GRID, curve, se_const(0.1), today=1)
        self.assertEqual(r["plateau"], [0.3, 1, 3, 10, 30])
        self.assertTrue(r["flat"])
        self.assertEqual((r["pick"], r["kind"]), (3, "plateau centre"))
        self.assertNotEqual(r["pick"], r["best"])

    def test_even_plateau_takes_the_middle_value_nearer_the_best(self):
        curve = dict(zip(GRID, [5, 5, 0.05, 0.05, 0.05, 0.05, 0.0, 0.05, 5]))   # six within; best 30
        r = R.pick(GRID, curve, se_const(0.1), today=1)
        self.assertEqual(r["plateau"], [0.3, 1, 3, 10, 30, 100])
        self.assertEqual(r["pick"], 10)                                   # middles 3 and 10; 10 is nearer 30

    def test_whole_grid_within_is_inert_and_today_stands(self):
        curve = {v: 0.01 * i for i, v in enumerate(GRID)}
        r = R.pick(GRID, curve, se_const(1.0), today=1)
        self.assertEqual((r["pick"], r["kind"], r["inert"], r["edge"]), (1, "inert", True, False))

    def test_just_under_half_the_grid_is_not_flat(self):
        curve = dict(zip(GRID, [5, 5, 5, 0.05, 0.0, 0.05, 0.05, 5, 5]))     # four of nine within
        r = R.pick(GRID, curve, se_const(0.1), today=1)
        self.assertFalse(r["flat"])
        self.assertEqual(r["pick"], 3)

    def test_a_value_exactly_one_se_away_is_within(self):
        curve = dict(zip(GRID, [5, 5, 5, 0.1, 0.0, 5, 5, 5, 5]))
        self.assertEqual(R.plateau(GRID, curve, se_const(0.1)), [1, 3])
        self.assertEqual(R.plateau(GRID, curve, se_const(0.0999)), [3])

    def test_per_value_se_is_read(self):
        curve = dict(zip(GRID, [5, 5, 5, 0.1, 0.0, 0.1, 5, 5, 5]))
        se = lambda best, v: 0.2 if v == 10 else 0.01                      # noqa: E731
        self.assertEqual(R.plateau(GRID, curve, se), [3, 10])

    def test_edge_pick_is_flagged_and_extended(self):
        curve = {v: -i for i, v in enumerate(GRID)}                        # falls all the way: best at 300
        r = R.pick(GRID, curve, se_const(0.1), today=1)
        self.assertTrue(r["edge"])
        g2 = R.extend(GRID, r["pick"], lambda g, side: g[-1] * 3 if side == "high" else g[0] / 3)
        self.assertEqual(g2[-1], 900)
        self.assertIsNone(R.extend(GRID, 3, lambda g, side: 1))
        self.assertIsNone(R.extend(GRID, 300, lambda g, side: None))

    def test_pooled_curve_weighs_seasons_equally(self):
        by = {2021: {1: 4.0, 3: 2.0}, 2022: {1: 2.0, 3: 6.0}}
        self.assertEqual(R.pooled_curve(by, [2021, 2022]), {1: 3.0, 3: 4.0})
        self.assertEqual(R.pooled_curve(by, [2021]), {1: 4.0, 3: 2.0})

    def test_nested_path_never_reads_the_season_it_scores(self):
        g = [1, 3, 10]
        # 2021 and 2022 say 3; 2023 says 10 loudly: 2023 must still be scored at 3, 2024 only then moves
        by = {2021: {1: 5.0, 3: 1.0, 10: 5.0}, 2022: {1: 5.0, 3: 1.0, 10: 5.0},
              2023: {1: 50.0, 3: 40.0, 10: 0.0}, 2024: {1: 0.0, 3: 9.0, 10: 9.0}}
        n = R.nested(by, g, by, lambda S: se_const(0.1), today=1)
        self.assertEqual([n[y]["value"] for y in (2021, 2022, 2023, 2024)], [1, 3, 3, 10])
        self.assertEqual(n[2023]["seasons"], [2021, 2022])
        by[2024] = {1: 99.0, 3: 99.0, 10: 99.0}                            # the scored season never moves its own pick
        self.assertEqual(R.nested(by, g, by, lambda S: se_const(0.1), today=1)[2024]["value"], 10)

    def test_pass_rule(self):
        ok = dict(adopt=True, derived=3, today=1, edge=False, inert=False, fixed_gain=0.01, pick_right_z=-0.4)
        self.assertEqual(R.passes(**ok), (True, []))
        for change in (dict(adopt=False), dict(derived=1), dict(edge=True), dict(inert=True), dict(fixed_gain=-0.001),
                       dict(pick_right_z=-1.2), dict(guards=2)):
            self.assertFalse(R.passes(**{**ok, **change})[0], change)
        self.assertTrue(R.passes(**{**ok, "guards": 1})[0])

    def test_a_deliberately_wrong_rule_fails(self):
        """Mutations of the rule: each must give a different answer on a curve above."""
        flat = dict(zip(GRID, [5, 5, 0.09, 0.08, 0.07, 0.06, 0.0, 5, 5]))
        right = R.pick(GRID, flat, se_const(0.1), today=1)["pick"]
        self.assertNotEqual(R.best_of(GRID, flat), right)                  # "always the lowest" is wrong here
        saved = R.FLAT_SHARE
        try:
            R.FLAT_SHARE = 0.9                                             # "flat needs 90% of the grid"
            self.assertNotEqual(R.pick(GRID, flat, se_const(0.1), today=1)["pick"], right)
        finally:
            R.FLAT_SHARE = saved
        saved = R.TOL_SE
        try:
            R.TOL_SE = 100.0                                               # "within 100 SE": everything inert
            self.assertNotEqual(R.pick(GRID, flat, se_const(0.1), today=1)["pick"], right)
        finally:
            R.TOL_SE = saved


class TestEqualCountEdges(unittest.TestCase):
    """own_model_eval's calib_bins option: its default is today's behaviour (numpy; skipped when numpy is hidden)."""

    def test_default_is_unchanged_and_bins_are_equal_count(self):
        try:
            import numpy as np
            import own_model_eval as E
        except ImportError:
            self.skipTest("numpy hidden")
        import own_model as OM
        v = np.arange(1.0, 101.0)
        self.assertEqual(E.equal_count_edges(v, 1), ())
        e = E.equal_count_edges(v, 4)
        self.assertEqual(len(e), 3)
        counts = np.bincount(np.searchsorted(np.array(e), v, side="right"))
        self.assertTrue((counts == 25).all(), counts)
        saved = OM.CALIB_EDGES
        with E.calib_edges_as(e):
            self.assertEqual(tuple(OM.CALIB_EDGES), tuple(e))
        self.assertEqual(OM.CALIB_EDGES, saved)
        import inspect
        src = inspect.getsource(E.fit_np)
        self.assertIn('opts.get("calib_bins")', src)                        # read only as an option


if __name__ == "__main__":
    unittest.main()
