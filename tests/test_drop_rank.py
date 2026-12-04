"""Drop candidates are ranked on the weeks a claim affects (owner, 4 Dec 2026: "How in the world is
tyler warren the drop candidate?"). A player on bye this week has a low rest of season counting this
week, but a claim's drop only costs the weeks after it (waivers.drop_cost, cost_gross)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import waivers  # noqa: E402
from model import LAST_REG_WEEK, PLAYOFF_WEEKS, PLAYOFF_WEIGHT  # noqa: E402

WK = 13


def row(pid, name, weekly):
    ros = {"weekly": weekly, "value": round(sum(weekly.values()) / len(weekly), 2)}
    return {"player_id": pid, "name": name, "pos": "TE", "ros": ros["value"], "keeper_loss": 0.0,
            "cost_gross": waivers.drop_cost(ros, WK, 0.0)}


class DropRank(unittest.TestCase):
    def setUp(self):
        later = range(WK + 1, LAST_REG_WEEK + 1)
        # On bye this week (0), 11 a week after: rest of season 8.8, the lowest of the three.
        self.bye = row("te1", "Bye Guy", {WK: 0.0, **{w: 11.0 for w in later}})
        self.mid = row("te2", "Mid Guy", {WK: 10.0, **{w: 9.5 for w in later}})
        self.low = row("te3", "Low Guy", {WK: 12.0, **{w: 8.5 for w in later}})
        self.rows = [self.bye, self.mid, self.low]
        self.assertLess(self.bye["ros"], self.mid["ros"])            # the old order put him first

    def test_ranked_by_cost_not_ros(self):
        out = waivers.drop_candidates_by_cost(list(self.rows), WK)
        self.assertEqual([d["player_id"] for d in out], ["te3", "te2", "te1"])

    def test_number_shown_is_the_ranking_number(self):
        out = waivers.drop_candidates_by_cost(list(self.rows), WK)
        weeks = sum(PLAYOFF_WEIGHT if w in PLAYOFF_WEEKS else 1.0 for w in range(WK + 1, LAST_REG_WEEK + 1))
        for d in out:
            self.assertAlmostEqual(d["cost_wk"], d["cost_gross"] / weeks, places=2)
            self.assertEqual(d["cost_from"], WK + 1)
        self.assertEqual([d["cost_wk"] for d in out], sorted(d["cost_wk"] for d in out))
        self.assertAlmostEqual(out[-1]["cost_wk"], 11.0, places=1)

    def test_ties_and_missing_cost(self):
        a = {**self.mid, "player_id": "a", "name": "A", "ros": 9.0}
        b = {**self.mid, "player_id": "b", "name": "B", "ros": 8.0}
        none = {**self.low, "player_id": "n", "name": "N", "cost_gross": None}
        out = waivers.drop_candidates_by_cost([none, a, b], WK)
        self.assertEqual([d["player_id"] for d in out], ["b", "a", "n"])   # tie by ros; no cost last
        self.assertIsNone(out[-1]["cost_wk"])

    def test_keeps_the_input_order(self):
        rows = list(self.rows)
        waivers.drop_candidates_by_cost(rows, WK)
        self.assertEqual([d["player_id"] for d in rows], ["te1", "te2", "te3"])   # the plan reads it


if __name__ == "__main__":
    unittest.main()
