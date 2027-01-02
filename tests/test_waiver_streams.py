"""K/DEF streams and switches (rule 8, CLAUDE.md "Streams"), offline on the synthetic league.

- A K/DEF whose game this week has kicked off, or whose claim can't land before it, is never a
  this-week stream; a switch to him is valued from the first week he can play for me, mine too.
- A one-week stream may only drop a bench player worth no more than the best free agent still on
  waivers at his position (the whole pool); with no pool, no stream drop; never a starter.
- My K/DEF and a free-agent K/DEF are valued by the same steps (waivers.kdef_ros_live).
"""
from __future__ import annotations

import contextlib
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import fixtures  # noqa: E402
import waivers  # noqa: E402
import line_estimate  # noqa: E402
from model import Ctx, build_board, shared  # noqa: E402

# The fixture league is fictional (AAA-DDD); with the later-week line estimate on (26 Dec 2026), its weeks
# after next read the estimate's shrunk ratings from a few synthetic games, not each side's last 8 games. Tests that pin a later-week
# ranking on those lines read the estimate off; tests.test_line_estimate covers it on.
LINE_ESTIMATE_OFF = mock.patch.object(line_estimate, "load_switch",
                                      lambda path=None: dict.fromkeys(line_estimate.READERS, False))

UTC = timezone.utc

# These suites test the board's rules on synthetic inputs, offline. The model blend has its own suites
# (tests.test_blend_live, tests.test_blend_model); with its switch on, a board built here would go and load the
# blend's real source files (on a runner: downloads, minutes a test). So the switch is off for this module.
sys.path.insert(0, str(Path(__file__).resolve().parent))  # tests/assets_skip.py
from assets_skip import needs_assets  # noqa: E402  (private assets: skip with the reason when absent)


def setUpModule():
    import tempfile
    import blend_live
    global _BLEND_OFF
    d = tempfile.TemporaryDirectory()
    off = Path(d.name) / "blend_switch.json"
    off.write_text('{"positions": {"RB": false, "WR": false, "TE": false}}')
    p = mock.patch.object(blend_live, "SWITCH", off)
    p.start()
    _BLEND_OFF = (d, p)


def tearDownModule():
    d, p = _BLEND_OFF
    p.stop()
    d.cleanup()


def _move_game(inp, week: int, team: str, gameday: str, weekday: str, gametime: str) -> None:
    """Move a team's game in the fixture schedule (e.g. to a Thursday that's already been played)."""
    for g in inp.schedule:
        if g["season"] == str(inp.season) and g["week"] == str(week) and team in (g["away_team"], g["home_team"]):
            g.update(gameday=gameday, weekday=weekday, gametime=gametime)


_SWITCH_OFF = []


def setUpModule():
    """These tests pin today's mechanics with team_weight.MODE "today" (rule 8's old 1.5 weights) and the list bar off
    (every row that plays for me listed); their ON states (owner, 23 Dec 2026: "Flat now, log per-team"; "List 1.0+, claim from 0.5") are
    tested in tests/test_team_weight.py and tests/test_add_bar.py."""
    from unittest import mock as _m
    for p in (_m.patch("team_weight.MODE", "today"), _m.patch("waivers.LIST_BAR", 0.0)):
        p.start()
        _SWITCH_OFF.append(p)


def tearDownModule():
    while _SWITCH_OFF:
        _SWITCH_OFF.pop().stop()


class DailyClaimThisWeek(unittest.TestCase):
    """Daily waivers: the runs that help are those before his game THIS week; a team that has
    already played this week doesn't read as claimable because its next game is later."""

    games = {("AAA", 12): {"kickoff": datetime(2026, 11, 29, 18, 0, tzinfo=UTC)},     # Sunday: played
             ("BBB", 12): {"kickoff": datetime(2026, 12, 1, 1, 15, tzinfo=UTC)},      # Monday night
             ("AAA", 13): {"kickoff": datetime(2026, 12, 6, 18, 0, tzinfo=UTC)},
             ("BBB", 13): {"kickoff": datetime(2026, 12, 6, 18, 0, tzinfo=UTC)},
             ("CCC", 13): {"kickoff": datetime(2026, 12, 6, 18, 0, tzinfo=UTC)}}    # CCC on bye in Week 12
    runs = ["2026-11-30T15:06:00Z", "2026-12-02T15:06:00Z"]
    tm = {"daily": True, "runs_utc": runs, "runs_sast": ["Mon", "Wed"],
          "last_run_utc": "2026-11-29T15:06:00Z", "next_run_sast": "Mon"}
    now = datetime(2026, 11, 30, 13, 0, tzinfo=UTC)                                    # Monday, before MNF

    def ctx(self):
        return SimpleNamespace(cur=SimpleNamespace(games=self.games))

    def test_played_this_week_has_no_run_for_this_week(self):
        a = waivers.availability(self.ctx(), "AAA", "x", [], self.tm, self.now)
        self.assertEqual(a["status"], "waivers")
        self.assertEqual(a["runs_utc"], [])                        # not the runs before his Week 13 game
        self.assertIn("helps from next week", a["why"])
        self.assertIsNone(a["free_from_sast"])
        self.assertFalse(waivers.helps_this_week(self.ctx(), "AAA", 12, a, self.tm, self.now))

    def test_still_to_play_lists_the_runs_before_his_game(self):
        b = waivers.availability(self.ctx(), "BBB", "y", [], self.tm, self.now)
        self.assertEqual(b["runs_utc"], self.runs[:1])             # Monday's run is before Monday night
        self.assertTrue(waivers.helps_this_week(self.ctx(), "BBB", 12, b, self.tm, self.now))

    def test_every_availability_names_his_kickoff(self):
        """BACKLOG §6 P1: the page ends "free now" at his kickoff (index.html runOf), daily or weekly."""
        b = waivers.availability(self.ctx(), "BBB", "y", [], self.tm, self.now)
        self.assertEqual(b["kickoff_utc"], "2026-12-01T01:15:00Z")
        weekly = {"daily": False, "last_run_utc": "2026-11-25T15:06:00Z", "next_run_sast": "Wed"}
        b = waivers.availability(self.ctx(), "BBB", "y", [], weekly, self.now)
        self.assertEqual((b["status"], b["kickoff_utc"]), ("free_agent", "2026-12-01T01:15:00Z"))
        self.assertIsNone(waivers.availability(self.ctx(), "CCC", "z", [], weekly, self.now)["kickoff_utc"])  # bye

    def test_bye_has_no_run_for_this_week(self):
        c = waivers.availability(self.ctx(), "CCC", "z", [], self.tm, self.now)
        self.assertEqual(c["runs_utc"], [])
        self.assertIn("bye", c["why"])


class StreamsLandBeforeKickoff(unittest.TestCase):
    """A K/DEF who can't play for me this week is no stream, however well his week scored."""

    def test_defense_whose_game_has_kicked_off_is_no_stream(self):
        inp = fixtures.inputs()
        wk = inp.week
        # The free-agent defense DDD played on Thursday; mine (AAA) plays Sunday.
        _move_game(inp, wk, "DDD", "2026-10-08", "Thursday", "20:15")
        b = build_board(inp)
        d = b["waivers"]["defense"]
        self.assertFalse(d["mine"]["locked"])
        ddd = [c for c in d["stream"] + d["pivot"] if c["player_id"] == "DDD"]
        self.assertTrue(ddd)
        self.assertNotIn("DDD", [c["player_id"] for c in d["stream"]])
        for c in ddd:
            self.assertIsNone(c["this_week"])
            self.assertEqual(c["ros_from_week"], wk + 1)            # a switch counts from next week
        self.assertFalse(any(a["kind"] == "stream" and a.get("player_id") == "DDD" for a in d["advice"]))
        self.assertNotIn("DDD", [s["add"]["id"] for s in b["waivers"]["plan"]["steps"] if s["drop"]["id"] != "AAA"])

    def test_kdef_rows_say_home_or_away(self):
        """The page writes "@ TEN" for an away game from the row's `home` (it had none: every game read "vs")."""
        inp = fixtures.inputs()
        ctx = Ctx(inp)
        b = build_board(inp, ctx)
        rows = [c for k in ("kicker", "defense") for c in b["waivers"][k]["stream"] + b["waivers"][k]["pivot"]]
        seen = set()
        for c in rows:
            g = ctx.cur.games.get((c["team"], inp.week))
            self.assertIn("home", c)
            self.assertEqual((c["opp"], c["home"]), (g["opp"], g["home"]) if g else (None, None), c["name"])
            seen.add(c["home"])
        self.assertTrue(seen & {True, False}, rows)
        self.assertTrue(all(isinstance(h, bool) for h in seen - {None}), seen)

    def test_switch_compares_mine_over_the_same_weeks(self):
        inp = fixtures.inputs()
        wk = inp.week
        _move_game(inp, wk, "DDD", "2026-10-08", "Thursday", "20:15")
        ctx = Ctx(inp)
        b = build_board(inp, ctx)
        d = b["waivers"]["defense"]
        c = next(c for c in d["pivot"] if c["player_id"] == "DDD")
        _, dm = shared(ctx, "kdef", lambda: None)
        mine = waivers.kdef_ros_live(ctx, "AAA", dm.ros("AAA", wk)["weekly"], wk)
        later = {w: v for w, v in mine["weekly"].items() if w >= wk + 1}
        self.assertAlmostEqual(c["my_ros"], ctx.ros(later)["value"], places=6)   # mine from Week wk+1 too

    def test_my_slot_locked_means_no_stream(self):
        """Once my starting K/DEF's game has kicked off, the slot is locked: nobody streams."""
        inp = fixtures.inputs()
        inp.now = datetime(2026, 10, 12, 4, 0, tzinfo=UTC)       # after Sunday's games, before Monday's
        b = build_board(inp)
        for key in ("kicker", "defense"):
            kd = b["waivers"][key]
            self.assertTrue(kd["mine"]["locked"], key)
            self.assertEqual(kd["stream"], [], key)
            self.assertTrue(all(c["ros_from_week"] == inp.week + 1 for c in kd["pivot"]), key)
            self.assertFalse(any(a["kind"] == "stream" for a in kd["advice"]), key)


class StreamDrops(unittest.TestCase):
    """A one-week stream drops only a bench player worth no more than the best free agent still
    on waivers at his position, measured on the whole free-agent pool."""

    market = {"uncontested": {"n": 20, "median": 1, "max": 10},
              "contested": {"n": 20, "median": 8, "p75": 11, "max": 18}}

    @staticmethod
    def cand(pid, name, wk, ros, status="waivers"):
        return {"player_id": pid, "name": name, "team": pid, "this_week": wk, "ros": ros, "playoff_avg": 7.0,
                "opp": "X", "availability": {"status": status}, "ros_from_week": 12, "my_ros": 6.4}

    def out(self, pool):
        dfn = {"mine": {"id": "KC", "name": "Chiefs", "this_week": 4.7, "ros": 6.4, "playoff_avg": 7.2},
               "stream": [self.cand("WAS", "Washington", 9.1, 6.6)], "pivot": [self.cand("WAS", "Washington", 9.1, 6.6)],
               "advice": [{"kind": "stream", "player_id": "WAS"}]}
        return {"faab_left": 48, "timing": {"next_run_sast": "Wed"}, "defense": dfn, "kicker": {}, "_fa_pool": pool}

    top = {"player_id": "50", "name": "Target", "pos": "RB", "team": "CLE", "ros": 9.0, "gain": 2.0, "this_week": 9,
           "stash": False, "availability": {"status": "waivers"}, "bid": {"suggested": 3, "likely": 2},
           "drop": {"player_id": "12", "name": "Warren", "ros": 7.0},
           "importance": {"class": "starter now", "value_dollars": 10, "pts_over_lineup": 3, "why": "x", "weeks": []}}

    def plan(self, pool, drops, rows=None):
        return waivers.build_plan(self.out(pool), drops, [self.top] if rows is None else rows, {"DEF": self.market})

    def test_single_skill_row_still_caps_the_stream_drop(self):
        """The only RB/WR/TE row is the plan's top target: the cap comes from the pool, not from it."""
        pool = [{"player_id": "50", "pos": "RB", "ros": 9.0}, {"player_id": "51", "pos": "RB", "ros": 8.0},
                {"player_id": "52", "pos": "WR", "ros": 6.0}]
        drops = [{"player_id": "12", "name": "Warren", "pos": "TE", "ros": 7.0, "starter": False},
                 {"player_id": "77", "name": "Etienne", "pos": "RB", "ros": 12.5, "starter": False}]
        p = self.plan(pool, drops)
        streamed = [s for s in p["steps"] if s["add"]["pos"] == "DEF"]
        self.assertEqual(streamed, [], [(s["add"]["name"], s["drop"]["name"]) for s in p["steps"]])
        # A bench back worth no more than the best RB left (8.0, the target excluded) may go.
        drops.append({"player_id": "78", "name": "Spare Back", "pos": "RB", "ros": 7.5, "starter": False})
        p = self.plan(pool, drops)
        self.assertEqual([s["drop"]["name"] for s in p["steps"] if s["add"]["pos"] == "DEF"], ["Spare Back"])

    def test_never_drops_a_starter(self):
        pool = [{"player_id": "60", "pos": "TE", "ros": 12.0}]
        drops = [{"player_id": "12", "name": "Warren", "pos": "TE", "ros": 7.0, "starter": False},
                 {"player_id": "30", "name": "Starting TE", "pos": "TE", "ros": 9.0, "starter": True}]
        p = self.plan(pool, drops)    # Warren goes to the target; the starter is never the stream drop
        self.assertNotIn("Starting TE", [s["drop"]["name"] for s in p["steps"]])
        self.assertEqual([s["add"]["pos"] for s in p["steps"]], ["RB"])
        # claim_plan itself refuses a starter too.
        blk = self.out(pool)["defense"]
        cp = waivers.claim_plan(blk, "DEF", self.market, 48, [drops[1]], set(), blk["stream"], "Wed")
        self.assertEqual(cp["steps"], [])

    def test_no_pool_no_stream_drop(self):
        drops = [{"player_id": "78", "name": "Spare Back", "pos": "RB", "ros": 1.0, "starter": False}]
        p = self.plan([], drops, rows=[])
        self.assertEqual(p["steps"], [])

    def test_stream_caps_use_the_whole_pool(self):
        pool = [{"player_id": "a", "pos": "RB", "ros": 9.0}, {"player_id": "b", "pos": "RB", "ros": 11.0},
                {"player_id": "c", "pos": "WR", "ros": 7.0, "stash": True}]
        caps = waivers.stream_caps(pool, {"defense": {"pivot": [{"ros": 6.6}]}}, {"b"})
        self.assertEqual(caps, {"RB": 9.0, "DEF": 6.6})            # claimed target and stash left out


