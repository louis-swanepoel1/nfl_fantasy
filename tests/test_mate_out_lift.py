"""The back-out lift (research, 18 Dec 2026; reports/research_rb_mate_out.md): OFF. With blend_model.MATE_OUT_POS
on, an RB whose team's 40%+ carry back is out (a_mate_out_csh >= 0.40) is served median x (1 + g) on this week's row
only, after every other layer, g from the export's "mate_out" (train_blend.mate_out_g, walk-forward). Standard
library, no network: the synthetic exports of tests/test_blend_model.py."""
from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import blend_model as BM  # noqa: E402
from test_blend_model import rb_export, te_export  # noqa: E402

G = 0.05
MEM = {"L2": 9.0, "M1": 11.0, "L3": 9.5, "A4": 9.2, "H5": 10.0, "H1": 9.8, "champ": 8.0}
OUT_ROW = {BM.MATE_OUT_COL: 0.55}
ON = ("RB",)


def with_g(exp, g=G):
    exp = copy.deepcopy(exp)
    exp["mate_out"] = {"g": g, "rows_event": 900, "rows_other": 5000, "csh": 0.4}
    return exp


def rb(g=None):
    return BM.load(with_g(rb_export(), g) if g is not None else rb_export(), build=None)


def serve(m, trig_row, implied=21.0):
    return m.from_members(dict(MEM), 9.0, {"om_lead": 1.0, "om_g": 8.0}, "this_week", implied=implied, trig_row=trig_row)


class BackOutLift(unittest.TestCase):
    def test_the_switch_is_off_and_the_bar_is_the_key_carry_share(self):
        self.assertEqual(BM.MATE_OUT_POS, ())                      # off until the owner says so
        self.assertEqual(BM.MATE_OUT_COL, "a_mate_out_csh")
        self.assertEqual(BM.MATE_OUT_CSH, 0.40)
        self.assertEqual(BM.MATE_OUT_CSH, BM.TRIG_KEY_CSH)         # spikes.KEY_SHARE's carry bar
        self.assertEqual((BM.MATE_OUT_MIN_ROWS, BM.MATE_OUT_CLIP), (100, 0.3))
        self.assertIn(BM.MATE_OUT_COL, BM.TRIGGER_RECENT_COLS)     # the live row carries the column

    def test_off_is_today_exactly_even_with_a_g_on_the_export(self):
        a, b = serve(rb(), OUT_ROW), serve(rb(G), OUT_ROW)
        self.assertEqual(BM.mate_out_lift(with_g(rb_export()), "RB", OUT_ROW), 0.0)
        self.assertNotIn("mate_out", b)
        for k in ("median", "mean", "median_raw", "lean", "hi_line", "trig"):
            self.assertEqual(a[k], b[k], k)
        for name in BM.RECIPES:
            self.assertEqual(a[name], b[name], name)

    def test_the_event_is_a_40_percent_carry_back_out(self):
        self.assertTrue(BM.mate_out_event({BM.MATE_OUT_COL: 0.40}))
        self.assertFalse(BM.mate_out_event({BM.MATE_OUT_COL: 0.3999}))
        for bad in ({}, None, {BM.MATE_OUT_COL: None}, {BM.MATE_OUT_COL: "x"}, {"a_mate_out_tsh": 0.9}):
            self.assertFalse(BM.mate_out_event(bad), bad)          # a missing field or a receiver out: no event

    def test_on_lifts_this_weeks_median_only_after_the_other_layers(self):
        exp = with_g(rb_export())
        with mock.patch.object(BM, "MATE_OUT_POS", ON):
            self.assertEqual(BM.mate_out_lift(exp, "RB", OUT_ROW), G)
            self.assertEqual(BM.mate_out_lift(exp, "RB", {BM.MATE_OUT_COL: 0.2}), 0.0)
            self.assertEqual(BM.mate_out_lift(exp, "RB", None), 0.0)           # next week, a neutral game: no row
            self.assertEqual(BM.mate_out_lift(rb_export(), "RB", OUT_ROW), 0.0)  # an export without g
            self.assertEqual(BM.mate_out_lift({"mate_out": {"g": None}}, "RB", OUT_ROW), 0.0)
            self.assertEqual(BM.mate_out_lift(with_g(rb_export(), 0.9), "RB", OUT_ROW), BM.MATE_OUT_CLIP)
            self.assertEqual(BM.mate_out_lift(with_g(rb_export(), float("nan")), "RB", OUT_ROW), 0.0)
            for p in ("WR", "TE", "QB"):
                self.assertEqual(BM.mate_out_lift(exp, p, OUT_ROW), 0.0, p)    # never another position
            for imp in (18.0, 21.0, 28.0, None):
                a, b = serve(rb(), OUT_ROW, imp), serve(rb(G), OUT_ROW, imp)
                self.assertEqual(b["mate_out"], G)
                self.assertAlmostEqual(b["median"], a["median"] * (1 + G), places=12)
                self.assertEqual(b["mean"], a["mean"])                 # the mean is untouched
                self.assertEqual(b["median_raw"], a["median_raw"])     # the output guard's number is unchanged
                self.assertEqual(b["later"], a["later"])               # later weeks: never
                self.assertEqual(b["lean"], a["lean"])
            for row in ({BM.MATE_OUT_COL: 0.39}, {}, None):            # no event, or not this week's row
                a, b = serve(rb(), row), serve(rb(G), row)
                self.assertNotIn("mate_out", b)
                self.assertEqual(a["median"], b["median"], row)
            te0 = BM.load(te_export(), build=None)
            te1 = BM.load(with_g(te_export()), build=None)
            tm = {"L2": 9.0, "M1": 11.0, "champ": 6.0}
            a = te0.from_members(dict(tm), 7.0, {}, "this_week", implied=21.0, trig_row=OUT_ROW)
            b = te1.from_members(dict(tm), 7.0, {}, "this_week", implied=21.0, trig_row=OUT_ROW)
            self.assertEqual(a["median"], b["median"])


