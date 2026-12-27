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
        # 3. a big pooled win carried by three seasons, worse beyond a tie (z -1.5, not clearly) in the other three
        split = {s: cmp(0.25 if s in (2021, 2023, 2026) else -0.015, 0.01) for s in P.ADOPT_SEASONS}
        v = P.adopt(split)
        self.assertGreater(v["pooled"]["z"], P.SE_BAR)
        self.assertFalse(v["adopt"])
        self.assertEqual(v["wins_or_ties"], 3)
        self.assertEqual(len(v["reasons"]), 1)
        self.assertIn("3 of 6", v["reasons"][0])
        # 4. one season clearly worse (z -2.5) with 5 of 6 won: adopted with a guard (owner, 25 Dec 2026);
        #    two block
        v = P.adopt(seasons(y2023=cmp(-0.05, 0.02)))
        self.assertTrue(v["adopt"])
        self.assertEqual((v["wins_or_ties"], v["guard"]), (5, {"season": 2023, "z": -2.5}))
        v = P.adopt(seasons(y2023=cmp(-0.05, 0.02), y2022=cmp(-0.05, 0.02)))
        self.assertFalse(v["adopt"])
        self.assertEqual(len([r for r in v["reasons"] if "clearly worse" in r]), 2, v["reasons"])
        # 5. the current season a little worse (a tie within 1 SE) no longer fails: one season, not a veto
        v = P.adopt(seasons(y2026=cmp(-0.01, 0.02)))
        self.assertTrue(v["adopt"], v["reasons"])
        self.assertEqual((v["current"]["season"], v["current"]["gain"]), (2026, -0.01))

    def test_a_tie_counts_but_a_clear_loss_does_not(self):
        self.assertTrue(P.wins_or_ties(cmp(-0.01, 0.02)))     # z -0.5
        self.assertFalse(P.wins_or_ties(cmp(-0.05, 0.02)))    # z -2.5
        strong = {s: cmp(0.15, 0.02) for s in P.ADOPT_SEASONS}
        lose = cmp(-0.03, 0.02)                               # z -1.5: a loss, not clearly worse
        self.assertTrue(P.adopt({**strong, 2022: lose, 2024: lose})["adopt"])               # 4 of 6
        self.assertFalse(P.adopt({**strong, 2022: lose, 2023: lose, 2024: lose})["adopt"])  # 3 of 6
        clear = cmp(-0.05, 0.02)                              # z -2.5: one clear loss is remembered (guard)
        v = P.adopt({**strong, 2022: clear})
        self.assertEqual((v["adopt"], v["guard"]), (True, {"season": 2022, "z": -2.5}))
        self.assertFalse(P.adopt({**strong, 2022: clear, 2023: clear})["adopt"])           # two block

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
        lose = cmp(-0.003, 0.002)                        # z -1.5: lost, not clearly worse
        three = self.flat(0.01, 0.002, y2022=lose, y2023=lose, y2024=lose)
        three[2021] = three[2025] = three[2026] = cmp(0.05, 0.002)
        v = P.verdict(three)
        self.assertGreater(v["pooled"]["z"], P.SE_BAR)
        self.assertEqual((v["adopt"], v["wins_or_ties"]), (False, 3))
        self.assertIn("3 of 6", v["small_win"][0])
        four = {y: (lose if y in (2022, 2023) else cmp(0.02, 0.002)) for y in P.ADOPT_SEASONS}   # 4 of 6, +0.25%
        self.assertEqual(P.verdict(four)["path"], "small win")
        worse = self.flat(0.01, 0.002, y2026=cmp(-0.001, 0.002))     # latest season worse (a tie, z -0.5)
        self.assertEqual(P.verdict(worse)["path"], "small win")      # one season, not a veto
        clear = self.flat(0.01, 0.002, y2024=cmp(-0.0042, 0.002))    # a past season clearly worse (z -2.1)
        v = P.verdict(clear)
        self.assertEqual((v["path"], v["verdict"], v["guard"]["season"]), ("small win", "adopt with guard", 2024))
        self.assertAlmostEqual(v["guard"]["z"], -2.1)
        two = self.flat(0.01, 0.002, y2024=cmp(-0.0042, 0.002), y2022=cmp(-0.0042, 0.002))
        v = P.verdict(two)
        self.assertFalse(v["adopt"])
        self.assertEqual(len(v["small_win"]), 2)
        self.assertIn("2024 clearly worse", v["small_win"][1])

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
        late = P.verdict({**{s: cmp(0.0135, se) for s in P.ADOPT_SEASONS}, 2026: cmp(-0.021, se)})   # 2026 z -2.1
        self.assertTrue(P.WATCH_Z <= late["pooled"]["z"] < P.SE_BAR)
        self.assertFalse(late["watch"])
        # in the band, no season below the cut, but only 3 of 6 won or tied: the count fails, not on watch
        g = (1.7 * 6 * se / 6 ** 0.5 + 3 * 0.015) / 3
        thin = P.verdict({s: cmp(g if i % 2 else -0.015, se) for i, s in enumerate(P.ADOPT_SEASONS)})   # losers z -1.5
        self.assertTrue(P.WATCH_Z <= thin["pooled"]["z"] < P.SE_BAR)
        self.assertEqual((thin["wins_or_ties"], thin["season_block"], thin["season_count_ok"]), (3, [], False))
        self.assertFalse(thin["watch"])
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


