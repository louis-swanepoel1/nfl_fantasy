"""Offline checks for the blend-lines research helpers (scripts/dev/bakeoff/lines). Needs numpy (skipped without)."""
import sys
import unittest
from pathlib import Path

try:
    import numpy as np
except ImportError:          # CI has no numpy
    np = None

LINES = Path(__file__).resolve().parents[1] / "scripts" / "dev" / "bakeoff" / "lines"


@unittest.skipIf(np is None, "numpy not available")
class MovedGame(unittest.TestCase):
    def setUp(self):
        for p in (LINES, LINES.parent, LINES.parents[2]):
            sys.path.insert(0, str(p))
        import pd
        self.pd = pd
        self.cols = ["t_g_implied", "implied", "t_g_opp_implied", "g_total", "total", "t_g_spread", "spread",
                     "g_spread_home", "g_spread_abs", "t_g_dog7", "t_g_fav7", "g_shootout", "t_g_wp", "g_home_wp",
                     "li", "t_g_li", "snap_x_imp", "opp_x_imp", "om_opp_x_imp", "om_xpts_imp_cq", "t_g_home", "snap4",
                     "usage"]
        self.ci = {c: i for i, c in enumerate(self.cols)}
        imp, opp, home = 10.0, 26.5, 1.0
        row = {"t_g_implied": imp, "implied": imp, "t_g_opp_implied": opp, "g_total": imp + opp,
               "total": imp + opp - 44, "t_g_spread": imp - opp, "spread": imp - opp, "g_spread_home": imp - opp,
               "g_spread_abs": opp - imp, "t_g_dog7": 1.0, "t_g_fav7": 0.0, "g_shootout": 0.0, "t_g_wp": 0.1,
               "g_home_wp": 0.1, "li": -0.8, "t_g_li": -0.8, "snap_x_imp": 0.8 * imp, "opp_x_imp": 0.1 * imp,
               "om_opp_x_imp": 0.12 * imp, "om_xpts_imp_cq": 14.0 * imp / 22, "t_g_home": home, "snap4": 0.8,
               "usage": 7.0}
        self.X = np.array([[row[c] for c in self.cols]])

    def test_no_change_control(self):
        Xm, mv = self.pd.moved(self.X, self.ci, 10.0, "opp")
        np.testing.assert_allclose(Xm[:, [self.ci[c] for c in self.cols if c not in ("t_g_wp", "g_home_wp")]],
                                   self.X[:, [self.ci[c] for c in self.cols if c not in ("t_g_wp", "g_home_wp")]],
                                   atol=1e-9)
        self.assertAlmostEqual(Xm[0, self.ci["t_g_wp"]], 0.1, places=6)

    def test_consistent_move(self):
        Xm, mv = self.pd.moved(self.X, self.ci, 30.0, "opp")
        g = lambda c: Xm[0, self.ci[c]]
        self.assertEqual(g("t_g_opp_implied"), 26.5)            # opponent held
        self.assertEqual(g("t_g_spread"), 3.5)                  # spread = implied - opponent
        self.assertEqual(g("g_total"), 56.5)
        self.assertEqual(g("total"), 12.5)
        self.assertEqual(g("g_shootout"), 1.0)                  # total 56.5, |spread| 3.5: the store's rule (<= 3.5)
        self.assertEqual(g("t_g_dog7"), 0.0)
        self.assertGreater(g("t_g_wp"), 0.5)
        self.assertAlmostEqual(g("om_xpts_imp_cq"), 14.0 * 30 / 22, places=9)
        self.assertAlmostEqual(g("snap_x_imp"), 0.8 * 30, places=9)
        self.assertAlmostEqual(g("li"), -0.8 + np.log(3.0), places=9)
        self.assertEqual(g("usage"), 7.0)                       # usage held

    def test_shootout_rule(self):
        Xm, _ = self.pd.moved(self.X, self.ci, 28.0, "total")   # total held at 36.5: opponent 8.5
        self.assertEqual(Xm[0, self.ci["t_g_opp_implied"]], 8.5)
        self.assertEqual(Xm[0, self.ci["g_shootout"]], 0.0)


if __name__ == "__main__":
    unittest.main()
