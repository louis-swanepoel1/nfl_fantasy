"""research_out_now.py: cut classes, the registered frame, the Wilson interval and the derived-p rule.
Standard library, synthetic data; breaking any rule fails a test."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))

import research_out_now as R  # noqa: E402


class CutClasses(unittest.TestCase):
    def test_no_chance_between_cuts_is_one_class(self):
        cl = R.cut_classes([0.0, 0.25, 0.25, 0.72, 1.0], cuts=R.GRID)
        # under-sets: {0} for 0.1, 0.2; {0, .25} for 0.3..0.7; {0, .25, .72} for 0.8, 0.9
        self.assertEqual(cl[0.1], cl[0.2])
        self.assertEqual({cl[c] for c in (0.3, 0.4, 0.5, 0.6, 0.7)}, {0.5})
        self.assertEqual(cl[0.8], cl[0.9])
        self.assertEqual(cl[0.8], 0.8)        # a class is named by its lowest cut
        self.assertEqual(cl[0.1], 0.1)
        self.assertEqual(R.needed(cl), [0.1, 0.8])

    def test_control_names_its_class(self):
        cl = R.cut_classes([1.0], cuts=R.GRID)
        self.assertEqual(set(cl.values()), {0.5})
        self.assertEqual(R.needed(cl), [])

    def test_boundary_is_strictly_under(self):
        # out at cut c is chance < c: a chance of exactly 0.5 is not out at 0.5 but is at 0.6
        cl = R.cut_classes([0.5], cuts=R.GRID)
        self.assertEqual(cl[0.4], 0.5)
        self.assertEqual(cl[0.6], 0.6)
        self.assertEqual(R.needed(cl), [0.6])

    def test_edge_cuts_are_separate_from_the_grid(self):
        cl = R.cut_classes([0.07, 0.93])
        self.assertEqual(cl[0.05], 0.05)
        self.assertEqual(cl[0.95], 0.95)
        self.assertEqual(R.needed(cl, R.GRID), [])
        self.assertEqual(R.needed(cl), [0.05, 0.95])

    def test_effective_chance(self):
        self.assertEqual(R.effective(1.0, 0.2), 0.2)
        self.assertEqual(R.effective(0.3, 0.6), 0.3)
        self.assertEqual(R.effective(0.7, None), 0.7)


class Frame(unittest.TestCase):
    SH = {"AAA": {"a": (0.25, 0.0), "b": (0.04, 0.12), "c": (0.09, 0.09), "d": (0.3, 0.0), "q": (0.0, 0.2),
                  "e": (0.3, 0.0), "f": (0.3, 0.0)}}

    def e(self, g, pos="WR", status="Questionable", chance=0.5):
        return {"gsis": g, "team": "AAA", "pos": pos, "status": status, "chance": chance}

    def test_selection(self):
        got = R.frame_mates([
            self.e("a"),                                  # in: 25% of targets
            self.e("b", pos="RB"),                        # in: 12% of carries
            self.e("c"),                                  # out: under 10% of both
            self.e("d", status="Out", chance=0.2),        # out: a status that rules him out
            self.e("q", pos="QB"),                        # out: not RB/WR/TE
            self.e("e", chance=0.9),                      # out: [0.1, 0.9) excludes 0.9
            self.e("f", chance=0.1),                      # in: includes 0.1
            self.e("z"),                                  # out: no share on record
        ], self.SH)
        self.assertEqual([m["gsis"] for m in got], ["a", "b", "f"])
        self.assertEqual(got[0]["tgt"], 0.25)

    def test_low_edge_and_doubtful(self):
        got = R.frame_mates([self.e("a", chance=0.09), self.e("d", status="Doubtful", chance=0.12)], self.SH)
        self.assertEqual([m["gsis"] for m in got], ["d"])     # Doubtful is not a ruling-out status

    def test_bins(self):
        self.assertEqual(R.chance_bin(0.1), "0.1-0.2")
        self.assertEqual(R.chance_bin(0.3), "0.3-0.4")
        self.assertEqual(R.chance_bin(0.899), "0.8-0.9")


class Sure(unittest.TestCase):
    def test_wilson(self):
        lo, hi = R.wilson(0, 100)
        self.assertEqual(lo, 0.0)
        self.assertAlmostEqual(hi, 0.0370, places=3)
        lo, hi = R.wilson(5, 100)
        self.assertAlmostEqual(lo, 0.0215, places=3)
        self.assertAlmostEqual(hi, 0.1118, places=3)
        lo, hi = R.wilson(50, 100)
        self.assertAlmostEqual(lo + hi, 1.0, places=9)
        self.assertEqual(R.wilson(0, 0), (None, None))

    def recs(self, spec):
        return [{"p": p, "played": i < k} for p, n, k in spec for i in range(n)]

    def test_curve_is_cumulative(self):
        c = R.sure_curve(self.recs([(0.0, 400, 2), (0.01, 400, 4), (0.03, 400, 40)]))
        by = {x["p"]: x for x in c}
        self.assertEqual((by[0.0]["n"], by[0.0]["played"]), (400, 2))
        self.assertEqual(by[0.005]["n"], 400)                 # nothing served between 0 and 0.01
        self.assertEqual((by[0.01]["n"], by[0.01]["played"]), (800, 6))
        self.assertEqual((by[0.05]["n"], by[0.05]["played"]), (1200, 46))
        self.assertAlmostEqual(by[0.01]["share"], 0.0075)

    def test_derived_is_largest_passing(self):
        c = R.sure_curve(self.recs([(0.0, 400, 2), (0.01, 400, 4), (0.03, 400, 40)]))
        d = R.derive_p(c)
        self.assertEqual(d["derived"], 0.02)                  # 0.02 still holds 6 of 800; 0.03 holds 46 of 1200
        self.assertEqual(d["thin"], [])

    def test_thin_cells_never_derive(self):
        c = R.sure_curve(self.recs([(0.0, 299, 0), (0.05, 1000, 500)]))
        d = R.derive_p(c)
        self.assertIsNone(d["derived"])                       # the clean cells are under 300, the rest play
        self.assertEqual(d["thin"], [0.0, 0.001, 0.002, 0.005, 0.01, 0.02, 0.03])

    def test_share_over_one_percent_fails(self):
        c = R.sure_curve(self.recs([(0.0, 1000, 11)]))
        self.assertIsNone(R.derive_p(c)["derived"])
        c = R.sure_curve(self.recs([(0.0, 1000, 10)]))
        self.assertEqual(R.derive_p(c)["derived"], 0.10)


class Files(unittest.TestCase):
    def test_diff_rows(self):
        a = [{"season": 1, "week": 2, "pos": "WR", "gsis": "x", "name": "X", "v": 1.0},
             {"season": 1, "week": 2, "pos": "WR", "gsis": "y", "name": "Y", "v": 2.0}]
        b = [dict(a[0]), {**a[1], "v": 3.0}]
        d = R.diff_rows(a, b)
        self.assertFalse(d["full"])
        self.assertEqual([r["gsis"] for r in d["rows"]], ["y"])
        self.assertEqual(R.diff_rows(a, [dict(r) for r in a])["rows"], [])   # the control against itself: nothing
        self.assertTrue(R.diff_rows(a, b[:1])["full"])


if __name__ == "__main__":
    unittest.main()
