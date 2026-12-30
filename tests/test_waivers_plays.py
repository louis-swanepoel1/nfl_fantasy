"""An add counts only if he plays for me (owner, 11 Dec 2026: "Only one qb can play... Random adds make
no sense. Moves only improve the team if a player plays I.e. covers a bye week, a definitely injured
player, becomes fantasy relevant as a possible new rb1 or wr1").

Every waiver row, any position, is valued only on the weeks he would be in my best lineup: covering a
bye or a certain absence, beating a starter on the priced weekly values (waivers.start_week_gain,
DropCost's lineup net of the drop). A starter of mine in doubt is no waiver need (owner, 11 Dec 2026):
no row comes from covering him; one line at the end of Waivers names him (questionable_line). Simulated
injury depth counts nothing: no "bench" rows and no $1 depth step. Weeks are weighted by the one method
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
import delivery  # noqa: E402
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
    """Every week a row gains in, he is in my lineup that week (never as an auto-sub: owner, 11 Dec)."""
    for x in r["importance"]["weeks"]:
        if x["gain"] > 0.05:
            test.assertTrue(x["starts"] and not x.get("cover"), (r["player_id"], x))


_SWITCH_OFF = []


def setUpModule():
    """These tests pin today's mechanics with team_weight.MODE "today" (rule 8's old 1.5 weights) and the list bar off
    (every row that plays for me listed); their ON states (owner, 23 Dec 2026: "Flat now, log per-team"; "List 1.0+, claim from 0.5") are
    tested in tests/test_team_weight.py and tests/test_add_bar.py."""
    from unittest import mock as _m
    for p in (_m.patch("team_weight.MODE", "today"), _m.patch("waivers.LIST_BAR", 0.0)):
        p.start()
        _SWITCH_OFF.append(p)


def tearDownModule():
    while _SWITCH_OFF:
        _SWITCH_OFF.pop().stop()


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
        """My FLEX back "7" on bye in Week 16: the free-agent back starts that week only. Owner, 12 Dec
        2026: the bar is the row's own "/wk", so the cover must be worth MIN_GAIN a weighted week (Week
        5 to 17 here: 10 + 3 x 0.75 = 12.25 weighted weeks). Was "21" at 9 in Week 16 (4.6 points over
        the bench, 0.29 a week): no row now; here he is 16 that week (about 10.8 points, 0.66 a week)."""
        top = {**BASE, "7": {**flat(10.4, WK), 16: None}}
        self.assertIsNone(row(board(statuses=HEALTHY, skill=POOL_RB, values=top), "21"))
        w = board(statuses=HEALTHY, skill=POOL_RB, values={**top, "21": {**BASE["21"], 16: 16.0}})
        r = row(w, "21")
        self.assertIsNotNone(r, [t["player_id"] for t in w["targets"]])
        g = gains(r)
        self.assertEqual(list(g), [16], g)
        self.assertGreater(g[16], 8.0)
        self.assertAlmostEqual(r["importance"]["pts_over_lineup"], weights(w)[16] * g[16], delta=0.06)
        span = sum(weights(w).values())
        self.assertAlmostEqual(r["gain"], weights(w)[16] * g[16] / span, delta=0.01)
        self.assertGreaterEqual(r["gain"], waivers.MIN_GAIN)
        plays(self, r)

    def test_the_per_week_bar_every_position(self):
        """Owner, 12 Dec 2026: an RB/WR/TE is listed only when his row's own "/wk" (12.25 weighted weeks
        here) is MIN_GAIN or more. "21" at 11.4 in Week 16 (my "7" on bye) covers 6.0 points delivered
        (11.4 x delivery 0.790 - 3.0), 0.37 a week: no row, no plan step. At 14.3 he covers 8.3, 0.51 a week:
        listed. (Delivery refit 29 Dec 2026, 15 horizons; before, 0.847: 6.7 and 9.1.)"""
        top = {**BASE, "7": {**flat(10.4, WK), 16: None}}
        w = board(statuses=HEALTHY, skill=POOL_RB, values={**top, "21": {**BASE["21"], 16: 11.4}})
        self.assertIsNone(row(w, "21"))
        self.assertNotIn("21", [str((s.get("add") or {}).get("id")) for s in w["plan"]["steps"]])
        with mock.patch.object(waivers, "MIN_GAIN", 0.05):      # the row's own number, bar lowered
            low = row(board(statuses=HEALTHY, skill=POOL_RB, values={**top, "21": {**BASE["21"], 16: 11.4}}), "21")
        self.assertTrue(0.35 < low["gain"] < waivers.MIN_GAIN, low["gain"])
        w = board(statuses=HEALTHY, skill=POOL_RB, values={**top, "21": {**BASE["21"], 16: 14.3}})
        r = row(w, "21")
        self.assertIsNotNone(r)
        self.assertAlmostEqual(gains(r)[16], 14.3 * delivery.delivery("RB", 16 - WK) - 3.0, delta=0.05)
        self.assertAlmostEqual(r["gain"], weights(w)[16] * gains(r)[16] / sum(weights(w).values()), delta=0.01)
        self.assertGreaterEqual(r["gain"], waivers.MIN_GAIN)

    def test_a_certain_absence_gives_a_cover(self):
        """My FLEX back ruled out (chance 0 on the priced weeks) in Weeks 10 and 11: those weeks only."""
        w = board(statuses=HEALTHY, skill=POOL_RB, values={**BASE, "7": {**flat(10.4, WK), 10: 0.0, 11: 0.0}})
        r = row(w, "21")
        self.assertIsNotNone(r)
        self.assertEqual(sorted(gains(r)), [10, 11])
        plays(self, r)

    def test_a_ruled_out_starter_gives_a_cover_row_for_this_week_only(self):
        """Was: test_a_questionable_starter_gives_an_auto_sub_row_for_this_week_only (owner, 11 Dec 2026:
        a starter in doubt is no waiver need). A certain absence still is: my FLEX back "7" ruled out
        this week only, so "21" starts this week. R6: his gain is this week's (gain_week), none later
        (gain_ros 0), so stakes.prune_plan reads him as a this-week-only move. Nobody is in doubt: no line."""
        # 12 Dec 2026: "21" at 9 covered 6.0 points (0.49 a weighted week, under the bar); at 12 this
        # week he covers 9 (0.73 a week). Later weeks he still sits behind my lineup.
        w = board(statuses={**HEALTHY, "7": "Out"}, skill=POOL_RB,
                  values={**BASE, "7": {**flat(10.4, WK), WK: 0.0}, "21": {**BASE["21"], WK: 12.0}})
        r = row(w, "21")
        self.assertIsNotNone(r, [t["player_id"] for t in w["targets"]])
        self.assertGreater(r["gain_week"], 0)
        self.assertEqual(r["gain_ros"], 0.0)
        self.assertTrue(r["this_week_only"])
        step = {"importance": r["importance"], "gain_ros": r["gain_ros"], "gain_week": r["gain_week"]}
        self.assertFalse(stakes.future_value(step, WK))
        plays(self, r)
        self.assertIsNone(w.get("questionable_line"))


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
        back "21" (4 a week, 16 in Week 16: a cover clearing the 12 Dec per-week bar; was 5 a week, 0.1 a
        week) covers Week 16, and his drop is "9", whose ROS is higher than his own."""
        w = board(statuses=HEALTHY, skill=POOL_RB, keepers={"8", "3"},
                  values={**BASE, "7": {**flat(10.4, WK), 16: None}, "9": {**flat(6.0, WK), 14: None, 16: None},
                          "21": {**flat(4.0, WK), 14: None, 16: 16.0}})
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