class PlanTopRow(unittest.TestCase):
    """The plan's RB/WR/TE step is the row worth most to my lineup, whatever its class; no line
    refuses a row for "sitting on the bench" under a claim that would sit there too. Synthetic rows:
    a tight end, a back and a receiver on a one-drop bench."""

    market = StreamDrops.market

    @staticmethod
    def row(pid, name, pos, cls, value, gain, pol=None, bid=1, drop=("12", "Spare End")):
        return {"player_id": pid, "name": name, "pos": pos, "team": "AAA", "ros": 9.0, "gain": gain, "this_week": 8.0,
                "stash": False, "availability": {"status": "waivers"}, "bid": {"suggested": bid, "likely": 3},
                "drop": {"player_id": drop[0], "name": drop[1], "ros": 6.0},
                "importance": {"class": cls, "value_dollars": value, "pts_over_lineup": value if pol is None else pol,
                               "why": f"{cls} why.", "weeks": []}}

    def plan(self, rows, drops=None, stream=False):
        out = StreamDrops().out([{"player_id": "p1", "pos": "TE", "ros": 9.0}, {"player_id": "p2", "pos": "RB", "ros": 9.0}])
        if not stream:
            out["defense"] = {}
        drops = drops or [{"player_id": "12", "name": "Spare End", "pos": "TE", "ros": 6.0, "starter": False}]
        return waivers.build_plan(out, drops, rows, {"DEF": self.market})

    def test_the_step_is_the_row_worth_most_to_the_lineup(self):
        rows = [self.row("b", "Depth Back", "RB", "bench", 2.1, 2.9), self.row("s", "Sub End", "TE", "auto-sub", 1.2, 1.1),
                self.row("f", "Later Wideout", "WR", "starter soon", 1.1, 2.0)]
        p = self.plan(rows)
        self.assertEqual([(s["add"]["name"], s["bid"], s["importance"]["class"]) for s in p["steps"]],
                         [("Depth Back", 1, "bench")])
        self.assertEqual(p["skipped"], [])
        # whatever order the rows come in, and a starter worth more still leads
        self.assertEqual(self.plan(rows[::-1])["steps"][0]["add"]["name"], "Depth Back")
        p = self.plan(rows + [self.row("t", "Starting End", "TE", "starter now", 6.0, 1.5, bid=5)])
        self.assertEqual((p["steps"][0]["add"]["name"], p["steps"][0]["bid"]), ("Starting End", 5))

    def test_bench_note_only_under_a_claim_that_would_start(self):
        depth = self.row("b", "Depth Back", "RB", "bench", 2.1, 2.9)
        p = self.plan([self.row("t", "Starting End", "TE", "starter now", 6.0, 1.5, bid=5), depth])
        self.assertEqual(p["skipped"], ["Depth Back (+2.9 a week over Spare End for the rest of the season) not claimed: "
                                        "worth $2 to your lineup, less than Starting End's $6"])
        # under a claim who would sit on the bench too (bench depth, an auto-sub), still by worth
        for cls in ("bench", "auto-sub"):
            p = self.plan([self.row("d", "Top Sitter", "TE", cls, 2.1, 2.9), self.row("c", "Other Depth", "WR", "bench", 1.8, 3.4)])
            self.assertEqual(p["steps"][0]["add"]["name"], "Top Sitter")
            self.assertEqual(len(p["skipped"]), 1)
            self.assertIn("Other Depth (+3.4 a week", p["skipped"][0])
            self.assertIn("worth $1.8 to your lineup, less than Top Sitter's $2.1", p["skipped"][0])
            self.assertNotIn("bench", p["skipped"][0])

    def test_bench_depth_under_a_dollar_is_no_step_and_is_named(self):
        p = self.plan([self.row("b", "Depth Back", "RB", "bench", 0.6, 2.9), self.row("c", "Thin End", "TE", "future", 0.4, 1.3)])
        self.assertEqual(p["steps"], [])
        self.assertEqual({k: p["best_unclaimed"][k] for k in ("name", "gain", "drop", "short_of")},
                         {"name": "Depth Back", "gain": 2.9, "drop": "Spare End", "short_of": "worth under $1 to your lineup"})
        self.assertIn("not claimed: worth under $1 to your lineup", p["skipped"][0])
        # worth dollars (a rich budget) but under half a lineup point: said as points, not as $0
        p = self.plan([self.row("b", "Depth Back", "RB", "bench", 8.0, 2.9, pol=0.4)])
        self.assertEqual((p["steps"], p["best_unclaimed"]["short_of"]), ([], "he'd add only 0.4 lineup points"))

    def test_a_row_that_plays_is_the_step_and_keeps_its_drop(self):
        """11 Dec 2026 ("an add counts only if he plays for me"): there is no bench-depth step after the
        K/DEF moves. A row in the plan plays for me (waivers.plays_for_me), so he is the skill step and
        takes his drop first, whatever his class; the stream takes another drop or none. (Before: a
        "bench" row was a $1 depth claim made after the K/DEF moves, which had first call on the drop.)"""
        depth = self.row("b", "Depth Back", "RB", "bench", 2.1, 2.9)
        p = self.plan([depth], stream=True)
        self.assertEqual([(s["add"]["name"], s["drop"]["name"]) for s in p["steps"] if s["fallback_of"] is None][0],
                         ("Depth Back", "Spare End"))
        self.assertNotIn(("Washington", "Spare End"),
                         [(s["add"]["name"], s["drop"]["name"]) for s in p["steps"] if s["fallback_of"] is None])
        two = [{"player_id": "12", "name": "Spare End", "pos": "TE", "ros": 6.0, "starter": False},
               {"player_id": "13", "name": "Spare Back", "pos": "RB", "ros": 7.0, "starter": False}]
        p = self.plan([depth], drops=two, stream=True)
        self.assertEqual([(s["add"]["name"], s["drop"]["name"]) for s in p["steps"] if s["fallback_of"] is None],
                         [("Depth Back", "Spare End"), ("Washington", "Spare Back")])
        self.assertEqual([s["order"] for s in p["steps"]], list(range(1, len(p["steps"]) + 1)))
        self.assertLessEqual(p["spend"], p["faab_left"])
        p = self.plan([self.row("t", "Starting End", "TE", "starter now", 6.0, 1.5, bid=5)], stream=True)
        self.assertEqual([s["add"]["name"] for s in p["steps"]], ["Starting End"])

    def test_a_switch_the_plan_refused_is_listed(self):
        out = StreamDrops().out([])
        out["defense"]["pivot"][0]["importance_pivot"] = {"value_dollars": 0.2, "why": "Worth $0 to you."}
        out["defense"]["advice"] = [{"kind": "pivot", "player_id": "WAS"}]
        p = waivers.build_plan(out, [], [], {"DEF": self.market})
        self.assertEqual((p["steps"], p["refused"]), ([], ["WAS"]))


class FutureNeedsASign(unittest.TestCase):
    """"Future" is a rising projection or keeper value above $0; a rookie alone is a bench player."""

    def test_the_class(self):
        import bid_value
        wk = [{"week": 13, "starts": False, "p_start": 0.0, "gain": 0.0}, {"week": 14, "starts": False, "p_start": 0.1, "gain": 0.2}]
        self.assertFalse(bid_value.future_sign(False, 0.0))
        self.assertFalse(bid_value.future_sign(False, 0.04))        # shows as "future $0.0" on the row
        self.assertTrue(bid_value.future_sign(False, 0.3))
        self.assertTrue(bid_value.future_sign(True, 0.0))
        self.assertEqual(bid_value.classify(wk, 13, bid_value.future_sign(False, 0.0)), "bench")
        self.assertEqual(bid_value.classify(wk, 13, bid_value.future_sign(True, 0.0)), "future")

    def test_a_rookie_with_a_flat_projection_has_no_sign(self):
        flat = {w: 7.5 for w in range(13, 18)}
        for pos, exp in (("WR", 0), ("TE", 0), ("QB", 0), ("RB", 3)):
            self.assertFalse(waivers.future_signal({"position": pos, "years_exp": exp}, flat, 13), pos)
        up = {13: 6.0, 14: 6.0, 15: 9.0, 16: 9.0, 17: 9.0}
        self.assertTrue(waivers.future_signal({"position": "TE", "years_exp": 4}, up, 13))

    def test_importance_calls_a_rookie_bench_without_one(self):
        import bid_value
        slots = ["QB", "RB", "WR", "TE", "FLEX"]
        roster = [{"id": i, "pos": pos, "weekly": {13: v, 14: v}, "p_play": 1.0, "sd": 1.0}
                  for i, pos, v in (("q", "QB", 20.0), ("r", "RB", 15.0), ("w", "WR", 14.0), ("t", "TE", 12.0),
                                    ("f", "WR", 13.0), ("d", "TE", 3.0))]
        cand = {"id": "c", "pos": "TE", "weekly": {13: 5.0, 14: 5.0}, "p_play": 1.0, "sd": 1.0}
        kw = dict(drop_id="d", slots=slots, current=13, faab_left=100, market={"likely": 1}, sims=0)
        for sign, fut, cls in ((False, 0.0, "bench"), (True, 0.0, "future"), (False, 5.0, "future")):
            imp = bid_value.importance(roster, cand, future_signal=sign, future_pts=fut, **kw)
            self.assertEqual(imp["class"], cls, (sign, fut))
            self.assertEqual(imp["future_dollars"] > 0 or sign, cls == "future")


class DropListUsesTheBoardsLineup(unittest.TestCase):
    def test_board_lineup(self):
        ps = [{"id": "a", "suggested": "start"}, {"id": "b", "suggested": "bench"}, {"id": "q", "suggested": "start"}]
        self.assertEqual(waivers.board_lineup(ps, {"a", "b"}), {"a", "q"})        # Sleeper starts b; the board benches him
        self.assertEqual(waivers.board_lineup([{"id": "a"}, {"id": "b"}], {"b"}), {"b"})   # no lineup: Sleeper's

    def test_a_player_sleeper_starts_and_the_board_benches_is_a_bench_drop(self):
        seen = {}
        real = waivers.build_plan

        def spy(out, drops, *a, **kw):
            seen["drops"] = drops
            return real(out, drops, *a, **kw)
        with mock.patch.object(waivers, "build_plan", spy):
            b = build_board(fixtures.inputs())
            benched = {p["id"] for p in b["players"] if p.get("suggested") == "bench"}
            pid = next(d["player_id"] for d in seen["drops"] if d["player_id"] in benched)
            inp = fixtures.inputs()
            inp.starters = list(inp.starters) + [pid]
            b = build_board(inp)
        self.assertEqual(next(p for p in b["players"] if p["id"] == pid)["suggested"], "bench")
        self.assertFalse(next(d for d in seen["drops"] if d["player_id"] == pid)["starter"])
        starts = {p["id"] for p in b["players"] if p.get("suggested") == "start"}
        self.assertTrue(all(d["starter"] == (d["player_id"] in starts) for d in seen["drops"]))


class SameMethodForMineAndFreeAgents(unittest.TestCase):
    """My K/DEF and a free-agent K/DEF go through the same steps: our K/DEF model's weeks x k,
    then next week from our matrix on that week's game."""

    @staticmethod
    def fake_values(week, wk):
        out = {}
        for pid, pos in (("10", "K"), ("22", "K"), ("AAA", "DEF"), ("DDD", "DEF")):
            v = 8.0 if week == wk else 11.0
            out[pid] = {"healthy": v, "mean": v, "p_play": 1.0, "value": v, "own": v, "sleeper": v,
                        "base": 6.0, "intercept": 0.0, "design": "own model", "factors": []}
        return out

    def test_identical_inputs_identical_rest_of_season(self):
        weekly = {5: 7.0, 6: 6.5, 7: None, 8: 7.2, 15: 8.0, 16: 7.5, 17: 7.0}
        ctx = SimpleNamespace(matrix_values={"X": {"base": 6.0, "healthy": 7.5, "mean": 7.5},
                                             "Y": {"base": 6.0, "healthy": 7.5, "mean": 7.5}},
                              next_values={"X": {"healthy": 9.0}, "Y": {"healthy": 9.0}},
                              ros=Ctx.ros.__get__(object()))
        a, b = waivers.kdef_ros_live(ctx, "X", weekly, 5), waivers.kdef_ros_live(ctx, "Y", weekly, 5)
        self.assertEqual(a, b)
        self.assertEqual(a["weekly"][6], 9.0)                       # next week: our matrix on that game
        self.assertEqual(a["weekly"][5], round(7.0 * 7.5 / 6.0, 1))   # this week's k on every other week
        self.assertIsNone(a["weekly"][7])
        self.assertTrue(a["next_direct"])

    def test_an_out_kicker_is_priced_by_the_curve_on_both_sides(self):
        """Mine is his card; a free agent goes through priced_ros with his injury: an Out kicker is on
        the status curve on either side, never delivered and never left raw (review, 2 Dec 2026)."""
        def build(status):
            inp = fixtures.inputs()
            inp.matrix = object()
            wk = inp.week
            if status:
                for pid in ("10", "22"):
                    inp.sleeper_players[pid].update(injury_status=status, injury_body_part="Groin")
            ctx, seen, real = Ctx(inp), {}, waivers.priced_ros

            def spy(c, ret, pid, sp, ros, *a, **k):
                out = real(c, ret, pid, sp, ros, *a, **k)
                if pid in ("10", "22"):
                    seen.setdefault(pid, []).append(((a[1:2] or [None])[0], out))
                return out
            with mock.patch("matrix.live", side_effect=lambda U, s, w, sp=None: (self.fake_values(w, wk), {})), \
                    mock.patch.object(waivers, "priced_ros", side_effect=spy):
                b = build_board(inp, ctx)
            return b, {p["id"]: p for p in b["players"]}, seen
        b, me, seen = build(None)
        self.assertIn("delivery", me["10"]["ros"])
        self.assertEqual(b["waivers"]["kicker"]["mine"]["ros"], me["10"]["ros"]["value"])
        self.assertTrue(all("delivery" in out for _, out in seen["22"]))
        b, me, seen = build("Out")
        self.assertTrue(me["10"]["ros"].get("p_back") and "delivery" not in me["10"]["ros"])
        self.assertEqual(b["waivers"]["kicker"]["mine"]["ros"], me["10"]["ros"]["value"])
        self.assertTrue(seen.get("22"))
        for status, out in seen["22"]:
            self.assertEqual(status, "Out")
            self.assertTrue(out.get("p_back") and "delivery" not in out)

    def test_free_agent_valued_like_my_rostered_kdef(self):
        inp = fixtures.inputs()
        inp.matrix = object()
        wk = inp.week
        ctx = Ctx(inp)
        with mock.patch("matrix.live", side_effect=lambda U, s, w, sp=None: (self.fake_values(w, wk), {})):
            b = build_board(inp, ctx)
        km, dm = shared(ctx, "kdef", lambda: None)
        me = {p["id"]: p for p in b["players"]}
        sps = inp.sleeper_players
        # Mine as the board publishes it (model.build_board) = the shared helper on our K/DEF model.
        mine_def = waivers.kdef_ros_live(ctx, "AAA", dm.ros("AAA", wk)["weekly"], wk)
        self.assertEqual(me["AAA"]["ros"]["value"], mine_def["value"])
        self.assertTrue(me["AAA"]["ros"].get("next_direct") and mine_def["next_direct"])
        self.assertEqual(b["waivers"]["defense"]["mine"]["ros"], mine_def["value"])
        mine_k = waivers.kdef_ros_live(ctx, "10", km.ros("10", sps["10"], "AAA", wk)["weekly"], wk)
        self.assertEqual(me["10"]["ros"]["value"], waivers.delivered(ctx, mine_k, "K", wk)["value"])   # a K is delivered
        self.assertEqual(me["10"]["ros"]["weekly_if_plays"], mine_k["weekly"])
        # The free agents get the same steps, next week from our matrix included.
        fa_def = waivers.kdef_ros_live(ctx, "DDD", dm.ros("DDD", wk)["weekly"], wk)
        self.assertEqual(fa_def["weekly"][wk + 1], 11.0)
        c = next(c for c in b["waivers"]["defense"]["pivot"] if c["player_id"] == "DDD")
        self.assertEqual(c["ros_from_week"], wk)
        self.assertEqual(c["ros"], fa_def["value"])
        fa_k = waivers.kdef_ros_live(ctx, "22", km.ros("22", sps["22"], "BBB", wk)["weekly"], wk)
        ck = next(c for c in b["waivers"]["kicker"]["pivot"] if c["player_id"] == "22")
        self.assertEqual(ck["ros"], waivers.delivered(ctx, fa_k, "K", wk)["value"])
        self.assertEqual(fa_k["weekly"][wk + 1], 11.0)


