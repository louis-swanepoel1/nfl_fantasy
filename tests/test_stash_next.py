"""Stand-out stash for next week (owner, 23 Dec 2026; reports/research_stash_next_week.md, bars 3.0 / 6.0):
waivers.stash_next, the plan's skill step (build_plan) and the suggestion's words. Offline, standard library."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import suggestions  # noqa: E402
import waivers  # noqa: E402

WK = 14
WTS = {w: 1.0 for w in range(WK, 18)}


def row(pid, pos="TE", weeks=None, drop="d1", now=False, value=4.0, verdict="bid", status="waivers", gain_wk=0.4):
    """A waiver row with an importance block: weeks {week: (starts, gain, replaces)}."""
    ws = [{"week": WK, "starts": now, "gain": 1.0 if now else 0.0, "replaces": []}]
    for w, (st, g, rep) in (weeks or {}).items():
        ws.append({"week": w, "starts": st, "gain": g, "replaces": rep})
    return {"player_id": pid, "name": f"Pat {pid.title()}", "pos": pos, "team": "NO",
            "importance": {"weeks": ws, "class": "starter soon", "pts_over_lineup": 3.0, "gain_wk": gain_wk,
                           "value_dollars": value, "verdict": verdict, "suggested": 2},
            "drop": {"player_id": drop, "name": "Drew Dropper"}, "bid": {"suggested": 2, "likely": 1},
            "availability": {"status": status}, "gain": gain_wk, "this_week": 3.0, "ros": 4.0}


MINE = [{"id": "olave", "name": "Chris Olave", "pos": "WR", "slot": "WR", "byes": [15], "starter": True},
        {"id": "kraft", "name": "Tucker Kraft", "pos": "TE", "slot": "TE", "byes": [15], "starter": True},
        {"id": "flexrb", "name": "Rico Back", "pos": "RB", "slot": "FLEX", "byes": [16], "starter": True},
        {"id": "hurt", "name": "Hank Hurt", "pos": "RB", "slot": "RB", "byes": [], "starter": True}]
VAL = {"olave": {16: 10.0, 17: 10.0}, "kraft": {16: 8.0, 17: 8.0}, "flexrb": {15: 9.0, 17: 9.0},
       "hurt": {}}


def stash(rows, wts=WTS, kept=()):
    return waivers.stash_next(rows, WK, wts, MINE, VAL, 17, kept)


class StashNext(unittest.TestCase):
    def test_bye_cover_at_3_5_shows(self):
        out = stash([row("a", weeks={15: (True, 3.5, ["a waiver pickup"])})])
        self.assertEqual(len(out), 1)
        q = out[0]
        self.assertEqual((q["week"], q["gain"], q["reason"]), (15, 3.5, "covers Kraft's bye"))
        self.assertTrue(q["bye_cover"])
        self.assertEqual(q["bid"], 2)
        self.assertEqual(q["drop"]["name"], "Drew Dropper")

    def test_2_9_next_week_is_no_stash(self):
        self.assertEqual(stash([row("a", weeks={15: (True, 2.9, [])})]), [])
        # ...and he is still the ordinary row rule 8 makes him (plays_for_me on his own average).
        self.assertFalse(waivers.plays_for_me(row("a", gain_wk=0.4)))
        self.assertTrue(waivers.plays_for_me(row("a", gain_wk=0.6)))

    def test_two_weeks_out_needs_6(self):
        out = stash([row("a", pos="RB", weeks={15: (False, 0.0, []), 16: (True, 6.0, [])})])
        self.assertEqual([(q["week"], q["reason"]) for q in out], [(16, "covers Back's bye")])
        self.assertEqual(stash([row("a", pos="RB", weeks={16: (True, 5.9, [])})]), [])

    def test_one_per_spot_and_at_most_three(self):
        rows = [row("t1", weeks={15: (True, 4.0, [])}), row("t2", weeks={15: (True, 5.0, [])}),   # Kraft's bye
                row("w1", pos="WR", weeks={15: (True, 7.0, [])}),                                  # Olave's bye
                row("r1", pos="RB", weeks={15: (True, 3.2, [])}),                                  # Hurt out
                row("r2", pos="RB", weeks={15: (False, 0.0, []), 16: (True, 6.5, [])})]            # Back's bye
        out = stash(rows)
        self.assertEqual(len(out), 3)
        self.assertEqual([q["id"] for q in out], ["w1", "r2", "t2"])   # most gain first; t2 beats t1 at TE
        self.assertNotIn("t1", [q["id"] for q in out])

    def test_one_per_spot_alone(self):
        # Two TEs for the same hole (Kraft's bye) and two WRs over the same starter: one row each spot, the
        # better one, with no cap to hide a second (review: the 3-row cap masked a broken key).
        out = stash([row("t1", weeks={15: (True, 4.0, [])}), row("t2", weeks={15: (True, 5.0, [])})])
        self.assertEqual([q["id"] for q in out], ["t2"])
        out = waivers.stash_next([row("w1", pos="WR", weeks={15: (True, 3.4, ["Chris Olave"])}),
                                  row("w2", pos="WR", weeks={15: (True, 4.4, ["Chris Olave"])})], WK, WTS, [], VAL, 17)
        self.assertEqual([q["id"] for q in out], ["w2"])

    def test_certain_absence_reason(self):
        out = stash([row("r1", pos="RB", weeks={15: (True, 3.2, [])})])
        self.assertEqual(out[0]["reason"], "fills in for Hurt, out Week 15")

    def test_beats_a_starter_reason(self):
        mine = [m for m in MINE if m["id"] == "olave"]
        out = waivers.stash_next([row("w", pos="WR", weeks={16: (True, 3.4, ["Chris Olave"])}),
                                  row("x", pos="WR", weeks={15: (False, 0.0, [])})], WK, WTS, mine, VAL, 17)
        self.assertEqual(out, [])     # w's lead-1 week is 15; 16 is lead 2 and needs 6
        out = waivers.stash_next([row("w", pos="WR", weeks={15: (True, 3.4, ["Chris Olave"])})], WK, WTS,
                                 [], VAL, 17)
        self.assertEqual(out[0]["reason"], "starts over Olave")

    def test_starter_this_week_is_no_stash(self):
        self.assertEqual(stash([row("a", now=True, weeks={15: (True, 9.0, [])})]), [])

    def test_possible_keeper_never_the_drop(self):
        rows = [row("a", weeks={15: (True, 4.0, [])}, drop="keeper1")]
        self.assertEqual(stash(rows, kept={"keeper1"}), [])
        self.assertEqual(len(stash(rows)), 1)

    def test_k_def_and_qb_left_out(self):
        for pos in ("K", "DEF", "QB"):
            self.assertEqual(stash([row("a", pos=pos, weeks={15: (True, 9.0, [])})]), [])

    def test_week_that_doesnt_count_shows_none(self):
        # A playoff week whose game decides nothing (a bracket bye, a place game): weight 0, no row.
        wts = {**WTS, 15: 0.0, 16: 0.0}
        self.assertEqual(stash([row("a", weeks={15: (True, 9.0, [])}),
                                row("b", pos="RB", weeks={16: (True, 9.0, [])})], wts), [])
        # Past the season's last week: none.
        self.assertEqual(waivers.stash_next([row("a", weeks={18: (True, 9.0, [])})], 17, {17: 1.0, 18: 1.0},
                                            MINE, VAL, 17), [])

    def test_free_add_has_no_bid(self):
        out = stash([row("a", weeks={15: (True, 4.0, [])}, status="free_agent")])
        self.assertIsNone(out[0]["bid"])
        self.assertIn("Free add.", waivers.stash_text(out[0]))

    def test_words_capped(self):
        long = row("a", weeks={15: (True, 13.25, [])})
        long["name"] = "Bartholomew-Alexander Constantinopoulos-Wellington III"
        mine = [{**MINE[1], "name": "Maximilian Featherstonehaugh-Vanderbilt Jr."}]
        q = waivers.stash_next([long], WK, WTS, mine, VAL, 17)[0]
        t = waivers.stash_text(q)
        self.assertLessEqual(len(t), 140)
        self.assertNotIn("slot", t.lower())
        self.assertLessEqual(t.count(". "), 1)


class StashPlan(unittest.TestCase):
    def plan(self, skill_rows, stash_rows, full):
        out = {"faab_left": 100, "timing": {}, "_week": WK, "stash_next": stash_rows, "_stash_rows": full}
        return waivers.build_plan(out, [], skill_rows, {})

    def test_stash_is_the_step_when_no_add(self):
        r = row("a", weeks={15: (True, 4.0, [])})
        q = stash([r])
        p = self.plan([], q, {"a": r})
        s = p["steps"][0]
        self.assertEqual(s["add"]["id"], "a")
        self.assertEqual(s["stash"], {"week": 15, "reason": "covers Kraft's bye", "gain": 4.0})
        b = {"week": WK, "waivers": {"plan": p}, "generated_at": "2026-12-15T10:00:00+00:00"}
        items = suggestions.waivers_plan(b)
        self.assertEqual(items[0]["text"], "Stash A for Week 15: covers Kraft's bye, +4.0")
        self.assertEqual(items[0]["why"], "Bid $2, drop Dropper.")
        self.assertIsNone(items[0].get("kickoff_utc"))
        for it in items:
            self.assertLessEqual(len(it["text"]) + len(it.get("why") or ""), 140 + 140)
            self.assertNotIn("slot", (it["text"] + (it.get("why") or "")).lower())

    def test_free_add_goes_stale_at_his_kickoff(self):
        # Game day, after the run: a free add until his kickoff, then a claim at the next run (review).
        r = row("a", weeks={15: (True, 4.0, [])}, status="free_agent")
        r["availability"]["kickoff_utc"] = "2026-12-15T18:00:00Z"
        q = stash([r])
        self.assertEqual(q[0]["kickoff_utc"], "2026-12-15T18:00:00Z")
        p = self.plan([], q, {"a": r})
        self.assertEqual(p["steps"][0]["kind"], "now")
        b = {"week": WK, "waivers": {"plan": p}, "generated_at": "2026-12-15T10:00:00+00:00"}
        it = suggestions.waivers_plan(b)[0]
        self.assertEqual((it["why"], it.get("kickoff_utc")), ("Free add now, drop Dropper.", "2026-12-15T18:00:00Z"))
        self.assertEqual(it["after_kickoff"]["why"], "Claim at the next run, drop Dropper.")
        b["generated_at"] = "2026-12-15T19:00:00+00:00"     # built after his kickoff
        it = suggestions.waivers_plan(b)[0]
        self.assertEqual(it["why"], "Claim at the next run, drop Dropper.")
        self.assertIsNone(it.get("kickoff_utc"))

    def test_a_this_week_starter_keeps_the_step(self):
        top = row("now", pos="WR", now=True, weeks={15: (True, 1.0, [])}, value=2.0, gain_wk=1.0)
        top["importance"]["pts_over_lineup"] = 2.0
        r = row("a", weeks={15: (True, 4.0, [])}, value=9.0)
        p = self.plan([top], stash([r]), {"a": r})
        self.assertEqual(p["steps"][0]["add"]["id"], "now")
        self.assertNotIn("stash", p["steps"][0])

    def test_skipped_bid_is_no_step(self):
        r = row("a", weeks={15: (True, 4.0, [])}, value=0.5, verdict="skip")
        q = stash([r])
        self.assertFalse(q[0]["worth_claim"])
        self.assertEqual(self.plan([], q, {"a": r})["steps"], [])


if __name__ == "__main__":
    unittest.main()
