"""Offline tests for our own component QB projection (scripts/qb_proj.py).

Synthetic data only, no network.
    python -m unittest tests.test_qb_proj -v
"""
import io
import json
import random
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import qb_proj as Q  # noqa: E402

SCORING = {"pass_yd": 0.04, "pass_td": 6.0, "pass_int": -2.0, "pass_int_td": -4.0, "pass_sack": -1.0,
           "pass_cmp_40p": 1.0, "pass_td_40p": 1.0, "pass_td_50p": 1.0, "pass_2pt": 2.0, "rush_yd": 0.1,
           "rush_td": 6.0, "rush_40p": 1.0, "rush_td_40p": 1.0, "rush_td_50p": 1.0, "rush_2pt": 2.0,
           "fum_lost": -2.0, "bonus_pass_yd_400": 5.0}
TEAMS = ["AAA", "BBB", "CCC", "DDD", "EEE", "FFF"]
SEASONS = (2023, 2024, 2025, 2026)


def pvec(db=36, ypa=7.0, tdr=0.045, intr=0.022, sackr=0.065, scr=0.05):
    sack, sc = round(db * sackr), round(db * scr)
    att = db - sack - sc
    return [db, att, att * 0.65, att * ypa, att * tdr, att * tdr * 0.1, att * tdr * 0.05, att * intr,
            att * intr * 0.07, sack, sc, sc * 7, sc * 0.02, att * 0.02, 0.0]


def league(good_ypa=8.5, leaky="FFF", with_future=False):
    """Six teams, a QB each (AAA's is good), four seasons of 17 games, round-robin opponents.
    FFF's defense allows 30% more yards per attempt."""
    rnd = random.Random(7)
    pbp, schedule, stats = {}, [], {}
    for s in SEASONS:
        qb, run, de = {}, {}, {}
        last = 18 if s < 2026 else 12
        for w in range(1, last + 1):
            order = TEAMS[:]
            rnd.shuffle(order)
            for a, b in zip(order[::2], order[1::2]):
                schedule.append({"season": str(s), "week": str(w), "home_team": a, "away_team": b,
                                 "spread_line": "0", "total_line": "44", "gameday": "2026-09-13", "gametime": "13:00"})
                if s == 2026 and w >= 12 and not with_future:
                    continue          # not played yet
                for t, o in ((a, b), (b, a)):
                    ypa = good_ypa if t == "AAA" else 6.8
                    if o == leaky:
                        ypa *= 1.3
                    v = pvec(ypa=ypa)
                    qb[f"{w}|{t}"] = {f"QB-{t}": v}
                    run[f"{w}|{t}"] = {f"QB-{t}": [3, 12, 0.1, 0.05, 0, 0]}
                    d = de.setdefault(f"{w}|{o}", [0.0] * len(Q.D))
                    for k, val in (("db", v[0]), ("att", v[1]), ("yds", v[3]), ("td", v[4]), ("int", v[7]),
                                   ("sack", v[9]), ("scr", v[10])):
                        d[Q.D.index(k)] += val
        pbp[s] = {"qb": qb, "run": run, "def": de}
        stats[s] = []
    return pbp, stats, schedule


def projector(**kw):
    pbp, stats, schedule = league(**kw)
    return Q.QBProjector(pbp, stats, schedule, SCORING, starter=lambda t, s, w: f"QB-{t}")


def opponent(pj, team, s=2026, w=12):
    return pj.games[(s, w, team)][0]


