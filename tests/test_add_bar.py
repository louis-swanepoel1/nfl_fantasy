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


def prow(pid, gain, dollars=5.0, **kw):
    return {"player_id": pid, **row(gain, dollars=dollars), **kw}


class TheListBar(unittest.TestCase):
    """Owner, 23 Dec 2026: "List 1.0+, claim from 0.5 (Recommended)". Best adds lists rows worth waivers.LIST_BAR
    (1.0) a week, plus the plan's own claim from rule 8's 0.5; the plan never reads the list bar."""

    def test_the_bar(self):
        self.assertEqual(waivers.LIST_BAR, 1.0)
        self.assertEqual(waivers.add_bar(), 0.5)        # the claim's bar is rule 8's

    def test_a_row_under_the_list_bar_is_hidden_unless_it_is_the_plan_s_claim(self):
        r = prow("A", 0.7)
        self.assertTrue(waivers.plays_for_me(r))        # still a row that plays for me (and a claim)
        self.assertFalse(waivers.on_list(r))
        self.assertFalse(waivers.on_list(r, "B"))
        self.assertTrue(waivers.on_list(r, "A"))
        self.assertTrue(waivers.on_list(prow("C", 1.0)))
        self.assertTrue(waivers.on_list(prow("C", 2.4), "A"))
        self.assertFalse(waivers.on_list(prow("E", 0.4), "E"))   # under rule 8's bar: never, claim or not

    def test_a_go_for_it_row_keeps_its_place(self):
        self.assertTrue(waivers.on_list(prow("G", 0.8, go_for_it=True)))

    def test_the_plan_is_unchanged_by_the_list_bar(self):
        rows = [prow("A", 0.7, dollars=6.0), prow("B", 1.2, dollars=4.0), prow("C", 0.6, dollars=0.5)]
        top = waivers.plan_top(rows)
        self.assertEqual(top["player_id"], "A")          # the best add is a 0.7 row: still the claim
        for bar in (0.0, 1.0, 99.0):
            with mock.patch.object(waivers, "LIST_BAR", bar):
                self.assertIs(waivers.plan_top(rows), top)
        shown = [r["player_id"] for r in rows if waivers.on_list(r, top["player_id"])]
        self.assertEqual(shown, ["A", "B"])

    def test_the_plan_s_claim_id(self):
        plan = {"steps": [{"kind": "claim", "fallback_of": None, "add": {"id": "K1", "pos": "K"}},
                          {"kind": "claim", "fallback_of": None, "add": {"id": "W1", "pos": "WR"}},
                          {"kind": "claim", "fallback_of": 1, "add": {"id": "W2", "pos": "WR"}}]}
        self.assertEqual(waivers.plan_claim_id(plan), "W1")
        self.assertIsNone(waivers.plan_claim_id({"error": "x", "steps": []}))
        self.assertIsNone(waivers.plan_claim_id(None))

    def test_mutation_the_list_bar_reads_the_shown_gain(self):
        # gain_wk (the shown gain) decides, not the whole-season points over my lineup
        r = {"player_id": "A", "importance": {"gain_wk": 0.8, "pts_over_lineup": 3.0}}
        self.assertFalse(waivers.on_list(r))


if __name__ == "__main__":
    unittest.main()
