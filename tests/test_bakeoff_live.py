"""Phase 4 (champion check): the standard-library scorer runs without numpy; the walk-forward shift and the
decision rows (numpy, skipped where it is hidden)."""
from __future__ import annotations

import datetime as dt
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "dev" / "bakeoff"))

import live_score as LS  # noqa: E402  (standard library only)

try:
    import numpy as np
except ImportError:      # the deploy gate hides numpy
    np = None


class TestStdlibScorer(unittest.TestCase):
    def test_scores_with_numpy_hidden(self):
        """The scorer runs in a fresh interpreter where `import numpy` fails, and never loads numpy."""
        import subprocess
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            Path(d, "numpy.py").write_text("raise ImportError('numpy hidden')\n")
            code = ("import sys; sys.path.insert(0, %r); sys.path.insert(0, %r)\n"
                    "import live_score as LS\n"
                    "m = {'b': 1.0, 'clip': 6.0, 'cols': [['a', 0.0, 0.0, 1.0, 2.0]]}\n"
                    "t = {'init': 0.0, 'cols': ['a'], 'trees': [[[0, 0.5, False, 1, 2], [-1, 1.0], [-1, 3.0]]]}\n"
                    "assert LS.score_linear(m, {'a': 1.0}) == 3.0\n"
                    "assert LS.score_trees(t, {'a': 1.0}) == 3.0\n"
                    "assert 'numpy' not in sys.modules, 'numpy loaded'\n"
                    "print('ok')\n") % (str(ROOT / "scripts"), str(ROOT / "scripts" / "dev" / "bakeoff"))
            env = dict(__import__("os").environ, PYTHONPATH=d)
            r = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True, timeout=120)
            self.assertEqual(r.returncode, 0, r.stderr[-2000:])
            self.assertEqual(r.stdout.strip(), "ok")

    def test_nan_inf_read_as_missing(self):
        m = {"b": 5.0, "clip": 6.0, "cols": [["a", 2.0, 1.0, 0.5, 1.0]]}
        gap = LS.score_linear(m, {"a": None})
        for bad in (float("nan"), float("inf"), float("-inf")):
            self.assertEqual(LS.score_linear(m, {"a": bad}), gap)
        t = {"init": 0.0, "cols": ["x"], "trees": [[[0, 3.0, True, 1, 2], [-1, 1.0], [-1, 4.0]]]}
        for bad in (float("nan"), float("inf"), float("-inf")):
            self.assertEqual(LS.score_trees(t, {"x": bad}), LS.score_trees(t, {"x": None}))
        self.assertEqual(LS.score_trees(t, {"x": None}), 1.0)            # the split's missing direction (left)
        self.assertEqual(LS.score_trees(t, {"x": 5.0}), 4.0)

    def test_linear_fill_clip_floor(self):
        m = {"b": 5.0, "clip": 6.0, "cols": [["a", 2.0, 1.0, 0.5, 1.0], ["b", 0.0, 0.0, 1.0, -2.0]]}
        self.assertAlmostEqual(LS.score_linear(m, {"a": 1.5, "b": 1.0}), 5.0 + 1.0 - 2.0)
        self.assertAlmostEqual(LS.score_linear(m, {"a": None, "b": 0.0}), 5.0 + 2.0)          # gap -> fill
        self.assertAlmostEqual(LS.score_linear(m, {"a": 1000.0, "b": 0.0}), 5.0 + 6.0)        # clipped at +6 sd
        self.assertEqual(LS.score_linear(m, {"a": 1.0, "b": 10.0}), 0.0)                      # floor at 0

    def test_trees_missing_direction(self):
        # one split on "x" at 3: left leaf 1, right leaf 4; a gap goes right (nan_left False)
        m = {"init": 0.0, "cols": ["x"], "trees": [[[0, 3.0, False, 1, 2], [-1, 1.0], [-1, 4.0]]]}
        self.assertEqual(LS.score_trees(m, {"x": 2.0}), 1.0)
        self.assertEqual(LS.score_trees(m, {"x": 5.0}), 4.0)
        self.assertEqual(LS.score_trees(m, {"x": None}), 4.0)
        m["trees"][0][0][2] = True
        self.assertEqual(LS.score_trees(m, {"x": None}), 1.0)
        m["trees"][0][0][2] = None                        # a gap reads as 0 -> 0 <= 3 -> left
        self.assertEqual(LS.score_trees(m, {"x": None}), 1.0)

    def test_blends_and_shift(self):
        p = {"L2": 6.0, "M1": 4.0, "champ": 8.0}
        self.assertEqual(LS.blend("E4", p, -1.0), (5.0, 4.0))
        self.assertEqual(LS.blend("E6", p, 0.5), (6.0, 6.5))
        self.assertEqual(LS.blend("E4", {"L2": 0.2, "M1": 0.2, "champ": 0}, -1.0)[1], 0.0)    # clipped at 0
        self.assertIsNone(LS.blend("E3", p))


class TestSundayNow(unittest.TestCase):
    def test_first_sunday_kickoff_minus_hour(self):
        import live_replay as LR

        class F:
            def rows(self, name):
                return [{"season": 2026, "week": 8, "home": "A", "away": "B", "game_id": "g1", "kickoff_utc": "2026-10-30T00:15:00Z"},
                        {"season": 2026, "week": 8, "home": "C", "away": "D", "game_id": "g2", "kickoff_utc": "2026-11-01T18:00:00Z"},
                        {"season": 2026, "week": 8, "home": "E", "away": "F", "game_id": "g3", "kickoff_utc": "2026-11-01T21:25:00Z"}]
        self.assertEqual(LR.sunday_now(F(), 2026, 8), dt.datetime(2026, 11, 1, 17, 0, tzinfo=dt.timezone.utc))


@unittest.skipIf(np is None, "numpy hidden")
class TestWalkForward(unittest.TestCase):
    def mat(self):
        class M:
            pass
        m = M()
        weeks = [(2021, w) for w in range(2, 12)]
        m.season = np.repeat([s for s, _ in weeks], 50)
        m.week = np.repeat([w for _, w in weeks], 50)
        m.n = len(m.season)
        rng = np.random.default_rng(1)
        m.y = rng.gamma(2.0, 3.0, m.n)
        m.graded = np.ones(m.n, bool)
        m.pos = "WR"
        return m

    def test_shift_uses_earlier_rows_only(self):
        import champcheck as C
        M = self.mat()
        p = np.full(M.n, 5.0)
        _, c1 = C.shift(M, p, min_rows=100, return_const=True)
        M.y[M.week == 11] += 100.0                    # a later week moves: earlier constants must not
        _, c2 = C.shift(M, p, min_rows=100, return_const=True)
        early = M.week < 11
        self.assertTrue(np.array_equal(c1[early], c2[early]))
        self.assertTrue((c1[M.week <= 3] == 0).all())          # under min_rows: no shift
        k = M.week == 6
        self.assertAlmostEqual(c1[k][0], float(np.median(M.y[M.week < 6] - 5.0)))

    def test_decision_rows_top_n_union(self):
        import champcheck as C
        M = self.mat()
        a = np.arange(M.n, dtype=float)
        b = -a
        keep = C.decision_rows(M, [a, b], {"WR": 3})
        self.assertEqual(int(keep[M.week == 5].sum()), 6)      # top 3 by each, disjoint
