"""A settled matchup (owner, 21 Dec 2026: ""As good as won" ... Not entirely truthful. It is won. All my players and
my opponent's players have played"): suggestions.settled / matchup_state / matchup_result / outcome_line, the
audited wording fixes, and the page's twin (moves to settled on its own clock).
python -m unittest tests.test_matchup_settled
"""
import json
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import suggestions as SG  # noqa: E402

SUN = "2026-12-20T18:00:00Z"      # Sunday's games
MNF = "2026-12-22T01:15:00Z"      # Monday night


def board(now="2026-12-21T12:00:00Z", mine=("AAA", "BBB"), theirs=("BBB", "CCC"), wp=0.999, pts=(131.2, 104.6),
          bracket=None, my_empty=0, opp_empty=0, wrap=None, week=16, lo=None):
    b = {"week": week, "season": 2026, "generated_at": now, "team": {"roster_id": 3, "name": "Team"},
         "clock": {"built": now, "kickoffs": {"AAA": SUN, "BBB": SUN, "CCC": SUN, "MMM": MNF, "NNN": MNF}},
         "players": [], "lineup": [],
         "matchup": {"win_prob": wp, "opponent": "Opp", "my_starters": [{"id": f"m{i}", "team": t} for i, t in enumerate(mine)],
                     "opponent_starters": [{"id": f"o{i}", "team": t} for i, t in enumerate(theirs)],
                     "my_empty": my_empty, "opponent_empty": opp_empty, "my_points": pts[0], "their_points": pts[1]}}
    if bracket:
        b["bracket"] = {"now": bracket}
    if wrap:
        b["wrap"] = wrap
    if lo:
        b["league_odds"] = lo
    return b


class Settled(unittest.TestCase):
    def test_every_starter_final_with_monday_left_is_settled(self):
        b = board()
        self.assertEqual(SG.matchup_state(b), "settled")
        self.assertEqual(SG.matchup_result(b), "won")

    def test_a_starter_on_monday_keeps_it_decided(self):
        self.assertEqual(SG.matchup_state(board(theirs=("BBB", "MMM"))), "decided")

    def test_a_game_still_on_is_not_settled(self):
        self.assertEqual(SG.matchup_state(board(now="2026-12-20T20:00:00Z")), "decided")

    def test_a_bye_or_empty_spot_waits_for_the_last_kickoff(self):
        # A starter with no game, or an empty spot, can still take a Monday player.
        self.assertEqual(SG.matchup_state(board(mine=("AAA", "ZZZ"))), "decided")
        self.assertEqual(SG.matchup_state(board(opp_empty=1)), "decided")
        late = "2026-12-22T02:00:00Z"   # Monday's game kicked off: no one can come in now
        self.assertEqual(SG.matchup_state(board(now=late, mine=("AAA", "ZZZ"))), "settled")
        self.assertEqual(SG.matchup_state(board(now=late, opp_empty=1)), "settled")

    def test_old_board_without_my_starters_is_never_settled(self):
        b = board()
        del b["matchup"]["my_starters"]
        self.assertEqual(SG.matchup_state(b), "decided")

    def test_the_week_over_still_wins(self):
        self.assertEqual(SG.matchup_state(board(now="2026-12-22T06:00:00Z")), "over")

    def test_result_from_points_not_odds(self):
        self.assertEqual(SG.matchup_result(board(wp=0.97, pts=(90.0, 101.0))), "lost")
        self.assertEqual(SG.matchup_result(board(pts=(100.0, 100.0))), "tied")
        b = board()
        b["matchup"]["my_points"] = None
        self.assertIsNone(SG.matchup_result(b))
        self.assertIsNone(SG.outcome_line(b))


def line(**kw):
    b = board(**kw)
    return SG.outcome_line(b)