class Aggregate(unittest.TestCase):
    def test_box_score_from_play_by_play(self):
        head = ("season_type,week,posteam,defteam,play_type,qb_dropback,qb_spike,qb_kneel,qb_scramble,sack,pass_attempt,"
                "complete_pass,pass_touchdown,interception,return_touchdown,rush_attempt,rush_touchdown,two_point_attempt,"
                "yards_gained,passer_id,passer_player_id,rusher_player_id,qb_epa,epa\n")
        rows = [
            "REG,1,AAA,BBB,pass,1,0,0,0,0,1,1,1,0,0,0,0,0,45,Q1,Q1,NA,1.2,1.2",    # 45-yard TD: td40, cmp40
            "REG,1,AAA,BBB,pass,1,0,0,0,1,0,0,0,0,0,0,0,0,-7,Q1,Q1,NA,-1.0,-1.0",   # sack
            "REG,1,AAA,BBB,run,1,0,0,1,0,0,0,0,0,0,1,0,0,12,Q1,NA,Q1,0.5,0.5",      # scramble
            "REG,1,AAA,BBB,pass,1,0,0,0,0,1,0,0,1,1,0,0,0,0,Q1,Q1,NA,-3.0,-3.0",    # pick-six
            "REG,1,AAA,BBB,run,0,0,1,0,0,0,0,0,0,0,1,0,0,-1,NA,NA,Q1,0,0",          # kneel: in his rushing line
            "REG,1,AAA,BBB,run,0,0,0,0,0,0,0,0,0,0,1,1,0,3,NA,NA,R9,0.1,0.1",       # an RB's run: dropped
            "REG,1,AAA,BBB,no_play,1,0,0,0,0,1,1,0,0,0,0,0,0,30,Q1,Q1,NA,1,1",      # wiped out by a penalty
            "REG,1,AAA,BBB,pass,1,0,0,0,0,1,1,0,0,0,0,0,1,2,Q1,Q1,NA,0,0",          # two-point try
        ]
        out = Q.aggregate(io.StringIO(head + "\n".join(rows) + "\n"))
        p = dict(zip(Q.P, out["qb"]["1|AAA"]["Q1"]))
        self.assertEqual((p["db"], p["att"], p["cmp"], p["yds"], p["td"], p["td40"], p["td50"]), (4, 2, 1, 45, 1, 1, 0))
        self.assertEqual((p["int"], p["pick6"], p["sack"], p["scr"], p["scr_yds"], p["cmp40"]), (1, 1, 1, 1, 12, 1))
        self.assertEqual(out["run"]["1|AAA"], {"Q1": [1.0, -1.0, 0.0, 0.0, 0.0, 0.0]})
        d = dict(zip(Q.D, out["def"]["1|BBB"]))
        self.assertEqual((d["db"], d["att"], d["yds"], d["sack"], d["int"]), (4, 2, 45, 1, 1))


