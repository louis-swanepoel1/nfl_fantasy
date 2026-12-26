"""The re-score of past verdicts under the season rule (scripts/dev/seasonrule/rescore.py): the pure
classify-and-recompute function on synthetic entries. Standard library, no git, no network."""
import sys
import unittest
from pathlib import Path

import importlib.util  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts" / "dev" / "seasonrule"))  # others.py
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
# loaded by path under its own name: scripts/dev/longhist has another rescore.py, and whichever test imports
# "rescore" first would otherwise win in sys.modules
_spec = importlib.util.spec_from_file_location(
    "seasonrule_rescore", Path(__file__).resolve().parent.parent / "scripts" / "dev" / "seasonrule" / "rescore.py")
R = importlib.util.module_from_spec(_spec)
sys.modules["seasonrule_rescore"] = R
_spec.loader.exec_module(R)


def seasons(zs, start=2021):
    return {start + i: {"z": z, "gain": z * 0.01} for i, z in enumerate(zs)}


def entry(zs, old=False, extra=(), primary=True, post_hoc=False, info="seasons", path="sound"):
    """A decision on one path (the sound path unless named): pooled and targeted pass, the latest season is the last z."""
    inf = {"seasons": seasons(zs)} if info == "seasons" else info
    conds = [{"name": "pooled z >= -1", "latest": False, "passed": True},
             {"name": "targeted z >= -1", "latest": False, "passed": True},
             {"name": "2026 z >= -1", "latest": True, "passed": zs[-1] >= -1, "info": inf}]
    conds += [{"name": n, "latest": False, "passed": False} for n in extra]
    return {"primary": primary, "post_hoc": post_hoc, "old_pass": old, "paths": [{"name": path, "conds": conds}]}


