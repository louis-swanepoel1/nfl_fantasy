"""Offline tests for Sleeper's playoff brackets (scripts/bracket.py), on Sleeper's real bracket shapes.

LIVE_2026: this league's brackets as Sleeper served them during Week 14 of 2026 (seeds set from the
standings so far; nothing played). Its Week 15 /matchups still held the regular schedule's pairs
(11 v 7), while the toilet bowl had 11 v 10.
DONE_2025: last season's league, every game played: the winners bracket as Sleeper served it and the
losers bracket rebuilt from Weeks 15-17's matchups (the lower score goes on in the toilet bowl). Sleeper's
own matchups then gave null matchup_ids to 4, 12, 6, 7 in Week 15 and to 1, 2, 5, 10 in Week 17.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import bracket as BR  # noqa: E402

ST = {"playoff_week_start": 15, "playoff_teams": 6, "playoff_round_type": 0}

LIVE_2026 = {
    "winners": [{"m": 1, "r": 1, "l": None, "w": None, "t1": 3, "t2": 5},
                {"m": 2, "r": 1, "l": None, "w": None, "t1": 2, "t2": 9},
                {"m": 3, "r": 2, "l": None, "w": None, "t1": 8, "t2": None},
                {"m": 4, "r": 2, "l": None, "w": None, "t1": 7, "t2": None},
                {"p": 5, "m": 5, "r": 2, "l": None, "w": None, "t1": None, "t2": None},
                {"p": 1, "m": 6, "r": 3, "l": None, "w": None, "t1": None, "t2": None,
                 "t2_from": {"w": 4}, "t1_from": {"w": 3}},
                {"p": 3, "m": 7, "r": 3, "l": None, "w": None, "t1": None, "t2": None,
                 "t2_from": {"l": 4}, "t1_from": {"l": 3}}],
    "losers": [{"m": 1, "r": 1, "l": None, "w": None, "t1": 10, "t2": 11},
               {"m": 2, "r": 1, "l": None, "w": None, "t1": 1, "t2": 6},
               {"m": 3, "r": 2, "l": None, "w": None, "t1": 4, "t2": None},
               {"m": 4, "r": 2, "l": None, "w": None, "t1": 12, "t2": None},
               {"p": 5, "m": 5, "r": 2, "l": None, "w": None, "t1": None, "t2": None},
               {"p": 1, "m": 6, "r": 3, "l": None, "w": None, "t1": None, "t2": None,
                "t2_from": {"w": 4}, "t1_from": {"w": 3}},
               {"p": 3, "m": 7, "r": 3, "l": None, "w": None, "t1": None, "t2": None,
                "t2_from": {"l": 4}, "t1_from": {"l": 3}}],
}
# Sleeper's Week 15 matchups during Week 14: the regular schedule's placeholder pairs.
PLACEHOLDER_15 = [{"roster_id": r, "matchup_id": m, "points": 0.0, "starters": [], "players": []}
                  for r, m in [(1, 4), (2, 6), (3, 2), (4, 3), (5, 4), (6, 2), (7, 5), (8, 1), (9, 1),
                               (10, 6), (11, 5), (12, 3)]]

DONE_2025 = {
    "winners": [{"m": 1, "r": 1, "l": 10, "w": 3, "t1": 10, "t2": 3},
                {"m": 2, "r": 1, "l": 2, "w": 9, "t1": 2, "t2": 9},
                {"m": 3, "r": 2, "l": 3, "w": 4, "t1": 4, "t2": 3},
                {"m": 4, "r": 2, "l": 9, "w": 12, "t1": 12, "t2": 9},
                {"p": 5, "m": 5, "r": 2, "l": 10, "w": 2, "t1": 10, "t2": 2},
                {"p": 1, "m": 6, "r": 3, "l": 4, "w": 12, "t1": 4, "t2": 12, "t2_from": {"w": 4}, "t1_from": {"w": 3}},
                {"p": 3, "m": 7, "r": 3, "l": 9, "w": 3, "t1": 3, "t2": 9, "t2_from": {"l": 4}, "t1_from": {"l": 3}}],
    "losers": [{"m": 1, "r": 1, "t1": 1, "t2": 11, "w": 11, "l": 1},
               {"m": 2, "r": 1, "t1": 5, "t2": 8, "w": 8, "l": 5},
               {"m": 3, "r": 2, "t1": 6, "t2": 8, "w": 8, "l": 6},
               {"m": 4, "r": 2, "t1": 7, "t2": 11, "w": 7, "l": 11},
               {"p": 5, "m": 5, "r": 2, "t1": 1, "t2": 5, "w": 5, "l": 1},
               {"p": 1, "m": 6, "r": 3, "t1": 8, "t2": 7, "t1_from": {"w": 3}, "t2_from": {"w": 4}, "w": 8, "l": 7},
               {"p": 3, "m": 7, "r": 3, "t1": 6, "t2": 11, "t1_from": {"l": 3}, "t2_from": {"l": 4}, "w": 6, "l": 11}],
}


def rows(ids):
    return [{"roster_id": r, "matchup_id": None, "points": 0.0} for r in ids]


class TeamWeek(unittest.TestCase):
    def test_regular_season_is_not_a_bracket_week(self):
        self.assertIsNone(BR.team_week(LIVE_2026, 11, 14, ST))
        self.assertIsNone(BR.team_week({}, 11, 15, ST))
        self.assertIsNone(BR.round_of(15, {**ST, "playoff_round_type": 1}))   # two-week rounds: not read

    def test_toilet_bowl_first_round(self):
        tw = BR.team_week(LIVE_2026, 11, 15, ST)
        self.assertEqual((tw["bracket"], tw["state"], tw["opponent"], tw["stakes"]), ("losers", "game", 10, "last"))
        self.assertEqual(BR.team_week(LIVE_2026, 3, 15, ST)["stakes"], "title")

    def test_byes_in_both_brackets(self):
        for rid, kind in ((8, "winners"), (7, "winners"), (4, "losers"), (12, "losers")):
            tw = BR.team_week(LIVE_2026, rid, 15, ST)
            self.assertEqual((tw["state"], tw["bracket"], tw["opponent"]), ("bye", kind, None))
            nxt = BR.team_week(LIVE_2026, rid, 16, ST)   # named in round 2, opponent not set yet
            self.assertEqual((nxt["state"], nxt["stakes"]), ("tbd", "title" if kind == "winners" else "last"))

    def test_unplayed_later_rounds_are_tbd_not_out(self):
        for rid in (11, 3, 8, 12):
            self.assertEqual(BR.team_week(LIVE_2026, rid, 17, ST)["state"], "tbd")

    def test_finished_season_shapes(self):
        # Week 17 of 2025: the two 5th-place games' teams (1, 5 and 2, 10) had no game.
        out17 = {r for r in range(1, 13) if BR.team_week(DONE_2025, r, 17, ST)["state"] == "out"}
        self.assertEqual(out17, {1, 2, 5, 10})
        bye15 = {r for r in range(1, 13) if BR.team_week(DONE_2025, r, 15, ST)["state"] == "bye"}
        self.assertEqual(bye15, {4, 12, 6, 7})
        # The 5th-place game decides no goal; the toilet-bowl final decides last place.
        self.assertEqual(BR.team_week(DONE_2025, 1, 16, ST)["stakes"], "place")
        tw = BR.team_week(DONE_2025, 8, 17, ST)
        self.assertEqual((tw["opponent"], tw["stakes"], tw["place"]), (7, "last", 1))

    def test_decided_round_sends_winners_on_and_losers_to_place_games(self):
        # Round 1 played, round 2 not filled yet: the loser can only reach the 5th-place game.
        b = {"winners": [dict(g) for g in LIVE_2026["winners"]], "losers": []}
        b["winners"][0].update(w=3, l=5)
        b["winners"][1].update(w=9, l=2)
        self.assertEqual(BR.team_week(b, 5, 16, ST)["stakes"], "place")
        self.assertEqual(BR.team_week(b, 3, 16, ST)["stakes"], "title")
        self.assertEqual(BR.team_week(b, 5, 17, ST)["state"], "out")
        self.assertEqual(BR.team_week(b, 3, 17, ST)["state"], "tbd")

    def test_plays(self):
        weeks = BR.season_weeks(DONE_2025, 1, 15, ST)
        self.assertEqual(sorted(weeks), [15, 16, 17])
        self.assertTrue(BR.plays(weeks, 16))
        self.assertFalse(BR.plays(weeks, 17))
        self.assertTrue(BR.plays({}, 17))       # no brackets: nothing is hidden


class Apply(unittest.TestCase):
    def test_placeholder_pairs_replaced_by_the_bracket(self):
        out, note = BR.apply(PLACEHOLDER_15, LIVE_2026, 15, ST)
        self.assertEqual(BR.opponent(out, 11)["roster_id"], 10)        # not the placeholder's 7
        self.assertEqual(BR.opponent(out, 3)["roster_id"], 5)
        self.assertIsNone(BR.opponent(out, 8))                         # a bye: no fake opponent
        self.assertIsNone(note)
        self.assertEqual(BR.opponent(PLACEHOLDER_15, 11)["roster_id"], 7)   # what Sleeper's ids alone gave

    def test_game_not_set_has_no_opponent_and_a_note(self):
        out, note = BR.apply(PLACEHOLDER_15, LIVE_2026, 16, ST)
        self.assertTrue(all(m["matchup_id"] is None for m in out))
        self.assertIn("isn't set", note)

    def test_regular_week_unchanged(self):
        out, note = BR.apply(PLACEHOLDER_15, LIVE_2026, 14, ST)
        self.assertIs(out, PLACEHOLDER_15)
        self.assertIsNone(note)

    def test_null_ids_are_not_a_pairing(self):
        mus = rows([4, 12, 6, 7]) + [{"roster_id": 3, "matchup_id": 1}, {"roster_id": 10, "matchup_id": 1}]
        self.assertIsNone(BR.opponent(mus, 4))
        self.assertEqual(BR.opponent(mus, 3)["roster_id"], 10)


class Gather(unittest.TestCase):
    """build_board.playoff_matchups: a playoff week's matchups come from the brackets."""
    class F:
        def __init__(self, fail=False):
            self.fail = fail

        def sleeper(self, path):
            if self.fail:
                raise OSError("down")
            return LIVE_2026["winners" if "winners" in path else "losers"]

    def inputs(self, week):
        from types import SimpleNamespace
        return SimpleNamespace(league={"settings": ST}, week=week, matchups=[dict(m) for m in PLACEHOLDER_15],
                               warnings=[], brackets={})

    def test_playoff_week_reads_the_brackets(self):
        import build_board
        inp = self.inputs(15)
        build_board.playoff_matchups(inp, self.F(), "L")
        self.assertEqual(BR.opponent(inp.matchups, 11)["roster_id"], 10)
        self.assertIsNone(BR.opponent(inp.matchups, 12))
        self.assertEqual(set(inp.brackets), {"winners", "losers"})

    def test_regular_week_and_failures_keep_sleepers_matchups(self):
        import build_board
        inp = self.inputs(14)
        build_board.playoff_matchups(inp, self.F(), "L")
        self.assertEqual((BR.opponent(inp.matchups, 11)["roster_id"], inp.brackets), (7, {}))
        inp = self.inputs(15)
        build_board.playoff_matchups(inp, self.F(fail=True), "L")
        self.assertEqual(BR.opponent(inp.matchups, 11)["roster_id"], 7)
        self.assertIn("brackets unavailable", inp.warnings[0])

