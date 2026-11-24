"""Offline tests for scripts/team_state.py: standings, playoff odds, draft
race, form and motivation flags, on a synthetic league. No network.
    python -m unittest tests.test_team_state -v
"""
import copy
import random
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import team_state as TS  # noqa: E402

SEASON = 2026


def schedule(season=SEASON, weeks=17, seed=3, strength=None, played_through=17, coach_change=None, qb_change=None):
    """Round-robin-ish synthetic season: 16 games a week, scores from team strength."""
    rnd = random.Random(seed)
    strength = strength or {t: rnd.gauss(0, 4) for t in TS.TEAMS}
    rows = []
    for w in range(1, weeks + 1):
        teams = TS.TEAMS[:]
        rnd.shuffle(teams)
        for i in range(0, 32, 2):
            h, a = teams[i], teams[i + 1]
            m = 2 + strength[h] - strength[a] + rnd.gauss(0, 10)
            hs, as_ = (max(0, round(21 + m / 2)), max(0, round(21 - m / 2)))
            if hs == as_:
                hs += 1
            done = w <= played_through
            row = {"season": str(season), "game_type": "REG", "week": str(w), "home_team": h, "away_team": a,
                   "home_score": str(hs) if done else "", "away_score": str(as_) if done else "",
                   "spread_line": str(round(2 + strength[h] - strength[a])), "total_line": "44",
                   "home_coach": f"Coach {h}", "away_coach": f"Coach {a}",
                   "home_qb_id": f"QB-{h}", "away_qb_id": f"QB-{a}", "overtime": "0",
                   "gameday": "2026-09-10", "gametime": "13:00"}
            for side, t in (("home", h), ("away", a)):
                if coach_change and t == coach_change[0] and w >= coach_change[1]:
                    row[f"{side}_coach"] = "Interim"
                if qb_change and t == qb_change[0] and w >= qb_change[1]:
                    row[f"{side}_qb_id"] = "QB-rookie"
            rows.append(row)
    return rows


class U:
    def __init__(self, sched):
        self.schedule = sched
        self.current = SEASON


def state(sched, week, sims=400):
    TS._PRIOR_CACHE.clear()
    return TS.team_state(U(sched), SEASON, week, sims=sims, cache=False, epa=False)


def force(sched, team, result, weeks):
    """Make `team` win (result=1) or lose (0) every game in `weeks`."""
    for g in sched:
        if int(g["week"]) in weeks and team in (g["home_team"], g["away_team"]):
            win_home = (g["home_team"] == team) == bool(result)
            g["home_score"], g["away_score"] = ("30", "10") if win_home else ("10", "30")
    return sched


class Odds(unittest.TestCase):
    def test_unbeaten_team_is_nearly_in_and_winless_team_nearly_out(self):
        s = schedule(played_through=10)
        force(s, "KC", 1, range(1, 11))
        force(s, "NYJ", 0, range(1, 11))
        st = state(s, 11)
        self.assertEqual((st["KC"]["wins"], st["KC"]["losses"]), (10, 0))
        self.assertGreater(st["KC"]["playoff_prob"], 0.9)
        self.assertLess(st["NYJ"]["playoff_prob"], 0.05)
        self.assertLess(st["NYJ"]["draft_slot_proj"], 6)
        self.assertGreater(st["KC"]["draft_slot_proj"], 20)
        self.assertGreater(st["NYJ"]["tank_signal"], st["KC"]["tank_signal"])

    def test_probabilities_add_up(self):
        st = state(schedule(played_through=6), 7)
        self.assertAlmostEqual(sum(x["playoff_prob"] for x in st.values()), 14, delta=0.01)
        self.assertAlmostEqual(sum(x["division_prob"] for x in st.values()), 8, delta=0.01)
        self.assertAlmostEqual(sum(x["bye_prob"] for x in st.values()), 2, delta=0.01)
        for x in st.values():
            self.assertAlmostEqual(sum(x["seed_probs"]), x["playoff_prob"], delta=0.01)

    def test_season_over_odds_are_certain(self):
        st = state(schedule(), 18)
        self.assertEqual(sorted({x["playoff_prob"] for x in st.values()}), [0.0, 1.0])
        self.assertEqual(sum(x["clinched"] for x in st.values()), 14)
        self.assertEqual(sum(x["eliminated"] for x in st.values()), 18)


