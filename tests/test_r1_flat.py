"""later_weeks.DERIVED_R1_FLAT (reports/later_weeks_r1_flat.md, reports/later_median.md): shipped ON for RB and WR on
the mean basis by the owner's word, 24 Dec 2026 ("RB and WR for 2027 (Recommended)"; it replaced the same day's "WR-only
on for 2027"), and on the median basis, 26 Dec 2026 ("Today's method + lean + 2 tests (Recommended)", after 25 Dec's
"Apply to median too"). On = R1's flat 0.30 share of own_model's own next-week / neutral mix at the positions in
R1_FLAT_POS on the bases in R1_FLAT_BASES (mean and median), once, ahead of the other two later-week Base switches;
off (patched) = today's numbers exactly and nothing is read (offline, synthetic; stdlib only)."""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import later_weeks as LW  # noqa: E402
import model as M  # noqa: E402

# The board stand-in's later weeks with R1's flat share: blend (14 + 10) / 2 = 12 and Base (18 + 14) / 2 = 16 on the
# mean; blend (13 + 9) / 2 = 11 and Base (17 + 13) / 2 = 15 on the median (healthy, neutral_med).
MEAN_FLAT = round(0.70 * 12.0 + 0.30 * 16.0, 1)
MED_FLAT = round(0.70 * 11.0 + 0.30 * 15.0, 1)
BOARD_FLAT = {"mean": MEAN_FLAT, "median": MED_FLAT}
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


def switched_off(case):
    """Patch the switch off for the rest of the test (the shipped setting is on)."""
    p = mock.patch.object(LW, "DERIVED_R1_FLAT", False)
    p.start()
    case.addCleanup(p.stop)


class Off(unittest.TestCase):
    """The switch patched off: today's numbers exactly, nothing read."""

    def setUp(self):
        switched_off(self)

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
        # Mean basis 24 Dec 2026; median basis 26 Dec 2026 (registered primary median_flat_030_rbwr passed all four
        # checks: weekly +0.32%, z 6.0; close pairs +2.29 points; RB 2026 z -1.64 above season_check's -2 cut).
        self.assertEqual(LW.R1_FLAT_BASES, ("mean", "median"))


class On(unittest.TestCase):
    """The mechanism with round 1's set, ("RB", "WR") (the shipped set, the same ("RB", "WR"), is pinned in Shipped)."""

    def setUp(self):
        for name, v in (("DERIVED_R1_FLAT", True), ("R1_FLAT_POS", ("RB", "WR"))):
            p = mock.patch.object(LW, name, v)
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
            for basis in BASES:                              # both bases are R1's: 0.30 once, never two
                for pos in LW.R1_FLAT_SHARE:
                    w = LW.weekly(WEEKS, 12, 14.0, 10.0, None, pos, base_weeks={14: 40.0, 17: 40.0},
                                  basis=basis, base_own=20.0)
                    self.assertEqual((w[14], w[17]), (round(0.7 * 12.0 + 0.3 * 20.0, 1),) * 2)
                    # no Base number: the flat basis takes no per-week share in its place
                    w = LW.weekly(WEEKS, 12, 14.0, 10.0, None, pos, base_weeks={14: 40.0}, basis=basis,
                                  base_own=None)
                    self.assertEqual(w[14], 12.0)
                # TE on the flat basis takes nothing from the other two switches
                w = LW.weekly(WEEKS, 12, 14.0, 10.0, None, "TE", base_weeks={14: 40.0}, basis=basis, base_own=20.0)
                self.assertEqual(w[14], 12.0)
            # a basis not wired (the bases patched back to the mean) keeps what the other switches say (the cheap table)
            with mock.patch.object(LW, "R1_FLAT_BASES", ("mean",)):
                w = LW.weekly(WEEKS, 12, 14.0, 10.0, None, "RB", base_weeks={14: 40.0}, basis="median", base_own=20.0)
                b = LW.CHEAP_SHARE["median"]["RB"]
                self.assertEqual(w[14], round((1 - b) * 12.0 + b * 20.0, 1))

    def test_on_the_board(self):
        med, mean = ros(board()), ros(board(), "mean")
        self.assertEqual(med, {**TODAY["median"], 14: MED_FLAT, 16: MED_FLAT, 17: MED_FLAT})
        with mock.patch.object(LW, "R1_FLAT_BASES", ("mean",)):             # patched back: the median weeks as today
            self.assertEqual(ros(board()), TODAY["median"])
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
    """R1_FLAT_POS: the positions R1's flat share reaches while the switch is on (shipped: ("RB", "WR"))."""

    def test_off_whatever_the_set(self):
        switched_off(self)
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
                    if pos in movers:                                 # both bases are wired
                        self.assertEqual((w[14], w["16"], w[17]), (FLAT,) * 3)
                        self.assertEqual({k: w[k] for k in (12, 13, 15)}, {k: off[k] for k in (12, 13, 15)})
                        flat = BOARD_FLAT[basis]
                        self.assertEqual(b["weekly"], {**TODAY[basis], 14: flat, 16: flat, 17: flat})
                        self.assertNotEqual(b["value"], round(sum(v for v in TODAY[basis].values() if v), 1))
                    else:
                        self.assertEqual(w, off)
                        self.assertEqual(b["weekly"], TODAY[basis])
                        self.assertEqual(b["value"], round(sum(v for v in TODAY[basis].values() if v), 1))

    def test_on_default_moves_rb_and_wr_both_bases(self):
        self._check_on(("RB", "WR"), {"RB", "WR"})

    def test_on_wr_only_moves_wr_both_bases(self):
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
            for basis in BASES:
                for pos in ("RB", "TE"):                      # outside the set on a flat basis: today's value
                    self.assertEqual(LW.cheap_share(pos, basis), 0.0)
                    w = LW.weekly(WEEKS, 12, 14.0, 10.0, None, pos, base_weeks={14: 40.0, 17: 40.0},
                                  basis=basis, base_own=20.0)
                    self.assertEqual((w[14], w[17]), (12.0, 12.0))
                w = LW.weekly(WEEKS, 12, 14.0, 10.0, None, "WR", base_weeks={14: 40.0, 17: 40.0},
                              basis=basis, base_own=20.0)
                self.assertEqual((w[14], w[17]), (FLAT, FLAT))     # inside: 0.30 once
            # with the median basis patched out of R1's: RB keeps what the other switches say (the cheap table)
            with mock.patch.object(LW, "R1_FLAT_BASES", ("mean",)):
                w = LW.weekly(WEEKS, 12, 14.0, 10.0, None, "RB", base_weeks={14: 40.0}, basis="median", base_own=20.0)
                b = LW.CHEAP_SHARE["median"]["RB"]
                self.assertEqual(w[14], round((1 - b) * 12.0 + b * 20.0, 1))


