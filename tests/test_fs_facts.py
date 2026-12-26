"""Offline tests for scripts/fs_facts.py, the feature store's facts layer (reports/foundation_design.md, 3.5 and
section 7, job 2): each loader on a small fixture (tests/fixtures/fs_facts: real rows of 2025 Weeks 4-6, Kansas
City), the as-of rule per source class, the blocked fields, the labels against the champion rows' `actual`, and
both depth-chart formats giving the same rows. Standard library only, no network.
    python -m unittest tests.test_fs_facts -v
"""
import csv
import gzip
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts")]

import features_store as FS  # noqa: E402
import fs_facts as F  # noqa: E402

FIX = ROOT / "tests" / "fixtures" / "fs_facts"
MAHOMES, KELCE, BUTKER = "00-0033873", "00-0030506", "00-0033303"
KC5 = "2025_05_KC_JAX"          # Monday 6 Oct 2025, 20:15 ET
TNF5 = "2025_05_SF_LA"          # Thursday 2 Oct 2025: an earlier game of the same week


def load(**kw):
    return F.load([2025], history=False, cache_dir=FIX, fetch=False, **kw)


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.facts = load()
        cls.ko = {g["game_id"]: g["kickoff_utc"] for g in cls.facts.rows("schedule")}

    def view(self, week, game_id=None):
        return FS.AsOf(self.facts, 2025, week, self.ko[game_id] if game_id else "")


