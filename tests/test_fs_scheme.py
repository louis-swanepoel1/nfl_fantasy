"""Tests for the scheme, charting and play-caller facts (scripts/fs_facts_scheme.py) and features (scripts/fsg/scheme.py).

The fixture `tests/fixtures/fs_scheme/` is one game, 2025 Week 4, DEN at KC: ten play-by-play plays (P1-P10, in the
`desc` column; P7 a two-point try, P8 a no_play and P10 a postseason play must not count), their participation and
FTN rows, and a play-caller list with a games.csv for 2019. The expected counts below were counted by hand from those
rows (per play in the comments), not computed by the code under test.

A synthetic league (8 teams, 6 weeks, 2023-2026, generated here) carries a defensive play caller "Cal A" (a man-heavy
style) from T0 to T1 in 2026, league man rates that shift by season (a label change), FTN, play-by-play and PFR.

Run: python3 -m unittest tests.test_fs_scheme
"""
import ast
import datetime as dt
import random
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
sys.path.insert(0, str(HERE))
import features_store as FS  # noqa: E402
import fs_facts as FF  # noqa: E402
import fs_facts_scheme as SC  # noqa: E402

FIX = HERE / "fixtures" / "fs_scheme"
SCHEME_PY = HERE.parent / "scripts" / "fsg" / "scheme.py"
G = "2025_04_DEN_KC"
KQB, KRB, KWR, KTE, DQB, DWR = "00-0000001", "00-0000002", "00-0000004", "00-0000005", "00-0000011", "00-0000014"


def fixture_pass():
    return SC.pass_season(FIX / "pbp.csv", 2025, FIX / "participation.csv", FIX / "ftn.csv")


def by(rows, **kw):
    hit = [r for r in rows if all(r.get(k) == v for k, v in kw.items())]
    assert len(hit) == 1, (kw, hit)
    return {k: v for k, v in hit[0].items() if k not in ("game_id", "team", "opp", "pid", "week", "pulled")}


def group():
    """The scheme group module as the store loads it (`fsg_scheme`, through FS.discover) and then sys.modules, so the
    group file is never executed a second time in this process. Discovery is pointed at a folder holding only a
    link to scheme.py: another test module may already have executed a sibling group under its own name, and
    discovering the whole folder would register that group twice."""
    if "fsg_scheme" not in sys.modules:
        d = tempfile.mkdtemp()
        try:
            (Path(d) / "scheme.py").symlink_to(SCHEME_PY)
            FS.discover(path=Path(d))
        finally:
            shutil.rmtree(d, ignore_errors=True)
    return sys.modules["fsg_scheme"]


class SchemeDir:
    """A folder holding only scheme.py (other groups stay out), optionally with constants replaced."""

    def __init__(self, **const):
        self.const = const

    def __enter__(self):
        self.d = tempfile.mkdtemp()
        src = SCHEME_PY.read_text()
        for k, v in self.const.items():
            src = re.sub(rf"^{k} = .*$", f"{k} = {v!r}", src, count=1, flags=re.M)
        (Path(self.d) / "scheme.py").write_text(src)
        return self

    def __exit__(self, *a):
        shutil.rmtree(self.d, ignore_errors=True)

    def fresh(self):
        return FS.fresh_registry(self.d)


