"""later_weeks.DERIVED_BASE (reports/later_weeks_base_avg.md): off = today's numbers exactly and nothing is run,
on = the derived Base share of own_model's number for the later week's own game (offline, synthetic; stdlib only)."""
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import later_weeks as LW  # noqa: E402
import model as M  # noqa: E402

CASES = [(14.0, 10.0, 12.5), (3.2, 6.8, 4.0), (0.0, 5.5, 1.0), (21.3, 17.7, None)]
WEEKS = {12: 11.0, 13: 14.0, 14: 9.0, 15: None, 16: 8.0, 17: 13.0}
BASE = {14: 20.0, 15: 20.0, "16": 2.0}          # a str key, as after JSON; no number for week 17
ENTRY = {"base": 10.0, "mean": 12.0, "healthy": 11.0, "neutral": 10.0, "neutral_med": 9.0}
NEXT = {"mean": 14.0, "healthy": 13.0}
LATER = {14: {"p1": [20.0, 22.0]}, "16": {"p1": [2.0, 3.0]}, 17: {"p2": [5.0, 5.0]}}
NOW = datetime(2026, 11, 25, 4, 10, tzinfo=timezone.utc)


def board(later=LATER):
    """A stand-in for model.Ctx with just what skill_ros_live reads."""
    ctx = SimpleNamespace(
        live_values=lambda pid, team: (ENTRY, ENTRY, NEXT),
        skill_ros=lambda prof, start, k: {"weekly": {12: 9.0, 13: 9.5, 14: 9.1, 15: None, 16: 9.3, 17: 9.0}},
        ros=lambda weekly: {"value": round(sum(v for v in weekly.values() if v is not None), 1)},
        season_points=lambda prof, before: [], base_later_values=later, base_raw_values={})
    ctx.base_later = lambda pid, basis="median": M.Ctx.base_later(ctx, pid, basis)
    ctx.base_own = lambda pid, basis="median": M.Ctx.base_own(ctx, pid, basis)   # R1's flat share (shipped on) reads it
    return ctx


def ros(ctx, basis="median", pos="RB"):
    return M.Ctx.skill_ros_live(ctx, {"pos": pos, "team": "KC", "gsis": "g1"}, "p1", 12, basis)["weekly"]


def inputs(cache, source="sleeper"):
    sp = {"p1": {"position": "RB"}, "p2": {"position": "TE"}, "q1": {"position": "QB"}, "KC": {"position": "DEF"}}
    return SimpleNamespace(injury_source=source, season=2026, sleeper_players=sp,
                           matrix=SimpleNamespace(f=SimpleNamespace(cache_dir=cache)))


class Off(unittest.TestCase):
    def test_switch_is_off(self):
        self.assertIs(LW.DERIVED_BASE, False)

    def test_off_is_identical(self):
        for pos in ("RB", "WR", "TE", "QB", None):
            self.assertEqual(LW.base_share(pos), 0.0)
            for n, u, lv in CASES:
                for basis in ("median", "mean"):
                    self.assertEqual(LW.weekly(WEEKS, 12, n, u, lv, pos, base_weeks=BASE, basis=basis),
                                     LW.weekly(WEEKS, 12, n, u, lv, pos))
            self.assertEqual(LW.with_base(11.3, 20.0, pos), 11.3)

    def test_off_ignores_the_share_table(self):
        with mock.patch.dict(LW.BASE_SHARE, {"RB": 0.9}):
            self.assertEqual(LW.weekly(WEEKS, 12, 14.0, 10.0, None, "RB", base_weeks=BASE)[14], 12.0)

    def test_off_the_board_reads_no_base_number(self):
        with_numbers, without = board(), board({})
        for basis in ("median", "mean"):
            self.assertEqual(ros(with_numbers, basis), ros(without, basis))
        self.assertEqual(ros(with_numbers)[14], 11.0)              # (13 + 9) / 2, today's later week

    def test_off_the_build_never_calls_it(self):
        src = (Path(M.__file__)).read_text()
        self.assertIn("if _LW.DERIVED_BASE and inp.matrix is not None", src)
        self.assertIn("if LW.DERIVED_BASE else None", src)


