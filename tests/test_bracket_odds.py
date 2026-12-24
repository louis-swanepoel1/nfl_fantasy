"""Offline tests for league odds in the playoff weeks (scripts/bracket_odds.py, league_sim.bracket_block)
and what reads them: stakes, bid weights, keeper-stash costs, picker records. No network.

Bracket shapes are Sleeper's (tests/test_bracket.py LIVE_2026: this league during Week 14 of 2026,
seeds 8, 7, 9, 3, 5, 2 in the winners bracket with 8 and 7 on byes; the toilet bowl 10 v 11 and 1 v 6
with 4 and 12 on byes), with results filled in for later states.
"""
import copy
import hashlib
import json
import sys
import unittest
import unittest.mock
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import bid_value  # noqa: E402
import bracket_odds as BO  # noqa: E402
import league_boards  # noqa: E402
import league_sim as LS  # noqa: E402
import stakes  # noqa: E402
from test_bracket import LIVE_2026  # noqa: E402
from test_league_sim import SETTINGS, TEAMS, round_robin  # noqa: E402
from test_sim import PARAMS  # noqa: E402

ST = {"playoff_week_start": 15, "playoff_teams": 6, "playoff_round_type": 0, "playoff_seed_type": 1}
SEEDS = [8, 7, 9, 3, 5, 2, 1, 11, 10, 6, 12, 4]          # 2026: division winners 8, 7, 9 first


def dists(weeks=(15, 16, 17), means=None, sd=25.0):
    means = means or {t: 100.0 for t in SEEDS}
    return {w: {t: (means[t], sd) for t in SEEDS} for w in weeks}


def run(brackets, week=15, n=3000, **kw):
    kw.setdefault("views", SEEDS)
    d = kw.pop("dists", None) or dists()
    return BO.simulate(brackets, SEEDS, d, kw.pop("settings", ST), week, n=n, seed=3, **kw)


def decided(b, kind, m, w, l):
    g = next(x for x in b[kind] if x["m"] == m)
    g.update(t1=g.get("t1") or w, t2=g.get("t2") or l, w=w, l=l)
    return b


def after_round1(w1=(3, 5), w2=(9, 2), l1=(11, 10), l2=(1, 6)):
    """Round 1 played: (went on, went out) per game. In the toilet bowl `w` goes on with the lower score."""
    b = copy.deepcopy(LIVE_2026)
    decided(b, "winners", 1, *w1)
    decided(b, "winners", 2, *w2)
    decided(b, "losers", 1, *l1)
    decided(b, "losers", 2, *l2)
    return b


def swing_of(res, team, week):
    return next(s for s in res["views"][team] if s["week"] == week)


class Sums(unittest.TestCase):
    def test_each_place_sums_to_one_and_brackets_split_the_league(self):
        r = run(LIVE_2026)
        self.assertAlmostEqual(sum(x["title_prob"] for x in r["teams"].values()), 1.0, places=3)
        self.assertAlmostEqual(sum(x["last_prob"] for x in r["teams"].values()), 1.0, places=3)
        for t in (8, 7, 9, 3, 5, 2):
            self.assertEqual((r["teams"][t]["playoff_prob"], r["teams"][t]["last_prob"]), (1.0, 0.0))
        for t in (1, 11, 10, 6, 12, 4):
            self.assertEqual((r["teams"][t]["playoff_prob"], r["teams"][t]["title_prob"]), (0.0, 0.0))
        self.assertEqual({t for t, x in r["teams"].items() if x["bye_prob"] == 1.0}, {8, 7})
        self.assertEqual(r["last_week"], 17)

    def test_byes_are_worth_more_with_equal_teams(self):
        r = run(LIVE_2026, n=4000)
        # Equal teams: a bye's title chance is 1/4 (two wins), a round-1 team's 1/8 (three).
        self.assertGreater(r["teams"][8]["title_prob"], 0.2)
        self.assertLess(r["teams"][3]["title_prob"], 0.16)
        self.assertGreater(r["teams"][4]["last_prob"], 0.2)      # toilet byes are a step from last
        self.assertLess(r["teams"][11]["last_prob"], 0.16)


