"""Offline tests for the decision matrix and its point-in-time features.

No network. Gates every deploy alongside tests/test_offline.py.
    python -m unittest tests.test_matrix -v
"""
import random
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import actuals  # noqa: E402
import features as F  # noqa: E402
import fixtures  # noqa: E402
import matrix as M  # noqa: E402
import model  # noqa: E402


def rows(n=400, season=2026, slope=0.8, pos="WR", seed=1):
    rnd = random.Random(seed)
    out = []
    for i in range(n):
        sl = rnd.uniform(2, 20)
        out.append({"season": season, "week": 2 + i % 8, "pos": pos, "sleeper": sl, "vol": sl + rnd.gauss(0, 2),
                    "recent": sl, "played": True, "actual": 1.0 + slope * sl + rnd.gauss(0, 1), "p_play": 1.0})
    return out


class Fit(unittest.TestCase):
    def test_recovers_a_known_relationship(self):
        m = M.fit(rows(), ("WR",), 2026, ["sleeper"])
        # beta is per standard deviation: convert back to per point.
        per_point = m["beta"][1] / m["sd"][0]
        self.assertAlmostEqual(per_point, 0.8, delta=0.05)

    def test_current_season_outweighs_history(self):
        old = rows(2000, season=2021, slope=0.2, seed=2)   # lots of old rows saying 0.2
        new = rows(150, season=2026, slope=0.9, seed=3)    # fewer this season saying 0.9
        m = M.fit(old + new, ("WR",), 2026, ["sleeper"])
        per_point = m["beta"][1] / m["sd"][0]
        self.assertGreater(per_point, 0.6)  # 50% weight for 2026 vs 3% for 2021

    def test_only_played_rows_are_fitted(self):
        rs = rows(100)
        for r in rs[:50]:
            r["played"], r["actual"] = False, 0.0
        self.assertEqual(M.fit(rs, ("WR",), 2026, ["sleeper"])["n"], 50)

    def test_too_few_rows(self):
        self.assertEqual(M.fit(rows(10), ("WR",), 2026, ["sleeper"]), {})

    def test_contributions_add_up(self):
        mods = M.Models(rows(), 2026)
        r = {"pos": "WR", "season": 2026, "sleeper": 12.0, "vol": 11.0, "recent": 10.0}
        with mock.patch.dict(M.FACTORS, {"skill": ["sleeper", "vol"]}):
            v, contrib, intercept = mods.predict(r, "all")
        self.assertAlmostEqual(intercept + sum(c["points"] for c in contrib), v, delta=0.05)

    def test_raw_designs(self):
        mods = M.Models([], 2026)
        r = {"pos": "QB", "season": 2026, "sleeper": 18.5, "recent": 15.0}
        self.assertEqual(mods.predict(r, "raw_sleeper")[0], 18.5)
        self.assertEqual(mods.predict(r, "raw_model")[0], 15.0)
        r2 = {"pos": "QB", "season": 2026, "sleeper": None, "recent": 15.0}
        self.assertEqual(mods.predict(r2, "raw_sleeper")[0], 15.0)  # falls back to our model

    def test_missing_sleeper_projection_is_imputed(self):
        x = M._vector({"pos": "WR", "vol": 9.0, "sleeper": None}, ["sleeper", "vol"])
        self.assertEqual(x, [9.0, 9.0])

    def test_scale_is_bounded(self):
        self.assertEqual(M.scale(10, 30), 1.5)
        self.assertEqual(M.scale(10, 1), 0.5)
        self.assertEqual(M.scale(None, 5), 1.0)


