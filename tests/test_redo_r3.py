"""Offline tests for redo R3's derived values (reports/redo_r3_odds_keepers.md, reports/derivation_protocol.md):
league_sim.DERIVED_R3 (TAU 30, BLEND 0.125, the card form through Week 12) and keepers.DERIVED_R3 (the in-season
spread) with keepers.DERIVED_R3_CUT (the derived possible-keeper cut). Off = today exactly. Both DERIVED_R3 are ON
(owner, 23 Dec 2026: "Switch on", twice); the cut stays off (it fails on 2025). No network, standard
library only."""
import math
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import keepers as K  # noqa: E402
import league_sim as LS  # noqa: E402
from test_league_sim import SETTINGS, TEAMS, season  # noqa: E402


def uneven(done=6):
    means = {t: 110.0 for t in TEAMS}
    means[1] = 122.0
    points = {w: {t: (70.0 if t == 1 else 100.0) for t in TEAMS} for w in range(1, done + 1)}
    return season(done, means=means, points=points)


class OddsDerived(unittest.TestCase):
    def test_switch_is_on_and_the_derived_values_are_pinned(self):
        self.assertIs(LS.DERIVED_R3, True)
        self.assertEqual((LS.TAU_R3, LS.BLEND_R3, LS.CARD_LAST_WEEK_R3), (30.0, 0.125, 12))
        self.assertEqual((LS.TAU, LS.BLEND), (48.0, 0.5))
        self.assertEqual((LS.odds_tau(), LS.odds_blend()), (30.0, 0.125))
        self.assertTrue(LS.card_now(7))
        with mock.patch.object(LS, "DERIVED_R3", False):
            self.assertEqual((LS.odds_tau(), LS.odds_blend()), (48.0, 0.5))
            self.assertFalse(LS.card_now(7))

    def test_off_is_today_exactly(self):
        results, schedule, dists = uneven()
        with mock.patch.object(LS, "DERIVED_R3", False):
            a = LS.simulate(TEAMS, schedule, results, dists, SETTINGS, n=600, seed=7, my=1)
        b = LS.simulate(TEAMS, schedule, results, dists, SETTINGS, n=600, seed=7, my=1, tau=48.0, blend=0.5,
                        now_as_card=False)
        self.assertEqual(a, b)

    def test_on_serves_the_three_derived_settings(self):
        results, schedule, dists = uneven()                      # the schedule starts at Week 7
        with mock.patch.object(LS, "DERIVED_R3", True):
            self.assertEqual((LS.odds_tau(), LS.odds_blend()), (30.0, 0.125))
            on = LS.simulate(TEAMS, schedule, results, dists, SETTINGS, n=600, seed=7, my=1)
        want = LS.simulate(TEAMS, schedule, results, dists, SETTINGS, n=600, seed=7, my=1, tau=30.0, blend=0.125,
                           now_as_card=True)
        default = LS.simulate(TEAMS, schedule, results, dists, SETTINGS, n=600, seed=7, my=1)
        with mock.patch.object(LS, "DERIVED_R3", False):
            today = LS.simulate(TEAMS, schedule, results, dists, SETTINGS, n=600, seed=7, my=1)
        self.assertEqual(on, want)
        self.assertEqual(default, want)
        self.assertEqual((on["tau"], on["blend"]), (30.0, 0.125))
        self.assertNotEqual(on["teams"], today["teams"])

    def test_the_card_form_stops_after_week_12(self):
        with mock.patch.object(LS, "DERIVED_R3", True):
            self.assertTrue(LS.card_now(1))
            self.assertTrue(LS.card_now(12))
            self.assertFalse(LS.card_now(13))
            self.assertFalse(LS.card_now(15))
            self.assertFalse(LS.card_now(None))
            results, schedule, dists = uneven(done=12)           # the schedule starts at Week 13
            on = LS.simulate(TEAMS, schedule, results, dists, SETTINGS, n=600, seed=7, my=1)
        want = LS.simulate(TEAMS, schedule, results, dists, SETTINGS, n=600, seed=7, my=1, tau=30.0, blend=0.125,
                           now_as_card=False)
        self.assertEqual(on, want)

    def test_now_as_card_alone_still_works(self):
        with mock.patch.object(LS, "NOW_AS_CARD", True), mock.patch.object(LS, "DERIVED_R3", False):
            self.assertTrue(LS.card_now(14))
            self.assertEqual((LS.odds_tau(), LS.odds_blend()), (48.0, 0.5))