class Projection(unittest.TestCase):
    def setUp(self):
        self.pj = projector()

    def test_parts_are_league_scored_and_add_up(self):
        p = self.pj.project("QB-BBB", "BBB", 2026, 12)
        self.assertAlmostEqual(sum(p["parts"].values()), p["pts"], delta=0.02)
        self.assertAlmostEqual(p["parts"]["pass_yd"], 0.04 * p["stats"]["pass_yd"], delta=0.01)
        self.assertAlmostEqual(p["parts"]["pass_sack"], -p["stats"]["pass_sack"], delta=0.01)
        self.assertGreater(p["pts"], 5)

    def test_better_qb_projects_more(self):
        good = self.pj.project("QB-AAA", "AAA", 2026, 12)
        base = [self.pj.project(f"QB-{t}", t, 2026, 12) for t in TEAMS[1:]]
        # AAA's QB throws for 8.5 a try against 6.8 for the rest: more yards per attempt.
        self.assertGreater(good["stats"]["pass_yd"] / good["stats"]["pass_att"],
                           max(b["stats"]["pass_yd"] / b["stats"]["pass_att"] for b in base))

    def test_leaky_defense_raises_the_projection(self):
        # derived_qbstat on (owner, 28 Dec 2026: "Switch on all six") puts K_DEF at 12800 dropbacks of league evidence,
        # so a leaky defense still raises the projection but by less on this small league: the 1.05 bar is today's
        # K_DEF 400 (switch patched off), the direction is checked with the tree's switch.
        import derived_qbstat as DQ
        from unittest import mock
        for on, bar in ((False, 1.05), (DQ.ON, 1.0)):
            with mock.patch.object(DQ, "ON", on):
                pj = projector()
                t = next(t for t in TEAMS if t != "FFF" and t != "AAA")
                pj.project(f"QB-{t}", t, 2026, 12, raw=True)
                pj.games[(2026, 12, t)] = ("FFF", 0.0, 44.0)
                q = pj.project(f"QB-{t}", t, 2026, 12, raw=True)
                pj.games[(2026, 12, t)] = (next(x for x in TEAMS if x not in (t, "FFF")), 0.0, 44.0)
                r = pj.project(f"QB-{t}", t, 2026, 12, raw=True)
                self.assertGreater(q["stats"]["pass_yd"], r["stats"]["pass_yd"], on)
                self.assertGreater(q["opp_factor"]["yds"], bar, on)

    def test_implied_points_raise_touchdowns(self):
        pj = projector()
        t = "BBB"
        opp = opponent(pj, t)
        pj.games[(2026, 12, t)] = (opp, 7.0, 50.0)
        hi = pj.project(f"QB-{t}", t, 2026, 12, raw=True)
        pj.games[(2026, 12, t)] = (opp, -7.0, 38.0)
        lo = pj.project(f"QB-{t}", t, 2026, 12, raw=True)
        self.assertGreater(hi["stats"]["pass_td"], lo["stats"]["pass_td"])

    def test_backup_gets_a_share(self):
        pj = projector()
        # same history (played for another team), but not BBB's expected starter
        pj.qb["QB-X"] = [(gs, gw, "ZZZ", pv, rv) for gs, gw, _, pv, rv in pj.qb["QB-BBB"]]
        start = pj.project("QB-BBB", "BBB", 2026, 12)
        back = pj.project("QB-X", "BBB", 2026, 12)
        self.assertEqual((start["role"], back["role"]), ("starter", "backup"))
        self.assertLess(back["pts"], start["pts"])

    def test_no_history_falls_back_to_priors(self):
        p = self.pj.project("ROOKIE", "BBB", 2026, 12, raw=True)
        self.assertEqual(p["games"], 0)
        self.assertGreater(p["pts"], 0)

    def test_later_games_do_not_leak(self):
        before = projector().project("QB-BBB", "BBB", 2026, 12)
        # Week 12 itself is now "played" in the data, with monster games: must not change Week 12.
        pbp, stats, schedule = league(with_future=True)
        for k in list(pbp[2026]["qb"]):
            if k.startswith("12|"):
                pbp[2026]["qb"][k] = {q: pvec(db=60, ypa=12.0, tdr=0.1) for q in pbp[2026]["qb"][k]}
        later = Q.QBProjector(pbp, stats, schedule, SCORING, starter=lambda t, s, w: f"QB-{t}")
        self.assertEqual(later.project("QB-BBB", "BBB", 2026, 12)["pts"], before["pts"])


class AsOf(unittest.TestCase):
    """QBProjector.as_of: later weeks projected with only what was known at the origin week."""

    def test_as_of_ignores_games_after_the_origin(self):
        pbp, stats, schedule = league(with_future=True)
        for k in list(pbp[2026]["qb"]):
            if int(k.split("|")[0]) >= 10:   # weeks 10+ played as monster games
                pbp[2026]["qb"][k] = {q: pvec(db=60, ypa=12.0, tdr=0.1) for q in pbp[2026]["qb"][k]}
        full = Q.QBProjector(pbp, stats, schedule, SCORING, starter=lambda t, s, w: f"QB-{t}")
        v = full.as_of(2026, 10)
        clean = projector()   # the same league, weeks 12+ unplayed, weeks 10-11 normal
        # as of week 10 a week-12 projection knows neither week 10's nor week 11's monster games
        self.assertLess(v.project("QB-BBB", "BBB", 2026, 12)["pts"], full.project("QB-BBB", "BBB", 2026, 12)["pts"])
        # and week 10 itself is what the full projector says for week 10 (games before it only)
        self.assertAlmostEqual(v.project("QB-BBB", "BBB", 2026, 10)["pts"], full.project("QB-BBB", "BBB", 2026, 10)["pts"])
        self.assertTrue(clean.project("QB-BBB", "BBB", 2026, 10))

    def test_as_of_lines(self):
        pj = projector(with_future=True)
        v = pj.as_of(2026, 10)
        team = "AAA"
        self.assertIsNotNone(v.games[(2026, 11, team)][1])     # next week keeps its line
        self.assertIsNone(v.games[(2026, 12, team)][1])        # two weeks out: neutral
        self.assertIsNotNone(pj.games[(2026, 12, team)][1])    # the original is untouched
        self.assertEqual(len(pj.qb["QB-AAA"]), len(projector(with_future=True).qb["QB-AAA"]))


