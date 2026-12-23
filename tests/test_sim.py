"""Offline tests for the matchup simulator (scripts/sim.py). No network."""
import math
import random
import sys
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import sim  # noqa: E402


def synthetic_rows(seed=1, seasons=(2024, 2025, 2026), weeks=range(2, 12)):
    """Player-weeks whose actual = projection x a right-skewed noise, with
    some players sitting. Noise widens a little with projection level."""
    rnd = random.Random(seed)
    rows = []
    for s in seasons:
        for w in weeks:
            for pos, projs in (("QB", (12, 16, 20, 24)), ("RB", (3, 6, 9, 13, 17)), ("WR", (3, 6, 9, 13, 17, 21)),
                               ("TE", (3, 6, 9, 12)), ("K", (7, 8, 9)), ("DEF", (5, 7, 9))):
                for k in range(12):
                    proj = projs[k % len(projs)] * (0.9 + 0.2 * rnd.random())
                    p_play = 1.0 if k % 6 else 0.6
                    played = rnd.random() < (0.97 if p_play == 1.0 else 0.6)
                    actual = max(-2.0, proj * rnd.lognormvariate(-0.18, 0.6)) if played else 0.0
                    rows.append({"season": s, "week": w, "pos": pos, "proj": proj, "p_play": p_play,
                                 "played": played, "actual": actual})
    return rows


PARAMS = sim.fit(synthetic_rows(), 2026, 12)


def lineup(prefix, teams, scale=1.0, p_play=1.0):
    """QB, RB, WR, WR, TE, FLEX x2, K, DEF spread over the given teams."""
    spec = [("QB", 18), ("RB", 14), ("WR", 14), ("WR", 12), ("TE", 9), ("RB", 10), ("WR", 10), ("K", 8), ("DEF", 7)]
    return [{"id": f"{prefix}{i}", "pos": pos, "team": teams[i % len(teams)], "opp": None,
             "proj": proj * scale, "p_play": p_play} for i, (pos, proj) in enumerate(spec)]


