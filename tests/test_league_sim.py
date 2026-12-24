"""Offline tests for the league odds simulator (scripts/league_sim.py). No network."""
import sys
import unittest
import unittest.mock
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import league_sim as LS  # noqa: E402
from test_sim import PARAMS  # noqa: E402  (synthetic fitted distributions)

TEAMS = list(range(1, 13))
SETTINGS = {"playoff_teams": 6, "playoff_week_start": 15, "league_average_match": 1, "playoff_seed_type": 1}


def round_robin(week):
    """12 teams, a different pairing each week (circle method)."""
    t = TEAMS[:]
    k = (week - 1) % 11
    rest = t[1:]
    rest = rest[k:] + rest[:k]
    t = [t[0]] + rest
    return [(t[i], t[11 - i]) for i in range(6)]


def season(done_weeks, means=None, sd=20.0, points=None):
    means = means or {t: 110.0 for t in TEAMS}
    results = [{"week": w, "pairs": round_robin(w),
                "points": (points or {}).get(w, {t: 100.0 for t in TEAMS})} for w in range(1, done_weeks + 1)]
    schedule = [{"week": w, "pairs": round_robin(w)} for w in range(done_weeks + 1, 15)]
    dists = {w: {t: (means[t], sd) for t in TEAMS} for w in range(done_weeks + 1, 18)}
    return results, schedule, dists


