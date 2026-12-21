"""Offline tests for keeper values (scripts/keepers.py). No network."""
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import keepers as K  # noqa: E402

PARAMS = {
    "carryover": {pos: {"alpha": -10.0, "beta": 10.0, "gamma_age": -4.0, "delta_games": 5.0, "sd": 50.0, "n": 100}
                  for pos in K.POSITIONS},
    "pick_curve": {"a": 80.0, "b": 0.04, "c": 10.0, "n": 400, "resid_sd": 30.0,
                   "band": [[p, 80 * math.exp(-0.04 * p) + 10 - 5, 80 * math.exp(-0.04 * p) + 10 + 5] for p in range(1, 157)]},
    "replacement": {"QB": 230.0, "RB": 140.0, "WR": 140.0, "TE": 115.0, "K": 105.0, "DEF": 100.0},
    "rule": {"teams": 12},
}

PICKS = [{"player_id": "a", "round": 6, "roster_id": 11, "is_keeper": False},
         {"player_id": "b", "round": 7, "roster_id": 11, "is_keeper": True},
         {"player_id": "c", "round": 1, "roster_id": 11, "is_keeper": False},
         {"player_id": "d", "round": 3, "roster_id": 11, "is_keeper": False},
         {"player_id": "e", "round": 5, "roster_id": 4, "is_keeper": False}]
TX = [{"status": "complete", "type": "waiver", "leg": 1, "drops": {"d": 11}, "adds": None},
      {"status": "complete", "type": "waiver", "leg": 4, "adds": {"d": 11}},
      {"status": "complete", "type": "free_agent", "leg": 6, "adds": {"f": 11}},
      {"status": "complete", "type": "trade", "leg": 8, "adds": {"e": 11}},
      {"status": "failed", "type": "waiver", "leg": 9, "adds": {"a": 11}}]


class CostRule(unittest.TestCase):
    def test_drafted_costs_round_before(self):
        self.assertEqual(K.keeper_cost("a", 11, PICKS, TX)[0], 5)

    def test_kept_player_moves_up_again(self):
        self.assertEqual(K.keeper_cost("b", 11, PICKS, TX)[0], 6)

    def test_first_rounder_cannot_be_kept(self):
        r, why = K.keeper_cost("c", 11, PICKS, TX)
        self.assertIsNone(r)
        self.assertIn("no earlier round", why)

    def test_original_round_survives_a_drop(self):
        # Drafted in round 3, dropped Week 1, picked up again Week 4: still a round-2 keeper.
        r, why = K.keeper_cost("d", 11, PICKS, TX)
        self.assertEqual(r, 2)
        self.assertIn("draft round still counts", why)
        # The same holds when another team claims him (Caleb Douglas: drafted round 11 by
        # roster 11, dropped, claimed by roster 10, traded back): round 10.
        picks = [{"player_id": "cd", "round": 11, "roster_id": 11, "is_keeper": False}]
        tx = [{"status": "complete", "type": "waiver", "leg": 3, "adds": {"x": 11}, "drops": {"cd": 11}},
              {"status": "complete", "type": "waiver", "leg": 7, "adds": {"cd": 10}, "drops": {"y": 10}}]
        self.assertEqual(K.keeper_cost("cd", 10, picks, tx)[0], 10)
        tx.append({"status": "complete", "type": "trade", "leg": 12, "adds": {"cd": 11}})
        self.assertEqual(K.keeper_cost("cd", 11, picks, tx)[0], 10)

    def test_old_rule_reset_a_drop_to_fa_round(self):
        # Through 2026 (keepers_fit.py reads the history with this rule).
        self.assertEqual(K.keeper_cost("d", 11, PICKS, TX, drop_resets=True)[0], K.FA_ROUND)

    def test_free_agent_and_undrafted(self):
        self.assertEqual(K.keeper_cost("f", 11, PICKS, TX)[0], K.FA_ROUND)
        self.assertEqual(K.keeper_cost("zz", 11, PICKS, [])[0], K.FA_ROUND)

    def test_trade_carries_draft_round(self):
        r, why = K.keeper_cost("e", 11, PICKS, TX)
        self.assertEqual(r, 4)
        self.assertIn("trade", why)

    def test_failed_claims_ignored(self):
        self.assertEqual(K.keeper_cost("a", 11, PICKS, TX)[1], "drafted in round 6: round 5")

    def test_cost_parameters(self):
        self.assertEqual(K.keeper_cost("a", 11, PICKS, TX, minus=0)[0], 6)
        self.assertEqual(K.keeper_cost("f", 11, PICKS, TX, fa_round=9)[0], 9)


class Eligibility(unittest.TestCase):
    KEPT = {2025: {"x", "y"}, 2026: {"x", "z"}, 2024: {"z"}}

    def test_two_consecutive_seasons_limit(self):
        self.assertEqual(K.kept_seasons("x", self.KEPT, 2026), 2)
        self.assertEqual(K.kept_seasons("y", self.KEPT, 2026), 0)   # kept 2025, not 2026
        self.assertEqual(K.kept_seasons("z", self.KEPT, 2026), 1)   # 2024, gap, 2026: the count resets
        picks = [{"player_id": "x", "round": 6, "roster_id": 4, "is_keeper": True}]
        st = K.keep_status("x", 4, picks, [], 2026, self.KEPT)
        self.assertFalse(st["keepable"])
        self.assertIn("back in the draft pool for 2027", st["why"])

    def test_limit_follows_the_player_across_teams(self):
        # Kept 2025 by roster 4 and 2026 by roster 7, now on roster 11 after a trade.
        picks = {2025: [{"player_id": "x", "round": 7, "roster_id": 4, "is_keeper": True}],
                 2026: [{"player_id": "x", "round": 6, "roster_id": 7, "is_keeper": True}]}
        kept = K.kept_by_season(picks)
        tx = [{"status": "complete", "type": "trade", "leg": 9, "adds": {"x": 11}}]
        st = K.keep_status("x", 11, picks[2026], tx, 2026, kept)
        self.assertFalse(st["keepable"])
        st = K.keep_status("z", 11, [{"player_id": "z", "round": 6, "roster_id": 7, "is_keeper": True}], tx, 2026,
                           {2026: {"z"}})
        self.assertTrue(st["keepable"])
        self.assertEqual(st["round"], 5)
        self.assertIn("last season in a row", st["why"])

    def test_pick_traded_away_means_not_keepable(self):
        tp = [{"round": 10, "season": "2027", "roster_id": 11, "owner_id": 5, "previous_owner_id": 11},
              {"round": 12, "season": "2027", "roster_id": 5, "owner_id": 11, "previous_owner_id": 5},
              {"round": 3, "season": "2026", "roster_id": 11, "owner_id": 5, "previous_owner_id": 11}]
        own = K.picks_owned([5, 11], 2027, tp, 13)
        self.assertNotIn(10, own[11])
        self.assertEqual(own[11][12], 2)
        self.assertEqual(own[5][10], 2)
        self.assertEqual(own[11][3], 1)                             # a 2026 trade doesn't touch 2027
        picks = [{"player_id": "cd", "round": 11, "roster_id": 11, "is_keeper": False}]
        st = K.keep_status("cd", 11, picks, [], 2026, {}, own[11])
        self.assertFalse(st["keepable"])
        self.assertIn("traded away", st["why"])
        traded = [{"status": "complete", "type": "trade", "leg": 9, "adds": {"cd": 5}}]
        self.assertTrue(K.keep_status("cd", 5, picks, traded, 2026, {}, own[5])["keepable"])

    def test_best_pair_same_position_and_round(self):
        rows = [{"id": "a", "pos": "WR", "round": 5, "value": 30.0, "value_at": {4: 25.0, 6: 33.0}},
                {"id": "b", "pos": "WR", "round": 5, "value": 20.0, "value_at": {4: 15.0, 6: 23.0}},
                {"id": "c", "pos": "RB", "round": 9, "value": 5.0},
                {"id": "d", "pos": "RB", "round": 3, "value": 50.0}]
        # Two WRs may both be kept; round 3 not held rules d out; one round-5 pick: one moves a round.
        best = K.best_pair(rows, {5: 1, 6: 1, 9: 1})
        self.assertEqual({x["id"] for x in best}, {"a", "b"})
        self.assertEqual({x["id"] for x in K.best_pair(rows, {5: 1, 9: 1})}, {"a", "c"})   # no adjacent round held
        self.assertEqual({x["id"] for x in K.best_pair(rows, None)}, {"d", "a"})


class Reacquire(unittest.TestCase):
    def test_pick_market_from_pick_only_trades(self):
        tr = [{"draft_picks": [{"round": 6, "owner_id": 4, "previous_owner_id": 7, "season": "2026"},
                               {"round": 9, "owner_id": 4, "previous_owner_id": 7, "season": "2027"},
                               {"round": 7, "owner_id": 7, "previous_owner_id": 4, "season": "2026"},
                               {"round": 7, "owner_id": 7, "previous_owner_id": 4, "season": "2027"}], "adds": None},
              {"draft_picks": [{"round": 3, "owner_id": 1, "previous_owner_id": 2}], "adds": {"x": 2}},   # player trade
              {"draft_picks": [{"round": 4, "owner_id": 1, "previous_owner_id": 2},
                               {"round": 5, "owner_id": 2, "previous_owner_id": 1}], "adds": None,
               "waiver_budget": [{"sender": 1, "receiver": 2, "amount": 5}]}]                           # FAAB
        m = K.pick_market(tr, 12, PARAMS)
        self.assertEqual(m["n"], 1)
        self.assertEqual(m["ratio"], 1.0)              # one trade isn't enough to move off the chart
        gave = 2 * K.round_value(7, 12, PARAMS)
        got = K.round_value(6, 12, PARAMS) + K.round_value(9, 12, PARAMS)
        self.assertAlmostEqual(m["measured"], gave / got, places=3)
        m2 = K.pick_market(tr[:1] * 3, 12, PARAMS)
        self.assertAlmostEqual(m2["ratio"], round(gave / got, 3))
        c = K.pick_cost(6, 12, PARAMS, {"n": 3, "ratio": 1.2})
        self.assertAlmostEqual(c["cost"], round(K.round_value(6, 12, PARAMS) * 1.2, 1))

    def test_worth_only_when_keeping_beats_the_cost(self):
        rows = [{"id": "w", "name": "Caleb", "pos": "QB", "keepable": False, "needs_pick": 6, "par": 40.0, "value": None},
                {"id": "t", "name": "Tyler", "pos": "TE", "keepable": False, "needs_pick": 6, "par": 15.0, "value": None},
                {"id": "k", "name": "Def", "pos": "DEF", "keepable": True, "value": 2.0, "cost_round": 7, "par": 30.0}]
        owned = {r: 1 for r in range(1, 14) if r != 6}
        all_ = {11: owned, 4: {6: 2}, 5: {6: 1}}
        pv = K.round_value(6, 12, PARAMS)
        out = K.reacquire(rows, owned, all_, 11, 2026, 12, PARAMS, names={4: "Team Four"})
        q = out[0]
        self.assertTrue(q["worth"])
        self.assertEqual(q["keep"], ["w"])                                 # Caleb only: Tyler is under his pick
        self.assertAlmostEqual(q["gain"], round(40.0 - pv, 1), places=0)
        self.assertIn("Team Four holds two", q["text"])
        self.assertIn("Caleb as a 6th-round keeper is", q["text"])
        # A dear pick (3x the chart, more than his 40 points): not worth it.
        dear = K.reacquire(rows, owned, all_, 11, 2026, 12, PARAMS, market={"n": 5, "ratio": 3.0})[0]
        self.assertFalse(dear["worth"])
        self.assertTrue(dear["text"].startswith("Not worth"))
        self.assertEqual(K.ordinal(6), "6th")
        self.assertEqual(K.ordinal(2), "2nd")
        self.assertEqual(K.ordinal(11), "11th")


