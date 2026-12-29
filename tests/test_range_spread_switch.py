"""Offline tests for the card range's own spread behind a switch (scripts/sim.py: load_range_params,
apply_range_spread, range_spread_on, Marginal's two-sided spread; data/range_spread.json,
data/range_spread_switch.json; reports/card_range_spread.md). No network, no numpy.

The rule: the range on a card reads the candidate spread per position and side only while the switch says JSON
true. Shipped on (owner, 24 Dec 2026, option card: "Switch all five on"). Off: the range table is
data/range_params.json exactly as fitted and every card is unchanged. On:
p10/p25 scale about the if-plays median by `lo`, p75/p90 by `hi`; the median and the chance of the zero stay. A
broken candidate never serves. The simulator's parameters never take it."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import sim  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))  # tests/assets_skip.py
from assets_skip import load_or_none, needs_assets  # noqa: E402  (private assets: skip with the reason when absent)

RANGE = json.loads(sim.RANGE_PATH.read_text()) if sim.RANGE_PATH.exists() else None
SIM = json.loads(sim.PARAMS_PATH.read_text()) if sim.PARAMS_PATH.exists() else None
CAND = load_or_none(sim.RANGE_SPREAD_PATH)
KEYS = ("p10", "p25", "p50", "p75", "p90")
CASES = [(pos, proj, pp) for pos in sim.POSITIONS for proj in (0.5, 4, 9, 15.5, 24)
         for pp in (None, 1.0, 0.95, 0.9, 0.6, 0.2, 0.05, 0.0)]


def card(pos, proj, pp, rp, params=None):
    c = 1.0 if pp is None else pp
    return sim.published_range(pos, proj, pp, SIM if params is None else params, rp,
                               shown=round(proj * c, 1), healthy=proj)


@needs_assets("data/range_spread.json", "data/range_params.json", "data/sim_params.json")
class Files(unittest.TestCase):
    def test_switch_in_the_repo_is_on(self):
        """Shipped state (owner, 24 Dec 2026, "Switch all five on"): the live range table carries the candidate's
        spread, QB 0.9, RB/WR/K/DEF 0.975, TE 1.0, one value per side."""
        self.assertIs(json.loads(sim.RANGE_SPREAD_SWITCH_PATH.read_text())["on"], True)
        self.assertTrue(sim.range_spread_on())
        self.assertEqual({p: (v["lo"], v["hi"]) for p, v in CAND["spread"].items()},
                         {"QB": (0.9, 0.9), "RB": (0.975, 0.975), "WR": (0.975, 0.975), "TE": (1.0, 1.0),
                          "K": (0.975, 0.975), "DEF": (0.975, 0.975)})
        sim._CACHE.clear()
        self.addCleanup(sim._CACHE.clear)
        live = sim.load_range_params()
        if live:
            self.assertNotIn("range_spread_error", live)
            self.assertEqual(live["range_spread"], CAND["spread"])

    def test_candidate_is_complete_and_inside_the_searched_grid(self):
        self.assertEqual(set(CAND["spread"]), set(sim.POSITIONS))
        for v in CAND["spread"].values():
            self.assertEqual(set(v), {"lo", "hi"})
            for x in v.values():
                self.assertTrue(0.6 < x < 1.4, x)            # never a grid edge (0.60-1.40)
        self.assertEqual(CAND["derived"]["replaces"], {"lo": 1.0, "hi": 1.0})
        for z in CAND["derived"]["sound_path_z"].values():   # sound path: pooled, 2026 and targeted all >= -1
            self.assertTrue(all(v >= -1 for v in z.values()), z)

    def test_candidate_was_derived_on_the_chance_that_is_served(self):
        import play_calib
        self.assertIn("play_calib", CAND["derived"]["chance"])
        self.assertTrue(play_calib.is_on(), "PLAY_CALIB is off: re-derive with scripts/card_range_tune.py")


@unittest.skipIf(RANGE is None or SIM is None, "range or simulator parameters not built")
@needs_assets("data/range_spread.json", "data/range_params.json", "data/sim_params.json")
class Switch(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.addCleanup(sim._CACHE.clear)
        sim._CACHE.clear()

    def file(self, name, doc):
        p = Path(self.dir.name) / name
        p.write_text(doc if isinstance(doc, str) else json.dumps(doc))
        return p

    def test_off_is_the_fitted_table_and_every_card_is_identical(self):
        off = sim.load_range_params(switch=self.file("off.json", {"on": False}))
        self.assertEqual(off, RANGE)
        self.assertNotIn("spread", off)
        self.assertNotIn("range_spread", off)
        for pos, proj, pp in CASES:
            self.assertEqual(card(pos, proj, pp, off), card(pos, proj, pp, RANGE), (pos, proj, pp))

    def test_the_live_read_is_the_switched_on_table(self):
        live = sim.load_range_params()
        self.assertEqual(live, sim.apply_range_spread(RANGE, CAND))
        self.assertEqual(live, sim.load_range_params(switch=self.file("on.json", {"on": True})))

    def test_only_json_true_is_on(self):
        for i, doc in enumerate(({"on": "true"}, {"on": 1}, {"on": None}, {}, "not json", "[true]")):
            sw = self.file(f"s{i}.json", doc)
            self.assertFalse(sim.range_spread_on(sw), doc)
            sim._CACHE.clear()
            self.assertEqual(sim.load_range_params(switch=sw), RANGE, doc)
        self.assertFalse(sim.range_spread_on(Path(self.dir.name) / "missing.json"))
        self.assertTrue(sim.range_spread_on(self.file("on.json", {"on": True})))

    def test_on_is_the_derived_spread(self):
        on = sim.load_range_params(switch=self.file("on.json", {"on": True}))
        self.assertNotIn("range_spread_error", on)
        self.assertEqual(on["range_spread"], CAND["spread"])
        self.assertEqual(on["spread"], {p: [v["lo"], v["hi"]] for p, v in CAND["spread"].items()})
        self.assertEqual(on["marginals"], RANGE["marginals"])           # the distributions stay
        moved = 0
        for pos, proj, pp in CASES:
            lo, hi = CAND["spread"][pos]["lo"], CAND["spread"][pos]["hi"]
            a, b = card(pos, proj, pp, on), card(pos, proj, pp, RANGE)
            if lo == hi:        # one value: exactly the simulator's kind of spread on the range table
                self.assertEqual(a, card(pos, proj, pp, {**RANGE, "spread": {pos: lo}}), (pos, proj, pp))
            if lo == hi == 1.0:
                self.assertEqual(a, b, (pos, proj, pp))
            for r in (a, a.get("plays")):
                if r:
                    self.assertEqual([r[k] for k in KEYS], sorted(r[k] for k in KEYS), (pos, proj, pp))
            self.assertEqual(a.get("p_zero"), b.get("p_zero"))
            if (pp is None or pp >= sim.EXPECTED_P) and lo <= 1.0 and hi <= 1.0:   # narrower, never wider
                self.assertGreaterEqual(a["p10"], b["p10"], (pos, proj, pp))
                self.assertLessEqual(a["p90"], b["p90"], (pos, proj, pp))
            moved += a != b
        self.assertGreater(moved, 0)

    def test_each_side_scales_on_its_own(self):
        cand = {"spread": {p: {"lo": 0.8, "hi": 1.2} for p in sim.POSITIONS}}
        two = sim.apply_range_spread(RANGE, cand)
        for pos in sim.POSITIONS:
            for proj in (4, 9, 15.5, 24):
                a = card(pos, proj, 1.0, two)
                low = card(pos, proj, 1.0, {**RANGE, "spread": {pos: 0.8}})
                high = card(pos, proj, 1.0, {**RANGE, "spread": {pos: 1.2}})
                self.assertEqual((a["p10"], a["p25"]), (low["p10"], low["p25"]), (pos, proj))
                self.assertEqual((a["p75"], a["p90"]), (high["p75"], high["p90"]), (pos, proj))
                self.assertEqual(a["p50"], card(pos, proj, 1.0, RANGE)["p50"])
        m, one = sim.Marginal(RANGE["marginals"]["WR"], [0.8, 1.2]), sim.Marginal(RANGE["marginals"]["WR"])
        q, q1 = m.healthy(12.0), one.healthy(12.0)
        med = (q1[sim.NQ // 2 - 1] + q1[sim.NQ // 2]) / 2
        for x, x1 in zip(q, q1):
            self.assertAlmostEqual(x, med + (0.8 if x1 < med else 1.2) * (x1 - med), places=9)
        self.assertEqual(sim.Marginal(RANGE["marginals"]["WR"], [1.0, 1.0]).healthy(12.0), q1)

    def test_a_broken_candidate_never_serves(self):
        on = self.file("on.json", {"on": True})
        good = CAND["spread"]
        bad = [{}, {"spread": {k: v for k, v in good.items() if k != "TE"}},
               {"spread": {**good, "WR": {"lo": 0.9}}}, {"spread": {**good, "WR": {"lo": 0.9, "hi": 2.0}}},
               {"spread": {**good, "WR": {"lo": True, "hi": 1.0}}}, {"spread": {**good, "WR": 0.95}}, "not json", "[]"]
        for i, doc in enumerate(bad):
            sim._CACHE.clear()
            p = sim.load_range_params(switch=on, spread=self.file(f"c{i}.json", doc))
            self.assertIn("range_spread_error", p, doc)
            self.assertEqual({k: v for k, v in p.items() if k != "range_spread_error"}, RANGE, doc)
        sim._CACHE.clear()
        p = sim.load_range_params(switch=on, spread=Path(self.dir.name) / "missing.json")
        self.assertEqual({k: v for k, v in p.items() if k != "range_spread_error"}, RANGE)
        with self.assertRaises(ValueError):
            sim.apply_range_spread(RANGE, {"spread": {"WR": {"lo": 1.0, "hi": 1.0}}})

    def test_the_simulator_never_takes_the_card_spread(self):
        """Odds, trades and the auto-sub range draw from data/sim_params.json (and its own tuned settings)."""
        before = json.dumps(sim.load_params(), sort_keys=True)
        sim.load_range_params(switch=self.file("on.json", {"on": True}))
        live = sim.load_params()
        self.assertEqual(json.dumps(live, sort_keys=True), before)
        self.assertNotIn("range_spread", live)
        for v in (live.get("spread") or {}).values():
            self.assertIsInstance(v, (int, float))
        self.assertEqual(sim.load_params(sim.RANGE_PATH), RANGE)        # an explicit read is the file as it is


if __name__ == "__main__":
    unittest.main()
