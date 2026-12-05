"""Tests for the play-by-play role facts (scripts/fs_facts_pbp.py) and features (scripts/fsg/role.py).

The fixture `tests/fixtures/fs_role/plays.csv` (245 plays) is four games between KC and DEN (2024 Week 18, 2025
Weeks 1-3). Each team-game is the same 24-play block (plays P1-P24, in the `desc` column), plus k extra deep targets
to the receiver in game k (k = 0..3), plus five plays that must not count (a no_play with a receiver, a two-point
try, a kneel, a spike, a punt), plus one postseason play. The expected numbers below were counted by hand from the
block (listed per play in the comments); they are not computed by the code under test.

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
GAMES = [("2024_18_DEN_KC", 2024, 18, "KC", "DEN"), ("2025_01_KC_DEN", 2025, 1, "DEN", "KC"),
         ("2025_02_DEN_KC", 2025, 2, "KC", "DEN"), ("2025_03_KC_DEN", 2025, 3, "DEN", "KC")]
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
#   targets P6 (-2, left, 3d) P24 (3, right); carries P1 left end, P2 middle, P10 yl4 right guard, P15 left tackle
#   (wp .90), P16 left guard (wp .90), P20 3d right end (sd -10); neutral P1 P2 P10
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
    return dt.datetime(2024, 12, 29, 18, 0) if s == 2024 else dt.datetime(2025, 9, 7, 17, 0) + dt.timedelta(weeks=w - 1)


def positions():
    out = {pid: POS[r] for t in IDS for r, pid in IDS[t].items()}
    out[WR2] = "WR"
    return out


def fixture_facts(pbp=True):
    f = FS.Facts(stamps={2024: "fx", 2025: "fx"})
    sched, stats = [], []
    for gid, s, w, home, away in GAMES + [WEEK4]:
        ko = kickoff(s, w)
        sched.append({"known": (s, w), "utc": _iso(ko - dt.timedelta(minutes=90)), "game_id": gid, "season": s,
                      "week": w, "home": home, "away": away, "kickoff_utc": _iso(ko),
                      "home_coach": COACH[(s, home)], "away_coach": COACH[(s, away)]})
        if (gid, s, w, home, away) == WEEK4:
            continue
        for t in (home, away):
            for role, pid in IDS[t].items():
                stats.append({"known": (s, w), "pid": pid, "team": t, "game_id": gid, "season": s, "week": w,
                              "position": POS[role]})
        if s == 2025 and w in (1, 3):
            stats.append({"known": (s, w), "pid": WR2, "team": "KC", "game_id": gid, "season": s, "week": w,
                          "position": "WR"})
    FF.add(f, "schedule", "pregame", sched)
    FF.add(f, "player_stats", "game", stats)
    if pbp:
        pl, tm = P.records(P.pass_file(FIX), P.positions_from(f))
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
            pw.append(dict(r, pid=WR2, pos="WR", sleeper_id=None, in_champ=1))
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
        for k, (gid, s, w, home, away) in enumerate(GAMES):
            for t in (home, away):
                for role, want in (("WR", with_extra(WR, k)), ("TE", TE), ("RB1", RB1), ("RB2", RB2), ("QB", QB)):
                    got = self.strip(self.pl[(gid, IDS[t][role])])
                    self.assertEqual({a: b for a, b in got.items() if b}, {a: b for a, b in want.items() if b},
                                     f"{gid} {t} {role}")

    def test_team_counts_hand_counted(self):
        for k, (gid, s, w, home, away) in enumerate(GAMES):
            for t, o in ((home, away), (away, home)):
                r = self.tm[(gid, t)]
                self.assertEqual((r["season"], r["week"], r["opp"]), (s, w, o))
                self.assertEqual(self.strip(r), with_extra(TEAM, k, team=True), f"{gid} {t}")

    def test_excluded_plays(self):
        self.assertEqual(len(self.d["team"]), 8)                       # the postseason game is out
        self.assertEqual(len(self.d["player"]), 40)                    # 5 players x 8 team-games
        self.assertNotIn("2024_20_DEN_KC", {r["game_id"] for r in self.d["team"]})
        self.assertEqual(self.pl[("2025_01_KC_DEN", IDS["KC"]["QB"])].get("car"), 1)   # the kneel is out
        self.assertEqual(sum(r.get("tgt", 0) for r in self.d["player"]), sum(12 + k for k in range(4)) * 2)

    def test_rb_group_from_positions(self):
        pl, tm = P.records(self.d, positions())
        for r in tm:
            self.assertEqual({k: r[k] for k in RB_GROUP}, RB_GROUP)
            self.assertEqual(r["known"], (r["season"], r["week"]))
        self.assertTrue(all(r["known"] == (r["season"], r["week"]) for r in pl))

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
        # games k = 0 (2024), 1, 2, 3: targets 6+k, deep 2+k, air yards 79+40k over 5+k, team neutral targets 7+k
        close(self, r["p_tgt_deep_sh_s"], 12 / 24, "deep s")
        self.assertEqual(r["p_tgt_deep_sh_s_n"], 24)
        close(self, r["p_tgt_deep_sh_ps"], 2 / 6, "deep ps")
        close(self, r["p_tgt_deep_sh_l4"], 14 / 30, "deep l4")
        w = [0.5 ** (3 / 4), 0.5 ** (2 / 4), 0.5 ** (1 / 4), 1.0]
        close(self, r["p_tgt_deep_sh_h4"], sum(wi * (2 + k) for k, wi in enumerate(w)) /
              sum(wi * (6 + k) for k, wi in enumerate(w)), "deep h4")
        close(self, r["p_pbp_adot_s"], (119 + 159 + 199) / 21, "adot s")
        close(self, r["p_tgt_ez_tsh_s"], 1.0, "ez share")
        close(self, r["p_tgt_ez_g_s"], 3.0, "ez per game")
        self.assertEqual(r["p_tgt_ez_g_s_n"], 3)
        close(self, r["p_tgt_neu_tsh_s"], 18 / 27, "neutral")
        close(self, r["p_tgt_3d_tsh_l4"], 8 / 16, "third down")
        close(self, r["p_tgt_mdl_sh_s"], 3 / 21, "middle")
        close(self, r["p_tgt_2m_tsh_ps"], 1 / 2, "two-minute")
        close(self, r["p_tgt_trail_tsh_s"], 3 / 6, "trailing")
        close(self, r["p_trail_l1"], 3 / 16, "team trailing share, last game")
        close(self, r["p_trail_l4"], 12 / (13 + 14 + 15 + 16), "team trailing share, last 4")
        self.assertIsNone(r["p_car_neu_tsh_s"])   # rushing columns are not a WR's

    def test_backs_and_qb(self):
        r = self.w4[IDS["KC"]["RB1"]]
        close(self, r["p_car_end_sh_s"], 6 / 18, "end")
        close(self, r["p_car_mid_sh_s"], 3 / 18, "middle")
        close(self, r["p_car_i5_tsh_s"], 3 / 6, "inside 5")
        close(self, r["p_car_i5_g_s"], 1.0, "inside 5 per game")
        close(self, r["p_car_neu_tsh_s"], 9 / 21, "neutral")
        close(self, r["p_tgt_beh_sh_s"], 3 / 6, "behind the line")
        # research window: 3 games this season (< 4), so the last 6 over two seasons = 4 games
        close(self, r["p_role_csh_l6"], 6 / 9, "carry share")
        close(self, r["p_role_cvol_l6"], 0.0, "volatility")
        close(self, r["p_role_rtsh_l6"], 2 / 3, "RB target share")
        close(self, r["p_role_tpo_l6"], 8 / 32, "targets per opportunity")
        close(self, r["p_role_3d_l6"], 8 / 32, "third-down touches")
        close(self, r["p_role_2m_l6"], 0.0, "two-minute touches")
        self.assertEqual(r["p_role_l6_n"], 4)
        q = self.w4[IDS["KC"]["QB"]]
        close(self, q["p_car_neu_tsh_s"], 3 / 21, "QB neutral carries")
        self.assertIsNone(q["p_tgt_deep_sh_s"])
        self.assertIsNone(q["p_role_csh_l6"])

    def test_played_without_touches_counts_zero(self):
        r = self.w4[WR2]   # played Weeks 1 and 3 (player_stats only), no pbp record
        close(self, r["p_tgt_ez_tsh_s"], 0.0, "ez share")
        self.assertEqual(r["p_tgt_ez_tsh_s_n"], 6)
        self.assertIsNone(r["p_tgt_deep_sh_s"])
        self.assertEqual(r["p_tgt_deep_sh_s_n"], 0)
        self.assertEqual(r["p_tgt_ez_g_l4_n"], 2)
        self.assertIsNone(r["p_tgt_ez_g_ps"])
        self.assertEqual(r["p_tgt_ez_g_ps_n"], 0)

    def test_first_week_sees_only_last_season(self):
        w1 = compute_rows(self.facts, self.reg, 2025, 1)
        r = w1[IDS["KC"]["WR"]]
        self.assertIsNone(r["p_tgt_deep_sh_s"])
        self.assertEqual(r["p_tgt_deep_sh_s_n"], 0)
        close(self, r["p_tgt_deep_sh_ps"], 2 / 6, "ps")
        close(self, r["p_tgt_deep_sh_l4"], 2 / 6, "l4")
        self.assertEqual(w1[IDS["KC"]["RB1"]]["p_role_l6_n"], 1)
        rookie = compute_rows(self.facts, self.reg, 2024, 18)[IDS["KC"]["WR"]]   # no earlier games at all
        self.assertIsNone(rookie["p_tgt_deep_sh_h4"])
        self.assertEqual(rookie["p_tgt_deep_sh_l4_n"], 0)

    def test_team(self):
        t = self.t4["KC"]
        close(self, t["t_neu_pass_rate_s"], 33 / 51, "neutral pass rate")
        self.assertEqual(t["t_neu_pass_rate_s_n"], 51)
        close(self, t["t_trail_sh_s"], 9 / 45, "trailing")
        close(self, t["t_i10_plays_g_s"], 4.0, "inside-10 plays")
        close(self, t["t_rb1_share_s"], 18 / 27, "top back")
        close(self, t["t_rb_tgt_sh_s"], 9 / 42, "RB targets")
        close(self, t["t_deep_sh_ps"], 3 / 12, "deep ps")
        # head coach: Coach Y coached DEN in 2024 and KC in 2025
        close(self, t["t_rb1_share_hc"], 24 / 36, "coach")
        self.assertEqual(t["t_rb1_share_hc_n"], 4)
        self.assertEqual(self.t4["DEN"]["t_rb1_share_hc_n"], 3)
        t1 = compute_rows(self.facts, self.reg, 2025, 1, "tw")
        self.assertEqual(t1["KC"]["t_rb1_share_hc_n"], 1)   # his DEN game of 2024
        self.assertEqual(t1["DEN"]["t_rb1_share_hc_n"], 0)
        self.assertIsNone(t1["DEN"]["t_rb1_share_hc"])

    def test_registry_and_audit(self):
        with RoleDir() as rd:
            reg = rd.fresh()
            self.assertEqual(FS.audit(reg, fsg_dir=rd.d), [])
        pw = [n for f in reg.by(table="pw") for n in f.names]
        tw = [n for f in reg.by(table="tw") for n in f.names]
        self.assertEqual((len(pw), len(tw)), (192, 65))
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
