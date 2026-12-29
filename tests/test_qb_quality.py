"""Offline tests for QB quality ("how good is the QB, for his receivers").

Synthetic data only, no network.
    python -m unittest tests.test_qb_quality -v
"""
import copy
import json
import io
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import qb_quality as Q  # noqa: E402

S = 2026
ELITE, BAD, ROOKIE, VET = "00-ELITE", "00-BAD", "00-ROOK", "00-VET"


sys.path.insert(0, str(Path(__file__).resolve().parent))  # tests/assets_skip.py
from assets_skip import needs_assets  # noqa: E402  (private assets: skip with the reason when absent)


def qb_line(db=35, ppt=1.9, epa=0.0, tgt=None, sacks=2):
    """One QB's game: `db` dropbacks, receivers' points per target `ppt`, EPA per dropback `epa`."""
    tgt = tgt if tgt is not None else db - sacks - 1
    att = db - sacks
    cmp_ = int(round(0.65 * att))
    rec = ppt * tgt
    return {"db": db, "att": att, "cmp": cmp_, "yds": 7.0 * att, "td": 1.5, "int": 0.8, "sack": sacks,
            "sack_yds": 7.0 * sacks, "epa": epa * db, "succ": 0.45 * db, "fd": 0.33 * db, "cpoe": 0.0,
            "cpoe_n": att, "air_cmp": 5.0 * att, "deep_att": 4, "deep_cmp": 1.4, "to": 1.0, "rec_pts": rec,
            "tgt": tgt, "pdb_pts": 0.45 * db}


def team_line(plays=63, tgt=33):
    return {"plays": plays, "drives": 11, "rz_drives": 4, "pts": 22, "series": 25, "series_succ": 17,
            "db": 37, "rec_pts": 1.9 * tgt, "tgt": tgt}


def world(weeks=range(1, 12), seasons=(S - 1, S)):
    """A league of filler teams (average QBs) plus a team for each test QB."""
    games = {}
    for s in seasons:
        for w in weeks:
            for i in range(20):
                games[(s, w, f"T{i:02d}")] = {"opp": f"T{(i + 1) % 20:02d}", "team": team_line(),
                                             "qbs": {f"00-F{i:02d}": {"name": f"F{i}", **qb_line()}}}
            games[(s, w, "ELI")] = {"opp": "T00", "team": team_line(), "qbs": {ELITE: {"name": "Elite", **qb_line(ppt=2.4, epa=0.25)}}}
            games[(s, w, "BAD")] = {"opp": "T01", "team": team_line(), "qbs": {BAD: {"name": "Bad", **qb_line(ppt=1.5, epa=-0.2)}}}
    return games