class FromUniverse(unittest.TestCase):
    def test_qb_projection_api_offline(self):
        import qb_context
        pbp, stats, schedule = league()
        with tempfile.TemporaryDirectory() as tmp:
            for s, agg in pbp.items():
                (Path(tmp) / f"qbproj_pbp_{s}.json").write_text(json.dumps(agg))

            class F:
                cache_dir = Path(tmp)

                def _csv(self, *a, **k):
                    raise OSError("offline")

            class U:
                f = F()
                raw = {s: {"player_weeks": [], "injuries": []} for s in SEASONS}
                scoring = SCORING
                current = 2026
            U.schedule = schedule
            # qb_context needs its own cache: give every team its QB as the last-game starter.
            for s, agg in pbp.items():
                (Path(tmp) / f"qbctx_pbp_{s}.json").write_text(json.dumps(
                    {k: {q: [q, v[0], 0.0] for q, v in m.items()} for k, m in agg["qb"].items()}))
            qb_context._CACHE.pop(id(U), None)
            Q._CACHE.pop(id(U), None)
            out = Q.qb_projection(U, 2026, 12)
            self.assertEqual(set(out), {f"QB-{t}" for t in TEAMS})
            self.assertTrue(all(p["role"] == "starter" and p["pts"] > 0 for p in out.values()))
            self.assertEqual(Q.qb_value(U, 2026, 12, "QB-BBB", "BBB")["pts"], out["QB-BBB"]["pts"])


