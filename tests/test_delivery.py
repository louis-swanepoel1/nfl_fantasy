"""scripts/delivery.py: the delivery factor's table and its rules (offline, stdlib; the research
script's own checks run only where numpy is installed). Not wired into the board."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

import delivery as DL  # noqa: E402
import stats as ST  # noqa: E402


def cells(scale_2023: float = 1.0, scale_2022: float = 1.0):
    """(season, position, horizon, state, published, scored): later seasons deliver less."""
    out = []
    for season, d in ((2020, 0.9), (2021, 0.9), (2022, 0.9 * scale_2022), (2023, 0.6 * scale_2023), (2024, 0.5)):
        for pos in DL.POSITIONS:
            for h in DL.HORIZONS:
                for st in DL.STATES:
                    k = 0.8 if st == "returner" else 1.0
                    out.append((season, pos, h, st, 5000.0, 5000.0 * d * k * (1 - 0.02 * h)))
    return out


class Factor(unittest.TestCase):
    def test_current_week_is_one(self):
        for pos in DL.POSITIONS:
            for st in (None, *DL.STATES):
                self.assertEqual(DL.delivery(pos, 0, st), 1.0)
                self.assertEqual(DL.delivery(pos, -1, st), 1.0)
        self.assertEqual(DL.delivery("RB", None), 1.0)

    def test_table_shape(self):
        t = DL.TABLE
        self.assertEqual(sorted(t["pooled"]), list(DL.HORIZONS))
        for pos in DL.POSITIONS:
            self.assertIn(pos, t, "the fitted table is missing (research_delivery.py params)")
            self.assertEqual(sorted(t[pos]), list(DL.HORIZONS))
            for h in DL.HORIZONS:
                self.assertEqual(set(t[pos][h]), {"all", *DL.STATES})
                for v in t[pos][h].values():
                    self.assertIs(type(v), float)
                    self.assertTrue(0.5 < v <= 1.05, (pos, h, v))
        pooled = [t["pooled"][h] for h in DL.HORIZONS]
        self.assertEqual(pooled, sorted(pooled, reverse=True), "further ahead never delivers more, pooled")
        self.assertLess(pooled[0], 1.0)
        # a defence never misses a game; a quarterback does
        self.assertGreater(DL.delivery("DEF", 5), DL.delivery("QB", 5))

    def test_lookup_fallbacks(self):
        self.assertEqual(DL.delivery("RB", 9, "starter"), DL.delivery("RB", 5, "starter"))
        self.assertEqual(DL.delivery("RB", 2, "no such state"), DL.TABLE["RB"][2]["all"])
        self.assertEqual(DL.delivery("RB", 2), DL.TABLE["RB"][2]["all"])
        self.assertEqual(DL.delivery("P", 2), 1.0)
        self.assertEqual(DL.delivery("RB", 3, "returner", {"pooled": {}}), 1.0)
        str_keys = {"RB": {"2": {"all": 0.8, "starter": 0.9}}}
        self.assertEqual(DL.delivery("RB", 2, "starter", str_keys), 0.9)

    def test_states(self):
        self.assertEqual(DL.state_of("Questionable", True, True), "returner")
        self.assertEqual(DL.state_of("Questionable", False, True), "questionable")
        self.assertEqual(DL.state_of(None, False, True), "starter")
        self.assertEqual(DL.state_of(None, False, False), "backup")
        self.assertTrue(DL.starter("RB", 0.5) and not DL.starter("RB", 0.49) and not DL.starter("WR", None))
        self.assertTrue(DL.starter("QB", None, 1.0) and not DL.starter("QB", 0.9, 0.0))
        self.assertTrue(DL.starter("K") and DL.starter("DEF"))


class Fit(unittest.TestCase):
    def test_point_in_time(self):
        a = DL.fit(cells(), before=2023)
        self.assertEqual(a, DL.fit(cells(scale_2023=0.1), before=2023), "2023 and later must not enter")
        self.assertNotEqual(a, DL.fit(cells(scale_2022=0.5), before=2023), "2022 must enter")
        self.assertNotEqual(a, DL.fit(cells()), "every season: the later seasons enter")
        self.assertAlmostEqual(a["pooled"][1], 0.9 * 0.98 * (3 + 0.8) / 4)
        self.assertEqual(DL.fit(cells(), before=2020)["pooled"], {h: 1.0 for h in DL.HORIZONS})
        self.assertEqual(DL.delivery("WR", 3, "returner", DL.fit(cells(), before=2020)), 1.0)

    def test_shrinkage(self):
        big = [(2021, "RB", 1, "starter", 1e7, 0.9e7), (2021, "RB", 1, "returner", 1e7, 0.5e7)]
        t = DL.fit(big)
        self.assertAlmostEqual(t["RB"][1]["starter"], 0.9, 2)
        self.assertAlmostEqual(t["RB"][1]["returner"], 0.5, 2)
        small = [(2021, "RB", 1, "starter", 1e7, 0.9e7), (2021, "RB", 1, "returner", 30.0, 0.0)]
        t = DL.fit(small)
        self.assertAlmostEqual(t["RB"][1]["returner"], t["RB"][1]["all"], delta=0.01)   # 30 points: 1%
        self.assertEqual(t["RB"][1]["questionable"], t["RB"][1]["all"])            # an empty cell is its parent
        self.assertEqual(t["WR"][1]["all"], t["pooled"][1])                         # an empty position too
        self.assertEqual(t["RB"][2]["all"], 1.0)                                    # a horizon nobody has
        # no player-specific terms: the fit reads sums only, so splitting a cell changes nothing
        halves = [(2021, "RB", 1, "starter", 0.5e7, 0.5e7), (2021, "RB", 1, "starter", 0.5e7, 0.4e7),
                  (2021, "RB", 1, "returner", 30.0, 0.0)]
        self.assertAlmostEqual(DL.fit(halves)["RB"][1]["starter"], t["RB"][1]["starter"])


class Control(unittest.TestCase):
    """The test's shape: level x d against level on identical rows, clustered by team-game."""

    def rows(self):
        out = []                                   # (level, scored, team-game)
        for g in range(40):
            for k in range(5):
                out.append((10.0 + k, 0.0 if (g + k) % 6 == 0 else 11.5 + k - (g % 3), f"g{g}"))
        return out

    def compare(self, table, squared):
        rs = self.rows()
        a = [lv - y for lv, y, _ in rs]
        b = [lv * DL.delivery("RB", 3, "starter", table) - y for lv, y, _ in rs]
        return ST.paired_diff(a, b, [c for _, _, c in rs], squared)

    def test_control_is_zero(self):
        ones = DL.fit([])
        self.assertEqual(DL.delivery("RB", 3, "starter", ones), 1.0)
        for sq in (False, True):
            d = self.compare(ones, sq)
            self.assertEqual((d["mean"], d["se"], d["z"]), (0.0, 0.0, 0.0))

    def test_a_fitted_factor_gains_when_games_are_missed(self):
        rs = self.rows()
        t = DL.fit([(2021, "RB", 3, "starter", lv, y) for lv, y, _ in rs], prior=0.0)
        self.assertLess(t["RB"][3]["starter"], 1.0)
        self.assertGreater(self.compare(t, True)["mean"], 0.0)