class Values(unittest.TestCase):
    def test_projection_rises_with_points_and_falls_with_age(self):
        lo, _ = K.project("WR", 10, 17, 26, PARAMS)
        hi, _ = K.project("WR", 15, 17, 26, PARAMS)
        old, _ = K.project("WR", 15, 17, 31, PARAMS)
        self.assertGreater(hi, lo)
        self.assertLess(old, hi)
        self.assertEqual(K.project("DEF", 8, 17, None, PARAMS)[0], K.project("DEF", 8, 17, 40, PARAMS)[0])

    def test_pick_value_falls_with_pick(self):
        v = [K.pick_value(p, PARAMS)[0] for p in (1, 12, 48, 120)]
        self.assertEqual(v, sorted(v, reverse=True))
        val, lo, hi = K.pick_value(30, PARAMS)
        self.assertLess(lo, val)
        self.assertLess(val, hi)

    def test_expected_par_floor(self):
        self.assertAlmostEqual(K.expected_par(50, 0), 50)
        self.assertEqual(K.expected_par(-50, 0), 0.0)
        self.assertGreater(K.expected_par(-50, 60), 0)        # upside of a risky player
        self.assertGreater(K.expected_par(10, 30), 10)        # E[max(X,0)] >= max(E[X],0)
        self.assertAlmostEqual(K.expected_par(0, 30), 30 / math.sqrt(2 * math.pi), places=6)


class FewGames(unittest.TestCase):
    """The carryover is fitted on 4+ games: under keepers.CARRY_MIN_GAMES the missing games count as
    zero-point games, points a game = season points / max(games, 4) (reports/research_keeper_fewgames.md)."""

    @staticmethod
    def raw(ppg, games, age):
        m = PARAMS["carryover"]["WR"]
        return m["alpha"] + m["beta"] * ppg + m["gamma_age"] * (age - 27) + m["delta_games"] * games / 17

    def test_two_games_projects_as_if_over_four(self):
        self.assertEqual(K.CARRY_MIN_GAMES, 4)
        mu, sd = K.project("WR", 20.0, 2, 26, PARAMS)
        self.assertAlmostEqual(mu, self.raw(10.0, 2, 26))       # 40 points over 4 games
        self.assertEqual(sd, 50.0)
        self.assertAlmostEqual(K.project("WR", 18.0, 1, 26, PARAMS)[0], self.raw(4.5, 1, 26))
        self.assertAlmostEqual(K.project("WR", 12.0, 3, 26, PARAMS)[0], self.raw(9.0, 3, 26))

    def test_four_or_more_games_unchanged(self):
        for g in (4, 5, 9, 17):
            self.assertAlmostEqual(K.project("WR", 15.0, g, 26, PARAMS)[0], self.raw(15.0, g, 26))
        self.assertEqual(K.carry_ppg(15.0, 4), 15.0)
        self.assertEqual(K.carry_ppg(0.0, 0), 0.0)

    def test_every_view_reads_it(self):
        """player_value (the row every keeper view reads: League keepers, trades, waiver keeper marks,
        stashes) projects the shrunk points a game but shows his real points a game."""
        sp = {"team": "KC", "birth_date": "1999-01-01", "position": "WR", "full_name": "Hot Start"}
        few = K.player_value("hs", "WR", sp, {"ppg": 20.0, "games": 2}, 7, 2026, 12, PARAMS)
        four = K.player_value("hs", "WR", sp, {"ppg": 10.0, "games": 4}, 7, 2026, 12, PARAMS)
        self.assertEqual(few["ppg"], 20.0)
        self.assertLess(few["proj_pts"], four["proj_pts"])       # 40 points in 2 games < 40 points in 4
        self.assertLess(few["proj_pts"], K.project("WR", 15.0, 17, 27.7, PARAMS)[0])
        row = K.player_row("hs", None, sp, [], [], {"hs": {"ppg": 20.0, "games": 2}}, 2026, 12, PARAMS)
        self.assertEqual(row["proj_pts"], few["proj_pts"])


