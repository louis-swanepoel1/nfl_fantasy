"""Rain as a WR and TE input to the Blend's median-regression member (blend_model.RAIN_X_POS,
reports/research_rain_blend.md). On at WR and TE since 19 Dec 2026 (reports/rain_switch_build.md; the switch-on's own
tests are tests/test_rain_switch.py); off adds no name anywhere. Standard library."""
from __future__ import annotations

import gzip
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts")]

import blend_model as BM  # noqa: E402
import features as F  # noqa: E402
import game_wx as WX  # noqa: E402

NAMES = ("rn1t_x", "rn1_x")
BOTH = ("WR", "TE")


def switched(switch=BOTH):
    """blend_model loaded afresh from its source with the switch set (never left in sys.modules)."""
    src = (ROOT / "scripts" / "blend_model.py").read_text()
    live = [ln for ln in src.splitlines() if ln.startswith("RAIN_X_POS: tuple = ")]
    assert len(live) == 1, live
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "blend_model_rain_on.py"
        p.write_text(src.replace(live[0], f"RAIN_X_POS: tuple = {tuple(switch)!r}"))
        spec = importlib.util.spec_from_file_location("blend_model_rain_on", p)
        mod = importlib.util.module_from_spec(spec)
        sys.dont_write_bytecode, old = True, sys.dont_write_bytecode
        try:
            spec.loader.exec_module(mod)
        finally:
            sys.dont_write_bytecode = old
    return mod


class RainXOff(unittest.TestCase):
    def test_off_adds_no_name_anywhere(self):
        off = switched(())
        self.assertEqual(off.RAIN_X_POS, ())
        for pos in ("RB", "WR", "TE"):
            self.assertEqual(off.rain_x_specs(pos), {})
            for table in (off.DERIVED_X, off.INPUT_EXTRA, off.L2_PENALTY, off.FLAG_ONLY):
                for n in NAMES + (off.RAIN_X_FLAG,):
                    self.assertNotIn(n, table.get(pos, ()), (pos, n))
        self.assertNotIn(off.RAIN_X_FLAG, off.EVENT_TEAM)

    def test_off_the_row_carries_no_rain(self):
        g = {"roof": "outdoors", "game_id": "x"}
        self.assertEqual(F.rain_row(g, {"rain_mm": 3.0}, True, on=False), {})
        self.assertEqual(F.rain_row(g, {"rain_mm": 3.0}, False, on=False), {})

    def test_the_flag_is_the_rain_column(self):
        self.assertEqual(BM.RAIN_X_FLAG, BM.RAIN_COL)