class Research(unittest.TestCase):
    """research_delivery.py (numpy): each season's factor comes from the seasons before it."""

    def setUp(self):
        try:
            import numpy  # noqa: F401
            import research_delivery as RD
        except ImportError as e:
            self.skipTest(f"numpy offline only: {e}")
        self.RD = RD

    def rows(self, drop_2022=0.0):
        out = []
        for s in (2020, 2021, 2022):
            for i in range(40):
                miss = (i % 4 == 0) if s < 2022 else (i % 2 == 0)
                played = [1, 1, 0 if miss else 1, 1]
                pts = 10.0 - (drop_2022 if s == 2022 else 0.0)
                out.append({"s": s, "w0": 3, "pos": "RB", "key": f"p{i}", "team": f"T{i % 8}", "weeks": [3, 4, 5, 6],
                            "L": 10.0, "N": 10.0, "neutral": 10.0, "act": [pts * p for p in played], "played": played,
                            "p_play": 1.0, "snap4": 0.7, "back": 1.0 if i == 1 else 0.0,
                            "listed": "Out" if i == 2 else None})
        return out

    def test_cells_and_point_in_time(self):
        RD = self.RD
        c = RD.Cells(self.rows())
        self.assertEqual(float(c.pub[(c.h == 2)][0]), 10.0)
        self.assertFalse(c.elig[c.absent].any(), "a player priced by an absence rule is not in the fit")
        self.assertTrue(c.ret[(c.rid == 1)].all())
        f = RD.factors(c, prior=0.0)
        self.assertTrue((f["control"] == 1.0).all())
        self.assertTrue((f["state"][c.h == 0] == 1.0).all(), "the current week is never scaled")
        m21, m22 = (c.s == 2021) & (c.h == 2) & c.elig, (c.s == 2022) & (c.h == 2) & c.elig
        self.assertTrue((f["pos"][m21] == f["pos"][m21][0]).all())
        g = RD.factors(RD.Cells(self.rows(drop_2022=5.0)), prior=0.0)
        self.assertEqual(f["pos"][m22].tolist(), g["pos"][m22].tolist(), "2022's factor must not read 2022")
        self.assertLess(f["pos"][m22][0], 1.0)
        self.assertLess(RD.fit_table(c, None, 0.0)["RB"][2]["all"], RD.fit_table(c, 2022, 0.0)["RB"][2]["all"])


if __name__ == "__main__":
    unittest.main()
