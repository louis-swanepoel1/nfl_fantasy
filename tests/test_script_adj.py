"""Offline tests for the game-script layer (scripts/script_adj.py and its
offline fitter). No network.
    python -m unittest tests.test_script_adj -v
"""
import json
import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import script_adj as SA  # noqa: E402

try:
    import numpy  # noqa: F401
    import fit_script_adj as FIT  # noqa: E402
except ImportError:  # the fitter is offline-only; the runtime layer is stdlib
    FIT = None

TABLE = {"positions": {
    "QB": {"chosen": {"apply": True, "coef": {"li": 1.0, "spread": -0.02, "total": 0.01}}},
    "RB": {"chosen": {"apply": False, "coef": {"li": 0.5, "fav_blowout": 0.05}}},
}}


class Features(unittest.TestCase):
    def test_flags(self):
        x = SA.features(li=0.1, spread=7.5, total=-2.0, opp_allowed=1.1)
        self.assertEqual((x["fav_blowout"], x["dog_blowout"], x["shootout"]), (1.0, 0.0, 0.0))
        self.assertAlmostEqual(x["opp"], 0.1)
        self.assertAlmostEqual(x["spread"], 7.5 / 7)
        shoot = SA.features(li=0.1, spread=-3.0, total=11.5, opp_allowed=None)  # total 55.5, close game
        self.assertEqual(shoot["shootout"], 1.0)
        self.assertEqual(shoot["opp"], 0.0)
        self.assertEqual(SA.features(0, -7, 0, 1)["dog_blowout"], 1.0)

    def test_missing_values_are_neutral(self):
        x = SA.features(None, None, None, None)
        self.assertTrue(all(v == 0.0 for v in x.values()))


class Adjust(unittest.TestCase):
    def test_parts_add_up_to_the_multiplier(self):
        m, parts = SA.adjust("QB", 20.0, li=0.1, spread=3.0, total=7.0, opp_allowed=1.0, table=TABLE)
        self.assertAlmostEqual(m, 1 + sum(parts.values()) / 100, places=3)
        self.assertAlmostEqual(parts["li"], 10.0)

    def test_bounded(self):
        hi, _ = SA.adjust("QB", 20.0, li=2.0, spread=0, total=0, opp_allowed=1, table=TABLE)
        lo, _ = SA.adjust("QB", 20.0, li=-2.0, spread=0, total=0, opp_allowed=1, table=TABLE)
        self.assertEqual((hi, lo), (SA.HIGH, SA.LOW))

    def test_not_applied_unless_it_passed_the_holdout(self):
        self.assertEqual(SA.adjust("RB", 12.0, 0.2, 8, 0, 1, table=TABLE), (1.0, {}))
        m, parts = SA.adjust("RB", 12.0, 0.2, 8, 0, 1, table=TABLE, force=True)
        self.assertAlmostEqual(m, 1 + 0.5 * 0.2 + 0.05)
        self.assertIn("fav_blowout", parts)
        self.assertEqual(SA.adjust("WR", 12.0, 0.2, 8, 0, 1, table=TABLE), (1.0, {}))
        self.assertEqual(SA.adjust("QB", None, 0.2, 8, 0, 1, table=TABLE), (1.0, {}))

    def test_saved_table_follows_the_rule(self):
        path = ROOT / "data" / "script_adj.json"
        if not path.exists():
            self.skipTest("data/script_adj.json not built")
        t = json.loads(path.read_text())
        for pos, by in t["positions"].items():
            for design, e in by.items():
                self.assertIn(e["spec"], SA.SPECS)
                if e["apply"]:
                    h = e["holdout"]
                    self.assertTrue(e["holdout_pass"] and e["confirm_pass"])
                    self.assertGreater(h["z"], 2)
                    self.assertGreaterEqual(h["gain_pct"], 0.5)


@unittest.skipIf(FIT is None, "numpy not installed")
class Fitter(unittest.TestCase):
    def synth(self, elasticity=1.0, seasons=range(2020, 2027), n=600, seed=5):
        rng = random.Random(seed)
        rows = []
        for s in seasons:
            for i in range(n):
                li = rng.gauss(0, 0.15)
                base = rng.uniform(8, 25)
                w = 2 + i % 9
                actual = base * (1 + elasticity * li) + rng.gauss(0, 3)
                rows.append({"season": s, "week": w, "pos": "QB", "team": f"T{i % 16}", "actual": actual,
                             "chosen": base, "own": base, "li": li, "spread": rng.gauss(0, 5), "total": rng.gauss(0, 6),
                             "opp_allowed": 1.0, "cluster": f"{s}-{w}-{i % 16 // 2}"})
        return rows

    def test_recovers_a_known_elasticity(self):
        f = FIT.fit_layer(self.synth(elasticity=1.0), "chosen", ["li"], 2026)
        self.assertAlmostEqual(f["coef"]["li"], 1.0, delta=0.15)

    def test_real_effect_passes_the_holdout_and_noise_does_not(self):
        real, _ = FIT.holdout(self.synth(elasticity=1.0), "QB", "chosen", ["li"])
        none, _ = FIT.holdout(self.synth(elasticity=0.0), "QB", "chosen", ["li", "spread", "total"])
        self.assertTrue(FIT.passes(real))
        self.assertFalse(FIT.passes(none))

    def test_holdout_fits_only_on_earlier_seasons(self):
        rows = self.synth(elasticity=0.0)
        for r in rows:
            if r["season"] == 2025:  # a strong effect that exists only in 2025
                r["actual"] = r["chosen"] * (1 + 3 * r["li"])
        _, by_season = FIT.holdout(rows, "QB", "chosen", ["li"])
        self.assertLess(abs(by_season[2025]["li"]), 0.3)  # 2025's own effect is unseen when 2025 is held out


if __name__ == "__main__":
    unittest.main()
