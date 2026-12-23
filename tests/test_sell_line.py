"""Offline tests for the sell line on Trades (trades.sell_block; owner, 23 Dec 2026: "Yes, under 10%";
reports/research_sell_when_out.md §3 job A, reports/sell_line_build.md). No network, no numpy."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))

import display  # noqa: E402
import model as MD  # noqa: E402
import trades as T  # noqa: E402
import test_trades as TT  # noqa: E402


def base(p, week=11):
    """test_trades.universe(), the week before the deadline, my team at playoff odds p: Skattle Ranch
    (out of the race) holds Caleb Douglas, who would join my best two keepers."""
    u = TT.universe()
    u["week"] = week
    u["playoff_start"] = 15
    u["rosters"][11]["playoff_prob"] = p
    return u


def spare(p, week=11):
    """base(), and the contender holds three keepers: C WR2 (round 9) is his spare third."""
    u = base(p, week)
    P = u["players"]
    P["c_rb"].update(keep_round=6, keepable=True, par=50.0)
    P["c_wr"].update(keep_round=7, keepable=True, par=40.0)
    P["c_wr2"].update(keep_round=9, keepable=True, par=25.0)
    return u


def sell(u):
    return TT.build(u)["sell"]


class When(unittest.TestCase):
    def test_half_a_percent_leads_with_it(self):
        s = sell(base(0.005))
        self.assertIsNotNone(s)
        self.assertTrue(s["line"].startswith("Under 1% for the playoffs. Sell points for a keeper: "), s["line"])
        self.assertIn("Douglas", s["line"])

    def test_five_percent_leads_with_it(self):
        s = sell(spare(0.05))
        self.assertIsNotNone(s)
        self.assertTrue(s["line"].startswith("5% for the playoffs. Trade for a keeper: "), s["line"])

    def test_twenty_percent_and_the_cut_do_not(self):
        self.assertIsNone(sell(spare(0.20)))
        self.assertIsNone(sell(spare(T.SELL_ODDS)))
        self.assertIsNone(sell(base(0.20)))

    def test_no_odds_no_line(self):
        self.assertIsNone(sell(base(None)))

    def test_past_the_deadline_no_line(self):
        u = base(0.005, week=13)          # deadline Week 12
        self.assertIsNone(sell(u))

    def test_playoffs_no_line(self):
        u = base(0.005, week=15)
        u["deadline_week"] = 16           # a league whose deadline runs into its playoffs
        self.assertIsNone(sell(u))

    def test_offseason_no_line(self):
        u = base(0.005)
        u["offseason"] = True
        self.assertIsNone(sell(u))

    def test_two_better_keepers_get_none(self):
        u = spare(0.005)
        u["players"]["m_rb1"]["par"] = 90.0
        u["players"]["m_rb2"]["par"] = 80.0
        self.assertIsNone(sell(u))


class What(unittest.TestCase):
    def test_offers_give_only_players_without_keeper_value_and_get_a_new_best_two_keeper(self):
        u = spare(0.005)
        L = T.League(u)
        s = sell(u)
        self.assertLessEqual(len(s["offers"]), T.SELL_N)
        for o in s["offers"]:
            for x in o["give"]:
                self.assertEqual(x["kind"], "player")
                self.assertLess(L.delta * L.keeper_value(x["id"]), T.SELL_KEEP_MAX)
            got = [x["id"] for x in o["get"] if x["kind"] == "player"]
            self.assertTrue(got and all(L._kc(g) for g in got))
            self.assertGreater(o["next_pts"], 0)
            self.assertIn("partner", o)

    def test_no_offer_names_a_pick(self):
        """Player for player only: no pick either way, so never a pick a team needs (Douglas's owner has
        no 10th; the contender keeps three)."""
        for u in (base(0.005), spare(0.005), spare(0.05)):
            s = sell(u)
            for o in s["offers"]:
                self.assertFalse([x for x in o["give"] + o["get"] if x["kind"] != "player"], o)

    def test_the_search_is_player_for_player(self):
        """Every search the sell block runs is asked for no picks or FAAB either way, and for the keeper
        alone from their side (on these fixtures a pick variant never wins, so the outputs alone can't
        tell; this pins the request)."""
        from unittest import mock
        calls = []
        real = T.search

        def spy(*a, **k):
            calls.append(k)
            return real(*a, **k)
        with mock.patch.object(T, "search", spy):
            u = spare(0.005)
            L = T.League(u)
            chart = {r["id"]: r for r in T.chart_rows(L, {}, {})}
            self.assertIsNotNone(T.sell_block(L, 11, chart, {}))
        self.assertTrue(calls)
        for k in calls:
            self.assertIs(k.get("picks"), False, k)
            self.assertEqual(k.get("their_pool"), [], k)
            self.assertEqual(len(k.get("must_get") or ()), 1, k)

    def test_spare_keepers_first(self):
        s = sell(spare(0.005))
        self.assertGreaterEqual(len(s["offers"]), 2)
        self.assertTrue(s["offers"][0]["spare"])
        self.assertEqual(s["offers"][0]["partner"]["name"], "Contender")
        self.assertFalse(s["offers"][1]["spare"])

    def test_fair_at_my_measured_weight(self):
        import trade_tools as TO
        for o in sell(spare(0.005))["offers"] + sell(spare(0.05))["offers"]:
            self.assertTrue(TO.fair(o["my_gain"], o["their_gain"]), o)
            self.assertGreater(o["my_gain"], 0)

    def test_weights_follow_the_research_and_the_floor(self):
        self.assertEqual(T.sell_weight(0.005), T.C_MIN)       # 0.26 measured, the floor holds
        self.assertEqual(T.sell_weight(0.03), 0.34)
        self.assertEqual(T.sell_weight(0.07), 0.50)

    def test_never_a_keeper_i_hold_no_pick_for_or_a_rule_bars(self):
        """Douglas costs a 10th: without my 10th (or a 9th or 11th to move to) he is no keeper for me,
        so no offer; a player kept two seasons running (the fixture's Spent WR, par 60) is never bought."""
        u = base(0.005)
        for r in (9, 10, 11):
            u["rosters"][11]["picks"].pop(r, None)
        s = sell(u)
        self.assertFalse(s and [o for o in s["offers"] if any(x["id"] == "cd" for x in o["get"])], s)
        for v in (base(0.005), spare(0.005)):
            for o in (sell(v) or {"offers": []})["offers"]:
                self.assertNotIn("c_wr3", [x["id"] for x in o["get"]])

    def test_card_and_line_say_next_season_in_one_unit(self):
        """The line's "adds N next season" is the card's "next season +N" (keeper points), not a
        second number for the same thing in now-points."""
        s = sell(base(0.005))
        o = s["offers"][0]
        n = f"{o['next_pts']:.0f}"
        self.assertIn(f"adds {n} next season", s["line"])
        self.assertIn(f"next season +{n} for you", o["why"])

    def test_two_teams_from_one_universe_do_not_leak(self):
        """Boards built one after another from the same universe (as league_boards does on a shared
        Ctx): the sell search on my board changes nothing on the next team's Trades block."""
        import copy
        u = base(0.005)
        alone = copy.deepcopy(u)
        alone["my_roster"] = 3
        want = TT.build(alone)
        self.assertIsNotNone(TT.build(u)["sell"])          # my board runs the sell search first
        u["my_roster"] = 3
        self.assertEqual(TT.build(u), want)

    def test_the_rest_of_the_block_is_unchanged_by_the_search(self):
        from unittest import mock
        with_sell = TT.build(base(0.005))
        with mock.patch.object(T, "sell_block", lambda *a, **k: None):
            without = TT.build(base(0.005))
        self.assertIsNotNone(with_sell.pop("sell"))
        without.pop("sell")
        self.assertEqual(with_sell, without)

    def test_the_search_leaves_the_league_as_it_was(self):
        u = base(0.005)
        L = T.League(u)
        chart = {r["id"]: r for r in T.chart_rows(L, {}, {})}
        before = dict(L.c), L._before(11)
        T.sell_block(L, 11, chart, {})
        self.assertEqual((dict(L.c), L._before(11)), before)


class Words(unittest.TestCase):
    def test_line_within_the_cap_and_states_last_place(self):
        for u in (base(0.005), spare(0.005), spare(0.05)):
            line = sell(u)["line"]
            self.assertLessEqual(len(line), MD.SAY_MAX)
            self.assertLessEqual(line.count(". "), 1)
            self.assertIn("last-place odds", line)
            for bad in ("slot", "tank", "if he plays"):
                self.assertNotIn(bad, line.lower())

    def test_example_wording(self):
        self.assertEqual(T.sell_words(0.03, ["Cooper Kupp"], "Tyrone Tuten", 23.0, 1.0),
                         "3% for the playoffs. Sell points for a keeper: Kupp for Tuten adds 23 next season; "
                         "last-place odds up 1 point.")

    def test_long_names_keep_the_cost(self):
        line = T.sell_words(0.004, ["Marquez Valdes-Scantling-Longername", "Christopher Wellington-Smithers III"],
                            "Jaxon Smith-Njigba-Featherstonehaugh", 23.4, 1.4)
        self.assertLessEqual(len(line), MD.SAY_MAX)
        self.assertIn("last-place odds up 1 point", line)         # the deal shortens first
        self.assertIn("Smith-Njigba-Featherstonehaugh adds 23 next season", line)

    def test_no_cost_says_unchanged(self):
        self.assertEqual(T.sell_words(0.05, ["Al Bench"], "Cy Keeper", 7.0, 0.0),
                         "5% for the playoffs. Trade for a keeper: Bench for Keeper adds 7 next season; "
                         "last-place odds unchanged.")


class Published(unittest.TestCase):
    def test_public_board_keeps_the_line(self):
        b = {"trades": TT.build(base(0.005))}
        pub = display.public_board(b)
        self.assertEqual(pub["trades"]["sell"]["line"], b["trades"]["sell"]["line"])
        self.assertEqual(len(pub["trades"]["sell"]["offers"]), len(b["trades"]["sell"]["offers"]))


if __name__ == "__main__":
    unittest.main()
