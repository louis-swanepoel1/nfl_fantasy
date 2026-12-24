"""later_weeks.DERIVED_BASE_CHEAP (reports/later_weeks_base_cheap.md): off = today's numbers exactly and nothing is
read, on = the derived share of own_model's own next-week / neutral mix, per position, on both bases (offline,
synthetic; stdlib only)."""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import later_weeks as LW  # noqa: E402
import model as M  # noqa: E402

CASES = [(14.0, 10.0, 12.5), (3.2, 6.8, 4.0), (0.0, 5.5, 1.0), (21.3, 17.7, None)]
WEEKS = {12: 11.0, 13: 14.0, 14: 9.0, 15: None, "16": 8.0, 17: 13.0}       # a str key, as after JSON; a bye in 15
ENTRY = {"base": 10.0, "mean": 12.0, "healthy": 11.0, "neutral": 10.0, "neutral_med": 9.0}     # the blend's
NEXT = {"mean": 14.0, "healthy": 13.0}
RAW = {"live": {"p1": {"healthy": 15.0, "mean": 16.0, "neutral": 14.0, "neutral_med": 13.0},   # own_model's
                "p3": {"healthy": 15.0, "mean": 16.0, "neutral": None, "neutral_med": None},
                "p4": {"healthy": 6.0, "mean": 7.0, "neutral": 8.0, "neutral_med": 5.0}},
       "next": {"p1": {"healthy": 17.0, "mean": 18.0}, "p3": {"healthy": 17.0, "mean": 18.0}}}
TODAY = {"median": {12: 11.0, 13: 13.0, 14: 11.0, 15: None, 16: 11.0, 17: 11.0},
         "mean": {12: 12.0, 13: 14.0, 14: 12.0, 15: None, 16: 12.0, 17: 12.0}}


def board(raw=RAW):
    """A stand-in for model.Ctx with just what skill_ros_live reads."""
    ctx = SimpleNamespace(
        live_values=lambda pid, team: (ENTRY, ENTRY, NEXT),
        skill_ros=lambda prof, start, k: {"weekly": {12: 9.0, 13: 9.5, 14: 9.1, 15: None, 16: 9.3, 17: 9.0}},
        ros=lambda weekly: {"value": round(sum(v for v in weekly.values() if v is not None), 1)},
        season_points=lambda prof, before: [], base_later_values={}, base_raw_values=raw)
    ctx.base_later = lambda pid, basis="median": M.Ctx.base_later(ctx, pid, basis)
    ctx.base_own = lambda pid, basis="median": M.Ctx.base_own(ctx, pid, basis)
    return ctx


def ros(ctx, basis="median", pos="RB", pid="p1"):
    return M.Ctx.skill_ros_live(ctx, {"pos": pos, "team": "KC", "gsis": "g1"}, pid, 12, basis)["weekly"]


def r1_flat_off(case):
    """This suite tests DERIVED_BASE_CHEAP alone: R1's flat share (later_weeks.DERIVED_R1_FLAT, shipped on for RB and
    WR on the mean basis) is patched off for the test; its precedence over this switch is pinned in tests/test_r1_flat.py."""
    p = mock.patch.object(LW, "DERIVED_R1_FLAT", False)
    p.start()
    case.addCleanup(p.stop)


