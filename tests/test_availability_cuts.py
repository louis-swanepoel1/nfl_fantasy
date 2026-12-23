"""Availability cuts (reports/availability_cuts.md): the derived in-doubt bar, slight-miss cut and plays cut sit
behind derived_r6.ON. Off (the default), every rule reads today's value; on, the derived one, through status.py's
helpers, so the board's in_doubt flag carries it to the page. Standard library, no network."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import coming  # noqa: E402
import derived_r6 as R6  # noqa: E402
import status as AV  # noqa: E402
import waivers as W  # noqa: E402


def on(*names):
    return mock.patch.object(R6, "ON", True if names == ("ALL",) else frozenset(names))


class Default(unittest.TestCase):
    """A switch changes only on the owner's word: turning one of the served-scale cuts on by default fails here.
    The play-chance pair is on (23 Dec 2026), so the live cuts read the recalibrated scale (tests/test_play_calib.py);
    with the pair off every rule reads today's value."""

    def test_nothing_is_on(self):
        self.assertFalse(any(R6.is_on(n) for n in ("IN_DOUBT_P", "SLIGHT_MISS", "SUB_SOUND_P")))

    def test_live_the_slight_miss_cut_is_the_recalibrated_one(self):
        self.assertEqual((AV.in_doubt_p(), AV.slight_miss(), AV.sub_sound_p(), W.plays_p()), (0.95, 0.70, 0.5, 0.5))
        self.assertTrue(AV.slight_doubt(None, 0.87, calibrated=True))   # 13% to miss: the star only on the new scale
        self.assertFalse(AV.slight_doubt(None, 0.87))            # a chance play_calib never touched: today's 0.10

    def test_the_constants_are_untouched(self):
        self.assertEqual((AV.IN_DOUBT_P, AV.SLIGHT_MISS, AV.SUB_SOUND_P, W.PLAYS_P, coming.P_BACK_AVAILABLE),
                         (0.95, 0.10, 0.5, 0.5, 0.5))

    @on()
    def test_every_rule_reads_todays_value(self):
        self.assertEqual((AV.in_doubt_p(), AV.slight_miss(), AV.sub_sound_p(), W.plays_p()), (0.95, 0.10, 0.5, 0.5))
        self.assertTrue(AV.in_doubt(None, 0.92))                 # unlisted, a full practice: starred today
        self.assertFalse(AV.in_doubt(None, 0.96))
        self.assertTrue(AV.slight_doubt(None, 0.92))             # the star only
        self.assertFalse(AV.slight_doubt(None, 0.87))            # the full card
        self.assertTrue(AV.sub_sound(None, 0.55))
        self.assertFalse(AV.sub_sound(None, 0.45))
        self.assertEqual(W.later_if_plays(6.0, 0.55), 6.0 / 0.55)
        self.assertEqual(W.later_if_plays(6.0, 0.45), 0.0)


class Derived(unittest.TestCase):
    def test_the_values_are_the_reports(self):
        self.assertEqual({k: R6.VALUES[k] for k in ("IN_DOUBT_P", "SLIGHT_MISS", "SUB_SOUND_P")},
                         {"IN_DOUBT_P": 0.45, "SLIGHT_MISS": 0.55, "SUB_SOUND_P": 0.60})
        self.assertNotIn("P_BACK_AVAILABLE", R6.VALUES)           # derived 0.5: today's value, nothing to switch

    def test_in_doubt_bar(self):
        with on("IN_DOUBT_P"):
            self.assertEqual(AV.in_doubt_p(), 0.45)
            self.assertFalse(AV.in_doubt(None, 0.92))            # unlisted at 92%: plays 99%, no star
            self.assertFalse(AV.in_doubt(None, 0.60))
            self.assertTrue(AV.in_doubt(None, 0.35))             # an injured DNP with no status: still in doubt
            self.assertTrue(AV.in_doubt("Questionable", 0.92))   # any listing is in doubt at any bar
            self.assertTrue(AV.in_doubt(None, 0.99, hurt=True))
            self.assertFalse(AV.in_doubt("Out", 0.0))
            self.assertEqual((AV.slight_miss(), AV.sub_sound_p()), (0.10, 0.5))   # one name, one switch

    def test_slight_miss_cut(self):
        with on("SLIGHT_MISS"):
            self.assertTrue(AV.slight_doubt(None, 0.87))         # served 13% to miss, sits 2%: the star only
            self.assertTrue(AV.slight_doubt(None, 0.50))
            self.assertFalse(AV.slight_doubt(None, 0.40))        # served 60% to miss: the full card
            self.assertFalse(AV.slight_doubt("Questionable", 0.87))
        with on("IN_DOUBT_P", "SLIGHT_MISS"):
            # together: every unlisted player still in doubt gets the full card
            self.assertFalse(AV.slight_doubt(None, 0.87))
            self.assertTrue(AV.in_doubt(None, 0.40) and not AV.slight_doubt(None, 0.40))

    def test_plays_cut_moves_the_sub_and_the_line_not_the_return_curve(self):
        with on("SUB_SOUND_P"):
            self.assertFalse(AV.sub_sound(None, 0.55))
            self.assertTrue(AV.sub_sound(None, 0.60))
            self.assertTrue(AV.sub_sound(None, None))
            self.assertEqual(W.plays_p(), 0.60)
            # a later week's chance is the return curve's (calibrated; its own derived cut is 0.5)
            self.assertEqual(W.later_if_plays(6.0, 0.55), 6.0 / 0.55)
            self.assertEqual(W.later_if_plays(6.0, 0.45), 0.0)

    def test_all_on(self):
        with on("ALL"):
            self.assertEqual((AV.in_doubt_p(), AV.slight_miss(), AV.sub_sound_p(), W.plays_p()), (0.45, 0.55, 0.60, 0.60))

    def test_a_patched_constant_still_rules_when_off(self):
        """Readers take the module's constant at call time (tests/test_auto_sub.py patches it)."""
        with mock.patch.object(AV, "IN_DOUBT_P", 0.85):
            self.assertFalse(AV.in_doubt(None, 0.90))


if __name__ == "__main__":
    unittest.main()
