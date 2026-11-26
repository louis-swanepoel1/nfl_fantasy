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
                                       "title_if_win": 0.136, "title_if_lose": 0.009},
                                      {"week": 13, "win_prob": 0.37, "playoff_if_win": 0.58, "playoff_if_lose": 0.14,
                                       "title_if_win": 0.153, "title_if_lose": 0.015},
                                      {"week": 14, "win_prob": 0.42, "playoff_if_win": 0.54, "playoff_if_lose": 0.13,
                                       "title_if_win": 0.139, "title_if_lose": 0.013}]},
            "waivers": {"timing": {"runs_utc": RUNS}}}


def step(gains, starts_now=False, kind="claim"):
    return {"kind": kind, "add": {"id": "T", "name": "Brenton Strange"}, "drop": {"id": "CLE", "name": "Cleveland Browns"},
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
        self.assertEqual(stakes.weigh(step(STRANGE), board(), wv, SUN_KO, NOW, trending=500_000)["when"], "now")
        self.assertEqual(stakes.weigh(step({12: 0.5, 13: 1.0}), board(), wv, SUN_KO, NOW)["when"], "now")  # gains now
        self.assertEqual(stakes.weigh(step(STRANGE), board(), wv, None, NOW)["when"], "now")    # drop not playing

    def test_not_worth_it_when_this_week_outweighs_later(self):
        st = stakes.weigh(step({12: -4.0, 13: 0.2}), board(), stakes.week_values(board()), SUN_KO, NOW)
        self.assertEqual(st["verdict"], "not worth it")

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


if __name__ == "__main__":
    unittest.main()
