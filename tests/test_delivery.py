"""scripts/delivery.py: the delivery factor's table and its rules (offline, stdlib; the research
script's own checks run only where numpy is installed). Not wired into the board."""
import os
import re
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

import delivery as DL  # noqa: E402
import stats as ST  # noqa: E402


def cells(scale_2023: float = 1.0, scale_2022: float = 1.0):
    """(season, position, horizon, state, published, scored): later seasons deliver less."""
    out = []
    for season, d in ((2020, 0.9), (2021, 0.9), (2022, 0.9 * scale_2022), (2023, 0.6 * scale_2023), (2024, 0.5)):
        for pos in DL.POSITIONS:
            for h in DL.HORIZONS:
                for st in DL.STATES:
                    k = 0.8 if st == "returner" else 1.0
                    out.append((season, pos, h, st, 5000.0, 5000.0 * d * k * (1 - 0.02 * h)))
    return out


class Factor(unittest.TestCase):
    def test_current_week_is_one(self):
        for pos in DL.POSITIONS:
            for st in (None, *DL.STATES):
                self.assertEqual(DL.cell(pos, 0, st), 1.0)
                self.assertEqual(DL.cell(pos, -1, st), 1.0)
        self.assertEqual(DL.cell("RB", None), 1.0)

    def test_table_shape(self):
        t = DL.TABLE
        self.assertEqual(sorted(t["pooled"]), list(DL.HORIZONS))
        for pos in DL.POSITIONS:
            self.assertIn(pos, t, "the fitted table is missing (research_delivery.py params)")
            self.assertEqual(sorted(t[pos]), list(DL.HORIZONS))
            for h in DL.HORIZONS:
                self.assertEqual(set(t[pos][h]), {"all", *DL.STATES})
                for v in t[pos][h].values():
                    self.assertIs(type(v), float)
                    self.assertTrue(0.5 < v <= 1.05, (pos, h, v))
        pooled = [t["pooled"][h] for h in DL.HORIZONS]
        self.assertEqual(pooled, sorted(pooled, reverse=True), "further ahead never delivers more, pooled")
        self.assertLess(pooled[0], 1.0)
        # a defence never misses a game; a quarterback does
        self.assertGreater(DL.cell("DEF", 5), DL.cell("QB", 5))

    def test_lookup_fallbacks(self):
        self.assertEqual(DL.cell("RB", 9, "starter"), DL.cell("RB", 5, "starter"))
        self.assertEqual(DL.cell("RB", 2, "no such state"), DL.TABLE["RB"][2]["all"])
        self.assertEqual(DL.cell("RB", 2), DL.TABLE["RB"][2]["all"])
        self.assertEqual(DL.cell("P", 2), 1.0)
        self.assertEqual(DL.cell("RB", 3, "returner", {"pooled": {}}), 1.0)
        str_keys = {"RB": {"2": {"all": 0.8, "starter": 0.9}}}
        self.assertEqual(DL.cell("RB", 2, "starter", str_keys), 0.9)

    def test_states(self):
        self.assertEqual(DL.state_of("Questionable", True, True), "returner")
        self.assertEqual(DL.state_of("Questionable", False, True), "questionable")
        self.assertEqual(DL.state_of(None, False, True), "starter")
        self.assertEqual(DL.state_of(None, False, False), "backup")
        self.assertTrue(DL.starter("RB", 0.5) and not DL.starter("RB", 0.49) and not DL.starter("WR", None))
        self.assertTrue(DL.starter("QB", None, 1.0) and not DL.starter("QB", 0.9, 0.0))
        self.assertTrue(DL.starter("K") and DL.starter("DEF"))