class TestLoaders(Base):
    def test_every_source_loads(self):
        want = {"schedule": 4, "results": 4, "player_stats": 9, "team_stats": 3, "snaps": 9, "usage_ep": 6,
                "pfr_pass": 3, "pfr_rush": 3, "pfr_rec": 3, "pfr_def": 3, "ngs_pass": 3, "ngs_rush": 2,
                "ngs_rec": 3, "injuries": 6, "rosters": 9, "bio": 3, "depth": 12, "draft": 3, "combine": 3}
        got = {s: len(self.facts.rows(s)) for s in self.facts.sources()}
        self.assertEqual(got, want)
        for s in self.facts.sources():
            self.assertEqual(self.facts.cls(s), F.CLASS[s], s)

    def test_stats_typed_reg_only_with_game(self):
        rs = self.facts.rows("player_stats")
        self.assertTrue(all(r["game_id"] and r["known"] == (r["season"], r["week"]) for r in rs))
        m5 = [r for r in rs if r["pid"] == MAHOMES and r["week"] == 5][0]
        self.assertIsInstance(m5["attempts"], int)
        self.assertIsInstance(m5["passing_epa"], float)
        self.assertNotIn("headshot_url", m5)
        self.assertEqual(m5["opp"], "JAX")
        self.assertEqual({r["season_type"] for r in rs if "season_type" in r}, set())   # POST row dropped
        t = self.facts.rows("team_stats")
        self.assertEqual({r["team"] for r in t}, {"KC"})
        self.assertTrue(all("pid" not in r for r in t))

    def test_snaps_pfr_ngs_usage_have_gsis(self):
        sn = {r["pid"] for r in self.facts.rows("snaps")}
        self.assertEqual(sn, {MAHOMES, KELCE, BUTKER})
        self.assertTrue(all(r["pid"] in (MAHOMES, KELCE) for r in self.facts.rows("usage_ep")))
        self.assertIn(MAHOMES, {r.get("pid") for r in self.facts.rows("pfr_pass")})
        weeks = {r["week"] for s in ("ngs_pass", "ngs_rec", "ngs_rush") for r in self.facts.rows(s)}
        self.assertEqual(weeks, {4, 5, 6})          # week 0 (season totals) dropped

    def test_schedule_results_split(self):
        g = [r for r in self.facts.rows("schedule") if r["game_id"] == KC5][0]
        self.assertEqual((g["home"], g["away"], g["kickoff_utc"]), ("JAX", "KC", "2025-10-07T00:15:00Z"))
        self.assertEqual((g["spread"], g["total"]), (-3.5, 45.5))   # the lines, never the points scored
        self.assertLess(g["utc"], g["kickoff_utc"])
        self.assertFalse(F.BLOCKED_GAME & set(g))
        res = [r for r in self.facts.rows("results") if r["game_id"] == KC5][0]
        self.assertEqual((res["pts_total"], res["away_qb_id"], res["known"]), (59, MAHOMES, (2025, 5)))

    def test_injuries_rosters_bio_draft_combine(self):
        for r in self.facts.rows("injuries"):
            g = self.ko[r["game_id"]]
            self.assertLess(r["utc"], g)
        ro = self.facts.rows("rosters")
        self.assertTrue(all(r["known"] == (r["season"], r["week"]) and "sleeper_id" not in r for r in ro))
        bio = {r["pid"]: r for r in self.facts.rows("bio")}
        self.assertEqual(set(bio), {MAHOMES, KELCE, BUTKER})
        self.assertIn("birth_date", bio[MAHOMES])
        dr = {r["pid"]: r for r in self.facts.rows("draft")}
        self.assertEqual((dr[MAHOMES]["round"], dr[MAHOMES]["pick"], dr[MAHOMES]["known"]), (1, 10, (2017, 1)))
        for hindsight in ("w_av", "car_av", "allpro", "probowls", "games", "to", "pass_yards"):
            self.assertNotIn(hindsight, dr[MAHOMES])
        cb = {r["pid"]: r for r in self.facts.rows("combine")}
        self.assertEqual(cb[MAHOMES]["ht_in"], 74)   # 6-2
        for draft_day in ("draft_team", "draft_round", "draft_ovr"):
            self.assertNotIn(draft_day, cb[MAHOMES])

    def test_no_banned_field_anywhere(self):
        for s in self.facts.sources():
            self.assertFalse(FS.banned_name(s), s)
            for r in self.facts.rows(s):
                bad = [k for k in r if FS.banned_name(k)]
                self.assertEqual(bad, [], s)

    def test_stamps_and_version(self):
        self.assertEqual(self.facts.loader_version, F.LOADER_VERSION)
        self.assertEqual(set(self.facts.stamps), {2025})
        again = load()
        self.assertEqual(again.stamps, self.facts.stamps)

    def test_stamp_moves_with_content(self):
        with tempfile.TemporaryDirectory() as d:
            for p in FIX.iterdir():
                (Path(d) / p.name).write_bytes(p.read_bytes())
            p = Path(d) / "stats_player_week_2025.csv"
            with p.open(newline="") as fh:
                rows = list(csv.reader(fh))
            i = rows[0].index("attempts")
            row = next(r for r in rows[1:] if r[0] == MAHOMES)
            row[i] = str(int(row[i]) + 1)          # a stat correction
            with p.open("w", newline="") as fh:
                csv.writer(fh).writerows(rows)
            other = F.load([2025], history=False, cache_dir=d, fetch=False)
        self.assertNotEqual(other.stamps[2025], self.facts.stamps[2025])

    def test_missing_files_listed_not_fatal(self):
        f = F.load([2025], history=True, cache_dir=FIX, fetch=False, sources=["player_stats"])
        self.assertIn("stats_player_week_2019.csv", f.fs_missing)
        self.assertEqual(len(f.rows("player_stats")), 9)


