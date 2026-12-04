"""Waiver moves weighed by this week's stakes (scripts/stakes.py). Offline, synthetic."""
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import stakes  # noqa: E402

UTC = timezone.utc
NOW = datetime(2026, 11, 26, 10, 0, tzinfo=UTC)
RUNS = ["2026-11-26T15:06:00Z", "2026-11-27T15:06:00Z", "2026-11-28T15:06:00Z", "2026-11-29T15:06:00Z",
        "2026-12-02T15:06:00Z"]


def board(win=0.5, if_win=0.58, if_lose=0.09):
    return {"week": 12,
            "matchup": {"win_prob": win, "my_p10": 90, "my_p90": 156, "their_p10": 92, "their_p90": 155},
            "league_odds": {"playoff_week_start": 15,
                            "teams": [{"me": True, "title_prob": 0.066}],
                            "swing": [{"week": 12, "win_prob": win, "playoff_if_win": if_win, "playoff_if_lose": if_lose,
                                       "title_if_win": 0.136, "title_if_lose": 0.009,
                                       "last_if_win": 0.02, "last_if_lose": 0.08},
                                      {"week": 13, "win_prob": 0.37, "playoff_if_win": 0.58, "playoff_if_lose": 0.14,
                                       "title_if_win": 0.153, "title_if_lose": 0.015},
                                      {"week": 14, "win_prob": 0.42, "playoff_if_win": 0.54, "playoff_if_lose": 0.13,
                                       "title_if_win": 0.139, "title_if_lose": 0.013}]},
            "goals": {"playoffs": 1.0, "title": 1.0, "avoid_last": 0.5},
            "waivers": {"timing": {"runs_utc": RUNS}, "claim_rates": {"TE": 0.205},
                        "targets": [{"player_id": "T", "pos": "TE", "trending_adds": 62595},
                                    {"player_id": "H", "pos": "TE", "trending_adds": 170073},
                                    {"player_id": "S", "pos": "TE", "trending_adds": None}]}}


def step(gains, starts_now=False, kind="claim"):
    return {"kind": kind, "add": {"id": "T", "name": "Brenton Strange", "pos": "TE"}, "drop": {"id": "CLE", "name": "Cleveland Browns"},
            "importance": {"weeks": [{"week": w, "gain": g, "starts": starts_now and w == 12} for w, g in gains.items()]}}


STRANGE = {12: -1.0, 13: 1.48, 14: 0.5, 15: 1.01, 16: 0.89, 17: 0.31}
SUN_KO = datetime(2026, 11, 29, 18, 0, tzinfo=UTC)