def with_chances(chances, locked=(), statuses=None):
    """waivers.build with my starters' chances set ({pid: chance}, listed Questionable unless
    statuses ({pid: status or None}) says otherwise), inside board(); locked: ids whose game has
    kicked off (the board's build flag)."""
    real = waivers.build

    def build(ctx, km, dm, players, starters, inp):
        for p in players:
            if p["id"] in chances:
                h = p.get("healthy_pts") or p.get("exp_pts") or 10.0
                p.update(p_play=chances[p["id"]], exp_pts=chances[p["id"]] * h, healthy_pts=h, in_doubt=True)
                p["injury"] = {**(p.get("injury") or {}), "status": (statuses or {}).get(p["id"], "Questionable")}
            if p["id"] in locked:
                p["locked"] = True
        return real(ctx, km, dm, players, starters, inp)
    return mock.patch.object(waivers, "build", build)


class TheDoubtScreen(unittest.TestCase):
    def test_a_starter_in_doubt_screens_nothing_in(self):
        """Was J1 (test_a_starter_in_doubt_screens_his_covers_in): owner, 11 Dec 2026, a starter in doubt
        is no waiver need. My QB 80% to play with auto-subs on and the QB-only slack off: the waiver QBs
        (14 and under, my QB 20 healthy) beat no lineup week, so none is even asked, and none is a row."""
        jobs = []
        # (12 Dec 2026: the QB-only slack is gone; job_ok asks a QB only in qb_margin_weeks' weeks)
        w = board(my_qb=20.0, fa_qb=14.0, doubt=0.8, max_subs=2, spy=jobs, statuses=HEALTHY)
        self.assertEqual([pid for pid, pos in jobs if pos == "QB"], [])
        self.assertEqual([r["player_id"] for r in w["targets"] if r["pos"] == "QB"], [])