class NoMedianInThePlayoffs(unittest.TestCase):
    """sim.matchup_block: Sleeper's median game (league_average_match) is a regular-season game, so a
    playoff week shows no "to top the median" chance and stakes.week_help adds none."""

    def block(self, week, median=1):
        import sim
        from test_sim import PARAMS
        teams = ["KC", "SF", "DAL", "PHI", "NYG", "BUF", "MIA", "DET"]
        board = {"week": week, "team": {"roster_id": 1},
                 "players": [{"id": "m1", "pos": "RB", "team": "KC", "opp": "BUF", "exp_pts": 12.0,
                              "healthy_pts": 12.0, "p_play": 1.0, "injury": {"status": None},
                              "kickoff_utc": "2026-12-20T18:00:00Z"}],
                 "lineup": [{"slot": "RB", "player_id": "m1"}], "generated_at": "2026-12-16T00:00:00Z"}
        sp = {f"o{i}": {"position": "RB", "team": teams[i]} for i in range(1, 8)}
        values = {f"o{i}": {"healthy": 10.0 + i, "p_play": 1.0} for i in range(1, 8)}
        mus = [{"roster_id": 1, "matchup_id": 1, "starters": ["m1"], "players": ["m1"]}] + \
              [{"roster_id": i + 1, "matchup_id": (i + 2) // 2, "starters": [f"o{i}"], "players": [f"o{i}"]}
               for i in range(1, 8)]
        league = {"roster_positions": ["RB"], "settings": {"league_average_match": median, "playoff_week_start": 15}}
        return sim.matchup_block(board, mus, values, sp, params=dict(PARAMS, corr={}), n=2000, league=league)

    def test_regular_week_has_the_median(self):
        self.assertIn("beat_median_prob", self.block(14))

    def test_playoff_week_has_none(self):
        res = self.block(15)
        self.assertIsNotNone(res["win_prob"])
        self.assertNotIn("beat_median_prob", res)

    def test_league_without_a_median_game_has_none(self):
        self.assertNotIn("beat_median_prob", self.block(14, median=0))


class ByePairing(unittest.TestCase):
    """A bye week's null matchup_id is no pairing: the Wrap and the ledger grader take the opponent
    from bracket.opponent, never by matching ids (None == None paired two bye teams)."""

    def test_call_sites_use_the_one_rule(self):
        import re
        for name in ("wrap.py", "grade_ledger.py"):
            src = (ROOT / "scripts" / name).read_text()
            self.assertIn("BR.opponent(", src, name)
            self.assertIsNone(re.search(r'get\("matchup_id"\) == mine\.get\("matchup_id"\)', src), name)

    def test_two_bye_teams_are_not_opponents(self):
        self.assertIsNone(BR.opponent(rows([1, 2]), 1))


class NoTabsForWeeksWithoutAGame(unittest.TestCase):
    """Future lineups and Coming weeks show only the weeks the team still plays (board.bracket): no
    Week 17 lineup for a team out of both brackets, none for a playoff bye."""

    @staticmethod
    def bracket(states):
        return {"weeks": {str(w): {"week": w, "state": s, "bracket": "losers"} for w, s in states.items()}}

    def test_future_skips_a_bye_and_the_weeks_after_elimination(self):
        import future
        import test_future as TF
        b = TF.board()
        b["bracket"] = self.bracket({15: "bye", 16: "game", 17: "out"})
        f = future.future_block(b)
        self.assertEqual([w["week"] for w in f["weeks"]], [13, 14, 16])
        self.assertEqual([(x["week"], x["why"]) for x in f["no_game"]],
                         [(15, "Bye in the toilet bowl"), (17, "No game: your season is over")])
        self.assertEqual([w["week"] for w in future.future_block(TF.board())["weeks"]], [13, 14, 15, 16, 17])

    def test_tbd_weeks_stay(self):
        import future
        import test_future as TF
        b = TF.board()
        b["bracket"] = self.bracket({16: "tbd", 17: "tbd"})
        self.assertEqual([w["week"] for w in future.future_block(b)["weeks"]][-2:], [16, 17])

    def test_coming_weeks_skip_them_too(self):
        import coming
        import test_future as TF
        b = TF.doubt_board(TF.hurt())
        b["bracket"] = self.bracket({16: "game", 17: "out"})
        c = coming.coming_block(b)
        self.assertNotIn(17, [w["week"] for w in c["weeks"]])
        self.assertEqual(c["no_game"][0]["week"], 17)


class NoStakesWeek(unittest.TestCase):
    """stakes.prune_plan in a playoff week with no game (a bye, a season over) or a place game: a move
    that only helps this week is left out with that reason, never "0% to win either way"."""

    def plan_board(self, now, win=0.5):
        import test_stakes as TS
        b = TS.Decided().plan_board(win)
        b["bracket"] = {"now": now}
        return b

    def test_bye_week(self):
        import stakes
        import suggestions
        b = self.plan_board({"week": 15, "state": "bye", "bracket": "losers"})
        b["matchup"] = None
        stakes.prune_plan(b)
        P = b["waivers"]["plan"]
        self.assertEqual(P["decided"], "no_stakes")
        self.assertEqual([s["add"]["name"] for s in P["steps"]], ["Brenton Strange"])   # later weeks stay
        self.assertIn("bye in the toilet bowl", P["not_needed"][0]["not_needed"])
        self.assertNotIn("to win either way", P["not_needed"][0]["not_needed"])
        self.assertEqual(b["waivers"]["defense"]["advice"][0]["kind"], "hold")
        P["steps"] = []
        it = suggestions.waivers_plan(b)[0]
        self.assertEqual(it["text"], "No moves needed this week")
        self.assertTrue(it["why"].startswith("Bye in the toilet bowl"))

    def test_place_game_decides_no_goal(self):
        import stakes
        b = self.plan_board({"week": 16, "state": "game", "stakes": "place", "place": 5, "bracket": "winners"})
        stakes.prune_plan(b)
        self.assertEqual(b["waivers"]["plan"]["decided"], "no_stakes")
        self.assertIn("the 5th-place game", b["waivers"]["plan"]["not_needed"][0]["not_needed"])
        for now, words in (({"place": 3, "bracket": "winners"}, "the 3rd-place game"),
                           ({"place": 3, "bracket": "losers"}, "a place game in the toilet bowl")):
            b = self.plan_board({"week": 17, "state": "game", "stakes": "place", **now})
            stakes.prune_plan(b)
            self.assertIn(words, b["waivers"]["plan"]["decided_why"])

    def test_title_and_toilet_games_keep_the_stream(self):
        import stakes
        for kind, st in (("winners", "title"), ("losers", "last")):
            b = self.plan_board({"week": 15, "state": "game", "stakes": st, "bracket": kind})
            stakes.prune_plan(b)
            self.assertNotIn("decided", b["waivers"]["plan"], kind)
            self.assertEqual(len(b["waivers"]["plan"]["steps"]), 3, kind)


class SettledRace(unittest.TestCase):
    """league_sim.path_text in the last regular week: a team already in (or out of) the playoffs is
    told so, not "0 of the 2 win points left gets you in about 100%" or "a long shot: 0%"."""

    def path(self, odds):
        return {"most": 2, "banked": 0, "likely": next((k for k, o in enumerate(odds) if o >= 0.75), None),
                "safe": None, "rows": [{"points": k, "p": 1 / len(odds), "playoffs": o, "last": 0.0}
                                       for k, o in enumerate(odds)]}

    def test_clinched_and_eliminated(self):
        import league_sim as LS
        self.assertEqual(LS.path_state(self.path([1.0, 1.0, 1.0])), "in")
        self.assertIn("whatever happens", LS.path_text(self.path([1.0, 1.0, 1.0])))
        self.assertEqual(LS.path_state(self.path([0.0, 0.0, 0.0])), "out")
        self.assertIn("toilet bowl", LS.path_text(self.path([0.0, 0.0, 0.0])))
        self.assertIsNone(LS.path_state(self.path([0.0, 0.4, 0.9])))
        self.assertIn("of the 2 win points", LS.path_text(self.path([0.0, 0.4, 0.9])))

    def test_league_suggestion(self):
        import suggestions
        for odds, want in (([0.0, 0.0, 0.0], "Out of the playoffs: last place 31%"), ([1.0, 1.0, 1.0], "Playoffs clinched")):
            b = {"league_odds": {"median_game": True, "path": self.path(odds),
                                 "teams": [{"me": True, "playoff_prob": odds[0], "last_prob": 0.31, "rank_now": 8}]}}
            self.assertEqual(suggestions.league_odds(b)[0]["text"], want)


class ProjectedFirstRound(unittest.TestCase):
    """Until Sleeper scores the last regular week (settings.last_scored_leg), round 1 of its brackets is a
    projection from the standings so far: no game, bye or stakes is read from it, and nobody is paired
    (review, 13 Dec 2026: the board rolls to Week 15 when Monday night ends, before Sleeper scores Week 14)."""
    PROJ = {**ST, "last_scored_leg": 13}

    def test_projection_pairs_nobody_and_warns(self):
        out, note = BR.apply(PLACEHOLDER_15, LIVE_2026, 15, self.PROJ)
        self.assertTrue(all(m["matchup_id"] is None for m in out))
        self.assertIn("aren't final", note)
        self.assertFalse(BR.first_round_final(PLACEHOLDER_15, LIVE_2026, self.PROJ))

    def test_scored_week_or_sleepers_own_matchups_make_it_final(self):
        out, note = BR.apply(PLACEHOLDER_15, LIVE_2026, 15, {**ST, "last_scored_leg": 14})
        self.assertEqual((BR.opponent(out, 11)["roster_id"], note), (10, None))
        # Sleeper has set the week's matchups from the brackets (byes null) before last_scored_leg moved.
        set_by_sleeper, _ = BR.apply(PLACEHOLDER_15, LIVE_2026, 15, ST)
        self.assertTrue(BR.first_round_final(set_by_sleeper, LIVE_2026, self.PROJ))
        out, note = BR.apply(set_by_sleeper, LIVE_2026, 15, self.PROJ)
        self.assertEqual((BR.opponent(out, 11)["roster_id"], note), (10, None))
        self.assertTrue(BR.first_round_final(PLACEHOLDER_15, LIVE_2026, ST))    # no last_scored_leg: final

    def test_gather_drops_a_projected_bracket(self):
        import build_board
        from types import SimpleNamespace
        inp = SimpleNamespace(league={"settings": self.PROJ}, week=15, matchups=[dict(m) for m in PLACEHOLDER_15],
                              warnings=[], brackets={})
        build_board.playoff_matchups(inp, Gather.F(), "L")
        self.assertEqual(inp.brackets, {})
        self.assertIsNone(BR.opponent(inp.matchups, 11))
        self.assertIn("aren't final", inp.warnings[0])


class EveryBoardGetsItsBracket(unittest.TestCase):
    """model.build_board writes board.bracket from the inputs' brackets for the board's own team, and
    league_boards.team_inputs carries them to every member's board."""

    def test_owner_and_rival(self):
        import fixtures
        import league_boards as LB
        from model import Ctx, build_board
        inp = fixtures.league_inputs()
        wk = inp.week
        inp.league["settings"].update(playoff_week_start=wk, playoff_round_type=0)
        inp.brackets = {"winners": [{"m": 1, "r": 1, "t1": 1, "t2": 2, "w": None, "l": None}], "losers": []}
        ctx = Ctx(inp)
        mine = build_board(inp, ctx)
        self.assertEqual((mine["bracket"]["now"]["state"], mine["bracket"]["now"]["opponent"]), ("game", 2))
        r2 = next(r for r in inp.rosters if r["roster_id"] == 2)
        users = {u["user_id"]: u for u in inp.users}
        theirs = build_board(LB.team_inputs(inp, r2, users, [], None), ctx)
        self.assertEqual(theirs["bracket"]["now"]["opponent"], 1)
        self.assertNotIn("bracket", build_board(fixtures.league_inputs()))   # no brackets: no block

class NoSwapsWithoutAGame(unittest.TestCase):
    """model.build_board: a week with no game for this team (bye, or out of the bracket) carries no auto-sub or
    late-swap entries (1 Jan 2027: the owner, out of the toilet bowl in Week 17, got an auto-sub the page never
    draws, and every build failed its smoke test)."""

    def test_out_and_bye_clear_late_swap(self):
        import fixtures
        from unittest import mock
        from model import build_board
        inp = fixtures.league_inputs()
        self.assertTrue(build_board(inp)["late_swap"])          # the fixture has a late swap in a normal week
        for state in ("out", "bye"):
            inp = fixtures.league_inputs()
            inp.brackets = {"winners": [], "losers": []}
            with mock.patch("bracket.season_weeks", return_value={inp.week: {"week": inp.week, "state": state}}):
                b = build_board(inp)
            self.assertEqual((b["bracket"]["now"]["state"], b["late_swap"]), (state, []))
        inp = fixtures.league_inputs()
        inp.brackets = {"winners": [], "losers": []}
        with mock.patch("bracket.season_weeks", return_value={inp.week: {"week": inp.week, "state": "game", "opponent": 2}}):
            self.assertTrue(build_board(inp)["late_swap"])      # a game week keeps it


class NoLineupAdviceWithoutAGame(unittest.TestCase):
    """suggestions: a playoff week with no game (bye, season over) gives no start/sit or late swap."""

    def test_bye_and_out_replace_the_week_advice(self):
        import suggestions
        import test_future as TF
        b = TF.doubt_board(TF.hurt())
        self.assertNotEqual([x["kind"] for x in suggestions.suggestions(b)["week"]], ["no_game"])
        for state, words in (("bye", "Bye in the toilet bowl"), ("out", "your season is over")):
            b["bracket"] = {"now": {"week": 15, "state": state, "bracket": "losers"}}
            wk = suggestions.suggestions(b)["week"]
            self.assertEqual([x["kind"] for x in wk], ["no_game"], state)
            self.assertIn(words, wk[0]["why"])
        for state in ("game", "tbd"):
            b["bracket"] = {"now": {"week": 15, "state": state, "bracket": "losers", "stakes": "last"}}
            self.assertNotIn("no_game", [x["kind"] for x in suggestions.suggestions(b)["week"]], state)

class NoLiveMedianInThePlayoffs(unittest.TestCase):
    """wrap_live.from_board: the live Wrap's "Median: 5th of 12" line follows sim.median_week."""

    def live(self, week):
        from datetime import datetime, timezone
        from types import SimpleNamespace
        import wrap_live as WL
        mus = [{"roster_id": r, "matchup_id": (r + 1) // 2, "points": 10.0 * r, "starters": [], "players": []}
               for r in range(1, 7)]
        inp = SimpleNamespace(sleeper_players={}, matchups=mus, roster_id=1, published={}, live_lines={},
                              prior_lines={}, team_names={}, starters=[], primary=True, pregame_matchup=None,
                              league={"roster_positions": ["QB"], "scoring_settings": {},
                                      "settings": {"league_average_match": 1, "playoff_week_start": 15}})
        board = {"week": week, "season": 2026, "players": [], "matchup": None}
        return WL.from_board(board, inp, {}, {}, datetime(2026, 12, 20, tzinfo=timezone.utc))

    def test_median_only_in_regular_weeks(self):
        self.assertIsNotNone(self.live(14)["median"])
        self.assertIsNone(self.live(15)["median"])


if __name__ == "__main__":
    unittest.main()
