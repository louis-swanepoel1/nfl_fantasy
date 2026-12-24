"""later_weeks.DERIVED_R1_FLAT (reports/later_weeks_r1_flat.md): off = today's numbers exactly and nothing is read,
on = R1's flat 0.30 share of own_model's own next-week / neutral mix at RB and WR on the bases that passed (the mean
basis), once, ahead of the other two later-week Base switches (offline, synthetic; stdlib only)."""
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
                "p3": {"healthy": 15.0, "mean": 16.0, "neutral": None, "neutral_med": None}},
       "next": {"p1": {"healthy": 17.0, "mean": 18.0}, "p3": {"healthy": 17.0, "mean": 18.0}}}
TODAY = {"median": {12: 11.0, 13: 13.0, 14: 11.0, 15: None, 16: 11.0, 17: 11.0},
         "mean": {12: 12.0, 13: 14.0, 14: 12.0, 15: None, 16: 12.0, 17: 12.0}}
BASES = ("median", "mean")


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


class Off(unittest.TestCase):
    def test_switch_is_off(self):
        self.assertIs(LW.DERIVED_R1_FLAT, False)

    def test_off_is_identical_on_both_bases(self):
        self.assertIs(LW.base_own_wanted(), False)
        for pos in ("RB", "WR", "TE", "QB", None):
            for basis in BASES:
                self.assertFalse(LW.r1_flat(basis))
                self.assertEqual(LW.cheap_share(pos, basis), 0.0)
                for n, u, lv in CASES:
                    self.assertEqual(LW.weekly(WEEKS, 12, n, u, lv, pos, basis=basis, base_own=20.0),
                                     LW.weekly(WEEKS, 12, n, u, lv, pos))

    def test_off_ignores_the_flat_share(self):
        with mock.patch.dict(LW.R1_FLAT_SHARE, {"RB": 0.9, "TE": 0.9}), \
                mock.patch.object(LW, "R1_FLAT_BASES", BASES):
            for basis in BASES:
                for pos in ("RB", "WR", "TE"):
                    self.assertEqual(LW.weekly(WEEKS, 12, 14.0, 10.0, None, pos, basis=basis, base_own=20.0)[14], 12.0)

    def test_off_the_board_reads_no_base_number(self):
        for basis in BASES:
            self.assertEqual(ros(board(), basis), TODAY[basis])
        ctx = board()
        ctx.base_own = mock.Mock(side_effect=AssertionError("read while off"))
        ros(ctx), ros(ctx, "mean")
        self.assertEqual(M.Ctx.base_own(SimpleNamespace(base_raw_values={}), "p1", "mean"), (None, None, None))

    def test_off_the_build_keeps_nothing(self):
        src = Path(M.__file__).read_text()
        self.assertIn("if _LW.base_own_wanted() and inp.matrix is not None else {})", src)
        self.assertIn("if LW.base_own_wanted() else None)", src)
        self.assertNotIn("LW.DERIVED_BASE_CHEAP", src.replace("later_weeks.DERIVED_BASE_CHEAP", ""))


class TheShare(unittest.TestCase):
    def test_the_share_is_r1s(self):
        import blend_model
        self.assertEqual(set(LW.R1_FLAT_SHARE), {"RB", "WR"})
        self.assertNotIn("TE", LW.R1_FLAT_SHARE)
        for pos, b in LW.R1_FLAT_SHARE.items():
            self.assertEqual(b, blend_model.R1_DERIVED["lean"][pos]["base"])
        self.assertEqual(LW.R1_FLAT_SHARE, {"RB": 0.30, "WR": 0.30})

    def test_the_wired_bases(self):
        # The registered rule: the median leg failed (RB 2026 z -1.6), the mean leg passed: the mean basis only.
        self.assertEqual(LW.R1_FLAT_BASES, ("mean",))