class PointInTime(unittest.TestCase):
    def test_a_later_result_does_not_change_earlier_odds(self):
        a = schedule(played_through=12)
        b = copy.deepcopy(a)
        force(b, "BUF", 0, range(8, 13))        # flip Weeks 8-12 for one team
        self.assertEqual(state(a, 6), state(b, 6))
        self.assertNotEqual(state(a, 10)["BUF"], state(b, 10)["BUF"])

    def test_unplayed_future_scores_are_never_read(self):
        a = schedule(played_through=17)
        b = schedule(played_through=5)
        self.assertEqual(state(a, 6), state(b, 6))

    def test_last_weeks_unfinished_game_is_simulated_not_dropped(self):
        s = schedule(played_through=9)
        g = next(x for x in s if x["week"] == "9")
        g["home_score"] = g["away_score"] = ""          # Monday night still to play
        st = state(s, 10)
        self.assertEqual(st[g["home_team"]]["games"], 8)
        sim = TS.simulate(TS.season_games(s, SEASON), 10, {}, sims=10)
        self.assertIn((g["home_team"], g["away_team"]), [(h, a) for h, a, _ in sim["remaining"]])
        self.assertEqual(len(sim["remaining"]), 16 * 8 + 1)
        self.assertAlmostEqual(sum(x["playoff_prob"] for x in st.values()), 14, delta=0.01)


class Tiebreaks(unittest.TestCase):
    def test_head_to_head_breaks_a_two_team_tie(self):
        tab = TS.Table()
        tab.add("BUF", "MIA", 3)      # BUF beat MIA
        tab.add("NE", "BUF", 7)       # BUF lost at NE
        tab.add("MIA", "NYJ", 10)     # MIA beat NYJ
        tab.add("NYJ", "MIA", 1)      # MIA lost at NYJ
        tab.add("BUF", "NYJ", -5)     # BUF lost to NYJ
        tab.add("MIA", "NE", 4)       # MIA beat NE
        tab.add("BUF", "NE", 2)       # BUF beat NE: both 2-2, BUF won the meeting
        self.assertEqual(tab.w["BUF"], tab.w["MIA"])
        self.assertEqual(tab.order(["MIA", "BUF"], random.Random(0)), ["BUF", "MIA"])

    def test_division_winners_take_the_top_four_seeds(self):
        tab = TS.Table()
        for t in TS.TEAMS:
            tab.w[t], tab.g[t] = (12.0 if t == "KC" else 9.0 if t in ("BUF", "MIA", "NE") else 5.0), 17
        tab.w["IND"] = 6.0          # best of a weak AFC South
        seeds = tab.seeds(random.Random(1))
        self.assertEqual(seeds["KC"], 1)
        self.assertIn(seeds["IND"], (2, 3, 4))
        self.assertTrue(all(seeds.get(t) for t in ("BUF", "MIA", "NE")))   # two wild cards from the East
        self.assertEqual(sum(1 for t, s in seeds.items() if TS.CONF_OF[t] == "AFC"), 7)

    def test_math_flags(self):
        tab = TS.Table()
        for t in TS.TEAMS:
            tab.w[t], tab.g[t] = 8.0, 16
        tab.w["KC"] = 16.0
        tab.w["TEN"] = 0.0
        for t in ("BUF", "MIA", "NE", "NYJ", "BAL"):   # five rivals at 12, KC at 16
            tab.w[t] = 12.0
        remaining = [("KC", "TEN", 0.0)]
        f = TS.math_flags(tab, remaining)
        self.assertTrue(f["KC"]["clinch_math"])
        self.assertTrue(f["KC"]["div_clinch_math"])
        self.assertTrue(f["TEN"]["elim_math"])
        self.assertFalse(f["PIT"]["elim_math"])      # only six teams already above him
        tab.w["CIN"] = 12.0
        self.assertTrue(TS.math_flags(tab, remaining)["PIT"]["elim_math"])