class SeasonEqual(unittest.TestCase):
    """The season rule (owner, 24 Dec 2026, P.RULE): the current season is one season; any one season
    blocks only when clearly worse (z < P.SEASON_BLOCK_Z); wins or ties in ceil(2n/3) of n, every path."""

    YEARS = P.ADOPT_SEASONS

    @staticmethod
    def mild_2026():
        # five seasons clearly positive, 2026 a little worse (z -1.6); pooled z well over 2
        per = {s: cmp(0.06, 0.02) for s in P.ADOPT_SEASONS}
        per[2026] = cmp(-0.032, 0.02)
        return per

    @staticmethod
    def clear(season, small=False):
        g, se = (0.012, 0.002) if small else (0.06, 0.02)
        per = {s: cmp(g, se) for s in P.ADOPT_SEASONS}
        per[season] = cmp(-2.1 * se, se)
        return per

    def test_1_current_season_mildly_worse_now_adopts(self):
        per = self.mild_2026()
        v = P.verdict(per)
        self.assertGreater(v["pooled"]["z"], P.SE_BAR)
        self.assertTrue(v["adopt"], (v["two_se"], v["small_win"]))
        self.assertIn(v["path"], (P.PATH_STRICT, P.PATH_SMALL))
        self.assertEqual(v["season_block"], [])
        self.assertEqual(v["current"]["season"], 2026)
        self.assertAlmostEqual(v["current"]["z"], -1.6)
        self.assertAlmostEqual(v["seasons"][2026]["z"], -1.6)       # still in the season table
        self.assertEqual(v["rule"], P.RULE)
        self.assertTrue(P.adopt(per)["adopt"])

    def test_2_one_clearly_worse_season_is_a_guard_on_every_path(self):
        """Round 3 (owner, 25 Dec 2026): one season clearly worse is remembered, not a veto."""
        for season in (2026, 2023):
            for small in (False, True):
                per = self.clear(season, small)
                v = P.verdict(per)
                self.assertGreater(v["pooled"]["z"], P.SE_BAR)
                self.assertTrue(v["adopt"], (season, small))
                self.assertEqual(v["path"], P.PATH_SMALL if small else P.PATH_STRICT)
                self.assertEqual((v["verdict"], v["guard"]), ("adopt with guard", {"season": season, "z": -2.1}))
                self.assertEqual([b["season"] for b in v["season_block"]], [season])
                self.assertAlmostEqual(v["season_block"][0]["z"], -2.1)
                self.assertFalse(v["watch"])
            # sound path: pooled and targeted rows fine, a reason given, one season clearly worse
            level = {s: cmp(0.0, 0.02) for s in P.ADOPT_SEASONS}
            level[season] = cmp(-0.042, 0.02)
            v = P.verdict(level, subset={"gain": 0.0, "se": 0.02, "z": 0.0, "n": 300}, sound="models something real")
            self.assertGreaterEqual(v["pooled"]["z"], P.SOUND_Z)
            self.assertEqual((v["adopt"], v["path"], v["guard"]), (True, P.PATH_SOUND, {"season": season, "z": -2.1}))
        # z exactly -2.0 does not block
        per = {s: cmp(0.06, 0.02) for s in P.ADOPT_SEASONS}
        per[2026] = {**cmp(-0.04, 0.02), "z": -2.0}
        v = P.verdict(per)
        self.assertEqual(v["season_block"], [])
        self.assertTrue(v["adopt"], v["small_win"])
        self.assertEqual((v["verdict"], v["guard"]), ("adopt", None))

    def test_3_seasons_won_or_tied_scale_with_the_seasons_scored(self):
        self.assertEqual([P.seasons_needed(n) for n in (6, 5, 4, 3, 2, 1)], [4, 4, 3, 2, 2, 1])
        self.assertEqual(P.seasons_needed(6), P.MIN_SEASONS)
        lose = cmp(-0.03, 0.02)                         # z -1.5: lost, not clearly worse
        win = cmp(0.2, 0.02)
        for n, need in ((6, 4), (5, 4), (4, 3), (3, 2)):
            years = tuple(range(CURRENT_LAST - n + 1, CURRENT_LAST + 1))
            for k in range(n + 1):
                per = {y: (win if i < k else lose) for i, y in enumerate(reversed(years))}   # 2026 always a win if k
                v = P.verdict(per, seasons=years)
                if v["pooled"]["z"] is None or v["pooled"]["z"] <= P.SE_BAR:
                    continue
                self.assertEqual(v["seasons_needed"], need)
                self.assertEqual(v["adopt"], k >= need, (n, k, v["small_win"]))
        three = {y: (cmp(0.2, 0.02) if y in (2021, 2023, 2026) else lose) for y in self.YEARS}
        four = {y: (cmp(0.2, 0.02) if y in (2021, 2023, 2025, 2026) else lose) for y in self.YEARS}
        self.assertFalse(P.verdict(three)["adopt"])
        self.assertIn("3 of 6 seasons (needs 4)", P.verdict(three)["small_win"][0])
        self.assertTrue(P.verdict(four)["adopt"])

    def test_4_sound_path_current_season_is_one_season(self):
        sub = {"gain": -0.01, "se": 0.02, "z": -0.5, "n": 400}
        per = {s: cmp(0.0015, 0.02) for s in P.ADOPT_SEASONS}      # five ties (z +0.075)
        per[2026] = cmp(-0.032, 0.02)                               # 2026 z -1.6; pooled z -0.5
        v = P.verdict(per, subset=sub, sound="models something real")
        self.assertAlmostEqual(v["pooled"]["z"], -0.5, delta=0.15)
        self.assertEqual((v["adopt"], v["path"]), (True, P.PATH_SOUND), v["reasons"])
        # only 3 seasons at z >= -1, none below -2: the sound path has no season count (round 2,
        # chief of staff review of 24 Dec 2026), so it still adopts; the count binds the other paths
        for s in (2024, 2025):
            per[s] = cmp(-0.024, 0.02)                              # z -1.2
        for s in (2021, 2022, 2023):
            per[s] = cmp(0.02, 0.02)                                # z +1, keeps pooled near level
        v = P.verdict(per, subset=sub, sound="models something real")
        self.assertGreaterEqual(v["pooled"]["z"], P.SOUND_Z)
        self.assertEqual(v["wins_or_ties"], 3)
        self.assertEqual((v["adopt"], v["path"]), (True, P.PATH_SOUND), v["reasons"])
        self.assertFalse(any("3 of 6" in r for r in v["reasons"]), v["reasons"])
        self.assertFalse(v["season_count_ok"])

    def test_5_no_current_rows_fails_and_negative_gain_with_se_zero_blocks(self):
        per = {s: cmp(0.06, 0.02) for s in P.ADOPT_SEASONS if s != 2026}
        for v in (P.verdict(per), P.verdict(per, subset={"gain": 0.0, "se": 0.02, "z": 0.0, "n": 300}, sound="real")):
            self.assertFalse(v["adopt"])
            self.assertIsNone(v["current"])
            self.assertIn("no 2026 rows", v["small_win"])
            self.assertIn("no 2026 rows", v["reasons"])
        per = {s: cmp(0.06, 0.02) for s in P.ADOPT_SEASONS}
        per[2024] = {"gain": -0.01, "se": 0, "z": None, "mae_a": 4.0, "mae_b": 4.01, "n": 500, "pct": -0.0025}
        v = P.verdict(per)
        self.assertEqual(v["season_block"], [{"season": 2024, "z": None, "gain": -0.01}])
        self.assertEqual(v["guard"], {"season": 2024, "z": None})     # it counts as the one season clearly worse
        per[2022] = dict(per[2024])
        self.assertFalse(P.verdict(per)["adopt"])                     # and with another, two block

    OLD_VERDICT_KEYS = {"adopt", "path", "two_se", "small_win", "reasons", "pooled", "wins_or_ties", "subset",
                        "sound", "seasons", "registry", "watch", "realised_factor", "expected_realised"}
    OLD_ADOPT_KEYS = {"adopt", "reasons", "pooled", "wins_or_ties", "seasons", "path", "small_win", "watch",
                      "expected_realised", "realised_factor"}
    NEW_KEYS = {"season_block", "seasons_needed", "current", "rule"}

    def test_6_every_old_key_is_still_there(self):
        for per in (seasons(), self.mild_2026(), self.clear(2023)):
            v, a = P.verdict(per), P.adopt(per)
            self.assertLessEqual(self.OLD_VERDICT_KEYS | self.NEW_KEYS, set(v))
            self.assertLessEqual(self.OLD_ADOPT_KEYS | self.NEW_KEYS, set(a))
            for k in self.NEW_KEYS:
                self.assertEqual(a[k], v[k])
            self.assertEqual(v["seasons_needed"], 4)

    def test_7_still_holds_is_unchanged(self):
        per = {s: cmp(0.03, 0.01) for s in P.ADOPT_SEASONS}
        per[2026] = cmp(-0.03, 0.01)                                 # one season at z -3
        per[2025] = cmp(-0.03, 0.01)                                 # and another
        self.assertGreaterEqual(P.pooled(per)["z"], P.HOLD_Z)
        self.assertTrue(P.still_holds(per))
        self.assertFalse(P.verdict(per)["adopt"])                    # it would not adopt anew, but it stays

    def test_9_sound_path_has_no_season_count(self):
        """Round 2 (registry season_rule_r2, primary sound_block_only_one_season_check): sound path =
        a reason, pooled and targeted-rows z >= -1, no season below SEASON_BLOCK_Z; no count."""
        win, lose = cmp(0.03, 0.02), cmp(-0.03, 0.02)              # z +1.5 and z -1.5 (lost, not clearly worse)
        per = {y: (win if y in (2021, 2023, 2025) else lose) for y in self.YEARS}   # 3 of 6, 2026 lost
        sub = {"gain": 0.0, "se": 0.02, "z": 0.0, "n": 300}
        v = P.verdict(per, subset=sub, sound="models something real")
        self.assertEqual(v["wins_or_ties"], 3)
        self.assertGreaterEqual(v["pooled"]["z"], P.SOUND_Z)
        self.assertEqual(v["season_block"], [])
        self.assertEqual((v["adopt"], v["path"], v["reasons"]), (True, P.PATH_SOUND, []))
        self.assertFalse(v["watch"])
        # the same numbers with no reason: not adopted; the 2-SE and small-win reasons name the count
        v = P.verdict(per, subset=sub)
        self.assertFalse(v["adopt"])
        for key in ("two_se", "small_win"):
            self.assertTrue(any("3 of 6 seasons (needs 4)" in r for r in v[key]), (key, v[key]))
        self.assertEqual(v["reasons"], ["no sound-path reason given"])
        # one season at z -2.1 is a guard on the sound path (round 3); two block; exactly -2.0 is nothing
        for season in (2022, 2026):
            bad = dict(per)
            bad[season] = cmp(-0.042, 0.02)                         # z -2.1
            v = P.verdict(bad, subset=sub, sound="models something real")
            self.assertGreaterEqual(v["pooled"]["z"], P.SOUND_Z)
            self.assertEqual((v["adopt"], v["guard"]), (True, {"season": season, "z": -2.1}), season)
            bad[2024 if season == 2022 else 2021] = cmp(-0.042, 0.02)
            bad[2023] = cmp(0.08, 0.02)                             # keeps pooled z >= -1
            v = P.verdict(bad, subset=sub, sound="models something real")
            self.assertGreaterEqual(v["pooled"]["z"], P.SOUND_Z)
            self.assertFalse(v["adopt"], season)
            self.assertEqual(len([r for r in v["reasons"] if "clearly worse (z -2.1, below -2)" in r]), 2)
            edge = dict(per)
            edge[season] = {**cmp(-0.04, 0.02), "z": -2.0}
            v = P.verdict(edge, subset=sub, sound="models something real")
            self.assertEqual((v["adopt"], v["path"]), (True, P.PATH_SOUND), (season, v["reasons"]))
        # no current-season rows (a broken frame): fails on every path, sound included
        gone = {y: d for y, d in per.items() if y != 2026}
        v = P.verdict(gone, subset=sub, sound="models something real")
        self.assertFalse(v["adopt"])
        for key in ("two_se", "small_win", "reasons"):
            self.assertIn("no 2026 rows", v[key])

    def test_10_season_check_is_one_method(self):
        self.assertEqual(P.season_check({2021: -2.1, 2022: -2.0, 2023: None, 2024: 0.4}),
                         [{"season": 2021, "z": -2.1, "gain": None}])
        self.assertEqual(P.season_check({}), [])
        self.assertEqual(P.season_check({2026: cmp(-0.042, 0.02), 2021: cmp(0.0, 0.02),
                                         2022: {"gain": -1.0, "z": -9.0, "n": 0}}),
                         [{"season": 2026, "z": -2.1, "gain": -0.042}])          # no rows: no evidence
        self.assertTrue(P.clearly_worse(-2.01))
        self.assertFalse(P.clearly_worse(-2.0))
        self.assertFalse(P.clearly_worse(None))
        old = P.SEASON_BLOCK_Z
        try:                                                         # the cut is read at call time
            P.SEASON_BLOCK_Z = -1.0
            self.assertEqual([b["season"] for b in P.season_check({2021: -1.5})], [2021])
        finally:
            P.SEASON_BLOCK_Z = old

    def test_11_every_verdict_reads_the_cut_from_protocol(self):
        """protocol.verdict, own_model.switch_verdict and returns_fit's week and later verdicts read
        one season check (protocol.season_check / SEASON_BLOCK_Z): moving the cut moves all four."""
        import own_model as OM
        import returns_fit as RF
        per = {s: cmp(0.01, 0.02) for s in P.ADOPT_SEASONS}
        per[2026] = per[2025] = cmp(-0.03, 0.02)                     # two seasons at z -1.5
        sub = {"gain": 0.0, "se": 0.02, "z": 0.0, "n": 300}
        week = {"n": 100, "vs_today": {"brier_gain": 0.1, "z": 3.0},
                "by_season": {2025: {"vs_today": {"z": -1.5}}, 2026: {"vs_today": {"z": -1.5}}}}
        later = {"n": 100, "z": 0.5, "z_now": -1.5, "z_seasons": {2024: 0.2, 2025: -1.5, 2026: -1.5}}
        def all_four():
            return (P.verdict(per, subset=sub, sound="real")["adopt"], OM.switch_verdict(per)["switch"],
                    RF.week_verdict(week), RF.later_verdict(later))
        self.assertEqual(all_four(), (True, True, True, True))
        old = P.SEASON_BLOCK_Z
        try:
            P.SEASON_BLOCK_Z = -1.0
            self.assertEqual(all_four(), (False, False, False, False))
        finally:
            P.SEASON_BLOCK_Z = old
        self.assertEqual(all_four(), (True, True, True, True))
        import ast
        import inspect                                               # no second copy of the cut
        for fn in (OM.switch_verdict, RF.week_verdict, RF.later_verdict, RF.season_zs):
            tree = ast.parse(inspect.getsource(fn).lstrip())
            neg = [n for n in ast.walk(tree) if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub)
                   and isinstance(n.operand, ast.Constant) and n.operand.value in (1, 2)]
            self.assertEqual(neg, [], fn.__name__)                   # no literal -1 / -2 season bar
        for fn in (OM.switch_verdict, RF._guarded):
            self.assertIn("P.season_check(", inspect.getsource(fn), fn.__name__)
            self.assertIn("P.season_guard(", inspect.getsource(fn), fn.__name__)
        for fn in (RF.week_verdict_detail, RF.later_verdict_detail):
            self.assertIn("_guarded(", inspect.getsource(fn), fn.__name__)

    def test_12_points_blocks_carry_every_season(self):
        """returns_fit._pts_vs carries each scored season's z (z_seasons); z_now is the current one's."""
        import returns_fit as RF
        recs = []
        for s in (2023, 2026):
            for i in range(40):
                a = float(i % 7)
                recs.append({"season": s, "cluster": f"{s}-{i // 2}", "actual_later": a,
                             "today_later": a + (1.0 if i % 3 else -0.5),
                             "family_later": a + ((1.6 if i % 2 else 0.2) if s == 2026 else 0.3)})
        b = RF._pts_vs(recs, "family", "today")
        self.assertEqual(set(b["z_seasons"]), {2023, 2026})
        self.assertEqual(b["z_now"], b["z_seasons"][2026])
        self.assertIsNotNone(b["z_now"])                     # each season's z is computed, not left blank
        self.assertGreater(b["z_seasons"][2023], 0)          # 2023: the family's flat 0.3 beats today's 1.0 / 0.5
        self.assertEqual(RF.season_zs(b), b["z_seasons"])

    def test_8_guard_the_rule_is_not_reverted(self):
        self.assertEqual(P.SEASON_BLOCK_Z, -2.0)
        self.assertEqual(P.RULE, "season-guard-r3-2026-12-25")   # round 3 wording (owner, 25 Dec 2026)
        self.assertTrue(P.verdict(self.mild_2026())["adopt"])
        self.assertEqual(P.verdict(self.clear(2026))["verdict"], "adopt with guard")
        self.assertEqual(P.verdict(self.clear(2023))["verdict"], "adopt with guard")



