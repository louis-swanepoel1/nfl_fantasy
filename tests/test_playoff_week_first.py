"""Playoff weeks: this week first (owner, 16 Dec 2026: "Waiver in the playoffs shouldn't be focused on
the future. This week is the most important. This win is the priority"; "Mcckonkey as a drop is also a
horrible call"). In a playoff week every waiver value reads the one weight, bid_value.week_weights on
the brackets' shares (stakes.bracket_week_shares): a later week counts only by the chance my game then
decides a goal. A K/DEF switch better only in Week 17 is no switch for a toilet-bowl team, and a drop
made before his game costs this week at its full weight. Regular-season weeks are unchanged."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import bid_value  # noqa: E402
import stakes  # noqa: E402
import waivers  # noqa: E402
from model import PLAYOFF_WEEKS, PLAYOFF_WEIGHT  # noqa: E402

WK = PLAYOFF_WEEKS[0]
GOALS = {"playoffs": 1.0, "title": 1.0, "avoid_last": 0.5}
# A toilet-bowl team: a last-place-path game this week; next week only if it loses, Week 17's
# last-place game only if it loses twice (bracket_odds week_goal).
TOILET = stakes.bracket_week_shares({WK: {"title": 0.0, "last": 1.0}, WK + 1: {"title": 0.0, "last": 0.5},
                                     WK + 2: {"title": 0.0, "last": 0.2}}, GOALS)
# A title-bracket team alive in both later weeks with a fair chance.
TITLE = stakes.bracket_week_shares({WK: {"title": 1.0, "last": 0.0}, WK + 1: {"title": 0.6, "last": 0.0},
                                    WK + 2: {"title": 0.35, "last": 0.0}}, GOALS)
MINE = {WK: 9.0, WK + 1: 8.0, WK + 2: 8.0}        # Bucs: better this week
SWITCH = {WK: 8.5, WK + 1: 8.0, WK + 2: 11.0}     # Chiefs: worse this week, better in Week 17
SLOTS = ["RB", "WR", "FLEX"]


def card(pid, pos, weekly):
    vals = [v or 0.0 for v in weekly.values()]
    return {"id": pid, "name": pid.upper(), "pos": pos,
            "ros": {"weekly": weekly, "value": round(sum(vals) / len(vals), 2), "byes": []}}


class PlayoffWeights(unittest.TestCase):
    def test_one_weight_from_the_brackets(self):
        w = bid_value.week_weights(WK, TOILET)
        self.assertTrue(waivers.playoff_goal_weeks(TOILET))
        self.assertFalse(waivers.playoff_goal_weeks(0.6))
        self.assertAlmostEqual(w[WK], PLAYOFF_WEIGHT * 0.5)
        self.assertLess(w[WK + 1], w[WK])
        self.assertLess(w[WK + 2], w[WK + 1])
        # A place game (no goal) counts 0.
        self.assertEqual(stakes.bracket_week_shares({WK: {"title": 0.0, "last": 0.0}}, GOALS)[WK], 0.0)

    def test_toilet_bowl_def_worse_now_better_week_17_is_no_switch(self):
        w = bid_value.week_weights(WK, TOILET)
        gain = waivers.goal_avg(SWITCH, WK, w) - waivers.goal_avg(MINE, WK, w)
        self.assertLess(gain, waivers.PIVOT_GAIN)
        self.assertLess(gain, 0.2)
        # Counting every week alike (the bug: weights all 1) would have suggested the switch.
        flat = {x: 1.0 for x in w}
        self.assertGreaterEqual(waivers.goal_avg(SWITCH, WK, flat) - waivers.goal_avg(MINE, WK, flat),
                                waivers.PIVOT_GAIN)

    def test_title_team_alive_still_counts_later_weeks(self):
        w = bid_value.week_weights(WK, TITLE)
        better_later = {WK: 8.9, WK + 1: 12.0, WK + 2: 12.0}
        self.assertGreater(waivers.goal_avg(better_later, WK, w) - waivers.goal_avg(MINE, WK, w),
                           waivers.PIVOT_GAIN)
        self.assertGreater(w[WK + 2], 0.0)

    def test_dead_weeks_count_nothing(self):
        w = bid_value.week_weights(WK, {WK: 0.5, WK + 1: 0.0, WK + 2: 0.0})
        self.assertEqual(waivers.goal_avg({WK: 3.0, WK + 1: 20.0, WK + 2: 20.0}, WK, w), 3.0)
        self.assertEqual(waivers.goal_avg({WK: 3.0, WK + 1: 20.0}, WK + 1, w), 0.0)


class PlayoffDropCost(unittest.TestCase):
    def roster(self):
        # "now" starts this week only (a hole later: 0); the others start every week.
        return [card("rb1", "RB", {WK: 14.0, WK + 1: 14.0, WK + 2: 14.0}),
                card("wr1", "WR", {WK: 13.0, WK + 1: 13.0, WK + 2: 13.0}),
                card("flex", "RB", {WK: 6.0, WK + 1: 9.0, WK + 2: 9.0}),
                card("now", "WR", {WK: 12.0, WK + 1: 1.0, WK + 2: 1.0})]

    def test_this_week_starter_costs_this_week_in_full(self):
        cards = self.roster()
        w = bid_value.week_weights(WK, TOILET)
        this = {c["id"]: c["ros"]["weekly"][WK] for c in cards}
        dc = waivers.DropCost(SLOTS, cards, WK, None, this, (), {}, w, playoff=True)
        self.assertIn(WK, dc.starts("now"))
        # Without him this week the flex back (6) plays: 12 - 6 at this week's full weight.
        self.assertAlmostEqual(dc.loss("now"), round(w[WK] * 6.0, 2), places=2)
        rows = [dc.mark({"player_id": c["id"], "name": c["name"], "pos": c["pos"], "ros": c["ros"]["value"],
                         "starter": c["id"] in ("rb1", "wr1", "now"), "keeper_loss": 0.0}) for c in cards]
        listed = waivers.drop_candidates_by_cost(rows, WK, weights=w, playoff=True)
        self.assertNotIn("now", [d["player_id"] for d in listed])
        # A pickup who can't play this week doesn't win this week back.
        add = ("WR", {WK: 30.0, WK + 1: 1.0, WK + 2: 1.0})
        self.assertAlmostEqual(dc.loss("now", add, now=False), round(w[WK] * 6.0, 2), places=2)
        self.assertLess(dc.loss("now", add, now=True), 0.0)

    def test_close_call_starter_is_the_last_drop(self):
        """McConkey: starts this week with a bench player 0.1 behind and is worse later. In a playoff
        week he is still this week's starter: not a drop candidate, and the last drop for a pickup."""
        cards = [card("rb1", "RB", {WK: 14.0, WK + 1: 14.0, WK + 2: 14.0}),
                 card("wr1", "WR", {WK: 13.0, WK + 1: 13.0, WK + 2: 13.0}),
                 card("mc", "WR", {WK: 11.4, WK + 1: 10.2, WK + 2: 10.4}),
                 card("ete", "RB", {WK: 11.3, WK + 1: 12.2, WK + 2: 11.9}),
                 card("bry", "WR", {WK: 9.7, WK + 1: 9.5, WK + 2: 9.1})]
        slots = ["RB", "WR", "FLEX"]
        w = bid_value.week_weights(WK, TOILET)
        this = {c["id"]: c["ros"]["weekly"][WK] for c in cards}
        dc = waivers.DropCost(slots, cards, WK, None, this, (), {}, w, playoff=True)
        self.assertIn("mc", dc.lineups[WK])
        self.assertIn(WK, dc.starts("mc"))
        rows = [dc.mark({"player_id": c["id"], "name": c["name"], "pos": c["pos"], "ros": c["ros"]["value"],
                         "starter": c["id"] in dc.lineups[WK], "keeper_loss": 0.0}) for c in cards]
        self.assertNotIn("mc", [d["player_id"] for d in waivers.drop_candidates_by_cost(rows, WK, weights=w, playoff=True)])
        by = {r["player_id"]: r for r in rows}
        add = ("WR", {WK: 12.0, WK + 1: 12.0, WK + 2: 12.0})
        self.assertEqual(dc.best_drop([by["mc"], by["bry"]], add, now=True)["player_id"], "bry")
        # Regular season: he is the cheaper drop by the sums (unchanged).
        reg = waivers.DropCost(slots, cards, WK, None, this, (), {}, w)
        self.assertEqual(reg.starts("mc"), [])

    def test_regular_season_unchanged(self):
        cards = self.roster()
        w = bid_value.week_weights(WK, TOILET)
        this = {c["id"]: c["ros"]["weekly"][WK] for c in cards}
        old = waivers.DropCost(SLOTS, cards, WK, None, this, (), {}, w)
        self.assertEqual(old.starts("now"), [])
        self.assertEqual(old.loss("now"), 0.0)
        reg = waivers.DropCost(SLOTS, cards, WK, None, this, (), {}, bid_value.week_weights(WK, 0.6), playoff=False)
        self.assertEqual(reg.loss("now"), 0.0)


