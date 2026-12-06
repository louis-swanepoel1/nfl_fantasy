"""Offline checks for the blend-audit research helpers (scripts/dev/bakeoff/audit). Needs numpy (skipped without)."""
import sys
import unittest
from pathlib import Path

try:
    import numpy as np
except ImportError:          # CI has no numpy
    np = None

AUDIT = Path(__file__).resolve().parents[1] / "scripts" / "dev" / "bakeoff" / "audit"
GAME = ["t_g_implied", "implied", "t_g_opp_implied", "g_total", "total", "t_g_spread", "spread", "g_spread_home",
        "g_spread_abs", "t_g_dog7", "t_g_fav7", "g_shootout", "t_g_wp", "g_home_wp", "li", "t_g_li", "snap_x_imp",
        "opp_x_imp", "om_opp_x_imp", "om_xpts_imp_cq", "t_g_home", "snap4", "usage"]


def _setup():
    for p in (AUDIT, AUDIT.parent / "lines", AUDIT.parent, AUDIT.parents[2]):
        if str(p) not in sys.path:
            sys.path.insert(0, str(p))
    import effects
    import acommon
    return effects, acommon


@unittest.skipIf(np is None, "numpy not available")
class GameMove(unittest.TestCase):
    def setUp(self):
        self.EF, _ = _setup()
        self.ci = {c: i for i, c in enumerate(GAME)}
        imp, opp = 24.0, 20.0
        row = {"t_g_implied": imp, "implied": imp, "t_g_opp_implied": opp, "g_total": imp + opp, "total": imp + opp - 44,
               "t_g_spread": imp - opp, "spread": imp - opp, "g_spread_home": imp - opp, "g_spread_abs": 4.0,
               "t_g_dog7": 0.0, "t_g_fav7": 0.0, "g_shootout": 0.0, "t_g_wp": 0.62, "g_home_wp": 0.62, "li": 0.1,
               "t_g_li": 0.1, "snap_x_imp": 0.8 * imp, "opp_x_imp": 0.1 * imp, "om_opp_x_imp": 0.12 * imp,
               "om_xpts_imp_cq": 14.0 * imp / 22, "t_g_home": 1.0, "snap4": 0.8, "usage": 7.0}
        self.X = np.array([[row[c] for c in GAME]], float)

    def g(self, X, c):
        return X[0, self.ci[c]]

    def test_no_change_control(self):
        Xm, _ = self.EF.game_moved(self.X.copy(), self.ci, 0.0, 0.0)
        np.testing.assert_allclose(Xm, self.X, atol=1e-9)

    def test_spread_move_holds_total(self):
        Xm, mv = self.EF.game_moved(self.X.copy(), self.ci, 1.5, -1.5)
        self.assertEqual(self.g(Xm, "g_total"), 44.0)
        self.assertEqual(self.g(Xm, "t_g_spread"), 7.0)
        self.assertEqual(self.g(Xm, "t_g_fav7"), 1.0)
        self.assertGreater(self.g(Xm, "t_g_wp"), 0.62)
        self.assertAlmostEqual(self.g(Xm, "om_xpts_imp_cq"), 14.0 * 25.5 / 22, places=9)
        self.assertEqual(self.g(Xm, "usage"), 7.0)

    def test_total_move_holds_spread(self):
        Xm, mv = self.EF.game_moved(self.X.copy(), self.ci, 2.5, 2.5)
        self.assertEqual(self.g(Xm, "t_g_spread"), 4.0)
        self.assertEqual(self.g(Xm, "g_total"), 49.0)
        self.assertAlmostEqual(self.g(Xm, "t_g_wp"), 0.62, places=9)
        L = self.EF.legacy_game({"li": np.array([0.1]), "snap4": np.array([0.8]), "om_xpts_imp_cq": np.array([10.0]),
                                 "implied": np.array([24.0]), "spread": np.array([4.0]), "total": np.array([0.0])},
                                np.array([0]), mv)
        self.assertEqual(L["total"][0], 5.0)
        self.assertAlmostEqual(L["om_xpts_imp_cq"][0], 10.0 * 26.5 / 24, places=9)


class _M:
    def __init__(self, cols, X, n):
        self.cols, self.X, self.n = cols, X, n
        self.ci = {c: i for i, c in enumerate(cols)}


@unittest.skipIf(np is None, "numpy not available")
class Moves(unittest.TestCase):
    def setUp(self):
        self.EF, self.A = _setup()

    def test_mate_off_frees_the_room(self):
        cols = ["a_mate_key_out", "a_mate_out_tsh", "a_mate_pos_out_sh", "a_room_act_sh", "a_room_best_sh",
                "a_room_best_act_sh"]
        X = np.array([[1.0, 0.25, 0.25, 0.30, 0.25, 0.15]], np.float32)
        F = self.A.Frame(_M(cols, X, 1), {"vacated": np.array([3.0])})
        v = self.EF._mate_off(F, np.array([0]))
        self.assertEqual(v["a_mate_key_out"], 0.0)
        self.assertEqual(v["vacated"], 0.0)
        self.assertAlmostEqual(float(v["a_room_act_sh"][0]), 0.55, places=6)
        self.assertAlmostEqual(float(v["a_room_best_act_sh"][0]), 0.25, places=6)

    def test_apply_writes_only_existing_columns(self):
        X = np.zeros((2, 2))
        out = self.EF.apply_X(X, {"a": 0, "b": 1}, slice(None), {"a": 1.0, "zz": 5.0})
        np.testing.assert_array_equal(out[:, 0], [1.0, 1.0])
        np.testing.assert_array_equal(out[:, 1], [0.0, 0.0])

    def test_every_effect_is_defined(self):
        kinds = {e["kind"] for e in self.EF.EFFECTS}
        self.assertEqual(kinds, {"flag", "opp", "game"})
        for e in self.EF.EFFECTS:
            self.assertIn("aff", e)
            if e["kind"] == "flag":
                self.assertTrue(callable(e["move"]))


class _Mrows:
    def __init__(self, y, cluster):
        self.y, self.cluster = y, cluster


@unittest.skipIf(np is None, "numpy not available")
class Leftover(unittest.TestCase):
    def setUp(self):
        _, self.A = _setup()

    def test_recovers_a_planted_effect(self):
        rng = np.random.default_rng(0)
        n = 4000
        num = rng.uniform(2, 15, n)
        flag = (rng.uniform(size=n) < 0.2).astype(float)
        y = num - 1.5 * flag + rng.normal(0, 1, n)
        M = _Mrows(y, np.arange(n) // 2)
        b, z = self.A.leftover_given(M, num, flag, np.ones(n, bool))
        self.assertAlmostEqual(b, -1.5, delta=0.15)
        self.assertLess(z, -10)
        b0, z0 = self.A.leftover_given(M, num - 1.5 * flag, flag, np.ones(n, bool))
        self.assertLess(abs(b0), 0.15)          # nothing left once the number carries the effect


if __name__ == "__main__":
    unittest.main()
