"""Offline tests for the QB context (expected starter, new QB, quality, form).

Synthetic data only, no network.
    python -m unittest tests.test_qb_context -v
"""
import io
import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import qb_context as Q  # noqa: E402

S = 2026
KO = {w: datetime(2026, 9, 6, 17, 0, tzinfo=timezone.utc) + timedelta(weeks=w - 1) for w in range(1, 18)}
STAR, BACKUP, ROOKIE = "00-STAR", "00-BACK", "00-ROOK"


def game(qb, db=35, rate=0.45, epa=0.1, fpts=None):
    return {qb: {"name": qb, "db": db, "epa": epa * db, "pts": rate * db, "fpts": fpts if fpts is not None else rate * db}}


def league_games(weeks, filler=True):
    """Other teams' games so the league rate is ~0.40 points per dropback."""
    out = {}
    if filler:
        for w in weeks:
            for t in ("BBB", "CCC", "DDD"):
                out[(S, w, t)] = game(f"00-{t}", rate=0.40, epa=0.0)
    return out


def make(games, depth=None, injuries=None, kick_teams=("AAA", "BBB", "CCC", "DDD"), names=None):
    kickoffs = {(S, w, t): KO[w] for w in range(1, 18) for t in kick_teams}
    return Q.QBContext(games, depth or {}, injuries or {}, kickoffs, names)


