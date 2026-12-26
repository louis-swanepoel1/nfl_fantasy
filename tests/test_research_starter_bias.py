"""Starter-bias research helpers (scripts/research_starter_bias.py): offline, synthetic rows. The module needs numpy
(offline research); with numpy hidden, as in CI's build gate, the whole file skips."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
try:
    import numpy as np
    import research_starter_bias as SB
    HAVE = True
except ImportError:             # numpy hidden: research code, nothing to test at runtime
    np = SB = None
    HAVE = False
NEED = unittest.skipUnless(HAVE, "numpy not available (offline research code)")


@NEED
class TopN(unittest.TestCase):
    def setUp(self):
        # two weeks; week 1 has five players who played and one who did not (the highest number of all)
        self.season = np.array([2025] * 6 + [2025] * 4)
        self.week = np.array([1] * 6 + [2] * 4)
        self.num = np.array([9.0, 7.0, 8.0, 3.0, 5.0, 99.0, 1.0, 4.0, 2.0, np.nan])
        self.played = np.array([True] * 5 + [False] + [True] * 4)

    def test_top_is_per_week_among_those_who_played(self):
        m = SB.top_n(self.season, self.week, self.num, self.played, 2)
        self.assertEqual(np.where(m)[0].tolist(), [0, 2, 7, 8])      # 9 and 8 in week 1; 4 and 2 in week 2
        self.assertFalse(m[5], "a player who did not play is never a starter, whatever his number")
        self.assertFalse(m[9], "a row without a number is never ranked")

    def test_bands_do_not_overlap(self):
        a = SB.top_n(self.season, self.week, self.num, self.played, 2)
        b = SB.top_n(self.season, self.week, self.num, self.played, 4, lo=2)
        self.assertFalse((a & b).any())
        self.assertEqual(np.where(b)[0].tolist(), [1, 4, 6])           # ranks 3-4 in week 1; rank 3 in week 2

    def test_fewer_than_n(self):
        m = SB.top_n(self.season, self.week, self.num, self.played, 50)
        self.assertEqual(int(m.sum()), 8)


@NEED
class AboveZ(unittest.TestCase):
    def test_level_is_zero(self):
        miss = np.array([1.0, -1.0] * 50)
        ab, z = SB.above_z(miss, np.arange(100))
        self.assertAlmostEqual(ab, 0.5)
        self.assertAlmostEqual(z, 0.0)

    def test_sign_and_size(self):
        miss = np.array([1.0] * 60 + [-1.0] * 40)
        ab, z = SB.above_z(miss, np.arange(100))
        self.assertAlmostEqual(ab, 0.6)
        self.assertAlmostEqual(z, 0.1 / (0.24 / 99) ** 0.5, places=6)     # independent rows: the plain binomial z
        self.assertLess(SB.above_z(-miss, np.arange(100))[1], 0)

    def test_a_tie_is_not_above(self):
        self.assertAlmostEqual(SB.above_z(np.array([0.0] * 40), np.arange(40))[0], 0.0)

    def test_clustering_widens_the_error(self):
        miss = np.array([1.0] * 60 + [-1.0] * 40)
        free = SB.above_z(miss, np.arange(100))[1]
        grouped = SB.above_z(miss, np.repeat(np.arange(10), 10))[1]       # whole team-games move together
        self.assertLess(grouped, free)

    def test_difference_of_two_groups(self):
        v = np.array([1.0] * 70 + [0.0] * 30 + [1.0] * 50 + [0.0] * 50)
        g = np.array([True] * 100 + [False] * 100)
        d = SB.diff_z(v, g, np.arange(200))
        self.assertAlmostEqual(d["diff"], 0.2)
        self.assertGreater(d["z"], 2.5)
        self.assertIsNone(SB.diff_z(v[:40], g[:40], np.arange(40)), "a group under 30 rows is not read")


@NEED
class Lag4(unittest.TestCase):
    def table(self, drawn_w5=30.0):
        # one team, weeks 1-5: two rows a week; expected 20 a week, drawn 22 in weeks 1-4 and `drawn_w5` in week 5
        season, week, team, drawn, exp = [], [], [], [], []
        for w in range(1, 6):
            for half in (0.5, 0.5):
                season.append(2025)
                week.append(w)
                team.append("AAA")
                drawn.append((drawn_w5 if w == 5 else 22.0) * half)
                exp.append(20.0 * half)
        return SB.team_weeks(season, week, team, drawn, exp, [True] * len(week))

    def test_value(self):
        tw = self.table()
        self.assertAlmostEqual(SB.lag4(tw, 2025, "AAA", 5), 0.10)             # weeks 1-4: 88 drawn / 80 expected
        self.assertAlmostEqual(SB.lag4(tw, 2025, "AAA", 3), 0.10)             # weeks 1-2 only
        self.assertIsNone(SB.lag4(tw, 2025, "AAA", 1), "no earlier week: no reading")
        self.assertIsNone(SB.lag4(tw, 2024, "AAA", 5), "another season never counts")
        self.assertIsNone(SB.lag4(tw, 2025, "BBB", 5))

    def test_window_is_four_weeks(self):
        tw = self.table()
        tw[(2025, "AAA")][1] = [100.0, 20.0]                                   # five weeks back from week 6
        self.assertAlmostEqual(SB.lag4(tw, 2025, "AAA", 6), (22 * 3 + 30) / 80 - 1)

    def test_only_earlier_weeks(self):
        """The row's own week must not move its lag4: what the team drew this week is the outcome."""
        a, b = self.table(drawn_w5=30.0), self.table(drawn_w5=5.0)
        self.assertEqual(SB.lag4(a, 2025, "AAA", 5), SB.lag4(b, 2025, "AAA", 5))
        rows = (np.array([2025]), np.array([5]), np.array(["AAA"]))
        self.assertEqual(SB.lag4_rows(a, *rows).tolist(), SB.lag4_rows(b, *rows).tolist())

    def test_a_leaked_current_week_is_caught(self):
        """The same check on a deliberately leaky reading (the row's own week let in) must fail."""
        a, b = self.table(drawn_w5=30.0), self.table(drawn_w5=5.0)
        with self.assertRaises(AssertionError):
            self.assertEqual(SB.lag4(a, 2025, "AAA", 5, _leak=True), SB.lag4(b, 2025, "AAA", 5, _leak=True))

    def test_rows_who_did_not_play_are_left_out(self):
        tw = SB.team_weeks([2025, 2025], [1, 1], ["AAA", "AAA"], [10.0, 99.0], [8.0, 50.0], [True, False])
        self.assertEqual(tw[(2025, "AAA")][1], [10.0, 8.0])
        tw = SB.team_weeks([2025], [1], ["AAA"], [float("nan")], [8.0], [True])
        self.assertNotIn((2025, "AAA"), tw)

    def test_last4_share_reads_earlier_games_only(self):
        lines = {"p": [(2025, w, 5.0, 25.0) for w in range(1, 6)] + [(2025, 6, 25.0, 25.0)]}
        sh, n = SB.last4_share([2025, 2025, 2024], [6, 2, 6], ["p", "p", "p"], lines)
        self.assertAlmostEqual(sh[0], 0.2)                                     # week 6's own 25 targets not counted
        self.assertEqual(n.tolist(), [4.0, 1.0, 0.0])
        self.assertTrue(np.isnan(sh[2]))


@NEED
class Rule(unittest.TestCase):
    def test_registered_bars(self):
        self.assertEqual((SB.WR_BAR, SB.OTHER_BAR, SB.DIAG_BAR), (2.0, 2.6, 1.5))
        self.assertEqual((SB.LAG_HI, SB.LAG_LO, SB.LAG_N, SB.SERVED_MIN), (0.10, 0.0, 4, 5.0))
        self.assertEqual(SB.CELLS, {"QB": (12, 24), "RB": (12, 24, 36), "WR": (12, 24, 36), "TE": (12, 24)})
        self.assertEqual(SB.PRIMARY, "wr_tden_cap_served_seedmean")


if __name__ == "__main__":
    unittest.main()