class Block(unittest.TestCase):
    def test_ranks_my_keepers(self):
        sp = {pid: {"position": "WR", "full_name": f"Player {pid}", "team": "KC", "birth_date": "2001-01-01"}
              for pid in "abcdef"}
        pts = {"a": {"ppg": 18.0, "games": 10}, "b": {"ppg": 9.0, "games": 10}, "c": {"ppg": 22.0, "games": 10},
               "d": {"ppg": 14.0, "games": 10}, "e": {"ppg": 5.0, "games": 3}}
        rosters = [{"roster_id": 11, "players": list("abcdef")}, {"roster_id": 4, "players": []}]
        out = K.keepers_block(2026, rosters, PICKS, TX, pts, sp, 11, names={11: "Me"}, params=PARAMS)
        self.assertEqual(out["season"], 2027)
        mine = {x["id"]: x for x in out["mine"]}
        self.assertIsNone(mine["c"]["value"])                 # first-rounder can't be kept
        self.assertNotIn("dynasty", mine["a"])                # no expert rank on the page (5 Dec 2026)
        self.assertTrue(1 <= len(out["best"]) <= 2)
        self.assertTrue(all(mine[x]["value"] > 0 for x in out["best"]))   # never keep at a loss
        self.assertEqual(out["best"][0], "a")                 # 18 a game at a round-5 cost
        self.assertNotIn("c", out["best"])
        vals = [x["value"] for x in out["mine"] if x["value"] is not None]
        self.assertEqual(vals, sorted(vals, reverse=True))
        self.assertTrue(next(t for t in out["league"] if t["me"])["best"])
        self.assertIsNone(K.keepers_block(2026, rosters, PICKS, TX, pts, sp, 99, params=PARAMS))
        # Kept 2025 and 2026: not keepable; round-5 pick traded away: "a" can't be kept either.
        out2 = K.keepers_block(2026, rosters, PICKS, TX, pts, sp, 11, params=PARAMS,
                               kept={2025: {"b"}, 2026: {"b"}},
                               traded_picks=[{"round": 5, "season": "2027", "roster_id": 11, "owner_id": 4}], rounds=13)
        m2 = {x["id"]: x for x in out2["mine"]}
        self.assertFalse(m2["b"]["keepable"])
        self.assertIsNone(m2["b"]["value"])
        self.assertFalse(m2["a"]["keepable"])
        self.assertIsNone(m2["a"]["cost_round"])
        self.assertEqual(m2["a"]["keep_round"], 5)
        self.assertNotIn("a", out2["best"])
        self.assertTrue(out2["checked"]["picks"] and out2["checked"]["consecutive"])
        # ... but he's keepable if I trade for a 2027 5th (roster 4 holds two).
        self.assertEqual(m2["a"]["needs_pick"], 5)
        q = out2["reacquire"][0]
        self.assertEqual((q["round"], q["keep"]), (5, ["a"]))
        self.assertEqual(q["holders"][0], {"roster_id": 4, "team": None, "n": 2, "spare": True})
        self.assertIn("Roster 4 holds two", q["text"])
        pv = K.round_value(5, 12, PARAMS)
        self.assertAlmostEqual(q["cost"], round(pv, 1))                 # no pick trades: the chart's value
        self.assertAlmostEqual(q["gain"], round(m2["a"]["par"] - pv, 1), places=0)
        self.assertEqual(q["worth"], q["gain"] > 0)
        self.assertEqual(m2["a"]["reacquire"]["worth"], q["worth"])
        self.assertIn("costs about", m2["a"]["cost_why"])
        self.assertIsNone(K.keepers_block(2026, rosters, PICKS, TX, pts, sp, 11, params={}))

    def test_never_kicker_or_defense(self):
        """Owner, Nov 2026: a K or DEF is never a keeper, however cheap (Tampa Bay was suggested)."""
        sp = {"TB": {"position": "DEF", "full_name": "Tampa Bay Buccaneers", "team": "TB"},
              "k1": {"position": "K", "full_name": "Kicker One", "team": "KC"},
              "w1": {"position": "WR", "full_name": "Weak Receiver", "team": "KC", "birth_date": "1995-01-01"}}
        pts = {"TB": {"ppg": 14.0, "games": 10}, "k1": {"ppg": 12.0, "games": 10}, "w1": {"ppg": 3.0, "games": 10}}
        big = {**PARAMS, "carryover": {**PARAMS["carryover"],
                                       "DEF": {"alpha": 200.0, "beta": 10.0, "gamma_age": 0.0, "delta_games": 0.0, "sd": 10.0, "n": 99},
                                       "K": {"alpha": 200.0, "beta": 10.0, "gamma_age": 0.0, "delta_games": 0.0, "sd": 10.0, "n": 99}}}
        rosters = [{"roster_id": 11, "players": ["TB", "k1", "w1"]}]
        out = K.keepers_block(2026, rosters, [], [], pts, sp, 11, params=big)
        mine = {x["id"]: x for x in out["mine"]}
        for pid in ("TB", "k1"):
            self.assertFalse(mine[pid]["keepable"])
            self.assertIsNone(mine[pid]["value"])
            self.assertIn("stream", mine[pid]["cost_why"])
        self.assertNotIn("TB", out["best"])
        self.assertNotIn("k1", out["best"])
        self.assertEqual(K.keep_status("TB", 11, [], [], 2026, pos="DEF")["keepable"], False)
        # Deliberately breaking the rule fails: without pos the DEF would be keepable at round 7.
        self.assertTrue(K.keep_status("TB", 11, [], [], 2026)["keepable"])

    def test_keep_nobody(self):
        """When nobody beats the pick he'd cost, keeping nobody is the recommendation."""
        sp = {p: {"position": "WR", "full_name": f"Bench {p}", "team": "KC", "birth_date": "1994-01-01"} for p in "xy"}
        pts = {"x": {"ppg": 4.0, "games": 10}, "y": {"ppg": 2.0, "games": 6}}
        out = K.keepers_block(2026, [{"roster_id": 11, "players": ["x", "y"]}], [], [], pts, sp, 11, params=PARAMS)
        self.assertEqual(out["best"], [])
        self.assertTrue(out["verdict"].startswith("Keep nobody"), out["verdict"])
        self.assertIn("Keep nobody", K.verdict([], out["mine"]))
        self.assertTrue(K.verdict([{"name": "A"}], [], 2).startswith("Keep A only;"))

    def test_prospect_model(self):
        """A rookie's keeper projection comes from the prospect model (draft capital, team scoring,
        role trend) where it's adopted, not from one game's points (Stribling: 1 game, 0 points)."""
        P = {**PARAMS, "prospect": {"WR": {"coef": {"intercept": 60.0, "ppg": 5.0, "games": 2.0, "capital": -10.0,
                                                     "rookie": -1.0, "team_off": 0.7, "trend": 0.6}, "sd": 43.0, "n": 400}}}
        sp = {"team": "SF", "birth_date": "2002-12-18"}
        try:
            K.set_prospect_inputs({"r1": (2026, 33), "r9": (2026, 220), "vet": (2019, 10)}, {"SF": 8.0, "NYJ": -6.0})
            hi = K.player_value("r1", "WR", sp, {"ppg": 0.0, "games": 1, "last4": 0.0}, 8, 2026, 12, P)
            lo = K.player_value("r9", "WR", {**sp, "team": "NYJ"}, {"ppg": 0.0, "games": 1, "last4": 0.0}, 8, 2026, 12, P)
            old = K.player_value("vet", "WR", {**sp, "birth_date": "1996-01-01"}, {"ppg": 0.0, "games": 1}, 8, 2026, 12, P)
            self.assertIn("Prospect model", hi["basis"])
            self.assertIn("pick 33", hi["basis"])
            self.assertGreater(hi["proj_pts"], lo["proj_pts"])         # draft capital and a high-scoring offense
            self.assertGreater(hi["proj_pts"], 20)
            self.assertNotIn("basis", old)                             # veterans keep the carryover
            # Rising role: last four games over his season average add to the projection.
            up = K.player_value("r1", "WR", sp, {"ppg": 8.0, "games": 8, "last4": 13.0}, 8, 2026, 12, P)
            flat = K.player_value("r1", "WR", sp, {"ppg": 8.0, "games": 8, "last4": 8.0}, 8, 2026, 12, P)
            self.assertGreater(up["proj_pts"], flat["proj_pts"])
            # Not adopted at a position: the carryover stays.
            self.assertNotIn("basis", K.player_value("r1", "RB", sp, {"ppg": 0.0, "games": 1}, 8, 2026, 12, P))
        finally:
            K.set_prospect_inputs(None, None)

    def test_prospect_games_is_the_count_it_was_fitted_on(self):
        """keepers_fit.prospect_rows fits the prospect model on each row's raw game count (its "games"
        overwrites the feature), so live must feed the count (capped at 17), not the share of 17:
        a share read a 9-game second-year WR about 10 points low (keeper diagnosis, 21 Dec 2026)."""
        P = {"prospect": {"WR": {"coef": {"intercept": 0.0, "games": 1.0}, "sd": 40.0, "n": 400}}}
        f9 = K.prospect_features(12.0, 9, 15.0, 74, False, 1.0)
        self.assertEqual(f9["games"], 9.0)
        self.assertEqual(K.prospect_features(12.0, 20, 12.0, 74, False, 1.0)["games"], 17.0)
        self.assertAlmostEqual(K.prospect_project("WR", f9, P)[0], 9.0)
        # Breaking it back to a share (9 / 17) fails: the projection would read 0.53.

    def test_prospect_games_scaled_to_a_full_season(self):
        """Owner, 21 Dec 2026: "Count games to date fairly". Training counts games over a full season; live
        counts games so far, so live scales them by his team's games with published stats:
        min(17, 17 x games / team games). Season over (17 team games): the raw count, as in training."""
        self.assertAlmostEqual(K.season_games(9, 14), 17 * 9 / 14)                 # missed games still show: 10.9
        self.assertAlmostEqual(K.prospect_features(12.0, 9, 15.0, 74, False, 1.0, team_games=14)["games"],
                               10.928571, places=5)
        self.assertEqual(K.season_games(14, 14), 17.0)                              # every game so far: a full season
        self.assertEqual(K.season_games(16, 14), 17.0)                              # traded in, more games: capped
        for g in (0, 5, 9, 17):                                                     # off-season: equals the count
            self.assertEqual(K.season_games(g, 17), float(g))
            self.assertEqual(K.prospect_features(10.0, g, 10.0, 74, False, 0.0, team_games=17)["games"], float(g))
        self.assertEqual(K.season_games(9, None), 9.0)                              # team unknown: the raw count
        # Through player_value: the team's games come from set_prospect_inputs (once a build).
        P = {"prospect": {"WR": {"coef": {"intercept": 0.0, "games": 1.0}, "sd": 40.0, "n": 400}},
             "replacement": {"WR": 0.0}}
        sp = {"position": "WR", "team": "SF", "birth_date": "2003-01-01"}
        try:
            K.set_prospect_inputs({"w": (2025, 74)}, {"SF": 0.0}, {"SF": 14})
            mid = K.player_value("w", "WR", sp, {"ppg": 12.0, "games": 9, "last4": 12.0}, 8, 2026, 12, P)
            self.assertAlmostEqual(mid["proj_pts"], 10.9)    # dropping the scaling reads 9.0 and fails here
            K.set_prospect_inputs({"w": (2025, 74)}, {"SF": 0.0}, {"SF": 17})
            done = K.player_value("w", "WR", sp, {"ppg": 12.0, "games": 9, "last4": 12.0}, 8, 2026, 12, P)
            self.assertAlmostEqual(done["proj_pts"], 9.0)
        finally:
            K.set_prospect_inputs(None, None)

    def test_team_games_counts_scored_regular_season_games(self):
        import tempfile
        from pathlib import Path
        rows = ["game_id,season,game_type,week,away_team,away_score,home_team,home_score",
                "a,2026,REG,1,SF,20,LA,17", "b,2026,REG,2,SF,10,KC,13", "c,2026,REG,3,LA,NA,SF,NA",
                "d,2025,REG,1,SF,3,LA,6", "e,2026,POST,19,SF,1,KC,2", "f,2026,REG,4,LV,7,SF,9"]
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "games.csv"
            p.write_text("\n".join(rows) + "\n")
            tg = K.team_games(p, 2026, 3)
            self.assertEqual((tg.get("SF"), tg.get("LA"), tg.get("KC")), (2, 1, 1))   # unscored wk 3, wk 4 left out
            self.assertEqual(K.team_games(p, 2026, 18).get("SF"), 3)
            self.assertEqual(K.team_games(Path(d) / "none.csv", 2026, 3), {})

    def test_prospect_opportunity_share(self):
        """Research 28 Nov 2026: a young player's opportunity share (targets + carries of the team's)
        is a prospect input; it comes from nflverse weekly stats, season and last 4 games."""
        import own_model as OM

        def st(g, pos, w, tgt=0, car=0):
            return {"player_id": g, "position": pos, "season": "2026", "week": str(w), "season_type": "REG",
                    "team": "T0", "carries": str(car), "targets": str(tgt), "fantasy_points_ppr": str(tgt)}
        pw = [st("me", "WR", w, 2 if w <= 4 else 8) for w in range(1, 9)] + \
             [st("mate", "WR", w, 8 if w <= 4 else 2) for w in range(1, 9)] + [st("rb", "RB", w, 0, 10) for w in range(1, 9)]
        h = OM.History({2026: pw}, [{"season": "2026", "week": str(w), "game_type": "REG", "home_team": "T0",
                                     "away_team": "T1"} for w in range(1, 10)])
        u = K.opportunity_share(h, "me", 2026)
        self.assertAlmostEqual(u["osh_s"], 40 / 160)            # 40 of the team's 80 targets + 80 RB carries
        self.assertAlmostEqual(u["osh_l4"], 32 / 80)            # his last 4: 32 of 80
        self.assertEqual(K.opportunity_share(h, "nobody", 2026), {"osh_s": 0.0, "osh_l4": 0.0, "osh_l6": 0.0})
        self.assertEqual(K.opportunity_share(h, "me", 2025), {"osh_s": 0.0, "osh_l4": 0.0, "osh_l6": 0.0})   # no games that season
        # A bigger role raises the projection when the fitted model weighs it; old params without the
        # osh coefficients still work (they read 0).
        coef = {"intercept": 30.0, "ppg": 3.0, "games": 1.0, "capital": -6.0, "rookie": -0.7, "team_off": 1.0,
                "trend": 0.0, "osh_s": 190.0, "osh_l4": 200.0}
        P = {**PARAMS, "prospect": {"WR": {"coef": coef, "sd": 42.0, "n": 400}}}
        sp = {"team": "SF", "birth_date": "2002-12-18"}
        try:
            K.set_prospect_inputs({"me": (2026, 177)}, {"SF": 0.0})
            K.set_prospect_usage(h, {"me": "me"}, 2026)
            self.assertAlmostEqual(K._PROSPECT["usage"]["me"]["osh_l4"], 0.4)
            big = K.player_value("me", "WR", sp, {"ppg": 8.0, "games": 8, "last4": 9.0}, 8, 2026, 12, P)
            K.set_prospect_inputs({"me": (2026, 177)}, {"SF": 0.0})          # no usage known: 0, as in training
            small = K.player_value("me", "WR", sp, {"ppg": 8.0, "games": 8, "last4": 9.0}, 8, 2026, 12, P)
            self.assertGreater(big["proj_pts"], small["proj_pts"] + 50)
            old = {k: v for k, v in coef.items() if not k.startswith("osh")}
            P_old = {**PARAMS, "prospect": {"WR": {"coef": old, "sd": 42.0, "n": 400}}}
            self.assertIsNotNone(K.player_value("me", "WR", sp, {"ppg": 8.0, "games": 8}, 8, 2026, 12, P_old)["proj_pts"])
        finally:
            K.set_prospect_inputs(None, None)

    def test_prospect_dynasty_rank(self):
        """Research Dec 2026, restored 8 Dec 2026 (reports/research_ranks_back.md §7): a young WR's
        FantasyPros dynasty rank within position is an input (log rank, capped; not ranked = the cap).
        Ranks are ordinal per page, mapped to Sleeper ids; a scrape over DYN_MAX_AGE (45) days old or a
        missing file means unknown, and unknown inputs read the training mean (`fill`). WR only."""
        rows = [{"fp_page": "/nfl/rankings/dynasty-wr.php", "id": "f1", "ecr": "3.4", "scrape_date": "2026-11-27"},
                {"fp_page": "/nfl/rankings/dynasty-wr.php", "id": "f2", "ecr": "1.2", "scrape_date": "2026-11-27"},
                {"fp_page": "/nfl/rankings/dynasty-wr.php", "id": "f9", "ecr": "2.0", "scrape_date": "2026-11-27"},
                {"fp_page": "/nfl/rankings/dynasty-te.php", "id": "f3", "ecr": "7.0", "scrape_date": "2026-11-27"},
                {"fp_page": "/nfl/rankings/ppr-wr.php", "id": "f4", "ecr": "1.0", "scrape_date": "2026-11-27"}]
        d = K.dynasty_ranks(rows, {"f1": "a", "f2": "b", "f3": "c", "f4": "x"})
        self.assertEqual(d["date"], "2026-11-27")
        self.assertEqual(d["ranks"]["WR"], {"b": 1, "a": 3})         # f9 (unmapped) still takes rank 2
        self.assertEqual(d["ranks"]["TE"], {"c": 1})
        self.assertNotIn("x", d["ranks"]["WR"])                       # weekly pages aren't dynasty ranks
        f = K.dynasty_features(3, "WR")
        self.assertAlmostEqual(f["dyn_l"], math.log(3))
        self.assertEqual(f["dyn_na"], 0.0)
        self.assertEqual(K.dynasty_features(None, "WR"), {"dyn_l": math.log(K.DYN_CAP["WR"]), "dyn_na": 1.0})
        self.assertAlmostEqual(K.dynasty_features(500, "WR")["dyn_l"], math.log(K.DYN_CAP["WR"]))
        self.assertEqual(K.dynasty_features(3, "WR", known=False), {"dyn_l": None, "dyn_na": None})
        # The live file: used while its scrape is at most 45 days old, unknown after; missing = unknown.
        import tempfile
        from datetime import date
        self.assertEqual(K.DYN_MAX_AGE, 45)
        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            self.assertIsNone(K.load_dynasty(tdp, date(2026, 9, 20)))                 # no files
            (tdp / "db_playerids.csv").write_text("fantasypros_id,sleeper_id\nf1,a\n")
            self.assertIsNone(K.load_dynasty(tdp, date(2026, 9, 20)))                 # no ranks file
            (tdp / "db_fpecr_latest.csv").write_text(
                "fp_page,id,ecr,scrape_date\n/nfl/rankings/dynasty-wr.php,f1,1.0,2026-09-01\n")
            self.assertEqual(K.load_dynasty(tdp, date(2026, 9, 20))["ranks"]["WR"], {"a": 1})
            self.assertEqual(K.load_dynasty(tdp, date(2026, 10, 16))["ranks"]["WR"], {"a": 1})   # 45 days: used
            self.assertIsNone(K.load_dynasty(tdp, date(2026, 10, 17)))                # 46 days: unknown
            self.assertIsNone(K.load_dynasty(tdp, date(2026, 11, 30)))
        # In the model: a better rank raises the projection; unknown reads the fill.
        coef = {"intercept": 80.0, "ppg": 2.0, "games": 1.0, "capital": -3.0, "rookie": -3.0, "team_off": 1.0,
                "trend": 0.0, "osh_s": 150.0, "osh_l4": 170.0, "dyn_l": -12.0, "dyn_na": -5.0, "vac": 38.0,
                "comp": -18.0, "moved": -17.0}
        fill = {"dyn_l": 4.0, "dyn_na": 0.3, "vac": 0.25, "comp": 0.25, "moved": 0.1}
        P = {**PARAMS, "prospect": {"WR": {"coef": coef, "sd": 39.0, "n": 400, "fill": fill},
                                    "TE": {"coef": {k: v for k, v in coef.items() if not k.startswith("dyn")
                                                    and k not in ("vac", "comp", "moved")}, "sd": 25.0, "n": 200}}}
        sp = {"team": "SF", "birth_date": "2002-12-18"}
        pts = {"ppg": 8.0, "games": 8, "last4": 9.0}
        H = type("H", (), {"games": {}, "team_week": {}})()
        try:
            K.set_prospect_inputs({"a": (2026, 177), "b": (2026, 177), "t": (2026, 177)}, {"SF": 0.0})
            K.set_prospect_usage(H, {}, 2026, dynasty={"date": "2026-11-27",
                                                      "ranks": {"WR": {"a": 5, "b": 120}, "TE": {"t": 1}}})
            hi = K.player_value("a", "WR", sp, pts, 8, 2026, 12, P)
            lo = K.player_value("b", "WR", sp, pts, 8, 2026, 12, P)
            self.assertGreater(hi["proj_pts"], lo["proj_pts"] + 20)
            self.assertIn("dynasty WR5", hi["basis"])
            te_ranked = K.player_value("t", "TE", sp, pts, 8, 2026, 12, P)
            self.assertNotIn("dynasty", te_ranked["basis"])              # WR only
            K.set_prospect_usage(H, {}, 2026, dynasty=None)              # stale or missing file
            unk = K.player_value("a", "WR", sp, pts, 8, 2026, 12, P)
            feats = K.prospect_features(8.0, 8, 9.0, 177, True, 0.0, None, {})
            exp = coef["intercept"] + sum(coef[k] * (feats[k] if k in feats else fill[k]) for k in coef if k != "intercept")
            self.assertAlmostEqual(unk["proj_pts"], round(exp, 1), places=1)
            self.assertNotIn("dynasty", unk["basis"])
            self.assertEqual(K.player_value("b", "WR", sp, pts, 8, 2026, 12, P)["proj_pts"], unk["proj_pts"])
            self.assertEqual(K.player_value("t", "TE", sp, pts, 8, 2026, 12, P)["proj_pts"], te_ranked["proj_pts"])
            # A stale live file reaches the model as unknown (the fill), never as a rank.
            import tempfile
            from datetime import date
            with tempfile.TemporaryDirectory() as td:
                tdp = Path(td)
                (tdp / "db_playerids.csv").write_text("fantasypros_id,sleeper_id\nf1,a\n")
                (tdp / "db_fpecr_latest.csv").write_text(
                    "fp_page,id,ecr,scrape_date\n/nfl/rankings/dynasty-wr.php,f1,1.0,2026-09-01\n")
                K.set_prospect_usage(H, {}, 2026, dynasty=K.load_dynasty(tdp, date(2026, 12, 8)))
                self.assertEqual(K.player_value("a", "WR", sp, pts, 8, 2026, 12, P)["proj_pts"], unk["proj_pts"])
                K.set_prospect_usage(H, {}, 2026, dynasty=K.load_dynasty(tdp, date(2026, 10, 1)))
                self.assertGreater(K.player_value("a", "WR", sp, pts, 8, 2026, 12, P)["proj_pts"], unk["proj_pts"] + 20)
        finally:
            K._PROSPECT.pop("dynasty", None)
            K.set_prospect_inputs(None, None)

    def test_dynasty_page_missing_or_stale_is_unknown(self):
        """Review 8 Dec 2026: each position page is dated on its own. A live file without the WR page, or
        with a stale WR page beside fresh RB/TE pages, leaves WR unknown (the fill), never every WR
        "not ranked" (the cap, about -11 points against the fill)."""
        import tempfile
        from datetime import date
        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            (tdp / "db_playerids.csv").write_text("fantasypros_id,sleeper_id\nf1,a\nf2,r\n")
            (tdp / "db_fpecr_latest.csv").write_text(
                "fp_page,id,ecr,scrape_date\n/nfl/rankings/dynasty-wr.php,f1,1.0,2026-09-01\n"
                "/nfl/rankings/dynasty-rb.php,f2,1.0,2026-12-01\n")
            d = K.load_dynasty(tdp, date(2026, 12, 8))
            self.assertEqual(d["ranks"], {"RB": {"r": 1}})               # stale WR page dropped
            self.assertEqual(d["date"], "2026-12-01")
            self.assertEqual(K.load_dynasty(tdp, date(2026, 9, 20))["ranks"]["WR"], {"a": 1})
        try:
            K._PROSPECT["dynasty"] = {"date": "2026-12-01", "ranks": {"RB": {"r": 1}}}
            self.assertEqual(K.prospect_extra("a", "WR"), {"dyn_l": None, "dyn_na": None})
            K._PROSPECT["dynasty"] = {"date": "2026-12-01", "ranks": {"WR": {"b": 1}}}
            self.assertEqual(K.prospect_extra("a", "WR")["dyn_na"], 1.0)  # page present, he isn't: not ranked
        finally:
            K._PROSPECT.pop("dynasty", None)

    def test_dynasty_inputs_wr_only(self):
        """The dynasty rank is a WR prospect input only; RB and TE are unchanged (research Dec 2026)."""
        self.assertEqual(K.PROSPECT_EXTRA, {"WR": ["dyn_l", "dyn_na", "vac", "comp", "moved"]})
        for pos in ("RB", "TE"):
            self.assertFalse([k for k in K.prospect_feature_list(pos) if k.startswith("dyn")], pos)
        P = K.load_params().get("prospect") or {}
        for pos in ("RB", "TE"):
            m = P.get(pos)
            if isinstance(m, dict) and "coef" in m:
                self.assertFalse([k for k in list(m["coef"]) + list(m.get("fill") or {}) if k.startswith("dyn")], pos)
        wr = P["WR"]
        self.assertLess(wr["coef"]["dyn_l"], 0)             # a better (lower) rank projects more
        self.assertIn("dyn_l", wr["fill"])
        self.assertIn("dyn_na", wr["fill"])

    def test_dynasty_training_pack(self):
        """data/training/dyn_ranks.json.gz: per season, the latest scrape on or before the season's last
        regular-season game and at most DYN_MAX_AGE days older (point-in-time)."""
        import gzip
        import json
        from datetime import date
        path = Path(__file__).resolve().parent.parent / "data" / "training" / "dyn_ranks.json.gz"
        h = {int(k): v for k, v in json.loads(gzip.decompress(path.read_bytes())).items()}   # as keepers_fit.dynasty_history
        self.assertTrue({2020, 2021, 2022, 2023, 2024, 2025} <= set(h))
        for s, v in h.items():
            gap = (date.fromisoformat(v["end"]) - date.fromisoformat(v["date"])).days
            self.assertTrue(0 <= gap <= K.DYN_MAX_AGE, s)
            self.assertGreater(len(v["ranks"]["WR"]), 50, s)

    def test_prospect_offseason_context(self):
        """Research Dec 2026: once next season's rosters are known, a young WR's team targets left by
        departed players (vac), the rookies it drafted at his position (comp) and a team change (moved)."""
        import own_model as OM

        def st(g, pos, w, team="T0", tgt=0, car=0):
            return {"player_id": g, "position": pos, "season": "2026", "week": str(w), "season_type": "REG",
                    "team": team, "carries": str(car), "targets": str(tgt), "fantasy_points_ppr": str(tgt)}
        pw = [st("me", "WR", w, tgt=5) for w in range(1, 5)] + [st("gone", "WR", w, tgt=10) for w in range(1, 5)] + \
             [st("stay", "TE", w, tgt=5) for w in range(1, 5)] + [st("rb", "RB", w, tgt=2, car=10) for w in range(1, 5)]
        h = OM.History({2026: pw})
        opps = K.team_opportunities(h, 2026)
        self.assertEqual(opps[("T0", "tgt")], {"me": 20.0, "gone": 40.0, "stay": 20.0, "rb": 8.0})
        self.assertEqual(opps[("T0", "rb")], {"rb": 48.0})
        nxt = {"me": "T0", "stay": "T0", "rb": "T0", "gone": "T5"}
        drafted = K.rookie_competition([{"entry_year": "2027", "draft_number": "20", "team": "T0", "position": "WR",
                                         "gsis_id": "r1"},
                                        {"entry_year": "2027", "draft_number": "150", "team": "T0", "position": "WR",
                                         "gsis_id": "r2"},
                                        {"entry_year": "2026", "draft_number": "5", "team": "T0", "position": "WR",
                                         "gsis_id": "r3"}], 2027)
        self.assertAlmostEqual(drafted[("T0", "WR")], math.exp(-20 / 64))     # top-100 picks of 2027 only
        o = K.offseason_inputs(opps, "me", "T0", "WR", nxt, drafted)
        self.assertAlmostEqual(o["vac"], 40 / 88)
        self.assertAlmostEqual(o["comp"], math.exp(-20 / 64))
        self.assertEqual(o["moved"], 0.0)
        moved = K.offseason_inputs(opps, "gone", "T0", "WR", nxt, drafted)
        self.assertEqual(moved["moved"], 1.0)
        self.assertEqual(moved["vac"], 0.0)                               # T5 had no targets in this history
        try:
            K.set_prospect_inputs({"me": (2026, 177)}, {"T0": 0.0})
            K.set_prospect_offseason(h, {"me": "me"}, 2026, nxt, drafted)
            self.assertAlmostEqual(K.prospect_extra("me", "WR")["vac"], 40 / 88)
        finally:
            K.set_prospect_inputs(None, None)

    def test_committed_params(self):
        p = K.load_params()
        if not p:
            self.skipTest("data/keepers_params.json not built")
        self.assertEqual(set(p["carryover"]), set(K.POSITIONS))
        self.assertGreaterEqual(p["rule"]["exact"], 0.85 * p["rule"]["n"])   # the cost rule fits the league's drafts
        self.assertGreater(K.pick_value(1, p)[0], K.pick_value(100, p)[0])
        for pos, m in p["carryover"].items():
            self.assertGreater(m["beta"], 0, pos)
        for pos, ex in K.PROSPECT_EXTRA.items():          # the extras are fitted, with a fill for each
            m = (p.get("prospect") or {}).get(pos)
            if m:
                self.assertEqual(set(ex), set(m.get("fill") or {}), pos)
                self.assertTrue(set(ex) <= set(m["coef"]), pos)
                if "dyn_l" in ex:
                    self.assertLess(m["coef"]["dyn_l"], 0, pos)   # a better (lower) dynasty rank projects more