class TestAsOf(Base):
    """A fact of week w is invisible to a week-w view, unless its class is pre-game and it is dated before kickoff."""

    def test_game_classes_invisible_in_own_week(self):
        for src in ("player_stats", "team_stats", "snaps", "usage_ep", "pfr_pass", "pfr_rush", "pfr_rec", "pfr_def",
                    "ngs_pass", "ngs_rush", "ngs_rec", "results", "rosters"):
            for r in self.facts.rows(src):
                w = r["week"]
                own = FS.AsOf(self.facts, 2025, w, "2025-12-31T00:00:00Z")   # the most permissive view of week w
                self.assertNotIn(r, own.records(src), (src, w))
                self.assertIn(r, FS.AsOf(self.facts, 2025, w + 1, "2025-12-31T00:00:00Z").records(src), (src, w))

    def test_week_view_of_stats(self):
        v = self.view(5, KC5)
        self.assertEqual([g["week"] for g in v.player_games(MAHOMES)], [4])
        v6 = self.view(6, "2025_06_DET_KC")
        self.assertEqual([g["week"] for g in v6.player_games(MAHOMES)], [4, 5])

    def test_report_and_chart_before_kickoff_only(self):
        v = self.view(5, KC5)
        early = self.view(5, TNF5)       # Thursday: KC's week-5 report and chart did not exist yet
        for src in ("injuries", "depth"):
            wk5 = [r for r in self.facts.rows(src) if r["week"] == 5]
            self.assertTrue(wk5, src)
            for r in wk5:
                self.assertIn(r, v.records(src), src)
                self.assertNotIn(r, early.records(src), src)

    def test_schedule_own_game_visible_later_week_not(self):
        v = self.view(5, KC5)
        self.assertEqual(v.game(KC5)["total"], 45.5)
        self.assertIsNone(v.game("2025_06_DET_KC"))
        self.assertIsNone(self.view(5).game(KC5))      # no kickoff: nothing of the week

    def test_depth_is_last_snapshot_before_kickoff(self):
        wk = {}
        for r in self.facts.rows("depth"):
            wk.setdefault(r["week"], set()).add(r["utc"])
        for w, utcs in wk.items():
            self.assertEqual(len(utcs), 1, w)
        g = {r["week"]: r["game_id"] for r in self.facts.rows("depth")}
        raw = (FIX / "depth_charts_2025.csv").read_text().splitlines()[1:]
        for w, (u,) in ((w, tuple(x)) for w, x in wk.items()):
            ko = self.ko[g[w]]
            dts = sorted({FS.canon_utc(line.split(",")[0]) for line in raw})
            self.assertEqual(u, max(d for d in dts if d < ko), w)


class TestBio(Base):
    """Bio is dated by the player's earliest regular-season roster row, and a value that changes in season is visible
    only from the week it first appears (the fixture lists Kelce's and Mahomes's Week 6 row first)."""

    def roster(self, edit):
        files = F.Files(FIX, fetch=False)
        games = F.Games(*files.csv("games.csv"))
        head, rows = files.csv("roster_weekly_2025.csv")
        h = {k: i for i, k in enumerate(head)}
        rows = edit(head, h, [list(r) for r in rows])
        return F.roster_rows(head, rows, files, 2025, games)[1]

    def test_bio_known_from_first_regular_week(self):
        bio = {r["pid"]: r for r in self.facts.rows("bio")}
        for pid in (MAHOMES, KELCE, BUTKER):
            self.assertEqual(bio[pid]["known"], (2025, 4), pid)
            self.assertLess(bio[pid]["utc"], self.ko["2025_04_BAL_KC"])
            self.assertIsNone(FS.AsOf(self.facts, 2025, 3, "2025-12-31T00:00:00Z").latest("bio", "pid", pid))
            self.assertIsNotNone(self.view(4, "2025_04_BAL_KC").latest("bio", "pid", pid))

    def test_postseason_late_joiner_and_changes(self):
        def edit(head, h, rows):
            post = list(next(r for r in rows if r[h["gsis_id"]] == MAHOMES))
            post[h["week"]], post[h["game_type"]], post[h["weight"]] = "19", "WC", "999"
            rows.insert(0, post)                                        # a postseason row first in the file
            for r in rows:
                if r[h["gsis_id"]] == KELCE and r[h["week"]] == "6":
                    r[h["weight"]], r[h["position"]] = "270", "WR"       # changed in Week 6
            return [r for r in rows if not (r[h["gsis_id"]] == BUTKER and r[h["week"]] == "4")]   # joined Week 5
        bio = self.roster(edit)
        by = {}
        for b in bio:
            by.setdefault(b["pid"], []).append(b)
        self.assertEqual([(b["known"], b["weight"]) for b in by[MAHOMES]], [((2025, 4), 230)])
        self.assertEqual([(b["known"], b["weight"], b["position"]) for b in by[KELCE]],
                         [((2025, 4), 260, "TE"), ((2025, 6), 270, "WR")])
        self.assertEqual([b["known"] for b in by[BUTKER]], [(2025, 5)])
        facts = FS.Facts()
        F.add(facts, "bio", "static", bio)
        ko = {g["game_id"]: g["kickoff_utc"] for g in self.facts.rows("schedule")}
        self.assertEqual(FS.AsOf(facts, 2025, 5, ko[KC5]).latest("bio", "pid", KELCE)["weight"], 260)
        self.assertEqual(FS.AsOf(facts, 2025, 6, ko["2025_06_DET_KC"]).latest("bio", "pid", KELCE)["weight"], 270)
        self.assertIsNone(FS.AsOf(facts, 2025, 4, ko["2025_04_BAL_KC"]).latest("bio", "pid", BUTKER))
        self.assertIsNotNone(FS.AsOf(facts, 2025, 5, ko[KC5]).latest("bio", "pid", BUTKER))