class TestIndex(unittest.TestCase):
    def setUp(self):
        self.games = world()
        self.qq = Q.QBQuality(self.games, {ROOKIE: (S, 1)})

    def test_order(self):
        e, b = self.qq.index(ELITE, S, 8), self.qq.index(BAD, S, 8)
        avg = self.qq.index("00-F03", S, 8)
        self.assertGreater(e, avg)
        self.assertLess(b, avg)
        self.assertGreater(e - b, 0.1)

    def test_point_in_time(self):
        """Later games (this week or after) never change a week's numbers."""
        before = {g: self.qq.index(g, S, 6) for g in (ELITE, BAD, "00-F05")}
        meas = self.qq.measures(ELITE, S, 6)["ppt"]
        g2 = copy.deepcopy(self.games)
        for w in range(6, 12):
            g2[(S, w, "ELI")]["qbs"][ELITE] = {"name": "Elite", **qb_line(ppt=0.5, epa=-0.9)}
            g2[(S, w, "T02")]["qbs"]["00-F02"] = {"name": "F2", **qb_line(ppt=4.0, epa=0.9)}
        g2[(S, 14, "ELI")] = {"opp": "T00", "team": team_line(), "qbs": {ELITE: {"name": "Elite", **qb_line(ppt=0.1)}}}
        qq2 = Q.QBQuality(g2, {ROOKIE: (S, 1)})
        for g, v in before.items():
            self.assertAlmostEqual(qq2.index(g, S, 6), v, places=10)
        self.assertAlmostEqual(qq2.measures(ELITE, S, 6)["ppt"], meas, places=10)
        self.assertNotAlmostEqual(qq2.index(ELITE, S, 9), self.qq.index(ELITE, S, 9), places=4)

    def test_new_qb_shrinks_to_prior(self):
        """One great game moves a new QB far less than the same rate over two seasons does a vet,
        and with no history at all he sits below league average (the backup prior)."""
        g = copy.deepcopy(self.games)
        g[(S, 5, "NEW")] = {"opp": "T03", "team": team_line(), "qbs": {ROOKIE: {"name": "Rookie", **qb_line(ppt=2.4, epa=0.25)}}}
        qq = Q.QBQuality(g, {ROOKIE: (S, 1)})
        lg = qq.league(S, 8)
        none = qq.measures("00-NOBODY", S, 8)
        self.assertLess(none["ppt"], lg["ppt"])
        self.assertLess(qq.index("00-NOBODY", S, 8), qq.index("00-F01", S, 8))
        rook = qq.measures(ROOKIE, S, 8)["ppt"]
        elite = qq.measures(ELITE, S, 8)["ppt"]
        prior = qq.prior(ROOKIE, S, 8)["ppt"]
        self.assertGreater(rook, prior)
        self.assertLess(rook - prior, 0.5 * (elite - prior))
        # before his game, the rookie is exactly the prior
        self.assertAlmostEqual(qq.measures(ROOKIE, S, 5)["ppt"], qq.prior(ROOKIE, S, 5)["ppt"], places=10)

    def test_draft_prior(self):
        qq = Q.QBQuality(self.games, {"00-R1": (S, 1), "00-UDFA": (S, 7)})
        self.assertGreater(qq.index("00-R1", S, 3), qq.index("00-UDFA", S, 3))

    def test_percentile(self):
        starters = [ELITE, BAD] + [f"00-F{i:02d}" for i in range(20)]
        self.assertGreaterEqual(self.qq.percentile(ELITE, S, 8, starters), 95)
        self.assertLessEqual(self.qq.percentile(BAD, S, 8, starters), 5)


class TestDisplay(unittest.TestCase):
    def setUp(self):
        self.qq = Q.QBQuality(world(), {})
        self.starters = [ELITE, BAD] + [f"00-F{i:02d}" for i in range(20)]

    def test_contract(self):
        for st in (ELITE, BAD, None):
            d = Q.describe(self.qq, st, S, 8, self.starters, exp_targets=8.0, ppt=1.8, share=0.25)
            self.assertEqual(set(d), {"starter", "good_pct", "pts_effect", "basis"})
            self.assertIsInstance(d["good_pct"], int)
            self.assertTrue(0 <= d["good_pct"] <= 100)
            self.assertIsInstance(d["pts_effect"], float)
            self.assertIsInstance(d["basis"], str)
            self.assertTrue(d["basis"].endswith("."))
        good = Q.describe(self.qq, ELITE, S, 8, self.starters, 8.0, 1.8, share=0.25)
        bad = Q.describe(self.qq, BAD, S, 8, self.starters, 8.0, 1.8, share=0.25)
        self.assertEqual(good["starter"], "Elite")
        self.assertGreater(good["pts_effect"], 0)
        self.assertLess(bad["pts_effect"], 0)
        none = Q.describe(self.qq, None, S, 8, self.starters, 8.0)
        self.assertEqual((none["starter"], none["good_pct"], none["pts_effect"]), (None, 50, 0.0))
        # no targets, no effect
        self.assertEqual(Q.describe(self.qq, ELITE, S, 8, self.starters, 0.0)["pts_effect"], 0.0)

    def test_behind_note(self):
        d = Q.describe(self.qq, BAD, S, 8, self.starters, 8.0, 1.8, behind={ELITE: 30.0})
        self.assertIn("better QB", d["basis"])