class Season(unittest.TestCase):
    def test_probabilities_add_up(self):
        results, schedule, dists = season(6)
        r = LS.simulate(TEAMS, schedule, results, dists, SETTINGS, n=3000, seed=7)
        t = r["teams"].values()
        self.assertAlmostEqual(sum(x["playoff_prob"] for x in t), 6.0, places=3)
        self.assertAlmostEqual(sum(x["bye_prob"] for x in t), 2.0, places=3)
        self.assertAlmostEqual(sum(x["title_prob"] for x in t), 1.0, places=3)
        # Six tied weeks (all 100: half a win each, nobody beats the median), then 12 wins a week.
        self.assertAlmostEqual(sum(x["wins"] for x in t), 6 * 6 + 8 * 12, places=6)

    def test_swing_has_my_median_chance_only_with_a_median_game(self):
        """Stakes (audit P4) read each week's chance of beating the median from the swing."""
        results, schedule, dists = season(6)
        r = LS.simulate(TEAMS, schedule, results, dists, SETTINGS, n=2000, seed=7, my=1)
        self.assertTrue(r["swing"])
        for s in r["swing"]:
            self.assertAlmostEqual(s["median_prob"], 0.5, delta=0.05)   # 6 of 12 beat the median of equals
            self.assertEqual(set(s["gap_h"]), {"playoff", "title", "last"})
            self.assertEqual(set(s["gap_m"]), {"playoff", "title", "last"})
        off = LS.simulate(TEAMS, schedule, results, dists, dict(SETTINGS, league_average_match=0), n=2000, seed=7, my=1)
        self.assertFalse(any("median_prob" in s or "gap_m" in s for s in off["swing"]))

    @unittest.mock.patch("league_sim.DERIVED_R3", False)   # today's rule; the ON state (owner, 23 Dec 2026) is in tests/test_redo_r3.py
    def test_win_point_gaps_are_the_exact_counterfactual(self):
        """Stakes (audit P4): flipping only my result that week, standings re-ranked. Equal teams: a
        head-to-head win point and a median win point are worth the same. Season-long strength
        (tau) doesn't leak in the way conditioning on the result did."""
        results, schedule, dists = season(6)
        r = {tau: LS.simulate(TEAMS, schedule, results, dists, SETTINGS, n=3000, seed=11, my=1, tau=tau)
             for tau in (0.0, 48.0)}
        for tau, x in r.items():
            for sw in x["swing"]:
                for key in ("playoff", "title", "last"):
                    self.assertAlmostEqual(sw["gap_h"][key], sw["gap_m"][key], delta=0.05, msg=(tau, sw["week"], key))
                self.assertGreater(sw["gap_h"]["playoff"], 0)
                self.assertLess(sw["gap_h"]["last"], 0.01)
        w7 = {tau: x["swing"][0] for tau, x in r.items()}
        naive = {tau: s["playoff_if_win"] - s["playoff_if_lose"] for tau, s in w7.items()}
        self.assertGreater(naive[48.0], naive[0.0] + 0.1)                       # conditioning leaks strength
        self.assertLessEqual(w7[48.0]["gap_m"]["playoff"], w7[0.0]["gap_m"]["playoff"] + 0.03)
        self.assertLess(w7[48.0]["gap_m"]["playoff"], naive[48.0] - 0.1)
        # The simulation itself is unchanged by the counterfactual draws.
        plain = LS.simulate(TEAMS, schedule, results, dists, SETTINGS, n=3000, seed=11, tau=48.0)
        self.assertEqual(plain["teams"], r[48.0]["teams"])

    def test_equal_teams_are_symmetric(self):
        results, schedule, dists = season(0)
        r = LS.simulate(TEAMS, schedule, results, dists, SETTINGS, n=6000, seed=3)
        for x in r["teams"].values():
            self.assertAlmostEqual(x["playoff_prob"], 0.5, delta=0.05)
            self.assertAlmostEqual(x["title_prob"], 1 / 12, delta=0.025)

    def test_unbeaten_team_near_certain(self):
        """Team 1 won all 10 head-to-head and median games so far."""
        pts = {w: {t: (150.0 if t == 1 else 100.0 - t) for t in TEAMS} for w in range(1, 11)}
        results, schedule, dists = season(10, points=pts)
        r = LS.simulate(TEAMS, schedule, results, dists, SETTINGS, n=3000, seed=7)
        me = r["teams"][1]
        self.assertEqual(me["wins_now"], 20.0)
        self.assertGreater(me["playoff_prob"], 0.995)
        self.assertGreater(me["bye_prob"], 0.7)  # team 2 also wins nearly every week

    def test_stronger_team_better_odds(self):
        means = {t: 110.0 for t in TEAMS}
        means[5] = 140.0
        results, schedule, dists = season(3, means=means)
        # Projections trusted fully (no strength uncertainty, no form blend): the mechanics.
        r = LS.simulate(TEAMS, schedule, results, dists, SETTINGS, n=3000, seed=7, tau=6.0, blend=0.0)
        self.assertGreater(r["teams"][5]["playoff_prob"], 0.85)
        self.assertGreater(r["teams"][5]["title_prob"], 0.2)
        # With the live defaults (wide strength uncertainty) still the clear favourite.
        d = LS.simulate(TEAMS, schedule, results, dists, SETTINGS, n=3000, seed=7)
        self.assertEqual(max(d["teams"], key=lambda t: d["teams"][t]["title_prob"]), 5)

    def test_seeded_determinism(self):
        results, schedule, dists = season(5)
        a = LS.simulate(TEAMS, schedule, results, dists, SETTINGS, n=1000, seed=7, my=11)
        b = LS.simulate(TEAMS, schedule, results, dists, SETTINGS, n=1000, seed=7, my=11)
        c = LS.simulate(TEAMS, schedule, results, dists, SETTINGS, n=1000, seed=8, my=11)
        self.assertEqual(a, b)
        self.assertNotEqual(a, c)

    def test_swing(self):
        results, schedule, dists = season(8)
        r = LS.simulate(TEAMS, schedule, results, dists, SETTINGS, n=4000, seed=7, my=11)
        self.assertEqual([s["week"] for s in r["swing"]], list(range(9, 15)))
        for s in r["swing"]:
            self.assertGreater(s["playoff_if_win"], s["playoff_if_lose"])
            self.assertAlmostEqual(s["win_prob"], 0.5, delta=0.05)

    def test_last_place(self):
        """Last in the regular-season standings: odds add up to 1, and a win lowers mine."""
        results, schedule, dists = season(8)
        r = LS.simulate(TEAMS, schedule, results, dists, SETTINGS, n=4000, seed=7, my=11)
        self.assertAlmostEqual(sum(x["last_prob"] for x in r["teams"].values()), 1.0, places=3)
        for s_ in r["swing"]:
            self.assertLessEqual(s_["last_if_win"], s_["last_if_lose"])

    def test_toilet_bowl_decides_last(self):
        """Last isn't the worst record: the bottom six play a bracket where the loser advances.
        The worst team (byes in the toilet bowl) escapes if it outscores the other side then."""
        pts = {w: {t: (60.0 if t == 12 else 100.0 + t) for t in TEAMS} for w in range(1, 15)}
        results, _, dists = season(14, points=pts)
        base = LS.simulate(TEAMS, [], results, dists, SETTINGS, n=2000, seed=7, tau=0.0, blend=0.0, my=12)
        hot = {w: {**d, 12: (400.0, 5.0)} for w, d in dists.items()}       # team 12 explodes in Weeks 15-17
        r = LS.simulate(TEAMS, [], results, hot, SETTINGS, n=2000, seed=7, tau=0.0, blend=0.0, my=12)
        self.assertGreater(base["teams"][12]["last_prob"], 0.2)
        self.assertLess(r["teams"][12]["last_prob"], 0.01)                 # wins its toilet games: never last
        self.assertAlmostEqual(sum(x["last_prob"] for x in r["teams"].values()), 1.0, places=3)
        sw = {x["week"]: x for x in base["playoff_swing"]}
        self.assertNotIn(15, sw)                                           # worst seed has a toilet bye
        self.assertGreater(sw[16]["last_if_lose"], sw[16]["last_if_win"])  # losing there moves toward last
        old = LS.simulate(TEAMS, [], results, hot, SETTINGS, n=2000, seed=7, tau=0.0, blend=0.0, my=12, toilet=False)
        self.assertEqual(old["teams"][12]["last_prob"], 1.0)               # without it: worst record is last

    def test_tau_spreads_outcomes(self):
        """Strength uncertainty pulls a strong team's odds toward the middle."""
        means = {t: 110.0 for t in TEAMS}
        means[5] = 135.0
        results, schedule, dists = season(2, means=means)
        sure = LS.simulate(TEAMS, schedule, results, dists, SETTINGS, n=3000, seed=7, tau=0.0)
        unsure = LS.simulate(TEAMS, schedule, results, dists, SETTINGS, n=3000, seed=7, tau=20.0)
        self.assertGreater(sure["teams"][5]["playoff_prob"], unsure["teams"][5]["playoff_prob"])


    def test_blend_moves_toward_form(self):
        """A team outscoring its projection so far gains strength by blend x the gap (relative to the league)."""
        pts = {w: {t: (130.0 if t == 4 else 100.0) for t in TEAMS} for w in range(1, 5)}
        results, schedule, dists = season(4, points=pts)
        out = LS.blend_form(TEAMS, results, dists, 0.5)
        gap = 30.0 - 30.0 / 12   # 4 is 27.5 above the league average; projections are equal
        self.assertAlmostEqual(out[10][4][0] - dists[10][4][0], 0.5 * gap, places=6)
        self.assertAlmostEqual(sum(out[10][t][0] - dists[10][t][0] for t in TEAMS), 0.0, places=6)
        self.assertIs(LS.blend_form(TEAMS, results, dists, 0.0), dists)


