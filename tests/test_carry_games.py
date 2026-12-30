"""Offline tests for the carryover's derived games handling (reports/research_carry_games.md,
reports/derivation_protocol.md): keepers.DERIVED_CARRY, on since 23 Dec 2026 (owner: "Re-check cut, then on";
reports/research_keeper_cut_recheck.md). Off = the form before, exactly. On, the board's own projection
(player_value) reads games as a share of his team's games from data/keepers_carry_params.json, the early fit up to
CARRY_EARLY_GAMES team games; K, DEF and a caller passing its own fit never move. No network, standard library only."""
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import keepers as K  # noqa: E402

PARAMS = {"carryover": {p: {"alpha": 0.0, "beta": 10.0, "gamma_age": 0.0, "delta_games": 5.0, "sd": 50.0, "n": 100}
                        for p in ("QB", "RB", "WR", "TE", "K", "DEF")},
          "replacement": {"QB": 230.0, "RB": 144.0, "WR": 144.0, "TE": 116.0, "K": 105.0, "DEF": 104.0},
          "pick_curve": {"a": 120.0, "b": 0.03, "c": 2.0}}
DERIVED = {"carryover": {p: {"alpha": -40.0, "beta": 10.0, "gamma_age": -2.0, "delta_games": 60.0, "sd": 48.0, "n": 100} for p in ("QB", "RB", "WR", "TE")},
           "carryover_early": {p: {"alpha": -5.0, "beta": 10.0, "gamma_age": -2.0, "delta_games": 8.0, "sd": 49.0, "n": 100} for p in ("QB", "RB", "WR", "TE")}}
SP = {"position": "WR", "birth_date": "1999-09-01", "team": "BUF"}


sys.path.insert(0, str(Path(__file__).resolve().parent))  # tests/assets_skip.py
from assets_skip import needs_assets  # noqa: E402  (private assets: skip with the reason when absent)


def value(pos="WR", ppg=10.0, games=14):
    return K.player_value("p1", pos, {**SP, "position": pos}, {"ppg": ppg, "games": games}, 7, 2026, 12, PARAMS)


def on(team_games=None, derived=DERIVED):
    """Context: the switch on, the derived params patched in, the build's team games set. The projection
    correction (DERIVED_KPROJ, tests/test_keeper_proj_bias.py) is held off so proj_pts is the carryover's own."""
    stack = [mock.patch.object(K, "DERIVED_CARRY", True), mock.patch.object(K, "DERIVED_KPROJ", False),
             mock.patch.dict(K._CACHE, {K.CARRY_PARAMS_PATH: derived}),
             mock.patch.dict(K._PROSPECT, {"team_games": team_games or {}, "draft": {}})]

    class Ctx:
        def __enter__(self):
            for s in stack:
                s.start()

        def __exit__(self, *a):
            for s in reversed(stack):
                s.stop()
    return Ctx()


