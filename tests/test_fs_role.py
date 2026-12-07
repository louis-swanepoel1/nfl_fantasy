"""Tests for the play-by-play role facts (scripts/fs_facts_pbp.py) and features (scripts/fsg/role.py).

The fixture `tests/fixtures/fs_role/plays.csv` (361 plays) is six games between KC and DEN (2024 Weeks 16-18, 2025
Weeks 1-3). Each team-game is the same 24-play block (plays P1-P24, in the `desc` column), plus k extra deep targets
to the receiver (k = EXTRA[game]: 0 in 2024, 1-3 in 2025 Weeks 1-3), plus five plays that must not count (a no_play
with a receiver, a two-point try, a kneel, a spike, a punt), plus one postseason play. The expected numbers below
were counted by hand from the block (listed per play in the comments); they are not computed by the code under test.
KC WR3 played every game but 2025 Week 2 (the last-4 window counts games he played).

Run: python3 -m unittest tests.test_fs_role
"""
import ast
import csv
import datetime as dt
import gzip
import os
import random
import re
import shutil
import sys
import tempfile
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
sys.path.insert(0, str(HERE))
import features_store as FS  # noqa: E402
import fs_facts as FF  # noqa: E402
import fs_facts_pbp as P  # noqa: E402
import fs_synth as S  # noqa: E402

FIX = HERE / "fixtures" / "fs_role" / "plays.csv"
ROLE_PY = HERE.parent / "scripts" / "fsg" / "role.py"
IDS = {"KC": {"QB": "00-0000001", "RB1": "00-0000002", "RB2": "00-0000003", "WR": "00-0000004", "TE": "00-0000005"},
       "DEN": {"QB": "00-0000011", "RB1": "00-0000012", "RB2": "00-0000013", "WR": "00-0000014", "TE": "00-0000015"}}
POS = {"QB": "QB", "RB1": "RB", "RB2": "RB", "WR": "WR", "TE": "TE"}
WR2 = "00-0000006"   # KC receiver who played 2025 Weeks 1 and 3 without a target or carry
WR3 = "00-0000007"   # KC receiver, no target or carry, played 5 of the 6 games: all but 2025 Week 2
WR3_GAMES = ("2024_16_KC_DEN", "2024_17_DEN_KC", "2024_18_DEN_KC", "2025_01_KC_DEN", "2025_03_KC_DEN")
GAMES = [("2024_16_KC_DEN", 2024, 16, "DEN", "KC"), ("2024_17_DEN_KC", 2024, 17, "KC", "DEN"),
         ("2024_18_DEN_KC", 2024, 18, "KC", "DEN"), ("2025_01_KC_DEN", 2025, 1, "DEN", "KC"),
         ("2025_02_DEN_KC", 2025, 2, "KC", "DEN"), ("2025_03_KC_DEN", 2025, 3, "DEN", "KC")]
EXTRA = {"2024_16_KC_DEN": 0, "2024_17_DEN_KC": 0, "2024_18_DEN_KC": 0, "2025_01_KC_DEN": 1, "2025_02_DEN_KC": 2,
         "2025_03_KC_DEN": 3}
WEEK4 = ("2025_04_DEN_KC", 2025, 4, "KC", "DEN")
COACH = {(2024, "KC"): "Coach A", (2024, "DEN"): "Coach Y", (2025, "KC"): "Coach Y", (2025, "DEN"): "Coach B"}

# ---- hand counts for one team-game of the block (k extra deep targets to the WR: ay 40, left, neutral, 1st down)
# Targets: WR P3 P9 P11 P14 P18 P22; TE P5 P13 P19; RB1 P6 P24; RB2 P17.  Carries: RB1 P1 P2 P10 P15 P16 P20;
# RB2 P4 P12 P23; QB P8 (scramble).
WR = dict(tgt=6, tgt_ay=79, tgt_ay_n=5, tgt_short=2, tgt_mid=1, tgt_deep=2, tgt_left=2, tgt_middle=1, tgt_right=2,
          tgt_loc_n=5, tgt_ez=3, tgt_i10=2, tgt_i5=1, tgt_3d=2, tgt_2m=1, tgt_neu=4, tgt_trail=1)
#   ay 25+12+4+30+8 (P22 none); deep P3 P14; mid P9; short P11 P18; ez P9 (12>=9) P11 (4>=4) P14 (30>=25);
#   i10 P9 P11, i5 P11; 3d P3 P11; 2m P14; neutral P3 P9 P11 P22 (P14 two-minute, P18 wp .10); trail P18 (-10)
TE = dict(tgt=3, tgt_ay=42, tgt_ay_n=3, tgt_short=1, tgt_mid=1, tgt_deep=1, tgt_middle=2, tgt_right=1, tgt_loc_n=3,
          tgt_2m=1, tgt_neu=1, tgt_trail=1)
#   P5 ay5 middle neutral; P13 ay15 right two-minute; P19 ay22 middle trailing (wp .10)
RB1 = dict(tgt=2, tgt_ay=1, tgt_ay_n=2, tgt_beh=1, tgt_short=1, tgt_left=1, tgt_right=1, tgt_loc_n=2, tgt_3d=1,
           tgt_neu=2, car=6, car_i10=1, car_i5=1, car_3d=1, car_neu=3, car_trail=1, car_gap_n=6, car_end=2,
           car_tackle=1, car_guard=2, car_mid=1)