POSITIONS = ("RB", "WR", "TE", "QB", "K", "DEF", None)


def off_and_on(fn):
    """fn() with the switch patched off, then as shipped."""
    with mock.patch.object(LW, "DERIVED_R1_FLAT", False):
        off = fn()
    return off, fn()


class Shipped(unittest.TestCase):
    """The shipped setting (owner, 24 Dec 2026: "RB and WR for 2027 (Recommended)"; median basis 26 Dec 2026:
    "Today's method + lean + 2 tests (Recommended)") against the switch patched off. Turning the switch off, changing
    R1_FLAT_POS or dropping a basis from R1_FLAT_BASES fails here."""

    def test_pinned_on_rb_and_wr_both_bases(self):
        self.assertIs(LW.DERIVED_R1_FLAT, True)
        self.assertEqual(LW.R1_FLAT_POS, ("RB", "WR"))
        self.assertEqual(LW.R1_FLAT_BASES, ("mean", "median"))
        self.assertEqual(LW.R1_FLAT_SHARE["WR"], 0.30)
        self.assertEqual(LW.R1_FLAT_SHARE["RB"], 0.30)
        self.assertIs(LW.base_own_wanted(), True)
        self.assertIs(LW.DERIVED_BASE_CHEAP, False)
        self.assertIs(LW.DERIVED_BASE, False)
        self.assertEqual(LW.cheap_share("WR", "mean"), 0.30)
        self.assertEqual(LW.cheap_share("RB", "mean"), 0.30)
        self.assertEqual(LW.cheap_share("WR", "median"), 0.30)
        self.assertEqual(LW.cheap_share("RB", "median"), 0.30)
        for pos, basis in (("TE", "mean"), ("TE", "median"), ("QB", "mean"), ("QB", "median"), ("K", "median"),
                           ("DEF", "mean")):
            self.assertEqual(LW.cheap_share(pos, basis), 0.0)

    def test_te_never_moves(self):                                           # (a)
        for basis in BASES:
            off, on = off_and_on(lambda: ros_full(board(), basis, "TE"))
            self.assertEqual(on, off)
            for c in CASES:
                off, on = off_and_on(lambda: LW.weekly(WEEKS, 12, *c, "TE", basis=basis, base_own=20.0))
                self.assertEqual(on, off)

    def test_this_week_and_next_never_move(self):                            # (b)
        for pos in POSITIONS:
            for basis in BASES:
                off, on = off_and_on(lambda: ros(board(), basis, pos))
                self.assertEqual((on[12], on[13]), (off[12], off[13]))
                for c in CASES:
                    off, on = off_and_on(lambda: LW.weekly(WEEKS, 12, *c, pos, basis=basis, base_own=20.0))
                    self.assertEqual((on[12], on[13]), (off[12], off[13]))

    def test_rb_and_wr_week_after_next_both_bases(self):                     # (c)
        ctx = board()
        self.assertEqual(LW.base_own_value(*ctx.base_own("p1", "mean")), 16.0)      # 0.5 x 18 + 0.5 x 14
        self.assertEqual(LW.base_own_value(*ctx.base_own("p1", "median")), 15.0)    # 0.5 x 17 + 0.5 x 13
        for pos, basis in (("RB", "mean"), ("WR", "mean"), ("RB", "median"), ("WR", "median")):
            base = LW.base_own_value(*ctx.base_own("p1", basis))
            off, on = off_and_on(lambda: ros_full(board(), basis, pos))
            moved = 0
            for w, v in off["weekly"].items():
                if w <= 13 or v is None:
                    self.assertEqual(on["weekly"][w], v)
                else:
                    self.assertEqual(on["weekly"][w], round(0.70 * v + 0.30 * base, 1))     # once, never two
                    moved += on["weekly"][w] != v
            self.assertEqual(moved, 3)                                       # weeks 14, 16, 17 (15 a bye)
            self.assertNotEqual(on["value"], off["value"])
            off, on = off_and_on(lambda: LW.weekly(WEEKS, 12, 14.0, 10.0, None, pos, basis=basis, base_own=20.0))
            self.assertEqual((on[14], on["16"], on[17]), (FLAT,) * 3)        # later_weeks.weekly: blend 12, Base 20
            self.assertEqual((off[14], off["16"], off[17]), (12.0,) * 3)
            off, on = off_and_on(lambda: ros_full(board(), basis, pos, pid="p3"))   # no Base number: today's value
            self.assertEqual(on, off)
            with mock.patch.object(LW, "R1_FLAT_BASES", tuple(b for b in BASES if b != basis)):
                off, on = off_and_on(lambda: ros_full(board(), basis, pos))  # this basis patched out: identical
                self.assertEqual(on, off)

    def test_qb_k_def_never_move(self):                                      # (d)
        for pos in ("QB", "K", "DEF", None):
            for basis in BASES:
                off, on = off_and_on(lambda: ros_full(board(), basis, pos))
                self.assertEqual(on, off)
                for c in CASES:
                    off, on = off_and_on(lambda: LW.weekly(WEEKS, 12, *c, pos, basis=basis, base_own=20.0))
                    self.assertEqual(on, off)
        # QB (model.qb_ros) and K/DEF (waivers.kdef_ros_live) never read the share: the only reader of base_own is
        # Ctx.skill_ros_live (RB/WR/TE).
        scripts = Path(M.__file__).resolve().parent
        readers = [p.name for p in scripts.glob("*.py") if p.name != "later_weeks.py"
                   and ("base_own=" in p.read_text() or "cheap_share(" in p.read_text())]
        self.assertEqual(readers, ["model.py"])
        self.assertEqual(Path(M.__file__).read_text().count("base_own=LW.base_own_value("), 1)

    def test_narrowing_to_wr_leaves_rb_as_off(self):                         # (e)
        with mock.patch.object(LW, "R1_FLAT_POS", ("WR",)):
            for basis in BASES:
                off, on = off_and_on(lambda: ros_full(board(), basis, "RB"))
                self.assertEqual(on, off)
            for basis in BASES:
                off, on = off_and_on(lambda: ros_full(board(), basis, "WR"))
                flat = BOARD_FLAT[basis]
                self.assertEqual(on["weekly"], {**off["weekly"], 14: flat, 16: flat, 17: flat})