class TestBlocked(Base):
    def test_blocked_game_fields_raise(self):
        v = self.view(5, KC5)
        for k in sorted(F.BLOCKED_GAME):
            with self.assertRaises(KeyError):
                v.game(KC5)[k]
        self.assertIsNone(v.latest("results", "game_id", KC5))
        rec = dict(self.facts.rows("schedule")[0])
        for k in sorted(F.BLOCKED_GAME):
            for cls in ("pregame", "report", "snapshot", "static"):
                with self.assertRaises(F.BlockedField):
                    F.add(FS.Facts(), "schedule", cls, [dict(rec, **{k: 1})])
        F.add(FS.Facts(), "results", "game", [dict(rec, temp=70)])   # post-game: allowed

    def test_own_week_roster_status_raises(self):
        r = dict(self.facts.rows("rosters")[0])
        with self.assertRaises(F.BlockedField):
            F.add(FS.Facts(), "rosters", "roster_prev", [dict(r, known=(r["season"], r["week"] - 1))])
        for cls in ("report", "snapshot", "pregame", "game"):
            with self.assertRaises(F.BlockedField):
                F.add(FS.Facts(), "rosters", cls, [dict(r, utc="2025-10-01T00:00:00Z")])
        own = FS.AsOf(self.facts, r["season"], r["week"], "2025-12-31T00:00:00Z")
        self.assertNotIn(r, own.records("rosters", "pid", r["pid"]))

    def test_banned_fields_raise(self):
        r = dict(self.facts.rows("rosters")[0])
        for k in ("sleeper_id", "pos_rank", "ecr", "proj_pts", "adp"):
            with self.assertRaises(ValueError):
                F.add(FS.Facts(), "rosters", "roster_prev", [dict(r, **{k: 1})])
        with self.assertRaises(ValueError):
            F.add(FS.Facts(), "sleeper_projection", "pregame", [])