class Fit(unittest.TestCase):
    def test_point_in_time(self):
        a = DL.fit(cells(), before=2023)
        self.assertEqual(a, DL.fit(cells(scale_2023=0.1), before=2023), "2023 and later must not enter")
        self.assertNotEqual(a, DL.fit(cells(scale_2022=0.5), before=2023), "2022 must enter")
        self.assertNotEqual(a, DL.fit(cells()), "every season: the later seasons enter")
        self.assertAlmostEqual(a["pooled"][1], 0.9 * 0.98 * (3 + 0.8) / 4)
        self.assertEqual(DL.fit(cells(), before=2020)["pooled"], {h: 1.0 for h in DL.HORIZONS})
        self.assertEqual(DL.cell("WR", 3, "returner", DL.fit(cells(), before=2020)), 1.0)

    def test_shrinkage(self):
        big = [(2021, "RB", 1, "starter", 1e7, 0.9e7), (2021, "RB", 1, "returner", 1e7, 0.5e7)]
        t = DL.fit(big)
        self.assertAlmostEqual(t["RB"][1]["starter"], 0.9, 2)
        self.assertAlmostEqual(t["RB"][1]["returner"], 0.5, 2)
        small = [(2021, "RB", 1, "starter", 1e7, 0.9e7), (2021, "RB", 1, "returner", 30.0, 0.0)]
        t = DL.fit(small)
        self.assertAlmostEqual(t["RB"][1]["returner"], t["RB"][1]["all"], delta=0.01)   # 30 points: 1%
        self.assertEqual(t["RB"][1]["questionable"], t["RB"][1]["all"])            # an empty cell is its parent
        self.assertEqual(t["WR"][1]["all"], t["pooled"][1])                         # an empty position too
        self.assertEqual(t["RB"][2]["all"], 1.0)                                    # a horizon nobody has
        # no player-specific terms: the fit reads sums only, so splitting a cell changes nothing
        halves = [(2021, "RB", 1, "starter", 0.5e7, 0.5e7), (2021, "RB", 1, "starter", 0.5e7, 0.4e7),
                  (2021, "RB", 1, "returner", 30.0, 0.0)]
        self.assertAlmostEqual(DL.fit(halves)["RB"][1]["starter"], t["RB"][1]["starter"])


class Control(unittest.TestCase):
    """The test's shape: level x d against level on identical rows, clustered by team-game."""

    def rows(self):
        out = []                                   # (level, scored, team-game)
        for g in range(40):
            for k in range(5):
                out.append((10.0 + k, 0.0 if (g + k) % 6 == 0 else 11.5 + k - (g % 3), f"g{g}"))
        return out

    def compare(self, table, squared):
        rs = self.rows()
        a = [lv - y for lv, y, _ in rs]
        b = [lv * DL.cell("RB", 3, "starter", table) - y for lv, y, _ in rs]
        return ST.paired_diff(a, b, [c for _, _, c in rs], squared)

    def test_control_is_zero(self):
        ones = DL.fit([])
        self.assertEqual(DL.cell("RB", 3, "starter", ones), 1.0)
        for sq in (False, True):
            d = self.compare(ones, sq)
            self.assertEqual((d["mean"], d["se"], d["z"]), (0.0, 0.0, 0.0))

    def test_a_fitted_factor_gains_when_games_are_missed(self):
        rs = self.rows()
        t = DL.fit([(2021, "RB", 3, "starter", lv, y) for lv, y, _ in rs], prior=0.0)
        self.assertLess(t["RB"][3]["starter"], 1.0)
        self.assertGreater(self.compare(t, True)["mean"], 0.0)


class Research(unittest.TestCase):
    """research_delivery.py (numpy): each season's factor comes from the seasons before it."""

    def setUp(self):
        try:
            import numpy  # noqa: F401
            import research_delivery as RD
        except ImportError as e:
            self.skipTest(f"numpy offline only: {e}")
        self.RD = RD

    def rows(self, drop_2022=0.0):
        out = []
        for s in (2020, 2021, 2022):
            for i in range(40):
                miss = (i % 4 == 0) if s < 2022 else (i % 2 == 0)
                played = [1, 1, 0 if miss else 1, 1]
                pts = 10.0 - (drop_2022 if s == 2022 else 0.0)
                out.append({"s": s, "w0": 3, "pos": "RB", "key": f"p{i}", "team": f"T{i % 8}", "weeks": [3, 4, 5, 6],
                            "L": 10.0, "N": 10.0, "neutral": 10.0, "act": [pts * p for p in played], "played": played,
                            "p_play": 1.0, "snap4": 0.7, "back": 1.0 if i == 1 else 0.0,
                            "listed": "Out" if i == 2 else None})
        return out

    def test_cells_and_point_in_time(self):
        RD = self.RD
        c = RD.Cells(self.rows())
        self.assertEqual(float(c.pub[(c.h == 2)][0]), 10.0)
        self.assertFalse(c.elig[c.absent].any(), "a player priced by an absence rule is not in the fit")
        self.assertTrue(c.ret[(c.rid == 1)].all())
        f = RD.factors(c, prior=0.0)
        self.assertTrue((f["control"] == 1.0).all())
        self.assertTrue((f["state"][c.h == 0] == 1.0).all(), "the current week is never scaled")
        m21, m22 = (c.s == 2021) & (c.h == 2) & c.elig, (c.s == 2022) & (c.h == 2) & c.elig
        self.assertTrue((f["pos"][m21] == f["pos"][m21][0]).all())
        g = RD.factors(RD.Cells(self.rows(drop_2022=5.0)), prior=0.0)
        self.assertEqual(f["pos"][m22].tolist(), g["pos"][m22].tolist(), "2022's factor must not read 2022")
        self.assertLess(f["pos"][m22][0], 1.0)
        self.assertLess(RD.fit_table(c, None, 0.0)["RB"][2]["all"], RD.fit_table(c, 2022, 0.0)["RB"][2]["all"])