class Off(unittest.TestCase):
    def setUp(self):
        r1_flat_off(self)

    def test_switch_is_off(self):
        self.assertIs(LW.DERIVED_BASE_CHEAP, False)

    def test_off_is_identical_on_both_bases(self):
        for pos in ("RB", "WR", "TE", "QB", None):
            for basis in ("median", "mean"):
                self.assertEqual(LW.cheap_share(pos, basis), 0.0)
                self.assertEqual(LW.with_cheap_base(11.3, 20.0, pos, basis), 11.3)
                for n, u, lv in CASES:
                    self.assertEqual(LW.weekly(WEEKS, 12, n, u, lv, pos, basis=basis, base_own=20.0),
                                     LW.weekly(WEEKS, 12, n, u, lv, pos))

    def test_off_ignores_the_share_table(self):
        with mock.patch.dict(LW.CHEAP_SHARE, {"median": {"RB": 0.9}, "mean": {"RB": 0.9}}):
            for basis in ("median", "mean"):
                self.assertEqual(LW.weekly(WEEKS, 12, 14.0, 10.0, None, "RB", basis=basis, base_own=20.0)[14], 12.0)

    def test_off_the_board_reads_no_base_number(self):
        for basis in ("median", "mean"):
            self.assertEqual(ros(board(), basis), TODAY[basis])
            self.assertEqual(ros(board({}), basis), TODAY[basis])
        ctx = board()
        ctx.base_own = mock.Mock(side_effect=AssertionError("read while off"))
        ros(ctx), ros(ctx, "mean")

    def test_off_the_build_keeps_nothing(self):
        src = Path(M.__file__).read_text()
        self.assertIn("if _LW.base_own_wanted() and inp.matrix is not None else {})", src)
        self.assertIn("if LW.base_own_wanted() else None)", src)
        self.assertIs(LW.base_own_wanted(), False)       # off (with DERIVED_R1_FLAT patched off): nothing kept or read
        with mock.patch.object(LW, "DERIVED_BASE_CHEAP", True):
            self.assertIs(LW.base_own_wanted(), True)

    def test_shipped_the_build_keeps_own_models_numbers(self):
        # As shipped, R1's flat share is on (WR, mean basis; owner, 24 Dec 2026), so the build keeps and reads
        # own_model's own later numbers although this switch is off.
        with mock.patch.object(LW, "DERIVED_R1_FLAT", True):
            self.assertIs(LW.base_own_wanted(), True)