class QuestionableLine(unittest.TestCase):
    """Owner, 11 Dec 2026: "A player like Devonta smith was limited twice this week, but it's to manage
    his workload and he wil play... rather have a one liner at the end of waivers specifically speaking
    to questionable players" (waivers.doubt_plays, waivers.questionable_line)."""

    def test_five_limited_starters_give_no_rows_and_one_line(self):
        chances = {"2": 0.94, "4": 0.91, "5": 0.97, "6": 0.9, "7": 0.92}
        healthy = board(statuses=HEALTHY, skill=POOL_RB, values=BASE)
        with with_chances(chances):
            w = board(statuses=HEALTHY, skill=POOL_RB, values=BASE, max_subs=2)
        self.assertEqual([(r["player_id"], r["gain_week"]) for r in w["targets"]],
                         [(r["player_id"], r["gain_week"]) for r in healthy["targets"]])
        for r in w["targets"]:
            plays(self, r)
        line = w["questionable_line"]
        self.assertEqual(line, "Questionable: Foxtrot 90% to play, Delta 91% to play, Golf 92% to play, Bravo 94% to play, Echo 97% to play.")
        self.assertLessEqual(len(line), 140)
        self.assertIsNone(healthy.get("questionable_line"))          # nobody in doubt: no line

    def test_a_starter_at_35_percent_names_the_best_add_and_gives_no_row(self):
        w = board(my_qb=20.0, fa_qb=14.0, doubt=0.35, max_subs=2, statuses=HEALTHY)
        self.assertEqual(w["questionable_line"], "Kilo 35% to play: Papa is the best add before his game.")
        self.assertEqual([r["player_id"] for r in w["targets"] if r["pos"] == "QB"], [])
        self.assertNotIn("QB", [(s.get("add") or {}).get("pos") for s in w["plan"]["steps"]])

    def test_a_kicked_off_starter_is_left_out(self):
        """A starter whose game has kicked off (locked) is not named: the board's clock rule."""
        with with_chances({"2": 0.94, "6": 0.9, "3": 0.5}, locked={"2"}):
            w = board(statuses=HEALTHY, skill=POOL_RB, values=BASE, max_subs=2)
        self.assertEqual(w["questionable_line"], "Questionable: Foxtrot 90% to play.")   # bench "3" (50%) too: not a starter

    def test_my_kicker_in_doubt_gets_no_stream(self):
        """K/DEF: my kicker 45% to play counts at his healthy 14 this week (doubt_plays), so the free-agent
        kicker (12.6) is no stream and no plan step; the line names him instead."""
        with with_chances({"10": 0.45}):
            w = board(statuses=HEALTHY, skill=POOL_RB, values={**BASE, "10": flat(14.0, WK)}, max_subs=2)
        self.assertEqual(w["kicker"]["mine"]["this_week"], 14.0)
        self.assertNotIn("K", [(s.get("add") or {}).get("pos") for s in w["plan"]["steps"]])
        self.assertEqual(w["questionable_line"], "Juliet 45% to play: November is the best add before his game.")

    def test_without_auto_subs_my_qb_in_doubt_is_no_need_either(self):
        """No planner (max_subs 0): bid_value's own this-week roster and DropCost's this week read my QB
        (35%) at his healthy 20, so the free-agent QB (14) is no row; with the QB slack off he is not
        even asked (DropCost's this-week lineup gains nothing with him)."""
        w = board(my_qb=20.0, fa_qb=14.0, doubt=0.35, max_subs=0, statuses=HEALTHY)
        self.assertEqual([r["player_id"] for r in w["targets"] if r["pos"] == "QB"], [])
        jobs = []
        board(my_qb=20.0, fa_qb=14.0, doubt=0.35, max_subs=2, spy=jobs, statuses=HEALTHY)
        self.assertEqual([pid for pid, pos in jobs if pos == "QB"], [])

    def test_a_free_agent_past_kickoff_is_no_add(self):
        """The add must still be addable before the game (addable_before): a free agent whose game
        has kicked off is not named; the line keeps the chance."""
        from datetime import datetime, timezone
        doubts = [{"name": "Jalen Hurts", "p_play": 0.35, "fits": ("QB",), "kickoff": "2026-10-11T17:00:00Z",
                   "status": "Questionable"}]
        fas = [{"name": "Gardner Minshew", "pos": "QB", "exp_pts": 12.0, "kickoff": "2026-10-11T20:00:00Z"}]
        before = datetime(2026, 10, 11, 12, tzinfo=timezone.utc)
        self.assertEqual(waivers.questionable_line(doubts, fas, before, None), "Hurts 35% to play: Minshew is the best add before his game.")
        after = datetime(2026, 10, 11, 18, tzinfo=timezone.utc)
        fas[0]["kickoff"] = "2026-10-11T17:30:00Z"
        self.assertEqual(waivers.questionable_line(doubts, fas, after, None), "Questionable: Hurts 35% to play.")

    def test_the_cap_holds_with_many_names(self):
        doubts = [{"name": f"Christopher Longsurname{i}", "p_play": 0.6 + i / 40, "fits": ("WR",), "kickoff": None}
                  for i in range(12)] + [{"name": "Jalen Hurts", "p_play": 0.3, "fits": ("QB",), "kickoff": None}]
        fas = [{"name": "Bartholomew Featherstonehaugh", "pos": "QB", "exp_pts": 12.0, "kickoff": "2030-01-01T00:00:00Z"}]
        line = waivers.questionable_line(doubts, fas)
        self.assertLessEqual(len(line), 140, line)
        self.assertLessEqual(line.count(". "), 1, line)
        self.assertTrue(line.startswith("Hurts"), line)
        self.assertIsNone(waivers.questionable_line([], fas))