if __name__ == "__main__":
    unittest.main()


# ---------------------------------------------------------------------------
# Wired (2 Dec 2026): the pooled factor on every healthy card's later weeks, in ONE place
# (waivers.priced_ros -> waivers.delivered -> delivery.deliver). Offline, synthetic.
# ---------------------------------------------------------------------------
import copy  # noqa: E402
import json  # noqa: E402
import pathlib  # noqa: E402

import coming as CM  # noqa: E402
import future as FU  # noqa: E402
import waivers as WV  # noqa: E402
from model import Ctx  # noqa: E402

WK = 12
POOLED = {1: 0.919, 2: 0.896, 3: 0.875, 4: 0.854, 5: 0.847}


def ros_of(weekly):
    return {**Ctx.ros(None, weekly), "weekly": dict(weekly)}


def healthy():
    return ros_of({12: 10.0, 13: 10.0, 14: None, 15: 10.0, 16: 10.0, 17: 10.0})


class Served(unittest.TestCase):
    def test_pooled_for_every_served_position_whatever_the_cells_say(self):
        for pos in ("QB", "RB", "WR", "TE", "K"):
            for h, d in POOLED.items():
                self.assertEqual(DL.delivery(pos, h), d, (pos, h))
            self.assertEqual(DL.delivery(pos, 9), POOLED[5])
            self.assertEqual(DL.delivery(pos, 0), 1.0)
        self.assertEqual(DL.TABLE["pooled"], POOLED)

    def test_a_defence_counts_in_full(self):
        for h in range(0, 8):
            self.assertEqual(DL.delivery("DEF", h), 1.0)
        self.assertEqual(DL.delivery(None, 3), 1.0)