class SeasonGuard(unittest.TestCase):
    """Round 3 (owner, 25 Dec 2026; reports/one_season_blocks.md section 2; P.season_guard): one season
    clearly worse is remembered, not a veto. Two or more block; so does exactly one that is the latest
    complete season (current - 1) with a measured cause."""

    SUB = {"gain": 0.0, "se": 0.02, "z": 0.0, "n": 300}
    CAUSE = {2025: -2.4, 2026: -1.3}           # a pre-named subset: below -2 in 2025 and below -1 in 2026

    @staticmethod
    def frames(season):
        """{path: (per_season, kwargs)}: every other condition met, `season` at z -2.1."""
        strict = {s: cmp(0.06, 0.02) for s in P.ADOPT_SEASONS}
        small = {s: cmp(0.012, 0.002) for s in P.ADOPT_SEASONS}
        sound = {s: cmp(0.0, 0.02) for s in P.ADOPT_SEASONS}
        strict[season], small[season], sound[season] = cmp(-0.042, 0.02), cmp(-0.0042, 0.002), cmp(-0.042, 0.02)
        return {P.PATH_STRICT: (strict, {}), P.PATH_SMALL: (small, {}),
                P.PATH_SOUND: (sound, {"subset": SeasonGuard.SUB, "sound": "models something real"})}

    def test_one_season_adopts_with_guard_on_each_path(self):
        for season in (2021, 2025, 2026):
            for path, (per, kw) in self.frames(season).items():
                v = P.verdict(per, **kw)
                self.assertEqual((v["adopt"], v["path"], v["verdict"], v["season_guard"]),
                                 (True, path, "adopt with guard", "guard"), (season, path, v["reasons"]))
                self.assertEqual(v["guard"]["season"], season)
                self.assertAlmostEqual(v["guard"]["z"], -2.1)

    def test_two_seasons_block_each_path(self):
        for path, (per, kw) in self.frames(2023).items():
            per = dict(per)
            per[2021] = per[2023]
            v = P.verdict(per, **kw)
            self.assertEqual((v["adopt"], v["guard"], v["season_guard"], v["verdict"]),
                             (False, None, "blocked", "not adopted"), path)

    def test_latest_complete_season_with_a_measured_cause_blocks(self):
        for path, (per, kw) in self.frames(2025).items():
            v = P.verdict(per, cause=self.CAUSE, **kw)
            self.assertEqual((v["adopt"], v["guard"]), (False, None), path)
            fails = v["reasons"] if path == P.PATH_SOUND else v["small_win"]
            self.assertTrue(any("latest complete season, with a measured cause" in r for r in fails), (path, fails))
            for cause in (None, {}, {2025: -2.4, 2026: -0.5}, {2025: -1.9, 2026: -1.3}, {2025: -2.4}):
                v = P.verdict(per, cause=cause, **kw)          # no cause, current subset -0.5, season subset -1.9
                self.assertEqual((v["adopt"], v["guard"]["season"]), (True, 2025), (path, cause))
        for season in (2023, 2026):                            # not the latest complete season: a cause does not block
            for path, (per, kw) in self.frames(season).items():
                v = P.verdict(per, cause={season: -2.4, 2026: -1.3}, **kw)
                self.assertEqual((v["adopt"], v["guard"]["season"]), (True, season), (season, path))
        self.assertTrue(P.cause_measured({"2025": {"gain": -1, "z": -2.5, "n": 9}, "2026": -1.01}, 2025, 2026))
        self.assertFalse(P.cause_measured({2025: -2.0, 2026: -3.0}, 2025, 2026))     # exactly -2: no
        self.assertFalse(P.cause_measured({2025: -3.0, 2026: -1.0}, 2025, 2026))     # exactly -1: no

    def test_the_count_is_not_loosened(self):
        lose = cmp(-0.03, 0.02)                                # z -1.5: lost, not clearly worse
        per = {s: cmp(0.2, 0.02) for s in P.ADOPT_SEASONS}
        per[2022], per[2024], per[2023] = lose, lose, cmp(-0.042, 0.02)   # 3 of 6, one season at z -2.1
        v = P.verdict(per)
        self.assertGreater(v["pooled"]["z"], P.SE_BAR)
        self.assertEqual((v["adopt"], v["wins_or_ties"], v["guard"]), (False, 3, None))
        for key in ("two_se", "small_win"):
            self.assertTrue(any("3 of 6 seasons (needs 4)" in r for r in v[key]), v[key])
        self.assertFalse(v["watch"])

    def test_watch_still_needs_no_season_clearly_worse(self):
        per = {s: cmp(0.014, 0.02) for s in P.ADOPT_SEASONS}        # pooled z about 1.7: the watch band
        v = P.verdict(per)
        self.assertEqual((v["adopt"], v["watch"]), (False, True))
        per[2022] = cmp(-0.06, 0.02)                                # one season at z -3: no watch, as before the guard
        per[2023] = per[2024] = cmp(0.05, 0.02)
        v = P.verdict(per)
        self.assertTrue(P.WATCH_Z <= v["pooled"]["z"] <= P.SE_BAR, v["pooled"]["z"])
        self.assertEqual((v["adopt"], v["watch"]), (False, False))

    def test_exactly_the_cut_is_no_season(self):
        for path, (per, kw) in self.frames(2023).items():
            per = dict(per)
            per[2023] = {**per[2023], "z": -2.0}
            v = P.verdict(per, **kw)
            self.assertEqual((v["adopt"], v["verdict"], v["guard"], v["season_block"]), (True, "adopt", None, []), path)

    def test_season_guard_alone(self):
        self.assertEqual(P.season_guard([]), {"state": "none", "guard": None, "fails": []})
        g = P.season_guard([{"season": 2022, "z": -2.4, "gain": -0.1}])
        self.assertEqual((g["state"], g["guard"]), ("guard", {"season": 2022, "z": -2.4}))
        g = P.season_guard([{"season": 2022, "z": -2.4, "gain": None}, {"season": 2024, "z": -2.1, "gain": None}])
        self.assertEqual((g["state"], len(g["fails"])), ("blocked", 2))
        g = P.season_guard([{"season": 2025, "z": -2.4, "gain": None}], 2026, {2025: -2.2, 2026: -1.5})
        self.assertEqual(g["state"], "blocked")

    def test_switch_and_hurt_verdicts_return_the_same_season(self):
        import own_model as OM
        import returns_fit as RF
        per = {s: cmp(0.0, 0.02) for s in P.ADOPT_SEASONS}
        per[2023] = cmp(-0.042, 0.02)                          # z -2.1
        zs = {s: P._z(d) for s, d in per.items()}
        v = P.verdict(per, subset=self.SUB, sound="real")
        sw = OM.switch_verdict(per)
        week = {"n": 100, "vs_today": {"brier_gain": 0.1, "z": 1.0},
                "by_season": {s: {"vs_today": {"z": z}} for s, z in zs.items()}}
        later = {"n": 100, "z": 0.2, "z_now": zs[2026], "z_seasons": zs}
        wd, ld = RF.week_verdict_detail(week), RF.later_verdict_detail(later)
        self.assertEqual((sw["switch"], sw["verdict"]), (True, "switch with guard"))
        self.assertEqual((wd["ok"], ld["ok"], RF.week_verdict(week), RF.later_verdict(later)), (True, True, True, True))
        self.assertEqual(v["guard"], sw["guard"])
        self.assertEqual(sw["guard"], wd["guard"])
        self.assertEqual(wd["guard"], ld["guard"])
        self.assertEqual(sw["guard"]["season"], 2023)
        # two seasons: every one blocks; a cause on the latest complete season: every one blocks
        per2 = {**per, 2021: cmp(-0.042, 0.02)}
        zs2 = {**zs, 2021: -2.1}
        wk2 = dict(week, by_season={s: {"vs_today": {"z": z}} for s, z in zs2.items()})
        self.assertEqual((OM.switch_verdict(per2)["switch"], RF.week_verdict(wk2),
                          RF.later_verdict(dict(later, z_seasons=zs2))), (False, False, False))
        per3, zs3 = {**per, 2023: cmp(0.0, 0.02), 2025: cmp(-0.042, 0.02)}, {**zs, 2023: 0.0, 2025: -2.1}
        wk3 = dict(week, by_season={s: {"vs_today": {"z": z}} for s, z in zs3.items()})
        self.assertEqual((OM.switch_verdict(per3, cause=self.CAUSE)["switch"],
                          RF.week_verdict_detail(wk3, cause=self.CAUSE)["ok"],
                          RF.later_verdict_detail(dict(later, z_seasons=zs3), cause=self.CAUSE)["ok"]),
                         (False, False, False))
        self.assertEqual(OM.switch_verdict(per3)["guard"]["season"], 2025)
        big = {**per, 2021: cmp(-0.5, 0.4), 2022: cmp(-0.5, 0.4)}                # pooled loss over 0.5%: no switch, no guard
        sw = OM.switch_verdict(big)
        self.assertEqual((sw["switch"], sw["guard"], sw["verdict"]), (False, None, "no switch"))
        # under the row minimum: no verdict at all
        self.assertIsNone(RF.week_verdict_detail({"n": 3}))
        self.assertIsNone(RF.later_verdict({"n": 3}))

    def test_hurt_served_table_writes_the_guard_beside_served(self):
        import returns_fit as RF
        def blk(zs, gain=0.05):
            return {"n": 90, "played": 30, "said": 0.4, "today": {"brier": 0.3}, "family": {"brier": 0.25},
                    "vs_today": {"brier_gain": gain, "z": 1.4}, "by_season": {s: {"vs_today": {"z": z}} for s, z in zs.items()}}
        ok = {2021: 0.8, 2022: 0.5, 2023: 1.2, 2024: 1.9, 2025: 0.3, 2026: -0.2}
        res = {"stand_in": "x", "every_injury": blk(ok), "by_body": {"knee": blk(ok)},
               "by_pos": {"QB": blk({**ok, 2025: -2.57}), "RB": blk({**ok, 2025: -2.5, 2022: -2.2})},
               "points_later": {"by_body": {"knee": {"n": 90, "mae_base": 3, "mae_new": 2.9, "pct": 1, "z": 0.5,
                                                     "z_now": 0.1, "z_seasons": {**ok, 2023: -2.3}}}}}
        t = RF.hurt_served_table(res)
        qb, rb = t["week"]["pos"]["QB"], t["week"]["pos"]["RB"]
        self.assertEqual((qb["served"], qb["guard"]), (True, {"season": 2025, "z": -2.57}))
        self.assertEqual((rb["served"], "guard" in rb), (False, False))
        self.assertNotIn("guard", t["week"]["body"]["knee"])
        self.assertEqual((t["later"]["table"]["knee"]["passes"], t["later"]["table"]["knee"]["guard"]),
                         (True, {"season": 2023, "z": -2.3}))