# ---------------------------------------------------------------------------------------------- the pass (fixture)
class TestPass(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = fixture_pass()

    def test_pbp_defense_allowed(self):
        # DEN's dropbacks P1 P2 P3 (sack) P5 P6 (scramble); attempts P1 P2 P5; completions P1 (12 yds, yac 2) and
        # P5 (20 yds TD, yac 5); air 10 + 22 + 15, deep P2 (22); middle P2; cp .7 + .4 + .5; EPA .5 - .6 - 1.5 + 3 + .3
        self.assertEqual(by(self.d["pbp_def"], team="DEN"),
                         dict(db=5, att=3, cmp=2, yds=32.0, yac=7.0, yac_n=2, cp=1.6, cp_n=3, cp_cmp=2, ay=47.0,
                              ay_n=3, deep=1, loc_n=3, mid=1, sack=1, scr=1, epa=1.7, epa_n=5))
        # KC's: P9, a completion behind the line (-2), middle
        self.assertEqual(by(self.d["pbp_def"], team="KC"),
                         dict(db=1, att=1, cmp=1, yds=5.0, yac=7.0, yac_n=1, cp=0.9, cp_n=1, cp_cmp=1, ay=-2.0,
                              ay_n=1, beh=1, loc_n=1, mid=1, epa=0.1, epa_n=1))

    def test_participation_defense(self):
        # labels P1 man, P2 zone, P3 man, P5 zone (P6 blank); shells c1, c3, 2-man, c4 -> single-high c1 c3;
        # rushers on dropbacks 4 5 6 4 4; box (all plays P1-P6) 6 7 8 8 6 7; DBs 5 6 5 (3 CB + FS + SS) 4 5 5
        self.assertEqual(by(self.d["part_def"], team="DEN"),
                         dict(lab=4, man=2, sh_n=4, sh1=2, c1=1, c3=1, c2man=1, c4=1, rush_n=5, rush4=3, blitz=2,
                              box_n=6, box_l=2, box_h=2, pers_n=6, nickel=4, dime=1))
        self.assertEqual(by(self.d["part_def"], team="KC"),
                         dict(lab=1, man=1, sh_n=1, sh1=1, c0=1, rush_n=1, blitz=1, box_n=1, box_l=1, pers_n=1,
                              dime=1))

    def test_participation_offence(self):
        # KC personnel P1-P6: 11, 12, 11, 21, 11, 11; dropbacks 5
        self.assertEqual(by(self.d["part_off"], team="KC"), dict(db=5, pers_n=6, p11=4, p12=1, p21=1))
        self.assertEqual(by(self.d["part_off"], team="DEN"), dict(db=1, pers_n=1, p10=1))

    def test_participation_players(self):
        pp = self.d["part_player"]
        # WR on the field P1 P2 P3 P5 P6; targets P1 (man, c1, 2.2 pts, OUT) and P5 (zone, c4, 1 + 2 + 6, POST)
        self.assertEqual(by(pp, pid=KWR), dict(rt=5, rt_man=2, rt_zone=2, rt_sh1=2, rt_sh2=2, tgt=2, tgt_man=1,
                                               pts_man=2.2, tgt_sh1=1, pts_sh1=2.2, tgt_zone=1, pts_zone=9.0,
                                               tgt_sh2=1, pts_sh2=9.0, r_n=2, r_out=1, r_deep=1, r_in=1))
        # TE on the field P1 P2 P5; target P2 (zone, c3, incomplete, GO)
        self.assertEqual(by(pp, pid=KTE), dict(rt=3, rt_man=1, rt_zone=2, rt_sh1=2, rt_sh2=1, tgt=1, tgt_zone=1,
                                               tgt_sh1=1, r_n=1, r_deep=1))
        self.assertEqual(by(pp, pid=KRB), dict(rt=2, rt_man=1, rt_zone=1, rt_sh1=1, rt_sh2=1))
        # QB: dropbacks as passer P1 P2 P3 P5 (the scramble has no passer); sack P3; 5+ rushers P2 P3
        self.assertEqual(by(pp, pid=KQB), dict(rt=5, rt_man=2, rt_zone=2, rt_sh1=2, rt_sh2=2, qdb=4, qsk=1,
                                               qdb_bl=2, qsk_bl=1, qatt_man=1, qyds_man=12.0, qatt_zone=2,
                                               qyds_zone=20.0))
        self.assertEqual(by(pp, pid=DWR), dict(rt=1, rt_man=1, rt_sh1=1, tgt=1, tgt_man=1, pts_man=1.5,
                                               tgt_sh1=1, pts_sh1=1.5, r_n=1, r_short=1))

    def test_ftn(self):
        # DEN defense: charted dropbacks with 3-11 rushers P1 P2 P3 P5 (P6 has 2); blitzers P2 P3; four P1 P5;
        # box P1-P6 6 7 8 8 6 7
        self.assertEqual(by(self.d["ftn_def"], team="DEN"), dict(db=4, blitz=2, rush4=2, box_n=6, box_l=2, box_h=2))
        # KC offence: plays P1-P6; motion P1 P4; RPO P4; no huddle P5; shotgun P1 P3 P5 P6; dropbacks 5;
        # play action P1 P5; out of pocket P3 P6
        self.assertEqual(by(self.d["ftn_off"], team="KC"), dict(plays=6, motion=2, rpo=1, nohuddle=1, shotgun=4,
                                                               db=5, pa=2, oop=2))
        self.assertEqual(by(self.d["ftn_player"], pid=KWR), dict(tgt=2, catchable=2, created=1))
        self.assertEqual(by(self.d["ftn_player"], pid=KTE), dict(tgt=1, catchable=1, contested=1, drop=1))
        self.assertEqual([r["pulled"] for r in self.d["ftn_def"]], ["2025-10-01T10:00:00", "2025-10-02T11:30:00"])

    def test_records_known(self):
        recs = SC.records(self.d)
        self.assertTrue(all(r["known"] == (2025, 99) for k in ("scheme_part_def", "scheme_part_off",
                                                               "scheme_part_player") for r in recs[k]))
        self.assertTrue(all(r["known"] == (2025, 4) for k in ("scheme_pbp_def", "scheme_oracle_def", "scheme_ftn_def",
                                                              "scheme_ftn_off", "scheme_ftn_player") for r in recs[k]))
        self.assertEqual(sorted(recs["scheme_oracle_def"][0]), sorted(["game_id", "team", "opp", "week", "season",
                                                                       "known", "lab", "man", "sh_n", "sh1"]))
        f = SC.add_records(FS.Facts(), recs, [])
        self.assertEqual(f.cls("scheme_part_def"), "season_after")
        self.assertEqual(f.cls("scheme_ftn_def"), "ftn")

    def test_callers(self):
        gh, gr = FF.Files(FIX, fetch=False).csv("games.csv")
        ch, cr = FF.Files(FIX, fetch=False).csv("callers.csv")
        recs = SC.callers_rows(ch, cr, FF.Games(gh, gr))
        got = {(r["game_id"], r["team"]): r for r in recs}
        self.assertEqual(sorted(got), [("2019_01_KC_JAX", "JAX"), ("2019_01_KC_JAX", "KC"), ("2019_02_OAK_KC", "KC"),
                                       ("2019_02_OAK_KC", "OAK")])   # the postseason and 2017 rows are out
        self.assertEqual(got[("2019_02_OAK_KC", "OAK")]["dpc"], "Paul Guenther")   # the list's LV is the game's OAK
        self.assertNotIn("dpc", got[("2019_02_OAK_KC", "KC")])                     # "NA" is unknown
        self.assertEqual(got[("2019_02_OAK_KC", "KC")]["utc"], "2019-09-14T20:25:00Z")   # 16:25 ET - 24 h
        self.assertEqual(got[("2019_01_KC_JAX", "KC")]["known"], (2019, 1))

    def test_add_from_cache_dir(self):
        d = Path(tempfile.mkdtemp())
        try:
            shutil.copy(FIX / "pbp.csv", d / "play_by_play_2025.csv")
            shutil.copy(FIX / "participation.csv", d / "pbp_participation_2025.csv")
            shutil.copy(FIX / "ftn.csv", d / "ftn_charting_2025.csv")
            shutil.copy(FIX / "games.csv", d / "games.csv")
            shutil.copy(FIX / "callers.csv", d / "all_playcallers.csv")
            f = FS.Facts()
            out = SC.add(f, [2025], cache_dir=d)
            self.assertEqual(out["absent"], {"pbp": [], "participation": [], "ftn": []})
            self.assertTrue((d / "fs_scheme" / "scheme_2025.json.gz").exists())
            self.assertEqual(len(f.rows("scheme_part_player")), 6)
            self.assertEqual(len(f.rows("callers")), 4)   # the fixture's four REG team-games of 2019
            self.assertIn("+scheme:", f.stamps[2025])
            again = SC.season_facts(2025, d)
            self.assertEqual(again["key"], SC.season_facts(2025, d, use_cache=False)["key"])
            f2 = FS.Facts()
            self.assertEqual(SC.add(f2, [2026], cache_dir=d)["absent"]["pbp"], [2026])
        finally:
            shutil.rmtree(d, ignore_errors=True)


# ---------------------------------------------------------------------------------------------- the synthetic league
TEAMS = tuple(f"T{i}" for i in range(8))
SEASONS = (2023, 2024, 2025, 2026)
WEEKS = range(1, 7)
POS = ("QB", "RB", "WR", "TE")
LEAGUE_MAN = {2023: 0.35, 2024: 0.47, 2025: 0.30, 2026: 0.38}   # the supplier's level moves between seasons
STYLE = {"Cal A": 0.22, "Cal B": -0.16, "Cal N": 0.0}


def dcaller(s, t, a_stays=False):
    if t == "T0":
        return "Cal A" if s < 2026 or a_stays else "Cal N"
    if t == "T1":
        return "Cal B" if s < 2026 or a_stays else "Cal A"
    return f"Cal {t}"


def style(name):
    return STYLE.get(name, (int(name[-1]) - 4.5) * 0.03 if name[-1].isdigit() else 0.0)


def pid(t, p):
    return f"00-{t}{p}"


def schedule():
    out = []
    for s in SEASONS:
        for w in WEEKS:
            first = dt.datetime(s, 9, 7, 17)
            sunday = first + dt.timedelta(days=(6 - first.weekday()) % 7 + 7 * (w - 1))
            rest = list(TEAMS[1:])
            k = (w - 1) % len(rest)
            order = [TEAMS[0]] + rest[k:] + rest[:k]
            for g in range(4):
                home, away = order[g], order[7 - g]
                ko = sunday - dt.timedelta(days=2, hours=17) if g == 0 else sunday   # game 0: Thursday night
                out.append((s, w, f"{s}_{w:02d}_{away}_{home}", home, away, ko))
    return out


def iso(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def league(seed=5, a_stays=False, drop=None, part_known_week=None):
    """Facts for the synthetic league. `drop(source, record) -> bool` removes records before they are added."""
    rng = random.Random(seed)
    sched, callers, pfr, players = [], [], [], []
    passes = {s: {"season": s, "pbp_def": [], "part_def": [], "part_off": [], "part_player": [], "ftn_def": [],
                  "ftn_off": [], "ftn_player": []} for s in SEASONS}
    for t in TEAMS:
        for p in POS:
            players.append({"known": (0, 0), "pid": pid(t, p), "pos": p, "team": t, "sleeper_id": pid(t, p)})
    for s, w, gid, home, away, ko in schedule():
        sched.append({"known": (s, w), "utc": iso(ko - dt.timedelta(days=5)), "game_id": gid, "season": s, "week": w,
                      "home": home, "away": away, "kickoff_utc": iso(ko)})
        P = passes[s]
        for dfn, off in ((home, away), (away, home)):
            name = dcaller(s, dfn, a_stays)
            callers.append({"known": (s, w), "utc": iso(ko - dt.timedelta(hours=24)), "season": s, "week": w,
                            "game_id": gid, "team": dfn, "dpc": name, "opc": f"Off {dfn}", "hc": f"HC {dfn}"})
            st = style(name)
            rate = min(0.95, max(0.05, LEAGUE_MAN[s] + st + rng.gauss(0, 0.04)))
            lab = 60
            sh1 = round(lab * min(0.95, max(0.05, 0.5 + st + rng.gauss(0, 0.04))))
            shells = dict(c0=sh1 // 6, c1=sh1 // 2, c2=(lab - sh1) // 3, c4=(lab - sh1) // 3, c6=(lab - sh1) // 6)
            shells["c3"] = sh1 - shells["c0"] - shells["c1"]
            shells["c2man"] = lab - sh1 - shells["c2"] - shells["c4"] - shells["c6"]
            blitz = round(40 * min(0.9, max(0.02, 0.25 + 0.6 * st + rng.gauss(0, 0.05))))
            base = {"game_id": gid, "team": dfn, "opp": off, "week": w}
            P["part_def"].append(dict(base, lab=lab, man=round(lab * rate), sh_n=lab, sh1=sh1, rush_n=40, blitz=blitz,
                                      rush4=40 - blitz - 3, box_n=60, box_l=rng.randint(10, 30),
                                      box_h=rng.randint(5, 20), pers_n=60, nickel=rng.randint(25, 45),
                                      dime=rng.randint(0, 12), **shells))
            att = 34
            P["pbp_def"].append(dict(base, db=40, att=att, cmp=rng.randint(18, 26), yds=float(rng.randint(180, 300)),
                                     yac=float(rng.randint(60, 140)), yac_n=20, cp=21.0 + rng.random() * 3,
                                     cp_n=att, cp_cmp=rng.randint(19, 25), ay=float(rng.randint(200, 320)), ay_n=att,
                                     deep=max(0, round(att * (0.11 + 0.3 * st) + rng.gauss(0, 1))),
                                     beh=rng.randint(2, 6), loc_n=att, mid=rng.randint(6, 14), sack=rng.randint(0, 5),
                                     scr=rng.randint(0, 4), int=rng.randint(0, 2), epa=rng.gauss(0, 6), epa_n=40))
            P["ftn_def"].append(dict(base, db=38, blitz=round(38 * min(0.9, max(0.02, 0.25 + 0.6 * st
                                                                              + rng.gauss(0, 0.05)))),
                                     rush4=rng.randint(15, 28), box_n=60, box_l=rng.randint(10, 30),
                                     box_h=rng.randint(5, 20), pulled=f"{s}-10-0{w}T10:00:00"))
            pfr.append({"known": (s, w), "season": s, "week": w, "game_id": gid, "team": dfn, "pid": f"D_{dfn}",
                        "def_times_blitzed": blitz})
            obase = {"game_id": gid, "team": off, "opp": dfn, "week": w}
            P["part_off"].append(dict(obase, db=40, pers_n=60, p11=rng.randint(30, 45), p12=rng.randint(5, 15),
                                      p21=rng.randint(0, 6), p13=rng.randint(0, 4), p10=rng.randint(0, 3)))
            P["ftn_off"].append(dict(obase, plays=60, db=38, pa=rng.randint(4, 12), screen=rng.randint(1, 6),
                                     oop=rng.randint(2, 8), motion=rng.randint(15, 40), rpo=rng.randint(0, 6),
                                     nohuddle=rng.randint(0, 5), shotgun=rng.randint(30, 55),
                                     pulled=f"{s}-10-0{w}T10:00:00"))
            for p in POS:
                q = dict(obase, pid=pid(off, p), rt=40 if p != "RB" else 20)
                q["rt_man"] = round(q["rt"] * rate)
                q["rt_zone"] = q["rt"] - q["rt_man"]
                q["rt_sh1"], q["rt_sh2"] = q["rt"] // 2, q["rt"] - q["rt"] // 2
                if p == "QB":
                    q.update(qdb=40, qsk=rng.randint(0, 4), qdb_bl=blitz, qsk_bl=rng.randint(0, 2),
                             qatt_man=round(34 * rate), qyds_man=round(34 * rate) * (6.5 + rng.random()),
                             qatt_zone=34 - round(34 * rate), qyds_zone=(34 - round(34 * rate)) * 7.0)
                else:
                    good = 1.0 if (off, p) == ("T2", "WR") else 0.0   # T2's WR is better against man
                    tm, tz = rng.randint(1, 4), rng.randint(2, 6)
                    q.update(tgt=tm + tz + 1, tgt_man=tm, tgt_zone=tz, pts_man=tm * (1.6 + good + rng.random()),
                             pts_zone=tz * (1.6 + rng.random()), tgt_sh1=tm, pts_sh1=tm * 1.8, tgt_sh2=tz,
                             pts_sh2=tz * 1.7, r_n=tm + tz, r_deep=rng.randint(0, tm), r_short=rng.randint(0, tz),
                             r_in=rng.randint(0, 2), r_out=rng.randint(0, 2))
                    P["ftn_player"].append(dict(obase, pid=pid(off, p), tgt=tm + tz, catchable=tm + tz - 1,
                                                contested=rng.randint(0, 2), created=rng.randint(0, 1),
                                                drop=rng.randint(0, 1)))
                P["part_player"].append(q)
    recs = {k: [] for k in SC.SOURCES}
    for s in SEASONS:
        d = passes[s]
        if s == 2026:   # not published
            d = dict(d, part_def=None, part_off=None, part_player=None)
        for k, v in SC.records(d).items():
            recs[k] += v
    if part_known_week is not None:   # a deliberately wrong lag (tests that the lag test bites)
        for k in ("scheme_part_def", "scheme_part_off", "scheme_part_player"):
            recs[k] = [dict(r, known=(r["season"], part_known_week(r))) for r in recs[k]]
    drop = drop or (lambda src, r: False)
    recs = {k: [r for r in v if not drop(k, r)] for k, v in recs.items()}
    f = FS.Facts(stamps={s: f"scheme-synth{seed}" for s in SEASONS})
    f.add("schedule", "pregame", [r for r in sched if not drop("schedule", r)])
    f.add("players", "static", players)
    FF.add(f, "pfr_def", "lag1", [r for r in pfr if not drop("pfr_def", r)])
    SC.add_records(f, recs, [r for r in callers if not drop("callers", r)])
    return f


def universe(facts, season):
    U = FS.default_universe(facts, season)
    rows = []
    by_team = {}
    for p in facts.rows("players"):
        by_team.setdefault(p["team"], []).append(p)
    for r in U["tw"]:
        for p in by_team[r["team"]]:
            rows.append(dict(r, pid=p["pid"], pos=p["pos"], sleeper_id=p["sleeper_id"], in_champ=int(r["week"] >= 2)))
    U["pw"] = rows
    return U


def compute(facts, reg, season, table="tw", groups=None, weeks=None):
    U = universe(facts, season)
    rows = sorted((r for r in U[table] if weeks is None or r["week"] in weeks),
                  key=lambda r: (r["week"], r.get("pid") or r["team"]))
    feats = [f for f in reg.by(table=table) if groups is None or f.group in groups]
    cols = FS.compute(facts, feats, rows, table)
    key = (lambda r: (r["week"], r["pid"])) if table == "pw" else (lambda r: (r["week"], r["team"]))
    return {key(r): {n: cols[n][i] for n in cols} for i, r in enumerate(rows)}, rows


class Synth(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.facts = league()
        cls.sd = SchemeDir().__enter__()
        cls.reg = cls.sd.fresh()

    @classmethod
    def tearDownClass(cls):
        cls.sd.__exit__()


class TestCallers(Synth):
    def test_caller_who_moves_carries_his_rates(self):
        """Cal A moves from T0 to T1 in 2026: T1's caller columns are his, equal to what T0 would have had he
        stayed, and the prior follows him (T1's own last season was the other way)."""
        tw, _ = compute(self.facts, self.reg, 2026, weeks=[1, 3])
        stay, _ = compute(league(a_stays=True), self.reg, 2026, weeks=[1, 3])
        for w in (1, 3):
            moved, kept = tw[(w, "T1")], stay[(w, "T0")]
            for c in ("d_dpc_id", "d_dpc_man", "d_dpc_sh1", "d_dpc_blitz", "d_dpc_man_n", "d_dpc_career_g",
                      "d_dpc_cov_c1"):
                self.assertEqual(moved[c], kept[c], (w, c))
            self.assertEqual(moved["d_dpc_id"], SC_cid("Cal A"))
            self.assertGreater(moved["d_dpc_man"], 0.3)
        m = tw[(1, "T1")]
        self.assertEqual((m["d_dpc_moved"], m["d_dpc_new"], m["d_dpc_games"], m["d_dpc_same_ps"]), (1, 1, 0, 0))
        self.assertEqual(m["d_dpc_career_g"], 18)
        self.assertEqual(tw[(3, "T1")]["d_dpc_games"], 2)
        self.assertLess(m["d_man_ps"], 0)            # T1 under Cal B
        self.assertGreater(m["d_man_prior"], 0.3)     # follows Cal A
        self.assertEqual(m["d_man_src"], 3)
        n = tw[(1, "T0")]                             # a first-time caller: no career; last season under another
        self.assertIsNone(n["d_dpc_man"])
        self.assertEqual((n["d_dpc_new"], n["d_dpc_moved"], n["d_dpc_career_g"]), (1, 0, 0))
        self.assertEqual(n["d_man_src"], 5)
        s = tw[(1, "T4")]                             # the same caller as last season
        self.assertEqual((s["d_dpc_same_ps"], s["d_dpc_new"], s["d_man_src"]), (1, 0, 2))
        self.assertEqual(s["d_dpc_games"], 18)

    def test_fallback_to_last_games_caller(self):
        f = league(drop=lambda src, r: src == "callers" and (r["season"], r["week"], r["team"]) == (2026, 4, "T1"))
        tw, _ = compute(f, self.reg, 2026, weeks=[4])
        self.assertEqual(tw[(4, "T1")]["d_dpc_id"], SC_cid("Cal A"))


def SC_cid(name):
    import zlib
    return zlib.crc32(name.encode()) % 1_000_000


class TestLeagueRelative(Synth):
    def test_season_label_shift_cancels(self):
        """The same team rates on two league levels give the same z (and shells the same deviation)."""
        recs = []
        for s, shift in ((2024, 0.0), (2025, 0.2)):
            for i, t in enumerate(("A", "B", "C", "D")):
                recs.append({"known": (s, 99), "season": s, "week": 1, "game_id": f"{s}_{t}", "team": t, "opp": "X",
                             "lab": 100, "man": round(100 * (0.2 + 0.1 * i + shift)), "sh_n": 100,
                             "sh1": 40 + 5 * i + round(100 * shift), "c1": 10 + i + round(100 * shift)})
        f = FS.Facts()
        f.add("scheme_part_def", "season_after", recs)
        g = self.sd_module()
        v26, v25 = FS.AsOf(f, 2026, 1), FS.AsOf(f, 2025, 1)
        a, b = g.part_season(v26, 2025), g.part_season(v25, 2024)
        for t in ("A", "B", "C", "D"):
            self.assertAlmostEqual(g._z(a["team"][t], "man", "lab", a), g._z(b["team"][t], "man", "lab", b))
            self.assertAlmostEqual(g._dev(a["team"][t], "c1", "sh_n", a), g._dev(b["team"][t], "c1", "sh_n", b))
        self.assertIsNone(g.part_season(v25, 2025))   # a season is never read in its own weeks

    def sd_module(self):
        return group()

    def test_receiver_split_against_each_seasons_type_means(self):
        """A receiver who scores exactly the league's per-type means, on two seasons whose man means differ, has
        a split of 0; one who beats the man mean has a positive man split, shrunk by 30 targets."""
        g = self.sd_module()
        recs = []
        for s, lm, lz in ((2024, 1.5, 2.0), (2025, 2.5, 1.8)):
            recs.append({"known": (s, 99), "season": s, "week": 1, "game_id": f"{s}_g", "team": "A", "opp": "B",
                         "pid": "league", "tgt_man": 10 ** 6, "pts_man": 10 ** 6 * lm, "tgt_zone": 10 ** 6,
                         "pts_zone": 10 ** 6 * lz})
            recs.append({"known": (s, 99), "season": s, "week": 1, "game_id": f"{s}_g", "team": "A", "opp": "B",
                         "pid": "avg", "tgt_man": 10, "pts_man": 10 * lm, "tgt_zone": 20, "pts_zone": 20 * lz})
            recs.append({"known": (s, 99), "season": s, "week": 1, "game_id": f"{s}_g", "team": "A", "opp": "B",
                         "pid": "manx", "tgt_man": 10, "pts_man": 10 * (lm + 1.0), "tgt_zone": 10,
                         "pts_zone": 10 * lz})
        f = FS.Facts()
        f.add("scheme_part_player", "season_after", recs)
        v = FS.AsOf(f, 2026, 1)
        a, b, na, nb = g._split(v.records("scheme_part_player", "pid", "avg"), v, "man", "zone", 30.0)
        self.assertAlmostEqual(a, 0.0, places=4)   # league sums include him: tiny, not exactly 0
        self.assertAlmostEqual(b, 0.0, places=4)
        a, b, na, nb = g._split(v.records("scheme_part_player", "pid", "manx"), v, "man", "zone", 30.0)
        self.assertGreater(a, 0.15)
        self.assertLess(b, 0)
        self.assertEqual((na, nb), (20, 20))
        self.assertEqual(g._split([], v, "man", "zone", 30.0), (0.0, 0.0, 0, 0))   # a rookie: 0, n = 0

    def test_ftn_and_pbp_rates_against_the_league_to_date(self):
        tw, rows = compute(self.facts, self.reg, 2025, weeks=[4])
        for c in ("d_ftn_blitz_s", "d_ftn_rush4_ps", "t_ftn_pa_s", "d_pt_blitz_ps", "t_pers_11_ps"):
            vals = [r[c] for r in tw.values()]
            self.assertTrue(all(v is not None for v in vals), c)
            self.assertLess(abs(sum(vals) / len(vals)), 0.02, c)   # deviations from the league average out
        z = [r["d_man_ps"] for r in tw.values()]
        self.assertLess(abs(sum(z) / len(z)), 0.2)


class TestFeatures(Synth):
    def test_prior_estimate_best_and_src(self):
        tw, _ = compute(self.facts, self.reg, 2026)
        wk1 = [r for (w, _), r in tw.items() if w == 1]
        self.assertTrue(all(r["d_man_est"] is None and r["d_man_prior"] is not None for r in wk1))
        self.assertTrue(all(r["d_man_best"] == r["d_man_prior"] and r["d_man_src"] in (2, 3, 5) for r in wk1))
        later = [r for (w, _), r in tw.items() if w >= 2]
        self.assertTrue(all(r["d_man_est"] is not None and r["d_sh1_est"] is not None for r in later))
        self.assertFalse(any(r["d_man_src"] == 0 for r in tw.values()))
        # the man-heavy caller's defense reads man-heavy in the estimate too
        self.assertGreater(tw[(4, "T1")]["d_man_est"], 0.3)

    def test_sh1_best_is_the_prior(self):
        """Decision 7b: the single-high estimate is stored but never "best"."""
        tw, _ = compute(self.facts, self.reg, 2026)
        later = [r for (w, _), r in tw.items() if w >= 2]
        self.assertTrue(any(r["d_sh1_est"] != r["d_sh1_prior"] for r in later))
        self.assertTrue(all(r["d_sh1_best"] == r["d_sh1_prior"] for r in tw.values()))

    def test_man_best_follows_the_walk_forward(self):
        """Decision 7b: d_man_best is the estimate only when est_wins says so on the earlier seasons; else the
        prior (and d_man_src its source). Both branches, forced through the loaded group module."""
        g = group()
        dfn = ["scheme_def"]
        for wins in (True, False):
            with mock.patch.object(g, "est_wins", lambda wf, wins=wins: wins):
                tw, _ = compute(self.facts, FS.REGISTRY, 2026, groups=dfn, weeks=[1, 3])
            for (w, t), r in tw.items():
                use = wins and w >= 2
                self.assertEqual(r["d_man_best"], r["d_man_est"] if use else r["d_man_prior"], (wins, w, t))
                self.assertEqual(r["d_man_src"] == 1, use, (wins, w, t))
        # unforced: whatever the synthetic league's walk-forward decides is what the rows carry
        wins = g.est_wins(g.walk_forward(FS.AsOf(self.facts, 2026, 3), 2026, "man"))
        tw, _ = compute(self.facts, FS.REGISTRY, 2026, groups=dfn, weeks=[3])
        self.assertTrue(all(r["d_man_best"] == (r["d_man_est"] if wins else r["d_man_prior"]) for r in tw.values()))

    def test_est_wins_rule(self):
        g = group()
        self.assertFalse(g.est_wins({}))
        a = {"n": 10, "sse_est": 4.0, "sse_prior": 5.0, "sst": 9.0}
        b = {"n": 30, "sse_est": 9.0, "sse_prior": 7.0, "sst": 20.0}
        self.assertTrue(g.est_wins({2024: a}))
        self.assertFalse(g.est_wins({2024: a, 2025: b}))   # pooled, not season by season

    def test_walk_forward_never_reads_the_rows_season(self):
        """The man decision for 2026 uses seasons before 2026 only: removing every 2026 record changes nothing,
        and each season's estimate is fitted on the seasons before it (2023 has no earlier season: no entry)."""
        g = group()
        wf = g.walk_forward(FS.AsOf(self.facts, 2026, 3), 2026, "man")
        self.assertTrue(wf)
        self.assertTrue(set(wf) <= {2024, 2025}, wf)
        cut = league(drop=lambda src, r: r.get("season") == 2026)
        self.assertEqual(g.walk_forward(FS.AsOf(cut, 2026, 3), 2026, "man"), wf)
        self.assertEqual(set(g.walk_forward(FS.AsOf(self.facts, 2025, 3), 2025, "man")), set(wf) - {2025})

    def test_pfr_missing_newest_week(self):
        """Live, PFR's newest week can be missing: its dropbacks must not count (team or league), so the PFR input
        equals the one computed as if that week's play-by-play were missing too."""
        g = group()
        wk3 = lambda src, r: (r.get("season"), r.get("week")) == (2026, 3)   # noqa: E731
        no_pfr = league(drop=lambda src, r: src == "pfr_def" and wk3(src, r))
        neither = league(drop=lambda src, r: src in ("pfr_def", "scheme_pbp_def") and wk3(src, r))
        i = 1 + len(g.PBP_RATES)
        for t in ("T1", "T5"):
            a = g.est_inputs(FS.AsOf(no_pfr, 2026, 4), 2026, 4, t, None, None, "man", False)[0][i]
            b = g.est_inputs(FS.AsOf(neither, 2026, 4), 2026, 4, t, None, None, "man", False)[0][i]
            self.assertNotEqual(a, 0.0)
            self.assertAlmostEqual(a, b, places=12)
            self.assertAlmostEqual(g.pfr_blitz_dev(FS.AsOf(no_pfr, 2026, 4), t, 2026, 4), a, places=12)

    def test_receivers_and_qb(self):
        pw, _ = compute(self.facts, self.reg, 2026, table="pw", weeks=[2])
        wr = pw[(2, pid("T2", "WR"))]
        self.assertGreater(wr["p_ppt_man_d"], 0.1)          # T2's WR beats the man mean
        self.assertGreater(wr["p_ppt_man_d"], wr["p_ppt_zone_d"])
        self.assertGreater(wr["p_cov_n_man"], 0)
        for c in ("p_rsh_ps", "p_tprr_c", "p_route_deep_c", "p_ftn_catchable_s", "p_ftn_drop_ps", "p_tps_man_d"):
            self.assertIsNotNone(wr[c], c)
        qb = pw[(2, pid("T2", "QB"))]
        self.assertIsNotNone(qb["p_qbcov_ypa_man_d"])
        self.assertIsNone(qb["p_ppt_man_d"])                # not applicable: null
        self.assertIsNone(wr["p_qbcov_ypa_man_d"])

    def test_oracle_only_in_oracle_group(self):
        for f in self.reg.features:
            if f.group == "scheme_oracle":
                self.assertFalse(f.usable)
                self.assertTrue(all(n.startswith("d_oo_") for n in f.names))
            else:
                self.assertTrue(f.usable)
                self.assertNotIn("scheme_oracle_def", f.sources)

    def test_ols(self):
        g = group()
        X = [[1.0, 2.0], [2.0, 1.0], [3.0, 5.0], [0.5, -1.0]]
        f = g.ols(X, [2 * a - 3 * b for a, b in X])
        self.assertAlmostEqual(f.beta[0], 2.0)
        self.assertAlmostEqual(f.beta[1], -3.0)
        f = g.ols(X, [1 + 2 * a - 3 * b for a, b in X], ridge=1e-9, intercept=True)
        self.assertAlmostEqual(f([1.0, 1.0]), 0.0, places=5)
        self.assertIsNone(g.ols([[1.0, 2.0], [2.0, 4.0]], [1.0, 2.0]))   # singular


class TestNames(unittest.TestCase):
    def test_registry_audit_and_prefixes(self):
        with SchemeDir() as sd:
            reg = sd.fresh()
            self.assertEqual(FS.audit(reg, fsg_dir=sd.d), [])
        prefixes = ast.literal_eval(re.search(r"^PREFIXES = (\(.*?\))$", SCHEME_PY.read_text(), re.M | re.S).group(1))
        names = [n for f in reg.features for n in f.names] + list(reg.inter)
        self.assertEqual([n for n in names if not n.startswith(prefixes)], [])
        self.assertEqual(set(reg.groups()), {"scheme_def", "scheme_off", "scheme_player", "scheme_oracle"})
        self.assertEqual(len(names), len(set(names)))

    def test_no_clash_with_other_groups_in_this_tree(self):
        """Every group module in scripts/fsg registers together (a clash raises), and none of the others uses
        one of this group's prefixes."""
        reg = FS.fresh_registry()
        with SchemeDir() as sd:
            mine = {n for f in sd.fresh().features for n in f.names}
        prefixes = ast.literal_eval(re.search(r"^PREFIXES = (\(.*?\))$", SCHEME_PY.read_text(), re.M | re.S).group(1))
        others = [n for f in reg.features if not f.group.startswith("scheme_") for n in f.names]
        self.assertEqual(mine & set(others), set())
        self.assertEqual([n for n in others if n.startswith(prefixes)], [])


# ---------------------------------------------------------------------------------------------- T4 and the store
def _ftn(src):
    return src.startswith("scheme_ftn")


class TestLag(Synth):
    FTN_COLS = ("d_ftn_", "t_ftn_", "p_ftn_", "d_man_est", "d_sh1_est", "d_man_best", "d_sh1_best")

    def test_thursday_row_does_not_see_last_weeks_ftn(self):
        cut = league(drop=lambda src, r: _ftn(src) and (r["season"], r["week"]) == (2026, 3))
        for table in ("tw", "pw"):
            full, rows = compute(self.facts, self.reg, 2026, table, weeks=[4])
            less, _ = compute(cut, self.reg, 2026, table, weeks=[4])
            thu = {k for k, r in zip(full, rows) if r["kickoff_utc"].endswith("T00:00:00Z")}
            self.assertTrue(thu)
            for k in full:
                if k in thu:
                    self.assertEqual(full[k], less[k], (table, k))
            # positive control: Sunday rows do see week 3's FTN
            changed = {c for k in full if k not in thu for c in full[k] if full[k][c] != less[k][c]}
            self.assertTrue(any(c.startswith(("d_ftn_blitz_s", "t_ftn_pa_s", "p_ftn_catchable_s")) for c in changed),
                            (table, sorted(changed)[:5]))

    def test_short_week_rule(self):
        g = group()
        thursday = next(r for r in self.facts.rows("schedule") if (r["season"], r["week"]) == (2026, 4)
                        and r["kickoff_utc"].endswith("T00:00:00Z"))
        sunday = next(r for r in self.facts.rows("schedule") if (r["season"], r["week"]) == (2026, 4)
                      and r["kickoff_utc"].endswith("T17:00:00Z"))
        v = FS.AsOf(self.facts, 2026, 4, thursday["kickoff_utc"])
        self.assertTrue(g.short_week(v, thursday["game_id"], 2026, 4))
        v2 = FS.AsOf(self.facts, 2026, 4, sunday["kickoff_utc"])
        self.assertFalse(g.short_week(v2, sunday["game_id"], 2026, 4))

    def test_measured_this_season_never_served(self):
        """Participation is known after its season: removing a season's participation leaves every usable column
        of that season's rows unchanged (the oracle group aside), and no row is ever d_man_src 0."""
        cut = league(drop=lambda src, r: src.startswith("scheme_part") and r["season"] == 2025)
        usable = [g for g in self.reg.groups() if g != "scheme_oracle"]
        for table in ("tw", "pw"):
            full, _ = compute(self.facts, self.reg, 2025, table, usable)
            less, _ = compute(cut, self.reg, 2025, table, usable)
            self.assertEqual(full, less, table)
        nxt_full, _ = compute(self.facts, self.reg, 2026, "tw", usable, weeks=[1])
        nxt_less, _ = compute(cut, self.reg, 2026, "tw", usable, weeks=[1])
        self.assertNotEqual(nxt_full, nxt_less)   # positive control: the next season reads it
        g = group()
        for s in SEASONS:
            for w in WEEKS:
                v = FS.AsOf(self.facts, s, w, f"{s}-12-31T00:00:00Z")
                self.assertEqual([t for t in TEAMS if g.measured_this_season(v, t)], [], (s, w))

    def test_t1_t2_store_checkers(self):
        with SchemeDir() as sd:
            for s in (2025, 2026):
                t1 = FS.truncation_check(self.facts, seasons=[s], fresh=sd.fresh, universe_fn=universe)
                t2 = FS.poison_check(self.facts, seasons=[s], fresh=sd.fresh, universe_fn=universe)
                self.assertEqual((t1, t2), ({}, {}), s)


class TestStore(Synth):
    def test_oracle_refused_in_a_matrix(self):
        root = tempfile.mkdtemp()
        try:
            FS.build(self.facts, [2025, 2026], registry=self.reg, universe_fn=universe, root=root)
            man = FS.load_manifest(root)["features"]
            oo = [n for n in man if n.startswith("d_oo_")]
            self.assertEqual(len(oo), 7)
            self.assertTrue(all(man[n]["usable"] is False for n in oo))
            self.assertTrue(all(man[n]["usable"] for n in man if not n.startswith("d_oo_")))
            for c in ("o_oo_man_s", "o_oo_man_h4"):
                with self.assertRaisesRegex(ValueError, "unusable"):
                    FS.matrix("WR", [2026], ["o_man_best", c], root=root)
            m = FS.matrix("WR", [2026], ["o_man_best", "x_cov_edge", "p_ppt_man_d", "t_ftn_pa_s"], root=root)
            self.assertEqual(len(m["X"]["x_cov_edge"]), len(m["ids"]["pid"]))
            self.assertTrue(any(v is not None for v in m["X"]["x_cov_edge"]))
            self.assertEqual(FS.validate(root, self.reg), [])
        finally:
            shutil.rmtree(root, ignore_errors=True)


class TestBreaks(unittest.TestCase):
    def test_a_wrong_participation_lag_is_caught(self):
        """If participation were known the week after each game (the publication-lag rule broken), a season's own
        rows would change when that season's participation is removed: the test above would fail."""
        bad = league(part_known_week=lambda r: r["week"])
        cut = league(part_known_week=lambda r: r["week"],
                     drop=lambda src, r: src.startswith("scheme_part") and r["season"] == 2025)
        with SchemeDir() as sd:
            reg = sd.fresh()
            usable = [g for g in reg.groups() if g != "scheme_oracle"]
            a, _ = compute(bad, reg, 2025, "tw", usable, weeks=[5])
            b, _ = compute(cut, reg, 2025, "tw", usable, weeks=[5])
        self.assertNotEqual(a, b)


if __name__ == "__main__":
    unittest.main()
