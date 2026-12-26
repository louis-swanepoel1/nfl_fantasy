"""Offline tests: matchup and league odds cover a starter who sits with his team's best eligible
healthy bench player (sim.attach_covers / sim.cover_plan, league_sim.covered_moments). No network.

In the draws where a starter sits, 1 - lineup_dnp_factor of managers start his cover (the rest
leave him in: 0); no cover, 0. A kicked-off starter is locked. One bench player covers one starter.
A cover whose game kicks off first needs an AutoSub (max_subs, sub_start_time_eligibility); a
bench player whose game has kicked off never covers (rule 5; no AutoSub set earlier is assumed).
With no bench cover, the best free agent who fits and can be added before his game, at fa_share."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))

import league_sim as LS  # noqa: E402
import sim  # noqa: E402
from tests.test_sim import PARAMS as SYN  # noqa: E402

F = 0.2
P = dict(SYN, corr={}, lineup_dnp_factor=F)
EARLY, LATE = "2026-12-06T18:00:00Z", "2026-12-07T01:20:00Z"


def row(pid, pos, proj, p_play=1.0, ko=LATE, team=None, **kw):
    return {"id": pid, "pos": pos, "team": team or f"T{pid}", "opp": None, "proj": proj, "p_play": p_play,
            "ko": ko, **kw}


def mean_of(p):
    return sim._expected(p, P)


def my_mean(mine, n=40000):
    return sim.simulate_matchup(mine, [row("o", "WR", 10.0)], n=n, params=P)["my_mean"]


class CoverPlan(unittest.TestCase):
    def test_out_starter_covered_by_best_eligible_bench(self):
        mine = [row("s", "RB", 15.0, p_play=0.0, slot="RB")]
        bench = [row("w", "WR", 30.0), row("r1", "RB", 6.0), row("r2", "RB", 9.0)]
        sim.attach_covers(mine, bench, P)
        self.assertEqual(mine[0]["sub"]["id"], "r2")                 # the WR can't play RB; the better RB
        self.assertAlmostEqual(mine[0]["sub_share"], 1 - F)
        got = my_mean(mine)
        self.assertAlmostEqual(got, (1 - F) * mean_of(bench[2]), delta=0.35)

    def test_doubtful_starter_mixes_his_points_and_the_cover(self):
        s = row("s", "WR", 15.0, p_play=0.25, slot="FLEX")
        b = row("b", "TE", 8.0)
        m = sim._marginal("WR", P)
        pp = sim.play_prob(0.25, m.dnp(15.0))
        e1 = sum(m.healthy(15.0)) / sim.NQ
        mine = sim.attach_covers([s], [b], P)
        self.assertAlmostEqual(my_mean(mine), pp * e1 + (1 - pp) * (1 - F) * mean_of(b), delta=0.35)
        # Before the change: the manual-swap discount alone, no cover.
        old = my_mean([row("s", "WR", 15.0, p_play=0.25, slot="FLEX")])
        self.assertAlmostEqual(old, (1 - (1 - pp) * F) * e1, delta=0.35)

    def test_no_cover_scores_zero(self):
        mine = sim.attach_covers([row("s", "QB", 20.0, p_play=0.0, slot="QB")], [row("w", "WR", 12.0)], P)
        self.assertNotIn("sub", mine[0])
        self.assertAlmostEqual(my_mean(mine), 0.0, delta=0.05)

    def test_kicked_off_starter_is_locked(self):
        s = row("s", "RB", 15.0, p_play=0.0, slot="RB", actual=2.0, left=0.5)
        mine = sim.attach_covers([s], [row("r", "RB", 9.0)], P)
        self.assertNotIn("sub", mine[0])
        self.assertAlmostEqual(my_mean(mine), 2.0, delta=0.01)    # what he has, nothing more

    def test_one_bench_player_covers_one_starter(self):
        mine = [row("a", "RB", 15.0, p_play=0.0, slot="RB"), row("b", "RB", 12.0, p_play=0.0, slot="FLEX")]
        sim.attach_covers(mine, [row("r", "RB", 9.0)], P)
        self.assertEqual(sum(1 for p in mine if p.get("sub")), 1)

    def test_cover_goes_where_it_wins_back_most(self):
        """Pairs are taken on chance of sitting x the cover's points: the Out starter first."""
        mine = [row("a", "WR", 15.0, p_play=0.7, slot="WR"), row("b", "WR", 12.0, p_play=0.0, slot="FLEX")]
        sim.attach_covers(mine, [row("r", "WR", 9.0)], P)
        self.assertEqual([p["id"] for p in mine if p.get("sub")], ["b"])

    def test_max_subs_and_play_first(self):
        """A cover who kicks off first can only be an AutoSub: none in a league without them, at most
        max_subs, none when the sub may not play first; a same-or-later game is a manual swap."""
        def run(settings, ko, used_sub=False):
            mine = [row("a", "RB", 15.0, p_play=0.0, slot="RB"), row("b", "RB", 12.0, p_play=0.0, slot="FLEX")]
            if used_sub:
                mine.append(row("c", "WR", 10.0, p_play=0.5, slot="WR", sub=row("z", "WR", 5.0)))
            sim.attach_covers(mine, [row("r1", "RB", 9.0, ko=ko), row("r2", "RB", 8.0, ko=ko)], P, settings)
            return sum(1 for p in mine[:2] if p.get("sub"))
        self.assertEqual(run({}, EARLY), 0)
        self.assertEqual(run({"max_subs": 1}, EARLY), 1)
        self.assertEqual(run({"max_subs": 2}, EARLY), 2)
        self.assertEqual(run({"max_subs": 2}, EARLY, used_sub=True), 1)       # rule 5's auto-sub counts
        self.assertEqual(run({"max_subs": 2, "sub_start_time_eligibility": 1}, EARLY), 0)
        self.assertEqual(run({}, LATE), 2)                                     # manual swaps: no limit
        self.assertEqual(run({"max_subs": 2, "sub_start_time_eligibility": 1}, LATE), 2)

    def test_kicked_off_bench_player_never_covers(self):
        """Rule 5 (owner, 26 Dec 2026): a bench player who has played can't be chosen as an auto-sub,
        and subs set earlier in Sleeper can't be read, so none are assumed: whatever the league's
        AutoSub settings, the draws where the starter sits score 0 rather than the played man's points."""
        b = row("r", "RB", 9.0, ko=EARLY, actual=11.0, left=0.0)
        for settings in ({}, {"max_subs": 2, "sub_start_time_eligibility": 1}, {"max_subs": 2},
                         {"max_subs": 2, "sub_start_time_eligibility": 0}):
            mine = sim.attach_covers([row("s", "RB", 15.0, p_play=0.0, slot="RB")], [dict(b)], P, settings)
            self.assertNotIn("sub", mine[0], settings)
        self.assertAlmostEqual(my_mean(mine), 0.0, delta=0.05)
        # The review's probe: a locked sub whose game came first is no cover, even where subs may play first.
        plan = sim.cover_plan([{"key": 0, "slot": "WR", "sit": 0.3, "ko": LATE, "locked": False}],
                              [{"key": 0, "pos": "WR", "worth": 9.0, "ko": EARLY, "locked": True}],
                              {"max_subs": 2, "sub_start_time_eligibility": 0})
        self.assertEqual(plan, {})
        # The same sub before his kickoff is a live AutoSub that may play first.
        plan = sim.cover_plan([{"key": 0, "slot": "WR", "sit": 0.3, "ko": LATE, "locked": False}],
                              [{"key": 0, "pos": "WR", "worth": 9.0, "ko": EARLY, "locked": False}],
                              {"max_subs": 2, "sub_start_time_eligibility": 0})
        self.assertEqual(plan, {0: 0})
        # League odds (covered_moments, other teams' rows included) read the same rule.
        st = [("RB", "RB", 15.0, 0.0, False)]
        played = LS.covered_moments(st, [("RB", 9.0, 1.0, True)], P, {"max_subs": 2})
        none = LS.covered_moments(st, [], P, {"max_subs": 2})
        self.assertEqual(played, none)

    def test_existing_autosub_kept_at_full_share(self):
        z = row("z", "WR", 9.0)
        mine = sim.attach_covers([row("c", "WR", 10.0, p_play=0.0, slot="WR", sub=z)], [row("y", "WR", 20.0)], P)
        self.assertIs(mine[0]["sub"], z)
        self.assertNotIn("sub_share", mine[0])
        self.assertAlmostEqual(my_mean(mine), mean_of(z), delta=0.3)