class Winners(unittest.TestCase):
    def test_title_game_gap_and_stake(self):
        r = run(LIVE_2026)
        s = swing_of(r, 3, 15)
        self.assertEqual((s["p_play"], s["p_title_game"], s["p_last_game"], s["opponent"]), (1.0, 1.0, 0.0, 5))
        self.assertGreater(s["title_if_win"], 0.15)
        self.assertEqual(s["title_if_lose"], 0.0)             # a round-1 loser is out of the title race
        self.assertEqual((s["last_if_win"], s["last_if_lose"]), (0.0, 0.0))

    def test_title_stake_grows_with_the_title_gap(self):
        weak = run(LIVE_2026)
        strong = run(LIVE_2026, dists=dists(means={**{t: 100.0 for t in SEEDS}, 3: 130.0}))
        g = lambda r: swing_of(r, 3, 15)["title_if_win"] - swing_of(r, 3, 15)["title_if_lose"]  # noqa: E731
        self.assertGreater(g(strong), g(weak) + 0.1)
        wv = lambda r: stakes.week_values(board(r, 3))[15]["title"]  # noqa: E731
        self.assertGreater(wv(strong), wv(weak))


class ToiletBowl(unittest.TestCase):
    def test_the_loser_moves_toward_last(self):
        r = run(LIVE_2026)
        s = swing_of(r, 11, 15)
        self.assertEqual((s["p_last_game"], s["opponent"]), (1.0, 10))
        self.assertEqual(s["last_if_win"], 0.0)               # the higher score escapes to a place game
        self.assertGreater(s["last_if_lose"], 0.15)
        self.assertEqual(r["teams"][11]["week_goal"][16]["last"], swing_of(r, 11, 16)["p_last_game"])

    def test_avoid_last_prices_the_toilet_pickup(self):
        r = run(LIVE_2026)
        b = board(r, 11)
        v = stakes.week_values(b)[15]
        self.assertGreater(v["last"], 0)
        self.assertGreater(v["utility"], 0)
        b["goals"] = {"avoid_last": 0.0}
        self.assertEqual(stakes.week_values(b)[15]["utility"], 0.0)


class Bye(unittest.TestCase):
    def test_bye_week_has_no_game_and_no_weight(self):
        r = run(LIVE_2026)
        s = swing_of(r, 8, 15)
        self.assertEqual((s["p_play"], s["p_title_game"]), (0.0, 0.0))
        self.assertEqual(s["title_if_win"], s["title_if_lose"])
        self.assertEqual(stakes.week_values(board(r, 8))[15]["utility"], 0.0)
        sh = stakes.bracket_week_shares(r["teams"][8]["week_goal"], stakes.GOALS)
        self.assertEqual(sh[15], 0.0)
        self.assertEqual(sh[16], 1.0)                         # the semi-final is a title game for sure
        self.assertEqual(bid_value.week_weights(15, sh)[15], 0.0)


class Reseed(unittest.TestCase):
    def test_game_not_set_reseeds_best_against_worst(self):
        # The 5 and 6 seeds won: re-seeded, seed 1 (8) plays seed 6 (2); a fixed bracket has 8 v 5.
        b = after_round1(w1=(5, 3), w2=(2, 9))
        r = run(b, week=16)
        self.assertEqual(swing_of(r, 8, 16)["opponent"], 2)
        self.assertEqual(swing_of(r, 7, 16)["opponent"], 5)
        fixed = run(b, week=16, settings={**ST, "playoff_seed_type": 0})
        self.assertEqual(swing_of(fixed, 8, 16)["opponent"], 5)
        self.assertEqual(swing_of(fixed, 7, 16)["opponent"], 2)

    def test_toilet_bowl_reseeds_worst_record_against_best(self):
        # Toilet ranks (worst record first): 4, 12, 6, 10, 11, 1. 11 and 1 went on (lower scores):
        # the worst record left (4) plays the best record left (1).
        r = run(after_round1(l1=(11, 10), l2=(1, 6)), week=16)
        self.assertEqual(swing_of(r, 4, 16)["opponent"], 1)
        self.assertEqual(swing_of(r, 12, 16)["opponent"], 11)
        # The higher scorers (10, 6) play the place game: no goal, no weight.
        s = swing_of(r, 10, 16)
        self.assertEqual((s["p_play"], s["p_last_game"], s["opponent"]), (1.0, 0.0, 6))

    def test_links_are_followed(self):
        # Round 2 played: the final and 3rd-place game come from the from-links, not a re-seed.
        b = after_round1()
        decided(b, "winners", 3, 3, 8)      # 3 beat the top seed
        decided(b, "winners", 4, 7, 9)
        r = run(b, week=17)
        self.assertEqual(swing_of(r, 3, 17)["opponent"], 7)
        self.assertEqual(swing_of(r, 8, 17)["opponent"], 9)      # 3rd-place game: losers of games 3 and 4