class Clause(unittest.TestCase):
    def test_counts_and_block(self):
        self.assertEqual(R.season_clause({"seasons": seasons([1, 1, 1, 1, 1, -1.6])})["state"], "pass")
        self.assertEqual(R.season_clause({"seasons": seasons([1, 1, 1, -1.5, -1.5, -1.6])})["state"], "fail")   # 3 of 6, count read
        c = R.season_clause({"seasons": seasons([1, -2.1, 1, 1, 1, 1])})                                          # one: remembered (round 3)
        self.assertEqual((c["state"], c["guard"]), ("guard", [2022, -2.1]))
        self.assertEqual(R.season_clause({"seasons": seasons([1, -2.1, 1, -2.2, 1, 1])})["state"], "fail")      # two block
        self.assertEqual(R.season_clause({"seasons": seasons([-1.5, -2.1, 1, -1.5, 1, 1])})["state"], "fail")   # one, count missed
        self.assertEqual(R.season_clause({"seasons": seasons([1, 1, 1, 1, -2.1, 1]), "cause": {2025: -2.5, 2026: -1.2}})["state"],
                         "fail")                                                                                  # latest complete + cause
        self.assertEqual(R.season_clause({"seasons": seasons([1, 1, 1, 1, -2.1, 1]), "cause": {2025: -2.5, 2026: -0.5}})["state"],
                         "guard")
        self.assertEqual(R.season_clause({"seasons": seasons([1, -2.0, 1, 1, 1, 1])})["state"], "pass")          # exactly -2 does not block
        self.assertEqual([R.seasons_needed(n) for n in (6, 5, 4, 3)], [4, 4, 3, 2])

    def test_sound_path_has_no_count(self):
        """Round 2: on the sound path the clause is 'no season below the cut' only."""
        three = {"seasons": seasons([1, 1, 1, -1.5, -1.5, -1.6])}
        self.assertEqual(R.season_clause(three, count=False)["state"], "pass")                                   # 3 of 6, none below -2
        self.assertEqual(R.season_clause(three, count=True)["state"], "fail")
        self.assertEqual(R.season_clause({"seasons": seasons([1, -2.1, 1, 1, 1, 1])}, count=False)["state"], "guard")
        self.assertEqual(R.season_clause({"seasons": seasons([-1.5, -2.1, -1.5, 1, 1, 1])}, count=False)["state"], "guard")
        self.assertEqual(R.season_clause({"seasons": seasons([1, -2.1, -2.1, 1, 1, 1])}, count=False)["state"], "fail")
        self.assertEqual(R.season_clause({"seasons": seasons([1, -2.0, 1, 1, 1, 1])}, count=False)["state"], "pass")
        self.assertEqual(R.season_clause(three, block_z=-1.55, count=False)["state"], "guard")                   # the cut is the argument: one
        self.assertEqual(R.season_clause(three, block_z=-1.45, count=False)["state"], "fail")                    # two
        # from a count: 3 of 6 no longer fails, but three past seasons under -1 with no z cannot be cleared
        self.assertEqual(R.season_clause({"k": 3, "n": 6, "current_z": 2.05}, count=False)["state"], "unknown")
        self.assertEqual(R.season_clause({"k": 3, "n": 6, "current_z": 2.05}, count=True)["state"], "fail")
        self.assertEqual(R.season_clause({"k": 6, "n": 6, "current_z": 0.4}, count=False)["state"], "pass")
        self.assertEqual(R.season_clause({"k": 5, "n": 6, "current_z": -1.1}, count=False)["state"], "pass")
        self.assertEqual(R.season_clause({"k": 3, "n": 6, "current_z": -2.4}, count=False)["state"], "unknown")  # 2026 and maybe another
        self.assertEqual(R.season_clause({"k": 5, "n": 6, "current_z": -2.4}, count=False)["state"], "guard")    # 2026 alone
        self.assertTrue(R.is_sound("sound") and R.is_sound("Sound path"))
        self.assertFalse(R.is_sound("2-SE") or R.is_sound("small win") or R.is_sound("small win or better") or R.is_sound("registered rule"))

    def test_negative_gain_without_z_blocks(self):
        ss = seasons([1, 1, 1, 1, 1, 1])
        ss[2023] = {"z": None, "gain": -0.01}
        self.assertEqual(R.season_clause({"seasons": ss})["state"], "guard")
        ss[2024] = {"z": None, "gain": -0.01}
        self.assertEqual(R.season_clause({"seasons": ss})["state"], "fail")

    def test_from_a_count(self):
        self.assertEqual(R.season_clause({"k": 6, "n": 6, "current_z": 0.4})["state"], "pass")
        self.assertEqual(R.season_clause({"k": 5, "n": 6, "current_z": -1.1})["state"], "pass")     # the one lost is the current one
        self.assertEqual(R.season_clause({"k": 5, "n": 6, "current_z": -2.4})["state"], "guard")
        self.assertEqual(R.season_clause({"k": 5, "n": 6, "current_z": 0.4})["state"], "unknown")   # a past season below -1, z not kept
        self.assertEqual(R.season_clause({"k": 3, "n": 6, "current_z": 0.4})["state"], "fail")
        self.assertEqual(R.season_clause(None)["state"], "unknown")

    def test_matches_protocol(self):
        import protocol
        self.assertEqual(R.RULE, protocol.RULE)
        self.assertEqual(R.BLOCK_Z, protocol.SEASON_BLOCK_Z)
        self.assertEqual(R.TIE_Z, -protocol.TIE_SE)
        zs = [1, 1, 1, -1.5, -1.5, -1.6]                       # 3 of 6, none below -2: protocol's sound path agrees
        per = {2021 + i: {"n": 100, "gain": z * 0.01, "se": 0.01, "z": z, "mae_a": 5.0, "mae_b": 5.0 - z * 0.01} for i, z in enumerate(zs)}
        v = protocol.verdict(per, subset={"n": 50, "gain": 0.0, "se": 0.01, "z": 0.0}, sound="a stated reason")
        self.assertEqual((v["adopt"], v["path"]), (True, "sound"))
        self.assertEqual(R.season_clause({"seasons": seasons(zs)}, count=False)["state"], "pass")
        per[2022] = dict(per[2022], z=-2.1, gain=-0.021, mae_b=5.021)
        self.assertFalse(protocol.verdict(per, subset={"n": 50, "gain": 0.0, "se": 0.01, "z": 0.0}, sound="a stated reason")["adopt"])
        self.assertEqual([R.seasons_needed(n) for n in range(1, 8)], [protocol.seasons_needed(n) for n in range(1, 8)])

    def test_registry_history_keeps_its_rule_tag(self):
        """Retagged season-equal-r2-2026-12-24 on 24 Dec 2026 (round 2 wording): round 1's recorded verdicts
        keep the tag they were written under (registries are append-only)."""
        import json
        import protocol
        old = "season-equal-2026-12-24"
        path = Path(__file__).resolve().parent.parent / "reports" / "registry" / "season_rule_rescore.jsonl"
        tags = [json.loads(line).get("rule") for line in path.read_text().splitlines() if line.strip()]
        tags = [t for t in tags if t is not None]
        self.assertTrue(tags)
        self.assertEqual(set(tags), {old})
        self.assertNotEqual(protocol.RULE, old)


