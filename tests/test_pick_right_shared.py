"""Offline: the one shared pick-right scorer, protocol.pick_right (owner, 29 Dec 2026: "One version + re-check
(Recommended)"): close pairs set once from the CONTROL's numbers, every arm scored on that identical set.
    python -m unittest tests.test_pick_right_shared -v
"""
import random
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import pairwise as PW  # noqa: E402
import protocol as P  # noqa: E402

TEAMS = [f"T{i}" for i in range(16)]


def frame(seed=7, seasons=(2021, 2022, 2023, 2024, 2025, 2026), weeks=4, per_team=3, shrink=0.5, noise=0.2):
    """Job 7's mechanism: arm "a" squeezes today's numbers together (0.5 x control plus a little noise), so its
    own 3-point band admits pairs up to ~6 points apart in today's numbers: easier calls."""
    rng = random.Random(seed)
    rows = []
    for s in seasons:
        for w in range(1, weeks + 1):
            for t in TEAMS:
                for _ in range(per_team):
                    mu = max(0.0, rng.gauss(9, 5))
                    rows.append({"season": s, "week": w, "pos": "WR", "team": t,
                                 "pts": round(max(0.0, rng.gauss(mu, 6)), 1), "c": round(mu, 2),
                                 "a": round(shrink * mu + rng.gauss(0, noise), 2), "same": round(mu, 2)})
    return rows


def own_set(rows, field, close=PW.CLOSE):
    """The old reading: pairwise.hit_rate called once per arm, so each arm's own numbers choose its close pairs."""
    return PW.hit_rate([((r["season"], r["week"], r["pos"]), r[field], r["pts"]) for r in rows],
                       close=float("inf") if close is None else close)


