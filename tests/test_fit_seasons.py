"""The fit-season switches (data/fit_seasons.json, model.fit_seasons, model.ramp_share). Standard library only.

    python -m unittest tests.test_fit_seasons -v
"""
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts")]

import model as M  # noqa: E402


def today(season, current, weeks):
    """The rule before the switches, written out (2026): six seasons back at most, six-term normaliser."""
    back = current - season
    if not 0 <= back < 7:
        return 0.0
    cur = 0.6 * weeks / (weeks + 10)
    if back == 0:
        return cur
    past = [0.7 ** k for k in range(6)]
    return (1 - cur) * past[back - 1] / sum(past)


class FitSeasons(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(M.fit_seasons, None, True)      # back to the shipped file after each test

    def use(self, **cfg):
        p = Path(self.tmp.name) / "fit_seasons.json"
        p.write_text(json.dumps(cfg))
        return M.fit_seasons(p, reload=True)

    def test_shipped_is_the_owners_choice(self):
        # owner, 25 Dec 2026: "Keep 2020, behind a switch" -> the cut is lifted; renorm stays off
        cfg = M.fit_seasons(reload=True)
        self.assertEqual((cfg["ramp_cut"], cfg["ramp_renorm"], cfg["warning"]), (False, False, None))
        self.assertEqual(M.FIT_SEASONS_DEFAULT, {"ramp_cut": True, "ramp_renorm": False})

    def test_cut_on_seven_back_gets_nothing(self):
        self.use(ramp_cut=True)
        self.assertEqual(M.ramp_share(2020, 2027, 4), 0.0)
        self.assertEqual(M.ramp_share(2019, 2026, 10), 0.0)
        self.assertGreater(M.ramp_share(2021, 2027, 4), 0.0)

    def test_cut_off_seven_back_keeps_its_share(self):
        self.use(ramp_cut=False)
        for wk in (0, 1, 4, 11, 18):
            cur = 0.6 * wk / (wk + 10)
            z = sum(0.7 ** k for k in range(7))
            self.assertAlmostEqual(M.ramp_share(2020, 2027, wk), (1 - cur) * 0.7 ** 6 / z, places=15)
            self.assertGreater(M.ramp_share(2020, 2027, wk), 0.0)
            for s in range(2020, 2026):      # each older season is 0.7 of the next
                self.assertAlmostEqual(M.ramp_share(s, 2027, wk) / M.ramp_share(s + 1, 2027, wk), 0.7, places=12)
            self.assertAlmostEqual(sum(M.ramp_share(s, 2027, wk) for s in range(2020, 2028)), 1.0, places=12)
        self.assertEqual(M.ramp_share(2019, 2027, 4), 0.0)                # before the first fit season
        self.assertGreater(M.ramp_share(2012, 2027, 4, first=2012), 0.0)  # a wide-window fit names its first

    def test_cut_off_changes_nothing_up_to_2026(self):
        for cut in (True, False):
            self.use(ramp_cut=cut, ramp_renorm=False)
            for current in range(2020, 2027):
                for wk in range(19):
                    for s in range(2012, current + 2):
                        self.assertEqual(M.ramp_share(s, current, wk), today(s, current, wk), (cut, s, current, wk))

    def test_unreadable_file_keeps_today_with_a_warning(self):
        p = Path(self.tmp.name) / "bad.json"
        for text in ("{not json", json.dumps({"ramp_cut": "no"})):
            p.write_text(text)
            cfg = M.fit_seasons(p, reload=True)
            self.assertEqual((cfg["ramp_cut"], cfg["ramp_renorm"]), (True, False))
            self.assertTrue(cfg["warning"])
            self.assertLessEqual(len(cfg["warning"]), M.SAY_MAX)
            self.assertEqual(M.ramp_share(2020, 2027, 4), 0.0)
        cfg = M.fit_seasons(Path(self.tmp.name) / "missing.json", reload=True)
        self.assertTrue(cfg["warning"])

    def test_renorm_off_is_today_on_sums_to_one(self):
        self.use(ramp_renorm=False)
        tot = sum(M.ramp_share(s, 2023, 6) for s in range(2020, 2024))      # three past seasons
        self.assertEqual(tot, sum(today(s, 2023, 6) for s in range(2020, 2024)))
        self.assertLess(tot, 0.99)                                          # today's under-distribution
        self.use(ramp_renorm=True)
        for wk in (0, 6, 18):
            self.assertAlmostEqual(sum(M.ramp_share(s, 2023, wk) for s in range(2020, 2024)), 1.0, places=12)
        self.assertEqual(M.ramp_share(2019, 2023, 6), 0.0)
        self.assertEqual(M.ramp_share(2023, 2023, 6), today(2023, 2023, 6))  # the current season never moves
        for current in range(2020, 2027):        # neutral with six past seasons (2026) only
            same = all(M.ramp_share(s, current, w) == today(s, current, w) for s in range(2020, current + 1)
                       for w in range(19))
            self.assertEqual(same, current in (2020, 2026), current)

    def test_build_board_shows_the_warning(self):
        sys.path.insert(0, str(ROOT / "tests"))
        import fixtures
        p = Path(self.tmp.name) / "bad.json"
        p.write_text("{not json")
        warn = M.fit_seasons(p, reload=True)["warning"]
        board = M.build_board(fixtures.inputs(with_waivers=False))
        self.assertIn(warn, board.get("warnings") or [])
        M.fit_seasons(reload=True)
        board = M.build_board(fixtures.inputs(with_waivers=False))
        self.assertNotIn(warn, board.get("warnings") or [])

if __name__ == "__main__":
    unittest.main()