class Features(unittest.TestCase):
    def test_play_probability(self):
        reports = [{"gsis_id": f"g{i}", "week": "3", "report_status": "Questionable",
                    "practice_status": "Did Not Participate In Practice"} for i in range(10)]
        played = {(f"g{i}", 3) for i in range(4)}  # 4 of 10 played
        pp = F.PlayProbability({2025: (reports, played)}, 2026)
        self.assertAlmostEqual(pp.p("Questionable", "Did Not Participate In Practice"), 0.4)
        self.assertEqual(pp.p("Out", None), 0.0)
        self.assertEqual(pp.p(None, None), 1.0)

    def test_depth_chart_is_point_in_time(self):
        rows = [{"dt": "2026-10-01T10:00:00Z", "gsis_id": "g1", "pos_abb": "WR", "pos_rank": "3"},
                {"dt": "2026-10-20T10:00:00Z", "gsis_id": "g1", "pos_abb": "WR", "pos_rank": "1"}]
        d = F.DepthCharts(None, 2026, 2026, rows=rows)
        self.assertEqual(d.rank("g1", 6, datetime(2026, 10, 11, 17, tzinfo=timezone.utc)), 3)  # promotion not known yet
        self.assertEqual(d.rank("g1", 8, datetime(2026, 10, 25, 17, tzinfo=timezone.utc)), 1)
        old = [{"week": "1", "gsis_id": "g2", "formation": "Offense", "game_type": "REG", "depth_team": "2"},
               {"week": "5", "gsis_id": "g2", "formation": "Offense", "game_type": "REG", "depth_team": "1"}]
        d2 = F.DepthCharts(None, 2023, 2026, rows=old)
        self.assertEqual(d2.rank("g2", 4, datetime(2023, 10, 1, tzinfo=timezone.utc)), 2)

    def test_coach_lean_uses_only_earlier_games(self):
        sched = [{"season": "2026", "week": str(w), "home_team": "AAA", "away_team": "BBB",
                  "home_coach": "Pass Coach", "away_coach": "Run Coach"} for w in range(1, 6)]
        pbp = {2026: {"proe": {"AAA|1": [10.0, 10], "AAA|2": [10.0, 10], "BBB|1": [-5.0, 10],
                               "AAA|4": [-100.0, 10]}}}  # Week 4 is in the future for Week 3
        lean = F.coach_lean(pbp, sched, 2026, 3, 2026)
        self.assertAlmostEqual(lean["AAA"], 1.0)
        self.assertAlmostEqual(lean["BBB"], -0.5)

    def test_weather(self):
        self.assertEqual(F.game_weather({"roof": "dome"}, live=True)["wind"], 0.0)
        self.assertEqual(F.game_weather({"roof": "outdoors", "wind": "18", "temp": "20"}, live=False)["wind"], 18.0)
        g = {"roof": "outdoors", "stadium_id": "BUF00", "gameday": "2026-12-06", "gametime": "13:00"}
        with mock.patch("features.forecast_weather", return_value={"wind": 22.0, "rain_mm": 1.0, "temp_f": 30.0}):
            self.assertEqual(F.game_weather(g, live=True)["source"], "Open-Meteo forecast")
        with mock.patch("features.forecast_weather", return_value=None):
            self.assertEqual(F.game_weather(g, live=True)["source"], "default")


class Scoring(unittest.TestCase):
    def test_sleeper_stat_lines_score_exactly(self):
        st = {"rec": 6, "rec_yd": 88, "rec_td": 1, "rec_40p": 1, "gp": 1}
        self.assertAlmostEqual(actuals.score(st, {"rec": 1, "rec_yd": 0.1, "rec_td": 6, "rec_40p": 1}), 21.8)

    def test_played_means_on_the_field(self):
        self.assertTrue(actuals.played({"gp": 1}))
        self.assertTrue(actuals.played({"off_snp": 12}))
        self.assertFalse(actuals.played({"gms_active": 1}))  # active but never played

    def test_league_bonuses(self):
        r = fixtures._stat_row(2026, 1, "1", "AAA", 10, 0, 0)
        r.update(receiving_yards="205", receiving_40="2", receptions="9", receiving_tds="0")
        s = {"rec": 1, "rec_yd": 0.1, "rec_40p": 1, "bonus_rec_yd_200": 3}
        self.assertAlmostEqual(model.total_points(r, s, "WR"), 9 + 20.5 + 2 + 3)