class Path(unittest.TestCase):
    """Owner, 30 Nov: "rather something like, 3 win points over the next 6 likely goes to playoffs"."""

    def test_win_points_path(self):
        results, schedule, dists = season(11)                      # 3 weeks left: 6 win points
        r = LS.simulate(TEAMS, schedule, results, dists, SETTINGS, n=4000, seed=5, my=1)
        P = r["path"]
        self.assertEqual(P["most"], 6)
        self.assertAlmostEqual(sum(x["p"] for x in P["rows"]), 1.0, places=3)
        self.assertEqual({x["points"] for x in P["rows"]} <= set(range(7)), True)
        odds = [x["playoffs"] for x in P["rows"]]
        self.assertEqual(odds, sorted(odds))                        # more win points, better odds
        self.assertAlmostEqual(sum(x["p"] * x["playoffs"] for x in P["rows"]), r["teams"][1]["playoff_prob"], places=3)
        self.assertIsNotNone(P["likely"])
        self.assertGreaterEqual(next(x for x in P["rows"] if x["points"] == P["likely"])["playoffs"], 0.75)
        t = LS.path_text(P)
        self.assertIn(f"{P['likely']} of the 6 win points", t)

    def test_live_week_uses_points_scored(self):
        """Week 12: the season odds had a 99.9% live matchup as a 46% coin flip."""
        by_id = {"a": {"id": "a", "pos": "WR", "team": "CHI", "proj": 12.0, "p_play": 1.0},
                 "b": {"id": "b", "pos": "WR", "team": "PHI", "proj": 12.0, "p_play": 1.0}}
        m = {"starters": ["a", "b"], "players_points": {"a": 40.0}}
        mean, sd = LS.live_dist(m, by_id, {"CHI"}, PARAMS)
        mu_b, var_b = LS.player_moments("WR", 12.0, 1.0, PARAMS)
        self.assertAlmostEqual(mean, 40.0 + mu_b, places=6)
        self.assertAlmostEqual(sd, max(var_b, 1.0) ** 0.5, places=6)
        self.assertIsNone(LS.live_dist(m, by_id, set(), PARAMS))           # nothing played yet
        # In the season simulation a week under way is drawn as is: no form blend, no strength offset.
        results, schedule, dists = season(11)
        live = {12: {t: (150.0 if t == 1 else 100.0, 1.0) for t in TEAMS}}
        r = LS.simulate(TEAMS, schedule, results, dists, SETTINGS, n=2000, seed=5, my=1, live=live)
        self.assertEqual(next(x for x in r["swing"] if x["week"] == 12)["win_prob"], 1.0)
        self.assertEqual(min(x["points"] for x in r["path"]["rows"]), 2)   # the week's 2 win points are in
        self.assertIsNone(LS.live_dist(m, by_id, {"DAL"}, PARAMS))


