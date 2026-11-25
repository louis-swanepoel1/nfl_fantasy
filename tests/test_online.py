"""Offline tests for soft challenger weights (scripts/online.py). Synthetic, no network.
    python -m unittest tests.test_online -v
"""
import json
import random
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import online as O  # noqa: E402

try:
    import numpy as np
    import arch_eval as A  # noqa: E402
except ImportError:  # CI has no numpy: the offline harness parity test is skipped there
    np = A = None
NEEDS_NUMPY = unittest.skipIf(A is None, "numpy not installed")


def records(weeks, per_week=60, edge=1.0, seed=3, season=2026, pos="WR", noise=4.0, cid="ch"):
    """Champion is off by `edge` points in a direction the challenger knows about:
    actual = truth + noise, champion = truth + bias, challenger = truth (edge 1 = all the bias)."""
    rnd = random.Random(seed)
    out = []
    for w in weeks:
        for _ in range(per_week):
            truth = rnd.uniform(4, 18)
            bias = rnd.choice([-2.0, 2.0])
            out.append({"season": season, "week": w, "pos": pos, "actual": truth + rnd.gauss(0, noise),
                        "champion": truth + bias, "pred": {cid: truth + bias * (1 - edge)}})
    return out


class TestSoftWeights(unittest.TestCase):
    def test_no_evidence_is_the_champion(self):
        self.assertEqual(O.soft_alpha({}, (2026, 2), 1000), 0.0)
        st = O.week_stats(records([5, 6]), ["ch"])
        self.assertEqual(O.soft_alpha(st, (2026, 5), 1000), 0.0)     # only weeks >= target: none usable
        self.assertEqual(O.blend(10.0, {"ch": 14.0}, {"ch": 0.0}), 10.0)
        self.assertEqual(O.weekly_alphas([], 2026, 4, {"WR": ["ch"]}, state={}), {"WR": {"ch": 0.0}})

    def test_weight_grows_with_evidence(self):
        st = O.week_stats(records(range(2, 14), edge=0.6), ["ch"])
        path = [O.soft_alpha(st, (2026, w), 1000) for w in range(3, 15)]
        self.assertTrue(all(b >= a - 1e-9 for a, b in zip(path, path[1:])), path)
        self.assertGreater(path[-1], 0.3)
        self.assertLess(path[0], path[-1])
        # a stronger prior gives a smaller weight on the same evidence
        self.assertLess(O.soft_alpha(st, (2026, 8), 5000), O.soft_alpha(st, (2026, 8), 300))

    def test_useless_or_harmful_challenger_gets_no_weight(self):
        harm = records(range(2, 14), edge=-1.0)       # doubles the champion's bias
        st = O.week_stats(harm, ["ch"])
        self.assertEqual(O.soft_alpha(st, (2026, 14), 100), 0.0)
        same = [dict(r, pred={"ch": r["champion"]}) for r in records(range(2, 10))]
        self.assertEqual(O.soft_alpha(O.week_stats(same, ["ch"]), (2026, 10), 100), 0.0)

    def test_never_uses_the_target_week_or_later(self):
        base = records(range(2, 12), edge=0.5)
        st = O.week_stats(base, ["ch"])
        a = O.soft_alpha(st, (2026, 7), 500)
        future = [dict(r, actual=(r["actual"] + 50 if r["week"] >= 7 else r["actual"])) for r in base]
        self.assertEqual(a, O.soft_alpha(O.week_stats(future, ["ch"]), (2026, 7), 500))
        self.assertEqual(O.hedge_alpha(st, (2026, 7), 0.05),
                         O.hedge_alpha(O.week_stats(future, ["ch"]), (2026, 7), 0.05))
        self.assertEqual(O.weekly_alphas(base, 2026, 7, {"WR": ["ch"]}, state={}),
                         O.weekly_alphas(future, 2026, 7, {"WR": ["ch"]}, state={}))

    def test_forgetting_and_carry(self):
        old = records(range(2, 18), edge=1.0, season=2025, seed=5)
        new = records(range(2, 5), edge=0.0, season=2026, seed=6)    # no edge this season
        st = O.week_stats(old + new, ["ch"])
        keep = O.soft_alpha(st, (2026, 5), 300, rho=1.0, carry=True)
        fade = O.soft_alpha(st, (2026, 5), 300, rho=0.8, carry=True)
        reset = O.soft_alpha(st, (2026, 5), 300, rho=1.0, carry=False)
        self.assertGreater(keep, fade)
        self.assertLess(reset, 0.2)
        self.assertGreater(keep, 0.5)

    def test_joint_weights_are_a_convex_blend(self):
        rs = records(range(2, 14), edge=1.0, cid="a")
        for r in rs:
            r["pred"]["b"] = r["pred"]["a"]                  # a duplicate challenger
            r["pred"]["c"] = r["champion"] + (r["champion"] - r["pred"]["a"])   # harmful
        st = O.week_stats(rs, ["a", "b", "c"])
        al = O.joint_alphas(st, (2026, 14), 30)
        self.assertTrue(all(x >= 0 for x in al))
        self.assertLessEqual(sum(al), 1.0 + 1e-9)
        self.assertEqual(al[2], 0.0)
        self.assertGreater(al[0] + al[1], 0.6)

    def test_hedge_prior_and_evidence(self):
        st = O.week_stats(records(range(2, 14), edge=1.0), ["ch"])
        self.assertEqual(O.hedge_alpha({}, (2026, 3), 0.1), 0.0)
        self.assertEqual(O.hedge_alpha(st, (2026, 2), 0.1), 0.0)   # week 2 is no evidence for week 2 itself
        self.assertLess(O.hedge_alpha(st, (2026, 3), 0.001), O.hedge_alpha(st, (2026, 3), 0.1))
        self.assertGreater(O.hedge_alpha(st, (2026, 14), 0.1), 0.7)

    def test_settings_fall_back_to_default(self):
        self.assertEqual(O.settings("WR", {}), O.DEFAULT)
        st = {"online": {"settings": {"WR": {"n0": 300, "rho": 0.9, "carry": False}}}}
        self.assertEqual(O.settings("WR", st), {"n0": 300, "rho": 0.9, "carry": False})
        self.assertEqual(O.settings("RB", st), O.DEFAULT)
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "a.json"
            p.write_text(json.dumps(st))
            old = O.STATE
            try:
                O.STATE = p
                self.assertEqual(O.settings("WR")["n0"], 300)
                O.STATE = Path(d) / "missing.json"
                self.assertEqual(O.settings("WR"), O.DEFAULT)
            finally:
                O.STATE = old

    def test_blend_skips_missing_and_floors_at_zero(self):
        self.assertIsNone(O.blend(None, {"a": 3.0}, {"a": 0.5}))
        self.assertEqual(O.blend(6.0, {"a": None, "b": 8.0}, {"a": 0.5, "b": 0.5}), 7.0)
        self.assertEqual(O.blend(1.0, {"a": -10.0}, {"a": 0.5}), 0.0)

    def test_eval_trees(self):
        model = {"features": ["x", "y"], "init": 1.0, "lr": 0.5,
                 "trees": [[{"f": 0, "t": 2.0, "l": 1, "r": 2}, {"v": -2.0}, {"v": 4.0}]]}
        self.assertEqual(O.eval_trees(model, {"x": 1.0}), 0.0)
        self.assertEqual(O.eval_trees(model, {"x": 3.0}), 3.0)
        self.assertEqual(O.eval_trees(model, {}), 0.0)    # missing factor = 0


