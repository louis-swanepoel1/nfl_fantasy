"""The bake-off harness (scripts/dev/bakeoff): synthetic data only. Skipped where numpy is absent (the deploy gate)."""
import math
import sys
import unittest
from pathlib import Path

try:
    import numpy as np
except ImportError:      # CI has no numpy: the harness is offline research code
    np = None

BAKE = Path(__file__).resolve().parents[1] / "scripts" / "dev" / "bakeoff"
NAMES = ("data", "engines", "run", "score", "post", "variants", "export")
_saved = {}


def setUpModule():
    if np is None:
        return
    for n in NAMES:
        _saved[n] = sys.modules.pop(n, None)
    sys.path.insert(0, str(BAKE))


def tearDownModule():
    if np is None:
        return
    sys.path.remove(str(BAKE))
    for n in NAMES:
        sys.modules.pop(n, None)
        if _saved.get(n) is not None:
            sys.modules[n] = _saved[n]


class Toy:
    """A Mat-like object: 3 seasons x 6 weeks x 40 players, points = level + noise."""

    def __init__(self, seed=0):
        rng = np.random.default_rng(seed)
        rows = [(s, w, f"p{i:02d}") for s in (2020, 2021, 2022) for w in range(2, 8) for i in range(40)]
        self.n = len(rows)
        self.pos = "WR"
        self.season = np.array([r[0] for r in rows])
        self.week = np.array([r[1] for r in rows])
        self.pid = np.array([r[2] for r in rows])
        self.team = np.array([f"T{int(r[2][1:]) % 8}" for r in rows])
        self.opp = np.array([f"T{(int(r[2][1:]) + 1) % 8}" for r in rows])
        self.level = np.array([int(r[2][1:]) % 5 for r in rows], float)
        self.y = 5 + self.level + rng.normal(0, 1, self.n)
        self.graded = np.ones(self.n, bool)
        self.cluster = np.array([f"{s}-{w}-{t}" for s, w, t in zip(self.season, self.week, self.team)])
        self.champ = np.full(self.n, 7.0)
        self.X = np.column_stack([self.level + rng.normal(0, .1, self.n), rng.normal(0, 1, self.n)]).astype(np.float32)
        self.cols, self.ci, self.legacy = ["a", "b"], {"a": 0, "b": 1}, []

    def before(self, s, w):
        return self.graded & ((self.season < s) | ((self.season == s) & (self.week < w)))


@unittest.skipIf(np is None, "numpy not installed")
class TestEngines(unittest.TestCase):
    def test_prep_uses_training_rows_only(self):
        import engines as E
        X = np.array([[1.0, np.nan], [3.0, 4.0], [5.0, 8.0]])
        P = E.Prep(X, np.ones(3))
        self.assertAlmostEqual(P.fill[1], 6.0)
        Z = P.apply(np.array([[np.nan, np.nan], [1e9, 6.0]]))
        self.assertAlmostEqual(Z[0, 0], 0.0)      # a gap takes the training mean
        self.assertEqual(Z[1, 0], E.CLIP)         # clipped
        self.assertEqual(E.Prep(np.array([[1.0, 2.0], [1.0, 3.0]]), np.ones(2)).Z.shape[1], 1)   # constant column dropped

    def test_ridge_recovers_and_shrinks(self):
        import engines as E
        rng = np.random.default_rng(1)
        Z = rng.normal(size=(400, 3))
        y = 2.0 + Z @ np.array([1.0, -2.0, 0.0]) + rng.normal(0, .01, 400)
        w = np.ones(400)
        (b, beta), (b2, beta2) = E.ridge(Z, y, w, [1e-6, 1e6])
        self.assertTrue(np.allclose(beta, [1, -2, 0], atol=.01) and abs(b - 2) < .01)
        self.assertTrue(np.abs(beta2).max() < .01)
        pen = np.array([1e-6, 1e9, 1e-6])         # a per-column penalty switches one input off
        self.assertTrue(abs(E.ridge(Z, y, w, [pen])[0][1][1]) < 1e-3)
        many = E.ridge(Z, y, w, [1e-6, 1.0, 10.0])   # the eigen path equals the direct solve
        self.assertTrue(np.allclose(many[0][1], beta, atol=1e-8))

    def test_lad_is_the_median_fit(self):
        import engines as E
        rng = np.random.default_rng(2)
        Z = rng.normal(size=(600, 2))
        y = 1.0 + Z @ np.array([2.0, 0.5]) + rng.standard_cauchy(600)    # heavy tails: the mean fit is poor
        w = np.ones(600)
        b, beta = E.lad(Z, y, w, [1e-6])[0]
        self.assertTrue(np.allclose(beta, [2.0, 0.5], atol=.25), beta)
        obj = lambda m: np.abs(y - E.lin(m, Z)).sum()   # noqa: E731
        self.assertLessEqual(obj((b, beta)), obj(E.ridge(Z, y, w, [1e-6])[0]) + 1e-6)
        y0 = np.concatenate([np.zeros(301), np.full(299, 10.0)])          # intercept only: the median, not the mean
        self.assertLess(abs(E.lad(np.zeros((600, 1)), y0, w, [1.0])[0][0]), 0.2)


