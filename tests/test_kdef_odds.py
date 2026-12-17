"""Honest K/DEF words, a second choice and the ledger's plan count (owner, 17 Dec 2026: "Close it, honest K/DEF
words"; reports/research_rival_demand.md, reports/kdef_odds_build.md). Offline, synthetic.
    python -m unittest tests.test_kdef_odds -v
"""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import display  # noqa: E402
import ledger  # noqa: E402
import waivers  # noqa: E402
from test_ledger_wide import NOW, WAIVERS, at, collect, owner_board  # noqa: E402

MAIN = "2026-12-16T15:06:00Z"     # the week's main run
LATER = "2026-12-17T15:06:00Z"
TM_MAIN = {"daily": True, "runs_utc": [MAIN, LATER], "next_run_utc": MAIN, "next_main_run_utc": MAIN}
TM_OTHER = {"daily": True, "runs_utc": [LATER], "next_run_utc": LATER, "next_main_run_utc": "2026-12-23T15:06:00Z"}
MARKET = {"uncontested": {"n": 5, "median": 2, "max": 5}, "contested": {"n": 5, "median": 8, "p75": 11, "max": 29}}


def cand(pid, name, this_week, ros, value=3.0, suggested=3, status="waivers"):
    return {"player_id": pid, "name": name, "team": pid, "this_week": this_week, "ros": ros, "my_ros": 8.0,
            "playoff_avg": ros, "availability": {"status": status}, "ros_from_week": 14,
            "importance_pivot": {"value_dollars": value, "suggested": suggested, "why": "x"}}


def kd(*pivots, goal=False):
    return {"mine": {"id": "TB", "name": "Buccaneers", "this_week": 7.0, "ros": 8.0, "playoff_avg": 8.0},
            "stream": [], "pivot": list(pivots), **({"goal_weeks": True} if goal else {}),
            "advice": [{"kind": "pivot", "player_id": pivots[0]["player_id"]}]}


def plan(k, tm, pos="DEF", left=100):
    return waivers.claim_plan(k, pos, MARKET, left, [], set(), [], "Wed", faab=left, tm=tm)


class HonestWords(unittest.TestCase):
    def test_no_uncontested_promise_and_the_measured_rate(self):
        s = plan(kd(cand("KC", "Chiefs", 11.0, 10.5)), TM_MAIN)["steps"][0]
        self.assertNotIn("uncontested", s["why"])
        self.assertNotIn("it wins one", s["why"])
        self.assertIn(f"Contested {waivers.pct(waivers.CONTEST_RATE['DEF']['main'])} of the time at this run", s["why"])
        self.assertIn("51%", s["why"])
        self.assertNotRegex(s["why"], r"\b\d in \d\b")       # one wording for a chance: a per cent
        self.assertEqual(s["contest_rate"], waivers.CONTEST_RATE["DEF"]["main"])

    def test_a_bid_under_the_contested_price_says_how_often_it_wins(self):
        s = plan(kd(cand("KC", "Chiefs", 11.0, 10.5, suggested=3)), TM_MAIN)["steps"][0]
        self.assertLess(s["bid"], waivers.CONTEST_PAID["DEF"])
        self.assertIn(f"a $3 bid wins {waivers.pct(waivers.CONTEST_WIN['DEF'])} of those", s["why"])
        self.assertIn("14%", s["why"])

    def test_a_bid_at_the_contested_price_says_so(self):
        s = plan(kd(cand("KC", "Chiefs", 11.0, 10.5, value=20, suggested=9)), TM_MAIN)["steps"][0]
        self.assertEqual(s["bid"], 9)
        self.assertIn("$9 meets the usual contested win, $8", s["why"])

    def test_other_runs_kicker_and_playoffs_read_their_own_rate(self):
        s = plan(kd(cand("KC", "Chiefs", 11.0, 10.5)), TM_OTHER)["steps"][0]
        self.assertIn("Contested 14% of the time at this run", s["why"])
        s = plan(kd(cand("K1", "Tucker", 9.0, 9.5)), TM_MAIN, pos="K")["steps"][0]
        self.assertIn("Contested 20% of the time at this run", s["why"])
        s = plan(kd(cand("KC", "Chiefs", 11.0, 10.5), goal=True), TM_MAIN)["steps"][0]
        self.assertIn("Contested 7% of the time in playoff weeks", s["why"])

    def test_words_stay_short(self):
        for tm in (TM_MAIN, TM_OTHER, None):
            for sug in (1, 3, 9):
                s = plan(kd(cand("KC", "Chiefs", 11.0, 10.5, value=20, suggested=sug)), tm)["steps"][0]
                odds = waivers.contest_odds("DEF", None, tm)
                self.assertLessEqual(len(waivers.contest_words(odds, s["bid"])), 80, s["why"])