class OnePlace(unittest.TestCase):
    def test_a_healthy_cards_later_weeks_are_scaled_once(self):
        r = healthy()
        d = WV.delivered(None, r, "WR", WK)
        self.assertEqual(d["weekly"], {12: 10.0, 13: 9.19, 14: None, 15: 8.75, 16: 8.54, 17: 8.47})
        self.assertEqual(d["weekly_if_plays"], r["weekly"])
        self.assertEqual(d["delivery"], {13: 0.919, 14: 0.896, 15: 0.875, 16: 0.854, 17: 0.847})
        self.assertIs(WV.delivered(None, d, "WR", WK), d, "never twice")
        self.assertIs(DL.deliver(d, "WR", WK, lambda w: Ctx.ros(None, w)), d, "never twice")
        self.assertEqual(d["byes"], [14])

    def test_this_week_is_unscaled(self):
        d = WV.delivered(None, healthy(), "RB", WK)
        self.assertEqual(d["weekly"][WK], d["weekly_if_plays"][WK])
        self.assertNotIn(WK, d["delivery"])

    def test_value_and_playoff_avg_are_the_delivered_weeks(self):
        r = healthy()
        d = WV.delivered(None, r, "TE", WK)
        s = Ctx.ros(None, d["weekly"])
        self.assertEqual((d["value"], d["playoff_avg"]), (s["value"], s["playoff_avg"]))
        self.assertLess(d["value"], r["value"])
        self.assertEqual(d["playoff_avg"], round((8.75 + 8.54 + 8.47) / 3, 1))
        self.assertEqual(d["value_if_plays"], r["value"])

    def test_a_defence_is_unscaled(self):
        r = healthy()
        self.assertIs(WV.delivered(None, r, "DEF", WK), r)

    def test_a_card_priced_by_an_absence_rule_is_never_scaled(self):
        base = healthy()
        for extra in ({"p_back": {13: 0.28, 15: 0.6}, "absence_rule": {"source": "own_curve", "note": "x"}},
                      {"p_back": {13: 0.28}, "absent": "Out", "absence_rule": {"source": "status_curve", "note": "x"}},
                      {"absent": "IR"}, {"before_returns": 9.0},
                      {"p_back": {13: 0.4}, "absence_rule": {"source": "teammate_return", "note": "x"}}):
            r = {**base, **extra}
            self.assertIs(WV.delivered(None, r, "WR", WK), r, extra)
            self.assertNotIn("delivery", r)

    def test_a_healthy_fill_in_repriced_for_a_teammates_return_is_delivered(self):
        before = healthy()
        mate = {**ros_of({12: 10.0, 13: 8.0, 14: None, 15: 6.0, 16: 6.0, 17: 6.0}), "before_returns": before["value"],
                "absence_rule": {"source": "teammate_return", "note": "x"}}
        d = WV.delivered(None, mate, "RB", WK, before)
        self.assertEqual(d["weekly"][13], round(8.0 * 0.919, 2))
        self.assertEqual(d["before_returns"], WV.delivered(None, before, "RB", WK)["value"])
        self.assertNotIn("p_back", d)

    def test_priced_ros_is_the_one_place_and_keeps_the_curve(self):
        """priced_ros = the absence rule, then delivery: a healthy player is delivered, a player the
        rule priced comes back exactly as the rule left him."""
        r = healthy()
        with mock.patch.object(WV, "absence_ros", side_effect=lambda ctx, ret, pid, sp, ros, *a: ros):
            d = WV.priced_ros(None, None, "7", {"position": "WR"}, r, WK)
            self.assertEqual(d["weekly"][13], 9.19)
            self.assertIs(WV.priced_ros(None, None, "7", {"position": "WR"}, d, WK), d)
            self.assertIs(WV.priced_ros(None, None, "SEA", {}, r, WK), r, "a DEF by id")
        out = {**r, "p_back": {13: 0.28}, "absence_rule": {"source": "status_curve", "note": "x"}, "before_returns": 9.0}
        with mock.patch.object(WV, "absence_ros", return_value=out):
            self.assertIs(WV.priced_ros(None, None, "7", {"position": "WR"}, r, WK), out)
            # A delivered card never goes back through the absence rule (the curve on delivered weeks).
            self.assertIs(WV.priced_ros(None, None, "7", {"position": "WR"}, d, WK), d)

    def test_bids_never_put_the_status_curve_on_delivered_weeks(self):
        """lineup_entry: a ruled-out player whose card no rule priced gets the curve by status on his
        if-plays weeks (the curve or the factor, never both)."""
        d = WV.delivered(None, healthy(), "WR", WK)
        card = lambda ros: {"id": "7", "pos": "WR", "team": "AAA", "exp_pts": 0.0, "ros": ros,  # noqa: E731
                            "injury": {"status": "Out"}}
        self.assertEqual(WV.lineup_entry(card(d), WK, {}), WV.lineup_entry(card(healthy()), WK, {}))

    def test_the_simulation_counts_missed_games_once(self):
        """ONE table: bid_value's hazard is 1 - delivery(), and everything fed to it is "if he plays"
        (my roster, the candidate), so a 10-point back simulates to about 10 x delivery, not its square."""
        import bid_value as BV
        for pos in ("QB", "RB", "WR", "TE", "K", "DEF"):
            for k in range(0, 8):
                self.assertAlmostEqual(BV._hazard(pos, k), 1.0 - DL.delivery(pos, k), 12, (pos, k))
        self.assertEqual(BV._hazard("DEF", 3), 0.0)
        d = WV.delivered(None, healthy(), "RB", WK)
        ok = {"id": "7", "pos": "RB", "team": "AAA", "exp_pts": 10.0, "ros": d, "injury": {}}
        self.assertEqual(WV.lineup_entry(ok, WK, {})["weekly"][13], 10.0, "my roster: if he plays")
        self.assertEqual(WV.sim_weeks(d), d["weekly_if_plays"])
        self.assertEqual(WV.cand_entry("7", "RB", 10.0, WV.sim_weeks(d), WK)["weekly"][16], 10.0, "the candidate too")
        curve = {**healthy(), "weekly": {12: 0.0, 13: 2.8, 14: None, 15: 6.0, 16: 7.8, 17: 8.0}, "p_back": {13: 0.28}}
        self.assertEqual(WV.sim_weeks(curve), curve["weekly"], "absence-priced: as priced")
        # the simulated mean of a later week: draws of if-plays x (0 with chance hazard)
        import random
        rng = random.Random(3)
        for k in (1, 4):
            sim = sum(0.0 if rng.random() < BV._hazard("RB", k) else 10.0 for _ in range(20000)) / 20000
            self.assertAlmostEqual(sim / (10.0 * DL.delivery("RB", k)), 1.0, delta=0.03)

    def test_the_usage_weeks_go_through_the_same_function(self):
        """Second look: our usage model's weeks are priced as a card (delivered when healthy), so
        "usage" and the drop are on one basis."""
        from types import SimpleNamespace
        raw = healthy()
        ctx = SimpleNamespace(skill_ros=lambda prof, wk, k: raw)
        with mock.patch.object(WV, "absence_ros", side_effect=lambda ctx, ret, pid, sp, ros, *a: ros), \
                mock.patch.object(WV, "injury_of", return_value=(None, None)):
            u = WV.usage_priced(ctx, None, None, "7", {"position": "WR"}, {}, WK)
        self.assertEqual(u["value"], WV.delivered(None, raw, "WR", WK)["value"])
        self.assertIn("delivery", u)

    def test_a_free_agent_target_comes_back_delivered(self):
        from types import SimpleNamespace
        ctx = SimpleNamespace(ros_live=lambda pid, sp, wk: healthy())
        with mock.patch.object(WV, "absence_ros", side_effect=lambda ctx, ret, pid, sp, ros, *a: ros), \
                mock.patch.object(WV, "injury_of", return_value=(None, None)):
            r = WV.ros_priced(ctx, SimpleNamespace(week=WK), "20", {"position": "RB"})
        self.assertEqual(r["weekly"][13], 9.19)
        self.assertEqual(r["weekly_if_plays"][13], 10.0)


