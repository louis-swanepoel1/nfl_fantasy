"""The rank freshness gate research tools (scripts/dev/wrgate/lib.py; reports/research_rank_gate.md): a gate is a
selection between the two fits, the control scores exactly 0, and the rolling rule and the learned weights read only
earlier weeks. numpy only; skipped without it (the deploy gate)."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "dev" / "wrgate"))
sys.path.insert(0, str(ROOT / "scripts"))

try:
    import numpy as np
    import lib as L
except Exception:  # noqa: BLE001
    np = L = None


@unittest.skipIf(np is None, "numpy not installed")
class Gate(unittest.TestCase):
    def frame(self, monday_gain, seed=3, seasons=(2021, 2022, 2023, 2024), weeks=range(2, 12), n=40):
        """Synthetic rows: the rank fit p1 is closer than p0 on 2-day rows; on 3-day rows it is closer by
        `monday_gain` (negative: worse). 6-day rows: p1 is worse."""
        rnd = np.random.default_rng(seed)
        S, W, A, Y, P0, P1, T = [], [], [], [], [], [], []
        for s in seasons:
            for w in weeks:
                age = rnd.choice([2, 2, 2, 3, 6], n)
                y = rnd.normal(10, 4, n)
                p0 = y + rnd.normal(0, 3, n)
                step = np.where(age == 2, 0.5, np.where(age == 3, monday_gain, -0.5))
                p1 = y + (p0 - y) * (1 - step)
                S += [s] * n; W += [w] * n; A += age.tolist(); Y += y.tolist(); P0 += p0.tolist(); P1 += p1.tolist()
                T += [f"T{i % 8}" for i in range(n)]
        f = lambda v: np.array(v, float)
        S, W = np.array(S), np.array(W)
        return {"season": S, "week": W, "age": f(A), "y": f(Y), "p0": f(P0), "p1": f(P1), "has": np.ones(len(Y), bool),
                "clus": np.array([f"{a}|{b}|{t}" for a, b, t in zip(S, W, T)])}

    def pred(self, F, g):
        return np.where(L.open_at(F["age"], F["has"], g), F["p1"], F["p0"])

    def test_gate_rows(self):
        age = np.array([np.nan, 0, 1, 2, 3, 4, 6, 9])
        has = np.array([False] + [True] * 7)
        self.assertEqual(L.open_at(age, has, 3).tolist(), [False, False, True, True, True, False, False, False])
        self.assertEqual(L.open_at(age, has, 2).tolist(), [False, False, True, True, False, False, False, False])
        self.assertEqual(L.open_at(age, has, 0).sum(), 0)
        self.assertEqual(L.open_at(age, has, 99).sum(), 6)       # no gate: any scrape dated before the game
        self.assertFalse(L.open_at(np.array([2.0]), np.array([False]), 99)[0])   # no scrape: never

    def test_control_is_exactly_zero_and_a_better_gate_scores_positive(self):
        F = self.frame(-0.5)
        today = self.pred(F, 3)
        c = L.compare(F["y"], today, today.copy(), F["season"], F["clus"])
        self.assertEqual((c["pct"], c["z"]), (0.0, 0.0))
        c2 = L.compare(F["y"], today, self.pred(F, 2), F["season"], F["clus"])
        self.assertGreater(c2["z"], 2)                            # stale ranks hurt here: 2 days beats 3
        mon = F["age"] == 3
        t = L.compare(F["y"], today, self.pred(F, 2), F["season"], F["clus"], mon)
        self.assertEqual(t["n"], int(mon.sum()))
        self.assertTrue(L.paths(c2, t)[1])
        c6 = L.compare(F["y"], today, self.pred(F, 6), F["season"], F["clus"])
        self.assertLess(c6["z"], -2)
        self.assertEqual(L.paths(c6), (False, False))

    def test_rolling_rule_follows_the_past_only(self):
        for gain, want in ((-0.5, 2), (0.5, 3)):
            F = self.frame(gain)
            P = {g: self.pred(F, g) for g in (0, 2, 3, 6)}
            out, picks = L.rolling_gate(F["y"], F["season"], F["week"], P)
            first = [g for s, w, g in picks if s == 2021]
            self.assertEqual(set(first), {3})                     # today's gate until a season is behind it
            self.assertEqual({g for s, w, g in picks if s >= 2023}, {want})
            # the future never reaches a week's choice: changing the last season's outcomes leaves earlier picks alone
            y2 = F["y"].copy()
            y2[F["season"] == 2024] += 50
            _, p2 = L.rolling_gate(y2, F["season"], F["week"], P)
            self.assertEqual([p for p in picks if p[0] < 2024], [p for p in p2 if p[0] < 2024])
            self.assertEqual(picks[len([p for p in picks if p[0] < 2024])], p2[len([p for p in p2 if p[0] < 2024])])

    def test_learned_weights_start_at_todays_rule_and_learn_by_bucket(self):
        F = self.frame(-0.5)
        today = self.pred(F, 3)
        out, tr = L.learned_weights(F["y"], F["season"], F["week"], F["p0"], F["p1"], F["age"], F["has"], min_rows=10 ** 9)
        self.assertEqual(float(np.max(np.abs(out - np.maximum(today, 0.0)))), 0.0)    # never enough rows: today's number
        out, tr = L.learned_weights(F["y"], F["season"], F["week"], F["p0"], F["p1"], F["age"], F["has"], min_rows=100)
        self.assertEqual((tr["1-2"][0], tr["3"][0], tr["6+"][0]), (1.0, 1.0, 0.0))
        self.assertEqual((tr["1-2"][-1], tr["3"][-1], tr["6+"][-1]), (1.0, 0.0, 0.0))
        out, tt = L.decay_weights(F["y"], F["season"], F["week"], F["p0"], F["p1"], F["age"], F["has"])
        self.assertEqual(tt[-1][2], 0.0)                          # tau 0: the 2-day gate


if __name__ == "__main__":
    unittest.main()