class Rescore(unittest.TestCase):
    def test_a_fail_only_on_the_latest_season_flips(self):
        r = R.rescore(entry([1.2, 0.8, 2.0, 0.5, 1.1, -1.6]))
        self.assertEqual((r["status"], r["new_pass"], r["candidate"]), ("flip", True, True))

    def test_b_a_past_season_clearly_worse_flips_with_a_guard_two_do_not(self):
        r = R.rescore(entry([1.2, -2.1, 2.0, 0.5, 1.1, -1.6]))                                                # round 3: one season remembered
        self.assertEqual((r["status"], r["new_pass"], r["candidate"], r["guard"]), ("flip", True, True, [2022, -2.1]))
        r = R.rescore(entry([1.2, -2.1, -2.2, 0.5, 1.1, -1.6]))
        self.assertEqual((r["status"], r["new_pass"], r["candidate"]), ("stays_failed", False, True))
        self.assertEqual(R.rescore(entry([1.2, -2.1, 2.0, 0.5, 1.1, -1.6]), block_z=-2.5)["guard"], None)
        self.assertEqual(R.rescore(entry([1.2, 0.8, 2.0, 0.5, 1.1, -1.6]), block_z=-1.5)["guard"], [2026, -1.6])
        self.assertEqual(R.rescore(entry([1.2, 0.8, 2.0, -1.55, 1.1, -1.6]), block_z=-1.5)["status"], "stays_failed")

    def test_b2_one_season_per_clause_in_different_seasons_is_two_seasons(self):
        e = entry([1.2, -2.1, 2.0, 0.5, 1.1, -1.6])
        e["paths"][0]["conds"].append({"name": "2026 targeted z >= -1", "latest": True, "passed": False,
                                       "info": {"seasons": seasons([1.0, 1.0, 1.0, -2.3, 1.0, -1.2])}})
        r = R.rescore(e)
        self.assertEqual((r["status"], r["new_pass"]), ("stays_failed", False))      # 2022 in one clause, 2024 in the other
        e["paths"][0]["conds"][-1]["info"] = {"seasons": seasons([1.0, -2.3, 1.0, 1.0, 1.0, -1.2])}
        r = R.rescore(e)
        self.assertEqual((r["status"], r["guard"]), ("flip", [2022, -2.1]))           # the same season in both: one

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
        self.assertEqual(R.rescore(entry([1, -2.4, 1, 1, 1, 1], old=True))["status"], "holds")                  # one season: a guard
        self.assertEqual(R.rescore(entry([1, -2.4, -2.4, 1, 1, 1], old=True))["status"], "reverse_flip")
        self.assertEqual(R.rescore(entry([1, -1.5, -1.5, -1.5, 1, 1], old=True))["status"], "holds")            # 3 of 6 on the sound path: no count
        self.assertEqual(R.rescore(entry([1, -1.5, -1.5, -1.5, 1, 1], old=True, path="2-SE"))["status"], "reverse_flip")       # the count stays there
        self.assertEqual(R.rescore(entry([1, -1.5, -1.5, -1.5, 1, 1], old=True, path="small win"))["status"], "reverse_flip")
        self.assertEqual(R.rescore(entry([1, -2.1, -1.5, -1.5, 1, 1], old=True))["status"], "holds")            # sound path, one season at -2.1
        self.assertEqual(R.rescore(entry([1, -2.1, -2.5, -1.5, 1, 1], old=True))["status"], "reverse_flip")     # two

    def test_sound_fail_only_on_the_latest_season_flips_with_three_of_six(self):
        zs = [1.2, -1.4, -1.5, 0.5, 1.1, -1.6]                                                                 # 3 of 6, none below -2
        self.assertEqual(R.rescore(entry(zs))["status"], "flip")
        self.assertEqual(R.rescore(entry(zs, path="2-SE"))["status"], "stays_failed")
        self.assertEqual(R.rescore(entry([1.2, -2.1, -1.5, 0.5, 1.1, -1.6]))["status"], "flip")               # one season: guard
        self.assertEqual(R.rescore(entry([1.2, -2.1, -1.5, 0.5, 1.1, -1.6], path="2-SE"))["status"], "stays_failed")   # count missed
        self.assertEqual(R.rescore(entry([1.2, -2.1, -2.5, 0.5, 1.1, -1.6]))["status"], "stays_failed")

    def test_the_condition_can_name_its_clause(self):
        """A registered 'z >= -1' check on a path with no name of its own carries count=False (stated inference)."""
        e = entry([1, -1.5, -1.5, -1.5, 1, 1], old=True, path="registered rule")
        self.assertEqual(R.rescore(e)["status"], "reverse_flip")                                                # no name, no flag: the count is read
        e["paths"][0]["conds"][-1].update(count=False, count_from=R.Z_FORM)
        r = R.rescore(e)
        self.assertEqual(r["status"], "holds")
        self.assertEqual(r["paths"][0]["clauses"][0]["mode_from"], R.Z_FORM)

    def test_a_saved_sound_verdict_with_three_of_six(self):
        """triggered recency at WR, as the registry kept it: sound, 3 of 6, 2026 z +2.05, no z by season."""
        res = {"WR": {"adopt": True, "path": "sound", "wins_or_ties": 3, "pooled": {"z": -0.35}, "y2026": {"gain": 0.0036, "z": 2.05},
                      "two_se": ["pooled gain not above 2 SE (z -0.35)", "wins or ties in 3 of 6 seasons (needs 4)"],
                      "small_win": ["pooled gain not above 2 SE (z -0.35)", "wins or ties in 3 of 6 seasons (needs 4)"], "reasons": []}}
        (e,) = R.entries_from_result(res)
        self.assertEqual(R.rescore(dict(e, primary=True))["status"], "reverse_undetermined")                    # never a reverse flip on the count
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


