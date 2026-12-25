"""The longer-history protocol patch (reports/longer_history_protocol.patch) through scripts/dev/longhist/patched.

Standard library. Not in OFFLINE_TESTS yet: it depends on a patch the chief of staff re-applies after
claude/adopt-and-guard merges; once the patch is in scripts/protocol.py, patched.load() returns protocol itself.
"""
import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "dev" / "longhist"))

import patched  # noqa: E402
import protocol as P  # noqa: E402

PP = patched.load()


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


class PooledOnly(unittest.TestCase):
    def wide(self, per, seasons=WIDE_QB, **kw):
        return PP.verdict(per, seasons=seasons, pooled_only=PP.pooled_only_seasons(seasons), **kw)

    def test_pre2021_bad_season_never_blocks(self):
        for z in (-3.0, -8.0):
            per = frame({**GOOD, 2015: z})
            v = self.wide(per)
            self.assertTrue(v["adopt"], v)
            self.assertEqual(v["season_block"], [])
            self.assertIn(2015, v["pooled_only"])

    def test_same_season_at_2022_blocks(self):
        per = frame({**GOOD, 2022: -3.0})
        v = self.wide(per)
        self.assertFalse(v["adopt"])
        self.assertEqual([b["season"] for b in v["season_block"]], [2022])

    def test_small_win_and_sound_paths(self):
        se = 0.02
        # small win: pooled over 2 SE but under 0.5% of the error (mae large), every 2021+ season a win
        small = {s: cmp(2.6 * se, se, mae=200.0) for s in WIDE_QB}
        small[2016] = cmp(-3 * se, se, mae=200.0)
        v = self.wide(small)
        self.assertEqual(v["path"], P.PATH_SMALL, v)
        moved = dict(small)
        moved[2023] = moved.pop(2016)
        moved[2016] = cmp(2.6 * se, se, mae=200.0)
        self.assertFalse(self.wide(moved)["adopt"])
        # sound: pooled about level, a pre-2021 season at z -3 does not block; at 2024 it does
        level = {s: cmp(0.0, se) for s in WIDE_QB}
        level[2014] = cmp(-3 * se, se)
        v = self.wide(level, sound="real", subset={"gain": 0.0, "se": 1.0, "z": 0.0, "n": 50})
        self.assertEqual(v["path"], P.PATH_SOUND, v)
        level2 = {s: cmp(0.0, se) for s in WIDE_QB}
        level2[2024] = cmp(-3 * se, se)
        v2 = self.wide(level2, sound="real", subset={"gain": 0.0, "se": 1.0, "z": 0.0, "n": 50})
        self.assertFalse(v2["adopt"])
        self.assertTrue(any("2024" in r for r in v2["reasons"]))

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

    def test_no_pooled_only_equals_today(self):
        frames = [frame({s: 3.0 for s in P.ADOPT_SEASONS}),
                  frame({2021: 3, 2022: -2.5, 2023: 3, 2024: 3, 2025: 3, 2026: 3}),
                  frame({2021: 0.5, 2022: 0.2, 2023: -0.3, 2024: 0.1, 2025: 0.4, 2026: -0.6}),
                  frame({2021: 2, 2022: 2, 2023: 2, 2024: 2, 2025: 2}),
                  {s: cmp(0.05, 0.02, mae=200.0) for s in P.ADOPT_SEASONS}]
        for per in frames:
            for kw in ({}, {"sound": "x", "subset": {"gain": 0, "se": 1, "z": 0, "n": 9}}, {"pooling": "policy"}):
                today = P.verdict(per, **kw)
                for po in (None, (), [2019]):         # 2019 not in the frame: nothing changes
                    got = PP.verdict(per, pooled_only=po, **kw)
                    self.assertEqual(strip(got), today)
                    self.assertEqual(got["pooled_only"], [])
                self.assertEqual(PP.season_check(per), P.season_check(per))

    def test_per_position_seasons(self):
        self.assertEqual(PP.seasons_for("QB", wide=True)[0], 2013)
        self.assertEqual(PP.seasons_for("DEF", wide=True), tuple(range(2013, 2027)))
        self.assertEqual(PP.seasons_for("RB", wide=True), tuple(range(2019, 2027)))
        self.assertEqual(PP.seasons_for("RB"), P.ADOPT_SEASONS)
        self.assertEqual(PP.pooled_only_seasons(PP.seasons_for("RB", wide=True)), (2019, 2020))

    def test_patch_missing_target_raises(self):
        bad = Path(__file__).resolve()      # not protocol.py: the patch cannot apply
        with self.assertRaises(RuntimeError) as cm:
            patched.load(protocol_path=bad)
        self.assertIn("regenerate the patch", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