class SwitchWaitsForMyGame(unittest.TestCase):
    """A rest-of-season switch who can't play for me this week replaces mine only from next week:
    the claim waits until mine's game this week is over, so mine's points this week aren't
    thrown away, and the plan never leaves me without a defense this week. Live case, Mon 30 Nov:
    my DEF plays Monday night; the switch played Sunday."""

    market = {"uncontested": {"n": 20, "median": 1, "max": 10},
              "contested": {"n": 20, "median": 8, "p75": 11, "max": 18}}
    runs = ["2026-11-30T15:06:00Z", "2026-12-02T15:06:00Z", "2026-12-03T15:06:00Z"]
    tm = {"daily": True, "runs_utc": runs, "runs_sast": ["Mon 17:06", "Wed 17:06", "Thu 17:06"],
          "next_run_utc": runs[0], "next_run_sast": "Mon 17:06"}

    def block(self, mine_ko="2026-12-01T01:15:00Z", this_week=None, from_week=13):
        ko = datetime.fromisoformat(mine_ko.replace("Z", "+00:00")) if mine_ko else None
        mine = {"id": "TB", "name": "Bucs", "this_week": 7.5, "ros": 6.0, "playoff_avg": 6.2, "bye": None,
                "locked": False, "game_utc": mine_ko,
                "game_over_utc": (ko + waivers.GAME_LENGTH).isoformat().replace("+00:00", "Z") if ko else None}
        ne = {"player_id": "NE", "name": "Patriots", "team": "NE", "this_week": this_week, "ros": 8.5,
              "my_ros": 6.0, "ros_from_week": from_week, "playoff_avg": 8.0, "opp": "X",
              "availability": {"status": "waivers", "runs_utc": [] if this_week is None else self.runs[:1]}}
        return {"mine": mine, "stream": [] if this_week is None else [ne], "pivot": [ne],
                "advice": [{"kind": "pivot", "player_id": "NE"}]}

    def plan(self, blk, tm=None):
        return waivers.claim_plan(blk, "DEF", self.market, 48, [], set(), blk["stream"], "Mon 17:06", faab=48,
                                  tm=self.tm if tm is None else tm)

    def test_claim_waits_for_the_first_run_after_my_game(self):
        blk = self.block()
        p = self.plan(blk)
        (st,) = p["steps"]
        self.assertEqual((st["add"]["id"], st["drop"]["id"]), ("NE", "TB"))
        self.assertEqual(st["run_utc"], self.runs[1])             # Wednesday: after Monday night, not Monday 17:06
        self.assertEqual(st["run_sast"], "Wed 17:06")
        self.assertIn("after Bucs's game", st["if"])
        self.assertEqual(st["gain_week"], 0.0)                     # never -7.5: mine still plays this week
        self.assertEqual(st["from_week"], 13)
        # Whatever happens to the claim, mine starts this week.
        outs = waivers.def_outcomes(blk, p["steps"])
        self.assertEqual({o["start_def"] for o in outs}, {"Bucs"})
        self.assertEqual({o["week_pts"] for o in outs}, {7.5})
        won = next(o for o in outs if "Patriots wins" in o["if"])
        self.assertIn("Patriots replaces Bucs from Week 13", won["roster"])

    def test_no_wait_once_my_game_is_over_or_on_bye(self):
        # Mine played Sunday: Monday's run is after his game, so claim at the next run.
        st = self.plan(self.block(mine_ko="2026-11-29T18:00:00Z"))["steps"][0]
        self.assertIsNone(st["run_utc"])
        self.assertIsNone(st["if"])
        self.assertEqual(st["gain_week"], 0.0)
        # Mine on bye (no game this week): nothing to wait for.
        st = self.plan(self.block(mine_ko=None))["steps"][0]
        self.assertIsNone(st["run_utc"])
        self.assertIsNone(st["if"])

    def test_no_run_after_my_game_listed_still_waits(self):
        tm = {**self.tm, "runs_utc": self.runs[:1], "runs_sast": ["Mon 17:06"]}
        st = self.plan(self.block(), tm=tm)["steps"][0]
        self.assertIsNone(st["run_utc"])
        self.assertIn("Claim at the first run, after Bucs's game", st["if"])
        self.assertEqual(st["gain_week"], 0.0)

    def test_switch_who_plays_this_week_claims_now(self):
        """He replaces mine this week too: no wait, and this week's gain is counted as before."""
        st = self.plan(self.block(this_week=9.0, from_week=12))["steps"][0]
        self.assertIsNone(st["run_utc"])
        self.assertIsNone(st["if"])
        self.assertEqual(st["gain_week"], 1.5)

    def test_build_board_records_my_game_end(self):
        inp = fixtures.inputs()
        wk = inp.week
        _move_game(inp, wk, "DDD", "2026-10-08", "Thursday", "20:15")
        ctx = Ctx(inp)
        b = build_board(inp, ctx)
        mine = b["waivers"]["defense"]["mine"]
        ko = ctx.cur.games[("AAA", wk)]["kickoff"]
        self.assertEqual(mine["game_over_utc"], waivers.iso(ko + waivers.GAME_LENGTH))
        # No plan step drops my DEF for a switch who can't play this week before mine's game is over.
        for s in b["waivers"]["plan"].get("steps", []):
            if s["drop"]["id"] == "AAA" and s["this_week"] is None and s.get("run_utc"):
                self.assertGreaterEqual(s["run_utc"], mine["game_over_utc"])


class LaterRunsTellTooLateFromNextWeek(unittest.TestCase):
    """At a later run, only a one-week stream is too late; a rest-of-season claim whose game this
    week has gone is repeated (now helping from next week), and a claim planned for a later run
    isn't repeated before that run."""

    runs = SwitchWaitsForMyGame.runs

    def test_later_runs(self):
        tm = {"daily": True, "runs_utc": self.runs, "runs_sast": ["Mon", "Wed", "Thu"]}
        piv = {"kind": "claim", "add": {"id": "NE", "name": "Patriots"}, "drop": {"name": "Bucs"}, "bid": 19,
               "gain_ros": 2.5, "this_week_only": False, "run_utc": self.runs[1]}
        top = {"kind": "claim", "add": {"id": "50", "name": "Target"}, "drop": {"name": "Warren"}, "bid": 3,
               "gain_ros": 2.0, "this_week_only": False}
        stream = {"kind": "claim", "add": {"id": "WAS", "name": "Washington"}, "drop": {"name": "Spare"}, "bid": 2,
                  "gain_ros": None, "this_week_only": True}
        out = {"timing": tm, "defense": {"pivot": [{"player_id": "NE", "availability": {"runs_utc": []}}],
                                         "stream": [{"player_id": "WAS", "availability": {"runs_utc": self.runs[:1]}}]}}
        rows = [{"player_id": "50", "availability": {"runs_utc": []}, "importance": {"class": "starter now"},
                 "gain": 2.0, "name": "Target", "pos": "RB", "team": "CLE", "bid": {"suggested": 3},
                 "drop": {"name": "Warren"}}]
        res = waivers.later_runs(out, [piv, top, stream], rows)
        wed, thu = res
        self.assertEqual(wed["too_late"], ["Washington"])               # a one-week stream: too late
        self.assertEqual([x["name"] for x in wed["retry"]], ["Target"])  # Patriots is first claimed at this run
        self.assertTrue(wed["retry"][0]["from_next_week"])
        self.assertEqual([x["name"] for x in thu["retry"]], ["Patriots", "Target"])
        self.assertTrue(all(x["from_next_week"] for x in thu["retry"]))
        self.assertNotIn("Patriots", thu["too_late"])


# The no-timeline rule's curves, fixed for these tests (the fitted ones: waivers.status_curves):
# the chance a player with that status is back by his team's j-th game after this week.
CURVES = {"Out": [0.0, 0.25, 0.5, 0.75, 0.875, 0.875, 0.875, 0.875, 0.875],
          "Doubtful": [0.0, 0.5, 0.75, 0.875, 0.875, 0.875, 0.875, 0.875, 0.875],
          "IR": [0.0] * 9}                                # a reserve list: later weeks count 0
REAL_CURVES = waivers.status_curves                      # the fitted ones (an lru_cache)
HALF = {"Out": [0.0] + [0.5] * 8, "Doubtful": [0.0] + [0.5] * 8, "IR": [0.0] * 9}   # the constants before Dec 2026


def _fixed_curves(test, curves=None):
    patch = mock.patch.object(waivers, "status_curves", lambda: curves or CURVES)
    patch.start()
    test.addCleanup(patch.stop)


def _report_rules(inp, pid, status="Out"):
    """The week's final injury report lists him with this status: the premise of the "ruled out for
    the next game, no game missed" tests here. Without a ruling, a Sleeper Out or Doubtful after
    his game is left over from that game (returns.HURT: tests/test_hurt_last_game.py and
    tests/test_hurt_this_week.py), whatever the injury."""
    name, pos, team = fixtures.PLAYERS[pid]
    inp.injuries.append({"season": str(fixtures.SEASON), "week": str(inp.week), "team": team,
                         "gsis_id": fixtures.GSIS[pid], "full_name": name, "position": pos,
                         "report_primary_injury": inp.sleeper_players[pid].get("injury_body_part") or "Knee",
                         "report_status": status, "practice_status": "DNP"})


def _every_drop_listed():
    """waivers.drop_candidates_by_cost listing every candidate, not the first 3: for tests that read one
    player's drop row, so the fixture's other drop costs (which move with the model's numbers: the RB
    share split, 25 Dec 2026, put "2" ahead of "9") never decide whether his row is there. The order and
    the start-weeks filter are unchanged."""
    real = waivers.drop_candidates_by_cost
    return mock.patch.object(waivers, "drop_candidates_by_cost",
                             lambda drop_all, wk, n=3, **k: real(drop_all, wk, max(n, len(drop_all)), **k))


def _card(pid="p", pos="WR", pts=12.0, team="AAA", status=None, **kw):
    """A board card as model.build_board leaves it (Week 12; AAA's bye is Week 14)."""
    card = {"id": pid, "pos": pos, "team": team, "exp_pts": pts, "mean_pts": pts, "healthy_pts": pts,
            "bye": False, "on_ir": False, "injury": {"status": status},
            "ros": {"value": pts, "weekly": {w: (None if w == 14 else pts) for w in range(12, 18)}}}
    card.update(kw)
    return card


class LineupEntryLaterWeeks(unittest.TestCase):
    """waivers.lineup_entry (my lineup's later weeks, for bids): ros.weekly first, an explicit
    fallback that never turns a valued player into 0, and the one no-timeline injury rule
    (waivers.absent_weeks) that trades.py uses too (code review 30 Nov 2026, TK-1 / BM-3). Since
    Dec 2026 the rule is the measured return by status, game by game, not two constants."""

    byes = {"AAA": {14}}

    def setUp(self):
        _fixed_curves(self)

    def later(self, card):
        w = waivers.lineup_entry(card, 12, self.byes)["weekly"]
        return [w[k] for k in (13, 14, 15, 16, 17)]

    def test_ros_weekly_is_the_first_choice(self):
        self.assertEqual(self.later(_card()), [12.0, None, 12.0, 12.0, 12.0])
        strs = _card(ros={"weekly": {str(w): 9.0 for w in range(12, 18)}})    # a board read back from JSON
        self.assertEqual(self.later(strs), [9.0] * 5)
        e = waivers.lineup_entry(_card(pts=12.0), 12, self.byes)
        self.assertEqual((e["id"], e["pos"], e["weekly"][12]), ("p", "WR", 12.0))

    def test_qb_on_bye_without_weekly_is_not_zero_for_the_rest_of_the_season(self):
        # No number this week (bye) and no ros.weekly: his rest-of-season value a week stands in.
        qb = _card("q", "QB", None, bye=True, ros={"value": 18.0})
        w = waivers.lineup_entry(qb, 12, {"AAA": {12}})["weekly"]
        self.assertEqual(w, {12: None, 13: 18.0, 14: 18.0, 15: 18.0, 16: 18.0, 17: 18.0})
        # With the card's ros.weekly (Ctx.ros_live gives a QB on bye his later weeks) that is used.
        qb = _card("q", "QB", None, bye=True, ros={"value": 18.0, "weekly": {12: None, 13: 17.0, 14: 19.0}})
        w = waivers.lineup_entry(qb, 12, {"AAA": {12}})["weekly"]
        self.assertEqual((w[12], w[13], w[14], w[15]), (None, 17.0, 19.0, None))

    def test_fallback_order_without_ros_weekly(self):
        self.assertEqual(self.later(_card(ros=None)), [12.0, None, 12.0, 12.0, 12.0])           # this week's mean
        self.assertEqual(self.later(_card(ros={}, mean_pts=None, healthy_pts=11.0)), [11.0, None, 11.0, 11.0, 11.0])
        self.assertEqual(self.later(_card(ros={}, mean_pts=None, healthy_pts=None, exp_pts=7.0)),
                         [7.0, None, 7.0, 7.0, 7.0])
        self.assertEqual(self.later(_card(ros={"value": 5.0}, mean_pts=None, healthy_pts=None, exp_pts=None)),
                         [5.0, None, 5.0, 5.0, 5.0])
        # Only a player we have no value for anywhere counts 0.
        self.assertEqual(self.later(_card(ros=None, mean_pts=None, healthy_pts=None, exp_pts=None)),
                         [0.0, None, 0.0, 0.0, 0.0])

    def test_my_qbs_bye_week_does_not_make_a_free_agent_qb_a_season_long_starter(self):
        import bid_value
        slots = ["QB", "RB", "WR"]
        cards = [_card("q", "QB", None, team="BBB", bye=True, ros={"value": 20.0}),
                 _card("r", "RB", 14.0, team="BBB"), _card("w", "WR", 13.0, team="BBB")]
        roster = [waivers.lineup_entry(c, 12, {"BBB": {12}}) for c in cards]
        cand = {"id": "c", "pos": "QB", "weekly": {w: 16.0 for w in range(12, 18)}}
        weeks = bid_value.lineup_impact(roster, cand, None, slots, 12, sims=50)["weeks"]
        self.assertEqual([x["week"] for x in weeks if x["starts"]], [12])     # the bye only, not Weeks 13-17
        self.assertEqual([x["week"] for x in weeks if x["fills_hole"]], [12])

    def test_one_no_timeline_rule_by_status_qbs_included(self):
        # Weeks 13, 15, 16 and 17 are his team's games 1-4 after this week (Week 14 is the bye).
        for pos in ("WR", "QB"):
            self.assertEqual(self.later(_card(pos=pos, status="IR")), [0.0, None, 0.0, 0.0, 0.0], pos)
            self.assertEqual(self.later(_card(pos=pos, status="Out")), [3.0, None, 6.0, 9.0, 10.5], pos)
            self.assertEqual(self.later(_card(pos=pos, status="Doubtful")), [6.0, None, 9.0, 10.5, 10.5], pos)
            self.assertEqual(self.later(_card(pos=pos, status="Questionable")), [12.0, None, 12.0, 12.0, 12.0], pos)
        # By status, not by slot: a healthy player parked in my IR slot keeps his later weeks, one
        # who is Out there counts as any Out player (the league allows Out on IR), as on any roster.
        self.assertEqual(self.later(_card(on_ir=True)), [12.0, None, 12.0, 12.0, 12.0])
        self.assertEqual(self.later(_card(on_ir=True, status="Out")), [3.0, None, 6.0, 9.0, 10.5])
        self.assertEqual(waivers.lineup_entry(_card(on_ir=True), 12, self.byes)["weekly"][12], 0.0)   # can't start now
        # The fallback level gets the same rule.
        self.assertEqual(self.later(_card(ros=None, status="Out")), [3.0, None, 6.0, 9.0, 10.5])
        # This week is his chance of playing x value, set once: the rule doesn't touch it again.
        self.assertEqual(waivers.lineup_entry(_card(status="Doubtful", exp_pts=3.0), 12, self.byes)["weekly"][12], 0.0)
        self.assertEqual(waivers.lineup_entry(_card(status="Questionable", exp_pts=7.0), 12, self.byes)["weekly"][12], 7.0)

    def test_a_return_curve_comes_first(self):
        curve = {"value": 4.0, "weekly": {12: 0.0, 13: 2.0, 14: None, 15: 6.0, 16: 9.0, 17: 10.0},
                 "p_back": {12: 0.0, 13: 0.2, 15: 0.5, 16: 0.8, 17: 0.9}}
        self.assertEqual(self.later(_card(status="IR", on_ir=True, ros=curve)), [2.0, None, 6.0, 9.0, 10.0])

    def test_the_rule_lives_in_one_place(self):
        """trades.py and lineup_entry both call waivers.absent_share: breaking it changes both."""
        import trades
        self.assertNotIn("LONG_OUT", vars(trades))
        self.assertFalse(hasattr(trades, "_p_later"))
        with mock.patch.object(waivers, "absent_share", lambda status, j=1: 0.25):
            self.assertEqual(self.later(_card(status="IR")), [3.0, None, 3.0, 3.0, 3.0])
            ctx = SimpleNamespace(ros_live=lambda pid, sp, wk: {"weekly": {12: 12.0, 13: 12.0}},
                                  live_values=lambda pid, team: (None, None, None))
            sp = {"position": "QB", "team": "AAA", "injury_status": "IR"}
            self.assertEqual(trades.ros_weekly(ctx, SimpleNamespace(week=12), "q", sp), {12: 3.0, 13: 3.0})


