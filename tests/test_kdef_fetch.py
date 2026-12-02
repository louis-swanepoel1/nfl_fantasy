"""DEF tier scoring (kdef.defense_points) and the fetch layer's cache rules (sources.Fetcher):
code review finding DK-12. Offline: a temporary cache directory and a stubbed getter that counts calls.

Already covered elsewhere: _get retries a blip and never retries a 404 (test_offline.Sources); the component
model's points-allowed tier (test_def_components.Components.test_points_allowed_tier_from_settings).
    python -m unittest tests.test_kdef_fetch -v
"""
import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import fixtures  # noqa: E402
import kdef  # noqa: E402
import sources  # noqa: E402

S = fixtures.SCORING          # pts_allow_0 10, 1-6 8, 7-13 6, 14-20 2, 21-27 0, 28-34 -2, 35+ -4
YARDS = {"yds_allow_0_100": 5.0, "yds_allow_100_199": 3.0, "yds_allow_200_299": 2.0, "yds_allow_300_349": 0.0,
         "yds_allow_350_399": -1.0, "yds_allow_400_449": -3.0, "yds_allow_450_499": -5.0,
         "yds_allow_500_549": -6.0, "yds_allow_550p": -7.0}


def team_row(**kw):
    row = {k: "0" for k in ("def_sacks", "def_interceptions", "fumble_recovery_opp", "def_fumbles_forced", "def_tds",
                            "special_teams_tds", "def_safeties", "def_punt_blocks", "def_fg_blocks", "def_pat_blocks")}
    row.update({k: str(v) for k, v in kw.items()})
    return row


def opp(yards_pass, yards_rush):
    return {"passing_yards": str(yards_pass), "rushing_yards": str(yards_rush)}


