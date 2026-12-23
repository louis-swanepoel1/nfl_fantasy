"""Round 2 of the derivation protocol (reports/redo_r2_bars_rungs.md): the derived bars and rungs sit behind
waivers.DERIVED_R2 / bid_value.DERIVED_R2. Off, every rule reads today's value; on (all, or by name), the
derived one. Default (owner, 23 Dec 2026, "Switch all six on"): every waivers entry, and NO_RUSH and GO_BID_Q;
LADDER_Q stays off (re-tested with rivals reacting). Standard library, no network."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import bid_value as bv  # noqa: E402
import go_for_it  # noqa: E402
import model  # noqa: E402
import waivers as W  # noqa: E402

MARKET = {"likely": 6, "p25": 3, "p75": 12, "p90": 24, "pq": 2}
MAIN = {"rate": 0.51, "win": 0.14}       # a DEF claim at the week's main run: 56% to land
OTHER = {"rate": 0.14, "win": 0.14}      # another run: 88%


class Default(unittest.TestCase):
    """No patch: the owner's six are on, and the 35th-percentile hedge (owner, 23 Dec 2026: "35th now, log,
    revisit"); LADDER_Q (the derived 10th) off. Flipping one back fails here."""

    def test_the_owners_six_are_on(self):
        self.assertEqual(set(W.DERIVED_R2), {"STREAM_GAIN", "FA_EDGE", "KDEF_KEEP", "SWAP_CLOSE"})
        self.assertEqual(set(bv.DERIVED_R2), {"NO_RUSH", "GO_BID_Q", "LADDER_Q_HEDGE"})

    def test_default_reads_the_derived_values(self):
        self.assertEqual(W.stream_gain(), 1.875)
        self.assertEqual(model.kdef_keep(), 1e-6)
        self.assertEqual(model.swap_close(), 0.9)
        self.assertEqual(bv.ladder()["no_rush"], 1.0)
        self.assertEqual(go_for_it.bid_q(), 0.80)
        self.assertEqual(bv.ladder()["q"], 0.35)                  # the hedge; LADDER_Q (0.10) stays off
        self.assertEqual(bv.ladder()["need_q"], 0.75)             # NEED_Q_DERIVED: read only by a market without "pq"
        mk = MARKET | {"pq": 4}                                   # the market's 35th-percentile mark
        sug, _, why = bv.suggest_bid(40, mk, 100, "starter now")
        self.assertEqual(sug, 5)                                  # $1 over the 35th
        self.assertIn("over 35% of similar wins", why)
        self.assertEqual(bv.suggest_bid(40, mk, 100, "starter now", need=True)[0], 5)     # an empty spot: the same
        nopq = {k: v for k, v in MARKET.items() if k != "pq"}     # an older market: the 75th + 1, both rungs
        self.assertEqual(bv.suggest_bid(40, nopq, 100, "starter now")[0], 13)
        self.assertEqual(bv.suggest_bid(40, nopq, 100, "starter now", need=True)[0], 13)
        rows = [{"pos": "RB", "season": 2026, "leg": w, "value": 10.0, "frac": 0.01 * w} for w in range(1, 9)]
        m = bv.market_before(rows, 2026, 10, "RB", 10.0, 100.0)
        self.assertTrue(m["p25"] <= m["pq"] <= m["likely"])       # built markets carry the 35th's mark
        self.assertEqual(bv.suggest_bid(40, MARKET, 100, "starter soon")[0], 7)   # NO_RUSH: likely + 1
        self.assertTrue(W.free_add_over_claim(7.0, 8.3, 5.0, MAIN, 5))           # FA_EDGE: the landing chance
        self.assertFalse(W.free_add_over_claim(7.0, 8.3, 5.0, OTHER, 1))