def _card(pid, pos, slot, ros):
    return {"id": pid, "name": "P " + pid, "pos": pos, "slot": slot, "team": "T" + pid, "ros": ros, "injury": {}}


def _future_board(deliver):
    lv = {"qb": ("QB", "QB", 18.0), "rb1": ("RB", "RB", 13.0), "wr1": ("WR", "WR", 14.0), "wr2": ("WR", "WR", 12.0),
          "te1": ("TE", "TE", 9.19), "te2": ("TE", "BN", 9.3), "fx1": ("RB", "FLEX", 11.0), "fx2": ("WR", "FLEX", 10.9),
          "bn1": ("WR", "BN", 10.8), "k": ("K", "K", 8.0), "def": ("DEF", "DEF", 7.6), "def2": ("DEF", "BN", 7.5)}
    players = []
    for pid, (pos, slot, v) in lv.items():
        r = ros_of({w: v for w in range(WK, 18)})
        players.append(_card(pid, pos, slot, WV.delivered(None, r, pos, WK) if deliver else r))
    lineup = [{"slot": p["slot"], "player_id": p["id"]} for p in players if p["slot"] != "BN"]
    return {"week": WK, "players": players, "lineup": lineup}


class Display(unittest.TestCase):
    def test_a_healthy_player_never_reads_as_absent_or_in_doubt(self):
        d = WV.delivered(None, healthy(), "WR", WK)
        self.assertFalse(set(d) & (set(WV.PRICED_KEYS) - {"before_returns"}))
        self.assertNotIn("before_returns", d)
        p = _card("7", "WR", "WR", d)
        for b in (p, json.loads(json.dumps(p))):
            for w in (13, 15, 16, 17):
                self.assertIsNone(CM.week_absence(b, w))
                self.assertEqual(FU.week_projection(b, w, {}), (10.0, None), "if he plays, no reason")
        self.assertIsNone(WV.card_flag(d))

    def test_future_lineups_equal_todays_for_healthy_players(self):
        """Numbers and lineup: the delivered board's Future lineups are the undelivered board's.
        (te2 9.3 beats te1 9.19 if he plays; a K at 8.0 x 0.92 would fall under... nothing moves.)"""
        a, b = FU.future_block(_future_board(False)), FU.future_block(_future_board(True))
        self.assertEqual(a, b)
        self.assertEqual(a, FU.future_block(json.loads(json.dumps(_future_board(True)))))
        self.assertTrue(a["weeks"])

    def test_the_playoff_schedule_suggestion_reads_if_plays_weeks(self):
        """The factor falls with the horizon: read delivered, every flat player's playoffs would "hurt"."""
        import suggestions as SG

        def sched(deliver):
            b = _future_board(False)
            b["byes"] = {"rows": [{}]}
            for p in b["players"]:
                w = dict(p["ros"]["weekly"])
                w.update({15: 16.0, 16: 16.0, 17: 16.0} if p["id"] == "rb1" else {15: 11.0, 16: 11.0, 17: 11.0} if p["id"] == "wr1" else {})
                p["ros"] = WV.delivered(None, ros_of(w), p["pos"], WK) if deliver else ros_of(w)
            return SG.byes_playoffs(b)
        self.assertEqual(sched(True), sched(False))
        self.assertEqual(len(sched(True)), 2)

    def test_the_engines_delivered_weeks_fall_back_to_if_plays(self):
        p = _card("9", "RB", "RB", None)
        eng = {"weeks": [12, 13, 14], "players": {"9": {"p": "RB", "w": [10.0, 9.19, 8.96], "d": 1}}}
        self.assertAlmostEqual(FU.week_projection(p, 13, eng)[0], 10.0, 2)
        self.assertAlmostEqual(FU.week_projection(p, 14, eng)[0], 10.0, 2)
        eng["players"]["9"].pop("d")       # priced for an absence: the engine's number as it is
        self.assertEqual(FU.week_projection(p, 13, eng)[0], 9.19)

    def test_the_tiles_are_if_he_plays_and_equal_the_weeks_shown(self):
        """A card's Rest of season and Playoff avg tiles read the if-plays numbers: the playoff tile is
        the mean of the Weeks 15-17 numbers Future lineups shows; the delivered value is the 12px line."""
        w = {12: 16.0, 13: 16.2, 14: None, 15: 16.6, 16: 16.8, 17: 17.4}
        p = _card("qb", "QB", "QB", WV.delivered(None, ros_of(w), "QB", WK))
        shown = [FU.week_projection(p, wk, {})[0] for wk in (15, 16, 17)]
        self.assertEqual(p["ros"]["playoff_avg_if_plays"], round(sum(shown) / 3, 1))
        self.assertEqual(p["ros"]["value_if_plays"], ros_of(w)["value"])
        self.assertLess(p["ros"]["playoff_avg"], p["ros"]["playoff_avg_if_plays"])
        html = (pathlib.Path(__file__).resolve().parent.parent / "index.html").read_text()
        # One helper reads the if-plays number for every shown rest-of-season number (rosOf; one source,
        # owner 28 Dec 2026); the tiles call it.
        self.assertIn('const rosOf = (r, k = "value") => r ? (r[k + "_if_plays"] ?? r[k]) : undefined;', html)
        self.assertIn('n1(rosOf(p.ros)), "Rest of season/wk"', html)
        self.assertIn('n1(rosOf(p.ros, "playoff_avg")), "Playoff avg"', html)
        self.assertNotIn("counting missed games", html)   # dropped from the card (owner, 4 Dec 2026)

    def test_the_page_says_so_once(self):
        html = (pathlib.Path(__file__).resolve().parent.parent / "index.html").read_text()
        self.assertEqual(html.count("Later weeks count 92% next week falling to 85% five weeks out"), 1)