class Brackets(unittest.TestCase):
    def test_reseeded_bracket(self):
        """6 teams: 1 and 2 rest, 3v6 and 4v5; round 2 top seed plays the lowest left."""
        played = []

        def scores(rnd, t, s):
            played.append((rnd, t))
            return {1: 50, 2: 60, 3: 10, 4: 10, 5: 30, 6: 40}[t]

        champ, first = LS.playoffs([1, 2, 3, 4, 5, 6], scores, 0, reseed=True)
        self.assertEqual(sorted(first), [3, 4, 5, 6])
        self.assertEqual({t for r, t in played if r == 1}, {1, 6, 2, 5})
        self.assertEqual(champ, 2)

    def test_fixed_bracket(self):
        def scores(rnd, t, s):
            return {1: 10, 2: 10, 3: 10, 4: 10, 5: 90, 6: 80}[t]

        champ, first = LS.playoffs([1, 2, 3, 4, 5, 6], scores, 0, reseed=False)
        self.assertEqual(sorted(first), [3, 4, 5, 6])
        self.assertEqual(champ, 5)  # 5 beats 4, then 1, then 6 (who beat 3 and 2)

    def test_standings_median(self):
        res = [{"week": 1, "pairs": [(1, 2), (3, 4)], "points": {1: 100, 2: 90, 3: 80, 4: 70}}]
        w, pf = LS.standings(res, [1, 2, 3, 4], median=True)
        self.assertEqual(w, {1: 2.0, 2: 1.0, 3: 1.0, 4: 0.0})
        self.assertEqual(pf[1], 100)


