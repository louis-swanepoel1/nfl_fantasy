"""Offline tests for the rolling-origin protocol (scripts/protocol.py) and the
selection scripts built on it. Synthetic data, no network.
    python -m unittest tests.test_protocol -v
"""
import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import protocol as P  # noqa: E402

try:  # the harness is offline analysis (numpy); the rules are stdlib
    import numpy as np
    import calibrate as C  # noqa: E402
    import select_design as SD  # noqa: E402
    from test_calibrate import synth  # noqa: E402
except ImportError:
    np = C = SD = synth = None
NEEDS_NUMPY = unittest.skipIf(C is None, "numpy not installed")


def cmp(gain, se, mae=4.0, n=500):
    return {"gain": gain, "se": se, "z": gain / se if se else (0.0 if gain == 0 else None),
            "mae_a": mae, "mae_b": mae - gain, "n": n, "pct": gain / mae}


def seasons(**over):
    """Six seasons that clear the adoption rule; `over` replaces some."""
    base = {s: cmp(0.05, 0.02) for s in P.ADOPT_SEASONS}
    base.update({int(k[1:]): v for k, v in over.items()})
    return base


class Adoption(unittest.TestCase):
    def test_passes_when_every_condition_holds(self):
        v = P.adopt(seasons())
        self.assertTrue(v["adopt"], v["reasons"])
        self.assertEqual(v["wins_or_ties"], 6)

    def test_each_condition_matters(self):
        # 1. pooled gain within 2 SE (every season still a win or tie, current season ahead)
        noisy = {s: cmp(0.05, 0.15) for s in P.ADOPT_SEASONS}
        v = P.adopt(noisy)
        self.assertFalse(v["adopt"])
        self.assertEqual(len(v["reasons"]), 1)
        self.assertIn("SE", v["reasons"][0])
        # 2. clear but tiny: under 0.5% of the error
        tiny = {s: cmp(0.01, 0.002) for s in P.ADOPT_SEASONS}
        v = P.adopt(tiny)
        self.assertFalse(v["adopt"])
        self.assertEqual(len(v["reasons"]), 1)
        self.assertIn("0.5%", v["reasons"][0])
        # 3. a big pooled win carried by three seasons, clearly worse in the other three
        split = {s: cmp(0.25 if s in (2021, 2023, 2026) else -0.05, 0.01) for s in P.ADOPT_SEASONS}
        v = P.adopt(split)
        self.assertGreater(v["pooled"]["z"], P.SE_BAR)
        self.assertFalse(v["adopt"])
        self.assertEqual(v["wins_or_ties"], 3)
        self.assertEqual(len(v["reasons"]), 1)
        self.assertIn("3 of 6", v["reasons"][0])
        # 4. worse on the current season (a tie within 1 SE there, so only rule 3 fails)
        v = P.adopt(seasons(y2026=cmp(-0.01, 0.02)))
        self.assertFalse(v["adopt"])
        self.assertEqual(v["wins_or_ties"], 6)
        self.assertEqual(len(v["reasons"]), 1)
        self.assertIn("worse on 2026", v["reasons"][0])

    def test_a_tie_counts_but_a_clear_loss_does_not(self):
        self.assertTrue(P.wins_or_ties(cmp(-0.01, 0.02)))     # z -0.5
        self.assertFalse(P.wins_or_ties(cmp(-0.05, 0.02)))    # z -2.5
        strong = {s: cmp(0.15, 0.02) for s in P.ADOPT_SEASONS}
        lose = cmp(-0.05, 0.02)
        self.assertTrue(P.adopt({**strong, 2022: lose, 2024: lose})["adopt"])               # 4 of 6
        self.assertFalse(P.adopt({**strong, 2022: lose, 2023: lose, 2024: lose})["adopt"])  # 3 of 6

    def test_control_is_zero_and_never_adopted(self):
        v = P.adopt({s: cmp(0.0, 0.0) for s in P.ADOPT_SEASONS})
        self.assertEqual((v["pooled"]["gain"], v["pooled"]["se"], v["pooled"]["z"]), (0.0, 0.0, 0.0))
        self.assertFalse(v["adopt"])

    def test_pooling_weights(self):
        eq = P.season_weights([2021, 2022, 2023, 2024, 2025], 2026, "equal")
        self.assertAlmostEqual(sum(eq.values()), 1.0)
        self.assertEqual(len(set(round(x, 9) for x in eq.values())), 1)
        pol = P.season_weights([2021, 2022, 2023, 2024, 2025], 2026, "policy")
        self.assertAlmostEqual(sum(pol.values()), 1.0)
        self.assertAlmostEqual(pol[2024] / pol[2025], P.POLICY_DECAY)
        self.assertEqual(P.POOLING, "equal")

    def test_pooled_se_combines_independent_seasons(self):
        p = P.pooled({2021: cmp(0.1, 0.03), 2022: cmp(0.3, 0.04)})
        self.assertAlmostEqual(p["gain"], 0.2)
        self.assertAlmostEqual(p["se"], 0.5 * (0.03 ** 2 + 0.04 ** 2) ** 0.5, places=4)


