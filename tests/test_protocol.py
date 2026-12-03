"""Offline tests for the rolling-origin protocol (scripts/protocol.py) and the
selection scripts built on it. Synthetic data, no network.
    python -m unittest tests.test_protocol -v
"""
import copy
import json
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

    # --- the whole rule (protocol.verdict): 2-SE, small win, sound; watch; booking; keep or remove ---
    @staticmethod
    def flat(gain, se, mae=4.0, **over):
        return seasons(**{**{f"y{s}": cmp(gain, se, mae) for s in P.ADOPT_SEASONS}, **over})

    def test_z_boundary_just_under_and_over_two(self):
        # six equal seasons: pooled z = sqrt(6) x a season's z
        se = 0.01
        over = self.flat(2.02 * se / 6 ** 0.5, se)
        under = self.flat(1.98 * se / 6 ** 0.5, se)
        self.assertGreater(P.verdict(over)["pooled"]["z"], P.SE_BAR)
        self.assertLess(P.verdict(under)["pooled"]["z"], P.SE_BAR)
        self.assertEqual((P.verdict(over)["adopt"], P.verdict(over)["path"]), (True, "small win"))
        v = P.verdict(under)
        self.assertEqual((v["adopt"], v["path"]), (False, None))
        self.assertIn("SE", v["small_win"][0])

    def test_small_gain_is_adopted_only_on_the_small_win_path(self):
        tiny = self.flat(0.01, 0.002)                    # +0.25% of the error, z about 12
        v = P.verdict(tiny)
        self.assertLess(v["pooled"]["pct"], P.MIN_PCT)
        self.assertEqual((v["adopt"], v["path"], v["small_win"]), (True, "small win", []))
        self.assertIn("0.5%", v["two_se"][0])            # the strict path still says why it failed
        strict = P.adopt(tiny)                           # ... and keeps its name and result
        self.assertEqual((strict["adopt"], strict["small_win"], strict["path"]), (False, True, "small win"))
        big = P.verdict(seasons())                       # 1.25%: reported as 2-SE, never as a small win
        self.assertEqual((big["adopt"], big["path"]), (True, "2-SE"))
        self.assertEqual((P.adopt(seasons())["adopt"], P.adopt(seasons())["small_win"]), (True, False))

    def test_seasons_conditions_bind_the_small_win_path(self):
        lose = cmp(-0.01, 0.002)
        three = self.flat(0.01, 0.002, y2022=lose, y2023=lose, y2024=lose)
        three[2021] = three[2025] = three[2026] = cmp(0.05, 0.002)
        v = P.verdict(three)
        self.assertGreater(v["pooled"]["z"], P.SE_BAR)
        self.assertEqual((v["adopt"], v["wins_or_ties"]), (False, 3))
        self.assertIn("3 of 6", v["small_win"][0])
        four = {y: (lose if y in (2022, 2023) else cmp(0.02, 0.002)) for y in P.ADOPT_SEASONS}   # 4 of 6, +0.25%
        self.assertEqual(P.verdict(four)["path"], "small win")
        worse = self.flat(0.01, 0.002, y2026=cmp(-0.001, 0.002))     # latest season worse (a tie, z -0.5)
        v = P.verdict(worse)
        self.assertFalse(v["adopt"])
        self.assertEqual(len(v["small_win"]), 1)
        self.assertIn("worse on 2026", v["small_win"][0])

    def test_sound_path_needs_a_stated_reason(self):
        level = self.flat(0.0, 0.02)
        for reason in (None, "", "   ", 0, []):
            v = P.verdict(level, sound=reason)
            self.assertFalse(v["adopt"], repr(reason))
            self.assertIn("no sound-path reason given", v["reasons"])
        v = P.verdict(level, sound="models something real")
        self.assertEqual((v["adopt"], v["path"]), (True, "sound"))
        self.assertFalse(P.verdict(self.flat(-0.02, 0.02), sound="real")["adopt"])   # pooled z -2.4

    def test_watch_band(self):
        se = 0.01
        z = lambda v: self.flat(v * se / 6 ** 0.5, se)   # noqa: E731
        for zz, want in ((1.45, False), (1.55, True), (1.95, True), (2.05, False)):
            v = P.verdict(z(zz))
            self.assertEqual(v["watch"], want, zz)
            if want:
                self.assertFalse(v["adopt"])             # on watch is never an adoption
        self.assertTrue(P.verdict(z(2.05))["adopt"])
        # in the band but the seasons conditions fail: not on watch
        late = P.verdict({**z(1.9), 2026: cmp(-0.0001, se)})
        self.assertTrue(P.WATCH_Z <= late["pooled"]["z"] < P.SE_BAR)
        self.assertFalse(late["watch"])
        # adopted on the sound path: not "watch"
        v = P.verdict(z(1.7), sound="real")
        self.assertEqual((v["path"], v["watch"]), ("sound", False))

    def test_every_verdict_books_the_expected_realised_gain(self):
        for per, path in ((seasons(), "2-SE"), (self.flat(0.01, 0.002), "small win"), (self.flat(0.0, 0.02), None)):
            for v in (P.verdict(per), P.adopt(per)):
                self.assertEqual(v["path"], path)
                f = P.REALISED[path or "small win"]
                self.assertEqual(v["realised_factor"], f)
                self.assertAlmostEqual(v["expected_realised"], v["pooled"]["pct"] * f, delta=1e-5)
        self.assertLess(P.REALISED["small win"], 0.25)   # a small win is booked at about a fifth or less
        self.assertLess(P.REALISED["small win"], P.REALISED["2-SE"])
        self.assertLess(P.REALISED["2-SE"], 1.0)
        v = P.verdict(self.flat(0.01, 0.002))
        t = P.promotion_text("WR", "add " + ", ".join(f"input_number_{i}" for i in range(20)), v)
        self.assertLessEqual(len(t), P.PROMOTION_CHARS)
        self.assertEqual(P.PROMOTION_CHARS, 140)
        self.assertIn(f"expect {100 * v['expected_realised']:+.2f}%", t)
        self.assertIn("small win path", t)

    def test_still_holds_reads_the_pooled_z_not_one_season(self):
        good = self.flat(0.02, 0.01)                                   # pooled z 4.9
        self.assertTrue(P.still_holds(good))
        one_bad = {**good, 2026: cmp(-0.03, 0.01)}               # a season at z -3; pooled z 2.9
        self.assertFalse(P.wins_or_ties(one_bad[2026]))
        self.assertTrue(P.still_holds(one_bad))
        se = 0.01
        self.assertTrue(P.still_holds(self.flat(1.05 * se / 6 ** 0.5, se)))
        self.assertFalse(P.still_holds(self.flat(0.95 * se / 6 ** 0.5, se)))
        self.assertTrue(P.still_holds({}))                             # nothing measured: nothing removed
        # reverse(): a removal's comparisons read as the adopted change's
        r = P.reverse(self.flat(-0.02, 0.01))
        self.assertAlmostEqual(P.pooled(r)["z"], P.pooled(good)["z"], places=2)
        self.assertAlmostEqual(r[2026]["mae_a"], 4.02)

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


