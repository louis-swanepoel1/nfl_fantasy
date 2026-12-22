"""Offline: the pairwise hit rate (scripts/pairwise.py)."""
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import pairwise as PW  # noqa: E402


class PairwiseTest(unittest.TestCase):
    def test_hit(self):
        self.assertEqual(PW.hit(10, 8, 12, 5), 1.0)
        self.assertEqual(PW.hit(8, 10, 12, 5), 0.0)
        self.assertEqual(PW.hit(10, 8, 7, 7), 0.5)
        self.assertIsNone(PW.hit(9, 9, 12, 5))            # equal numbers: no call was made

    def test_rate_counts_pairs_within_a_group_only(self):
        rows = [("w1", 10, 12), ("w1", 8, 5), ("w1", 4, 9), ("w2", 20, 1), ("w2", 1, 20)]
        r = PW.hit_rate(rows)
        self.assertEqual(r["pairs"], 4)                    # 3 in w1, 1 in w2, none across weeks
        self.assertAlmostEqual(r["hit"], 2 / 4)            # 10>8 right, 10>4 right, 8>4 wrong, 20>1 wrong
        self.assertEqual(r["close_pairs"], 1)              # only 10 v 8 is within 3
        self.assertEqual(r["close_hit"], 1.0)

    def test_perfect_and_reversed(self):
        rows = [("g", i, i) for i in range(6)]
        self.assertEqual(PW.hit_rate(rows)["hit"], 1.0)
        self.assertEqual(PW.hit_rate([("g", i, -i) for i in range(6)])["hit"], 0.0)

    def test_benchmark_on_the_same_pairs(self):
        rows = [("g", 10, 12, 3), ("g", 8, 5, 9), ("g", 7, 1, 9)]
        r = PW.hit_rate(rows, other=True)
        self.assertEqual(r["pairs"], 2)                    # the pair the benchmark numbers equal is left out
        self.assertEqual(r["hit"], 1.0)
        self.assertEqual(r["other_hit"], 0.0)

    def test_missing_numbers_are_skipped_and_empty_is_none(self):
        self.assertIsNone(PW.hit_rate([("g", None, 3), ("g", 4, None)])["hit"])
        self.assertEqual(PW.hit_rate([("g", 5, 3), ("g", None, 9), ("g", 4, 1)])["pairs"], 1)

    def test_same_answer_in_any_order(self):
        rng = random.Random(3)
        rows = [(f"w{rng.randint(1, 4)}", rng.randint(0, 20), rng.randint(0, 30), rng.randint(0, 20)) for _ in range(80)]
        a = PW.hit_rate(rows, other=True)
        rng.shuffle(rows)
        self.assertEqual(a, PW.hit_rate(rows, other=True))


if __name__ == "__main__":
    unittest.main()