class On(unittest.TestCase):
    def setUp(self):
        r1_flat_off(self)
        p = mock.patch.object(LW, "DERIVED_BASE_CHEAP", True)
        p.start()
        self.addCleanup(p.stop)

    def test_the_derived_values(self):
        self.assertEqual(LW.CHEAP_SHARE, {"median": {"RB": 0.45, "WR": 0.35, "TE": 0.15},
                                          "mean": {"RB": 0.60, "WR": 0.50, "TE": 0.225}})
        self.assertEqual(LW.CHEAP_NEXT, 0.5)

    def test_base_own_value(self):
        self.assertEqual(LW.base_own_value(17.0, 13.0, 15.0), 15.0)
        self.assertEqual(LW.base_own_value(None, 13.0, 15.0), 14.0)          # his bye next week: the level stands in
        self.assertIsNone(LW.base_own_value(17.0, None, 15.0))               # no neutral game: no Base number
        self.assertIsNone(LW.base_own_value(None, 13.0, None))
        self.assertIsNone(LW.base_own_value(float("nan"), 13.0, float("nan")))
        with mock.patch.object(LW, "DERIVED_NEXT", True):                    # the other switches never move it
            self.assertEqual(LW.base_own_value(17.0, 13.0, 15.0), 15.0)

    def test_on_mixes_the_share_of_its_basis(self):
        for basis, shares in LW.CHEAP_SHARE.items():
            for pos, b in shares.items():
                w = LW.weekly(WEEKS, 12, 14.0, 10.0, None, pos, basis=basis, base_own=20.0)
                want = round((1 - b) * 12.0 + b * 20.0, 1)
                self.assertEqual((w[12], w[13]), (11.0, 14.0))               # this week and next keep their values
                self.assertEqual((w[14], w["16"], w[17]), (want, want, want))
                self.assertIsNone(w[15])                                     # a bye stays empty
                self.assertNotEqual(want, 12.0)
        self.assertNotEqual(LW.weekly(WEEKS, 12, 14.0, 10.0, None, "RB", basis="mean", base_own=20.0)[14],
                            LW.weekly(WEEKS, 12, 14.0, 10.0, None, "RB", basis="median", base_own=20.0)[14])

    def test_on_other_positions_and_no_base_number_keep_today(self):
        for basis in ("median", "mean"):
            for pos in ("QB", "K", "DEF", None):
                self.assertEqual(LW.weekly(WEEKS, 12, 14.0, 10.0, None, pos, basis=basis, base_own=20.0),
                                 LW.weekly(WEEKS, 12, 14.0, 10.0, None, pos))
            for x in (None, float("nan"), "x"):
                self.assertEqual(LW.weekly(WEEKS, 12, 14.0, 10.0, None, "RB", basis=basis, base_own=x),
                                 LW.weekly(WEEKS, 12, 14.0, 10.0, None, "RB"))
        self.assertIsNone(LW.with_cheap_base(None, 20.0, "RB"))
        self.assertEqual(LW.weekly(WEEKS, 12, None, None, None, "RB", base_own=20.0), WEEKS)   # no value of ours

    def test_one_base_share_never_two(self):
        with mock.patch.object(LW, "DERIVED_BASE", True):
            w = LW.weekly(WEEKS, 12, 14.0, 10.0, None, "RB", base_weeks={14: 40.0, 17: 40.0}, base_own=20.0)
            self.assertEqual(w[14], round(0.55 * 12.0 + 0.45 * 20.0, 1))
            w = LW.weekly(WEEKS, 12, 14.0, 10.0, None, "RB", base_weeks={14: 40.0}, base_own=None)
            self.assertEqual(w[14], round(0.55 * 12.0 + 0.45 * 40.0, 1))     # without it, DERIVED_BASE's own rule

    def test_ctx_base_own_reads_own_model_before_the_blend(self):
        ctx = SimpleNamespace(base_raw_values=RAW)
        self.assertEqual(M.Ctx.base_own(ctx, "p1"), (17.0, 13.0, 15.0))
        self.assertEqual(M.Ctx.base_own(ctx, "p1", "mean"), (18.0, 14.0, 16.0))
        self.assertEqual(M.Ctx.base_own(ctx, "p4"), (None, 5.0, 6.0))        # no next-week row
        self.assertEqual(M.Ctx.base_own(ctx, "zz", "mean"), (None, None, None))
        self.assertEqual(M.Ctx.base_own(SimpleNamespace(), "p1"), (None, None, None))
        shared = SimpleNamespace(_shared={("live", 12): (RAW["live"], {}), ("next", 12): (RAW["next"], [])})
        self.assertIs(M._raw_values(shared, ("live", 12)), RAW["live"])
        self.assertIs(M._raw_values(shared, ("next", 12)), RAW["next"])
        self.assertEqual(M._raw_values(shared, ("next", 13)), {})

    def test_on_the_board_serves_it_on_both_bases(self):
        med, mean = ros(board()), ros(board(), "mean")
        self.assertEqual(med[14], round(0.55 * 11.0 + 0.45 * 15.0, 1))       # blend (13 + 9) / 2, Base (17 + 13) / 2
        self.assertEqual(mean[14], round(0.40 * 12.0 + 0.60 * 16.0, 1))      # blend (14 + 10) / 2, Base (18 + 14) / 2
        for w in (med, mean):
            self.assertEqual((w[16], w[17]), (w[14], w[14]))
            self.assertIsNone(w[15])
        self.assertEqual((med[12], med[13], mean[12], mean[13]), (11.0, 13.0, 12.0, 14.0))
        self.assertEqual(ros(board(), "median", "TE")[14], round(0.85 * 11.0 + 0.15 * 15.0, 1))
        self.assertEqual(ros(board(), "mean", "WR")[14], round(0.50 * 12.0 + 0.50 * 16.0, 1))

    def test_on_a_player_without_a_base_number_keeps_today(self):
        for basis in ("median", "mean"):
            self.assertEqual(ros(board({}), basis), TODAY[basis])
            self.assertEqual(ros(board(), basis, pid="p3"), TODAY[basis])    # no neutral game
            self.assertEqual(ros(board(), basis, pid="zz"), TODAY[basis])
        self.assertEqual(ros(board(), pid="p4")[14], round(0.55 * 11.0 + 0.45 * 5.5, 1))   # level stands in for next


if __name__ == "__main__":
    unittest.main()
