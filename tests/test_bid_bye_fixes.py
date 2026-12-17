"""Gap hunt fixes (owner, 17 Dec 2026: "Fix the 3 bid/bye bugs"). Offline, synthetic.

1. A bid never sits under the price its own words say wins (bid_value.suggest_bid, dollars).
2. A week with no game that counts (playoff bye) has no "now": no "Starts now", no "This week matters
   more", no this-week gain on a K/DEF switch; a K/DEF switch is not vetoed by a later playoff week.
3. A K/DEF switch has one bid, its row's bid rule (claim_plan reads importance_pivot.suggested).
"""
import re
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import bid_value  # noqa: E402
import stakes  # noqa: E402
import waivers  # noqa: E402

MARKS = re.compile(r"worth \$(\d+) · market \$(\d+) · bid \$(\d+)")


class BidMatchesItsWords(unittest.TestCase):
    def test_worth_2_market_2_bids_2(self):
        sug, verdict, why = bid_value.suggest_bid(2.0, {"likely": 2, "p75": 3, "p90": 4}, 9, "starter now")
        self.assertEqual(sug, 2, why)
        self.assertIn("worth $2 · market $2 · bid $2", why)

    def test_worth_19_never_bids_above_worth(self):
        # Leftover (owner, 17 Dec 2026): half-up rounding bid $2 on a $1.90 worth, above my value.
        sug, verdict, why = bid_value.suggest_bid(1.9, {"likely": 2, "p75": 3, "p90": 4}, 9, "starter now")
        self.assertEqual(sug, 1, why)
        self.assertIn("worth $1 · market $2 · bid $1", why)

    def test_worth_150_bids_1_not_2(self):
        sug, _, why = bid_value.suggest_bid(1.5, {"likely": 1, "p75": 1, "p90": 2}, 9, "starter now")
        self.assertEqual(sug, 1, why)
        self.assertIn("worth $1", why)
        self.assertEqual(bid_value.dollars(1.9999999999), 2)   # float noise keeps a whole dollar

    def test_faab_1_bids_1_and_says_worth_1(self):
        sug, _, why = bid_value.suggest_bid(1.9, {"likely": 2, "p75": 3, "p90": 4}, 1, "starter now")
        self.assertEqual(sug, 1)
        self.assertIn("worth $1 · market $2 · bid $1", why)

    def test_never_under_the_market_its_words_meet(self):
        for v10 in range(10, 120):
            v = v10 / 10 + 0.04
            for likely in (0, 1, 1.5, 2, 2.5, 3, 4, 6):
                for faab in (1, 3, 9, 100):
                    for cls in ("starter now", "starter soon", "future"):
                        sug, _, why = bid_value.suggest_bid(v, {"likely": likely, "p75": likely + 1,
                                                                "p90": likely + 2}, faab, cls)
                        m = MARKS.search(why)
                        self.assertIsNotNone(m, why)
                        worth, market, bid = map(int, m.groups())
                        self.assertEqual(bid, sug, why)
                        self.assertLessEqual(sug, faab, why)
                        self.assertLessEqual(sug, worth, why)
                        self.assertLessEqual(sug, v, why)          # never above the worth itself
                        if worth >= market:
                            self.assertGreaterEqual(sug, market, why)

    def test_under_one_dollar_is_no_claim(self):
        sug, verdict, why = bid_value.suggest_bid(0.7, {"likely": 1}, 50, "starter now")
        self.assertEqual((sug, verdict), (0, "skip"))
        self.assertNotIn("worth $1", why)


SLOTS = ["QB", "RB", "WR", "TE", "FLEX", "DEF"]


def _roster(weekly_def):
    base = [("q", "QB", 20.0), ("r", "RB", 15.0), ("w", "WR", 14.0), ("t", "TE", 12.0), ("f", "WR", 13.0)]
    out = [{"id": i, "pos": p, "weekly": {w: v for w in (15, 16, 17)}, "p_play": 1.0, "sd": 1.0} for i, p, v in base]
    out.append({"id": "mine", "pos": "DEF", "weekly": weekly_def, "p_play": 1.0, "sd": 1.0})
    return out


BYE_SEMI = {15: 0.0, 16: 1.0, 17: 1.0}      # top seed: a bye in Week 15, the semi-final in Week 16


