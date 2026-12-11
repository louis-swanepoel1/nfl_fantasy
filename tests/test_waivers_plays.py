"""An add counts only if he plays for me (owner, 11 Dec 2026: "Only one qb can play... Random adds make
no sense. Moves only improve the team if a player plays I.e. covers a bye week, a definitely injured
player, becomes fantasy relevant as a possible new rb1 or wr1").

Every waiver row, any position, is valued only on the weeks he would be in my best lineup: covering a
bye or a certain absence, beating a starter on the priced weekly values (waivers.start_week_gain,
DropCost's lineup net of the drop), or this week's auto-sub (the planner). Simulated injury depth counts
nothing: no "bench" rows and no $1 depth step. Weeks are weighted by the one method
(bid_value.week_weights: Weeks 15-17 at 1.5 x my playoff chance).

The board is the fixture's (tests/test_waivers_qb.board), with my players' and free agents' weeks set
through Ctx.ros_live and the cards. The fixture's schedule puts every team on bye in Week 14."""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
sys.path.insert(0, os.path.dirname(__file__))
import fixtures  # noqa: E402
import spikes  # noqa: E402
import stakes  # noqa: E402
import waivers  # noqa: E402
from test_waivers_qb import MY_QB, board, flat, gains, row, weights  # noqa: E402

WK = fixtures.WEEK
# My WR "6" is Questionable on the fixture: cleared, so no starter is in doubt this week.
HEALTHY = {"6": None}
# My lineup made plain: WR "2" (10 a week) is the last FLEX, WRs "3", "8", "9" (3) the bench; the free-agent RB
# "21" (9 a week) never beats a starter while everyone plays. The fixture puts my AAA players on bye
# in Week 14; "21" is given the same bye, so that week is no cover either (it is one: see the
# bye test).
BASE = {"2": flat(10.0, WK), "8": flat(3.0, WK), "9": flat(3.0, WK), "3": {**flat(3.0, WK), 14: None}, "21": {**flat(9.0, WK), 14: None}}
# Three weak waiver backs (2 a week), so the 4th-best free-agent RB (DropCost's floor) is not "21".
POOL_RB = {q: (f"Pool Back{q}", "RB", "CCC", fixtures.USAGE["21"]) for q in ("401", "402", "403")}
BASE.update({q: flat(2.0, WK) for q in POOL_RB})


def plays(test, r):
    """Every week a row gains in, he is in my lineup that week (or this week's auto-sub)."""
    for x in r["importance"]["weeks"]:
        if x["gain"] > 0.05:
            test.assertTrue(x["starts"] or x.get("cover"), (r["player_id"], x))


