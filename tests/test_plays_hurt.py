"""The plays-hurt discount (reports/plays_hurt.md; scripts/plays_hurt.py) sits behind derived_r6's PLAYS_HURT switch
and is read only with PLAY_CALIB. Off (the default) no value moves; on, a listed RB/WR/TE's number if he plays this
week is served x (1 - d) by his final practice line and his expected number follows; unlisted players, the hurt
family, the return curve's rows, QB/K/DEF, the mean and next week stay as they were. Standard library, no network."""
from __future__ import annotations

import json
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import derived_r6 as R6  # noqa: E402
import plays_hurt as PH  # noqa: E402

PARAMS = {"version": 1, "d": {"FULL": 0.03, "LIMITED": 0.06, "DNP": 0.10}, "fitted": {"season": 2026, "through_week": 11}}
POS = {"wr_q": "WR", "wr_ok": "WR", "rb_d": "RB", "te_full": "TE", "qb": "QB", "hurt": "WR", "ir": "RB", "none": "WR",
       "out": "WR", "sure": "WR"}


def on(*names):
    return mock.patch.object(R6, "ON", frozenset(names))


def entry(healthy=10.0, p=0.8, status="Questionable", practice="Limited Participation in Practice", **kw):
    return {"healthy": healthy, "p_play": p, "value": round(healthy * p, 2), "mean": 11.0, "status": status,
            "practice": practice, **kw}


def values():
    return {"wr_q": entry(), "wr_ok": entry(status=None, practice="Full Participation in Practice", p=0.92),
            "rb_d": entry(status="Doubtful", practice="Did Not Participate In Practice", p=0.05),
            "te_full": entry(practice="Full Participation in Practice"), "qb": entry(),
            "hurt": entry(status="Doubtful", p=0.46, p_basis="hurt"), "ir": entry(status="IR (off report)", p=0.3),
            "none": entry(practice=None), "out": entry(status="Out", p=0.0), "sure": entry(p=1.0)}


class Default(unittest.TestCase):
    """On by the owner's word (23 Dec 2026, option card: "Review, then on", the pair with PLAY_CALIB). Switching it
    off by default fails here."""

    def test_on(self):
        self.assertTrue(PH.is_on())
        self.assertTrue(R6.named_on("PLAYS_HURT"))

    def test_switched_off(self):
        with on():
            self.assertFalse(PH.is_on())

    def test_the_live_table_is_dated(self):
        f = PH.load(PH.PARAMS_PATH)["fitted"]
        self.assertIsInstance(f["season"], int)
        self.assertIsInstance(f["through_week"], int)

    def test_all_derived_does_not_reach_it(self):
        with mock.patch.object(R6, "ON", True):
            self.assertFalse(PH.is_on())

    def test_never_without_the_recalibrated_chance(self):
        with on("PLAYS_HURT"):
            self.assertFalse(PH.is_on())
        with on("PLAY_CALIB"):
            self.assertFalse(PH.is_on())
        with on("PLAY_CALIB", "PLAYS_HURT"):
            self.assertTrue(PH.is_on())

    def test_live_table(self):
        p = PH.load(PH.PARAMS_PATH)
        self.assertIsNotNone(p)
        d = p["d"]
        self.assertTrue(0.0 <= d["FULL"] <= d["LIMITED"] <= d["DNP"] <= PH.CLIP)


class Apply(unittest.TestCase):
    def run_(self, v=None, season=2026, week=16, params=PARAMS):
        v = values() if v is None else v
        return v, PH.apply(v, POS.get, season, week, params)

    def test_listed_rows_by_practice_line(self):
        v, out = self.run_()
        self.assertEqual(out["wr_q"]["healthy"], 9.4)
        self.assertEqual(out["wr_q"]["value"], round(9.4 * 0.8, 2))
        self.assertEqual(out["wr_q"]["plays_hurt"], 0.06)
        self.assertEqual(out["te_full"]["healthy"], 9.7)
        self.assertEqual(out["rb_d"]["healthy"], 9.0)
        self.assertEqual(out["none"]["healthy"], 9.4)            # listed, no practice line: the LIMITED cell
        self.assertEqual(out["wr_q"]["mean"], 11.0)              # sums and odds keep the mean

    def test_everyone_else_unchanged(self):
        v, out = self.run_()
        for k in ("wr_ok", "qb", "hurt", "ir", "out", "sure"):
            self.assertIs(out[k], v[k], k)
        self.assertEqual(v["wr_q"]["healthy"], 10.0)             # the input is not edited in place

    def test_same_answer_twice(self):
        _, out = self.run_()
        again = PH.apply(out, POS.get, 2026, 16, PARAMS)
        self.assertEqual(again["wr_q"], out["wr_q"])

    def test_point_in_time(self):
        v, out = self.run_(week=11)                              # fitted through Week 11: Week 11 is refused
        self.assertIs(out, v)
        v, out = self.run_(season=2025, week=16)
        self.assertIs(out, v)

    def test_clip_and_no_lift(self):
        p = dict(PARAMS, d={"FULL": -0.2, "LIMITED": 0.9, "DNP": 0.1})
        v, out = self.run_(params=p)
        self.assertIs(out["te_full"], v["te_full"])              # a negative d is no lift
        self.assertEqual(out["wr_q"]["healthy"], 7.0)            # capped at 30%

    def test_missing_or_broken_table(self):
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "x.json"
            self.assertIsNone(PH.load(f))
            f.write_text(json.dumps({"d": {"FULL": 0.1}}))
            g = Path(t) / "y.json"
            g.write_text(json.dumps({"d": {"FULL": 0.1}}))
            self.assertIsNone(PH.load(g))
        v = values()
        self.assertIs(PH.apply(v, POS.get, 2026, 16, {}), v)


class Hook(unittest.TestCase):
    """model.plays_hurt_values: off, a replay or a failure returns the blend's result untouched."""

    def setUp(self):
        import model
        self.M = model
        self.inp = types.SimpleNamespace(season=2026, sleeper_players={k: {"position": p} for k, p in POS.items()})

    def res(self):
        return (values(), values(), {"wr_q": entry()}, ["note"], {"s": 1})

    def test_off_is_identity(self):
        r = self.res()
        with on():
            self.assertIs(self.M.plays_hurt_values(r, self.inp, 16, True), r)
        with on("PLAYS_HURT"):
            self.assertIs(self.M.plays_hurt_values(r, self.inp, 16, True), r)

    def test_on_live_only_this_week_only(self):
        r = self.res()
        with on("PLAY_CALIB", "PLAYS_HURT"), mock.patch.object(PH, "load", lambda path=None: PARAMS):
            self.assertIs(self.M.plays_hurt_values(r, self.inp, 16, False), r)       # a replay: the chance isn't recalibrated
            mv, pv, nv, notes, summary = self.M.plays_hurt_values(r, self.inp, 16, True)
        self.assertEqual(mv["wr_q"]["healthy"], 9.4)
        self.assertEqual(pv["wr_q"]["healthy"], 9.4)
        self.assertEqual(nv["wr_q"]["healthy"], 10.0)            # next week unchanged
        self.assertEqual((notes, summary), (["note"], {"s": 1}))

    def test_failure_keeps_the_values(self):
        r = self.res()
        with on("PLAY_CALIB", "PLAYS_HURT"), mock.patch.object(PH, "apply", side_effect=RuntimeError("x")):
            self.assertIs(self.M.plays_hurt_values(r, self.inp, 16, True), r)


if __name__ == "__main__":
    unittest.main()