class Stakes(unittest.TestCase):
    def test_slope_is_largest_in_an_even_game(self):
        self.assertGreater(stakes.slope(0.5, 35), stakes.slope(0.2, 35))
        self.assertAlmostEqual(stakes.slope(0.5, 35), 0.3989 / 35, places=4)

    def test_points_this_week_count_by_the_stakes(self):
        wv = stakes.week_values(board())
        wv_low = stakes.week_values(board(if_win=0.30, if_lose=0.25))
        self.assertGreater(wv[12]["playoff"], 5 * wv_low[12]["playoff"])    # a must-win week weighs more
        self.assertIn(16, wv)                                                # playoff weeks valued in title odds
        self.assertEqual(wv[16]["playoff"], 0.0)

    def test_wait_for_the_run_after_the_drop_plays(self):
        st = stakes.weigh(step(STRANGE), board(), stakes.week_values(board()), SUN_KO, NOW)
        self.assertEqual(st["verdict"], "worth it")
        self.assertEqual(st["when"], "after_drop_plays")
        self.assertEqual(st["run_utc"], "2026-12-02T15:06:00Z")            # first run after Sunday's game
        self.assertLess(st["title_now"], 0)
        self.assertGreater(st["title_later"], -st["title_now"])
        self.assertTrue(0 < st["breakeven_risk"] < 1)

    def test_claim_now_when_he_starts_this_week_or_is_in_demand(self):
        wv = stakes.week_values(board())
        self.assertEqual(stakes.weigh(step(STRANGE, starts_now=True), board(), wv, SUN_KO, NOW)["when"], "now")
        nohist = board()
        del nohist["waivers"]["claim_rates"]       # no league history: in-demand players are claimed now
        self.assertEqual(stakes.weigh(step(STRANGE), nohist, stakes.week_values(nohist), SUN_KO, NOW,
                                      trending=500_000)["when"], "now")
        self.assertEqual(stakes.weigh(step({12: 0.5, 13: 1.0}), board(), wv, SUN_KO, NOW)["when"], "now")  # gains now
        self.assertEqual(stakes.weigh(step(STRANGE), board(), wv, None, NOW)["when"], "now")    # drop not playing

    def test_decision_table_and_claim_risk(self):
        st = stakes.weigh(step(STRANGE), board(), stakes.week_values(board()), SUN_KO, NOW)
        opts = {o["option"]: o["utility"] for o in st["options"]}
        self.assertEqual(set(opts), {"claim now", "wait", "skip"})
        self.assertEqual(max(opts, key=opts.get), "wait")
        # 4 daily runs before Wednesday at 0.205 TE claims a run, his share of the interest ~26%.
        self.assertAlmostEqual(st["p_taken"], 1 - (1 - 0.205 * 62595 / (62595 + 170073 + 5000)) ** 4, places=3)
        hot = board()
        hot["waivers"]["claim_rates"]["TE"] = 2.0                  # TEs fly off waivers: claim now
        self.assertEqual(stakes.weigh(step(STRANGE), hot, stakes.week_values(hot), SUN_KO, NOW)["when"], "now")

    def test_avoiding_last_counts_by_the_owners_weight(self):
        b0 = board()
        b0["goals"] = {"avoid_last": 0.0}
        b1 = board()
        b1["goals"] = {"avoid_last": 2.0}
        self.assertGreater(stakes.week_values(b1)[12]["utility"], stakes.week_values(b0)[12]["utility"])
        self.assertGreater(stakes.week_values(board())[12]["last"], 0)

    def test_median_game_counts_a_second_win_point(self):
        """Audit P4: with league_average_match on, a point also buys a chance of beating the median.
        Each win point is priced once, by what it alone does to my odds (league_sim's counterfactual
        gap_h / gap_m): k·Δh + km·Δm. week_values and week_help share median_slope; off, nothing changes."""
        GH = {"playoff": 0.30, "title": 0.08, "last": -0.04}
        GM = {"playoff": 0.20, "title": 0.05, "last": -0.03}

        def med(on):
            b = board()
            b["matchup"]["beat_median_prob"] = 0.5
            b["league_odds"]["median_game"] = on
            for sw, pm in zip(b["league_odds"]["swing"], (0.5, 0.4, 0.45)):
                sw.update(median_prob=pm, gap_h=dict(GH), gap_m=dict(GM))
            return b
        on, off, plain = stakes.week_values(med(True)), stakes.week_values(med(False)), stakes.week_values(board())
        for w in (12, 13, 14):
            k, km = on[w]["win"], on[w]["median"]
            self.assertGreater(km, 0)
            self.assertAlmostEqual(on[w]["playoff"], k * GH["playoff"] + km * GM["playoff"], places=12)
            self.assertAlmostEqual(on[w]["title"], k * GH["title"] + km * GM["title"], places=12)
            self.assertAlmostEqual(on[w]["last"], -(k * GH["last"] + km * GM["last"]), places=12)
            self.assertEqual(off[w]["median"], 0.0)
        # The median's slope is on my score's spread widened for the other teams' median moving.
        sd = (156 - 90) / (2 * stakes.Z90) * (1 + 3.141592653589793 / 22) ** 0.5
        self.assertAlmostEqual(on[12]["median"], stakes.slope(0.5, sd), places=12)
        # This week: the matchup's and the median's chance per point equal week_help's view.
        self.assertAlmostEqual(on[12]["win"] + on[12]["median"], stakes.week_help(med(True), 1.0), places=9)
        self.assertAlmostEqual(off[12]["win"], stakes.week_help(med(False), 1.0), places=9)
        # Median off: identical to the same board without any median fields (the no-change control),
        # and a board without the counterfactual gaps keeps the if-win / if-lose gaps.
        bare = med(False)
        for sw in bare["league_odds"]["swing"]:
            sw.pop("median_prob"), sw.pop("gap_m")
        bare["matchup"].pop("beat_median_prob")
        self.assertEqual(off, stakes.week_values(bare))
        self.assertAlmostEqual(off[12]["playoff"], off[12]["win"] * GH["playoff"], places=12)
        self.assertAlmostEqual(plain[12]["playoff"], plain[12]["win"] * (0.58 - 0.09), places=12)
        # A decided cell (no gap) counts 0, not the head-to-head-only gap.
        b = med(True)
        b["league_odds"]["swing"][1]["gap_m"] = {"playoff": None, "title": None, "last": None}
        wv = stakes.week_values(b)
        self.assertAlmostEqual(wv[13]["playoff"], wv[13]["win"] * GH["playoff"], places=12)
        # Playoff weeks have no median game.
        self.assertNotIn("median", on[15])

    def test_toilet_bowl_weeks_count_toward_avoiding_last(self):
        b = board()
        b["league_odds"]["playoff_swing"] = [{"week": 16, "p_play": 0.6, "win_prob": 0.5, "title_if_win": 0.05,
                                              "title_if_lose": 0.0, "last_if_win": 0.0, "last_if_lose": 0.4}]
        wv = stakes.week_values(b)
        self.assertGreater(wv[16]["last"], 0)
        self.assertGreater(wv[16]["utility"], stakes.week_values(board())[16]["utility"])

    def test_not_worth_it_when_this_week_outweighs_later(self):
        # Nothing to wait for (the drop doesn't play this week): claim now or skip.
        st = stakes.weigh(step({12: -4.0, 13: 0.2}), board(), stakes.week_values(board()), None, NOW)
        self.assertEqual(st["verdict"], "not worth it")
        # With a run after the drop's game, the same move just waits.
        st = stakes.weigh(step({12: -4.0, 13: 0.2}), board(), stakes.week_values(board()), SUN_KO, NOW)
        self.assertEqual(st["when"], "after_drop_plays")

    def test_weigh_plan_annotates_steps_and_skips_without_odds(self):
        b = board()
        b["waivers"]["plan"] = {"steps": [step(STRANGE)]}
        players = [{"id": "CLE", "kickoff_utc": "2026-11-29T18:00:00Z", "bye": False}]
        stakes.weigh_plan(b, players, NOW)
        s = b["waivers"]["plan"]["steps"][0]["stakes"]
        self.assertEqual(s["when"], "after_drop_plays")
        self.assertIn("Browns'", s["text"])
        b2 = board()
        del b2["league_odds"]
        b2["waivers"]["plan"] = {"steps": [step(STRANGE)]}
        stakes.weigh_plan(b2, players, NOW)
        self.assertNotIn("stakes", b2["waivers"]["plan"]["steps"][0])

    def test_what_id_do_says_to_wait(self):
        import suggestions
        b = board()
        b["waivers"]["plan"] = {"steps": [{**step(STRANGE), "bid": 1, "likely": 2}]}
        stakes.weigh_plan(b, [{"id": "CLE", "kickoff_utc": "2026-11-29T18:00:00Z", "bye": False}], NOW,
                          sast=lambda d: d.strftime("%a %d %b %H:%M"))
        items = suggestions.waivers_plan(b)
        self.assertTrue(items[0]["text"].startswith("Claim Strange in Wed 02 Dec"))
        self.assertIn("drop Browns then", items[0]["text"])


