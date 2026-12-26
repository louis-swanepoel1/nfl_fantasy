"""Confirmed final (registered primary `confirmed_after_clock`, reports/registry/final_confirmed.jsonl).

    python -m unittest tests.test_final_confirmed -v

A kicked-off game is "final" only from kickoff + 4 h, and then only when a feed confirms it over (Sleeper's
schedule feed says "complete", or the nflverse row has a result), when no feed speaks for it (the clock, with
one warning), or once the wait has run out (kickoff + 7 h, the clock with a warning). Past 4 h with Sleeper
saying the game is not complete and no nflverse result, it is still "live". Offline, standard library.

The fixture's Week 5: BBB @ AAA Sunday 11 Oct 2026 17:00 UTC, DDD @ CCC Tuesday 13 Oct 00:15 UTC.
"""
import copy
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

UTC = timezone.utc
SUN = datetime(2026, 10, 11, 17, 0, tzinfo=UTC)     # BBB @ AAA
MON = datetime(2026, 10, 13, 0, 15, tzinfo=UTC)     # DDD @ CCC
M = lambda h, m: timedelta(hours=h, minutes=m)       # noqa: E731
MOMENTS = [M(3, 59), M(4, 0), M(4, 8), M(5, 30), M(6, 59), M(7, 0)]
FEEDS = ("complete", "in_game", "missing")
CONF = {"complete": True, "in_game": False, "missing": None}

SUN_KEY = (5, "AAA", "BBB")
MON_KEY = (5, "CCC", "DDD")