class Eliminated(unittest.TestCase):
    def test_round1_loser_plays_for_nothing_then_is_out(self):
        r = run(after_round1(w1=(3, 5)), week=16)
        x = r["teams"][5]
        self.assertEqual((x["title_prob"], x["last_prob"]), (0.0, 0.0))
        self.assertEqual(x["week_goal"], {16: {"title": 0.0, "last": 0.0}, 17: {"title": 0.0, "last": 0.0}})
        s16, s17 = swing_of(r, 5, 16), swing_of(r, 5, 17)
        self.assertEqual((s16["p_play"], s16["opponent"]), (1.0, 2))    # the 5th-place game
        self.assertEqual(s17["p_play"], 0.0)
        sh = stakes.bracket_week_shares(x["week_goal"])
        w = bid_value.week_weights(16, sh)
        self.assertEqual(w, {16: 0.0, 17: 0.0})
        self.assertEqual(bid_value.dollars_per_week(40, w), 0.0)
        self.assertEqual(stakes.week_values(board(r, 5, week=16))[16]["utility"], 0.0)

    def test_eliminated_bids_keeper_dollars_only(self):
        roster = [{"id": "a", "pos": "RB", "weekly": {16: 10.0, 17: 10.0}}]
        cand = {"id": "c", "pos": "RB", "weekly": {16: 15.0, 17: 15.0}}
        kw = dict(roster=roster, cand=cand, drop_id="a", slots=["RB"], current=16, faab_left=40.0,
                  market={"likely": 1}, playoff_prob={16: 0.0, 17: 0.0}, sims=0)
        none = bid_value.importance(**kw)
        keep = bid_value.importance(**kw, future_pts=10.0)
        self.assertEqual(none["value_dollars"], 0)
        self.assertAlmostEqual(keep["value_dollars"], bid_value.FUTURE_CAP * 40.0, places=1)
        self.assertEqual(keep["dollars_per_point"], 0)


class Final(unittest.TestCase):
    def test_final_week_decides_title_and_last_between_the_finalists(self):
        b = after_round1()
        decided(b, "winners", 3, 8, 3)
        decided(b, "winners", 4, 7, 9)
        decided(b, "losers", 3, 4, 1)         # 4 went on (lower score) toward last
        decided(b, "losers", 4, 11, 12)
        r = run(b, week=17)
        self.assertAlmostEqual(r["teams"][8]["title_prob"] + r["teams"][7]["title_prob"], 1.0, places=3)
        self.assertAlmostEqual(r["teams"][4]["last_prob"] + r["teams"][11]["last_prob"], 1.0, places=3)
        self.assertEqual([s["week"] for s in r["views"][8]], [17])
        s = swing_of(r, 8, 17)
        self.assertEqual((s["title_if_win"], s["title_if_lose"], s["opponent"]), (1.0, 0.0, 7))
        s = swing_of(r, 4, 17)
        self.assertEqual((s["last_if_win"], s["last_if_lose"]), (0.0, 1.0))
        s = swing_of(r, 9, 17)                 # 3rd place: no goal
        self.assertEqual((s["p_play"], s["p_title_game"], s["title_if_win"]), (1.0, 0.0, 0.0))

    def test_season_over_has_no_block(self):
        league, mw, values, sp, rosters = fixture()
        self.assertIsNone(LS.league_block(league, mw, values, sp, {}, 18, 11, rosters, params=PARAMS, n=50,
                                          brackets=LIVE_2026))
        self.assertIsNone(LS.league_block(league, mw, values, sp, {}, 15, 11, rosters, params=PARAMS, n=50))