def stream(order, name, gain_week, fallback_of=None, pos="DEF"):
    return {"kind": "claim", "order": order, "fallback_of": fallback_of, "bid": 1, "gain_week": gain_week,
            "gain_ros": None, "add": {"id": name, "name": name, "pos": pos}, "drop": {"id": "OK", "name": "Chig Okonkwo"}}


class Decided(unittest.TestCase):
    """Owner, 28 Nov: 'I'm 100% likely to win: why claim the Patriots?' A move for this week must
    move this week's result (matchup or median); a decided week, won or lost, gets none."""

    def plan_board(self, win, median=None):
        b = board(win=win)
        if median is not None:
            b["matchup"]["beat_median_prob"] = median
        ros = step(STRANGE)
        ros["order"], ros["fallback_of"], ros["bid"] = 3, None, 5
        b["waivers"]["plan"] = {"faab_left": 24, "spend": 3, "left_after": 21,
                                "steps": [stream(1, "New England Patriots", 1.9),
                                          stream(2, "Cleveland Browns", 1.7, fallback_of=1), ros],
                                "outcomes": [{"if": "Patriots win"}],
                                "later_runs": [{"retry": [{"name": "New England Patriots"}], "too_late": [],
                                                "alternatives": []}]}
        b["waivers"]["defense"] = {"advice": [{"kind": "stream", "player_id": "NE", "text": "Stream NE"}]}
        return b

    def test_won_week_drops_this_week_only_moves(self):
        b = self.plan_board(0.999, median=0.995)
        stakes.prune_plan(b)
        P = b["waivers"]["plan"]
        self.assertEqual(P["decided"], "won")
        self.assertEqual([s["add"]["name"] for s in P["steps"]], ["Brenton Strange"])   # future value stays
        self.assertEqual({s["add"]["name"] for s in P["not_needed"]}, {"New England Patriots", "Cleveland Browns"})
        self.assertEqual(P["outcomes"], [])
        self.assertEqual(P["later_runs"], [])
        self.assertEqual(P["spend"], 5)
        self.assertEqual(b["waivers"]["defense"]["advice"][0]["kind"], "hold")

    def test_lost_week_is_decided_too(self):
        b = self.plan_board(0.001, median=0.004)
        stakes.prune_plan(b)
        self.assertEqual(b["waivers"]["plan"]["decided"], "lost")
        self.assertEqual(len(b["waivers"]["plan"]["steps"]), 1)

    def test_close_week_or_open_median_keeps_the_stream(self):
        for win, med in ((0.6, None), (0.999, 0.5)):
            b = self.plan_board(win, median=med)
            stakes.prune_plan(b)
            self.assertNotIn("decided", b["waivers"]["plan"], (win, med))
            self.assertEqual(len(b["waivers"]["plan"]["steps"]), 3, (win, med))

    def test_suggestion_says_no_moves_needed(self):
        import suggestions
        b = self.plan_board(0.999, median=0.995)
        b["waivers"]["plan"]["steps"] = b["waivers"]["plan"]["steps"][:2]     # no future move either
        stakes.prune_plan(b)
        it = suggestions.waivers_plan(b)
        self.assertEqual(it[0]["text"], "No moves needed this week")
        self.assertIn("100% to win", it[0]["why"])
        b = self.plan_board(0.001)
        b["waivers"]["plan"]["steps"] = b["waivers"]["plan"]["steps"][:2]
        stakes.prune_plan(b)
        self.assertEqual(suggestions.waivers_plan(b)[0]["text"], "No pickup can save this week")
        self.assertEqual(suggestions.waivers_kdef(b), [])           # the stream became a hold