class Selection(unittest.TestCase):
    def test_selection_seasons_are_strictly_earlier(self):
        for Y in range(2021, 2027):
            sel = P.selection_seasons(Y)
            self.assertTrue(sel)
            self.assertTrue(all(s < Y for s in sel))
        self.assertEqual(P.selection_seasons(2021), [2020])           # the warm-up, only for 2021
        self.assertEqual(P.selection_seasons(2026), [2021, 2022, 2023, 2024, 2025])

    def table(self):
        """`own` is best pooled thanks to one huge season, but beaten in 3 of 5."""
        ss = [2021, 2022, 2023, 2024, 2025]
        mae = {"all": {s: 5.0 for s in ss}, "own": {2021: 3.0, 2022: 5.1, 2023: 5.1, 2024: 5.1, 2025: 5.0},
               "raw_sleeper": {s: 4.0 for s in ss}}
        beats = {}
        for a in mae:
            for b in mae:
                if a != b:
                    beats[(a, b)] = {s: cmp(mae[a][s] - mae[b][s], 0.03) for s in ss}
        return mae, beats, ss

    def test_not_beaten_in_a_majority(self):
        mae, beats, ss = self.table()
        r = P.choose(mae, beats, ss, ["all", "own"], 2026)
        self.assertLess(r["pooled"]["own"], r["pooled"]["all"])
        self.assertEqual(r["beaten"]["own"], 3)
        self.assertEqual(r["choice"], "all")
        mae["own"][2023] = 4.9                     # now beaten in only 2 of 5: lowest pooled wins
        beats[("own", "all")][2023] = cmp(-0.1, 0.03)
        beats[("all", "own")][2023] = cmp(0.1, 0.03)
        self.assertEqual(P.choose(mae, beats, ss, ["all", "own"], 2026)["choice"], "own")

    def test_sleeper_only_designs_are_never_chosen(self):
        mae, beats, ss = self.table()
        r = P.choose(mae, beats, ss, ["raw_sleeper", "all", "own"], 2026)
        self.assertNotIn(r["choice"], P.SLEEPER_ONLY)
        self.assertNotIn("raw_sleeper", r["pooled"])
        if SD is not None:
            self.assertFalse(set(SD.CANDIDATES) & P.SLEEPER_ONLY)

    def test_selection_ignores_the_target_season(self):
        mae, beats, ss = self.table()
        a = P.choose(mae, beats, P.selection_seasons(2024, ss), ["all", "own"], 2024)
        for d in ("all", "own"):
            mae[d][2024] = 0.0 if d == "own" else 99.0
            mae[d][2025] = 0.0 if d == "own" else 99.0
        b = P.choose(mae, beats, P.selection_seasons(2024, ss), ["all", "own"], 2024)
        self.assertEqual(a, b)

    def test_keep_factor(self):
        ss = [2021, 2022, 2023]
        self.assertTrue(P.keep_factor({2021: 0.01, 2022: 0.004, 2023: -0.001}, ss)["keep"])
        self.assertFalse(P.keep_factor({2021: 0.001, 2022: 0.001, 2023: 0.001}, ss)["keep"])   # under TOL
        self.assertFalse(P.keep_factor({2021: 0.03, 2022: -0.001, 2023: -0.001}, ss)["keep"])  # hurts in 2 of 3
        self.assertFalse(P.keep_factor({}, ss)["keep"])


