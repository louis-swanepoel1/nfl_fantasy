"""The line lean's searched values sit behind a switch that is off (Stage 3, reports/stage3_line_lean.md):
off = today's 22 / 3 / 9 / 0.5 exactly; on = LEAN_TUNED's set for the positions it names, today's for the rest; the
QB-change and return leans keep their own weight either way. Standard library, no network."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import blend_model as BM  # noqa: E402

LINES = (None, 3.0, 10.0, 14.5, 17.75, 19.0, 21.0, 22.0, 23.0, 24.9, 25.0, 26.0, 27.0, 29.5, 34.0, 45.0)


def today(v):
    if v is None:
        return 0.0
    return 0.5 * min(max((abs(v - 22.0) - 3.0) / 9.0, 0.0), 1.0)


class Switch(unittest.TestCase):
    def test_off_by_default_and_today(self):
        self.assertIs(BM.LEAN_PARAMS_TUNED, False)
        for pos in ("RB", "WR", "TE", None):
            self.assertEqual(BM.lean_params(pos), (22.0, 3.0, 9.0, 0.5))
            for v in LINES:
                self.assertAlmostEqual(BM.lean_weight(v, pos), today(v), places=12, msg=(pos, v))

    def test_the_searched_set_is_the_registered_choice(self):
        self.assertEqual(BM.LEAN_TUNED, {p: (23.0, 0.0, 4.0, 0.5) for p in ("RB", "WR", "TE")})

    def test_on_reads_the_tuned_set(self):
        with mock.patch.object(BM, "LEAN_PARAMS_TUNED", True):
            for pos in ("RB", "WR", "TE"):
                self.assertEqual(BM.lean_params(pos), (23.0, 0.0, 4.0, 0.5))
                for v, w in ((23.0, 0.0), (24.0, 0.125), (22.0, 0.125), (25.0, 0.25), (27.0, 0.5), (19.0, 0.5),
                             (40.0, 0.5), (None, 0.0)):
                    self.assertAlmostEqual(BM.lean_weight(v, pos), w, places=12, msg=(pos, v))
            self.assertNotEqual(BM.lean_weight(25.0, "WR"), today(25.0))        # the switch moves a number
            for p in ("QB", "K", "DEF"):
                self.assertEqual(BM.lean_weight(10.0, p), 0.0)

    def test_on_a_position_left_out_reads_today(self):
        with mock.patch.object(BM, "LEAN_PARAMS_TUNED", True), \
                mock.patch.object(BM, "LEAN_TUNED", {"WR": (23.0, 0.0, 4.0, 0.5)}):
            for v in LINES:
                self.assertAlmostEqual(BM.lean_weight(v, "RB"), today(v), places=12)
                self.assertAlmostEqual(BM.lean_weight(v, "TE"), today(v), places=12)
                self.assertAlmostEqual(BM.lean_weight(v, None), today(v), places=12)
            self.assertAlmostEqual(BM.lean_weight(25.0, "WR"), 0.25, places=12)

    def test_qb_and_return_leans_keep_their_weight(self):
        tuned = {p: (23.0, 0.0, 4.0, 1.0) for p in ("RB", "WR", "TE")}
        qb = {"q_swap": 1.0}
        off = BM.lean_weight_for(22.0, "WR", qb, ret=False)
        with mock.patch.object(BM, "LEAN_PARAMS_TUNED", True), mock.patch.object(BM, "LEAN_TUNED", tuned):
            self.assertEqual(BM.QB_LEAN_W, 0.5)
            self.assertEqual(BM.RET_LEAN_W, 0.5)
            self.assertEqual(BM.lean_weight_for(23.0, "WR", qb, ret=False), 0.5)   # the line gives 0 at the centre
            self.assertEqual(BM.lean_weight_for(40.0, "WR", qb, ret=False), 1.0)   # the larger of the two
        self.assertEqual(off, 0.5)
        self.assertTrue(BM.qb_change(qb))

    def test_served_number_moves_only_when_on(self):
        a = BM.lean(10.0, 11.0, 14.0, 15.0, BM.lean_weight(25.0, "WR"))
        self.assertEqual(a, (10.0, 11.0))                                       # 25 is inside today's dead zone
        with mock.patch.object(BM, "LEAN_PARAMS_TUNED", True):
            b = BM.lean(10.0, 11.0, 14.0, 15.0, BM.lean_weight(25.0, "WR"))
        self.assertEqual(b, (11.0, 12.0))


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