class Lineups(unittest.TestCase):
    def roster(self):
        ps = [("QB", "KC", 20), ("QB", "BUF", 18), ("RB", "KC", 15), ("RB", "DAL", 12), ("RB", "MIA", 9),
              ("WR", "KC", 16), ("WR", "SF", 13), ("WR", "DEN", 11), ("WR", "NYJ", 7), ("TE", "LA", 9),
              ("K", "KC", 8), ("DEF", "SF", 7)]
        return [{"id": str(i), "pos": p, "team": t, "proj": v, "p_play": 1.0, "status": None}
                for i, (p, t, v) in enumerate(ps)]

    SLOTS = ["QB", "RB", "WR", "WR", "TE", "FLEX", "FLEX", "K", "DEF"]

    def test_best_lineup_fills_slots(self):
        lu = LS.best_lineup(self.roster(), self.SLOTS, 12, {}, 12, PARAMS)
        self.assertEqual(len(lu), 9)
        ids = {p["id"] for p, _, _ in lu}
        self.assertIn("0", ids)          # best QB
        self.assertNotIn("1", ids)       # backup QB can't flex
        self.assertNotIn("8", ids)       # 7-point WR loses to a 9-point RB

    def test_bye_removes_players(self):
        byes = {"KC": {13}}
        m12, _ = LS.team_dist(self.roster(), self.SLOTS, 12, byes, 12, PARAMS)
        m13, _ = LS.team_dist(self.roster(), self.SLOTS, 13, byes, 12, PARAMS)
        self.assertLess(m13, m12 - 15)
        ids = {p["id"] for p, _, _ in LS.best_lineup(self.roster(), self.SLOTS, 13, byes, 12, PARAMS)}
        self.assertIn("1", ids)          # backup QB starts on the bye week

    def test_out_player_counts_half_later(self):
        r = self.roster()
        r[0].update(p_play=0.0, status="Out")
        now, _ = LS.team_dist(r, self.SLOTS, 12, {}, 12, PARAMS)
        later, _ = LS.team_dist(r, self.SLOTS, 14, {}, 12, PARAMS)
        full, _ = LS.team_dist(self.roster(), self.SLOTS, 14, {}, 12, PARAMS)
        self.assertLessEqual(now, later)
        self.assertLess(later, full)

    def test_league_block(self):
        league = {"settings": SETTINGS, "roster_positions": self.SLOTS + ["BN", "BN"]}
        rosters, values, sp = [], {}, {}
        for t in TEAMS:
            pids = []
            for p in self.roster():
                pid = f"{t}-{p['id']}"
                pids.append(pid)
                values[pid] = {"healthy": p["proj"] * (1.3 if t == 11 else 1.0), "p_play": 1.0}
                sp[pid] = {"position": p["pos"], "team": p["team"]}
            rosters.append({"roster_id": t, "players": pids})
        mw = {}
        for w in range(1, 15):
            ms = []
            for k, (a, b) in enumerate(round_robin(w)):
                for x in (a, b):
                    ms.append({"roster_id": x, "matchup_id": k + 1, "points": 100.0 if w < 12 else 0.0})
            mw[w] = ms
        out = LS.league_block(league, mw, values, sp, {}, 12, 11, rosters, names={11: "Questionable at Best"},
                              params=PARAMS, n=1000)
        self.assertEqual(len(out["teams"]), 12)
        me = next(x for x in out["teams"] if x["me"])
        self.assertEqual(me["team"], "Questionable at Best")
        self.assertEqual(max(out["teams"], key=lambda x: x["title_prob"])["roster_id"], 11)
        self.assertEqual([s["week"] for s in out["swing"]], [12, 13, 14])
        self.assertAlmostEqual(sum(x["playoff_prob"] for x in out["teams"]), 6.0, places=3)
        self.assertIsNone(LS.league_block(league, mw, values, sp, {}, 15, 11, rosters, params=PARAMS, n=100))



