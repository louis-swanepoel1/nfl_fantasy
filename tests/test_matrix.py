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
import status as AV  # noqa: E402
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
            self.assertTrue(F.game_weather(g, live=True)["source"].startswith("Open-Meteo forecast"))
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

    def test_teammates_out_named(self):
        """Owner, 6 Dec 2026: the injuries line names the teammates the factors counted, in the
        matrix's order, capped at four with a count of the rest; Doubtful and reserve lists in words."""
        f = [{"factor": "vacated", "points": 1.2, "value": 1.2}, {"factor": "rec_out", "points": 0.3, "value": 0.2}]
        vac = [{"name": "Parker Washington", "pos": "WR", "status": "Out"},
               {"name": "Brian Thomas", "pos": "WR", "status": "IR"},
               {"name": "C Tight", "pos": "TE", "status": "Doubtful"},
               {"name": "D Back", "pos": "RB", "status": "Sus"},
               {"name": "E Wide", "pos": "WR", "status": "PUP"},
               {"name": "F Wide", "pos": "WR", "status": "NA"}]
        a = model.adjustments(f, 15.0, {"vac_out": vac, "inj_zero": {"vacated": 0.0, "rec_out": 0.0}})[0]
        self.assertEqual(a["label"], "Injuries around him")
        self.assertEqual(a["out"], [{"name": "Parker Washington", "pos": "WR", "status": "Out"},
                                    {"name": "Brian Thomas", "pos": "WR", "status": "IR"},
                                    {"name": "C Tight", "pos": "TE", "status": "Doubtful"}])
        self.assertEqual(a["out_more"], 3)
        self.assertIn("teammates out", a["detail"])
        two = model.adjustments(f, 15.0, {"vac_out": vac[:2], "inj_zero": {"vacated": 0.0, "rec_out": 0.0}})[0]
        self.assertEqual(len(two["out"]), 2)
        self.assertNotIn("out_more", two)

    def test_questionable_never_named_and_no_names_keeps_text(self):
        f = [{"factor": "vacated", "points": 0.8, "value": 0.8}]
        a = model.adjustments(f, 12.0, {"vac_out": [{"name": "Q Guy", "pos": "WR", "status": "Questionable"}], "inj_zero": {"vacated": 0.0, "rec_out": 0.0}})[0]
        self.assertNotIn("out", a)
        self.assertEqual(a["detail"], "+0.8 pts from teammates out")
        self.assertEqual(model.adjustments(f, 12.0, {"inj_zero": {"vacated": 0.0, "rec_out": 0.0}}), [{**a}])
        self.assertEqual(model.adjustments([{"factor": "vacated", "points": 0.0, "value": 0.0}], 12.0,
                                           {"vac_out": [{"name": "A", "pos": "WR", "status": "Out"}]}), [],
                         "no effect, no line")
        self.assertEqual(model.adjustments([{"factor": "vacated", "points": -0.13, "value": 0.0},
                                            {"factor": "rec_out", "points": 0.0, "value": 0.0}], 12.0, {}), [],
                         "nobody out (inputs 0): a fitted offset is not teammates out")

    def test_injuries_measured_against_nobody_out(self):
        """The injuries group's effect is relative to input 0 (nobody out), not the average input:
        a small vacancy that the factor table prices below average shows as a gain, and the
        factors themselves are untouched. No reference, no chip."""
        f = [{"factor": "vacated", "points": -0.4, "value": 0.1}, {"factor": "rec_out", "points": -0.2, "value": 0.0}]
        before = [dict(x) for x in f]
        zero = {"vacated": -0.9, "rec_out": -0.2}            # the points at input 0 (matrix.zero_points)
        a = model.adjustments(f, 14.5, {"inj_zero": zero, "vac_out": [{"name": "A Wide", "pos": "WR", "status": "Out"}]})[0]
        self.assertEqual(a["label"], "Injuries around him")
        self.assertEqual(a["points"], 0.5)                    # -0.6 - (-1.1)
        self.assertAlmostEqual(a["pct"], round(100 * 0.5 / 14.0, 1))
        self.assertEqual(a["out"][0]["name"], "A Wide")
        self.assertEqual(f, before, "the factor table is unchanged")
        self.assertEqual(model.adjustments(f, 14.5, {}), [], "no reference: not shown")

    def test_zero_points(self):
        m = {"names": ["vacated", "li", "rec_out"], "mu": [0.3, 0.0, 0.1], "sd": [0.2, 1.0, 0.05], "beta": [10.0, 2.0, 1.0, -0.5]}
        z = M.zero_points(m)
        self.assertEqual(set(z), {"vacated", "rec_out"})
        self.assertAlmostEqual(z["vacated"], 2.0 * (0 - 0.3) / 0.2)
        self.assertAlmostEqual(z["rec_out"], -0.5 * (0 - 0.1) / 0.05)
        self.assertEqual(M.zero_points(None), {})

    def test_no_zero_percent_chip(self):
        """The page shows each group's whole percent: a group that rounds to 0% is left out, its
        teammates' names included (a QB showed "Injuries around him 0%" in orange with names)."""
        f = [{"factor": "rec_out", "points": -0.08, "value": 0.1}, {"factor": "opp_allowed", "points": 0.6, "value": 1.1}]
        adj = model.adjustments(f, 20.0, {"vac_out": [{"name": "A Wide", "pos": "WR", "status": "Out"}], "inj_zero": {"rec_out": 0.0}})
        self.assertEqual([a["label"] for a in adj], ["Matchup"])
        self.assertEqual([a["label"] for a in model.adjustments([{"factor": "wind", "points": -0.11, "value": 12.0}], 20.0, {})], [])
        kept = model.adjustments([{"factor": "wind", "points": -0.11, "value": 12.0}], 10.0, {})
        self.assertEqual([a["pct"] for a in kept], [-1.1], "-1.1% rounds to -1: shown")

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