class TestDepthFormats(unittest.TestCase):
    """One chart, written in the weekly format (2019-24) and as snapshots (2025+), gives the same rows."""

    def test_same_rows(self):
        head, rows = F.Files(FIX, fetch=False).csv("games.csv")
        games = F.Games(head, rows)
        g = games.by_id[KC5]
        utc = F.iso(g["_ko"] - F.REPORT_LEAD)
        chart = [("QB", 1, MAHOMES, "Patrick Mahomes"), ("QB", 2, "00-0035289", "Gardner Minshew"),
                 ("TE", 1, KELCE, "Travis Kelce"), ("K", 1, BUTKER, "Harrison Butker")]
        weekly = [{"season": "2025", "club_code": "KC", "week": "5", "game_type": "REG", "depth_team": str(d),
                   "formation": "Special Teams" if s == "K" else "Offense", "gsis_id": p, "position": s,
                   "depth_position": "PK" if s == "K" else s, "full_name": n} for s, d, p, n in chart]
        snaps = []
        for dt in ("2025-10-01T09:00:00Z", utc, "2025-10-08T09:00:00Z"):   # before, the one, after kickoff
            for s, d, p, n in chart:
                snaps.append({"dt": dt, "team": "KC", "player_name": n, "gsis_id": p,
                              "pos_grp": "Special Teams" if s == "K" else "3WR 1TE",
                              "pos_abb": "PK" if s == "K" else s, "pos_rank": str(d)})
        snaps[0]["pos_rank"] = "9"   # an older snapshot that must not be chosen
        a = sorted(F.depth_weekly(weekly, games), key=lambda r: (r["slot"], r["depth"]))
        b = sorted([r for r in F.depth_snapshots(snaps, games, 2025) if r["week"] == 5],
                   key=lambda r: (r["slot"], r["depth"]))
        self.assertEqual(len(a), 4)
        self.assertEqual(a, b)
        self.assertEqual({r["slot"] for r in a}, {"QB", "TE", "K"})


class TestDepthUnplayed(unittest.TestCase):
    """A snapshot that is the last before several kickoffs (every unplayed week) serves each of those weeks."""

    def test_latest_chart_serves_every_later_week(self):
        head, rows = F.Files(FIX, fetch=False).csv("games.csv")
        games = F.Games(head, rows)
        snaps = [{"dt": "2025-09-20T07:00:00Z", "team": "KC", "player_name": "Patrick Mahomes", "gsis_id": MAHOMES,
                  "pos_grp": "3WR 1TE", "pos_abb": "QB", "pos_rank": "1"}]   # before Week 4: KC's latest chart
        recs = F.depth_snapshots(snaps, games, 2025)
        self.assertEqual(sorted(r["week"] for r in recs), [4, 5, 6])
        self.assertTrue(all(r["utc"] == "2025-09-20T07:00:00Z" and r["known"] == (2025, r["week"]) for r in recs))
        facts = F.add(FS.Facts(), "depth", "snapshot", recs)
        for w, gid in ((5, KC5), (6, "2025_06_DET_KC")):
            ko = games.by_id[gid]["_ko"]
            self.assertEqual(len(FS.AsOf(facts, 2025, w, F.iso(ko)).this_week("depth", "team", "KC")), 1, w)


class TestReviewNits(Base):
    def test_injury_reports_are_final(self):
        rs = self.facts.rows("injuries")
        self.assertTrue(rs)
        self.assertTrue(all(r["final"] == 1 for r in rs))

    def test_roster_status_guarded_by_field_in_any_source(self):
        r = dict(self.facts.rows("rosters")[0])
        self.assertIn("roster_status", r)
        self.assertNotIn("status", r)                 # plain `status` is a report's
        for cls in ("report", "snapshot", "pregame", "static", "game"):
            with self.assertRaises(F.BlockedField):
                F.add(FS.Facts(), "team_moves", cls, [dict(r, utc="2025-10-01T00:00:00Z")])
        with self.assertRaises(F.BlockedField):
            F.add(FS.Facts(), "team_moves", "roster_prev", [dict(r, known=(r["season"], r["week"] - 1))])
        F.add(FS.Facts(), "team_moves", "roster_prev", [r])

    def test_draft_team_codes_are_the_stores(self):
        dr = {r["pid"]: r for r in self.facts.rows("draft")}
        self.assertEqual(dr[MAHOMES]["team"], "KC")
        self.assertEqual({r["team"] for r in dr.values()}, {"KC", "CAR"})     # the file says KAN
        self.assertEqual((F.PFR_TEAM["GNB"], F.PFR_TEAM["LVR"], F.PFR_TEAM["SFO"]), ("GB", "LV", "SF"))