def at(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def build(now, status=None, feed_read=True, matchups=True):
    """A fixture board built at `now` (build_board.board_with_clock), with Sleeper's schedule feed `status`
    ({(week, home, away): string}) stamped on the schedule rows; feed_read False: the fetch failed."""
    import blend_live
    import build_board as BB
    with tempfile.TemporaryDirectory() as d:
        off = Path(d) / "blend_switch.json"
        off.write_text('{"positions": {"RB": false, "WR": false, "TE": false}}')
        with mock.patch.object(blend_live, "SWITCH", off):
            inp = fixtures.inputs()
            inp.now = now
            GC.stamp(inp.schedule, inp.season, status if feed_read else None)
            inp.game_status = dict(status or {}) if feed_read else None
            if matchups:
                inp.matchups = [
                    {"roster_id": inp.roster_id, "matchup_id": 1, "starters": inp.starters,
                     "players": fixtures.MY_ROSTER, "players_points": {p: 10.0 for p in fixtures.MY_ROSTER}},
                    {"roster_id": 2, "matchup_id": 1, "starters": ["20", "21"], "players": ["20", "21"],
                     "players_points": {"20": 3.0, "21": 2.0}}]
            return BB.board_with_clock(inp), inp


def row(board, name):
    return next(p for p in board["players"] if p["name"].startswith(name))


def strip_new(board):
    """The board without what this change may add: the clock's new fields and the build's warning."""
    b = copy.deepcopy(board)
    for k in ("confirm_wait_h", "feed", "confirmed", "unconfirmed", "clock_final"):
        (b.get("clock") or {}).pop(k, None)
    b["warnings"] = [w for w in b.get("warnings") or [] if not w.startswith("Final scores:")]
    return b


# ---------------------------------------------------------------------------------------------------------
# Rules 1-4 on the one function
# ---------------------------------------------------------------------------------------------------------
class Rule1Confirmed(unittest.TestCase):
    def test_sleeper_complete_is_final_from_4h(self):
        for dt in (M(4, 0), M(4, 8)):
            self.assertEqual(GC.state(SUN, SUN + dt, True), GC.FINAL, dt)

    def test_nflverse_result_confirms(self):
        row_ = {"result": "-4", "sleeper_status": "in_game"}
        self.assertIs(GC.confirmed_of(row_), True)              # either feed confirming is enough
        self.assertIs(GC.confirmed_of({"result": "", "sleeper_status": "complete"}), True)
        self.assertEqual(GC.state(SUN, SUN + M(4, 8), GC.confirmed_of(row_)), GC.FINAL)


class Rule2Unconfirmed(unittest.TestCase):
    def test_live_until_wait_runs_out(self):
        for dt in (M(4, 0), M(4, 8), M(5, 30), M(6, 59)):
            self.assertEqual(GC.state(SUN, SUN + dt, False), GC.LIVE, dt)
            self.assertFalse(GC.game_over(SUN, SUN + dt, False), dt)
        self.assertEqual(GC.state(SUN, SUN + M(7, 0), False), GC.FINAL)
        self.assertEqual(GC.CONFIRM_WAIT, timedelta(hours=3))

    def test_open_strings(self):
        for st in ("pre_game", "in_game", "in_progress", "halftime"):
            self.assertIs(GC.confirmed_of({"result": "", "sleeper_status": st}), False, st)

    def test_empty_nflverse_alone_is_not_unconfirmed(self):
        self.assertIsNone(GC.confirmed_of({"result": ""}))
        self.assertIsNone(GC.confirmed_of({"result": "NA"}))
        self.assertEqual(GC.state(SUN, SUN + M(4, 8), GC.confirmed_of({"result": ""})), GC.FINAL)

    def test_warning_after_the_wait(self):
        sched = fixtures.schedule()
        GC.stamp(sched, 2026, {SUN_KEY: "in_game"})
        self.assertIsNone(GC.fallback_warning(sched, 2026, 5, SUN + M(6, 59), True))
        self.assertIn("not confirmed", GC.fallback_warning(sched, 2026, 5, SUN + M(7, 0), True))


class Rule3FeedMissing(unittest.TestCase):
    def test_clock_rule_without_a_feed(self):
        for dt in MOMENTS:
            self.assertEqual(GC.state(SUN, SUN + dt, None), GC.state(SUN, SUN + dt), dt)
        self.assertIsNone(GC.confirmed_of({"result": "", "sleeper_status": "postponed?"}))   # unknown string
        self.assertIsNone(GC.confirmed_of(None))

    def test_parse_junk_partial_and_unmatched(self):
        with self.assertRaises(ValueError):
            GC.sleeper_status({"oops": 1})
        with self.assertRaises(ValueError):
            GC.sleeper_status(None)
        got = GC.sleeper_status([{"week": 5, "home": "AAA", "away": "BBB", "status": "complete"},
                                 {"week": "x", "home": "CCC"}, None, 7, {"week": 5, "home": "LAR", "away": "SEA",
                                                                       "status": "in_game"},
                                 {"week": 5, "home": "CCC", "away": "DDD", "status": None}])
        self.assertEqual(got, {SUN_KEY: "complete", (5, "LA", "SEA"): "in_game"})   # Sleeper LAR = nflverse LA
        sched = fixtures.schedule()
        self.assertEqual(GC.stamp(sched, 2026, got), 1)
        mon = next(g for g in sched if g["game_id"] == "2026_05_DDD_CCC")
        self.assertIsNone(GC.confirmed_of(mon))                       # a game the feed doesn't match: no feed

    def test_one_warning_and_build_feed_never_raises(self):
        import build_board as BB

        class Raises:
            def sleeper_root_cached(self, path, max_age):
                raise OSError("down")

        class Junk:
            def __init__(self, body):
                self.body = body

            def sleeper_root_cached(self, path, max_age):
                assert path == "/schedule/nfl/regular/2026" and max_age <= 600
                return self.body

        for f in (Raises(), Junk({"a": 1}), Junk("<html>"), Junk(None)):
            sched = fixtures.schedule()
            next(g for g in sched if g["season"] == "2026")["sleeper_status"] = "complete"   # a stale stamp is cleared
            self.assertIsNone(BB.game_feed(f, 2026, sched))
            self.assertFalse(any("sleeper_status" in g for g in sched))
        partial = Junk([{"week": 5, "home": "AAA", "away": "BBB", "status": "complete"}, {"bad": True}])
        sched = fixtures.schedule()
        self.assertEqual(BB.game_feed(partial, 2026, sched), {SUN_KEY: "complete"})
        w = GC.fallback_warning(sched, 2026, 5, MON + M(4, 8), True)
        self.assertTrue(w.startswith("Final scores:") and "1 game called final by the clock" in w, w)
        w = GC.fallback_warning(fixtures.schedule(), 2026, 5, MON + M(4, 8), False)
        self.assertIn("2 games called final by the clock (Sleeper's game feed unavailable)", w)


class Rule4NothingBefore4h(unittest.TestCase):
    def test_confirmed_at_359_is_live(self):
        for c in (True, False, None):
            self.assertEqual(GC.state(SUN, SUN + M(3, 59), c), GC.LIVE, c)
            self.assertEqual(GC.state(SUN, SUN - M(0, 1), c), GC.UPCOMING, c)


class V1Grid(unittest.TestCase):
    """The registered V1: rows "final" on a build whose feed says the game is not complete, over the moments x
    feeds. Before (no confirmation passed, claude/stale-final): > 0; after: 0."""

    def test_v1(self):
        before = after = 0
        for dt in MOMENTS:
            for feed in FEEDS:
                if feed != "in_game":
                    continue
                before += GC.state(SUN, SUN + dt) == GC.FINAL and dt < M(7, 0)
                after += GC.state(SUN, SUN + dt, CONF[feed]) == GC.FINAL and dt < M(7, 0)
        self.assertGreater(before, 0)
        self.assertEqual(after, 0)


# ---------------------------------------------------------------------------------------------------------
# Rule 5: every build-side reader, and the week roll
# ---------------------------------------------------------------------------------------------------------
class Readers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.live, cls.live_inp = build(SUN + M(4, 8), {SUN_KEY: "in_game"})
        cls.done, _ = build(SUN + M(4, 8), {SUN_KEY: "complete"})
        cls.nofeed, _ = build(SUN + M(4, 8), None, feed_read=False)
        cls.old, _ = build(SUN + M(4, 8), None, feed_read=True)    # feed read, game not in it

    def test_lock_played_reads_live(self):
        ace = row(self.live, "Ace")
        self.assertEqual(ace["game_state"], "live")
        self.assertTrue(ace["locked"])
        self.assertEqual(ace.get("actual_pts"), 10.0)
        self.assertEqual(row(self.done, "Ace")["game_state"], "final")
        self.assertEqual(row(self.nofeed, "Ace")["game_state"], "final")

    def test_start_sit_reads_live(self):
        def gs(b):
            ss = b.get("start_sit") or {}
            rows = [r for r in ss.get("rows") or [] if r.get("t") in ("AAA", "BBB") and r.get("lk")]
            return {r.get("gs") for r in rows}
        self.assertEqual(gs(self.live), {"live"})                 # still this week's game, live
        moved = [r.get("wk") for r in self.done["start_sit"]["rows"] if r.get("t") in ("AAA", "BBB")]
        self.assertEqual(set(moved), {6})                           # over: the matchup is next week's
        self.assertEqual(gs(self.done), set())

    def test_board_clock_carries_what_the_build_saw(self):
        import display
        c = self.live["clock"]
        self.assertEqual((c["feed"], c["unconfirmed"], c["confirmed"], c["clock_final"]),
                         ("sleeper", ["AAA", "BBB"], [], []))
        self.assertEqual(self.done["clock"]["confirmed"], ["AAA", "BBB"])
        self.assertEqual((self.nofeed["clock"]["feed"], self.nofeed["clock"]["clock_final"]), ("none", ["AAA", "BBB"]))
        pub = display.public_board(self.live)["clock"]
        for k in ("feed", "confirmed", "unconfirmed", "clock_final", "confirm_wait_h"):
            self.assertIn(k, pub)
        self.assertEqual(pub["unconfirmed"], ["AAA", "BBB"])

    def test_one_warning_when_the_clock_rules(self):
        fs = lambda b: [w for w in b["warnings"] if w.startswith("Final scores:")]  # noqa: E731
        self.assertEqual(fs(self.live), [])
        self.assertEqual(fs(self.done), [])
        self.assertEqual(len(fs(self.nofeed)), 1)
        self.assertEqual(len(fs(self.old)), 1)

    def test_identity_confirmed_or_missing(self):
        """Every game confirmed, or no feed: the board equals the no-confirmation board, apart from the
        clock's new fields and the warning."""
        self.assertEqual(strip_new(self.done), strip_new(self.nofeed))
        self.assertEqual(strip_new(self.old), strip_new(self.nofeed))
        self.assertNotEqual(strip_new(self.live), strip_new(self.nofeed))

    def test_suggestions_and_coming_read_the_clock(self):
        import coming as C
        import suggestions as SG
        b = copy.deepcopy(self.live)
        b["clock"]["kickoffs"] = {t: k for t, k in b["clock"]["kickoffs"].items() if t in ("AAA", "BBB")}
        now = SUN + M(4, 8)
        self.assertFalse(C.week_state(b, now)["over"])
        self.assertNotEqual(SG.matchup_state(b, now), "over")
        b["clock"]["unconfirmed"] = []
        self.assertTrue(C.week_state(b, now)["over"])
        self.assertEqual(SG.matchup_state(b, now), "over")

    def test_spikes_and_wrap(self):
        import spikes as S
        import wrap_live as WL
        c = {"kickoff_utc": "2026-10-11T17:00:00Z", "game_confirmed": False}
        self.assertFalse(S.clock(c, SUN + M(4, 8))["over"])
        self.assertTrue(S.clock({**c, "game_confirmed": None}, SUN + M(4, 8))["over"])
        self.assertEqual(WL.state(SUN, SUN + M(4, 8), False), "live")
        self.assertEqual(WL.state(SUN, SUN + M(4, 8)), "final")
        league = [{"roster_id": 1, "points": 10, "starter_teams": ["AAA"]}]
        mb = WL.median_block(1, league, {"AAA": SUN}, SUN + M(4, 8), None, {"AAA": False})
        self.assertEqual(mb["my_left"], 1)
        self.assertEqual(WL.median_block(1, league, {"AAA": SUN}, SUN + M(4, 8))["my_left"], 0)
        self.assertFalse(WL.has_finals({"as_of": "2026-10-13T05:00:00Z", "unconfirmed": ["CCC"]}, MON + M(4, 0)))
        self.assertTrue(WL.has_finals({"as_of": "2026-10-13T05:00:00Z"}, MON + M(4, 0)))

    def test_wrap_frozen_week_waits(self):
        import wrap_live as WL
        sched = fixtures.schedule()
        GC.stamp(sched, 2026, {MON_KEY: "in_game"})
        self.assertIsNone(WL.frozen_week(sched, 2026, MON + M(4, 8)))       # week 5 still under way
        GC.stamp(sched, 2026, {MON_KEY: "complete"})
        self.assertEqual(WL.frozen_week(sched, 2026, MON + M(4, 8)), 5)


class LedgerRealised(unittest.TestCase):
    def test_final_points_wait_for_confirmation(self):
        import ledger_wide as LW
        mus = [{"players_points": {"1": 7.4}}]
        games = {"AAA": {"kickoff": SUN, "confirmed": False}}
        self.assertEqual(LW.final_points(mus, games, lambda pid: "AAA", SUN + M(4, 8)), {})
        games["AAA"]["confirmed"] = True
        self.assertEqual(LW.final_points(mus, games, lambda pid: "AAA", SUN + M(4, 8)), {"1": 7.4})
        games["AAA"]["confirmed"] = None
        self.assertEqual(LW.final_points(mus, games, lambda pid: "AAA", SUN + M(4, 8)), {"1": 7.4})


class WeekRoll(unittest.TestCase):
    def test_week_waits_for_its_last_game(self):
        import build_board as BB
        sched = [g for g in fixtures.schedule() if g["season"] == "2026"]
        for status, dt, want in (({MON_KEY: "in_game"}, M(4, 8), 5), ({MON_KEY: "in_game"}, M(6, 59), 5),
                                 ({MON_KEY: "in_game"}, M(7, 0), 6), ({MON_KEY: "complete"}, M(4, 0), 6),
                                 (None, M(4, 0), 6), ({MON_KEY: "complete"}, M(3, 59), 5)):
            GC.stamp(sched, 2026, status)
            now = MON + dt
            self.assertEqual(BB.pick_week(sched, now), want, (status, dt))
            self.assertEqual(BB.last_finished_week(sched, now), want - 1, (status, dt))
            self.assertEqual(BB.wrap_week(sched, now), (5, True) if want == 5 else (5, False), (status, dt))


if __name__ == "__main__":
    unittest.main()