class MatchupBlock(unittest.TestCase):
    """matchup_block with the league: every team's starters are covered from its bench."""

    def board(self):
        players = [{"id": "m1", "pos": "RB", "team": "KC", "opp": "BUF", "exp_pts": 12.0, "healthy_pts": 12.0,
                    "p_play": 0.0, "injury": {"status": "Out"}, "kickoff_utc": LATE},
                   {"id": "m2", "pos": "RB", "team": "SF", "opp": "SEA", "exp_pts": 9.0, "healthy_pts": 9.0,
                    "p_play": 1.0, "injury": {"status": None}, "kickoff_utc": LATE}]
        return {"team": {"roster_id": 1}, "players": players, "lineup": [{"slot": "RB", "player_id": "m1"}]}

    def run_block(self, league):
        sp = {"o1": {"position": "RB", "team": "DAL", "injury_status": "Doubtful"},
              "o2": {"position": "RB", "team": "PHI"}, "o3": {"position": "RB", "team": "NYG", "injury_status": "Out"}}
        values = {"o1": {"healthy": 15.0, "p_play": 0.1, "status": "Doubtful"}, "o2": {"healthy": 10.0, "p_play": 1.0},
                  "o3": {"healthy": 20.0, "p_play": 0.0, "status": "Out"}}
        matchups = [{"roster_id": 1, "matchup_id": 1, "starters": ["m1"], "players": ["m1", "m2"]},
                    {"roster_id": 2, "matchup_id": 1, "starters": ["o1"], "players": ["o1", "o2", "o3"]}]
        return sim.matchup_block(self.board(), matchups, values, sp, params=P, n=20000, league=league)

    def test_both_sides_covered(self):
        league = {"roster_positions": ["RB", "BN", "BN"], "settings": {"max_subs": 2}}
        before, after = self.run_block(None), self.run_block(league)
        # Before: a set starter who sits kept his own points for the managers who'd bench him.
        e = {k: sum(sim._marginal("RB", P).healthy(v)) / sim.NQ for k, v in (("m1", 12.0), ("o1", 15.0))}
        pp = sim.play_prob(0.1, sim._marginal("RB", P).dnp(15.0))
        self.assertAlmostEqual(before["my_mean"], (1 - F) * e["m1"], delta=0.3)
        self.assertAlmostEqual(before["their_mean"], (1 - (1 - pp) * F) * e["o1"], delta=0.3)
        # After: his cover's points there (m2; o2 for o1, never o3, who is Out).
        m2 = mean_of(sim.board_player(self.board()["players"][1]))
        o2 = mean_of(row("o2", "RB", 10.0))
        self.assertAlmostEqual(after["my_mean"], (1 - F) * m2, delta=0.3)
        self.assertAlmostEqual(after["their_mean"], pp * e["o1"] + (1 - pp) * (1 - F) * o2, delta=0.3)