class QuestionableLineReview2(unittest.TestCase):
    """Review fixes 2 (11 Dec 2026): B1 the add beats my own bench cover, S3 no slight-doubt starter,
    N1 one wording (model.to_play), the heading, and a full stop in a name."""

    def test_b1_my_backup_better_than_the_free_agent_names_no_add(self):
        w = board(my_qb=20.0, fa_qb=14.0, doubt=0.35, max_subs=2, my_backup=15.0, statuses=HEALTHY)
        self.assertEqual(w["questionable_line"], "Questionable: Kilo 35% to play.")

    def test_b1_a_free_agent_better_than_my_backup_is_named(self):
        w = board(my_qb=20.0, fa_qb=14.0, doubt=0.35, max_subs=2, my_backup=10.0, statuses=HEALTHY)
        self.assertEqual(w["questionable_line"], "Kilo 35% to play: Papa is the best add before his game.")

    def test_b1_unit_cover(self):
        doubts = [{"name": "Jalen Hurts", "p_play": 0.35, "fits": ("QB",), "kickoff": None,
                   "status": "Questionable", "cover": 12.5}]
        fas = [{"name": "Gardner Minshew", "pos": "QB", "exp_pts": 12.0, "kickoff": "2030-01-01T00:00:00Z"}]
        self.assertEqual(waivers.questionable_line(doubts, fas), "Questionable: Hurts 35% to play.")
        doubts[0]["cover"] = 11.5
        self.assertEqual(waivers.questionable_line(doubts, fas), "Hurts 35% to play: Minshew is the best add before his game.")

    def test_s3_a_slight_doubt_starter_is_not_named(self):
        """Foxtrot ("6") Questionable 90%; Delta ("4") unlisted at 93% (status.slight_doubt): only Foxtrot."""
        with with_chances({"6": 0.9, "4": 0.93}, statuses={"4": None}):
            w = board(statuses=HEALTHY, skill=POOL_RB, values=BASE, max_subs=2)
        self.assertEqual(w["questionable_line"], "Questionable: Foxtrot 90% to play.")

    def test_n1_heading_and_wording(self):
        import model
        doubts = [{"name": "Travis Kelce", "p_play": 0.88, "fits": ("TE",), "kickoff": None, "status": "Questionable"},
                  {"name": "DeVonta Smith", "p_play": 0.6, "fits": ("WR",), "kickoff": None, "status": "Doubtful"}]
        line = waivers.questionable_line(doubts, [])
        self.assertEqual(line, f"In doubt: Smith {model.to_play(0.6)}, Kelce {model.to_play(0.88)}.")
        doubts[1]["status"] = "Questionable"
        self.assertTrue(waivers.questionable_line(doubts, []).startswith("Questionable: "))

    def test_n1_a_full_stop_in_a_name_adds_no_sentence(self):
        import re
        doubts = [{"name": "Amon-Ra St. Brown", "p_play": 0.3, "fits": ("WR",), "kickoff": None, "status": "Questionable"},
                  {"name": "Odell Beckham Jr.", "p_play": 0.8, "fits": ("WR",), "kickoff": None, "status": "Questionable"}]
        fas = [{"name": "D.J. Moore", "pos": "WR", "exp_pts": 12.0, "kickoff": "2030-01-01T00:00:00Z"}]
        line = waivers.questionable_line(doubts, fas)
        self.assertIn("Moore is the best add", line)
        self.assertLessEqual(len(re.findall(r"[.!?](?=\s|$)", line)), 2, line)       # any full stop counts
        self.assertLessEqual(len(line), 140)