class UnderWay(unittest.TestCase):
    def test_live_week_uses_points_scored(self):
        r = run(LIVE_2026, live={11: (150.0, 1.0), 10: (80.0, 1.0)})
        s = swing_of(r, 11, 15)
        self.assertEqual(s["win_prob"], 1.0)
        self.assertEqual(r["teams"][11]["last_prob"], 0.0)
        self.assertGreater(r["teams"][10]["last_prob"], 0.15)

    def test_unprocessed_earlier_week_goes_by_its_points(self):
        # Week 16, Sleeper hasn't filled round 1 yet: Week 15's points decide it.
        pts = {15: {3: 90.0, 5: 120.0, 2: 100.0, 9: 99.0, 10: 70.0, 11: 95.0, 1: 80.0, 6: 85.0}}
        r = run(LIVE_2026, week=16, points=pts)
        self.assertEqual(r["teams"][3]["title_prob"], 0.0)            # 3 lost to 5
        self.assertGreater(r["teams"][5]["title_prob"], 0.0)
        self.assertEqual(r["teams"][11]["last_prob"], 0.0)            # 11 scored more: escaped
        self.assertGreater(r["teams"][10]["last_prob"], 0.0)          # 10 scored less: went on
        self.assertEqual(swing_of(r, 7, 16)["opponent"], 5)           # re-seeded: 2 v 7, 5 v ... 2 is seed 6
        self.assertEqual(swing_of(r, 8, 16)["opponent"], 2)


class Seeds(unittest.TestCase):
    def test_division_winners_first(self):
        recs = {8: (23, 1873, 3), 3: (19, 1762, 3), 7: (17, 1687, 2), 9: (14, 1656, 1), 5: (14, 1623, 2),
                2: (13, 1674, 3), 1: (13, 1662, 1), 11: (13, 1524, 3), 10: (11, 1570, 2), 6: (11, 1516, 1),
                12: (5, 1389, 1), 4: (3, 1324, 2)}
        rosters = [{"roster_id": t, "settings": {"wins": w, "fpts": f, "division": d}} for t, (w, f, d) in recs.items()]
        self.assertEqual(BO.seed_order(rosters, {"divisions": 3}), SEEDS)
        self.assertEqual(BO.seed_order(rosters, {})[:3], [8, 3, 7])

    def test_record_for_the_picker(self):
        self.assertEqual(league_boards.record_of({"settings": {"wins": 13, "losses": 13, "ties": 0}})["record"], "13–13")
        self.assertEqual(league_boards.record_of({"settings": {}}), {})


def fixture():
    """A 12-team league (the regular-season block's fixture): weeks 1-11 played, 12-14 to come."""
    pos = [("QB", "KC", 20), ("QB", "BUF", 18), ("RB", "KC", 15), ("RB", "DAL", 12), ("RB", "MIA", 9),
           ("WR", "KC", 16), ("WR", "SF", 13), ("WR", "DEN", 11), ("WR", "NYJ", 7), ("TE", "LA", 9),
           ("K", "KC", 8), ("DEF", "SF", 7)]
    slots = ["QB", "RB", "WR", "WR", "TE", "FLEX", "FLEX", "K", "DEF"]
    league = {"settings": SETTINGS, "roster_positions": slots + ["BN", "BN"]}
    rosters, values, sp = [], {}, {}
    for t in TEAMS:
        pids = []
        for i, (p, tm, v) in enumerate(pos):
            pid = f"{t}-{i}"
            pids.append(pid)
            values[pid] = {"healthy": v * (1 + 0.03 * t), "p_play": 1.0}
            sp[pid] = {"position": p, "team": tm}
        rosters.append({"roster_id": t, "players": pids})
    mw = {}
    for w in range(1, 15):
        mw[w] = [{"roster_id": x, "matchup_id": k + 1, "points": (90.0 + 3 * x + w if w < 12 else 0.0),
                  "starters": [f"{x}-{i}" for i in (0, 2, 3, 5, 6, 9, 7, 10, 11)],
                  "players_points": {f"{x}-{i}": (10.0 if w == 12 else 0.0) for i in range(12)}}
                 for k, (a, b) in enumerate(round_robin(w)) for x in (a, b)]
    return league, mw, values, sp, rosters


