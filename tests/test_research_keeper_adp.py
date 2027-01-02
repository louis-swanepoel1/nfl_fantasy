"""scripts/research_keeper_adp.py on synthetic rows (offline; the script is numpy research, so these skip without it)."""
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
try:
    import numpy  # noqa: F401
    import research_keeper_adp as R
    import adp
    import protocol as P
except ImportError:          # the build gate has no numpy
    R = None

PARAMS = {"pick_curve": {"a": 150.0, "b": 0.02, "c": 5.0}}
KO = {s: f"{s}-09-08" for s in range(2022, 2027)}


def rows(signal: float, seed: int = 7, per: int = 30):
    """Per target 2022-2026 and position, `per` players: ours_par noisy around the truth; the 'ADP' knows a
    part of the truth ours doesn't (signal > 0) or nothing (signal 0)."""
    rng = random.Random(seed)
    out = []
    for t in range(2022, 2027):
        for pos in R.POS:
            for i in range(per):
                base, extra = rng.gauss(20, 40), rng.gauss(0, 30)
                val = min(max(100 - 2.2 * (extra if signal else rng.gauss(0, 30)) + rng.gauss(0, 8), 1), 200)
                out.append({"pid": f"{t}{pos}{i}", "pos": pos, "target": t, "model": "carryover", "sd": 40.0,
                            "proj": 100 + base, "repl": 100.0, "repl_t": 100.0,
                            "y": 100 + base + signal * extra + rng.gauss(0, 25),
                            "sig": R.sig_of(val, i + 1, f"{t}-09-01", "adp")})
    return R.prep(out)


@unittest.skipIf(R is None, "numpy not available")
class WalkForwardTest(unittest.TestCase):
    def test_never_reads_the_target_season_or_later(self):
        base = rows(1.0)
        p0, _ = R.walk_forward(base, R.COLS["round"])
        for t in R.SCORED:
            moved = [{**r, "yp": r["yp"] + 500.0} if r["target"] >= t else r for r in base]
            p1, _ = R.walk_forward(moved, R.COLS["round"])
            a = [(p["a"], p["b"]) for p in p0 if p["row"]["target"] == t]
            b = [(p["a"], p["b"]) for p in p1 if p["row"]["target"] == t]
            self.assertEqual(a, b, t)
        moved = [{**r, "yp": r["yp"] + 500.0} if r["target"] == 2022 else r for r in base]   # the check has teeth
        p2, _ = R.walk_forward(moved, R.COLS["round"])
        self.assertNotEqual([p["a"] for p in p0], [p["a"] for p in p2])

    def test_2022_is_fit_only_and_small_positions_borrow(self):
        base = rows(1.0)
        preds, coefs = R.walk_forward(base, R.COLS["round"])
        self.assertEqual(sorted({p["row"]["target"] for p in preds}), list(R.SCORED))
        self.assertEqual(coefs[2023]["QB"]["fit"], "position")
        thin = [r for r in base if not (r["pos"] == "QB" and int(r["pid"][6:]) >= 4)]      # 4 QBs a season
        _, c2 = R.walk_forward(thin, R.COLS["round"])
        self.assertEqual(c2[2023]["QB"]["fit"], "all positions")
        self.assertEqual(c2[2023]["QB"]["n_train"], sum(1 for r in thin if r["target"] == 2022))

    def test_control_is_exactly_zero(self):
        for fit in (R.lstsq, R.lad):
            preds, _ = R.walk_forward(rows(1.0), R.COLS["control"], fit=fit)
            ps = R.per_season(preds)
            self.assertTrue(all(v["gain"] == 0 and v["z"] == 0 for v in ps.values()))
            self.assertEqual(P.pooled(ps)["gain"], 0)
        res = R.score_variant(rows(1.0), R.PRIMARY, PARAMS)
        self.assertEqual(set(res["control"].values()), {0.0})


@unittest.skipIf(R is None, "numpy not available")
class JoinTest(unittest.TestCase):
    PACK = {"seasons": {
        "2024": {"snapshot": "2024-09-03", "url": "u", "rows": [
            {"sleeper_id": "A", "pos": "RB", "adp": 56.0}, {"sleeper_id": "B", "pos": "RB", "adp": 3.0},
            {"sleeper_id": "C", "pos": "WR", "adp": 230.0}]},
        "2025": {"snapshot": "2025-09-20", "url": "u", "rows": [{"sleeper_id": "A", "pos": "RB", "adp": 20.0}]},
        "2026": {"snapshot": "final ADP, fetched 2026-12-29", "url": "u", "rows": [{"sleeper_id": "A", "pos": "RB", "adp": 9.0}]}}}

    def test_adp_dated_after_kickoff_is_not_joined(self):
        sig = R.adp_signals(adp.AdpHist(self.PACK), KO)
        self.assertEqual(sorted(sig), [(2024, "A"), (2024, "B")])      # 2025 after kickoff, 2026 undated, C past 200
        self.assertEqual((sig[(2024, "A")]["round"], sig[(2024, "A")]["pos_rank"]), (5, 2))   # ADP 56 = round 5, RB2
        r = R.with_signal([{"pid": "A", "target": 2025}, {"pid": "A", "target": 2024}], sig)
        self.assertIsNone(r[0]["sig"])
        self.assertEqual(r[1]["sig"]["val"], 56.0)

    def test_scorable_needs_every_season_and_the_coverage(self):
        ok, why = R.adp_scorable(adp.AdpHist({"seasons": {}, "reason": "top 5 rows only"}), KO)
        self.assertFalse(ok)
        self.assertIn("top 5 rows only", why)
        self.assertFalse(R.adp_scorable(None, KO)[0])
        full = {str(s): {"snapshot": f"{s}-09-01", "rows": [{"sleeper_id": str(i), "pos": "RB", "adp": i + 1.0}
                                                              for i in range(200)]} for s in range(2022, 2027)}
        self.assertEqual(R.adp_scorable(adp.AdpHist({"seasons": full}), KO), (True, ""))
        late = {**full, "2025": {**full["2025"], "snapshot": "2025-09-09"}}
        self.assertFalse(R.adp_scorable(adp.AdpHist({"seasons": late}), KO)[0])
        holes = {**full, "2023": {"snapshot": "2023-09-01", "rows": [
            {"sleeper_id": str(i) if i % 2 else None, "pos": "RB", "adp": i + 1.0} for i in range(200)]}}
        self.assertFalse(R.adp_scorable(adp.AdpHist({"seasons": holes}), KO)[0])

    def test_ecr_rank_is_overall_order_before_kickoff(self):
        pre = {"2024": {"date": "2024-08-30", "RB": {"11": 2.0, "12": 5.0}, "WR": {"21": 3.5}, "DEF": {"PHI": 4.0}},
               "2025": {"date": "2025-09-08", "RB": {"11": 1.0}}}
        sig, cov = R.ecr_signals(pre, {"11": "S11", "12": "S12"}, KO, seasons=[2024, 2025])
        self.assertEqual({k: (v["val"], v["pos_rank"]) for k, v in sig.items()},
                         {(2024, "S11"): (1.0, 1), (2024, "S12"): (4.0, 2)})     # WR 21 unmapped, DEF not a row
        self.assertEqual(cov[2024]["top_mapped"], 0.75)
        self.assertFalse(cov[2025]["joined"])


