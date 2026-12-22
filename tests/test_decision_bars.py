"""Stage 7 of reports/constants_inventory.md (reports/stage7_decision_bars.md): the decision bars stand at the values
the report measured, and the one derived value (rule 5's late-swap cost, 2.0) is wired off. Standard library, no network."""
from __future__ import annotations

import datetime as dt
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import future  # noqa: E402
import model  # noqa: E402
import suggestions  # noqa: E402
import waivers  # noqa: E402

KO = dt.datetime(2026, 11, 29, 18, 0, tzinfo=dt.timezone.utc)


def card(pid, pos, pts, status=None, hours=0):
    return {"id": pid, "name": pid.title(), "pos": pos, "exp_pts": pts, "bye": False, "on_ir": False,
            "injury": {"status": status}, "matrix": {"x": 1}, "_ko": KO + dt.timedelta(hours=hours),
            "kickoff_utc": "2026-11-29T18:00:00Z", "kickoff_sast": "Sun 29 Nov 20:00", "weekday_et": "Sunday",
            "game_id": pid}


def plan(backup_pts, bench_pts=8.5):
    """A Questionable WR starts; the only later backup already starts at FLEX; the bench TE plays first.
    Holding the backup out costs backup_pts - bench_pts."""
    q, b, c = card("q", "WR", 12.0, "Questionable"), card("b", "WR", backup_pts, hours=3), card("c", "TE", bench_pts, hours=-3)
    players, slots = [q, b, c], ["WR", "FLEX"]
    lineup = model._fill(players, slots, set())
    assert lineup == [("WR", "q"), ("FLEX", "b")], lineup
    return model._swap_plan(q, players, slots, {"q", "b"}, lineup, {}, set(), {p["id"]: p for p in players})


class TheBarsStand(unittest.TestCase):
    def test_values_are_the_measured_ones(self):
        """A change to any of these is a rule change: it goes to the owner with reports/stage7_decision_bars.md."""
        self.assertEqual((waivers.MIN_GAIN, waivers.FA_EDGE), (0.5, 0.5))
        self.assertEqual((model.SLOT_SWITCH_MIN, model.KDEF_KEEP, model.SWAP_MAX_COST), (0.5, 0.5, 1.0))
        self.assertEqual((future.CLOSE, suggestions.CLOSE), (0.9, 0.9))

    def test_the_derived_swap_cost_is_off(self):
        self.assertIs(model.SWAP_COST_TUNED, False)
        self.assertEqual(model.swap_max_cost(), model.SWAP_MAX_COST)
        self.assertEqual(model.SWAP_COST_DERIVED, 2.0)


class LateSwapCost(unittest.TestCase):
    def test_off_a_rearrangement_over_one_point_is_not_adopted(self):
        p = plan(10.0)                                   # costs 1.5
        self.assertIsNone(p["option"])
        self.assertFalse(p["apply"])
        self.assertEqual((p["starter_hold"]["b"]["id"], p["starter_hold"]["cost"]), ("b", 1.5))

    def test_off_one_point_is_adopted(self):
        p = plan(9.5)                                    # costs exactly 1.0
        self.assertTrue(p["apply"])
        self.assertEqual((p["option"]["b"]["id"], p["option"]["cost"]), ("b", 1.0))

    def test_on_the_derived_bar_adopts_up_to_two_points(self):
        with mock.patch.object(model, "SWAP_COST_TUNED", True):
            self.assertEqual(model.swap_max_cost(), 2.0)
            p = plan(10.0)                               # 1.5: adopted now
            self.assertTrue(p["apply"])
            self.assertEqual(p["option"]["b"]["id"], "b")
            self.assertIsNone(p["starter_hold"])
            self.assertTrue(plan(10.5)["apply"])         # exactly 2.0
            p = plan(10.6)                               # 2.1: still too much
            self.assertFalse(p["apply"])
            self.assertIsNone(p["option"])
        self.assertFalse(plan(10.0)["apply"])            # and off again

    def test_the_planner_reads_the_bar_in_one_place(self):
        src = (ROOT / "scripts" / "model.py").read_text()
        body = src[src.index("def _swap_plan("):]
        body = body[:body.index("\ndef ", 10)]
        code = "\n".join(ln.split("#")[0] for ln in body.split('"""')[2].splitlines())
        self.assertNotIn("SWAP_MAX_COST", code)
        self.assertEqual(code.count("swap_max_cost()"), 3)


if __name__ == "__main__":
    unittest.main()