class Distributions(unittest.TestCase):
    def test_range_ordered_and_widens_with_projection(self):
        widths = []
        for proj in (4, 8, 12, 16, 20):
            r = sim.player_range("WR", proj, 1.0, PARAMS)
            self.assertLessEqual(r["p10"], r["p50"])
            self.assertLessEqual(r["p50"], r["p90"])
            widths.append(r["p90"] - r["p10"])
        self.assertEqual(widths, sorted(widths), widths)
        self.assertGreater(widths[-1], widths[0] * 2)

    def test_mean_tracks_the_data(self):
        """Synthetic actual = proj x lognormal(-0.18, 0.6): mean ratio ~1.0, median ~0.84."""
        r = sim.player_range("WR", 13, 1.0, PARAMS)
        self.assertAlmostEqual(r["mean"] / 13, 0.97 * 1.0 / 0.97, delta=0.12)
        self.assertAlmostEqual(r["p50"] / 13, math.exp(-0.18), delta=0.1)

    def test_chance_of_not_playing_is_a_zero(self):
        full = sim.player_range("RB", 12, 1.0, PARAMS)
        half = sim.player_range("RB", 12, 0.5, PARAMS)
        self.assertEqual(half["p10"], 0.0)
        self.assertAlmostEqual(half["mean"], full["mean"] * 0.5 / full["p_play"], delta=0.05)
        self.assertLess(half["p50"], full["p50"])
        out = sim.player_range("RB", 12, 0.0, PARAMS)
        self.assertEqual((out["p10"], out["p50"], out["p90"], out["mean"]), (0.0, 0.0, 0.0, 0.0))

    def test_healthy_player_can_still_sit(self):
        """No designation (p_play 1) still carries the learned ~3% chance he sits."""
        r = sim.player_range("WR", 13, 1.0, PARAMS)
        self.assertLess(r["p_play"], 1.0)
        self.assertGreater(r["p_play"], 0.9)

    def test_fit_is_point_in_time(self):
        rows = synthetic_rows()
        poison = [{"season": 2026, "week": w, "pos": "WR", "proj": 13.0, "p_play": 1.0, "played": True,
                   "actual": 500.0} for w in (12, 13) for _ in range(200)]
        self.assertEqual(sim.fit(rows + poison, 2026, 12), sim.fit(rows, 2026, 12))
        poisoned = sim.fit(rows + [dict(p, week=11) for p in poison], 2026, 12)
        self.assertNotEqual(poisoned, sim.fit(rows, 2026, 12))

    def test_current_season_weighted_most(self):
        """Data policy: this season 50%, last 20%... A shift in the current season moves the fit."""
        rows = synthetic_rows()
        shifted = [dict(r, actual=r["actual"] * 2) if r["season"] == 2026 else r for r in rows]
        base = sim.player_range("WR", 13, 1.0, sim.fit(rows, 2026, 12))["p50"]
        moved = sim.player_range("WR", 13, 1.0, sim.fit(shifted, 2026, 12))["p50"]
        old = [dict(r, actual=r["actual"] * 2) if r["season"] == 2024 else r for r in rows]
        moved_old = sim.player_range("WR", 13, 1.0, sim.fit(old, 2026, 12))["p50"]
        self.assertGreater(moved - base, 2 * (moved_old - base))

    def test_spread_scales_the_range(self):
        p = dict(PARAMS, spread={"WR": 1.2})
        wide = sim.player_range("WR", 13, 1.0, p)
        base = sim.player_range("WR", 13, 1.0, PARAMS)
        self.assertGreater(wide["p90"] - wide["p10"], base["p90"] - base["p10"])

    def test_pit_round_trip(self):
        m = sim.Marginal(PARAMS["marginals"]["WR"])
        q = m.healthy(13)
        for i in (5, 50, 94):
            self.assertAlmostEqual(m.cdf_healthy(13, q[i] + 1e-9), sim.PROBS[i], delta=0.011)


class Linear(unittest.TestCase):
    def test_norm_ppf_inverts_cdf(self):
        for p in (0.001, 0.02, 0.1, 0.5, 0.9, 0.99):
            self.assertAlmostEqual(sim.norm_cdf(sim.norm_ppf(p)), p, places=6)

    def test_psd_repair(self):
        bad = [[1.0, 0.9, -0.9], [0.9, 1.0, 0.9], [-0.9, 0.9, 1.0]]
        self.assertIsNone(sim.cholesky(bad))
        fixed = sim.nearest_psd(bad)
        self.assertIsNotNone(sim.cholesky(fixed))
        for i in range(3):
            self.assertAlmostEqual(fixed[i][i], 1.0)
            for j in range(3):
                self.assertAlmostEqual(fixed[i][j], fixed[j][i])
        # Signs survive the repair.
        self.assertGreater(fixed[0][1], 0)
        self.assertLess(fixed[0][2], 0)

    def test_valid_matrix_unchanged(self):
        ok = [[1.0, 0.3], [0.3, 1.0]]
        self.assertEqual(sim.nearest_psd(ok), ok)

    def test_pair_keys(self):
        qb = {"pos": "QB", "team": "KC", "opp": "BUF"}
        self.assertEqual(sim.pair_key(qb, {"pos": "WR", "team": "KC", "opp": "BUF"}), "same:QB-WR")
        self.assertEqual(sim.pair_key({"pos": "DEF", "team": "BUF", "opp": "KC"}, qb), "opp:QB-DEF")
        self.assertIsNone(sim.pair_key(qb, {"pos": "WR", "team": "DAL", "opp": "NYG"}))


