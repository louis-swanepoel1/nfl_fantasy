"""Offline tests for the opponent's point-in-time blitz rate (scripts/blitz.py; off by default)."""
import io
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import blitz as BZ  # noqa: E402
import own_model as OM  # noqa: E402

FTN_HDR = "nflverse_game_id,nflverse_play_id,week,n_blitzers,n_pass_rushers,date_pulled\n"
PBP_HDR = "game_id,play_id,season_type,qb_dropback,two_point_attempt,defteam,week\n"


def counts(weeks_by_team, prev=None):
    """{team: {week: (n, k)}} -> load_counts' shape for 2023 (and 2022 = prev when given)."""
    out = {2023: {"teams": {t: {str(w): list(c) for w, c in ws.items()} for t, ws in weeks_by_team.items()},
                  "pulled": {}}}
    if prev is not None:
        out[2022] = {"teams": {t: {str(w): list(c) for w, c in ws.items()} for t, ws in prev.items()},
                     "pulled": {}}
    return out


class TestCounts(unittest.TestCase):
    def test_join_counts_dropbacks_and_blitzes(self):
        ftn = (FTN_HDR + "G1,10,1,0,4,2023-09-12\nG1,11,1,1,5,2023-09-12\nG1,12,1,2,6,2023-09-12\n"
               "G1,13,1,0,0,2023-09-12\nG1,14,1,1,5,2023-09-12\nG1,15,1,0,4,2023-09-12\n")
        pbp = (PBP_HDR + "G1,10,REG,1,0,MIN,1\nG1,11,REG,1,0,MIN,1\nG1,12,REG,1,0,MIN,1\n"
               "G1,13,REG,0,0,MIN,1\n"        # a run: no rushers charted
               "G1,14,REG,1,1,MIN,1\n"        # a two-point try: out
               "G1,15,POST,1,0,MIN,1\n"       # not REG: out
               "G1,99,REG,1,0,MIN,1\n")       # not charted: out
        f = BZ.ftn_dropbacks(io.StringIO(ftn))
        got = BZ.team_week_counts(f, io.StringIO(pbp))
        self.assertEqual(got, {("MIN", 1): [3, 2]})
        self.assertEqual(BZ.pulled_by_week(f), {1: "2023-09-12"})


class TestPointInTime(unittest.TestCase):
    def test_lag(self):
        self.assertEqual(BZ.lag_for("2026-12-06", "2026-11-30"), 1)        # Sunday after Monday night
        self.assertEqual(BZ.lag_for("2026-12-03", "2026-11-30"), 2)        # Thursday
        self.assertEqual(BZ.lag_for("2024-12-25", "2024-12-23"), 2)        # Wednesday, 2 days after
        self.assertEqual(BZ.lag_for("2026-11-27", "2026-11-23"), 1)        # Black Friday, 4 days after
        self.assertEqual(BZ.lag_for("2026-12-06", "2026-11-30", lag=2), 2)  # forced (robustness)

    def test_only_weeks_before_the_lag_count(self):
        c = counts({"MIN": {1: (100, 60), 2: (100, 60), 3: (100, 100)}, "DET": {1: (100, 20), 2: (100, 20)}})
        a = BZ.opp_blitz(c, 2023, 4, "MIN", lag=1)
        b = BZ.opp_blitz(c, 2023, 4, "MIN", lag=2)
        self.assertEqual(a["n"], 300)
        self.assertEqual(b["n"], 200)
        self.assertGreater(a["rate"], b["rate"])     # week 3's 100% only with lag 1
        # Changing a week at or after w - LAG + 1 never moves the input (point in time).
        c2 = counts({"MIN": {1: (100, 60), 2: (100, 60), 3: (100, 0)}, "DET": {1: (100, 20), 2: (100, 20)}})
        self.assertEqual(BZ.opp_blitz(c2, 2023, 4, "MIN", lag=2), b)

    def test_shrinks_to_last_season_then_league(self):
        prev = {"MIN": {w: (40, 20) for w in range(1, 19)}, "DET": {w: (40, 8) for w in range(1, 19)}}
        cur = {"MIN": {1: (30, 30)}, "DET": {1: (30, 3)}, "NYJ": {1: (30, 9)}}
        c = counts(cur, prev)
        prior = (18 * 28) / (18 * 80)                # league 2022
        m = BZ.opp_blitz(c, 2023, 2, "MIN")
        self.assertAlmostEqual(m["prior"], prior)
        self.assertAlmostEqual(m["rate"], (30 + 150 * 0.5) / (30 + 150))
        self.assertAlmostEqual(m["dev"], m["rate"] - prior)
        j = BZ.opp_blitz(c, 2023, 2, "NYJ")         # no last season: shrunk to the league prior
        self.assertAlmostEqual(j["rate"], (9 + 150 * prior) / (30 + 150))
        w1 = BZ.opp_blitz(c, 2023, 1, "MIN")         # week 1: last season's rate
        self.assertAlmostEqual(w1["rate"], 0.5)

    def test_no_data_reads_zero(self):
        c = counts({"MIN": {1: (30, 30)}})
        self.assertIsNone(BZ.opp_blitz(c, 2023, 1, "MIN"))      # first FTN season, nothing before
        self.assertIsNone(BZ.opp_blitz(c, 2021, 5, "MIN"))      # before FTN
        rows = [{"pos": "RB", "season": 2021, "week": 5, "team": "DET", "share": 0.1},
                {"pos": "QB", "season": 2023, "week": 2, "team": "DET", "share": 0.1}]
        BZ.add_fields(rows, c, ({(2021, 5, "DET"): ("MIN", "2021-10-10")}, {}))
        self.assertEqual(rows[0]["om_blitz_dev"], 0.0)
        self.assertEqual(rows[0]["om_blitz_dev_x_share"], 0.0)
        self.assertNotIn("om_blitz_dev", rows[1])               # RB/WR/TE only

    def test_add_fields_uses_the_opponent_and_share(self):
        c = counts({"MIN": {1: (100, 80)}, "DET": {1: (100, 20)}})
        sched = ({(2023, 2, "DET"): ("MIN", "2023-09-17"), (2023, 2, "MIN"): ("DET", "2023-09-17")},
                 {(2023, 1): "2023-09-11"})
        rows = [{"pos": "WR", "season": 2023, "week": 2, "team": "DET", "share": 0.25},
                {"pos": "TE", "season": 2023, "week": 2, "team": "MIN", "share": 0.2}]
        BZ.add_fields(rows, c, sched)
        self.assertGreater(rows[0]["om_blitz_dev"], 0)          # DET faces MIN's blitz
        self.assertLess(rows[1]["om_blitz_dev"], 0)
        self.assertAlmostEqual(rows[0]["om_blitz_dev_x_share"], rows[0]["om_blitz_dev"] * 0.25)

    def test_live_gate_on_date_pulled(self):
        c = {2026: {"teams": {}, "pulled": {"12": "2026-12-02T06:00:00Z"}}}
        self.assertTrue(BZ.week_usable(c, 2026, 12, "2026-12-06T18:00:00Z"))
        self.assertFalse(BZ.week_usable(c, 2026, 12, "2026-12-01T18:00:00Z"))
        self.assertFalse(BZ.week_usable(c, 2026, 13, "2026-12-06T18:00:00Z"))


class TestOffByDefault(unittest.TestCase):
    def test_switch_off_and_not_an_input(self):
        self.assertFalse(BZ.BLITZ)
        for p in ("RB", "WR", "TE"):
            for n in BZ.FEATURES:
                self.assertNotIn(n, OM.FEATURES[p])


if __name__ == "__main__":
    unittest.main()
