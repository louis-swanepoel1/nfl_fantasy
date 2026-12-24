"""The two WR fit switches of reports/research_wr_fit_tests.md, both OFF: blend_model.STARTER_W_POS (starters'
rows weighted in the median-regression fit) and own_model.WR_NO_RZ (the Base WR model without rz and gl).
Off changes nothing (feature lists, tags, exports); on does what it says. Standard library, except the last class
(the training fit's weights), which needs numpy."""
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "scripts" / "dev" / "bakeoff")]
import blend_model as BM  # noqa: E402
import own_model as OM  # noqa: E402

try:
    import numpy as np
except ImportError:          # the deploy gate has no numpy
    np = None


class NoRz(unittest.TestCase):
    def test_off_changes_nothing(self):
        self.assertIs(OM.WR_NO_RZ, False)
        self.assertEqual(OM.no_rz_features(OM.FEATURES), OM.FEATURES)
        for pos in ("RB", "WR", "TE"):
            self.assertIn("rz", OM.FEATURES[pos])
            self.assertIn("gl", OM.FEATURES[pos])

    def test_on_drops_wr_only(self):
        on = OM.no_rz_features(OM.FEATURES, on=True)
        self.assertEqual(on["WR"], [n for n in OM.FEATURES["WR"] if n not in ("rz", "gl")])
        self.assertEqual(len(on["WR"]), len(OM.FEATURES["WR"]) - 2)
        for pos in OM.FEATURES:
            if pos != "WR":
                self.assertEqual(on[pos], OM.FEATURES[pos])
        self.assertEqual(OM.no_rz_features(on, on=True), on)          # nothing more to drop
        self.assertEqual(list(OM.FEATURES["WR"]).count("rz"), 1)      # the input list itself is untouched


class StarterSwitch(unittest.TestCase):
    def test_off_changes_nothing(self):
        self.assertEqual(BM.STARTER_W_POS, ())
        for pos in ("RB", "WR", "TE"):
            self.assertIsNone(BM.starter_w(pos))
            tag = BM.input_tag(pos)
            self.assertNotIn("starter_w", tag)
            self.assertIsNone(BM.wf_input_problem({"inputs": tag, "weeks": {"2026|15": {"inputs": tag}}}, pos))
            l2 = {"fit": {"params": {"lam": 1.0, "penalty": BM.l2_penalty_of(pos)}}}
            self.assertIsNone(BM.export_penalty_problem(pos, l2))

    def test_on_is_tagged_and_the_other_design_refused(self):
        off = BM.input_tag("WR")
        l2_off = {"fit": {"params": {"penalty": BM.l2_penalty_of("WR")}}}
        with mock.patch.object(BM, "STARTER_W_POS", ("WR",)):
            self.assertEqual(BM.starter_w("WR"), [24, BM.STARTER_W])
            self.assertIsNone(BM.starter_w("RB"))
            on = BM.input_tag("WR")
            self.assertEqual(on["starter_w"], [24, BM.STARTER_W])
            self.assertEqual({k: v for k, v in on.items() if k != "starter_w"}, off)
            self.assertIsNone(BM.wf_input_problem({"inputs": on, "weeks": {"2026|15": {"inputs": on}}}, "WR"))
            self.assertIn("starter weights", BM.wf_input_problem({"inputs": off, "weeks": {}}, "WR"))
            self.assertIn("starter weights",
                          BM.wf_input_problem({"inputs": on, "weeks": {"2026|15": {"inputs": off}}}, "WR"))
            self.assertIn("starter weights", BM.export_penalty_problem("WR", l2_off))
            l2_on = {"fit": {"params": {"penalty": BM.l2_penalty_of("WR"), "starter_w": [24, BM.STARTER_W]}}}
            self.assertIsNone(BM.export_penalty_problem("WR", l2_on))
            self.assertEqual(BM.input_tag("RB"), BM.input_tag("RB"))
            self.assertNotIn("starter_w", BM.input_tag("RB"))
        # a file or export fitted with the weights is refused once the switch is off again
        self.assertIn("starter weights", BM.wf_input_problem({"inputs": on, "weeks": {}}, "WR"))
        self.assertIn("starter weights", BM.export_penalty_problem("WR", l2_on))

    def test_starter_flags(self):
        season = [2026] * 5 + [2026] * 3
        week = [3] * 5 + [4] * 3
        pid = ["e", "d", "c", "b", "a", "x", "y", "z"]
        num = [10.0, 12.0, 12.0, None, float("nan"), 1.0, 2.0, 3.0]
        f = BM.starter_flags(season, week, pid, num, 2)
        self.assertEqual(f, [False, True, True, False, False, False, True, True])
        # a tie at the cut falls to the lower pid, whatever the row order
        f1 = BM.starter_flags([2026] * 3, [1] * 3, ["b", "a", "c"], [5.0, 5.0, 5.0], 1)
        f2 = BM.starter_flags([2026] * 3, [1] * 3, ["c", "b", "a"], [5.0, 5.0, 5.0], 1)
        self.assertEqual(f1, [False, True, False])
        self.assertEqual(f2, [False, False, True])
        self.assertEqual(BM.starter_flags([2026], [1], ["a"], [None], 24), [False])


@unittest.skipIf(np is None, "numpy not installed")
class FitWeights(unittest.TestCase):
    def setUp(self):
        import variants as VS
        self.VS = VS
        n = 60

        class M:
            pass
        m = M()
        m.pos, m.n = "WR", n
        m.season = np.full(n, 2025)
        m.week = np.repeat(np.arange(1, 4), 20)
        m.pid = np.array([f"p{i:02d}" for i in range(n)])
        m.champ = np.tile(np.arange(20, 0, -1.0), 3)           # the first rows of each week rank highest
        rng = np.random.default_rng(0)
        m.X = rng.normal(size=(n, 3)).astype(np.float32)
        m.y = rng.normal(size=n)
        self.M = m

    def lad(self, code="L2"):
        v = object.__new__(self.VS.Lad)
        v.cols, v.name, v.code = None, "t", code
        return v

    def test_off_no_weights(self):
        self.assertIsNone(self.lad().row_weights(self.M))

    def test_on_starters_weigh_double_in_l2_only(self):
        tr = np.ones(self.M.n, bool)
        off = self.lad().prep(self.M, tr, tr, 2026)[4]
        with mock.patch.object(BM, "STARTER_W_POS", ("WR",)), mock.patch.object(BM, "STARTER_TOP", 5):
            rw = self.lad().row_weights(self.M)
            self.assertEqual(rw.tolist(), ([BM.STARTER_W] * 5 + [1.0] * 15) * 3)
            self.assertIsNone(self.lad("A5").row_weights(self.M))
            on = self.lad().prep(self.M, tr, tr, 2026)[4]
            ratio = on / off
            self.assertAlmostEqual(float(ratio[0] / ratio[5]), BM.STARTER_W, places=9)
            self.assertAlmostEqual(float(ratio[5] / ratio[19]), 1.0, places=9)
            self.M.pos = "TE"
            self.assertIsNone(self.lad().row_weights(self.M))
        self.M.pos = "WR"
        again = self.lad().prep(self.M, tr, tr, 2026)[4]
        self.assertEqual(again.tolist(), off.tolist())


if __name__ == "__main__":
    unittest.main()
