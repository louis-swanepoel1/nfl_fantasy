"""Offline checks of the pick-right re-check's row building (scripts/dev/pickright/rescore.py); numpy-free."""
import importlib.util
import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))      # protocol.pick_right imports pairwise
spec = importlib.util.spec_from_file_location("pickright_rescore", ROOT / "scripts" / "dev" / "pickright" / "rescore.py")
RS = importlib.util.module_from_spec(spec)
spec.loader.exec_module(RS)
NAN = float("nan")


class BuildRows(unittest.TestCase):
    def test_missing_numbers_drop_the_row_for_both(self):
        rows = RS.build_rows([2024] * 4, [1] * 4, ["QB"] * 4, ["g"] * 4, ["t1", "t2", "t3", "t4"],
                             [10.0, None, 8.0, 7.0], [5.0, 6.0, NAN, 4.0], [5.5, 6.5, 7.5, None])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["c"], 5.0)
        self.assertEqual(rows[0]["a"], 5.5)

    def test_keep_mask_and_types(self):
        rows = RS.build_rows([2023, 2023], [2, 2], ["RB", "RB"], [7, 7], ["x", "y"], [1, 2], [3, 4], [5, 6],
                             keep=[False, True])
        self.assertEqual(len(rows), 1)
        r = rows[0]
        self.assertEqual((r["season"], r["week"], r["pos"], r["g"], r["cl"]), (2023, 2, "RB", 7, "y"))
        self.assertEqual(RS._g(r), 7)
        self.assertEqual(RS._cl(r), (2023, "y"))


class Shared(unittest.TestCase):
    def _rows(self, arm_fn, seasons=range(2019, 2027)):
        rnd = random.Random(7)
        S, Wk, Pos, G, Cl, Y, C, A = [], [], [], [], [], [], [], []
        for s in seasons:
            for w in (1, 2, 3):
                for i in range(18):
                    c = rnd.gauss(10, 3)
                    S.append(s); Wk.append(w); Pos.append("WR"); G.append(s * 100 + w)
                    Cl.append(f"{s}-{w}-{i % 6}"); Y.append(c + rnd.gauss(0, 5)); C.append(c); A.append(arm_fn(c, rnd))
        return RS.build_rows(S, Wk, Pos, G, Cl, Y, C, A)

    def test_control_against_itself_scores_zero_and_pre_2021_is_pooled_only(self):
        P = RS.branch_protocol()
        out = RS.shared(P, self._rows(lambda c, r: c), boot=20)
        self.assertEqual(out["primary"]["pooled"]["gain"], 0)
        self.assertEqual(sorted(out["primary"]["seasons"]), [str(s) for s in range(2021, 2027)])
        self.assertIn("primary_wide_pooled_only", out)
        self.assertEqual(out["primary"]["control_hit"], out["primary"]["arm_hit"])

    def test_identical_pair_count_and_all_pairs_wider(self):
        P = RS.branch_protocol()
        out = RS.shared(P, self._rows(lambda c, r: 0.5 * c + r.gauss(0, 0.2), seasons=range(2021, 2027)), boot=20)
        self.assertNotIn("primary_wide_pooled_only", out)
        self.assertGreater(out["all_pairs"]["pairs"], out["primary"]["pairs"])
        n = sum(d["n"] for d in out["primary"]["seasons"].values())
        self.assertEqual(n, out["primary"]["pairs"])


if __name__ == "__main__":
    unittest.main()
