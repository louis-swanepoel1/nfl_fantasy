"""Keeper stashes on Waivers (owner, 7 Dec 2026: "maybe it is worth it to get someone on waivers that
could be kept for 7th round in next year's draft"): waivers.keeper_stash, price_stashes,
last_waiver_run and the suggestion (suggestions.waivers_stash). The keeper rules themselves are in
tests/test_keepers.py (Stash). No network."""
import os
import sys
import unittest
from datetime import datetime, timezone
from types import SimpleNamespace

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
sys.path.insert(0, os.path.dirname(__file__))
import keepers as K  # noqa: E402
import suggestions  # noqa: E402
import waivers  # noqa: E402
from model import LAST_REG_WEEK  # noqa: E402
from test_keepers import PARAMS  # noqa: E402

WK = 14
LATER = range(WK + 1, LAST_REG_WEEK + 1)
SLOTS = ["QB", "RB", "WR", "WR", "TE", "FLEX", "K", "DEF"]


def card(pid, pos, v):
    weekly = {w: v for w in [WK, *LATER]}
    return {"id": pid, "name": pid.upper(), "pos": pos, "ros": {"weekly": weekly, "value": v, "byes": []}}


CARDS = [card("qb", "QB", 18.0), card("rb1", "RB", 14.0), card("rb2", "RB", 12.0), card("wr1", "WR", 13.0),
         card("wr2", "WR", 12.0), card("te", "TE", 10.0), card("wr3", "WR", 11.0), card("wr_bench", "WR", 6.0),
         card("rb_bench", "RB", 9.0), card("k", "K", 8.0), card("def", "DEF", 7.0)]


def kc_for(rows, owned=None):
    return {"params": PARAMS, "teams": 12, "kept": None, "keep": 2, "picks": [], "transactions": [],
            "season_points": {}, "season": 2026, "rows": rows, "owned": owned}


def my_row(pid, rnd, margin, sd=40.0):
    return {"id": pid, "name": pid.upper(), "pos": "WR", "keep_round": rnd, "cost_round": rnd, "keepable": True,
            "margin": margin, "sd_proj": sd, "value": margin, "option": K.option_value(margin, sd),
            "p_worth": K.p_worth(margin, sd)}


_SWITCH_OFF = []


def setUpModule():
    """These tests pin today's mechanics with team_weight.MODE "today" (rule 8's old 1.5 x playoff chance on Weeks
    15-17); the flat mode (owner, 23 Dec 2026: "Flat now, log per-team") is tested in tests/test_team_weight.py."""
    from unittest import mock as _m
    p = _m.patch("team_weight.MODE", "today")
    p.start()
    _SWITCH_OFF.append(p)


def tearDownModule():
    while _SWITCH_OFF:
        _SWITCH_OFF.pop().stop()


