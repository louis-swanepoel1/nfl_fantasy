"""The running-miss research helpers (scripts/research_miss.py) are point-in-time. Offline; needs
numpy (research only: skipped where numpy is hidden, as in CI)."""
import sys
import types
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

try:
    import numpy as np
    import research_miss as RM
except ImportError:      # CI has no numpy
    np = RM = None


def data(seasons=(2021, 2022, 2023), players=40, weeks=10, seed=3, effect=0.5):
    """Each player has a hidden level the "model" misses: pred is 10 for everyone."""
    rng = np.random.default_rng(seed)
    rows, act = [], []
    for s in seasons:
        for p in range(players):
            lvl = rng.normal(0, 3) * effect
            for w in range(1, weeks + 1):
                rows.append({"season": s, "week": w, "pos": "RB", "played": True, "status": None, "name": f"p{p}"})
                act.append(10 + lvl + rng.normal(0, 2))
    n = len(rows)
    D = types.SimpleNamespace(
        rows=rows, n=n, season=np.array([r["season"] for r in rows]), week=np.array([r["week"] for r in rows]),
        pos=np.array([r["pos"] for r in rows]), actual=np.array(act), trainable=np.ones(n, bool),
        graded=np.ones(n, bool), cluster=np.array([f"{r['season']}-{r['week']}-{r['name']}" for r in rows]))
    return D, [r["name"] for r in rows], np.full(n, 10.0)


@unittest.skipIf(np is None, "numpy not available")
class RunningMiss(unittest.TestCase):
    def test_only_earlier_weeks_of_this_season(self):
        D, key, pred = data()
        run = RM.running(D, key, pred)
        i = next(j for j, r in enumerate(D.rows) if r["season"] == 2022 and r["week"] == 5 and r["name"] == "p7")
        mine = [j for j, r in enumerate(D.rows) if r["season"] == 2022 and r["name"] == "p7" and r["week"] < 5]
        self.assertAlmostEqual(run[99][i], float(np.mean(D.actual[mine] - 10.0)))
        self.assertAlmostEqual(run[3][i], float(np.mean(D.actual[mine[-3:]] - 10.0)))
        self.assertEqual(run["n6"][i], 4)
        first = [j for j, r in enumerate(D.rows) if r["week"] == 1]
        self.assertTrue(np.isnan(run[6][first]).all())          # nothing carries over from last season
        before = run[6].copy()
        late = np.array([r["season"] == 2022 and r["week"] >= 5 for r in D.rows])
        D.actual[late] += 50.0                                   # this week's and later results ...
        after = RM.running(D, key, pred)[6]
        upto = np.array([r["season"] < 2022 or (r["season"] == 2022 and r["week"] <= 5) for r in D.rows])
        self.assertTrue(np.allclose(before[upto], after[upto], equal_nan=True))   # ... never reach week 5

    def test_a_skipped_miss_is_left_out(self):
        D, key, pred = data()
        skip = np.array([r["week"] == 2 for r in D.rows])
        run = RM.running(D, key, pred, skip)
        i = next(j for j, r in enumerate(D.rows) if r["season"] == 2021 and r["week"] == 3 and r["name"] == "p0")
        w1 = next(j for j, r in enumerate(D.rows) if r["season"] == 2021 and r["week"] == 1 and r["name"] == "p0")
        self.assertAlmostEqual(run[6][i], D.actual[w1] - 10.0)
        self.assertEqual(run["n6"][i], 1)

    def test_offset_is_fitted_on_earlier_seasons_only(self):
        D, key, pred = data()
        run = RM.running(D, key, pred)
        out, par = RM.offset_pred(D, pred, run[6], run["n6"], positions=("RB",))
        s21 = D.season == 2021
        self.assertIsNone(par["RB"][2021])
        self.assertTrue(np.array_equal(out[s21], pred[s21]))     # no earlier season: no offset
        self.assertGreater(par["RB"][2023][0], 0.0)              # the planted effect is found
        m = (D.season == 2023) & ~np.isnan(run[6])
        self.assertLess(np.abs(D.actual[m] - out[m]).mean(), np.abs(D.actual[m] - pred[m]).mean())
        D.actual[D.season == 2023] *= -3.0                       # the season being predicted ...
        _, par2 = RM.offset_pred(D, pred, run[6], run["n6"], positions=("RB",))
        self.assertEqual(par2["RB"][2023], par["RB"][2023])      # ... never moves its own (b, c)

    def test_no_effect_fits_no_offset(self):
        D, key, pred = data(effect=0.0)
        run = RM.running(D, key, pred)
        out, par = RM.offset_pred(D, pred, run[6], run["n6"], positions=("RB",))
        self.assertLessEqual(par["RB"][2023][0], 0.1)
        z = np.zeros(50)
        self.assertEqual(RM.fit_bc(z, z, z + 1), (0.0, 0.0))     # the no-change control: exactly 0


if __name__ == "__main__":
    unittest.main()