class TestFactors(unittest.TestCase):
    def setUp(self):
        self.qq = Q.QBQuality(world(), {})

    def test_row_factors(self):
        row = {"pos": "WR", "team": "ELI", "exp_targets": 8.0, "share": 0.25}
        same = Q.row_factors(self.qq, S, 8, row, ELITE, {ELITE: 30.0}, ppt=1.8)
        self.assertEqual(same["qb_good_delta"], 0.0)
        self.assertEqual(same["qb_good_pts"], 0.0)
        self.assertGreater(same["qb_good"], 0.0)
        down = Q.row_factors(self.qq, S, 8, row, BAD, {ELITE: 30.0}, ppt=1.8)
        self.assertLess(down["qb_good_delta"], 0)
        self.assertLess(down["qb_good_pts"], 0)
        self.assertLess(down["qb_vol_pts"], 0)
        self.assertEqual((down["qb_up"], down["qb_up_pts"]), (0.0, 0.0))
        up = Q.row_factors(self.qq, S, 8, row, ELITE, {BAD: 30.0}, ppt=1.8)
        self.assertGreater(up["qb_up"], 0)
        self.assertAlmostEqual(up["qb_up_pts"], up["qb_good_pts"] + up["qb_vol_pts"], places=2)
        qb = Q.row_factors(self.qq, S, 8, {"pos": "QB", "gsis": ELITE}, None, None)
        self.assertEqual(set(qb), {"qb_good"})
        self.assertGreater(qb["qb_good"], 0)

    def test_behind_qbs(self):
        g = {(S, 3, "X"): {"opp": "Y", "team": team_line(), "qbs": {"A": qb_line(db=30), "B": qb_line(db=10)}}}
        qq = Q.QBQuality(g, {})
        w = Q.behind_qbs(qq, [(S, 3, "X")], [8.0])
        self.assertAlmostEqual(w["A"], 6.0)
        self.assertAlmostEqual(w["B"], 2.0)


class TestUpgradeLayer(unittest.TestCase):
    P = {"threshold": 0.08, "cap": [0.85, 1.30], "positions": {
        "RB": {"up": {"b": 0.5, "apply": True, "n": 300}, "down": {"b": 0.8, "apply": True, "n": 340}},
        "WR": {"up": {"b": -0.7, "apply": False}, "down": {"b": 0.5, "apply": True}}}}

    def test_multiplier_and_label(self):
        row = {"qb_good_delta": -0.15, "qb_name": "J.Milton", "qb_behind_name": "J.Hurts"}
        m, d = Q.qb_upgrade_adj("RB", 10.0, row, self.P)
        self.assertAlmostEqual(m, 1 - 0.8 * 0.15)
        self.assertEqual(d["side"], "down")
        self.assertAlmostEqual(d["points"], -1.2)
        self.assertEqual(d["label"], "QB downgrade −12%: J.Milton in for J.Hurts")
        m, d = Q.qb_upgrade_adj("RB", 10.0, {"qb_good_delta": 0.2, "qb_name": "S.Darnold", "qb_behind_name": "G.Smith"}, self.P)
        self.assertAlmostEqual(m, 1.1)
        self.assertEqual(d["label"], "QB upgrade +10%: S.Darnold in for G.Smith")

    def test_threshold_apply_cap_missing(self):
        self.assertEqual(Q.qb_upgrade_adj("RB", 10.0, {"qb_good_delta": 0.05}, self.P), (1.0, {}))
        self.assertEqual(Q.qb_upgrade_adj("WR", 10.0, {"qb_good_delta": 0.2}, self.P), (1.0, {}))   # side not applied
        m, d = Q.qb_upgrade_adj("WR", 10.0, {"qb_good_delta": 0.2}, self.P, force=True)
        self.assertLess(m, 1.0)
        self.assertFalse(d["applied"])
        self.assertEqual(Q.qb_upgrade_adj("TE", 10.0, {"qb_good_delta": 0.2}, self.P), (1.0, {}))
        self.assertEqual(Q.qb_upgrade_adj("RB", 10.0, {}, self.P), (1.0, {}))
        self.assertEqual(Q.qb_upgrade_adj("RB", None, {"qb_good_delta": 0.2}, self.P), (1.0, {}))
        m, _ = Q.qb_upgrade_adj("RB", 10.0, {"qb_good_delta": -0.9}, self.P)
        self.assertEqual(m, 0.85)

    @needs_assets("data/qb_upgrade_params.json")
    def test_live_params_file(self):
        p = json.loads(Q.UPGRADE_PARAMS.read_text())
        self.assertIn("threshold", p)
        for pos in ("RB", "WR", "TE"):
            for side in ("up", "down"):
                q = p["positions"][pos].get(side)
                if q:
                    self.assertIn("apply", q)
                    self.assertLessEqual(abs(q["b"]), abs(q["b_raw"]) + 1e-9)   # shrunk toward 0

    def test_row_factors_names(self):
        qq = Q.QBQuality(world(), {})
        f = Q.row_factors(qq, S, 8, {"pos": "WR", "team": "BAD", "exp_targets": 8.0}, ELITE, {BAD: 30.0})
        self.assertEqual((f["qb_name"], f["qb_behind_name"]), ("Elite", "Bad"))


