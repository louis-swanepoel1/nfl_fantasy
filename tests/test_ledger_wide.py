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