class SharedPickRight(unittest.TestCase):
    def assert_shared(self, res, rows, close=PW.CLOSE):
        """The guard: one pair set for every arm, the count the CONTROL's numbers give."""
        want = own_set(rows, "c", close)["close_pairs" if close is not None else "pairs"]
        self.assertEqual(res["pairs"], want)
        for a, d in res["arms"].items():
            self.assertEqual(d["pairs"], want, a)
            self.assertEqual(sum(x["n"] for x in d["seasons"].values()), want, a)

    # (a) per-arm close sets show a gain; the shared set shows none
    def test_a_per_arm_sets_overstate_shared_set_does_not(self):
        rows = frame()
        own_c, own_a = own_set(rows, "c"), own_set(rows, "a")
        self.assertGreater(own_a["close_hit"], own_c["close_hit"])          # the old, overstated reading
        self.assertGreater(own_a["close_pairs"], own_c["close_pairs"])      # easy pairs crowd into its own set
        res = P.pick_right(rows, "c", ["a"])
        self.assert_shared(res, rows)
        p = res["arms"]["a"]["pooled"]
        self.assertTrue(p["gain"] <= 0 or abs(p["z"]) < 1, p)
        self.assertAlmostEqual(res["control_hit"], own_c["close_hit"], places=12)

    # (b) mutation guard: pairs built from each arm's own numbers must fail the shared-set check
    def test_b_pair_count_identical_and_from_control(self):
        rows = frame(seed=3)
        res = P.pick_right(rows, "c", ["a", "same"])
        self.assert_shared(res, rows)

    def test_b_mutation_arm_pairs_is_caught(self):
        rows = frame(seed=3)
        orig = P._pairs

        def broken(rs, field, close):        # the bug: the arm's numbers choose the close pairs
            return [(i, j) for i, j in orig(rs, "a0", close) if rs[i]["c"] != rs[j]["c"]]

        with mock.patch.object(P, "_pairs", broken):
            res = P.pick_right(rows, "c", ["a"])
        with self.assertRaises(AssertionError):
            self.assert_shared(res, rows)

    # (c) the no-change control scores exactly 0
    def test_c_identical_arm_scores_zero(self):
        rows = frame(seed=5)
        res = P.pick_right(rows, "c", ["same"])
        for d in res["arms"]["same"]["seasons"].values():
            self.assertEqual(d["gain"], 0.0)
            self.assertIn(d["se"], (0.0, None))
            self.assertIn(d["z"], (0.0, None))
            self.assertEqual(d["hit_a"], d["hit_b"])
        self.assertEqual(res["arms"]["same"]["pooled"]["gain"], 0.0)
        self.assertIn(res["arms"]["same"]["pooled"]["z"], (0.0, None))
        r0 = P.pick_right(rows, "c", ["same"], boot=0)
        self.assertIsNone(r0["arms"]["same"]["seasons"][2021]["se"])

    # (d) order, determinism, identical rows, verdict, no band
    def test_d_order_invariant_and_deterministic(self):
        rows = frame(seed=11, seasons=(2025, 2026))
        a = P.pick_right(rows, "c", ["a"], boot=50)
        sh = list(rows)
        random.Random(1).shuffle(sh)
        self.assertEqual(P.pick_right(sh, "c", ["a"], boot=50), a)
        self.assertEqual(P.pick_right(rows, "c", ["a"], boot=50), a)
        self.assertNotEqual(P.pick_right(rows, "c", ["a"], boot=50, seed=1)["arms"]["a"]["seasons"][2025]["se"],
                            a["arms"]["a"]["seasons"][2025]["se"])

    def test_d_missing_any_number_drops_the_row_for_every_arm(self):
        rows = frame(seed=13, seasons=(2026,))
        holed = [dict(r) for r in rows]
        for r in holed[::7]:
            r["a"] = None
        kept = [r for r in holed if r["a"] is not None]
        res = P.pick_right(holed, "c", ["a", "same"])
        self.assertEqual(res, P.pick_right(kept, "c", ["a", "same"]))
        self.assert_shared(res, kept)
        self.assertEqual(res["arms"]["same"]["seasons"][2026]["gain"], 0.0)   # "same" lost the rows too

    def test_d_feeds_verdict_and_by_none(self):
        rows = frame(seed=17)
        res = P.pick_right(rows, "c", ["a"])
        v = P.verdict(res["arms"]["a"]["seasons"])
        self.assertIn(v["verdict"], ("adopt", "adopt with guard", "not adopted"))
        one = P.pick_right(rows, "c", ["a"], by=None)
        self.assertEqual(list(one["arms"]["a"]["seasons"]), ["all"])
        self.assertEqual(one["pairs"], res["pairs"])

    def test_d_close_none_is_all_pairs(self):
        rows = frame(seed=19, seasons=(2026,), weeks=2)
        res = P.pick_right(rows, "c", ["a"], close=None)
        self.assert_shared(res, rows, close=None)
        self.assertAlmostEqual(res["control_hit"], own_set(rows, "c")["hit"], places=12)

    def test_d_group_and_cluster_override(self):
        rows = frame(seed=23, seasons=(2026,), weeks=2)
        for i, r in enumerate(rows):
            r["pos"] = "RB" if i % 2 else "WR"
        flex = P.pick_right(rows, "c", ["a"], group=lambda r: (r["season"], r["week"]))
        split = P.pick_right(rows, "c", ["a"])
        self.assertGreater(flex["pairs"], split["pairs"])            # one FLEX pool: pairs across positions
        game = P.pick_right([dict(r, team=None, game=r["team"]) for r in rows], "c", ["a"])
        self.assertEqual(game["pairs"], split["pairs"])

    # (e) hand-computed
    def test_e_hand_case(self):
        rows = [
            {"season": 2021, "week": 1, "pos": "QB", "team": "A", "pts": 12, "c": 10, "a": 10, "b": 10},
            {"season": 2021, "week": 1, "pos": "QB", "team": "B", "pts": 5, "c": 8, "a": 11, "b": 10},
            {"season": 2021, "week": 1, "pos": "QB", "team": "C", "pts": 9, "c": 4, "a": 4, "b": 4},
            {"season": 2021, "week": 2, "pos": "QB", "team": "A", "pts": 1, "c": 20, "a": 20, "b": 20},
            {"season": 2021, "week": 2, "pos": "QB", "team": "B", "pts": 20, "c": 18, "a": 21, "b": 21},
            {"season": 2021, "week": 2, "pos": "QB", "team": "C", "pts": 20, "c": 17.5, "a": 1, "b": 17.5},
        ]
        # control close pairs: w1 10v8 (hit 1); w2 20v18 (0), 20v17.5 (0), 18v17.5 (pts tie: 0.5) -> 1.5/4
        # a: 10v11 -> 11 scored 5: 0; 20v21 -> 1; 20v1 -> 0; 21v1 -> tie 0.5            -> 1.5/4, gain 0
        # b: 10v10 equal -> 0.5; 20v21 -> 1; 20v17.5 -> 0; 21v17.5 -> 0.5               -> 2.0/4, gain +0.125
        res = P.pick_right(rows, "c", ["a", "b"], boot=0)
        self.assertEqual(res["pairs"], 4)
        self.assertEqual(res["control_hit"], 0.375)
        sa, sb = res["arms"]["a"]["seasons"][2021], res["arms"]["b"]["seasons"][2021]
        self.assertEqual((sa["n"], sa["hit_a"], sa["hit_b"], sa["gain"]), (4, 0.375, 0.375, 0.0))
        self.assertEqual((sb["n"], sb["hit_b"], sb["gain"], sb["mae_b"]), (4, 0.5, 0.125, 0.5))
        self.assertIsNone(sb["se"])
        self.assertEqual(P.pick_right(rows, "c", ["a"], close=None, boot=0)["pairs"], 6)   # 3 pairs a week

    def test_e_bootstrap_se_positive_on_a_real_difference(self):
        rows = frame(seed=29, noise=3.0, shrink=1.0)
        d = P.pick_right(rows, "c", ["a"])["arms"]["a"]["seasons"][2023]
        self.assertGreater(d["se"], 0)
        self.assertIsNotNone(d["z"])


if __name__ == "__main__":
    unittest.main()