class On(unittest.TestCase):
    def setUp(self):
        p = mock.patch.object(LW, "DERIVED_R1_FLAT", True)
        p.start()
        self.addCleanup(p.stop)

    def test_on_moves_later_weeks_only(self):
        self.assertIs(LW.base_own_wanted(), True)
        for basis in BASES:
            for pos in ("RB", "WR", "TE", "QB", "K", "DEF", None):
                w = LW.weekly(WEEKS, 12, 14.0, 10.0, None, pos, basis=basis, base_own=20.0)
                today = LW.weekly(WEEKS, 12, 14.0, 10.0, None, pos)
                self.assertEqual((w[12], w[13]), (11.0, 14.0))               # this week and next keep their values
                self.assertIsNone(w[15])                                     # a bye stays empty
                if basis in LW.R1_FLAT_BASES and pos in LW.R1_FLAT_SHARE:
                    want = round(0.7 * 12.0 + 0.3 * 20.0, 1)
                    self.assertEqual((w[14], w["16"], w[17]), (want, want, want))
                    self.assertNotEqual(want, 12.0)
                else:                                                        # TE, QB, K, DEF; a basis not wired
                    self.assertEqual(w, today)

    def test_on_without_a_base_number_keeps_today(self):
        for basis in BASES:
            for x in (None, float("nan"), "x"):
                self.assertEqual(LW.weekly(WEEKS, 12, 14.0, 10.0, None, "RB", basis=basis, base_own=x),
                                 LW.weekly(WEEKS, 12, 14.0, 10.0, None, "RB"))
        self.assertEqual(LW.weekly(WEEKS, 12, None, None, None, "WR", basis="mean", base_own=20.0), WEEKS)

    def test_one_share_never_two(self):
        with mock.patch.object(LW, "DERIVED_BASE_CHEAP", True), mock.patch.object(LW, "DERIVED_BASE", True), \
                mock.patch.object(LW, "BASE_BASES", BASES):
            for pos in LW.R1_FLAT_SHARE:
                w = LW.weekly(WEEKS, 12, 14.0, 10.0, None, pos, base_weeks={14: 40.0, 17: 40.0},
                              basis="mean", base_own=20.0)
                self.assertEqual((w[14], w[17]), (round(0.7 * 12.0 + 0.3 * 20.0, 1),) * 2)
                # no Base number: the flat basis takes no per-week share in its place
                w = LW.weekly(WEEKS, 12, 14.0, 10.0, None, pos, base_weeks={14: 40.0}, basis="mean", base_own=None)
                self.assertEqual(w[14], 12.0)
            # TE on the flat basis takes nothing from the other two switches
            w = LW.weekly(WEEKS, 12, 14.0, 10.0, None, "TE", base_weeks={14: 40.0}, basis="mean", base_own=20.0)
            self.assertEqual(w[14], 12.0)
            # a basis not wired keeps what the other switches say (the cheap table here)
            w = LW.weekly(WEEKS, 12, 14.0, 10.0, None, "RB", base_weeks={14: 40.0}, basis="median", base_own=20.0)
            b = LW.CHEAP_SHARE["median"]["RB"]
            self.assertEqual(w[14], round((1 - b) * 12.0 + b * 20.0, 1))

    def test_on_the_board(self):
        med, mean = ros(board()), ros(board(), "mean")
        self.assertEqual(med, TODAY["median"])                               # the median basis is not wired
        self.assertEqual(mean[14], round(0.70 * 12.0 + 0.30 * 16.0, 1))      # blend (14 + 10) / 2, Base (18 + 14) / 2
        self.assertEqual((mean[16], mean[17]), (mean[14], mean[14]))
        self.assertIsNone(mean[15])
        self.assertEqual((mean[12], mean[13]), (12.0, 14.0))                 # this week and next do not move
        self.assertEqual(ros(board(), "mean", "WR")[14], mean[14])
        self.assertEqual(ros(board(), "mean", "TE"), TODAY["mean"])
        self.assertEqual(ros(board(), "mean", pid="p3"), TODAY["mean"])      # no neutral game: no Base number
        self.assertEqual(ros(board({}), "mean"), TODAY["mean"])


def ros_full(ctx, basis="median", pos="RB", pid="p1"):
    return M.Ctx.skill_ros_live(ctx, {"pos": pos, "team": "KC", "gsis": "g1"}, pid, 12, basis)


FLAT = round(0.7 * 12.0 + 0.3 * 20.0, 1)           # weekly(): blend 12.0, Base 20.0
SETTINGS = (("RB", "WR"), ("WR",), ("RB",), ())