@unittest.skipIf(R is None, "numpy not available")
class VerdictTest(unittest.TestCase):
    def verdict(self, res):
        return P.verdict(res["per_season"], subset=res["subset"], sound=None, seasons=R.SCORED, current=R.CURRENT)

    def test_planted_signal_is_found(self):
        res = R.score_variant(rows(1.0), R.PRIMARY, PARAMS)
        v = self.verdict(res)
        self.assertTrue(v["adopt"], v)
        self.assertIn(v["path"], (P.PATH_STRICT, P.PATH_SMALL))
        self.assertGreater(res["pooled"]["z"], 4)
        self.assertTrue(all(c["QB"]["b"][2] < 0 for c in res["coefs"].values()))    # a later round, fewer points
        pr = R.pick_right(res["pxa"], res["pxb"])
        self.assertGreater(pr["pooled"]["b_right"], pr["pooled"]["a_right"])
        self.assertAlmostEqual(pr["pooled"]["a_right"] + pr["pooled"]["b_right"], 1.0, places=3)

    def test_pure_noise_is_not_adopted(self):
        for seed in (1, 2, 3):
            res = R.score_variant(rows(0.0, seed=seed), R.PRIMARY, PARAMS)
            v = self.verdict(res)             # the 2-SE and small-win paths (no sound-path reason)
            self.assertFalse(v["adopt"], (seed, v["pooled"]))
            self.assertLess(abs(res["pooled"]["z"]), 2.5)

    def test_a_diagnostic_never_adopts(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            reg = P.Registry(Path(d) / "r.jsonl")
            reg.register("keeper_adp", "adp_round_linear", "primary")
            reg.register("keeper_adp", "ecr_pre_round", "diag", primary=False)
            res = R.score_variant(rows(1.0), R.PRIMARY, PARAMS)
            reg.record("keeper_adp", "adp_round_linear", {"summary": R.one_line(res)})
            reg.record("keeper_adp", "ecr_pre_round", {"summary": R.one_line(res)})
            self.assertTrue(R.verdict_for(res, reg.entry("keeper_adp", "adp_round_linear"))["adopt"])
            self.assertFalse(R.verdict_for(res, reg.entry("keeper_adp", "ecr_pre_round"))["adopt"])


@unittest.skipIf(R is None, "numpy not available")
class ReadingTest(unittest.TestCase):
    def test_gap_bins_and_real_costs(self):
        costs = R.league_costs({2024: {"picks": [{"round": 8, "player_id": "P"}, {"round": 1, "player_id": "Q"}]}})
        self.assertEqual(costs, {(2025, "P"): 7, (2025, "Q"): None})
        self.assertEqual(R.cost_of(costs, [2024], {"target": 2025, "pid": "P"}), (7, True))
        self.assertEqual(R.cost_of(costs, [2024], {"target": 2025, "pid": "Q"}), (None, True))    # first-rounder
        self.assertEqual(R.cost_of(costs, [2024], {"target": 2025, "pid": "Z"}), (R.K.FA_ROUND, False))
        self.assertEqual(R.cost_of(costs, [2024], {"target": 2024, "pid": "P"}), (None, False))   # no draft before
        x = {"pid": "P", "target": 2025, "round": 7, "S": 12.0, "value": -3.0, "sig": R.sig_of(56, 20, "d", "adp")}
        y = {**x, "pid": "Y", "S": -5.0, "value": 2.0, "sig": R.sig_of(130, 40, "d", "adp")}
        t = {g["gap"]: g for g in R.gap_table([x, y])}
        self.assertEqual((t["2"]["n"], t["2"]["good_keep"], t["2"]["ours_keeps"], t["2"]["ours_pass_good"]),
                         (1, 1.0, 0.0, 1.0))                              # ADP 56 = round 5, a 7th: gap 2, a good keep
        self.assertEqual((t["<=0"]["n"], t["<=0"]["good_keep"], t["<=0"]["ours_keep_good"]), (1, 0.0, 0.0))
        self.assertEqual(t["5+"]["n"], 0)


if __name__ == "__main__":
    unittest.main()