#   targets P6 (-2, left, 3d) P24 (3, right); carries P1 left end, P2 middle, P10 yl5 (exactly 5: inside 5) right
#   guard, P15 left tackle (wp .90), P16 left guard (wp .90), P20 3d right end (sd -10); neutral P1 P2 P10
RB2 = dict(tgt=1, tgt_ay=0, tgt_ay_n=1, tgt_short=1, tgt_right=1, tgt_loc_n=1, tgt_3d=1, car=3, car_i10=1, car_i5=1,
           car_3d=2, car_neu=3, car_gap_n=2, car_tackle=1, car_mid=1)
#   P17 ay0 right 3d (wp .90); carries P4 right tackle, P12 4th down yl1 middle, P23 3d no location (all neutral)
QB = dict(car=1, car_neu=1)
TEAM = dict(tgt=12, tgt_ay=122, tgt_ay_n=11, tgt_beh=1, tgt_short=5, tgt_mid=2, tgt_deep=3, tgt_left=3,
            tgt_middle=3, tgt_right=5, tgt_loc_n=11, tgt_ez=3, tgt_i10=2, tgt_i5=1, tgt_3d=4, tgt_2m=2, tgt_neu=7,
            tgt_trail=2, car=10, car_i10=2, car_i5=2, car_3d=3, car_neu=7, car_trail=1, car_gap_n=8, car_end=2,
            car_tackle=2, car_guard=2, car_mid=2,
            plays=24, db=15, rush=9, neu_db=9, neu_rush=6, pa=13, pa_trail=3, plays_i10=4)
#   plays P1-P24; dropbacks: 14 pass plays + scramble P8; designed runs 9; neutral dropbacks P3 P5 P6 P7 P8 P9 P11
#   P22 P24; neutral runs P1 P2 P4 P10 P12 P23; pass attempts 14 pass plays - sack P7; trailing P18 P19 P21 (-9);
#   inside 10: P9 P10 P11 P12
RB_GROUP = dict(rb_car=9, rb_tgt=3, rb1_car=6)


def with_extra(base, k, team=False):
    """The block's counts plus k extra deep targets (to the WR; the team counts them too)."""
    d = dict(base)
    for f, v in (("tgt", 1), ("tgt_ay", 40), ("tgt_ay_n", 1), ("tgt_deep", 1), ("tgt_left", 1), ("tgt_loc_n", 1),
                 ("tgt_neu", 1)) + ((("plays", 1), ("db", 1), ("neu_db", 1), ("pa", 1)) if team else ()):
        d[f] = d.get(f, 0) + v * k
    return d