class LeagueOdds(unittest.TestCase):
    def test_team_dist_covers(self):
        roster = [{"id": "a", "pos": "QB", "team": "KC", "proj": 20.0, "p_play": 0.6, "status": "Questionable"},
                  {"id": "b", "pos": "QB", "team": "DAL", "proj": 8.0, "p_play": 1.0}]
        lu = LS.best_lineup(roster, ["QB"], 12, {}, 12, P)
        plain = LS.best_lineup(roster, ["QB"], 12, {}, 12, P, cover=False)
        sub, _ = LS.player_moments("QB", 8.0, 1.0, P)
        pp, _, _ = LS._pieces("QB", 20.0, 0.6, P)
        self.assertAlmostEqual(lu[0][1], plain[0][1] + (1 - pp) * (1 - F) * sub, places=6)
        # A bench player whose game has kicked off this week can't come in (no AutoSub settings).
        locked = LS.best_lineup(roster, ["QB"], 12, {}, 12, P, locked={"DAL"})
        self.assertAlmostEqual(locked[0][1], plain[0][1], places=6)

    def test_live_dist_covers_set_starters(self):
        by_id = {"a": {"id": "a", "pos": "WR", "team": "CHI", "proj": 12.0, "p_play": 1.0},
                 "b": {"id": "b", "pos": "RB", "team": "PHI", "proj": 15.0, "p_play": 0.0, "status": "Out"},
                 "c": {"id": "c", "pos": "RB", "team": "NYG", "proj": 9.0, "p_play": 1.0},
                 "d": {"id": "d", "pos": "RB", "team": "CHI", "proj": 30.0, "p_play": 1.0}}
        m = {"starters": ["a", "b"], "players_points": {"a": 10.0}}
        plain, _ = LS.live_dist(m, by_id, {"CHI"}, P)
        cov, _ = LS.live_dist(m, by_id, {"CHI"}, P, slots=["WR", "RB"])
        sub, _ = LS.player_moments("RB", 9.0, 1.0, P)
        self.assertAlmostEqual(cov - 10.0, (1 - F) * sub, delta=0.01)   # c, not d (his game is over)
        e1 = sum(sim._marginal("RB", P).healthy(15.0)) / sim.NQ
        self.assertAlmostEqual(plain - 10.0, (1 - F) * e1, delta=0.01)   # before: his own points there


