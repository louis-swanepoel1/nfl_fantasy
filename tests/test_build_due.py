"""board.build_due_utc (scripts/build_due.py): the first cron firing after a build at which the schedule
makes a new build, read from board.yml and decided by the gate's own functions (registry
reports/registry/build_status.jsonl, variant build_due_status). Synthetic schedules and the real
board.yml text; no network.
    python -m unittest tests.test_build_due -v
"""
import json
import re
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import build_due as BD  # noqa: E402
import ci_gate  # noqa: E402
import gameclock  # noqa: E402
from sources import ET, kickoff_utc  # noqa: E402

UTC = timezone.utc
WF = (ROOT / ".github" / "workflows" / "board.yml").read_text()


def T(day, h, m=0, month=12):
    return datetime(2026, month, day, h, m, tzinfo=UTC)


def games_at(*kickoffs, week=15):
    """nflverse schedule rows (kickoff as ET wall time), one game per kickoff."""
    teams = ["KC", "SF", "BUF", "DEN", "SEA", "LA", "CIN", "IND", "WAS", "MIN"]
    out = []
    for i, k in enumerate(kickoffs):
        et = k.astimezone(ET)
        out.append({"season": "2026", "week": str(week), "home_team": teams[2 * i], "away_team": teams[2 * i + 1],
                    "gameday": f"{et:%Y-%m-%d}", "gametime": f"{et:%H:%M}", "game_id": f"g{i}"})
    return out


def due(built, games=(), text=WF, others=False, warnings=None):
    return BD.build_due(built, list(games), kickoff_utc, text, others=others, warnings=warnings)


# A synthetic workflow: one regular build a day and a gated cron every 20 minutes, all day; the gate job's
# condition names the regular prefix, as board.yml's does.
SYN = '''
on:
  schedule:
    - cron: "10 4 * * *"
    - cron: "0,20,40 * * * *"
jobs:
  gate:
    if: (github.event_name == 'schedule' && !startsWith(github.event.schedule, '10 '))
'''
GATE_IF = "!startsWith(github.event.schedule, '10 ')"


class Regular(unittest.TestCase):
    def test_a_regular_cron_is_next(self):
        # Tuesday 15 Dec, no games near: Tuesday's 16:10; synthetic: the 04:10 build, the gated crons never build.
        self.assertEqual(due(T(15, 5)), T(15, 16, 10))
        self.assertEqual(due(T(15, 5), text=SYN), T(16, 4, 10))
        # Monday 28 Dec 2026, built 12:56: Monday's 16:10 regular build (the registration's example).
        self.assertEqual(due(T(28, 12, 56)), T(28, 16, 10))

    def test_strictly_after_the_build(self):
        self.assertEqual(due(T(15, 4, 10)), T(15, 16, 10))


class TeamNews(unittest.TestCase):
    def test_window_opens_at_the_first_gated_cron_the_gate_lets_build(self):
        k = T(13, 18)                                      # Sunday 13 Dec, 18:00 kickoff, inactives 16:30
        g = games_at(k)
        d = due(T(13, 5), g, text=SYN)
        self.assertEqual(d, T(13, 16, 40))                 # 16:20 is before the gate's slack (16:35), so 16:40
        self.assertNotEqual(d, k - timedelta(minutes=ci_gate.INACTIVES_MIN))
        self.assertEqual(due(T(13, 5), g), T(13, 16, 38))  # the real board.yml: the 16:38 team-news cron
        # Without the game: Sunday has no regular build after 04:10, so Monday's 04:10.
        self.assertEqual(due(T(13, 5)), T(14, 4, 10))

    def test_a_build_after_the_inactives_closes_the_window(self):
        g = games_at(T(13, 18))
        self.assertEqual(due(T(13, 16, 45), g, text=SYN), T(13, 22, 0))  # nothing until the final (22:00)


