"""Tests for job 6: scripts/fsg/team.py (groups team, team_def), scripts/fsg/game.py (game, game_team) and
scripts/fs_facts_game.py (def_game, proe_team, qbr facts).

  - a hand-made league (KC and DEN, 2025 Weeks 1-3 played, the row is Week 4) with every input written out and
    the expected value of one metric of each family computed by hand in the comments;
  - the wrapped research modules give their own numbers (def_rates.DefRates, def_absences.Absences);
  - champion parity: t_g_implied, t_g_spread, g_total - 44, t_g_short_rest equal matrix.week_rows' implied,
    spread, total, short_rest for every team of 2025 Week 5 (tests/fixtures/fs_team);
  - as-played weather and a retractable roof's state never reach the row's own game;
  - T1 (truncation) and T2 (poison) through the store's checkers on a random synthetic league (4 teams, 2 seasons,
    6 weeks, a Thursday game every week) with every source the groups read;
  - names: inside each module's PREFIXES, none registered by another group.

Run: python3 -m unittest tests.test_fs_team
"""
import ast
import datetime as dt
import json
import random
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
sys.path.insert(0, str(HERE))
import def_absences as DA  # noqa: E402
import def_rates as DR  # noqa: E402
import features_store as FS  # noqa: E402
import fs_facts as FF  # noqa: E402
import fs_facts_game as FG  # noqa: E402

FSG = HERE.parent / "scripts" / "fsg"
FIX = HERE / "fixtures" / "fs_team"
MODULES = ("team.py", "game.py")
GROUPS = ("team", "team_def", "game", "game_team")