CURRENT_LAST = P.CURRENT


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



def zcmp(z, se=0.02, mae=4.0, n=500):
    """A paired comparison with exactly this z."""
    return cmp(z * se, se, mae, n)


class Seeds(unittest.TestCase):
    """Three seeds by default for retrained arms (owner, 27 Dec 2026: "Build both (Recommended)";
    reports/harness_review.md R4; registered in reports/registry/harness_seeds_20261227.jsonl)."""

    def merged(self, zs, season=2023):
        by_seed = {}
        for i, z in enumerate(zs):
            ps = {s: zcmp(2.5) for s in P.ADOPT_SEASONS}
            ps[season] = zcmp(z)
            by_seed[i] = ps
        return P.seed_merge(by_seed)

    def test_default_seeds_is_three(self):
        self.assertEqual(P.DEFAULT_SEEDS, 3)

    def test_one_seed_below_the_cut_does_not_block(self):
        ps = self.merged((-2.3, -1.0, -1.0))
        self.assertEqual(ps[2023]["seed_z"], [-2.3, -1.0, -1.0])
        self.assertEqual(P.season_check(ps), [])
        self.assertEqual(P.verdict(ps)["season_guard"], "none")

    def test_every_seed_below_the_cut_blocks_and_carries_seed_z(self):
        ps = self.merged((-2.3, -2.1, -2.6))
        b = P.season_check(ps)
        self.assertEqual(len(b), 1)
        self.assertEqual(b[0]["season"], 2023)
        self.assertEqual(b[0]["seed_z"], [-2.6, -2.3, -2.1])
        self.assertAlmostEqual(b[0]["z"], -2.3)
        v = P.verdict(ps)
        self.assertEqual(v["season_guard"], "guard")
        self.assertEqual(v["seasons"][2023]["seed_z"], [-2.6, -2.3, -2.1])
        self.assertIn("seeds -2.6 to -2.1, 3", P.season_block_reason(b[0]))

    def test_exactly_the_cut_on_one_seed_does_not_block(self):
        self.assertEqual(P.season_check(self.merged((-2.0, -2.3, -2.6))), [])
        self.assertEqual(P.season_check(self.merged((-2.0,))), [])

    def test_two_seasons_on_every_seed_block(self):
        by_seed = {}
        for i, (a, b) in enumerate(((-2.3, -2.4), (-2.1, -2.2), (-2.6, -3.0))):
            ps = {s: zcmp(2.5) for s in P.ADOPT_SEASONS}
            ps[2022], ps[2024] = zcmp(a), zcmp(b)
            by_seed[i] = ps
        self.assertEqual(P.verdict(P.seed_merge(by_seed))["season_guard"], "blocked")

    def test_seed_merge_picks_the_median_seed(self):
        a, b, c = zcmp(-1.0, se=0.01), zcmp(-2.3, se=0.02), zcmp(0.5, se=0.03)
        m = P.seed_merge({7: {2023: a}, 8: {2023: b}, 9: {2023: c}})
        self.assertEqual(m[2023]["se"], 0.01)
        self.assertEqual(m[2023]["seed_z"], [-2.3, -1.0, 0.5])
        even = P.seed_merge({1: {2023: zcmp(-1.0)}, 2: {2023: zcmp(-2.0)}, 3: {2023: zcmp(1.0)},
                             4: {2023: zcmp(2.0)}})
        self.assertAlmostEqual(even[2023]["z"], -1.0)      # the lower middle of an even count
        one = P.seed_merge({0: {2023: a, 2024: b}})
        self.assertEqual(one[2023]["seed_z"], [-1.0])
        self.assertEqual({k: v for k, v in one[2023].items() if k != "seed_z"}, a)
        gap = P.seed_merge({0: {2023: a, 2024: b}, 1: {2023: c}, 2: {2023: a, 2024: {"n": 0}}})
        self.assertEqual(gap[2024]["seed_z"], [-2.3])       # missing or empty seasons add no z
        self.assertEqual(P.season_check(gap), [{"season": 2024, "z": -2.3, "gain": b["gain"]}])

    def test_seed_spread_text(self):
        self.assertEqual(P.seed_spread({"z": -1.0, "seed_z": [-2.3, -1.0, -1.0]}), "z -1.0 (seeds -2.3 to -1.0, 3)")
        self.assertEqual(P.seed_spread({"z": -1.0}), "z -1.0")
        self.assertEqual(P.seed_spread({"z": -1.0, "seed_z": [-1.0]}), "z -1.0")
        lines = P.season_line(self.merged((-2.3, -1.0, -1.0)))
        self.assertEqual(len(lines), len(P.ADOPT_SEASONS))
        self.assertTrue(any(l.startswith("2023: ") and l.endswith("(seeds -2.3 to -1.0, 3)") for l in lines))

    def test_register_stores_seeds_only_for_refitting_arms(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "run.jsonl"
            old = {"at": "2026-12-01T00:00:00+00:00", "commit": None, "idea": "old", "kind": "register",
                   "primary": True, "spec": "s", "variant": "v"}
            path.write_text(json.dumps(old) + "\n")
            reg = P.Registry(path)
            self.assertIsNone(reg.entry("old", "v")["seeds"])          # an old file loads
            self.assertEqual(reg.register("trees", "a", "s", refits=True)["seeds"], 3)
            self.assertEqual(reg.register("trees5", "a", "s", seeds=5, refits=True)["seeds"], 5)
            plain = reg.register("lin", "a", "s")
            self.assertNotIn("seeds", plain)
            with self.assertRaises(ValueError):
                reg.register("bad", "a", "s", seeds=0)
            lines = [json.loads(x) for x in path.read_text().splitlines()]
            self.assertNotIn("seeds", lines[3])
            self.assertEqual(sorted(lines[3]), sorted(old))             # a plain line is written as before
            again = P.Registry(path)
            self.assertEqual(again.entry("trees", "a")["seeds"], 3)
            self.assertIsNone(again.entry("lin", "a")["seeds"])
            tab = P.registry_table(path)
            self.assertIn("| primary, 3 seeds |", tab)
            self.assertIn("| lin | a | primary | s |", tab)

    def test_fewer_seeds_than_registered_is_said_never_refused(self):
        entry = {"idea": "i", "variant": "v", "primary": True, "registered_at": "2026-12-01", "seeds": 3,
                 "result_at": None}
        ps = {s: zcmp(2.5) for s in P.ADOPT_SEASONS}
        v = P.verdict(ps, registry_entry=entry)
        self.assertTrue(v["adopt"])
        self.assertEqual(v["seeds"], {"registered": 3, "run": 1})
        full = P.verdict(self.merged((2.5, 2.4, 2.6)), registry_entry=entry)
        self.assertNotIn("seeds", full)

    def test_single_seed_control_equals_origin_main(self):
        import importlib.util
        import subprocess
        import tempfile
        try:
            r = subprocess.run(["git", "show", "origin/main:scripts/protocol.py"], cwd=ROOT,
                               capture_output=True, text=True, timeout=30)
        except (OSError, subprocess.SubprocessError):
            self.skipTest("git unavailable")
        if r.returncode != 0 or "def season_check" not in r.stdout:
            self.skipTest("origin/main not available")
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "protocol_main.py"
            f.write_text(r.stdout)
            spec = importlib.util.spec_from_file_location("protocol_main", f)
            M = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(M)
        fixtures = [
            seasons(), seasons(y2023=zcmp(-2.3)), seasons(y2023=zcmp(-2.3), y2025=zcmp(-2.1)),
            seasons(y2026=zcmp(-2.0)), seasons(y2024=cmp(-0.01, 0.0)), seasons(y2022={"n": 0}),
            seasons(y2025=zcmp(-2.4), y2026=zcmp(-1.5)),
            {s: cmp(0.004, 0.0035) for s in P.ADOPT_SEASONS},
        ]
        plain = [{2021: -2.5, 2022: None, 2023: -2.0, 2024: 1.0}, {2025: -3.0}, {}]
        cause = {2025: -2.5, 2026: -1.5}
        for ps in fixtures + plain:
            self.assertEqual(P.season_check(ps), M.season_check(ps))
            self.assertEqual(P.season_guard(P.season_check(ps)), M.season_guard(M.season_check(ps)))
            self.assertEqual(P.season_guard(P.season_check(ps), cause=cause),
                             M.season_guard(M.season_check(ps), cause=cause))
        for ps in fixtures:
            reg = {"idea": "i", "variant": "v", "primary": True, "registered_at": "2026-12-01", "result_at": None}
            for kw in ({}, {"sound": "real"}, {"subset": zcmp(-0.5), "sound": "real"}, {"cause": cause},
                       {"registry_entry": reg}, {"registry_entry": dict(reg, primary=False)}):
                a = P.verdict(copy.deepcopy(ps), **kw)
                b = M.verdict(copy.deepcopy(ps), **kw)
                self.assertEqual(json.dumps(a, sort_keys=True, default=str),
                                 json.dumps(b, sort_keys=True, default=str))


if __name__ == "__main__":
    unittest.main()
