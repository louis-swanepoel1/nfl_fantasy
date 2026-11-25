"""Offline tests for scripts/calibrate.py: the vectorised fit matches
matrix.fit exactly, walk-forward is point-in-time, weighting schemes, the
promotion gates, and the draft-capital features. Synthetic data, no network.
    python -m unittest tests.test_calibrate -v
"""
import copy
import random
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import matrix as M  # noqa: E402
from model import SEASON_SHARE  # noqa: E402

try:  # calibrate.py is offline analysis (numpy); the runtime stays stdlib
    import numpy as np
    import calibrate as C  # noqa: E402
except ImportError:
    np = C = None
NEEDS_NUMPY = unittest.skipIf(C is None, "numpy not installed")

TEAMS = [f"T{i}" for i in range(12)]


def synth(seasons=(2023, 2024, 2025), weeks=range(2, 12), per_week=60, seed=7, signal=0.8):
    """Skill, QB, K and DEF rows with a known relationship: actual ~ signal x sleeper
    + 2 x `sig` (a real factor) + noise; `noise` is pure noise."""
    rnd = random.Random(seed)
    rows = []
    for s in seasons:
        for w in weeks:
            for i in range(per_week):
                pos = ("RB", "WR", "TE", "QB", "K", "DEF")[i % 6]
                sl = rnd.uniform(2, 20)
                sig = rnd.gauss(0, 1)
                r = {"season": s, "week": w, "pos": pos, "team": TEAMS[i % 12], "sleeper_id": f"p{i}",
                     "sleeper": sl, "vol": sl + rnd.gauss(0, 2), "recent": sl + rnd.gauss(0, 3), "model": sl,
                     "implied": 22 + rnd.gauss(0, 3), "sig": sig, "noise": rnd.gauss(0, 1),
                     "played": rnd.random() > 0.05}
                r["actual"] = max(0.0, 1 + signal * sl + 2.0 * sig + rnd.gauss(0, 3)) if r["played"] else None
                rows.append(r)
    return rows


