"""Offline tests for the keeper projection's derived correction (reports/research_keeper_proj_bias.md,
reports/derivation_protocol.md): keepers.DERIVED_KPROJ, ON with POSSIBLE_P 0.35 (owner, 23 Dec 2026: "On, cut 35%").
Off = today exactly. On, a QB/RB/WR/TE projected under
replacement gains KPROJ_REST_B points, capped at replacement; a projected starter, a kicker and a defense never move.
No network, standard library only."""
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import keepers as K  # noqa: E402

PARAMS = {"carryover": {p: {"alpha": 0.0, "beta": 10.0, "gamma_age": 0.0, "delta_games": 0.0, "sd": 50.0, "n": 100}
                        for p in ("QB", "RB", "WR", "TE", "K", "DEF")},
          "replacement": {"QB": 230.0, "RB": 144.0, "WR": 144.0, "TE": 116.0, "K": 105.0, "DEF": 104.0},
          "pick_curve": {"a": 120.0, "b": 0.03, "c": 2.0}}
SP = {"position": "WR", "birth_date": "1999-01-01", "team": "BUF"}


def value(pos="WR", ppg=10.0, games=14, cost=7):
    return K.player_value("p1", pos, {**SP, "position": pos}, {"ppg": ppg, "games": games}, cost, 2026, 12, PARAMS)


@mock.patch.object(K, "DERIVED_CARRY", False)      # the games fix (tests/test_carry_games.py) reads its own shipped fit, not PARAMS
class KeeperProjection(unittest.TestCase):
    def test_switch_is_on_with_the_owners_cut(self):
        self.assertIs(K.DERIVED_KPROJ, True)
        self.assertEqual(K.KPROJ_REST_B, 12.5)
        self.assertEqual(K.POSSIBLE_P, 0.35)
        self.assertEqual(K.possible_cut(), 0.35)                   # DERIVED_R3_CUT (0.23) stays off
        self.assertEqual(K.CONTENDER_P, 0.25)                      # the stash's contender keeps its own share
        self.assertEqual(K.kproj("WR", 100.0, 144.0), 112.5)       # on by default
        self.assertEqual(value()["proj_pts"], 112.5)
        row = {"pos": "WR", "keep_round": 9, "keepable": True}
        self.assertFalse(K.possible({**row, "p_worth": 0.34}))
        self.assertTrue(K.possible({**row, "p_worth": 0.35}))

    @mock.patch.object(K, "DERIVED_KPROJ", False)
    def test_off_is_today_exactly(self):
        self.assertEqual(K.kproj("WR", 100.0, 144.0), 100.0)
        row = value()
        self.assertEqual(row["proj_pts"], 100.0)
        self.assertEqual(row["proj_par"], -44.0)
        pv = K.pick_value(78.5, PARAMS)[0]
        self.assertEqual(row["p_worth"], round(K.p_worth(-44.0 - pv, 50.0), 3))
        self.assertEqual(row["option"], round(K.option_value(-44.0 - pv, 50.0), 1))

    def test_on_lifts_a_player_under_replacement(self):
        with mock.patch.object(K, "DERIVED_KPROJ", False):
            off = value()
        with mock.patch.object(K, "DERIVED_KPROJ", True):
            self.assertEqual(K.kproj("WR", 100.0, 144.0), 112.5)
            on = value()
        self.assertEqual(on["proj_pts"], 112.5)
        self.assertEqual(on["proj_par"], -31.5)
        self.assertEqual(on["margin"], round(off["margin"] + 12.5, 1))
        self.assertGreater(on["p_worth"], off["p_worth"])
        self.assertGreater(on["option"], off["option"])
        self.assertGreater(on["value"], off["value"])
        self.assertEqual(on["sd_proj"], off["sd_proj"])

    def test_on_caps_at_replacement_and_keeps_the_order(self):
        with mock.patch.object(K, "DERIVED_KPROJ", True):
            self.assertEqual(K.kproj("WR", 140.0, 144.0), 144.0)          # capped: never past a projected starter
            self.assertEqual(K.kproj("WR", 144.0, 144.0), 144.0)
            self.assertEqual(K.kproj("WR", 180.0, 144.0), 180.0)          # a projected starter never moves
            xs = [K.kproj("RB", float(p), 144.0) for p in range(0, 260, 4)]
            self.assertEqual(xs, sorted(xs))
            starter_off = value(ppg=18.0)
        with mock.patch.object(K, "DERIVED_KPROJ", True):
            starter_on = value(ppg=18.0)
        self.assertEqual(starter_on, starter_off)

    def test_on_never_moves_a_kicker_or_a_defense_or_an_unknown_replacement(self):
        with mock.patch.object(K, "DERIVED_KPROJ", True):
            self.assertEqual(K.kproj("K", 60.0, 105.0), 60.0)
            self.assertEqual(K.kproj("DEF", 60.0, 104.0), 60.0)
            self.assertEqual(K.kproj("WR", 60.0, None), 60.0)
            self.assertEqual(K.kproj("WR", 60.0, 0.0), 60.0)
            k_on = value("K", ppg=6.0)
        self.assertEqual(k_on, value("K", ppg=6.0))

    def test_breaking_the_cap_fails(self):
        """The rule the cap protects: with the switch on, a player projected under replacement never outranks one
        projected at or over it."""
        with mock.patch.object(K, "DERIVED_KPROJ", True):
            under, over = K.kproj("TE", 115.0, 116.0), K.kproj("TE", 117.0, 116.0)
        self.assertLess(under, over)

    def test_the_season_weights_still_take_a_season(self):
        """R3's share of the season played is season_played(); season_share(season, current) is the data policy's
        weight the keeper fits read (a second season_share() once shadowed it and the refits raised)."""
        self.assertEqual(K.season_share(2025, 2026), K.SEASON_SHARE[1])
        self.assertEqual(K.season_share(2026, 2026), K.SEASON_SHARE[0])
        with mock.patch.dict(K._PROSPECT, {"team_games": {"BUF": 8}}):
            self.assertEqual(K.season_played(), 0.5)


if __name__ == "__main__":
    unittest.main()