class Final(unittest.TestCase):
    def test_game_final_is_next(self):
        k = T(13, 18)
        fin = k + gameclock.GAME_LENGTH                    # 22:00
        g = games_at(k)
        self.assertEqual(due(T(13, 21, 30), g, text=SYN), fin)           # synthetic: the 22:00 cron itself
        self.assertEqual(due(T(13, 21, 30), g), T(13, 22, 8))            # board.yml: the 22:08 final-whistle cron
        self.assertGreater(due(T(13, 21, 30), g), fin)


class MondayNight(unittest.TestCase):
    """Monday 14 Dec, kickoff 01:15 Tue UTC (inactives 23:45 Mon, final 05:15 Tue)."""
    g = games_at(T(15, 1, 15))

    def test_monday_night_sequence(self):
        self.assertEqual(due(T(14, 16, 30), self.g), T(14, 23, 53))   # Monday afternoon: the team-news cron
        self.assertEqual(due(T(14, 23, 55), self.g), T(15, 4, 10))    # after it, the game on: Tuesday 04:10 first
        self.assertEqual(due(T(15, 4, 15), self.g), T(15, 5, 23))     # during the game, after 04:10: final whistle
        self.assertEqual(due(T(15, 5, 30), self.g), T(15, 16, 10))    # after that: Tuesday's 16:10

    def test_before_the_monday_regular_build(self):
        self.assertEqual(due(T(14, 14), self.g), T(14, 16, 10))


class NoGatedCron(unittest.TestCase):
    def test_window_without_a_gated_cron_falls_to_the_next_regular(self):
        # Saturday 12 Dec, 21:30 kickoff: no Saturday team-news crons in December's normal weeks.
        g = games_at(T(12, 21, 30))
        self.assertEqual(due(T(12, 16, 30), g), T(12, 22, 10))


class Ranks(unittest.TestCase):
    def test_a_ranks_cron_never_counts(self):
        self.assertEqual(due(T(12, 4, 30)), T(12, 16, 10))     # Saturday: ranks crons 05:20-08:50 skipped
        self.assertEqual(due(T(11, 9, 0)), T(11, 16, 10))      # Friday: ranks crons 09:20-15:50 skipped
        # Even inside a window the gate would open (a synthetic Friday 11:00 kickoff), a ranks cron runs decide_ranks
        # only: Friday's 16:10 is next, never 09:50.
        self.assertEqual(due(T(11, 5), games_at(T(11, 11))), T(11, 16, 10))
        for c in ci_gate.RANKS_CRONS:
            self.assertIn(c, BD.crons(WF))
            self.assertFalse(BD.counts(c, T(11, 9, 20), T(11, 9), [], kickoff_utc, BD.regular_prefix(WF)))


class Crons(unittest.TestCase):
    def test_every_cron_parses_and_fires_as_the_gate_tests_read_it(self):
        import test_ci_gate as TG
        rows = BD.crons(WF)
        self.assertEqual(rows, re.findall(r'^\s*- cron: "([^"]+)"', WF, re.M))
        self.assertGreater(len(rows), 50)
        for t0 in (T(21, 0), T(12, 0, month=10), T(28, 0), datetime(2027, 1, 1, tzinfo=UTC)):
            t1 = t0 + timedelta(days=7)
            for c in rows:
                self.assertEqual(BD.firings(c, t0, t1), TG.firings(c, t0, t1), c)

    def test_cron_semantics(self):
        self.assertEqual(BD.firings("*/30 1 * * *", T(1, 0), T(2, 0)), [T(1, 1), T(1, 1, 30)])
        self.assertEqual(BD.firings("0 0 * * 7", T(13, 0), T(14, 0)), [T(13, 0)])   # 7 is Sunday
        with self.assertRaises(ValueError):
            BD.firings("61 * * * *", T(1, 0), T(2, 0))


