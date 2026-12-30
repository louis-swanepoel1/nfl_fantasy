"""model.py, sim.py and the build order on the one game clock (week timing audit, J2).

    python -m unittest tests.test_timing_model -v

The fixture's Week 5: BBB @ AAA Sunday 11 Oct 2026 13:00 ET (17:00 UTC), DDD @ CCC Monday 20:15 ET
(00:15 UTC Tuesday). Boundaries: kickoff, 3 h 05 (the share of a game left reaches 0), 3 h 30 (the
old "final"), 4 h (gameclock's "final").
"""
import re
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import fixtures  # noqa: E402
import gameclock as GC  # noqa: E402
import model  # noqa: E402
import sim  # noqa: E402

UTC = timezone.utc
SUN = datetime(2026, 10, 11, 17, 0, tzinfo=UTC)     # BBB @ AAA
MON = datetime(2026, 10, 13, 0, 15, tzinfo=UTC)     # DDD @ CCC
S = timedelta(seconds=1)
H330, H4 = timedelta(hours=3, minutes=30), timedelta(hours=4)


sys.path.insert(0, str(Path(__file__).resolve().parent))  # tests/assets_skip.py
from assets_skip import needs_assets  # noqa: E402  (private assets: skip with the reason when absent)


def build(now, matchups=True, league=False):
    """A fixture board built at `now` through build_board.board_with_clock (the live path), with
    my Sleeper matchup (10 points for each of my players so far) against two free agents'
    team (roster 2: BBB WR "20" on Sunday, CCC RB "21" on Monday)."""
    import blend_live
    import build_board as BB
    with tempfile.TemporaryDirectory() as d:
        off = Path(d) / "blend_switch.json"
        off.write_text('{"positions": {"RB": false, "WR": false, "TE": false}}')
        with mock.patch.object(blend_live, "SWITCH", off):
            inp = fixtures.inputs()
            inp.now = now
            if matchups:
                inp.matchups = [
                    {"roster_id": inp.roster_id, "matchup_id": 1, "starters": inp.starters,
                     "players": fixtures.MY_ROSTER, "players_points": {p: 10.0 for p in fixtures.MY_ROSTER}},
                    {"roster_id": 2, "matchup_id": 1, "starters": ["20", "21"], "players": ["20", "21"],
                     "players_points": {"20": 3.0, "21": 2.0}}]
            if league:
                inp.matchups_by_week = {inp.week: inp.matchups}
                inp.rosters = [{"roster_id": inp.roster_id, "players": fixtures.MY_ROSTER},
                               {"roster_id": 2, "players": ["20", "21"]}]
            return BB.board_with_clock(inp), inp


def row(board, name):
    return next(p for p in board["players"] if p["name"].startswith(name))


class OneClock(unittest.TestCase):
    """model.py and sim.py keep no game length of their own: "final" is gameclock's."""

    def test_no_own_constants(self):
        for f, pat in (("model.py", r"GAME_LENGTH\s*=|hours=3, minutes=30"), ("sim.py", r"GAME_HOURS"),
                       ("league_sim.py", r"GAME_LENGTH|GAME_HOURS|hours=3")):
            self.assertIsNone(re.search(pat, (ROOT / "scripts" / f).read_text()), f)
        self.assertFalse(hasattr(model, "GAME_LENGTH"))

    def test_game_state_boundaries(self):
        """A Sunday row: none before kickoff, live from kickoff to 4 h (3 h 30 included), final at 4 h."""
        for now, want in ((SUN - S, None), (SUN, "live"), (SUN + H330, "live"), (SUN + H4 - S, "live"),
                          (SUN + H4, "final")):
            b, _ = build(now, matchups=False)
            ace, late = row(b, "Ace"), row(b, "Late")
            self.assertEqual(ace.get("game_state"), want, now)
            self.assertEqual(bool(ace.get("locked")), want is not None, now)
            self.assertIsNone(late.get("game_state"), now)           # Monday night: still to come

    def test_lock_played_rule(self):
        ko = SUN
        rows = lambda: [{"id": "a", "_ko": ko, "qb_matchup": {"opp": "X"}, "def_card": {"opp": "X"}},
                        {"id": "b", "_ko": None, "qb_matchup": {"opp": "Y"}}]
        for now, state in ((ko - S, None), (ko, "live"), (ko + H330, "live"), (ko + H4 - S, "live"),
                           (ko + H4, "final")):
            ps = rows()
            model.lock_played(ps, {"a": 7.25}, now)
            a, b = ps
            self.assertEqual(a.get("game_state"), state, now)
            self.assertEqual(a.get("actual_pts"), 7.25 if state else None)
            # D10: pre-game matchup context only while the game is to come.
            self.assertEqual("qb_matchup" in a, state is None, now)
            self.assertEqual("def_card" in a, state is None, now)
            self.assertIn("qb_matchup", b)                            # a bye: no game, nothing to lock
            self.assertNotIn("locked", b)