class On(unittest.TestCase):
    def setUp(self):
        # DERIVED_BASE's own mechanism on the median basis. Since 26 Dec 2026 R1's flat share also decides the median
        # basis (later_weeks.R1_FLAT_BASES) and takes precedence there (one Base share, never two: tests/test_r1_flat.py),
        # so the median basis is patched out of R1's for these checks.
        for name, v in (("DERIVED_BASE", True), ("R1_FLAT_BASES", ("mean",))):
            p = mock.patch.object(LW, name, v)
            p.start()
            self.addCleanup(p.stop)

    def test_the_derived_values(self):
        self.assertEqual(LW.BASE_SHARE, {"RB": 0.45, "WR": 0.325, "TE": 0.225})
        self.assertEqual(LW.BASE_BASES, ("median",))

    def test_on_mixes_that_weeks_base_number(self):
        w = LW.weekly(WEEKS, 12, 14.0, 10.0, None, "RB", base_weeks=BASE)
        self.assertEqual((w[12], w[13]), (11.0, 14.0))             # this week and next keep their values
        self.assertEqual(w[14], round(0.55 * 12.0 + 0.45 * 20.0, 1))
        self.assertIsNone(w[15])                                   # a bye stays empty, even with a number
        self.assertEqual(w[16], round(0.55 * 12.0 + 0.45 * 2.0, 1))    # the str-keyed week is read
        self.assertEqual(w[17], 12.0)                              # no Base number: today's value
        self.assertEqual(LW.weekly(WEEKS, 12, 14.0, 10.0, None, "TE", base_weeks=BASE)[14],
                         round(0.775 * 12.0 + 0.225 * 20.0, 1))
        self.assertEqual(LW.weekly(WEEKS, 12, 14.0, 10.0, None, "WR", base_weeks=BASE)[14],
                         round(0.675 * 12.0 + 0.325 * 20.0, 1))

    def test_on_other_positions_and_the_mean_basis_keep_today(self):
        for pos in ("QB", "K", None):
            self.assertEqual(LW.weekly(WEEKS, 12, 14.0, 10.0, None, pos, base_weeks=BASE),
                             LW.weekly(WEEKS, 12, 14.0, 10.0, None, pos))
        self.assertEqual(LW.weekly(WEEKS, 12, 14.0, 10.0, None, "RB", base_weeks=BASE, basis="mean"),
                         LW.weekly(WEEKS, 12, 14.0, 10.0, None, "RB"))
        self.assertEqual(LW.with_base(None, 20.0, "RB"), None)
        self.assertEqual(LW.with_base(12.0, None, "RB"), 12.0)
        self.assertEqual(LW.with_base(12.0, float("nan"), "RB"), 12.0)

    def test_on_the_board_serves_it_on_the_median_only(self):
        w = ros(board())
        self.assertEqual(w[14], round(0.55 * 11.0 + 0.45 * 20.0, 1))
        self.assertEqual(w[16], round(0.55 * 11.0 + 0.45 * 2.0, 1))
        self.assertEqual(w[17], 11.0)                              # another player's number is not his
        self.assertEqual((w[12], w[13]), (11.0, 13.0))
        self.assertEqual(ros(board(), "mean"), ros(board({}), "mean"))
        self.assertEqual(ros(board({})), {12: 11.0, 13: 13.0, 14: 11.0, 15: None, 16: 11.0, 17: 11.0})

    def test_base_later_reads_basis_and_week_keys(self):
        ctx = SimpleNamespace(base_later_values=LATER)
        self.assertEqual(M.Ctx.base_later(ctx, "p1"), {14: 20.0, 16: 2.0})
        self.assertEqual(M.Ctx.base_later(ctx, "p1", "mean"), {14: 22.0, 16: 3.0})
        self.assertEqual(M.Ctx.base_later(SimpleNamespace(), "p1"), {})


class Values(unittest.TestCase):
    """model.base_later_values: the Base's pass per later week (full build), its copy (fast build), nothing on a replay."""

    def run_full(self, cache, fail=()):
        calls = []

        def live(U, season, week, sleeper_players=None, only=None, force=None):
            calls.append((week, set(only)))
            if week in fail:
                raise RuntimeError("x")
            return {"p1": {"healthy": 10.0 + week, "mean": 11.0 + week}, "p2": {"healthy": 4.0},
                    "q1": {"healthy": 18.0, "mean": 19.0}, "p9": {"healthy": None}}, {}
        with mock.patch("matrix.live", live), mock.patch.dict(os.environ, {"FAST_BUILD": "0"}):
            return M.base_later_values(inputs(cache), 13, NOW) + (calls,)

    def test_full_build_runs_every_week_after_next_and_keeps_a_copy(self):
        with tempfile.TemporaryDirectory() as d:
            out, notes, calls = self.run_full(d)
            self.assertEqual([c[0] for c in calls], list(range(15, M.LAST_REG_WEEK + 1)))
            self.assertTrue(all(c[1] == {"p1", "p2"} for c in calls))        # RB/WR/TE only
            self.assertEqual(out[15], {"p1": [25.0, 26.0], "p2": [4.0, 4.0]})  # no QB, no empty entry
            self.assertEqual(notes, [])
            with mock.patch.dict(os.environ, {"FAST_BUILD": "1"}), mock.patch("matrix.live", side_effect=AssertionError):
                fast, fnotes = M.base_later_values(inputs(d), 13, NOW)
            self.assertEqual(fast, out)
            self.assertEqual(fnotes, [])
            self.assertEqual(json.loads((Path(d) / "base_later_2026_13.json").read_text())["week"], 13)

    def test_a_failed_week_is_said_and_left_out(self):
        with tempfile.TemporaryDirectory() as d:
            out, notes, _ = self.run_full(d, fail={16})
            self.assertNotIn(16, out)
            self.assertIn(15, out)
            self.assertEqual(len(notes), 1)
            self.assertIn("Week 16", notes[0])
            self.assertLessEqual(len(notes[0]), M.SAY_MAX)

    def test_fast_build_without_a_copy_says_so(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, {"FAST_BUILD": "1"}):
            out, notes = M.base_later_values(inputs(d), 13, NOW)
            self.assertEqual(out, {})
            self.assertEqual(len(notes), 1)
            self.assertLessEqual(len(notes[0]), M.SAY_MAX)

    def test_a_replay_runs_nothing(self):
        with tempfile.TemporaryDirectory() as d, mock.patch("matrix.live", side_effect=AssertionError):
            self.assertEqual(M.base_later_values(inputs(d, "nflverse"), 13, NOW), ({}, []))


if __name__ == "__main__":
    unittest.main()