REGULAR_SHA = "97edd84d7448fce6a70fd2f016db1f7033cf0a74b28ae88805d8e0c35b285668"   # before bracket odds


class LeagueBlock(unittest.TestCase):
    @unittest.mock.patch("league_sim.DERIVED_R3", False)   # today's rule; the ON state (owner, 23 Dec 2026) is in tests/test_redo_r3.py
    def test_regular_season_block_unchanged(self):
        league, mw, values, sp, rosters = fixture()
        out = LS.league_block(league, mw, values, sp, {}, 12, 11, rosters, names={11: "Q"}, params=PARAMS, n=400,
                              played_teams={"SF", "KC"}, all_views=True, brackets=LIVE_2026)
        out.pop("backtest", None)
        self.assertEqual(hashlib.sha256(json.dumps(out, sort_keys=True, default=str).encode()).hexdigest(), REGULAR_SHA)

    def test_playoff_week_block_for_every_team(self):
        league, mw, values, sp, rosters = fixture()
        for w in (12, 13, 14):
            for m in mw[w]:
                m["points"] = 100.0
        mw[15] = [{"roster_id": t, "matchup_id": None, "points": 0.0, "starters": [], "players_points": {}}
                  for t in TEAMS]
        blk = LS.league_block(league, mw, values, sp, {}, 15, 11, rosters, names={11: "Q"}, params=PARAMS, n=300,
                              all_views=True, brackets=LIVE_2026)
        self.assertTrue(blk["bracket"])
        self.assertEqual(len(blk["teams"]), 12)
        self.assertEqual((blk["swing"], blk["path"]), ([], None))
        self.assertAlmostEqual(sum(t["title_prob"] for t in blk["teams"]), 1.0, places=3)
        self.assertAlmostEqual(sum(t["last_prob"] for t in blk["teams"]), 1.0, places=3)
        self.assertEqual(sum(t["wins_now"] + t["losses_now"] for t in blk["teams"]), 12 * 28)
        self.assertEqual([s["week"] for s in blk["playoff_swing"]], [15, 16, 17])
        for t in TEAMS:
            v = LS.league_view(blk, t)
            self.assertEqual(len(v["playoff_swing"]), 3)
            self.assertEqual(next(x for x in v["teams"] if x["me"])["roster_id"], t)
        mine = LS.league_view(blk, 11)
        self.assertEqual(mine["playoff_swing"][0]["opponent_name"], "Roster 10")


class NotFinal(unittest.TestCase):
    def test_no_odds_from_a_projected_round_1(self):
        league, mw, values, sp, rosters = fixture()
        mw[15] = [{"roster_id": t, "matchup_id": None, "points": 0.0} for t in TEAMS]
        lg = {**league, "settings": {**SETTINGS, "last_scored_leg": 13}}     # Week 14 not scored yet
        self.assertIsNone(LS.league_block(lg, mw, values, sp, {}, 15, 11, rosters, params=PARAMS, n=50,
                                          brackets=LIVE_2026))
        lg["settings"]["last_scored_leg"] = 14
        self.assertIsNotNone(LS.league_block(lg, mw, values, sp, {}, 15, 11, rosters, params=PARAMS, n=50,
                                             brackets=LIVE_2026))


