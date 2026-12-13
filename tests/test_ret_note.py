"""Return-yard note (scripts/ret_note.py, owner 13 Dec 2026): the share of a suggested player's recent points that
came from kick and punt returns, on the league's own scoring. Offline, synthetic. Display only."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import ret_note as R  # noqa: E402

LEAGUE = {"rec": 1.0, "rec_yd": 0.1, "rush_yd": 0.1, "rec_td": 6.0, "rush_td": 6.0,
          "kr_yd": 1 / 15, "pr_yd": 1 / 15, "st_td": 6.0}
NO_RETURNS = {k: v for k, v in LEAGUE.items() if k not in ("kr_yd", "pr_yd", "st_td")}

ROW0 = {k: 0 for k in ("targets", "carries", "receptions", "receiving_yards", "receiving_tds", "receiving_2pt_conversions",
                       "rushing_yards", "rushing_tds", "rushing_2pt_conversions", "passing_yards", "passing_tds",
                       "passing_interceptions", "passing_2pt_conversions", "fumbles_lost_total", "kickoff_return_yards",
                       "punt_return_yards", "special_teams_tds", "receiving_40", "rushing_40", "passing_40",
                       "sacks_suffered")}


def game(rec_yd=40, rec=4, kr=0, pr=0, st_td=0, row=True):
    r = {**ROW0, "position": "WR", "receiving_yards": rec_yd, "receptions": rec, "targets": rec,
         "kickoff_return_yards": kr, "punt_return_yards": pr, "special_teams_tds": st_td}
    return {"row": r if row else None}


class Share(unittest.TestCase):
    def test_returner_is_flagged(self):
        # 4 x (4 rec + 4 yds = 8 pts) = 32; returns 4 x 90 yds / 15 = 24 pts: 43% of 56
        f = R.from_games([game(kr=60, pr=30)] * 4, LEAGUE, "WR")
        self.assertTrue(f["note"])
        self.assertAlmostEqual(f["share"], 24 / 56, places=2)
        self.assertEqual(f["games"], 4)

    def test_non_returner_has_no_note(self):
        f = R.from_games([game()] * 4, LEAGUE, "WR")
        self.assertEqual((f["share"], f["note"]), (0.0, False))

    def test_small_share_is_not_enough(self):
        # 15 return yards a game is 1 point of 9: 11%, under the line
        f = R.from_games([game(kr=15)] * 4, LEAGUE, "WR")
        self.assertFalse(f["note"])
        self.assertLess(f["share"], R.RET_SHARE_MIN)

    def test_league_without_return_scoring_has_no_note(self):
        f = R.from_games([game(kr=100, pr=50, st_td=1)] * 4, NO_RETURNS, "WR")
        self.assertEqual((f["share"], f["note"]), (0.0, False))

    def test_one_return_touchdown_is_not_a_role(self):
        f = R.from_games([game(st_td=1), game(), game(), game()], LEAGUE, "WR")   # 6 of 38 = 16%, one game
        self.assertFalse(f["note"])
        big = R.from_games([game(st_td=1), game(rec_yd=0, rec=0), game(rec_yd=0, rec=0), game(rec_yd=0, rec=0)], LEAGUE, "WR")
        self.assertGreaterEqual(big["share"], R.RET_SHARE_MIN)
        self.assertEqual(big["games"], 1)
        self.assertFalse(big["note"])          # a single game's return touchdown, however big its share

    def test_few_games(self):
        self.assertEqual(R.from_games([], LEAGUE)["note"], False)
        self.assertFalse(R.from_games([game(kr=150)], LEAGUE, "WR")["note"])            # one game
        self.assertTrue(R.from_games([game(kr=150), game(kr=150)], LEAGUE, "WR")["note"])  # two games count
        self.assertFalse(R.from_games([game(row=False)] * 3, LEAGUE, "WR")["note"])      # no stat lines

    def test_negative_or_zero_total_has_no_division(self):
        g = game(rec_yd=0, rec=0, kr=0)
        self.assertEqual(R.from_games([g, g], LEAGUE, "WR")["share"], 0.0)


class Annotate(unittest.TestCase):
    def ctx(self):
        wins = {"1": [game(kr=60, pr=30)] * 4, "2": [game()] * 4}

        def profile(pid, sp):
            return {"role": {"window": wins[pid]}} if pid in wins else None
        return SimpleNamespace(s=LEAGUE, profile=profile)

    def test_every_surface_is_marked(self):
        sps = {"1": {"position": "WR"}, "2": {"position": "WR"}, "3": {"position": "K"}}
        inp = SimpleNamespace(sleeper_players=sps)
        wv = {"targets": [{"player_id": "1"}, {"player_id": "2"}],
              "spikes": [{"player_id": "1"}], "second_look": [{"player_id": "2"}],
              "fa_check": [{"pid": "1"}], "keeper_stash": {"rows": [{"id": "1"}, {"id": "2"}]},
              "questionable_add": {"id": "1"},
              "plan": {"steps": [{"add": {"id": "1"}, "drop": {"id": "2"}}, {"add": {"id": "3"}}], "not_needed": []}}
        n = R.annotate(self.ctx(), inp, wv)
        self.assertTrue(wv["targets"][0]["ret_note"])
        self.assertFalse(wv["targets"][1]["ret_note"])
        self.assertTrue(wv["spikes"][0]["ret_note"] and wv["fa_check"][0]["ret_note"] and wv["questionable_add"]["ret_note"])
        self.assertTrue(wv["keeper_stash"]["rows"][0]["ret_note"] and not wv["keeper_stash"]["rows"][1]["ret_note"])
        self.assertTrue(wv["plan"]["steps"][0]["add"]["ret_note"])
        self.assertNotIn("ret_note", wv["plan"]["steps"][0]["drop"])        # a drop is not a suggestion
        self.assertNotIn("ret_note", wv["plan"]["steps"][1]["add"])         # a kicker has no stat lines
        self.assertEqual(n, 6)

    def test_a_failure_leaves_the_row_alone(self):
        def boom(pid, sp):
            raise RuntimeError("x")
        wv = {"targets": [{"player_id": "1"}]}
        R.annotate(SimpleNamespace(s=LEAGUE, profile=boom), SimpleNamespace(sleeper_players={"1": {"position": "WR"}}), wv)
        self.assertNotIn("ret_note", wv["targets"][0])
        self.assertIsNone(R.annotate(None, None, None) or None)


class Suggestion(unittest.TestCase):
    def test_the_claim_line_names_return_yards(self):
        """The suggestion under the Waivers hero is the first place an add is suggested: it says so too."""
        import suggestions

        def board(rn):
            return {"week": 14, "generated_at": "2026-12-13T10:00:00Z", "waivers": {"plan": {"steps": [
                {"order": 1, "add": {"id": "1", "name": "Ret Man", "pos": "WR", "ret_note": rn},
                 "drop": {"id": "2", "name": "Joe Bench", "pos": "WR"}, "kind": "claim", "bid": 3,
                 "gain_ros": 1.2, "likely": 2}]}}}
        self.assertEqual(suggestions.waivers_plan(board(True))[0]["text"], "Claim Man (return yards) for $3, drop Bench")
        self.assertEqual(suggestions.waivers_plan(board(False))[0]["text"], "Claim Man for $3, drop Bench")


if __name__ == "__main__":
    unittest.main()