class ThePositions(unittest.TestCase):
    """R1_FLAT_POS: the positions R1's flat share reaches while the switch is on (round 2's WR-only setting)."""

    def test_pinned_off_and_default_set(self):
        self.assertIs(LW.DERIVED_R1_FLAT, False)
        self.assertEqual(LW.R1_FLAT_POS, ("RB", "WR"))

    def test_off_whatever_the_set(self):
        today = {(pos, basis, c): LW.weekly(WEEKS, 12, *c, pos, basis=basis, base_own=20.0)
                 for pos in ("RB", "WR", "TE", None) for basis in BASES for c in CASES}
        for setting in SETTINGS + (("TE",), ("RB", "WR", "TE")):
            with mock.patch.object(LW, "R1_FLAT_POS", setting):
                for (pos, basis, c), want in today.items():
                    self.assertEqual(LW.weekly(WEEKS, 12, *c, pos, basis=basis, base_own=20.0), want)
                    self.assertEqual(want, LW.weekly(WEEKS, 12, *c, pos))
                    self.assertEqual(LW.cheap_share(pos, basis), 0.0)
                for basis in BASES:
                    for pos in ("RB", "WR", "TE"):
                        self.assertEqual(ros(board(), basis, pos), TODAY[basis])

    def _check_on(self, setting, movers):
        with mock.patch.object(LW, "DERIVED_R1_FLAT", True), mock.patch.object(LW, "R1_FLAT_POS", setting):
            for basis in BASES:
                for pos in ("RB", "WR", "TE"):
                    w = LW.weekly(WEEKS, 12, 14.0, 10.0, None, pos, basis=basis, base_own=20.0)
                    off = LW.weekly(WEEKS, 12, 14.0, 10.0, None, pos)
                    b = ros_full(board(), basis, pos)
                    if basis == "mean" and pos in movers:
                        self.assertEqual((w[14], w["16"], w[17]), (FLAT,) * 3)
                        self.assertEqual({k: w[k] for k in (12, 13, 15)}, {k: off[k] for k in (12, 13, 15)})
                        flat = round(0.70 * 12.0 + 0.30 * 16.0, 1)
                        self.assertEqual(b["weekly"], {**TODAY["mean"], 14: flat, 16: flat, 17: flat})
                        self.assertNotEqual(b["value"], round(sum(v for v in TODAY["mean"].values() if v), 1))
                    else:
                        self.assertEqual(w, off)
                        self.assertEqual(b["weekly"], TODAY[basis])
                        self.assertEqual(b["value"], round(sum(v for v in TODAY[basis].values() if v), 1))

    def test_on_default_moves_rb_and_wr_mean_only(self):
        self._check_on(("RB", "WR"), {"RB", "WR"})

    def test_on_wr_only_moves_wr_mean_only(self):
        self._check_on(("WR",), {"WR"})

    def test_this_week_and_next_never_move(self):
        for setting in SETTINGS:
            with mock.patch.object(LW, "DERIVED_R1_FLAT", True), mock.patch.object(LW, "R1_FLAT_POS", setting):
                for basis in BASES:
                    for pos in ("RB", "WR", "TE"):
                        w = LW.weekly(WEEKS, 12, 14.0, 10.0, None, pos, basis=basis, base_own=20.0)
                        self.assertEqual((w[12], w[13]), (11.0, 14.0))
                        b = ros(board(), basis, pos)
                        self.assertEqual((b[12], b[13]), (TODAY[basis][12], TODAY[basis][13]))

    def test_outside_the_set_never_two_shares(self):
        with mock.patch.object(LW, "DERIVED_R1_FLAT", True), mock.patch.object(LW, "R1_FLAT_POS", ("WR",)), \
                mock.patch.object(LW, "DERIVED_BASE_CHEAP", True), mock.patch.object(LW, "DERIVED_BASE", True), \
                mock.patch.object(LW, "BASE_BASES", BASES):
            for pos in ("RB", "TE"):                          # outside the set on the flat basis: today's value
                self.assertEqual(LW.cheap_share(pos, "mean"), 0.0)
                w = LW.weekly(WEEKS, 12, 14.0, 10.0, None, pos, base_weeks={14: 40.0, 17: 40.0},
                              basis="mean", base_own=20.0)
                self.assertEqual((w[14], w[17]), (12.0, 12.0))
            w = LW.weekly(WEEKS, 12, 14.0, 10.0, None, "WR", base_weeks={14: 40.0, 17: 40.0},
                          basis="mean", base_own=20.0)
            self.assertEqual((w[14], w[17]), (FLAT, FLAT))     # inside: 0.30 once
            # the median basis is not R1's: RB keeps what the other switches say (the cheap table)
            w = LW.weekly(WEEKS, 12, 14.0, 10.0, None, "RB", base_weeks={14: 40.0}, basis="median", base_own=20.0)
            b = LW.CHEAP_SHARE["median"]["RB"]
            self.assertEqual(w[14], round((1 - b) * 12.0 + b * 20.0, 1))


if __name__ == "__main__":
    unittest.main()