class Count(unittest.TestCase):
    """The keeper count (owner, 2 Dec 2026: "Other teams have keepers and wouldn't trade for both
    ... Add a count of keeper values"): team_keepers, needs_for, mark_holders, the surplus list."""
    def league(self, their=("h1", "h2")):
        ids = ["c1", "k1", "n1", "l1", "g1", "g2", "g3", "z"]
        sp = {pid: {"position": "WR", "full_name": f"Player {pid}", "team": "KC", "birth_date": "2001-01-01"}
              for pid in ids + ["a", "h1", "h2"]}
        sp["k1"]["position"] = "K"
        picks = [{"player_id": "c1", "round": 1, "roster_id": 7}, {"player_id": "k1", "round": 10, "roster_id": 7},
                 {"player_id": "n1", "round": 5, "roster_id": 7}, {"player_id": "l1", "round": 8, "roster_id": 7, "is_keeper": True},
                 {"player_id": "g1", "round": 9, "roster_id": 7}, {"player_id": "g2", "round": 12, "roster_id": 7},
                 {"player_id": "z", "round": 3, "roster_id": 7}, {"player_id": "a", "round": 6, "roster_id": 11},
                 {"player_id": "h1", "round": 6, "roster_id": 4}, {"player_id": "h2", "round": 6, "roster_id": 4}]
        pts = {"c1": 25, "k1": 30, "n1": 22, "l1": 22, "g1": 20, "g2": 19, "g3": 18, "z": 3, "a": 18, "h1": 21, "h2": 20}
        rosters = [{"roster_id": 11, "players": ["a"]}, {"roster_id": 4, "players": list(their)},
                   {"roster_id": 7, "players": ids}]
        traded = [{"round": 5, "season": "2027", "roster_id": 11, "owner_id": 4},     # my 5th: roster 4 holds two
                  {"round": 4, "season": "2027", "roster_id": 7, "owner_id": 99},     # roster 7 has no 4th
                  {"round": 5, "season": "2027", "roster_id": 7, "owner_id": 99}]     # ... and no 5th
        return K.keepers_block(2026, rosters, picks, [], {p: {"ppg": float(v), "games": 10} for p, v in pts.items()},
                               sp, 11, names={4: "Four", 7: "Seven", 11: "Me"}, params=PARAMS,
                               kept={2025: {"l1"}, 2026: {"l1"}}, traded_picks=traded, rounds=13)

    def test_count_respects_every_keeper_rule(self):
        out = self.league()
        t = next(x for x in out["league"] if x["roster_id"] == 7)
        counted = {p["id"] for p in t["best"] + t["surplus"]}
        self.assertEqual(counted, {"g1", "g2", "g3"})     # not the first-rounder (c1), the kicker (k1), the one whose
        self.assertEqual(t["count"], 3)                   # round's pick is gone (n1), the twice-kept (l1), or z (under his pick)
        self.assertEqual(len(t["best"]), 2)
        rounds = {p["id"]: p["round"] for p in t["best"] + t["surplus"]}
        self.assertEqual(rounds, {"g1": 8, "g2": 11, "g3": 7})            # the round before; undrafted costs a 7th
        self.assertEqual([n["round"] for n in t["needs"]], sorted(p["round"] for p in t["best"]))
        self.assertNotIn("4", t["held"])
        self.assertEqual(set(t["spare"]), set(range(1, 14)) - {4, 5} - {p["round"] for p in t["best"]})
        # Sellers: three or more keeper-worthy players; the third and later are the surplus.
        self.assertEqual([(s["roster_id"], s["count"], [p["id"] for p in s["players"]]) for s in out["surplus"]],
                         [(7, 3, [t["surplus"][0]["id"]])])
        self.assertLess(t["surplus"][0]["value"], t["best"][1]["value"])
        self.assertEqual(K.league_surplus([{"roster_id": 1, "count": 2, "surplus": []}]), [])

    def test_no_pick_no_count_on_any_rows(self):
        """The engine's rows carry a value even when the round's pick is gone: the count checks the picks."""
        rows = [{"id": "x", "name": "X", "pos": "RB", "round": 4, "value": 12.0},
                {"id": "y", "name": "Y", "pos": "WR", "round": 9, "value": 5.0},
                {"id": "v", "name": "V", "pos": "WR", "round": 9, "value": -1.0}]
        t = K.team_keepers(rows, {9: 1, 10: 1})
        self.assertEqual((t["count"], [p["id"] for p in t["best"]]), (1, ["y"]))
        self.assertEqual(K.team_keepers(rows, {4: 1, 9: 1})["count"], 2)

    def test_needs_and_spare(self):
        two = [{"id": "s", "name": "Smith", "pos": "WR", "round": 6, "value": 9.0},
               {"id": "h", "name": "Hubbard", "pos": "RB", "round": 8, "value": 4.0}]
        one = K.team_keepers(two, {6: 1, 8: 1, 9: 1})
        self.assertEqual(K.needs_for(one, 6), ["Smith"])              # its only 6th, for its own keeper
        self.assertIsNone(K.needs_for(one, 9))                        # no keeper in the round: spare
        self.assertEqual(one["spare"], [9])
        self.assertIsNone(K.needs_for(K.team_keepers(two, {6: 2, 8: 1}), 6))      # two picks there: one is spare
        both = K.team_keepers([two[0], {**two[1], "round": 6}], {6: 2})           # two keepers on its two 6ths
        self.assertEqual(K.needs_for(both, 6), ["Smith", "Hubbard"])
        self.assertIsNone(K.needs_for(K.team_keepers(two, None), 6))              # picks not known: no mark
        # A second keeper on a one-pick round moves a round: that pick is needed too.
        moved = K.team_keepers([two[0], {**two[1], "round": 6, "value_at": {5: 3.0, 7: 5.0}}], {5: 1, 6: 1, 7: 1})
        self.assertEqual([(p["id"], p["cost_round"], p["round"]) for p in moved["best"]], [("s", 6, 6), ("h", 6, 5)])
        self.assertEqual(K.needs_for(moved, 5), ["Hubbard"])
        # Holders: the ones that need it last, each marked; the rest returned.
        hs = [{"roster_id": 1, "n": 1}, {"roster_id": 2, "n": 1}, {"roster_id": 3, "n": 1}]
        free = K.mark_holders(hs, {1: one, 2: K.team_keepers([], {6: 1})}, 6)
        self.assertEqual([h["roster_id"] for h in hs], [2, 3, 1])
        self.assertEqual(hs[2]["needs_for"], ["Smith"])
        self.assertTrue(hs[0]["spare"])
        self.assertNotIn("spare", hs[1])                              # not in the table: unmarked
        self.assertEqual([h["roster_id"] for h in free], [2, 3])

    def test_reacquire_names_only_holders_who_can_spare(self):
        rows = [{"id": "w", "name": "Caleb", "pos": "QB", "keepable": False, "needs_pick": 6, "par": 40.0, "value": None}]
        owned = {r: 1 for r in range(1, 14) if r != 6}
        smith = [{"id": "s", "name": "Smith", "pos": "WR", "round": 6, "value": 9.0}]
        all_ = {11: owned, 4: {6: 2}, 5: {6: 1}}
        table = {4: K.team_keepers(smith, all_[4]), 5: K.team_keepers(smith, all_[5])}
        q = K.reacquire(rows, owned, all_, 11, 2026, 12, PARAMS, names={4: "Four", 5: "Five"}, table=table)[0]
        self.assertTrue(q["worth"] and q["available"])
        self.assertEqual(q["holders_text"], "Four holds two")                 # Five needs its only one
        self.assertEqual([(h["roster_id"], h.get("needs_for")) for h in q["holders"]], [(4, None), (5, ["Smith"])])
        all_[4] = {6: 1}
        table[4] = K.team_keepers(smith, all_[4])
        q = K.reacquire(rows, owned, all_, 11, 2026, 12, PARAMS, names={4: "Four", 5: "Five"}, table=table)[0]
        self.assertTrue(q["worth"])
        self.assertFalse(q["available"])
        self.assertEqual(q["holders_text"], K.NO_SPARE)
        self.assertTrue(q["text"].startswith("No team can spare a 2027 6th to keep Caleb"))
        self.assertIn("Five needs it for Smith", q["text"])

    def test_verdict_says_when_no_team_can_spare_the_pick(self):
        out = self.league()                       # roster 4 holds two 5ths and keeps two players on them
        four = next(x for x in out["league"] if x["roster_id"] == 4)
        self.assertEqual((four["count"], four["held"]["5"], len(four["needs"][0]["players"])), (2, 2, 2))
        self.assertNotIn(5, four["spare"])
        q = out["reacquire"][0]
        self.assertTrue(q["worth"])
        self.assertFalse(q["available"])
        self.assertEqual(out["verdict"], "No team can spare a 5th for Player a: keep nobody.")
        self.assertFalse(out["mine"][0]["reacquire"]["worth"])
        ok = self.league(their=("h1",))           # one keeper on two 5ths: one is spare
        self.assertTrue(ok["reacquire"][0]["available"])
        self.assertIn(5, next(x for x in ok["league"] if x["roster_id"] == 4)["spare"])
        self.assertTrue(ok["verdict"].startswith("Keep nobody"))
        self.assertIn("Four holds two", ok["reacquire"][0]["text"])
        self.assertEqual(K.verdict([{"name": "Smith"}], [], 2, [{"round": 6, "keep": ["w"], "players": [{"id": "w", "name": "Caleb"}]}]),
                         "No team can spare a 6th for Caleb: keep Smith only; no one else beats his pick.")

    def test_verdict_says_when_league_history_was_not_checked(self):
        """Audit, Dec 2026: with the league history missing (trades.gather_inputs failed, so no
        previous draft and no traded picks), the block fell back to this season's keepers alone and
        no pick check, and the verdict could name a player kept two seasons in a row, or one whose
        round's pick is gone, with nothing on the page saying so (the page ignores `checked`)."""
        full = self.league()
        self.assertTrue(full["checked"]["consecutive"] and full["checked"]["picks"])
        self.assertNotIn("Not checked", full["verdict"])
        sp = {"a": {"position": "WR", "full_name": "Player a", "team": "KC", "birth_date": "2001-01-01"}}
        args = ([{"roster_id": 11, "players": ["a"]}], [{"player_id": "a", "round": 6, "roster_id": 11}], [],
                {"a": {"ppg": 18.0, "games": 10}}, sp, 11)
        bare = K.keepers_block(2026, *args, params=PARAMS)
        self.assertEqual(bare["checked"], {"consecutive": False, "picks": False})
        self.assertIn("Not checked this build: the two-seasons-in-a-row limit or traded-away picks", bare["verdict"])
        self.assertTrue(bare["verdict"].startswith("Keep Player a"))
        # The season before must be there: a gap in the drafts read (2024, 2026) can't check 2025 + 2026.
        gap = K.keepers_block(2026, *args, params=PARAMS, kept={2024: set(), 2026: set()},
                              traded_picks=[], rounds=13)
        self.assertEqual(gap["checked"], {"consecutive": False, "picks": True})
        self.assertIn("Not checked this build: the two-seasons-in-a-row limit (", gap["verdict"])

    def test_verdict_names_the_keeper_a_pick_trade_back_would_allow(self):
        """Audit, Dec 2026: the hero said "Keep nobody: no one beats his pick" (or "Keep Smith only; no
        one else beats his pick") right above "Trade for a 2027 6th, worth it" for a keeper whose pick
        was traded away. With a worth-it, available trade back, the line says whom to keep with it."""
        sp = {pid: {"position": "WR", "full_name": f"Player {pid}", "team": "KC", "birth_date": "2001-01-01"}
              for pid in "abcdef"}
        pts = {"a": {"ppg": 18.0, "games": 10}, "b": {"ppg": 9.0, "games": 10}, "c": {"ppg": 22.0, "games": 10},
               "d": {"ppg": 14.0, "games": 10}, "e": {"ppg": 5.0, "games": 3}}
        rosters = [{"roster_id": 11, "players": list("abcdef")}, {"roster_id": 4, "players": []}]
        out = K.keepers_block(2026, rosters, PICKS, TX, pts, sp, 11, params=PARAMS, kept={2025: {"b"}, 2026: {"b"}},
                              traded_picks=[{"round": 5, "season": "2027", "roster_id": 11, "owner_id": 4}], rounds=13)
        q = out["reacquire"][0]
        self.assertTrue(q["worth"] and q["available"])
        self.assertEqual(out["best"], [])
        self.assertEqual(out["verdict"], "Keep nobody on the picks you hold; with a 2027 5th traded back, keep Player a.")
        self.assertNotIn("no one beats", out["verdict"])
        back = [{"round": 6, "season": 2027, "keep": ["w"], "best_with": ["s", "w"],
                 "players": [{"id": "w", "name": "Caleb"}]}]
        self.assertEqual(K.verdict([{"id": "s", "name": "Smith"}], [{"id": "s", "name": "Smith"}], 2, None, back),
                         "Keep Smith only; with a 2027 6th traded back, keep Smith and Caleb.")
        # Two picks in the round (two keepers there): the line says two, as the trade text does.
        two = [{**back[0], "picks_needed": 2, "best_with": ["w", "v"],
                "players": [{"id": "w", "name": "Caleb"}, {"id": "v", "name": "Vic"}]}]
        self.assertEqual(K.verdict([], [], 2, None, two),
                         "Keep nobody on the picks you hold; with two 2027 6ths traded back, keep Caleb and Vic.")
        # Nothing worth trading back: the line is unchanged.
        self.assertEqual(K.verdict([{"id": "s", "name": "Smith"}], [], 2, None, []),
                         "Keep Smith only; no one else beats his pick.")

    def test_rollover_warning_once_sleeper_renews_the_league(self):
        """Audit, Dec 2026: config.json names the 2026 league; once Sleeper renews it, off-season pick
        trades, roster moves and keepers happen in the 2027 league, which the build can't see (Sleeper
        links leagues only backwards). The build finds the renewal and the page says the board is behind."""
        class F:
            def __init__(self, leagues):
                self.leagues, self.paths = leagues, []

            def sleeper_cached(self, path, max_age):
                self.paths.append(path)
                return self.leagues
        done = {"league_id": "L26", "season": "2026", "status": "complete"}
        f = F([{"league_id": "other", "previous_league_id": "X"}, {"league_id": "L27", "previous_league_id": "L26"}])
        nxt = K.successor_league(f, done, "u1")
        self.assertEqual(nxt["league_id"], "L27")
        self.assertEqual(f.paths, ["/user/u1/leagues/nfl/2027"])
        w = K.rollover_warning(done, nxt)
        self.assertIn("Sleeper has opened the 2027 league", w)
        self.assertIn("keeper verdicts", w)
        self.assertIsNone(K.successor_league(F([{"league_id": "x", "previous_league_id": "other"}]), done, "u1"))
        live = F([{"league_id": "L27", "previous_league_id": "L26"}])
        self.assertIsNone(K.successor_league(live, {**done, "status": "in_season"}, "u1"))   # not finished: no call
        self.assertEqual(live.paths, [])
        self.assertIsNone(K.successor_league(live, done, None))
        self.assertIsNone(K.rollover_warning(done, None))

    def test_rows_and_count_built_once_a_build(self):
        cache = {}
        a = self.league()
        sp = {"a": {"position": "WR", "full_name": "Player a"}}
        out = K.keepers_block(2026, [{"roster_id": 11, "players": ["a"]}], [], [], {}, sp, 11, params=PARAMS, cache=cache)
        self.assertEqual(set(cache) - {"fa_pool", "fa_rows"}, {"rows", "table"})   # free agents: the gamble list
        cache["table"][11]["count"] = 42          # a second team's board reads the shared table
        again = K.keepers_block(2026, [{"roster_id": 11, "players": ["a"]}], [], [], {}, sp, 11, params=PARAMS,
                                cache=cache)
        self.assertEqual(again["league"][0]["count"], 42)
        again["mine"][0]["x"] = 1
        self.assertNotIn("x", cache["rows"][11][0])            # the shared rows stay as built
        self.assertNotIn("dynasty", out["mine"][0])
        self.assertTrue(a["league"])