class ReasonSplit(unittest.TestCase):
    """The chance table splits each status|practice cell by the line's reason (rest or personal vs an
    injury), shrunk to the pooled cell; no known reason reads the pooled cell
    (features.PlayProbability, reports/research_noninjury_reasons.md)."""
    DNP = "Did Not Participate In Practice"
    REST = "Not injury related - resting player"

    def setUp(self):
        self._split = F.PlayProbability.SPLIT
        F.PlayProbability.SPLIT = True

    def tearDown(self):
        F.PlayProbability.SPLIT = self._split

    def test_served_live_for_his_own_chance(self):
        """Own chance only (7 Dec 2026, reports/research_noninjury_reasons.md): the live table reads the
        reason for his own chance; teammates' roles read the pooled cell."""
        self.assertTrue(self._split)
        pp = self.table()
        self.assertGreater(pp.p(None, self.DNP, self.REST), 0.85)
        self.assertLess(pp.p(None, self.DNP, "Hamstring"), AV.OUT_NOW_P)
        self.assertAlmostEqual(pp.p_roles(None, self.DNP), 0.6)

    def table(self, n_rest=200, n_inj=200):
        rows, played = [], set()
        for i in range(n_rest):                      # rest: 90% play
            rows.append({"gsis_id": f"r{i}", "week": "3", "report_status": "", "practice_status": self.DNP,
                         "practice_primary_injury": self.REST})
            if i % 10:
                played.add((f"r{i}", 3))
        for i in range(n_inj):                       # injured: 30% play
            rows.append({"gsis_id": f"i{i}", "week": "3", "report_status": "", "practice_status": self.DNP,
                         "practice_primary_injury": "Hamstring"})
            if i % 10 < 3:
                played.add((f"i{i}", 3))
        return F.PlayProbability({2025: (rows, played)}, 2026)

    def test_a_rest_dnp_and_an_injured_dnp_get_different_chances(self):
        pp = self.table()
        rest, inj, pooled = pp.p(None, self.DNP, self.REST), pp.p(None, self.DNP, "Hamstring"), pp.p(None, self.DNP)
        self.assertAlmostEqual(pooled, 0.6)
        k = F.PlayProbability.SHRINK
        self.assertAlmostEqual(rest, round((200 * 0.9 + k * 0.6) / (200 + k), 3))
        self.assertAlmostEqual(inj, round((200 * 0.3 + k * 0.6) / (200 + k), 3))
        self.assertGreater(rest, 0.85)
        self.assertLess(inj, AV.OUT_NOW_P)
        # Personal matters and illness: the same reader as the mid-week rule (status.non_injury).
        self.assertEqual(pp.p(None, self.DNP, "Not injury related - personal matter"), rest)
        self.assertEqual(pp.p(None, self.DNP, "Illness"), inj)

    def test_no_reason_reads_the_pooled_cell(self):
        pp = self.table()
        for reason in (None, "", "NA"):
            self.assertAlmostEqual(pp.p(None, self.DNP, reason if reason != "NA" else None), 0.6)
        self.assertIsNone(AV.reason_class("  "))
        self.assertEqual(F.reason_of({"practice_primary_injury": "", "report_primary_injury": "Knee"}), "Knee")
        self.assertIsNone(F.reason_of({"practice_primary_injury": "NA"}))
        # A reason class with no fitted cell (no rest DNPs in the data) reads the pooled cell.
        pp = self.table(n_rest=0)
        self.assertAlmostEqual(pp.p(None, self.DNP, self.REST), 0.3)
        # Ruled out and not listed are not read from the table at all.
        self.assertEqual(pp.p("Out", self.DNP, self.REST), 0.0)
        self.assertEqual(pp.p(None, None, self.REST), 1.0)

    def test_a_thin_cell_is_shrunk_to_the_pooled_one(self):
        pp = self.table(n_rest=4)
        pooled = pp.p(None, self.DNP)
        rest = pp.p(None, self.DNP, self.REST)
        self.assertLess(abs(rest - pooled), 0.2 * abs(0.75 - pooled) + 0.05)

    def test_rule_3_reads_the_pooled_cell(self):
        """Teammates' roles never read the reason: an injured no-status DNP (own chance under the line)
        is not "out" for rule 3 while the pooled cell is over it."""
        pp = self.table()
        recent = {"r0": {"team": "NO"}, "i0": {"team": "NO"}}
        report = {"r0": (None, self.DNP), "i0": (None, self.DNP)}
        self.assertLess(pp.p(None, self.DNP, "Hamstring"), AV.OUT_NOW_P)
        self.assertEqual(M.rows_out_now(recent, report, pp, lambda g, t: None), set())
        # The pooled cell decides: under the line, both are out.
        with mock.patch.object(pp, "p_roles", lambda st, pr: 0.3):
            self.assertEqual(M.rows_out_now(recent, report, pp, lambda g, t: None), {"r0", "i0"})

    def test_own_model_reads_the_roles_field(self):
        """own_model's shares, conditional shares and mate-out flag read p_play_roles: a row whose own
        p_play reads the injured cell (0.3) and whose roles field is the pooled 0.6 gives exactly the
        inputs of a row at the pooled 0.6."""
        import own_model as OM
        import test_own_model as TOM
        fx = TOM.TeammateAbsence("test_conditional_share_uses_games_without_the_absent_teammate")

        def te(rows):
            return {r["gsis"]: r for r in OM.add_fields(rows, fx._hist())}["te"]
        pooled = te(fx._rows(0.6))
        split = fx._rows(0.3)
        split[0]["p_play_roles"] = 0.6
        own = te(split)
        keys = [k for k in pooled if k.startswith("om_")]
        self.assertTrue(keys)
        self.assertEqual({k: own[k] for k in keys}, {k: pooled[k] for k in keys})
        self.assertNotEqual(te(fx._rows(0.3))["om_cond_n"], pooled["om_cond_n"])   # the field matters

    def _team_hist(self):
        """A full team: WR1 10 targets, WR2 6, TE 4, RB1 15 carries, RB2 5, QB1 starting every game;
        the WR1 and RB1 miss weeks 8-11 (conditional games). QB2 has never started."""
        import own_model as OM
        from test_own_model import _sched, _stat
        pw = []
        for w in range(1, 12):
            pw += [_stat("wr2", "WR", w, 6), _stat("te", "TE", w, 4), _stat("rb2", "RB", w, 2, 5),
                   _stat("qb1", "QB", w, att=35)]
            if w < 8:
                pw += [_stat("wr1", "WR", w, 10), _stat("rb1", "RB", w, 3, 15)]
        return OM.History({2026: pw}, _sched())

    @staticmethod
    def _team_rows(p_split, roles=None):
        """Week 12 rows; p_split is the own chance of WR1, RB1 and QB1 (QB2 0.45, the rest 1.0), and
        roles, when given, their p_play_roles."""
        rows = []
        for g, pos in (("wr1", "WR"), ("wr2", "WR"), ("te", "TE"), ("rb1", "RB"), ("rb2", "RB"),
                       ("qb1", "QB"), ("qb2", "QB")):
            r = {"season": 2026, "week": 12, "pos": pos, "team": "T0", "gsis": g,
                 "p_play": p_split if g in ("wr1", "rb1", "qb1") else (0.45 if g == "qb2" else 1.0)}
            if pos == "QB":
                r["qb_start"] = 1.0
            if roles is not None and g in ("wr1", "rb1", "qb1"):
                r["p_play_roles"] = roles
            rows.append(r)
        return rows

    def test_every_role_read_takes_the_roles_field(self):
        """Every row's om_* inputs (RB pair, WR pair, TE, two qb_start QBs) are those of the pooled
        chance when the own chance reads the injured cell: the QB starter (QB1 0.6 vs QB2 0.45, not
        0.3), the carry and target denominators, the lead back and lead receiver (OUT_NOW_P), his own
        share's denominator, the conditional out set and the mate-out flag (reports/noninjury_review.md)."""
        import own_model as OM

        def run(rows):
            return {r["gsis"]: {k: v for k, v in r.items() if k.startswith("om_")}
                    for r in OM.add_fields(rows, self._team_hist())}
        pooled = run(self._team_rows(0.6))
        split = run(self._team_rows(0.3, roles=0.6))
        self.assertEqual(set(pooled), {"wr1", "wr2", "te", "rb1", "rb2", "qb1", "qb2"})
        for g in pooled:
            self.assertTrue(pooled[g], g)
            self.assertEqual(split[g], pooled[g], g)
        # The field matters: at 0.3 for roles too, QB2 starts (a new QB), RB2 and WR2 lead.
        low = run(self._team_rows(0.3))
        self.assertEqual(pooled["wr2"]["om_newqb"], 0.0)
        self.assertEqual(low["wr2"]["om_newqb"], 1.0)
        self.assertEqual((pooled["rb2"]["om_lead"], low["rb2"]["om_lead"]), (0.0, 1.0))
        self.assertEqual((pooled["wr2"]["om_lead"], low["wr2"]["om_lead"]), (0.0, 1.0))

    def test_capped_qb_chance_caps_the_roles_field(self):
        """matrix.week_rows' QB branch: qb_avail's chance, capped by the table's when Sleeper's status is
        newer, sets p_play from the own chance and p_play_roles from the pooled one."""
        import inspect
        src = inspect.getsource(M.week_rows)
        self.assertIn('row["p_play"] = round(min(pf, row["p_play"]) if capped else pf, 3)', src)
        self.assertIn('row["p_play_roles"] = round(min(pf, row["p_play_roles"]) if capped else pf, 3)', src)

    def test_offline_readers_of_roles_read_the_roles_field(self):
        """Offline research readers of "out for roles" (rule 3's teammates, the expected QB starter) read
        p_play_roles, falling back to p_play (training rows built before the field)."""
        for f, line in (("own_model_study.py", 'float(r.get("p_play_roles", r["p_play"])) < 0.5'),
                        ("def_newqb_eval.py", 'r.get("p_play_roles", r.get("p_play"))')):
            src = (Path(M.__file__).parent / f).read_text()
            self.assertIn(line, src, f)
            self.assertNotIn('float(r["p_play"]) < 0.5', src, f)
            self.assertNotIn('float(r.get("p_play") or 1.0)', src, f)

    def test_a_status_raised_by_sleeper_drops_the_stale_reason(self):
        """merge_live_report: when Sleeper's status is more serious than the nflverse line, that line's
        reason is stale (Sleeper's news is newer) and the pooled cell is read; a status Sleeper doesn't
        raise keeps the reason."""
        report = {"g1": (None, self.DNP), "g2": ("Questionable", self.DNP), "g3": (None, self.DNP)}
        reasons = {"g1": self.REST, "g2": "Hamstring", "g3": self.REST}
        M.merge_live_report(report, {"s1": {"injury_status": "Questionable"}, "s2": {"injury_status": "Questionable"},
                                     "s3": {"injury_status": None}}, {"s1": "g1", "s2": "g2", "s3": "g3"}, reasons)
        self.assertEqual(report["g1"], ("Questionable", self.DNP))
        self.assertNotIn("g1", reasons)                      # raised: the reason no longer picks a cell
        self.assertEqual(reasons, {"g2": "Hamstring", "g3": self.REST})
        pp = self.table()
        self.assertEqual(pp.p("Questionable", self.DNP, reasons.get("g1")), pp.p("Questionable", self.DNP))
        # week_rows passes its reasons to the merge.
        import inspect
        self.assertIn("merge_live_report(report, sleeper_players, U.id_map, reasons)", inspect.getsource(M.week_rows))
        # Without reasons the merge works as before.
        self.assertEqual(M.merge_live_report({}, {"s1": {"injury_status": "Out"}}, {"s1": "g1"}), {"g1": ("Out", None)})

    def test_week_rows_serves_own_and_roles_fields(self):
        import inspect
        src = inspect.getsource(M.week_rows)
        self.assertIn("reasons[r[\"gsis_id\"]] = F.reason_of(r)", src)
        self.assertIn("rows_out_now(recent_players, report, pplay, absent, hurt)", src)
        self.assertIn('"p_play": pplay.p(status, practice, reasons.get(gsis) if practice else None)', src)
        self.assertIn('else pplay.p_roles(status, practice)}', src)
        self.assertIn("p_play=back, p_play_roles=back", src)
        self.assertIn("p_play_roles", M.PACK_KEYS)
        self.assertIn("pplay.p_roles(st, pr)", inspect.getsource(M.rows_out_now))


