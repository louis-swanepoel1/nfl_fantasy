"""history_window: the wide adoption window's seasons (standard library; longer history, owner 25 Dec 2026;
QB, K and DEF only, owner 26 Dec 2026: RB, WR and TE stay on 2021-26)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import history_window as HW  # noqa: E402
import protocol as P  # noqa: E402


class SixWindow(unittest.TestCase):
    def test_six_is_today(self):
        w = HW.Window()
        for pos in ("QB", "RB", "WR", "TE", "K", "DEF", "ALL", None):
            self.assertEqual(w.seasons_for(pos), list(P.ADOPT_SEASONS))
        self.assertEqual(w.pooled_only(range(2012, 2027)), [])
        self.assertFalse(w.wide)

    def test_constants_match_protocol(self):
        self.assertEqual(HW.FIRST_SCORED, P.FIRST_SCORED)
        self.assertEqual(HW.CURRENT, P.CURRENT)
        self.assertEqual(HW.ADOPT_FROM, P.ADOPT_FROM)         # one set of numbers
        self.assertEqual(HW.POOLED_ONLY_BEFORE, P.POOLED_ONLY_BEFORE)
        for pos in ("QB", "RB", "WR", "TE", "K", "DEF", "ALL", None):
            for wide in (False, True):
                self.assertEqual(tuple(HW.seasons_for(pos, wide=wide)), P.seasons_for(pos, wide=wide), (pos, wide))


class WideWindow(unittest.TestCase):
    def setUp(self):
        self.w = HW.Window("wide")

    def test_registered_seasons(self):
        for pos in ("QB", "K", "DEF"):
            self.assertEqual(self.w.seasons_for(pos), list(range(2013, 2027)))
            self.assertEqual(len(self.w.seasons_for(pos)), 14)
            self.assertEqual(self.w.fit_from(pos), 2012)
        for pos in ("RB", "WR", "TE"):            # exactly today's six seasons, none pooled only
            self.assertEqual(self.w.seasons_for(pos), list(P.ADOPT_SEASONS))
            self.assertEqual(self.w.pooled_only(self.w.seasons_for(pos)), [])
            self.assertEqual(self.w.fit_from(pos), 2018)

    def test_all_is_union(self):
        self.assertEqual(self.w.all_seasons(), list(range(2013, 2027)))
        self.assertEqual(self.w.all_seasons(("RB", "WR", "TE")), list(P.ADOPT_SEASONS))
        self.assertEqual(self.w.seasons_for("ALL"), list(range(2013, 2027)))

    def test_pooled_only_before_2021(self):
        self.assertEqual(self.w.pooled_only(self.w.seasons_for("QB")), list(range(2013, 2021)))
        self.assertEqual(self.w.pooled_only(self.w.seasons_for("RB")), [])
        self.assertEqual(self.w.pooled_only([2021, 2026]), [])
        self.assertEqual(HW.pooled_only([2020, 2021]), [2020])
        self.assertEqual(HW.seasons_for("TE", wide=True)[0], 2021)
        self.assertEqual(HW.seasons_for("K", wide=True)[0], 2013)
        self.assertEqual(HW.seasons_for("TE")[0], 2021)

    def test_unknown_window(self):
        with self.assertRaises(ValueError):
            HW.Window("eight")


if __name__ == "__main__":
    unittest.main()
