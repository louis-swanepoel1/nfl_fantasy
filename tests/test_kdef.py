"""Offline tests for kicker availability (scripts/kdef.py). No network.
    python -m unittest tests.test_kdef -v
"""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import kdef  # noqa: E402


def k(gsis, team, week):
    return {"position": "K", "player_id": gsis, "team": team, "week": str(week)}


def season_pw(cut_week=6, weeks=12):
    """Team T: kicker A until he's cut after week cut_week-1, then B. Team U: C all year."""
    pw = [k("A", "T", w) for w in range(1, cut_week)] + [k("B", "T", w) for w in range(cut_week, weeks + 1)]
    pw += [k("C", "U", w) for w in range(1, weeks + 1)]
    games = {(t, w): {} for t in ("T", "U") for w in range(1, weeks + 1)}
    return pw, games


def model_for(seasons, current, week):
    """A KickerModel with only its availability part wired up."""
    km = kdef.KickerModel.__new__(kdef.KickerModel)
    data = [SimpleNamespace(season=s, pw=[r for r in pw if s != current or int(r["week"]) < week], games=g)
            for s, (pw, g) in seasons.items()]
    km.ctx = SimpleNamespace(inp=SimpleNamespace(season=current), seasons=data,
                             cur=next(d for d in data if d.season == current))
    km._cur_kicks = kdef.kicks_by_team(km.ctx.cur.pw)
    km.active = km._learn_active()
    return km


class Status(unittest.TestCase):
    def test_incumbent_displaced_and_unknown(self):
        pw, _ = season_pw()
        by = kdef.kicks_by_team(pw)
        self.assertEqual(kdef.kicker_status(by, "A", "T", 5), "incumbent")
        self.assertEqual(kdef.kicker_status(by, "A", "T", 7), "displaced")
        self.assertEqual(kdef.kicker_status(by, "B", "T", 7), "incumbent")
        self.assertIsNone(kdef.kicker_status(by, "A", "T", 1))

    def test_events_follow_the_boards_three_week_window(self):
        pw, games = season_pw(cut_week=6)
        ev = kdef.active_events(pw, games)
        # A is projected in weeks 6-8 (last kick week 5): incumbent at 6, displaced at 7 and 8; never kicks.
        a_events = [e for e in ev if e[1] == 0]
        self.assertEqual(sorted(a_events), [("displaced", 0), ("displaced", 0), ("incumbent", 0)])
        self.assertTrue(all(kicked == 1 for st, kicked in ev if st == "incumbent" and (st, kicked) not in a_events))

    def test_bye_weeks_are_not_events(self):
        pw, games = season_pw()
        del games[("U", 4)]
        pw = [r for r in pw if not (r["team"] == "U" and r["week"] == "4")]
        weeks_u = [e for e in kdef.active_events(pw, games)]
        self.assertEqual(len(weeks_u), len(kdef.active_events(*season_pw())) - 1)


class Availability(unittest.TestCase):
    def test_displaced_kicker_is_discounted_incumbent_is_not(self):
        seasons = {y: season_pw(cut_week=4 + (y % 5)) for y in range(2020, 2026)}
        seasons[2026] = season_pw(cut_week=6)
        km = model_for(seasons, 2026, week=8)
        self.assertLess(km.p_active("A", "T", 8), 0.3)   # someone else kicked week 7
        self.assertGreater(km.p_active("B", "T", 8), 0.9)
        self.assertGreater(km.p_active("C", "U", 8), 0.9)
        self.assertIn("displaced", km.active)

    def test_point_in_time_no_peeking_at_the_week_itself(self):
        seasons = {2025: season_pw(cut_week=5), 2026: season_pw(cut_week=8)}
        km = model_for(seasons, 2026, week=8)
        # A kicked week 7; that B takes over in week 8 isn't known before kickoff.
        self.assertEqual(km.p_active("A", "T", 8), km.p_active("C", "U", 8))
        self.assertEqual(km.p_active("A", "T", 8), round(km.active["incumbent"]["rate"], 3))

    def test_current_season_carries_half_the_weight(self):
        # Displaced kickers never kick in 2025 but always do in 2026 (one per week from week 7).
        old = season_pw(cut_week=5)
        cur_pw, cur_games = season_pw(cut_week=5)
        cur_pw += [k("A", "T", w) for w in range(7, 13)]  # A keeps kicking for T alongside B
        km = model_for({2025: old, 2026: (cur_pw, cur_games)}, 2026, week=13)
        rate = km.active["displaced"]["rate"]
        self.assertGreater(rate, 0.2)
        self.assertLess(rate, 0.8)

    def test_unknown_kicker_gets_the_incumbent_rate(self):
        km = model_for({2026: season_pw()}, 2026, week=8)
        self.assertEqual(km.p_active(None, "T", 8), round(km.active["incumbent"]["rate"], 3))


if __name__ == "__main__":
    unittest.main()