class MidweekPracticeLines(unittest.TestCase):
    """A non-injury practice line with no game status before the team's final report is not read
    as final (matrix.midweek_lines, reports/research_midweek_practice.md)."""
    DNP = "Did Not Participate In Practice"
    KICK = {"NO": datetime(2026, 12, 6, 18, 0, tzinfo=timezone.utc),       # Sunday 1pm ET
            "CAR": datetime(2026, 12, 6, 21, 25, tzinfo=timezone.utc),     # Sunday 4:25pm ET
            "SEA": datetime(2026, 12, 8, 1, 15, tzinfo=timezone.utc)}      # Monday night
    THU = datetime(2026, 12, 4, 23, 0, tzinfo=timezone.utc)                # Thursday evening

    def pplay(self):
        reports = [{"gsis_id": f"g{i}", "week": "3", "report_status": "", "practice_status": self.DNP}
                   for i in range(10)]
        return F.PlayProbability({2025: (reports, {(f"g{i}", 3) for i in range(7)})}, 2026)   # final: 70%

    @staticmethod
    def line(g, team, prac, reason="Hamstring", status=""):
        return {"week": "13", "team": team, "gsis_id": g, "report_status": status, "practice_status": prac,
                "practice_primary_injury": reason}

    def rows(self, extra=()):
        return [self.line("e1", "NO", self.DNP, "Not injury related - personal matter"),
                self.line("q1", "NO", self.DNP),
                self.line("i1", "NO", self.DNP, "Hamstring"),
                self.line("c1", "NO", "Full Participation in Practice", "Ankle"), *extra]

    def report(self):
        return {"e1": (None, self.DNP), "q1": ("Questionable", self.DNP), "i1": (None, self.DNP),
                "c1": (None, "Full Participation in Practice")}

    def test_midweek_non_injury_dnp_reads_the_no_listing_chance(self):
        pp, report = self.pplay(), self.report()
        cleared = M.midweek_lines(report, self.rows(), 13, self.KICK, self.THU)
        self.assertEqual(cleared, {"e1", "c1"})
        self.assertEqual(pp.p(*report["e1"]), 1.0)                      # was 0.7 read as final
        self.assertEqual(report["q1"], ("Questionable", self.DNP))      # a status always counts
        # An injured DNP with no status (Sleeper hasn't listed him) keeps today's reading.
        self.assertEqual(report["i1"], (None, self.DNP))
        self.assertAlmostEqual(pp.p(*report["i1"]), 0.7)

    def test_non_injury_reasons(self):
        for r in ("Not injury related - resting player", "Not Injury Related", "Rest", "Resting Veteran",
                  "not injury related - personal matter"):
            self.assertTrue(M.non_injury(r), r)
        for r in ("Illness", "Hamstring", "", None, "Interest"):
            self.assertFalse(M.non_injury(r), r)

    def test_final_report_keeps_todays_chance(self):
        pp = self.pplay()
        # His team's final report is out (a game status for a teammate): the line is final.
        report = self.report()
        ruled = self.rows([self.line("o1", "NO", self.DNP, status="Out")])
        self.assertEqual(M.midweek_lines(report, ruled, 13, self.KICK, self.THU), set())
        self.assertAlmostEqual(pp.p(*report["e1"]), 0.7)
        # His team lists nobody, but a team playing the same day has a status: ruled too.
        report = self.report()
        same_day = self.rows([self.line("x1", "CAR", self.DNP, status="Questionable")])
        self.assertEqual(M.midweek_lines(report, same_day, 13, self.KICK, self.THU), set())
        # A Monday team's status is another day's report: still mid-week for a Sunday game.
        report = self.report()
        monday = self.rows([self.line("m1", "SEA", self.DNP, status="Questionable")])
        self.assertEqual(M.midweek_lines(report, monday, 13, self.KICK, self.THU), {"e1", "c1"})
        # The day before his game: final even if the nflverse file lags.
        report = self.report()
        sat = datetime(2026, 12, 5, 19, 0, tzinfo=timezone.utc)
        self.assertEqual(M.midweek_lines(report, self.rows(), 13, self.KICK, sat), set())
        self.assertAlmostEqual(pp.p(*report["e1"]), 0.7)

    def test_thursday_game_rules_a_day_earlier(self):
        kick = {"NO": datetime(2026, 12, 4, 1, 15, tzinfo=timezone.utc)}   # Thursday night ET
        report = self.report()
        wed_night = datetime(2026, 12, 3, 2, 0, tzinfo=timezone.utc)
        self.assertEqual(M.midweek_lines(report, self.rows(), 13, kick, wed_night), set())

    def test_wired_after_sleepers_merge_and_before_rule_3(self):
        import inspect
        src = inspect.getsource(M.week_rows)
        self.assertLess(src.index("merge_live_report("), src.index("midweek_lines("))
        self.assertLess(src.index("midweek_lines("), src.index("rows_out_now("))
        self.assertIn("U.midweek_cleared[(s, w)] = midweek", src)

    def test_qb_avail_does_not_read_a_cleared_line(self):
        import qb_avail

        class Ctx:
            status = {}

            def team_history(self, *a):
                return []
        cleared = {}
        av = qb_avail.Avail(Ctx(), {}, {(2026, 13, "q9"): self.DNP}, {}, cleared)
        self.assertEqual(av.key("q9", "NO", 2026, 13)[1], "dnp")
        cleared[(2026, 13)] = {"q9"}                     # the live week_rows fills the shared dict
        self.assertEqual(av.key("q9", "NO", 2026, 13)[1], "none")

    def test_reason_column_is_read(self):
        import sources
        self.assertIn("practice_primary_injury", sources.INJURY_COLS)