class Off(unittest.TestCase):
    def setUp(self):
        for mod in (W, bv):
            p = mock.patch.object(mod, "DERIVED_R2", False)
            p.start()
            self.addCleanup(p.stop)

    def test_values_are_the_derived_ones(self):
        self.assertEqual(W.DERIVED_R2_VALUES, {"STREAM_GAIN": 1.875, "FA_EDGE": "landing", "KDEF_KEEP": 0.0, "SWAP_CLOSE": 0.9})
        self.assertEqual(bv.DERIVED_R2_VALUES, {"LADDER_Q": 0.10, "LADDER_Q_HEDGE": 0.35, "NO_RUSH": 1.0, "GO_BID_Q": 0.80})
        self.assertEqual(bv.BY_NAME_ONLY, ("LADDER_Q_HEDGE",))

    def test_off_reads_todays(self):
        self.assertEqual(W.stream_gain(), W.STREAM_GAIN)
        self.assertEqual(W.STREAM_GAIN, 1.5)
        self.assertEqual(model.kdef_keep(), 0.5)
        self.assertEqual(model.swap_close(), 0.85)
        self.assertEqual(bv.ladder()["q"], 0.75)
        self.assertEqual(bv.ladder()["no_rush"], 1.1)
        self.assertEqual(go_for_it.bid_q(), 0.75)

    def test_off_bid_ignores_the_derived_mark(self):
        self.assertEqual(bv.suggest_bid(40, MARKET, 100, "starter now")[0], 13)
        self.assertEqual(bv.suggest_bid(40, {k: v for k, v in MARKET.items() if k != "pq"}, 100, "starter now"),
                         bv.suggest_bid(40, MARKET, 100, "starter now"))
        self.assertEqual(bv.suggest_bid(40, MARKET, 100, "starter soon")[0], 8)        # ceil(6 x 1.1 + 0.5)

    def test_off_free_add_is_the_fixed_edge(self):
        self.assertTrue(W.free_add_over_claim(8.0, 8.5, 5.0, MAIN, 5))
        self.assertFalse(W.free_add_over_claim(7.9, 8.5, 5.0, MAIN, 5))
        self.assertFalse(W.free_add_over_claim(7.0, 8.3, 5.0, MAIN, 5))

    def test_off_market_has_no_derived_mark(self):
        rows = [{"pos": "RB", "season": 2026, "leg": w, "value": 10.0, "frac": 0.05} for w in range(1, 9)]
        self.assertNotIn("pq", bv.market_before(rows, 2026, 10, "RB", 10.0, 100.0))
        self.assertNotIn("pq", W.market_of({"likely": 5, "range": [2, 9], "p90": 14}))


