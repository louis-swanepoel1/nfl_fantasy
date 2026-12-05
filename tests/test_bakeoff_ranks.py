"""Ranks test (scripts/dev/bakeoff/ranks): synthetic only. The point-in-time rule runs on the standard library; the
blend pieces are skipped where numpy is absent (the deploy gate)."""
import sys
import unittest
from pathlib import Path

try:
    import numpy as np
except ImportError:      # CI has no numpy
    np = None

ROOT = Path(__file__).resolve().parents[1]
RANKS = ROOT / "scripts" / "dev" / "bakeoff" / "ranks"
for _p in (str(ROOT / "scripts"), str(RANKS)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import ecr_hist as H  # noqa: E402
import feats as F  # noqa: E402


def packed(wk_dates, ros_dates=(), pre=None):
    """wk_dates: {date: {fp id: ecr}} for RB weekly pages."""
    out = {"wk": {d: {"RB": v} for d, v in wk_dates.items()},
           "ros": {d: {"RB": v} for d, v in dict(ros_dates).items()}, "pre": {}}
    if pre:
        out["pre"] = pre
    return out


FP2G = {"f1": "g1", "f2": "g2", "f3": "g3"}


class PointInTime(unittest.TestCase):
    def test_scrape_on_game_day_never_used(self):
        src = H.ECR(packed({"2024-10-13": {"f1": 1, "f2": 2}}), FP2G)
        r = F.row_features(src, "g1", "RB", 2024, "2024-10-13")
        self.assertIsNone(r["ecr_wk_l"])
        self.assertEqual(r["rk_wk_none"], 1.0)

    def test_scrape_after_game_day_never_used(self):
        src = H.ECR(packed({"2024-10-14": {"f1": 1}, "2024-10-20": {"f1": 1}}), FP2G)
        r = F.row_features(src, "g1", "RB", 2024, "2024-10-13")
        self.assertIsNone(r["ecr_wk_l"])

    def test_latest_scrape_strictly_before_is_used(self):
        # the day before has f1 at rank 2; game day (and later) has him at 1: the earlier one must be read
        src = H.ECR(packed({"2024-10-04": {"f1": 5, "f2": 1}, "2024-10-12": {"f1": 3, "f2": 1},
                            "2024-10-13": {"f1": 1, "f2": 9}}), FP2G)
        r = F.row_features(src, "g1", "RB", 2024, "2024-10-13")
        self.assertAlmostEqual(r["ecr_wk_inv"], 1 / 2)
        self.assertEqual(r["rk_wk_none"], 0.0)
        self.assertEqual(r["ecr_wk_na"], 0.0)

    def test_min_age_forces_older_scrape(self):
        src = H.ECR(packed({"2024-10-04": {"f1": 5, "f2": 1}, "2024-10-11": {"f1": 3, "f2": 1}}), FP2G)
        # 2 days old: allowed by default, refused at min_age 3 (falls back to the 9-day-old scrape)
        self.assertAlmostEqual(F.row_features(src, "g1", "RB", 2024, "2024-10-13")["ecr_wk_inv"], 1 / 2)
        self.assertAlmostEqual(F.row_features(src, "g1", "RB", 2024, "2024-10-13", min_age=3)["ecr_wk_inv"], 1 / 2)
        src = H.ECR(packed({"2024-10-04": {"f2": 1, "f1": 2}, "2024-10-11": {"f1": 1, "f2": 2}}), FP2G)
        self.assertAlmostEqual(F.row_features(src, "g1", "RB", 2024, "2024-10-13")["ecr_wk_inv"], 1.0)
        self.assertAlmostEqual(F.row_features(src, "g1", "RB", 2024, "2024-10-13", min_age=3)["ecr_wk_inv"], 1 / 2)
        self.assertEqual(F.before_date("2024-10-13", 3), "2024-10-11")
        self.assertEqual(F.before_date("2024-10-13"), "2024-10-13")

    def test_unranked_with_scrape_is_flagged_not_missing(self):
        src = H.ECR(packed({"2024-10-12": {"f2": 1}}), FP2G)
        r = F.row_features(src, "g1", "RB", 2024, "2024-10-13")
        self.assertEqual(r["ecr_wk_na"], 1.0)
        self.assertEqual(r["rk_wk_none"], 0.0)

    def test_preseason_only_before_game(self):
        pre = {"2024": {"date": "2024-09-05", "RB": {"f1": 1, "f2": 2}}}
        src = H.ECR(packed({}, pre=pre), FP2G)
        self.assertIsNone(F.row_features(src, "g1", "RB", 2024, "2024-09-05")["ecr_pre_l"])
        self.assertIsNotNone(F.row_features(src, "g1", "RB", 2024, "2024-09-08")["ecr_pre_l"])

    def test_backfield_share(self):
        rows = [{"_k": 1, "ecr_wk_l": 0.0, "ecr_wk_inv": 1.0, "ecr_wk_na": 0.0},
                {"_k": 1, "ecr_wk_l": 1.0, "ecr_wk_inv": 1 / 3, "ecr_wk_na": 0.0},
                {"_k": 1, "ecr_wk_l": 4.5, "ecr_wk_inv": 0.01, "ecr_wk_na": 1.0},
                {"_k": 2, "ecr_wk_l": None}]
        F.backfield(rows, lambda r: r["_k"])
        self.assertAlmostEqual(rows[0]["om_rb_esh"], 0.75)
        self.assertAlmostEqual(rows[1]["om_rb_esh"], 0.25)
        self.assertEqual(rows[2]["om_rb_esh"], 0.0)
        self.assertIsNone(rows[3]["om_rb_esh"])


@unittest.skipIf(np is None, "numpy not installed (offline research code)")
class Pieces(unittest.TestCase):
    def setUp(self):
        import harness as Hn
        self.Hn = Hn

    def test_lad_stack_simplex_with_free_terms(self):
        rng = np.random.default_rng(0)
        n = 600
        a, b = rng.normal(10, 3, n), rng.normal(10, 3, n)
        x = rng.normal(0, 1, n)
        y = 0.7 * a + 0.3 * b + 2.0 * x + rng.laplace(0, 0.2, n)
        w, beta = self.Hn.lad_stack_fit(np.column_stack([a, b]), y, np.column_stack([np.ones(n), x]))
        self.assertAlmostEqual(w.sum(), 1.0, places=6)
        self.assertTrue((w >= -1e-9).all())
        self.assertAlmostEqual(beta[1], 2.0, delta=0.15)

    def test_lad_stack_without_free_terms_is_simplex_lad(self):
        sys.path.insert(0, str(RANKS.parent))
        import post as P
        rng = np.random.default_rng(1)
        A = rng.normal(5, 2, (400, 3))
        y = A @ np.array([0.2, 0.5, 0.3]) + rng.laplace(0, 0.5, 400)
        w, beta = self.Hn.lad_stack_fit(A, y, None)
        self.assertTrue(np.allclose(w, P.lad_simplex(A, y), atol=1e-7))

    def test_residual_correction_uses_only_earlier_weeks(self):
        # a toy: the correction for week w must not change when later weeks' labels change
        rng = np.random.default_rng(2)
        rows = [(s, wk) for s in (2021, 2022) for wk in range(2, 10) for _ in range(60)]
        season = np.array([r[0] for r in rows]); week = np.array([r[1] for r in rows])
        n = len(rows)
        X = rng.normal(0, 1, (n, 2))
        y = 5 + X[:, 0] + rng.laplace(0, 1, n)
        base = np.full(n, 5.0)
        p1 = self.Hn.resid_walk(season, week, y, base, X, np.ones(n, bool), min_rows=100)
        y2 = y.copy()
        late = (season == 2022) & (week >= 6)
        y2[late] += 100.0
        p2 = self.Hn.resid_walk(season, week, y2, base, X, np.ones(n, bool), min_rows=100)
        early = ~late
        self.assertTrue(np.allclose(p1[early], p2[early]))


if __name__ == "__main__":
    unittest.main()