class OutcomeLine(unittest.TestCase):
    TB = {"state": "game", "bracket": "losers", "stakes": "last", "place": None, "round": 1, "week": 16}

    def test_none_before_settled(self):
        self.assertIsNone(line(theirs=("MMM",)))

    def test_regular_season(self):
        self.assertIn(line(), SG.OUTCOME_LINES["reg_won"])
        self.assertIn(line(pts=(80.0, 90.0)), SG.OUTCOME_LINES["reg_lost"])

    def test_median_only_when_known(self):
        wrap = {"live": {"week": 16, "over": True, "median": {"above": True}}}
        # Settled, Monday left: the median isn't known, so it isn't stated.
        self.assertIn(line(wrap=wrap), SG.OUTCOME_LINES["reg_won"])
        self.assertIn(line(now="2026-12-22T06:00:00Z", wrap=wrap), SG.OUTCOME_LINES["reg_won_above"])
        self.assertIn(line(now="2026-12-22T06:00:00Z", pts=(80.0, 90.0), wrap=wrap), SG.OUTCOME_LINES["reg_lost_above"])

    def test_toilet_bowl_win_means_not_last_and_loss_stays_in(self):
        self.assertIn(line(bracket=self.TB), SG.OUTCOME_LINES["tb_won"])
        self.assertIn(line(bracket=self.TB, pts=(80.0, 90.0)), SG.OUTCOME_LINES["tb_lost"])
        fin = {**self.TB, "place": 1, "round": 3}
        self.assertIn(line(bracket=fin), SG.OUTCOME_LINES["tbf_won"])
        self.assertIn(line(bracket=fin, pts=(80.0, 90.0)), SG.OUTCOME_LINES["tbf_lost"])
        for k in ("tb_won", "tbf_won"):
            self.assertTrue(all("last" in s.lower() for s in SG.OUTCOME_LINES[k]), k)

    def test_title_rounds_and_place_games(self):
        t = {"state": "game", "bracket": "winners", "stakes": "title", "place": None, "round": 1, "week": 15}
        self.assertIn(line(bracket=t), SG.OUTCOME_LINES["title_won"])
        self.assertIn(line(bracket=t, pts=(1.0, 2.0)), SG.OUTCOME_LINES["title_lost"])
        self.assertIn(line(bracket={**t, "place": 1}), SG.OUTCOME_LINES["final_won"])
        p = {"state": "game", "bracket": "winners", "stakes": "place", "place": 3, "week": 17}
        self.assertEqual(line(bracket=p, pts=(1.0, 2.0)), "You finish 4th.")
        self.assertEqual(line(bracket=p), "3rd place is yours.")
        # A toilet-bowl place game: its place isn't certain from the bracket, but last place is out of reach.
        self.assertIn(line(bracket={**p, "bracket": "losers"}), SG.OUTCOME_LINES["tbp_won"])
        self.assertIn(line(bracket={**p, "bracket": "losers"}, pts=(1.0, 2.0)), SG.OUTCOME_LINES["tbp_lost"])
        # An unknown game, or a playoff week without the bracket: no line (the hero has the result).
        self.assertIsNone(line(bracket={**p, "stakes": None}))
        self.assertIsNone(line(week=16, lo={"playoff_week_start": 15}))
        self.assertIn(line(week=14, lo={"playoff_week_start": 15}), SG.OUTCOME_LINES["reg_won"])
        self.assertIn(line(bracket=t, pts=(5.0, 5.0)), SG.OUTCOME_LINES["bracket_tied"])

    def test_bye_has_no_line(self):
        self.assertIsNone(line(bracket={"state": "bye", "bracket": "losers", "week": 15}))

    def test_lines_are_short_fresh_and_never_the_owners_example(self):
        for k, xs in SG.OUTCOME_LINES.items():
            for s in xs:
                self.assertLessEqual(len(s), 140, s)
                self.assertNotIn("punishment", s.lower())
                self.assertNotIn("slot", s.lower())
                self.assertLessEqual(s.count(". ") + 1, 2, s)
        # Stable: the same team, week and outcome give the same line; teams differ somewhere.
        self.assertEqual(line(), line())
        seen = set()
        for rid in range(1, 13):
            b = board()
            b["team"]["roster_id"] = rid
            seen.add(SG.outcome_line(b))
        self.assertGreater(len(seen), 1)


class Wording(unittest.TestCase):
    def test_waivers_none_says_the_result_when_settled(self):
        b = board()
        b["waivers"] = {"plan": {"decided": "won", "steps": []}}
        out = SG.waivers_plan(b)
        txt = json.dumps(out)
        self.assertNotIn("as good as", txt)
        self.assertNotIn("% to win", txt)
        self.assertIn("is won", txt)

    def test_week_matchup_is_silent_when_settled_and_states_result_when_over(self):
        self.assertEqual(SG.week_matchup(board()), [])
        over = SG.week_matchup(board(now="2026-12-22T06:00:00Z", pts=(80.0, 90.0)))
        self.assertTrue(over and over[0]["text"].startswith("Lost Week 16"), over)