class Others(unittest.TestCase):
    def test_others_count_only_the_crons_that_rebuild_other_teams(self):
        g = games_at(T(13, 18), T(15, 1, 15))
        seen = set()
        t = T(10, 0)
        while t < T(17, 0):
            d = due(t, g, others=True)
            self.assertTrue((d.hour, d.minute) == (4, 10) or (d.weekday(), d.hour, d.minute) == (2, 16, 10), (t, d))
            seen.add((d.weekday(), d.hour))
            t += timedelta(minutes=47)
        self.assertIn((2, 16), seen)
        self.assertEqual(due(T(16, 5), g, others=True), T(16, 16, 10))     # Wednesday

    def test_others_crons_match_the_workflow_budget_line(self):
        line = next(ln for ln in WF.splitlines() if "OTHER_TEAMS_BUDGET:" in ln)
        named = tuple(re.findall(r"github\.event\.schedule == '([^']+)'", line))
        self.assertEqual(named, BD.OTHERS_CRONS)
        for c in named:
            self.assertIn(c, BD.crons(WF))


class RegularRule(unittest.TestCase):
    """The regular-cron prefix is read from board.yml's gate condition, one place (no copy in build_due)."""

    def test_the_real_condition_and_its_crons_agree(self):
        self.assertIn(GATE_IF, WF)
        prefix = BD.regular_prefix(WF)
        self.assertEqual(prefix, "10 ")
        regular = [c for c in BD.crons(WF) if c.split()[0] == "10"]   # the minute-10 lines of the schedule
        self.assertGreaterEqual(len(regular), 5)
        self.assertTrue(all(c.startswith(prefix) for c in regular), regular)
        self.assertFalse(hasattr(BD, "REGULAR_PREFIX"))

    def test_the_due_time_follows_the_file(self):
        # Tuesday 15 Dec 05:00, no games: 16:10 with '10 '. Point the condition at '23 ' (the crons stay): the
        # minute-10 crons become gated (no game, the gate never builds) and the '23 ...' crons build, so the due
        # time is the first firing after 05:00 of a cron whose text starts '23 ': "23 8 * 11,12,1 1,2,5", Tuesday
        # 08:23 ("23,38,53 5 ..." starts '23,' and stays gated).
        moved = WF.replace(GATE_IF, "!startsWith(github.event.schedule, '23 ')")
        self.assertNotEqual(moved, WF)
        self.assertEqual(BD.regular_prefix(moved), "23 ")
        d = due(T(15, 5), text=moved)
        self.assertEqual(d, T(15, 8, 23))
        self.assertNotEqual(d, due(T(15, 5)))
        self.assertEqual(due(T(15, 5), text=SYN.replace("'10 '", "'0,20,40 '")), T(15, 5, 20))

    def test_no_condition_is_unreadable(self):
        for text in (WF.replace(GATE_IF, "github.event.schedule != ''"), SYN.replace(GATE_IF, "true")):
            w = []
            self.assertIsNone(due(T(15, 5), text=text, warnings=w))
            self.assertTrue(w and "unreadable" in w[0], w)
        w = []   # two conditions that disagree: unreadable too
        self.assertIsNone(due(T(15, 5), text=SYN + "    if: startsWith(github.event.schedule, '5 ')\n", warnings=w))
        self.assertTrue(w and "unreadable" in w[0], w)