@NEEDS_NUMPY
class Parity(unittest.TestCase):
    """fit_np must be matrix.fit, vectorised."""

    def setUp(self):
        self.rows = synth()
        self.D = C.Data(self.rows)

    def _check(self, names, current=2025, week=6, override=None, half_life=None, ridge=1.0):
        train = (self.D.season < current) | ((self.D.season == current) & (self.D.week < week))
        trows = [r for r, k in zip(self.rows, train) if k]
        with mock.patch.object(M, "SEASON_SHARE_OVERRIDE", override), \
                mock.patch.object(M, "RECENCY_HALF_LIFE", half_life), mock.patch.object(M, "RIDGE", ridge):
            ref = M.fit(trows, ("RB", "WR", "TE"), current, names)
        scheme = (C.Scheme(shares=override, half_life=half_life) if override else
                  C.Scheme(half_life=half_life, live_ramp=M.SEASON_RAMP) if half_life else C.DEFAULT)
        got = C.fit_np(self.D, train, ("RB", "WR", "TE"), current, names, scheme, ridge)
        np.testing.assert_allclose(got["beta"], ref["beta"], rtol=1e-9, atol=1e-9)
        np.testing.assert_allclose(got["mu"], ref["mu"], rtol=1e-9)
        np.testing.assert_allclose(got["sd"], ref["sd"], rtol=1e-9)
        self.assertEqual(got["n"], ref["n"])

    def test_default_weights(self):
        self._check(["sleeper", "vol", "recent", "implied"])

    def test_override_recency_and_ridge(self):
        self._check(["sleeper", "vol"], override=[0.7, 0.2, 0.1])
        self._check(["sleeper", "vol"], half_life=3.0)
        self._check(["sleeper", "implied"], ridge=30.0)

    def test_predictions_match_models_predict(self):
        s, w = 2025, 7
        train = (self.D.season < s) | ((self.D.season == s) & (self.D.week < w))
        models = M.Models([r for r, k in zip(self.rows, train) if k], s)
        # Without the median calibration (CALIBRATE_OWN off), the plain fits match too.
        mock.patch.object(M, "CALIBRATE_OWN", False).start()
        self.addCleanup(mock.patch.stopall)
        for design in ("all", "own", "sleeper", "raw_sleeper", "raw_model", "split"):
            got = C.walk(self.D, s, {"m": C.design_fn(design)}, weeks=[w])["m"]
            idx = np.where(~np.isnan(got))[0]
            self.assertGreater(len(idx), 20)
            for i in idx:
                self.assertAlmostEqual(got[i], models.predict(self.rows[i], design)[0], places=8)

    def test_own_designs_median_calibration_matches_models_predict(self):
        """With matrix.CALIBRATE_OWN on (the live setting), the "own" designs add a
        median offset per (position, projection bin) from the training rows: walk()
        reproduces Models.predict exactly, for every design."""
        self.assertTrue(M.CALIBRATE_OWN)
        rows = synth(per_week=90, seed=3)
        for k, r in enumerate(rows):        # skewed points: the median sits below the mean
            if r["actual"] is not None:
                r["actual"] = round(r["actual"] ** 1.3 / 3, 2)
            if r["pos"] == "QB":            # some backups: qb_proj.own_value's hook
                r["qb_own"] = r["sleeper"] * 0.9
                r["qb_start"] = 0.0 if k % 5 == 0 else 1.0
        D = C.Data(rows)
        s, w = 2025, 8
        train = (D.season < s) | ((D.season == s) & (D.week < w))
        models = M.Models([r for r, k in zip(rows, train) if k], s)
        moved = 0
        for design in ("own", "own_split", "all", "split", "raw_model"):
            got = C.walk(D, s, {"m": C.design_fn(design)}, weeks=[w])["m"]
            idx = np.where(~np.isnan(got))[0]
            self.assertGreater(len(idx), 20)
            for i in idx:
                want, contrib, _ = models.predict(rows[i], design)
                self.assertAlmostEqual(got[i], want, places=8, msg=design)
                moved += any(c["factor"] == "calib" for c in contrib)
        self.assertGreater(moved, 20)       # the offsets were really applied
        got = C.walk(D, s, {"m": C.design_fn("own")}, weeks=[w])["m"]
        backups = [i for i in np.where(~np.isnan(got))[0] if rows[i]["pos"] == "QB" and rows[i]["qb_start"] == 0.0]
        self.assertTrue(backups)
        for i in backups:
            self.assertAlmostEqual(got[i], rows[i]["qb_own"])


@NEEDS_NUMPY
class PointInTime(unittest.TestCase):
    def test_later_results_never_change_a_weeks_prediction(self):
        rows = synth()
        a = C.walk(C.Data(rows), 2025, {"m": C.design_fn("all")})["m"]
        later = copy.deepcopy(rows)
        for r in later:
            if r["season"] == 2025 and r["week"] >= 6 and r["actual"] is not None:
                r["actual"] += 50
        b = C.walk(C.Data(later), 2025, {"m": C.design_fn("all")})["m"]
        wk = np.array([r["week"] for r in rows])
        early = (wk <= 6) & ~np.isnan(a)
        np.testing.assert_allclose(a[early], b[early])
        self.assertFalse(np.allclose(a[(wk == 7) & ~np.isnan(a)], b[(wk == 7) & ~np.isnan(b)]))

    def test_draft_prior_uses_earlier_seasons_only(self):
        rows = synth()
        D = C.Data(rows)
        picks = {"g1": (2025, 1, 5), "g0": (2024, 3, 80)}
        ids = {"p0": "g1", "p1": "g0"}
        f1 = C.draft_features(D, picks, ids)
        later = copy.deepcopy(rows)
        for r in later:
            if r["season"] == 2025 and r["actual"] is not None:
                r["actual"] += 40
        f2 = C.draft_features(C.Data(later), picks, ids)
        s = np.array([r["season"] for r in rows])
        np.testing.assert_allclose(f1["cap_prior"][s <= 2025], f2["cap_prior"][s <= 2025])


