"""Matrix rows are point-in-time (CLAUDE.md "Point-in-time or nothing"; "How a change is adopted": each week
is predicted only from data before it). A row for week W reads no stats from week W or later.

Offline and synthetic: a Universe built from tests/fixtures.py (no Fetcher, no network). The rows for week W
are built twice, once on the real season and once with every week-W-and-later stat line, team line, snap
count, score, play-by-play aggregate, expected-points entry and later injury report scrambled. Every factor
must come out the same; only the outcome columns (actual, played) may differ.
    python -m unittest tests.test_matrix_pit -v
"""
import copy
import random
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import fixtures  # noqa: E402
import matrix  # noqa: E402
from sources import FIRST_SEASON  # noqa: E402

SEASON, CURRENT, W = 2025, 2026, 9
OUTCOMES = {"actual", "played"}


def full_schedule():
    rows = fixtures.schedule()
    for g in rows:          # every game played, with lines, and the scores vary by week
        wk = int(g["week"])
        g.update(home_score=str(17 + wk), away_score=str(10 + wk % 5), spread_line=g["spread_line"] or "-3",
                 total_line=g["total_line"] or "46", home_coach="Coach " + g["home_team"],
                 away_coach="Coach " + g["away_team"])
    return rows


class Depth:
    def rank(self, gsis, week, kickoff):
        return 1


class Cov:
    def edge(self, *a, **k):
        return 0.0


def universe(schedule, raw, xfp, pbp):
    U = matrix.Universe.__new__(matrix.Universe)
    U.f = SimpleNamespace(cache_dir=Path(tempfile.mkdtemp()))
    U.current, U.league = CURRENT, fixtures.LEAGUE
    U.scoring = fixtures.SCORING
    U.schedule = schedule
    U.id_map = {pid: g for pid, g in fixtures.GSIS.items()}
    U.to_sleeper = {g: s for s, g in U.id_map.items()}
    U.raw, U.xfp, U.pbp = raw, xfp, pbp
    U.pfr = {s: {} for s in raw}
    U.cache, U._depth, U._pplay = {}, {s: Depth() for s in raw}, {}
    U._cov, U._draft = Cov(), {}
    return U


def base_data():
    raw = {s: {"player_weeks": [], "team_weeks": [], "snaps": [], "injuries": []} for s in range(FIRST_SEASON, CURRENT + 1)}
    for s in (2025, 2026):
        pw, tw, sn, inj = fixtures.season_data(s, range(1, 18))
        raw[s] = {"player_weeks": pw, "team_weeks": tw, "snaps": sn, "injuries": inj}
    # An injury report every week for one receiver: the week-W report is read (it is published before the
    # game); later weeks' reports must not be.
    for wk in range(1, 18):
        raw[SEASON]["injuries"].append({"season": str(SEASON), "week": str(wk), "team": "AAA",
                                        "gsis_id": fixtures.GSIS["2"], "full_name": "Deuce Bravo", "position": "WR",
                                        "report_primary_injury": "Hamstring", "report_status": "Questionable",
                                        "practice_status": "Limited"})
    xfp, pbp = {}, {}
    for s in raw:
        xfp[s] = {f"{g}|{wk}": 8.0 + wk % 3 for g in fixtures.GSIS.values() for wk in range(1, 18)}
        pbp[s] = {"rz": {f"{g}|{wk}": 0.1 for g in fixtures.GSIS.values() for wk in range(1, 18)},
                  "gl": {f"{g}|{wk}": 0.05 for g in fixtures.GSIS.values() for wk in range(1, 18)},
                  "proe": {f"{t}|{wk}": [0.02 * (wk % 4) * 30, 30] for t in fixtures.TEAMS for wk in range(1, 18)}}
    return full_schedule(), raw, xfp, pbp