class Matchups(unittest.TestCase):
    def test_seeded_determinism(self):
        a, b = lineup("a", ["KC", "BUF"]), lineup("b", ["DAL", "PHI"])
        r1 = sim.simulate_matchup(a, b, n=4000, seed=7, params=PARAMS)
        r2 = sim.simulate_matchup(a, b, n=4000, seed=7, params=PARAMS)
        r3 = sim.simulate_matchup(a, b, n=4000, seed=8, params=PARAMS)
        self.assertEqual(r1, r2)
        self.assertNotEqual(r1, r3)

    def test_symmetric_matchup_is_a_coin_flip(self):
        teams = ["T%d" % i for i in range(9)]
        a = lineup("a", teams)
        b = lineup("b", ["U%d" % i for i in range(9)])
        r = sim.simulate_matchup(a, b, n=20000, seed=7, params=PARAMS)
        self.assertAlmostEqual(r["win_prob"], 0.5, delta=0.02)
        self.assertAlmostEqual(r["my_mean"], r["their_mean"], delta=1.5)

    def test_dominant_lineup_wins_often(self):
        a = lineup("a", ["KC"], scale=1.8)
        b = lineup("b", ["DAL"], scale=0.8)
        r = sim.simulate_matchup(a, b, n=5000, seed=7, params=PARAMS)
        self.assertGreater(r["win_prob"], 0.95)
        self.assertGreater(r["my_p10"], r["their_p10"])

    def test_injured_lineup_loses_ground(self):
        a, b = lineup("a", ["KC"], p_play=0.5), lineup("b", ["DAL"])
        r = sim.simulate_matchup(a, b, n=5000, seed=7, params=PARAMS)
        self.assertLess(r["win_prob"], 0.2)

    def test_managers_bench_ruled_out_players(self):
        """lineup_dnp_factor: only that share of would-be zeros reaches a final lineup."""
        a, b = lineup("a", ["KC"], p_play=0.5), lineup("b", ["DAL"])
        full = sim.simulate_matchup(a, b, n=4000, seed=7, params=PARAMS)
        fixed = sim.simulate_matchup(a, b, n=4000, seed=7, params=dict(PARAMS, lineup_dnp_factor=0.1))
        self.assertGreater(fixed["my_mean"], full["my_mean"] * 1.5)
        self.assertGreater(fixed["win_prob"], 0.35)

    def test_correlation_signs(self):
        """A stack (QB + his WRs) widens a lineup's range; pairing a DEF with the
        QB it faces narrows it. Same players, only correlations differ."""
        stack = [{"id": "q", "pos": "QB", "team": "KC", "opp": "BUF", "proj": 20, "p_play": 1},
                 {"id": "w1", "pos": "WR", "team": "KC", "opp": "BUF", "proj": 14, "p_play": 1},
                 {"id": "w2", "pos": "WR", "team": "KC", "opp": "BUF", "proj": 12, "p_play": 1}]
        hedge = [{"id": "q", "pos": "QB", "team": "KC", "opp": "BUF", "proj": 20, "p_play": 1},
                 {"id": "d", "pos": "DEF", "team": "BUF", "opp": "KC", "proj": 12, "p_play": 1}]
        other = lineup("b", ["DAL"])
        p0 = dict(PARAMS, corr={})
        p1 = dict(PARAMS, corr={"same:QB-WR": 0.45, "same:WR-WR": 0.1, "opp:QB-DEF": -0.4})

        def width(lu, p):
            r = sim.simulate_matchup(lu, other, n=20000, seed=3, params=p)
            return r["my_p90"] - r["my_p10"], r["my_mean"]

        (w0, m0), (w1, m1) = width(stack, p0), width(stack, p1)
        self.assertGreater(w1, w0 * 1.08)
        self.assertAlmostEqual(m0, m1, delta=0.6)  # correlation moves the spread, not the mean
        (h0, _), (h1, _) = width(hedge, p0), width(hedge, p1)
        self.assertLess(h1, h0 * 0.95)

    def test_beat_the_median(self):
        league = [lineup(f"t{i}", [f"N{i}"], scale=1.0) for i in range(12)]
        strong = lineup("s", ["S1"], scale=1.6)
        league[0] = strong
        r = sim.simulate_matchup(strong, league[1], league, n=5000, seed=7, params=PARAMS)
        self.assertGreater(r["beat_median_prob"], 0.9)
        self.assertEqual(r["league_teams"], 12)
        even = sim.simulate_matchup(league[2], league[3], league, n=5000, seed=7, params=PARAMS)
        self.assertAlmostEqual(even["beat_median_prob"], 0.45, delta=0.1)

    def test_shared_player_is_one_draw(self):
        """The same id in both lineups is one player: identical lineups tie every week."""
        a = lineup("x", ["KC", "BUF"])
        r = sim.simulate_matchup(a, [dict(p) for p in a], n=2000, seed=7, params=PARAMS)
        self.assertEqual(r["win_prob"], 0.5)

    def test_fast_enough(self):
        a, b = lineup("a", ["KC", "BUF", "DAL"]), lineup("b", ["KC", "BUF", "MIA"])
        for p in a:
            p["opp"] = {"KC": "BUF", "BUF": "KC", "DAL": "MIA"}[p["team"]]
        for p in b:
            p["opp"] = {"KC": "BUF", "BUF": "KC", "MIA": "DAL"}[p["team"]]
        p = dict(PARAMS, corr={"same:QB-WR": 0.4, "opp:QB-QB": 0.2, "same:RB-RB": -0.15})
        t = time.time()
        sim.simulate_matchup(a, b, n=20000, seed=7, params=p)
        self.assertLess(time.time() - t, 10.0)