# ---- Free agents' rest of season shows if-plays, from one field (one_source_followup, W1) --------------------
# Owner, 28 Dec 2026: "Is should be pulled from one source, should it not? Keep it simple stupid". Every free-agent
# row with a per-week rest of season carries ros_if_plays (playoff_avg_if_plays where it prints one), made by ONE
# helper (delivery.shown, waivers.shown_ros) on the same card waivers.priced_ros / delivered returned for him: the
# card's value_if_plays, else its value, the page's rosOf rule. Delivered fields and every decision stay as they were.

NEW_KEYS = ("ros_if_plays", "usage_ros_if_plays", "blended_ros_if_plays")


def _strip_new(o):
    """The board without this change's keys (playoff_avg_if_plays only beside a row's ros_if_plays)."""
    if isinstance(o, dict):
        row = "ros_if_plays" in o
        return {k: _strip_new(v) for k, v in o.items()
                if k not in NEW_KEYS and not (row and k == "playoff_avg_if_plays")}
    if isinstance(o, list):
        return [_strip_new(v) for v in o]
    if isinstance(o, str) and _WORDS.search(o):
        return re.sub(r"\d+\.\d", "#", o)   # words that print a shown per-week number (waivers.shown_wk)
    return o


_WORDS = re.compile(r"a week|/wk")