@NEEDS_NUMPY
class Harness(unittest.TestCase):
    """End to end on synthetic rows: rolling choices are made without the target season."""

    @classmethod
    def setUpClass(cls):
        cls.rows = synth(seasons=(2020, 2021, 2022, 2023), weeks=range(2, 9), per_week=72)

    def tables(self, rows, seasons=(2020, 2021, 2022, 2023)):
        D = C.Data(rows)
        designs = ["all", "own", "raw_sleeper", "sleeper"]
        preds = C.walk_seasons(D, {d: C.design_fn(d) for d in designs}, seasons)
        return D, C.design_tables(D, preds, list(seasons), designs)

    def test_rolling_choice_never_reads_the_target_season(self):
        _, tab = self.tables(self.rows)
        later = copy.deepcopy(self.rows)
        for r in later:   # 2023 turned upside down: Sleeper's number becomes the truth
            if r["season"] == 2023 and r.get("actual") is not None:
                r["actual"] = r["sleeper"]
        _, tab2 = self.tables(later)
        for p in ("RB", "WR", "QB"):
            sel = P.selection_seasons(2023, tab[p]["n"])
            self.assertNotIn(2023, sel)
            a = P.choose(tab[p]["mae"], tab[p]["beats"], sel, SD.CANDIDATES, 2023)
            b = P.choose(tab2[p]["mae"], tab2[p]["beats"], sel, SD.CANDIDATES, 2023)
            self.assertEqual(a["choice"], b["choice"])
            self.assertEqual(a["pooled"], b["pooled"])
            # ... and the 2023 scores did change, so the test can see a leak.
            self.assertNotEqual(tab[p]["mae"]["own"][2023], tab2[p]["mae"]["own"][2023])

    def test_sleeper_truth_still_never_picks_a_sleeper_only_design(self):
        rows = copy.deepcopy(self.rows)
        for r in rows:
            if r.get("actual") is not None:
                r["actual"] = r["sleeper"]
        _, tab = self.tables(rows)
        for p in ("RB", "WR", "TE", "QB"):
            self.assertLess(tab[p]["mae"]["raw_sleeper"][2022], tab[p]["mae"]["own"][2022])
            r = P.choose(tab[p]["mae"], tab[p]["beats"], [2021, 2022], SD.CANDIDATES, 2023)
            self.assertNotIn(r["choice"], P.SLEEPER_ONLY)

    def test_factor_selection_for_Y_uses_earlier_seasons_only(self):
        res = {2021: {"skill.sig": {"helps_by": 0.05}}, 2022: {"skill.sig": {"helps_by": 0.04}},
               2023: {"skill.sig": {"helps_by": -9.0}}}
        self.assertTrue(C.helped_for(res, 2023)["skill.sig"]["keep"])
        res[2022]["skill.sig"]["helps_by"] = -1.0
        self.assertFalse(C.helped_for(res, 2023)["skill.sig"]["keep"])
        self.assertTrue(C.helped_for(res, 2022)["skill.sig"]["keep"])     # 2022 itself is never read for 2022

    def test_identical_predictions_compare_to_exactly_zero(self):
        D, _ = self.tables(self.rows, seasons=(2022,))
        a = C.walk_seasons(D, {"m": C.design_fn("all")}, [2022])["m"]
        d = C.compare(D, a, a.copy(), D.graded & ~np.isnan(a))
        self.assertEqual((d["gain"], d["se"], d["z"]), (0.0, 0.0, 0.0))


if __name__ == "__main__":
    unittest.main()