@unittest.skipIf(np is None, "numpy not installed")
class TestHarness(unittest.TestCase):
    def test_blocks(self):
        import run as R
        M = Toy()
        M.week = np.where(M.week == 7, 15, M.week)
        self.assertEqual(R.blocks(M, 2021, "weekly")[0], (2, [2]))
        b = R.blocks(M, 2021, "4w")
        self.assertEqual([c for c, _ in b], [2, 6, 10, 14])
        self.assertEqual(b[1][1], [6, 7, 8, 9])
        self.assertEqual(sum(len(w) for _, w in b), 14)                 # every week once
        self.assertEqual(R.blocks(M, 2020, "season"), [(10, [10, 11, 12, 13, 14, 15])])
        self.assertEqual(R.tune_seasons(2021), [2020])
        self.assertEqual(R.tune_seasons(2024), [2022, 2023])

    def test_cluster_mean_matches_the_shared_one(self):
        import score as S
        sys.path.insert(0, str(BAKE.parents[1]))
        import stats
        rng = np.random.default_rng(3)
        d = rng.normal(0.1, 1, 300)
        cl = np.array([f"g{i // 7}" for i in range(300)])
        mean, se = S.cluster_mean(d, cl)
        ref = stats.cluster_mean(d.tolist(), cl.tolist())
        self.assertAlmostEqual(mean, ref["mean"], 12)
        self.assertAlmostEqual(se, ref["se"], 12)

    def test_compare_identical_is_zero_and_pooled_is_equal_weighted(self):
        import score as S
        M = Toy()
        c = S.compare(M, M.champ, M.champ, seasons=(2021, 2022))
        self.assertEqual((c["gain"], c["won_or_tied"]), (0.0, 2))
        better = np.where(M.season == 2021, M.y, M.champ)               # perfect in one season, level in the other
        c = S.compare(M, M.champ, better, seasons=(2021, 2022))
        self.assertAlmostEqual(c["gain"], c["seasons"][2021]["gain"] / 2)
        self.assertGreater(c["z"], 3)

    def test_ramp_is_the_champions(self):
        import data as D
        sys.path.insert(0, str(BAKE.parents[1]))
        import model
        s = np.array([2020] * 4 + [2021] * 2)
        w = D.ramp_weights(s, np.array([2, 2, 3, 3, 2, 3]), 2021)
        self.assertAlmostEqual(w[4] * 2, model.ramp_share(2021, 2021, 2))
        self.assertAlmostEqual(w[0] * 4, model.ramp_share(2020, 2021, 2))