class RecentDrops(unittest.TestCase):
    """Owner, 28 Nov: the plan said drop the Browns for Strange; I did, and it then suggested claiming
    the Browns back. A player I dropped this week is never suggested as an add."""

    def test_dropped_this_week_unless_readded(self):
        import waivers
        now = datetime(2026, 11, 28, 20, 0, tzinfo=UTC)
        ms = lambda d: int(d.timestamp() * 1000)  # noqa: E731
        tx = [{"status": "complete", "leg": 12, "status_updated": ms(datetime(2026, 11, 26, 15, 6, tzinfo=UTC)),
               "adds": {"STR": 11}, "drops": {"CLE": 11}},
              {"status": "complete", "leg": 12, "status_updated": ms(datetime(2026, 11, 27, 15, 6, tzinfo=UTC)),
               "adds": {"X": 3}, "drops": {"Y": 3}},                                   # another team's drop
              {"status": "complete", "leg": 10, "status_updated": ms(datetime(2026, 11, 10, tzinfo=UTC)),
               "adds": None, "drops": {"OLD": 11}},                                    # weeks ago
              {"status": "complete", "leg": 12, "status_updated": ms(datetime(2026, 11, 26, tzinfo=UTC)),
               "adds": None, "drops": {"BACK": 11}},
              {"status": "complete", "leg": 12, "status_updated": ms(datetime(2026, 11, 27, tzinfo=UTC)),
               "adds": {"BACK": 11}, "drops": None},                                   # re-added since
              {"status": "failed", "leg": 12, "status_updated": ms(now), "adds": {"Z": 11}, "drops": {"W": 11}}]
        self.assertEqual(waivers.recent_drops(tx, 11, 12, now), {"CLE"})


if __name__ == "__main__":
    unittest.main()


class PrunedStreamLeavesTheCard(unittest.TestCase):
    """A stream prune_plan moves to not_needed is a hold on the K/DEF card with the reason, never
    "Stream X ...; drop Y" beside "No moves needed this week" (review of 5ad8eea, B2)."""

    def test_no_stream_advice_after_a_decided_prune(self):
        import waivers
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from test_waiver_streams import StreamDrops
        out = StreamDrops().out([{"player_id": "z", "pos": "WR", "ros": 5.0}])
        drops = [{"player_id": "C", "name": "Cheap", "pos": "WR", "ros": 0.0, "starter": False, "cost": 0.0}]
        out["plan"] = waivers.build_plan(out, drops, [], {"DEF": StreamDrops.market})
        waivers.kdef_advice_from_plan(out)
        self.assertEqual([a["kind"] for a in out["defense"]["advice"]], ["stream"])
        b = board(win=0.999)
        b["matchup"]["beat_median_prob"] = 0.995
        b["waivers"] = out
        stakes.prune_plan(b)
        self.assertIn("Washington", {s["add"]["name"] for s in b["waivers"]["plan"]["not_needed"]})
        adv = b["waivers"]["defense"]["advice"]
        self.assertFalse(any(a["kind"] == "stream" for a in adv), adv)
        self.assertTrue(adv[0]["text"].startswith("No move needed: "), adv)