class StreamIsTheSwitch(unittest.TestCase):
    def test_no_stream_line_for_the_switch_player(self):
        """The DEF card never says "No stream of Chiefs: ... over Chiefs" when the plan's switch claims
        the Chiefs (one move, one line); the switch's own line stays."""
        out = {"plan": {"steps": [{"kind": "claim", "add": {"id": "KC", "name": "Chiefs", "pos": "DEF"},
                                   "drop": {"id": "TB", "name": "Buccaneers"}, "fallback_of": None,
                                   "this_week": 11.2, "gain_week": 2.5}],
                        "stream_off": {}, "refused": [], "skipped": []},
               "defense": {"mine": {"id": "TB", "name": "Buccaneers"},
                           "stream": [{"player_id": "KC", "name": "Chiefs"}],
                           "pivot": [{"player_id": "KC", "name": "Chiefs"}],
                           "advice": [{"kind": "stream", "player_id": "KC", "text": "Stream Chiefs"},
                                      {"kind": "pivot", "player_id": "KC", "text": "Switch to Chiefs"}]}}
        waivers.kdef_advice_from_plan(out)
        texts = [a["text"] for a in out["defense"]["advice"]]
        self.assertFalse(any("stream" in t.lower() for t in texts), texts)
        self.assertTrue(any(t.startswith("Switch to Chiefs") for t in texts), texts)

    def test_plan_names_no_stream_of_the_switch_player(self):
        """Review (16 Dec): the stream and the switch are the same DEF (Chiefs). The plan's skipped list
        never says "Stream Chiefs not claimed" (it compared the next stream, the Packers, with the
        Chiefs): the switch claims him and starts him this week."""
        def cand(pid, name, wk, ros):
            return {"player_id": pid, "name": name, "team": pid, "this_week": wk, "ros": ros,
                    "playoff_avg": ros, "opp": "XXX", "availability": {"status": "waivers"}}
        kc, gb = cand("KC", "Chiefs", 11.2, 10.3), cand("GB", "Packers", 10.7, 9.1)
        kd = {"mine": {"id": "TB", "name": "Buccaneers", "this_week": 8.7, "ros": 9.2, "playoff_avg": 8.8},
              "stream": [kc, gb], "pivot": [kc], "goal_weeks": True,
              "advice": [{"kind": "stream", "player_id": "KC"}, {"kind": "pivot", "player_id": "KC"}]}
        market = {"uncontested": {"n": 5, "median": 2, "max": 5}, "contested": {"n": 5, "median": 8, "p75": 11, "max": 29}}
        drops = [{"player_id": "b1", "name": "Bench", "pos": "WR", "ros": 1.0, "cost": 0.0}]
        p = waivers.claim_plan(kd, "DEF", market, 48, drops, set(), kd["stream"], "Wed")
        self.assertEqual([x["add"]["id"] for x in p["steps"]], ["KC"])
        self.assertTrue(p["steps"][0]["why"].startswith("In the games that count"))
        self.assertFalse(any("Stream" in s for s in p["skipped"]), p["skipped"])
        self.assertFalse(p.get("stream_off"))


