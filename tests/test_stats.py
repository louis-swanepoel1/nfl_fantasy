"""Offline tests for scripts/stats.py: paired, clustered comparisons and the
season scorecard. No network.
    python -m unittest tests.test_stats -v
"""
import math
import random
import statistics
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import stats as ST  # noqa: E402


class ClusterKey(unittest.TestCase):
    def test_both_teams_share_one_game_key(self):
        self.assertEqual(ST.game_cluster(2026, 10, "PIT", "LAC"), ST.game_cluster(2026, 10, "LAC", "PIT"))
        self.assertNotEqual(ST.game_cluster(2026, 10, "PIT", "LAC"), ST.game_cluster(2026, 11, "PIT", "LAC"))
        self.assertEqual(ST.game_cluster(2026, 10, "PIT", "LAC"), "2026-10-LAC-PIT")


class PairedDiff(unittest.TestCase):
    def test_known_answer_without_clusters(self):
        # |a| - |b| = 1, 2, 3, 4, 5, 6: mean 3.5, SE = sd / sqrt(n).
        a = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0]
        b = [0.0] * 6
        d = ST.paired_diff(a, b)
        self.assertAlmostEqual(d["mean"], 3.5)
        self.assertAlmostEqual(d["se"], statistics.stdev(a) / math.sqrt(6))
        self.assertAlmostEqual(d["z"], 3.5 / d["se"])
        self.assertEqual((d["n"], d["n_clusters"]), (6, 6))

    def test_known_answer_with_clusters(self):
        # Two rows per cluster; cluster sums of deviations: -3, -1, 1, 3, 0 (mean 2.5).
        diffs = [1, 1, 2, 2, 3, 3, 4, 4, 2.5, 2.5]
        cl = ["a", "a", "b", "b", "c", "c", "d", "d", "e", "e"]
        d = ST.paired_diff(diffs, [0.0] * 10, cl)
        G, n = 5, 10
        want = math.sqrt(G / (G - 1) * (9 + 1 + 1 + 9 + 0)) / n
        self.assertAlmostEqual(d["mean"], 2.5)
        self.assertAlmostEqual(d["se"], want)
        self.assertEqual(d["n_clusters"], 5)

    def test_signed_errors_use_absolute_and_squared_loss(self):
        a, b = [-3.0, 2.0], [1.0, -1.0]
        self.assertAlmostEqual(ST.paired_diff(a, b)["mean"], ((3 - 1) + (2 - 1)) / 2)
        self.assertAlmostEqual(ST.paired_diff(a, b, squared=True)["mean"], ((9 - 1) + (4 - 1)) / 2)

    def test_clustered_se_beats_naive_when_rows_move_together(self):
        rng = random.Random(7)
        a, b, cl = [], [], []
        for g in range(40):
            # A shootout: model A misses every player in this game by a similar extra amount.
            shock = rng.gauss(0, 2)
            for i in range(6):
                base = 20 + rng.gauss(0, 1)
                a.append(base + 0.2 + shock + rng.gauss(0, 0.5))
                b.append(base)
                cl.append(g)
        naive = ST.paired_diff(a, b)
        clustered = ST.paired_diff(a, b, cl)
        self.assertAlmostEqual(naive["mean"], clustered["mean"])
        self.assertGreater(clustered["se"], naive["se"])
        self.assertEqual(clustered["n_clusters"], 40)

    def test_control_is_exactly_zero(self):
        e = [1.5, -2.0, 0.3, 7.1, -0.4]
        d = ST.paired_diff(e, list(e), ["g1", "g1", "g2", "g3", "g3"])
        self.assertEqual((d["mean"], d["se"], d["z"]), (0.0, 0.0, 0.0))

    def test_tiny_cluster_counts_give_no_se(self):
        d = ST.paired_diff([3.0, 1.0, 2.0, 5.0], [0.0] * 4, ["g1", "g1", "g2", "g2"])
        self.assertEqual(d["n_clusters"], 2)
        self.assertIsNone(d["se"])
        self.assertIsNone(d["z"])
        empty = ST.paired_diff([], [], [])
        self.assertEqual((empty["n"], empty["mean"], empty["se"]), (0, 0.0, None))

    def test_misaligned_inputs_are_refused(self):
        with self.assertRaises(ValueError):
            ST.paired_diff([1.0], [1.0, 2.0])