class FreeAgentCover(unittest.TestCase):
    """Phase 2: a starter with no bench cover is covered by the best free agent at his slot who can
    still be added before his game, in sim.fa_share of the draws where he sits."""

    def test_used_only_without_a_bench_cover(self):
        fa = [row("f1", "QB", 14.0), row("f2", "QB", 10.0)]
        mine = sim.attach_covers([row("s", "QB", 20.0, p_play=0.0, slot="QB")], [row("w", "WR", 12.0)], P, None, fa)
        self.assertEqual(mine[0]["sub"]["id"], "f1")
        self.assertTrue(mine[0]["sub_fa"])
        self.assertAlmostEqual(mine[0]["sub_share"], sim.FA_COVER_SHARE)
        self.assertAlmostEqual(my_mean(mine), sim.FA_COVER_SHARE * mean_of(fa[0]), delta=0.3)
        # With a bench QB, the bench covers at 1 - f even though the free agent is better.
        mine = sim.attach_covers([row("s", "QB", 20.0, p_play=0.0, slot="QB")], [row("b", "QB", 8.0)], P, None, fa)
        self.assertEqual(mine[0]["sub"]["id"], "b")
        self.assertNotIn("sub_fa", mine[0])
        self.assertAlmostEqual(mine[0]["sub_share"], 1 - F)

    def test_share_from_params(self):
        fa = [row("f1", "K", 9.0)]
        mine = sim.attach_covers([row("s", "K", 8.0, p_play=0.0, slot="K")], [], dict(P, fa_cover_share=0.5), None, fa)
        self.assertAlmostEqual(mine[0]["sub_share"], 0.5)

    def test_slot_fit(self):
        mine = sim.attach_covers([row("s", "QB", 20.0, p_play=0.0, slot="QB")], [], P, None,
                                 [row("f", "WR", 30.0), row("d", "DEF", 9.0)])
        self.assertNotIn("sub", mine[0])
        mine = sim.attach_covers([row("s", "TE", 10.0, p_play=0.0, slot="FLEX")], [], P, None,
                                 [row("q", "QB", 25.0), row("r", "RB", 7.0)])
        self.assertEqual(mine[0]["sub"]["id"], "r")                      # FLEX: an RB, never the QB

    def test_timing(self):
        """Not once his game has kicked off; from an earlier game only when the starter is ruled out now."""
        kicked = row("f", "QB", 14.0, ko=EARLY, actual=3.0, left=0.5)
        mine = sim.attach_covers([row("s", "QB", 20.0, p_play=0.0, slot="QB")], [], P, None, [kicked])
        self.assertNotIn("sub", mine[0])
        early = row("f", "QB", 14.0, ko=EARLY)
        q = sim.attach_covers([row("s", "QB", 20.0, p_play=0.6, slot="QB", ko=LATE)], [], P, None, [dict(early)])
        self.assertNotIn("sub", q[0])                                    # the news comes after his game
        out = sim.attach_covers([row("s", "QB", 20.0, p_play=0.0, slot="QB", ko=LATE)], [], P, None, [dict(early)])
        self.assertEqual(out[0]["sub"]["id"], "f")                       # ruled out now: add him today
        late = sim.attach_covers([row("s", "QB", 20.0, p_play=0.6, slot="QB", ko=EARLY)], [], P, None,
                                 [row("f", "QB", 14.0, ko=LATE)])
        self.assertEqual(late[0]["sub"]["id"], "f")

    def test_one_free_agent_per_starter_and_not_a_rostered_player(self):
        mine = [row("a", "RB", 15.0, p_play=0.0, slot="RB"), row("b", "RB", 12.0, p_play=0.0, slot="FLEX")]
        sim.attach_covers(mine, [], P, None, [row("f", "RB", 9.0), row("a", "RB", 15.0)])
        self.assertEqual([p.get("sub", {}).get("id") for p in mine], ["f", None])

    def test_addable_before_follows_the_waiver_rules(self):
        import waivers
        now = "2026-12-05T12:00:00Z"                 # Saturday
        tm = {"daily": True, "runs_utc": ["2026-12-06T15:00:00Z", "2026-12-07T15:00:00Z"],
              "last_run_utc": "2026-12-05T15:00:00Z"}
        self.assertTrue(waivers.addable_before("2026-12-06T18:00:00Z", now, tm))    # Sunday's run first
        self.assertFalse(waivers.addable_before("2026-12-05T11:00:00Z", now, tm))   # kicked off
        # Saturday game after Saturday's run: a free add on his game day.
        self.assertTrue(waivers.addable_before("2026-12-05T21:30:00Z", "2026-12-05T16:00:00Z", tm))
        # No run before his kickoff and not yet his game day's run: a claim lands too late.
        self.assertFalse(waivers.addable_before("2026-12-05T21:30:00Z", "2026-12-04T16:00:00Z",
                                                {"daily": True, "runs_utc": [], "last_run_utc": "2026-12-04T15:00:00Z"}))
        self.assertTrue(waivers.addable_before("2026-12-06T18:00:00Z", now, {"daily": False}))

    def test_matchup_block_takes_the_pool_from_values(self):
        """An opponent's Out QB with no bench QB: the best addable free agent QB covers him; one whose
        game has kicked off, or who is on a roster, doesn't."""
        board = {"team": {"roster_id": 1}, "players": [
            {"id": "m1", "pos": "WR", "team": "KC", "opp": "BUF", "exp_pts": 12.0, "healthy_pts": 12.0,
             "p_play": 1.0, "injury": {"status": None}, "kickoff_utc": LATE}],
            "lineup": [{"slot": "QB", "player_id": "m1"}]}
        sp = {"o1": {"position": "QB", "team": "DAL", "injury_status": "Out"}, "o2": {"position": "WR", "team": "PHI"},
              "f1": {"position": "QB", "team": "NYG"}, "f2": {"position": "QB", "team": "SF"},
              "r1": {"position": "QB", "team": "LAR"}}
        values = {"o1": {"healthy": 20.0, "p_play": 0.0, "status": "Out"}, "o2": {"healthy": 10.0, "p_play": 1.0},
                  "f1": {"healthy": 12.0, "p_play": 1.0}, "f2": {"healthy": 18.0, "p_play": 1.0},
                  "r1": {"healthy": 25.0, "p_play": 1.0}}
        matchups = [{"roster_id": 1, "matchup_id": 1, "starters": ["m1"], "players": ["m1", "r1"]},
                    {"roster_id": 2, "matchup_id": 1, "starters": ["o1"], "players": ["o1", "o2"]}]
        league = {"roster_positions": ["QB", "BN"], "settings": {}}
        kos = {"KC": LATE, "DAL": LATE, "NYG": LATE, "SF": EARLY, "LAR": LATE, "PHI": LATE}
        now = "2026-12-06T19:00:00Z"                  # SF's game is under way
        res = sim.matchup_block(board, matchups, values, sp, params=P, n=20000, league=league,
                                kickoffs=kos, now=now, waiver_timing={"daily": False})
        f1 = mean_of(row("f1", "QB", 12.0))
        self.assertAlmostEqual(res["their_mean"], sim.FA_COVER_SHARE * f1, delta=0.3)
        # Before kickoff of SF's game, f2 (18) is the cover.
        res = sim.matchup_block(board, matchups, values, sp, params=P, n=20000, league=league,
                                kickoffs=kos, now="2026-12-06T12:00:00Z", waiver_timing={"daily": False})
        self.assertAlmostEqual(res["their_mean"], sim.FA_COVER_SHARE * mean_of(row("f2", "QB", 18.0)), delta=0.3)