class ByeWeekHasNoNow(unittest.TestCase):
    def test_importance_on_a_bye_week_is_not_starts_now(self):
        roster = _roster({15: 8.0, 16: 8.0, 17: 8.0})
        cand = {"id": "c", "pos": "DEF", "weekly": {15: 11.5, 16: 9.8, 17: 9.0}, "p_play": 1.0, "sd": 1.0}
        imp = bid_value.importance(roster, cand, "mine", SLOTS, 15, 30, {"likely": 2, "p75": 3},
                                   playoff_prob=BYE_SEMI, sims=0)
        self.assertNotEqual(imp["class"], "starter now", imp["why"])
        self.assertNotIn("Starts now", imp["why"])
        self.assertNotIn(15, imp["start_weeks"])
        # A regular week (or a game that counts) still reads "Starts now".
        live = bid_value.importance(roster, cand, "mine", SLOTS, 15, 30, {"likely": 2, "p75": 3},
                                    playoff_prob={15: 1.0, 16: 1.0, 17: 1.0}, sims=0)
        self.assertEqual(live["class"], "starter now")

    def test_a_later_week_never_vetoes_the_semi_final(self):
        """Board 7: +4.1 on the bye, +1.8 in the semi, -2.7 in the final. Worth is the semi's gain; the
        final is a switch back, not a loss."""
        roster = _roster({15: 7.0, 16: 8.0, 17: 11.0})
        cand = {"id": "c", "pos": "DEF", "weekly": {15: 11.1, 16: 9.8, 17: 8.3}, "p_play": 1.0, "sd": 1.0}
        imp = bid_value.importance(roster, cand, "mine", SLOTS, 15, 30, {"likely": 1, "p75": 2},
                                   playoff_prob=BYE_SEMI, sims=0)
        self.assertGreater(imp["pts_over_lineup"], 1.5, imp)
        self.assertGreaterEqual(imp["value_dollars"], 1)


def _board():
    return {"week": 15, "matchup": {},
            "bracket": {"now": {"week": 15, "state": "bye"}},
            "league_odds": {"playoff_week_start": 15, "bracket": True,
                            "teams": [{"me": True, "title_prob": 0.3,
                                       "week_goal": {"15": {"title": 0.0, "last": 0.0},
                                                     "16": {"title": 1.0, "last": 0.0},
                                                     "17": {"title": 0.55, "last": 0.0}}}],
                            "playoff_swing": [{"week": 16, "p_play": 1.0, "win_prob": 0.55, "title_if_win": 0.55,
                                               "title_if_lose": 0.0, "last_if_win": 0.0, "last_if_lose": 0.0},
                                              {"week": 17, "p_play": 0.55, "win_prob": 0.5, "title_if_win": 1.0,
                                               "title_if_lose": 0.0, "last_if_win": 0.0, "last_if_lose": 0.0}]},
            "goals": {"playoffs": 1.0, "title": 1.0, "avoid_last": 0.5},
            "waivers": {"timing": {"runs_utc": []}}}


def _step(gains):
    return {"kind": "claim", "add": {"id": "HOU", "name": "Texans", "pos": "DEF"},
            "drop": {"id": "BUF", "name": "Bills", "pos": "DEF"}, "gain_week": gains[15],
            "importance": {"weeks": [{"week": w, "gain": g, "starts": g > 0} for w, g in gains.items()]}}


class ByeWeekStakes(unittest.TestCase):
    NOW = datetime(2026, 12, 17, 10, 0, tzinfo=timezone.utc)

    def test_no_now_and_no_veto(self):
        b = _board()
        st = stakes.weigh(_step({15: 4.1, 16: 1.8, 17: -2.7}), b, stakes.week_values(b), None, self.NOW)
        self.assertEqual(st["pts_now"], 0.0)
        self.assertTrue(st.get("no_game_now"))
        self.assertEqual(st["verdict"], "worth it", st)
        txt = stakes.text(st, _step({15: 4.1, 16: 1.8, 17: -2.7}))
        self.assertNotIn("Now", txt)
        self.assertNotIn("This week matters more", txt)

    def test_skip_on_a_bye_never_speaks_of_this_week(self):
        b = _board()
        st = stakes.weigh(_step({15: 4.1, 16: -1.0, 17: 0.0}), b, stakes.week_values(b), None, self.NOW)
        self.assertEqual(st["verdict"], "not worth it")
        txt = stakes.text(st, {})
        self.assertNotIn("this week", txt.lower())
        self.assertNotIn("Now", txt)


def _kd(no_game=False, value=1.9, suggested=2):
    pivot = {"player_id": "KC", "name": "Chiefs", "team": "KC", "this_week": 11.2, "ros": 10.3,
             "playoff_avg": 10.3, "availability": {"status": "waivers"}, "ros_from_week": 15,
             "importance_pivot": {"value_dollars": value, "suggested": suggested, "why": "x"}}
    return {"mine": {"id": "TB", "name": "Buccaneers", "this_week": 8.7, "ros": 9.2, "playoff_avg": 8.8},
            "stream": [], "pivot": [pivot], "goal_weeks": True,
            **({"no_game_now": True} if no_game else {}),
            "advice": [{"kind": "pivot", "player_id": "KC"}]}


MARKET = {"uncontested": {"n": 5, "median": 2, "max": 5},
          "contested": {"n": 5, "median": 8, "p75": 11, "max": 29}}