class SecondChoice(unittest.TestCase):
    def test_named_at_the_main_run_on_the_same_drop_and_costs_nothing(self):
        p = plan(kd(cand("KC", "Chiefs", 11.0, 10.5, suggested=4), cand("HOU", "Texans", 10.0, 9.5)), TM_MAIN)
        self.assertEqual(len(p["steps"]), 2)
        first, second = p["steps"]
        self.assertEqual(second["add"]["name"], "Texans")
        self.assertEqual(second["drop"]["id"], "TB")
        self.assertEqual(second["fallback_of"], first["order"])
        self.assertTrue(second["second_choice"])
        self.assertLess(second["bid"], first["bid"])         # Sleeper tries the higher bid first
        self.assertIn("Only if the Chiefs claim loses", second["if"])

    def test_not_named_where_claims_are_rarely_contested(self):
        p = plan(kd(cand("KC", "Chiefs", 11.0, 10.5), cand("HOU", "Texans", 10.0, 9.5)), TM_OTHER)
        self.assertEqual(len(p["steps"]), 1)
        p = plan(kd(cand("K1", "Tucker", 9.0, 9.5), cand("K2", "Bass", 9.0, 9.4)), TM_MAIN, pos="K")
        self.assertEqual(len(p["steps"]), 1)

    def test_only_if_addable_before_his_game(self):
        p = plan(kd(cand("KC", "Chiefs", 11.0, 10.5), cand("HOU", "Texans", None, 9.5)), TM_MAIN)
        self.assertEqual(len(p["steps"]), 1)

    def test_only_above_the_switch_bars(self):
        p = plan(kd(cand("KC", "Chiefs", 11.0, 10.5), cand("HOU", "Texans", 10.0, 8.5)), TM_MAIN)   # +0.5 a week
        self.assertEqual(len(p["steps"]), 1)
        p = plan(kd(cand("KC", "Chiefs", 11.0, 10.5), cand("HOU", "Texans", 10.0, 9.5, value=0.6)), TM_MAIN)
        self.assertEqual(len(p["steps"]), 1)

    def test_plan_spend_counts_the_switch_only(self):
        k = kd(cand("KC", "Chiefs", 11.0, 10.5, suggested=4), cand("HOU", "Texans", 10.0, 9.5))
        out = {"faab_left": 100, "timing": TM_MAIN, "defense": k, "kicker": {}, "_fa_pool": []}
        p = waivers.build_plan(out, [], [], {"DEF": MARKET, "K": MARKET})
        self.assertEqual([s["add"]["name"] for s in p["steps"]], ["Chiefs", "Texans"])
        self.assertEqual(p["spend"], 4)
        self.assertEqual(p["steps"][1]["fallback_of"], p["steps"][0]["order"])


class PlanCountInTheLedger(unittest.TestCase):
    def test_plan_n_counts_boards_that_claim_him(self):
        wv = dict(WAIVERS, plan={"steps": [{"add": {"id": "f1"}}]})
        w = collect(board=owner_board(NOW, wv))
        w.add_board({"team": {"roster_id": 2}, "waivers": {"plan": {"steps": [{"add": {"id": "f1"}},
                                                                             {"add": {"id": "f2"}}]}}})
        w.add_board({"team": {"roster_id": 3}, "waivers": {"plan": {"steps": []}}})
        rows = w.doc()["rows"]
        self.assertEqual(rows["f1"]["plan_n"], 2)
        self.assertEqual(rows["f2"]["plan_n"], 1)
        self.assertEqual(rows["f3"]["plan_n"], 0)
        self.assertEqual(rows["f1"]["plan_boards"], 3)
        self.assertNotIn("plan_n", rows["r1"])                       # rostered rows: no count
        with tempfile.TemporaryDirectory() as d:
            rec = ledger.update(owner_board(), Path(d), now=at(NOW), wide=w.doc())
        self.assertEqual(rec["league"]["f1"]["plan_n"], 2)

    def test_never_on_the_published_board(self):
        b = {"waivers": {"targets": [{"player_id": "f1", "pos": "WR", "plan_n": 3, "plan_boards": 12}]}}
        pub = display.public_board(b)
        self.assertNotIn("plan_n", pub["waivers"]["targets"][0])
        self.assertNotIn("plan_boards", pub["waivers"]["targets"][0])


if __name__ == "__main__":
    unittest.main()