class LiveShare(unittest.TestCase):
    """sim.game_left is progress over the median game (3 h 05); final stays gameclock's 4 h."""

    def test_known_pts_through_the_game(self):
        b = {"exp_pts": 12.0, "actual_pts": 6.0, "locked": True, "game_state": "live",
             "kickoff_utc": "2026-10-11T17:00:00Z"}
        self.assertAlmostEqual(model.known_pts(b, SUN + timedelta(hours=1)), 6.0 + (1 - 12 / 37) * 12.0)
        self.assertGreater(model.known_pts(b, SUN + timedelta(hours=3, minutes=4)), 6.0)
        for t in (timedelta(hours=3, minutes=5), H330, H4 - S):    # live, but nothing left to play
            self.assertEqual(model.known_pts(b, SUN + t), 6.0)
        self.assertEqual(model.known_pts(dict(b, game_state="final"), SUN + timedelta(hours=1)), 6.0)

    def test_matchup_and_league_odds_team_sets(self):
        """done_teams (matchup odds) and played/started teams (league odds) by gameclock."""
        seen = {}
        real_mb = sim.matchup_block

        def mb(*a, **k):
            seen["done"] = set(k["done_teams"])
            return real_mb(*a, **k)

        import league_sim

        def lb(*a, **k):
            seen["played"], seen["started"] = set(k["played_teams"]), dict(k["started_teams"])
            return {}

        for now, done, started in ((SUN - S, set(), {}),
                                   (SUN + H330, set(), {"AAA": 0.0, "BBB": 0.0}),
                                   (SUN + H4 - S, set(), {"AAA": 0.0, "BBB": 0.0}),
                                   (SUN + H4, {"AAA", "BBB"}, {})):
            seen.clear()
            with mock.patch.object(sim, "matchup_block", mb), mock.patch.object(league_sim, "league_block", lb):
                build(now, league=True)
            self.assertEqual(seen["done"], done, now)
            self.assertEqual(seen["played"], done, now)
            self.assertEqual(seen["started"], started, now)
        seen.clear()
        with mock.patch.object(sim, "matchup_block", mb), mock.patch.object(league_sim, "league_block", lb):
            build(SUN + timedelta(hours=1), league=True)
        self.assertAlmostEqual(seen["started"]["AAA"], 1 - 12 / 37)


class OneClockPerBuild(unittest.TestCase):
    """Review L3: a build with no fixed clock reads the wall clock once and uses that instant throughout."""

    def test_wall_clock_read_once(self):
        calls = []

        class DT(datetime):
            @classmethod
            def now(cls, tz=None):
                calls.append(1)
                return SUN - S + timedelta(seconds=len(calls))      # each read a second later

        inp = fixtures.inputs()
        inp.now = None
        with mock.patch.object(model, "datetime", DT):
            model.build_board(inp)
        self.assertEqual(len(calls), 1)


class ClockBeforeSuggestions(unittest.TestCase):
    """board.clock is on the board when the suggestions run (one place writes it)."""

    @needs_assets("data/sim_params.json", "data/range_params.json")
    def test_matchup_item_reaches_over(self):
        b, inp = build(MON + H4)
        self.assertEqual(b["clock"], GC.board_clock(inp.schedule, inp.season, b["week"], MON + H4))
        self.assertEqual(b["clock"]["built"], b["generated_at"])
        item = next(s for s in b["suggestions"]["week"] if s.get("kind") == "matchup")
        self.assertEqual(item["matchup_state"], "over")
        self.assertEqual(item["expires_utc"], "2026-10-13T04:15:00Z")       # the last game's final
        # One second before the last game is final: not over yet.
        b, _ = build(MON + H4 - S)
        self.assertNotEqual(b["matchup"]["matchup_state"], "over")

    @needs_assets("data/sim_params.json", "data/range_params.json")
    def test_matchup_carries_its_state(self):
        """Review L1: board.matchup.matchup_state is published, the matchup suggestion's own word."""
        import suggestions
        for now in (SUN - S, SUN + timedelta(hours=1), MON + H4):
            b, _ = build(now)
            self.assertEqual(b["matchup"]["matchup_state"], suggestions.matchup_state(b), now)
            item = next((s for s in b["suggestions"]["week"] if s.get("kind") == "matchup"), None)
            if item:          # none when decided: the hero says it (review L5)
                self.assertEqual(b["matchup"]["matchup_state"], item["matchup_state"], now)
        self.assertEqual(b["matchup"]["matchup_state"], "over")

    def test_suggestions_see_the_clock(self):
        import suggestions
        got = {}
        real = suggestions.suggestions

        def spy(board, *a, **k):
            got["clock"] = dict(board.get("clock") or {})
            return real(board, *a, **k)

        with mock.patch.object(suggestions, "suggestions", spy):
            b, _ = build(SUN + timedelta(hours=1))
        self.assertEqual(got["clock"], b["clock"])
        self.assertEqual(set(got["clock"]), {"built", "week", "game_length_h", "kickoffs", "last_kickoff",
                                  "confirm_wait_h", "feed", "confirmed", "unconfirmed", "clock_final"})


class OpponentStarters(unittest.TestCase):
    """The matchup block names the opponent's starters' NFL teams, so his side is timed by board.clock."""

    @needs_assets("data/sim_params.json", "data/range_params.json")
    def test_opponent_teams_and_kickoffs(self):
        from display import public_board
        now = SUN + timedelta(hours=1)
        b, _ = build(now)
        opp = b["matchup"]["opponent_starters"]
        self.assertEqual([(r["id"], r["team"]) for r in opp], [("20", "BBB"), ("21", "CCC")])
        kos = public_board(b)["clock"]["kickoffs"]
        started = {r["id"]: GC.kicked_off(datetime.fromisoformat(kos[r["team"]].replace("Z", "+00:00")), now)
                   for r in public_board(b)["matchup"]["opponent_starters"]}
        self.assertEqual(started, {"20": True, "21": False})


if __name__ == "__main__":
    unittest.main()
