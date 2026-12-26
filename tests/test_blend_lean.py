"""The blend's line lean (blendfix round, reports/blendfix_round.md; research (c) c_imp in
reports/research_blend_lines.md): w = 0.5 x clip((|implied - 22| - 3) / 9, 0, 1), served = (1 - w) blend + w
champion, the median and the mean alike, this week's and next week's game only. Standard library, no network:
the synthetic exports and rows of tests/test_blend_live.py."""
from __future__ import annotations

import math
import sys
import unittest
from datetime import timedelta
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import blend_live as BL  # noqa: E402
import blend_model as BM  # noqa: E402
from test_blend_live import NOW, POS_OF, S, W, Base, row, rows_for, values  # noqa: E402


class Weight(unittest.TestCase):
    def test_constants_are_the_registered_ones(self):
        """The weight form was registered before scoring (research (c)): changing it needs a new test."""
        self.assertEqual((BM.LEAN_CENTRE, BM.LEAN_DEAD, BM.LEAN_SPAN, BM.LEAN_MAX), (22.0, 3.0, 9.0, 0.5))
        self.assertEqual(BM.LEAN_POS, ("RB", "WR", "TE"))
        self.assertEqual(BM.LEAN_COL, "implied")

    def test_formula(self):
        for imp, w in ((22.0, 0.0), (25.0, 0.0), (19.0, 0.0), (24.9, 0.0), (26.0, 0.5 / 9), (18.0, 0.5 / 9),
                       (29.5, 0.5 * 4.5 / 9), (14.5, 0.5 * 4.5 / 9), (34.0, 0.5), (10.0, 0.5), (45.0, 0.5),
                       (3.0, 0.5), (17.75, 0.5 * 1.25 / 9)):
            self.assertAlmostEqual(BM.lean_weight(imp, "WR"), w, places=12, msg=imp)
        self.assertEqual(BM.lean_weight(28.0), BM.lean_weight(16.0))          # symmetric about 22

    def test_zero_cases(self):
        for v in (None, float("nan"), float("inf"), -float("inf"), "x", ""):
            self.assertEqual(BM.lean_weight(v, "WR"), 0.0, v)
        for p in ("QB", "K", "DEF"):
            self.assertEqual(BM.lean_weight(10.0, p), 0.0)
        for p in ("RB", "WR", "TE"):
            self.assertEqual(BM.lean_weight(10.0, p), 0.5)

    def test_lean(self):
        self.assertEqual(BM.lean(8.0, 9.0, 4.0, 5.0, 0.0), (8.0, 9.0))
        m, e = BM.lean(8.0, 9.0, 4.0, 5.0, 0.25)
        self.assertAlmostEqual(m, 7.0)
        self.assertAlmostEqual(e, 8.0)
        self.assertEqual(BM.lean(8.0, None, 4.0, None, 0.5), (6.0, None))      # no mean: none made up
        self.assertEqual(BM.lean(8.0, 9.0, None, None, 0.5), (8.0, 9.0))      # no champion: unchanged
        self.assertGreaterEqual(BM.lean(0.0, 0.0, 0.0, 0.0, 0.5)[0], 0.0)


def wr_model():
    import test_blend_live as T
    return BM.load(T.wr_export(), build=None)


class Recipe(unittest.TestCase):
    def setUp(self):
        self.m = wr_model()
        self.mem = {"L2": 9.0, "M1": 11.0, "champ": 6.0}

    def test_from_members_leans_median_and_mean_alike(self):
        raw = self.m.from_members(dict(self.mem), 7.0, {}, "this_week")
        self.assertEqual(raw["lean"], 0.0)
        self.assertEqual(raw["median"], raw["median_raw"])
        o = self.m.from_members(dict(self.mem), 7.0, {}, "this_week", implied=10.0)
        self.assertEqual(o["lean"], 0.5)
        self.assertAlmostEqual(o["median"], 0.5 * raw["median"] + 0.5 * 6.0)
        self.assertAlmostEqual(o["mean"], 0.5 * raw["mean"] + 0.5 * 7.0)
        self.assertAlmostEqual(o["median_raw"], raw["median"])
        # coherent: the mean - median gap is the blend's, moved by the same weight toward the champion's
        self.assertAlmostEqual(o["mean"] - o["median"], 0.5 * (raw["mean"] - raw["median"]) + 0.5 * (7.0 - 6.0))
        for name in BM.RECIPES:
            self.assertAlmostEqual(o[name]["median"], 0.5 * raw[name]["median"] + 0.5 * 6.0)

    def test_neutral_line_and_missing_line_do_not_lean(self):
        raw = self.m.from_members(dict(self.mem), 7.0, {}, "later")
        for imp in (22.0, 24.0, None, float("nan")):
            o = self.m.from_members(dict(self.mem), 7.0, {}, "later", implied=imp)
            self.assertEqual((o["median"], o["mean"]), (raw["median"], raw["mean"]), imp)

    def test_score_is_unleaned_by_default(self):
        """The walk-forward series and parity read Blend.score without the lean; lean=True reads the row's implied."""
        r = {"pid": "x", "a": 1.0, "b": 0.0, "c": 4.0, "om_g": 6.0, "om_lead": 1.0, "implied": 10.0}
        plain = self.m.score([r], champ={"x": (3.0, 4.0)})["x"]
        leaned = self.m.score([r], champ={"x": (3.0, 4.0)}, lean=True)["x"]
        self.assertEqual(plain["lean"], 0.0)
        self.assertEqual(leaned["lean"], 0.5)
        self.assertAlmostEqual(leaned["median"], 0.5 * plain["median"] + 1.5)


