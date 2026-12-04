"""Acceptance test: replay Week 11 of 2026 with pre-kickoff data (CLAUDE.md).

Runs against live Sleeper + nflverse data:  python -m unittest discover tests
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from build_board import gather  # noqa: E402
from model import build_board  # noqa: E402


class Week11Replay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.board = build_board(gather(replay=11))
        cls.p = {p["name"]: p for p in cls.board["players"]}

    def test_only_pre_kickoff_stats(self):
        for p in self.board["players"]:
            # Current-season entries are week numbers; last season's are labelled "2025 W17".
            this_season = [w for w in p.get("window_weeks") or [] if isinstance(w, int)]
            self.assertTrue(all(w < 11 for w in this_season), p["name"])

    def test_mcconkey_target_rate_vs_flournoy(self):
        m, f = self.p["Ladd McConkey"], self.p["Ryan Flournoy"]
        self.assertGreater(m["share_l4"], f["share_l4"])
        self.assertGreater(m["weighted_share"], f["weighted_share"])
        # Expected targets also carry team volume and the +/-10% matchup nudge,
        # so they can tie; the acceptance criterion is the target rate.

    def test_flournoy_third_receiver_on_big_favourite(self):
        f = self.p["Ryan Flournoy"]
        self.assertGreaterEqual(f["spread"], 7)
        self.assertEqual(f["depth_rank"], 3)
        self.assertIn("volume_risk", [x["code"] for x in f["flags"]])

    def test_mcconkey_late_kickoff_with_monday_fallback(self):
        sw = next(s for s in self.board["late_swap"] if s["name"] == "Ladd McConkey")
        self.assertGreater(sw["hours_after_first_lock"], 0)
        self.assertIsNotNone(sw["backup"])
        self.assertEqual(sw["backup"]["weekday_et"], "Monday")
        codes = [x["code"] for x in self.p["Ladd McConkey"]["flags"]]
        self.assertNotIn("reaggravation", codes)  # back injury: no flag (owner, 4 Dec 2026)

    def test_pickens_flournoy_week14_bye(self):
        clash = next(c for c in self.board["byes"]["clashes"] if c["week"] == 14)
        self.assertIn("George Pickens", clash["players"])
        self.assertIn("Ryan Flournoy", clash["players"])


if __name__ == "__main__":
    unittest.main()