class Option(unittest.TestCase):
    """Keeper value as an option (owner, 4 Dec 2026: "Douglas is a keeper ... Possible keepers should
    not be a drop candidate"; reports/research_keeper_option.md)."""

    def test_known_normal_values(self):
        self.assertAlmostEqual(K.option_value(0.0, 1.0), 1 / math.sqrt(2 * math.pi), places=9)
        self.assertAlmostEqual(K.p_worth(0.0, 10.0), 0.5)
        self.assertAlmostEqual(K.p_worth(-10.0, 10.0), 0.158655, places=5)       # Phi(-1)
        self.assertAlmostEqual(K.option_value(-10.0, 10.0), 10 * (0.241971 - 0.158655), places=4)
        self.assertAlmostEqual(K.option_value(-9.1, 39.1), 11.5, delta=0.1)       # the brief's normal on (value, sd)
        self.assertAlmostEqual(K.option_value(50.0, 10.0), 50.0, places=3)        # deep in the money: the mean
        self.assertGreater(K.option_value(-9.1, 39.1), max(-9.1, 0.0))

    def test_sd_zero_and_very_negative(self):
        self.assertEqual(K.option_value(5.0, 0.0), 5.0)
        self.assertEqual(K.option_value(-5.0, 0.0), 0.0)
        self.assertEqual((K.p_worth(5.0, 0.0), K.p_worth(-5.0, 0.0)), (1.0, 0.0))
        self.assertAlmostEqual(K.option_value(-1000.0, 10.0), 0.0, places=12)
        self.assertAlmostEqual(K.p_worth(-1000.0, 10.0), 0.0, places=12)
        self.assertGreaterEqual(K.option_value(-1000.0, 10.0), 0.0)

    def row(self, pid, margin, sd=40.0, **kw):
        return {"id": pid, "pos": "WR", "keep_round": 10, "keepable": True, "margin": margin, "sd_proj": sd, **kw}

    def test_possible_keeper_never_loses_nothing(self):
        """A possible keeper's loss is > 0 whenever his option is > 0, even below the pick on the mean,
        and even behind two better keepers; max(0, mean) would make him free to drop."""
        rows = [self.row("long", -15.0), self.row("a", 60.0), self.row("b", 45.0)]
        for x in rows:
            x.update(K.option_fields(x["margin"], x["sd_proj"]))
            x["possible"] = K.possible(x)
        self.assertTrue(rows[0]["possible"])                       # p_worth about 35%
        self.assertGreater(rows[0]["option"], 0)
        kc = {"rows": rows, "keep": 2}
        self.assertGreater(K.keeper_loss(kc, "long"), 0.5)
        self.assertTrue(K.is_possible_keeper(kc, "long"))
        alone = {"rows": [rows[0]], "keep": 2}
        self.assertAlmostEqual(K.keeper_loss(alone, "long"), rows[0]["option"], delta=0.6)   # alone: his option
        self.assertGreater(K.keeper_loss(alone, "long"), 0.0)
        # deterministic: the same rows give the same losses, in any order
        self.assertEqual(K.keeper_losses(rows), K.keeper_losses(list(reversed(rows))))

    def test_exact_best_two_loss(self):
        """With no uncertainty the loss is the best-two arithmetic: a top-two player loses his value
        over the third best; the third loses nothing."""
        rows = [self.row("a", 50.0, 0.0), self.row("b", 30.0, 0.0), self.row("c", 10.0, 0.0)]
        self.assertEqual(K.keeper_losses(rows, 2, draws=50), {"a": 40.0, "b": 20.0, "c": 0.0})
        self.assertEqual(K.keeper_losses(rows[:2], 2, draws=50), {"a": 50.0, "b": 30.0})

    def test_rules_bar_a_possible_keeper(self):
        base = {"pos": "WR", "keep_round": 10, "keepable": True, "p_worth": 0.4}
        self.assertTrue(K.possible(base))
        self.assertFalse(K.possible({**base, "pos": "K"}))
        self.assertFalse(K.possible({**base, "keep_round": None}))                # a first-rounder
        self.assertFalse(K.possible({**base, "keepable": False}))                 # the two-season limit
        self.assertTrue(K.possible({**base, "keepable": False, "needs_pick": 10}))
        self.assertFalse(K.possible({**base, "p_worth": K.POSSIBLE_P - 0.01}))
        self.assertTrue(K.possible({**base, "p_worth": K.POSSIBLE_P}))
        self.assertEqual(K.keeper_losses([{**self.row("k", 50.0), "pos": "K"},
                                          {**self.row("lim", 50.0), "keepable": False}]), {})

    def test_rows_carry_the_option(self):
        """Every keeper row has margin/option/p_worth/possible; the option is on the margin before the
        replacement floor (not on value, which is floored at -pick), and the verdict stays on the mean."""
        sp = {pid: {"position": "WR", "full_name": f"Player {pid}", "team": "KC", "birth_date": "2001-01-01"}
              for pid in "abd"}
        pts = {"a": {"ppg": 18.0, "games": 10}, "b": {"ppg": 9.0, "games": 10}, "d": {"ppg": 11.0, "games": 10}}
        out = K.keepers_block(2026, [{"roster_id": 11, "players": list("abd")}], PICKS, TX, pts, sp, 11, params=PARAMS)
        for x in out["mine"]:
            self.assertIn("option", x)
            self.assertAlmostEqual(x["margin"], round(x["proj_par"] - x["pick_value"], 1), delta=0.11)
            self.assertAlmostEqual(x["option"], K.option_value(x["margin"], x["sd_proj"]), delta=0.06)
            self.assertAlmostEqual(x["p_worth"], K.p_worth(x["margin"], x["sd_proj"]), delta=0.001)
            self.assertEqual(x["possible"], x["p_worth"] >= K.POSSIBLE_P)
            self.assertGreaterEqual(x["option"], max(x["value"], 0.0) - 0.06)
            self.assertEqual(x.get("keeper_loss", 0.0) > 0, x["option"] > 0.05)
        self.assertEqual(out["possible"], [x["id"] for x in out["mine"] if x["possible"]])
        self.assertTrue(all(out_v["value"] > 0 for out_v in out["mine"] if out_v["id"] in out["best"]))