def scramble(schedule, raw, xfp, pbp, season, week):
    """Every number from (season, week) on replaced; earlier weeks untouched."""
    rng = random.Random(7)
    schedule, raw, xfp, pbp = (copy.deepcopy(x) for x in (schedule, raw, xfp, pbp))

    def later(r):
        return int(r["season"]) > season or (int(r["season"]) == season and int(r["week"]) >= week)
    for g in schedule:
        if later(g):
            g.update(home_score=str(rng.randint(0, 60)), away_score=str(rng.randint(0, 60)))
    for s, d in raw.items():
        for key in ("player_weeks", "team_weeks", "snaps"):
            for r in d[key]:
                if s > season or (s == season and int(r["week"]) >= week):
                    for k, v in list(r.items()):
                        if k not in ("season", "week", "season_type", "game_type", "team", "opponent_team",
                                     "player_id", "player_display_name", "position", "player", "game_id"):
                            try:
                                float(v)
                            except (TypeError, ValueError):
                                continue
                            r[k] = str(rng.randint(0, 60))
        d["injuries"] = [r for r in d["injuries"]
                         if not (s > season or (s == season and int(r["week"]) > week))] + [
            {**r, "report_status": "Out", "practice_status": "Did Not Participate"}
            for r in d["injuries"] if s > season or (s == season and int(r["week"]) > week)]
    for table in [xfp] + [pbp[s] for s in pbp]:
        for s_or_k, inner in list(table.items()):
            if isinstance(inner, dict):
                for key in inner:
                    if int(key.split("|")[1]) >= week:
                        inner[key] = [rng.uniform(-30, 30), 30] if isinstance(inner[key], list) else rng.uniform(0, 30)
    return schedule, raw, xfp, pbp


def no_network(*a, **k):
    raise RuntimeError("offline test: no fetch")


def rows_for(data, season=SEASON, week=W):
    import qb_context
    import qb_quality
    import sources
    U = universe(*data)
    with mock.patch.object(matrix.F, "sleeper_week_proj", lambda *a, **k: {}), \
            mock.patch.object(matrix, "week_stats", lambda *a, **k: {}), \
            mock.patch.object(qb_quality, "pbp_games", lambda *a, **k: {}), \
            mock.patch.object(qb_quality, "_get", no_network), mock.patch.object(sources, "_get", no_network), \
            mock.patch.object(qb_context, "_get", no_network):
        return {(r["pos"], r["gsis"] or r["name"]): r for r in matrix.week_rows(U, season, week)}


class PointInTime(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = base_data()
        cls.base = rows_for(cls.data)

    def test_rows_exist_for_every_group(self):
        self.assertTrue({"WR", "RB", "TE", "K", "DEF"} <= {p for p, _ in self.base}, sorted(self.base))
        wr = self.base[("WR", fixtures.GSIS["1"])]
        self.assertIsNotNone(wr["xfp"])
        self.assertIn("vol", wr)

    def test_no_factor_reads_week_w_or_later(self):
        late = rows_for(scramble(*self.data, SEASON, W))
        self.assertEqual(sorted(self.base), sorted(late))
        for key, r in self.base.items():
            for k, v in r.items():
                if k in OUTCOMES:
                    continue
                self.assertEqual(late[key].get(k), v, f"{key} {k}: reads week {W}+ data")

    def test_the_scramble_reaches_earlier_weeks_when_moved_back(self):
        """Control: scrambling from week W-3 does move the week-W factors, so the check above has teeth."""
        early = rows_for(scramble(*self.data, SEASON, W - 3))
        changed = {k for key, r in self.base.items() for k, v in r.items()
                   if k not in OUTCOMES and early[key].get(k) != v}
        self.assertTrue({"recent", "xfp", "vol"} <= changed, sorted(changed))

    def test_this_weeks_report_is_read(self):
        r = self.base[("WR", fixtures.GSIS["2"])]
        self.assertEqual((r["status"], r["practice"]), ("Questionable", "Limited"))


if __name__ == "__main__":
    unittest.main()