class Glue(unittest.TestCase):
    def setUp(self):
        # Free agents: an undrafted WR (a 7th) with 15 games at 12 a game, a K (never), a drafted 1st-rounder.
        self.sps = {"fa_wr": {"position": "WR", "full_name": "Stash Wr", "team": "KC", "birth_date": "2003-01-01"},
                    "fa_k": {"position": "K", "full_name": "Kick Er", "team": "KC"},
                    "fa_r1": {"position": "WR", "full_name": "First Rd", "team": "KC", "birth_date": "2003-01-01"}}
        self.pts = {"fa_wr": {"ppg": 14.0, "games": 12}, "fa_k": {"ppg": 9.0, "games": 12},
                    "fa_r1": {"ppg": 14.0, "games": 12}}
        rosters = [{"roster_id": 11, "players": [c["id"] for c in CARDS], "reserve": []}]
        self.inp = SimpleNamespace(rosters=rosters, roster_id=11, sleeper_players=self.sps, warnings=[],
                                   league={"roster_positions": ["QB", "RB", "WR", "WR", "TE", "FLEX", "K", "DEF",
                                                                "BN", "BN", "BN"]})
        self.kc = kc_for([my_row("wr1", 5, -10.0)])
        self.kc["season_points"] = self.pts
        self.kc["picks"] = [{"player_id": "fa_r1", "round": 1, "roster_id": 3, "is_keeper": False}]
        self.dc = waivers.DropCost(SLOTS, CARDS, WK)
        self.drops = [self.dc.mark({"player_id": c["id"], "name": c["name"], "pos": c["pos"], "ros": c["ros"]["value"],
                                    "starter": False, "keeper_loss": 0.0}) for c in CARDS if c["id"].endswith("bench")]
        self.cands = waivers.drop_candidates_by_cost(self.drops, WK)
        self.ctx = SimpleNamespace()

    def stash(self, dropped=frozenset(), inp=None):
        return waivers.keeper_stash(self.ctx, inp or self.inp, self.kc, self.cands, self.dc, {}, set(dropped),
                                    {"week": LAST_REG_WEEK})

    def test_lists_the_undrafted_free_agent_at_a_7th_never_k_or_a_first_rounder(self):
        out = self.stash()
        ids = [r["id"] for r in out["rows"]]
        self.assertEqual(ids, ["fa_wr"])
        r = out["rows"][0]
        self.assertEqual(r["round"], K.FA_ROUND)
        self.assertTrue(r["line"].startswith("7th-round keeper: "))
        self.assertEqual(out["season"], 2027)

    def test_the_drop_is_the_cheapest_drop_candidate(self):
        out = self.stash()
        self.assertEqual(self.cands[0]["player_id"], "wr_bench")            # never starts: costs 0
        self.assertEqual(out["rows"][0]["drop"]["id"], "wr_bench")
        self.assertEqual(out["rows"][0]["drop"]["ros_cost"], 0.0)
        self.assertEqual(out["rows"][0]["_loss_weeks"], {})

    def test_an_open_roster_spot_needs_no_drop(self):
        inp = SimpleNamespace(**{**vars(self.inp), "league": {"roster_positions": self.inp.league["roster_positions"]
                                                              + ["BN"]}})
        out = self.stash(inp=inp)
        self.assertEqual(out["open_spots"], 1)
        self.assertNotIn("drop", out["rows"][0])

    def test_a_player_i_just_dropped_is_not_suggested(self):
        self.assertEqual(self.stash(dropped={"fa_wr"})["rows"], [])

    def test_weekly_loss_matches_the_drop_cost(self):
        """A starter's weekly loss, weighted, is DropCost.loss (one method, week by week)."""
        lw = self.dc.weekly_loss("te")
        wt = {w: 1.5 if w in (15, 16, 17) else 1.0 for w in LATER}
        self.assertAlmostEqual(sum(v * wt[w] for w, v in lw.items()), self.dc.loss("te"), places=1)
        self.assertEqual(self.dc.weekly_loss("wr_bench"), {})


def board(rows, wv_playoff=0.01, gen="2026-12-07T10:00:00Z", run="2027-01-04T15:00:00Z", open_spots=0):
    """A board whose stakes.week_values gives `wv_playoff` playoff odds a point in Week 15."""
    swing = [{"week": 15, "win_prob": 0.5, "playoff_if_win": 0.6, "playoff_if_lose": 0.6 - 2.5 * wv_playoff,
              "title_if_win": 0.1, "title_if_lose": 0.1, "last_if_win": 0.0, "last_if_lose": 0.0}]
    return {"week": WK, "generated_at": gen,
            "matchup": {"win_prob": 0.5, "p10": -20, "p90": 20},
            "league_odds": {"teams": [{"me": True, "title_prob": 0.1}], "swing": swing, "playoff_week_start": 18},
            "waivers": {"keeper_stash": {"rows": rows, "season": 2027, "open_spots": open_spots,
                                         "last_run": {"run_utc": run}}}}


def srow(kind="contender", adds=6.0, loss_weeks=None, drop=True, games=10, pid="s1"):
    r = {"id": pid, "name": "Stash Wr", "pos": "WR", "kind": kind, "adds": adds, "round": 7, "p_worth": 0.3,
         "games": games,
         "line": "7th-round keeper: 30% worth it", "_loss_weeks": loss_weeks or {}}
    if drop:
        r["drop"] = {"id": "d1", "name": "Bench Guy", "ros_cost": 0.0}
    return r


class Price(unittest.TestCase):
    def test_free_drop_and_a_clear_contender_is_suggested(self):
        b = board([srow()])
        waivers.price_stashes(b)
        r = b["waivers"]["keeper_stash"]["rows"][0]
        self.assertNotIn("_loss_weeks", r)
        self.assertEqual(r["drop"]["playoff_cost"], 0.0)
        self.assertTrue(r.get("suggest"))
        sg = suggestions.waivers_stash(b)
        self.assertEqual(len(sg), 1)
        self.assertIn("Stash", sg[0]["text"])
        self.assertIn("drop Guy", sg[0]["text"])

    def test_a_drop_that_costs_playoff_odds_is_not_suggested(self):
        b = board([srow(loss_weeks={15: 3.0})], wv_playoff=0.1)
        waivers.price_stashes(b)
        r = b["waivers"]["keeper_stash"]["rows"][0]
        self.assertGreater(r["drop"]["playoff_cost"], 0.005)
        self.assertFalse(r.get("suggest"))
        self.assertEqual(suggestions.waivers_stash(b), [])

    def test_cheap_or_small_or_too_late_is_not_suggested(self):
        for b in (board([srow(kind="cheap")]), board([srow(adds=K.STASH_SUGGEST_ADD - 0.5)]),
                  board([srow()], gen="2027-01-05T00:00:00Z")):
            waivers.price_stashes(b)
            self.assertFalse(b["waivers"]["keeper_stash"]["rows"][0].get("suggest"))
            self.assertEqual(suggestions.waivers_stash(b), [])

    def test_open_spot_suggests_without_a_drop(self):
        b = board([srow(drop=False)], open_spots=1)
        waivers.price_stashes(b)
        self.assertTrue(b["waivers"]["keeper_stash"]["rows"][0].get("suggest"))
        text = suggestions.waivers_stash(b)[0]["text"]
        self.assertTrue(text.startswith("Stash ") and "drop" not in text, text)