class Adjustments(unittest.TestCase):
    def test_percentages_relative_to_projection_without_them(self):
        f = [{"factor": "li", "points": 1.0, "value": 0.2}, {"factor": "spread", "points": 0.0, "value": 9.0},
             {"factor": "total", "points": 0.0, "value": 0.0}, {"factor": "opp_allowed", "points": -1.0, "value": 0.8},
             {"factor": "sleeper", "points": 6.0, "value": 20.0}]
        adj = {a["label"]: a for a in model.adjustments(f, 20.0, {})}
        self.assertAlmostEqual(adj["Game script"]["pct"], 100 * 1.0 / 19.0, places=1)
        self.assertIn("likely blowout", adj["Game script"]["detail"])
        self.assertLess(adj["Matchup"]["pct"], 0)

    def test_no_situational_factors_no_adjustments(self):
        self.assertEqual(model.adjustments([{"factor": "sleeper", "points": 5, "value": 20}], 20.0, {}), [])


class Scripts(unittest.TestCase):
    def test_entry_point_is_last(self):
        """Code after `if __name__ == "__main__": main()` isn't defined when the
        script runs (this broke `matrix.py pack` once)."""
        import ast
        for path in sorted((ROOT / "scripts").glob("*.py")):
            tree = ast.parse(path.read_text())
            mains = [i for i, n in enumerate(tree.body) if isinstance(n, ast.If)
                     and "__name__" in ast.unparse(n.test)]
            if mains:
                self.assertEqual(mains[-1], len(tree.body) - 1, f"{path.name}: entry point is not last")


class QBAvailability(unittest.TestCase):
    """The QB factors from scripts/qb_avail.py (starter certainty) and moved QBs."""

    def test_factors_come_from_start_probability(self):
        sp = {"p_start_if_on": 0.3, "p_field": 0.2, "p_start": 0.06, "team": "AAA", "moved": False}
        with mock.patch("qb_avail.start_prob", return_value=sp), \
                mock.patch("qb_proj.qb_value", return_value={"pts": 20.0}) as qv, \
                mock.patch("qb_avail.expected_if_on", return_value=7.0):
            x = M.qb_avail_factors(object(), 2026, 12, "G1", "AAA", 4.0)
        self.assertEqual(x, {"qb_ps": 0.3, "qb_pfield": 0.2, "qb_av": 7.0})
        self.assertTrue(qv.call_args.kwargs.get("as_starter"))   # a full game as the starter

    def test_neutral_without_data(self):
        """No play-by-play or depth chart: the expected-starter defaults, nothing invented."""
        with mock.patch("qb_avail.start_prob", side_effect=RuntimeError("no pbp")):
            x = M.qb_avail_factors(object(), 2026, 12, "G1", "AAA", 4.0)
        self.assertEqual(x, {"qb_ps": 1.0, "qb_pfield": None, "qb_av": 4.0})

    def test_moved_qb(self):
        with mock.patch("qb_avail.starter_team", return_value="BBB"):
            self.assertEqual(M.qb_moved(object(), 2026, 10, "G1", "AAA"), "BBB")
        with mock.patch("qb_avail.starter_team", return_value="AAA"):
            self.assertIsNone(M.qb_moved(object(), 2026, 10, "G1", "AAA"))
        with mock.patch("qb_avail.starter_team", return_value=None):
            self.assertIsNone(M.qb_moved(object(), 2026, 10, "G1", "AAA"))
        with mock.patch("qb_avail.starter_team", side_effect=KeyError("x")):
            self.assertIsNone(M.qb_moved(object(), 2026, 10, "G1", "AAA"))

    def test_packed_and_tracked_as_a_challenger(self):
        for k in ("qb_ps", "qb_av", "qb_pfield", "moved_from"):
            self.assertIn(k, M.PACK_KEYS)
        grp = M.CHALLENGER_GROUPS["qb_avail"]
        self.assertEqual(grp["positions"], ("QB",))
        names = M.spec("own+qb_avail", "QB")[2]
        self.assertIn("qb_ps", names)
        self.assertIn("qb_own", names)          # the champion's factors stay
        self.assertNotIn("qb_ps", M.FACTORS["QB"])   # not in the champion until it earns it