class DropsUseTheNoTimelineRule(unittest.TestCase):
    """waivers.as_drop, the one place a drop's value is set (code review 30 Nov 2026, TK-1
    follow-up): one of my players who is ruled out with no return timeline of his own is judged as
    a drop by the rule trades and bids use (waivers.absent_ros / absent_weeks), so a target and
    his drop are compared like for like. An Out player with no curve counted in full as a drop
    while trades and bids discounted him. The rule is the measured return by status, game by game
    (Dec 2026); before, later weeks counted half (Out, Doubtful) or nothing (a reserve list)."""

    @classmethod
    def setUpClass(cls):
        cls.ctx = Ctx(fixtures.inputs())

    def setUp(self):
        _fixed_curves(self)
        # These tests read a drop's value off the listed candidates; "9" starts in a later week once
        # back, which keeps him off that list (drop_candidates_by_cost), so here nobody starts later.
        p = mock.patch.object(waivers.DropCost, "starts", lambda self, pid: [])
        p.start()
        self.addCleanup(p.stop)

    def drop(self, **kw):
        card = _card(**kw)
        return card, waivers.as_drop(self.ctx, card, 12)

    def test_out_with_no_return_timeline_counts_by_the_status_curve_and_nothing_this_week(self):
        card, d = self.drop(status="Out", p_play=0.0)
        self.assertEqual(d["ros"]["weekly"], {12: 0.0, 13: 3.0, 14: None, 15: 6.0, 16: 9.0, 17: 10.5})
        self.assertEqual(d["ros"]["value"], self.ctx.ros(d["ros"]["weekly"])["value"])
        self.assertEqual((d["ros"]["absent"], d["ros"]["before_absent"]), ("Out", 12.0))
        said = d["flags"][-1]["text"]
        # One wording for a chance (model.back_by), with the weeks of his team's games 1 and 3 after this
        # one (Week 14 is a bye, so no game): the numbers those weeks are counted by.
        self.assertEqual(said, "Out, no timeline: 25% back by Week 13, 75% by Week 16.")
        self.assertEqual((d["ros"]["p_back"][13], d["ros"]["p_back"][16]), (0.25, 0.75))
        # A week the schedule in hand doesn't reach is left out, never guessed; with none, the games in words.
        self.assertEqual(waivers.absent_text("Out", [17]), "Out, no timeline: 25% back by Week 17.")
        self.assertEqual(waivers.absent_text("Out", [16, 17]), "Out, no timeline: 25% back by Week 16.")
        self.assertEqual(waivers.absent_text("Doubtful"), "Doubtful, no timeline: 50% back by the next game, 88% by the third.")
        # The card is not changed: lineup_entry applies the rule to it, and twice is once too many.
        self.assertEqual(card["ros"]["weekly"][13], 12.0)
        self.assertEqual(card["ros"]["value"], 12.0)
        self.assertNotIn("flags", card)
        # Doubtful: its own curve later, this week by his chance of playing.
        dd = self.drop(status="Doubtful", p_play=0.25)[1]["ros"]["weekly"]
        self.assertEqual((dd[12], dd[13], dd[15]), (3.0, 6.0, 9.0))
        # Not a constant: a later week counts more than the next one, and never half of each.
        self.assertLess(d["ros"]["weekly"][13], 6.0)
        self.assertGreater(d["ros"]["weekly"][17], 6.0)

    def test_a_reserve_list_counts_nothing(self):
        """A reserve list, a suspension, or not with the team: no later week counts. The measured
        return from a reserve list is not used (returns.served_curve: worse than 0 on points)."""
        _fixed_curves(self, {**CURVES, "IR": REAL_CURVES.__wrapped__()["IR"]})   # the served one, from the file
        for status in ("IR", "PUP", "NFI", "Sus", "Suspended", "COV", "DNR", "NA"):
            _, d = self.drop(status=status, p_play=0.0)
            self.assertEqual([d["ros"]["weekly"][w] for w in (12, 13, 15, 16, 17)], [0.0] * 5, status)
            self.assertEqual(d["ros"]["value"], 0.0, status)
            self.assertEqual(d["ros"]["absent"], "IR")
            self.assertEqual(d["flags"][-1]["text"], f"{status} with no return timeline: his later weeks count 0")
            self.assertEqual([waivers.absent_share(status, j) for j in (1, 4, 8, 99)], [0.0] * 4, status)

    def test_healthy_or_on_a_return_curve_is_the_card_itself(self):
        for kw in ({}, {"status": "Questionable"}):     # healthy: his own weeks, later ones delivered once
            card, d = self.drop(**kw)
            self.assertEqual(d["ros"]["weekly_if_plays"], card["ros"]["weekly"], kw)
            self.assertFalse(waivers.is_priced(d["ros"]), kw)
            self.assertEqual(d.get("flags") or [], card.get("flags") or [], kw)
            self.assertIs(waivers.as_drop(self.ctx, d, 12), d, kw)
        card, d = self.drop(ros=None, status="Out")
        self.assertIs(d, card)
        curve = {"value": 4.0, "weekly": {12: 0.0, 13: 2.0, 14: None, 15: 6.0, 16: 9.0, 17: 10.0},
                 "p_back": {12: 0.0, 13: 0.2, 15: 0.5, 16: 0.8, 17: 0.9}}
        card, d = self.drop(status="IR", ros=curve)                           # returns.py comes first
        self.assertIs(d, card)
        card, d = self.drop(status="Out", ros={**curve, "none_missed": True})  # and with no game missed
        self.assertIs(d, card)

    def test_same_weeks_as_trades_and_bids(self):
        import trades
        for status, p_play in (("Out", 0.0), ("IR", 0.0), ("Doubtful", 0.0), (None, 1.0)):
            card, d = self.drop(status=status, p_play=p_play)
            bid = waivers.lineup_entry(d, 12, {"AAA": {14}})["weekly"]      # the priced card, as on the board
            stub = SimpleNamespace(ros_live=lambda pid, sp, wk: card["ros"],
                                   live_values=lambda pid, team: ({"mean": 12.0, "healthy": 12.0, "p_play": p_play},) * 2 + (None,))
            sp = {"position": "WR", "team": "AAA", "injury_status": status}
            trade = trades.ros_weekly(stub, SimpleNamespace(week=12), "p", sp)
            self.assertEqual(d["ros"]["weekly"], trade, status)
            self.assertEqual(waivers.sim_weeks(d["ros"]), bid, status)      # if he plays: the simulation draws missed games

    def test_a_coachs_decision_is_not_an_absence_in_any_path(self):
        """Out or Doubtful for a reason that isn't an injury (a coach's decision, a personal
        matter, rest) is not an absence, as returns.ruled_out_state reads it: the curve was
        measured on injuries, so his later weeks count in full as a drop, in a bid and in a trade.
        This week he still can't play. Before, any "Out" read the injury curve here (a kicker Out
        on a coach's decision went from 8.2 to about 2 the next week)."""
        import trades
        import delivery
        plays = [12.0, None, 12.0, 12.0, 12.0]
        # in full = as a healthy kicker's: delivered, never the injury curve
        full = [None if v is None else round(v * delivery.delivery("K", w - 12), 2) for w, v in zip((13, 14, 15, 16, 17), plays)]
        for status in ("Out", "Doubtful"):
            for why in ("Coach's Decision", "Not injury related - personal matter", "Resting Player"):
                self.assertIsNone(waivers.status_class(status, why), why)
                card = _card(pos="K", injury={"status": status, "body_part": why}, p_play=0.0)
                d = waivers.as_drop(self.ctx, card, 12)                                          # drop
                self.assertFalse(waivers.is_priced(d["ros"]), why)
                self.assertEqual([d["ros"]["weekly_if_plays"][w] for w in (13, 14, 15, 16, 17)], plays, why)
                self.assertEqual([d["ros"]["weekly"][w] for w in (13, 14, 15, 16, 17)], full, why)
                self.assertEqual(waivers.lineup_entry(card, 12, {"AAA": {14}})["weekly"][13], 12.0, why)   # an undelivered card
                bid = waivers.lineup_entry(d, 12, {"AAA": {14}})["weekly"]                       # bid
                self.assertEqual([bid[w] for w in (13, 14, 15, 16, 17)], plays, why)             # if he plays
                self.assertEqual(bid[12], 0.0)                                                   # not this week
                stub = SimpleNamespace(ros_live=lambda pid, sp, wk: card["ros"],
                                       live_values=lambda pid, team: (None, None, None))
                sp = {"position": "K", "team": "AAA", "injury_status": status, "injury_body_part": why}
                trade = trades.ros_weekly(stub, SimpleNamespace(week=12), "p", sp)                # trade
                self.assertEqual([trade[w] for w in (13, 14, 15, 16, 17)], full, why)
            # With an injury, or with no reason given (the rule as Sleeper's Out alone reads it),
            # the curve applies in every path.
            for body in ("Knee", None):
                self.assertEqual(waivers.status_class(status, body), status)
                card = _card(pos="K", injury={"status": status, "body_part": body}, p_play=0.0)
                self.assertLess(waivers.as_drop(self.ctx, card, 12)["ros"]["weekly"][13], 12.0)
                self.assertLess(waivers.lineup_entry(card, 12, {"AAA": {14}})["weekly"][13], 12.0)
                sp = {"position": "K", "team": "AAA", "injury_status": status, "injury_body_part": body}
                stub = SimpleNamespace(ros_live=lambda pid, sp, wk: card["ros"],
                                       live_values=lambda pid, team: (None, None, None))
                self.assertLess(trades.ros_weekly(stub, SimpleNamespace(week=12), "p", sp)[13], 12.0)
        # A reserve list or a suspension counts 0 whatever the reason given.
        for status in ("IR", "Sus"):
            self.assertEqual(waivers.status_class(status, "Personal"), "IR")
            card = _card(pos="K", injury={"status": status, "body_part": "Personal"}, p_play=0.0)
            self.assertEqual(waivers.as_drop(self.ctx, card, 12)["ros"]["weekly"][13], 0.0)

    def test_the_rule_is_absent_share(self):
        with mock.patch.object(waivers, "absent_share", lambda status, j=1: 0.25):
            self.assertEqual(self.drop(status="Out", p_play=0.0)[1]["ros"]["weekly"][13], 3.0)
        with mock.patch.object(waivers, "absent_share", lambda status, j=1: 1.0):   # the old way: in full
            card, d = self.drop(status="Out", p_play=0.0)
            self.assertEqual(d["ros"]["weekly"][13], card["ros"]["weekly"][13])

    @needs_assets("data/returns_params.json")
    def test_the_curves_are_the_fitted_models(self):
        """absent_share reads the fitted model (data/returns_params.json): the status cells with no
        game missed; a reserve list counts 0 though its curve is fitted (returns.served_curve). The
        constants in the code stand in only without a model file, and must stay the fitted values."""
        import returns
        with mock.patch.object(waivers, "status_curves", REAL_CURVES.__wrapped__):
            fitted = waivers.status_curves()
            model = returns.ReturnModel(returns.load_params())
            for c in ("Out", "Doubtful", "IR"):
                self.assertEqual(fitted[c], returns.status_curve(model, c))
                self.assertEqual(fitted[c], sorted(fitted[c]), c)             # monotone
                for a, b in zip(waivers.DEFAULT_STATUS_CURVES[c], fitted[c]):
                    self.assertAlmostEqual(a, b, delta=0.02, msg=c)
            self.assertEqual(fitted["IR"], [0.0] * 9)                        # a reserve list: nothing
            self.assertEqual(waivers.DEFAULT_STATUS_CURVES["IR"], [0.0] * 9)
            measured = model.curve({"status": "IR", "missed": 0, "ir_served": 0, "ir_confirmed": True,
                                    "pos": "?", "body": "?"})
            self.assertEqual(measured[:4], [0.0] * 4)                        # fitted (the 4-game minimum,
            self.assertGreater(measured[8], 0.3)                             # then a real return), not served
            self.assertLess(fitted["Out"][1], 0.5)                           # not "half of every week"
            self.assertGreater(fitted["Out"][4], 0.5)
            self.assertEqual(waivers.absent_share("Out", 3), fitted["Out"][3])
            self.assertEqual(waivers.absent_share("Out", 99), fitted["Out"][-1])
            self.assertEqual([waivers.absent_share(x, 2) for x in (None, "Questionable")], [1.0, 1.0])
            with mock.patch.object(returns, "load_params", lambda: None):     # no model file
                self.assertEqual(REAL_CURVES.__wrapped__(), waivers.DEFAULT_STATUS_CURVES)

    @LINE_ESTIMATE_OFF
    @needs_assets("data/returns_params.json")
    def test_build_values_my_out_player_on_his_own_return_curve(self):
        """Through waivers.build on the synthetic league: "9" (Out, knee, played Week 4, on my
        bench) has missed no game. Since Dec 2026 returns.py has a state for him, so he is on a
        return curve, as a drop too: not on the no-timeline rule, and never on a constant."""
        inp = fixtures.inputs()
        _report_rules(inp, "9")
        ctx = Ctx(inp)
        raw = ctx.ros_live("9")["weekly"]                                     # before any absence rule
        # Our model's call (review S2, 11 Dec 2026): from the week his p_back reaches 50% he is my
        # starter in DropCost's lineup, so he is no bench drop and not listed ...
        self.assertNotIn("9", [r["player_id"] for r in build_board(inp, Ctx(inp))["waivers"]["drop_candidates"]])
        # ... this test is about the drop row's pricing on his curve, so it reads the chance-scaled weeks.
        with mock.patch.object(waivers, "later_if_plays", lambda v, pb: v), _every_drop_listed():
            b = build_board(inp, ctx)
        card = next(p for p in b["players"] if p["id"] == "9")
        self.assertEqual(card["injury"]["status"], "Out")
        back = card["ros"]["p_back"]
        self.assertTrue(card["ros"]["none_missed"])
        self.assertEqual([back[w] for w in sorted(back)], sorted(back.values()))   # more likely back each week
        self.assertLess(back[inp.week + 1], 0.5)
        self.assertGreater(back[17], 0.9)
        # Each later week is his value x the chance he is back by it, once (not the curve twice,
        # nor the curve and the no-timeline rule).
        for w in range(inp.week + 1, 18):
            self.assertAlmostEqual(card["ros"]["weekly"][w], raw[w] * back[w], delta=0.06 + 0.006 * raw[w], msg=w)
        self.assertEqual(card["ros"]["weekly"][inp.week], 0.0)                # this week: mean x chance of playing
        self.assertIs(waivers.as_drop(ctx, card, inp.week), card)
        rows = {r["player_id"]: r for r in b["waivers"]["drop_candidates"]}
        self.assertEqual(rows["9"]["ros"], card["ros"]["value"])
        self.assertIn("Ruled out: Out (knee), no game missed yet", rows["9"]["reason"])
        self.assertNotRegex(rows["9"]["reason"], "no (return )?timeline")
        # On his curve he is worth more than half of every week: no longer my first drop, and a
        # target is compared with whichever drop it does beat on that drop's one number.
        self.assertNotEqual(b["waivers"]["drop_candidates"][0]["player_id"], "9")
        self.assertTrue(b["waivers"]["targets"])
        for t in b["waivers"]["targets"]:
            self.assertEqual(t["drop"]["ros"], round(rows[t["drop"]["player_id"]]["ros"], 2))
            # the ROS bar against the drop's one number (rule 8); the row's gain is his start weeks' (11 Dec)
            self.assertGreaterEqual(t["ros"] - t["drop"]["ros"], waivers.MIN_GAIN - 0.01)
        # A healthy player of mine is untouched.
        ace = next(p for p in b["players"] if p["id"] == "1")
        self.assertNotIn("p_back", ace["ros"])
        self.assertEqual(ace["ros"]["weekly_if_plays"], ctx.ros_live("1")["weekly"])
        # Not a constant: half of every later week (the rule before) is a different number.
        half = ctx.ros({w: (None if v is None else (0.0 if w == inp.week else v * 0.5)) for w, v in raw.items()})["value"]
        self.assertGreater(abs(card["ros"]["value"] - half), 0.3)

    @needs_assets("data/returns_params.json")
    def test_the_no_timeline_rule_only_when_no_state_can_be_built(self):
        """The fallback is for a player returns.py can build no state for. Here: no model file
        (returns_context None), and no state for him (returns.ruled_out_state broken)."""
        import returns

        def nine(**patches):
            inp = fixtures.inputs()
            _report_rules(inp, "9")
            ctx = Ctx(inp)
            with contextlib.ExitStack() as stack:
                # the drop row's pricing on the chance-scaled weeks (S2 would make him a starter, unlisted)
                stack.enter_context(mock.patch.object(waivers, "later_if_plays", lambda v, pb: v))
                stack.enter_context(_every_drop_listed())
                for module, name in ((waivers, "waivers"), (returns, "returns")):
                    for attr, fn in patches.get(name, {}).items():
                        stack.enter_context(mock.patch.object(module, attr, fn))
                b = build_board(inp, ctx)
            card = next(p for p in b["players"] if p["id"] == "9")
            return ctx, inp, card, {r["player_id"]: r for r in b["waivers"]["drop_candidates"]}["9"]

        for patches in ({"waivers": {"returns_context": lambda *_: None}},
                        {"returns": {"ruled_out_state": lambda *a, **k: None}}):
            ctx, inp, card, row = nine(**patches)
            # Since Dec 2026 the card itself is priced, once (model.build_board: waivers.price_card),
            # and the drop is the card.
            self.assertEqual(card["ros"]["absence_rule"]["source"], "status_curve")
            self.assertIs(waivers.as_drop(ctx, card, inp.week), card)
            want = card["ros"]
            self.assertEqual(want["absent"], "Out")
            self.assertEqual(row["ros"], want["value"])
            raw = ctx.ros_live("9")["weekly"]
            later = [w for w in sorted(want["weekly"]) if w > inp.week and want["weekly"][w] is not None]
            # The note's first number is his team's next game's, in the one wording for a chance.
            self.assertIn(f"Out, no timeline: {waivers.back_by(waivers.absent_share('Out', 1), later[0])}, ", row["reason"])
            self.assertEqual(waivers.pct(want["p_back"][later[0]]), waivers.pct(waivers.absent_share("Out", 1)))
            self.assertAlmostEqual(want["weekly"][later[0]], raw[later[0]] * CURVES["Out"][1], delta=0.011)
            self.assertAlmostEqual(want["weekly"][later[2]], raw[later[2]] * CURVES["Out"][3], delta=0.011)
            self.assertEqual(want["p_back"][later[0]], CURVES["Out"][1])
        # With a state, the fallback is not used at all: breaking it changes nothing for him.
        _, _, card, row = nine()
        _, _, card2, row2 = nine(waivers={"absent_ros": lambda *a, **k: None})
        self.assertIn("p_back", card["ros"])
        self.assertEqual((row["ros"], row["reason"]), (row2["ros"], row2["reason"]))

    def test_spare_kicker_is_the_absent_one(self):
        """Two kickers, the better one on a reserve list: the healthy one is kept and the absent one
        is the spare, worth nothing (he was the kept one, and the healthy kicker the drop)."""
        hurt = _card("k1", "K", 10.0, status="IR", p_play=0.0, name="Hurt Kicker")
        fit = _card("k2", "K", 8.0, team="BBB", name="Fit Kicker")
        spares = waivers.spare_kdef(self.ctx, [waivers.as_drop(self.ctx, p, 12) for p in (hurt, fit)], 12)
        self.assertEqual([(x["id"], x["spare_of"], x["ros"]["value"]) for x in spares], [("k1", "Fit Kicker", 0.0)])
        # Worth nothing: the words say so, never "adds 0.0 a week over him" (28 Dec 2026, Week 16 boards).
        txt = next(f["text"] for f in spares[0]["flags"] if f["code"] == "spare")
        self.assertIn("Hurt Kicker adds nothing over him", txt)
        self.assertNotRegex(txt, StreamOffWords.NEG_OVER)
        raw = waivers.spare_kdef(self.ctx, [hurt, fit], 12)                   # without the rule
        self.assertEqual([x["id"] for x in raw], ["k2"])

    def test_build_measures_the_spare_against_the_kicker_who_can_play(self):
        """Through waivers.build: I hold two kickers and the better one ("10") is on a reserve list."""
        def drops(status):
            inp = fixtures.inputs()
            inp.roster_players = list(inp.roster_players) + ["22"]
            inp.waiver["rosters"][0] = {**inp.waiver["rosters"][0], "players": list(inp.roster_players)}
            inp.sleeper_players["10"].update(injury_status=status)
            return build_board(inp)["waivers"]["drop_candidates"]
        self.assertEqual(drops(None)[0]["player_id"], "22")                   # both fit: the lesser one is the spare
        hurt = drops("IR")[0]
        self.assertEqual((hurt["player_id"], hurt["ros"]), ("10", 0.0))
        self.assertIn("spare K: Foot November is better", hurt["reason"])