class Board(unittest.TestCase):
    def board(self):
        players = []
        for i, (pos, team, opp) in enumerate([("QB", "KC", "BUF"), ("RB", "KC", "BUF"), ("WR", "DAL", "PHI"),
                                              ("WR", "BUF", "KC"), ("TE", "SF", "SEA"), ("RB", "MIA", "NYJ"),
                                              ("WR", "LA", "ARI"), ("K", "KC", "BUF"), ("DEF", "SF", "SEA"),
                                              ("WR", "DEN", None)]):
            players.append({"id": str(i), "pos": pos, "team": team, "opp": opp, "bye": opp is None,
                            "exp_pts": 10.0, "healthy_pts": 12.0 if i else None, "p_play": 0.8 if i == 2 else None,
                            "injury": {"status": None}})
        lineup = [{"slot": s, "player_id": str(i)} for i, s in
                  enumerate(["QB", "RB", "WR", "WR", "TE", "FLEX", "FLEX", "K", "DEF"])]
        return {"team": {"roster_id": 1}, "players": players, "lineup": lineup}

    def test_matchup_block(self):
        b = self.board()
        sp = {"100": {"position": "QB", "team": "PHI"}, "101": {"position": "WR", "team": "PHI"},
              "102": {"position": "RB", "team": "LAR"}, "103": {"position": "WR", "team": "NYJ", "injury_status": "Out"}}
        matchups = [{"roster_id": 1, "matchup_id": 3, "starters": ["0", "1"]},
                    {"roster_id": 2, "matchup_id": 3, "starters": ["100", "101", "102", "103", "NYJ", "999", "0"]},
                    {"roster_id": 3, "matchup_id": 4, "starters": ["101"]}, {"roster_id": 4, "matchup_id": 4, "starters": []}]
        values = {"100": {"healthy": 19.0, "p_play": 1.0}, "101": {"healthy": 13.0, "p_play": 1.0},
                  "102": {"healthy": 9.0, "p_play": 0.6}, "NYJ": {"healthy": 6.0, "p_play": 1.0}}
        out = sim.matchup_block(b, matchups, values, sp, names={2: "Rivals"}, fallback={"103": 8.0},
                                params=dict(PARAMS, corr={"opp:QB-WR": 0.2}), n=3000)
        self.assertEqual(out["opponent"], "Rivals")
        self.assertIn("999", out["unprojected"])
        for k in ("win_prob", "my_mean", "their_mean", "my_p10", "my_p90", "their_p10", "their_p90", "beat_median_prob"):
            self.assertIn(k, out)
        self.assertTrue(0 < out["win_prob"] < 1)
        rng = {p["id"]: p.get("range") for p in b["players"]}
        self.assertIsNone(rng["9"])               # bye: no range
        self.assertEqual(rng["0"]["p10"] <= rng["0"]["p50"] <= rng["0"]["p90"], True)
        self.assertEqual(set(rng["1"]), {"p10", "p25", "p50", "p75", "p90"})

    def test_unknown_opponent_lineup_gives_no_odds(self):
        matchups = [{"roster_id": 1, "matchup_id": 3, "starters": ["0"]},
                    {"roster_id": 2, "matchup_id": 3, "starters": ["901", "902", "903", "904"]}]
        self.assertIsNone(sim.matchup_block(self.board(), matchups, {}, {}, params=PARAMS, n=500))

    def test_bye_starter_is_a_known_zero(self):
        """With the week's schedule, a starter whose team has no game is a zero, not 'unprojected'."""
        sp = {"100": {"position": "QB", "team": "PHI"}, "101": {"position": "WR", "team": "DEN"}}
        values = {"100": {"healthy": 19.0, "p_play": 1.0}}
        matchups = [{"roster_id": 1, "matchup_id": 3, "starters": []},
                    {"roster_id": 2, "matchup_id": 3, "starters": ["100", "101"]}]
        sched = {"PHI": "DAL", "DAL": "PHI", "KC": "BUF", "BUF": "KC"}
        out = sim.matchup_block(self.board(), matchups, values, sp, team_opp=sched, params=PARAMS, n=500)
        self.assertEqual(out["unprojected"], [])
        self.assertNotIn("beat_median_prob", out)  # two teams aren't a league

    def test_no_params_no_block(self):
        self.assertIsNone(sim.matchup_block(self.board(), [], {}, {}, params={}))

    def test_committed_params(self):
        p = sim.load_params()
        if not p:
            self.skipTest("data/sim_params.json not built")
        for pos in sim.POSITIONS:
            self.assertIn(pos, p["marginals"])
            for bk in p["marginals"][pos]["buckets"]:
                self.assertEqual(len(bk["q"]), sim.NQ)
                self.assertEqual(bk["q"], sorted(bk["q"]))
        r = sim.player_range("WR", 15, 1.0, p)
        self.assertTrue(0 <= r["p10"] < r["p50"] < 15 < r["p90"])
        self.assertTrue(all(-1 < v < 1 for v in p["corr"].values()))