class DefenseTiers(unittest.TestCase):
    def test_a_crafted_game_scores_every_part(self):
        row = team_row(def_sacks=3, def_interceptions=2, fumble_recovery_opp=1, def_fumbles_forced=1, def_tds=1,
                       special_teams_tds=1, def_safeties=1, def_punt_blocks=1, def_fg_blocks=1)
        expected = (3 * S["sack"] + 2 * S["int"] + 1 * S["fum_rec"] + 1 * S["ff"] + 1 * S["def_td"]
                    + 1 * S["def_st_td"] + 1 * S["safe"] + 2 * S["blk_kick"] + S["pts_allow_7_13"])
        self.assertAlmostEqual(kdef.defense_points(row, None, 10, S), expected)
        self.assertAlmostEqual(expected, 3 + 4 + 2 + 1 + 6 + 6 + 2 + 6 + 6)

    def test_points_allowed_tiers_and_their_edges(self):
        row = team_row()
        for pa, key in ((0, "pts_allow_0"), (1, "pts_allow_1_6"), (6, "pts_allow_1_6"), (7, "pts_allow_7_13"),
                        (13, "pts_allow_7_13"), (14, "pts_allow_14_20"), (20, "pts_allow_14_20"),
                        (21, "pts_allow_21_27"), (27, "pts_allow_21_27"), (28, "pts_allow_28_34"),
                        (34, "pts_allow_28_34"), (35, "pts_allow_35p"), (52, "pts_allow_35p")):
            self.assertEqual(kdef.defense_points(row, None, pa, S), S[key], pa)

    def test_yards_allowed_tiers_and_their_edges(self):
        s = {**{k: v for k, v in S.items() if not k.startswith("yds_")}, **YARDS}
        row = team_row()
        base = kdef.defense_points(row, None, 21, s)         # 21-27 tier: 0
        for yards, key in ((0, "yds_allow_0_100"), (99, "yds_allow_0_100"), (100, "yds_allow_100_199"),
                           (199, "yds_allow_100_199"), (200, "yds_allow_200_299"), (300, "yds_allow_300_349"),
                           (350, "yds_allow_350_399"), (449, "yds_allow_400_449"), (450, "yds_allow_450_499"),
                           (549, "yds_allow_500_549"), (550, "yds_allow_550p"), (700, "yds_allow_550p")):
            got = kdef.defense_points(row, opp(yards - yards // 3, yards // 3), 21, s)   # passing + rushing
            self.assertEqual(got - base, YARDS[key], yards)

    def test_tiers_follow_the_leagues_settings(self):
        row = team_row(def_sacks=2)
        self.assertEqual(kdef.defense_points(row, None, 10, {**S, "pts_allow_7_13": 4.0}), 2 * S["sack"] + 4.0)
        self.assertEqual(kdef.defense_points(row, None, 10, {**S, "sack": 2.0}), 4.0 + S["pts_allow_7_13"])
        self.assertEqual(kdef.defense_points(row, None, 10, {}), 0.0)    # nothing scored that the league doesn't

    def test_no_opponent_line_no_yards_tier(self):
        row = team_row()
        self.assertEqual(kdef.defense_points(row, None, 0, S), S["pts_allow_0"])
        self.assertEqual(kdef.defense_points(row, opp(50, 20), 0, S), S["pts_allow_0"] + S["yds_allow_0_100"])


# ---------------------------------------------------------------------------
# The fetch layer
# ---------------------------------------------------------------------------
class Getter:
    """Stands in for sources._get: counts calls, serves fixed bodies."""

    def __init__(self, body=b"{}", headers=None):
        self.calls, self.body, self.headers = [], body, headers or {}

    def __call__(self, url, tries=4):
        self.calls.append(url)
        return self.body, dict(self.headers)


def age(path: Path, hours: float):
    t = time.time() - hours * 3600
    os.utime(path, (t, t))


class FetchCache(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.f = sources.Fetcher(self.dir)

    def tearDown(self):
        self.tmp.cleanup()

    def test_sleeper_players_at_most_once_a_day(self):
        g = Getter(json.dumps({"1": {"full_name": "A B", "injury_status": None}}).encode())
        with mock.patch.object(sources, "_get", g):
            first = self.f.sleeper_players()
            self.assertEqual(len(g.calls), 1)
            age(self.dir / "sleeper_players.json", 23.5)
            self.f.sleeper_players()
            self.assertEqual(len(g.calls), 1)                # 23.5 hours old: kept
            age(self.dir / "sleeper_players.json", 24.5)
            self.f.sleeper_players()
            self.assertEqual(len(g.calls), 2)                # a day old: fetched again
        self.assertEqual(first["1"]["full_name"], "A B")
        self.assertIn("Sleeper players", self.f.refreshed)

    def test_a_kept_file_reports_when_it_was_fetched(self):
        path = self.dir / "sleeper_players.json"
        path.write_text("{}")
        age(path, 5)
        with mock.patch.object(sources, "_get", Getter()):
            self.f.sleeper_players()
        stamp = sources.datetime.fromisoformat(self.f.refreshed["Sleeper players"]["fetched_at"].replace("Z", "+00:00"))
        self.assertAlmostEqual((sources._now() - stamp).total_seconds() / 3600, 5, delta=0.05)

    def test_live_statuses_overlay_the_daily_file(self):
        (self.dir / "sleeper_players.json").write_text(json.dumps({"1": {"injury_status": None}}))
        self.f.status_overlay = {"1": {"injury_status": "Out"}, "9": {"injury_status": "IR"}}
        with mock.patch.object(sources, "_get", Getter()):
            p = self.f.sleeper_players()
        self.assertEqual(p["1"]["injury_status"], "Out")
        self.assertNotIn("9", p)                             # the overlay adds no players

    def csv_body(self):
        return b"sleeper_id,gsis_id\n1,00-1\n2,NA\n"

    def test_id_map_at_most_once_a_day(self):
        g = Getter(self.csv_body(), {"Last-Modified": "Tue, 01 Dec 2026 06:00:00 GMT"})
        with mock.patch.object(sources, "_get", g):
            self.assertEqual(self.f.id_map(), {"1": "00-1"})
            name = sources.ID_MAP_URL.rsplit("/", 1)[-1]
            age(self.dir / name, 20)
            self.f.id_map()
            self.assertEqual(len(g.calls), 1)
            age(self.dir / name, 25)
            self.f.id_map()
            self.assertEqual(len(g.calls), 2)
        info = self.f.refreshed["Player ID map (DynastyProcess)"]
        self.assertEqual(info["source_updated_at"], "2026-12-01T06:00:00Z")

    def season_body(self):
        cols = sources.TEAM_COLS
        return (",".join(cols) + "\n" + ",".join("2026" if c == "season" else "1" if c == "week" else "X"
                                                 for c in cols) + "\n").encode()

    def test_current_season_refreshes_every_three_hours_past_seasons_weekly(self):
        g = Getter(self.season_body())
        with mock.patch.object(sources, "_get", g):
            self.f.team_weeks(2026, 2026)
            self.f.team_weeks(2025, 2026)
            self.assertEqual(len(g.calls), 2)
            for s in (2025, 2026):
                age(self.dir / f"stats_team_week_{s}.csv", 4)
            self.f.team_weeks(2026, 2026)
            self.f.team_weeks(2025, 2026)
            self.assertEqual([u.rsplit("_", 1)[-1] for u in g.calls[2:]], ["2026.csv"])    # only the current one
            age(self.dir / "stats_team_week_2025.csv", 7 * 24 + 1)
            self.f.team_weeks(2025, 2026)
            self.assertEqual(len(g.calls), 4)
        self.assertIn("nflverse team stats", self.f.refreshed)       # labelled for the current season only
        past_only = sources.Fetcher(self.dir)
        with mock.patch.object(sources, "_get", Getter(self.season_body())):
            past_only.team_weeks(2025, 2026)
        self.assertNotIn("nflverse team stats", past_only.refreshed)

    def test_sleeper_cached_keeps_history_for_its_age(self):
        calls = []

        def fake(path):
            calls.append(path)
            return {"path": path}
        with mock.patch.object(self.f, "sleeper", fake):
            self.assertEqual(self.f.sleeper_cached("/league/1/transactions/3", 86400), {"path": "/league/1/transactions/3"})
            self.f.sleeper_cached("/league/1/transactions/3", 86400)
            self.assertEqual(len(calls), 1)
            for p in self.dir.glob("sleeper_league_*"):
                age(p, 25)
            self.f.sleeper_cached("/league/1/transactions/3", 86400)
            self.assertEqual(len(calls), 2)

    def test_sleeper_root_cached_keeps_a_file_for_its_age(self):
        g = Getter(b'{"x": 1}')
        with mock.patch.object(sources, "_get", g):
            path = "/projections/nfl/2026/13?season_type=regular"
            self.assertEqual(self.f.sleeper_root_cached(path, 3600), {"x": 1})
            self.f.sleeper_root_cached(path, 3600)
            self.assertEqual(len(g.calls), 1)
            age(self.f.root_cache_file(path), 1.5)
            self.f.sleeper_root_cached(path, 3600)
            self.assertEqual(len(g.calls), 2)
            self.assertTrue(g.calls[0].startswith("https://api.sleeper.app/projections/"))   # outside /v1


if __name__ == "__main__":
    unittest.main()