class Pickup(unittest.TestCase):
    """A free agent's keeper facts for the team that would add him (owner, 2 Dec 2026: "Get him and
    maybe keep for a 10th next year?"): keepers.pickup, the row a rostered player gets."""
    FA_PICKS = PICKS + [{"player_id": "fa11", "round": 11, "roster_id": 4, "is_keeper": False},
                        {"player_id": "fa1", "round": 1, "roster_id": 4, "is_keeper": False},
                        {"player_id": "fa5", "round": 5, "roster_id": 4, "is_keeper": False}]
    SP = {"position": "WR", "team": "MIA", "full_name": "Free Agent", "birth_date": "2003-01-01"}
    PTS = {"fa11": {"ppg": 17.0, "games": 12}, "fa1": {"ppg": 17.0, "games": 12}, "fau": {"ppg": 17.0, "games": 12},
           "fa5": {"ppg": 17.0, "games": 12}, "k": {"ppg": 9.0, "games": 12}}
    OWNED = {r: 1 for r in range(1, 14)}

    def pick(self, pid, rows=(), owned=OWNED, sp=None, kept=None, tx=TX):
        return K.pickup(pid, sp or self.SP, list(rows), owned, self.FA_PICKS, tx, self.PTS, 2026, 12, PARAMS, kept)

    def mine(self, *values):
        return [{"id": f"m{i}", "name": f"M{i}", "pos": "WR", "value": v, "cost_round": 3 + i, "keepable": True}
                for i, v in enumerate(values)]

    def test_round_11_keeps_at_10_and_the_round_survives_the_drop(self):
        tx = TX + [{"status": "complete", "type": "waiver", "leg": 3, "adds": {"fa11": 4}},
                   {"status": "complete", "type": "free_agent", "leg": 9, "drops": {"fa11": 4}, "adds": None}]
        k = self.pick("fa11", tx=tx)
        self.assertEqual((k["round"], k["keepable"], k["needs_pick"]), (10, True, None))
        self.assertIn("drafted in round 11", k["why"])
        # The roster's own value: player_value at a round-10 pick.
        v = K.player_value("fa11", "WR", self.SP, self.PTS["fa11"], 10, 2026, 12, PARAMS)["value"]
        self.assertEqual(k["value"], v)
        self.assertGreater(v, 0)

    def test_undrafted_keeps_at_7(self):
        k = self.pick("fau")
        self.assertEqual((k["round"], k["keepable"]), (K.FA_ROUND, True))
        self.assertLess(k["value"], self.pick("fa11")["value"])        # a 7th costs more than a 10th

    def test_a_first_rounder_and_a_kicker_are_not_keepable(self):
        k = self.pick("fa1")
        self.assertEqual((k["round"], k["value"], k["keepable"], k["gain"]), (None, None, False, 0.0))
        k = self.pick("k", sp={"position": "K", "team": "MIA"})
        self.assertEqual((k["round"], k["keepable"], k["gain"]), (None, False, 0.0))

    def test_the_two_season_limit_follows_him(self):
        k = self.pick("fa11", kept={2025: {"fa11"}, 2026: {"fa11"}})
        self.assertFalse(k["keepable"])
        self.assertEqual(k["gain"], 0.0)

    def test_gain_only_over_my_second_keeper(self):
        v = self.pick("fa11")["value"]
        self.assertEqual(self.pick("fa11")["gain"], v)                               # two empty spots
        self.assertEqual(self.pick("fa11", self.mine(v + 30))["gain"], v)            # one empty spot
        self.assertEqual(self.pick("fa11", self.mine(v + 30, v + 5))["gain"], 0.0)   # doesn't beat my second
        self.assertEqual(self.pick("fa11", self.mine(v + 30, v - 5))["gain"], 5.0)   # beats him by 5
        self.assertEqual(self.pick("fa11", self.mine(v + 30, -4.0))["gain"], v)      # my "second" isn't worth his pick

    def test_gain_needs_the_pick(self):
        owned = {r: 1 for r in range(1, 14) if r != 10}
        k = self.pick("fa11", owned=owned)
        self.assertEqual((k["round"], k["keepable"], k["needs_pick"], k["gain"]), (10, False, 10, 0.0))
        self.assertEqual(k["value"], self.pick("fa11")["value"])     # still said: what a 10th would be worth
        self.assertIn("traded away", k["why"])

    def test_the_roster_row_and_the_free_agent_row_are_one_function(self):
        roster = {"roster_id": 4, "players": ["fa5"]}
        sps = {"fa5": self.SP}
        row = K.player_rows(2026, roster, self.FA_PICKS, TX, self.PTS, sps, PARAMS, 12, None, self.OWNED)[0]
        k = self.pick("fa5")
        self.assertEqual((k["round"], k["value"]), (row["cost_round"], row["value"]))