class KeeperSpread(unittest.TestCase):
    def setUp(self):
        p = mock.patch.dict(K._PROSPECT, {"team_games": {"KC": 8, "BUF": 7}})
        p.start()
        self.addCleanup(p.stop)

    def test_spread_on_cut_off_and_the_derived_values_are_pinned(self):
        self.assertIs(K.DERIVED_R3, True)
        self.assertIs(K.DERIVED_R3_CUT, False)
        self.assertAlmostEqual(K.spread_sd(30.0), 30.0 * math.sqrt(2.0))    # on by default: half the season left
        self.assertEqual(K.possible_cut(), 0.35)                  # the owner's cut (23 Dec 2026: "On, cut 35%")
        self.assertEqual((K.SPREAD_C_R3, K.POSSIBLE_P_R3, K.POSSIBLE_P), (2.0, 0.23, 0.35))

    def test_off_is_today_exactly(self):
        with mock.patch.object(K, "DERIVED_R3", False):
            self.assertEqual(K.spread_sd(30.0), 30.0)
            self.assertEqual(K.possible_cut(), K.POSSIBLE_P)
            self.assertEqual(K.option_fields(-20.0, 30.0)["p_worth"], round(K.p_worth(-20.0, 30.0), 3))

    def test_on_widens_by_the_share_of_the_season_left(self):
        self.assertEqual(K.season_played(), 0.5)                  # the most games any team has played, of 16
        with mock.patch.object(K, "DERIVED_R3", True):
            self.assertAlmostEqual(K.spread_sd(30.0), 30.0 * math.sqrt(2.0))
            self.assertAlmostEqual(K.spread_sd(30.0, share=4 / 17), 30.0 * math.sqrt(1 + 2.0 * 13 / 17))
            self.assertEqual(K.spread_sd(30.0, share=1.0), 30.0)       # the season's end: nothing moves
            self.assertEqual(K.spread_sd(30.0, share=1.3), 30.0)
            # a long shot reads higher, a favourite lower: both toward a coin flip
            self.assertGreater(K.p_worth(-30.0, K.spread_sd(30.0)), K.p_worth(-30.0, 30.0))
            self.assertLess(K.p_worth(30.0, K.spread_sd(30.0)), K.p_worth(30.0, 30.0))

    def test_on_moves_the_chance_and_never_the_option(self):
        with mock.patch.object(K, "DERIVED_R3", False):
            off = K.option_fields(-20.0, 30.0)
        with mock.patch.object(K, "DERIVED_R3", True):
            on = K.option_fields(-20.0, 30.0)
        self.assertEqual(K.option_fields(-20.0, 30.0), on)        # the default is on
        self.assertEqual((on["margin"], on["option"]), (off["margin"], off["option"]))
        self.assertEqual(on["p_worth"], round(K.p_worth(-20.0, 30.0 * math.sqrt(2.0)), 3))
        self.assertGreater(on["p_worth"], off["p_worth"])

    def test_on_with_the_season_over_or_unknown_changes_nothing(self):
        with mock.patch.object(K, "DERIVED_R3", True):
            with mock.patch.dict(K._PROSPECT, {"team_games": {"KC": 16, "BUF": 17}}):
                self.assertEqual(K.season_played(), 1.0)
                self.assertEqual(K.spread_sd(30.0), 30.0)
            with mock.patch.dict(K._PROSPECT, {"team_games": {}}):
                self.assertIsNone(K.season_played())
                self.assertEqual(K.spread_sd(30.0), 30.0)

    def test_keeper_losses_are_unchanged_by_the_switch(self):
        rows = [{"id": "a", "margin": -20.0, "sd_proj": 30.0, "pos": "WR", "keepable": True},
                {"id": "b", "margin": -25.0, "sd_proj": 30.0, "pos": "RB", "keepable": True}]
        with mock.patch.object(K, "DERIVED_R3", False):
            base = K.keeper_losses(rows)
        with mock.patch.object(K, "DERIVED_R3", True):
            self.assertEqual(K.keeper_losses(rows), base)

    def test_trades_chance_reads_the_spread_and_its_option_keeps_sd_proj(self):
        import trades
        L = trades.League.__new__(trades.League)
        L.P = {"a": {"keepable": True, "keep_round": 9, "proj_par": 40.0, "par": 40.0, "sd_proj": 30.0}}
        L.pv = {9: 60.0}
        self.assertAlmostEqual(L.keeper_p("a"), K.p_worth(-20.0, 30.0 * math.sqrt(2.0)), places=12)
        self.assertAlmostEqual(L.keeper_value("a"), K.option_value(-20.0, 30.0), places=12)
        self.assertEqual(round(L.keeper_p("a"), 3), K.option_fields(-20.0, 30.0)["p_worth"])   # same as the keeper row
        with mock.patch.object(K, "DERIVED_R3", False):
            self.assertAlmostEqual(L.keeper_p("a"), K.p_worth(-20.0, 30.0), places=12)
            self.assertAlmostEqual(L.keeper_value("a"), K.option_value(-20.0, 30.0), places=12)

    def test_the_derived_cut(self):
        row = {"pos": "WR", "keep_round": 9, "keepable": True, "p_worth": 0.24}
        self.assertFalse(K.possible(row))
        with mock.patch.object(K, "DERIVED_R3_CUT", True):
            self.assertEqual(K.possible_cut(), 0.23)
            self.assertTrue(K.possible(row))
            self.assertFalse(K.possible({**row, "p_worth": 0.22}))


if __name__ == "__main__":
    unittest.main()