PBP = """season_type,week,posteam,defteam,play_type,fixed_drive,fixed_drive_result,yardline_100,series,series_success,two_point_attempt,aborted_play,qb_dropback,qb_spike,passer_id,passer_player_id,rusher_player_id,passer_player_name,rusher_player_name,sack,pass_attempt,complete_pass,passing_yards,pass_touchdown,interception,qb_epa,epa,success,first_down,touchdown,fumble_lost,yards_gained,air_yards,cpoe,receiver_player_id
REG,1,AAA,BBB,pass,1,Touchdown,30,1,1,0,0,1,0,QB1,QB1,NA,Q.One,NA,0,1,1,30,1,0,2.5,2.5,1,1,1,0,30,25,20.0,WR1
REG,1,AAA,BBB,pass,1,Touchdown,75,1,1,0,0,1,0,QB1,QB1,NA,Q.One,NA,1,1,0,0,0,0,-1.5,-1.5,0,0,0,0,-7,NA,NA,NA
REG,1,AAA,BBB,run,1,Touchdown,68,1,1,0,0,0,0,NA,NA,RB1,NA,R.B,0,0,0,NA,0,0,0.3,0.3,1,0,0,0,7,NA,NA,NA
REG,1,AAA,BBB,pass,2,Punt,70,2,0,0,0,1,0,QB1,QB1,NA,Q.One,NA,0,1,0,0,0,1,-3.0,-3.0,0,0,0,0,0,12,-30.0,WR2
PRE,1,AAA,BBB,pass,1,Touchdown,30,1,1,0,0,1,0,QB1,QB1,NA,Q.One,NA,0,1,1,30,1,0,2.5,2.5,1,1,1,0,30,25,20.0,WR1
"""


class TestAggregate(unittest.TestCase):
    def test_aggregate(self):
        out = Q.aggregate_pbp(io.StringIO(PBP), {"pass_yd": 0.04, "pass_td": 6, "pass_int": -2, "pass_sack": -1})
        e = out["1|AAA"]
        self.assertEqual(e["opp"], "BBB")
        q = dict(zip(Q.QF, e["qbs"]["QB1"][1:]))
        t = dict(zip(Q.TF, e["team"]))
        self.assertEqual(q["db"], 3)       # preseason play ignored
        self.assertEqual(q["att"], 2)      # the sack is not an attempt
        self.assertEqual(q["sack"], 1)
        self.assertEqual(q["tgt"], 2)
        self.assertAlmostEqual(q["rec_pts"], 1 + 3.0 + 6)
        self.assertAlmostEqual(q["pdb_pts"], 0.04 * 30 + 6 - 1 - 2)
        self.assertEqual(q["to"], 1)
        self.assertEqual(t["plays"], 4)
        self.assertEqual(t["drives"], 2)
        self.assertEqual(t["pts"], 7)
        self.assertEqual(t["series"], 2)
        self.assertEqual(t["series_succ"], 1)
        games = Q.games_from_pbp({S: out})
        self.assertEqual(games[(S, 1, "AAA")]["qbs"]["QB1"]["db"], 3)


if __name__ == "__main__":
    unittest.main()