class BracketByeWeek(unittest.TestCase):
    def test_a_dead_week_starter_is_no_playoff_starter(self):
        """A bracket bye (or a place game, or out): this week weighs 0, so this week's starter is priced
        on the weeks that count like anyone else, not kept as "this week's starter"."""
        cards = PlayoffDropCost().roster()
        w = bid_value.week_weights(WK, {WK: 0.0, WK + 1: 1.0, WK + 2: 0.6})
        this = {c["id"]: c["ros"]["weekly"][WK] for c in cards}
        dc = waivers.DropCost(SLOTS, cards, WK, None, this, (), {}, w, playoff=True)
        self.assertIn("now", dc.lineups[WK])
        self.assertFalse(dc.playoff_starter("now"))
        self.assertNotIn(WK, dc.starts("now"))
        self.assertEqual(dc.loss("now"), 0.0)
        # Eliminated or season over: every week 0, nobody is held as this week's starter.
        dead = waivers.DropCost(SLOTS, cards, WK, None, this, (), {}, bid_value.week_weights(WK, {}), playoff=True)
        self.assertFalse(dead.playoff_starter("now"))

    def test_kicked_off_starter_is_banked(self):
        cards = PlayoffDropCost().roster()
        w = bid_value.week_weights(WK, TOILET)
        this = {c["id"]: c["ros"]["weekly"][WK] for c in cards}
        dc = waivers.DropCost(SLOTS, cards, WK, None, this, {"now"}, {}, w, playoff=True)
        self.assertFalse(dc.playoff_starter("now"))
        self.assertEqual(dc.loss("now"), 0.0)


if __name__ == "__main__":
    unittest.main()