class PreKickoffStatuses(unittest.TestCase):
    """Games under way: Sleeper's statuses now (hurt in the game, ruled out after) are left out."""

    def test_without_statuses_only_for_teams_whose_game_kicked_off(self):
        sp = {"4": {"team": "JAX", "position": "TE", "injury_status": "Out", "injury_body_part": "Concussion"},
              "5": {"team": "LAR", "position": "WR", "injury_status": "Questionable", "injury_body_part": "Hip"},
              "JAX": {"team": "JAX", "position": "DEF"}}
        out = M.without_statuses(sp, {"JAX"})
        self.assertIsNone(out["4"].get("injury_status"))
        self.assertEqual(out["5"]["injury_status"], "Questionable")     # his game hasn't started
        self.assertEqual(sp["4"]["injury_status"], "Out")               # the board's table is untouched
        # The week's report (Questionable on Friday) stands for him; today's Out doesn't raise it.
        report = {"g4": ("Questionable", "Limited")}
        M.merge_live_report(report, out, {"4": "g4", "5": "g5"})
        self.assertEqual(report["g4"], ("Questionable", "Limited"))
        self.assertEqual(report["g5"], ("Questionable", None))

    def test_live_pregame_keeps_only_players_whose_game_kicked_off(self):
        sp = {"4": {"team": "JAX", "injury_status": "Out"}, "5": {"team": "LAR"}, "JAX": {"team": "JAX"}}
        seen = []

        def fake_live(U, season, week, sleeper_players=None, only=None):
            seen.append((sleeper_players, only))
            return {"4": {"p_play": 1.0}, "5": {"p_play": 1.0}, "JAX": {"p_play": 1.0}}, {}
        with mock.patch("matrix.live", side_effect=fake_live):
            out = M.live_pregame(None, 2026, 12, sp, {"JAX"})
        self.assertEqual(sorted(out), ["4", "JAX"])
        self.assertIsNone(seen[0][0]["4"].get("injury_status"))
        self.assertEqual(seen[0][1], {"4", "JAX"})          # only the players whose game kicked off


class Board(unittest.TestCase):
    def test_matrix_values_drive_the_board(self):
        """With matrix values present, the board ranks on value x chance of
        playing and shows the factors."""
        inp = fixtures.inputs()
        fake = {"1": {"healthy": 20.0, "p_play": 1.0, "value": 20.0, "base": 18.0, "intercept": 9.0,
                      "factors": [{"factor": "sleeper", "label": "Sleeper projection", "value": 19, "points": 11.0}]},
                "6": {"healthy": 16.0, "p_play": 0.5, "value": 8.0, "base": 14.0, "intercept": 9.0, "factors": []}}
        inp.matrix = object()
        with mock.patch("matrix.live", return_value=(fake, {"rows": 1, "importance": {}, "choice": {}})):
            b = model.build_board(inp)
        p = {x["id"]: x for x in b["players"]}
        self.assertEqual(p["1"]["exp_pts"], 20.0)
        self.assertEqual(p["6"]["exp_pts"], 8.0)        # questionable: half value before inactives
        self.assertEqual(p["6"]["healthy_pts"], 16.0)
        self.assertIn("p_play", [f["code"] for f in p["6"]["flags"]])
        self.assertTrue(p["1"]["matrix"]["factors"])

    def test_qb_chance_of_playing_flag_names_its_basis(self):
        """A QB's p_play is starter certainty (qb_avail), and the flag says so."""
        inp = fixtures.inputs()
        fake = {"11": {"healthy": 18.0, "p_play": 0.45, "value": 8.1, "base": 17.0, "intercept": 9.0, "factors": []}}
        inp.matrix = object()
        with mock.patch("matrix.live", return_value=(fake, {"rows": 1, "importance": {}, "choice": {}})):
            b = model.build_board(inp)
        p = {x["id"]: x for x in b["players"]}["11"]
        self.assertEqual(p["exp_pts"], 8.1)
        flag = next(f for f in p["flags"] if f["code"] == "p_play")
        self.assertIn("depth chart", flag["text"])

    def test_matrix_failure_falls_back(self):
        inp = fixtures.inputs()
        inp.matrix = object()
        with mock.patch("matrix.live", side_effect=RuntimeError("no rows")):
            b = model.build_board(inp)
        self.assertTrue(any("Decision matrix unavailable" in w for w in b["warnings"]))
        self.assertTrue(b["lineup"])


if __name__ == "__main__":
    unittest.main()