class ExpectedStarter(unittest.TestCase):
    def setUp(self):
        self.games = league_games(range(1, 6))
        for w in range(1, 6):
            self.games[(S, w, "AAA")] = game(STAR, rate=0.55, epa=0.2)

    def test_depth_chart_snapshot_before_kickoff(self):
        depth = {S: [("2026-10-01T10:00:00Z", "AAA", STAR, "Star", 1), ("2026-10-01T10:00:00Z", "AAA", BACKUP, "Back", 2)]}
        ctx = make(self.games, depth)
        self.assertEqual(ctx.expected_starter("AAA", S, 6), (STAR, "depth chart"))

    def test_later_snapshot_does_not_leak(self):
        # A depth chart dated after Week 6 kickoff (Backup promoted) must not be used for Week 6.
        after = (KO[6] + timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
        depth = {S: [("2026-10-01T10:00:00Z", "AAA", STAR, "Star", 1), ("2026-10-01T10:00:00Z", "AAA", BACKUP, "Back", 2),
                     (after, "AAA", BACKUP, "Back", 1), (after, "AAA", STAR, "Star", 2)]}
        ctx = make(self.games, depth)
        self.assertEqual(ctx.expected_starter("AAA", S, 6)[0], STAR)
        self.assertEqual(ctx.expected_starter("AAA", S, 7)[0], BACKUP)

    def test_weekly_chart_from_a_later_week_does_not_leak(self):
        depth = {S: [(6, "AAA", STAR, "Star", 1), (7, "AAA", BACKUP, "Back", 1)]}
        ctx = make(self.games, depth)
        self.assertEqual(ctx.expected_starter("AAA", S, 6)[0], STAR)

    def test_injury_report_moves_to_next_qb(self):
        depth = {S: [("2026-10-01T10:00:00Z", "AAA", STAR, "Star", 1), ("2026-10-01T10:00:00Z", "AAA", BACKUP, "Back", 2)]}
        inj = {S: [{"week": "6", "team": "AAA", "gsis_id": STAR, "report_status": "Out"}]}
        ctx = make(self.games, depth, inj)
        self.assertEqual(ctx.expected_starter("AAA", S, 6), (BACKUP, "injury report"))
        inj = {S: [{"week": "6", "team": "AAA", "gsis_id": STAR, "report_status": "Questionable"}]}
        self.assertEqual(make(self.games, depth, inj).expected_starter("AAA", S, 6)[0], STAR)

    def test_last_game_fallback(self):
        ctx = make(self.games)
        self.assertEqual(ctx.expected_starter("AAA", S, 6), (STAR, "last game"))
        inj = {S: [{"week": "6", "team": "AAA", "gsis_id": STAR, "report_status": "Doubtful"}]}
        self.games[(S, 5, "AAA")] = {**game(STAR, db=30), **game(BACKUP, db=5)}
        self.assertEqual(make(self.games, injuries=inj).expected_starter("AAA", S, 6), (BACKUP, "injury report"))

    def test_lagging_weekly_chart_yields_to_last_game(self):
        # Weekly charts (pre-2025) lag: the healthy man who started last week starts again.
        self.games[(S, 5, "AAA")] = game(BACKUP)
        ctx = make(self.games, {S: [(6, "AAA", STAR, "Star", 1)]})
        self.assertEqual(ctx.expected_starter("AAA", S, 6), (BACKUP, "last game"))
        # A dated snapshot is trusted as is.
        ctx = make(self.games, {S: [("2026-10-01T10:00:00Z", "AAA", STAR, "Star", 1)]})
        self.assertEqual(ctx.expected_starter("AAA", S, 6), (STAR, "depth chart"))


class NewQBAndQuality(unittest.TestCase):
    def setUp(self):
        self.games = league_games(range(1, 9))
        for w in range(1, 8):
            self.games[(S, w, "AAA")] = game(STAR, rate=0.56, epa=0.2)

    def test_same_starter_is_not_new(self):
        c = make(self.games).team_week("AAA", S, 8)
        self.assertEqual((c["starter_gsis"], c["new_qb"], c["starts_last6"]), (STAR, 0, 6))
        # raw 1.27x league over 7 starts: still under the 8-start bar, so shrunk toward the new-QB prior (0.70)
        self.assertGreater(c["qb_quality"], 0.95)
        self.assertLess(c["qb_quality"], 1.27)
        self.assertGreater(c["qb_epa"], 0.0)        # +0.2 a dropback over 7 starts against the new-QB prior (-0.12)
        self.assertAlmostEqual(c["quality_delta"], 0.0, places=3)

    def test_backup_in_is_new_and_a_downgrade(self):
        inj = {S: [{"week": "8", "team": "AAA", "gsis_id": STAR, "report_status": "Out"}]}
        depth = {S: [("2026-09-01T10:00:00Z", "AAA", STAR, "Star", 1), ("2026-09-01T10:00:00Z", "AAA", BACKUP, "Back", 2)]}
        c = make(self.games, depth, inj).team_week("AAA", S, 8)
        self.assertEqual((c["starter_gsis"], c["new_qb"], c["starts_last6"], c["source"]), (BACKUP, 1, 0, "injury report"))
        # No history: shrunk all the way to the new-QB prior (reports/derive_qb_priors.md).
        self.assertAlmostEqual(c["qb_quality"], Q.prior("PRIOR", True), places=2)
        self.assertLess(c["quality_delta"], -0.25)

    def test_two_starts_is_still_new(self):
        for w in (6, 7):
            self.games[(S, w, "AAA")] = game(BACKUP, rate=0.30)
        c = make(self.games).team_week("AAA", S, 8)
        self.assertEqual((c["starter_gsis"], c["starts_last6"], c["new_qb"]), (BACKUP, 2, 1))
        for w in (4, 5):
            self.games[(S, w, "AAA")] = game(BACKUP, rate=0.30)
        self.assertEqual(make(self.games).team_week("AAA", S, 8)["new_qb"], 0)

    def test_quality_ignores_later_games(self):
        base = make(self.games).team_week("AAA", S, 6)
        later = dict(self.games)
        later[(S, 6, "AAA")] = game(STAR, rate=2.0, epa=1.5)   # a monster Week 6 must not leak into Week 6
        later[(S, 7, "AAA")] = game(BACKUP, rate=0.1)
        self.assertEqual(make(later).team_week("AAA", S, 6), base)

    def test_quality_is_shrunk(self):
        g = league_games(range(1, 3))
        g[(S, 1, "AAA")] = game(ROOKIE, db=20, rate=1.2)
        q = make(g).quality(ROOKIE, S, 2)[0]
        self.assertGreater(q, Q.prior("PRIOR", True))   # one hot game lifts him off the new-QB prior ...
        self.assertLess(q, 1.0)                         # ... but 20 dropbacks against 250 of prior is still below league
        self.assertLess(q, 1.2 / 0.40)   # far less than his raw 3x league rate

    def test_player_window_delta(self):
        # His role was measured with the star (Weeks 1-4); he missed Weeks 5-7, when the backup took over.
        for w in (5, 6, 7):
            self.games[(S, w, "AAA")] = game(BACKUP, rate=0.25, epa=-0.2)
        ctx = make(self.games)
        team = ctx.team_week("AAA", S, 8)
        self.assertEqual(team["starter_gsis"], BACKUP)
        self.assertGreater(team["quality_delta"], -0.15)  # team-level: mostly the backup already
        pd = ctx.player_delta("AAA", S, 8, [(S, w, "AAA") for w in range(1, 5)])
        self.assertLess(pd, team["quality_delta"] - 0.2)


class Form(unittest.TestCase):
    def test_hot_and_cold_form_relative_to_his_own_baseline(self):
        games = league_games(range(1, 15))
        n = Q.prior("FORM_GAMES")                    # "recent": his last 6 games (derived; was 3)
        for w in range(1, 14 - n):
            games[(S, w, "AAA")] = game(STAR, rate=0.45, fpts=18)
        for w in range(14 - n, 14):
            games[(S, w, "AAA")] = game(STAR, rate=0.20, fpts=6)  # a run of bad games
        f = make(games).team_week("AAA", S, 14)
        self.assertLess(f["qb_form"], 0.85)
        self.assertGreater(f["qb_form"], 0.20 / 0.45)  # shrunk toward his normal
        self.assertLess(f["qb_form_pts"], 0.8)
        self.assertEqual(f["form_games"], n)
        for w in range(1, 17):                       # a full baseline behind six steady games
            games[(S, w, "AAA")] = game(STAR, rate=0.45, fpts=18)
        steady = make(games).team_week("AAA", S, 17)
        self.assertAlmostEqual(steady["qb_form"], 1.0, delta=0.06)

    def test_form_without_history_is_neutral(self):
        f = make(league_games(range(1, 3))).form(ROOKIE, S, 3)
        self.assertEqual((f["qb_form"], f["qb_form_pts"], f["form_games"]), (1.0, 1.0, 0))


class PlayByPlay(unittest.TestCase):
    def test_aggregates_dropbacks_and_epa(self):
        csv_text = (
            "season_type,week,posteam,qb_dropback,two_point_attempt,qb_spike,passer_id,passer_player_id,rusher_player_id,"
            "passer,passer_player_name,rusher_player_name,qb_epa,epa\n"
            "REG,1,AAA,1,0,0,00-1,00-1,NA,A.Star,A.Star,NA,0.5,0.5\n"
            "REG,1,AAA,1,0,0,00-1,NA,00-1,A.Star,NA,A.Star,NA,-0.25\n"     # scramble: passer_id still set
            "REG,1,AAA,1,1,0,00-1,00-1,NA,A.Star,A.Star,NA,1.0,1.0\n"     # two-point try: skipped
            "REG,1,AAA,1,0,1,00-1,00-1,NA,A.Star,A.Star,NA,-0.1,-0.1\n"   # spike: skipped
            "REG,1,AAA,0,0,0,NA,NA,00-9,NA,NA,R.Back,NA,0.3\n"            # designed run: not a dropback
            "POST,19,AAA,1,0,0,00-1,00-1,NA,A.Star,A.Star,NA,0.5,0.5\n"
        )
        out = Q.aggregate_pbp(io.StringIO(csv_text))
        self.assertEqual(out, {"1|AAA": {"00-1": ["A.Star", 2, 0.25]}})


class FromUniverse(unittest.TestCase):
    def test_qb_context_api_offline(self):
        """qb_context(U, season, week) with a cached play-by-play file and no depth chart source."""
        with tempfile.TemporaryDirectory() as tmp:
            class F:
                cache_dir = Path(tmp)

                def _csv(self, *a, **k):
                    raise OSError("offline")
            pbp = {f"{w}|AAA": {STAR: ["S.Star", 30, 3.0]} for w in range(1, 5)}
            pbp.update({f"{w}|BBB": {"00-BBB": ["B.Qb", 30, 0.0]} for w in range(1, 5)})
            (Path(tmp) / f"qbctx_pbp_{S}.json").write_text(json.dumps(pbp))

            def pw(g, team, w, yds):
                return {"player_id": g, "player_display_name": {STAR: "Sam Star"}.get(g, "Bo Qb"), "position": "QB",
                        "season_type": "REG", "week": str(w), "team": team, "attempts": "28", "sacks_suffered": "2",
                        "passing_yards": str(yds), "passing_tds": "2", "passing_interceptions": "0",
                        "passing_2pt_conversions": "0", "passing_40": "0", "carries": "0", "rushing_yards": "0",
                        "rushing_tds": "0", "rushing_2pt_conversions": "0", "receptions": "0", "receiving_yards": "0",
                        "receiving_tds": "0", "receiving_2pt_conversions": "0", "fumbles_lost_total": "0",
                        "kickoff_return_yards": "0", "punt_return_yards": "0", "special_teams_tds": "0",
                        "receiving_40": "0", "rushing_40": "0", "targets": "0"}

            class U:
                f = F()
                raw = {S: {"player_weeks": [pw(STAR, "AAA", w, 300) for w in range(1, 5)]
                           + [pw("00-BBB", "BBB", w, 180) for w in range(1, 5)], "injuries": []}}
                schedule = [{"season": str(S), "week": str(w), "home_team": "AAA", "away_team": "BBB",
                             "gameday": f"2026-09-{6 + 7 * (w - 1):02d}" if w < 4 else "2026-09-27",
                             "gametime": "13:00"} for w in range(1, 6)]
                scoring = {"pass_yd": 0.04, "pass_td": 4, "pass_int": -2}
                current = S
            out = Q.qb_context(U, S, 5)
            self.assertEqual(set(out), {"AAA", "BBB"})
            a = out["AAA"]
            self.assertEqual((a["starter"], a["source"], a["new_qb"], a["starts_last6"]), ("Sam Star", "last game", 0, 4))
            self.assertGreater(a["qb_quality"], out["BBB"]["qb_quality"])
            for k in ("starter_gsis", "qb_quality", "quality_delta", "qb_epa", "qb_form", "qb_form_pts"):
                self.assertIn(k, a)


if __name__ == "__main__":
    unittest.main()