class TargetsUseTheDropsRule(unittest.TestCase):
    """A free-agent target goes through the absence rule my drops go through (code review 30 Nov
    2026: targets were composed apart, so a Doubtful free agent counted in full against my
    discounted drop): returns.py's curve where it has a state for him, else the no-timeline rule."""

    WK = fixtures.WEEK

    @staticmethod
    def board(status, body="Knee", **patches):
        """The fixture board with free agent "20" (Free Lima, WR) given an injury status."""
        inp = fixtures.inputs()
        inp.sleeper_players["20"].update(injury_status=status, injury_body_part=body)
        for pid in ("9", "20"):          # both ruled on by the week's report (9 is Out on Sleeper)
            _report_rules(inp, pid, inp.sleeper_players[pid]["injury_status"])
        ctx = Ctx(inp)
        with contextlib.ExitStack() as stack:
            for attr, fn in patches.items():
                stack.enter_context(mock.patch.object(waivers, attr, fn))
            b = build_board(inp, ctx)
        w = b["waivers"]
        row = next((t for t in w["targets"] + w["returns_demoted"] if t["player_id"] == "20"), None)
        return inp, ctx, b, row

    @classmethod
    def rb21_starts_once(cls):
        """A real start week for the healthy free-agent back "21" (fixtures.rb21_starts_once)."""
        return fixtures.rb21_starts_once(cls.WK)

    @needs_assets("data/returns_params.json")
    def test_a_ruled_out_free_agent_is_on_the_curve_my_out_player_is_on(self):
        """Same position, status and body part as my "9" (WR, Out, knee, no game missed): the same
        chance of being back by each game, applied once to his own weeks."""
        with self.rb21_starts_once():
            inp, ctx, b, row = self.board("Out")
        ret = waivers.returns_context(ctx, inp)
        shares = {}
        for pid in ("9", "20"):
            sp = inp.sleeper_players[pid]
            prof = ctx.profile(pid, sp)
            raw = ctx.skill_ros_live(prof, pid, self.WK)
            new, note = waivers.returns_adjust(ret, prof, raw, 1.0, sp["full_name"], self.WK, 0.0)
            self.assertTrue(new["none_missed"], pid)
            self.assertIn("no game missed yet", note)
            self.assertEqual(new["weekly"][self.WK], 0.0)                     # this week: mean x chance of playing
            games = [w for w in sorted(new["p_back"]) if w > self.WK and raw["weekly"][w] is not None]
            shares[pid] = [new["p_back"][w] for w in games][:8]               # by game, byes apart
            for w in games:
                self.assertAlmostEqual(new["weekly"][w], raw["weekly"][w] * new["p_back"][w],
                                       delta=0.06 + 0.006 * raw["weekly"][w])
        self.assertEqual(shares["9"], shares["20"])
        # Through the board: he is a stash on that value, with the reason; the healthy free agent
        # beside him is untouched.
        self.assertIsNotNone(row)
        self.assertLess(row["ros"], row["ros_before_returns"])
        self.assertIn("no game missed yet", " ".join(row.get("notes") or [row.get("note", "")]))
        healthy = next(t for t in b["waivers"]["targets"] if t["player_id"] == "21")
        self.assertIsNone(healthy["ros_before_returns"])
        self.assertFalse(healthy["stash"])

    @needs_assets("data/returns_params.json")
    def test_a_stash_must_be_likely_back_by_week_15(self):
        """An injured free agent is a stash only when he is at least STASH_MIN_PLAYOFF likely to
        be back by the first playoff week; below it he is not a target at all."""
        row = self.board("Out")[3]
        self.assertIsNotNone(row)
        self.assertTrue(row["stash"])
        with mock.patch.object(waivers, "STASH_MIN_PLAYOFF", 1.01):          # nobody is that sure
            self.assertIsNone(self.board("Out")[3])
        with mock.patch.object(waivers, "STASH_MIN_PLAYOFF", 0.0):
            self.assertIsNotNone(self.board("Out")[3])
        self.assertEqual(waivers.STASH_MIN_PLAYOFF, 0.3)

    @needs_assets("data/returns_params.json")
    def test_this_week_is_not_scaled_twice(self):
        """A Doubtful free agent's number this week is our value x his chance of playing (the
        matrix's value: 16 x 0.25). The curve prices the weeks after it, not this one again (its
        game 0 is about 0: nobody Doubtful plays), and the later weeks are scaled once."""
        value = {"value": 4.0, "mean": 16.0, "healthy": 16.0, "base": 16.0, "p_play": 0.25}
        real = waivers.returns_context

        def with_matrix_row(ctx, inp):
            ctx.matrix_values = {**(getattr(ctx, "matrix_values", None) or {}), "20": value}
            return real(ctx, inp)

        inp, ctx, b, row = self.board("Doubtful", returns_context=with_matrix_row)
        self.assertIsNotNone(row)
        self.assertEqual(row["this_week"], 4.0)
        prof = ctx.profile("20", inp.sleeper_players["20"])
        raw = ctx.skill_ros_live(prof, "20", self.WK)
        new, _ = waivers.returns_adjust(real(ctx, inp), prof, raw, 1.0, "Free Lima", self.WK, value["value"])
        self.assertEqual(new["weekly"][self.WK], 4.0)
        self.assertLess(new["p_back"][self.WK], 0.05)
        for w in range(self.WK + 1, 18):
            if raw["weekly"][w] is not None:
                self.assertAlmostEqual(new["weekly"][w], raw["weekly"][w] * new["p_back"][w],
                                       delta=0.06 + 0.006 * raw["weekly"][w], msg=w)
        self.assertEqual(new["value"], ctx.ros(new["weekly"])["value"])
        # Left to the curve (no value handed in), this week would count about nothing.
        bare, _ = waivers.returns_adjust(real(ctx, inp), prof, raw, 1.0, "Free Lima", self.WK)
        self.assertLess(bare["weekly"][self.WK], 0.5)

    def test_a_doubtful_free_agent_with_no_state_gets_the_no_timeline_rule(self):
        """No model file: no state can be built, so the fallback applies to the target as it does
        to my drop. He counted in full before."""
        curves = {"status_curves": lambda: CURVES, "returns_context": lambda *_: None}
        inp, ctx, b, row = self.board("Doubtful", **curves)
        full_inp, full_ctx, _, full = self.board(None, **curves)
        self.assertIsNotNone(row)
        self.assertIsNotNone(full)
        raw = ctx.skill_ros_live(ctx.profile("20", inp.sleeper_players["20"]), "20", self.WK)
        want = waivers.absent_ros(ctx, raw, "Doubtful", self.WK, None)
        with mock.patch.object(waivers, "status_curves", lambda: CURVES):
            want = waivers.absent_ros(ctx, raw, "Doubtful", self.WK, None)
        first = row.get("ros_from_week", self.WK)
        later = {w: v for w, v in want["weekly"].items() if w >= first}
        self.assertAlmostEqual(row["ros"], ctx.ros(later)["value"], delta=0.011)
        self.assertLess(row["ros"], full["ros"])
        self.assertIn("Doubtful, no timeline: ", " ".join(row.get("notes") or [row.get("note", "")]))
        # Breaking the rule for targets: he counts in full again.
        _, _, _, broken = self.board("Doubtful", **{**curves, "absent_ros": lambda *a, **k: None})
        self.assertEqual(broken["ros"], full["ros"])

    def test_a_free_agent_out_on_a_coachs_decision_counts_in_full(self):
        """The fallback reads the reason with the status, as drops, bids and trades do: a free
        agent Doubtful on a coach's decision (no model file, so the fallback alone decides) is
        valued as a healthy one; with an injury he is on the curve. (An Out free agent with no
        return state of his own is not a target at all.)"""
        curves = {"status_curves": lambda: CURVES, "returns_context": lambda *_: None}
        full = self.board(None, **curves)[3]
        coach = self.board("Doubtful", body="Coach's Decision", **curves)[3]
        hurt = self.board("Doubtful", body="Knee", **curves)[3]
        self.assertEqual(coach["ros"], full["ros"])
        self.assertIsNone(coach["ros_before_returns"])
        self.assertLess(hurt["ros"], full["ros"])

    def test_questionable_or_healthy_is_untouched(self):
        for status in ("Questionable", None):
            inp, ctx, b, row = self.board(status)
            self.assertIsNotNone(row, status)
            self.assertIsNone(row["ros_before_returns"], status)
            raw = ctx.skill_ros_live(ctx.profile("20", inp.sleeper_players["20"]), "20", self.WK)
            self.assertEqual(row["ros_from_week"], self.WK, status)
            raw = waivers.delivered(ctx, raw, inp.sleeper_players["20"]["position"], self.WK)
            self.assertEqual(row["ros"], round(raw["value"], 2), status)       # his own weeks, delivered once
            self.assertFalse(row["stash"], status)


class KDefByeKeepsItsScale(unittest.TestCase):
    """waivers.kdef_ros_live on a bye week: the matrix has no row this week, so k (the matrix's
    view of him over our K/DEF model) comes from next week's row. Before, the later weeks were
    scaled a week before the bye, unscaled on the bye and scaled again the week after."""

    raw = {13: 6.0, 14: None, 15: 7.0, 16: 8.0, 17: 5.0}       # our K/DEF model's weeks; bye in Week 14

    @staticmethod
    def row(mean, base):
        return {"healthy": mean, "mean": mean, "base": base}

    def ctx(self, this=None, nxt=None):
        return SimpleNamespace(matrix_values={"X": this} if this else {}, next_values={"X": nxt} if nxt else {},
                               ros=Ctx.ros.__get__(SimpleNamespace()))

    def test_same_later_weeks_the_week_before_the_bye_and_on_it(self):
        k = 1.25                                                               # the matrix rates him 25% over
        before = waivers.kdef_ros_live(self.ctx(this=self.row(7.5, 6.0)), "X", self.raw, 13)
        on_bye = waivers.kdef_ros_live(self.ctx(nxt=self.row(8.75, 7.0)),
                                       "X", {w: v for w, v in self.raw.items() if w >= 14}, 14)
        self.assertEqual(before["weekly"], {13: 7.5, 14: None, 15: 8.8, 16: 10.0, 17: 6.2})
        self.assertIsNone(on_bye["weekly"][14])
        for w in (16, 17):
            self.assertEqual(on_bye["weekly"][w], before["weekly"][w], w)
            self.assertEqual(on_bye["weekly"][w], round(self.raw[w] * k, 1), w)
        self.assertEqual(on_bye["weekly"][15], 8.8)                            # next week: the matrix on that game
        self.assertTrue(on_bye["next_direct"])
        # ...and the week after the bye (a row again this week): still the same weeks.
        after = waivers.kdef_ros_live(self.ctx(this=self.row(8.75, 7.0)),
                                      "X", {w: v for w, v in self.raw.items() if w >= 15}, 15)
        self.assertEqual([after["weekly"][w] for w in (16, 17)], [before["weekly"][w] for w in (16, 17)])

    def test_k_is_clipped_as_everywhere(self):
        on_bye = waivers.kdef_ros_live(self.ctx(nxt=self.row(21.0, 7.0)), "X", {14: None, 15: 7.0, 16: 8.0}, 14)
        self.assertEqual(on_bye["weekly"][16], 12.0)                           # matrix.scale: at most 1.5

    def test_without_next_weeks_row_the_bye_weeks_stand(self):
        on_bye = waivers.kdef_ros_live(self.ctx(), "X", {14: None, 15: 7.0, 16: 8.0}, 14)
        self.assertEqual(on_bye["weekly"], {14: None, 15: 7.0, 16: 8.0})
        self.assertFalse(on_bye["next_direct"])

    def test_a_week_with_a_game_still_scales_from_this_weeks_row(self):
        # This week's row decides when he plays this week, whatever next week's says.
        r = waivers.kdef_ros_live(self.ctx(this=self.row(6.0, 6.0), nxt=self.row(14.0, 7.0)), "X",
                                  {13: 6.0, 14: 7.0, 15: 8.0}, 13)
        self.assertEqual(r["weekly"], {13: 6.0, 14: 14.0, 15: 8.0})
        # No row this week though he plays (nothing to scale by): unscaled, as before.
        r = waivers.kdef_ros_live(self.ctx(nxt=self.row(14.0, 7.0)), "X", {13: 6.0, 14: 7.0, 15: 8.0}, 13)
        self.assertEqual(r["weekly"], {13: 6.0, 14: 14.0, 15: 8.0})

    def test_through_the_board_with_a_matrix_that_disagrees(self):
        """build_board on the synthetic league (AAA's K "10" and defense are on bye in Week 14),
        with a matrix that rates every K/DEF 1.5x our K/DEF model."""
        import model
        value = lambda v, base: {"healthy": v, "mean": v, "p_play": 1.0, "value": v, "own": v, "sleeper": None,  # noqa: E731
                                 "base": base, "neutral": None, "intercept": 0.0, "design": "own model", "factors": []}

        def build(week):
            inp = fixtures.inputs(week=week, with_waivers=False)
            inp.matrix = SimpleNamespace(id_map=dict(fixtures.GSIS), f=SimpleNamespace(cache_dir=None))
            games = {(t, int(g["week"])) for g in inp.schedule if int(g["season"]) == inp.season
                     for t in (g["home_team"], g["away_team"])}

            def live(U, season, wk, sleeper_players=None, only=None):
                out = {}
                for pid in ["10", "22"] + fixtures.TEAMS:
                    team = inp.sleeper_players[pid]["team"]
                    if (team, wk) in games:
                        out[pid] = value(9.0, 6.0)
                return out, {"rows": 1, "importance": {}, "choice": {}}
            ctx = Ctx(inp)
            with mock.patch("matrix.live", side_effect=live), mock.patch("matrix.live_pregame", return_value={}):
                b = build_board(inp, ctx)
            return ctx, {p["id"]: p for p in b["players"]}
        _, before = build(13)
        ctx, bye = build(14)
        km, dm = model.shared(ctx, "kdef", lambda: None)
        for pid, raw in (("10", km.ros("10", ctx.inp.sleeper_players["10"], "AAA", 14)), ("AAA", dm.ros("AAA", 14))):
            self.assertTrue(bye[pid]["bye"], pid)
            import delivery
            w = delivery.if_plays(bye[pid]["ros"])        # if he plays: the horizon differs between the builds
            for later in (16, 17):
                self.assertEqual(w[later], delivery.if_plays(before[pid]["ros"])[later], (pid, later))
                self.assertEqual(w[later], round(raw["weekly"][later] * 1.5, 1), (pid, later))
            self.assertEqual(w[15], 9.0)


