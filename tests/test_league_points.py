"""Offline tests for the league-scored points history (reports/league_points_build.md): own_model.History scores
each game on the league's scoring_settings (model.total_points) where the position's switch is on (RB, WR), keeps
nflverse PPR otherwise (TE, no scoring), and adds om_ret (return points a game, WR input) point-in-time.
Synthetic rows, standard library, no network.
    python -m unittest tests.test_league_points -v
"""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import model  # noqa: E402
import own_model as OM  # noqa: E402

# A league's settings (only the keys these rows touch; values as this league's on 7 Dec 2026, but nothing below
# relies on them being this league's: a changed weight must change the points).
SCORING = {"rec": 1.0, "rec_yd": 0.1, "rec_td": 6.0, "rush_yd": 0.1, "rush_td": 6.0, "rec_2pt": 2.0, "rush_2pt": 2.0,
           "fum_lost": -2.0, "kr_yd": 1 / 15, "pr_yd": 1 / 15, "st_td": 6.0, "rec_40p": 1.0, "rush_40p": 1.0,
           "bonus_rec_yd_200": 3.0, "bonus_rush_yd_200": 3.0, "bonus_rush_rec_yd_200": 5.0, "pass_yd": 0.04,
           "pass_td": 4.0, "pass_int": -1.0}


def game(pid, pos, week, *, rec=0, rec_yd=0, rec_td=0, car=0, rush_yd=0, kr=0, pr=0, st_td=0, rec40=0, ppr=None,
         season=2026, team="T0"):
    """An nflverse weekly row. fantasy_points_ppr is nflverse's own number (as published: no return yards, no
    bonuses); a test may pass a different one to tell the two sources apart."""
    std = rec + 0.1 * rec_yd + 6 * rec_td + 0.1 * rush_yd + 6 * st_td
    return {"player_id": pid, "position": pos, "season": str(season), "week": str(week), "season_type": "REG",
            "team": team, "carries": str(car), "rushing_yards": str(rush_yd), "rushing_tds": "0", "targets": str(rec),
            "receptions": str(rec), "receiving_yards": str(rec_yd), "receiving_tds": str(rec_td),
            "receiving_2pt_conversions": "0", "rushing_2pt_conversions": "0", "kickoff_return_yards": str(kr),
            "punt_return_yards": str(pr), "special_teams_tds": str(st_td), "receiving_40": str(rec40),
            "rushing_40": "0", "passing_yards": "0", "passing_tds": "0", "passing_interceptions": "0",
            "passing_2pt_conversions": "0", "fumbles_lost_total": "0", "sacks_suffered": "0", "attempts": "0",
            "completions": "0", "fantasy_points_ppr": str(std if ppr is None else ppr)}


def sched(weeks=range(1, 10), season=2026):
    return [{"season": str(season), "week": str(w), "game_type": "REG", "home_team": "T0", "away_team": "T1",
             "gameday": f"{season}-10-{w:02d}"} for w in weeks]


def hist(rows, scoring=SCORING):
    return OM.History({2026: rows}, sched(), scoring=scoring)


def pts(h, pid):
    return [g["pts"] for _, g in h.games[pid]]


