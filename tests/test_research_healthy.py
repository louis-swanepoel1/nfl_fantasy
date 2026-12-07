"""Healthy segments research: point-in-time labels (scripts/research_healthy.py). Standard library only."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import research_healthy as H  # noqa: E402


def rep(status="Questionable", practice="Limited Participation in Practice", injury="Hamstring"):
    return H.listing({"report_primary_injury": injury, "report_status": status, "practice_status": practice})


def game(week, tgt, team_tgt=30.0, pos="WR", pid="p1", season=2025, team="AAA"):
    return {"season": season, "week": week, "pid": pid, "pos": pos, "team": team, "tgt": float(tgt), "car": 0.0,
            "rec": 0.0, "ryd": 0.0, "ppr": 0.0, "ret": 0.0, "team_tgt": team_tgt, "team_car": 25.0, "snap": 0.8,
            "name": "x"}


class Listing(unittest.TestCase):
    def test_levels(self):
        self.assertEqual(rep()["level"], "hurt")
        self.assertEqual(rep(status="", practice="Did Not Participate In Practice")["level"], "hurt")
        self.assertEqual(rep(status="", practice="Full Participation in Practice")["level"], "minor")
        self.assertEqual(rep()["body"], "hamstring")

    def test_not_injury(self):
        self.assertIsNone(rep(injury="Not injury related - resting player"))
        self.assertIsNone(rep(injury="Personal"))
        self.assertIsNone(rep(injury=""))


class PointInTime(unittest.TestCase):
    def test_game_day_listing_does_not_leak_back(self):
        """A listing on week 5's report labels week 5's game only: weeks 3 and 4 stay healthy, whatever the mode."""
        weeks = [1, 2, 3, 4, 5, 6]
        reps = {5: rep()}
        for mode in ("pit", "pit_any", "pit_carry"):
            self.assertFalse(H.label(reps, 3, weeks, mode), mode)
            self.assertFalse(H.label(reps, 4, weeks, mode), mode)
            self.assertTrue(H.label(reps, 5, weeks, mode), mode)

    def test_carry_reads_only_earlier_weeks(self):
        weeks = [1, 2, 3, 4, 6, 7]          # bye in week 5: the two previous game weeks of week 6 are 3 and 4
        reps = {3: rep()}
        self.assertTrue(H.label(reps, 4, weeks, "pit_carry"))
        self.assertTrue(H.label(reps, 6, weeks, "pit_carry"))
        self.assertFalse(H.label(reps, 7, weeks, "pit_carry"))
        self.assertFalse(H.label(reps, 2, weeks, "pit_carry"))
        self.assertFalse(H.label(reps, 6, weeks, "pit"))

    def test_minor_only_counts_for_any(self):
        reps = {2: rep(status="", practice="Full Participation in Practice")}
        self.assertFalse(H.label(reps, 2, [1, 2], "pit"))
        self.assertTrue(H.label(reps, 2, [1, 2], "pit_any"))

    def test_row_inputs_read_only_earlier_games(self):
        """The candidate for week 5 is the same whatever happens in week 5 or later (games and listings)."""
        reps = {("2025", "p1"): {}}
        gs = [game(1, 9), game(2, 3), game(3, 9), game(4, 9), game(5, 1), game(6, 1)]
        reports = {(2025, "p1"): {2: rep()}}
        H.labelled(gs, reports)
        a = H.candidates([(2025, 5, "p1")], gs, reports)[0]
        gs2 = [dict(g) for g in gs]
        gs2[4]["tgt"] = 20.0
        gs2[5]["tgt"] = 20.0
        reports2 = {(2025, "p1"): {2: rep(), 6: rep()}}
        H.labelled(gs2, reports2)
        b = H.candidates([(2025, 5, "p1")], gs2, reports2)[0]
        self.assertEqual(a, b)
        self.assertEqual(a["lh"], 1.0)
        # healthy games 1, 3, 4 at 9/30, all four at 30/120: healthy share above the season share
        self.assertAlmostEqual(a["gap_h"], (27 / 90) / (30 / 120) - 1)
        del reps

    def test_this_weeks_listing_sets_likely_healthy(self):
        gs = [game(1, 9), game(2, 3), game(3, 9), game(4, 9)]
        reports = {(2025, "p1"): {2: rep(), 4: rep()}}
        H.labelled(gs, reports)
        r = H.candidates([(2025, 4, "p1"), (2025, 5, "p1")], gs, reports)
        self.assertEqual(r[0]["lh"], 0.0)      # listed on week 4's report (published before its kickoff)
        self.assertEqual(r[1]["lh"], 1.0)
        self.assertEqual(r[1]["after_spell"], 1.0)

    def test_too_few_games_is_no_gap(self):
        gs = [game(1, 9), game(2, 3)]
        reports = {(2025, "p1"): {2: rep()}}
        H.labelled(gs, reports)
        r = H.candidates([(2025, 3, "p1")], gs, reports)[0]
        self.assertEqual(r["gap_h"], 0.0)       # one healthy game: under MIN_HEALTHY


if __name__ == "__main__":
    unittest.main()