class RawChanceOfPlaying(unittest.TestCase):
    """best_lineup is the manager: it picks on the raw chance of playing. lineup_dnp_factor (the share
    of would-be zeros that survive a manager's choice) only applies to starters set in Sleeper
    before their kickoff, never twice and never to a locked starter. Uses the committed params."""

    def setUp(self):
        import sim
        self.P = sim.load_params()
        if not self.P.get("marginals"):
            self.skipTest("data/sim_params.json not built")
        self.assertLess(self.P.get("lineup_dnp_factor", 1.0), 1.0)   # else these tests prove nothing

    def roster(self):
        return [{"id": "rb1", "pos": "RB", "team": "KC", "proj": 20.0, "p_play": 0.0, "status": "Out"},
                {"id": "rb2", "pos": "RB", "team": "DAL", "proj": 8.0, "p_play": 1.0}]

    def test_out_player_not_started_over_healthy_one(self):
        lu = LS.best_lineup(self.roster(), ["RB"], 12, {}, 12, self.P)
        self.assertEqual([p["id"] for p, _, _ in lu], ["rb2"])
        # Later weeks he counts half (return date unknown), not ~96% of his mean.
        (p, mean, _), = LS.best_lineup(self.roster(), ["RB"], 13, {}, 12, self.P, cover=False)
        full, _ = LS.player_moments("RB", 20.0, 1.0, self.P)
        self.assertEqual(p["id"], "rb1")
        self.assertAlmostEqual(mean, full / 2, delta=0.3)
        # With his cover (the default): rb2 plays in the draws where he sits and isn't left in.
        (p, covered, _), = LS.best_lineup(self.roster(), ["RB"], 13, {}, 12, self.P)
        sub, _ = LS.player_moments("RB", 8.0, 1.0, self.P)
        f = self.P["lineup_dnp_factor"]
        self.assertAlmostEqual(covered, full / 2 + 0.5 * (1 - f) * sub, delta=0.3)
        self.assertAlmostEqual(LS.player_moments("RB", 20.0, 0.0, self.P)[0], 0.0)

    def test_out_player_counts_half_later_with_committed_params(self):
        slots = ["RB"]
        now, _ = LS.team_dist(self.roster(), slots, 12, {}, 12, self.P)
        later, _ = LS.team_dist(self.roster(), slots, 13, {}, 12, self.P)
        healthy = [dict(self.roster()[0], p_play=1.0, status=None)]
        full, _ = LS.team_dist(healthy, slots, 13, {}, 12, self.P)
        self.assertAlmostEqual(now, LS.player_moments("RB", 8.0, 1.0, self.P)[0], places=6)
        self.assertLess(later, 0.6 * full + 0.5 * LS.player_moments("RB", 8.0, 1.0, self.P)[0])

    def test_live_set_starters(self):
        """Before his kickoff a set starter who is out may still be benched (the factor);
        once his game has kicked off he is locked and an out starter adds nothing."""
        by_id = {"a": {"id": "a", "pos": "WR", "team": "CHI", "proj": 12.0, "p_play": 1.0},
                 "b": {"id": "b", "pos": "RB", "team": "PHI", "proj": 15.0, "p_play": 0.0, "status": "Out"}}
        sp = {"b": {"position": "RB", "team": "PHI", "injury_status": "Out"}}
        m = {"starters": ["a", "b"], "players_points": {"a": 10.0}}
        before, _ = LS.live_dist(m, by_id, {"CHI"}, self.P, sp)
        locked, _ = LS.live_dist(m, by_id, {"CHI"}, self.P, sp, started={"PHI"})
        self.assertAlmostEqual(locked, 10.0, places=6)
        f = self.P["lineup_dnp_factor"]
        self.assertAlmostEqual(before, 10.0 + LS.player_moments("RB", 15.0, 0.0, self.P, f)[0], places=6)
        self.assertGreater(before, 20.0)

    def test_live_counts_starters_without_a_value(self):
        """Points already scored count whether or not the starter has a matrix value."""
        by_id = {"wr1": {"id": "wr1", "pos": "WR", "team": "KC", "proj": 10.0, "p_play": 1.0}}
        sp = {"k1": {"position": "K", "team": "DAL"}, "k2": {"position": "K", "team": "NYG"}}
        m = {"starters": ["wr1", "k1"], "players_points": {"wr1": 12.0, "k1": 15.0}}
        self.assertEqual(LS.live_dist(m, by_id, {"KC", "DAL"}, self.P, sp), (27.0, 1.0))
        mean, _ = LS.live_dist(m, by_id, {"DAL"}, self.P, sp)       # only the unvalued kicker is final
        f = self.P["lineup_dnp_factor"]                              # wr1 is still a set starter
        self.assertAlmostEqual(mean, 15.0 + LS.player_moments("WR", 10.0, 1.0, self.P, f)[0], places=6)
        # An unvalued starter still to play adds his fallback projection, else nothing.
        m2 = {"starters": ["wr1", "k2"], "players_points": {"wr1": 12.0}}
        self.assertEqual(LS.live_dist(m2, by_id, {"KC"}, self.P, sp)[0], 12.0)
        self.assertEqual(LS.live_dist(m2, by_id, {"KC"}, self.P, sp, fallback={"k2": 8.0})[0], 20.0)