class TestLabels(unittest.TestCase):
    def test_y_pts_equals_champion_actual(self):
        rows, _ = F.labels(2025, cache_dir=FIX, fetch=False)
        champ = json.loads((FIX / "champion_rows_2025_05.json").read_text())
        self.assertEqual(len(champ), 4)
        for c in champ:
            pid = c["gsis"] or "DEF_" + c["team"]
            lb = rows[(2025, 5, pid)]
            self.assertAlmostEqual(lb["y_pts"], c["actual"], places=6, msg=pid)
            self.assertEqual(bool(lb["y_played"]), c["played"], pid)
        self.assertNotIn((2025, 5, "DEF_TEAM_KC"), rows)
        m = rows[(2025, 5, MAHOMES)]
        self.assertGreater(m["y_pass_att"], 0)
        self.assertTrue(0 < m["y_snap_sh"] <= 1)

    def test_missing_stat_file_is_loud(self):
        # the fixture cache holds Week 5 only: every other week's stat file is missing and named in one warning
        with self.assertLogs("fs_facts", level="WARNING") as cm:
            rows, _ = F.labels(2025, cache_dir=FIX, fetch=False)
        self.assertTrue(rows)
        msg = "\n".join(cm.output)
        self.assertIn("sleeper_root_stats_nfl_2025_1_season_type_regular.json", msg)
        self.assertNotIn("sleeper_root_stats_nfl_2025_5_season_type_regular.json", msg)
        self.assertIn("17 week(s)", msg)

    def test_benchmark_is_sleeper_projection_scored(self):
        rows, _ = F.benchmarks(2025, cache_dir=FIX)
        champ = json.loads((FIX / "champion_rows_2025_05.json").read_text())
        for c in champ:
            pid = c["gsis"] or "DEF_" + c["team"]
            self.assertAlmostEqual(rows[(2025, 5, pid)]["bm_sleeper"], c["sleeper"], places=6, msg=pid)

    def test_written_tables_read_back_and_stay_out_of_facts(self):
        with tempfile.TemporaryDirectory() as d:
            F.write_labels([2025], root=d, cache_dir=FIX, fetch=False)
            F.write_benchmarks([2025], root=d, cache_dir=FIX, extra={"bm_champ": {(2025, 5, MAHOMES): 20.0}})
            ids, cols = FS.read_labels([2025], root=d)[2025]
            self.assertEqual(len(ids["pid"]), 4)   # three players and the defense
            self.assertIn("y_pts", cols)
            ids, cols = FS.read_benchmarks([2025], root=d)[2025]
            i = ids["pid"].index(MAHOMES)
            self.assertEqual(cols["bm_champ"][i], 20.0)
            self.assertEqual(sorted(p.name for p in Path(d).iterdir()), ["bm_2025.jsonl.gz", "lb_2025.jsonl.gz"])
            with gzip.open(Path(d) / "lb_2025.jsonl.gz", "rt") as fh:
                self.assertEqual(json.loads(fh.readline())["table"], "lb")
        with self.assertRaises(ValueError):
            F.write_benchmarks([2025], root=tempfile.gettempdir(), cache_dir=FIX, extra={"champ": {}})
        facts = load()
        for s in facts.sources():
            self.assertNotIn(s, ("lb", "bm"))
            for r in facts.rows(s):
                self.assertFalse(any(k.startswith(("y_", "bm_")) for k in r), s)