class FreeAgentLeagueOdds(unittest.TestCase):
    def test_best_lineup_free_agent_cover(self):
        roster = [{"id": "a", "pos": "QB", "team": "KC", "proj": 20.0, "p_play": 0.6, "status": "Questionable"},
                  {"id": "w", "pos": "WR", "team": "KC", "proj": 9.0, "p_play": 1.0}]
        fas = [{"id": "f", "pos": "QB", "team": "NYG", "proj": 12.0, "p_play": 1.0},
               {"id": "g", "pos": "QB", "team": "SF", "proj": 15.0, "p_play": 1.0}]
        plain = LS.best_lineup(roster, ["QB"], 12, {}, 12, P)
        lu = LS.best_lineup(roster, ["QB"], 12, {}, 12, P, free_agents=fas)
        pp, _, _ = LS._pieces("QB", 20.0, 0.6, P)
        g, _ = LS.player_moments("QB", 15.0, 1.0, P)
        f, _ = LS.player_moments("QB", 12.0, 1.0, P)
        self.assertAlmostEqual(lu[0][1], plain[0][1] + (1 - pp) * sim.FA_COVER_SHARE * g, places=6)
        # g on bye in Week 13, or kicked off this week: f instead.
        bye = LS.best_lineup(roster, ["QB"], 13, {"SF": {13}}, 12, P, free_agents=fas)
        plain13 = LS.best_lineup(roster, ["QB"], 13, {"SF": {13}}, 12, P)
        pp13, _, _ = LS._pieces("QB", 20.0, 1.0, P)                    # later weeks: he's expected back
        self.assertAlmostEqual(bye[0][1] - plain13[0][1], (1 - pp13) * sim.FA_COVER_SHARE * f, places=6)
        locked = LS.best_lineup(roster, ["QB"], 12, {}, 12, P, locked={"SF"}, free_agents=fas)
        self.assertAlmostEqual(locked[0][1], plain[0][1] + (1 - pp) * sim.FA_COVER_SHARE * f, places=6)
        # A bench QB covers instead of the free agent.
        roster.append({"id": "b", "pos": "QB", "team": "DAL", "proj": 8.0, "p_play": 1.0})
        withb = LS.best_lineup(roster, ["QB"], 12, {}, 12, P, free_agents=fas)
        b, _ = LS.player_moments("QB", 8.0, 1.0, P)
        self.assertAlmostEqual(withb[0][1], plain[0][1] + (1 - pp) * (1 - F) * b, places=6)

    def test_out_later_weeks_uses_the_pool(self):
        roster = [{"id": "a", "pos": "K", "team": "KC", "proj": 9.0, "p_play": 0.0, "status": "Out"}]
        fas = [{"id": "f", "pos": "K", "team": "NYG", "proj": 8.0, "p_play": 1.0}]
        lu = LS.best_lineup(roster, ["K"], 13, {}, 12, P, free_agents=fas)
        plain = LS.best_lineup(roster, ["K"], 13, {}, 12, P)
        pp, _, _ = LS._pieces("K", 9.0, 0.5, P)
        f, _ = LS.player_moments("K", 8.0, 1.0, P)
        self.assertAlmostEqual(lu[0][1] - plain[0][1], (1 - pp) * sim.FA_COVER_SHARE * f, places=6)

    def test_live_dist_free_agent(self):
        by_id = {"a": {"id": "a", "pos": "WR", "team": "CHI", "proj": 12.0, "p_play": 1.0},
                 "b": {"id": "b", "pos": "QB", "team": "PHI", "proj": 15.0, "p_play": 0.0, "status": "Out"}}
        fas = [{"id": "f", "pos": "QB", "team": "NYG", "proj": 11.0, "p_play": 1.0},
               {"id": "g", "pos": "QB", "team": "CHI", "proj": 30.0, "p_play": 1.0}]
        m = {"starters": ["a", "b"], "players_points": {"a": 10.0}}
        cov, _ = LS.live_dist(m, by_id, {"CHI"}, P, slots=["WR", "QB"], free_agents=fas)
        f, _ = LS.player_moments("QB", 11.0, 1.0, P)
        self.assertAlmostEqual(cov - 10.0, sim.FA_COVER_SHARE * f, delta=0.01)   # f, not g (his game is over)


