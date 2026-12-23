"""The high-line lift (owner, 16 Dec 2026: "Build it now"; reports/hi_line_build.md, research_starters_over.md):
RB and TE rows of a team implied for 25+ points are served median x (1 + g) after the line lean, this week's and
next week's game only, g from the export's "hi_line" (written walk-forward by the training job). Standard library,
no network: the synthetic exports of tests/test_blend_model.py."""
from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import blend_live as BL  # noqa: E402
import blend_model as BM  # noqa: E402
from test_blend_live import wr_export  # noqa: E402
from test_blend_model import rb_export, te_export  # noqa: E402
# The deploy gate lists this module (board.yml OFFLINE_TESTS); the back-out lift's suite rides along until it is listed.
from test_mate_out_lift import BackOutLift, BackOutTraining  # noqa: E402,F401

G = 0.06
MEM = {"L2": 9.0, "M1": 11.0, "champ": 6.0}


def with_g(exp, g=G):
    exp = copy.deepcopy(exp)
    exp["hi_line"] = {"g": g, "rows_hi": 500, "rows_other": 900, "implied": 25.0}
    return exp


def te(g=None):
    return BM.load(with_g(te_export(), g) if g is not None else te_export(), build=None)


def wr(g=None):
    return BM.load(with_g(wr_export(), g) if g is not None else wr_export(), build=None)


class Constants(unittest.TestCase):
    def test_switch_and_threshold_are_the_owners(self):
        self.assertEqual(BM.HI_LINE_POS, ("RB", "TE"))
        self.assertEqual(BM.HI_LINE_IMPLIED, 25.0)
        self.assertEqual((BM.HI_LINE_MIN_ROWS, BM.HI_LINE_CLIP), (100, 0.3))
        self.assertIn("hi_line", BL.KEEP)


class Lift(unittest.TestCase):
    def test_threshold(self):
        exp = with_g({})
        self.assertEqual(BM.hi_line_lift(exp, "RB", 24.99), 0.0)          # under 25: unchanged
        self.assertEqual(BM.hi_line_lift(exp, "RB", 25.0), G)             # 25 itself counts
        self.assertEqual(BM.hi_line_lift(exp, "TE", 31.5), G)
        for bad in (None, float("nan"), "x", ""):
            self.assertEqual(BM.hi_line_lift(exp, "TE", bad), 0.0, bad)  # no line: unchanged
        for p in ("WR", "QB", "K", "DEF"):
            self.assertEqual(BM.hi_line_lift(exp, p, 30.0), 0.0, p)      # never another position
        self.assertEqual(BM.hi_line_lift({}, "RB", 30.0), 0.0)            # an export without g
        self.assertEqual(BM.hi_line_lift(None, "RB", 30.0), 0.0)
        self.assertEqual(BM.hi_line_lift({"hi_line": {"g": None}}, "RB", 30.0), 0.0)
        self.assertEqual(BM.hi_line_lift(with_g({}, 0.9), "RB", 30.0), BM.HI_LINE_CLIP)   # clipped

    def test_planted_g_applies_after_the_lean_to_the_median_only(self):
        m0, m1 = te(), te(G)
        for imp in (25.0, 28.0, 34.0):
            a = m0.from_members(dict(MEM), 7.0, {}, "this_week", implied=imp)
            b = m1.from_members(dict(MEM), 7.0, {}, "this_week", implied=imp)
            self.assertEqual(b["hi_line"], G)
            self.assertAlmostEqual(b["median"], a["median"] * (1 + G), places=12)   # after the lean
            self.assertEqual(b["lean"], a["lean"])
            self.assertEqual(b["mean"], a["mean"])                     # the mean rule is untouched
            self.assertEqual(b["median_raw"], a["median_raw"])         # the output guard's number is unchanged
            for name in BM.RECIPES:
                self.assertAlmostEqual(b[name]["median"], a[name]["median"] * (1 + G), places=12)

    def test_under_25_no_line_and_no_g_are_today_exactly(self):
        m0, m1 = te(), te(G)
        for imp in (24.9, 22.0, 12.0, None):
            a = m0.from_members(dict(MEM), 7.0, {}, "this_week", implied=imp)
            b = m1.from_members(dict(MEM), 7.0, {}, "this_week", implied=imp)
            self.assertEqual(b["hi_line"], 0.0)
            for k in ("median", "mean", "median_raw", "lean"):
                self.assertEqual(a[k], b[k], (imp, k))
        a = m0.from_members(dict(MEM), 7.0, {}, "this_week", implied=30.0)   # an old export: g 0
        self.assertEqual(a["hi_line"], 0.0)

    def test_off_is_today_exactly(self):
        m0, m1 = te(), te(G)
        with mock.patch.object(BM, "HI_LINE_POS", ()):
            for imp in (25.0, 30.0, None):
                a = m0.from_members(dict(MEM), 7.0, {}, "this_week", implied=imp)
                b = m1.from_members(dict(MEM), 7.0, {}, "this_week", implied=imp)
                for k in ("median", "mean", "median_raw", "lean", "hi_line"):
                    self.assertEqual(a[k], b[k], (imp, k))

    def test_wr_is_never_touched(self):
        a = wr().from_members(dict(MEM), 7.0, {}, "this_week", implied=30.0)
        b = wr(G).from_members(dict(MEM), 7.0, {}, "this_week", implied=30.0)
        self.assertEqual(a["median"], b["median"])
        self.assertEqual(b["hi_line"], 0.0)

    def test_rb_stack_export(self):
        m0, m1 = BM.load(rb_export(), build=None), BM.load(with_g(rb_export()), build=None)
        row = {"om_g": 6.0, "om_lead": 1.0, "a": 1.0, "b": 2.0, "c": 3.0, "om_yrs": 2.0, "vol": 1.0, "implied": 27.0}
        a, b = m0.score_row(row, lean=True), m1.score_row(row, lean=True)
        self.assertAlmostEqual(b["median"], a["median"] * (1 + G), places=12)
        self.assertEqual(m1.score_row(row)["median"], m0.score_row(row)["median"])   # walk-forward scoring: no lean, no lift