class MedianFitWiring(unittest.TestCase):
    """own_model.FIT_MODE "median" from the model to the board and the ledger (review, 3 Dec 2026), on
    synthetic rows with any position switched: matrix.live's mean and neutral-game mean are the ridge
    fit's (never the median number), a fast build never fits and says so, and the fit label and the
    fallback warning reach the board, the page's warnings and the ledger."""

    def live(self, d, fast):
        import os
        import types
        import own_model as OM
        import sources
        from test_own_model import synth
        rows = synth(seasons=(2023, 2024, 2025), seed=9)
        train = [r for r in rows if r["season"] < 2025 or r["week"] < 9]
        week = [dict(r) for r in rows if r["season"] == 2025 and r["week"] == 9 and r["pos"] == "RB"]

        class Models:
            fitted = {}

            def __init__(self, *a):
                pass

            def predict(self, r, design):
                return 10.0, [], 0.0

            def importance(self, choice):
                return {}
        U = types.SimpleNamespace(current=2025, id_map={})
        env = {"FAST_BUILD": "1"} if fast else {}
        with mock.patch.dict(OM.FIT_MODE, {**{k: "mean_shift" for k in OM.POSITIONS}, "RB": "median"}), \
                mock.patch.dict(os.environ, env), mock.patch.object(sources, "CACHE", Path(d)), \
                mock.patch.object(M, "training_rows", return_value=train), mock.patch.object(M, "Models", Models), \
                mock.patch.object(M, "load_selection", return_value=({}, {})), \
                mock.patch.object(M, "week_rows", return_value=week), \
                mock.patch.object(OM, "ensure_fields", return_value=0), mock.patch.object(OM, "history_for", return_value=None), \
                mock.patch.object(OM, "load_switch", return_value={k: True for k in OM.POSITIONS}):
            if not fast:
                os.environ.pop("FAST_BUILD", None)
            vals, meta = M.live(U, 2025, 9, {})
        return OM, train, week, vals, meta

    def test_live_mean_label_and_fast_build(self):
        import tempfile
        import later_weeks
        with tempfile.TemporaryDirectory() as d:
            # a fast build with no cached fit never fits: the mean fit + shift, labelled, with the warning
            OM, train, week, vals, meta = self.live(d, fast=True)
            self.assertEqual({v["fit"] for v in vals.values()}, {OM.FIT_FALLBACK})
            # one line for every position falling back, never one a position
            self.assertEqual(len(meta["own_fit_warnings"]), 1, meta["own_fit_warnings"])
            self.assertIn("RB", meta["own_fit_warnings"][0])
            self.assertFalse(list(Path(d).glob("own_median_*")))
            # a full build fits, keeps the fit and labels the rows
            OM, train, week, vals, meta = self.live(d, fast=False)
            self.assertEqual(({v["fit"] for v in vals.values()}, meta["own_fit_warnings"]), ({"median"}, []))
            self.assertEqual(meta["own_fit"]["RB"], "median")
            self.assertTrue(list(Path(d).glob("own_median_*_RB_*.json")))
            # the mean and the neutral-game mean are the ridge fit's: what the mean fit + shift calls its mean
            with mock.patch.dict(OM.FIT_MODE, {k: "mean_shift" for k in OM.POSITIONS}):
                plain = OM.OwnModels(train, 2025)
                apart = 0
                for r in week:
                    v = vals[r["sleeper_id"]]
                    self.assertAlmostEqual(v["mean"], plain.mean_value(r), delta=0.03)
                    self.assertIsNotNone(v["neutral"])
                    self.assertAlmostEqual(v["neutral"], plain.mean_value(later_weeks.neutral_row(r)), delta=0.03)
                    self.assertFalse([c for c in v["factors"] if c["factor"] == "calib"])
                    apart += abs(v["mean"] - v["healthy"]) > 0.1
                self.assertGreater(apart, len(week) // 2)       # the median number is not the mean
            # the next fast build reads the fit: the same numbers, no warning
            again = self.live(d, fast=True)
            self.assertEqual(({k: v["healthy"] for k, v in again[3].items()}, again[4]["own_fit_warnings"]),
                             ({k: v["healthy"] for k, v in vals.items()}, []))

    def test_label_and_warning_reach_the_board_and_the_ledger(self):
        import tempfile
        import ledger
        inp = fixtures.inputs()
        fake = {"1": {"healthy": 20.0, "p_play": 1.0, "value": 20.0, "mean": 21.5, "base": 18.0, "intercept": 9.0,
                      "factors": [], "fit": "median"},
                "6": {"healthy": 16.0, "p_play": 1.0, "value": 16.0, "base": 14.0, "intercept": 9.0, "factors": []}}
        warn = "RB uses the mean fit + median shift on this build (no cached median fit on a fast build)."
        inp.matrix = object()
        meta = {"rows": 1, "importance": {}, "choice": {}, "own_fit_warnings": [warn]}
        with mock.patch("matrix.live", return_value=(fake, meta)):
            b = model.build_board(inp)
        p = {x["id"]: x for x in b["players"]}
        self.assertEqual(p["1"]["matrix"]["fit"], "median")
        self.assertNotIn("fit", p["6"]["matrix"])
        self.assertEqual(p["1"]["mean_pts"], 21.5)
        self.assertEqual(b["warnings"].count(warn), 1)
        with tempfile.TemporaryDirectory() as d:
            rec = ledger.update(b, Path(d))
        self.assertEqual((rec["players"]["1"]["own_fit"], rec["players"]["6"]["own_fit"]), ("median", None))


class PlayerEffectWiring(unittest.TestCase):
    """own_model.PLAYER_EFFECT from the pack to matrix.live (reports/research_player_effect.md), on
    synthetic rows with any position switched: the residual history is read (Residuals.load), players
    are matched by gsis through the id map, the shown number and its factor table carry the effect,
    and the mean and the neutral-game mean never move. No pack: the number before, with a warning."""

    def live(self, res, on=True, pos="RB"):
        import os
        import tempfile
        import types
        import own_model as OM
        import sources
        from test_own_model import synth
        rows = synth(seasons=(2023, 2024, 2025), seed=9)
        train = [r for r in rows if r["season"] < 2025 or r["week"] < 9]
        week = [dict(r) for r in rows if r["season"] == 2025 and r["week"] == 9 and r["pos"] == pos]

        class Models:
            fitted = {}

            def __init__(self, *a):
                pass

            def predict(self, r, design):
                return 10.0, [], 0.0

            def importance(self, choice):
                return {}
        U = types.SimpleNamespace(current=2025, id_map={r["sleeper_id"]: "g" + r["sleeper_id"] for r in week})
        with tempfile.TemporaryDirectory() as d, \
                mock.patch.dict(OM.PLAYER_EFFECT, {**{k: False for k in OM.POSITIONS}, pos: on}), \
                mock.patch.object(OM.Residuals, "load", classmethod(lambda cls, path=None: res)), \
                mock.patch.dict(os.environ), mock.patch.object(sources, "CACHE", Path(d)), \
                mock.patch.object(M, "training_rows", return_value=train), mock.patch.object(M, "Models", Models), \
                mock.patch.object(M, "load_selection", return_value=({}, {})), \
                mock.patch.object(M, "week_rows", return_value=week), \
                mock.patch.object(OM, "ensure_fields", return_value=0), mock.patch.object(OM, "history_for", return_value=None), \
                mock.patch.object(OM, "load_switch", return_value={k: True for k in OM.POSITIONS}):
            os.environ.pop("FAST_BUILD", None)
            vals, meta = M.live(U, 2025, 9, {})
        return OM, week, vals, meta

    def test_the_effect_reaches_the_board_values(self):
        import own_model as OM
        ids = [f"p{i}" for i in range(0, 96, 6)]                      # synth's RBs
        res = OM.Residuals({"RB": {"g" + sid: [[2024, 6, 9.0 * (-1) ** j], [2025, 8, 6.0 * (-1) ** j], [2025, 9, 800.0]]
                                   for j, sid in enumerate(ids[:-1])}})
        _, week, off, meta0 = self.live(res, on=False)
        _, _, none, meta_none = self.live(None)
        OM, week, vals, meta = self.live(res)
        self.assertEqual((meta["own_player_effect"]["RB"], meta0["own_player_effect"]["RB"]), (True, False))
        self.assertEqual(none, off)                                   # no pack: the number before the effect ...
        self.assertTrue(any("no player effect" in w for w in meta_none["own_fit_warnings"]))   # ... and it says so
        self.assertFalse([w for w in meta["own_fit_warnings"] + meta0["own_fit_warnings"] if "player effect" in w])
        moved = 0
        for r in week:
            sid = r["sleeper_id"]
            a, b = off[sid], vals[sid]
            pe = [c for c in b["factors"] if c["factor"] == OM.PE_FACTOR]
            self.assertFalse([c for c in a["factors"] if c["factor"] == OM.PE_FACTOR])
            self.assertEqual((b["mean"], b["neutral"]), (a["mean"], a["neutral"]))      # the mean never moves
            if sid == ids[-1]:
                self.assertEqual(b, a)                                # nobody's history: untouched
                continue
            e, n = res.effect("RB", "g" + sid, 2025, 9)
            self.assertAlmostEqual(n, 1.7)
            self.assertEqual(len(pe), 1)
            self.assertAlmostEqual(b["healthy"], max(a["healthy"] + e, 0.0), delta=0.011)
            # the table adds up exactly as well as it did before the effect (a floor at 0 has no row)
            self.assertAlmostEqual(sum(c["points"] for c in b["factors"]) - b["healthy"],
                                   sum(c["points"] for c in a["factors"]) - a["healthy"], delta=0.021)
            self.assertEqual(b["intercept"], a["intercept"])
            self.assertAlmostEqual(b["value"], b["healthy"] * b["p_play"], delta=0.011)
            moved += abs(b["healthy"] - a["healthy"]) > 0.1
        self.assertGreater(moved, len(week) // 2)

    def test_the_mean_never_moves_at_any_position(self):
        """A switched position outside the median list (K: its mean is its value) keeps its mean too."""
        import own_model as OM
        for pos, first in (("K", 4), ("QB", 3), ("DEF", 5)):
            ids = [f"p{i}" for i in range(first, 96, 6)]
            res = OM.Residuals({pos: {"g" + sid: [[2025, 7, 8.0 * (-1) ** j], [2025, 8, 6.0 * (-1) ** j]]
                                      for j, sid in enumerate(ids)}})
            _, week, off, _ = self.live(res, on=False, pos=pos)
            _, _, vals, _ = self.live(res, pos=pos)
            for k in off:        # (to the cent: the effect's row is rounded to 2 places)
                self.assertAlmostEqual(vals[k]["mean"], off[k]["mean"], delta=0.011, msg=pos)
            self.assertGreater(sum(abs(vals[k]["healthy"] - off[k]["healthy"]) > 0.1 for k in off), len(off) // 2, pos)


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


class TouchWindow(unittest.TestCase):
    """Red-zone and goal-line touches a game over the role window (matrix.touch_window_mean,
    reports/research_rz_window.md): a played game with published play-by-play and no touch counts 0."""

    def setUp(self):
        # A back with 7 red-zone touches in 2 of his last 4 games; every game's play-by-play is published.
        self.win = [{"season": 2026, "week": w, "team": "CIN"} for w in (9, 8, 7, 6)]
        self.pbp = {2026: {"rz": {"p1|9": 4, "p1|7": 3, "p2|9": 1}, "gl": {"p1|9": 2},
                           "proe": {f"CIN|{w}": [0.1, 20] for w in (6, 7, 8, 9)},
                           "team_rz": {f"CIN|{w}": 9 for w in (6, 7, 8, 9)}}}

    def test_empty_game_counts_zero(self):
        self.assertAlmostEqual(M.touch_window_mean(self.pbp, "rz", "p1", self.win, zero_fill=True), 1.75)
        self.assertAlmostEqual(M.touch_window_mean(self.pbp, "gl", "p1", self.win, zero_fill=True), 0.5)
        self.assertEqual(M.touch_window_mean(self.pbp, "rz", "nobody", self.win, zero_fill=True), 0)

    def test_old_reading_skips_empty_games(self):
        self.assertAlmostEqual(M.touch_window_mean(self.pbp, "rz", "p1", self.win, zero_fill=False), 3.5)
        self.assertIsNone(M.touch_window_mean(self.pbp, "rz", "nobody", self.win, zero_fill=False))

    def test_unpublished_game_is_skipped_not_zero(self):
        # Week 9's stats are out but its play-by-play isn't: unknown, never 0.
        pbp = {2026: {"rz": {"p1|7": 3}, "gl": {},
                      "proe": {f"CIN|{w}": [0.1, 20] for w in (6, 7, 8)}, "team_rz": {"CIN|7": 9}}}
        self.assertAlmostEqual(M.touch_window_mean(pbp, "rz", "p1", self.win, zero_fill=True), 1.0)
        self.assertFalse(M.pbp_published(pbp[2026], "CIN", 9))
        self.assertTrue(M.pbp_published(pbp[2026], "CIN", 8))   # neutral plays only, no red-zone play: published
        self.assertIsNone(M.touch_window_mean({}, "rz", "p1", self.win, zero_fill=True))

    def test_unplayed_game_is_not_in_the_window(self):
        # He missed Week 8: the role window (played games only) doesn't hold it, so it is neither 0 nor counted.
        win = [g for g in self.win if g["week"] != 8]
        self.assertAlmostEqual(M.touch_window_mean(self.pbp, "rz", "p1", win, zero_fill=True), 7 / 3)

    def test_last_season_fill_reads_its_own_table(self):
        win = self.win[:2] + [{"season": 2025, "week": 18, "team": "CLE"}, {"season": 2025, "week": 17, "team": "CLE"}]
        pbp = dict(self.pbp)
        pbp[2025] = {"rz": {"p1|18": 2}, "gl": {}, "proe": {"CLE|18": [0, 9], "CLE|17": [0, 9]}, "team_rz": {}}
        self.assertAlmostEqual(M.touch_window_mean(pbp, "rz", "p1", win, zero_fill=True), (4 + 0 + 2 + 0) / 4)

    def test_switch_is_on_for_rb_wr_te(self):
        # Owner, 15 Dec 2026: on for all three. Changing it changes training rows and the Blend's stores, so it
        # goes with an own_model.FIELDS_VERSION bump (16 is the version these rows were made under).
        import own_model
        self.assertEqual(M.RZ_ZERO_FILL_POS, ("RB", "WR", "TE"))
        self.assertGreaterEqual(own_model.FIELDS_VERSION, 16)
        for pos in ("RB", "WR", "TE"):
            self.assertTrue(M.rz_zero_fill(pos))
        self.assertFalse(M.rz_zero_fill("QB"))
        self.assertAlmostEqual(M.touch_window_mean(self.pbp, "rz", "p1", self.win, M.rz_zero_fill("RB")), 1.75)
        with mock.patch.object(M, "RZ_ZERO_FILL_POS", ("RB",)):
            self.assertFalse(M.rz_zero_fill("WR"))

    def test_week_rows_reads_the_switch(self):
        # The rows' rz and gl go through touch_window_mean with the position's switch (review, 15 Dec 2026):
        # unwiring it (False, or the old _window_mean) would leave every row on the old reading silently.
        import inspect
        src = inspect.getsource(M.week_rows)
        for key in ("rz", "gl"):
            self.assertIn(f'"{key}": touch_window_mean(U.pbp, "{key}", gsis, win, rz_zero_fill(pos))', src)
        self.assertNotIn('U.pbp[s]["rz"]', src)
        self.assertNotIn('U.pbp[s]["gl"]', src)


class Inside10Share(unittest.TestCase):
    """His share of his team's work inside the 10 (matrix.inside10_share, own_model.RZ10_POS;
    reports/research_rz_weight.md). Wired off: no row field, no model input."""

    def setUp(self):
        self.win = [{"season": 2026, "week": w, "team": "CIN"} for w in (9, 8, 7, 6)]
        pub = {"proe": {f"CIN|{w}": [0.1, 20] for w in (6, 7, 8, 9)}, "team_rz": {}}
        self.pbp = {2026: {**pub, "c10": {"p1|9": 3, "p1|7": 1, "p2|8": 2}, "t10": {"w1|9": 2, "p1|9": 1},
                           "team_c10": {"CIN|9": 4, "CIN|8": 2, "CIN|7": 2}, "team_t10": {"CIN|9": 4, "CIN|6": 1}}}

    def test_share_is_his_sum_over_his_teams(self):
        # 4 of the team's 8 carries inside the 10; Week 8 (none of his) and Week 6 (none at all) count against him
        self.assertAlmostEqual(M.inside10_share(self.pbp, "RB", "p1", self.win), 4 / 8)
        self.assertAlmostEqual(M.inside10_share(self.pbp, "RB", "p2", self.win), 2 / 8)
        self.assertEqual(M.inside10_share(self.pbp, "RB", "nobody", self.win), 0.0)

    def test_receivers_read_targets_and_backs_read_carries(self):
        self.assertAlmostEqual(M.inside10_share(self.pbp, "WR", "w1", self.win), 2 / 5)
        self.assertAlmostEqual(M.inside10_share(self.pbp, "TE", "w1", self.win), 2 / 5)
        self.assertAlmostEqual(M.inside10_share(self.pbp, "WR", "p1", self.win), 1 / 5)
        self.assertIsNone(M.inside10_share(self.pbp, "QB", "p1", self.win))

    def test_unpublished_or_old_aggregates_are_unknown_not_zero(self):
        pbp = {2026: dict(self.pbp[2026], proe={f"CIN|{w}": [0.1, 20] for w in (6, 7, 8)})}   # Week 9 not out
        self.assertAlmostEqual(M.inside10_share(pbp, "RB", "p1", self.win), 1 / 4)
        old = {2026: {k: v for k, v in self.pbp[2026].items() if k not in ("c10", "team_c10")}}
        self.assertIsNone(M.inside10_share(old, "RB", "p1", self.win))       # a cache from before the keys
        self.assertIsNone(M.inside10_share({}, "RB", "p1", self.win))
        none = {2026: dict(self.pbp[2026], team_c10={}, c10={})}
        self.assertEqual(M.inside10_share(none, "RB", "p1", self.win), 0.0)  # known games, no carry inside the 10

    def test_a_missed_game_is_not_in_the_window(self):
        win = [g for g in self.win if g["week"] != 8]
        self.assertAlmostEqual(M.inside10_share(self.pbp, "RB", "p1", win), 4 / 6)

    def test_the_play_rule(self):
        import features as F
        self.assertEqual(F.inside10(10, "r1", "NA"), ("t10", "r1"))
        self.assertEqual(F.inside10(3, "", "b1"), ("c10", "b1"))
        self.assertEqual(F.inside10(3, "r1", "b1"), ("t10", "r1"))      # a pass play credits the receiver
        self.assertIsNone(F.inside10(11, "r1", "b1"))
        self.assertIsNone(F.inside10(5, "NA", ""))
        self.assertIsNone(F.inside10(None, "r1", "b1"))

    def test_switch_is_off_and_changes_nothing(self):
        # Off until the owner says otherwise: no position listed, the input in no model, no row field.
        import own_model
        self.assertEqual(own_model.RZ10_POS, ())
        self.assertEqual(M.rz10_pos(), ())
        for pos, names in own_model.FEATURES.items():
            self.assertNotIn(own_model.RZ10, names, pos)
        self.assertEqual(own_model.rz10_features(own_model.FEATURES), own_model.FEATURES)

    def test_switch_on_adds_the_input_only_where_listed(self):
        import own_model
        on = own_model.rz10_features(own_model.FEATURES, on=("RB", "TE"))
        self.assertEqual(on["RB"], list(own_model.FEATURES["RB"]) + ["rz10"])
        self.assertEqual(on["TE"][-1], "rz10")
        self.assertEqual(on["WR"], own_model.FEATURES["WR"])             # WR tested worse: never by default
        self.assertEqual(own_model.rz10_features(on, on=("RB", "TE")), on)   # not added twice
        self.assertEqual(own_model.value({"rz10": 0.4}, "rz10"), 0.4)
        self.assertEqual(own_model.value({}, "rz10"), 0.0)


if __name__ == "__main__":
    unittest.main()
