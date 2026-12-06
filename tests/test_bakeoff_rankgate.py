"""Rank gate test (offline research): the gate conditions and their point-in-time rule, on synthetic dates.
Standard library only; the numpy part is skipped cleanly when numpy is hidden."""
import sys
import unittest
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts" / "dev" / "bakeoff" / "rankgate"))
import rule as G  # noqa: E402

try:
    import numpy  # noqa: F401
    HAVE_NUMPY = True
except ImportError:
    HAVE_NUMPY = False

# a synthetic season: week 4 games Thu 2026-09-24, Sun 09-27, Mon 09-28; week 5 Thu 10-01, Sun 10-04, Mon 10-05
GAMES = [{"season": "2026", "week": "4", "gameday": d, "game_type": "REG"} for d in ("2026-09-24", "2026-09-27", "2026-09-28")] + \
        [{"season": "2026", "week": "5", "gameday": d, "game_type": "REG"} for d in ("2026-10-01", "2026-10-04", "2026-10-05")] + \
        [{"season": "2026", "week": "5", "gameday": "2026-10-06", "game_type": "POST"}]
SCRAPES = ["2026-09-18", "2026-09-25", "2026-10-02"]          # Fridays
WD = G.week_dates(GAMES)
PREV5 = G.prev_last(WD, 2026, 5)


class TestDates(unittest.TestCase):
    def test_prev_last_and_wednesday(self):
        self.assertEqual(PREV5, date(2026, 9, 28))                  # week 4's Monday game; POST rows ignored
        self.assertIsNone(G.prev_last(WD, 2026, 4))
        self.assertEqual(G.wednesday(WD[(2026, 5)]), date(2026, 9, 30))

    def test_scrape_strictly_before(self):
        self.assertEqual(G.scrape_before(SCRAPES, "2026-10-04"), date(2026, 10, 2))
        self.assertEqual(G.scrape_before(SCRAPES, "2026-10-02"), date(2026, 9, 25))   # dated on the day: not used
        self.assertIsNone(G.scrape_before(SCRAPES, "2026-09-18"))
        self.assertIsNone(G.scrape_before(["2026-09-01"], "2026-09-20"))               # over MAX_AGE

    def test_states(self):
        wed = G.wednesday(WD[(2026, 5)])
        sun, thu = "2026-10-04", "2026-10-01"
        self.assertEqual(G.state_scrape("final", SCRAPES, sun, wed, PREV5), date(2026, 10, 2))
        self.assertEqual(G.state_scrape("midweek", SCRAPES, sun, wed, PREV5), date(2026, 9, 25))   # last Friday's
        self.assertEqual(G.state_scrape("thursday", SCRAPES, thu, wed, PREV5), date(2026, 9, 25))
        self.assertEqual(G.state_scrape("missed", SCRAPES, sun, wed, PREV5), date(2026, 9, 25))    # Friday file absent
        self.assertEqual(G.state_scrape("missed", SCRAPES, thu, wed, PREV5), date(2026, 9, 25))    # unchanged
        # a later scrape is never read, whatever the state
        later = SCRAPES + ["2026-10-04", "2026-10-09"]
        for st in ("final", "midweek", "thursday", "missed"):
            d = G.state_scrape(st, later, sun, wed, PREV5)
            self.assertLess(d, date(2026, 10, 4))


class TestGates(unittest.TestCase):
    def test_own_week(self):
        self.assertTrue(G.use_ranked("G1", date(2026, 10, 2), "2026-10-04", PREV5))      # Sunday, this Friday's
        self.assertTrue(G.use_ranked("G1", date(2026, 10, 2), "2026-10-05", PREV5))      # Monday, this Friday's
        self.assertFalse(G.use_ranked("G1", date(2026, 9, 25), "2026-10-01", PREV5))     # Thursday, last Friday's
        self.assertFalse(G.use_ranked("G1", date(2026, 9, 25), "2026-10-04", PREV5))     # midweek / missed file
        self.assertFalse(G.use_ranked("G1", date(2026, 9, 28), "2026-10-04", PREV5))     # dated on week 4's last game
        self.assertTrue(G.use_ranked("G1", date(2026, 9, 29), "2026-10-04", PREV5))      # the day after it
        self.assertFalse(G.use_ranked("G1", None, "2026-10-04", PREV5))

    def test_age(self):
        self.assertTrue(G.use_ranked("G2", date(2026, 10, 2), "2026-10-05", PREV5))      # 3 days
        self.assertFalse(G.use_ranked("G2", date(2026, 10, 1), "2026-10-05", PREV5))     # 4 days
        self.assertFalse(G.use_ranked("G2", date(2026, 9, 25), "2026-10-01", PREV5))     # 6 days

    def test_always_and_unknown(self):
        self.assertTrue(G.use_ranked("G0", date(2026, 9, 25), "2026-10-04", PREV5))
        self.assertTrue(G.use_ranked("G4", date(2026, 9, 25), "2026-10-04", PREV5))
        self.assertFalse(G.use_ranked("G0", None, "2026-10-04", PREV5))
        with self.assertRaises(ValueError):
            G.use_ranked("G9", date(2026, 9, 25), "2026-10-04", PREV5)

    def test_breaking_the_rule_fails(self):
        """A gate that read the scrape dated on game day would use it: the strict-before rule must refuse it."""
        d = G.state_scrape("final", SCRAPES + ["2026-10-04"], "2026-10-04", None, PREV5)
        self.assertNotEqual(d, date(2026, 10, 4))


@unittest.skipUnless(HAVE_NUMPY, "numpy hidden")
class TestNumpyGates(unittest.TestCase):
    def test_shift_const_matches_rule(self):
        import numpy as np

        class M:   # minimal matrix
            pass
        m = M()
        m.season = np.array([2021] * 400 + [2021] * 3)
        m.week = np.array([2] * 400 + [3] * 3)
        m.y = np.r_[np.full(400, 5.0), [1.0, 2.0, 3.0]]
        m.graded = np.ones(403, bool)
        m.n = 403
        sys.path.insert(0, str(HERE.parent / "scripts" / "dev" / "bakeoff"))
        try:
            import score_gate as SG
        except ImportError as e:   # the bake-off modules need the research venv
            self.skipTest(str(e))
        p = np.full(403, 4.0)
        c = SG.shift_const(m, p)
        self.assertEqual(c[400], 1.0)          # median of week 2's residuals (5 - 4)
        self.assertEqual(c[0], 0.0)            # nothing before week 2
        self.assertTrue(np.allclose(SG.shifted(p, c)[400:], 5.0))


if __name__ == "__main__":
    unittest.main()