def board_from(start):
    """The board stand-in with weeks start..17 (LAST week 17), for the end-of-season checks."""
    ctx = board()
    ctx.skill_ros = lambda prof, s, k: {"weekly": {w: 9.0 for w in range(start, 18)}}
    return ctx


class MedianBasis(unittest.TestCase):
    """The median basis's switch-on, 26 Dec 2026 (reports/later_median.md): the shown weeks after next at RB and WR
    take 0.30 of own_model's own later value on the median basis; nothing else moves; 2026 is untouched."""

    def test_median_rb_and_wr_lean(self):                                    # (a)
        for pos in ("RB", "WR"):
            for c in CASES:
                n, u, lv = c
                today = LW.weekly(WEEKS, 12, *c, pos)                        # basis median, no Base number
                on = LW.weekly(WEEKS, 12, *c, pos, basis="median", base_own=20.0)
                v = LW.later_value(n, u, lv, pos)
                for w in (14, "16", 17):
                    self.assertEqual(on[w], round(0.7 * v + 0.3 * 20.0, 1))
                    self.assertNotEqual(on[w], today[w])
                with mock.patch.object(LW, "DERIVED_R1_FLAT", False):
                    self.assertEqual(LW.weekly(WEEKS, 12, *c, pos, basis="median", base_own=20.0), today)
                with mock.patch.object(LW, "R1_FLAT_BASES", ("mean",)):
                    self.assertEqual(LW.weekly(WEEKS, 12, *c, pos, basis="median", base_own=20.0), today)
            self.assertEqual(ros(board(), "median", pos), {**TODAY["median"], 14: MED_FLAT, 16: MED_FLAT,
                                                           17: MED_FLAT})

    def test_other_positions_never_move(self):                               # (b)
        for pos in ("TE", "QB", "K", "DEF", None):
            for basis in BASES:
                for c in CASES:
                    self.assertEqual(LW.weekly(WEEKS, 12, *c, pos, basis=basis, base_own=20.0),
                                     LW.weekly(WEEKS, 12, *c, pos))
                off, on = off_and_on(lambda: ros_full(board(), basis, pos))
                self.assertEqual(on, off)

    def test_this_week_and_next_never_move(self):                            # (c)
        for pos in POSITIONS:
            for c in CASES:
                w = LW.weekly(WEEKS, 12, *c, pos, basis="median", base_own=20.0)
                self.assertEqual((w[12], w[13]), (WEEKS[12], WEEKS[13]))
            b = ros(board(), "median", pos)
            self.assertEqual((b[12], b[13]), (TODAY["median"][12], TODAY["median"][13]))

    def test_one_share_never_two_on_the_median(self):                        # (d)
        with mock.patch.object(LW, "DERIVED_BASE_CHEAP", True), mock.patch.object(LW, "DERIVED_BASE", True):
            self.assertIn("median", LW.BASE_BASES)
            for pos in ("RB", "WR"):
                self.assertEqual(LW.cheap_share(pos, "median"), 0.30)        # R1's, not CHEAP_SHARE's
                self.assertNotEqual(LW.CHEAP_SHARE["median"][pos], 0.30)
                w = LW.weekly(WEEKS, 12, 14.0, 10.0, None, pos, base_weeks={14: 40.0, 17: 40.0},
                              basis="median", base_own=20.0)
                self.assertEqual((w[14], w[17]), (FLAT, FLAT))
                w = LW.weekly(WEEKS, 12, 14.0, 10.0, None, pos, base_weeks={14: 40.0}, basis="median",
                              base_own=None)
                self.assertEqual(w[14], 12.0)                                # no per-week share in its place
            w = LW.weekly(WEEKS, 12, 14.0, 10.0, None, "TE", base_weeks={14: 40.0}, basis="median", base_own=20.0)
            self.assertEqual(w[14], 12.0)                                    # TE: nothing from either switch

    def test_2026_is_untouched(self):                                        # (e)
        for start in (16, 17):                                               # no week after next is left
            cur = {w: 10.0 + w for w in range(start, 18)}
            for basis in BASES:
                for pos in POSITIONS:
                    for c in CASES:
                        off, on = off_and_on(lambda: LW.weekly(cur, start, *c, pos, basis=basis, base_own=20.0))
                        self.assertEqual(on, off)
                    off, on = off_and_on(lambda: M.Ctx.skill_ros_live(
                        board_from(start), {"pos": pos, "team": "KC", "gsis": "g1"}, "p1", start, basis))
                    self.assertEqual(on, off)
        cur = {w: 10.0 + w for w in range(1, 18)}                            # Week 1 of 2027: weeks 3..17 move
        for basis in BASES:
            for pos in ("RB", "WR"):
                off, on = off_and_on(lambda: LW.weekly(cur, 1, 14.0, 10.0, None, pos, basis=basis, base_own=20.0))
                self.assertNotEqual(on, off)
                self.assertEqual({w: on[w] for w in (1, 2)}, {w: off[w] for w in (1, 2)})
                self.assertEqual({w for w in on if on[w] != off[w]}, set(range(3, 18)))


if __name__ == "__main__":
    unittest.main()