class MyQbDoubt(unittest.TestCase):
    def test_s4_a_kicked_off_qb_in_doubt_makes_no_backup_a_starter(self):
        """my_qb_doubt reads doubt_plays' test (model.player_in_doubt, still to play, not on bye): my QB
        at 35% to play whose game has kicked off is past doubt, so my backup QB ("25", 5 a week: under the
        banked QB in DropCost's lineup) is no starter (R5); before kickoff he is the cover."""
        def backup(w):
            return [d.get("starter") for d in w["drop_candidates"] if d["player_id"] == "25"]
        with with_chances({MY_QB: 0.35}):
            pre = board(my_qb=20.0, fa_qb=14.0, max_subs=2, my_backup=5.0, statuses=HEALTHY)
        with with_chances({MY_QB: 0.35}, locked={MY_QB}):
            post = board(my_qb=20.0, fa_qb=14.0, max_subs=2, my_backup=5.0, statuses=HEALTHY)
        self.assertEqual(backup(pre), [True])
        self.assertEqual(backup(post), [False])


class LaterWeekChance(unittest.TestCase):
    def test_s2_my_qb_next_week_counts_unless_our_model_says_he_misses(self):
        """The reviewer's scenario A: my QB (20) 35% this week, next week priced at chance x 20 (p_back).
        At 60% our model says he plays: next week is his 20, so no free-agent QB (14) lists. At 40% he
        doesn't: next week is a hole and the free-agent QB lists for it."""
        real = waivers.as_drop
        out = {}
        for pb in (0.6, 0.4):
            def as_drop(ctx, p, wk, pb=pb):
                c = real(ctx, p, wk)
                return {**c, "ros": {**c["ros"], "p_back": {WK + 1: pb}}} if c["id"] == MY_QB else c
            with mock.patch.object(waivers, "as_drop", as_drop):
                w = board(my_qb=20.0, fa_qb=14.0, doubt=0.35, max_subs=2, my_weeks={WK + 1: 20.0 * pb}, statuses=HEALTHY)
            out[pb] = [r for r in w["targets"] if r["pos"] == "QB"]
        self.assertEqual(out[0.6], [])
        self.assertTrue(out[0.4])
        self.assertEqual({x["week"] for x in out[0.4][0]["importance"]["weeks"] if x["gain"] > 0.05}, {WK + 1})


