"""Offline tests for the win-probability lineup chooser (scripts/win_lineup.py). No network, no numpy.

The chooser is research code today (reports/win_lineup.md: measured, dropped, not wired into the
board). These tests keep the measurement tool honest: a favourite takes the floor, an underdog the
ceiling, a near tie keeps the median lineup, slot rules and soundness hold."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts")]

import lineup as LU  # noqa: E402
import win_lineup as WL  # noqa: E402

N = 3000


def _q(lo, hi):
    """100 ratio quantiles spread evenly from lo to hi (median (lo + hi) / 2)."""
    return [lo + (hi - lo) * (i + 0.5) / 100 for i in range(100)]


# Steady TE (ratio 0.9-1.1), boom-or-bust WR and QB (0-2); nobody sits unless listed.
PARAMS = {"marginals": {pos: {"buckets": [{"center": 10.0, "q": q, "dnp": 0.0}]}
                        for pos, q in (("TE", _q(0.9, 1.1)), ("WR", _q(0.0, 2.0)), ("QB", _q(0.0, 2.0)),
                                       ("RB", _q(0.9, 1.1)))},
          "corr": {}}


def player(pid, pos, proj, p_play=1.0, team=None):
    return {"id": pid, "pos": pos, "team": team or pid, "opp": None, "proj": proj, "p_play": p_play}


def med(pool):
    """The lineup rule's number: chance of playing x median (the median ratio here is 1)."""
    return {p["id"]: p["proj"] * p["p_play"] for p in pool}


def run(slots, pool, opp_pts, **kw):
    draws = WL.player_draws(pool, PARAMS, N, seed=3)
    return WL.choose(slots, pool, med(pool), draws, [float(opp_pts)] * N, None, **kw)


class Choose(unittest.TestCase):
    def test_underdog_takes_the_ceiling(self):
        pool = [player("floor", "TE", 10.2), player("ceil", "WR", 10.0)]
        res = run(["FLEX"], pool, 15.0)
        self.assertEqual(res["base_ids"], ["floor"])          # the median lineup
        self.assertEqual(res["ids"], ["ceil"])
        self.assertEqual(res["why"], "ceiling")
        self.assertFalse(res["favoured"])
        self.assertGreater(res["gain"], 0.2)
        self.assertEqual(WL.reason(res), "the higher ceiling: you need points")

    def test_favourite_takes_the_floor(self):
        pool = [player("floor", "TE", 10.0), player("ceil", "WR", 10.5)]
        res = run(["FLEX"], pool, 8.0)
        self.assertEqual(res["base_ids"], ["ceil"])
        self.assertEqual(res["ids"], ["floor"])
        self.assertEqual(res["why"], "floor")
        self.assertTrue(res["favoured"])
        self.assertEqual(WL.reason(res), "the higher floor: you're favoured")

    def test_tie_keeps_the_median_lineup(self):
        # Two players with the same shape a hair apart: nothing clears MIN_GAIN.
        pool = [player("a", "WR", 10.05), player("b", "WR", 10.0)]
        res = run(["FLEX"], pool, 10.0)
        self.assertFalse(res["changed"])
        self.assertEqual(res["ids"], res["base_ids"])
        self.assertIsNone(WL.reason(res))
        # And a real but small edge stays under a higher bar.
        pool = [player("floor", "TE", 10.2), player("ceil", "WR", 10.0)]
        self.assertFalse(run(["FLEX"], pool, 15.0, min_gain=0.9)["changed"])

    def test_slot_rules_hold(self):
        # The boom-or-bust QB would suit an underdog, but no QB can start at TE or WR.
        pool = [player("te", "TE", 10.0), player("wr", "WR", 10.0), player("qb", "QB", 9.9)]
        res = run(["TE", "WR"], pool, 31.0)   # out of reach for TE + WR, not for QB + WR
        self.assertNotIn("qb", res["ids"])
        self.assertTrue(LU.feasible([next(p["pos"] for p in pool if p["id"] == i) for i in res["ids"]],
                                    ["TE", "WR"]))
        # Two swaps at once, seated by the lineup rule: both boom WRs in for an underdog.
        pool = [player("te", "TE", 10.2), player("rb", "RB", 10.2), player("w1", "WR", 10.0, team="X"),
                player("w2", "WR", 10.0, team="Y")]
        res = run(["FLEX", "FLEX"], pool, 32.0)
        self.assertEqual(sorted(res["ids"]), ["w1", "w2"])
        self.assertEqual(len(res["into"]), 2)

    def test_players_in_doubt_are_not_swapped(self):
        pool = [player("floor", "TE", 10.2), player("ceil", "WR", 12.0, p_play=0.6)]
        res = run(["FLEX"], pool, 15.0)
        self.assertEqual(res["ids"], ["floor"])
        self.assertNotIn("ceil", res["into"])

    def test_median_bar(self):
        # 12 teams: beating the median means beating the 6th lowest of the other 11.
        others = [[float(x)] for x in range(11)]
        self.assertEqual(WL.median_bar(others), [5.0])
        h, m = WL.win_points([5.5], None, WL.median_bar(others))
        self.assertEqual((h, m), (0.0, 1.0))
        self.assertEqual(WL.win_points([5.0], None, [5.0]), (0.0, 0.0))
        self.assertIsNone(WL.median_bar([[1.0]]))

    def test_draws_follow_the_chance_of_playing(self):
        d = WL.player_draws([player("x", "WR", 10.0, p_play=0.5)], PARAMS, 4000, seed=1)["x"]
        share = sum(1 for v in WL.masked(d) if v > 0) / 4000
        self.assertAlmostEqual(share, 0.5, delta=0.04)
        # Another manager's lineup: only lineup_dnp_factor of his zeros reach it.
        share = sum(1 for v in WL.masked(d, 0.5) if v > 0) / 4000
        self.assertAlmostEqual(share, 0.75, delta=0.04)


if __name__ == "__main__":
    unittest.main()
