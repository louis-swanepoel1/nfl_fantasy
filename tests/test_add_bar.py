"""The add bar (reports/research_add_bar.md; owner, 23 Dec 2026: "I believe it should be 1 point or more"): 0.5 stands
on points and the owner's 1.0 is wired off (waivers.MIN_GAIN_TUNED). Standard library, no network."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import waivers  # noqa: E402


def row(gain, free=False, dollars=5.0, verdict="bid to win"):
    return {"availability": {"status": "free_agent" if free else "waivers"},
            "importance": {"gain_wk": gain, "pts_over_lineup": gain, "value_dollars": dollars, "verdict": verdict}}


class TheBarStandsAndTheSwitchIsOff(unittest.TestCase):
    def test_off_and_today_s_value(self):
        self.assertFalse(waivers.MIN_GAIN_TUNED)
        self.assertEqual(waivers.MIN_GAIN, 0.5)
        self.assertEqual(waivers.MIN_GAIN_ALT, 1.0)
        self.assertEqual(waivers.add_bar(), 0.5)

    def test_off_a_row_between_the_bars_is_a_row_and_a_claim(self):
        for g, want in ((0.49, False), (0.5, True), (0.7, True), (0.99, True), (1.0, True)):
            r = row(g)
            self.assertEqual(waivers.plays_for_me(r), want, g)
            self.assertEqual(waivers.gain_ok(r), want, g)
            self.assertEqual(waivers.worth_adding(r, r["importance"]), want, g)
            self.assertEqual(waivers.worth_adding(row(g, free=True, dollars=0.0), row(g)["importance"]), want, g)

    def test_on_only_a_point_or_more_counts(self):
        with mock.patch.object(waivers, "MIN_GAIN_TUNED", True):
            self.assertEqual(waivers.add_bar(), 1.0)
            for g, want in ((0.5, False), (0.7, False), (0.99, False), (1.0, True), (2.4, True)):
                r = row(g)
                self.assertEqual(waivers.plays_for_me(r), want, g)
                self.assertEqual(waivers.plan_target(r), want, g)
                self.assertEqual(waivers.worth_adding(row(g, free=True, dollars=0.0), r["importance"]), want, g)
            # the other readers of MIN_GAIN (a starter's weeks in DropCost, second looks) keep 0.5
            self.assertEqual(waivers.MIN_GAIN, 0.5)

    def test_a_skipped_bid_is_no_claim_at_either_bar(self):
        r = row(2.0, verdict="skip")
        self.assertFalse(waivers.worth_adding(r, r["importance"]))
        with mock.patch.object(waivers, "MIN_GAIN_TUNED", True):
            self.assertFalse(waivers.worth_adding(r, r["importance"]))

    def test_no_importance_no_row(self):
        self.assertFalse(waivers.plays_for_me({}))


if __name__ == "__main__":
    unittest.main()