class FreeAgentRows(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tests import test_waivers_qb as Q
        cls.Q = Q
        Q.setUpModule()
        cls.calls = []
        real = WV.shown_ros

        def spy(card, key="value"):
            v = real(card, key)
            cls.calls.append((card, key, v))
            return v
        with mock.patch.object(WV, "shown_ros", spy):
            cls.b = Q.board(full=True)

    @classmethod
    def tearDownClass(cls):
        td = getattr(cls.Q, "tearDownModule", None)
        if td:
            td()

    def rows(self, b):
        """{row type: [rows]} for every free-agent row the fixture board prints a rest of season on."""
        w = b["waivers"]
        out = {"target": w["targets"], "target drop": [t["drop"] for t in w["targets"]],
               "K pivot": w["kicker"]["pivot"], "DEF pivot": w["defense"]["pivot"],
               "K stream": w["kicker"]["stream"], "DEF stream": w["defense"]["stream"],
               "K yours": [w["kicker"]["mine"]], "DEF yours": [w["defense"]["mine"]],
               "gamble": w["spikes"], "plan step": [s for s in w["plan"]["steps"] if "ros" in s],
               "drop candidate": w["drop_candidates"]}
        return out

    def check(self, b):
        rows = self.rows(b)
        for kind, rs in rows.items():
            self.assertTrue(rs, f"the fixture has no {kind} row")
            for r in rs:
                self.assertIn("ros_if_plays", r, f"{kind} {r.get('name')} has no if-plays twin")
        # The kicker's twin is his card's if-plays (above the delivered card value); DEF has no twin.
        k, d = rows["K pivot"][0], rows["DEF pivot"][0]
        self.assertGreater(k["ros_if_plays"], k["ros"], "a free-agent kicker shows his delivered number")
        self.assertGreater(k["playoff_avg_if_plays"], k["playoff_avg"])
        self.assertEqual((d["ros_if_plays"], d["playoff_avg_if_plays"]), (d["ros"], d["playoff_avg"]))
        t = rows["target"][0]
        self.assertGreater(t["ros_if_plays"], t["ros"], "a healthy free-agent WR shows his delivered number")
        self.assertGreater(rows["gamble"][0]["ros_if_plays"], rows["gamble"][0]["ros"])
        my = rows["K yours"][0]
        self.assertGreater(my["ros_if_plays"], my["ros"])
        # Plan steps carry their row's twin; Yours equals the lineup row's players[].ros.value_if_plays.
        by = {p["id"]: p for p in b["players"]}
        self.assertEqual(my["ros_if_plays"], by[my["id"]]["ros"]["value_if_plays"])
        for dc in rows["drop candidate"]:
            self.assertEqual(dc["ros_if_plays"], DL.shown(by[dc["player_id"]]["ros"]))

    def test_every_free_agent_row_type_carries_the_twin_from_his_card(self):
        self.check(self.b)
        # Each twin is the helper on a delivered (or priced) card: value_if_plays where the card has one.
        delivered = [(c, k, v) for c, k, v in self.calls if c and "delivery" in c]
        self.assertTrue(delivered)
        for c, k, v in delivered:
            self.assertEqual(v, c[k + "_if_plays"])
        t = self.b["waivers"]["targets"][0]
        self.assertIn(t["ros_if_plays"], [v for c, k, v in delivered if k == "value"])
        self.assertIn(t["playoff_avg_if_plays"], [v for c, k, v in delivered if k == "playoff_avg"])

    def test_break_the_helper_returns_the_delivered_value(self):
        """Deliberate break: the helper reading the delivered key fails the row check."""
        with mock.patch.object(WV, "shown_ros", lambda c, k="value": c and c.get(k)):
            b = self.Q.board(full=True)
        with self.assertRaises(AssertionError):
            self.check(b)
        # ... and every key that existed before the change is the same either way (no decision moves).
        self.assertEqual(json.dumps(_strip_new(b), sort_keys=True, default=str),
                         json.dumps(_strip_new(self.b), sort_keys=True, default=str))

    # ---- the words beside the tiles (K/DEF switch, second choice, free add, second look) ----
    MAIN = "2026-12-16T15:06:00Z"
    TM = {"daily": True, "runs_utc": [MAIN], "next_run_utc": MAIN, "next_main_run_utc": MAIN}
    MARKET = {"uncontested": {"n": 5, "median": 2, "max": 5}, "contested": {"n": 5, "median": 8, "p75": 11, "max": 29}}

    @staticmethod
    def cand(pid, name, ros, shown, suggested=3):
        return {"player_id": pid, "name": name, "team": pid, "this_week": 11.0, "ros": ros, "my_ros": 8.0,
                "ros_if_plays": shown, "playoff_avg": ros, "playoff_avg_if_plays": shown,
                "availability": {"status": "waivers"}, "ros_from_week": 14,
                "importance_pivot": {"value_dollars": 3.0, "suggested": suggested, "why": "x"}}

    def plan_whys(self):
        kd = {"mine": {"id": "TB", "name": "Buccaneers", "this_week": 7.0, "ros": 8.0, "ros_if_plays": 8.6,
                       "playoff_avg": 8.0}, "stream": [],
              "pivot": [self.cand("KC", "Chiefs", 10.5, 11.4, 4), self.cand("HOU", "Texans", 9.5, 10.3)],
              "advice": [{"kind": "pivot", "player_id": "KC"}]}
        p = WV.claim_plan(kd, "DEF", self.MARKET, 100, [], set(), [], "Wed", faab=100, tm=self.TM)
        self.assertEqual(len(p["steps"]), 2)
        return p["steps"]

    def test_words_print_the_tiles_number(self):
        """A K/DEF switch's why and its second choice print the number his tile shows, mine likewise
        (owner, 28 Dec 2026: "Same data displaying differently depending on location is inexcusable");
        the gain keeps reading the delivered weeks."""
        first, second = self.plan_whys()
        self.assertIn("Rest of season 11.4 a week vs 8.6 for Buccaneers", first["why"])
        self.assertIn("Second choice: 10.3 a week vs 8.6 for Buccaneers.", second["why"])
        self.assertEqual((first["gain_ros"], second["gain_ros"]), (2.5, 1.5))
        self.assertEqual(WV.shown_wk({"ros": 4.0, "ros_if_plays": 5.0}), 5.0)
        self.assertEqual(WV.shown_wk({"ros": 4.0}), 4.0)                    # an older row: its own number
        self.assertEqual(WV.shown_wk(None, default=1.0), 1.0)
        self.assertEqual(WV.vs_words(11.72, 10.1, "Tucker"), "11.7 a week vs 10.1 for Tucker")
        self.assertEqual(WV.vs_words(9.0, 9.4, "Tucker"), "more a week than Tucker")   # numbers give way
        # No line of words formats a delivered per-week field directly.
        src = (pathlib.Path(__file__).resolve().parent.parent / "scripts" / "waivers.py").read_text()
        for old in ("{pivot['ros']:.1f} a week", "{fa['ros']:.1f} a week", "{c['ros']:.1f} a week",
                    "{c['ros']:.1f} vs", "blended {ros['value']:.1f}/wk", "Usage model {usage:.1f}/wk"):
            self.assertNotIn(old, src)

    def test_break_the_words_read_the_delivered_number(self):
        with mock.patch.object(WV, "shown_wk", lambda r, key="ros", default=None: (r or {}).get(key, default)):
            first, second = self.plan_whys()
        self.assertIn("10.5 a week vs 8.0", first["why"])
        with self.assertRaises(AssertionError):
            self.assertIn("11.4 a week vs 8.6", first["why"])

    def test_the_helper_is_the_pages_rule(self):
        self.assertIsNone(DL.shown(None))
        self.assertEqual(DL.shown({"value": 4.0, "value_if_plays": 5.0}), 5.0)
        self.assertEqual(DL.shown({"value": 4.0, "value_if_plays": None}), 4.0)    # rosOf's ??: null falls back
        self.assertEqual(DL.shown({"playoff_avg": 3.0}, "playoff_avg"), 3.0)        # priced or DEF: own number
        self.assertIs(WV.shown_ros, DL.shown)
        html = (pathlib.Path(__file__).resolve().parent.parent / "index.html").read_text()
        for call in ('[n1(rosOf(x, "ros")), "Rest of season/wk"]', '[n1(rosOf(x, "playoff_avg")), "Playoff avg"]',
                     '<b>${n1(rosOf(x, "ros"))}</b><span>Rest of season/wk</span>',
                     'n1(rosOf(c, "ros")) : n1(rosOf(c, "playoff_avg"))', 'n1(rosOf(x, "usage_ros"))',
                     'n1(rosOf(x, "blended_ros"))', 'n1(rosOf(d, "ros"))}/wk, ', 'ros_if_plays: s.ros_if_plays'):
            self.assertIn(call, html)
