"""The QB/K layer of the recalibrated chance of playing (reports/play_calib_qb_k.md; scripts/play_calib.py) sits
behind derived_r6's PLAY_CALIB_QBK switch, shipped on (owner, 24 Dec 2026: "Switch on for K"). Off no row moves; on, a kicker's own chance reads his
position's layer, a position without a layer (QB today) and every other row stay as they were, and QB and K keep
today's slight-miss cut. Standard library, no network."""
from __future__ import annotations

import math
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import derived_r6 as R6  # noqa: E402
import model as M  # noqa: E402
import play_calib as PC  # noqa: E402
import status as AV  # noqa: E402

K = {"b0": 1.5, "b1": 0.86, "active": 0.07}
QB = {"b0": -0.64, "b1": 0.87, "active": 0.24, "starter": 1.04, "unlisted": 0.92}
FIT = {"season": 2026, "through_week": 15}
PARAMS = {"version": 1, "coef": {"K": K}, "fitted": FIT}
BOTH = {"version": 1, "coef": {"K": K, "QB": QB}, "fitted": FIT}
PAIR = ("PLAY_CALIB", "PLAY_CALIB_CUTS", "PLAYS_HURT")


sys.path.insert(0, str(Path(__file__).resolve().parent))  # tests/assets_skip.py
from assets_skip import needs_assets  # noqa: E402  (private assets: skip with the reason when absent)


def on(*names):
    return mock.patch.object(R6, "ON", frozenset(names))


def row(gsis, pos="K", p=0.95, status=None, recent=None, **kw):
    return {"gsis": gsis, "pos": pos, "p_play": p, "p_play_roles": p, "status": status, "practice": None,
            "recent": recent, **kw}


def week():
    return [row("k1"), row("k2", p=0.18), row("k0", p=0.0), row("q1", "QB", 0.94, recent=22.0),
            row("q2", "QB", 0.21, recent=9.0), row("w1", "WR", 0.92, practice="Full Participation in Practice", recent=11.0),
            row("d1", "DEF", 1.0)]


class Default(unittest.TestCase):
    """Shipped on for K (owner, 24 Dec 2026, option card: "Switch on for K"). Switching it off fails here."""

    def test_shipped_on(self):
        self.assertIn("PLAY_CALIB_QBK", R6.ON)
        self.assertTrue(R6.named_on("PLAY_CALIB_QBK"))
        self.assertTrue(PC.qbk_on())

    def test_every_derived_constant_on_does_not_reach_it(self):
        with mock.patch.object(R6, "ON", True):
            self.assertFalse(PC.qbk_on())

    def test_it_needs_the_recalibrated_scale(self):
        with on("PLAY_CALIB_QBK"):
            self.assertFalse(PC.qbk_on())
        with on("PLAY_CALIB_QBK", *PAIR):
            self.assertTrue(PC.qbk_on())

    def test_the_week_rows_hook_is_behind_the_switch(self):
        src = (ROOT / "scripts" / "matrix.py").read_text()
        self.assertEqual(src.count("PC.apply_qbk("), 1)
        self.assertIn("if live and PC.qbk_on():\n", src)

    @needs_assets("data/play_calib_qbk.json")
    def test_the_shipped_file_serves_kickers_only(self):
        d = PC.load_qbk(PC.QBK_PARAMS_PATH)
        self.assertIsNotNone(d)
        self.assertEqual(sorted(d["coef"]), ["K"])           # QB failed the registered points leg: no layer
        self.assertGreater(d["coef"]["K"]["b1"], 0)
        self.assertTrue(PC.dated(d))
        self.assertGreaterEqual((d["fitted"]["season"], d["fitted"]["through_week"]), (2026, 1))


class Off(unittest.TestCase):
    def test_off_is_identical(self):
        """What matrix.week_rows does around the hook: with the switch off the rows are untouched."""
        rows, before = week(), week()
        with on(*PAIR):
            if PC.qbk_on():
                PC.apply_qbk(rows, {"k1", "q1", "w1"}, 2026, 16, PARAMS)
        self.assertEqual(rows, before)

    def test_no_file_no_change(self):
        rows, before = week(), week()
        self.assertEqual(PC.apply_qbk(rows, {"k1"}, 2026, 16, {"coef": {}, "fitted": FIT}), 0)
        self.assertIsNone(PC.load_qbk(ROOT / "data" / "no_such_file.json"))
        self.assertEqual(rows, before)