class RainXOn(unittest.TestCase):
    def test_specs(self):
        wr, te = BM.rain_x_specs("WR", BOTH), BM.rain_x_specs("TE", BOTH)
        self.assertEqual(wr, {"rn1t_x": ("rain_mm", "om_xtgt_cq", 1.0), "rn1_x": ("rain_mm", "om_xpts_cq", 1.0)})
        self.assertEqual(te, {"rn1t_x": ("rain_mm", "om_xtgt_q", 1.0), "rn1_x": ("rain_mm", "om_xpts_q", 1.0)})
        self.assertEqual(BM.rain_x_specs("RB", ("RB", "WR")), {})          # no RB form passed
        self.assertEqual(BM.rain_x_specs("TE", ("WR",)), {})               # only the named position

    def test_value_is_the_flag_at_one_mm_times_the_field(self):
        s = BM.rain_x_specs("WR", BOTH)
        row = {"rain_mm": 1.0, "om_xtgt_cq": 7.5, "om_xpts_cq": 12.25}
        self.assertEqual(BM.derived_value(row, "WR", "rn1t_x", s["rn1t_x"]), 7.5)
        self.assertEqual(BM.derived_value(row, "WR", "rn1_x", s["rn1_x"]), 12.25)
        self.assertEqual(BM.derived_value(dict(row, rain_mm=0.99), "WR", "rn1_x", s["rn1_x"]), 0.0)
        self.assertEqual(BM.derived_value(dict(row, rain_mm=0.0), "WR", "rn1t_x", s["rn1t_x"]), 0.0)

    def test_missing_rain_or_a_neutral_game_is_missing(self):
        s = BM.rain_x_specs("TE", BOTH)
        row = {"rain_mm": 3.0, "om_xtgt_q": 5.0, "om_xpts_q": 8.0}
        self.assertIsNone(BM.derived_value(dict(row, rain_mm=None), "TE", "rn1_x", s["rn1_x"]))
        self.assertIsNone(BM.derived_value({k: v for k, v in row.items() if k != "rain_mm"}, "TE", "rn1t_x", s["rn1t_x"]))
        self.assertIsNone(BM.derived_value(dict(row, **{BM.NEUTRAL_GAME: True}), "TE", "rn1_x", s["rn1_x"]))
        self.assertEqual(BM.derived_value(row, "TE", "rn1_x", s["rn1_x"]), 8.0)

    def test_the_module_with_the_switch_on(self):
        on, off = switched(BOTH), switched(())
        for pos in BOTH:
            self.assertEqual({n: on.DERIVED_X[pos][n] for n in NAMES}, BM.rain_x_specs(pos, BOTH))
            for n in NAMES:
                self.assertIn(n, on.INPUT_EXTRA[pos])
                self.assertEqual(on.L2_PENALTY[pos][n], 0.01)
                self.assertIn(n, on.event_inputs(pos))                      # an event: the live guard reads its rate
            self.assertEqual({k: v for k, v in on.DERIVED_X[pos].items() if k not in NAMES}, off.DERIVED_X[pos])
            self.assertEqual({k: v for k, v in on.L2_PENALTY[pos].items() if k not in NAMES}, off.L2_PENALTY[pos])
            self.assertNotEqual(on.l2_penalty_of(pos), off.l2_penalty_of(pos))  # the tag changes: old files are refused
            self.assertEqual(on.DERIVED_X[pos], BM.DERIVED_X[pos])           # the live module is the switched-on one
        self.assertEqual(on.DERIVED_X["RB"], off.DERIVED_X["RB"])
        self.assertEqual(on.EVENT_TEAM[on.RAIN_X_FLAG], "team")
        row = {"rain_mm": 2.0, "om_xtgt_cq": 6.0, "om_xpts_cq": 10.0}
        self.assertEqual(on.derive([row], "WR")[0]["rn1t_x"], 6.0)
        self.assertIsNone(on.derive([dict(row, **{on.NEUTRAL_GAME: True})], "WR")[0]["rn1_x"])

    def test_on_the_row_reads_the_forecast_live_and_the_archive_in_history(self):
        g = {"roof": "outdoors", "game_id": "g1"}
        self.assertEqual(F.rain_row(g, {"rain_mm": 1.4}, True, on=True), {"rain_mm": 1.4})
        self.assertEqual(F.rain_row(g, {"rain_mm": 0.0, "wind_missing": True}, True, on=True), {"rain_mm": None})
        self.assertEqual(F.rain_row({"roof": "dome", "game_id": "g2"}, {}, False, on=True), {"rain_mm": 0.0})


class RainHistory(unittest.TestCase):
    def test_the_committed_file(self):
        h = WX.rain_hist()
        self.assertEqual(h["fields"], ["k_mm", "g3_mm", "snow_cm", "temp_c"])
        read, missing = len(h["games"]), len(h["missing"])
        self.assertGreaterEqual(read / (read + missing), 0.98)              # the fill rate the report states
        self.assertGreater(len(h["indoor"]), 500)
        for gid, rec in h["games"].items():
            self.assertEqual(len(rec), 4, gid)
            self.assertTrue(0.0 <= rec[0] < 60 and 0.0 <= rec[1] < 120 and rec[2] >= 0.0, (gid, rec))
        self.assertFalse(set(h["games"]) & (set(h["indoor"]) | set(h["open"]) | set(h["missing"])))
        self.assertEqual({g[:4] for g in h["games"]}, {str(s) for s in range(2020, 2027)})

    def test_rain_at(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "r.json.gz"
            p.write_bytes(gzip.compress(json.dumps({"games": {"a": [1.7, 4.0, 0.0, 9.5]}}).encode()))
            self.assertEqual(WX.rain_at({"roof": "outdoors", "game_id": "a"}, p), 1.7)
            self.assertIsNone(WX.rain_at({"roof": "outdoors", "game_id": "b"}, p))
            self.assertIsNone(WX.rain_at({"roof": "open", "game_id": "b"}, p))
            self.assertEqual(WX.rain_at({"roof": "dome", "game_id": "b"}, p), 0.0)
            self.assertEqual(WX.rain_at({"roof": "closed", "game_id": "a"}, p), 0.0)
            self.assertIsNone(WX.rain_at({"roof": "outdoors", "game_id": "a"}, Path(d) / "absent.gz"))


if __name__ == "__main__":
    unittest.main()
