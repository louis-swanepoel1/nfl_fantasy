"""scripts/derived_bars.py: the small decision bars' one switch (reports/derived_bars.md, derivation job 8).
Shipped OFF: every reader gets today's very object, so every board number is unchanged. On, each DERIVED reader
serves its derived value and each HELD name still reads today's. Every DERIVED entry must rest on a registered
primary that passed (reports/registry/derive_small_bars_20261229.jsonl) and a recorded 'adopt-off' verdict
(reports/runs/derive-small-bars/r1-verdicts.json); the owner-kept bars are never in it. Offline, synthetic,
standard library.
    python -m unittest tests.test_derived_bars -v
"""
import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import derived_bars as DB  # noqa: E402
import waivers  # noqa: E402

REGISTRY = ROOT / "reports" / "registry" / "derive_small_bars_20261229.jsonl"
VERDICTS = ROOT / "reports" / "runs" / "derive-small-bars" / "r1-verdicts.json"

# the owner's own calls (reports/owner_decisions.jsonl, 22-23 Dec and 12 Dec 2026): never derived here
OWNER_KEPT = ("model.SWAP_MAX_COST", "model.SLOT_SWITCH_MIN", "waivers.LIST_BAR", "waivers.MIN_GAIN",
              "trades.SELL_ODDS", "waivers.STASH_GAIN_1", "waivers.STASH_GAIN_2", "waivers.QB_BEAT_MARGIN")


def bid_model(n=50, pos="K", season=2026):
    """A BidModel with n synthetic past claims at one position (K needs no positive value)."""
    bm = object.__new__(waivers.BidModel)
    bm.ctx = SimpleNamespace(inp=SimpleNamespace(season=season))
    bm.use_replacement = False
    bm.rows = [{"pos": pos, "value": float(i), "season": season, "replacement": False, "frac": i / 100.0}
               for i in range(n)]
    bm.n = n
    return bm


class Shipped(unittest.TestCase):
    """(a) The committed state (owner, 29 Dec 2026: "Switch on (Recommended)"): on, NEIGHBOURS 36 only."""

    def test_switch_is_on_with_neighbours_only(self):
        self.assertIs(DB.ON, True)
        self.assertEqual(DB.served(), {"waivers.NEIGHBOURS": 36})
        self.assertNotEqual(DB.state(), "")

    def test_held_names_read_todays_value_while_on(self):
        for name in DB.HELD:
            today = object()
            self.assertIs(DB.get(name, today), today, name)

    def test_get_returns_the_very_object_while_off(self):
        p = mock.patch.object(DB, "ON", False)
        p.start()
        self.addCleanup(p.stop)
        for name in list(DB.DERIVED) + list(DB.HELD):
            today = object()
            self.assertIs(DB.get(name, today), today, name)

    def test_waivers_constant_keeps_its_value(self):
        self.assertEqual(waivers.NEIGHBOURS, 12)


class Off(unittest.TestCase):
    def setUp(self):
        p = mock.patch.object(DB, "ON", False)
        p.start()
        self.addCleanup(p.stop)

    def test_neighbours_reader_reads_today_while_off(self):
        self.assertEqual(len(bid_model().comparables("K", 25.0)), waivers.NEIGHBOURS)


class On(unittest.TestCase):
    """(b) With ON patched True each DERIVED reader serves the derived value; HELD names read today's."""

    def setUp(self):
        p = mock.patch.object(DB, "ON", True)
        p.start()
        self.addCleanup(p.stop)

    def test_neighbours_reader_serves_the_derived_value(self):
        comps = bid_model().comparables("K", 25.0)
        self.assertEqual(len(comps), DB.DERIVED["waivers.NEIGHBOURS"])
        self.assertEqual(len(comps), 36)
        # the 36 nearest claims to value 25, the exact match among them
        self.assertEqual(min(abs(c["value"] - 25.0) for c in comps), 0.0)

    def test_neighbours_reader_with_fewer_claims_takes_them_all(self):
        self.assertEqual(len(bid_model(n=20).comparables("K", 5.0)), 20)

    def test_held_names_read_today(self):
        for name in DB.HELD:
            today = object()
            self.assertIs(DB.get(name, today), today, name)

    def test_state_and_served(self):
        self.assertEqual(DB.served(), DB.DERIVED)
        self.assertNotEqual(DB.state(), "")


def registry_lines():
    with open(REGISTRY) as f:
        return [json.loads(line) for line in f if line.strip()]


class Evidence(unittest.TestCase):
    """(c) Every DERIVED entry rests on a passed registered primary; (d) owner-kept bars are not derived."""

    def test_every_derived_name_has_a_passed_primary(self):
        lines = registry_lines()
        verdicts = json.loads(VERDICTS.read_text())
        self.assertEqual(sorted(DB.DERIVED), sorted(DB.IDEA))
        for name, value in DB.DERIVED.items():
            idea = DB.IDEA[name]
            regs = [d for d in lines if d["kind"] == "register" and d["idea"] == idea and d["primary"]]
            self.assertEqual(len(regs), 1, f"{name}: one registered primary for {idea}")
            self.assertIn(name, regs[0]["spec"], f"{name}: the primary's spec names the constant")
            res = [d for d in lines if d["kind"] == "result" and d["idea"] == idea and d["primary"]]
            self.assertTrue(res, f"{name}: no recorded result for {idea}")
            r = res[-1]["result"]
            v = r.get("verdict")
            self.assertIsInstance(v, dict, f"{name}: no protocol.verdict on {idea}")
            self.assertIs(v.get("adopt"), True, f"{name}: primary did not pass")
            self.assertEqual(v.get("season_block"), [], f"{name}: a season blocks")
            self.assertGreaterEqual(r.get("team_seasons_with_decision", 0), 30, f"{name}: under 30 team-seasons")
            self.assertEqual(str(r.get("proposed")), str(value), f"{name}: served value is not the proposed one")
            self.assertEqual(r.get("seeds"), 0, f"{name}: no model seeds in this job")
            self.assertEqual(verdicts.get(name, {}).get("verdict"), "adopt-off", f"{name}: verdict is not adopt-off")

    def test_no_name_is_both_derived_and_held(self):
        self.assertFalse(set(DB.DERIVED) & set(DB.HELD))

    def test_owner_kept_bars_are_not_derived(self):
        for name in OWNER_KEPT:
            self.assertNotIn(name, DB.DERIVED, name)

    def test_names_point_at_real_constants(self):
        import importlib
        for name in list(DB.DERIVED):
            mod, const = name.split(".")
            self.assertTrue(hasattr(importlib.import_module(mod), const), name)


if __name__ == "__main__":
    unittest.main()