class ThisWeekOnly(unittest.TestCase):
    def test_n4_rows_and_stakes_agree(self):
        """this_week_only is stakes.future_value's one test (LATER_MIN): a row with 0.3 later points is
        this week only for both; every row on a board agrees."""
        step = {"importance": {"weeks": [{"week": WK, "gain": 5.0}, {"week": WK + 1, "gain": 0.3}]}, "gain_ros": 0.0}
        self.assertFalse(stakes.future_value(step, WK))
        w = board(my_qb=20.0, fa_qb=24.0, statuses=HEALTHY)
        self.assertTrue(w["targets"])
        for r in w["targets"]:
            self.assertEqual(r["this_week_only"], not stakes.future_value(r, WK), r["player_id"])
        # the rows read stakes' constants: raised out of reach, every row is this week only
        with mock.patch.multiple(stakes, LATER_MIN=1e9, LATER_ROS_MIN=1e9):
            w = board(my_qb=20.0, fa_qb=24.0, statuses=HEALTHY)
        self.assertTrue(w["targets"])
        self.assertTrue(all(r["this_week_only"] for r in w["targets"]))


class FullSimsOnlyForListedRows(unittest.TestCase):
    def test_unlisted_rows_take_no_full_simulation_when_few_are_listed(self):
        """R4b: fewer than TARGET_ROWS rows list, and the cut binds (QUICK_ROWS 4, IMPORTANCE_ROWS 2).
        My other starters at 15, so my last FLEX "2" (10 a week) is the weakest; three extra WRs and three
        extra backs a hair over him (10.05-10.15; three a position keeps DropCost's 4th-best floor under
        him) pass the screen (DropCost's lineup gains with him in it) yet add under MIN_GAIN net of the
        drop: quick rows that won't be listed. (Was: my Questionable WR "6" screened them in as covers; owner, 11 Dec 2026, no more.) After the cut's best IMPORTANCE_ROWS, a full
        simulation goes only to a row that is listed (or the plan's claim), never to one that isn't."""
        calls, real = [], waivers.bid_value.importance

        def spy(roster, cand, *a, **kw):
            calls.append((cand["id"], cand["pos"], kw.get("sims", waivers.bid_value.N_SIMS)))
            return real(roster, cand, *a, **kw)
        skill = {str(410 + i): (f"More W{i}", "WR" if i < 3 else "RB", "DDD", fixtures.USAGE["20" if i < 3 else "21"])
                 for i in range(6)}
        vals = {**BASE, **{x: flat(15.0, WK) for x in ("1", "4", "5", "6", "7")},
                **{q: flat(10.05 + 0.05 * (i % 3), WK) for i, q in enumerate(skill)}}
        with mock.patch.object(waivers.bid_value, "importance", spy), \
                mock.patch.multiple(waivers, QUICK_ROWS=4, IMPORTANCE_ROWS=2, SECOND_LOOK=0):
            w = board(skill={**POOL_RB, **skill}, values=vals, max_subs=2, statuses=HEALTHY)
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