class Unreadable(unittest.TestCase):
    def test_unreadable_workflow_gives_none_and_a_warning(self):
        for text in ("", "not: [a workflow", "    - cron: \"99 99 * * *\"\n"):
            w = []
            self.assertIsNone(due(T(15, 5), text=text, warnings=w), text)
            self.assertTrue(w, text)
        w = []
        with mock.patch.object(BD, "WORKFLOW", ROOT / "no_such_dir" / "board.yml"):
            self.assertIsNone(BD.build_due(T(15, 5), [], kickoff_utc, warnings=w))
        self.assertTrue(w and "unreadable" in w[0])

    def test_bad_schedule_rows_are_skipped(self):
        g = games_at(T(13, 18)) + [{"season": "2026", "week": "15", "gameday": "", "gametime": None}, {}]
        self.assertEqual(due(T(13, 5), g), T(13, 16, 38))

    def test_gate_failure_never_raises(self):
        w = []
        with mock.patch.object(ci_gate, "decide_any", side_effect=RuntimeError("boom")):
            self.assertIsNone(due(T(13, 5), games_at(T(13, 18)), text=SYN.replace('"10 4 * * *"', '"5 4 * * *"'),
                                  warnings=w))
        self.assertTrue(w)


class Stamp(unittest.TestCase):
    def test_stamp_writes_iso_utc_and_survives_public_board(self):
        import display
        b = {"generated_at": "2026-12-28T12:56:00Z"}
        BD.stamp(b, [], warnings=[])
        self.assertEqual(b["build_due_utc"], "2026-12-28T16:10:00Z")
        self.assertEqual(display.public_board(b)["build_due_utc"], "2026-12-28T16:10:00Z")
        BD.stamp(b, [], others=True)
        self.assertEqual(b["build_due_utc"], "2026-12-29T04:10:00Z")

    def test_stamp_leaves_the_field_out_on_failure(self):
        b = {"generated_at": "2026-12-28T12:56:00Z", "build_due_utc": "old"}
        w = []
        BD.stamp(b, [], warnings=w, workflow_text="")
        self.assertNotIn("build_due_utc", b)
        self.assertTrue(w)
        b = {"generated_at": "garbage"}
        w = []
        BD.stamp(b, [], warnings=w)
        self.assertNotIn("build_due_utc", b)
        self.assertTrue(w)


class Boards(unittest.TestCase):
    def test_owner_and_other_boards_carry_the_field(self):
        import fixtures
        import league_boards as LB
        from model import Ctx, build_board
        inp = fixtures.league_inputs()
        base = list(inp.warnings)
        ctx = Ctx(inp)
        owner = build_board(inp, ctx)
        built = datetime.fromisoformat(owner["generated_at"].replace("Z", "+00:00"))
        self.assertEqual(owner["build_due_utc"], BD.iso(BD.build_due(built, inp.schedule, kickoff_utc)))
        with tempfile.TemporaryDirectory() as d:
            LB.build_others(inp, ctx, Path(d), 1, base, 60.0, store=None, log=lambda *_: None)
            other = json.loads((Path(d) / "2.json").read_text())
        ob = datetime.fromisoformat(other["generated_at"].replace("Z", "+00:00"))
        self.assertEqual(other["build_due_utc"], BD.iso(BD.build_due(ob, inp.schedule, kickoff_utc, others=True)))


class OneSchedule(unittest.TestCase):
    """Board parity round 2, test 5 (row 20): every board is due at the owner's time, from one cron list."""

    def test_every_board_is_due_at_the_owners_time(self):
        import inspect
        import fixtures
        import league_boards as LB
        from model import Ctx, build_board
        self.assertFalse(hasattr(BD, "OTHERS_CRONS"))
        for f in (BD.counts, BD.build_due, BD.stamp):
            self.assertNotIn("others", inspect.signature(f).parameters, f.__name__)
        inp = fixtures.league_inputs()
        base = list(inp.warnings)
        ctx = Ctx(inp)
        build_board(inp, ctx)
        with tempfile.TemporaryDirectory() as d:
            LB.build_others(inp, ctx, Path(d), 1, base, 60.0, store=None, log=lambda *_: None)
            other = json.loads((Path(d) / "2.json").read_text())
        ob = datetime.fromisoformat(other["generated_at"].replace("Z", "+00:00"))
        self.assertEqual(other["build_due_utc"], BD.iso(BD.build_due(ob, inp.schedule, kickoff_utc)))


if __name__ == "__main__":
    unittest.main()