class Finish(unittest.TestCase):
    def test_this_and_next_week_lift_neutral_does_not(self):
        m0, m1 = te(), te(G)
        x = {"om_g": 6.0, "om_lead": 1.0, "implied": 27.0}
        for kind in ("this", "next"):
            a = BL.finish(m0, dict(MEM), 7.0, x, kind)
            b = BL.finish(m1, dict(MEM), 7.0, x, kind)
            self.assertAlmostEqual(b["median"], a["median"] * (1 + G), places=12, msg=kind)
            self.assertEqual(b["hi_line"], G)
            self.assertEqual(b["median_raw"], a["median_raw"])
        n = BL.finish(m1, dict(MEM), 7.0, x, "neutral")
        self.assertEqual(n["hi_line"], 0.0)
        self.assertEqual(n["median"], BL.finish(m0, dict(MEM), 7.0, x, "neutral")["median"])

    def test_ledger_fields(self):
        b = BL.finish(te(G), dict(MEM), 7.0, {"om_g": 6.0, "om_lead": 1.0, "implied": 27.0}, "this")
        out = BL.merged({"healthy": 1.0, "p_play": 1.0}, b)
        self.assertEqual(out["hi_line"], round(G, 4))
        self.assertIn("lean", out)
        plain = BL.merged({"healthy": 1.0, "p_play": 1.0},
                          BL.finish(te(G), dict(MEM), 7.0, {"om_g": 6.0, "om_lead": 1.0, "implied": 20.0}, "this"))
        self.assertNotIn("hi_line", plain)                             # no lift: no field


class Training(unittest.TestCase):
    def test_fit_writes_g_only_at_switched_positions(self):
        import inspect
        try:
            import train_blend as TB
        except ImportError as e:      # numpy hidden: the deploy gate
            self.skipTest(f"training needs numpy ({e})")
        src = inspect.getsource(TB.fit)
        self.assertIn('if pos in BM.HI_LINE_POS:', src)
        self.assertIn('exp["hi_line"] = hi_line_g(I, s, w)', src)
        self.assertEqual(TB.HI_LINE_ALT, {"RB": "E3", "TE": "E6"})

    def test_g_is_walk_forward_and_reads_the_threshold(self):
        try:
            import numpy as np
            import train_blend as TB
        except ImportError as e:      # numpy hidden: the deploy gate
            self.skipTest(f"training needs numpy ({e})")
        from types import SimpleNamespace as NS
        n = 1200
        rng = np.random.default_rng(7)
        season = np.full(n, 2025)
        week = np.repeat(np.arange(1, 13), 100)
        imp = np.where(np.arange(n) % 2 == 0, 27.0, 21.0)           # half the rows at 25+
        u = rng.uniform(4, 16, n)
        y = np.where(imp >= 25, u * 1.10, u) + rng.normal(0, 0.01, n)   # the 25+ rows score 10% over
        y[week == 12] = 0.0                                             # the export's own week is never read

        class M:
            pass
        M.n, M.season, M.week, M.y = n, season, week, y
        M.graded = np.ones(n, bool)
        M.ci = {BM.LEAN_COL: 0}
        M.X = imp[:, None].astype(np.float32)
        M.before = staticmethod(lambda s, w: (season < s) | ((season == s) & (week < w)))
        ser = {"R3": np.full(n, np.nan), "E6": u, "champ": np.full(n, np.nan)}
        I = NS(pos="TE", M=M, wf=lambda k: ser[k], fresh=lambda: np.zeros(n, bool))
        with mock.patch.object(TB, "SHIFT_MIN", 10 ** 9):                  # no median shift: the ratio is the lift
            g = TB.hi_line_g(I, 2025, 12)
            self.assertAlmostEqual(g["g"], 0.10, places=2)
            self.assertEqual((g["rows_hi"], g["rows_other"]), (550, 550))
            self.assertEqual(TB.hi_line_g(I, 2025, 2)["g"], 0.0)          # under 100 earlier rows a side: 0
            with mock.patch.object(BM, "HI_LINE_IMPLIED", 30.0):          # a broken threshold: no 25+ rows
                self.assertEqual(TB.hi_line_g(I, 2025, 12)["g"], 0.0)


_SWITCH_OFF = []


def setUpModule():
    """These tests pin today's mechanics with blend_model.DERIVED_R1 off; its ON state (owner, 23 Dec 2026) is tested in tests/test_redo_r1.py."""
    from unittest import mock as _m
    p = _m.patch("blend_model.DERIVED_R1", False)
    p.start()
    _SWITCH_OFF.append(p)


def tearDownModule():
    while _SWITCH_OFF:
        _SWITCH_OFF.pop().stop()


if __name__ == "__main__":
    unittest.main()