class Gamble(unittest.TestCase):
    """The gamble-on list (owner, 4 Dec 2026: "if not many keepers are viable, there can also be a
    gamble on list ... Little hit in late rounds"): late-round long shots, mine and free agents."""

    def row(self, pid, rnd, option, p=0.1, pos="WR", **kw):
        return {"id": pid, "name": f"P {pid}", "pos": pos, "keep_round": rnd, "keepable": True,
                "option": option, "p_worth": p, "possible": p >= K.POSSIBLE_P, **kw}

    def test_open_below_two_possible_keepers_folded_at_two(self):
        """Always built; open with fewer possible keepers than spots, folded at 2+ (a needs-a-pick
        possible keeper counts toward the 2)."""
        late = [self.row("a", 10, 3.0), self.row("b", 7, 5.0)]
        self.assertTrue(K.gamble_open(late))
        one = late + [self.row("p1", 5, 30.0, p=0.6)]
        self.assertTrue(K.gamble_open(one))
        self.assertEqual([x["id"] for x in K.gamble_list(one, [])], ["b", "a"])       # the possible one isn't listed
        two = one + [self.row("p2", 6, 25.0, p=0.4, keepable=False, needs_pick=6)]
        self.assertFalse(K.gamble_open(two))
        self.assertEqual([x["id"] for x in K.gamble_list(two, [self.row("f", 12, 9.0)])], ["f", "b", "a"])

    def test_excludes_kdef_early_rounds_and_blocked(self):
        mine = [self.row("k", 10, 9.0, pos="K"), self.row("d", 10, 9.0, pos="DEF"), self.row("r6", 6, 9.0),
                self.row("lim", 10, 9.0, keepable=False), self.row("np", 10, 9.0, keepable=False, needs_pick=10),
                self.row("fr", None, 9.0), self.row("ok", 7, 1.0)]
        fa = [self.row("fk", 12, 9.0, pos="K"), self.row("f5", 5, 9.0), self.row("fok", 13, 2.0),
              self.row("fposs", 8, 0.5, p=0.5)]                 # a free agent who is a possible keeper stays
        out = K.gamble_list(mine, fa)
        self.assertEqual([x["id"] for x in out], ["fok", "ok", "fposs"])
        self.assertEqual([x["src"] for x in out], ["fa", "mine", "fa"])

    def test_ranked_by_option_and_capped(self):
        rows = [self.row(f"m{i}", 7 + i % 6, float(i), p=0.01 * i) for i in range(12)]
        out = K.gamble_list(rows[:6], rows[6:])
        self.assertEqual(len(out), K.GAMBLE_MAX)
        self.assertEqual([x["option"] for x in out], sorted((float(i) for i in range(12)), reverse=True)[:K.GAMBLE_MAX])

    def test_honest_odds_text(self):
        self.assertEqual(K.gamble_odds(0.061, 10), "about 6% to beat a 10th-round pick")
        self.assertEqual(K.gamble_odds(0.004, 8), "under 1% to beat an 8th-round pick")
        self.assertEqual(K.gamble_list([self.row("a", 11, 2.0, p=0.12)], [])[0]["odds"],
                         "about 12% to beat an 11th-round pick")

    def test_block_lists_free_agents_on_the_pickup_path(self):
        """keepers_block adds `gamble` from my rows and the free agents (player_row with no roster, the
        row pickup reads); a rostered player of another team is never a free agent."""
        picks = PICKS + [{"player_id": "fa11", "round": 11, "roster_id": 4, "is_keeper": False}]
        sp = {pid: {"position": "WR", "full_name": f"Player {pid}", "team": "KC", "birth_date": "2002-01-01"}
              for pid in ("a", "e", "fa11", "fau")}
        sp["kk"] = {"position": "K", "full_name": "Kicker", "team": "KC"}
        pts = {"a": {"ppg": 6.0, "games": 10}, "e": {"ppg": 9.0, "games": 10}, "fa11": {"ppg": 9.0, "games": 10},
               "fau": {"ppg": 7.0, "games": 10}, "kk": {"ppg": 9.0, "games": 10}}
        rosters = [{"roster_id": 11, "players": ["a"]}, {"roster_id": 4, "players": ["e"]}]
        out = K.keepers_block(2026, rosters, picks, [], pts, sp, 11, params=PARAMS)
        g = out.get("gamble") or []
        self.assertEqual({x["id"] for x in g if x["src"] == "fa"}, {"fa11", "fau"})
        fa11 = next(x for x in g if x["id"] == "fa11")
        k = K.pickup("fa11", sp["fa11"], out["mine"], None, picks, [], pts, 2026, 12, PARAMS)
        self.assertEqual((fa11["round"], fa11["option"], fa11["p_worth"]), (10, k["option"], k["p_worth"]))
        self.assertEqual([x["option"] for x in g], sorted((x["option"] for x in g), reverse=True))
        self.assertIn("long-shot", out["gamble_note"])
        self.assertTrue(out["gamble_open"])