class FewGames(unittest.TestCase):
    """A carryover projection on fewer than keepers.CARRY_MIN_GAMES games is outside the fit: never
    suggested (the next qualifying row is); a prospect-model row (basis) is fitted on any games."""

    def test_few_games_is_not_suggested_the_next_row_is(self):
        b = board([srow(games=K.CARRY_MIN_GAMES - 1, pid="few"), srow(pid="ok")])
        waivers.price_stashes(b)
        rows = b["waivers"]["keeper_stash"]["rows"]
        self.assertFalse(rows[0].get("suggest"))
        self.assertTrue(rows[1].get("suggest"))
        self.assertEqual(suggestions.waivers_stash(b)[0]["players"][0], "ok")

    def test_a_prospect_row_on_few_games_can_be_suggested(self):
        r = srow(games=2)
        r["basis"] = "Prospect model (rookie, pick 90)"
        b = board([r])
        waivers.price_stashes(b)
        self.assertTrue(b["waivers"]["keeper_stash"]["rows"][0].get("suggest"))


class PlanClash(unittest.TestCase):
    def test_no_stash_suggestion_beside_a_plan_step_with_the_same_drop_or_add(self):
        for step in ({"add": {"id": "x9"}, "drop": {"id": "d1"}}, {"add": {"id": "s1"}, "drop": {"id": "zz"}}):
            b = board([srow()])
            waivers.price_stashes(b)
            b["waivers"]["plan"] = {"steps": [step]}
            self.assertEqual(suggestions.waivers_stash(b), [], step)
        b = board([srow()])
        waivers.price_stashes(b)
        b["waivers"]["plan"] = {"steps": [{"add": {"id": "x9"}, "drop": {"id": "other"}}]}
        self.assertEqual(len(suggestions.waivers_stash(b)), 1)


class LastRun(unittest.TestCase):
    def ctx(self, kickoffs):
        games = {(f"T{i}", LAST_REG_WEEK): {"kickoff": k} for i, k in enumerate(kickoffs)}
        games[("T0", LAST_REG_WEEK - 1)] = {"kickoff": datetime(2026, 12, 27, 18, 0, tzinfo=timezone.utc)}
        return SimpleNamespace(cur=SimpleNamespace(games=games))

    def test_daily_runs_end_on_the_last_games_day(self):
        # Week 17's last game: Monday 4 Jan 2027, 01:15 UTC (Sunday 17:15 Pacific): the run that day, 07:00 PT.
        ctx = self.ctx([datetime(2027, 1, 3, 18, 0, tzinfo=timezone.utc), datetime(2027, 1, 4, 1, 15, tzinfo=timezone.utc)])
        out = waivers.last_waiver_run(ctx, {"daily_waivers_hour": 7, "trade_deadline": 12}, {"daily": True})
        self.assertEqual(out["run_utc"][:16], "2027-01-03T15:00")
        self.assertEqual(out["week"], LAST_REG_WEEK)
        self.assertEqual(out["trade_deadline"], 12)

    def test_a_kickoff_before_the_run_hour_uses_the_day_before(self):
        ctx = self.ctx([datetime(2027, 1, 3, 13, 0, tzinfo=timezone.utc)])     # 05:00 PT, before the 07:00 run
        out = waivers.last_waiver_run(ctx, {"daily_waivers_hour": 7}, {"daily": True})
        self.assertEqual(out["run_utc"][:16], "2027-01-02T15:00")

    def test_adds_disabled_means_no_run(self):
        ctx = self.ctx([datetime(2027, 1, 3, 18, 0, tzinfo=timezone.utc)])
        self.assertNotIn("run_utc", waivers.last_waiver_run(ctx, {"disable_adds": 1}, {"daily": True}))


if __name__ == "__main__":
    unittest.main()