class PreRegistration(unittest.TestCase):
    """One variant per idea, named before the run, every variant reported (protocol.Registry)."""

    def setUp(self):
        import tempfile
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "registry" / "run.jsonl"
        self.reg = P.Registry(self.path)

    def tearDown(self):
        self.tmp.cleanup()

    def test_a_second_primary_for_one_idea_raises(self):
        self.reg.register("form", "ewp2", "add om_ewp2")
        with self.assertRaises(ValueError):
            self.reg.register("form", "ewp3", "add om_ewp3")
        self.reg.register("form", "ewp3", "add om_ewp3", primary=False)   # a diagnostic is fine
        self.reg.register("qb", "all", "add the QB inputs")               # another idea has its own
        self.assertEqual(self.reg.primary("form"), "ewp2")
        with self.assertRaises(ValueError):                                # survives a reload
            P.Registry(self.path).register("form", "ewp4", "add om_ewp4")

    def test_a_variant_is_registered_once(self):
        self.reg.register("form", "ewp2", "add om_ewp2", primary=False)
        with self.assertRaises(ValueError):
            self.reg.register("form", "ewp2", "add om_ewp2", primary=False)

    def test_a_result_for_an_unregistered_variant_raises(self):
        with self.assertRaisesRegex(KeyError, "not registered"):
            self.reg.record("form", "ewp2", {"z": 3.0})
        self.reg.register("form", "ewp2", "add om_ewp2")
        with self.assertRaises(KeyError):
            self.reg.record("form", "ewp9", {"z": 3.0})
        e = self.reg.record("form", "ewp2", {"z": 3.0})
        self.assertLessEqual(e["registered_at"], e["at"])

    def test_registration_is_written_before_any_result(self):
        self.reg.register("form", "ewp2", "add om_ewp2")
        lines = [json.loads(x) for x in self.path.read_text().splitlines()]
        self.assertEqual([(x["kind"], x["idea"], x["variant"]) for x in lines], [("register", "form", "ewp2")])
        self.assertIn("commit", lines[0])
        self.assertIn("at", lines[0])

    def test_only_the_primary_adopts(self):
        self.reg.register("form", "ewp2", "add om_ewp2")
        self.reg.register("form", "ewp3", "add om_ewp3", primary=False)
        for v in ("ewp2", "ewp3"):
            self.reg.record("form", v, "done")
        winner = seasons()
        self.assertTrue(P.verdict(winner)["adopt"])
        ok = P.verdict(winner, registry_entry=self.reg.entry("form", "ewp2"))
        self.assertEqual((ok["adopt"], ok["path"], ok["registry"]), (True, "2-SE", None))
        for entry in (self.reg.entry("form", "ewp3"), self.reg.entry("form", "nope"), {}):
            v = P.verdict(winner, registry_entry=entry)
            self.assertFalse(v["adopt"])
            self.assertIsNone(v["path"])
            self.assertIn(P.NOT_PRIMARY, v["registry"])
        v = P.verdict(winner, sound="real", registry_entry=self.reg.entry("form", "ewp3"))   # nor on the sound path
        self.assertFalse(v["adopt"])

    def test_registered_after_its_result_refuses(self):
        late = {"primary": True, "registered_at": "2026-12-03T10:00:01", "result_at": "2026-12-03T10:00:00"}
        self.assertFalse(P.verdict(seasons(), registry_entry=late)["adopt"])
        self.assertIsNone(P.registry_refusal({**late, "result_at": "2026-12-03T10:00:02"}))

    def test_verdict_without_the_argument_is_unchanged(self):
        for per in (seasons(), self.flat_level(), seasons(s2026=cmp(-0.01, 0.02))):
            a = P.verdict(per)
            self.assertIsNone(a["registry"])
            self.assertFalse(P.verdict(per, registry_entry=None)["adopt"])   # looked up and not registered
            self.assertEqual({k: v for k, v in a.items() if k != "registry"},
                             {k: v for k, v in P.verdict(per, None, None).items() if k != "registry"})
        self.assertEqual(P.verdict(seasons())["path"], "2-SE")

    @staticmethod
    def flat_level():
        return {s: cmp(0.0, 0.02) for s in P.ADOPT_SEASONS}

    def test_the_table_reports_every_variant(self):
        self.reg.register("form", "ewp2", "add om_ewp2")
        self.reg.register("form", "ewp3", "add om_ewp3 | half-life 3", primary=False)
        self.reg.record("form", "ewp2", {"summary": "RB +0.12% z 1.3"})
        t = P.registry_table(self.path)
        rows = [x for x in t.splitlines() if x.startswith("| form")]
        self.assertEqual(len(rows), 2)
        self.assertIn("RB +0.12% z 1.3", rows[0])
        self.assertIn("primary", rows[0])
        self.assertIn("not run", rows[1])
        self.assertIn("diagnostic", rows[1])
        self.assertEqual(rows[1].count("|"), 7)                 # a pipe in the spec doesn't break the table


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