class Others(unittest.TestCase):
    """others.py: the old latest-season conditions rebuilt beside the amended verdicts (switch, hurt family)."""

    @staticmethod
    def per(zs):
        return {2021 + i: {"n": 100, "gain": z * 0.01, "se": 0.01, "z": z, "pct": z * 0.002, "mae_a": 5.0, "mae_b": 5.0 - z * 0.01}
                for i, z in enumerate(zs)}

    def test_switch_old_against_amended(self):
        import others as O
        r = O.from_full_table(self.per([1.1, 2.4, -2.04, -1.09, 1.0, -0.8]))          # a past season below -2: a guard (round 3)
        self.assertEqual((r["old"], r["new"], r["guard"]), (True, True, {"season": 2023, "z": -2.04}))
        r = O.from_full_table(self.per([1.1, 2.4, -2.04, -2.09, 1.0, 1.0]))           # two: off
        self.assertEqual((r["new"], len(r["new_reasons"])), (False, 2))
        self.assertIn("2023", r["new_reasons"][0])
        r = O.from_full_table(self.per([1, 1, 1, 1, 1, -1.5]))                        # off only on the current season, before
        self.assertEqual((r["old"], r["new"]), (False, True))
        self.assertTrue(O.OLD_CUR_RE.search(r["old_reasons"][0]))
        r = O.from_full_table(self.per([1, 1, 1, 1, 1, -2.1]))                        # the current season clearly worse: a guard now
        self.assertEqual((r["old"], r["new"], r["guard"]["season"]), (False, True, 2026))
        r = O.from_full_table(self.per([1, 1, 1, 1, 1, 1]))
        self.assertEqual((r["old"], r["new"]), (True, True))

    def test_switch_from_a_saved_verdict(self):
        import others as O
        f = O.from_saved_verdict
        self.assertIs(f({"switch": True, "reasons": [], "wins_or_ties": 6})["new"], True)
        self.assertIsNone(f({"switch": True, "reasons": [], "wins_or_ties": 5})["new"])           # a past season under -1, z not saved
        only_cur = {"switch": False, "reasons": ["worse on 2026 by more than 1 SE (z -1.4)"], "wins_or_ties": 5}
        self.assertIs(f(only_cur)["new"], True)
        self.assertIs(f(dict(only_cur, reasons=["worse on 2026 by more than 1 SE (z -2.3)"]))["new"], True)   # the only one: guard
        self.assertIsNone(f(dict(only_cur, wins_or_ties=4, reasons=["worse on 2026 by more than 1 SE (z -2.3)"]))["new"])
        self.assertIs(f(dict(only_cur, wins_or_ties=4))["new"], None)
        both = {"switch": False, "reasons": ["wins or ties in 3 of 6 seasons (needs 4)", "worse on 2026 by more than 1 SE (z -1.09)"], "wins_or_ties": 3}
        self.assertIs(f(both)["new"], False)
        zs = {"switch": True, "reasons": [], "wins_or_ties": 5, "seasons": {str(2021 + i): [0.01, z] for i, z in enumerate([1, -2.1, 1, 1, 1, 1])}}
        self.assertEqual((f(zs)["new"], f(zs)["guard"]), (True, {"season": 2022, "z": -2.1}))
        zs["seasons"]["2024"] = [0.01, -2.2]
        self.assertIs(f(zs)["new"], False)

    def test_returns_old_conditions(self):
        import others as O
        import returns_fit as RF
        def wk(zs, gain=0.1):
            return {"n": 60, "vs_today": {"brier_gain": gain, "z": 2.0},
                    "by_season": {2021 + i: {"n": 10, "vs_today": {"z": z}} for i, z in enumerate(zs)}}
        b = wk([1, 1, 1, 1, -2.57, -0.24])                                             # a past season below the cut: a guard
        self.assertEqual((O.old_week(b, 2026), RF.week_verdict(b)), (True, True))
        self.assertEqual(RF.week_verdict_detail(b)["guard"], {"season": 2025, "z": -2.57})
        self.assertIs(RF.week_verdict(wk([1, -2.2, 1, 1, -2.57, -0.24])), False)       # two: off
        b = wk([1, 1, 1, 1, 1, -1.5])                                                  # the current season at -1.5
        self.assertEqual((O.old_week(b, 2026), RF.week_verdict(b)), (False, True))
        self.assertIsNone(O.old_week(dict(b, n=5), 2026))
        lt = {"n": 60, "z": -0.2, "z_now": -1.5, "z_seasons": {2025: 1.0, 2026: -1.5}}
        self.assertEqual((O.old_later(lt), RF.later_verdict(lt)), (False, True))
        lt = {"n": 60, "z": -0.2, "z_now": 0.1, "z_seasons": {2024: -2.2, 2026: 0.1}}
        self.assertEqual((O.old_later(lt), RF.later_verdict(lt)), (True, True))
        lt["z_seasons"][2022] = -2.3
        self.assertEqual((O.old_later(lt), RF.later_verdict(lt)), (True, False))


if __name__ == "__main__":
    unittest.main()