class LeaguePoints(unittest.TestCase):
    def test_switch(self):
        self.assertEqual(OM.LEAGUE_PTS, {"RB": True, "WR": True, "TE": False})

    def test_league_points_from_the_settings(self):
        """A returner's game: league points = model.total_points on the settings, not nflverse's PPR."""
        r = game("w1", "WR", 1, rec=4, rec_yd=60, kr=150, pr=30, rec40=1)
        h = hist([r])
        want = model.total_points(r, SCORING, "WR")
        self.assertAlmostEqual(pts(h, "w1")[0], want)
        self.assertAlmostEqual(want - float(r["fantasy_points_ppr"]), 180 / 15 + 1)    # returns + one 40+ catch
        # another league's weights: the points follow them (no weight in _game)
        h2 = hist([r], dict(SCORING, kr_yd=0.1, rec_40p=0.0))
        self.assertAlmostEqual(pts(h2, "w1")[0], float(r["fantasy_points_ppr"]) + 150 * 0.1 + 30 / 15)

    def test_league_points_not_nflverse_ppr(self):
        """With the switch on, nflverse's published number is never read (hard-coding it back fails here)."""
        r = game("r1", "RB", 1, car=10, rush_yd=55, ppr=99.0)          # nflverse's number deliberately off
        h = hist([r])
        self.assertAlmostEqual(pts(h, "r1")[0], 5.5)
        self.assertAlmostEqual(h.games["r1"][0][1]["ntd"], 5.5)        # ntd from the same points

    def test_switch_off_reproduces_ppr_exactly(self):
        rows = [game("r1", "RB", 1, car=10, rush_yd=55, kr=200, ppr=7.25), game("w1", "WR", 1, rec=3, kr=90, ppr=3.1)]
        with mock.patch.dict(OM.LEAGUE_PTS, {"RB": False, "WR": False}):
            h = hist(rows)
        self.assertEqual(pts(h, "r1"), [7.25])
        self.assertEqual(pts(h, "w1"), [3.1])
        ppr = hist(rows, None)
        self.assertEqual(pts(ppr, "r1"), [7.25])
        self.assertEqual(pts(ppr, "w1"), [3.1])
        self.assertIsNone(ppr.games["r1"][0][1]["ret"])

    def test_te_stays_ppr(self):
        r = game("t1", "TE", 1, rec=5, rec_yd=50, rec40=1, kr=20, ppr=10.0)
        self.assertEqual(pts(hist([r]), "t1"), [10.0])

    def test_features_read_league_points(self):
        """om_ppg (and every points input) of a back reads the league's points."""
        rows = [game("r1", "RB", w, car=10, rush_yd=50, kr=150) for w in (1, 2)]
        f = hist(rows).features("r1", 2026, 3, "RB", "T0")
        self.assertAlmostEqual(f["om_ppg"], 5 + 10)
        f0 = hist(rows, None).features("r1", 2026, 3, "RB", "T0")
        self.assertAlmostEqual(f0["om_ppg"], 5)


class ReturnPoints(unittest.TestCase):
    def test_om_ret_point_in_time(self):
        rows = [game("w1", "WR", 1, rec=2, kr=60), game("w1", "WR", 2, rec=2), game("w1", "WR", 3, rec=2, pr=150)]
        h = hist(rows)
        f3 = h.features("w1", 2026, 3, "WR", "T0")
        self.assertAlmostEqual(f3["om_ret"], (4 + 0) / (2 + 1))         # week 3's 150 yards are not in week 3's row
        f4 = h.features("w1", 2026, 4, "WR", "T0")
        self.assertAlmostEqual(f4["om_ret"], (4 + 0 + 10) / (3 + 1))
        self.assertAlmostEqual(h.features("w1", 2026, 1, "WR", "T0")["om_ret"], 0.0)   # no games: the prior

    def test_om_ret_last_season_at_prev_w(self):
        rows = {2025: [game("w1", "WR", 5, kr=150, season=2025)], 2026: [game("w1", "WR", 1, kr=0)]}
        h = OM.History(rows, sched(season=2025) + sched(), scoring=SCORING)
        self.assertAlmostEqual(h.features("w1", 2026, 2, "WR", "T0")["om_ret"],
                               (0 + OM.PREV_W * 10) / (1 + OM.PREV_W + 1))

    def test_om_ret_needs_scoring(self):
        h = hist([game("w1", "WR", 1, kr=60)], None)
        self.assertNotIn("om_ret", h.features("w1", 2026, 2, "WR", "T0"))

    def test_registered(self):
        self.assertIn("om_ret", OM.FEATURES["WR"])
        self.assertNotIn("om_ret", OM.FEATURES["RB"] + OM.FEATURES["TE"])
        self.assertIn("om_ret", OM.NEW_FIELDS)
        self.assertTrue(OM.LABELS["om_ret"])
        self.assertGreaterEqual(OM.FIELDS_VERSION, 14)


