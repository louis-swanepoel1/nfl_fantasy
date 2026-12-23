"""later_weeks.DERIVED_NEXT (reports/derive_next_weight.md): off = today's numbers exactly, on = the derived
weight for his position (offline, synthetic; stdlib only)."""
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import later_weeks as LW  # noqa: E402

CASES = [(14.0, 10.0, 12.5), (3.2, 6.8, 4.0), (0.0, 5.5, 1.0), (21.3, 17.7, None)]
WEEKS = {12: 11.0, 13: 14.0, 14: 9.0, 15: None, 16: 8.0, 17: 13.0}


class Off(unittest.TestCase):
    def test_switch_is_off(self):
        self.assertIs(LW.DERIVED_NEXT, False)
        self.assertEqual(LW.NEXT_WEIGHT, 0.5)

    def test_off_is_identical_for_every_position(self):
        for pos in ("RB", "WR", "TE", "QB", None):
            self.assertEqual(LW.next_weight(pos), 0.5)
            for n, u, lv in CASES:
                self.assertEqual(LW.later_value(n, u, lv, pos), 0.5 * n + 0.5 * u)
                self.assertEqual(LW.later_value(n, u, lv, pos), LW.later_value(n, u, lv))
                self.assertEqual(LW.weekly(WEEKS, 12, n, u, lv, pos), LW.weekly(WEEKS, 12, n, u, lv))

    def test_off_ignores_the_derived_table(self):
        with mock.patch.dict(LW.DERIVED_WEIGHTS, {"TE": 0.9, "RB": 0.0}):
            self.assertEqual(LW.later_value(14.0, 10.0, None, "TE"), 12.0)
            self.assertEqual(LW.later_value(14.0, 10.0, None, "RB"), 12.0)


class On(unittest.TestCase):
    def setUp(self):
        p = mock.patch.object(LW, "DERIVED_NEXT", True)
        p.start()
        self.addCleanup(p.stop)

    def test_the_derived_values(self):
        self.assertEqual(LW.DERIVED_WEIGHTS, {"RB": 0.625, "WR": 0.625, "TE": 0.10})
        for w in LW.DERIVED_WEIGHTS.values():
            self.assertTrue(0.0 <= w <= 1.0)

    def test_on_uses_his_position(self):
        self.assertAlmostEqual(LW.later_value(14.0, 10.0, None, "TE"), 0.10 * 14.0 + 0.90 * 10.0)
        self.assertAlmostEqual(LW.later_value(14.0, 10.0, None, "RB"), 0.625 * 14.0 + 0.375 * 10.0)
        self.assertAlmostEqual(LW.later_value(14.0, 10.0, None, "WR"), 12.5)
        self.assertNotEqual(LW.later_value(14.0, 10.0, None, "TE"), LW.later_value(14.0, 10.0, None, "WR"))

    def test_on_without_a_position_keeps_today(self):
        for pos in (None, "QB", "K"):
            self.assertEqual(LW.later_value(14.0, 10.0, None, pos), 12.0)

    def test_bye_next_week_weights_the_level(self):
        self.assertAlmostEqual(LW.later_value(None, 10.0, 12.0, "TE"), 0.10 * 12.0 + 0.90 * 10.0)

    def test_one_side_missing_is_unchanged(self):
        self.assertEqual(LW.later_value(14.0, None, None, "TE"), 14.0)
        self.assertEqual(LW.later_value(None, 10.0, None, "TE"), 10.0)
        self.assertIsNone(LW.later_value(None, None, None, "TE"))

    def test_weekly_moves_only_weeks_after_next(self):
        out = LW.weekly(WEEKS, 12, 14.0, 10.0, None, "TE")
        self.assertEqual((out[12], out[13], out[15]), (11.0, 14.0, None))
        self.assertEqual((out[14], out[16], out[17]), (10.4, 10.4, 10.4))
        off = LW.weekly(WEEKS, 12, 14.0, 10.0, None)
        self.assertEqual(off[14], 12.0)

    def test_between_next_week_and_the_neutral_game(self):
        for pos in LW.DERIVED_WEIGHTS:
            for n, u, lv in CASES:
                v = LW.later_value(n, u, lv, pos)
                self.assertTrue(min(n, u) - 1e-9 <= v <= max(n, u) + 1e-9)


class Wired(unittest.TestCase):
    def test_the_board_passes_his_position(self):
        src = (Path(LW.__file__).parent / "model.py").read_text()
        self.assertIn('LW.weekly(weekly, start, next_v=next_v, neutral_v=neutral, level_v=level, pos=prof.get("pos"),', src)
        self.assertIn('LW.later_value(None, neutral, level, prof.get("pos"))', src)


if __name__ == "__main__":
    unittest.main()
