"""Trades (CLAUDE.md "Trades"): the fair band (trade_tools.fair / trades.favours) at its edges, and
"Get a pick"'s cheapest fair way per currency (trades._pick_options): the smallest FAAB amount they'd
accept, a pick swap at chart value (PICK_FAIR), a player only when realistic.

Already covered (not repeated): fair on a close and a lopsided pair (test_trade_tools), pick_hunt's
teams, one option per currency, cheapest-first order and the closed-deadline case (test_trades.Reacquire).
Offline and synthetic: a stub League and a stubbed _offer whose gains are simple functions of what moves.
    python -m unittest tests.test_trade_rules -v
"""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import trade_tools as TT  # noqa: E402
import trades as T  # noqa: E402


class FairBand(unittest.TestCase):
    def test_even_within_the_larger_of_3_points_and_15_percent(self):
        self.assertEqual(T.favours(3.0, 0.0), "even")          # 3-point floor
        self.assertEqual(T.favours(3.01, 0.0), "you")
        self.assertEqual(T.favours(0.0, 3.01), "them")
        self.assertEqual(T.favours(40.0, 34.0), "even")        # 15% of 40 = 6
        self.assertEqual(T.favours(40.0, 33.9), "you")
        self.assertEqual(T.favours(-2.0, 0.5), "even")         # a small loss to me is still even

    def test_fair_is_exactly_even(self):
        for mg, tg in ((3.0, 0.0), (40.0, 34.0), (40.0, 33.9), (0.0, 3.01), (10.0, 10.0)):
            self.assertEqual(TT.fair(mg, tg), T.favours(mg, tg) == "even", (mg, tg))


def stub_league(faab=100):
    return SimpleNamespace(
        R={1: {"picks": {2: 1, 5: 1}, "players": ["a", "b"], "faab": faab}, 2: {"picks": {4: 1}, "players": []}},
        P={"a": {"pos": "WR"}, "b": {"pos": "RB"}},
        pv={2: 30.0, 4: 15.0, 5: 8.0},
        evaluate=lambda me, rid, give, get, **kw: {"give": tuple(give), **kw})


def fake_offer(L, me, them, give, get, ev, chart, my_picks=(), their_picks=(), my_faab=0, their_faab=0):
    base = {"_give": list(give), "_get": list(get), "_picks": (list(my_picks), list(their_picks)),
            "_faab": (my_faab, their_faab), "_tol": 0.0, "_their_chart": 0.0, "_floor": 0.0,
            "my_picks": tuple(my_picks), "my_faab": my_faab, "give": tuple(give)}
    if my_faab:            # they want 25+; every 5 costs me a little
        return {**base, "my_gain": 12.0 - 0.05 * my_faab, "their_gain": 0.4 * my_faab - 10.0}
    if my_picks:           # chart value I give: my gain falls with it, theirs rises
        given = sum(L.pv[k] for k in my_picks)
        return {**base, "my_gain": 20.0 - 0.3 * given, "their_gain": given - 5.0}    # they would take my 5th
    if give == ["a"]:
        return {**base, "my_gain": 3.0, "their_gain": 2.0}
    return {**base, "my_gain": -1.0, "their_gain": 5.0}        # "b": costs me


class CheapestWayToAPick(unittest.TestCase):
    CHART = {"a": {"value": 10.0}, "b": {"value": 5.0}}

    def options(self, faab=100):
        with mock.patch.object(T, "_offer", fake_offer):
            return T._pick_options(stub_league(faab), 1, 2, 4, self.CHART)

    def test_faab_is_the_smallest_amount_they_accept(self):
        o = self.options()
        self.assertEqual(o["faab"]["my_faab"], 25)             # 20 is short (their gain -2), 25 is the first yes
        self.assertEqual(o["faab"]["my_faab"] % T.FAAB_STEP, 0)

    def test_no_faab_offer_beyond_my_budget(self):
        self.assertNotIn("faab", self.options(faab=20))
        self.assertEqual(self.options(faab=25)["faab"]["my_faab"], 25)

    def test_a_pick_swap_must_give_them_chart_value(self):
        o = self.options()
        # My 5th (8 points) is under 0.95 x 15 for their 4th: though they would take it and it costs me least,
        # it is not offered (the league trades picks at about chart value).
        self.assertEqual(o["picks"]["my_picks"], (2,))
        self.assertGreaterEqual(sum(stub_league().pv[k] for k in o["picks"]["my_picks"]), T.PICK_FAIR * 15.0)

    def test_player_only_when_it_gains_me_something(self):
        self.assertEqual(self.options()["player"]["give"], ("a",))


if __name__ == "__main__":
    unittest.main()