def card_rows(bias=0.0, weeks=6, per_week=60, noise=4.0, p10=None, p90=None, p_play=None, seed=3):
    """Synthetic graded rows: WR projections off by `bias`, 30 games a week."""
    rng = random.Random(seed)
    out = []
    for w in range(2, 2 + weeks):
        for i in range(per_week):
            proj = 10.0
            played = True
            pp = 1.0
            if p_play:
                pp = p_play(i)
                played = rng.random() < pp
            actual = max(0.0, proj + bias + rng.gauss(0, noise)) if played else 0.0
            r = {"season": 2026, "week": w, "pos": "WR", "projection": proj * (pp if p_play else 1.0),
                 "actual": actual, "played": played, "p_play": pp, "cluster": f"2026-{w}-{i // 2}"}
            if p10 is not None:
                r["p10"], r["p90"] = proj - p10, proj + p90
            out.append(r)
    return out


class Scorecard(unittest.TestCase):
    def test_quiet_when_calibrated(self):
        c = ST.scorecard(card_rows(bias=0.0, p10=5.13, p90=5.13))
        self.assertEqual(c["weeks_graded"], 6)
        self.assertEqual(c["warnings"], [])
        wr = c["positions"]["WR"]
        self.assertLess(abs(wr["bias"]), 2 * wr["bias_se"])
        self.assertIn("below_p10", wr)
        self.assertEqual(c["overall"]["n"], 360)

    def test_bias_warning_fires_with_message_and_fix(self):
        c = ST.scorecard(card_rows(bias=3.0))
        kinds = {(w["pos"], w["kind"]) for w in c["warnings"]}
        self.assertIn(("WR", "bias"), kinds)
        w = next(x for x in c["warnings"] if x["pos"] == "WR")
        self.assertIn("more than projected", w["message"])
        self.assertIn("run low", w["message"])
        self.assertTrue(w["revisit"].startswith("Revisit"))

    def test_no_warnings_before_three_graded_weeks(self):
        c = ST.scorecard(card_rows(bias=3.0, weeks=2))
        self.assertEqual(c["weeks_graded"], 2)
        self.assertEqual(c["warnings"], [])
        self.assertGreater(c["positions"]["WR"]["bias_z"], 2)  # the gap is there; it just isn't called yet

    def test_ranges_too_narrow_trigger_a_coverage_warning(self):
        c = ST.scorecard(card_rows(p10=1.0, p90=1.0))
        kinds = {w["kind"] for w in c["warnings"] if w["pos"] == "WR"}
        self.assertTrue({"below_p10", "above_p90"} <= kinds)
        self.assertGreater(c["positions"]["WR"]["below_p10"]["share"], 0.2)

    def test_brier_against_everyone_plays(self):
        good = ST.scorecard(card_rows(p_play=lambda i: 0.3 if i % 5 == 0 else 1.0))
        b = good["positions"]["WR"]["brier"]
        self.assertLess(b["model"], b["everyone_plays"])
        self.assertGreater(b["gain"], 0)
        self.assertFalse(any(w["kind"] == "brier" for w in good["warnings"]))
        # Probabilities that are confidently wrong: worse than assuming everyone plays.
        rows = card_rows()
        for i, r in enumerate(rows):
            r["p_play"] = 0.1 if i % 3 == 0 else 1.0
        bad = ST.scorecard(rows)
        self.assertTrue(any(w["kind"] == "brier" for w in bad["warnings"]))

    def test_rows_without_projection_are_not_graded(self):
        rows = card_rows(weeks=3)
        rows.append({"week": 9, "pos": "WR", "projection": None, "actual": 5.0, "played": True})
        self.assertEqual(ST.scorecard(rows)["weeks_graded"], 3)


if __name__ == "__main__":
    unittest.main()


class MedianScorecard(unittest.TestCase):
    def test_median_positions_check_the_share_under_not_the_mean(self):
        """A median projection runs below the mean by design: no bias warning, but a
        warning when far more (or fewer) than half score under it."""
        import random
        rnd = random.Random(3)
        rows = []
        for w in range(1, 7):
            for g in range(20):
                for k in range(3):
                    actual = rnd.expovariate(1 / 10)           # skewed: mean 10, median ~6.9
                    rows.append({"pos": "WR", "week": w, "projection": 6.93, "actual": actual, "played": True,
                                 "cluster": f"{w}-{g}"})
        plain = ST.scorecard(rows)
        self.assertTrue(any(x["kind"] == "bias" for x in plain["warnings"]))
        med = ST.scorecard(rows, median_pos=("WR",))
        self.assertFalse(any(x["kind"] in ("bias", "median") for x in med["warnings"] if x["pos"] == "WR"))
        low = [dict(r, projection=12.0) for r in rows]   # well above the median: most score under
        self.assertTrue(any(x["kind"] == "median" for x in ST.scorecard(low, median_pos=("WR",))["warnings"]))