class ImportanceIsBounded(unittest.TestCase):
    """waivers.build runs the full bid_value.importance (300 simulated lineups a week left, about
    0.09 s) on a bounded number of RB/WR/TE rows (code review 30 Nov 2026: an Out player became the
    cheapest drop at half his value, 92 free agents beat him where 30 had, and the owner's board
    took 6 s longer; a reserve-list player on the bench, worth 0, would make nearly every free
    agent a row). Over waivers.IMPORTANCE_ROWS, a short simulation (QUICK_SIMS) ranks the rows and
    only the best get the full one; the rows the page shows and the plan's claim always have it."""

    # Nine more free agents beside the fixture's "20" and "21": eleven rows that beat my cheapest drop.
    # The bound is what is tested here, so the cheapest drop ("9", Out) is held at what made eleven
    # rows: half of every later week, the no-timeline constants before Dec 2026 (he is on a return
    # curve now, worth more, and fewer free agents beat him).
    POOL = {str(30 + i): (f"Pool P{i}", ("WR", "RB", "TE")[i % 3], ("BBB", "CCC", "DDD")[i % 3]) for i in range(9)}
    USAGE = {pid: [(1, 6 + int(pid) - 30, .4, 0) if pos == "RB" else (3 + (int(pid) - 30) % 5, 0, .5, 0)] * 4
             for pid, (_, pos, _) in POOL.items()}

    @classmethod
    def build(cls, cap=None, shown=None, importance=None, second_look=None, inp=None, pool=False, short=None,
              listing=False, sg=None):
        """The fixture board's waivers: (waivers block, every bid_value.importance call, every row
        build_plan was given). listing: the real listing gate (plays_for_me); sg: start_week_gain's
        stand-in (default the token below)."""
        import bid_value
        calls, rows, real, real_plan = [], [], bid_value.importance, waivers.build_plan

        def spy(roster, cand, drop_id, slots, current, faab_left, market, **kw):
            fn = importance or real
            calls.append({"id": cand["id"], "sims": kw.get("sims"), "weeks": kw.get("weeks"),
                          "again": lambda sims: real(roster, cand, drop_id, slots, current, faab_left, market,
                                                     **{**kw, "sims": sims})})
            return fn(roster, cand, drop_id, slots, current, faab_left, market, **kw)

        def plan(out, drops, skill_rows, market):
            rows.extend(skill_rows)
            return real_plan(out, drops, skill_rows, market)

        more = cls.POOL if pool else {}
        # The cut's mechanism is tested on the pool as it was before 11 Dec 2026 ("an add counts only
        # if he plays for me", tests/test_waivers_plays.py): every row is kept and screened in, each
        # later week worth a token 0.01 lineup points over what he'd add, so the bench rows that load
        # the cut stay rows here.
        real_sg = waivers.start_week_gain

        def token(dc, drop_id, add, first):
            return {**{w: 0.01 for w in range(max(first, fixtures.WEEK + 1), waivers.LAST_REG_WEEK + 1)},
                    **{w: v for w, v in real_sg(dc, drop_id, add, first).items() if v}}
        gate = waivers.plays_for_me if listing else (lambda r: bool(r.get("importance")))
        # The pool's token rows model the list before 1 Jan 2027 too (every row has a reason, none a gamble).
        with mock.patch.object(waivers, "plays_for_me", gate), \
                mock.patch.object(waivers, "add_reason", lambda *a, **k: {"kind": "start_now", "text": "", "to": ""}), \
                mock.patch.object(waivers, "start_week_gain", sg or token), \
                mock.patch.dict(fixtures.PLAYERS, more), mock.patch.dict(fixtures.GSIS, {q: f"00-00{int(q):05d}" for q in more}), \
                mock.patch.dict(fixtures.USAGE, cls.USAGE if pool else {}), \
                mock.patch.object(bid_value, "importance", spy), mock.patch.object(waivers, "build_plan", plan), \
                mock.patch.object(waivers, "returns_context", lambda *_: None), \
                mock.patch.object(waivers, "status_curves", lambda: HALF), \
                mock.patch.object(waivers, "IMPORTANCE_ROWS", cap or waivers.IMPORTANCE_ROWS), \
                mock.patch.object(waivers, "QUICK_ROWS", short or waivers.QUICK_ROWS), \
                mock.patch.object(waivers, "TARGET_ROWS", shown or waivers.TARGET_ROWS), \
                mock.patch.object(waivers, "SECOND_LOOK", waivers.SECOND_LOOK if second_look is None else second_look):
            inp = inp or fixtures.inputs()
            w = build_board(inp)["waivers"]
        # importance_for swallows its errors into a warning: none of these builds may raise one.
        assert not [x for x in inp.warnings if "Bid importance unavailable" in x], inp.warnings
        return w, calls, rows

    @staticmethod
    def runs(calls, sims):
        """The RB/WR/TE rows bid_value.importance ran for at this many draws, in order."""
        return [c["id"] for c in calls if c["id"] not in ("22", "DDD") and c["sims"] == sims]

    def test_a_pool_within_the_cap_is_simulated_in_full(self):
        import bid_value
        self.assertGreaterEqual(waivers.IMPORTANCE_ROWS, waivers.TARGET_ROWS)
        # The bound itself: at most 2 x IMPORTANCE_ROWS full simulations a board (about 0.09 s each).
        self.assertLessEqual(waivers.IMPORTANCE_ROWS, 3 * waivers.TARGET_ROWS)
        self.assertLessEqual(waivers.QUICK_ROWS * waivers.QUICK_SIMS, waivers.IMPORTANCE_ROWS * bid_value.N_SIMS)
        self.assertGreater(waivers.QUICK_ROWS, waivers.IMPORTANCE_ROWS)
        self.assertLess(waivers.QUICK_SIMS, bid_value.N_SIMS)
        w, calls, rows = self.build()
        self.assertEqual([t["player_id"] for t in w["targets"]], ["20", "21", "23"])   # 11 Dec 2026: no ROS bar against the drop ("23" was under it)
        self.assertEqual(w["targets"], rows)
        for t in w["targets"]:
            self.assertNotIn("quick", t["importance"])
        self.assertEqual(self.runs(calls, bid_value.N_SIMS), ["20", "21", "23"])   # once each...
        self.assertEqual(self.runs(calls, waivers.QUICK_SIMS), [])           # ...and no ranking pass

    def test_over_the_cap_what_the_page_shows_does_not_change(self):
        """Twelve rows, four simulated in full up front, three shown: the rows shown, their
        importance blocks and the plan are those of the build that simulates all twelve."""
        import bid_value
        full, all_calls, all_rows = self.build(pool=True)
        self.assertEqual(len(all_rows), 12)
        self.assertEqual(sorted(self.runs(all_calls, bid_value.N_SIMS)), sorted(r["player_id"] for r in all_rows))
        w, calls, rows = self.build(pool=True, cap=4, shown=3)
        self.assertEqual(w["targets"], full["targets"][:3])
        self.assertEqual(w["plan"]["steps"], full["plan"]["steps"])
        self.assertEqual([r["player_id"] for r in rows[:3]], [r["player_id"] for r in all_rows[:3]])
        # The cost: every row ranked on the short simulation, at most 4 + 4 on the full one.
        self.assertEqual(sorted(self.runs(calls, waivers.QUICK_SIMS)), sorted(r["player_id"] for r in all_rows))
        sims = self.runs(calls, bid_value.N_SIMS)
        self.assertEqual(len(sims), len(set(sims)))                           # nobody twice
        self.assertGreaterEqual(len(sims), 4)
        self.assertLess(len(sims), 8)
        # A row left on the short simulation says so, and carries the same block for the page.
        quick = [r for r in rows if r["importance"].get("quick")]
        self.assertEqual(len(quick), 12 - len(sims))
        self.assertEqual({r["player_id"] for r in quick}, {r["player_id"] for r in rows} - set(sims))
        by = {r["player_id"]: r for r in all_rows}
        for r in quick:
            sim = by[r["player_id"]]["importance"]
            self.assertEqual(set(r["importance"]), set(sim) | {"quick"})
            # This week is today's projections in both: exact.
            self.assertEqual(r["importance"]["pts_over_lineup_week"], sim["pts_over_lineup_week"])
            self.assertEqual(r["importance"]["start_weeks"], sim["start_weeks"])
            self.assertEqual(r["bid"]["suggested"], r["importance"]["suggested"])
        for r in rows[:3]:
            self.assertNotIn("quick", r["importance"])

    def test_a_very_long_list_is_cut_at_todays_projections_first(self):
        """Twelve rows, six on the short simulation, three on the full one, two shown."""
        import bid_value
        full, _, all_rows = self.build(pool=True)
        w, calls, rows = self.build(pool=True, short=6, cap=3, shown=2)
        self.assertEqual(len(self.runs(calls, 0)), 12)                        # everyone, almost free
        short, sims = self.runs(calls, waivers.QUICK_SIMS), self.runs(calls, bid_value.N_SIMS)
        self.assertEqual(len(short), 6)
        self.assertLessEqual(set(sims[:3]), set(short))                       # the full one: the short one's best
        self.assertLessEqual(len(sims), 3 + 3)
        self.assertEqual(w["targets"], full["targets"][:2])
        self.assertEqual(w["plan"]["steps"], full["plan"]["steps"])
        self.assertEqual(len(rows), 12)                                       # every row still has its block
        self.assertTrue(all(r["importance"].get("quick") for r in rows if r["player_id"] not in sims))
        self.assertTrue(all("quick" not in r["importance"] for r in rows if r["player_id"] in sims))
        # Everyone who would start as things stand is kept by the first cut, whatever his gain.
        starts = {r["player_id"] for r in all_rows if r["importance"]["start_weeks"]}
        self.assertTrue(starts)
        self.assertLessEqual(starts, set(short))

    def test_a_quick_row_among_those_shown_gets_the_full_simulation(self):
        """The short simulation only sets the order to simulate in: a row it rated too low still
        ranks by its value, and once it is among the rows the page shows it is simulated in full."""
        import bid_value
        real = bid_value.importance

        def short_pass_is_wrong(roster, cand, *a, **kw):
            """On the short simulation three bench players look like the best rows on the board."""
            out = real(roster, cand, *a, **kw)
            if kw.get("sims") != waivers.QUICK_SIMS or cand["id"] not in ("36", "37", "38"):
                return out
            return {**out, "value_dollars": 90.0 + int(cand["id"]) / 100}

        full, _, all_rows = self.build(pool=True)
        self.assertEqual([r["player_id"] for r in all_rows[:2]], ["20", "21"])
        w, calls, rows = self.build(pool=True, cap=3, shown=2, importance=short_pass_is_wrong)
        sims = self.runs(calls, bid_value.N_SIMS)
        self.assertEqual(sims[:3], ["38", "37", "36"])                        # the short pass's best three...
        self.assertEqual(sorted(sims[3:]), ["20", "21"])                      # ...then the two that rank first after all
        self.assertEqual(w["targets"], full["targets"][:2])
        self.assertEqual(w["plan"]["steps"], full["plan"]["steps"])
        for r in rows[:2]:
            self.assertNotIn("quick", r["importance"])
        self.assertTrue(all(r["importance"].get("quick") for r in rows if r["player_id"] not in sims))

    def test_the_extra_simulations_are_bounded_too(self):
        import bid_value
        real = bid_value.importance

        def never_settles(roster, cand, *a, **kw):
            """In full, a row is worth nothing; on the short simulation it would lead the page."""
            out = real(roster, cand, *a, **kw)
            if kw.get("sims") == waivers.QUICK_SIMS:
                return {**out, "value_dollars": 50.0}
            return {**out, "class": "bench", "value_dollars": 0.0}

        w, calls, rows = self.build(pool=True, cap=2, shown=2, importance=never_settles)
        self.assertEqual(len(rows), 12)
        self.assertEqual(len(self.runs(calls, bid_value.N_SIMS)), 2 + 2)      # the cap, and as many again
        self.assertEqual(len(self.runs(calls, waivers.QUICK_SIMS)), 12)

    def test_the_plans_claim_always_has_the_full_simulation(self):
        import bid_value
        real = bid_value.importance

        def lima_sits(roster, cand, *a, **kw):
            """In full, "20" is worth $3 but only as a bench player (no claim); on the short
            simulation "21" starts later and is worth $2: he would be the plan's claim."""
            out = real(roster, cand, *a, **kw)
            if cand["id"] == "20" and kw.get("sims") == bid_value.N_SIMS:
                return {**out, "class": "bench", "value_dollars": 3.0, "pts_over_lineup": 0.0, "suggested": 0}
            if cand["id"] == "21":      # 11 Dec 2026: his later start weeks, on either pass (no depth rows)
                return {**out, "class": "starter soon", "value_dollars": 2.0, "pts_over_lineup": 2.0,
                        "weeks": [{**x, "gain": 0.2 if x["week"] > fixtures.WEEK else x["gain"]} for x in out["weeks"]]}
            return out

        w, calls, rows = self.build(cap=1, shown=1, importance=lima_sits)     # "21" is not the row shown
        self.assertEqual(self.runs(calls, bid_value.N_SIMS), ["20", "21"])
        step = w["plan"]["steps"][0]
        self.assertEqual(step["add"]["id"], "21")
        self.assertNotIn("quick", step["importance"])                         # the claim is on the full simulation
        t = next(r for r in rows if r["player_id"] == "21")
        self.assertEqual(t["bid"]["suggested"], t["importance"]["suggested"])
        self.assertIsNotNone(t["bid"]["market_suggested"])                    # applied once, not on top of itself
        self.assertEqual(step["importance"], t["importance"])

    def test_a_claim_for_this_week_only_is_never_simulated_and_is_unchanged(self):
        import bid_value
        w, calls, _ = self.build()
        streams = [c for c in calls if c["weeks"] == [5]]
        self.assertTrue(streams)
        for c in streams:
            self.assertEqual(c["sims"], 0)
            self.assertEqual(c["again"](0), c["again"](bid_value.N_SIMS))     # this week has no simulated part
        switches = [c for c in calls if c["id"] in ("22", "DDD") and c["weeks"] != [5]]
        self.assertTrue(switches)
        self.assertEqual({c["sims"] for c in switches}, {bid_value.N_SIMS})   # later weeks: simulated as before

    def second_look_inputs(self):
        """A free-agent back our own model rates far under the volume model: a second-look row."""
        inp = fixtures.inputs()
        inp.matrix = SimpleNamespace(id_map=dict(fixtures.GSIS), f=SimpleNamespace(cache_dir=None))
        row = {"healthy": 2.0, "mean": 2.0, "p_play": 1.0, "value": 2.0, "own": 2.0, "sleeper": None, "base": 10.0,
               "neutral": None, "intercept": 0.0, "design": "own model", "factors": []}
        return inp, lambda U, season, wk, sleeper_players=None, only=None: (
            {"21": dict(row)}, {"rows": 1, "importance": {}, "choice": {}})

    def test_second_look_importance_only_for_the_rows_shown(self):
        import bid_value
        inp, live = self.second_look_inputs()
        with mock.patch("matrix.live", side_effect=live), mock.patch("matrix.live_pregame", return_value={}):
            w, calls, _ = self.build(inp=inp)
            self.assertEqual([r["player_id"] for r in w["second_look"]], ["21"])
            row = w["second_look"][0]
            self.assertNotIn("quick", row["importance"])                      # the bid shown: the full simulation
            self.assertEqual(row["bid"]["suggested"], row["importance"]["suggested"])
            # 11 Dec 2026: the usage block is his listing gate (plays_for_me on the usage weeks' start
            # weeks), computed before the cut, on start-week gains: no quick simulation any more.
            self.assertNotIn("quick", row["importance_usage"])
            # No Sleeper number in the board JSON outside How this works, even unrendered (sweep, 3 Dec 2026).
            self.assertNotIn("Sleeper", row["note"])
            self.assertRegex(row["note"], r"^(Back from injury\. )?Usage model \d+\.\d/wk · blended \d+\.\d/wk\.$")
            # His target row (no ROS bar against the drop since 11 Dec 2026, so the blend's 2.0 is a row
            # here, where every row is kept), then the second look's gate and its row.
            self.assertEqual([c["sims"] for c in calls if c["id"] == "21"], [bid_value.N_SIMS] * 3)
            inp, live = self.second_look_inputs()
            w, calls, _ = self.build(inp=inp, second_look=0)                  # none shown: none computed
            self.assertEqual(w["second_look"], [])
            self.assertEqual(len([c for c in calls if c["id"] == "21"]), 1)    # his target row only

    def test_a_second_look_must_play_for_me(self):
        """Owner, 11 Dec 2026 ("Moves only improve the team if a player plays"): a second-look row
        passes the same listing gate as every row (plays_for_me on his usage weeks' start-week gain
        over the drop), so a back with no start week is not shown; one start week of 7 points is (owner,
        12 Dec 2026: the bar is MIN_GAIN a weighted week; was 5 points, 0.41 a week over the fixture's
        12.25 weighted weeks, now under the bar)."""
        wk = fixtures.WEEK
        for weeks, want in (({}, []), ({wk + 1: 5.0}, []), ({wk + 1: 7.0}, ["21"])):
            inp, live = self.second_look_inputs()
            with mock.patch("matrix.live", side_effect=live), mock.patch("matrix.live_pregame", return_value={}):
                w, _, _ = self.build(inp=inp, listing=True,
                                     sg=lambda dc, d, add, first, g=weeks: dict(g) if add[0] == "RB" else {})
            self.assertEqual([r["player_id"] for r in w["second_look"]], want, weeks)
            for r in w["second_look"]:
                self.assertGreaterEqual(r["importance_usage"]["pts_over_lineup"], waivers.MIN_GAIN)
                self.assertGreaterEqual(r["importance_usage"]["gain_wk"], waivers.MIN_GAIN)


