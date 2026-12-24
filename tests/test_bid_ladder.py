"""Stage 10 of reports/constants_inventory.md (reports/stage10_bid_ladder.md): the bid ladder's rungs stand at the
values the report measured, and the one derived value (the empty-spot rung at the 75th percentile) is wired off.
Standard library, no network."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import bid_value as bv  # noqa: E402
import go_for_it  # noqa: E402

MARKET = {"likely": 6, "p25": 3, "p75": 12, "p90": 24}


class TheRungsStand(unittest.TestCase):
    def test_values_are_the_measured_ones(self):
        self.assertEqual((bv.LADDER_Q, bv.NEED_Q, bv.NO_RUSH), (0.75, 0.90, 1.1))
        self.assertEqual((go_for_it.BID_Q, go_for_it.CHASE_Q, go_for_it.MIN_CLAIMS), (0.75, 0.90, 8))
        self.assertEqual((bv.FUTURE_DISCOUNT, bv.FUTURE_CAP, bv.MIN_START_GAIN, bv.SOON_P, bv.SOON_GAIN),
                         (0.5, 0.25, 0.3, 0.5, 1.0))

    def test_the_derived_rung_is_on(self):
        # On by the owner's word, 23 Dec 2026 ("Switch to 75th").
        self.assertTrue(bv.LADDER_TUNED)
        # Round 2 on top (owner, 23 Dec 2026): the 35th-percentile hedge and NO_RUSH 1.0; NEED_Q_DERIVED is read only
        # by a market without the hedge's "pq" mark (suggest_bid's pq branch serves both rungs at the 35th).
        self.assertEqual(bv.ladder(), {"q": 0.35, "need_q": 0.75, "no_rush": 1.0})
        with mock.patch.object(bv, "DERIVED_R2", False):
            self.assertEqual(bv.ladder(), {"q": 0.75, "need_q": 0.75, "no_rush": 1.1})

    def test_today_an_empty_spot_bids_over_the_75th(self):
        self.assertEqual(bv.suggest_bid(100, MARKET, 200, "starter now", need=True)[0], 13)
        with mock.patch.object(bv, "LADDER_TUNED", False):
            self.assertEqual(bv.suggest_bid(100, MARKET, 200, "starter now", need=True)[0], 25)   # the old 90th
        self.assertEqual(bv.suggest_bid(100, MARKET, 200, "starter now")[0], 13)
        self.assertEqual(bv.suggest_bid(100, MARKET, 200, "starter soon")[0], 7)      # NO_RUSH 1.0: likely + 1


class TheSwitch(unittest.TestCase):
    def test_on_an_empty_spot_bids_over_the_75th(self):
        with mock.patch.object(bv, "LADDER_TUNED", True):
            self.assertEqual(bv.ladder()["need_q"], bv.NEED_Q_DERIVED)
            sug, verdict, why = bv.suggest_bid(100, MARKET, 200, "starter now", need=True)
            self.assertEqual((sug, verdict), (13, "bid to win"))
            self.assertIn("bid $13 (to win: fills an empty spot)", why)

    def test_on_changes_nothing_else(self):
        cases = [(100, "starter now", False), (100, "starter soon", False), (100, "future", False), (100, "bench", False),
                 (4, "starter now", True), (0.5, "starter now", True), (9, "starter now", False)]
        with mock.patch.object(bv, "LADDER_TUNED", False):
            before = [bv.suggest_bid(v, MARKET, 200, c, need=n) for v, c, n in cases]
        with mock.patch.object(bv, "LADDER_TUNED", True):
            after = [bv.suggest_bid(v, MARKET, 200, c, need=n) for v, c, n in cases]
        self.assertEqual(before, after)       # a need row worth under the market or the 75th is capped either way

    def test_on_never_bids_over_worth_or_faab_and_never_under_likely_plus_one(self):
        with mock.patch.object(bv, "LADDER_TUNED", True):
            for v in (1, 5, 7, 13, 30, 300):
                for left in (3, 10, 200):
                    sug = bv.suggest_bid(v, MARKET, left, "starter now", need=True)[0]
                    self.assertLessEqual(sug, min(bv.dollars(v), left))
                    if min(bv.dollars(v), left) >= 13:
                        self.assertEqual(sug, 13)
            flat = {"likely": 6, "p75": 6, "p90": 6}
            self.assertEqual(bv.suggest_bid(100, flat, 200, "starter now", need=True)[0], 7)

    def test_a_market_without_a_90th_reads_the_same_either_way(self):
        mk = {"likely": 6, "p75": 12}
        with mock.patch.object(bv, "LADDER_TUNED", False):
            a = bv.suggest_bid(100, mk, 200, "starter now", need=True)
        with mock.patch.object(bv, "LADDER_TUNED", True):
            self.assertEqual(a, bv.suggest_bid(100, mk, 200, "starter now", need=True))


if __name__ == "__main__":
    unittest.main()
