"""Offline tests for league_sim.NOW_AS_CARD (Stage 4, reports/stage4_league_odds.md): the coming week
drawn as the matchup card does. Off = today's odds exactly. No network, standard library only."""
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import league_sim as LS  # noqa: E402
from test_league_sim import SETTINGS, TEAMS, round_robin, season  # noqa: E402


def uneven(done=6):
    """Team 1 projects 12 points over its Week 7 opponent but has scored 30 a week under the league."""
    means = {t: 110.0 for t in TEAMS}
    means[1] = 122.0
    points = {w: {t: (70.0 if t == 1 else 100.0) for t in TEAMS} for w in range(1, done + 1)}
    return season(done, means=means, points=points)


def card_chance(dists, week, a, b):
    (ma, sa), (mb, sb) = dists[week][a], dists[week][b]
    return 0.5 * (1 + math.erf((ma - mb) / math.sqrt(2 * (sa * sa + sb * sb))))


class NowAsCard(unittest.TestCase):
    def test_switch_is_off_and_the_values_stand(self):
        self.assertIs(LS.NOW_AS_CARD, False)
        self.assertEqual((LS.TAU, LS.BLEND), (48.0, 0.5))

    def test_off_is_today_exactly(self):
        results, schedule, dists = uneven()
        a = LS.simulate(TEAMS, schedule, results, dists, SETTINGS, n=800, seed=7, my=1)
        b = LS.simulate(TEAMS, schedule, results, dists, SETTINGS, n=800, seed=7, my=1, now_as_card=False)
        self.assertEqual(a, b)

    def test_on_this_week_matches_the_card(self):
        results, schedule, dists = uneven()
        opp = next(y if x == 1 else x for x, y in round_robin(7) if 1 in (x, y))
        want = card_chance(dists, 7, 1, opp)                     # about 0.66
        on = LS.simulate(TEAMS, schedule, results, dists, SETTINGS, n=6000, seed=7, my=1, now_as_card=True)
        off = LS.simulate(TEAMS, schedule, results, dists, SETTINGS, n=6000, seed=7, my=1)
        now_on, now_off = on["swing"][0], off["swing"][0]
        self.assertEqual((now_on["week"], now_on["opponent"]), (7, opp))
        self.assertAlmostEqual(now_on["win_prob"], want, delta=0.025)
        # Today the form blend and the offset pull the same game well away from the card.
        self.assertGreater(abs(now_off["win_prob"] - want), 0.05)

    def test_on_later_weeks_keep_the_offset_and_the_form(self):
        results, schedule, dists = uneven()
        on = LS.simulate(TEAMS, schedule, results, dists, SETTINGS, n=6000, seed=7, my=1, now_as_card=True)
        off = LS.simulate(TEAMS, schedule, results, dists, SETTINGS, n=6000, seed=7, my=1)
        for a, b in zip(on["swing"][1:], off["swing"][1:]):
            self.assertAlmostEqual(a["win_prob"], b["win_prob"], delta=0.03)
        self.assertAlmostEqual(sum(x["playoff_prob"] for x in on["teams"].values()), 6.0, places=3)

    def test_a_live_week_is_unchanged_by_the_switch(self):
        results, schedule, dists = uneven()
        live = {7: {t: (105.0, 9.0) for t in TEAMS}}
        a = LS.simulate(TEAMS, schedule, results, dists, SETTINGS, n=800, seed=7, my=1, live=live)
        b = LS.simulate(TEAMS, schedule, results, dists, SETTINGS, n=800, seed=7, my=1, live=live, now_as_card=True)
        self.assertEqual(a, b)

    def test_module_switch_is_read(self):
        results, schedule, dists = uneven()
        want = LS.simulate(TEAMS, schedule, results, dists, SETTINGS, n=800, seed=7, my=1, now_as_card=True)
        LS.NOW_AS_CARD = True
        try:
            got = LS.simulate(TEAMS, schedule, results, dists, SETTINGS, n=800, seed=7, my=1)
        finally:
            LS.NOW_AS_CARD = False
        self.assertEqual(got, want)


_SWITCH_OFF = []


def setUpModule():
    """These tests pin today's mechanics with league_sim.DERIVED_R3 off; its ON state (owner, 23 Dec 2026) is tested in tests/test_redo_r3.py."""
    from unittest import mock as _m
    p = _m.patch("league_sim.DERIVED_R3", False)
    p.start()
    _SWITCH_OFF.append(p)


def tearDownModule():
    while _SWITCH_OFF:
        _SWITCH_OFF.pop().stop()


if __name__ == "__main__":
    unittest.main()