class OneBidPerSwitch(unittest.TestCase):
    def test_switch_bids_its_row_rule_not_every_contested_claim(self):
        p = waivers.claim_plan(_kd(value=9.6, suggested=4), "DEF", MARKET, 100, [], set(), [], "Wed", faab=100)
        s = p["steps"][0]
        self.assertEqual(s["bid"], 4, s["why"])
        self.assertNotIn("beats every contested", s["why"])

    def test_switch_bid_meets_the_price_its_words_say_wins(self):
        p = waivers.claim_plan(_kd(value=1.9, suggested=2), "DEF", MARKET, 9, [], set(), [], "Wed", faab=9)
        s = p["steps"][0]
        self.assertIn("Contested 7% of the time in playoff weeks", s["why"])     # honest odds (kdef_odds_build.md), not "it wins one"
        self.assertGreaterEqual(s["bid"], MARKET["uncontested"]["median"], s["why"])

    def test_a_switch_under_the_market_says_it_may_lose(self):
        p = waivers.claim_plan(_kd(value=1.2, suggested=1), "DEF", MARKET, 9, [], set(), [], "Wed", faab=9)
        s = p["steps"][0]
        self.assertEqual(s["bid"], 1)
        self.assertIn("bid wins 14% of those", s["why"])          # a bid under the contested price: how often it wins one
        self.assertNotIn("it wins one", s["why"])

    def test_bye_week_switch_has_no_this_week_gain(self):
        p = waivers.claim_plan(_kd(no_game=True), "DEF", MARKET, 9, [], set(), [], "Wed", faab=9)
        self.assertEqual(p["steps"][0]["gain_week"], 0.0)
        p = waivers.claim_plan(_kd(), "DEF", MARKET, 9, [], set(), [], "Wed", faab=9)
        self.assertEqual(p["steps"][0]["gain_week"], 2.5)


class SwitchSkippedBidIsNoClaim(unittest.TestCase):
    """Leftover (owner, 17 Dec 2026): with no FAAB left the switch bid $1 through max(1, ...)."""

    def test_no_faab_left_is_no_claim(self):
        p = waivers.claim_plan(_kd(value=9.6, suggested=4), "DEF", MARKET, 0, [], set(), [], "Wed", faab=100)
        self.assertFalse([s for s in (p or {}).get("steps", []) if s["kind"] == "claim"], p)
        self.assertTrue(any("not claimed" in x for x in p["skipped"]), p)

    def test_under_the_league_minimum_is_no_claim(self):
        tm = {"min_bid": 5}
        p = waivers.claim_plan(_kd(value=9.6, suggested=4), "DEF", MARKET, 3, [], set(), [], "Wed", faab=100, tm=tm)
        self.assertFalse([s for s in (p or {}).get("steps", []) if s["kind"] == "claim"], p)
        p = waivers.claim_plan(_kd(value=9.6, suggested=4), "DEF", MARKET, 9, [], set(), [], "Wed", faab=100, tm=tm)
        self.assertEqual(p["steps"][0]["bid"], 5)      # the league's minimum, never under it

    def test_free_agent_switch_needs_no_faab(self):
        kd = _kd(value=9.6, suggested=4)
        kd["pivot"][0]["availability"] = {"status": "free_agent"}
        p = waivers.claim_plan(kd, "DEF", MARKET, 0, [], set(), [], "Wed", faab=100)
        self.assertEqual(p["steps"][0]["kind"], "now")

    def test_timing_reads_the_live_minimum(self):
        now = datetime(2026, 12, 17, 12, tzinfo=timezone.utc)
        self.assertEqual(waivers.timing([], {"waiver_bid_min": 2}, now)["min_bid"], 2.0)
        self.assertEqual(waivers.timing([], {}, now)["min_bid"], 0.0)


class RegularSeasonUnchanged(unittest.TestCase):
    """Review: no bracket, no zero-weight week: no "no game", and a K/DEF's later loss still counts."""
    NOW = datetime(2026, 12, 3, 10, 0, tzinfo=timezone.utc)

    def test_regular_week_keeps_now_and_later_losses(self):
        b = {"week": 13, "matchup": {"win_prob": 0.5}, "league_odds": {"playoff_week_start": 15},
             "goals": {"playoffs": 1.0, "title": 1.0, "avoid_last": 0.5}, "waivers": {"timing": {"runs_utc": []}}}
        step = _step({13: 4.0, 14: -3.0, 15: 0.0})
        step["gain_week"] = 4.0
        st = stakes.weigh(step, b, stakes.week_values(b), None, self.NOW)
        self.assertNotIn("no_game_now", st)
        self.assertEqual(st["pts_now"], 4.0)
        self.assertEqual(st["pts_later"], -3.0)
        self.assertTrue(stakes.marks(st).startswith("Now"))


class SkipTitleOnABye(unittest.TestCase):
    def _board(self, no_game):
        import suggestions
        st = {"verdict": "not worth it", "text": "x", **({"no_game_now": True} if no_game else {})}
        b = {"week": 15, "matchup": {}, "waivers": {"plan": {"steps": [
            {"kind": "claim", "order": 1, "fallback_of": None, "bid": 3,
             "add": {"id": "HOU", "name": "Houston Texans", "pos": "DEF"},
             "drop": {"id": "BUF", "name": "Buffalo Bills", "pos": "DEF"}, "stakes": st}]}}}
        return suggestions.waivers_plan(b)[0]["text"]

    def test_skip_title_drops_this_week_only_on_a_bye(self):
        self.assertEqual(self._board(True), "Skip Texans: keep Bills")
        self.assertEqual(self._board(False), "Skip Texans: keep Bills this week")


if __name__ == "__main__":
    unittest.main()
