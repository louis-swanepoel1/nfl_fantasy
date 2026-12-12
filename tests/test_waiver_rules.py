"""Waiver decisions (CLAUDE.md "Waivers") not already covered by test_waiver_streams and test_offline:
  - no flip-flopping: a player I dropped this week (and haven't re-added) is never suggested as an add
    (waivers.recent_drops, and on the fixture board);
  - the rank's rest-of-season value counts Weeks 15-17 1.5x (Ctx.ros);
  - bid tiers by lineup worth (need / starter now / later), each capped at my value and my FAAB
    (bid_value.suggest_bid; the starter-now tier and the value cap are in test_offline).
Offline and synthetic.
    python -m unittest tests.test_waiver_rules -v
"""
import copy
import sys
import unittest
from datetime import timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import bid_value  # noqa: E402
import fixtures  # noqa: E402
import model  # noqa: E402
import status as AV  # noqa: E402
import waivers  # noqa: E402

ME, WK = 1, fixtures.WEEK


def tx(pid, kind, hours_ago, now, roster=ME, leg=WK, status="complete"):
    ms = int((now - timedelta(hours=hours_ago)).timestamp() * 1000)
    return {"type": "free_agent", "status": status, "status_updated": ms, "created": ms, "leg": leg,
            kind: {pid: roster}}


class RecentDrops(unittest.TestCase):
    def setUp(self):
        self.now = fixtures.inputs().now

    def drops(self, *t):
        return waivers.recent_drops(list(t), ME, WK, self.now)

    def test_a_drop_this_week_is_remembered(self):
        self.assertEqual(self.drops(tx("20", "drops", 30, self.now)), {"20"})

    def test_re_added_since_is_forgotten(self):
        self.assertEqual(self.drops(tx("20", "drops", 30, self.now), tx("20", "adds", 5, self.now)), set())

    def test_added_before_the_drop_still_counts(self):
        self.assertEqual(self.drops(tx("20", "adds", 60, self.now), tx("20", "drops", 30, self.now)), {"20"})

    def test_only_my_completed_drops(self):
        self.assertEqual(self.drops(tx("20", "drops", 30, self.now, roster=2),
                                    tx("21", "drops", 30, self.now, status="failed")), set())

    def test_an_earlier_week_counts_only_inside_the_window(self):
        self.assertEqual(self.drops(tx("20", "drops", 3 * 24, self.now, leg=WK - 1)), {"20"})      # 3 days ago
        self.assertEqual(self.drops(tx("20", "drops", 9 * 24, self.now, leg=WK - 1)), set())       # 9 days ago


def names(block):
    return {t.get("name") for t in block} if isinstance(block, list) else set()


class NoFlipFlop(unittest.TestCase):
    """On the fixture board, Free Lima is a target; once I have dropped him this week he is no add anywhere."""

    @classmethod
    def setUpClass(cls):
        cls.before = model.build_board(fixtures.inputs())["waivers"]
        inp = fixtures.inputs()
        inp.waiver = copy.deepcopy(inp.waiver)
        inp.waiver["transactions"].append(tx("20", "drops", 20, inp.now))
        cls.after = model.build_board(inp)["waivers"]

    def test_he_was_a_target(self):
        self.assertIn("Free Lima", names(self.before["targets"]))

    def test_dropped_this_week_never_suggested(self):
        self.assertEqual(self.after["recent_drops"], ["Free Lima"])
        for key in ("targets", "second_look", "spikes"):
            self.assertNotIn("Free Lima", names(self.after.get(key)), key)
        self.assertNotIn("Free Lima", repr(self.after.get("plan")))


class InDoubtFlag(unittest.TestCase):
    """Each target row carries in_doubt by the shared rule (status.in_doubt on his listing and this
    week's chance), the page's and the smoke test's one source; display only."""

    def test_every_target_follows_the_shared_rule(self):
        # A healthy row beside him needs a week he'd play for me (owner, 11 Dec 2026): "21" covers a bye.
        from test_waiver_streams import TargetsUseTheDropsRule
        with TargetsUseTheDropsRule.rb21_starts_once():
            inp = fixtures.inputs()
            inp.sleeper_players = copy.deepcopy(inp.sleeper_players)
            inp.sleeper_players["20"]["injury_status"] = "Questionable"
            w = model.build_board(inp)["waivers"]
        self.assertTrue(w["targets"])
        for t in w["targets"]:
            self.assertIs(t["in_doubt"], AV.in_doubt(t.get("injury"), t.get("this_week_p_play")), t["name"])
        lima = next(t for t in w["targets"] if t["name"] == "Free Lima")
        self.assertTrue(lima["in_doubt"], "Questionable: in doubt")
        self.assertFalse(next(t for t in w["targets"] if t["name"] != "Free Lima")["in_doubt"])


class PlayoffWeighting(unittest.TestCase):
    def test_weeks_15_to_17_count_1_5x(self):
        late = {12: 10.0, 13: 10.0, 14: 10.0, 15: 20.0, 16: 20.0, 17: 20.0}
        flat = {w: 15.5 for w in late}
        ros = model.Ctx.ros
        self.assertAlmostEqual(ros(None, late)["value"], (30 + 1.5 * 60) / 7.5, places=2)      # 16.0
        self.assertAlmostEqual(ros(None, flat)["value"], 15.5)
        self.assertGreater(ros(None, late)["value"], ros(None, flat)["value"])      # unweighted he'd rank below (15.0)

    def test_a_bye_counts_as_a_zero_week(self):
        self.assertAlmostEqual(model.Ctx.ros(None, {13: 12.0, 14: None, 15: 12.0})["value"], (12 + 18) / 3.5, places=2)


class BidTiers(unittest.TestCase):
    MARKET = {"likely": 7, "p75": 12, "p90": 20}

    def test_tier_by_lineup_worth(self):
        self.assertEqual(bid_value.suggest_bid(50, self.MARKET, 100, "bench", need=True)[0], 21)     # p90 + 1
        self.assertEqual(bid_value.suggest_bid(50, self.MARKET, 100, "starter now")[0], 13)          # p75 + 1
        self.assertEqual(bid_value.suggest_bid(50, self.MARKET, 100, "starter soon")[0], 9)          # likely x 1.1
        self.assertEqual(bid_value.suggest_bid(5, self.MARKET, 100, "starter soon")[:2], (1, "below market"))

    def test_every_tier_capped_at_my_faab(self):
        for cls, need in (("bench", True), ("starter now", False), ("starter soon", False), ("future", False)):
            for left in (0, 1, 6, 15):
                sug = bid_value.suggest_bid(300, self.MARKET, left, cls, need=need)[0]
                self.assertLessEqual(sug, left, (cls, left))
                self.assertGreaterEqual(sug, 0)



class OneBidSentence(unittest.TestCase):
    """The page's smoke test fails on "Worth $N to you" (the old bid sentence; one fact once, owner, 2 Dec 2026).
    No build-side text may start a sentence that way either: the K/DEF switch's capped bid did, in a data state
    the fixtures never reached (found on the first build with the blend on, 6 Dec 2026)."""

    def test_no_waiver_text_reads_as_the_old_bid_sentence(self):
        import re as _re
        from pathlib import Path as _P
        src = (_P(__file__).resolve().parents[1] / "scripts" / "waivers.py").read_text()
        self.assertEqual(_re.findall(r"Worth \$\{[^}]*\}[^\"]{0,12} to you", src), [])

if __name__ == "__main__":
    unittest.main()