class FormAndMotivation(unittest.TestCase):
    def test_collapse_shows_negative_form(self):
        s = schedule(played_through=9)
        force(s, "IND", 1, range(1, 7))
        force(s, "IND", 0, range(7, 10))
        st = state(s, 10)
        self.assertLess(st["IND"]["form"], -10)
        self.assertLess(st["IND"]["form_adj"], -7)
        self.assertTrue(st["IND"]["bother"])
        self.assertEqual(state(s, 3)["IND"]["form"], 0.0)   # too few games for form

    def test_coach_and_qb_changes(self):
        s = schedule(played_through=9, coach_change=("MIA", 6), qb_change=("MIA", 9))
        st = state(s, 10)
        self.assertTrue(st["MIA"]["coach_change"])
        self.assertTrue(st["MIA"]["qb_change"] and st["MIA"]["qb_change_recent"])
        self.assertEqual(st["MIA"]["qb_starters"], 2)
        early = state(s, 5)["MIA"]
        self.assertFalse(early["coach_change"] or early["qb_change"])
        self.assertTrue(state(s, 6)["MIA"]["coach_change"])   # this week's (announced) coach counts

    def test_tank_signal(self):
        self.assertEqual(TS.tank_signal(0.5, 1.0, 12), 0.0)
        self.assertEqual(TS.tank_signal(0.0, 0.8, 12), 0.8)
        self.assertEqual(TS.tank_signal(0.0, 0.8, 4), 0.4)
        self.assertGreater(TS.tank_signal(0.02, 0.9, 12), TS.tank_signal(0.08, 0.9, 12))

    def test_epa_form(self):
        s = schedule(played_through=8)
        epa = {}
        for w in range(1, 9):
            for t in TS.TEAMS:
                good = t != "MIA" or w <= 5
                epa[f"{t}|{w}"] = [10.0 if good else -15.0, 60, 0.0, 60]
        TS._PRIOR_CACHE.clear()
        st = TS.team_state(U(s), SEASON, 9, sims=100, cache=False, epa=epa)
        self.assertLess(st["MIA"]["form_epa"], -0.2)
        self.assertAlmostEqual(st["BUF"]["form_epa"], 0.0, places=6)


class Ratings(unittest.TestCase):
    def test_ratings_order_teams_by_strength(self):
        strength = {t: (8.0 if t == "SF" else -8.0 if t == "CAR" else 0.0) for t in TS.TEAMS}
        s = schedule(strength=strength, played_through=12)
        r = TS.fit_ratings(TS.season_games(s, SEASON), {})
        self.assertEqual(max(r, key=r.get), "SF")
        self.assertEqual(min(r, key=r.get), "CAR")
        self.assertAlmostEqual(sum(r.values()) / 32, 0.0, delta=0.05)


class Cache(unittest.TestCase):
    def test_cached_result_round_trips(self):
        class F:
            cache_dir = Path(tempfile.mkdtemp())
        u = U(schedule(played_through=6))
        u.f = F()
        TS._PRIOR_CACHE.clear()
        a = TS.team_state(u, SEASON, 7, sims=200, epa=False)
        self.assertTrue((F.cache_dir / f"team_state_{SEASON}_07.json").exists())
        b = TS.team_state(u, SEASON, 7, sims=200, epa=False)
        self.assertEqual(a, b)


if __name__ == "__main__":
    unittest.main()
