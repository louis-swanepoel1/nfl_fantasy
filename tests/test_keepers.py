"""Offline tests for keeper values (scripts/keepers.py). No network."""
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import keepers as K  # noqa: E402

PARAMS = {
    "carryover": {pos: {"alpha": -10.0, "beta": 10.0, "gamma_age": -4.0, "delta_games": 5.0, "sd": 50.0, "n": 100}
                  for pos in K.POSITIONS},
    "pick_curve": {"a": 80.0, "b": 0.04, "c": 10.0, "n": 400, "resid_sd": 30.0,
                   "band": [[p, 80 * math.exp(-0.04 * p) + 10 - 5, 80 * math.exp(-0.04 * p) + 10 + 5] for p in range(1, 157)]},
    "replacement": {"QB": 230.0, "RB": 140.0, "WR": 140.0, "TE": 115.0, "K": 105.0, "DEF": 100.0},
    "rule": {"teams": 12},
}

PICKS = [{"player_id": "a", "round": 6, "roster_id": 11, "is_keeper": False},
         {"player_id": "b", "round": 7, "roster_id": 11, "is_keeper": True},
         {"player_id": "c", "round": 1, "roster_id": 11, "is_keeper": False},
         {"player_id": "d", "round": 3, "roster_id": 11, "is_keeper": False},
         {"player_id": "e", "round": 5, "roster_id": 4, "is_keeper": False}]
TX = [{"status": "complete", "type": "waiver", "leg": 1, "drops": {"d": 11}, "adds": None},
      {"status": "complete", "type": "waiver", "leg": 4, "adds": {"d": 11}},
      {"status": "complete", "type": "free_agent", "leg": 6, "adds": {"f": 11}},
      {"status": "complete", "type": "trade", "leg": 8, "adds": {"e": 11}},
      {"status": "failed", "type": "waiver", "leg": 9, "adds": {"a": 11}}]


class CostRule(unittest.TestCase):
    def test_drafted_costs_round_before(self):
        self.assertEqual(K.keeper_cost("a", 11, PICKS, TX)[0], 5)

    def test_kept_player_moves_up_again(self):
        self.assertEqual(K.keeper_cost("b", 11, PICKS, TX)[0], 6)

    def test_first_rounder_cannot_be_kept(self):
        r, why = K.keeper_cost("c", 11, PICKS, TX)
        self.assertIsNone(r)
        self.assertIn("no earlier round", why)

    def test_dropped_and_picked_up_again_costs_fa_round(self):
        self.assertEqual(K.keeper_cost("d", 11, PICKS, TX)[0], K.FA_ROUND)

    def test_free_agent_and_undrafted(self):
        self.assertEqual(K.keeper_cost("f", 11, PICKS, TX)[0], K.FA_ROUND)
        self.assertEqual(K.keeper_cost("zz", 11, PICKS, [])[0], K.FA_ROUND)

    def test_trade_carries_draft_round(self):
        r, why = K.keeper_cost("e", 11, PICKS, TX)
        self.assertEqual(r, 4)
        self.assertIn("trade", why)

    def test_failed_claims_ignored(self):
        self.assertEqual(K.keeper_cost("a", 11, PICKS, TX)[1], "drafted in round 6: round 5")

    def test_cost_parameters(self):
        self.assertEqual(K.keeper_cost("a", 11, PICKS, TX, minus=0)[0], 6)
        self.assertEqual(K.keeper_cost("f", 11, PICKS, TX, fa_round=9)[0], 9)


class Values(unittest.TestCase):
    def test_projection_rises_with_points_and_falls_with_age(self):
        lo, _ = K.project("WR", 10, 17, 26, PARAMS)
        hi, _ = K.project("WR", 15, 17, 26, PARAMS)
        old, _ = K.project("WR", 15, 17, 31, PARAMS)
        self.assertGreater(hi, lo)
        self.assertLess(old, hi)
        self.assertEqual(K.project("DEF", 8, 17, None, PARAMS)[0], K.project("DEF", 8, 17, 40, PARAMS)[0])

    def test_pick_value_falls_with_pick(self):
        v = [K.pick_value(p, PARAMS)[0] for p in (1, 12, 48, 120)]
        self.assertEqual(v, sorted(v, reverse=True))
        val, lo, hi = K.pick_value(30, PARAMS)
        self.assertLess(lo, val)
        self.assertLess(val, hi)

    def test_expected_par_floor(self):
        self.assertAlmostEqual(K.expected_par(50, 0), 50)
        self.assertEqual(K.expected_par(-50, 0), 0.0)
        self.assertGreater(K.expected_par(-50, 60), 0)        # upside of a risky player
        self.assertGreater(K.expected_par(10, 30), 10)        # E[max(X,0)] >= max(E[X],0)
        self.assertAlmostEqual(K.expected_par(0, 30), 30 / math.sqrt(2 * math.pi), places=6)


class Block(unittest.TestCase):
    def test_ranks_my_keepers(self):
        sp = {pid: {"position": "WR", "full_name": f"Player {pid}", "team": "KC", "birth_date": "2001-01-01"}
              for pid in "abcdef"}
        pts = {"a": {"ppg": 18.0, "games": 10}, "b": {"ppg": 9.0, "games": 10}, "c": {"ppg": 22.0, "games": 10},
               "d": {"ppg": 14.0, "games": 10}, "e": {"ppg": 5.0, "games": 3}}
        rosters = [{"roster_id": 11, "players": list("abcdef")}, {"roster_id": 4, "players": []}]
        out = K.keepers_block(2026, rosters, PICKS, TX, pts, sp, 11, names={11: "Me"}, params=PARAMS,
                              dynasty={"a": "WR10"})
        self.assertEqual(out["season"], 2027)
        mine = {x["id"]: x for x in out["mine"]}
        self.assertIsNone(mine["c"]["value"])                 # first-rounder can't be kept
        self.assertEqual(mine["a"]["dynasty"], "WR10")
        self.assertEqual(len(out["best"]), 2)
        self.assertEqual(out["best"][0], "a")                 # 18 a game at a round-5 cost
        self.assertNotIn("c", out["best"])
        vals = [x["value"] for x in out["mine"] if x["value"] is not None]
        self.assertEqual(vals, sorted(vals, reverse=True))
        self.assertTrue(next(t for t in out["league"] if t["me"])["best"])
        self.assertIsNone(K.keepers_block(2026, rosters, PICKS, TX, pts, sp, 99, params=PARAMS))
        self.assertIsNone(K.keepers_block(2026, rosters, PICKS, TX, pts, sp, 11, params={}))

    def test_committed_params(self):
        p = K.load_params()
        if not p:
            self.skipTest("data/keepers_params.json not built")
        self.assertEqual(set(p["carryover"]), set(K.POSITIONS))
        self.assertGreaterEqual(p["rule"]["exact"], 0.85 * p["rule"]["n"])   # the cost rule fits the league's drafts
        self.assertGreater(K.pick_value(1, p)[0], K.pick_value(100, p)[0])
        for pos, m in p["carryover"].items():
            self.assertGreater(m["beta"], 0, pos)


if __name__ == "__main__":
    unittest.main()