class BackOutTraining(unittest.TestCase):
    def test_the_export_carries_g_only_under_the_switch(self):
        src = (ROOT / "scripts" / "train_blend.py").read_text()
        self.assertIn("if pos in BM.MATE_OUT_POS:", src)
        self.assertIn('exp["mate_out"] = mate_out_g(I, s, w)', src)

    def test_g_is_walk_forward_and_reads_the_bar(self):
        try:
            import numpy as np
            import train_blend as TB
        except ImportError as e:      # numpy hidden: the deploy gate
            self.skipTest(f"training needs numpy ({e})")
        from types import SimpleNamespace as NS
        n = 1200
        rng = np.random.default_rng(11)
        season = np.full(n, 2025)
        week = np.repeat(np.arange(1, 13), 100)
        csh = np.where(np.arange(n) % 2 == 0, 0.55, 0.10)            # half the rows with a 40%+ carry back out
        u = rng.uniform(4, 16, n)
        y = np.where(csh >= 0.4, u * 1.08, u) + rng.normal(0, 0.01, n)
        y[week == 12] = 0.0                                          # the export's own week is never read

        class M:
            pass
        M.n, M.season, M.week, M.y = n, season, week, y
        M.graded = np.ones(n, bool)
        M.ci = {BM.LEAN_COL: 0, BM.MATE_OUT_COL: 1}
        M.X = np.column_stack([np.full(n, 22.0), csh]).astype(np.float32)
        M.before = staticmethod(lambda s, w: (season < s) | ((season == s) & (week < w)))
        ser = {"R3": np.full(n, np.nan), "E3": u, "champ": np.full(n, np.nan)}
        I = NS(pos="RB", M=M, wf=lambda k: ser[k], fresh=lambda: np.zeros(n, bool))
        with mock.patch.object(TB, "SHIFT_MIN", 10 ** 9):                  # no median shift: the ratio is the lift
            g = TB.mate_out_g(I, 2025, 12)
            self.assertAlmostEqual(g["g"], 0.08, places=2)
            self.assertEqual((g["rows_event"], g["rows_other"]), (550, 550))
            self.assertEqual(TB.mate_out_g(I, 2025, 2)["g"], 0.0)          # under 100 earlier rows a side: 0
            with mock.patch.object(BM, "MATE_OUT_CSH", 0.9):               # a broken bar: no event rows
                self.assertEqual(TB.mate_out_g(I, 2025, 12)["g"], 0.0)
            M.ci = {BM.LEAN_COL: 0}                                        # a matrix without the column: 0
            self.assertEqual(TB.mate_out_g(I, 2025, 12)["g"], 0.0)


if __name__ == "__main__":
    unittest.main()
