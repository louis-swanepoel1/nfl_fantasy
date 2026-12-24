"""later_weeks.DERIVED_STACK (reports/derive_ros_stack.md): off = today's numbers exactly, on = the three-member
stack on the mean basis only (offline, synthetic; stdlib only)."""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import later_weeks as LW  # noqa: E402
import model as M  # noqa: E402

CASES = [(14.0, 10.0, 12.5, 16.0), (3.2, 6.8, 4.0, 1.5), (0.0, 5.5, 1.0, 9.0), (21.3, 17.7, None, 30.0)]
WEEKS = {12: 11.0, 13: 14.0, 14: 9.0, 15: None, 16: 8.0, 17: 13.0}
ENTRY = {"base": 10.0, "mean": 12.0, "healthy": 11.0, "neutral": 10.0, "neutral_med": 9.0}
NEXT = {"mean": 14.0, "healthy": 13.0}


def board(points=(20.0, 10.0, 30.0)):
    """A stand-in for model.Ctx with just what skill_ros_live reads."""
    ctx = SimpleNamespace(
        live_values=lambda pid, team: (ENTRY, ENTRY, NEXT),
        skill_ros=lambda prof, start, k: {"weekly": {12: 9.0, 13: 9.5, 14: 9.1, 15: None, 16: 9.3}},
        ros=lambda weekly: {"value": round(sum(v for v in weekly.values() if v is not None), 1)},
        season_points=lambda prof, before: list(points), base_raw_values={})
    ctx.base_own = lambda pid, basis="median": M.Ctx.base_own(ctx, pid, basis)   # R1's flat share (shipped on) reads it
    return ctx


def ros(ctx, basis="mean"):
    return M.Ctx.skill_ros_live(ctx, {"pos": "RB", "team": "KC", "gsis": "g1"}, "p1", 12, basis)["weekly"]


class Off(unittest.TestCase):
    def test_switch_is_off(self):
        self.assertIs(LW.DERIVED_STACK, False)

    def test_off_ignores_the_season_average(self):
        for n, u, lv, s in CASES:
            for pos in ("RB", "WR", "TE", None):
                self.assertEqual(LW.later_value(n, u, lv, pos, s), LW.later_value(n, u, lv, pos))
                self.assertEqual(LW.later_value(n, u, lv, pos, s), 0.5 * n + 0.5 * u)
                self.assertEqual(LW.weekly(WEEKS, 12, n, u, lv, pos, s), LW.weekly(WEEKS, 12, n, u, lv, pos))

    def test_off_has_no_third_member(self):
        self.assertIsNone(LW.stack_member([20.0, 10.0, 30.0], 12.0))

    def test_off_the_board_is_today(self):
        for basis, later in (("mean", 12.0), ("median", 11.0)):
            w = ros(board(), basis)
            self.assertEqual((w[14], w[16], w[15]), (later, later, None))
        self.assertEqual(ros(board((99.0, 99.0))), ros(board((1.0, 1.0))))


