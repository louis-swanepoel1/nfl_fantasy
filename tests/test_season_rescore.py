"""The re-score of past verdicts under the season rule (scripts/dev/seasonrule/rescore.py): the pure
classify-and-recompute function on synthetic entries. Standard library, no git, no network."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts" / "dev" / "seasonrule"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import rescore as R  # noqa: E402


def seasons(zs, start=2021):
    return {start + i: {"z": z, "gain": z * 0.01} for i, z in enumerate(zs)}


def entry(zs, old=False, extra=(), primary=True, post_hoc=False, info="seasons"):
    """A sound-path decision: pooled and targeted pass, the latest season is the last z."""
    inf = {"seasons": seasons(zs)} if info == "seasons" else info
    conds = [{"name": "pooled z >= -1", "latest": False, "passed": True},
             {"name": "targeted z >= -1", "latest": False, "passed": True},
             {"name": "2026 z >= -1", "latest": True, "passed": zs[-1] >= -1, "info": inf}]
    conds += [{"name": n, "latest": False, "passed": False} for n in extra]
    return {"primary": primary, "post_hoc": post_hoc, "old_pass": old, "paths": [{"name": "sound", "conds": conds}]}


class Clause(unittest.TestCase):
    def test_counts_and_block(self):
        self.assertEqual(R.season_clause({"seasons": seasons([1, 1, 1, 1, 1, -1.6])})["state"], "pass")
        self.assertEqual(R.season_clause({"seasons": seasons([1, 1, 1, -1.5, -1.5, -1.6])})["state"], "fail")   # 3 of 6
        self.assertEqual(R.season_clause({"seasons": seasons([1, -2.1, 1, 1, 1, 1])})["state"], "fail")
        self.assertEqual(R.season_clause({"seasons": seasons([1, -2.0, 1, 1, 1, 1])})["state"], "pass")          # exactly -2 does not block
        self.assertEqual([R.seasons_needed(n) for n in (6, 5, 4, 3)], [4, 4, 3, 2])

    def test_negative_gain_without_z_blocks(self):
        ss = seasons([1, 1, 1, 1, 1, 1])
        ss[2023] = {"z": None, "gain": -0.01}
        self.assertEqual(R.season_clause({"seasons": ss})["state"], "fail")

    def test_from_a_count(self):
        self.assertEqual(R.season_clause({"k": 6, "n": 6, "current_z": 0.4})["state"], "pass")
        self.assertEqual(R.season_clause({"k": 5, "n": 6, "current_z": -1.1})["state"], "pass")     # the one lost is the current one
        self.assertEqual(R.season_clause({"k": 5, "n": 6, "current_z": -2.4})["state"], "fail")
        self.assertEqual(R.season_clause({"k": 5, "n": 6, "current_z": 0.4})["state"], "unknown")   # a past season below -1, z not kept
        self.assertEqual(R.season_clause({"k": 3, "n": 6, "current_z": 0.4})["state"], "fail")
        self.assertEqual(R.season_clause(None)["state"], "unknown")

    def test_matches_protocol(self):
        import protocol
        self.assertEqual(R.RULE, protocol.RULE)
        self.assertEqual(R.BLOCK_Z, protocol.SEASON_BLOCK_Z)
        self.assertEqual([R.seasons_needed(n) for n in range(1, 8)], [protocol.seasons_needed(n) for n in range(1, 8)])


class Rescore(unittest.TestCase):
    def test_a_fail_only_on_the_latest_season_flips(self):
        r = R.rescore(entry([1.2, 0.8, 2.0, 0.5, 1.1, -1.6]))
        self.assertEqual((r["status"], r["new_pass"], r["candidate"]), ("flip", True, True))

    def test_b_a_past_season_clearly_worse_does_not_flip(self):
        r = R.rescore(entry([1.2, -2.1, 2.0, 0.5, 1.1, -1.6]))
        self.assertEqual((r["status"], r["new_pass"], r["candidate"]), ("stays_failed", False, True))
        self.assertEqual(R.rescore(entry([1.2, -2.1, 2.0, 0.5, 1.1, -1.6]), block_z=-2.5)["status"], "flip")
        self.assertEqual(R.rescore(entry([1.2, 0.8, 2.0, 0.5, 1.1, -1.6]), block_z=-1.5)["status"], "stays_failed")

    def test_c_another_failing_condition_is_not_a_candidate(self):
        r = R.rescore(entry([1.2, 0.8, 2.0, 0.5, 1.1, -1.6], extra=["starters z >= -1"]))
        self.assertEqual((r["status"], r["candidate"], r["latest_among"]), ("not_candidate", False, True))

    def test_d_missing_per_season_z_is_undetermined_never_a_flip(self):
        r = R.rescore(entry([1.2, 0.8, 2.0, 0.5, 1.1, -1.6], info=None))
        self.assertEqual((r["status"], r["new_pass"]), ("undetermined", None))

    def test_e_a_diagnostic_or_post_hoc_variant_is_never_adoptable(self):
        for kw in ({"primary": False}, {"post_hoc": True}):
            r = R.rescore(entry([1.2, 0.8, 2.0, 0.5, 1.1, -1.6], **kw))
            self.assertEqual((r["status"], r["new_pass"]), ("diagnostic", None))

    def test_reverse_flip_and_hold(self):
        self.assertEqual(R.rescore(entry([1, 1, 1, 1, 1, 1], old=True))["status"], "holds")
        self.assertEqual(R.rescore(entry([1, -2.4, 1, 1, 1, 1], old=True))["status"], "reverse_flip")
        self.assertEqual(R.rescore(entry([1, -1.5, -1.5, -1.5, 1, 1], old=True))["status"], "reverse_flip")     # 3 of 6 on the sound path
        self.assertEqual(R.rescore(entry([1, 1, 1, 1, 1, 1], old=True, info=None))["status"], "reverse_undetermined")


class Readers(unittest.TestCase):
    def test_a_saved_protocol_verdict(self):
        res = {"TE": {"adopt": False, "path": None, "wins_or_ties": 5, "pooled": {"z": -0.28},
                      "y2026": {"gain": -0.0014, "z": -1.1},
                      "two_se": ["pooled gain not above 2 SE (z -0.28)", "worse on 2026 (-0.0014)"],
                      "small_win": ["pooled gain not above 2 SE (z -0.28)", "worse on 2026 (-0.0014)"],
                      "reasons": ["2026 worse beyond noise (z -1.1)"]}}
        (e,) = R.entries_from_result(res)
        self.assertEqual(R.rescore(dict(e, primary=True))["status"], "flip")
        res["TE"]["reasons"].append("worse on the rows it targets (z -1.4, n 90)")
        (e,) = R.entries_from_result(res)
        self.assertEqual(R.rescore(dict(e, primary=True))["status"], "not_candidate")

    def test_the_first_known_case(self):
        z = {"RB": {"2026": -1.638, "pooled": 4.29, "starters": 1.02}, "WR": {"2026": 1.41, "pooled": 4.69, "starters": 1.63}}
        leg = {"check1": True, "check2": True, "check3": False, "check3_position_z": z, "check4_te_exactly_zero": True,
               "loss": "weekly", "verdict_adopt": True, "path": "small win", "wins_or_ties": 6, "z_2026": 0.4}
        res = {"decision": {"primary_passes": False, "legs": {"median": leg}}}
        by = {"RB": {"by_season": {str(2021 + i): [0.1, v, 100] for i, v in enumerate([0.14, 4.34, 1.99, 3.54, 0.30, -1.64])}},
              "WR": {"by_season": {str(2021 + i): [0.1, v, 100] for i, v in enumerate([2.1, 1.7, 2.9, 2.1, 1.3, 1.4])}}}
        rep = {"position_cells_leg_loss": {"median": by}}
        (e,) = R.entries_from_result(res, rep, "flat_030_rbwr")
        self.assertEqual(R.rescore(dict(e, primary=True))["status"], "flip")
        (e,) = R.entries_from_result(res, None, "flat_030_rbwr")          # the report's per-season cells missing
        self.assertEqual(R.rescore(dict(e, primary=True))["status"], "undetermined")
        self.assertEqual(R.rescore(dict(e, primary=True, post_hoc=True))["status"], "diagnostic")


if __name__ == "__main__":
    unittest.main()