class Locked(unittest.TestCase):
    """A starter whose game has kicked off is locked: his points so far count, one who has scored is
    playing, and one who is out adds nothing (see ContinuousAtKickoff for one with no points yet)."""

    def setUp(self):
        self.P = sim.load_params()
        if not self.P.get("marginals"):
            self.skipTest("data/sim_params.json not built")
        self.assertLess(self.P.get("lineup_dnp_factor", 1.0), 1.0)

    def test_game_left(self):
        self.assertEqual(sim.game_left("2026-11-30T18:00:00Z", "2026-11-30T17:00:00Z"), 1.0)
        # A progress fraction over the median game (3 h 05), not gameclock's 4 h "final".
        self.assertAlmostEqual(sim.PROGRESS_HOURS, 37 / 12)
        self.assertAlmostEqual(sim.game_left("2026-11-30T18:00:00Z", "2026-11-30T19:32:30Z"), 0.5)
        self.assertGreater(sim.game_left("2026-11-30T18:00:00Z", "2026-11-30T21:04:00Z"), 0.0)
        self.assertEqual(sim.game_left("2026-11-30T18:00:00Z", "2026-11-30T21:05:00Z"), 0.0)
        self.assertEqual(sim.game_left("2026-11-30T18:00:00Z", "2026-11-30T21:30:00Z"), 0.0)
        self.assertEqual(sim.game_left("2026-11-30T18:00:00Z", "2026-11-30T23:00:00Z"), 0.0)
        self.assertEqual(sim.game_left(None, "2026-11-30T23:00:00Z"), 1.0)

    def test_locked_inactive_starter_is_a_zero(self):
        mine = [{"id": "m", "pos": "WR", "team": "KC", "opp": "BUF", "proj": 10.0, "p_play": 1.0}]
        out = {"id": "o", "pos": "WR", "team": "DAL", "opp": "PHI", "proj": 15.0, "p_play": 0.0}
        before = sim.simulate_matchup(mine, [out], n=4000, seed=7, params=self.P)
        locked = sim.simulate_matchup(mine, [dict(out, actual=0.0, left=0.6)], n=4000, seed=7, params=self.P)
        self.assertLess(before["win_prob"], 0.8)        # not kicked off: his manager may not bench him
        self.assertGreater(locked["win_prob"], 0.97)    # my WR's own zeros tie at 0-0
        self.assertEqual(locked["their_mean"], 0.0)

    def test_game_under_way_counts_points_so_far(self):
        other = [{"id": "x", "pos": "K", "team": "MIA", "opp": "NYJ", "proj": 8.0, "p_play": 1.0}]
        wr = {"id": "w", "pos": "WR", "team": "KC", "opp": "BUF", "proj": 12.0, "p_play": 0.5}
        healthy = sim.player_range("WR", 12.0, 1.0, self.P)["mean"]
        live = sim.simulate_matchup([dict(wr, actual=9.0, left=0.25)], other, n=20000, seed=7, params=self.P)
        self.assertAlmostEqual(live["my_mean"], 9.0 + 0.25 * healthy, delta=0.4)   # scoring: he's playing
        final = sim.simulate_matchup([dict(wr, actual=9.0, left=0.0)], other, n=2000, seed=7, params=self.P)
        self.assertEqual((final["my_p10"], final["my_p90"]), (9.0, 9.0))
        dst = {"id": "d", "pos": "DEF", "team": "KC", "opp": "BUF", "proj": 8.0, "p_play": 1.0}
        d_mean = sim.player_range("DEF", 8.0, 1.0, self.P)["mean"]
        half = sim.simulate_matchup([dict(dst, actual=14.0, left=0.5)], other, n=20000, seed=7, params=self.P)
        self.assertAlmostEqual(half["my_mean"], 7.0 + 0.5 * d_mean, delta=0.4)   # DEF: not cumulative

    def test_matchup_block_games_under_way(self):
        board = {"team": {"roster_id": 1}, "generated_at": "2026-11-30T19:32:30Z",
                 "players": [{"id": "0", "pos": "WR", "team": "KC", "opp": "BUF", "mean_pts": 12.0, "p_play": 1.0,
                              "kickoff_utc": "2026-11-30T18:00:00Z", "game_state": "live", "actual_pts": 6.0,
                              "injury": {"status": None}}],
                 "lineup": [{"slot": "WR", "player_id": "0"}]}
        sp = {"100": {"position": "QB", "team": "PHI"}, "101": {"position": "RB", "team": "DAL", "injury_status": "Out"},
              "102": {"position": "WR", "team": "BUF"}, "103": {"position": "K", "team": "PHI"}}
        values = {"100": {"healthy": 20.0, "p_play": 1.0}, "101": {"healthy": 15.0, "p_play": 0.4},
                  "102": {"healthy": 10.0, "p_play": 1.0}}
        matchups = [{"roster_id": 1, "matchup_id": 1, "starters": ["0"], "players_points": {"0": 6.0}},
                    {"roster_id": 2, "matchup_id": 1, "starters": ["100", "101", "102", "103"],
                     "players_points": {"100": 25.0, "101": 0.0, "102": 4.0, "103": 9.0}}]
        sched = {"KC": "BUF", "BUF": "KC", "PHI": "DAL", "DAL": "PHI"}
        kos = {"KC": "2026-11-30T18:00:00Z", "BUF": "2026-11-30T18:00:00Z",
               "PHI": "2026-11-30T14:00:00Z", "DAL": "2026-11-30T14:00:00Z"}
        out = sim.matchup_block(board, matchups, values, sp, team_opp=sched, params=self.P, n=20000,
                                kickoffs=kos)
        wr = sim.player_range("WR", 12.0, 1.0, self.P)["mean"]
        w10 = sim.player_range("WR", 10.0, 1.0, self.P)["mean"]
        self.assertAlmostEqual(out["my_mean"], 6.0 + 0.5 * wr, delta=0.4)
        # PHI-DAL is final: 25 + 0 (the out RB is not a 92% chance) + 9 from a kicker with no
        # projection. BUF is half played: 4 so far.
        self.assertAlmostEqual(out["their_mean"], 25.0 + 9.0 + 4.0 + 0.5 * w10, delta=0.4)
        self.assertEqual(out["unprojected"], [])
        # Without kickoffs the board's own games still count (KC-BUF), the rest are pre-game.
        out2 = sim.matchup_block(board, matchups, values, sp, team_opp=sched, params=self.P, n=20000)
        self.assertAlmostEqual(out2["my_mean"], out["my_mean"], delta=0.01)
        self.assertGreater(out2["their_mean"], out["their_mean"] - 25.0)


