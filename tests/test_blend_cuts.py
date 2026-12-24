"""Stage 6 of reports/constants_inventory.md (reports/stage6_blend_cuts.md): the Blend's cut points stand as measured,
and the QB-change lean's weight is its own number (0.5), not the line lean's maximum. Standard library, no network."""
from __future__ import annotations

import ast
import json
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import blend_model as BM  # noqa: E402

SRC = (ROOT / "scripts" / "blend_model.py").read_text()
LINES = (None, 3.0, 10.0, 14.5, 17.75, 19.0, 21.0, 22.0, 23.0, 24.9, 25.0, 26.0, 27.0, 29.5, 34.0, 45.0)
ROWS = (None, {}, {"qb_good_delta": 0.0799}, {"qb_good_delta": 0.08}, {"qb_good_delta": -0.3}, {"q_swap": 1.0},
        {"om_newqb": 1.0}, {"qb_good_delta": 0.01, "q_swap": 0.0, "om_newqb": 0.0})


def line_w(v):
    return 0.0 if v is None else 0.5 * min(max((abs(v - 22.0) - 3.0) / 9.0, 0.0), 1.0)


def is_qb(row):
    return bool(row) and (abs(row.get("qb_good_delta", 0.0)) >= 0.08 or row.get("q_swap") == 1.0 or row.get("om_newqb") == 1.0)


def assigned(name):
    for node in ast.parse(SRC).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            return node.value
    raise AssertionError(name)


class QbLeanWeight(unittest.TestCase):
    def test_its_own_literal(self):
        v = assigned("QB_LEAN_W")
        self.assertIsInstance(v, ast.Constant)          # not a name: LEAN_MAX no longer sets it
        self.assertEqual(v.value, 0.5)
        self.assertEqual(BM.QB_LEAN_W, 0.5)

    def test_served_weights_identical(self):
        """Every (line, row, position) weight is what it was when QB_LEAN_W read LEAN_MAX (0.5)."""
        for pos in ("RB", "WR", "TE"):
            for v in LINES:
                for row in ROWS:
                    want = line_w(v)
                    if pos in ("TE", "WR") and is_qb(row):
                        want = max(want, 0.5)
                    self.assertAlmostEqual(BM.lean_weight_for(v, pos, row, ret=False), want, places=12, msg=(pos, v, row))

    def test_a_different_line_maximum_leaves_it(self):
        """The module loaded with another LEAN_MAX: the line lean follows it, the QB-change lean stays 0.5."""
        self.assertEqual(SRC.count("\nLEAN_MAX = 0.5\n"), 1)
        mod = types.ModuleType("blend_model_alt")
        mod.__file__ = str(ROOT / "scripts" / "blend_model.py")
        sys.modules["blend_model_alt"] = mod
        try:
            # with DERIVED_R1 off, as the module's tests pin (its ON state: tests/test_redo_r1.py)
            alt = SRC.replace("\nLEAN_MAX = 0.5\n", "\nLEAN_MAX = 0.3\n").replace("\nDERIVED_R1 = True\n", "\nDERIVED_R1 = False\n")
            exec(compile(alt, mod.__file__, "exec"), mod.__dict__)
            self.assertEqual(mod.QB_LEAN_W, 0.5)
            self.assertAlmostEqual(mod.lean_weight(45.0, "WR"), 0.3)
            self.assertEqual(mod.lean_weight_for(22.0, "WR", {"q_swap": 1.0}, ret=False), 0.5)
            self.assertEqual(mod.lean_weight_for(22.0, "RB", {"q_swap": 1.0}, ret=False), 0.0)
        finally:
            del sys.modules["blend_model_alt"]

    def test_lean_switch_leaves_it(self):
        tuned = {p: (23.0, 0.0, 4.0, 0.25) for p in ("RB", "WR", "TE")}
        with mock.patch.object(BM, "LEAN_PARAMS_TUNED", True), mock.patch.object(BM, "LEAN_TUNED", tuned):
            self.assertEqual(BM.lean_weight_for(23.0, "TE", {"om_newqb": 1.0}, ret=False), 0.5)


class Cuts(unittest.TestCase):
    def test_values_stand(self):
        self.assertEqual(BM.HI_LINE_IMPLIED, 25.0)
        self.assertEqual(BM.LEVEL_SHIFT_EDGES, (0.0, 4.0, 7.0, 10.0, 13.0))
        self.assertEqual(BM.QB_LEAN_DELTA, 0.08)

    def test_qb_change_cut(self):
        self.assertFalse(BM.qb_change({"qb_good_delta": 0.0799}))
        self.assertTrue(BM.qb_change({"qb_good_delta": 0.08}))
        self.assertTrue(BM.qb_change({"qb_good_delta": -0.08}))
        with mock.patch.object(BM, "QB_LEAN_DELTA", 0.10):          # a moved cut changes who is a QB change
            self.assertFalse(BM.qb_change({"qb_good_delta": 0.08}))

    def test_hi_line_cut(self):
        exp = {"hi_line": {"g": 0.05}}
        self.assertEqual(BM.hi_line_lift(exp, "RB", 24.99), 0.0)
        self.assertEqual(BM.hi_line_lift(exp, "RB", 25.0), 0.05)
        self.assertEqual(BM.hi_line_lift(exp, "WR", 30.0), 0.0)

    def test_return_lean_is_retired_on_the_committed_export(self):
        """RET_LEAN_FULL is recorded as retired, not tuned: true only while WR's rank member reads the return
        history itself (then Blend.rank_reads_returns() serves no return lean)."""
        f = ROOT / "data" / "models" / "blend_WR" / "R3m.json"
        if not f.exists():
            self.skipTest("no WR export in this checkout")
        self.assertIn(BM.RANK_RET_COL, json.loads(f.read_text()).get("extra") or ())
        self.assertIn("WR", BM.RANK_RET_POS)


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
