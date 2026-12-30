"""The wide prediction ledger (scripts/ledger_wide.py, ledger.update's "league" and "matchups", grade_ledger's
wide rows and the Monday-night grading fix). Offline, synthetic boards.
    python -m unittest tests.test_ledger_wide -v
"""
import json
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import grade_ledger as GL  # noqa: E402
import ledger  # noqa: E402
import ledger_wide as LW  # noqa: E402


sys.path.insert(0, str(Path(__file__).resolve().parent))  # tests/assets_skip.py
from assets_skip import needs_assets  # noqa: E402  (private assets: skip with the reason when absent)


def at(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


NOW = "2026-12-16T10:00:00Z"            # Wednesday of Week 15
SUN = "2026-12-20T18:00:00Z"
MON = "2026-12-22T01:15:00Z"
THU = "2026-12-18T01:15:00Z"            # first lock
SCORING = {"rec": 1.0, "rec_yd": 0.1, "rush_yd": 0.1, "pass_yd": 0.04}

ROSTERS = [{"roster_id": 1, "players": ["o1", "o2"], "reserve": []},
           {"roster_id": 2, "players": ["r1", "r2"], "reserve": ["r3"]},
           {"roster_id": 3, "players": ["t1", "KC"], "taxi": ["t2"]}]
PLAYERS = {pid: {"full_name": f"Player {pid}", "position": pos, "team": team}
           for pid, pos, team in [("o1", "WR", "DET"), ("o2", "RB", "CHI"), ("r1", "WR", "DET"), ("r2", "TE", "CHI"),
                                  ("r3", "RB", "DET"), ("t1", "QB", "CHI"), ("t2", "WR", "DET"),
                                  ("f1", "WR", "DET"), ("f2", "RB", "CHI"), ("f3", "WR", "CHI"), ("f9", "WR", "DET"),
                                  ("mnf", "WR", "NYJ"), ("byeguy", "WR", "BUF")]}
PLAYERS["KC"] = {"position": "DEF", "team": "KC", "first_name": "Kansas City", "last_name": "Chiefs"}


def value(h, sleeper=9.0, p_play=1.0, rank=False):
    f = [{"factor": "implied", "label": "Team implied points", "value": 24.5, "points": 0.8}]
    if rank:
        f.insert(0, {"factor": "ecr_wk_inv", "label": "Expert rank this week (1/rank)", "value": 0.0833, "points": 1.4})
    return {"healthy": h, "value": round(h * p_play, 2), "mean": h + 0.4, "p_play": p_play, "own": h,
            "sleeper": sleeper, "factors": f, "intercept": 3.0, "fit": "mean_shift"}


def values():
    v = {pid: value(10.0 + i) for i, pid in enumerate(["o1", "o2", "r1", "r2", "r3", "t1", "t2", "f1", "f2", "f3",
                                                       "f9", "mnf", "byeguy", "KC"])}
    v["r1"] = value(12.0, rank=True)
    v["f2"] = value(7.0, sleeper=None)
    return v


GAMES = {("DET", 15): {"opp": "CHI", "kickoff": at(SUN)}, ("CHI", 15): {"opp": "DET", "kickoff": at(SUN)},
         ("NYJ", 15): {"opp": "MIA", "kickoff": at(MON)}, ("MIA", 15): {"opp": "NYJ", "kickoff": at(MON)},
         ("KC", 15): {"opp": "DEN", "kickoff": at(THU)}, ("DEN", 15): {"opp": "KC", "kickoff": at(THU)}}


def ctx_inp(now=NOW, mv=None):
    ctx = SimpleNamespace(matrix_values=mv if mv is not None else values(), cur=SimpleNamespace(games=GAMES))
    inp = SimpleNamespace(season=2026, week=15, now=at(now), sleeper_players=PLAYERS,
                          league={"scoring_settings": SCORING}, rosters=ROSTERS, waiver=None, roster_id=1)
    return ctx, inp


def owner_board(generated=NOW, waivers=None, matchup=None):
    return {"season": 2026, "week": 15, "generated_at": generated, "first_lock_utc": THU,
            "team": {"roster_id": 1},
            "model": {"matrix": {"own_switch": {"WR": True, "RB": True, "TE": True, "QB": True, "DEF": True}}},
            "players": [{"id": "o1", "name": "Player o1", "pos": "WR", "team": "DET", "kickoff_utc": SUN, "exp_pts": 10.0},
                        {"id": "o2", "name": "Player o2", "pos": "RB", "team": "CHI", "kickoff_utc": SUN, "exp_pts": 11.0}],
            "lineup": [], "late_swap": [], "waivers": waivers or {}, "matchup": matchup or {}}


WAIVERS = {"targets": [{"player_id": "f1"}], "spikes": [{"player_id": "f2"}], "second_look": [],
           "defense": {"stream": [{"player_id": "KC"}]},
           "fa_check": [{"name": "Player f3", "pos": "WR", "ours_listed": False}]}


def collect(now=NOW, board=None, mv=None, store=None, prior=()):
    ctx, inp = ctx_inp(now, mv)
    return LW.Collector(ctx, inp, board or owner_board(now, WAIVERS), prior_ids=prior, store=store)


class Freeze(unittest.TestCase):
    @needs_assets("data/sim_params.json", "data/range_params.json")
    def test_every_teams_rostered_players_are_frozen(self):
        """All 12 teams' (here 3) rostered players, reserve and taxi included, with their roster id."""
        w = collect()
        for pid, rid in [("r1", 2), ("r2", 2), ("r3", 2), ("t1", 3), ("t2", 3), ("o1", 1)]:
            self.assertEqual(w.rows[pid]["roster"], rid, pid)
        with tempfile.TemporaryDirectory() as d:
            rec = ledger.update(owner_board(), Path(d), now=at(NOW), wide=w.doc())
        self.assertEqual(sorted(rec["players"]), ["o1", "o2"])          # the owner's board: unchanged meaning
        self.assertTrue({"r1", "r2", "r3", "t1", "t2"} <= set(rec["league"]))
        self.assertNotIn("o1", rec["league"])
        e = rec["league"]["r2"]
        for k in ("exp_pts", "healthy_pts", "own_pts", "mean_pts", "p_play", "sleeper_pts", "matrix", "own_model",
                  "published_at", "kickoff_utc", "first"):
            self.assertIn(k, e, k)
        self.assertEqual(sorted(e["range"]), ["p10", "p25", "p50", "p75", "p90"])
        self.assertEqual(e["own_model"], True)
        self.assertEqual(e["first"]["exp_pts"], e["exp_pts"])

    def test_shown_free_agents_are_frozen_and_others_not(self):
        """Targets, gambles, K/DEF streams and the FLEX check's rows (matched by name); an unshown free agent isn't."""
        w = collect()
        self.assertEqual(w.rows["f1"]["roster"], "fa")
        self.assertEqual(w.rows["f3"]["roster"], "fa")
        self.assertEqual(w.shown["f3"], ["fa_check"])
        self.assertEqual(w.rows["KC"]["roster"], 3)          # rostered DEF: a roster row, not a free agent
        self.assertNotIn("f9", w.rows)
        # another team's board shows f9: added by add_board
        w.add_board({"waivers": {"second_look": [{"player_id": "f9"}]}})
        self.assertEqual(w.rows["f9"]["roster"], "fa")
        self.assertEqual(w.doc()["shown"]["f9"], ["second_look"])

    def test_sleeper_line_kept_from_pregame_cache(self):
        """Sleeper's pre-kickoff line for every row: the served line, else the pregame cache's (served before kickoff)."""
        store = {"f2": {"stats": {"pts_ppr": 8.0, "rec": 3, "rec_yd": 40}, "as_of": "2026-12-15T10:00:00Z"}}
        w = collect(store=store)
        self.assertEqual(w.rows["f2"]["sleeper_pts"], 7.0)
        self.assertEqual(w.rows["f2"]["sleeper_src"], "pregame_cache")
        self.assertEqual(w.rows["f1"]["sleeper_pts"], 9.0)
        late = {"f2": {"stats": {"pts_ppr": 8.0, "rec": 3}, "as_of": "2026-12-20T19:00:00Z"}}   # after his kickoff
        self.assertIsNone(collect(store=late).rows["f2"]["sleeper_pts"])

    def test_rank_values_absent(self):
        w = collect()
        f = w.rows["r1"]["matrix"]["factors"]
        self.assertEqual([c.get("value") for c in f], [None, 24.5])
        self.assertEqual(f[0]["points"], 1.4)
        with tempfile.TemporaryDirectory() as d:
            ledger.update(owner_board(), Path(d), now=at(NOW), wide=w.doc())
            text = (Path(d) / "2026" / "week_15.json").read_text()
        self.assertNotIn("0.0833", text)
        self.assertNotIn("Expert rank", text)

    def test_point_in_time_no_row_after_kickoff(self):
        """A team that has kicked off gets no row; the ledger keeps the last pre-kickoff entry, frozen."""
        with tempfile.TemporaryDirectory() as d:
            ledger.update(owner_board(), Path(d), now=at(NOW), wide=collect().doc())
            mv = values()
            mv["t1"] = value(99.0)
            mv["mnf"] = value(55.0)
            after = "2026-12-20T20:00:00Z"                       # Sunday's games under way, MNF not yet
            w = collect(now=after, mv=mv, prior=["mnf"])
            self.assertNotIn("t1", w.rows)
            self.assertEqual(w.rows["mnf"]["healthy_pts"], 55.0)
            rec = ledger.update(owner_board(after), Path(d), now=at(after), wide=w.doc())
            self.assertEqual(rec["league"]["t1"]["healthy_pts"], 15.0)
            self.assertTrue(rec["league"]["t1"]["frozen"])
            # a row whose kickoff has passed by the ledger step is never written
            stale = collect(now=NOW, mv=mv).doc()
            rec = ledger.update(owner_board(after), Path(d), now=at(after), wide=stale)
            self.assertEqual(rec["league"]["t1"]["healthy_pts"], 15.0)

    def test_first_and_last_pre_kickoff_versions(self):
        with tempfile.TemporaryDirectory() as d:
            ledger.update(owner_board(), Path(d), now=at(NOW), wide=collect().doc())
            mv = values()
            mv["r2"] = value(20.0)
            later = "2026-12-19T10:00:00Z"
            rec = ledger.update(owner_board(later), Path(d), now=at(later), wide=collect(now=later, mv=mv).doc())
        e = rec["league"]["r2"]
        self.assertEqual((e["first"]["healthy_pts"], e["healthy_pts"]), (13.0, 20.0))
        self.assertEqual(e["first"]["published_at"], NOW)
        self.assertEqual(rec["players"]["o1"]["first"]["published_at"], NOW)
        self.assertEqual(rec["players"]["o1"]["published_at"], later)

    def test_other_boards_start_sit_calls_carry_until_rebuilt(self):
        w = collect()
        w.add_board({"team": {"roster_id": 2}, "players": [{"id": "r1", "suggested": "start", "slot": "WR"},
                                                           {"id": "t1", "suggested": "start", "slot": "QB"}]})
        self.assertEqual(w.rows["r1"]["suggested"], "start")
        self.assertNotIn("suggested", w.rows["t1"])        # roster 3's player: not roster 2's call
        with tempfile.TemporaryDirectory() as d:
            ledger.update(owner_board(), Path(d), now=at(NOW), wide=w.doc())
            later = "2026-12-17T16:10:00Z"                    # a build without the other boards
            rec = ledger.update(owner_board(later), Path(d), now=at(later), wide=collect(now=later).doc())
        e = rec["league"]["r1"]
        self.assertEqual((e["suggested"], e["suggested_at"], e["published_at"]), ("start", NOW, later))

    def test_owner_entry_gets_the_pregame_sleeper_line(self):
        mv = values()
        mv["o2"] = value(11.0, sleeper=None)
        store = {"o2": {"stats": {"pts_ppr": 8.0, "rec": 6}, "as_of": "2026-12-15T10:00:00Z"}}
        with tempfile.TemporaryDirectory() as d:
            rec = ledger.update(owner_board(), Path(d), now=at(NOW), wide=collect(mv=mv, store=store).doc())
        self.assertEqual(rec["players"]["o2"]["sleeper_pts"], 6.0)
        self.assertEqual(rec["players"]["o2"]["sleeper_src"], "pregame_cache")

    def test_role_inputs_recorded(self):
        mv = values()
        mv["r2"].update(status="Questionable", practice="Limited", depth_rank=2)
        e = collect(mv=mv).rows["r2"]
        self.assertEqual((e["status"], e["practice"], e["depth_rank"]), ("Questionable", "Limited", 2))

    def test_bye_and_unvalued_players_get_no_row(self):
        w = collect()
        self.assertNotIn("byeguy", w.rows)     # BUF has no game
        mv = values()
        del mv["r3"]
        self.assertNotIn("r3", collect(mv=mv).rows)

    def test_pregame_entries_include_league_rows(self):
        """Other teams' boards show a locked player's pre-kickoff entry from the wide rows."""
        with tempfile.TemporaryDirectory() as d:
            ledger.update(owner_board(), Path(d), now=at(NOW), wide=collect().doc())
            pre = ledger.pregame_entries(d, 2026, 15)
        self.assertIn("r1", pre)
        self.assertIn("o1", pre)


class Matchups(unittest.TestCase):
    def lineups(self):
        def p(i, team, opp, proj):
            return {"id": i, "pos": "WR", "team": team, "opp": opp, "proj": proj, "p_play": 1.0}
        return [[p("a1", "DET", "CHI", 15)], [p("b1", "CHI", "DET", 12)], [p("c1", "NYJ", "MIA", 20)],
                [p("d1", "MIA", "NYJ", 8)]]

    @needs_assets("data/sim_params.json", "data/range_params.json")
    def test_every_game_from_the_same_draws(self):
        import sim
        lu = self.lineups()
        base = sim.simulate_matchup(lu[0], lu[1], lu, n=4000, seed=7)
        res = sim.simulate_matchup(lu[0], lu[1], lu, n=4000, seed=7, league_ids=[1, 2, 3, 4], pairs=[(1, 2), (3, 4)])
        self.assertEqual({k: v for k, v in res.items() if k != "league_games"}, base)   # owner's numbers unchanged
        g = {(x["a"], x["b"]): x for x in res["league_games"]}
        self.assertEqual(g[(1, 2)]["a_win_prob"], res["win_prob"])
        self.assertEqual(g[(1, 2)]["a_beat_median_prob"], res["beat_median_prob"])
        self.assertGreater(g[(3, 4)]["a_win_prob"], 0.6)

    def test_matchup_block_lists_every_game(self):
        """matchup_block gives all the week's games (Sleeper matchup_id), the owner's equal to its own odds."""
        import sim
        sys.path.insert(0, str(ROOT))
        from tests.test_sim import PARAMS
        P = dict(PARAMS, corr={})
        board = {"team": {"roster_id": 1}, "lineup": [{"slot": "WR", "player_id": "m1"}],
                 "players": [{"id": "m1", "pos": "WR", "team": "DET", "opp": "CHI", "exp_pts": 14.0,
                              "healthy_pts": 14.0, "p_play": 1.0, "injury": {"status": None}, "kickoff_utc": SUN}]}
        sp = {f"x{i}": {"position": "WR", "team": t} for i, t in enumerate(["CHI", "NYJ", "MIA", "KC", "DEN"])}
        vals = {pid: {"healthy": 10.0 + i, "p_play": 1.0} for i, pid in enumerate(sp)}
        mu = [{"roster_id": 1, "matchup_id": 1, "starters": ["m1"], "players": ["m1"]},
              {"roster_id": 2, "matchup_id": 1, "starters": ["x0"], "players": ["x0"]},
              {"roster_id": 3, "matchup_id": 2, "starters": ["x1"], "players": ["x1"]},
              {"roster_id": 4, "matchup_id": 2, "starters": ["x2"], "players": ["x2"]},
              {"roster_id": 5, "matchup_id": None, "starters": ["x3"], "players": ["x3"]},   # eliminated: no game
              {"roster_id": 6, "matchup_id": None, "starters": ["x4"], "players": ["x4"]}]
        res = sim.matchup_block(board, mu, vals, sp, params=P, n=4000)
        games = {(g["a"], g["b"]): g for g in res["league_games"]}
        self.assertEqual(sorted(games), [(1, 2), (3, 4)])
        self.assertEqual(games[(1, 2)]["a_win_prob"], res["win_prob"])

    def test_no_league_games_from_sleepers_playoff_placeholders(self):
        """Playoff weeks: Sleeper's matchup_ids are regular-schedule placeholders until it processes the
        bracket, so no game is recorded from them; the week before still lists every game."""
        import sim
        from tests.test_sim import PARAMS
        P = dict(PARAMS, corr={})
        sp = {f"x{i}": {"position": "WR", "team": t} for i, t in enumerate(["CHI", "NYJ", "MIA"])}
        vals = {pid: {"healthy": 10.0 + i, "p_play": 1.0} for i, pid in enumerate(sp)}
        mu = [{"roster_id": 1, "matchup_id": 1, "starters": ["m1"], "players": ["m1"]},
              {"roster_id": 2, "matchup_id": 1, "starters": ["x0"], "players": ["x0"]},
              {"roster_id": 3, "matchup_id": 2, "starters": ["x1"], "players": ["x1"]},
              {"roster_id": 4, "matchup_id": 2, "starters": ["x2"], "players": ["x2"]}]
        league = {"settings": {"playoff_week_start": 15}}

        def block(week):
            board = {"week": week, "team": {"roster_id": 1}, "lineup": [{"slot": "WR", "player_id": "m1"}],
                     "players": [{"id": "m1", "pos": "WR", "team": "DET", "opp": "CHI", "exp_pts": 14.0,
                                  "healthy_pts": 14.0, "p_play": 1.0, "injury": {"status": None},
                                  "kickoff_utc": SUN}]}
            return sim.matchup_block(board, mu, vals, sp, params=P, n=2000, league=league)
        self.assertEqual(len(block(14)["league_games"]), 2)
        res = block(15)
        self.assertNotIn("league_games", res)
        self.assertIsNotNone(res["win_prob"])      # the owner's own odds are still given

    def test_matchup_odds_frozen_at_first_lock(self):
        mb = lambda p: {"win_prob": p, "league_games": [{"a": 1, "b": 2, "a_win_prob": p}]}  # noqa: E731
        with tempfile.TemporaryDirectory() as d:
            ledger.update(owner_board(matchup=mb(0.4)), Path(d), now=at(NOW))
            wed = "2026-12-17T10:00:00Z"
            ledger.update(owner_board(wed, matchup=mb(0.45)), Path(d), now=at(wed))
            fri = "2026-12-19T10:00:00Z"                         # after the first lock
            rec = ledger.update(owner_board(fri, matchup=mb(0.9)), Path(d), now=at(fri))
        m = rec["matchups"]
        self.assertTrue(m["frozen"])
        self.assertEqual(m["first"]["league_games"][0]["a_win_prob"], 0.4)
        self.assertEqual(m["last"]["league_games"][0]["a_win_prob"], 0.45)
        with tempfile.TemporaryDirectory() as d:                 # first seen after the lock: nothing recorded
            rec = ledger.update(owner_board("2026-12-19T10:00:00Z", matchup=mb(0.9)), Path(d),
                                now=at("2026-12-19T10:00:00Z"))
        self.assertNotIn("matchups", rec)

    def test_matchup_calibration_rows(self):
        rec = {"matchups": {"last": {"league_games": [
            {"a": 1, "b": 2, "a_win_prob": 0.7, "a_beat_median_prob": 0.6, "b_beat_median_prob": 0.4},
            {"a": 3, "b": 4, "a_win_prob": 0.2, "a_beat_median_prob": 0.3, "b_beat_median_prob": 0.7}]}}}
        mu = [{"roster_id": 1, "points": 120}, {"roster_id": 2, "points": 100},
              {"roster_id": 3, "points": 90}, {"roster_id": 4, "points": 130}]
        rows = GL.matchup_rows(15, rec, mu)
        self.assertEqual([r["won"] for r in rows], [1.0, 0.0])
        cal = GL.matchup_calibration(rows)
        self.assertEqual(cal["games"], 2)
        self.assertAlmostEqual(cal["brier_win"], (0.3 ** 2 + 0.2 ** 2) / 2, places=4)
        self.assertEqual(cal["median_n"], 4)


class Grading(unittest.TestCase):
    def rec(self):
        e = lambda pub, ko, frozen=False: {"name": "X", "pos": "WR", "team": "NYJ", "opp": "MIA",  # noqa: E731
                                          "kickoff_utc": ko, "exp_pts": 10.0, "published_at": pub, "frozen": frozen}
        return {"season": 2026, "week": 15, "owner_roster_id": 1,
                "builds": ["2026-12-19T04:10:00Z", "2026-12-21T16:10:00Z"], "last_build": "2026-12-21T16:10:00Z",
                "players": {"stay": e("2026-12-21T16:10:00Z", MON),         # MNF, no build after Monday 16:10
                            "gone": e("2026-12-19T04:10:00Z", MON),         # left before the Monday build
                            "sun": e("2026-12-19T04:10:00Z", SUN, True)}}

    def test_monday_night_without_a_later_build_is_not_dropped(self):
        stats = {"stay": {"gp": 1, "rec": 5}, "gone": {"gp": 1, "rec": 2}, "sun": {"gp": 1, "rec": 1}}
        rows, pending = GL.player_rows(2026, 15, self.rec(), stats, {"rec": 1.0}, at("2026-12-23T12:00:00Z"))
        left = {r["id"]: r["left_roster"] for r in rows}
        self.assertEqual(left, {"stay": False, "gone": True, "sun": False})

    def test_old_record_without_builds(self):
        rec = self.rec()
        del rec["builds"]
        self.assertFalse(GL.left_before_kickoff(rec, rec["players"]["stay"]))
        rec["last_build"] = "2026-12-23T04:10:00Z"           # a build after his kickoff that lacked him: left
        self.assertTrue(GL.left_before_kickoff(rec, rec["players"]["stay"]))

    def test_wide_rows_by_roster_group(self):
        with tempfile.TemporaryDirectory() as d:
            rec = ledger.update(owner_board(), Path(d), now=at(NOW), wide=collect().doc())
        stats = {pid: {"gp": 1, "rec": 4} for pid in PLAYERS}
        rows, pending = GL.wide_rows(2026, 15, rec, stats, {"rec": 1.0}, at("2026-12-23T12:00:00Z"))
        groups = {r["id"]: r["group"] for r in rows}
        self.assertEqual(groups["o1"], "owner")
        self.assertEqual(groups["r1"], "other")
        self.assertEqual(groups["f1"], "fa")
        g = GL.grade_wide(rows)
        self.assertEqual(set(g["groups"]), {"owner", "other", "fa"})
        self.assertEqual(g["all"]["n"], len(rows))
        # the owner-only rows are still the owner's board alone
        own, _ = GL.player_rows(2026, 15, rec, stats, {"rec": 1.0}, at("2026-12-23T12:00:00Z"))
        self.assertEqual(sorted(r["id"] for r in own), ["o1", "o2"])


class BuildOrder(unittest.TestCase):
    def test_owner_first_and_failure_isolation(self):
        """The owner's board is written before the wide rows are collected; a collector or other-team ledger
        failure never fails the build."""
        import build_board as BB
        import fixtures
        import league_boards as LB
        seen = {}

        class Boom:
            def __init__(self, ctx, inp, board, **kw):
                seen["owner_written"] = (self.out).exists()
                raise RuntimeError("collector boom")

        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "board.json"
            Boom.out = out
            (Path(d) / LW.LEDGER_WIDE).write_text("{}")          # a stale file from an earlier build is removed
            with mock.patch.object(BB, "gather", lambda **kw: fixtures.league_inputs()), \
                    mock.patch.object(LB, "STORE", Path(d) / "store"), \
                    mock.patch.object(LW, "Collector", Boom), \
                    mock.patch.object(sys, "argv", ["build_board.py", "--out", str(out), "--others-budget", "60"]), \
                    mock.patch("builtins.print"):
                BB.main()
            self.assertTrue(seen["owner_written"])
            self.assertTrue(out.exists())
            self.assertFalse((Path(d) / LW.LEDGER_WIDE).exists())
            idx = json.loads((Path(d) / "teams.json").read_text())
            self.assertTrue(all(t["board"] for t in idx["teams"]))

    def test_on_board_failure_keeps_the_team(self):
        import fixtures
        import league_boards as LB
        from model import Ctx
        inp = fixtures.league_inputs()
        with tempfile.TemporaryDirectory() as d:
            st = LB.build_others(inp, Ctx(inp), Path(d), 1, [], 50.0, store=None, build=lambda i, c: {"x": 1},
                                 log=lambda *_: None, on_board=lambda rid, b: 1 / 0)
        self.assertTrue(st[2]["built"])

    def test_wide_file_written_with_other_boards_free_agents(self):
        import build_board as BB
        import fixtures
        import league_boards as LB
        calls = []

        class Rec:
            def __init__(self, ctx, inp, board, **kw):
                self.added = []

            def add_board(self, b):
                calls.append("add")

            def write(self, path):
                calls.append("write")
                Path(path).write_text("{}")

            rows = {}

        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "board.json"
            with mock.patch.object(BB, "gather", lambda **kw: fixtures.league_inputs()), \
                    mock.patch.object(LB, "STORE", Path(d) / "store"), \
                    mock.patch.object(LW, "Collector", Rec), \
                    mock.patch.object(sys, "argv", ["build_board.py", "--out", str(out), "--others-budget", "60"]), \
                    mock.patch("builtins.print"):
                BB.main()
        self.assertEqual(calls, ["write", "add", "write"])     # owner's rows first, then the other team's

    def test_ledger_main_survives_a_broken_wide_file(self):
        with tempfile.TemporaryDirectory() as d:
            bp = Path(d) / "ledger_board.json"
            bp.write_text(json.dumps(owner_board()))
            (Path(d) / ledger.WIDE_FILE).write_text("{not json")
            with mock.patch.object(sys, "argv", ["ledger.py", "update", str(bp), str(Path(d) / "L")]), \
                    mock.patch("builtins.print"):
                ledger.main()
            rec = ledger.load(Path(d) / "L", 2026, 15)
        self.assertEqual(sorted(rec["players"]), ["o1", "o2"])


if __name__ == "__main__":
    unittest.main()


# ---- Derivation logging (ledger_wide "derive", ledger "derive" and signals "lines";
#      reports/derivation_protocol.md section 6) ----
DERIVE_PER_BOARD_MAX = 6000      # bytes of one board's tables at the worst week count (Week 2: 16 weeks left)
DERIVE_BUILD_MAX = 12 * DERIVE_PER_BOARD_MAX


def kdef_row(pid, ros, my_ros, weeks=(15, 16, 17)):
    return {"player_id": pid, "name": pid, "team": pid, "this_week": 7.123, "ros": ros, "my_ros": my_ros,
            "ros_from_week": weeks[0], "playoff_avg": 6.456, "sleeper_pts": 99.9,
            "importance": {"p_start": {w: 0.4 for w in weeks}, "value_dollars": 3.0}}


def derive_board(rid=1, weeks=(15, 16, 17), n_rows=1):
    wv = {"league": [{"roster_id": i, "team": f"T{i}", "faab_left": 250 - 10 * i, "me": i == rid} for i in range(1, 13)],
          "targets": [{"player_id": f"f{i}", "importance": {"p_start": {w: (0.0 if w == weeks[0] else 0.6667)
                                                                        for w in weeks}}} for i in range(1, n_rows + 1)],
          "second_look": [{"player_id": "f9", "importance": {"p_start": {w: 0.25 for w in weeks}}}],
          "kicker": {"mine": {"id": "k1", "name": "K One", "this_week": 8.04, "ros": 7.5, "playoff_avg": 7.9},
                     "stream": [kdef_row("k9", 7.9, 7.5, weeks)], "pivot": [kdef_row("k8", 8.4, 7.5, weeks)]},
          "defense": {"mine": None, "stream": [], "pivot": [kdef_row("KC", 9.1, 6.0, weeks)]}}
    b = owner_board(waivers=wv)
    b["team"] = {"roster_id": rid}
    b["players"] = b["players"] + [{"id": "KC", "name": "KC", "pos": "DEF", "team": "KC", "kickoff_utc": THU,
                                    "ros": {"value": 8.0, "weekly": {"16": 8.123, "15": 7.987, "17": 0}}}]
    b["matchup"] = {"win_prob": 0.55, "my_mean": 110.0, "their_mean": 105.0, "my_sd": 20.0, "their_sd": 20.0}
    b["league_odds"] = {"playoff_week_start": 15,
                        "teams": [{"me": True, "roster_id": rid, "title_prob": 0.12,
                                   "week_goal": {"15": {"title": 0.6, "last": 0.0}, "16": {"title": 0.3, "last": 0.1}}}],
                        "swing": [], "playoff_swing": [{"week": 15, "p_play": 1.0, "win_prob": 0.55,
                                                        "title_if_win": 0.2, "title_if_lose": 0.0,
                                                        "last_if_win": 0.0, "last_if_lose": 0.0}]}
    return b


class Derive(unittest.TestCase):
    def test_tables_on_the_wide_doc(self):
        """Every team's FAAB left, the K/DEF rows' ros beside my_ros, p_start by week, the stake table."""
        b = derive_board()
        d = collect(board=b).doc()["derive"]
        self.assertEqual(len(d["faab"]), 12)
        self.assertEqual(d["faab"]["3"], 220)
        t = d["teams"]["1"]
        self.assertEqual(t["kdef"]["K"]["rows"]["k8"], [7.12, 8.4, 7.5, 15, 6.46])
        self.assertEqual(t["kdef"]["K"]["mine"], ["k1", 8.04, 7.5, 7.9])
        self.assertEqual(t["kdef"]["DEF"]["rows"]["KC"][1:3], [9.1, 6.0])
        self.assertEqual(t["p_start"]["f1"], [16, 0.67, 0.67])          # from his first week above 0, 2 dp
        self.assertEqual(t["p_start"]["k9"], [15, 0.4, 0.4, 0.4])
        wk15 = dict(zip(d["stake_keys"], t["stakes"]["weeks"]["15"]))
        self.assertIsNone(wk15["median"])                                    # a playoff week: no median game
        self.assertGreater(wk15["title"], 0)
        self.assertEqual(len(t["stakes"]["weeks"]["15"]), len(LW.STAKE_KEYS))
        import stakes
        want = stakes.bracket_week_shares(b["league_odds"]["teams"][0]["week_goal"])
        self.assertEqual(t["stakes"]["shares"], {str(k): round(v, 4) for k, v in want.items()})
        self.assertEqual(t["stakes"]["shares"]["15"], 0.6)
        # another team's board adds its own tables; the FAAB read stays the first board's
        other = derive_board(rid=2)
        other["waivers"]["league"][0]["faab_left"] = 1
        w = collect(board=b)
        w.add_board(other)
        d = w.doc()["derive"]
        self.assertEqual(sorted(d["teams"]), ["1", "2"])
        self.assertEqual(d["faab"]["1"], 240)

    def test_rostered_kdef_priced_weeks(self):
        w = collect(board=derive_board())
        self.assertEqual(w.rows["KC"]["ros_wk"], {"15": 7.99, "16": 8.12, "17": 0.0})
        self.assertNotIn("ros_wk", w.rows["r1"])

    def test_never_on_the_published_board(self):
        """The collector leaves the board as it was; the published board carries none of the derive fields."""
        import copy
        import display
        b = derive_board()
        before = copy.deepcopy(b)
        collect(board=b).doc()
        self.assertEqual(b, before)
        text = json.dumps(display.public_board(b))
        for k in ('"derive"', '"ros_wk"', '"lines"', '"stakes"', '"my_ros": 7.5, "ros_from_week": 15, "x"'):
            self.assertNotIn(k, text)

    def test_ledger_keeps_changes_only(self):
        b = derive_board()
        with tempfile.TemporaryDirectory() as d:
            rec = ledger.update(b, Path(d), now=at(NOW), wide=collect(board=b).doc())
            self.assertEqual(rec["derive"]["faab"][0][0], NOW)
            self.assertEqual(rec["derive"]["teams"]["1"][0][1]["kdef"]["K"]["mine"][0], "k1")
            self.assertEqual(rec["players"]["KC"]["ros_wk"]["16"], 8.12)       # the owner's K/DEF entry too
            later = "2026-12-16T16:00:00Z"
            b2 = dict(b, generated_at=later)
            ledger.update(b2, Path(d), now=at(later), wide=collect(now=later, board=b2).doc())   # unchanged
            b3 = copy_with_faab(b2, "2026-12-17T04:00:00Z", 5)
            rec = ledger.update(b3, Path(d), now=at("2026-12-17T04:00:00Z"),
                                wide=collect(now="2026-12-17T04:00:00Z", board=b3).doc())
            self.assertEqual([x[0] for x in rec["derive"]["faab"]], [NOW, "2026-12-17T04:00:00Z"])
            self.assertEqual(len(rec["derive"]["teams"]["1"]), 1)

    def test_lookahead_lines_and_signals(self):
        games = {("DET", 15): {"home": True, "spread": -3.04, "total": 44.5, "kickoff": at(SUN)},
                 ("CHI", 15): {"home": False, "spread": 3.04, "total": 44.5, "kickoff": at(SUN)},
                 ("KC", 15): {"home": True, "spread": 7.0, "total": 47.0, "kickoff": at(THU)},
                 ("NYJ", 16): {"home": True, "spread": None, "total": None, "kickoff": at(MON)},
                 ("MIA", 14): {"home": True, "spread": 1.0, "total": 40.0, "kickoff": at(THU)}}
        ln = LW.lookahead_lines(games, 15, at("2026-12-19T00:00:00Z"))       # KC kicked off; NYJ no line
        self.assertEqual(ln, {"15|DET": [-3.0, 44.5]})
        with tempfile.TemporaryDirectory() as d:
            sig = {"season": 2026, "week": 15, "lines": ln, "lines_at": NOW}
            ledger.update_signals(sig, Path(d), now=at(NOW))
            ledger.update_signals(dict(sig, lines_at="2026-12-17T04:00:00Z"), Path(d), now=at(NOW))     # unchanged
            rec = ledger.update_signals(dict(sig, lines={"15|DET": [-3.5, 44.5]}, lines_at="2026-12-18T04:00:00Z"),
                                        Path(d), now=at(NOW))
        self.assertEqual(rec["lines"]["15|DET"], [[NOW, -3.0, 44.5], ["2026-12-18T04:00:00Z", -3.5, 44.5]])

    def test_size_stays_within_bound(self):
        """Twelve full boards at the worst week count (16 weeks left, 10 targets, 12 second looks, 10 K/DEF rows)."""
        weeks = tuple(range(2, 18))
        boards = []
        for rid in range(1, 13):
            b = derive_board(rid, weeks, n_rows=10)
            b["waivers"]["second_look"] = [{"player_id": f"s{i}", "importance": {"p_start": {w: 0.333 for w in weeks}}}
                                           for i in range(12)]
            for key in ("kicker", "defense"):
                blk = b["waivers"][key]
                blk["stream"] = [kdef_row(f"{key}{i}", 7.0, 6.0, weeks) for i in range(5)]
                blk["pivot"] = [kdef_row(f"{key}p{i}", 7.0, 6.0, weeks) for i in range(5)]
            b["league_odds"]["swing"] = [{"week": w, "win_prob": 0.5, "playoff_if_win": 0.6, "playoff_if_lose": 0.4,
                                          "title_if_win": 0.1, "title_if_lose": 0.05, "last_if_win": 0.0,
                                          "last_if_lose": 0.1} for w in range(2, 15)]
            boards.append(b)
        w = collect(board=boards[0])
        for b in boards[1:]:
            w.add_board(b)
        d = w.doc()["derive"]
        per = max(len(json.dumps(t, separators=(",", ":"))) for t in d["teams"].values())
        self.assertLessEqual(per, DERIVE_PER_BOARD_MAX)
        self.assertLessEqual(len(json.dumps(d, separators=(",", ":"))), DERIVE_BUILD_MAX)


def ms(iso):
    return int(at(iso).timestamp() * 1000)


RUN = "2026-12-17T15:00:00Z"     # the 07:00 Pacific run
TX = [{"type": "waiver", "status": "complete", "leg": 15, "status_updated": ms("2026-12-17T15:00:02Z"),
       "roster_ids": [2], "adds": {"f1": 2}, "settings": {"waiver_bid": 9}},
      {"type": "waiver", "status": "failed", "leg": 15, "status_updated": ms("2026-12-17T15:00:01Z"),
       "roster_ids": [1], "adds": {"f1": 1}, "settings": {"waiver_bid": 3}},
      {"type": "waiver", "status": "failed", "leg": 15, "status_updated": ms("2026-12-17T15:00:01Z"),
       "roster_ids": [3], "adds": {"f1": 3}, "settings": {"waiver_bid": 5}},
      {"type": "waiver", "status": "complete", "leg": 15, "status_updated": ms("2026-12-17T15:00:03Z"),
       "roster_ids": [1], "adds": {"k8": 1}, "settings": {"waiver_bid": 1}},
      {"type": "waiver", "status": "complete", "leg": 15, "status_updated": ms("2026-12-17T15:00:03Z"),
       "roster_ids": [4], "adds": {"zz": 4}, "settings": {"waiver_bid": 40}},          # nobody's plan: not read
      {"type": "free_agent", "status": "complete", "leg": 15, "roster_ids": [5], "adds": {"f9": 5}},
      {"type": "waiver", "status": "complete", "leg": 12, "status_updated": ms("2026-11-26T15:00:00Z"),
       "roster_ids": [6], "adds": {"f1": 6}, "settings": {"waiver_bid": 2}}]           # before last week


def plan_board():
    b = derive_board()
    b["waivers"]["plan"] = {"steps": [
        {"kind": "claim", "add": {"id": "f1", "pos": "WR"}, "bid": 3, "likely": 4.0, "fallback_of": None,
         "importance": {"class": "starter now"}, "pq": 2},
        {"kind": "claim", "add": {"id": "k8", "pos": "K"}, "bid": 1, "likely": 1.0, "fallback_of": None},
        {"kind": "now", "add": {"id": "KC", "pos": "DEF"}, "bid": None}]}
    b["waivers"]["targets"][0]["bid"] = {"suggested": 3, "pq": 2}
    return b


class ClaimLog(unittest.TestCase):
    def collect_tx(self, tx=TX, prior=()):
        ctx, inp = ctx_inp()
        inp.waiver = {"transactions": tx}
        return LW.Collector(ctx, inp, plan_board(), prior_claims=prior)

    def test_plan_claims_logged(self):
        """Each claim the owner's plan makes: bid, class, the market's pq mark where present; a free add isn't one."""
        c = self.collect_tx().doc()["derive"]["claims"]
        self.assertEqual([x["id"] for x in c], ["f1", "k8"])
        self.assertEqual((c[0]["bid"], c[0]["class"], c[0]["pq"], c[0]["likely"]), (3, "starter now", 2, 4.0))
        self.assertEqual((c[1]["class"], c[1]["pq"]), (None, None))

    def test_run_results_from_transactions(self):
        """Lost to a $9 bid, best losing bid $5; a K claim won; other players and old runs not read."""
        res = self.collect_tx().doc()["derive"]["results"]
        self.assertEqual(sorted(res), ["f1", "k8"])
        self.assertEqual(res["f1"], [[RUN, "lost", 3, 9, 5, 2, [5, 3]]])
        self.assertEqual(res["k8"], [[RUN, "won", 1, 1, None, 1, []]])
        # a player claimed earlier (the ledger's claims) keeps being read after the plan moves on
        tx = TX + [{"type": "waiver", "status": "complete", "leg": 15, "status_updated": ms("2026-12-18T15:00:00Z"),
                    "roster_ids": [7], "adds": {"old1": 7}, "settings": {"waiver_bid": 12}}]
        self.assertEqual(self.collect_tx(tx, prior=["old1"]).doc()["derive"]["results"]["old1"],
                         [["2026-12-18T15:00:00Z", None, None, 12, None, 7, []]])

    def test_ledger_keeps_claims_and_results_and_not_published(self):
        import display
        b = plan_board()
        with tempfile.TemporaryDirectory() as d:
            rec = ledger.update(b, Path(d), now=at(NOW), wide=self.collect_tx().doc())
            self.assertEqual(rec["derive"]["claims"][0][1][0]["id"], "f1")
            self.assertEqual(rec["derive"]["results"]["f1"][0][1], "lost")
            self.assertEqual(LW.prior_claims(d, 2026, 16), ["f1", "k8"])     # last week's claims, read next week
        text = json.dumps(display.public_board(b))
        for k in ('"results"', '"claims"', '"best_lose"'):
            self.assertNotIn(k, text)
        self.assertLessEqual(len(json.dumps(self.collect_tx().doc()["derive"]["claims"])), 1000)


def copy_with_faab(b, generated, left):
    import copy
    b = copy.deepcopy(b)
    b["generated_at"] = generated
    b["waivers"]["league"][1]["faab_left"] = left
    return b


# ---- Derivation logging, round 2 (reports/redo_r6_sweep.md section 9): block drops and every team's gain,
#      lineup reshapes, no-cover starters, adds and starters, realised points, the floor, trending adds, stashes ----
R2_ROSTERS = [{"roster_id": 1, "players": ["o1", "o2"], "reserve": []},
              {"roster_id": 2, "players": ["r1", "r2"], "reserve": ["r3"]},
              {"roster_id": 3, "players": ["t1", "KC"], "taxi": ["t2"]}]
R2_MATCHUPS = [{"roster_id": 1, "matchup_id": 1, "starters": ["o1", "o2", "0"], "players_points": {"o1": 21.5, "o2": 3.0}},
               {"roster_id": 2, "matchup_id": 1, "starters": ["r1"], "players_points": {"r1": 0.0, "r2": 7.1}},
               {"roster_id": 3, "matchup_id": None, "starters": ["t1"], "players_points": {"t1": 9.9}}]
R2_TX = [{"type": "free_agent", "status": "complete", "leg": 15, "status_updated": ms("2026-12-20T16:00:00Z"),
          "roster_ids": [2], "adds": {"f1": 2}, "drops": {"r2": 2}},
         {"type": "waiver", "status": "failed", "leg": 15, "status_updated": ms("2026-12-17T15:00:01Z"),
          "roster_ids": [3], "adds": {"f9": 3}, "settings": {"waiver_bid": 4}},
         {"type": "trade", "status": "complete", "leg": 15, "roster_ids": [1, 2], "adds": {"r1": 1}},
         {"type": "waiver", "status": "complete", "leg": 10, "roster_ids": [2], "adds": {"zz": 2}}]


def r2_board(rid=1):
    b = derive_board(rid)
    b["league"] = {"roster_positions": ["QB", "RB", "WR", "TE", "FLEX", "BN", "BN"]}
    b["waivers"]["drop_candidates"] = [{"player_id": "o1", "pos": "WR"}, {"player_id": "t1", "pos": "QB"}]
    b["waivers"]["plan"] = {"steps": [{"kind": "claim", "add": {"id": "f1"}, "drop": {"id": "o2"}, "bid": 2}]}
    b["waivers"]["derive_floor"] = {"WR": {"k": 4, "fl": [[15, 6.0], [16, 5.5]], "top": [["f1", 7.0, 6.9]]}}
    b["waivers"]["good_stashes"] = [{"id": "f2", "behind_id": "o2", "team": "CHI", "pos": "RB", "name": "Player f2"}]
    b["late_swap"] = [{"kind": "late_swap", "player_id": "o1", "no_cover": "no bench player fits his slot"},
                      {"kind": "auto_sub", "player_id": "o2"}]
    b["derive_log"] = {"reshapes": [[[["o2"], ["o1"], 1.25, 1], [["o2"], ["r9"], -0.4, 0]]], "bar": 0.5}
    return b


def r2_collect(now=NOW, board=None, tx=R2_TX, trending=None, by_team_week=None):
    ctx, inp = ctx_inp(now)
    inp.league = {"scoring_settings": SCORING, "roster_positions": ["QB", "RB", "WR", "TE", "FLEX", "BN", "BN"]}
    inp.rosters, inp.matchups = R2_ROSTERS, R2_MATCHUPS
    inp.waiver = {"transactions": tx}
    inp.signals = {"trending": trending if trending is not None else {"f1": 812, "f2": 0, "zz": 5}}
    gsis = {"o2": "G-o2", "f2": "G-f2", "r3": "G-r3"}
    ctx.cur.by_team_week = by_team_week if by_team_week is not None else {
        ("CHI", 14): [{"player_id": "G-f2", "position": "RB", "carries": 14, "targets": 3},
                      {"player_id": "G-x", "position": "RB", "carries": 2, "targets": 0},
                      {"player_id": "G-w", "position": "WR", "carries": 0, "targets": 30}]}
    ctx.cur.gsis_for = lambda sp: gsis.get(next((k for k, v in PLAYERS.items() if v is sp), None))
    return LW.Collector(ctx, inp, board or r2_board(), store=None)


class DeriveRound2(unittest.TestCase):
    def test_board_tables(self):
        d = r2_collect().doc()["derive"]
        t = d["teams"]["1"]
        self.assertEqual(t["drops"], ["o1", "o2", "t1"])                # candidates (QB too) and the plan's drop
        self.assertEqual(t["no_cover"], ["o1"])
        self.assertEqual(t["reshape"][0][0], [["o2"], ["o1"], 1.25, 1])
        self.assertEqual(d["floor"]["WR"]["k"], 4)

    def test_opponents_starters_adds(self):
        d = r2_collect().doc()["derive"]
        self.assertEqual(d["opp"], {"1": 2, "2": 1})                     # a bye (no matchup id) has none
        self.assertEqual(d["starters"], {"1": ["o1", "o2"], "2": ["r1"], "3": ["t1"]})
        # adds since last week's leg, waiver and free adds (won or lost), time order; trades and old legs left out
        self.assertEqual(d["adds"], [["f9", 3, "waiver", "failed", "2026-12-17T15:00:00Z", 4, 15],
                                     ["f1", 2, "free_agent", "complete", "2026-12-20T16:00:00Z", None, 15]])

    def test_block_gains_for_every_other_team(self):
        """Every board's drops against every team that doesn't hold him, nonzero only, QBs included."""
        d = r2_collect().doc()["derive"]
        g = d["gains"]
        self.assertNotIn("1", g.get("o1", {}))                            # his own team
        self.assertIn("2", g["o1"])                                       # team 2 has a FLEX to fill
        self.assertIn("t1", g)                                            # a QB is logged
        self.assertNotIn("3", g["t1"])
        self.assertTrue(all(v > 0 for row in g.values() for v in row.values()))

    def test_trending_for_shown_free_agents_only(self):
        d = r2_collect().doc()["derive"]
        self.assertEqual(d["trend"], {"f1": 800})              # 1 significant figure; f2 0 left out; zz not shown
        self.assertEqual([LW.trend_bucket(n) for n in (7, 99, 812, 950, 104_317)], [7, 90, 800, 900, 100_000])

    def test_stash_usage_check(self):
        d = r2_collect().doc()["derive"]
        # o2 (the lead) didn't appear in CHI's last game; the stash f2 led the RB usage
        self.assertEqual(d["stash"], {"f2": ["o2", 14, 0, "f2"]})

    def test_points_only_when_final_and_named(self):
        self.assertNotIn("points", r2_collect().doc()["derive"])         # Wednesday: nothing final
        late = "2026-12-21T00:00:00Z"                                     # DET/CHI final, MON not
        d = r2_collect(now=late).doc()["derive"]
        self.assertEqual(d["points"], {"o1": 21.5, "o2": 3.0, "r1": 0.0, "r2": 7.1, "t1": 9.9})
        with tempfile.TemporaryDirectory() as tmp:
            b = r2_board()
            ledger.update(b, Path(tmp), now=at(NOW), wide=r2_collect(board=b).doc())
            b2 = dict(b, generated_at=late)
            rec = ledger.update(b2, Path(tmp), now=at(late), wide=r2_collect(now=late, board=b2).doc())
        # kept only for players a reshape, a no-cover starter or a drop names (r2 and r1 aren't)
        self.assertEqual(rec["derive"]["points"], {"o1": 21.5, "o2": 3.0, "t1": 9.9})

    def test_changes_only_and_never_published(self):
        import display
        with tempfile.TemporaryDirectory() as tmp:
            b = r2_board()
            ledger.update(b, Path(tmp), now=at(NOW), wide=r2_collect(board=b).doc())
            later = "2026-12-16T16:00:00Z"
            b2 = dict(b, generated_at=later)
            rec = ledger.update(b2, Path(tmp), now=at(later), wide=r2_collect(now=later, board=b2).doc())
            for k in ledger.DERIVE_CHANGES:
                self.assertEqual(len(rec["derive"][k]), 1, k)             # unchanged: one copy each
            for k in ledger.DERIVE_KEYED:                                 # per player, one copy each
                self.assertTrue(rec["derive"][k] and all(len(c) == 1 for c in rec["derive"][k].values()), k)
            rec = ledger.update(b2, Path(tmp), now=at(later), wide=r2_collect(now=later, board=b2,
                                                                               trending={"f1": 870}).doc())
            self.assertEqual([x[1] for x in rec["derive"]["trend"]["f1"]], [800])   # same bucket: no copy
            rec = ledger.update(b2, Path(tmp), now=at(later), wide=r2_collect(now=later, board=b2,
                                                                               trending={"f1": 950}).doc())
            self.assertEqual([x[1] for x in rec["derive"]["trend"]["f1"]], [800, 900])
            rec = ledger.update(b2, Path(tmp), now=at(later), wide=r2_collect(now=later, board=b2,
                                                                               trending={"f1": 1200}).doc())
            self.assertEqual([x[1] for x in rec["derive"]["trend"]["f1"]], [800, 1000])   # same build: replaced
            last = "2026-12-16T17:00:00Z"
            rec = ledger.update(b2, Path(tmp), now=at(last), wide=r2_collect(now=last, board=dict(b, generated_at=last),
                                                                              trending={}).doc())
            self.assertEqual(rec["derive"]["trend"]["f1"][-1], [last, None])   # left the table: None once
        text = json.dumps(display.public_board(r2_board()))
        for k in ('"derive_log"', '"derive_floor"', '"reshapes"'):
            self.assertNotIn(k, text)

    def test_fails_softly(self):
        """A collector without matchups, transactions or usage history still writes the rest."""
        ctx, inp = ctx_inp()
        d = LW.Collector(ctx, inp, r2_board()).doc()["derive"]
        for k in ("opp", "starters", "adds", "points", "stash", "trend"):
            self.assertNotIn(k, d)
        self.assertIn("floor", d)

    def test_round2_size_stays_within_bound(self):
        """A full league: 12 boards, 3 rounds of 9 reshapes each, 5 drops each with a position and a value (so block
        gains are logged against 12 realistic rosters), 40 shown free agents trending, 60 adds, 200 final players, 6
        floors; one build within the per-build bound, and a week of 40 builds, values and trending adds moving every
        build, keeps block gains and trending adds modest (changes-only, per player)."""
        import random
        rng = random.Random(15)
        weeks = tuple(range(2, 18))
        base = {"QB": 17.0, "RB": 11.0, "WR": 11.0, "TE": 8.0}
        sps, vals, rosters = dict(PLAYERS), dict(values()), []
        for r in range(1, 13):
            ps = []
            for i, pos in enumerate(["QB"] * 2 + ["RB"] * 5 + ["WR"] * 6 + ["TE"] * 2):
                pid = f"m{r}_{i}"
                sps[pid] = {"full_name": pid, "position": pos, "team": "DET"}
                vals[pid] = {"value": round(max(0.5, base[pos] - 0.4 * i + rng.gauss(0, 3)), 2)}
                ps.append(pid)
            rosters.append({"roster_id": r, "players": ps, "reserve": []})
        shown = [f"s{i}" for i in range(40)]
        w = None
        for rid in range(1, 13):
            b = derive_board(rid, weeks, n_rows=10)
            b["derive_log"] = {"reshapes": [[[[f"b{i}"], [f"s{i}"], -1.23, int(i == 0)] for i in range(9)]] * 3}
            b["late_swap"] = [{"player_id": f"s{i}", "no_cover": "x"} for i in range(3)]
            b["waivers"]["drop_candidates"] = [{"player_id": f"d{rid}_{i}"} for i in range(5)]
            b["waivers"]["derive_floor"] = {p: {"k": 4, "fl": [[2, 6.12], [3, 5.55]],
                                                "top": [[f"{p}{i}", 7.12, 6.95] for i in range(5)]}
                                            for p in ("QB", "RB", "WR", "TE", "K", "DEF")}
            for i in range(5):
                pos = ("QB", "RB", "WR", "WR", "TE")[i]
                sps[f"d{rid}_{i}"] = {"full_name": f"d{rid}_{i}", "position": pos, "team": "DET"}
                vals[f"d{rid}_{i}"] = {"value": round(max(0.3, 0.6 * base[pos] + rng.gauss(0, 3)), 2)}
            if w is None:
                w = r2_collect(board=b)
            else:
                w.add_board(b)
        w.sps, w.values, w._rosters = sps, vals, rosters
        w.shown.update({pid: ["spikes"] for pid in shown})
        trend = {pid: int(rng.paretovariate(1.2) * 400) for pid in shown}
        w._trending = dict(trend)
        w.league["adds"] = [[f"p{i}", i % 12, "waiver", "complete", NOW, 12, 15] for i in range(60)]
        w.league["points"] = {f"p{i}": 12.34 for i in range(200)}
        w.league["starters"] = {str(r): [f"p{r}_{i}" for i in range(9)] for r in range(1, 13)}
        d = w.doc()["derive"]
        self.assertGreaterEqual(sum(len(v) for v in d["gains"].values()), 50)        # realistic: many cells
        self.assertEqual(len(d["trend"]), 40)
        per = max(len(json.dumps(t, separators=(",", ":"))) for t in d["teams"].values())
        self.assertLessEqual(per, DERIVE_PER_BOARD_MAX + 2000)
        self.assertLessEqual(len(json.dumps(d, separators=(",", ":"))), DERIVE_BUILD_MAX + 20000)
        # a week: 40 builds, a sixth of the players' values moving each build and every trending count climbing
        rec, moved = {}, 0
        for n in range(40):
            for m in w.values.values():
                if m.get("value") is not None and rng.random() < 0.15:
                    m["value"] = max(0.1, m["value"] + rng.gauss(0, 0.3))
            for pid in shown:
                trend[pid] += rng.randint(0, 150)
            w._trending, w.generated_at = dict(trend), f"2026-12-{16 + n // 10}T{n % 10:02d}:10:00Z"
            doc = w.doc()
            moved += doc["derive"]["gains"] != d["gains"]
            d = doc["derive"]
            ledger.update_derive(rec, doc)
        self.assertGreaterEqual(moved, 30)                              # the gains really did change build to build
        size = sum(len(json.dumps(rec["derive"][k], separators=(",", ":"))) for k in ledger.DERIVE_KEYED)
        self.assertLessEqual(size, WEEK_KEYED_MAX)


WEEK_KEYED_MAX = DERIVE_BUILD_MAX   # a week of block gains and trending adds (40 builds) costs no more than one
                                    # build's derive tables (whole copies of 2-decimal gains and raw counts: ~80 kB)


class BlockGainsZero(unittest.TestCase):
    def test_a_team_he_would_not_start_for_is_left_out(self):
        """block_gains keeps only positive gains: a team whose WRs all beat him gains 0 and is not listed."""
        slots = LW.LU_slots({"roster_positions": ["QB", "RB", "WR", "TE", "FLEX", "BN"]})
        pos = {"a1": "WR", "a2": "WR", "a3": "RB", "b1": "WR", "b2": "RB", "d": "WR"}
        vals = {"a1": {"value": 15.0}, "a2": {"value": 14.0}, "a3": {"value": 13.0},
                "b1": {"value": 4.0}, "b2": {"value": 3.0}, "d": {"value": 8.0}}
        rosters = [{"roster_id": 1, "players": ["a1", "a2", "a3"]}, {"roster_id": 2, "players": ["b1", "b2"]},
                   {"roster_id": 3, "players": ["d"]}]
        g = LW.block_gains(["d"], rosters, vals, pos.get, slots)
        self.assertEqual(g, {"d": {"2": 8.0}})       # team 2 fills an open FLEX; team 1 gains 0 (left out); 3 holds him


class ReshapeLog(unittest.TestCase):
    """model._plan_week's log: each switch weighed, its slot-worth gain and whether it was kept; the plan itself
    is the same with or without the log."""

    def test_the_log_records_the_kept_switch_and_changes_nothing(self):
        import model
        from test_sub_slot_value import ON as SUBS_ON, SLOTS, THU as T, owner_today
        # Etienne 9.5 outscores Smith's 8.6 alone, so the plain lineup starts him; slot worth puts Smith back
        players, starters = owner_today(Etienne={"healthy_pts": 9.5, "exp_pts": 9.5, "mean_pts": 9.5})
        plain = model._plan_week(players, SLOTS, starters, T, SUBS_ON)
        log = []
        logged = model._plan_week(players, SLOTS, starters, T, SUBS_ON, log=log)
        self.assertEqual(plain, logged)
        self.assertTrue(log and log[0])
        for rnd in log:
            self.assertLessEqual(sum(r[3] for r in rnd), 1)              # at most one kept a round
            self.assertLessEqual(len(rnd), model.RESHAPE_LOG_ROWS + 1)
            for i, o, g, k in rnd:
                self.assertTrue(isinstance(i, list) and isinstance(o, list) and isinstance(g, float))
        kept = [r for rnd in log for r in rnd if r[3]]
        self.assertEqual([r[:2] for r in kept], [[["Smith"], ["Etienne"]]])
        started = {pid for _, pid in logged[1] if pid}
        for i, o, g, _ in kept:
            self.assertGreaterEqual(g, model.slot_switch_min())
            self.assertTrue(set(i) <= started)


    def test_the_replanned_current_lineup_is_logged_when_kept(self):
        """The plan's own late swap benched a backup, so the current starters are re-planned as they stand; when
        that re-plan is the round's best it is logged as kept ([], []), and the plan is the same with the log."""
        import model
        from test_sub_slot_value import LATE, ONE_FLEX, SUB_NOT_FIRST, THU as T, pl, qb
        players = [qb("qb", 20), pl("rb", "RB", 12), pl("Star", "WR", 20.0, 0.5, LATE, "Questionable"),
                   pl("wrB", "WR", 9.0, ko=LATE), pl("rbC", "RB", 8.6)]
        starters = [pid for _, pid in model._fill(players, ONE_FLEX, set()) if pid]
        plain = model._plan_week(players, ONE_FLEX, starters, T, SUB_NOT_FIRST)
        log = []
        self.assertEqual(model._plan_week(players, ONE_FLEX, starters, T, SUB_NOT_FIRST, log=log), plain)
        kept = [r for rnd in log for r in rnd if r[3]]
        self.assertIn([[], []], [r[:2] for r in kept])
        self.assertTrue(all(sum(r[3] for r in rnd) <= 1 for rnd in log))


class FloorLog(unittest.TestCase):
    def test_floor_table(self):
        import waivers as W
        def t(pid, pos, w15, w16, own=False):
            return (pid, {}, {"pos": pos}, {"weekly": {"15": w15, "16": w16}}, None, None, own)
        targets = [t("a", "WR", 5.0, 9.0), t("b", "WR", 8.0, 7.0), t("c", "WR", 1.0, 12.0, own=True),
                   t("q", "QB", 15.0, 14.0)] + [t(f"w{i}", "WR", 2.0, 1.0 + i / 10) for i in range(6)]
        floors = {"WR": {15: 2.0, 16: 1.3, 17: 1.0}, "QB": {15: 15.0}, "K": {15: 6.0}}
        out = W.floor_table(targets, floors, 15)
        self.assertEqual(out["WR"]["k"], W.repl_rank("WR"))
        self.assertEqual(out["WR"]["fl"], [[15, 2.0], [16, 1.3]])                  # Week 17 left out
        self.assertEqual([x[0] for x in out["WR"]["top"]], ["a", "b", "w5", "w4", "w3"])   # rostered c left out
        self.assertEqual(out["WR"]["top"][0], ["a", 5.0, 9.0])
        self.assertEqual(len(out["WR"]["top"]), W.FLOOR_LOG_TOP)
        self.assertEqual(out["QB"]["top"], [["q", 15.0, 14.0]])
        self.assertEqual(out["K"], {"k": W.repl_rank("K"), "fl": [[15, 6.0]]})      # K/DEF: the floor only
        self.assertNotIn("DEF", out)