@unittest.skipIf(np is None, "numpy not installed")
class TestPost(unittest.TestCase):
    def setUp(self):
        import data as D
        self._targets = D.TARGETS
        D.TARGETS = [2021, 2022]

    def tearDown(self):
        import data as D
        D.TARGETS = self._targets

    def _no_leak(self, fn):
        """A row's number never changes when a later row's score changes."""
        M = Toy()
        base = np.where(M.season >= 2021, 7.0, np.nan)      # as a real base: numbers for the test seasons only
        a = fn(M, base)
        late = (M.season == 2022) & (M.week >= 5)
        M.y = np.where(late, M.y + 50.0, M.y)
        b = fn(M, base)
        self.assertTrue(np.allclose(a[~late], b[~late], equal_nan=True), "an earlier row moved with later scores")
        return a, M

    def test_player_effect(self):
        import post
        a, M = self._no_leak(post.pe30)
        k = (M.season == 2022) & (M.week == 4)
        self.assertGreater(np.corrcoef(a[k], M.level[k])[0, 1], 0.8)      # it learns each player's level
        first = (M.season == 2021) & (M.week == 2)
        self.assertTrue(np.all(a[first] == 7.0))                          # no residuals yet: the base number

    def test_buhlmann(self):
        import post
        a, M = self._no_leak(lambda M, b: post.buhlmann(M, b)[0])
        self.assertTrue(np.all(a[M.season == 2021] == 7.0))               # k comes from earlier seasons: none in the first
        k = (M.season == 2022) & (M.week == 5)
        self.assertGreater(np.corrcoef(a[k], M.level[k])[0, 1], 0.8)
        self.assertLess(abs(np.mean(a[k] - 7.0)), 0.5)                    # centred on the band: no shift of the whole position
        prm, _ = post.buhlmann_params(M, M.y - 7.0, np.zeros(M.n, int), 2022)
        self.assertLess(prm[0][0], 2.0)                                   # k = within / between: about 1 / 2 here

    def test_kalman(self):
        import post
        keep, post.KAL_MIN_ROWS = post.KAL_MIN_ROWS, 100
        self.addCleanup(setattr, post, "KAL_MIN_ROWS", keep)
        a, M = self._no_leak(lambda M, b: post.kalman(M, b)[0])
        k = (M.season == 2022) & (M.week == 5)
        self.assertGreater(np.corrcoef(a[k], M.level[k])[0, 1], 0.8)
        c, _ = post.kalman(M, np.where(M.season >= 2021, 7.0, np.nan), centre=True)   # centred: the mean miss is not a level
        self.assertLess(abs(np.nanmean(c[k] - 7.0)), abs(np.nanmean(a[k] - 7.0)))
        ser = {"x": [(0, 2021, "A", 1.0), (1, 2021, "A", 1.2), (2, 2021, "A", 0.8)]}
        self.assertTrue(math.isfinite(post.kal_loglik(ser, .01, 0, 0, .1)))

    def test_best_before_never_reads_the_target_season(self):
        import post
        M = Toy()
        good, bad = M.y.copy(), M.y + 3.0
        flip = {"a": np.where(M.season == 2022, good, bad), "b": np.where(M.season == 2022, bad, good)}
        self.assertEqual(post.best_before(M, flip, 2022, "a"), "b")       # judged on 2021 only
        self.assertEqual(post.best_before(M, flip, 2021, "a"), "a")       # nothing before: the default


@unittest.skipIf(np is None, "numpy absent")
class TestExport(unittest.TestCase):
    def test_tree_scorer_walks_splits_gaps_and_floors(self):
        import export as X
        leaf = lambda v: {"leaf_value": v}
        node = {"split_feature": 1, "threshold": 2.0, "default_left": False, "missing_type": "NaN",
                "left_child": leaf(1.0),
                "right_child": {"split_feature": 0, "threshold": 0.5, "default_left": True, "missing_type": "None",
                                "left_child": leaf(-5.0), "right_child": leaf(3.0)}}
        rows = []
        X.flat_tree(node, rows)
        m = {"init": 0.5, "trees": [rows, [[-1, 0.25]]]}
        self.assertEqual(X.score_trees(m, [0.0, 1.0]), 1.75)        # left at the root
        self.assertEqual(X.score_trees(m, [9.0, 3.0]), 3.75)        # right, right
        self.assertEqual(X.score_trees(m, [9.0, None]), 3.75)       # a gap follows default_left = False
        self.assertEqual(X.score_trees(m, [None, 3.0]), 0.0)        # no gap rule: reads as 0 -> -5, floored at 0

    def test_linear_scorer_fills_clips_and_floors(self):
        import export as X
        m = {"b": 1.0, "clip": 6.0, "cols": [["a", 2.0, 1.0, 0.5, 0.5], ["b", 0.0, 0.0, 1.0, -1.0]]}
        self.assertAlmostEqual(X.score_row(m, {"a": 2.0, "b": 0.5}), 1.0 + 0.5 * 2.0 - 0.5)
        self.assertAlmostEqual(X.score_row(m, {"a": None, "b": 0.0}), 2.0)       # the gap reads the fill
        self.assertAlmostEqual(X.score_row(m, {"a": 100.0, "b": 0.0}), 4.0)      # clipped at 6 sd
        self.assertEqual(X.score_row(m, {"a": 1.0, "b": 50.0}), 0.0)             # floored at 0


if __name__ == "__main__":
    unittest.main()