class Stash(unittest.TestCase):
    """Keeper stashes (owner, 7 Dec 2026: "get someone on waivers that could be kept for 7th round in
    next year's draft"): free agents at the round they'd cost, valued for my keepers net of the drop."""

    def row(self, pid, rnd, margin, sd=40.0, pos="WR", keepable=True, **kw):
        p = K.p_worth(margin, sd)
        return {"id": pid, "name": f"P {pid}", "pos": pos, "keep_round": rnd, "cost_round": rnd if keepable else None,
                "keepable": keepable, "margin": margin, "sd_proj": sd, "value": margin,
                "option": round(K.option_value(margin, sd), 1), "p_worth": round(p, 3), **kw}

    def fa_rows(self, picks, pts, sps):
        rosters = [{"roster_id": 11, "players": ["a"]}, {"roster_id": 4, "players": ["e"]}]
        return K.free_agent_rows({}, rosters, picks, [], pts, sps, 2026, 12, PARAMS, None, None, min_round=1)

    def test_undrafted_free_agent_costs_round_7_and_a_drafted_one_his_own_round(self):
        picks = PICKS + [{"player_id": "fa4", "round": 4, "roster_id": 4, "is_keeper": False},
                         {"player_id": "fa1", "round": 1, "roster_id": 4, "is_keeper": False}]
        sps = {pid: {"position": "WR", "full_name": f"Player {pid}", "team": "KC", "birth_date": "2002-01-01"}
               for pid in ("a", "e", "fa4", "fa1", "fau")}
        sps["kk"] = {"position": "K", "full_name": "Kicker", "team": "KC"}
        sps["dd"] = {"position": "DEF", "full_name": "Defense", "team": "KC"}
        pts = {pid: {"ppg": 9.0, "games": 10} for pid in sps}
        rows = {x["id"]: x for x in self.fa_rows(picks, pts, sps)}
        self.assertEqual(rows["fau"]["keep_round"], K.FA_ROUND)        # undrafted: a 7th
        self.assertEqual(rows["fa4"]["keep_round"], 3)                 # drafted in the 4th: his own round less one
        self.assertNotIn("kk", rows)                                   # K and DEF never
        self.assertNotIn("dd", rows)
        self.assertNotIn("fa1", rows)                                  # a first-rounder has no keep round
        self.assertNotIn("e", rows)                                    # rostered elsewhere: not a free agent
        # The gamble list's own pool (7th or later) is unchanged and cached apart.
        g = K.free_agent_rows({}, [{"roster_id": 11, "players": []}], picks, [], pts, sps, 2026, 12, PARAMS, None, None)
        self.assertNotIn("fa4", {x["id"] for x in g})

    def test_kdef_and_first_rounders_never_listed_even_with_a_row(self):
        fa = [self.row("k", 7, 30.0, pos="K"), self.row("d", 7, 30.0, pos="DEF"), self.row("fr", None, 30.0),
              self.row("ok", 7, 30.0)]
        out = K.stash_list([], fa)
        self.assertEqual([x["id"] for x in out["rows"]], ["ok"])

    def test_blocked_or_just_dropped_not_listed(self):
        fa = [self.row("np", 7, 30.0, keepable=False, needs_pick=7), self.row("gone", 7, 30.0), self.row("ok", 7, 20.0)]
        self.assertEqual([x["id"] for x in K.stash_list([], fa, exclude={"gone"})["rows"]], ["ok"])

    def test_contender_beats_my_second_keeper_cheap_is_late(self):
        mine = [self.row("k1", 5, 40.0), self.row("k2", 6, 20.0)]
        fa = [self.row("big", 3, 35.0), self.row("late", 9, -60.0), self.row("early_long", 3, -60.0)]
        out = K.stash_list(mine, fa)
        kinds = {x["id"]: x["kind"] for x in out["rows"]}
        self.assertEqual(kinds.get("big"), "contender")          # in my best two a good share of the time
        self.assertEqual(kinds.get("late"), "cheap")             # a 9th: a long shot that costs little
        self.assertNotIn("early_long", kinds)                    # a 3rd-round long shot is neither
        self.assertEqual(out["second"]["id"], "k2")
        self.assertEqual([k["id"] for k in out["keepers"]], ["k1", "k2"])

    def test_two_sure_keepers_leave_no_room(self):
        mine = [self.row("k1", 5, 200.0, sd=10.0), self.row("k2", 6, 180.0, sd=10.0)]
        out = K.stash_list(mine, [self.row("fa", 7, 5.0)])
        self.assertEqual(out["rows"], [])
        self.assertEqual(out["qualified"], 0)

    def test_ranked_by_option_and_capped_at_five(self):
        fa = [self.row(f"f{i}", 7 + i % 5, float(-40 + 8 * i)) for i in range(9)]
        out = K.stash_list([], fa)
        self.assertEqual(len(out["rows"]), K.STASH_MAX)
        self.assertEqual(out["qualified"], 9)
        opts = [x["option"] for x in out["rows"]]
        self.assertEqual(opts, sorted(opts, reverse=True))
        self.assertEqual(out["rows"][0]["id"], "f8")

    def test_the_drop_counts_against_the_stash(self):
        """Adds is net of the drop's own keeper chance: dropping a possible keeper for a stash adds less."""
        mine = [self.row("k1", 5, 40.0), self.row("bench", 7, 10.0)]
        fa = self.row("fa", 7, 10.0)
        free = K.stash_odds(mine, fa, 2, None)["adds"]
        net = K.stash_odds(mine, fa, 2, "bench")["adds"]
        self.assertLess(net, free)
        self.assertAlmostEqual(K.stash_odds(mine, fa, 2, "bench")["adds"], net)   # seeded: the same every build

    def test_headline(self):
        self.assertEqual(K.stash_line(7, 0.123), "7th-round keeper: 12% worth it")
        self.assertEqual(K.stash_line(3, 0.004), "3rd-round keeper: under 1% worth it")


class Last6Switch(unittest.TestCase):
    """Last-6 opportunity share in place of last-4 (reports/research_keeper_last6.md): wired, switched off."""
    COEF = {"intercept": 30.0, "ppg": 3.0, "games": 1.0, "capital": -6.0, "rookie": 0.0, "team_off": 1.0,
            "trend": 0.0, "osh_s": 150.0}
    FEATS = {"ppg": 8.0, "games": 12.0, "capital": 4.0, "rookie": 1.0, "team_off": 0.0, "trend": 0.0,
             "osh_s": 0.10, "osh_l4": 0.20, "osh_l6": 0.12}

    def params(self, l6=True):
        P = {"prospect": {p: {"coef": {**self.COEF, "osh_l4": 170.0}, "sd": 40.0, "n": 400} for p in ("RB", "WR", "TE")}}
        if l6:
            P[K.L6_KEY] = {p: {"coef": {**self.COEF, "osh_l6": 180.0}, "sd": 41.0, "n": 400} for p in ("WR", "TE")}
        return P

    def on(self, pos=("WR", "TE")):
        old = K.KEEPER_L6_POS
        K.KEEPER_L6_POS = pos
        self.addCleanup(setattr, K, "KEEPER_L6_POS", old)

    def test_off_by_default_serves_todays_model(self):
        self.assertEqual(K.KEEPER_L6_POS, ())                   # a switch changes only on the owner's word
        base = 30.0 + 24.0 + 12.0 - 24.0 + 15.0
        for pos in ("WR", "TE", "RB"):
            self.assertIn("osh_l4", K.prospect_feature_list(pos))
            self.assertNotIn("osh_l6", K.prospect_feature_list(pos))
            p, sd = K.prospect_project(pos, self.FEATS, self.params())
            self.assertAlmostEqual(p, base + 170.0 * 0.20)      # the last-4 share, the last-6 fit ignored
            self.assertEqual(sd, 40.0)

    def test_on_reads_the_last6_fit_at_named_positions_only(self):
        self.on(("WR",))
        base = 30.0 + 24.0 + 12.0 - 24.0 + 15.0
        p, sd = K.prospect_project("WR", self.FEATS, self.params())
        self.assertAlmostEqual(p, base + 180.0 * 0.12)
        self.assertEqual(sd, 41.0)
        self.assertEqual(K.prospect_project("WR", {**self.FEATS, "osh_l4": 0.9}, self.params())[0], p)   # last 4 unread
        self.assertAlmostEqual(K.prospect_project("TE", self.FEATS, self.params())[0], base + 170.0 * 0.20)
        self.assertIn("osh_l6", K.prospect_feature_list("WR"))
        self.assertNotIn("osh_l4", K.prospect_feature_list("WR"))
        self.assertIn("osh_l4", K.prospect_feature_list("TE"))
        self.assertEqual(K.prospect_feature_list("TE", l6=True).count("osh_l6"), 1)

    def test_on_without_a_last6_fit_keeps_todays(self):
        self.on()
        base = 30.0 + 24.0 + 12.0 - 24.0 + 15.0
        self.assertAlmostEqual(K.prospect_project("WR", self.FEATS, self.params(l6=False))[0], base + 170.0 * 0.20)
        P = self.params()
        P[K.L6_KEY]["WR"] = {"coef": {**self.COEF, "osh_l4": 170.0}, "sd": 1.0, "n": 1}      # not a last-6 fit
        self.assertAlmostEqual(K.prospect_project("WR", self.FEATS, P)[0], base + 170.0 * 0.20)
        self.on(("RB", "WR"))                                   # RB has no last-6 fit: today's
        self.assertAlmostEqual(K.prospect_project("RB", self.FEATS, self.params())[0], base + 170.0 * 0.20)

    def test_last6_share_and_feature(self):
        import own_model as OM

        def st(g, pos, w, tgt=0, car=0):
            return {"player_id": g, "position": pos, "season": "2026", "week": str(w), "season_type": "REG",
                    "team": "T0", "carries": str(car), "targets": str(tgt), "fantasy_points_ppr": str(tgt)}
        pw = [st("me", "WR", w, 2 if w <= 4 else 8) for w in range(1, 9)] + \
             [st("mate", "WR", w, 8 if w <= 4 else 2) for w in range(1, 9)] + [st("rb", "RB", w, 0, 10) for w in range(1, 9)]
        h = OM.History({2026: pw}, [{"season": "2026", "week": str(w), "game_type": "REG", "home_team": "T0",
                                     "away_team": "T1"} for w in range(1, 10)])
        u = K.opportunity_share(h, "me", 2026)
        self.assertAlmostEqual(u["osh_l6"], 36 / 120)           # weeks 3-8: 2, 2, 8, 8, 8, 8 of 20 a week
        self.assertAlmostEqual(u["osh_l4"], 32 / 80)
        f = K.prospect_features(8.0, 8, 9.0, 177, True, 0.0, u)
        self.assertAlmostEqual(f["osh_l6"], 0.3)
        self.assertEqual(K.prospect_features(8.0, 8, 9.0, 177, True, 0.0)["osh_l6"], 0.0)

    def test_served_params_hold_both_fits(self):
        P = K.load_params()
        for pos in K.L6_OK_POS:
            if pos not in (P.get("prospect") or {}):
                continue
            self.assertIn("osh_l4", P["prospect"][pos]["coef"])
            self.assertNotIn("osh_l6", P["prospect"][pos]["coef"])
            c = P[K.L6_KEY][pos]["coef"]
            self.assertIn("osh_l6", c)
            self.assertNotIn("osh_l4", c)
            self.assertEqual(set(c) - {"osh_l6"}, set(P["prospect"][pos]["coef"]) - {"osh_l4"})
        self.assertFalse(set(P.get(K.L6_KEY) or {}) - set(K.L6_OK_POS))


if __name__ == "__main__":
    unittest.main()