class On(unittest.TestCase):
    def test_a_kicker_reads_his_layer(self):
        rows = week()
        self.assertEqual(PC.apply_qbk(rows, {"k1", "q1", "w1"}, 2026, 16, PARAMS), 2)
        k1, k2 = rows[0], rows[1]
        z = K["b0"] + K["b1"] * math.log(0.95 / 0.05) + K["active"]
        self.assertAlmostEqual(k1["p_play"], round(1 / (1 + math.exp(-z)), 4))
        self.assertGreater(k1["p_play"], 0.98)
        self.assertEqual(k1["p_play_served"], 0.95)
        z2 = K["b0"] + K["b1"] * math.log(0.18 / 0.82)          # not active: no term
        self.assertAlmostEqual(k2["p_play"], round(1 / (1 + math.exp(-z2)), 4))
        self.assertLess(k2["p_play"], k1["p_play"])               # the order is kept

    def test_nothing_else_moves(self):
        rows, before = week(), week()
        PC.apply_qbk(rows, {"k1", "q1", "w1"}, 2026, 16, PARAMS)
        self.assertEqual(rows[2:], before[2:])                    # ruled out K, both QBs, the WR, the DEF
        self.assertEqual([r["p_play_roles"] for r in rows], [r["p_play_roles"] for r in before])

    def test_a_qb_moves_only_with_a_layer(self):
        rows = week()
        self.assertEqual(PC.apply_qbk(rows, {"k1", "q1", "w1"}, 2026, 16, BOTH), 4)
        q1, q2 = rows[3], rows[4]
        z = QB["b0"] + QB["b1"] * math.log(0.94 / 0.06) + QB["active"] + QB["starter"] + QB["unlisted"]
        self.assertAlmostEqual(q1["p_play"], round(1 / (1 + math.exp(-z)), 4))
        z2 = QB["b0"] + QB["b1"] * math.log(0.21 / 0.79) + QB["unlisted"]     # not active: no level terms
        self.assertAlmostEqual(q2["p_play"], round(1 / (1 + math.exp(-z2)), 4))
        self.assertEqual(q1["p_play_roles"], 0.94)                # his receivers read the roles chance

    def test_rows_left_alone(self):
        rows = [row("k1", p=1.0), row("k2", status="IR (off report)", p=0.1), row("k3", p=0.4, p_basis="hurt")]
        before = [dict(r) for r in rows]
        self.assertEqual(PC.apply_qbk(rows, {"k1"}, 2026, 16, PARAMS), 0)
        self.assertEqual(rows, before)

    def test_it_runs_once(self):
        rows = week()
        PC.apply_qbk(rows, {"k1"}, 2026, 16, PARAMS)
        once = [dict(r) for r in rows]
        self.assertEqual(PC.apply_qbk(rows, {"k1"}, 2026, 16, PARAMS), 0)
        self.assertEqual(rows, once)

    def test_point_in_time(self):
        for wk, moved in ((15, 0), (14, 0), (16, 2)):
            self.assertEqual(PC.apply_qbk(week(), {"k1"}, 2026, wk, PARAMS), moved)
        self.assertEqual(PC.apply_qbk(week(), {"k1"}, 2026, 16, {"coef": {"K": K}}), 0)                  # undated
        self.assertEqual(PC.apply_qbk(week(), {"k1"}, 2026, 16, {"coef": {"K": dict(K, b1=-1)}, "fitted": FIT}), 0)


class SlightMiss(unittest.TestCase):
    """The re-derived 0.70 slight-miss cut does not hold for QB/K (an unlisted one 10%+ to miss sits about half
    the time), so the layer's mark is not the one model.chance_recalibrated reads: they keep today's 0.10."""

    def test_the_mark_is_not_the_report_mark(self):
        rows = week()
        PC.apply_qbk(rows, {"k1"}, 2026, 16, PARAMS)
        self.assertNotIn("p_play_report", rows[0])
        self.assertFalse(M.chance_recalibrated({"matrix": {"p_play_served": 0.95}}))

    def test_a_shaky_kicker_stays_fully_in_doubt(self):
        with on("PLAY_CALIB_QBK", *PAIR):
            p = {"p_play": 0.60, "matrix": {"p_play_served": 0.18}, "injury": {}}
            self.assertTrue(AV.in_doubt(None, 0.60))
            self.assertFalse(M.slight_doubt(p))                    # 40% to miss: not "the star only"
            self.assertTrue(M.slight_doubt({"p_play": 0.93, "matrix": {"p_play_served": 0.86}, "injury": {}}))
            self.assertFalse(AV.in_doubt(None, 0.985))             # a settled kicker: no star


if __name__ == "__main__":
    unittest.main()