@NEEDS_NUMPY
class TestHarnessParity(unittest.TestCase):
    def test_numpy_alphas_match_online(self):
        rs = records(range(2, 12), edge=0.7, cid="a", seed=11)
        rnd = random.Random(2)
        for r in rs:
            r["pred"]["b"] = r["champion"] + rnd.gauss(0, 1)
        st = O.week_stats(rs, ["a", "b"])
        keys = sorted(st)
        Am = np.array([st[k]["A"] for k in keys]); bm = np.array([st[k]["b"] for k in keys])
        nm = np.array([st[k]["n"] for k in keys], float)
        Lm = np.array([st[k]["loss"] for k in keys])
        for target, n0, rho, carry in (((2026, 6), 300, 1.0, True), ((2026, 11), 1000, 0.9, False)):
            w = A._weights(keys, target, rho, carry)
            np.testing.assert_allclose(A.joint_alpha_np(Am, bm, nm, w, n0),
                                       O.joint_alphas(st, target, n0, rho, carry), atol=1e-9)
            st1 = O.week_stats(rs, ["a"])
            self.assertAlmostEqual(A.hedge_alpha_np(Lm[:, :1], nm, w, 0.05),
                                   O.hedge_alpha(st1, target, 0.05, rho=rho, carry=carry), places=9)

    def test_gbm_export_matches_stdlib_eval(self):
        rnd = np.random.default_rng(0)
        X = rnd.normal(size=(800, 3))
        r = np.where(X[:, 0] > 0.3, 2.0, -1.0) + rnd.normal(0, 0.5, 800)
        m = A.fit_gbm(X, r, np.ones(800), dict(A.TREE, n_trees=5, min_leaf=50))
        model = {"features": ["a", "b", "c"], **m}
        got = A.gbm_predict(m, X[:20])
        for i in range(20):
            self.assertAlmostEqual(got[i], O.eval_trees(model, dict(zip("abc", X[i]))), places=9)
        self.assertLess(np.abs(r - A.gbm_predict(m, X)).mean(), np.abs(r - np.median(r)).mean())


if __name__ == "__main__":
    unittest.main()