class Wiring(unittest.TestCase):
    def test_history_for_reads_the_league(self):
        """The live History takes the league's scoring_settings at construction (not set after: too late)."""
        U = SimpleNamespace(raw={2026: {"player_weeks": [game("w1", "WR", 1, kr=150)], "snaps": []}},
                            schedule=sched(), f=SimpleNamespace(cache_dir=Path("/nonexistent")), current=2026,
                            scoring=dict(SCORING))
        h = OM.history_for(U)
        self.assertEqual(h.scoring, SCORING)
        self.assertEqual(h.k_scoring, SCORING)
        self.assertAlmostEqual(pts(h, "w1")[0], 10.0)

    def test_offline_columns_cover_the_points(self):
        """The offline History's column list keeps every column model.total_points reads."""
        for c in OM._PTS_COLS:
            self.assertIn(c, OM.HIST_COLS)
        import sources
        for c in OM._PTS_COLS:
            self.assertIn(c, sources.PLAYER_COLS)

    def test_cached_rows_of_an_older_version_are_refilled(self):
        """A week's rows cached under another FIELDS_VERSION (matrix_rows_<s>_<w>.json written before the build)
        are refilled by ensure_fields, so training never mixes PPR and league-scored history."""
        h = hist([game("w1", "WR", w, rec=3, kr=60) for w in (1, 2, 3)])
        base = {"season": 2026, "week": 4, "pos": "WR", "team": "T0", "gsis": "w1", "p_play": 1.0,
                **{n: 1.0 for n in OM.FEATURES["WR"] if n.startswith("om_")}, "om_shr": 99.0}
        stale = dict(base, **{OM.FIELDS_VERSION_ROW: OM.FIELDS_VERSION - 1})
        nostamp = dict(base)
        fresh = dict(base, **{OM.FIELDS_VERSION_ROW: OM.FIELDS_VERSION})
        self.assertEqual(OM.ensure_fields([stale], h), 1)
        self.assertNotEqual(stale["om_shr"], 99.0)
        self.assertEqual(stale[OM.FIELDS_VERSION_ROW], OM.FIELDS_VERSION)
        self.assertEqual(OM.ensure_fields([nostamp], h), 1)
        self.assertEqual(OM.ensure_fields([fresh], h), 0)
        self.assertEqual(fresh["om_shr"], 99.0)



class TrainingGuards(unittest.TestCase):
    """The Blend's stores made under another own_model.FIELDS_VERSION are refused before anything is fitted: the
    walk-forward tag (blend_model.wf_input_problem, tested in test_blend_derived) and the champion's walk-forward
    numbers on the training branch (train_weekly.check_champ_fields)."""

    def test_om_ret_is_a_champion_input_only(self):
        """om_ret reaches the Blend through the champion (its legacy block), not as an L2/M1 column."""
        import blend_model as BM
        self.assertEqual(BM.CHAMPION_ONLY, {"WR": ("om_ret",)})
        for pos, names in BM.CHAMPION_ONLY.items():
            for n in names:
                self.assertIn(n, OM.FEATURES[pos])         # so the store keeps it for the champion member

    def test_champ_numbers_of_another_version_stop_the_job(self):
        import gzip
        import json
        import tempfile
        sys.path.insert(0, str(ROOT / "scripts" / "dev"))
        import train_weekly as TW
        d = Path(tempfile.mkdtemp())
        TW.check_champ_fields(d / "missing.json.gz")                     # left to the matrices step
        for fv, ok in ((OM.FIELDS_VERSION, True), (13, False), (None, False)):
            f = d / f"champ_{fv}.json.gz"
            f.write_bytes(gzip.compress(json.dumps({"fields_version": fv, "preds": {}}).encode()))
            if ok:
                TW.check_champ_fields(f)
            else:
                with self.assertRaises(SystemExit) as e:
                    TW.check_champ_fields(f)
                self.assertIn("setup_champ.py", str(e.exception))

    def test_preflight_refuses_old_champ_numbers(self):
        """Tuesday's preflight stops on the branch's champ.json.gz of another FIELDS_VERSION even when the walk-forward
        files are current (review: removing the preflight's call must fail a test), and passes it at today's."""
        import gzip
        import json
        import tempfile
        sys.path.insert(0, str(ROOT / "scripts" / "dev"))
        import train_weekly as TW
        import test_train_workflow as TTW
        b = TTW._branch(Path(tempfile.mkdtemp()) / "b")
        champ = b / "bakeoff" / "champ.json.gz"
        with mock.patch.object(TW, "up_to_date", lambda *a, **k: False):
            champ.write_bytes(gzip.compress(json.dumps({"fields_version": OM.FIELDS_VERSION, "preds": {}}).encode()))
            self.assertTrue(TW.preflight(b, 2026, 13)["todo"])
            champ.write_bytes(gzip.compress(json.dumps({"fields_version": 13, "preds": {}}).encode()))
            with self.assertRaises(SystemExit) as e:
                TW.preflight(b, 2026, 13)
            self.assertIn("setup_champ.py", str(e.exception))


if __name__ == "__main__":
    unittest.main()