class Passing(unittest.TestCase):
    """Options studied in scripts/qb_pass_eval.py (reports/qb_passing.md)."""

    def setUp(self):
        self.saved = {k: getattr(Q, k) for k in ("BACKUP_STAT", "DRIFT_K", "YDS_IMPLIED_EXP", "HALF_LIFE")}

    def tearDown(self):
        for k, v in self.saved.items():
            setattr(Q, k, v)

    def test_weighted_median(self):
        self.assertEqual(Q._wmedian([(0.0, 1), (1.0, 1), (5.0, 1)]), 1.0)
        self.assertEqual(Q._wmedian([(0.0, 3), (1.0, 1), (5.0, 1)]), 0.0)
        self.assertEqual(Q._wmedian([(0.0, 1), (2.0, 10)]), 2.0)

    def _with_backups(self):
        """Every team has a backup who, in 2023-25, mostly comes in only to kneel and once in
        a while plays a full game: the typical backup line is near zero."""
        pbp, stats, schedule = league()
        rnd = random.Random(3)
        for s in (2023, 2024, 2025):
            for key in list(pbp[s]["qb"]):
                team = key.split("|")[1]
                if rnd.random() < 0.15:
                    pbp[s]["qb"][key][f"BK-{team}"] = pvec(db=34, ypa=6.5)
                else:
                    pbp[s]["run"][key][f"BK-{team}"] = [2, -2, 0, 0, 0, 0]
        return Q.QBProjector(pbp, stats, schedule, SCORING, starter=lambda t, s, w: f"QB-{t}")

    def test_median_backup_share_is_below_the_mean_share(self):
        Q.BACKUP_STAT = "mean"
        mean = self._with_backups().calibration(2026)["_backup_share"]["all"]
        Q.BACKUP_STAT = "median"
        pj = self._with_backups()
        med = pj.calibration(2026)["_backup_share"]["all"]
        self.assertLess(med, mean)
        self.assertLess(med, 0.1)        # most backups who got in only knelt
        self.assertGreater(mean, 0.05)   # the full games pull the mean share up
        back = pj.project("BK-BBB", "BBB", 2026, 12)
        self.assertEqual(back["role"], "backup")
        self.assertLess(back["pts"], pj.project("QB-BBB", "BBB", 2026, 12)["pts"])

    def test_own_value_hook(self):
        self.assertEqual(Q.own_value({"pos": "QB", "qb_start": 1.0, "qb_own": 3.0}, 18.0), 18.0)
        self.assertEqual(Q.own_value({"pos": "QB", "qb_start": 0.0, "qb_own": 3.0}, 9.0), 3.0)
        self.assertEqual(Q.own_value({"pos": "QB", "qb_start": 0.0, "qb_own": -1.0}, 9.0), 0.0)
        self.assertEqual(Q.own_value({"pos": "QB", "qb_start": 0.0}, 9.0), 9.0)      # nothing to use
        self.assertEqual(Q.own_value({"pos": "WR", "qb_start": 0.0, "qb_own": 3.0}, 9.0), 9.0)

    def test_components_add_up(self):
        p = projector().project("QB-BBB", "BBB", 2026, 12)
        c = Q.component_points(p)
        self.assertEqual(set(c), set(Q.COMPONENTS))
        self.assertAlmostEqual(sum(c.values()), p["pts"], delta=0.05)
        self.assertEqual(sum(Q.component_points(None, 14.0).values()), 14.0)

    def test_yards_scale_with_implied_points_only_when_on(self):
        pj = projector()
        opp = opponent(pj, "BBB")
        out = {}
        for e in (0.0, 1.0):
            Q.YDS_IMPLIED_EXP = e
            for sp, tot in ((7.0, 50.0), (-7.0, 38.0)):
                pj.games[(2026, 12, "BBB")] = (opp, sp, tot)
                p = pj.project("QB-BBB", "BBB", 2026, 12, raw=True)
                out[(e, sp)] = p["stats"]["pass_yd"] / p["stats"]["pass_att"]
        self.assertAlmostEqual(out[(0.0, 7.0)], out[(0.0, -7.0)], places=6)
        self.assertGreater(out[(1.0, 7.0)], out[(1.0, -7.0)] * 1.2)

    def test_season_drift_is_point_in_time(self):
        Q.DRIFT_K = 16.0
        before = projector().project("QB-BBB", "BBB", 2026, 12)
        pbp, stats, schedule = league(with_future=True)
        for k in list(pbp[2026]["qb"]):
            if int(k.split("|")[0]) >= 12:
                pbp[2026]["qb"][k] = {q: pvec(db=60, ypa=12.0, tdr=0.1) for q in pbp[2026]["qb"][k]}
        later = Q.QBProjector(pbp, stats, schedule, SCORING, starter=lambda t, s, w: f"QB-{t}")
        self.assertEqual(later.project("QB-BBB", "BBB", 2026, 12)["pts"], before["pts"])
        dr = later.drift(2026, 12)
        self.assertTrue(dr and all(0.7 < v < 1.3 for v in dr.values()))   # stationary league: near 1

    def test_recency_decay_weights_recent_games_more(self):
        pj = projector()
        Q.HALF_LIFE = None
        flat = pj.project("QB-BBB", "BBB", 2026, 12, raw=True)["stats"]["pass_yd"]
        # his latest game was a monster: with a half-life it moves the projection more
        q = pj.qb["QB-BBB"]
        last = max(range(len(q)), key=lambda i: (q[i][0], q[i][1]) if (q[i][0], q[i][1]) < (2026, 12) else (0, 0))
        gs, gw, t, pv, rv = q[last]
        q[last] = (gs, gw, t, pvec(db=60, ypa=12.0), rv)
        pj._prior.clear(); pj._vol.clear()
        flat2 = pj.project("QB-BBB", "BBB", 2026, 12, raw=True)["stats"]["pass_yd"]
        Q.HALF_LIFE = 4
        decayed = pj.project("QB-BBB", "BBB", 2026, 12, raw=True)["stats"]["pass_yd"]
        self.assertGreater(flat2, flat)
        self.assertGreater(decayed, flat2)


if __name__ == "__main__":
    unittest.main()