class On(unittest.TestCase):
    def setUp(self):
        p = mock.patch.object(LW, "DERIVED_STACK", True)
        p.start()
        self.addCleanup(p.stop)

    def test_the_weights(self):
        self.assertEqual(LW.STACK_WEIGHTS, (0.335, 0.515, 0.15))
        self.assertAlmostEqual(sum(LW.STACK_WEIGHTS), 1.0)
        self.assertTrue(all(w >= 0 for w in LW.STACK_WEIGHTS))
        self.assertEqual(LW.STACK_MIN_GAMES, 2)

    def test_on_is_the_stack(self):
        a, b, c = LW.STACK_WEIGHTS
        for n, u, lv, s in CASES:
            self.assertAlmostEqual(LW.later_value(n, u, lv, "RB", s), a * n + b * u + c * s)
        self.assertAlmostEqual(LW.later_value(14.0, 10.0, None, "WR", 20.0), 12.84)

    def test_bye_next_week_weights_the_level(self):
        a, b, c = LW.STACK_WEIGHTS
        self.assertAlmostEqual(LW.later_value(None, 10.0, 12.0, "RB", 20.0), a * 12.0 + b * 10.0 + c * 20.0)

    def test_a_missing_member_is_unchanged(self):
        self.assertEqual(LW.later_value(14.0, None, None, "RB", 20.0), 14.0)
        self.assertEqual(LW.later_value(None, 10.0, None, "RB", 20.0), 10.0)
        self.assertIsNone(LW.later_value(None, None, None, "RB", 20.0))
        self.assertEqual(LW.later_value(14.0, 10.0, None, "RB", None), 12.0)      # no season average: today's rule

    def test_season_average_counts_only_games_played(self):
        self.assertAlmostEqual(LW.stack_member([20.0, 10.0, 30.0], 5.0), 20.0)
        self.assertAlmostEqual(LW.stack_member([20.0, None, 10.0], 5.0), 15.0)    # a missed game is not a zero
        self.assertAlmostEqual(LW.stack_member([0.0, 10.0], 5.0), 5.0)            # a played zero is a game

    def test_under_two_games_the_level_stands_in(self):
        self.assertEqual(LW.stack_member([25.0], 12.0), 12.0)
        self.assertEqual(LW.stack_member([], 12.0), 12.0)
        self.assertEqual(LW.stack_member(None, 12.0), 12.0)
        self.assertIsNone(LW.stack_member([25.0], None))

    def test_weekly_moves_only_weeks_after_next(self):
        out = LW.weekly(WEEKS, 12, 14.0, 10.0, None, "RB", 20.0)
        self.assertEqual((out[12], out[13], out[15]), (11.0, 14.0, None))
        self.assertEqual((out[14], out[16], out[17]), (12.8, 12.8, 12.8))

    def test_the_board_stacks_the_mean_basis_only(self):
        w = ros(board())
        self.assertEqual((w[12], w[13], w[15]), (12.0, 14.0, None))                # this week, next week, bye
        self.assertEqual((w[14], w[16]), (12.8, 12.8))                             # 0.335*14 + 0.515*10 + 0.15*20
        med = ros(board(), "median")
        self.assertEqual((med[14], med[16]), (11.0, 11.0))                         # the median basis never stacks
        self.assertNotEqual(ros(board((30.0, 30.0)))[14], w[14])

    def test_the_board_uses_the_level_under_two_games(self):
        a, b, c = LW.STACK_WEIGHTS
        self.assertEqual(ros(board((40.0,)))[14], round(a * 14.0 + b * 10.0 + c * 12.0, 1))

    def test_the_stack_replaces_the_derived_next_weight(self):
        with mock.patch.object(LW, "DERIVED_NEXT", True):
            self.assertAlmostEqual(LW.later_value(14.0, 10.0, None, "TE", 20.0), 12.84)
            self.assertAlmostEqual(LW.later_value(14.0, 10.0, None, "TE", None), 0.10 * 14.0 + 0.90 * 10.0)


class SeasonPoints(unittest.TestCase):
    def test_games_before_the_week_only(self):
        rows = {"g1": {1: {"pts": 8.0}, 2: {"pts": 0.0}, 4: {"pts": 21.5}, 6: {"pts": 99.0}}}     # bye or miss: week 3, 5
        ctx = SimpleNamespace(cur=SimpleNamespace(rows=rows), s={"rec": 1.0})
        with mock.patch.object(M, "total_points", lambda r, s, pos: r["pts"]):
            self.assertEqual(M.Ctx.season_points(ctx, {"gsis": "g1", "pos": "WR"}, 6), [8.0, 0.0, 21.5])
            self.assertEqual(M.Ctx.season_points(ctx, {"gsis": "g1", "pos": "WR"}, 2), [8.0])
            self.assertEqual(M.Ctx.season_points(ctx, {"gsis": "nobody", "pos": "WR"}, 6), [])
            self.assertEqual(M.Ctx.season_points(ctx, {"pos": "WR"}, 6), [])


if __name__ == "__main__":
    unittest.main()