def _iso(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def kickoff(s, w):
    return dt.datetime(2024, 12, 29, 18, 0) + dt.timedelta(weeks=w - 18) if s == 2024 else \
        dt.datetime(2025, 9, 7, 17, 0) + dt.timedelta(weeks=w - 1)


def positions():
    out = {pid: POS[r] for t in IDS for r, pid in IDS[t].items()}
    out[WR2] = out[WR3] = "WR"
    return out


def fixture_facts(pbp=True, drop_pbp=()):
    """The fixture's facts; `drop_pbp`: game ids whose play-by-play is left out (played, not yet published)."""
    f = FS.Facts(stamps={2024: "fx", 2025: "fx"})
    sched, stats, tstats = [], [], []
    for gid, s, w, home, away in GAMES + [WEEK4]:
        ko = kickoff(s, w)
        sched.append({"known": (s, w), "utc": _iso(ko - dt.timedelta(minutes=90)), "game_id": gid, "season": s,
                      "week": w, "home": home, "away": away, "kickoff_utc": _iso(ko),
                      "home_coach": COACH[(s, home)], "away_coach": COACH[(s, away)]})
        if (gid, s, w, home, away) == WEEK4:
            continue
        for t in (home, away):
            tstats.append({"known": (s, w), "team": t, "game_id": gid, "season": s, "week": w})
            for role, pid in IDS[t].items():
                stats.append({"known": (s, w), "pid": pid, "team": t, "game_id": gid, "season": s, "week": w,
                              "position": POS[role]})
        if s == 2025 and w in (1, 3):
            stats.append({"known": (s, w), "pid": WR2, "team": "KC", "game_id": gid, "season": s, "week": w,
                          "position": "WR"})
        if gid in WR3_GAMES:
            stats.append({"known": (s, w), "pid": WR3, "team": "KC", "game_id": gid, "season": s, "week": w,
                          "position": "WR"})
    FF.add(f, "schedule", "pregame", sched)
    FF.add(f, "player_stats", "game", stats)
    FF.add(f, "team_stats", "game", tstats)
    if pbp:
        pl, tm = P.records(P.pass_file(FIX), P.positions_from(f))
        pl = [r for r in pl if r["game_id"] not in drop_pbp]
        tm = [r for r in tm if r["game_id"] not in drop_pbp]
        FF.add(f, "pbp_player", "game", pl)
        FF.add(f, "pbp_team", "game", tm)
    return f


def fixture_universe(facts, season):
    U = FS.default_universe(facts, season)
    pw = []
    for r in U["tw"]:
        for role, pid in IDS[r["team"]].items():
            pw.append(dict(r, pid=pid, pos=POS[role], sleeper_id=None, in_champ=1))
        if r["team"] == "KC":
            for pid in (WR2, WR3):
                pw.append(dict(r, pid=pid, pos="WR", sleeper_id=None, in_champ=1))
    U["pw"] = pw
    return U


class RoleDir:
    """A folder holding only role.py, for fresh registries (other groups' modules stay out of these tests)."""

    def __enter__(self):
        self.d = tempfile.mkdtemp()
        shutil.copy(ROLE_PY, Path(self.d) / "role.py")
        return self

    def __exit__(self, *a):
        shutil.rmtree(self.d, ignore_errors=True)

    def fresh(self):
        return FS.fresh_registry(self.d)


def compute_rows(facts, reg, season, week, table="pw"):
    U = fixture_universe(facts, season)
    rows = [r for r in U[table] if r["week"] == week]
    cols = FS.compute(facts, reg.by(table=table), rows, table)
    key = (lambda r: r["pid"]) if table == "pw" else (lambda r: r["team"])
    return {key(r): {n: cols[n][i] for n in cols} for i, r in enumerate(rows)}


# ---------------------------------------------------------------------------------------------- the pass
class TestPass(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = P.pass_file(FIX)
        cls.pl = {(r["game_id"], r["pid"]): r for r in cls.d["player"]}
        cls.tm = {(r["game_id"], r["team"]): r for r in cls.d["team"]}

    def strip(self, r):
        return {k: v for k, v in r.items() if k not in ("season", "week", "game_id", "team", "pid", "opp")}

    def test_player_counts_hand_counted(self):
        for gid, s, w, home, away in GAMES:
            k = EXTRA[gid]
            for t in (home, away):
                for role, want in (("WR", with_extra(WR, k)), ("TE", TE), ("RB1", RB1), ("RB2", RB2), ("QB", QB)):
                    got = self.strip(self.pl[(gid, IDS[t][role])])
                    self.assertEqual({a: b for a, b in got.items() if b}, {a: b for a, b in want.items() if b},
                                     f"{gid} {t} {role}")

    def test_team_counts_hand_counted(self):
        for gid, s, w, home, away in GAMES:
            k = EXTRA[gid]
            for t, o in ((home, away), (away, home)):
                r = self.tm[(gid, t)]
                self.assertEqual((r["season"], r["week"], r["opp"]), (s, w, o))
                self.assertEqual(self.strip(r), with_extra(TEAM, k, team=True), f"{gid} {t}")

    def test_excluded_plays(self):
        self.assertEqual(len(self.d["team"]), 12)                      # the postseason game is out
        self.assertEqual(len(self.d["player"]), 60)                    # 5 players x 12 team-games
        self.assertNotIn("2024_20_DEN_KC", {r["game_id"] for r in self.d["team"]})
        self.assertEqual(self.pl[("2025_01_KC_DEN", IDS["KC"]["QB"])].get("car"), 1)   # the kneel is out
        self.assertEqual(sum(r.get("tgt", 0) for r in self.d["player"]), sum(12 + k for k in EXTRA.values()) * 2)

    def test_rb_group_from_positions(self):
        pl, tm = P.records(self.d, positions())
        for r in tm:
            self.assertEqual({k: r[k] for k in RB_GROUP}, RB_GROUP)
            self.assertEqual(r["known"], (r["season"], r["week"]))
        self.assertTrue(all(r["known"] == (r["season"], r["week"]) for r in pl))

    def test_position_as_of_the_game(self):
        """The position on his stats line of that game wins over a later one (decision 6)."""
        f = fixture_facts(pbp=False)
        rb2 = IDS["KC"]["RB2"]
        f.add("player_stats", "game", [dict(r, position="WR") if r["pid"] == rb2 and r["season"] == 2025 else r
                                       for r in f.rows("player_stats")])
        pos = P.positions_from(f)
        self.assertEqual(pos[("2024_18_DEN_KC", rb2)], "RB")
        _, tm = P.records(self.d, pos)
        got = {(r["game_id"], r["team"]): r.get("rb_car") for r in tm}
        self.assertEqual(got[("2024_18_DEN_KC", "KC")], 9)   # still a back in 2024
        self.assertEqual(got[("2025_01_KC_DEN", "KC")], 6)   # listed WR in 2025: RB1's carries only
        self.assertEqual(got[("2025_01_KC_DEN", "DEN")], 9)

    def test_dicts_equal_file(self):
        with open(FIX, newline="") as fh:
            self.assertEqual(P.pass_dicts(csv.DictReader(fh)), self.d)

    def test_season_filter(self):
        d = P.pass_file(FIX, 2025)
        self.assertEqual({r["season"] for r in d["team"]}, {2025})


class TestCache(unittest.TestCase):
    def test_cached_by_source_key(self):
        with tempfile.TemporaryDirectory() as c:
            src = Path(c) / "pbp_raw" / "play_by_play_2025.csv.gz"
            src.parent.mkdir()
            with open(FIX, "rb") as a, gzip.open(src, "wb") as b:
                b.write(a.read())
            d1 = P.season_facts(2025, cache_dir=c)
            self.assertTrue(P.cache_path(2025, c).exists())
            real = P.pass_file
            P.pass_file = lambda *a, **k: (_ for _ in ()).throw(AssertionError("the pass ran; the cache was fresh"))
            try:
                self.assertEqual(P.season_facts(2025, cache_dir=c), d1)
            finally:
                P.pass_file = real
            os.utime(src, (time.time() + 100, time.time() + 100))   # a new source file: the pass runs again
            calls = []
            P.pass_file = lambda *a, **k: calls.append(1) or real(*a, **k)
            try:
                P.season_facts(2025, cache_dir=c)
            finally:
                P.pass_file = real
            self.assertEqual(calls, [1])
            self.assertIsNone(P.season_facts(2019, cache_dir=c))   # absent and not fetched

    def test_add_stamps_and_absent(self):
        with tempfile.TemporaryDirectory() as c:
            src = Path(c) / "pbp_raw" / "play_by_play_2025.csv.gz"
            src.parent.mkdir()
            with open(FIX, "rb") as a, gzip.open(src, "wb") as b:
                b.write(a.read())
            f = fixture_facts(pbp=False)
            absent = P.add(f, [2024, 2025], cache_dir=c)
            self.assertEqual(absent, [2024])
            self.assertIn("+pbp:", f.stamps[2025])
            self.assertEqual(f.cls("pbp_team"), "game")
            self.assertEqual(len(f.rows("pbp_team")), 6)   # the file's 2025 games only


    def test_current_season_refetched_when_behind_the_stats(self):
        """Decision 7b: the stats run to 2025 Week 3 but the cached 2025 file stops at Week 2, so (with fetch) it is
        refetched once; 2024's file lacks Week 18 too, but a finished season is never refetched."""
        with open(FIX, newline="") as fh:
            rows = list(csv.reader(fh))
        H = {h: i for i, h in enumerate(rows[0])}

        def write(path, keep):
            path.parent.mkdir(parents=True, exist_ok=True)
            with gzip.open(path, "wt", newline="") as fh:
                csv.writer(fh).writerows([rows[0]] + [r for r in rows[1:] if keep(r)])

        with tempfile.TemporaryDirectory() as c:
            c = Path(c)
            old = time.time() - 2 * P.REFRESH_AGE
            write(c / "pbp_raw" / "play_by_play_2025.csv.gz",
                  lambda r: r[H["season"]] == "2025" and int(r[H["week"]]) < 3)
            write(c / "pbp_raw" / "play_by_play_2024.csv.gz", lambda r: r[H["game_id"]] != "2024_18_DEN_KC")
            for p_ in (c / "pbp_raw").iterdir():
                os.utime(p_, (old, old))
            calls, logs = [], []

            def download(season, d, log=None):
                calls.append(season)
                write(Path(d) / f"play_by_play_{season}.csv.gz", lambda r: True)
                return True

            real = P._download
            P._download = download
            try:
                f = fixture_facts(pbp=False)
                P.add(f, [2024, 2025], cache_dir=c, log=logs.append)          # offline: logged, not fetched
                self.assertEqual(calls, [])
                self.assertTrue(any("played games without it" in x for x in logs), logs)
                f = fixture_facts(pbp=False)
                P.add(f, [2024, 2025], cache_dir=c, fetch=True)
                self.assertEqual(calls, [2025])
                self.assertEqual(max(r["week"] for r in f.rows("pbp_team") if r["season"] == 2025), 3)
                self.assertNotIn("2024_18_DEN_KC", {r["game_id"] for r in f.rows("pbp_team")})
                f = fixture_facts(pbp=False)
                P.add(f, [2024, 2025], cache_dir=c, fetch=True)               # complete now: no new fetch
                self.assertEqual(calls, [2025])
            finally:
                P._download = real

    def test_refetch_waits_after_a_recent_fetch(self):
        """A file fetched within REFRESH_AGE that still lacks a played game is not fetched again (nflverse is
        behind)."""
        with tempfile.TemporaryDirectory() as c:
            src = Path(c) / "play_by_play_2025.csv.gz"
            with open(FIX, "rb") as a, gzip.open(src, "wb") as b:
                b.write(a.read())
            calls = []
            real = P._download
            P._download = lambda *a, **k: calls.append(1) or True
            try:
                d = P.season_facts(2025, cache_dir=c, fetch=True, need_games={"2025_09_KC_DEN"})
            finally:
                P._download = real
            self.assertEqual((calls, P.last_week(d)), ([], 3))

    def test_refetched_when_the_stats_hold_a_game_of_its_last_week_it_lacks(self):
        """Decision 7b at game level: the file holds Week 3 (its last week equals the stats' week), but the stats
        hold another Week 3 game it lacks (Sunday's, after Thursday's): it is refetched. The old week-level test
        never refetched here, so Sunday's games read as having no play-by-play until the next week."""
        with tempfile.TemporaryDirectory() as c:
            src = Path(c) / "play_by_play_2025.csv.gz"
            with open(FIX, "rb") as a, gzip.open(src, "wb") as b:
                b.write(a.read())
            old = time.time() - 2 * P.REFRESH_AGE
            os.utime(src, (old, old))
            have = {r["game_id"] for r in P.pass_file(FIX, 2025)["team"]}
            calls = []
            real = P._download
            P._download = lambda season, d, log=None: calls.append(season) or True
            try:
                P.season_facts(2025, cache_dir=c, fetch=True, need_games=have)        # caught up: no fetch
                self.assertEqual(calls, [])
                d = P.season_facts(2025, cache_dir=c, fetch=True, need_games=have | {"2025_03_BUF_NYJ"})
            finally:
                P._download = real
            self.assertEqual(calls, [2025])
            self.assertEqual(P.last_week(d), 3)
            self.assertEqual(P.missing_games(d, have | {"2025_03_BUF_NYJ"}), {"2025_03_BUF_NYJ"})

    def test_unchanged_download_keeps_the_file_key_and_waits(self):
        """A refetch that brings the same bytes (nflverse hasn't published yet) keeps the old modified time, so the
        role cache key, the pass and the store's stamps don't churn; the next attempt waits REFRESH_AGE from the
        attempt, not from the file's (old) time."""
        with tempfile.TemporaryDirectory() as c:
            c = Path(c)
            src = c / "play_by_play_2025.csv.gz"
            with open(FIX, "rb") as a, gzip.open(src, "wb") as b:
                b.write(a.read())
            body = src.read_bytes()
            t0 = time.time() - 3 * P.REFRESH_AGE
            os.utime(src, (t0, t0))
            calls = []

            def same(season, d, log=None):
                calls.append(season)
                (Path(d) / f"play_by_play_{season}.csv.gz").write_bytes(body)
                return True

            def newer(season, d, log=None):
                calls.append(season)
                (Path(d) / f"play_by_play_{season}.csv.gz").write_bytes(body + b"\0")
                return True
            real = P._download
            try:
                P._download = same
                now = time.time()
                self.assertFalse(P.refresh(2025, {"g"}, c, now=now))
                self.assertEqual(int(src.stat().st_mtime), int(t0))
                self.assertTrue(P.refresh_mark(2025, c).exists())
                self.assertFalse(P.refresh(2025, {"g"}, c, now=now + P.REFRESH_AGE / 2))   # too soon: no download
                self.assertEqual(calls, [2025])
                P._download = newer
                self.assertTrue(P.refresh(2025, {"g"}, c, now=now + P.REFRESH_AGE + 1))
                self.assertEqual(calls, [2025, 2025])
                self.assertGreater(src.stat().st_mtime, t0 + 1)
            finally:
                P._download = real


# ---------------------------------------------------------------------------------------------- features
def close(t, a, b, msg=""):
    if b is None:
        t.assertIsNone(a, msg)
    else:
        t.assertIsNotNone(a, msg)
        t.assertLessEqual(abs(a - b), 1e-4 * max(1.0, abs(b)), f"{msg}: {a} vs {b}")


class TestFeatures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.facts = fixture_facts()
        with RoleDir() as rd:
            cls.reg = rd.fresh()
        cls.w4 = compute_rows(cls.facts, cls.reg, 2025, 4)
        cls.t4 = compute_rows(cls.facts, cls.reg, 2025, 4, "tw")

    def test_receiver_windows(self):
        r = self.w4[IDS["KC"]["WR"]]
        # games k = 0, 0, 0 (2024), 1, 2, 3: targets 6+k, deep 2+k, air yards 79+40k over 5+k, team neutral 7+k
        close(self, r["p_tgt_deep_sh_s"], 12 / 24, "deep s")
        self.assertNotIn("p_tgt_deep_sh_s_n", r)   # the shared count (role.py decision 6)
        close(self, r["p_tgt_deep_sh_ps"], 6 / 18, "deep ps")
        close(self, r["p_tgt_deep_sh_l4"], 14 / 30, "deep l4")   # the last 4 of his 6 games (not 5: 16/36)
        ks = [0, 0, 0, 1, 2, 3]
        w = [0.5 ** ((5 - i) / 4) for i in range(6)]
        close(self, r["p_tgt_deep_sh_h4"], sum(wi * (2 + k) for k, wi in zip(ks, w)) /
              sum(wi * (6 + k) for k, wi in zip(ks, w)), "deep h4")
        close(self, r["p_pbp_adot_s"], (119 + 159 + 199) / 21, "adot s")
        close(self, r["p_tgt_ez_tsh_s"], 1.0, "ez share")
        close(self, r["p_tgt_ez_g_s"], 3.0, "ez per game")
        self.assertNotIn("p_tgt_ez_g_s_n", r)   # the shared count (role.py decision 6)
        close(self, r["p_tgt_neu_tsh_s"], 18 / 27, "neutral")
        close(self, r["p_tgt_3d_tsh_l4"], 8 / 16, "third down")
        close(self, r["p_tgt_mdl_sh_s"], 3 / 21, "middle")
        close(self, r["p_tgt_2m_tsh_ps"], 3 / 6, "two-minute")
        close(self, r["p_tgt_trail_tsh_s"], 3 / 6, "trailing")
        close(self, r["p_trail_l1"], 3 / 16, "team trailing share, last game")
        close(self, r["p_trail_l4"], 12 / (13 + 14 + 15 + 16), "team trailing share, last 4")
        self.assertIsNone(r["p_car_neu_tsh_s"])   # rushing columns are not a WR's

    def test_backs_and_qb(self):
        r = self.w4[IDS["KC"]["RB1"]]
        close(self, r["p_car_end_sh_s"], 6 / 18, "end")
        close(self, r["p_car_mid_sh_s"], 3 / 18, "middle")
        self.assertEqual(r["p_car_end_sh_s_n"], 18)   # every run-gap share's count (decision 6)
        self.assertNotIn("p_car_mid_sh_s_n", r)
        close(self, r["p_car_i5_tsh_s"], 3 / 6, "inside 5")
        close(self, r["p_car_i5_g_s"], 1.0, "inside 5 per game")
        close(self, r["p_car_neu_tsh_s"], 9 / 21, "neutral")
        close(self, r["p_tgt_beh_sh_s"], 3 / 6, "behind the line")
        # research window: 3 games this season (< 4), so the last 6 over two seasons = 6 games
        close(self, r["p_role_csh_l6"], 6 / 9, "carry share")
        close(self, r["p_role_cvol_l6"], 0.0, "volatility")
        close(self, r["p_role_rtsh_l6"], 2 / 3, "RB target share")
        close(self, r["p_role_tpo_l6"], 12 / 48, "targets per opportunity")
        close(self, r["p_role_3d_l6"], 12 / 48, "third-down touches")
        close(self, r["p_role_2m_l6"], 0.0, "two-minute touches")
        self.assertEqual(r["p_role_l6_n"], 6)
        q = self.w4[IDS["KC"]["QB"]]
        close(self, q["p_car_neu_tsh_s"], 3 / 21, "QB neutral carries")
        self.assertIsNone(q["p_tgt_deep_sh_s"])
        self.assertIsNone(q["p_role_csh_l6"])

    def test_played_without_touches_counts_zero(self):
        r = self.w4[WR2]   # played Weeks 1 and 3 (player_stats only), no pbp record
        close(self, r["p_tgt_ez_tsh_s"], 0.0, "ez share")
        self.assertEqual(r["p_tgt_ez_tsh_s_n"], 6)
        self.assertIsNone(r["p_tgt_deep_sh_s"])
        self.assertNotIn("p_tgt_deep_sh_s_n", r)   # the shared count (role.py decision 6)
        self.assertNotIn("p_tgt_ez_g_l4_n", r)   # the shared count (role.py decision 6)
        self.assertIsNone(r["p_tgt_ez_g_ps"])
        self.assertNotIn("p_tgt_ez_g_ps_n", r)   # the shared count (role.py decision 6)

    def test_last_four_played_skip_a_missed_game(self):
        """WR3 played 5 of the 6 games (not 2025 Week 2): his last 4 are 2024 Weeks 17-18 and 2025 Weeks 1 and 3,
        not the team's last 4 games and not his last 5."""
        r = self.w4[WR3]
        self.assertEqual(r["p_trail_l4_n"], 13 + 13 + 14 + 16)        # team pass attempts 13+k in those games
        self.assertEqual(r["p_tgt_neu_tsh_l4_n"], 7 + 7 + 8 + 10)      # team neutral targets 7+k
        self.assertNotIn("p_tgt_ez_g_l4_n", r)   # the shared count (role.py decision 6)
        self.assertEqual(r["p_tgt_neu_tsh_s_n"], 8 + 10)
        self.assertNotIn("p_tgt_ez_g_ps_n", r)   # the shared count (role.py decision 6)
        self.assertEqual(r["p_role_pbp_missing_l4"], 0)

    def test_a_hole_behind_a_published_game_nulls_its_windows(self):
        """Decision 2b: 2025 Week 2 was played (stats lines) but has no play-by-play, while Week 3 has it (a game
        missing from the file). The windows holding it are null and flagged; they do not slide back to older
        games."""
        facts = fixture_facts(drop_pbp=("2025_02_DEN_KC",))
        w4 = compute_rows(facts, self.reg, 2025, 4)
        r = w4[IDS["KC"]["WR"]]
        for n in ("p_tgt_deep_sh_l4", "p_tgt_deep_sh_s", "p_tgt_deep_sh_h4", "p_trail_l4", "p_trail_l4_n"):
            self.assertIsNone(r[n], n)
        self.assertIsNotNone(r["p_trail_l1"])                     # Week 3 has play-by-play
        close(self, r["p_tgt_deep_sh_ps"], 6 / 18, "last season is whole")
        self.assertEqual((r["p_role_pbp_missing_l4"], r["p_role_pbp_missing_s"]), (1, 1))
        rb = w4[IDS["KC"]["RB1"]]
        self.assertIsNone(rb["p_role_csh_l6"])
        self.assertEqual(rb["p_role_l6_n"], 6)
        t = compute_rows(facts, self.reg, 2025, 4, "tw")["KC"]
        self.assertIsNone(t["t_neu_pass_rate_l4"])
        self.assertIsNone(t["t_neu_pass_rate_s"])
        close(self, t["t_deep_sh_ps"], 9 / 36, "team last season")
        self.assertEqual((t["t_pbp_missing_l4"], t["t_pbp_missing_s"]), (1, 1))
        self.assertEqual(self.t4["KC"]["t_pbp_missing_l4"], 0)
        self.assertEqual(self.w4[IDS["KC"]["WR"]]["p_role_pbp_missing_s"], 0)

    def test_an_unpublished_last_game_is_not_one_of_its_games(self):
        """Decision 2c: 2025 Week 3 was played (stats lines) but play-by-play hasn't published it, nor any later
        game (live: the stats are out on game night, the play-by-play hours later). It is not one of play-by-play's
        games: the Week 4 rows read the games it has published, so every role column, season windows included,
        equals the Week 3 rows' (whose view ends at Week 2), and nothing is null or flagged."""
        facts = fixture_facts(drop_pbp=("2025_03_KC_DEN",))
        for table, key in (("pw", None), ("tw", None)):
            got = compute_rows(facts, self.reg, 2025, 4, table)
            ref = compute_rows(fixture_facts(), self.reg, 2025, 3, table)
            self.assertEqual(set(got), set(ref))
            for k in got:
                for n, v in got[k].items():
                    if n in ref[k]:
                        self.assertEqual(v, ref[k][n], f"{table} {k} {n}")
        r = compute_rows(facts, self.reg, 2025, 4)[IDS["KC"]["WR"]]
        for n in ("p_tgt_deep_sh_l4", "p_tgt_deep_sh_s", "p_tgt_deep_sh_h4", "p_trail_l1", "p_trail_l4",
                  "p_pbp_adot_s"):
            self.assertIsNotNone(r[n], n)
        self.assertEqual((r["p_role_pbp_missing_l4"], r["p_role_pbp_missing_s"]), (0, 0))
        close(self, r["p_tgt_deep_sh_s"], (3 + 4) / (7 + 8), "2025 Weeks 1-2: deep 2+k over 6+k targets")
        once = compute_rows(fixture_facts(), self.reg, 2025, 4)[IDS["KC"]["WR"]]
        close(self, once["p_tgt_deep_sh_s"], (3 + 4 + 5) / (7 + 8 + 9), "published: Week 3 counts")

    def test_first_week_sees_only_last_season(self):
        w1 = compute_rows(self.facts, self.reg, 2025, 1)
        r = w1[IDS["KC"]["WR"]]
        self.assertIsNone(r["p_tgt_deep_sh_s"])
        self.assertNotIn("p_tgt_deep_sh_s_n", r)   # the shared count (role.py decision 6)
        close(self, r["p_tgt_deep_sh_ps"], 6 / 18, "ps")
        close(self, r["p_tgt_deep_sh_l4"], 6 / 18, "l4")
        self.assertEqual(w1[IDS["KC"]["RB1"]]["p_role_l6_n"], 3)
        rookie = compute_rows(self.facts, self.reg, 2024, 16)[IDS["KC"]["WR"]]   # no earlier games at all
        self.assertIsNone(rookie["p_tgt_deep_sh_h4"])
        self.assertNotIn("p_tgt_deep_sh_l4_n", rookie)   # the shared count (role.py decision 6)

    def test_team(self):
        t = self.t4["KC"]
        close(self, t["t_neu_pass_rate_s"], 33 / 51, "neutral pass rate")
        self.assertEqual(t["t_neu_pass_rate_s_n"], 51)
        close(self, t["t_trail_sh_s"], 9 / 45, "trailing")
        close(self, t["t_i10_plays_g_s"], 4.0, "inside-10 plays")
        close(self, t["t_rb1_share_s"], 18 / 27, "top back")
        close(self, t["t_rb_tgt_sh_s"], 9 / 42, "RB targets")
        self.assertEqual(t["t_deep_sh_s_n"], 42)       # the RB-target share's count too (decision 6)
        self.assertNotIn("t_rb_tgt_sh_s_n", t)
        close(self, t["t_deep_sh_ps"], 9 / 36, "deep ps")
        # head coach: Coach Y coached DEN in 2024 and KC in 2025
        close(self, t["t_rb1_share_hc"], 36 / 54, "coach")
        self.assertEqual(t["t_rb1_share_hc_n"], 6)
        self.assertEqual(self.t4["DEN"]["t_rb1_share_hc_n"], 3)
        t1 = compute_rows(self.facts, self.reg, 2025, 1, "tw")
        self.assertEqual(t1["KC"]["t_rb1_share_hc_n"], 3)   # his DEN games of 2024
        self.assertEqual(t1["DEN"]["t_rb1_share_hc_n"], 0)
        self.assertIsNone(t1["DEN"]["t_rb1_share_hc"])

    def test_registry_and_audit(self):
        with RoleDir() as rd:
            reg = rd.fresh()
            self.assertEqual(FS.audit(reg, fsg_dir=rd.d), [])
        pw = [n for f in reg.by(table="pw") for n in f.names]
        tw = [n for f in reg.by(table="tw") for n in f.names]
        self.assertEqual((len(pw), len(tw)), (161, 60))
        for n in ("p_tgt_deep_sh_s_n", "p_tgt_mdl_sh_l4_n", "p_tgt_ez_g_ps_n", "p_car_i5_g_s_n", "t_i10_plays_g_l4_n",
                  "t_ez_tgt_g_s_n", "p_car_tackle_sh_l4_n", "p_car_guard_sh_s_n", "p_car_mid_sh_ps_n",
                  "t_rb_tgt_sh_s_n"):
            self.assertNotIn(n, pw + tw)           # held by another column (decision 6)
        for n in ("p_pbp_adot_s_n", "p_tgt_ez_tsh_s_n", "t_ez_tgt_g_l4_n", "t_ez_tgt_g_ps_n", "t_adot_s_n",
                  "p_car_end_sh_l4_n", "p_car_end_sh_s_n", "p_car_end_sh_ps_n", "t_deep_sh_s_n", "p_car_mid_sh_s",
                  "t_rb_tgt_sh_s"):
            self.assertIn(n, pw + tw)
        self.assertEqual(set(reg.groups()), {"role", "role_team"})

    def test_names_inside_declared_prefixes(self):
        """Every name starts with one of role.PREFIXES, so it cannot clash with the player group's p_ names
        (p_adot there is air yards over all targets; this group's is p_pbp_adot)."""
        with RoleDir() as rd:
            reg = rd.fresh()
        prefixes = ast.literal_eval(re.search(r"^PREFIXES = (\(.*\))$", ROLE_PY.read_text(), re.M).group(1))
        names = [n for t in ("pw", "tw") for f in reg.by(table=t) for n in f.names]
        self.assertEqual([n for n in names if not n.startswith(prefixes)], [])
        self.assertNotIn("p_adot_s", names)


# ---------------------------------------------------------------------------------------------- T1 / T2
def synth_facts(seed=11):
    """The store's synthetic league with random play-by-play for every game (both offences)."""
    f = S.make_facts()
    rng = random.Random(seed)
    plays = []
    roster = S.players()
    for g in f.rows("schedule"):
        for off, dfn in ((g["home"], g["away"]), (g["away"], g["home"])):
            mine = [p for p in roster if p["team"] == off]
            for _ in range(36):
                kind = rng.random()
                p = {"season_type": "REG", "season": g["season"], "week": g["week"], "game_id": g["game_id"],
                     "posteam": off, "defteam": dfn, "two_point_attempt": 0, "down": rng.choice([1, 2, 3, 4]),
                     "yardline_100": rng.randint(1, 99), "half_seconds_remaining": rng.randint(0, 1800),
                     "wp": round(rng.random(), 3), "score_differential": rng.randint(-21, 21), "sack": 0}
                if kind < 0.55:
                    rec = rng.choice([x for x in mine if x["pos"] != "QB"])
                    p.update(play_type="pass", qb_dropback=1, pass_attempt=1, receiver_player_id=rec["pid"],
                             air_yards=rng.randint(-5, 45), pass_location=rng.choice(["left", "middle", "right"]))
                else:
                    rus = rng.choice([x for x in mine if x["pos"] in ("QB", "RB")] * 1 +
                                     [x for x in mine if x["pos"] == "RB"] * 3)
                    loc = rng.choice(["left", "middle", "right", "NA"])
                    p.update(play_type="run", qb_dropback=0, pass_attempt=0, rusher_player_id=rus["pid"],
                             run_location=loc, run_gap=rng.choice(["end", "tackle", "guard"]) if loc in
                             ("left", "right") else "NA")
                plays.append(p)
    sched = [dict(r, home_coach=f"HC{(r['season'] + ord(r['home'][0])) % 3}",
                  away_coach=f"HC{(r['season'] + ord(r['away'][0])) % 3}") for r in f.rows("schedule")]
    f.add("schedule", "pregame", sched)
    P.add_dicts(f, plays, {p["pid"]: p["pos"] for p in roster})
    return f


def synth_universe(facts, season):
    U = FS.default_universe(facts, season)
    U["pw"] = S.pw_universe(facts, season)
    return U


class TestPointInTime(unittest.TestCase):
    """T1 (truncation) and T2 (poison) through the store's own checkers, on fresh copies of role.py."""

    def run_checks(self, facts, seasons, universe):
        with RoleDir() as rd:
            t1 = FS.truncation_check(facts, seasons=seasons, fresh=rd.fresh, universe_fn=universe)
            t2 = FS.poison_check(facts, seasons=seasons, fresh=rd.fresh, universe_fn=universe)
        return t1, t2

    def test_t1_t2_fixture(self):
        self.assertEqual(self.run_checks(fixture_facts(), [2024, 2025], fixture_universe), ({}, {}))

    def test_t1_t2_synthetic_league(self):
        facts = synth_facts()
        self.assertTrue(facts.rows("pbp_team"))
        self.assertEqual(self.run_checks(facts, list(S.SEASONS), synth_universe), ({}, {}))

    def test_values_not_all_null(self):
        facts = synth_facts()
        with RoleDir() as rd:
            reg = rd.fresh()
        U = synth_universe(facts, 2026)
        rows = [r for r in U["pw"] if r["week"] == 3]
        cols = FS.compute(facts, reg.by(table="pw"), rows, "pw")
        for n in ("p_tgt_deep_sh_s", "p_car_i10_tsh_l4", "p_role_cvol_l6", "p_trail_l1", "p_pbp_adot_h4"):
            self.assertTrue(any(v is not None for v in cols[n]), n)


if __name__ == "__main__":
    unittest.main()