class KeeperOnAWaiverRow(unittest.TestCase):
    """A listed free agent carries his keeper facts and the bid counts what he adds to my keepers
    (owner, 2 Dec 2026). The facts are keepers.pickup's; nothing is valued twice here."""

    def kc(self, fa):
        return {"fa": dict(fa)}

    def test_rows_carry_the_mark_but_k_and_def_do_not(self):
        facts = {"round": 10, "value": 4.2, "keepable": True, "needs_pick": None, "why": "drafted in round 11: round 10",
                 "gain": 4.2, "p_worth": 0.62, "option": 5.1, "possible": True}
        rows = [{"player_id": "w", "pos": "WR"}, {"player_id": "k", "pos": "K"}, {"player_id": "HOU", "pos": "DEF"}]
        waivers.mark_keepers(self.kc({"w": facts, "k": facts, "HOU": facts}), rows, {})
        self.assertEqual(rows[0]["keeper"], {k: facts[k] for k in ("round", "value", "keepable", "needs_pick", "why",
                                                                   "p_worth", "option", "possible")})
        self.assertNotIn("keeper", rows[1])
        self.assertNotIn("keeper", rows[2])
        waivers.mark_keepers(None, rows, {})                       # no keeper inputs: no mark, no error

    def test_the_words(self):
        k = {"round": 10, "value": 4.2, "keepable": True}
        self.assertEqual(waivers.keeper_mark(k), "keeps at a 10th (+4.2)")
        self.assertEqual(waivers.keeper_mark({**k, "round": 8}), "keeps at an 8th (+4.2)")
        self.assertIsNone(waivers.keeper_mark({**k, "value": -1.0}))
        self.assertIsNone(waivers.keeper_mark({**k, "keepable": False}))
        self.assertIsNone(waivers.keeper_mark(None))

    def test_the_bid_counts_the_gain_not_the_value(self):
        import bid_value
        slots = ["QB", "RB", "WR", "TE", "FLEX"]
        roster = [{"id": i, "pos": pos, "weekly": {13: v, 14: v}, "p_play": 1.0, "sd": 1.0}
                  for i, pos, v in (("q", "QB", 20.0), ("r", "RB", 15.0), ("w", "WR", 14.0), ("t", "TE", 12.0),
                                    ("f", "WR", 13.0), ("d", "WR", 3.0))]
        cand = {"id": "c", "pos": "WR", "weekly": {13: 5.0, 14: 5.0}, "p_play": 1.0, "sd": 1.0}
        kw = dict(drop_id="d", slots=slots, current=13, faab_left=100, market={"likely": 2, "p25": 0, "p75": 4}, sims=0)
        note = waivers.keeper_mark({"round": 10, "value": 4.2, "keepable": True})
        none = bid_value.importance(roster, cand, future_pts=0.0, future_note=note, **kw)     # doesn't beat my second
        some = bid_value.importance(roster, cand, future_pts=4.2, future_note=note, **kw)
        self.assertEqual((none["class"], none["future_dollars"]), ("bench", 0.0))
        self.assertNotIn("keeps at", none["why"])
        self.assertEqual(some["class"], "future")
        # Dollars: points x this season's dollars a lineup point x FUTURE_DISCOUNT, capped at FUTURE_CAP of FAAB.
        self.assertAlmostEqual(some["future_dollars"],
                               round(min(4.2 * some["dollars_per_point"] * bid_value.FUTURE_DISCOUNT,
                                         bid_value.FUTURE_CAP * 100), 1), delta=0.11)
        self.assertGreater(some["value_dollars"], none["value_dollars"])
        self.assertGreaterEqual(some["suggested"], none["suggested"])
        self.assertIn("keeps at a 10th (+4.2)", some["why"])

    def test_keeper_points_is_the_gain(self):
        kc = self.kc({"a": {"gain": 3.5}, "b": {"gain": 0.0}})
        self.assertEqual(waivers.keeper_points(kc, "a", {}), 3.5)
        self.assertEqual(waivers.keeper_points(kc, "b", {}), 0.0)
        self.assertEqual(waivers.keeper_points(None, "a", {}), 0.0)


if __name__ == "__main__":
    unittest.main()


class StreamCostsAndOneSlot(unittest.TestCase):
    """Rule 8, round of 2 Dec 2026: a one-week stream's drop must cost less over the rest of the season
    (and in keeper value) than the stream gains; each K/DEF step is measured on the roster after the
    steps above it; the K/DEF card says what the plan does; no drop means no stream."""

    market = StreamDrops.market
    cand = staticmethod(StreamDrops.cand)

    def block(self, mine_week=4.7, stream_week=9.1, pivot=None, bye=False):
        b = {"mine": {"id": "KC", "name": "Chiefs", "this_week": mine_week, "ros": 6.4, "playoff_avg": 7.2, "bye": bye},
             "stream": [self.cand("WAS", "Washington", stream_week, 6.6)],
             "pivot": [self.cand("WAS", "Washington", stream_week, 6.6)],
             "advice": [{"kind": "stream", "player_id": "WAS"}]}
        if pivot:
            b["pivot"] = [{**self.cand("PIT", "Pittsburgh", pivot, 8.5), "my_ros": 6.4}]
            b["stream"].append(b["pivot"][0])
            b["advice"].append({"kind": "pivot", "player_id": "PIT"})
        return b

    def test_a_benched_star_is_never_a_stream_drop(self):
        """A star the board benches this week (Out, on bye, behind an auto-sub) is not a starter, but his
        rest of season makes him dear: the cheap bench player goes instead, and with only the star, no stream."""
        star = {"player_id": "S", "name": "Star", "pos": "TE", "ros": 8.4, "starter": False,
                "cost": 54.6}                 # DropCost's lineup_cost: dear to the lineup in weeks to come
        cheap = {"player_id": "C", "name": "Cheap", "pos": "WR", "ros": 1.0, "starter": False, "cost": 2.0}
        blk = self.block()
        p = waivers.claim_plan(blk, "DEF", self.market, 48, [star, cheap], set(), blk["stream"], "Wed")
        self.assertEqual({s["drop"]["name"] for s in p["steps"]}, {"Cheap"})
        p = waivers.claim_plan(blk, "DEF", self.market, 48, [star], set(), blk["stream"], "Wed")
        self.assertEqual(p["steps"], [])
        self.assertTrue(p["stream_off"]["reason"].startswith("no bench player to drop ("), p["stream_off"])
        self.assertIn("Star", p["stream_off"]["reason"])

    def test_a_keeper_valued_bench_player_is_not_a_stream_drop(self):
        # keepers.keeper_loss, the option (worked out once a context: _losses).
        kc = {"rows": [], "_losses": {"B": 15.0}}
        self.assertEqual(waivers.keeper_loss(kc, "B"), 15.0)
        self.assertEqual(waivers.keeper_loss(kc, "C"), 0.0)
        self.assertEqual(waivers.keeper_loss(None, "B"), 0.0)
        cost = 0.5 + waivers.keeper_loss(kc, "B")     # lineup_cost: lineup points lost + keeper value
        young = {"player_id": "B", "name": "Young", "pos": "WR", "ros": 0.5, "starter": False, "cost": cost}
        blk = self.block()
        p = waivers.claim_plan(blk, "DEF", self.market, 48, [young], set(), blk["stream"], "Wed")
        self.assertEqual(p["steps"], [])

    def test_a_second_k_for_one_slot_gains_only_its_edge_over_the_first(self):
        cheap = [{"player_id": "C", "name": "Cheap", "pos": "WR", "ros": 0.0, "starter": False, "cost": 0.0}]
        blk = self.block(mine_week=0.0, stream_week=9.6, pivot=8.6, bye=True)
        p = waivers.claim_plan(blk, "K", self.market, 48, cheap, set(), blk["stream"], "Wed")
        self.assertEqual([s["add"]["name"] for s in p["steps"]], ["Pittsburgh"])   # the switch only
        self.assertIn("only +1.0 this week over Pittsburgh", p["stream_off"]["reason"])
        blk = self.block(mine_week=0.0, stream_week=12.0, pivot=8.6, bye=True)
        p = waivers.claim_plan(blk, "K", self.market, 48, cheap, set(), blk["stream"], "Wed")
        st = [s for s in p["steps"] if s.get("this_week_only")]
        self.assertEqual([(s["add"]["name"], s["gain_week"]) for s in st], [("Washington", 3.4)])

    def test_the_card_says_what_the_plan_does(self):
        cheap = [{"player_id": "C", "name": "Cheap", "pos": "WR", "ros": 0.0, "starter": False, "cost": 0.0}]
        for drops, kind in ((cheap, "stream"), ([], "hold")):
            out = StreamDrops().out([{"player_id": "z", "pos": "WR", "ros": 5.0}])
            out["defense"] = self.block(mine_week=0.0, stream_week=12.0, pivot=8.6, bye=True)
            out["plan"] = waivers.build_plan(out, drops, [], {"DEF": self.market})
            waivers.kdef_advice_from_plan(out)
            adv = {a["kind"]: a for a in out["defense"]["advice"]}
            self.assertIn("pivot", adv)
            self.assertIn(kind, adv)
            if kind == "stream":
                step = next(s for s in out["plan"]["steps"] if s["add"]["id"] == "WAS")
                self.assertEqual((adv["stream"]["drop"], adv["stream"]["gain_week"]), ("Cheap", step["gain_week"]))
                self.assertIn("12.0 vs 8.6 for Pittsburgh", adv["stream"]["text"])
            else:
                self.assertEqual(out["plan"]["stream_off"]["DEF"]["reason"], "no bench player to drop")
                self.assertIn("no bench player to drop", adv["hold"]["text"])
        # a switch the plan refused is a hold on the card too, never "Switch to"
        out = StreamDrops().out([])
        out["defense"]["pivot"][0]["importance_pivot"] = {"value_dollars": 0.2, "why": "Worth $0 to you."}
        out["defense"]["advice"] = [{"kind": "pivot", "player_id": "WAS"}]
        out["plan"] = waivers.build_plan(out, [], [], {"DEF": self.market})
        waivers.kdef_advice_from_plan(out)
        self.assertEqual([a["kind"] for a in out["defense"]["advice"]], ["hold"])
        self.assertIn("Worth $0 to you.", out["defense"]["advice"][0]["text"])