def _iso(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


class TeamDir:
    """A folder holding only this job's two group modules, for fresh registries."""

    def __enter__(self):
        self.d = tempfile.mkdtemp()
        for m in MODULES:
            shutil.copy(FSG / m, Path(self.d) / m)
        return self

    def __exit__(self, *a):
        shutil.rmtree(self.d, ignore_errors=True)

    def fresh(self):
        return FS.fresh_registry(self.d)


def registry():
    with TeamDir() as td:
        return td.fresh()


def compute(facts, reg, season, week, table):
    U = FS.default_universe(facts, season)
    rows = [r for r in U[table] if r["week"] == week]
    cols = FS.compute(facts, reg.by(table=table), rows, table)
    key = (lambda r: r["team"]) if table == "tw" else (lambda r: r["game_id"])
    return {key(r): {n: cols[n][i] for n in cols} for i, r in enumerate(rows)}


# ---------------------------------------------------------------------------------------------- the hand league
KO = {w: dt.datetime(2025, 9, 7, 17, 0) + dt.timedelta(weeks=w - 1) for w in range(1, 5)}   # 13:00 EDT Sundays
HOME = {1: "KC", 2: "DEN", 3: "KC", 4: "KC"}
REF = {1: "Ref A", 2: "Ref B", 3: "Ref A", 4: "Ref A"}
TS = {  # attempts, sacks_suffered, carries, targets, passing_yards, rushing_yards, penalties, penalty_yards
    ("KC", 1): (30, 2, 20, 30, 250, 100, 5, 40), ("KC", 2): (40, 4, 16, 40, 300, 60, 7, 60),
    ("KC", 3): (20, 0, 30, 20, 150, 140, 4, 30),
    ("DEN", 1): (25, 1, 24, 25, 200, 90, 6, 50), ("DEN", 2): (30, 3, 27, 30, 220, 110, 3, 20),
    ("DEN", 3): (35, 2, 23, 35, 260, 80, 8, 70)}
SCORE = {1: (24, 20), 2: (17, 27), 3: (30, 10)}            # (KC, DEN)
WEATHER = {1: (80, 5), 2: (70, 10), 3: (60, 15)}           # as played (temp F, wind mph)
PLAYERS = {"KC": {"QB": "00-0000001", "RB": "00-0000002", "WR": "00-0000003", "TE": "00-0000004"},
           "DEN": {"QB": "00-0000011", "RB": "00-0000012", "WR": "00-0000013", "TE": "00-0000014"}}
# per game: {position: (targets, carries, ppr)}
PS = {("KC", 1): {"QB": (0, 3, 20.0), "RB": (5, 15, 15.0), "WR": (15, 0, 18.0), "TE": (10, 0, 9.0)},
      ("KC", 2): {"QB": (0, 2, 12.0), "RB": (8, 12, 10.0), "WR": (20, 0, 22.0), "TE": (12, 0, 8.0)},
      ("KC", 3): {"QB": (0, 5, 25.0), "RB": (2, 22, 21.0), "WR": (12, 0, 14.0), "TE": (6, 0, 6.0)},
      ("DEN", 1): {"QB": (0, 4, 15.0), "RB": (6, 18, 12.0), "WR": (12, 0, 10.0), "TE": (7, 0, 5.0)},
      ("DEN", 2): {"QB": (0, 6, 22.0), "RB": (5, 20, 14.0), "WR": (16, 0, 20.0), "TE": (9, 0, 7.0)},
      ("DEN", 3): {"QB": (0, 3, 9.0), "RB": (7, 16, 8.0), "WR": (18, 0, 12.0), "TE": (10, 0, 4.0)}}
OL = {1: {"L1": 60, "L2": 60, "L3": 60, "L4": 60, "L5": 60}, 2: {"L1": 60, "L2": 60, "L3": 60, "L4": 60, "L6": 60},
      3: {"L1": 50, "L2": 50, "L3": 50, "L4": 50, "L5": 30, "L6": 20}}
DEFS = {  # DEN defenders: (position, defense_pct); pressures by week from PFR
    "D1": ("DE", 0.8), "D2": ("LB", 0.9), "D3": ("CB", 1.0)}
NAME = {"L1": "Able", "L2": "Baker", "L3": "Cole", "L4": "Dunn", "L5": "Ellis", "L6": "Ford", "D1": "Ames",
        "D2": "Bell", "D3": "Cruz"}   # names differ by letters (sources.norm_name drops digits)
PRS = {1: {"D1": 2, "D2": 1, "D3": 0}, 2: {"D1": 2, "D2": 1, "D3": 1}, 3: {"D1": 2, "D2": 1, "D3": 0}}


def gid(w):
    away = "DEN" if HOME[w] == "KC" else "KC"
    return f"2025_{w:02d}_{away}_{HOME[w]}"


def hand_facts(own_weather=None, own_roof="outdoors", week4_report=True):
    """The hand league. `own_weather`: (temp, wind) written into Week 4's result (a result the row's own game must
    never read); `own_roof`: Week 4's roof field."""
    f = FS.Facts(stamps={2025: "hand"})
    sched, res, ts, ps, snaps, pp, prr, pdef, inj, dg, proe, qbr, pbp = ([] for _ in range(13))
    for w in range(1, 5):
        g, h = gid(w), HOME[w]
        a = "DEN" if h == "KC" else "KC"
        sched.append({"known": (2025, w), "utc": _iso(KO[w] - dt.timedelta(minutes=90)), "game_id": g,
                      "season": 2025, "week": w, "home": h, "away": a, "kickoff_utc": _iso(KO[w]),
                      "spread": 3.5 if w == 4 else 1.0, "total": 47.5 if w == 4 else 44.0,
                      "home_moneyline": -170, "away_moneyline": 150, "home_rest": 7, "away_rest": 4 if w == 4 else 7,
                      "location": "Home", "div_game": 1, "roof": own_roof if w == 4 else "outdoors",
                      "surface": "grass" if h == "KC" else "fieldturf", "stadium_id": f"{h}00",
                      "referee": REF[w]})
        if w == 4:
            if own_weather:
                res.append({"known": (2025, 4), "game_id": g, "season": 2025, "week": 4, "home": h, "away": a,
                            "home_score": 3, "away_score": 50, "temp": own_weather[0], "wind": own_weather[1]})
            continue
        kc, den = SCORE[w]
        res.append({"known": (2025, w), "game_id": g, "season": 2025, "week": w, "home": h, "away": a,
                    "home_score": kc if h == "KC" else den, "away_score": den if h == "KC" else kc,
                    "temp": WEATHER[w][0], "wind": WEATHER[w][1]})
        for t, o in (("KC", "DEN"), ("DEN", "KC")):
            at, sk, car, tg, py, ry, pen, peny = TS[(t, w)]
            ts.append({"known": (2025, w), "team": t, "opp": o, "game_id": g, "season": 2025, "week": w,
                       "attempts": at, "sacks_suffered": sk, "carries": car, "targets": tg, "passing_yards": py,
                       "rushing_yards": ry, "penalties": pen, "penalty_yards": peny, "passing_epa": 5.0,
                       "rushing_epa": -1.0})
            for pos, (tgt, c, ppr) in PS[(t, w)].items():
                ps.append({"known": (2025, w), "pid": PLAYERS[t][pos], "team": t, "opp": o, "game_id": g,
                           "season": 2025, "week": w, "position": pos, "targets": tgt, "carries": c,
                           "fantasy_points_ppr": ppr})
            pbp.append({"known": (2025, w), "team": t, "opp": o, "game_id": g, "season": 2025, "week": w,
                        "tgt": 20, "tgt_deep": 2 * w if t == "KC" else 1, "tgt_short": 10, "tgt_ay": 150,
                        "tgt_ay_n": 18, "tgt_loc_n": 18, "tgt_left": 6})
            dg.append({"known": (2025, w), "team": o, "off": t, "game_id": g, "season": 2025, "week": w,
                       **{"dr_" + k: float((i * 7 + w * 3 + (t == "KC")) % 11 + 1) for i, k in enumerate(FG.DR_FIELDS)}})
        for name, sn in OL[w].items():
            snaps.append({"known": (2025, w), "team": "KC", "opp": "DEN", "game_id": g, "season": 2025, "week": w,
                          "player": f"Line {NAME[name]}", "pfr_id": f"KC{name}", "position": "T" if name < "L3" else "G",
                          "offense_snaps": sn, "defense_snaps": 0,
                          **({"pid": "00-0000101"} if (name, w) == ("L1", 2) else {})})   # a gsis id in one game only
        for d, (pos, pct) in DEFS.items():
            snaps.append({"known": (2025, w), "team": "DEN", "opp": "KC", "game_id": g, "season": 2025, "week": w,
                          "player": f"Def {NAME[d]}", "pfr_id": f"DEN{d}", "position": pos, "offense_snaps": 0,
                          "defense_snaps": int(pct * 60), "defense_pct": pct})
            pdef.append({"known": (2025, w), "team": "DEN", "opp": "KC", "game_id": g, "season": 2025, "week": w,
                         "name": f"Def {NAME[d]}", "pfr_id": f"DEN{d}", "def_pressures": PRS[w][d], "def_sacks": 0,
                         "def_times_hitqb": 0, "def_times_hurried": 0, "def_ints": 0})
        if w != 2:   # KC's Week 2 PFR is not published (a lagged source)
            pp.append({"known": (2025, w), "team": "KC", "game_id": g, "season": 2025, "week": w,
                       "times_pressured": {1: 8, 3: 5}[w], "times_hit": 1, "times_hurried": 2})
            if w == 1:   # a second passer that game
                pp.append({"known": (2025, w), "team": "KC", "game_id": g, "season": 2025, "week": w,
                           "times_pressured": 2, "times_hit": 0, "times_hurried": 1})
            prr.append({"known": (2025, w), "team": "KC", "game_id": g, "season": 2025, "week": w,
                        "carries": {1: 15, 3: 10}[w], "rushing_yards_before_contact": {1: 30, 3: 10}[w]})
        if w in (1, 2):   # KC's Week 3 neutral pass rate is missing
            proe.append({"known": (2025, w), "team": "KC", "game_id": g, "season": 2025, "week": w,
                         "proe_sum": {1: 50.0, 2: -30.0}[w], "proe_n": {1: 25, 2: 30}[w]})
            qbr.append({"known": (2025, w), "team": "KC", "opp": "DEN", "game_id": g, "season": 2025, "week": w,
                        "qbr_total": {1: 60.0, 2: 80.0}[w], "qb_plays": {1: 40, 2: 20}[w], "epa_total": 4.0,
                        "epa_pass": 3.0})
    if week4_report:
        ko4 = KO[4]
        for pid, name, pos, team, st, utc in (
                ("", "Line Baker", "T", "KC", "Out", ko4 - dt.timedelta(hours=24)),
                ("", "Line Ellis", "G", "KC", "Questionable", ko4 - dt.timedelta(hours=24)),
                ("", "Line Cole", "G", "KC", "Out", ko4 + dt.timedelta(hours=2)),     # after kickoff: unseen
                ("", "Def Ames", "DE", "DEN", "Out", ko4 - dt.timedelta(hours=24))):
            inj.append({"known": (2025, 4), "utc": _iso(utc), "season": 2025, "week": 4, "team": team,
                        "full_name": name, "position": pos, "status": st, "game_id": gid(4)})
    FF.add(f, "schedule", "pregame", sched)
    FF.add(f, "fixtures", "static", [{"known": (2025, 1), "utc": "2025-05-15T00:00:00Z", "season": 2025,
                                      "week": r["week"], "game_id": r["game_id"], "home": r["home"],
                                      "away": r["away"]} for r in sched])
    for src, cls, rows in (("results", "game", res), ("team_stats", "game", ts), ("player_stats", "game", ps),
                           ("snaps", "game", snaps), ("pfr_pass", "lag1", pp), ("pfr_rush", "lag1", prr),
                           ("pfr_def", "lag1", pdef), ("injuries", "report", inj), ("def_game", "game", dg),
                           ("proe_team", "game", proe), ("qbr", "game", qbr), ("pbp_team", "game", pbp)):
        FF.add(f, src, cls, rows)
    return f


class TestHandValues(unittest.TestCase):
    """One hand-computed value (at least) for each family; the row is Week 4 (KC at home to DEN)."""

    @classmethod
    def setUpClass(cls):
        cls.reg = registry()
        cls.facts = hand_facts()
        cls.tw = compute(cls.facts, cls.reg, 2025, 4, "tw")
        cls.gm = compute(cls.facts, cls.reg, 2025, 4, "gm")[gid(4)]
        cls.kc, cls.den = cls.tw["KC"], cls.tw["DEN"]

    def test_volume_and_pace(self):
        # KC plays: 30+2+20 = 52, 40+4+16 = 60, 20+0+30 = 50 -> 162 / 3 = 54; dropbacks 32+44+20 = 96
        self.assertAlmostEqual(self.kc["t_vol_plays_g_s"], 54.0)
        self.assertAlmostEqual(self.kc["t_vol_pass_rate_s"], 96 / 162, places=4)
        self.assertAlmostEqual(self.kc["t_vol_pass_rate_l1"], 0.4)                  # 20 / 50
        self.assertAlmostEqual(self.kc["t_vol_pts_g_s"], (24 + 17 + 30) / 3, places=3)
        self.assertEqual(self.kc["t_vol_n_s"], 3)
        self.assertIsNone(self.kc["t_vol_plays_g_ps"])                              # no 2024 game
        # both teams' plays: (52+50) + (60+60) + (50+60) = 332 over 3 games
        self.assertAlmostEqual(self.kc["t_pace_plays_both_g_s"], 332 / 3, places=2)   # stored to 5 digits

    def test_proe_skips_a_game_without_its_record(self):
        # Weeks 1-2: (50 - 30) / (25 + 30) = 0.3636..; Week 3, the newest game, has no record and the source none of
        # a later game: not yet published (decision 1), so l1 is the last game it published, Week 2: -30 / 30
        self.assertAlmostEqual(self.kc["t_proe_s"], 20 / 55, places=4)
        self.assertEqual(self.kc["t_proe_n_s"], 55)
        self.assertAlmostEqual(self.kc["t_proe_l1"], -1.0)

    def test_protection(self):
        # pressures 8 + 2 (Week 1) and 5 (Week 3; Week 2 unpublished) over dropbacks 32 + 20 = 52
        self.assertAlmostEqual(self.kc["t_prot_prs_rate_s"], 15 / 52, places=4)
        self.assertEqual(self.kc["t_prot_n_s"], 52)                                  # dropbacks with PFR
        for dup in ("t_prot_n_ps", "d_dr_n_s", "d_pa_wr_ps_d"):   # mechanical duplicates (team.py docstring)
            self.assertNotIn(dup, self.kc)
        self.assertAlmostEqual(self.kc["t_prot_sack_rate_s"], 6 / 96, places=4)    # team_stats: every game
        self.assertAlmostEqual(self.kc["t_prot_ybc_s"], 40 / 25, places=4)           # (30 + 10) / (15 + 10)

    def test_line_continuity_and_report(self):
        # snaps over the 3 games: L1-L4 170, L5 90, L6 80 -> core L1-L5. Week 3: core 230 of 250
        self.assertAlmostEqual(self.kc["t_ol_cont_l1"], 230 / 250, places=4)
        self.assertAlmostEqual(self.kc["t_ol_cont_l4"], 770 / 850, places=4)         # (300 + 240 + 230) / 850
        # L2 Out and L5 Questionable before kickoff; L3's Out came after kickoff and is not seen
        self.assertEqual((self.kc["t_ol_core_out"], self.kc["t_ol_core_q"]), (1, 1))
        self.assertIsNone(self.den["t_ol_cont_l1"])                                   # no DEN linemen

    def test_position_mix_state_qbr(self):
        # KC WR targets 15+20+12 = 47 of (30+40+20) = 90
        self.assertAlmostEqual(self.kc["t_mix_tgt_wr_sh_s"], 47 / 90, places=4)
        self.assertAlmostEqual(self.kc["t_mix_car_qb_sh_s"], 10 / 59, places=4)     # QB 3+2+5 of 10 + RB 15+12+22
        self.assertAlmostEqual(self.kc["t_state_wpct_s"], 2 / 3, places=4)
        self.assertAlmostEqual(self.kc["t_state_pd_g_s"], 14 / 3, places=3)          # (4 - 10 + 20) / 3
        self.assertEqual(self.kc["t_state_streak"], 1)
        self.assertEqual(self.den["t_state_streak"], -1)
        self.assertAlmostEqual(self.kc["t_qbr_s"], (60 * 40 + 80 * 20) / 60, places=3)

    def test_playoff_odds_wrapped(self):
        """t_state_po_prob is team_state's own playoff chance on the schedule the row can see (Weeks 1-3 scored,
        Week 4 from the fixtures, no Week 4 line)."""
        import team_state as TSM
        rows = []
        for w in range(1, 5):
            r = {"season": 2025, "game_type": "REG", "week": w, "home_team": HOME[w],
                 "away_team": "DEN" if HOME[w] == "KC" else "KC", "spread_line": 1.0 if w < 4 else None,
                 "total_line": 44.0 if w < 4 else None}
            if w < 4:
                kc, den = SCORE[w]
                r.update(home_score=kc if HOME[w] == "KC" else den, away_score=den if HOME[w] == "KC" else kc)
            rows.append(r)
        TSM._PRIOR_CACHE.clear()
        ref = TSM.team_state(type("U", (), {"schedule": rows, "current": 2025}), 2025, 4, cache=False, epa=False)
        self.assertEqual(self.kc["t_state_po_prob"], ref["KC"]["playoff_prob"])
        self.assertEqual(self.den["t_state_po_prob"], ref["DEN"]["playoff_prob"])
        self.assertEqual((self.kc["t_state_elim_late"], self.den["t_state_elim_late"]), (0, 0))   # Week 4: not late

    def test_streak_tie_rule(self):
        """A tie ends the streak: tied last game -> 0; a win after a tie -> 1, not 2 (team.py `state`)."""
        def streaks(tie_week):
            f = hand_facts()
            res = [dict(r, home_score=20, away_score=20) if r["week"] == tie_week else r for r in f.rows("results")]
            f.add("results", "game", res)
            tw = compute(f, registry(), 2025, 4, "tw")
            return tw["KC"]["t_state_streak"], tw["DEN"]["t_state_streak"], tw["KC"]["t_state_wpct_s"]
        self.assertEqual(streaks(3), (0, 0, 0.5))          # KC: W, L, T
        self.assertEqual(streaks(1)[:2], (1, -1))           # KC: T, L, W
        self.assertEqual(streaks(2)[:2], (1, -1))           # KC: W, T, W: the tie stops the count at 1

    def test_points_allowed(self):
        # DEN allowed KC's WRs 18, 22, 14 -> 18 a game; league WR mean a team-game: (54 + 42) / 6 = 16
        self.assertAlmostEqual(self.den["d_pa_wr_s"], 18.0)
        self.assertAlmostEqual(self.den["d_pa_wr_s_d"], 2.0)
        self.assertAlmostEqual(self.den["d_pa_pts_s"], (24 + 17 + 30) / 3, places=3)
        self.assertAlmostEqual(self.kc["d_pa_qb_l4"], (15 + 22 + 9) / 3, places=3)

    def test_target_mix_allowed(self):
        # KC's deep targets 2, 4, 6 of 20 a game, faced by DEN -> 12 / 60
        self.assertAlmostEqual(self.den["d_tmix_deep_sh_s"], 0.2)
        self.assertAlmostEqual(self.kc["d_tmix_deep_sh_s"], 3 / 60, places=4)
        self.assertEqual(self.den["d_tmix_n_s"], 60)
        self.assertAlmostEqual(self.den["d_qbr_s"], 200 / 3, places=3)                # KC's passers, faced

    def test_def_rates_are_the_modules_own(self):
        """d_dr_* equal def_rates.DefRates on the same vectors (built here as its own cache would hold them)."""
        aggs = {2025: {"g": {}}}
        for r in self.facts.rows("def_game"):
            aggs[2025]["g"][f"{r['week']}|{r['off']}|{r['team']}"] = [r["dr_" + k] if k != "games" else 1.0
                                                                       for k in DR.GF]
        d = DR.DefRates(aggs)
        for wn, kw, at in (("l4", dict(n=4), 4), ("l8", dict(n=8), 4), ("s", dict(n=17, season_only=True), 4)):
            ref = d.features("DEN", 2025, at, k=3.0, **kw)
            for r, v in ref.items():
                self.assertAlmostEqual(self.den[f"d_dr_{r.lower()}_{wn}"], float(f"{v:.5g}"), places=9, msg=r)
        self.assertEqual(self.den["d_dr_n_l4"], 3)
        self.assertNotIn("d_dr_n_ps", self.den)

    def test_absences_are_the_modules_own(self):
        """D1 (2+2+2 of the 10 pressures) is Out: rush_out 0.6; equal to def_absences built from its loader's
        shape directly."""
        self.assertAlmostEqual(self.den["d_abs_rush_out"], 0.6)
        self.assertEqual(self.den["d_abs_n_out"], 1)
        raw = {"snaps": [], "pfr": [], "inj": []}
        for r in self.facts.rows("snaps"):
            if r["team"] == "DEN":
                raw["snaps"].append({"week": r["week"], "player": r["player"], "pfr_player_id": r["pfr_id"],
                                     "team": "DEN", "position": r["position"], "defense_pct": r["defense_pct"],
                                     "defense_snaps": r["defense_snaps"]})
        for r in self.facts.rows("pfr_def"):
            raw["pfr"].append({"week": r["week"], "team": "DEN", "pfr_player_id": r["pfr_id"],
                               "pfr_player_name": r["name"], "def_pressures": r["def_pressures"], "def_sacks": 0,
                               "def_times_hitqb": 0, "def_times_hurried": 0, "def_ints": 0})
        raw["inj"].append({"week": 4, "team": "DEN", "full_name": "Def Ames", "position": "DE", "report_status": "Out",
                           "practice_status": "", "report_primary_injury": ""})
        sched = [{"season": 2025, "week": w, "home_team": HOME[w], "away_team": "DEN" if HOME[w] == "KC" else "KC",
                  "game_type": "REG"} for w in range(1, 5)]
        st = DA.Absences({2025: raw}, sched).state("DEN", 2025, 4)
        self.assertAlmostEqual(self.den["d_abs_d_rush"], st["d_rush"])
        self.assertAlmostEqual(self.den["d_abs_cov_out"], st["cov_out"])
        self.assertAlmostEqual(self.den["d_abs_prs_g"], st["pressures_pg"])

    def test_game_lines_and_slot(self):
        g = self.gm
        self.assertEqual((g["g_total"], g["g_spread_home"], g["g_spread_abs"]), (47.5, 3.5, 3.5))
        self.assertAlmostEqual(g["g_home_wp"], (170 / 270) / (170 / 270 + 100 / 250), places=4)
        self.assertEqual((g["g_shootout"], g["g_div"], g["g_neutral"], g["g_intl"]), (0, 1, 0, 0))
        self.assertEqual((g["g_thu"], g["g_mon"], g["g_sat"], g["g_ko_hour_et"]), (0, 0, 0, 13))

    def test_roof_and_climate(self):
        g = self.gm
        self.assertEqual((g["g_roof_dome"], g["g_roof_retract"], g["g_roof_out"], g["g_turf"]), (0, 0, 1, 0))
        # KC's earlier home games in September: Weeks 1 and 3 -> (80 + 60) / 2, wind (5 + 15) / 2
        self.assertEqual((g["g_wx_temp_clim"], g["g_wx_wind_clim"], g["g_wx_clim_n"]), (70, 10, 2))
        self.assertEqual((g["g_wx_cold"], g["g_wx_windy"]), (0, 0))

    def test_team_side(self):
        kc, den = self.kc, self.den
        self.assertEqual((kc["t_g_spread"], kc["t_g_implied"], kc["t_g_opp_implied"]), (3.5, 25.5, 22.0))
        self.assertEqual((den["t_g_spread"], den["t_g_implied"]), (-3.5, 22.0))
        self.assertAlmostEqual(kc["t_g_li"], 0.0 + __import__("math").log(25.5 / 23.75), places=4)
        self.assertAlmostEqual(kc["t_g_wp"] + den["t_g_wp"], 1.0, places=4)
        self.assertEqual((den["t_g_rest"], den["t_g_rest_diff"], den["t_g_short_rest"]), (4, -3, 1))
        self.assertEqual((kc["t_g_short_rest"], kc["t_g_bye_last"]), (0, 0))
        # DEN (Mountain, -2) at KC (Central, -1): one hour east; 13:00 Eastern kickoff for a western team
        self.assertEqual((den["t_g_tz_change"], den["t_g_west_early"], kc["t_g_tz_change"], kc["t_g_west_early"]),
                         (1, 1, 0, 0))
        self.assertEqual((den["t_g_road_n"], kc["t_g_road_n"]), (2, 0))                 # Weeks 3 and 4 away


# ---------------------------------------------------------------------------------------------- own-game weather
class TestOwnGameUnreachable(unittest.TestCase):
    def rows(self, **kw):
        f = hand_facts(**kw)
        reg = registry()
        return compute(f, reg, 2025, 4, "gm")[gid(4)], compute(f, reg, 2025, 4, "tw")

    def test_as_played_weather_never_reaches_its_own_game(self):
        base = self.rows()
        self.assertEqual(self.rows(own_weather=(5, 40)), base)
        self.assertEqual(self.rows(own_weather=(110, 0)), base)

    def test_retractable_state_never_read(self):
        """'open' and 'closed' on the own game's record give the same row (the type, retractable, is all it says)."""
        a, b = self.rows(own_roof="open"), self.rows(own_roof="closed")
        self.assertEqual(a, b)
        self.assertEqual((a[0]["g_roof_retract"], a[0]["g_roof_dome"]), (1, 0))

    def test_referee_never_read(self):
        """games.csv fills `referee` after the game and no source dates a crew assignment before kickoff (game.py
        decision 5): no column reads it, so rewriting every game's referee changes nothing."""
        base = self.rows()
        f = hand_facts()
        f.add("schedule", "pregame", [dict(r, referee="Ref " + r["game_id"][-6:]) for r in f.rows("schedule")])
        reg = registry()
        self.assertEqual((compute(f, reg, 2025, 4, "gm")[gid(4)], compute(f, reg, 2025, 4, "tw")), base)
        self.assertEqual([n for x in reg.features for n in x.names if "_ref_" in n], [])

    def test_blank_surface_takes_the_stadiums_latest(self):
        """A blank surface (115 of 2026's played games) falls back to the stadium's latest earlier one; a stadium with
        none stays null."""
        f = hand_facts()
        f.add("schedule", "pregame", [dict(r, surface="" if r["week"] == 4 else
                                            {1: "grass", 3: "fieldturf"}.get(r["week"], r["surface"]))
                                      for r in f.rows("schedule")])
        self.assertEqual(compute(f, registry(), 2025, 4, "gm")[gid(4)]["g_turf"], 1)      # KC00's Week 3: fieldturf
        f = hand_facts()
        f.add("schedule", "pregame", [dict(r, surface="") for r in f.rows("schedule")])
        self.assertIsNone(compute(f, registry(), 2025, 4, "gm")[gid(4)]["g_turf"])

    def test_earlier_weather_does_reach(self):
        """The climate reads earlier games' weather: the test above can fail."""
        f = hand_facts()
        reg = registry()
        before = compute(f, reg, 2025, 4, "gm")[gid(4)]["g_wx_temp_clim"]
        f2 = hand_facts()
        res = [dict(r, temp=r["temp"] + 10) for r in f2.rows("results")]
        f2.add("results", "game", res)
        self.assertEqual(compute(f2, registry(), 2025, 4, "gm")[gid(4)]["g_wx_temp_clim"], before + 10)


# ---------------------------------------------------------------------------------------------- champion parity
class TestChampionParity(unittest.TestCase):
    def test_lines_and_rest_equal_the_champions(self):
        head, rows = FF.Files(FIX, fetch=False).csv("games.csv")
        sched, _ = FF.schedule_rows(FF.Games(head, rows), {2025})
        f = FS.Facts()
        FF.add(f, "schedule", "pregame", sched)
        tw = compute(f, registry(), 2025, 5, "tw")
        gm = compute(f, registry(), 2025, 5, "gm")
        champ = json.loads((FIX / "champion_lines_2025_05.json").read_text())["rows"]
        self.assertEqual(len(champ), 28)
        self.assertEqual(set(tw), set(champ))
        for team, (imp, sp, tot, short) in champ.items():
            r = tw[team]
            self.assertEqual((r["t_g_implied"], r["t_g_spread"], r["t_g_short_rest"]), (imp, sp, short), team)
            game = next(g for k, g in gm.items() if team in k.split("_")[2:])
            self.assertEqual(game["g_total"] - 44, tot, team)
        self.assertEqual(sum(1 for r in champ.values() if r[3] == 1.0), 2)               # LA and SF, Thursday


class TestGamesAbroad(unittest.TestCase):
    """game.py decision 6: games.csv marks a game abroad only by location "Neutral" and can give it the home team's
    stadium (2025 Week 4 MIN-PIT in Dublin is PIT00, outdoors, grass)."""

    @classmethod
    def setUpClass(cls):
        # game.py under discover's own module name, executed at most once in the process. Not FS.discover() itself:
        # tests.test_fs_champ executes champ.py under another name, so a later discover() registers it twice.
        if "fsg_game" not in sys.modules:
            FS._exec_module("fsg_game", FSG / "game.py")
        cls.G = sys.modules["fsg_game"]
        head, rows = FF.Files(FIX, fetch=False).csv("games.csv")
        cls.sched, _ = FF.schedule_rows(FF.Games(head, rows), {2025})

    def test_table_found_through_location(self):
        neutral = {r["game_id"] for r in self.sched if r.get("location") == "Neutral"}
        self.assertEqual(neutral, {"2025_04_MIN_PIT", "2025_05_MIN_CLE"})
        self.assertTrue(neutral <= set(self.G.NEUTRAL_INTL))
        self.assertTrue(all(g[:4].isdigit() and 2019 <= int(g[:4]) <= 2026 for g in self.G.NEUTRAL_INTL))

    def test_dublin_game(self):
        f = FS.Facts()
        FF.add(f, "schedule", "pregame", self.sched)
        gm = compute(f, registry(), 2025, 4, "gm")["2025_04_MIN_PIT"]
        self.assertEqual((gm["g_neutral"], gm["g_intl"]), (1, 1))
        self.assertEqual((gm["g_roof_out"], gm["g_roof_dome"], gm["g_turf"]), (1, 0, None))
        self.assertIsNone(gm["g_wx_temp_clim"])                         # no earlier game at Croke Park
        tw = compute(f, registry(), 2025, 4, "tw")
        self.assertEqual((tw["MIN"]["t_g_tz_change"], tw["PIT"]["t_g_tz_change"]), (6, 5))
        home = compute(f, registry(), 2025, 4, "gm")["2025_04_NO_BUF"]
        self.assertEqual((home["g_neutral"], home["g_intl"]), (0, 0))

    def test_listed_roof_and_surface_never_read(self):
        """A listed game's games.csv roof ('dome', as 2026's Paris game) and surface change nothing, and its roof
        does not become the home stadium's history."""
        def gm(roof, surface):
            recs = [dict(r, roof=roof, surface=surface) if r["game_id"] == "2025_04_MIN_PIT" else r
                    for r in self.sched]
            f = FS.Facts()
            FF.add(f, "schedule", "pregame", recs)
            return compute(f, registry(), 2025, 4, "gm")["2025_04_MIN_PIT"]
        self.assertEqual(gm("dome", "fieldturf"), gm("outdoors", "grass"))
        self.assertEqual(self.G.venue({"game_id": "2025_04_MIN_PIT", "location": "Neutral", "stadium_id": "PIT00"}),
                         "DUB00")
        self.assertEqual(self.G.roof_type({"game_id": "2026_09_CIN_ATL", "location": "Neutral", "roof": "closed"},
                                          []), "retract")
        self.assertEqual(self.G.roof_type({"game_id": "2025_06_X_PIT", "roof": None},
                                          [{"game_id": "2025_04_MIN_PIT", "location": "Neutral", "roof": "dome"}]),
                         None)


# ---------------------------------------------------------------------------------------------- the facts loader
class TestLoader(unittest.TestCase):
    def games(self):
        head, rows = FF.Files(FIX, fetch=False).csv("games.csv")
        return FF.Games(head, rows)

    def test_def_records_take_the_games_codes(self):
        g = self.games()
        v = list(range(len(DR.GF)))
        recs = FG.def_records({"g": {"4|KC|BAL": v, "4|BAL|KC": v, "4|XXX|LA": v, "9|KC|BAL": v}}, 2025, g)
        self.assertEqual(sorted((r["off"], r["team"]) for r in recs), [("BAL", "KC"), ("IND", "LA"), ("KC", "BAL")])
        r = recs[0]
        self.assertEqual((r["known"], r["game_id"]), ((2025, 4), "2025_04_BAL_KC"))
        self.assertNotIn("dr_games", r)
        self.assertEqual(r["dr_plays"], 0)

    def test_proe_records(self):
        recs = FG.proe_records({"proe": {"KC|5": [12.5, 25], "LA|4": [-3.0, 10], "KC|4": [1.0, 0]}}, 2025,
                               self.games())
        self.assertEqual(sorted((r["team"], r["week"], r["proe_sum"], r["proe_n"]) for r in recs),
                         [("KC", 5, 12.5, 25), ("LA", 4, -3.0, 10)])

    def test_qbr_records(self):
        head, rows = FF.Files(FIX, fetch=False).csv("qbr_week_level.csv")
        recs = FG.qbr_records(head, rows, {2025}, self.games())
        self.assertTrue(recs)
        self.assertFalse(any(FS.banned_name(k) for r in recs for k in r))                 # ESPN's `rank` dropped
        by = {(r["team"], r["week"]): r for r in recs}
        self.assertIn(("WAS", 4), by)                                                    # WSH -> WAS
        self.assertIn(("LA", 5), by)                                                     # LAR -> LA
        kc = by[("KC", 5)]
        self.assertEqual((kc["qbr_total"], kc["qb_plays"], kc["opp"], kc["epa_pass"]), (81.2, 49, "JAX", 6.1))
        self.assertTrue(all(r["season"] == 2025 for r in recs))                          # no playoff rows
        f = FS.Facts()
        FF.add(f, "qbr", "game", recs)

    def test_qbr_team_follows_the_opponent(self):
        """ESPN's team_abb is the passer's latest team: a QB traded later has his Week 4 game for CLE (at DET) under
        CIN. The game comes from opp_abb, the team is its other side; an opponent with no game drops the row."""
        head, rows = FF.Files(FIX, fetch=False).csv("qbr_week_level.csv")
        recs = FG.qbr_records(head, rows, {2025}, self.games())
        tr = [r for r in recs if r["qb_plays"] == 41]
        self.assertEqual([(r["team"], r["opp"], r["game_id"]) for r in tr], [("CLE", "DET", "2025_04_CLE_DET")])
        self.assertFalse([r for r in recs if r["qb_plays"] == 20 and r["qbr_total"] == 50.0])   # opp XYZ: dropped
        g = self.games()
        for r in recs:   # every record's team and opponent are the two sides of its game
            gm = g.by_id[r["game_id"]]
            self.assertEqual({r["team"], r["opp"]}, {FF.team(gm["home_team"]), FF.team(gm["away_team"])})

    def test_add_reads_only_the_cache_and_reports_absent(self):
        d = Path(tempfile.mkdtemp())
        try:
            shutil.copy(FIX / "games.csv", d / "games.csv")
            shutil.copy(FIX / "qbr_week_level.csv", d / "qbr_week_level.csv")
            (d / "pbp_agg_2025.json").write_text(json.dumps({"proe": {"KC|4": [5.0, 20]}}))
            (d / "defrates_pbp_2025.json").write_text(json.dumps({"g": {"4|KC|BAL": [1.0] * len(DR.GF)}}))
            before = sorted(p.name for p in d.iterdir())
            f = FS.Facts(stamps={2025: "x"})
            absent = FG.add(f, [2025], cache_dir=d)
            self.assertEqual(sorted(p.name for p in d.iterdir()), before)                 # nothing written
            self.assertEqual(absent["def_game"], [2019, 2020, 2021, 2022, 2023, 2024])
            self.assertEqual(len(f.rows("def_game")), 1)
            self.assertEqual(len(f.rows("proe_team")), 1)
            self.assertTrue(f.rows("qbr"))
            self.assertIn("+dr:", f.stamps[2025])
            fx = f.rows("fixtures")                                                       # the fixture's 30 games
            self.assertEqual((len(fx), {r["known"] for r in fx}, f.cls("fixtures")), (30, {(2025, 1)}, "static"))
            self.assertEqual(absent["fixtures"], [2019, 2020, 2021, 2022, 2023, 2024])
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_dr_stamp_ignores_how_the_aggregate_was_read(self):
        """Job 10: the same play-by-play aggregate read from the cache or recomputed stamps the same facts (the stamp
        was the `how` text, so a recompute rebuilt every part); a different aggregate stamps differently."""
        d = Path(tempfile.mkdtemp())
        orig = FG._def_agg
        try:
            shutil.copy(FIX / "games.csv", d / "games.csv")
            agg = {"g": {"4|KC|BAL": [1.0] * len(DR.GF), "5|KC|JAX": [2.0] * len(DR.GF)}}

            def stamp(how, a=agg):
                FG._def_agg = lambda *_a, **_k: (a, how)
                f = FS.Facts(stamps={2025: "x"})
                FG.add(f, [2025], cache_dir=d, sources=("def_game",))
                return f.stamps[2025]

            self.assertEqual(stamp("cache to Week 5"), stamp("computed from play_by_play_2025.csv.gz to Week 5"))
            fewer = {"g": {"4|KC|BAL": [1.0] * len(DR.GF)}}
            self.assertNotEqual(stamp("cache to Week 5"), stamp("cache to Week 4", fewer))
        finally:
            FG._def_agg = orig
            shutil.rmtree(d, ignore_errors=True)


# ---------------------------------------------------------------------------------------------- names
class TestNames(unittest.TestCase):
    def test_inside_prefixes_and_no_clash(self):
        reg = registry()
        self.assertEqual(set(reg.groups()), set(GROUPS))
        self.assertEqual(FS.audit(reg, fsg_dir=FSG), [])
        for mod, groups in (("team.py", ("team", "team_def")), ("game.py", ("game", "game_team"))):
            pre = ast.literal_eval(re.search(r"^PREFIXES = (\(.*?\))$", (FSG / mod).read_text(), re.M | re.S)
                                   .group(1))
            names = [n for f in reg.features if f.group in groups for n in f.names]
            self.assertEqual([n for n in names if not n.startswith(pre)], [], mod)
        mine = {n for f in reg.features for n in f.names}
        full = FS.fresh_registry(FSG)          # every group module in scripts/fsg registers without a clash
        others = {n for f in full.features if f.group not in GROUPS for n in f.names}
        self.assertEqual(mine & others, set())
        self.assertEqual(len(mine), sum(len(f.names) for f in reg.features))

    def test_no_constant_or_duplicate_columns_by_construction(self):
        """On the synthetic league, no two columns are equal on every row and none is all null."""
        facts = synth_facts()
        reg = registry()
        for table in ("tw", "gm"):
            cols = {}
            for s in (2025, 2026):
                rows = FS.default_universe(facts, s)[table]
                for n, v in FS.compute(facts, reg.by(table=table), rows, table).items():
                    cols.setdefault(n, []).extend(v)
            empty = [n for n, v in cols.items() if all(x is None for x in v)]
            self.assertEqual(empty, [], table)
            seen = {}
            for n, v in cols.items():
                seen.setdefault(json.dumps(v), []).append(n)
            dup = [ns for ns in seen.values() if len(ns) > 1]
            self.assertEqual(dup, [], table)
            self.assertEqual(linear_twins(cols), [], table)


def linear_twins(cols, tol=1e-6):
    """Pairs of columns with the same rows filled (5+, not constant) whose values are an exact linear function of
    each other (|correlation| 1): one is the other shifted or scaled, a mechanical duplicate."""
    by_mask = {}
    for n, v in cols.items():
        idx = tuple(i for i, x in enumerate(v) if x is not None)
        if len(idx) >= 5 and len({v[i] for i in idx}) > 2:
            by_mask.setdefault(idx, []).append(n)
    out = []
    for idx, names in by_mask.items():
        z = {}
        for n in names:
            xs = [float(cols[n][i]) for i in idx]
            m = sum(xs) / len(xs)
            sd = (sum((x - m) ** 2 for x in xs) / len(xs)) ** 0.5
            z[n] = [(x - m) / sd for x in xs] if sd > 0 else None
        names = [n for n in names if z[n]]
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                r = sum(x * y for x, y in zip(z[a], z[b])) / len(idx)
                if abs(r) > 1 - tol:
                    out.append((a, b))
    return out


# ---------------------------------------------------------------------------------------------- T1 / T2
def synth_facts(seed=5):
    """A random league with every source the groups read: 4 teams, 2025-2026, Weeks 1-6, one Thursday game a week
    (so a Sunday game's same-week records exist), reports before and after kickoff, a retractable roof."""
    rng = random.Random(seed)
    pairs = ((("ARI", "DET"), ("KC", "BUF")), (("ARI", "KC"), ("DET", "BUF")), (("ARI", "BUF"), ("DET", "KC")))
    stadium = {"ARI": ("PHO00", None), "DET": ("DET00", "dome"), "KC": ("KAN00", "outdoors"),
               "BUF": ("LON00", "outdoors")}
    f = FS.Facts(stamps={2025: "s5", 2026: "s5"})
    src = {k: [] for k in ("schedule", "results", "team_stats", "player_stats", "snaps", "pfr_pass", "pfr_rush",
                           "pfr_def", "injuries", "def_game", "proe_team", "qbr", "pbp_team")}
    for s in (2025, 2026):
        for w in range(1, 7):
            sunday = dt.datetime(s, 9, 7, 17, 0) + dt.timedelta(days=7 * (w - 1))
            for gi, (h, a) in enumerate(pairs[(w - 1) % 3]):
                ko = sunday - dt.timedelta(days=3, hours=-7) if gi == w % 2 else \
                    sunday - dt.timedelta(days=1) if w == 6 else sunday   # Week 6: a Saturday game
                g = f"{s}_{w:02d}_{a}_{h}"
                sid, roof = stadium[h]
                if roof is None:
                    roof = rng.choice(["open", "closed"])
                src["schedule"].append({
                    "known": (s, w), "utc": _iso(ko - dt.timedelta(minutes=90)), "game_id": g, "season": s,
                    "week": w, "home": h, "away": a, "kickoff_utc": _iso(ko), "spread": rng.choice([-7.5, -3, 1, 7]),
                    "total": rng.choice([38.5, 44, 51]), "home_moneyline": rng.choice([-300, -150, 120]),
                    "away_moneyline": rng.choice([250, 130, -140]), "home_rest": rng.choice([4, 7, 14]),
                    "away_rest": rng.choice([4, 7, 10]), "location": "Neutral" if (h, w) in (("BUF", 2), ("DET", 5)) else "Home",
                    "div_game": rng.randint(0, 1), "roof": roof, "surface": rng.choice(["grass", "fieldturf"]),
                    "stadium_id": sid, "referee": rng.choice(["R1", "R2", "R3"])})
                src["results"].append({"known": (s, w), "game_id": g, "season": s, "week": w, "home": h, "away": a,
                                       "home_score": rng.randint(3, 40), "away_score": rng.randint(3, 40),
                                       "temp": rng.randint(20, 90), "wind": rng.randint(0, 25)})
                for t, o in ((h, a), (a, h)):
                    base = {"known": (s, w), "team": t, "opp": o, "game_id": g, "season": s, "week": w}
                    src["team_stats"].append(dict(base, attempts=rng.randint(20, 45), sacks_suffered=rng.randint(0, 5),
                                                  carries=rng.randint(15, 35), targets=rng.randint(20, 45),
                                                  passing_yards=rng.randint(120, 380), rushing_yards=rng.randint(40, 200),
                                                  passing_epa=rng.uniform(-8, 12), rushing_epa=rng.uniform(-6, 6),
                                                  penalties=rng.randint(2, 11), penalty_yards=rng.randint(10, 100)))
                    for i, p in enumerate(("QB", "RB", "WR", "WR", "TE")):
                        src["player_stats"].append(dict(base, pid=f"{t}{i}", position=p, targets=rng.randint(0, 10),
                                                        carries=rng.randint(0, 15), fantasy_points_ppr=rng.uniform(0, 30)))
                    for i in range(7):
                        if rng.random() < 0.9:
                            src["snaps"].append(dict(base, player=f"{t} Line{i}", pfr_id=f"{t}L{i}",
                                                     position=("T", "G", "C")[i % 3], offense_snaps=rng.randint(20, 70),
                                                     defense_snaps=0))
                    for i in range(4):
                        if (s, i, o) == (2026, 0, "KC") and w >= 3:   # traded: KC's Def0 plays for BUF from Week 3
                            continue
                        if rng.random() < 0.85 or (s, i, o) == (2026, 0, "BUF") and w >= 3:
                            if (s, i, o) == (2026, 0, "BUF") and w >= 3:
                                pct = 0.9
                                src["snaps"].append(dict(base, player="KC Def0", pfr_id="KCD0", team=o, opp=t,
                                                         position="DE", offense_snaps=0, defense_snaps=54,
                                                         defense_pct=pct))
                                continue
                            pct = rng.uniform(0.3, 1.0)
                            src["snaps"].append(dict(base, player=f"{o} Def{i}", pfr_id=f"{o}D{i}", team=o, opp=t,
                                                     position=("DE", "LB", "CB", "S")[i], offense_snaps=0,
                                                     defense_snaps=int(pct * 60), defense_pct=round(pct, 2)))
                            src["pfr_def"].append(dict(base, team=o, opp=t, name=f"{o} Def{i}", pfr_id=f"{o}D{i}",
                                                       def_pressures=rng.randint(0, 5), def_sacks=rng.randint(0, 2),
                                                       def_times_hitqb=rng.randint(0, 2), def_times_hurried=0,
                                                       def_ints=rng.randint(0, 1)))
                    if rng.random() < 0.8:
                        src["pfr_pass"].append(dict(base, times_pressured=rng.randint(2, 15), times_hit=rng.randint(0, 6),
                                                    times_hurried=rng.randint(0, 6)))
                        src["pfr_rush"].append(dict(base, carries=rng.randint(10, 30),
                                                    rushing_yards_before_contact=rng.randint(5, 60)))
                    if rng.random() < 0.85:
                        src["proe_team"].append(dict(base, proe_sum=rng.uniform(-200, 200), proe_n=rng.randint(10, 40)))
                    src["qbr"].append(dict(base, qbr_total=rng.uniform(10, 95), qb_plays=rng.randint(25, 55),
                                           epa_total=rng.uniform(-5, 12), epa_pass=rng.uniform(-5, 10)))
                    src["pbp_team"].append(dict(base, tgt=rng.randint(20, 40), tgt_beh=rng.randint(0, 5),
                                                tgt_short=rng.randint(5, 15), tgt_mid=rng.randint(2, 8),
                                                tgt_deep=rng.randint(0, 6), tgt_left=rng.randint(4, 12),
                                                tgt_middle=rng.randint(2, 8), tgt_right=rng.randint(4, 12),
                                                tgt_loc_n=rng.randint(15, 30), tgt_ez=rng.randint(0, 4),
                                                tgt_ay=rng.randint(100, 300), tgt_ay_n=rng.randint(18, 38)))
                    src["def_game"].append(dict(base, team=o, off=t, **{"dr_" + k: float(rng.randint(0, 30))
                                                                       for k in FG.DR_FIELDS}))
                    for who, pos in ((f"{t} Line{rng.randint(0, 6)}", "T"), (f"{t} Def{rng.randint(0, 3)}", "LB")):
                        for utc in (ko - dt.timedelta(hours=26), ko + dt.timedelta(hours=3)):   # before and after kickoff
                            if rng.random() < 0.5:
                                src["injuries"].append({"known": (s, w), "utc": _iso(utc), "season": s, "week": w,
                                                        "team": t, "full_name": who, "position": pos,
                                                        "status": rng.choice(["Out", "Doubtful", "Questionable"]),
                                                        "game_id": g})
    src["fixtures"] = [{"known": (r["season"], 1), "utc": f"{r['season']}-05-15T00:00:00Z", "season": r["season"],
                        "week": r["week"], "game_id": r["game_id"], "home": r["home"], "away": r["away"]}
                       for r in src["schedule"]]
    classes = {"schedule": "pregame", "injuries": "report", "pfr_pass": "lag1", "pfr_rush": "lag1",
               "pfr_def": "lag1", "fixtures": "static"}
    for k, rows in src.items():
        FF.add(f, k, classes.get(k, "game"), rows)
    return f


class TestPointInTime(unittest.TestCase):
    """T1 and T2 through the store's own checkers, on fresh copies of team.py and game.py."""

    def run_checks(self, facts, seasons):
        with TeamDir() as td:
            t1 = FS.truncation_check(facts, seasons=seasons, fresh=td.fresh)
            t2 = FS.poison_check(facts, seasons=seasons, fresh=td.fresh)
        return t1, t2

    def test_t1_t2_synthetic_league(self):
        self.assertEqual(self.run_checks(synth_facts(), [2025, 2026]), ({}, {}))

    def test_t1_t2_hand_league(self):
        self.assertEqual(self.run_checks(hand_facts(own_weather=(5, 40)), [2025]), ({}, {}))

    def test_values_not_all_null(self):
        facts = synth_facts()
        tw = compute(facts, registry(), 2026, 4, "tw")
        gm = compute(facts, registry(), 2026, 4, "gm")
        for n in ("t_vol_pass_rate_l4", "t_proe_s", "t_prot_prs_rate_l4", "t_ol_cont_l4", "t_mix_tgt_wr_sh_s",
                  "t_qbr_s", "d_dr_epa_db_l8", "d_abs_rush_out", "d_pa_wr_s_d", "d_tmix_deep_sh_s", "t_g_li",
                  "t_state_po_prob"):
            self.assertTrue(any(r[n] is not None for r in tw.values()), n)
        for n in ("g_roof_closed_prior", "g_wx_temp_clim", "g_home_wp"):
            self.assertTrue(any(r[n] is not None for r in gm.values()), n)


if __name__ == "__main__":
    unittest.main()