class CarryGames(unittest.TestCase):
    def test_switch_is_on_and_the_pins(self):
        self.assertIs(K.DERIVED_CARRY, True)
        self.assertEqual(K.POSSIBLE_P, 0.35)            # the cut the switch was re-checked at
        self.assertEqual(K.CARRY_MIN_GAMES, 4)
        self.assertEqual(K.CARRY_EARLY_GAMES, 8)

    @needs_assets("data/keepers_carry_params.json")
    def test_shipped_switch_serves_the_shipped_params(self):
        """No patch: the board's call reads data/keepers_carry_params.json, so turning the switch off fails here."""
        shipped = json.loads(K.CARRY_PARAMS_PATH.read_text())
        real = K.load_params()
        with mock.patch.dict(K._PROSPECT, {"team_games": {"BUF": 14}, "draft": {}}):
            self.assertEqual(K.carry_team_games(SP), 14)
            m = shipped["carryover"]["WR"]
            want = m["alpha"] + m["beta"] * 10.0 + m["delta_games"] * 7 / 14
            got = K.project("WR", 10.0, 7, 27.0, real, team_games=14, served=True)
            self.assertAlmostEqual(got[0], want)
            self.assertEqual(got[1], m["sd"])
            self.assertNotAlmostEqual(got[0], K.project("WR", 10.0, 7, 27.0, real)[0])
            with mock.patch.object(K, "DERIVED_KPROJ", False):
                row = K.player_value("p1", "WR", SP, {"ppg": 10.0, "games": 7}, 7, 2026, 12, real)
            self.assertEqual(row["proj_pts"], round(max(want + m["gamma_age"] * (K.age_next(SP, 2027) - 27.0), 0.0), 1))

    def test_off_is_the_form_before_exactly(self):
        with mock.patch.object(K, "DERIVED_CARRY", False), mock.patch.object(K, "DERIVED_KPROJ", False), \
                mock.patch.dict(K._PROSPECT, {"team_games": {"BUF": 7}, "draft": {}}):
            self.assertEqual(value(games=7)["proj_pts"], round(100.0 + 5.0 * 7 / 17, 1))
            self.assertEqual(K.project("WR", 10.0, 7, 27.0, PARAMS, team_games=7, served=True), (100.0 + 5.0 * 7 / 17, 50.0))
            self.assertIsNone(K.carry_team_games(SP))

    def test_on_reads_the_share_of_his_teams_games(self):
        age = K.age_next(SP, 2027) - 27.0
        with on({"BUF": 14, "KC": 13}):
            full, half = value(games=14), value(games=7)
            self.assertEqual(full["proj_pts"], round(-40.0 + 100.0 - 2.0 * age + 60.0, 1))
            self.assertEqual(half["proj_pts"], round(-40.0 + 100.0 - 2.0 * age + 30.0, 1))
            self.assertEqual(K.project("WR", 10.0, 7, 27.0, PARAMS, team_games=14, served=True)[1], 48.0)
            # no team: the most any team has played
            self.assertEqual(K.carry_team_games({"team": None}), 14)

    def test_on_early_weeks_read_the_early_fit(self):
        with on({"BUF": 8}):
            self.assertEqual(K.project("WR", 10.0, 8, 27.0, PARAMS, team_games=8, served=True), (-5.0 + 100.0 + 8.0, 49.0))
            self.assertEqual(K.project("WR", 10.0, 9, 27.0, PARAMS, team_games=9, served=True), (-40.0 + 100.0 + 60.0, 48.0))
            # 6 of 8 is three quarters of the term, not 6 / 17
            self.assertEqual(K.project("WR", 10.0, 6, 27.0, PARAMS, team_games=8, served=True)[0], -5.0 + 100.0 + 6.0)

    def test_on_team_games_unknown_reads_a_full_season(self):
        with on():
            self.assertEqual(K.project("WR", 10.0, 17, 27.0, PARAMS, served=True), (-40.0 + 100.0 + 60.0, 48.0))
            self.assertAlmostEqual(K.project("WR", 10.0, 9, 27.0, PARAMS, served=True)[0], -40.0 + 100.0 + 60.0 * 9 / 17)
            # after the season the build reads 16 team games: 16 of 16 is a full share
            self.assertEqual(K.project("WR", 10.0, 16, 27.0, PARAMS, team_games=16, served=True)[0], 120.0)

    def test_on_keeps_the_floor(self):
        with on({"BUF": 14}):
            self.assertEqual(K.project("WR", 20.0, 2, 27.0, PARAMS, team_games=14, served=True)[0], -40.0 + 10.0 * 20.0 * 2 / 4 + 60.0 * 2 / 14)

    def test_on_never_moves_k_def_or_a_callers_own_fit(self):
        with on({"BUF": 14}):
            for pos in ("K", "DEF"):
                self.assertEqual(K.project(pos, 8.0, 14, None, PARAMS, team_games=14, served=True), (80.0 + 5.0 * 14 / 17, 50.0))
            self.assertEqual(K.project("WR", 10.0, 14, 27.0, PARAMS), (100.0 + 5.0 * 14 / 17, 50.0))    # keepers_fit, research
        with on({"BUF": 14}, derived={}):                                  # no derived params: today's
            self.assertEqual(K.project("WR", 10.0, 14, 27.0, PARAMS, team_games=14, served=True), (100.0 + 5.0 * 14 / 17, 50.0))

    @needs_assets("data/keepers_carry_params.json")
    def test_the_shipped_params(self):
        p = json.loads(K.CARRY_PARAMS_PATH.read_text())
        today = json.loads(K.PARAMS_PATH.read_text())["carryover"]
        for part in ("carryover", "carryover_early"):
            self.assertEqual(sorted(p[part]), ["QB", "RB", "TE", "WR"])
            for pos, m in p[part].items():
                self.assertEqual(m["n"], today[pos]["n"])                  # fitted on the pairs today's params read
                self.assertGreater(m["delta_games"], today[pos]["delta_games"])
                self.assertTrue(0.8 * today[pos]["sd"] < m["sd"] <= today[pos]["sd"])
        for pos in ("QB", "RB", "WR", "TE"):                               # a full season is worth more late than early
            self.assertGreater(p["carryover"][pos]["delta_games"], p["carryover_early"][pos]["delta_games"])
        self.assertEqual(p["form"]["floor"], K.CARRY_MIN_GAMES)


if __name__ == "__main__":
    unittest.main()