class DeadWeeks(unittest.TestCase):
    def test_gains_in_weeks_that_decide_nothing_keep_no_move(self):
        # 5 lost round 1: Week 16 is a place game, Week 17 no game. A gain then is no future value.
        r = run(after_round1(w1=(3, 5)), week=16)
        b = board(r, 5, week=16)
        self.assertEqual(stakes.dead_weeks(b), {16, 17})
        step = {"gain_week": 0.5, "importance": {"weeks": [{"week": 16, "gain": 0.5}, {"week": 17, "gain": 4.0}]}}
        self.assertTrue(stakes.future_value(step, 16))
        self.assertFalse(stakes.future_value(step, 16, stakes.dead_weeks(b)))
        b["waivers"] = {"plan": {"steps": [{"order": 1, "add": {"id": "x", "name": "X", "pos": "WR"},
                                            "drop": {"id": "y", "name": "Y"}, **step}]}}
        b["bracket"] = {"now": {"week": 16, "state": "game", "stakes": "place", "place": 5, "bracket": "winners"}}
        stakes.prune_plan(b)
        self.assertEqual(b["waivers"]["plan"]["steps"], [])
        # A title team's Week 17 still counts.
        r2 = run(after_round1(w1=(3, 5)), week=16)
        self.assertEqual(stakes.dead_weeks(board(r2, 3, week=16)), set())

    def test_no_odds_falls_back_to_the_bracket_weeks(self):
        b = {"bracket": {"weeks": {"16": {"state": "game"}, "17": {"state": "out"}}}}
        self.assertEqual(stakes.dead_weeks(b), {17})
        self.assertEqual(stakes.dead_weeks({}), set())


class StakesRead(unittest.TestCase):
    def test_weigh_plan_runs_in_a_playoff_week(self):
        r = run(LIVE_2026)
        b = board(r, 11)
        b["waivers"] = {"plan": {"steps": [{"order": 1, "add": {"id": "x", "name": "X", "pos": "WR"},
                                            "drop": {"id": "y", "name": "Y"}, "gain_week": 3.0,
                                            "importance": {"weeks": [{"week": 15, "gain": 3.0, "starts": True},
                                                                     {"week": 16, "gain": 3.0, "starts": True}]}}]}}
        from datetime import datetime, timezone
        stakes.weigh_plan(b, [], datetime(2026, 12, 15, tzinfo=timezone.utc))
        st = b["waivers"]["plan"]["steps"][0]["stakes"]
        self.assertGreater(st["last_now"], 0)
        self.assertEqual(st["verdict"], "worth it")


def board(res, team, week=15):
    """A board's league_odds from a bracket simulation, as league_sim.bracket_block shapes it."""
    teams = [{"roster_id": t, "me": t == team, **x} for t, x in res["teams"].items()]
    return {"week": week, "goals": dict(stakes.GOALS),
            "matchup": {"win_prob": 0.5, "my_p10": 80, "my_p90": 140, "their_p10": 80, "their_p90": 140},
            "league_odds": {"bracket": True, "teams": teams, "swing": [], "path": None,
                            "playoff_swing": res["views"][team], "playoff_week_start": 15, "median_game": True}}


class LeagueSuggestion(unittest.TestCase):
    """suggestions.bracket_odds_item: a winners-bracket team out of the title race (a round-1 loser in the
    5th-place game) has nothing at stake, like a toilet-bowl team that escaped: never "Title odds 0%"."""

    def item_for(self, team, week):
        import suggestions
        r = run(after_round1(), week=week)
        b = board(r, team, week)
        return suggestions.league_odds(b)[0]

    def test_title_race_over_is_settled(self):
        it = self.item_for(5, 16)                 # lost round 1: the 5th-place game, title 0
        self.assertIn("settled", it["text"])
        self.assertNotIn("Title odds", it["text"])

    def test_title_race_still_open(self):
        self.assertTrue(self.item_for(3, 16)["text"].startswith("Title odds"))

    def test_toilet_escapee_is_settled(self):
        self.assertIn("settled", self.item_for(10, 16)["text"])


if __name__ == "__main__":
    unittest.main()