class Certainty(unittest.TestCase):
    """Audit: certain words only for certain facts."""
    def path(self, odds):
        return {"rows": [{"points": i, "playoffs": x} for i, x in enumerate(odds)], "most": len(odds) - 1, "likely": 0, "banked": 0}

    def test_path_says_all_but_at_995(self):
        import league_sim as LS
        self.assertIn("all but in", LS.path_text(self.path([0.996, 0.999, 1.0])))
        self.assertNotIn("all but", LS.path_text(self.path([1.0, 1.0])))
        self.assertIn("All but out", LS.path_text(self.path([0.004, 0.0])))

    def test_must_win_only_when_a_loss_ends_it(self):
        b = board()
        b["league_odds"] = {"swing": [{"week": 16, "opponent_name": "Opp", "playoff_if_win": 0.6, "playoff_if_lose": 0.1,
                                       "win_prob": 0.5}], "teams": [{"me": True, "playoff_prob": 0.4}]}
        b["matchup"]["win_prob"] = 0.5
        b["clock"]["kickoffs"] = {"AAA": "2026-12-27T18:00:00Z"}
        texts = lambda: " ".join(x["text"] for x in SG.suggestions(b)["league"])
        self.assertNotIn("must-win", texts())
        b["league_odds"]["swing"][0]["playoff_if_lose"] = 0.0
        self.assertIn("must-win", texts())

    def test_page_odds_words_are_exact(self):
        html = (ROOT / "index.html").read_text()
        self.assertIn('x <= 0 ? "none" : x >= 1 ? "certain"', html)
        self.assertIn('w <= 0 ? "Win and you can\'t finish last"', html)


class WrapLive(unittest.TestCase):
    def test_an_empty_spot_with_a_game_to_come_is_no_result(self):
        """The live Wrap's "won" needs the same rule: an empty spot can still take a Monday player."""
        import test_wrap_live as TW
        from datetime import timedelta
        old = TW.KO
        try:
            TW.KO = {**old, "EEE": TW.EARLY, "FFF": TW.EARLY, "ZZZ": TW.MNF}   # every starter Sunday; Monday to come
            L = TW.week(now=TW.NOW)
            self.assertNotIn(L["matchup"]["state"], ("won", "lost", "tied"))
            self.assertFalse(L["over"])
            L = TW.week(now=TW.MNF + timedelta(minutes=5))                    # Monday kicked off: nobody can come in
            self.assertIn(L["matchup"]["state"], ("won", "lost", "tied"))
        finally:
            TW.KO = old


class Page(unittest.TestCase):
    """The page's twin: built Sunday while live, read Monday with Monday night still to come: settled by the clock
    ("All played", never "As good as"); a board built settled shows the result and the outcome line."""
    @classmethod
    def setUpClass(cls):
        import test_week_timing_page as WT
        if not WT._browser_ready():
            if os.environ.get("REQUIRE_BROWSER") == "1":
                raise RuntimeError("Node + Playwright are required")
            raise unittest.SkipTest("Node + Playwright not installed")
        import timing_fixture as TF
        cls.WT, cls.live = WT, TF.board("live")

    def _settled_board(self, built_state):
        b = json.loads(json.dumps(self.live))
        b["matchup"].update(win_prob=0.995, my_starters=[{"id": "m1", "team": "AAA"}, {"id": "m2", "team": "BBB"}],
                            opponent_starters=[{"id": "o1", "team": "EEE"}, {"id": "o2", "team": "BBB"}],
                            my_empty=0, opponent_empty=0, my_points=121.4, their_points=99.0, matchup_state=built_state)
        b["suggestions"]["week"] = [x for x in b["suggestions"].get("week") or [] if x.get("kind") != "matchup"]
        return b

    def test_clock_moves_a_decided_board_to_settled(self):
        b = self._settled_board("decided")
        mom = [{"name": "settled_by_clock", "now": "2026-10-12T12:00:00Z", "hero": ["All played"], "noHero": ["As good as", "Live"]}]
        out = self.WT.run_timing(b, mom)
        self.assertEqual(out.returncode, 0, out.stderr or out.stdout)
        brk = lambda h: h.replace('else if (built !== "over" && built !== "settled" && settledAt(b, t)) now = "settled";', "")
        self.assertNotEqual(self.WT.run_timing(b, mom, page=brk).returncode, 0, "the page stayed 'as good as won'")

    def test_a_board_built_settled_states_the_result_and_line(self):
        b = self._settled_board("settled")
        b["generated_at"] = b["clock"]["built"] = "2026-10-12T12:00:00Z"
        b["matchup"].update(result="won", outcome_line="Win banked. Nobody can take this one back.")
        mom = [{"name": "built_settled", "now": "2026-10-12T13:00:00Z", "hero": ["Won", "Win banked"], "noHero": ["As good as"]}]
        out = self.WT.run_timing(b, mom)
        self.assertEqual(out.returncode, 0, out.stderr or out.stdout)
        brk = lambda h: h.replace("const line = res && m.outcome_line ?", "const line = false ?")
        self.assertNotEqual(self.WT.run_timing(b, mom, page=brk).returncode, 0, "the outcome line went missing unnoticed")


if __name__ == "__main__":
    unittest.main()
