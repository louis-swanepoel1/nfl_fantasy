"""The wide window's pooled-only seasons in scripts/protocol.py (idea qkd_window: QB, K and DEF 2013-26 with every
season before 2021 pooled only; RB, WR and TE 2021-26 as today). The change is recorded as
reports/longer_history_protocol.patch and applied; scripts/dev/longhist/patched.load() returns protocol itself.

Standard library; in the offline suites (OFFLINE_TESTS). "Today's" protocol (OLD) is scripts/protocol.py with the
stored patch reverse-applied in a temp dir, so the default-unchanged checks compare against the real old code.
"""
import copy
import importlib.util
import random
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "dev" / "longhist"))

import patched  # noqa: E402
import protocol as P  # noqa: E402

PP = patched.load()
POSITIONS = ("QB", "RB", "WR", "TE", "K", "DEF")


def load_old():
    """scripts/protocol.py with the stored patch reverse-applied: the protocol before pooled-only seasons."""
    tmp = Path(tempfile.mkdtemp(prefix="protocol_old_"))
    try:
        (tmp / "scripts").mkdir()
        shutil.copy2(ROOT / "scripts" / "protocol.py", tmp / "scripts" / "protocol.py")
        r = subprocess.run(["git", "apply", "-R", str(patched.PATCH)], cwd=tmp, capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError(f"the stored patch does not reverse-apply: re-cut it ({r.stderr.strip()[:200]})")
        spec = importlib.util.spec_from_file_location("protocol_old", tmp / "scripts" / "protocol.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


try:
    OLD = load_old()
    OLD_ERROR = None
except RuntimeError as e:          # protocol.py changed under the stored patch: the OLD comparisons fail, the rest run
    OLD, OLD_ERROR = None, str(e)


class NeedsOld:
    def setUp(self):
        if OLD is None and any(k in self._testMethodName for k in OLD_TESTS):
            self.fail(OLD_ERROR)


OLD_TESTS = ("equals_today", "default_unchanged", "rb_wr_te_wide_is_today", "season_check_direct",
             "patched_is_protocol", "random_default_unchanged")


def cmp(gain, se, n=500, mae=5.0):
    return {"gain": gain, "se": se, "z": round(gain / se, 2) if se else None, "n": n, "mae_a": mae,
            "mae_b": mae - gain, "pct": gain / mae}


def frame(z_by_season, se=0.02):
    return {s: cmp(z * se, se) for s, z in z_by_season.items()}


def strip(v):
    v = dict(v)
    v.pop("pooled_only", None)
    return v


WIDE_QB = tuple(range(2013, 2027))
GOOD = {s: 3.0 for s in WIDE_QB}          # every season clearly better: 2-SE path


class PooledOnly(NeedsOld, unittest.TestCase):
    def wide(self, per, seasons=WIDE_QB, **kw):
        return PP.verdict(per, seasons=seasons, pooled_only=PP.pooled_only_seasons(seasons), **kw)

    def test_pre2021_bad_season_never_blocks(self):
        for bad in ({2015: -3.0}, {2015: -8.0}, {2014: -5.0, 2018: -4.0}):
            per = frame({**GOOD, **bad})
            v = self.wide(per)
            self.assertTrue(v["adopt"], v)
            self.assertEqual((v["verdict"], v["season_guard"], v["guard"]), ("adopt", "none", None))
            self.assertEqual((v["season_block"], v["two_se"], v["small_win"], v["reasons"]), ([], [], [], []))
            self.assertTrue(set(bad) <= set(v["pooled_only"]))
            self.assertEqual(v["pooled_only"], list(range(2013, 2021)))

    def test_one_pre2021_and_one_2021_on_is_the_guard_alone(self):
        for late in (2021, 2022, 2026):
            per = frame({**GOOD, 2016: -4.0, late: -3.0})
            v = self.wide(per)
            self.assertEqual([b["season"] for b in v["season_block"]], [late])
            self.assertEqual((v["adopt"], v["verdict"], v["season_guard"]), (True, "adopt with guard", "guard"))
            self.assertEqual(v["guard"], {"season": late, "z": -3.0})
            self.assertEqual(v["two_se"], [])
            # without pooled_only the same frame is a two-season block
            self.assertEqual(PP.verdict(per, seasons=WIDE_QB)["season_guard"], "blocked")

    def test_same_season_at_2021_on_behaves_as_today(self):
        six = {s: 3.0 for s in P.ADOPT_SEASONS}
        for bad in ({2022: -3.0}, {2025: -3.0}, {2022: -3.0, 2024: -2.5}, {2026: -3.0}):
            for cause in (None, {2025: -3.0, 2026: -1.5}):
                today = P.verdict(frame({**six, **bad}), cause=cause)
                v = self.wide(frame({**GOOD, **bad}), cause=cause)
                for key in ("adopt", "path", "verdict", "season_guard", "guard", "seasons_needed", "watch",
                            "season_count_ok"):
                    self.assertEqual(v[key], today[key], (bad, cause, key))
                self.assertEqual(v["season_block"], today["season_block"], bad)

    def test_pooled_only_season_is_never_a_guard_trigger(self):
        # a cause measured on a pre-2021 season (and the current one) changes nothing
        per = frame({**GOOD, 2020: -4.0})
        v = self.wide(per, cause={2020: -3.0, 2026: -2.0})
        self.assertEqual((v["verdict"], v["season_guard"]), ("adopt", "none"))
        # the latest complete season with a measured cause still blocks, a pre-2021 season beside it or not
        per = frame({**GOOD, 2020: -4.0, 2025: -3.0})
        v = self.wide(per, cause={2025: -3.0, 2026: -1.5})
        self.assertEqual((v["adopt"], v["season_guard"]), (False, "blocked"))
        self.assertEqual([b["season"] for b in v["season_block"]], [2025])

    def test_watch_list_ignores_pooled_only(self):
        per = frame({**{s: 0.7 for s in WIDE_QB}, 2015: -2.5})
        v = self.wide(per)
        self.assertTrue(1.5 <= v["pooled"]["z"] <= 2.0, v["pooled"])
        self.assertTrue(v["watch"])
        self.assertFalse(PP.verdict(per, seasons=WIDE_QB)["watch"])      # 2015 in the check: off the watch list

    def test_pooled_only_never_moves_seasons_needed(self):
        for seasons in (WIDE_QB, tuple(range(2013, 2026)), tuple(range(2018, 2027))):
            per = frame({s: 3.0 for s in seasons})
            v = self.wide(per, seasons=seasons)
            counted = [s for s in seasons if s >= 2021]
            self.assertEqual(v["seasons_needed"], P.seasons_needed(len(counted)), seasons)
            self.assertEqual(v["seasons_needed"], P.verdict(frame({s: 3.0 for s in counted}),
                                                            seasons=tuple(counted))["seasons_needed"])

    def test_small_win_and_sound_paths(self):
        se = 0.02
        # small win: pooled over 2 SE but under 0.5% of the error (mae large), every 2021+ season a win
        small = {s: cmp(2.6 * se, se, mae=200.0) for s in WIDE_QB}
        small[2016] = cmp(-3 * se, se, mae=200.0)
        v = self.wide(small)
        self.assertEqual((v["path"], v["verdict"]), (P.PATH_SMALL, "adopt"), v)
        moved = dict(small)
        moved[2023] = moved.pop(2016)
        moved[2016] = cmp(2.6 * se, se, mae=200.0)
        v = self.wide(moved)                    # at 2023 it is a season like today's: the guard
        self.assertEqual((v["path"], v["verdict"], v["guard"]["season"]), (P.PATH_SMALL, "adopt with guard", 2023))
        # sound: pooled about level, a pre-2021 season at z -3 is no guard; at 2024 it is the guard
        sub = {"gain": 0.0, "se": 1.0, "z": 0.0, "n": 50}
        level = {s: cmp(0.0, se) for s in WIDE_QB}
        level[2014] = cmp(-3 * se, se)
        v = self.wide(level, sound="real", subset=sub)
        self.assertEqual((v["path"], v["verdict"]), (P.PATH_SOUND, "adopt"), v)
        level2 = {s: cmp(0.0, se) for s in WIDE_QB}
        level2[2024] = cmp(-3 * se, se)
        v2 = self.wide(level2, sound="real", subset=sub)
        self.assertEqual((v2["path"], v2["guard"]["season"]), (P.PATH_SOUND, 2024))
        level2[2022] = cmp(-3 * se, se)
        level2[2015] = cmp(-3 * se, se)
        v3 = self.wide(level2, sound="real", subset=sub)
        self.assertFalse(v3["adopt"])
        self.assertTrue(any("2024" in r for r in v3["reasons"]) and any("2022" in r for r in v3["reasons"]))
        self.assertFalse(any("2015" in r for r in v3["reasons"]))

    def test_pre2021_moves_pooled_gain_and_se(self):
        base = frame({s: 1.0 for s in WIDE_QB})
        worse = copy.deepcopy(base)
        worse[2014] = cmp(-0.2, 0.08)
        a, b = self.wide(base)["pooled"], self.wide(worse)["pooled"]
        self.assertLess(b["gain"], a["gain"])
        self.assertGreater(b["se"], a["se"])
        six = PP.verdict(worse, seasons=P.ADOPT_SEASONS)["pooled"]
        self.assertEqual(six["gain"], PP.verdict(base, seasons=P.ADOPT_SEASONS)["pooled"]["gain"])

    def test_pre2021_not_in_count(self):
        # 2021-26: 3 wins, 3 losses (z -1.5: not ties) -> 3 of 6, needs 4: fails the count whatever 2013-20 do
        per = frame({**{s: 9.0 for s in range(2013, 2021)}, 2021: 3, 2022: 3, 2023: 3, 2024: -1.5, 2025: -1.5,
                     2026: -1.5})
        v = self.wide(per)
        self.assertEqual(v["seasons_needed"], 4)
        self.assertEqual(v["wins_or_ties"], 3)
        self.assertFalse(v["season_count_ok"])
        self.assertIsNone(v["path"])
        # the other reading (pre-2021 in the count: 11 of 14, needs 10) would pass
        other = PP.verdict(per, seasons=WIDE_QB)
        self.assertTrue(other["season_count_ok"])

    def test_season_check_direct(self):
        per = frame({2015: -5.0, 2022: -5.0, 2023: 1.0})
        self.assertEqual([b["season"] for b in PP.season_check(per, pooled_only=(2015,))], [2022])
        self.assertEqual([b["season"] for b in PP.season_check(per)], [2015, 2022])
        self.assertEqual(PP.season_check(per, pooled_only=()), OLD.season_check(per))
        self.assertEqual(PP.season_check({2015: -5.0, 2022: -2.5}, pooled_only=[2015]),
                         [{"season": 2022, "z": -2.5, "gain": None}])

    def test_a_season_from_2021_on_can_never_be_pooled_only(self):
        # only a season before POOLED_ONLY_BEFORE may sit outside the season check and the count: a caller
        # naming a later one is refused, never silently obeyed (it would hide a clearly worse counted season)
        per = frame({**GOOD, 2023: -5.0, 2024: -5.0})
        for po in ((2023, 2024), (2015, 2021), [2026]):
            with self.assertRaises(ValueError):
                PP.verdict(per, seasons=WIDE_QB, pooled_only=po)
            with self.assertRaises(ValueError):
                PP.season_check(per, pooled_only=po)
        self.assertEqual(PP.verdict(per, seasons=WIDE_QB, pooled_only=(2020,))["season_guard"], "blocked")

    def test_no_pooled_only_equals_today(self):
        frames = [frame({s: 3.0 for s in P.ADOPT_SEASONS}),
                  frame({2021: 3, 2022: -2.5, 2023: 3, 2024: 3, 2025: 3, 2026: 3}),
                  frame({2021: 3, 2022: -2.5, 2023: 3, 2024: -3, 2025: 3, 2026: 3}),
                  frame({2021: 0.5, 2022: 0.2, 2023: -0.3, 2024: 0.1, 2025: 0.4, 2026: -0.6}),
                  frame({2021: 2, 2022: 2, 2023: 2, 2024: 2, 2025: 2}),
                  frame({**{s: 0.7 for s in WIDE_QB}, 2015: -2.5}),
                  frame({**GOOD, 2016: -4.0, 2025: -3.0}),
                  {s: cmp(0.05, 0.02, mae=200.0) for s in P.ADOPT_SEASONS}]
        kws = ({}, {"sound": "x", "subset": {"gain": 0, "se": 1, "z": 0, "n": 9}}, {"pooling": "policy"},
               {"cause": {2025: -3.0, 2026: -1.5}}, {"registry_entry": None})
        for per in frames:
            for kw in kws:
                for seasons in {P.ADOPT_SEASONS, *(P.seasons_for(p, wide=True) for p in POSITIONS)}:
                    today = OLD.verdict(per, seasons=seasons, **kw)
                    for po in (None, (), [2012]):     # 2012 not in the frame: nothing changes
                        got = PP.verdict(per, seasons=seasons, pooled_only=po, **kw)
                        self.assertEqual(strip(got), today, (seasons[0], kw))
                        self.assertEqual(got["pooled_only"], [])
                    self.assertEqual(strip(PP.verdict(per, seasons=seasons, **kw)), today)
                self.assertEqual(PP.season_check(per), OLD.season_check(per))

    def test_default_unchanged_at_every_position(self):
        # a caller that does not ask for the wide window gets today's verdict at every position
        for pos in POSITIONS:
            self.assertEqual(P.seasons_for(pos), P.ADOPT_SEASONS)
            for per in (frame({**GOOD, 2022: -3.0}), frame({s: 0.4 for s in P.ADOPT_SEASONS})):
                got = P.verdict(per, seasons=P.seasons_for(pos))
                self.assertEqual(strip(got), OLD.verdict(per), pos)
                self.assertEqual(got["pooled_only"], [])

    def test_rb_wr_te_wide_is_today(self):
        for pos in ("RB", "WR", "TE"):
            seas = P.seasons_for(pos, wide=True)
            self.assertEqual(seas, P.ADOPT_SEASONS)
            self.assertEqual(P.pooled_only_seasons(seas), ())
            for per in (frame({s: 3.0 for s in range(2019, 2027)}), frame({**GOOD, 2023: -3.0}),
                        frame({2019: -5.0, 2020: -5.0, 2021: 1.0, 2022: 0.5, 2023: -2.5, 2024: 0.2, 2025: 1.1,
                               2026: -0.3})):
                got = P.verdict(per, seasons=seas, pooled_only=P.pooled_only_seasons(seas), sound="x")
                self.assertEqual(strip(got), OLD.verdict(per, sound="x"), pos)
                self.assertEqual(got["pooled_only"], [])

    def test_per_position_seasons(self):
        self.assertEqual(PP.seasons_for("QB", wide=True)[0], 2013)
        self.assertEqual(PP.seasons_for("K", wide=True), tuple(range(2013, 2027)))
        self.assertEqual(PP.seasons_for("DEF", wide=True), tuple(range(2013, 2027)))
        self.assertEqual(PP.pooled_only_seasons(PP.seasons_for("DEF", wide=True)), tuple(range(2013, 2021)))
        self.assertEqual(PP.seasons_for("RB", wide=True), P.ADOPT_SEASONS)
        self.assertEqual(PP.seasons_for("ALL", wide=True), tuple(range(2013, 2027)))
        self.assertEqual(PP.seasons_for("RB"), P.ADOPT_SEASONS)
        self.assertEqual(PP.pooled_only_seasons(PP.seasons_for("RB", wide=True)), ())

    def test_patched_is_protocol_itself(self):
        self.assertIs(PP, P)
        self.assertTrue(patched.has_pooled_only(P))
        self.assertFalse(patched.has_pooled_only(OLD))

    def test_patch_missing_target_raises(self):
        bad = Path(__file__).resolve()      # not protocol.py: the patch cannot apply
        with self.assertRaises(RuntimeError) as cm:
            patched.load(protocol_path=bad)
        self.assertIn("regenerate the patch", str(cm.exception))


def random_frame(rng, seasons):
    """A random per-season frame: missing seasons, no-row seasons, se 0, z either side of the -2 cut."""
    f = {}
    for s in seasons:
        if rng.random() < 0.08:
            continue
        z = rng.choice([-4, -2.5, -2.01, -2.0, -1, 0, 0, 0.5, 1, 2.5, 3, 5]) + rng.uniform(-0.3, 0.3)
        se = rng.choice([0.01, 0.02, 0.05, 0])
        f[s] = cmp(z * se if se else rng.choice([-0.01, 0, 0.02]), se, n=rng.choice([0, 200, 500, 900]))
    return f


class RandomFrames(NeedsOld, unittest.TestCase):
    """Independent review (qkd-3): random frames, so the claims do not rest on hand-picked cases."""

    def test_random_default_unchanged(self):
        # 400 random frames (cause, sound, subset, policy pooling, missing 2026, two-season blocks): a call
        # without pooled_only equals the protocol before the patch, key for key
        rng = random.Random(20261226)
        states = set()
        for _ in range(400):
            seasons = rng.choice([P.ADOPT_SEASONS, WIDE_QB, tuple(range(2019, 2027))])
            per = random_frame(rng, seasons)
            kw = {"seasons": seasons} if seasons != P.ADOPT_SEASONS or rng.random() < 0.3 else {}
            if rng.random() < 0.3:
                kw["sound"] = "real"
            if rng.random() < 0.3:
                kw["subset"] = cmp(rng.uniform(-0.05, 0.05), 0.02)
            if rng.random() < 0.3:
                kw["cause"] = rng.choice([{2025: -3.0, 2026: -1.5}, {2025: -3.0, 2026: 0.0}, {"2025": -2.5, "2026": -1.2}])
            if rng.random() < 0.2:
                kw["pooling"] = "policy"
            today = OLD.verdict(copy.deepcopy(per), **kw)
            got = P.verdict(copy.deepcopy(per), **kw)
            self.assertEqual(got["pooled_only"], [])
            self.assertEqual(strip(got), today, kw)
            self.assertEqual(P.season_check(per), OLD.season_check(per))
            self.assertEqual(P.season_blocks(per), OLD.season_blocks(per))
            states.add((today["path"], today["season_guard"]))
        # the draw reaches every guard state and an adopting path with and without a guard
        self.assertTrue({"none", "guard", "blocked"} <= {g for _, g in states})
        self.assertTrue(any(p and g == "guard" for p, g in states) and any(p and g == "none" for p, g in states))

    def test_random_pooled_only_acts_through_the_pooled_gain_alone(self):
        # QB window, random frames: the season check, the guard state, the count and seasons_needed are the
        # six-season frame's; no pre-2021 season is ever named; a verdict differs from the six-season one only
        # when the pooled gain does (the one route a pooled-only season has)
        rng = random.Random(626)
        po = P.pooled_only_seasons(WIDE_QB)
        moved = 0
        for _ in range(400):
            per = random_frame(rng, WIDE_QB)
            kw = {"sound": "real"} if rng.random() < 0.3 else {}
            if rng.random() < 0.3:
                kw["cause"] = {rng.choice([2019, 2020, 2025]): -3.0, 2026: -1.5}
            v = P.verdict(copy.deepcopy(per), seasons=WIDE_QB, pooled_only=po, **kw)
            six = P.verdict({s: d for s, d in copy.deepcopy(per).items() if s >= 2021}, **kw)
            for key in ("season_block", "season_guard", "seasons_needed", "wins_or_ties", "current"):
                self.assertEqual(v[key], six[key], key)
            self.assertIsNone(re.search(r"20(1\d|20) clearly worse", repr(v)))
            self.assertFalse(v["guard"] and v["guard"]["season"] in po)
            self.assertEqual(v["pooled_only"], [s for s in po if s in per and per[s]["n"]])
            self.assertEqual(sorted(v["seasons"]), sorted(s for s in per if per[s]["n"]))
            if (v["adopt"], v["path"]) != (six["adopt"], six["path"]):
                moved += 1
                self.assertNotEqual((v["pooled"]["gain"], v["pooled"]["se"]), (six["pooled"]["gain"], six["pooled"]["se"]))
            if any(s in v["seasons"] for s in po):
                self.assertGreater(v["pooled"]["n"], six["pooled"]["n"] or 0)
        self.assertGreater(moved, 0)        # the pooled route is real: old seasons do move verdicts through it


if __name__ == "__main__":
    unittest.main()
