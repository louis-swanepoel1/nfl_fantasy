"""Longer history, step 6: the re-score's pooling and window diagnostics (scripts/dev/longhist/rescore_run.py).
Synthetic per-season tables only; skips without numpy (the harness it imports needs it)."""
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for d in ("scripts", "scripts/dev/longhist", "scripts/dev/seasonwt"):
    sys.path.insert(0, str(ROOT / d))
try:
    import numpy  # noqa: F401
    import rescore_run as RR
except ImportError:                      # CI's build gate has no numpy
    RR = None


def table(z_by_season, se=0.005, mae=5.0):
    return {s: {"gain": z * se, "se": se, "z": z, "mae_a": mae, "mae_b": mae - z * se, "n": 1000, "pct": z * se / mae}
            for s, z in z_by_season.items()}


@unittest.skipIf(RR is None, "numpy not installed")
class Rescore(unittest.TestCase):
    def test_pool_is_equal_weights(self):
        per = table({2021: 1.0, 2022: 3.0})
        per[2022]["se"] = 0.012
        p = RR.pool(per)
        self.assertAlmostEqual(p["gain"], (0.005 + 0.015) / 2)
        self.assertAlmostEqual(p["se"], math.sqrt(0.005 ** 2 + 0.012 ** 2) / 2)
        self.assertAlmostEqual(p["effective_seasons"], 2.0)

    def test_pool_with_decay_weights(self):
        per = table({2025: 1.0, 2026: 1.0})
        p = RR.pool(per, {2025: 0.7, 2026: 1.0})
        self.assertAlmostEqual(p["se"], math.sqrt((0.7 * 0.005) ** 2 + 0.005 ** 2) / 1.7)
        self.assertLess(p["effective_seasons"], 2.0)

    # The wide window is QB, K and DEF only since idea qkd_window (owner, 26 Dec 2026): RB/WR/TE are scored 2021-26
    # as today, so the window diagnostics below run at QB (2013-26, every season before 2021 pooled only).
    WIDE = tuple(range(2013, 2027))

    def test_se_ratio_and_bar(self):
        z = {s: 0.5 for s in self.WIDE}
        r = RR.paths(table(z), "QB")
        self.assertAlmostEqual(r["se_ratio"], math.sqrt(6 / 14))           # fourteen equal seasons against six
        self.assertTrue(r["se_ratio_ok"])
        noisy = table(z)
        for s in range(2013, 2021):
            noisy[s]["se"] = 0.03                                            # thin early fits: the bar fails
        self.assertFalse(RR.paths(noisy, "QB")["se_ratio_ok"])
        rb = RR.paths(table({s: 0.5 for s in range(2019, 2027)}), "RB")      # RB: today's six seasons only
        self.assertAlmostEqual(rb["se_ratio"], 1.0)
        self.assertEqual(rb["wide"]["pooled_only"], [])

    def test_pre2021_season_blocks_only_in_the_diagnostic(self):
        z = {s: 3.0 for s in self.WIDE}
        z[2015] = z[2020] = -3.0
        r = RR.paths(table(z), "QB")
        self.assertEqual(r["wide"]["season_block"], [])
        self.assertEqual(r["wide"]["path"], "small win")
        self.assertEqual(r["diag"]["wide_all_seasons_block"]["blocks_pre2021"], [2015, 2020])
        self.assertIsNone(r["diag"]["wide_all_seasons_block"]["path"])     # two seasons in the check: blocked
        self.assertEqual(r["six"]["path"], "small win")

    def test_count_with_and_without_pre2021(self):
        z = {**{s: 3.0 for s in range(2013, 2021)}, 2021: 3.0, 2022: 3.0, 2023: 3.0, 2024: -1.5, 2025: -1.5,
             2026: -1.5}
        r = RR.paths(table(z, se=0.005), "QB")
        self.assertEqual(r["wide"]["wins_or_ties"], 3)                       # 3 of 6 from 2021: the count fails
        self.assertIsNone(r["wide"]["path"])
        d = r["diag"]["wide_pre2021_in_count"]
        self.assertEqual((d["wins_or_ties"], d["of"], d["needed"]), (11, 14, 10))
        self.assertEqual((d["count_ok"], d["path"]), (True, "small win"))      # the other reading would pass
        for s in range(2013, 2018):
            z[s] = -1.5
        d = RR.paths(table(z), "QB")["diag"]["wide_pre2021_in_count"]
        self.assertEqual((d["wins_or_ties"], d["count_ok"], d["path"]), (6, False, None))

    def test_split_fields_are_the_only_ones_moved(self):
        self.assertEqual(set(RR.SPLIT_FIELDS), {"vol", "vacated", "qb_good_pts", "qb_vol_pts", "qb_up_pts"})


if __name__ == "__main__":
    unittest.main()