class StreamOffWords(unittest.TestCase):
    """Week 16 of 2026 (K/DEF priors on): "Keep Chiefs: no stream of Panthers, only -7.6 this week over
    yours" for a stream 3.6 over mine whose claim was left out as worth under $1 to my lineup. The stream_off
    reason, the plan's skipped line and the card name the plan's own reason, never a zero or negative
    'over'; the switch is named only when it is the number the stream had to beat this week."""

    NEG_OVER = r"(?<![\w.$])([-\u2212]\d+(\.\d+)?|[+]?0(\.0+)?)\s+(\w+\s+){0,3}over\b"
    cheap = [{"player_id": "C", "name": "Cheap", "pos": "WR", "ros": 0.0, "starter": False, "cost": 0.0}]
    cand = staticmethod(StreamDrops.cand)

    def out(self, stream_dollars=0.0, stream_week=11.2, pivot=None, pivot_dollars=None):
        c = {**self.cand("CAR", "Panthers", stream_week, 6.0), "importance_stream": {"value_dollars": stream_dollars}}
        dfn = {"mine": {"id": "KC", "name": "Chiefs", "this_week": 7.6, "ros": 6.4, "playoff_avg": 7.2},
               "stream": [c], "pivot": [c], "advice": [{"kind": "stream", "player_id": "CAR",
                                                        "text": f"Stream Panthers: {stream_week} vs 7.6 for yours"}]}
        if pivot is not None:
            pv = {**self.cand("BUF", "Bills", pivot, 9.0), "my_ros": 6.4}
            if pivot_dollars is not None:
                pv["importance_pivot"] = {"value_dollars": pivot_dollars, "why": "Worth under $1 · no claim."}
            dfn["pivot"] = [pv]
            dfn["stream"].append(pv)
            dfn["advice"].append({"kind": "pivot", "player_id": "BUF", "text": "Switch to Bills"})
        return {"faab_left": 48, "timing": {"next_run_sast": "Wed"}, "defense": dfn, "kicker": {},
                "_fa_pool": [{"player_id": "z", "pos": "WR", "ros": 5.0}]}

    def texts(self, out):
        p = out["plan"]
        return ([x["reason"] for x in (p.get("stream_off") or {}).values()] + list(p.get("skipped") or [])
                + [a.get("text") or "" for a in out["defense"]["advice"]])

    def run_plan(self, out):
        out["plan"] = waivers.build_plan(out, self.cheap, [], {"DEF": StreamDrops.market})
        waivers.kdef_advice_from_plan(out)
        return out

    def test_a_stream_worth_under_a_dollar_says_so(self):
        out = self.run_plan(self.out(stream_dollars=0.0))
        self.assertEqual([s for s in out["plan"]["steps"] if s["add"]["pos"] == "DEF"], [])     # still no stream
        self.assertEqual(out["plan"]["stream_off"]["DEF"]["reason"], "worth under $1 to your lineup")
        hold = [a["text"] for a in out["defense"]["advice"] if a["kind"] == "hold"]
        self.assertEqual(hold, ["Keep Chiefs: no stream of Panthers, worth under $1 to your lineup"])
        for t in self.texts(out):
            self.assertNotRegex(t, self.NEG_OVER)
            self.assertLessEqual(len(t), 140)

    def test_a_switch_the_stream_cannot_beat_is_not_a_negative_over(self):
        # The switch (12.0 this week, claimed) is the number to beat; the stream (11.2) is under it.
        out = self.run_plan(self.out(stream_dollars=5.0, pivot=12.0))
        r = out["plan"]["stream_off"]["DEF"]["reason"]
        self.assertEqual(r, "no claim projects more this week than Bills, the switch claimed above it")
        for t in self.texts(out):
            self.assertNotRegex(t, self.NEG_OVER)
            self.assertLessEqual(len(t), 140)

    def test_a_small_gain_keeps_its_signed_number(self):
        # A stream 1.0 over mine with a $1+ claim: under the plan's bar (stream_gain); "+1.0" is true.
        blk = self.out(stream_dollars=5.0, stream_week=8.6)["defense"]
        p = waivers.claim_plan(blk, "DEF", StreamDrops.market, 48, self.cheap, set(), blk["stream"], "Wed")
        self.assertEqual(p["stream_off"]["reason"], "only +1.0 this week over yours")

    def test_the_switch_is_named_only_when_it_is_the_bar(self):
        # A switch claimed for the rest of season that projects under mine this week (5.0 vs 7.6): the
        # stream is measured against mine (base_week), so the words say yours, not the switch.
        blk = self.out(stream_dollars=5.0, stream_week=8.6, pivot=5.0)["defense"]
        p = waivers.claim_plan(blk, "DEF", StreamDrops.market, 48, self.cheap, set(), blk["stream"], "Wed")
        self.assertEqual([s["add"]["name"] for s in p["steps"]], ["Bills"])
        self.assertEqual(p["stream_off"]["reason"], "only +1.0 this week over yours")

    def test_a_refused_switch_leaves_the_stream_reason(self):
        # The switch is refused (worth under $1) and projects under mine: the stream's own reason stands.
        out = self.run_plan(self.out(stream_dollars=0.0, pivot=7.0, pivot_dollars=0.0))
        self.assertEqual(out["plan"]["stream_off"]["DEF"]["reason"], "worth under $1 to your lineup")
        for t in self.texts(out):
            self.assertNotRegex(t, self.NEG_OVER)
            self.assertNotIn("the switch claimed above it", t)

    def test_the_card_prints_a_line_once(self):
        out = self.out(stream_dollars=0.0)
        out["defense"]["advice"].append(dict(out["defense"]["advice"][0]))     # the same advice twice
        out = self.run_plan(out)
        txt = [a["text"] for a in out["defense"]["advice"]]
        self.assertEqual(len(txt), len(set(txt)), txt)


class StartWordsUnderMine(unittest.TestCase):
    """bid_value's marks for a start that projects under the man he replaces (a K/DEF switch drops mine,
    so he starts at -0.6): "0.6 under Saints", "level with Saints", never "-0.6 over Saints"."""

    def test_signed_words(self):
        import re
        import bid_value
        slots = ["DEF"]
        for theirs, want in ((7.4, "0.6 under Saints"), (8.0, "level with Saints"), (9.0, "+1.0 over Saints")):
            roster = [{"id": "Saints", "pos": "DEF", "weekly": {16: 8.0, 17: 6.0}, "p_play": 1.0, "sd": 1.0}]
            cand = {"id": "b", "pos": "DEF", "weekly": {16: theirs, 17: 9.0}, "p_play": 1.0, "sd": 1.0}
            imp = bid_value.importance(roster, cand, drop_id="Saints", slots=slots, current=16, faab_left=100,
                                       market={"likely": 1, "p25": 0, "p75": 2}, sims=0)
            self.assertIn(want, imp["why"], imp["why"])
            self.assertNotRegex(imp["why"], StreamOffWords.NEG_OVER)


class StreamDropOverTheBestFreeAgent(unittest.TestCase):
    """A stream drop costs what the team loses: DropCost's lineup_cost (the best lineup after this week
    over the weekly waiver floor, playoff weeks 1.5x, plus keeper loss), the number build_plan reads."""

    def test_close_to_the_best_free_agent_is_a_drop_a_star_far_above_it_is_not(self):
        close = {"player_id": "C", "name": "Close", "pos": "WR", "ros": 7.0, "starter": False, "lineup_cost": 1.1}
        star = {"player_id": "S", "name": "Star", "pos": "WR", "ros": 7.0, "starter": False, "lineup_cost": 38.5}
        out = StreamDrops().out([{"player_id": "a", "pos": "WR", "ros": 7.0}])
        p = waivers.build_plan(out, [star, close], [], {"DEF": StreamDrops.market})
        self.assertEqual({x["drop"]["name"] for x in p["steps"] if x["add"]["pos"] == "DEF"}, {"Close"})
        p = waivers.build_plan(out, [star], [], {"DEF": StreamDrops.market})
        self.assertEqual([x for x in p["steps"] if x["add"]["pos"] == "DEF"], [])

    def test_a_blocked_stream_names_who_starts(self):
        """N5: the plan says which players it left out because they start, in 140 characters or fewer."""
        out = StreamDrops().out([{"player_id": "a", "pos": "TE", "ros": 9.0}])
        drops = [{"player_id": "W", "name": "Tyler Warren", "pos": "TE", "ros": 8.9, "starter": False,
                  "start_weeks": [14, 15, 16, 17], "lineup_cost": 9.0},
                 {"player_id": "O", "name": "Chig Okonkwo", "pos": "TE", "ros": 9.3, "starter": True,
                  "start_weeks": [], "lineup_cost": 0.0}]
        p = waivers.build_plan(out, drops, [], {"DEF": StreamDrops.market})
        r = p["stream_off"]["DEF"]["reason"]
        self.assertEqual(r, "no bench player to drop: Warren starts later weeks; Okonkwo this week")
        self.assertLessEqual(len(r), 140)
        many = [{**drops[0], "player_id": str(i), "name": f"Player Longername{i} Jr."} for i in range(9)]
        r = waivers.build_plan(out, many + drops[1:], [], {"DEF": StreamDrops.market})["stream_off"]["DEF"]["reason"]
        self.assertLessEqual(len(r), 140 - len("Keep Buccaneers: no stream of Eagles, "))
        self.assertIn(": Longername0, Longername1 and 7 more start later weeks", r)


class DepthClaimAndStreamOnOneDrop(unittest.TestCase):
    """Review of 5ad8eea, B1: a K/DEF stream and a bench-depth claim that want the same drop. The stream's
    cost of that drop includes the depth claim's gain over the weeks after this one (1.5x in Weeks 15-17)."""

    def plan(self, gain):
        rows = [PlanTopRow.row("b", "Depth Back", "RB", "bench", 2.1, gain)]
        out = StreamDrops().out([{"player_id": "p1", "pos": "TE", "ros": 9.0}, {"player_id": "p2", "pos": "RB", "ros": 9.0}])
        out["_week"] = 13
        drops = [{"player_id": "12", "name": "Spare End", "pos": "TE", "ros": 6.0, "starter": False, "cost": 0.0}]
        p = waivers.build_plan(out, drops, rows, {"DEF": StreamDrops.market})
        return [(s["add"]["name"], s["drop"]["name"]) for s in p["steps"] if s["fallback_of"] is None]

    def test_the_bigger_season_gain_keeps_the_drop(self):
        # 11 Dec 2026: no depth step. A row in the plan plays for me and is the skill step, which keeps
        # its drop whatever its gain a week; the stream finds none left (before: +0.6 a week lost it).
        self.assertEqual(self.plan(2.9), [("Depth Back", "Spare End")])
        self.assertEqual(self.plan(0.6), [("Depth Back", "Spare End")])


# ---------------------------------------------------------------------------
# Week timing audit, J3 (reports/week_timing_audit.md): D1, D5, D6, D8, each at three clocks.
# ---------------------------------------------------------------------------
BEFORE = datetime(2026, 10, 9, 12, 0, tzinfo=UTC)       # Friday noon: the game is at 20:00 ET = 00:00 UTC
UNDER_WAY = datetime(2026, 10, 10, 1, 0, tzinfo=UTC)    # an hour after kickoff
FINAL = datetime(2026, 10, 10, 5, 0, tzinfo=UTC)        # five hours after
CLOCKS = (("before", BEFORE), ("under way", UNDER_WAY), ("final", FINAL))


def _friday_night(inp, teams=("AAA", "BBB", "CCC", "DDD")):
    for t in teams:
        _move_game(inp, inp.week, t, "2026-10-09", "Friday", "20:00")


class TimingFixture(unittest.TestCase):
    def build(self, now, teams=("AAA", "BBB", "CCC", "DDD"), matrix=False):
        inp = fixtures.inputs()
        _friday_night(inp, teams)
        inp.now = now
        ctx = Ctx(inp)
        # Next week's matchups differ from this week's (the fixture repeats the same pairs every week),
        # so a row named from the wrong week is caught.
        swap = {"AAA": "CCC", "BBB": "DDD", "CCC": "AAA", "DDD": "BBB"}
        for t in teams:
            g = ctx.cur.games.get((t, inp.week + 1))
            if g:
                ctx.cur.games[(t, inp.week + 1)] = {**g, "opp": swap[t], "home": not g["home"]}
        cards = []
        if matrix:
            import def_components
            inp.matrix = object()

            def fake(U, season, week, teams_, sp=None):
                cards.append((week, tuple(teams_)))
                return {t: {"opp_qb": {"name": f"QB for week {week}"}} for t in teams_}
            with mock.patch.object(def_components, "board_cards", fake):
                return build_board(inp, ctx), ctx, cards
        return build_board(inp, ctx), ctx, cards


class D1RestOfSeasonRowMatchup(TimingFixture):
    """A K/DEF row counted from next week names next week's opponent, and its DEF card is next
    week's; a row that can still play this week keeps this week's."""

    def test_matchup_follows_the_week_the_row_counts_from(self):
        for name, now in CLOCKS:
            b, ctx, cards = self.build(now, matrix=True)
            wk = ctx.inp.week if hasattr(ctx, "inp") else fixtures.WEEK
            rows = [c for k in ("kicker", "defense") for c in b["waivers"][k]["stream"] + b["waivers"][k]["pivot"]]
            self.assertTrue(rows, name)
            for c in rows:
                g = ctx.cur.games.get((c["team"], c["ros_from_week"]))
                self.assertEqual(c["opp_week"], c["ros_from_week"], (name, c["name"]))
                self.assertEqual((c["opp"], c["home"]), (g["opp"], g["home"]) if g else (None, None), (name, c["name"]))
            for c in b["waivers"]["defense"]["stream"] + b["waivers"]["defense"]["pivot"]:
                if "def_card" in c:
                    self.assertEqual(c["def_card_week"], c["opp_week"], (name, c["name"]))
                    self.assertEqual(c["def_card"]["opp_qb"]["name"], f"QB for week {c['opp_week']}")
            if name != "before":
                self.assertTrue(rows)
                moved = [c for c in rows if c["team"] in ("CCC", "DDD")]
                self.assertTrue(moved)
                for c in moved:                       # the game has kicked off: next week's matchup
                    self.assertEqual((c["this_week"], c["opp_week"]), (None, fixtures.WEEK + 1), (name, c["name"]))
                self.assertIn(fixtures.WEEK + 1, {w for w, _ in cards}, name)
                self.assertEqual({w for w, _ in cards if w == fixtures.WEEK and any(t in ("CCC", "DDD") for t in _)}, set())
            else:
                self.assertTrue(any(c["opp_week"] == fixtures.WEEK for c in rows))


class D5D6AfterHisGame(TimingFixture):
    """Drop candidates and "Yours: K/DEF" show no this-week number once his game has kicked off;
    the first week that still counts is named."""

    def test_drop_candidates(self):
        for name, now in CLOCKS:
            b, ctx, _ = self.build(now)
            wk = fixtures.WEEK
            rows = b["waivers"]["drop_candidates"]
            self.assertTrue(rows, name)
            for d in rows:
                self.assertEqual(d["this_week_played"], now >= datetime(2026, 10, 10, 0, 0, tzinfo=UTC), (name, d["name"]))
                if d["this_week_played"]:
                    self.assertIsNone(d["this_week"], (name, d["name"]))
                    self.assertEqual(d["value_from_week"], wk + 1)
                else:
                    self.assertIsNotNone(d["this_week"], (name, d["name"]))
                    self.assertEqual(d["value_from_week"], wk)
                    self.assertEqual(d["value_from"], round(d["this_week"], 1))

    def test_yours_k_or_def(self):
        for name, now in CLOCKS:
            b, ctx, _ = self.build(now)
            m = b["waivers"]["defense"]["mine"]
            played = now >= datetime(2026, 10, 10, 0, 0, tzinfo=UTC)
            self.assertEqual(m["this_week_played"], played, name)
            self.assertEqual(m["value_from_week"], fixtures.WEEK + 1 if played else fixtures.WEEK, name)
            self.assertIsNotNone(m["value_from"], name)

    def test_best_adds_rows(self):
        """A target (Best adds) carries this_week_played by the clock, so the page drops his This week number and
        in-doubt words after his game (a free agent's played game read as still to come)."""
        for name, now in CLOCKS:
            b, ctx, _ = self.build(now)
            rows = b["waivers"]["targets"]
            self.assertTrue(rows, name)
            for x in rows:
                self.assertEqual(x["this_week_played"], waivers.kicked_off(ctx, x["team"], fixtures.WEEK, now), (name, x["name"]))
                self.assertEqual(x["this_week_played"], now >= datetime(2026, 10, 10, 0, 0, tzinfo=UTC), (name, x["name"]))

    def test_counting_from_unit(self):
        ko = datetime(2026, 10, 10, 0, 0, tzinfo=UTC)
        ctx = SimpleNamespace(cur=SimpleNamespace(games={("AAA", 5): {"kickoff": ko}}))
        weekly = {"5": 9.0, "6": None, "7": 7.26}          # JSON round trip keys; week 6 a bye
        for now, played, frm, v in ((ko - timedelta(seconds=1), False, 5, 9.0), (ko, True, 7, 7.3),
                                    (ko + timedelta(hours=5), True, 7, 7.3)):
            self.assertEqual(waivers.counting_from(ctx, "AAA", 5, now, weekly),
                             {"this_week_played": played, "value_from_week": frm, "value_from": v})
        self.assertEqual(waivers.counting_from(ctx, "AAA", 5, ko, {"5": 1.0})["value_from_week"], None)
        self.assertFalse(waivers.counting_from(ctx, "ZZZ", 5, ko, weekly)["this_week_played"])   # bye


class D8HoldEndsWithTheGame(unittest.TestCase):
    ko = datetime(2026, 10, 10, 0, 0, tzinfo=UTC)
    ctx = SimpleNamespace(cur=SimpleNamespace(games={("AAA", 5): {"kickoff": ko}}))
    p = {"id": "1", "name": "Ace", "pos": "WR", "team": "AAA", "qb": {"new_qb": True, "starts": 0, "starter": "N. Qb"}}

    def held(self, now, **qb):
        p = {**self.p, "qb": {**self.p["qb"], **qb}}
        return waivers.held_rows(self.ctx, [p], 5, now)

    def test_three_clocks(self):
        (h,) = self.held(self.ko - timedelta(hours=1))
        self.assertIn("wait a game to see", h["why"])
        self.assertEqual(h["ends_utc"], "2026-10-10T04:00:00Z")
        self.assertEqual(len(self.held(self.ko + timedelta(hours=1))), 1)             # under way: still waiting
        self.assertEqual(self.held(self.ko + timedelta(hours=4)), [])                 # final: judged like any other

    def test_only_a_new_qb_with_no_start_is_held(self):
        self.assertEqual(self.held(self.ko - timedelta(hours=1), new_qb=False), [])
        self.assertEqual(self.held(self.ko - timedelta(hours=1), starts=2), [])

    def test_a_bye_keeps_the_hold_with_no_end(self):
        ctx = SimpleNamespace(cur=SimpleNamespace(games={}))
        (h,) = waivers.held_rows(ctx, [self.p], 5, self.ko)
        self.assertIsNone(h["ends_utc"])