class Finish(unittest.TestCase):
    def test_kinds(self):
        m = wr_model()
        mem = {"L2": 9.0, "M1": 11.0, "champ": 6.0}
        x = {"om_g": 6.0, "om_lead": 1.0, "implied": 10.0}
        raw = BL.finish(m, dict(mem), 7.0, {"om_g": 6.0, "om_lead": 1.0}, "this")
        for kind in ("this", "next"):
            o = BL.finish(m, dict(mem), 7.0, x, kind)
            self.assertEqual(o["lean"], 0.5, kind)
            self.assertAlmostEqual(o["median"], 0.5 * raw["median"] + 3.0)
            self.assertAlmostEqual(o["median_raw"], raw["median"])
        n = BL.finish(m, dict(mem), 7.0, x, "neutral")                 # a neutral game never leans
        self.assertEqual(n["lean"], 0.0)
        self.assertEqual(n["median"], n["median_raw"])
        self.assertEqual(raw["lean"], 0.0)                              # a copy without the implied total

    def test_the_row_copy_keeps_the_implied_total(self):
        self.assertIn(BM.LEAN_COL, BL.ROW_KEEP)
        self.assertEqual(set(BL.LEAN_KINDS), {"this", "next"})


def lined(imp_this=10.0, imp_next=34.0):
    rows = rows_for()
    for kind, imp in (("this", imp_this), ("next", imp_next), ("neutral", 22.0)):
        for p in rows[kind]:
            for r in rows[kind][p]:
                r["implied"] = imp
    return rows


class Apply(Base):
    def test_this_and_next_week_lean_on_their_own_game_neutral_does_not(self):
        mv, nv = values(), values(h=8.0)
        plain = self.run_apply(mv=values(), nv=values(h=8.0), rows=rows_for())
        out_mv, _, out_nv, warn, _ = self.run_apply(mv=mv, nv=nv, rows=lined(10.0, 22.0))
        self.assertEqual(warn, [])
        for sid in POS_OF:
            want = 0.5 * plain[0][sid]["healthy"] + 0.5 * mv[sid]["healthy"]
            self.assertAlmostEqual(out_mv[sid]["healthy"], want, delta=0.011, msg=sid)
            want_mean = 0.5 * plain[0][sid]["mean"] + 0.5 * mv[sid]["mean"]
            self.assertAlmostEqual(out_mv[sid]["mean"], want_mean, delta=0.011, msg=sid)
            self.assertAlmostEqual(out_mv[sid]["value"], out_mv[sid]["healthy"] * mv[sid]["p_play"], delta=0.011)
            self.assertEqual(out_nv[sid]["healthy"], plain[2][sid]["healthy"])        # next week at 22: no lean
            self.assertEqual(out_mv[sid]["neutral"], plain[0][sid]["neutral"])        # neutral game: no lean

    def test_next_week_reads_its_own_line(self):
        nv = values(h=8.0)
        plain = self.run_apply(rows=rows_for())[2]
        out_nv = self.run_apply(nv=nv, rows=lined(22.0, 34.0))[2]
        for sid in POS_OF:
            self.assertAlmostEqual(out_nv[sid]["healthy"], 0.5 * plain[sid]["healthy"] + 0.5 * nv[sid]["healthy"],
                                   delta=0.011)

    def test_output_guard_reads_the_number_before_the_lean(self):
        """The band is the unleaned walk-forward's: a lean toward own_model must neither trip it nor hide a fault."""
        seen = []
        real = BL.output_guard

        def spy(model, pairs, recipe, **kw):     # kw: next week's own band (blend_live.next_band)
            seen.append(pairs)
            return real(model, pairs, recipe, **kw)
        plain = []
        with mock.patch.object(BL, "output_guard", spy):
            self.run_apply(rows=rows_for())
            plain, seen[:] = list(seen), []
            self.run_apply(rows=lined(10.0, 34.0))
        self.assertEqual(seen, plain)

    def test_fast_build_refinish_keeps_the_lean(self):
        """A fast build that can't rebuild rows re-finishes the full build's copy: the copy carries the implied
        total, so the lean is the same."""
        rows = lined(10.0, 34.0)
        full = self.run_apply(rows=rows)
        fast = self.run_apply(fast=True, now=NOW + timedelta(hours=2))
        self.assertFalse(fast[4]["fast_rows"])
        for sid in POS_OF:
            self.assertEqual(fast[0][sid]["healthy"], full[0][sid]["healthy"], sid)
            self.assertEqual(fast[2][sid]["healthy"], full[2][sid]["healthy"], sid)

    def test_fast_build_rebuilt_rows_lean(self):
        rows = lined(10.0, 34.0)
        full = self.run_apply(rows=rows)
        fast = self.run_apply(fast=True, now=NOW + timedelta(hours=2),
                              fast_fn=lambda: {"this": rows["this"], "neutral": rows["neutral"]})
        self.assertTrue(fast[4]["fast_rows"])
        for sid in POS_OF:
            self.assertAlmostEqual(fast[0][sid]["healthy"], full[0][sid]["healthy"], places=6, msg=sid)


# The rain layer's suite runs with this one in the deploy gate (board.yml lists tests.test_blend_lean).
sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_rain_layer import Bands as RainBands, Off as RainOff, On as RainOn  # noqa: E402,F401
from test_rain_x import RainHistory, RainXOff, RainXOn  # noqa: E402,F401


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
from test_rain_switch import (ArchiveFallback, FlagOnly, ForecastLog, LaterWeeks, Switch as RainSwitch,  # noqa: E402,F401
                              Versions as RainVersions, WalkForwardRows)