class TestLiveRefresh(unittest.TestCase):
    """Decision 12 (reports/ngs_qbr_refresh.md): a live cached file (no season in its name, or the current season's)
    older than LIVE_MAX_AGE is fetched again; a failed refetch keeps the old copy and logs; a fresh file, a past
    season's file, or fetch=False is read as it is."""

    def setUp(self):
        import os
        import sources
        self.os, self.sources = os, sources
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.calls = []
        self.orig = sources._get
        self.addCleanup(setattr, sources, "_get", self.orig)
        self.addCleanup(self.tmp.cleanup)

    def _serve(self, body=b"a,b\n2,2\n", fail=False):
        def get(url, tries=4):
            self.calls.append(url)
            if fail:
                raise ConnectionError("offline")
            return body, {"Last-Modified": "Sat, 26 Dec 2026 07:01:00 GMT"}
        self.sources._get = get

    def _old(self, name, body, hours=30.0, gz=False):
        p = self.dir / name
        p.write_bytes(gzip.compress(body) if gz else body)
        t = p.stat().st_mtime - hours * 3600
        self.os.utime(p, (t, t))
        return p

    def test_stale_live_file_is_refetched(self):
        self._old("qbr_week_level.csv", b"a,b\n1,1\n")
        self._serve()
        files = F.Files(self.dir, fetch=True, current=2026)
        head, rows = files.csv("qbr_week_level.csv", "https://x/qbr_week_level.csv")
        self.assertEqual(rows, [["2", "2"]])
        self.assertEqual(self.calls, ["https://x/qbr_week_level.csv"])
        self.assertEqual(files.refetched, ["qbr_week_level.csv"])
        meta = json.loads((self.dir / "qbr_week_level.csv.meta.json").read_text())
        self.assertIn("Dec 2026", meta["last_modified"])

    def test_stale_gzip_and_current_season_files_are_refetched(self):
        self._old("ngs_receiving.csv.gz", b"week\n13\n", gz=True)
        self._old("snap_counts_2026.csv", b"week\n13\n")
        self._serve(body=gzip.compress(b"week\n16\n"))
        files = F.Files(self.dir, fetch=True, current=2026)
        _, rows = files.csv("ngs_receiving.csv.gz", "https://x/ngs_receiving.csv.gz", gz=True)
        self.assertEqual(rows, [["16"]])
        files.path("snap_counts_2026.csv", "https://x/snap_counts_2026.csv")
        self.assertEqual(len(self.calls), 2)

    def test_failed_refetch_keeps_old_file_and_logs(self):
        self._old("ngs_passing.csv.gz", b"week\n13\n", gz=True)
        self._serve(fail=True)
        said = []
        files = F.Files(self.dir, fetch=True, log=said.append, current=2026)
        _, rows = files.csv("ngs_passing.csv.gz", "https://x/ngs_passing.csv.gz", gz=True)
        self.assertEqual(rows, [["13"]])
        self.assertEqual(files.kept, ["ngs_passing.csv.gz"])
        self.assertEqual(files.missing, [])
        self.assertTrue(said and "kept old ngs_passing.csv.gz" in said[0], said)
        self.assertFalse((self.dir / "ngs_passing.csv.gz.tmp").exists())

    def test_fresh_past_season_and_no_fetch_are_read_as_they_are(self):
        self._old("qbr_week_level.csv", b"a,b\n1,1\n", hours=2)
        self._old("stats_player_week_2025.csv", b"a\n1\n", hours=24 * 90)
        self._old("games.csv", b"a\n1\n", hours=48)
        self._serve()
        files = F.Files(self.dir, fetch=True, current=2026)
        self.assertEqual(files.csv("qbr_week_level.csv", "https://x/q")[1], [["1", "1"]])
        self.assertEqual(files.csv("stats_player_week_2025.csv", "https://x/s")[1], [["1"]])
        self.assertEqual(F.Files(self.dir, fetch=False, current=2026).csv("games.csv", "https://x/g")[1], [["1"]])
        self.assertEqual(self.calls, [])
        self.assertTrue(F.LIVE_MAX_AGE <= 24 * 3600)

    def test_live_rule(self):
        files = F.Files(self.dir, fetch=False, current=2026)
        self.assertTrue(files.live("ngs_rushing.csv.gz"))
        self.assertTrue(files.live("advstats_week_pass_2026.csv"))
        self.assertFalse(files.live("advstats_week_pass_2025.csv"))
        self.assertFalse(files.live("play_by_play_2019.csv.gz"))

    def test_loaders_pass_the_current_season(self):
        import inspect
        import fs_facts_game as FG
        import fs_facts_scheme as FSC
        for fn in (F.load, FG.add, FSC.add):
            src = inspect.getsource(fn)
            self.assertIn("current=max(", src, fn.__qualname__)


if __name__ == "__main__":
    unittest.main()