class LiveUnderWay(unittest.TestCase):
    """live_dist for a starter whose game has kicked off but isn't final: his points so far are
    never dropped; the same rule as sim.simulate_matchup. Uses the committed params."""

    def setUp(self):
        import sim
        self.sim = sim
        self.P = sim.load_params()
        if not self.P.get("marginals"):
            self.skipTest("data/sim_params.json not built")
        self.by_id = {"a": {"id": "a", "pos": "WR", "team": "CHI", "proj": 12.0, "p_play": 1.0},
                      "b": {"id": "b", "pos": "RB", "team": "PHI", "proj": 15.0, "p_play": 1.0}}

    def healthy_mean(self, pos, proj):
        q = self.sim._marginal(pos, self.P).healthy(proj)
        return sum(q) / len(q)

    def test_hurt_in_game_keeps_points_so_far(self):
        sp = {"b": {"position": "RB", "team": "PHI", "injury_status": "Out"}}
        m = {"starters": ["a", "b"], "players_points": {"a": 10.0, "b": 22.0}}
        self.assertEqual(LS.live_dist(m, self.by_id, {"CHI"}, self.P, sp, started={"PHI"})[0], 32.0)
        self.assertEqual(LS.live_dist(m, self.by_id, {"CHI"}, self.P, sp, started={"PHI": 0.4})[0], 32.0)

    def test_healthy_under_way_counts_points_so_far_plus_rest(self):
        m = {"starters": ["a", "b"], "players_points": {"a": 10.0, "b": 22.0}}
        e1 = self.healthy_mean("RB", 15.0)
        clock, _ = LS.live_dist(m, self.by_id, {"CHI"}, self.P, {}, started={"PHI": 0.25})
        self.assertAlmostEqual(clock, 10.0 + 22.0 + 0.25 * e1, places=6)
        # No clock: at least his points so far, never the full game on top of them.
        noclock, _ = LS.live_dist(m, self.by_id, {"CHI"}, self.P, {}, started={"PHI"})
        self.assertAlmostEqual(noclock, 10.0 + max(22.0, e1), places=6)
        m4 = {"starters": ["a", "b"], "players_points": {"a": 10.0, "b": 4.0}}
        self.assertAlmostEqual(LS.live_dist(m4, self.by_id, {"CHI"}, self.P, {}, started={"PHI"})[0],
                               10.0 + max(4.0, e1), places=6)

    def test_continuous_at_kickoff(self):
        """Kicked off with no points yet and the whole game left: the same as just before kickoff."""
        by_id = dict(self.by_id, b=dict(self.by_id["b"], p_play=0.45))
        m = {"starters": ["a", "b"], "players_points": {"a": 10.0}}
        before = LS.live_dist(m, by_id, {"CHI"}, self.P, {})
        at = LS.live_dist(m, by_id, {"CHI"}, self.P, {}, started={"PHI": 1.0})
        noclock = LS.live_dist(m, by_id, {"CHI"}, self.P, {}, started={"PHI"})
        self.assertAlmostEqual(at[0], before[0], places=6)
        self.assertAlmostEqual(at[1], before[1], places=6)
        self.assertAlmostEqual(noclock[0], before[0], places=6)

    def test_unvalued_under_way_counts_points_so_far(self):
        sp = {"k": {"position": "K", "team": "PHI"}}
        m = {"starters": ["a", "k"], "players_points": {"a": 10.0, "k": 7.0}}
        self.assertEqual(LS.live_dist(m, self.by_id, {"CHI"}, self.P, sp, started={"PHI"})[0], 17.0)
        self.assertEqual(LS.live_dist(m, self.by_id, {"CHI"}, self.P, sp, started={"PHI": 0.5},
                                      fallback={"k": 8.0})[0], 21.0)
        self.assertEqual(LS.live_dist(m, self.by_id, {"CHI"}, self.P, sp, started={"PHI"},
                                      fallback={"k": 8.0})[0], 18.0)


if __name__ == "__main__":
    unittest.main()