@NEEDS_NUMPY
class Draft(unittest.TestCase):
    def test_capital_only_in_first_two_seasons(self):
        rows = synth()
        D = C.Data(rows)
        f = C.draft_features(D, {"g1": (2024, 1, 1), "g2": (2020, 1, 3)}, {"p0": "g1", "p6": "g2"})
        for i, r in enumerate(rows):
            if r["sleeper_id"] == "p0" and r["season"] in (2024, 2025):
                self.assertAlmostEqual(f["capital"][i], np.log(260))
            if r["sleeper_id"] == "p6":
                self.assertEqual(f["capital"][i], 0.0)        # a veteran by 2023
            if r["pos"] in ("K", "DEF"):
                self.assertEqual(f["capital"][i], 0.0)
        few = f["_games_before"]
        first = [i for i, r in enumerate(rows) if r["sleeper_id"] == "p0" and r["season"] == 2024 and r["week"] == 2]
        self.assertEqual(few[first[0]], 0)


@NEEDS_NUMPY
class Schemes(unittest.TestCase):
    def test_fixed_is_the_old_data_policy(self):
        s = C.FIXED.share(np.arange(8), 5)
        np.testing.assert_allclose(s[:7], SEASON_SHARE)
        self.assertEqual(s[7], 0.0)

    def test_default_is_the_ramp(self):
        """The current season's share grows with its weeks: 0.6 x n / (n + 10)."""
        from model import ramp_share
        for n in (2, 10, 17):
            s = C.DEFAULT.share(np.arange(8), n)
            self.assertAlmostEqual(s[0], 0.6 * n / (n + 10))
            self.assertAlmostEqual(s[:7].sum(), 1.0)
            self.assertEqual(s[7], 0.0)
            self.assertTrue(all(a > b for a, b in zip(s[1:7], s[2:7])))
            self.assertAlmostEqual(s[1], ramp_share(2025, 2026, n))

    def test_geometric_shares_sum_to_one(self):
        g = C.Scheme.geometric(0.6, 0.7)
        self.assertAlmostEqual(sum(g.shares), 1.0, places=3)
        self.assertEqual(g.shares[0], 0.6)
        self.assertTrue(all(a > b for a, b in zip(g.shares[1:], g.shares[2:])))

    def test_ramp_grows_with_weeks_played(self):
        g = C.Scheme.geometric(0.8, 0.7, ramp_k=4)
        early, late = g.share(np.array([0, 1]), 1), g.share(np.array([0, 1]), 12)
        self.assertLess(early[0], late[0])
        self.assertAlmostEqual(late[0], 0.8 * 12 / 16)
        self.assertGreater(early[1], late[1])


@NEEDS_NUMPY
class Gates(unittest.TestCase):
    def test_gate_cuts_the_path_at_the_first_failure(self):
        path = [{"factor": "a", "z": 3.0, "pct": 0.02}, {"factor": "b", "z": 1.2, "pct": 0.01},
                {"factor": "c", "z": 2.5, "pct": 0.01}]
        self.assertEqual(C.gated_names("skill", path, 2.0, C.FLOOR), ["sleeper", "a"])
        self.assertEqual(C.gated_names("skill", path, 1.0, C.FLOOR), ["sleeper", "a", "b", "c"])
        small = [{"factor": "a", "z": 3.0, "pct": 0.001}]
        self.assertEqual(C.gated_names("skill", small, 1.0, C.FLOOR), ["sleeper"])
        self.assertEqual(C.gated_names("skill", small, 1.0, 0.0), ["sleeper", "a"])

    def test_forward_selection_finds_the_real_factor_not_the_noise(self):
        rows = synth(per_week=120)
        D = C.Data(rows)
        with mock.patch.dict(M.FACTORS, {"skill": ["sleeper", "noise", "sig"]}):
            path = C.forward_path(D, [2025], "skill")
        self.assertEqual(path[0]["factor"], "sig")
        self.assertGreater(path[0]["z"], 3)
        self.assertEqual(C.gated_names("skill", path, 2.0, C.FLOOR)[:2], ["sleeper", "sig"])
        self.assertNotIn("noise", C.gated_names("skill", path, 2.0, C.FLOOR))

    def test_compare_sign(self):
        rows = synth()
        D = C.Data(rows)
        good = np.where(D.graded, D.actual + 0.5, np.nan)
        bad = np.where(D.graded, D.actual + 2.0, np.nan)
        d = C.compare(D, bad, good, D.graded)
        self.assertAlmostEqual(d["gain"], 1.5, places=6)
        self.assertEqual(C.compare(D, good, good, D.graded)["z"], 0.0)


if __name__ == "__main__":
    unittest.main()
