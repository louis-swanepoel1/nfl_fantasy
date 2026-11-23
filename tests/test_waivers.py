"""Checks for rule 8 and the data policy, against live data.

    python -m unittest discover tests
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from build_board import gather  # noqa: E402
from model import build_board  # noqa: E402
from waivers import MIN_GAIN  # noqa: E402


class LiveWaivers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.board = build_board(gather())
        cls.w = cls.board["waivers"]

    def test_seasons_from_2020_current_weighted_most(self):
        m = self.board["model"]
        self.assertEqual(min(m["seasons"]), 2020)
        shares = m["season_share"]
        cur = str(self.board["season"])
        self.assertEqual(max(shares, key=shares.get), cur)
        self.assertAlmostEqual(sum(shares.values()), 1.0, places=6)

    def test_kicker_and_defense_models_point_the_right_way(self):
        k, d = self.board["model"]["kicker"], self.board["model"]["defense"]
        self.assertGreater(k["coef"][1], 0)   # more implied team points, more kicker points
        self.assertLess(d["coef"][1], 0)      # more opponent implied points, fewer DEF points
        self.assertGreater(k["games"], 1000)
        self.assertGreater(d["games"], 1000)

    def test_bids_never_exceed_my_faab(self):
        for t in self.w["targets"]:
            self.assertLessEqual(t["bid"]["suggested"], self.w["faab_left"], t["name"])
            self.assertGreaterEqual(t["gain"], MIN_GAIN, t["name"])
        for block in ("kicker", "defense"):
            for c in self.w[block]["stream"] + self.w[block]["pivot"]:
                self.assertLessEqual(c["bid"]["suggested"], self.w["faab_left"], c["name"])

    def test_targets_pair_with_a_drop_from_my_roster(self):
        mine = {p["id"] for p in self.board["players"]}
        for t in self.w["targets"]:
            self.assertIn(t["drop"]["player_id"], mine)
            self.assertNotIn(t["player_id"], mine)

    def test_kdef_blocks_give_advice(self):
        for block in ("kicker", "defense"):
            self.assertTrue(self.w[block]["advice"], block)

    def test_bid_history_covers_league_seasons(self):
        self.assertGreaterEqual(len(self.w["bid_model"]["seasons"]), 2)
        self.assertGreater(self.w["bid_model"]["claims"], 100)

    def test_next_waiver_run_known(self):
        self.assertIsNotNone(self.w["timing"]["next_run_utc"])


if __name__ == "__main__":
    unittest.main()