class CoverFilters(unittest.TestCase):
    """Review (7 Dec 2026): rules each of which no test caught when broken on purpose."""

    def fa_block(self, tm, now="2026-12-06T12:00:00Z"):
        board = {"team": {"roster_id": 1}, "players": [
            {"id": "m1", "pos": "WR", "team": "KC", "opp": "BUF", "exp_pts": 12.0, "healthy_pts": 12.0,
             "p_play": 1.0, "injury": {"status": None}, "kickoff_utc": LATE}],
            "lineup": [{"slot": "QB", "player_id": "m1"}]}
        sp = {"o1": {"position": "QB", "team": "DAL", "injury_status": "Out"}, "o2": {"position": "WR", "team": "PHI"},
              "f1": {"position": "QB", "team": "NYG"}, "f2": {"position": "QB", "team": "SF"}}
        values = {"o1": {"healthy": 20.0, "p_play": 0.0, "status": "Out"}, "o2": {"healthy": 10.0, "p_play": 1.0},
                  "f1": {"healthy": 12.0, "p_play": 1.0}, "f2": {"healthy": 18.0, "p_play": 1.0}}
        matchups = [{"roster_id": 1, "matchup_id": 1, "starters": ["m1"], "players": ["m1"]},
                    {"roster_id": 2, "matchup_id": 1, "starters": ["o1"], "players": ["o1", "o2"]}]
        kos = {"KC": LATE, "DAL": LATE, "NYG": LATE, "SF": EARLY, "PHI": LATE}
        return sim.matchup_block(board, matchups, values, sp, params=P, n=20000,
                                 league={"roster_positions": ["QB", "BN"], "settings": {}},
                                 kickoffs=kos, now=now, waiver_timing=tm)

    def test_matchup_block_free_agent_must_be_addable_under_daily_waivers(self):
        """f2 (18, SF, the early game) has no run before his kickoff and it isn't his game day yet:
        a claim lands too late, so f1 (12, a run before his game) is the cover."""
        tm = {"daily": True, "runs_utc": ["2026-12-06T20:00:00Z"], "last_run_utc": "2026-12-04T15:00:00Z"}
        res = self.fa_block(tm)
        self.assertAlmostEqual(res["their_mean"], sim.FA_COVER_SHARE * mean_of(row("f1", "QB", 12.0)), delta=0.3)

    def test_top_free_agents_sound_only(self):
        cands = [row("q", "RB", 20.0, status="Questionable"), row("low", "RB", 19.0, p_play=0.4),
                 row("a", "RB", 9.0), row("b", "RB", 8.0), row("c", "RB", 7.0)]
        got = [c["id"] for c in sim.top_free_agents(cands, P, per_pos=2)]
        self.assertEqual(got, ["a", "b"])

    def block(self, my_extra=None, o2_status=None):
        board = MatchupBlock().board()
        board["players"][1].update(my_extra or {})
        sp = {"o1": {"position": "RB", "team": "DAL", "injury_status": "Doubtful"},
              "o2": {"position": "RB", "team": "PHI", "injury_status": o2_status},
              "o3": {"position": "RB", "team": "NYG", "injury_status": "Out"}}
        values = {"o1": {"healthy": 15.0, "p_play": 0.1, "status": "Doubtful"}, "o2": {"healthy": 10.0, "p_play": 1.0},
                  "o3": {"healthy": 20.0, "p_play": 0.0, "status": "Out"}}
        matchups = [{"roster_id": 1, "matchup_id": 1, "starters": ["m1"], "players": ["m1", "m2"]},
                    {"roster_id": 2, "matchup_id": 1, "starters": ["o1"], "players": ["o1", "o2", "o3"]}]
        return sim.matchup_block(board, matchups, values, sp, params=P, n=20000,
                                 league={"roster_positions": ["RB", "BN", "BN"], "settings": {"max_subs": 2}})

    def test_opponent_bench_cover_must_be_sound_on_sleeper_too(self):
        res = self.block(o2_status="Questionable")
        pp = sim.play_prob(0.1, sim._marginal("RB", P).dnp(15.0))
        e1 = sum(sim._marginal("RB", P).healthy(15.0)) / sim.NQ
        self.assertAlmostEqual(res["their_mean"], pp * e1, delta=0.3)

    def test_my_bench_cover_not_on_ir_and_sound(self):
        for extra in ({"on_ir": True}, {"injury": {"status": "Questionable"}, "p_play": 0.7}):
            res = self.block(my_extra=extra)
            self.assertAlmostEqual(res["my_mean"], 0.0, delta=0.05, msg=str(extra))

    def test_league_block_passes_the_unrostered_pool(self):
        """league_block's free agents: valued players on no roster, to every team_dist and live_dist."""
        from unittest import mock
        league = {"settings": {"playoff_teams": 6, "playoff_week_start": 15, "league_average_match": 1},
                  "roster_positions": ["QB", "BN"]}
        rosters, values, sp = [], {}, {}
        for t in range(1, 5):
            values[f"q{t}"] = {"healthy": 15.0, "p_play": 1.0}
            sp[f"q{t}"] = {"position": "QB", "team": "KC"}
            rosters.append({"roster_id": t, "players": [f"q{t}"]})
        values["fa"] = {"healthy": 11.0, "p_play": 1.0}
        sp["fa"] = {"position": "QB", "team": "NYG"}
        mw = {w: [{"roster_id": a, "matchup_id": 1, "points": 100.0} for a in (1, 2)]
              + [{"roster_id": a, "matchup_id": 2, "points": 100.0} for a in (3, 4)] for w in range(1, 15)}
        seen = []
        real = LS.team_dist

        def spy(*a, **k):
            seen.append({p["id"] for p in k.get("free_agents") or ()})
            return real(*a, **k)
        with mock.patch.object(LS, "team_dist", spy):
            self.assertIsNotNone(LS.league_block(league, mw, values, sp, {}, 12, 1, rosters, params=P, n=50))
        self.assertTrue(seen)
        self.assertTrue(all(s == {"fa"} for s in seen), seen[:2])


if __name__ == "__main__":
    unittest.main()