class ContinuousAtKickoff(unittest.TestCase):
    """At lock, a starter not known to be out keeps the factored chance of playing that
    lineup_dnp_factor was fitted on (final, locked lineups), so the odds don't jump at kickoff."""

    def setUp(self):
        self.P = sim.load_params()
        if not self.P.get("marginals"):
            self.skipTest("data/sim_params.json not built")
        self.assertLess(self.P.get("lineup_dnp_factor", 1.0), 1.0)

    def test_win_prob_continuous_across_kickoff(self):
        mine = [{"id": "m", "pos": "WR", "team": "KC", "opp": "BUF", "proj": 10.0, "p_play": 1.0,
                 "actual": 10.0, "left": 0.0}]
        q = {"id": "o", "pos": "WR", "team": "DAL", "opp": "PHI", "proj": 14.0, "p_play": 0.45}
        before = sim.simulate_matchup(mine, [q], n=20000, seed=7, params=self.P)
        after = sim.simulate_matchup(mine, [dict(q, actual=0.0, left=0.99)], n=20000, seed=7, params=self.P)
        self.assertAlmostEqual(after["win_prob"], before["win_prob"], delta=0.03)
        self.assertAlmostEqual(after["their_mean"], before["their_mean"], delta=0.5)
        # Confirmed out after kickoff: nothing more.
        out = sim.simulate_matchup(mine, [dict(q, actual=0.0, left=0.99, p_play=0.0)], n=2000, seed=7,
                                   params=self.P)
        self.assertEqual(out["their_mean"], 0.0)

    def test_sim_input_locked_zero_points_uses_factor(self):
        f = self.P["lineup_dnp_factor"]
        p = {"id": "o", "pos": "WR", "team": "DAL", "opp": "PHI", "proj": 14.0, "p_play": 0.45}
        pre = sim._sim_input(p, self.P, f)["pp"]
        locked = sim._sim_input(dict(p, actual=0.0, left=0.5), self.P, f)["pp"]
        self.assertAlmostEqual(pre, locked, places=9)
        self.assertAlmostEqual(locked, 1.0 - (1.0 - 0.45) * f, places=9)   # the live factor, whatever its value
        self.assertGreater(locked, 0.45)
        self.assertEqual(sim._sim_input(dict(p, actual=2.0, left=0.5), self.P, f)["pp"], 1.0)


if __name__ == "__main__":
    unittest.main()