class On(unittest.TestCase):
    def test_all_on(self):
        with mock.patch.object(W, "DERIVED_R2", True), mock.patch.object(bv, "DERIVED_R2", True):
            self.assertEqual(W.stream_gain(), 1.875)
            self.assertEqual(model.kdef_keep(), 1e-6)            # 0: a tie still keeps Sleeper's starter
            self.assertEqual(model.swap_close(), 0.9)
            self.assertEqual(bv.ladder()["q"], 0.10)
            self.assertEqual(bv.ladder()["no_rush"], 1.0)
            self.assertEqual(go_for_it.bid_q(), 0.80)

    def test_by_name(self):
        with mock.patch.object(W, "DERIVED_R2", {"STREAM_GAIN"}), mock.patch.object(bv, "DERIVED_R2", {"GO_BID_Q"}):
            self.assertEqual(W.stream_gain(), 1.875)
            self.assertEqual(model.kdef_keep(), 0.5)
            self.assertEqual(model.swap_close(), 0.85)
            self.assertEqual(go_for_it.bid_q(), 0.80)
            self.assertEqual(bv.ladder()["q"], 0.75)
            self.assertTrue(W.free_add_over_claim(8.0, 8.5, 5.0, MAIN, 5))      # FA_EDGE not named: the fixed edge

    def test_free_add_follows_the_landing_chance(self):
        with mock.patch.object(W, "DERIVED_R2", True):
            # the claim gains 3.3, the free add 2.0. Main run: 0.561 x (3.3 - 5 x 0.39) = 0.76 < 2.0 -> free add
            self.assertTrue(W.free_add_over_claim(7.0, 8.3, 5.0, MAIN, 5))
            # another run: 0.88 x (3.3 - 0.39) = 2.56 > 2.0 -> claim the best
            self.assertFalse(W.free_add_over_claim(7.0, 8.3, 5.0, OTHER, 1))
            # no odds known: the claim is taken to land, so only a free add worth the claim net of its bid wins
            self.assertFalse(W.free_add_over_claim(7.0, 8.3, 5.0, None, 1))
            self.assertTrue(W.free_add_over_claim(8.0, 8.3, 5.0, None, 1))

    def test_ladder_reads_the_derived_mark(self):
        with mock.patch.object(bv, "DERIVED_R2", {"LADDER_Q"}):
            sug, _, why = bv.suggest_bid(40, MARKET, 100, "starter now")
            self.assertEqual(sug, 3)                              # pq 2 + 1, the floor lowered with it
            self.assertIn("over 10% of similar wins", why)
            self.assertEqual(bv.suggest_bid(40, MARKET, 100, "starter now", need=True)[0], 3)
            # no mark in the market (an older board): today's rung
            self.assertEqual(bv.suggest_bid(40, {k: v for k, v in MARKET.items() if k != "pq"}, 100, "starter now")[0], 13)
            # worth under the market's likely price: still $1; never above the worth
            self.assertEqual(bv.suggest_bid(4, MARKET, 100, "starter now")[0], 1)
            self.assertEqual(bv.suggest_bid(40, MARKET, 100, "starter soon")[0], 8)   # NO_RUSH not named
            rows = [{"pos": "RB", "season": 2026, "leg": w, "value": 10.0, "frac": 0.01 * w} for w in range(1, 9)]
            mk = bv.market_before(rows, 2026, 10, "RB", 10.0, 100.0)
            self.assertIn("pq", mk)
            self.assertLessEqual(mk["pq"], mk["p25"])
            self.assertEqual(W.market_of({"likely": 5, "range": [2, 9], "p90": 14, "pq": 1})["pq"], 1)

    def test_hedge_is_on_by_name_only(self):
        # rivals reacting (reports/ladder_react.md): the derived rung stays 0.10; 0.35 hedges rivals entering
        with mock.patch.object(bv, "DERIVED_R2", False):
            self.assertEqual(bv.ladder_q(), 0.75)
        with mock.patch.object(bv, "DERIVED_R2", True):
            self.assertEqual(bv.ladder()["q"], 0.10)                     # True never turns the hedge on
            self.assertEqual(bv.derived_r2("LADDER_Q_HEDGE", None), None)
        with mock.patch.object(bv, "DERIVED_R2", {"LADDER_Q_HEDGE"}):
            self.assertEqual(bv.ladder()["q"], 0.35)
            self.assertEqual(bv.ladder()["no_rush"], 1.1)
            self.assertEqual(go_for_it.bid_q(), 0.75)
            sug, _, why = bv.suggest_bid(40, MARKET | {"pq": 4}, 100, "starter now")
            self.assertEqual(sug, 5)                                     # the 35th percentile's mark + 1
            self.assertIn("over 35% of similar wins", why)
            self.assertEqual(bv.suggest_bid(40, MARKET | {"pq": 4}, 100, "starter now", need=True)[0], 5)
            self.assertEqual(bv.suggest_bid(40, MARKET, 100, "starter soon")[0], 8)
            rows = [{"pos": "RB", "season": 2026, "leg": w, "value": 10.0, "frac": 0.01 * w} for w in range(1, 9)]
            mk = bv.market_before(rows, 2026, 10, "RB", 10.0, 100.0)
            self.assertTrue(mk["p25"] <= mk["pq"] <= mk["likely"])
        with mock.patch.object(bv, "DERIVED_R2", {"LADDER_Q", "LADDER_Q_HEDGE"}):
            self.assertEqual(bv.ladder()["q"], 0.35)                     # both named: the hedge
        with mock.patch.object(bv, "DERIVED_R2", {"LADDER_Q"}):
            self.assertEqual(bv.ladder()["q"], 0.10)

    def test_no_rush_is_the_floor(self):
        with mock.patch.object(bv, "DERIVED_R2", {"NO_RUSH"}):
            self.assertEqual(bv.suggest_bid(40, MARKET, 100, "starter soon")[0], 7)   # likely + 1
            self.assertEqual(bv.suggest_bid(40, MARKET, 100, "starter now")[0], 13)

    def test_go_for_it_price(self):
        entry = {"bids": list(range(1, 21)), "basis": "first"}
        with mock.patch.object(bv, "DERIVED_R2", False):
            off = go_for_it.price(entry)
        with mock.patch.object(bv, "DERIVED_R2", True):
            on = go_for_it.price(entry)
        self.assertEqual(off["bid"], go_for_it.quantile(entry["bids"], 0.75))
        self.assertEqual(on["bid"], go_for_it.quantile(entry["bids"], 0.80))
        self.assertEqual(on["chase"], off["chase"])             # CHASE_Q stays (0.95 failed 2026)

    def test_kdef_tie_keeps_sleepers_starter(self):
        a = {"id": "a", "pos": "K", "exp_pts": 8.0}
        b = {"id": "b", "pos": "K", "exp_pts": 8.0}
        c = {"id": "c", "pos": "K", "exp_pts": 8.3}
        with mock.patch.object(W, "DERIVED_R2", False):
            self.assertGreater(model._score(a, {"a"}), model._score(c, {"a"}))      # off: 0.5 keeps the starter
        with mock.patch.object(W, "DERIVED_R2", {"KDEF_KEEP"}):
            self.assertGreater(model._score(a, {"a"}), model._score(b, {"a"}))
            self.assertGreater(model._score(c, {"a"}), model._score(a, {"a"}))


if __name__ == "__main__":
    unittest.main()