class NoDepthRows(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.w = board(statuses=HEALTHY, skill=POOL_RB, values=BASE)

    def test_a_healthy_roster_gives_no_depth_rows(self):
        for r in self.w["targets"]:
            self.assertNotEqual(r["importance"]["class"], "bench", r["player_id"])
            self.assertGreaterEqual(r["importance"]["pts_over_lineup"], waivers.MIN_GAIN)
            plays(self, r)
        self.assertIsNone(row(self.w, "21"))              # he'd only sit behind my lineup
        for s in self.w["plan"]["steps"]:
            self.assertNotEqual((s.get("importance") or {}).get("class"), "bench")

    def test_no_qb_row_while_my_qb_is_healthy(self):
        """QB consequence: my starting QB healthy, no bye or certain absence left: no QB row."""
        self.assertEqual([r["player_id"] for r in self.w["targets"] if r["pos"] == "QB"], [])
        self.assertNotIn("QB", [(s.get("add") or {}).get("pos") for s in self.w["plan"]["steps"]])

    def test_the_bench_depth_step_is_gone(self):
        self.assertFalse(hasattr(waivers, "depth_target"))
        self.assertFalse(hasattr(waivers, "is_depth"))


class CoverRows(unittest.TestCase):
    def test_a_bye_week_gives_a_cover_row_worth_that_week_times_the_weights(self):
        """My FLEX back "7" on bye in Week 16: the free-agent back starts that week only."""
        w = board(statuses=HEALTHY, skill=POOL_RB, values={**BASE, "7": {**flat(10.4, WK), 16: None}})
        r = row(w, "21")
        self.assertIsNotNone(r, [t["player_id"] for t in w["targets"]])
        g = gains(r)
        self.assertEqual(list(g), [16], g)
        self.assertGreater(g[16], 3.0)
        self.assertAlmostEqual(r["importance"]["pts_over_lineup"], weights(w)[16] * g[16], delta=0.06)
        plays(self, r)

    def test_a_certain_absence_gives_a_cover(self):
        """My FLEX back ruled out (chance 0 on the priced weeks) in Weeks 10 and 11: those weeks only."""
        w = board(statuses=HEALTHY, skill=POOL_RB, values={**BASE, "7": {**flat(10.4, WK), 10: 0.0, 11: 0.0}})
        r = row(w, "21")
        self.assertIsNotNone(r)
        self.assertEqual(sorted(gains(r)), [10, 11])
        plays(self, r)

    def test_a_questionable_starter_gives_an_auto_sub_row_for_this_week_only(self):
        """My QB 80% to play with auto-subs on: the free-agent QB is this week's auto-sub. R6: his gain
        is this week's (gain_week), none later (gain_ros 0), so stakes.prune_plan reads him as a
        this-week-only move."""
        w = board(my_qb=20.0, fa_qb=14.0, doubt=0.8, max_subs=2)
        r = row(w)
        self.assertIsNotNone(r)
        self.assertEqual(r["importance"]["class"], "auto-sub")
        self.assertGreater(r["gain_week"], 0)
        self.assertEqual(r["gain_ros"], 0.0)
        self.assertTrue(r["this_week_only"])
        step = {"importance": r["importance"], "gain_ros": r["gain_ros"], "gain_week": r["gain_week"]}
        self.assertFalse(stakes.future_value(step, WK))


class OneWeighting(unittest.TestCase):
    def test_every_row_reads_the_same_weights(self):
        """R2: a WR row's points and "/wk" use 1.5 x my playoff chance in Weeks 15-17, as its $ a point."""
        w = board(statuses=HEALTHY, skill=POOL_RB, values=BASE)
        wt = weights(w)
        r = row(w, "20")
        self.assertAlmostEqual(r["importance"]["pts_over_lineup"],
                               sum(wt[k] * g for k, g in gains(r).items()), delta=0.06)
        self.assertAlmostEqual(r["gain"], r["importance"]["pts_over_lineup"] / sum(wt.values()), delta=0.01)


class OnlyQBIsNoDrop(unittest.TestCase):
    def test_a_weak_only_qb_is_never_the_drop_for_a_receiver(self):
        """R3: my only QB at 3 a week (under the waiver QB) costs DropCost nothing, but with every
        receiver and back protected he is still no drop for a WR/RB add: the QB slot must stay filled."""
        w = board(my_qb=3.0, fa_qb=2.0, keepers={"1", "2", "3", "4", "5", "6", "7", "8", "9"})
        for r in w["targets"]:
            if r["pos"] != "QB":
                self.assertNotEqual(r["drop"]["player_id"], MY_QB, r["player_id"])
        self.assertNotIn(MY_QB, [d["player_id"] for d in w["drop_candidates"]])
        self.assertNotIn(MY_QB, [str((s.get("drop") or {}).get("id")) for s in w["plan"]["steps"]
                                 if (s.get("add") or {}).get("pos") != "QB"])


class DropsByDropCostAlone(unittest.TestCase):
    """Which drop a row may take, and its worth, are DropCost's and the start-week gain's alone
    (rule 8, "A drop costs what my best lineup loses without him"; owner, 11 Dec 2026): no
    rest-of-season bar against the drop."""

    def test_a_bye_cover_under_a_bench_players_ros_takes_that_drop(self):
        """My FLEX back "7" on bye in Week 16; my bench WR "9" (6 a week, ROS over the pickup's) is on
        bye in Weeks 14 and 16 too, so he never plays; "3" and "8" are possible keepers. The free-agent
        back "21" (5 a week) covers Week 16, and his drop is "9", whose ROS is higher than his own."""
        w = board(statuses=HEALTHY, skill=POOL_RB, keepers={"8", "3"},
                  values={**BASE, "7": {**flat(10.4, WK), 16: None}, "9": {**flat(6.0, WK), 14: None, 16: None},
                          "21": {**flat(5.0, WK), 14: None}})
        r = row(w, "21")
        self.assertIsNotNone(r)
        self.assertEqual(r["drop"]["player_id"], "9")
        self.assertLess(r["ros"], r["drop"]["ros"])                 # the old ROS bar would have refused him
        self.assertEqual(set(gains(r)), {16})                       # worth his start week only
        plays(self, r)

    def test_ignoring_a_qb_drops_cost_is_caught(self):
        """My QB on bye in Week 16, my backup QB "25" (8 a week) covers it: dropping him costs that
        week over the waiver QB. The receiver "20" drops the bench WR "9" (who plays only in the AAA
        bye), never the QB whose week DropCost counts (review D2d)."""
        w = board(my_backup=8.0, my_weeks={16: None}, statuses=HEALTHY, values=BASE, skill=POOL_RB, keepers={"3"})
        r = row(w, "20")
        self.assertIsNotNone(r)
        self.assertEqual(r["drop"]["player_id"], "9")


class BackupQBCovers(unittest.TestCase):
    def test_my_backup_qb_is_a_starter_while_my_qb_is_in_doubt(self):
        """R5: my QB Questionable: my backup QB is this week's cover, so no K/DEF stream drops him."""
        w = board(doubt=0.5, my_backup=6.0)
        d = next((d for d in w["drop_candidates"] if d["player_id"] == "25"), None)
        if d is not None:
            self.assertTrue(d["starter"])
            self.assertFalse(waivers.bench_drop(d))
        for s in w["plan"]["steps"]:
            if (s.get("add") or {}).get("pos") in ("K", "DEF"):
                self.assertNotEqual(str((s.get("drop") or {}).get("id")), "25")

    def test_a_healthy_starter_leaves_the_backup_a_bench_drop(self):
        w = board(my_backup=6.0, keepers={"3"})
        d = next(d for d in w["drop_candidates"] if d["player_id"] == "25")
        self.assertFalse(d["starter"])


def cand(pid, pos, mates=(), games=None, trending=None, ros=5.0):
    return {"id": pid, "name": f"P{pid}", "pos": pos, "team": "AAA" if pos == "RB" else "BBB",
            "games": games or [], "mates_out": list(mates), "trending": trending, "this_week": ros, "ros": ros}


class NewStartersLead(unittest.TestCase):
    """R7: a free agent whose role opens (his group's lead back out with 40%+ of the carries, a
    receiver with 20%+ of the targets out) leads Players to gamble on, ahead of stacked other signs,
    by the sign's hit rate x the role's size, with that reason first."""

    def test_role_openings_lead(self):
        hot = [{"played": True, "healthy": True, "snap": s, "share": t, "carry_share": None}
               for s, t in ((0.9, 0.30), (0.85, 0.28), (0.5, 0.10), (0.5, 0.10), (0.5, 0.1))]
        cs = [cand("1", "WR", games=hot, trending=50000, ros=9.0),                     # snap + usage + trending
              cand("2", "WR", mates=[{"name": "Wr One", "share": 0.25, "status": "Out"}]),
              cand("3", "RB", mates=[{"name": "Lead Back", "share": 0.55, "status": "IR"}])]
        rows = spikes.rank(cs)
        self.assertEqual([r["player_id"] for r in rows], ["3", "2", "1"])
        self.assertGreater(spikes.score(spikes.triggers(cs[0]), 50000), spikes.score(spikes.triggers(cs[2]), None))
        for r in rows[:2]:
            self.assertIn(r["key_mate_out"]["name"], r["why"])
            self.assertLessEqual(len(r["why"]), 140)
            self.assertLessEqual(r["why"].count(". "), 1)

    def test_a_small_role_is_no_opening(self):
        """A 15% receiver out (under KEY_SHARE) is a sign, not an opening: the stacked signs lead."""
        hot = [{"played": True, "healthy": True, "snap": s, "share": t, "carry_share": None}
               for s, t in ((0.9, 0.30), (0.85, 0.28), (0.5, 0.10), (0.5, 0.10), (0.5, 0.1))]
        cs = [cand("1", "WR", games=hot, trending=50000, ros=9.0),
              cand("2", "WR", mates=[{"name": "Wr Four", "share": 0.16, "status": "Out"}])]
        self.assertEqual([r["player_id"] for r in spikes.rank(cs)], ["1", "2"])

    def test_an_opening_leads_its_row_over_a_stronger_sign(self):
        """R7b: a back whose snap step-up (a 70% sign, stronger than the opening's 66%) led his row,
        and whose 55% lead back is out, leads with the opening: its words, hit rate and history line."""
        hot = [{"played": True, "healthy": True, "snap": s, "share": 0.05, "carry_share": None}
               for s in (0.9, 0.5, 0.5, 0.5, 0.5)]
        c = cand("3", "RB", games=hot, mates=[{"name": "Lead Back", "share": 0.55, "status": "IR"}])
        mt = next(x for x in spikes.triggers(c) if x["code"] == "mate_out")
        self.assertNotEqual(spikes.triggers(c)[0]["code"], "mate_out", "another sign must lead before the rule")
        r = spikes.rank([c])[0]
        self.assertEqual(r["why"], mt["text"])
        self.assertIn("Lead Back", r["why"])
        self.assertEqual(r["rate"], mt["rate"])
        self.assertIn(f"{round(mt['rate'] * 100)}%", r["history"])


class TheDoubtScreen(unittest.TestCase):
    def test_a_starter_in_doubt_screens_his_covers_in(self):
        """J1: my QB 80% to play (priced 16) with auto-subs on; the waiver QBs (14 and under) beat
        neither my lineup this week nor any later week, so only the doubt screen (a starter in doubt
        whose spot they fit) lets them be asked. With the QB-only slack off, they are still this
        week's auto-sub rows."""
        with mock.patch.multiple(waivers, QB_SCREEN_SLACK=0.0, QB_SCREEN_SHARE=0.0):
            w = board(my_qb=20.0, fa_qb=14.0, doubt=0.8, max_subs=2)
        subs = [r for r in w["targets"] if r["importance"]["class"] == "auto-sub"]
        self.assertTrue(subs, [(t["player_id"], t["importance"]["class"]) for t in w["targets"]])
        for r in subs:
            self.assertEqual(r["pos"], "QB")
            self.assertGreater(r["gain_week"], 0)
            self.assertEqual(r["gain_ros"], 0.0)


class FullSimsOnlyForListedRows(unittest.TestCase):
    def test_unlisted_rows_take_no_full_simulation_when_few_are_listed(self):
        """R4b: fewer than TARGET_ROWS rows list, and the cut binds (QUICK_ROWS 4, IMPORTANCE_ROWS 2).
        My WR "6" is listed Questionable but counted at full chance (15 a week), so every RB/WR/TE free
        agent who fits his spot passes the screen, yet none is a better auto-sub or starts any week:
        they are quick rows that won't be listed. After the cut's best IMPORTANCE_ROWS, a full
        simulation goes only to a row that is listed (or the plan's claim), never to one that isn't."""
        calls, real = [], waivers.bid_value.importance

        def spy(roster, cand, *a, **kw):
            calls.append((cand["id"], cand["pos"], kw.get("sims", waivers.bid_value.N_SIMS)))
            return real(roster, cand, *a, **kw)
        skill = {str(410 + i): (f"More W{i}", "WR", "DDD", fixtures.USAGE["20"]) for i in range(6)}
        vals = {**BASE, "6": flat(15.0, WK), **{q: flat(1.0 + 0.1 * i, WK) for i, q in enumerate(skill)}}
        with mock.patch.object(waivers.bid_value, "importance", spy), \
                mock.patch.multiple(waivers, QUICK_ROWS=4, IMPORTANCE_ROWS=2, SECOND_LOOK=0):
            w = board(skill={**POOL_RB, **skill}, values=vals, max_subs=2)
        listed = {r["player_id"] for r in w["targets"]}
        asked = {pid for pid, pos, _ in calls if pos in waivers.SKILL}
        self.assertLess(len(listed), waivers.TARGET_ROWS)
        self.assertGreater(len(asked), 4, "the cut must bind")
        self.assertTrue(asked - listed, "unlisted rows must reach the cut")
        full = [pid for pid, pos, n in calls if pos in waivers.SKILL and n == waivers.bid_value.N_SIMS]
        self.assertEqual(len(full[:2]), 2, full)
        self.assertLessEqual(set(full[2:]), listed, full)


if __name__ == "__main__":
    unittest.main()
