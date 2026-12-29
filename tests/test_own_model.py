"""Offline tests for scripts/own_model.py: our own projection never reads Sleeper's
projection, is point-in-time, predicts the median at the scored positions, matches
its numpy twin (own_model_eval.fit_np), and the switch defaults off. Synthetic data,
no network.
    python -m unittest tests.test_own_model -v
"""
import copy
import math
import json
import random
import statistics
import sys
import tempfile
import unittest
from unittest import mock  # noqa: E402
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import own_model as OM  # noqa: E402

try:  # the evaluation harness is offline (numpy); the runtime stays stdlib
    import numpy as np
    import calibrate as C  # noqa: E402
    import own_model_eval as E  # noqa: E402
except ImportError:
    np = C = E = None
NEEDS_NUMPY = unittest.skipIf(E is None, "numpy not installed")

TEAMS = [f"T{i}" for i in range(8)]


def synth(seasons=(2024, 2025), weeks=range(2, 12), seed=5):
    """Rows for every position; actual depends on our factors only, skewed like
    fantasy points. Each row also carries a Sleeper projection that is *very*
    informative (actual + small noise), so any leak would change the fit."""
    rnd = random.Random(seed)
    ernd = random.Random(seed + 1000)
    rows = []
    for s in seasons:
        for w in weeks:
            for i in range(96):
                pos = ("RB", "WR", "TE", "QB", "K", "DEF")[i % 6]
                vol = rnd.uniform(1, 18)
                sig = rnd.gauss(0, 1)
                played = rnd.random() > 0.05
                act = max(0.0, (0.8 * vol + 2 * sig + rnd.gauss(0, 3))) if played else None
                if act is not None:
                    act = round(act ** 1.25 / 2.0, 2)          # skewed: median < mean
                r = {"season": s, "week": w, "pos": pos, "team": TEAMS[i % 8], "sleeper_id": f"p{i}",
                     "name": f"P{i}", "vol": vol, "recent": vol + rnd.gauss(0, 2), "xfp": vol + rnd.gauss(0, 2),
                     "model": vol, "implied": 22 + sig, "opp_implied": 22 - sig, "om_xpts": vol + sig,
                     "qb_own": vol, "qb_start": 0.0 if i % 30 == 3 else 1.0, "p_play": 1.0,
                     "played": played, "actual": act,
                     "sleeper": (act if act is not None else 0.0) + rnd.gauss(0, 0.3)}
                if pos in OM.SKILL:      # expert ranks, informative on purpose, from a fresh scrape (RankGate)
                    rk = max(1, int(70 - 3.5 * vol + ernd.gauss(0, 8)))
                    lr = math.log(min(rk, 90))
                    for kind in ("wk", "ros"):
                        r.update({f"ecr_{kind}_l": lr, f"ecr_{kind}_l2": lr * lr,
                                  f"ecr_{kind}_inv": math.exp(-lr), f"ecr_{kind}_na": 0.0})
                    r.update({"ecr_pre_l": lr, "ecr_pre_na": 0.0, "ecr_pre_fade": lr / (1 + w / 4)})
                    if pos == "RB":
                        r["om_rb_esh"] = math.exp(-lr)
                    r[OM.ECR_AGE] = 2
                rows.append(r)
    return rows


def poison(rows, seed=11):
    """Every Sleeper-projection field replaced with garbage (and a few new ones added)."""
    rnd = random.Random(seed)
    out = copy.deepcopy(rows)
    for r in out:
        r["sleeper"] = rnd.uniform(-500, 500)
        r["sleeper_pts"] = rnd.uniform(-500, 500)
        r["sleeper_proj_raw"] = rnd.uniform(-500, 500)
    return out


class NoSleeper(unittest.TestCase):
    def test_clean_row_drops_every_sleeper_projection_field(self):
        r = {"sleeper": 9.0, "sleeper_pts": 9.0, "Sleeper_proj": 1, "sleeper_id": "123", "vol": 4.0}
        c = OM.clean_row(r)
        self.assertEqual(c, {"sleeper_id": "123", "vol": 4.0})

    def test_no_input_is_a_sleeper_field(self):
        for pos, names in OM.FEATURES.items():
            for n in names:
                self.assertFalse(OM.is_sleeper_field(n), (pos, n))
                for alt in OM.FALLBACK.get(n, ()):
                    self.assertFalse(OM.is_sleeper_field(alt), (pos, n, alt))

    def test_poisoned_sleeper_fields_change_nothing(self):
        rows = synth()
        bad = poison(rows)
        s, w = 2025, 8
        tr = [r for r in rows if r["season"] < s or r["week"] < w]
        tb = [r for r in bad if r["season"] < s or r["week"] < w]
        good, evil = OM.OwnModels(tr, s), OM.OwnModels(tb, s)
        test = [(a, b) for a, b in zip(rows, bad) if a["season"] == s and a["week"] == w]
        self.assertGreater(len(test), 50)
        for a, b in test:
            va, ca = good.predict(a)
            vb, cb = evil.predict(b)
            self.assertEqual(va, vb)
            self.assertEqual(ca, cb)
            self.assertFalse(any(OM.is_sleeper_field(c["factor"]) for c in ca))

    def test_missing_input_never_falls_back_to_sleeper(self):
        r = {"pos": "QB", "sleeper": 30.0}           # no recent, no xfp: our defaults, not Sleeper's 30
        x = OM.vector(r, ["xfp", "recent", "qb_own"])
        self.assertEqual(x, [0.0, 0.0, 0.0])


class PointInTime(unittest.TestCase):
    def _hist(self, extra_week=None, mate_weeks=()):
        pw = []
        for w in range(1, 9):
            pw.append({"player_id": "g1", "position": "RB", "season": "2025", "week": str(w), "season_type": "REG",
                       "team": "T0", "carries": "15", "rushing_yards": "70", "rushing_tds": "1", "targets": "3",
                       "receptions": "2", "receiving_yards": "15", "receiving_tds": "0",
                       "fantasy_points_ppr": "16.5", "passing_tds": "0"})
        if extra_week:
            pw.append(dict(pw[0], week=str(extra_week), fantasy_points_ppr="60", carries="40"))
        pw += [dict(pw[0], player_id="mate", week=str(w)) for w in mate_weeks]   # the team played without g1
        sched = [{"season": "2025", "week": str(w), "game_type": "REG", "home_team": "T0", "away_team": "T1"}
                 for w in range(1, 18)]
        return OM.History({2025: pw}, sched)

    def test_history_uses_only_earlier_weeks(self):
        a = self._hist().features("g1", 2025, 6, "RB", "T0")
        b = self._hist(extra_week=6).features("g1", 2025, 6, "RB", "T0")   # week 6's own game, and later
        c = self._hist(extra_week=10).features("g1", 2025, 6, "RB", "T0")
        self.assertEqual(a, b)
        self.assertEqual(a, c)
        self.assertEqual(a["om_g"], 5.0)
        self.assertAlmostEqual(a["om_ppg"], 16.5)

    def test_games_missed_in_a_row(self):
        f = self._hist(mate_weeks=(9, 10)).features("g1", 2025, 11, "RB", "T0")   # last game week 8: missed 9 and 10
        self.assertEqual(f["om_miss"], 2.0)
        self.assertEqual(f["om_back"], 1.0)

    def test_availability_moves_volume_to_those_left(self):
        h = OM.History({2025: [
            {"player_id": g, "position": "RB", "season": "2025", "week": str(w), "season_type": "REG", "team": "T0",
             "carries": c, "rushing_yards": "50", "rushing_tds": "0", "targets": "2", "receptions": "1",
             "receiving_yards": "5", "receiving_tds": "0", "fantasy_points_ppr": "8", "passing_tds": "0"}
            for w in range(1, 5) for g, c in (("a", "15"), ("b", "5"))]},
            [{"season": "2025", "week": str(w), "game_type": "REG", "home_team": "T0", "away_team": "T1"}
             for w in range(1, 10)])

        def rows(p_a):
            return [{"season": 2025, "week": 5, "pos": "RB", "team": "T0", "gsis": "a", "p_play": p_a},
                    {"season": 2025, "week": 5, "pos": "RB", "team": "T0", "gsis": "b", "p_play": 1.0}]
        healthy = OM.add_fields(rows(1.0), h)
        out = OM.add_fields(rows(0.0), h)
        self.assertAlmostEqual(healthy[1]["om_csh"], 0.25)
        self.assertAlmostEqual(out[1]["om_csh"], 1.0)           # the lead back is out: b takes his carries
        self.assertAlmostEqual(out[0]["om_csh"], 0.75)          # a's value is "if he plays"
        self.assertEqual(out[1]["om_lead"], 1.0)
        for r in out:
            self.assertNotIn("_f", r)

    def test_ensure_fields_fills_only_missing_weeks(self):
        h = self._hist()
        rows = [{"season": 2025, "week": 6, "pos": "RB", "team": "T0", "sleeper_id": "s1", "p_play": 1.0},
                {"season": 2025, "week": 7, "pos": "RB", "team": "T0", "sleeper_id": "s1", "p_play": 1.0,
                 **{n: 1.0 for n in OM.FEATURES["RB"] if n.startswith("om_")}, "om_shr": 99.0,
                 OM.FIELDS_VERSION_ROW: OM.FIELDS_VERSION}]
        n = OM.ensure_fields(rows, h, lambda r: {"s1": "g1"}.get(r["sleeper_id"]))
        self.assertEqual(n, 1)
        self.assertEqual(rows[0]["om_g"], 5.0)
        self.assertEqual(rows[1]["om_shr"], 99.0)

    def test_ensure_fields_refills_rows_without_a_newer_input(self):
        """If a form / conditional / QB-change field becomes an input, rows packed without it are refilled."""
        from unittest import mock
        rows = [{"season": 2025, "week": 7, "pos": "RB", "team": "T0", "sleeper_id": "s1", "p_play": 1.0, "om_shr": 99.0,
                 OM.FIELDS_VERSION_ROW: OM.FIELDS_VERSION}]
        with mock.patch.dict(OM.FEATURES, {"RB": OM.FEATURES["RB"] + ["om_ewp2"]}):
            n = OM.ensure_fields(rows, self._hist(), lambda r: {"s1": "g1"}.get(r["sleeper_id"]))
        self.assertEqual(n, 1)
        self.assertIn("om_ewp2", rows[0])

    def test_fit_uses_only_rows_he_played(self):
        rows = synth()
        s = 2025
        tr = [r for r in rows if r["season"] < s or r["week"] < 6]
        m1 = OM.fit(tr, "RB", s)
        changed = copy.deepcopy(tr)
        for r in changed:
            if not r["played"]:
                r["actual"] = 99.0          # never trained on: he didn't play
        m2 = OM.fit(changed, "RB", s)
        self.assertEqual(m1["beta"], m2["beta"])


def _stat(g, pos, w, tgt=0, car=0, ppr=None, att=0, season="2026", team="T0"):
    return {"player_id": g, "position": pos, "season": season, "week": str(w), "season_type": "REG", "team": team,
            "carries": str(car), "rushing_yards": str(4 * car), "rushing_tds": "0", "targets": str(tgt),
            "receptions": str(tgt * 0.6), "receiving_yards": str(8 * tgt), "receiving_tds": "0",
            "fantasy_points_ppr": str(ppr if ppr is not None else 1.4 * tgt + 0.4 * car), "passing_tds": "0",
            "attempts": str(att)}


def _sched(weeks=range(1, 14), season="2026"):
    return [{"season": season, "week": str(w), "game_type": "REG", "home_team": "T0", "away_team": "T1"} for w in weeks]


class TeammateAbsence(unittest.TestCase):
    """The Okonkwo case (Week 12 of 2026): McLaurin out since Week 8. With the WR1 out again this
    week, the TE's share comes from the games he played without him (shrunk toward the pro-rata
    share by COND_K games); with the WR1 back, it is the plain pro-rata share."""

    def _hist(self, extra=()):
        pw = []
        for w in range(1, 8):          # all three play: WR1 10 targets, WR2 6, TE 4
            pw += [_stat("wr1", "WR", w, 10), _stat("wr2", "WR", w, 6), _stat("te", "TE", w, 4)]
        for w in range(8, 12):         # WR1 out: the TE gets 7
            pw += [_stat("wr2", "WR", w, 8), _stat("te", "TE", w, 7)]
        pw += list(extra)
        return OM.History({2026: pw}, _sched())

    def _rows(self, p_wr1):
        return [{"season": 2026, "week": 12, "pos": "WR", "team": "T0", "gsis": "wr1", "p_play": p_wr1},
                {"season": 2026, "week": 12, "pos": "WR", "team": "T0", "gsis": "wr2", "p_play": 1.0},
                {"season": 2026, "week": 12, "pos": "TE", "team": "T0", "gsis": "te", "p_play": 1.0}]

    def test_conditional_share_uses_games_without_the_absent_teammate(self):
        out = {r["gsis"]: r for r in OM.add_fields(self._rows(0.0), self._hist())}
        te = out["te"]
        self.assertEqual(te["om_cond_n"], 4.0)                       # weeks 8-11
        cond = 7 / 15                                                 # his share without the WR1
        self.assertAlmostEqual(te["om_tsh_c"], (4 * cond + OM.COND_K * te["om_tsh"]) / (4 + OM.COND_K))
        self.assertGreater(te["om_xtgt_c"], te["om_xtgt"] * 0.99)
        self.assertAlmostEqual(te["om_cond_dx"], te["om_xpts_c"] - te["om_xpts"])
        back = {r["gsis"]: r for r in OM.add_fields(self._rows(1.0), self._hist())}["te"]
        self.assertEqual(back["om_cond_n"], 0.0)                     # WR1 back: no conditional games
        self.assertEqual(back["om_tsh_c"], back["om_tsh"])

    def test_conditional_share_is_point_in_time(self):
        a = OM.add_fields(self._rows(0.0), self._hist())
        b = OM.add_fields(self._rows(0.0), self._hist([_stat("te", "TE", 12, 20), _stat("wr2", "WR", 12, 1),
                                                        _stat("te", "TE", 13, 20)]))
        for x, y in zip(a, b):
            self.assertEqual(x, y)


class Form(unittest.TestCase):
    def _hist(self, extra=()):
        pts = [5, 5, 5, 5, 5, 5, 20, 20]                   # a purple patch in weeks 7-8
        pw = [_stat("p", "WR", w + 1, 6, ppr=v) for w, v in enumerate(pts)] + list(extra)
        return OM.History({2026: pw}, _sched())

    def test_form_inputs_are_point_in_time(self):
        a = self._hist().features("p", 2026, 9, "WR", "T0")
        b = self._hist([_stat("p", "WR", 9, 6, ppr=50), _stat("p", "WR", 10, 6, ppr=50)]).features("p", 2026, 9, "WR", "T0")
        for k in OM._FORM:
            self.assertIn(k, a)
            self.assertEqual(a[k], b[k], k)

    def test_short_half_life_follows_the_latest_games(self):
        f = self._hist().features("p", 2026, 9, "WR", "T0")
        self.assertGreater(f["om_ewp1"], f["om_ewp2"])
        self.assertGreater(f["om_ewp2"], f["om_ewp4"])
        self.assertGreater(f["om_ewp4"], f["om_ppg"])        # season mean 8.75
        self.assertGreater(f["om_dev2"], 0)
        self.assertEqual(f["om_hot"], 1.0)                    # 2 of the last 3 above his level, 1 below
        self.assertAlmostEqual(OM._ew([0, 10], 1), 10 / 1.5)


class QBChange(unittest.TestCase):
    def _hist(self, qb2_starts=()):
        pw = [_stat("qb1", "QB", w, att=35) for w in range(1, 11)]
        pw += [_stat("qb2", "QB", w, att=30) for w in qb2_starts]
        pw += [_stat("wr", "WR", w, 7) for w in range(1, 11)]
        return OM.History({2026: pw}, _sched())

    def _rows(self, starter, delta=None):
        rows = [{"season": 2026, "week": 11, "pos": "QB", "team": "T0", "gsis": q, "p_play": 1.0,
                 "qb_start": 1.0 if q == starter else 0.0} for q in ("qb1", "qb2")]
        wr = {"season": 2026, "week": 11, "pos": "WR", "team": "T0", "gsis": "wr", "p_play": 1.0}
        if delta is not None:
            wr["qb_good_delta"] = delta
        return rows + [wr]

    def test_new_starter_flag(self):
        wr = OM.add_fields(self._rows("qb2", -0.2), self._hist())[-1]
        self.assertEqual(wr["om_newqb"], 1.0)                 # his first start for them
        self.assertAlmostEqual(wr["om_qbdown"], 0.2)
        wr = OM.add_fields(self._rows("qb2"), self._hist(qb2_starts=(8,)))[-1]
        self.assertEqual(wr["om_newqb"], 0.0)                 # started week 8: not new
        self.assertEqual(wr["om_qbdown"], 0.0)
        wr = OM.add_fields(self._rows("qb1", 0.1), self._hist())[-1]
        self.assertEqual(wr["om_newqb"], 0.0)
        self.assertEqual(wr["om_qbdown"], 0.0)                # an upgrade is not a downgrade

    def test_new_starter_is_point_in_time(self):
        a = OM.add_fields(self._rows("qb2"), self._hist())[-1]
        b = OM.add_fields(self._rows("qb2"), self._hist(qb2_starts=(11, 12)))[-1]   # this week's start, and later
        self.assertEqual(a["om_newqb"], b["om_newqb"])


class DefenseNewQB(unittest.TestCase):
    """Research 28 Nov 2026: a defense facing a new starter who is a career backup or late pick
    (under 16 career starts, pick 101+ or undrafted) gets def_nq_late, an own_model DEF input."""

    def _hist(self, backup_starts=(), draft=None):
        pw = [_stat("qb1", "QB", w, att=35, team="T1") for w in range(1, 11) if w not in backup_starts]
        pw += [_stat("qb2", "QB", w, att=30, team="T1") for w in backup_starts]
        return OM.History({2026: pw}, _sched(), draft or {})

    def _rows(self, starter, opp_qb=None):
        rows = [{"season": 2026, "week": 11, "pos": "QB", "team": "T1", "gsis": q, "p_play": 1.0,
                 "qb_start": 1.0 if q == starter else 0.0} for q in ("qb1", "qb2")]
        d = {"season": 2026, "week": 11, "pos": "DEF", "team": "T0", "p_play": 1.0}
        if opp_qb:
            d["opp_qb"] = opp_qb
        return rows + [d]

    def test_input_and_tiers(self):
        self.assertIn("def_nq_late", OM.FEATURES["DEF"])
        with mock.patch.object(OM.DK, "ON", False):        # today's NQ_VET_STARTS 16
            self.assertEqual(OM.qb_tier(None, 0), "late")
            self.assertEqual(OM.qb_tier(150, 3), "late")
            self.assertEqual(OM.qb_tier(80, 3), "mid")
            self.assertEqual(OM.qb_tier(4, 0), "r1")            # a high-pick rookie isn't a career backup
            self.assertEqual(OM.qb_tier(250, 40), "vet")        # nor is a veteran with 16+ starts
        # shipped (derived_kdef on, owner 28 Dec 2026): NQ_VET_STARTS 1, one career start makes a veteran
        self.assertEqual((OM.qb_tier(None, 0), OM.qb_tier(150, 3), OM.qb_tier(4, 0)), ("late", "vet", "r1"))

    def test_career_backup_first_start(self):
        d = OM.add_fields(self._rows("qb2"), self._hist())[-1]
        self.assertEqual((d["def_nq"], d["def_nq_late"], d["def_nq_r1"]), (1.0, 1.0, 0.0))
        # a high pick: new, but not the backup tier
        d = OM.add_fields(self._rows("qb2"), self._hist(draft={"qb2": (2026, 3)}))[-1]
        self.assertEqual((d["def_nq"], d["def_nq_late"], d["def_nq_r1"]), (1.0, 0.0, 1.0))
        # the usual starter: nothing
        d = OM.add_fields(self._rows("qb1"), self._hist())[-1]
        self.assertEqual((d["def_nq"], d["def_nq_late"]), (0.0, 0.0))
        # he started one of the last six games: not new
        d = OM.add_fields(self._rows("qb2"), self._hist(backup_starts=(9,)))[-1]
        self.assertEqual(d["def_nq_late"], 0.0)

    def test_live_starter_and_point_in_time(self):
        # qb_context's expected starter on the DEF row (live) beats the QB rows' flag
        d = OM.add_fields(self._rows("qb1", opp_qb="qb2"), self._hist())[-1]
        self.assertEqual(d["def_nq_late"], 1.0)
        # his start this week (and later) doesn't change the field
        a = OM.add_fields(self._rows("qb2"), self._hist())[-1]
        b = OM.add_fields(self._rows("qb2"), self._hist(backup_starts=(11, 12)))[-1]
        self.assertEqual(a["def_nq_late"], b["def_nq_late"])
        # no known starter or opponent: zeros
        d = OM.add_fields([{"season": 2026, "week": 11, "pos": "DEF", "team": "T0"}], self._hist())[-1]
        self.assertEqual(d["def_nq_late"], 0.0)
        d = OM.add_fields([{"season": 2026, "week": 13, "pos": "DEF", "team": "T5", "opp_qb": "qb2"}], self._hist())[-1]
        self.assertEqual(d["def_nq_late"], 0.0)

    def test_training_rows_refilled(self):
        r = {"season": 2026, "week": 11, "pos": "DEF", "team": "T0"}
        self.assertTrue(OM._missing(r))
        OM.add_fields([r], self._hist())
        self.assertFalse(OM._missing(r))


def _kick(g, w, made=(), missed=(), team="T0", season="2026"):
    return {"player_id": g, "position": "K", "season": season, "week": str(w), "season_type": "REG", "team": team,
            "fg_made_list": ";".join(str(d) for d in made), "fg_missed_list": ";".join(str(d) for d in missed),
            "fg_blocked_list": ""}


class KickerInputs(unittest.TestCase):
    """Research Dec 2026 (reports/research_k_2026_12.md): om_k_ppa, expected points a field-goal try
    (the team's distance mix x his make chance at each distance x the league's 3/4/5 and -1 a miss),
    and om_k_imp2 (implied points squared), from nflverse weekly stats' distance lists."""

    def _hist(self, extra=(), weeks=range(1, 11)):
        pw = []
        for w in weeks:
            pw.append(_kick("good", w, made=(33, 45, 52, 55), team="T0"))            # long tries, all made
            pw.append(_kick("poor", w, made=(25, 33), missed=(44, 51), team="T1"))   # short makes, long misses
        return OM.History({2026: pw + list(extra)}, _sched(range(1, 14)))

    def _row(self, g, team, w=11, implied=24.0):
        return {"season": 2026, "week": w, "pos": "K", "team": team, "gsis": g, "implied": implied, "p_play": 1.0}

    def test_inputs_wired(self):
        self.assertIn("om_k_ppa", OM.FEATURES["K"])
        self.assertIn("om_k_imp2", OM.FEATURES["K"])
        self.assertTrue(set(OM._K_IN) <= set(OM.NEW_FIELDS))

    def test_accuracy_and_distance_mix_move_points_a_try(self):
        h = self._hist()
        good, poor = (OM.add_fields([self._row(g, t)], h)[0] for g, t in (("good", "T0"), ("poor", "T1")))
        self.assertGreater(good["om_k_ppa"], poor["om_k_ppa"] + 0.3)
        self.assertAlmostEqual(good["om_k_imp2"], 24.0 ** 2)
        sk = h.kicks.skill("good", 2026, 11)
        self.assertGreater(sk["skill"], 0.3)
        self.assertGreater(sk["sh50"], 0.4)
        self.assertLess(h.kicks.skill("poor", 2026, 11)["skill"], -0.3)
        # a new kicker for T0: the team's mix, league-average skill
        new = OM.add_fields([self._row("rookie", "T0")], h)[0]
        self.assertGreater(good["om_k_ppa"], new["om_k_ppa"])
        self.assertEqual(h.kicks.skill("rookie", 2026, 11)["skill"], 0.0)

    def test_make_curve_falls_with_distance(self):
        a, b, mix = self._hist().kicks.curve(2026)
        self.assertLess(OM.k_make(a, b, 55), OM.k_make(a, b, 45) < OM.k_make(a, b, 30))
        self.assertAlmostEqual(sum(mix), 1.0)
        att = [(d, 1 if random.Random(d * 7 + i).random() < 1 / (1 + math.exp(-(2.5 - 0.12 * (d - 40)))) else 0)
               for d in range(20, 60) for i in range(40)]
        a, b = OM.k_logit(att)
        self.assertAlmostEqual(b, -0.12, delta=0.04)

    def test_league_scoring_is_read(self):
        h = self._hist()
        base = OM.k_fields(h.kicks, "good", "T0", 2026, 11, 24.0)
        flat = OM.k_fields(h.kicks, "good", "T0", 2026, 11, 24.0, {"fgm_40_49": 3.0, "fgm_50p": 3.0})
        self.assertGreater(base["om_k_ppa"], flat["om_k_ppa"])

    def test_point_in_time(self):
        a = OM.add_fields([self._row("good", "T0")], self._hist())[0]
        later = [_kick("good", w, missed=(52, 55, 57), team="T0") for w in (11, 12)]   # his week and after
        b = OM.add_fields([self._row("good", "T0")], self._hist(extra=later))[0]
        self.assertEqual(a["om_k_ppa"], b["om_k_ppa"])
        c = OM.add_fields([self._row("good", "T0", w=13)], self._hist(extra=later))[0]
        self.assertLess(c["om_k_ppa"], a["om_k_ppa"])

    def test_no_distance_lists_and_refill(self):
        bare = [{k: v for k, v in _kick("good", w).items() if not k.endswith("_list")} for w in range(1, 11)]
        r = OM.add_fields([self._row("good", "T0")], OM.History({2026: bare}, _sched()))[0]
        self.assertIsNone(r["om_k_ppa"])
        self.assertEqual(OM.value(r, "om_k_ppa"), OM.DEFAULTS["om_k_ppa"])
        self.assertEqual(OM.value(r, "om_k_imp2"), 24.0 ** 2)
        # packed training rows without the kicker inputs are refilled; other weeks are left alone
        rows = [self._row("good", "T0"), self._row("poor", "T1")]
        OM.ensure_fields(rows, self._hist())
        self.assertTrue(all(x.get("om_k_ppa") is not None for x in rows))

    def test_play_by_play_research_inputs(self):
        """scripts/k_pbp.py (research only: drives that stall in range, tries by distance)."""
        import io
        import k_pbp as KP
        head = ["game_id", "season_type", "week", "posteam", "defteam", "play_type", "fixed_drive",
                "fixed_drive_result", "yardline_100", "down", "field_goal_attempt", "field_goal_result",
                "kick_distance", "kicker_player_id", "extra_point_attempt", "extra_point_result", "two_point_attempt"]
        plays = [  # drive 1: reaches the 30, 4th down, a 48-yard try made; drive 2: TD from the 10 + XP
            ["g1", "REG", "3", "T0", "T1", "run", "1", "Field goal", "45", "1", "0", "", "", "", "0", "", "0"],
            ["g1", "REG", "3", "T0", "T1", "pass", "1", "Field goal", "30", "3", "0", "", "", "", "0", "", "0"],
            ["g1", "REG", "3", "T0", "T1", "field_goal", "1", "Field goal", "30", "4", "1", "made", "48", "k1", "0", "", "0"],
            ["g1", "REG", "3", "T0", "T1", "pass", "2", "Touchdown", "10", "1", "0", "", "", "", "0", "", "0"],
            ["g1", "REG", "3", "T0", "T1", "extra_point", "2", "Touchdown", "15", "", "0", "", "33", "k1", "1", "good", "0"],
            ["g1", "REG", "3", "T1", "T0", "punt", "1", "Punt", "60", "4", "0", "", "", "", "0", "", "0"],
        ]
        fh = io.StringIO("\n".join(",".join(r) for r in [head] + plays) + "\n")
        agg = KP.aggregate(fh)
        v = agg["g"]["3|T0|T1"]
        get = lambda k: v[KP.KI[k]]  # noqa: E731
        self.assertEqual((get("dr"), get("r40"), get("r40_fg"), get("r40_td"), get("r20"), get("td")), (2, 2, 1, 1, 1, 1))
        self.assertEqual((get("fga"), get("fgm"), get("fga1"), get("fgm1"), get("xpa"), get("xpm")), (1, 1, 1, 1, 1, 1))
        self.assertEqual(get("f4_fg"), 1)
        self.assertEqual(agg["k"]["k1"]["3|T0"], [[48, 1]])
        self.assertEqual((KP.bucket(39), KP.bucket(40), KP.bucket(50)), (0, 1, 2))
        kr = KP.KRates({2026: agg})
        self.assertEqual(kr.kicker("k1", 2026, 3)["games"], 0)    # point-in-time: not his week-3 kicks
        self.assertEqual(kr.kicker("k1", 2026, 4)["games"], 1)


class QBVolume(unittest.TestCase):
    """The Warren case (Week 12 of 2026): Richardson's first start for IND after Jones. The
    expected starter's own shrunk team volume and catch rate, from his career starts on any team,
    against the QBs behind the team's recent volume and the player's own recent games."""

    def _hist(self, extra=()):
        pw = []
        # 2025: qb2 starts for T1, a low-volume, low-catch-rate passer; T2 is the league's average
        for w in range(1, 11):
            pw += [_stat("qb2", "QB", w, att=26, season="2025", team="T1"),
                   dict(_stat("t1wr", "WR", w, 18, season="2025", team="T1"), receptions=str(18 * 0.45)),
                   _stat("qb3", "QB", w, att=34, season="2025", team="T2"),
                   dict(_stat("t2wr", "WR", w, 30, season="2025", team="T2"), receptions=str(30 * 0.65))]
        # 2026: qb1 starts weeks 1-8 for T0; the TE and WR catch 67%
        for w in range(1, 9):
            pw += [_stat("qb1", "QB", w, att=34), _stat("qb3", "QB", w, att=34, team="T2"),
                   dict(_stat("te", "TE", w, 8), receptions=str(8 * 0.67)),
                   dict(_stat("wr", "WR", w, 22), receptions=str(22 * 0.65)),
                   dict(_stat("t2wr", "WR", w, 30, team="T2"), receptions=str(30 * 0.65))]
        pw += list(extra)
        sched = _sched(range(1, 14)) + [{"season": "2025", "week": str(w), "game_type": "REG", "home_team": "T1",
                                          "away_team": "T2"} for w in range(1, 18)]
        sched += [{"season": "2026", "week": str(w), "game_type": "REG", "home_team": "T2", "away_team": "T3"}
                  for w in range(1, 14)]
        return OM.History({2025: [r for r in pw if r["season"] == "2025"], 2026: [r for r in pw if r["season"] == "2026"]},
                          sched)

    def _rows(self, starter):
        rows = [{"season": 2026, "week": 9, "pos": "QB", "team": "T0", "gsis": q, "p_play": 1.0,
                 "qb_start": 1.0 if q == starter else 0.0} for q in ("qb1", "qb2")]
        return rows + [{"season": 2026, "week": 9, "pos": p, "team": "T0", "gsis": g, "p_play": 1.0}
                       for g, p in (("te", "TE"), ("wr", "WR"))]

    def test_same_qb_changes_nothing(self):
        te = {r["gsis"]: r for r in OM.add_fields(self._rows("qb1"), self._hist())}["te"]
        self.assertEqual(te["om_qvol"], 1.0)
        self.assertAlmostEqual(te["om_qcr"], 1.0)
        self.assertEqual(te["om_qchg"], 0.0)
        self.assertAlmostEqual(te["om_xpts_q"], te["om_xpts"])

    def test_new_low_volume_qb_lowers_targets_and_catches(self):
        h = self._hist()
        out = {r["gsis"]: r for r in OM.add_fields(self._rows("qb2"), h)}
        te = out["te"]
        self.assertEqual(te["om_qchg"], 1.0)
        self.assertLess(te["om_qvol"], 1.0)                 # T1 threw less with him
        self.assertLess(te["om_qcr"], 1.0)                  # and his targets were caught less
        self.assertAlmostEqual(te["om_xtgt_q"], te["om_xtgt"] * te["om_qvol"])
        self.assertLess(te["om_xpts_q"], te["om_xpts"] * te["om_qvol"])   # catch rate on top of volume
        lo, hi = OM.QB_CAP["vol"]
        self.assertTrue(lo <= te["om_qvol"] <= hi)
        ix = h.qb_index("qb2", 2026, 9)
        self.assertEqual(ix["starts"], 10)
        self.assertLess(ix["cr"], 1.0)
        # shrunk: ten starts at 0.45 against a league rate near 0.6 lands between the two
        self.assertGreater(ix["cr"], 0.45 / 0.62)

    def test_qb_volume_is_point_in_time(self):
        """His start this week (and later ones) never enter his index or the team's window."""
        a = OM.add_fields(self._rows("qb2"), self._hist())
        later = [_stat("qb2", "QB", w, att=60) for w in (9, 10)]
        later += [dict(_stat("te", "TE", w, 20), receptions="20") for w in (9, 10)]
        b = OM.add_fields(self._rows("qb2"), self._hist(later))
        for x, y in zip(a, b):
            self.assertEqual(x, y)
        h = self._hist(later)
        self.assertEqual(h.qb_index("qb2", 2026, 9)["starts"], 10)
        self.assertEqual(h.qb_index("qb2", 2026, 11)["starts"], 12)

    def test_unknown_qb_gets_the_prior(self):
        ix = self._hist().qb_index("nobody", 2026, 9)
        self.assertEqual(ix["starts"], 0)
        self.assertAlmostEqual(ix["tgt"], 1.0)   # no earlier season with 20+ starts in his group: league level


class Trend(unittest.TestCase):
    """Part B's in-season inputs (own_model.trend / trend_fields): a breakout in usage and snaps."""

    def _hist(self, extra=(), snaps_extra=()):
        pw, sn = [], []
        for w in range(1, 11):
            t = 4 if w <= 6 else 10            # the breakout: weeks 7-10
            pw += [dict(_stat("wr", "WR", w, t, ppr=1.5 * t), player_display_name="Wide Out"),
                   dict(_stat("wr2", "WR", w, 14 - t, ppr=1.5 * (14 - t)), player_display_name="Other Guy")]
            sn += [{"player": "Wide Out", "team": "T0", "week": str(w), "game_type": "REG",
                    "offense_pct": "0.5" if w <= 6 else "0.9"}]
        pw += list(extra)
        sn += list(snaps_extra)
        return OM.History({2026: pw}, _sched(), snaps={2026: sn})

    def test_step_ups_follow_the_breakout(self):
        f = OM.trend(self._hist(), "wr", 2026, 10, "WR", "T0", 6.0)
        self.assertAlmostEqual(f["b_step"], 10 / 14 - 4 / 14)          # share 0.71 vs 0.29 earlier
        self.assertAlmostEqual(f["b_snap_step"], 0.9 - 0.5)
        self.assertGreater(f["b_form"], 0)
        self.assertGreater(f["b_kalo"], 7.0)                              # opportunities level moved up from 4 ...
        self.assertLess(f["b_kalo"], 10.0)                                # ... but not all the way
        self.assertGreaterEqual(f["b_kalo_ad"], f["b_kalo"])              # the change-point boost moves faster

    def test_trend_is_point_in_time(self):
        a = OM.trend(self._hist(), "wr", 2026, 8, "WR", "T0", 6.0)
        later = [dict(_stat("wr", "WR", w, 1, ppr=0), player_display_name="Wide Out") for w in (8, 9, 12)]
        sn = [{"player": "Wide Out", "team": "T0", "week": "8", "game_type": "REG", "offense_pct": "0.1"}]
        b = OM.trend(self._hist(later, sn), "wr", 2026, 8, "WR", "T0", 6.0)
        self.assertEqual(a, b)

    def test_kalman_follows_a_level_change(self):
        slow = OM.kalman([5.0] * 6 + [15.0] * 6, 5.0, 45.0, 45.0, 0.02)
        fast = OM.kalman([5.0] * 6 + [15.0] * 6, 5.0, 45.0, 45.0, 0.15)
        boost = OM.kalman([5.0] * 6 + [15.0] * 6, 5.0, 45.0, 45.0, 0.02, adaptive=True)
        self.assertTrue(5.0 < slow < fast < 15.0)
        self.assertGreater(boost, slow)
        self.assertAlmostEqual(OM.kalman([7.0] * 10, 7.0, 45.0, 45.0, 0.05), 7.0)

    def test_trend_fields(self):
        r = {"season": 2026, "om_shr": 6.0, "om_rookie": 0.0}
        f = OM.trend_fields({"b_form": 4.0, "b_pr_shift": 0.08, "b_gwt": 2.0, "b_gnfl": 30.0}, r, "WR")
        self.assertEqual(f["om_t_form_hot"], 1.0)                         # 4 >= max(3, 0.3 x 6)
        self.assertEqual(f["om_t_form_hot_x"], 4.0)
        self.assertEqual(f["om_t_pass_rate_x"], 0.08)
        self.assertGreater(f["om_b_new_ramp"], 0)                         # third game with a new team
        self.assertEqual(OM.trend_fields({"b_gwt": 2.0, "b_gnfl": 30.0}, {**r, "season": 2020}, "WR")["om_b_new_ramp"], 0.0)
        self.assertEqual(OM.trend_fields({}, r, "WR")["om_b_step"], 0.0)  # missing: 0, as tested


class Adoption(unittest.TestCase):
    """own_model.adopt_verdict: the 2-SE path, and the sound-and-not-harmful path."""

    @staticmethod
    def season(gain, se, mae=5.0, n=500):
        return {"gain": gain, "se": se, "z": gain / se if se else 0.0, "mae_a": mae, "mae_b": mae - gain, "n": n,
                "pct": gain / mae}

    def test_two_se_path(self):
        big = {s: self.season(0.06, 0.02) for s in range(2021, 2027)}      # +1.2% a season, z 3
        v = OM.adopt_verdict(big)
        self.assertTrue(v["adopt"])
        self.assertEqual(v["path"], "2-SE")

    def test_sound_path_needs_a_reason(self):
        level = {s: self.season(0.002, 0.01) for s in range(2021, 2027)}
        self.assertFalse(OM.adopt_verdict(level)["adopt"])                 # no reason: only the 2-SE path
        v = OM.adopt_verdict(level, {"n": 300, "gain": 0.01, "se": 0.02, "z": 0.5}, sound="measured effect")
        self.assertTrue(v["adopt"])
        self.assertEqual(v["path"], "sound")
        self.assertTrue(OM.adopt_verdict(level, None, sound="no subset")["adopt"])

    def test_empty_reason_never_adopts_on_the_sound_path(self):
        """The sound path needs a stated reason: None, "" or a blank string leaves only the 2-SE path,
        however harmless the change (reports/research_offsets.md: verdicts had adopted with none)."""
        level = {s: self.season(0.002, 0.01) for s in range(2021, 2027)}
        sub = {"n": 300, "gain": 0.01, "se": 0.02, "z": 0.5}
        for reason in (None, "", "   ", "\n"):
            v = OM.adopt_verdict(level, sub, sound=reason)
            self.assertFalse(v["adopt"], repr(reason))
            self.assertIsNone(v["path"], repr(reason))
            self.assertIn("no sound-path reason given", v["reasons"], repr(reason))
            self.assertIsNone(v["sound"], repr(reason))
        self.assertTrue(OM.adopt_verdict(level, sub, sound="a stated reason")["adopt"])

    def test_sound_path_refuses_harm_beyond_noise(self):
        sub = {"n": 300, "gain": 0.0, "se": 0.02, "z": 0.0}
        worse = {s: self.season(-0.012, 0.01) for s in range(2021, 2027)}  # pooled z about -2.9
        self.assertFalse(OM.adopt_verdict(worse, sub, sound="x")["adopt"])
        late = {**{s: self.season(0.002, 0.01) for s in range(2021, 2026)}, 2026: self.season(-0.03, 0.02)}
        self.assertTrue(OM.adopt_verdict(late, sub, sound="x")["adopt"])   # 2026 z -1.5: one season, not a veto
        late = {**{s: self.season(0.01, 0.01) for s in range(2021, 2026)}, 2026: self.season(-0.05, 0.02)}
        v = OM.adopt_verdict(late, sub, sound="x")                          # 2026 z -2.5: clearly worse, the only one:
        self.assertEqual((v["adopt"], v["guard"]["season"]), (True, 2026), v["reasons"])   # a guard (owner, 25 Dec 2026)
        late[2024] = self.season(-0.05, 0.02)
        late[2022] = self.season(0.05, 0.02)                                # keeps pooled level
        v = OM.adopt_verdict(late, sub, sound="x")
        self.assertFalse(v["adopt"])                                        # two seasons clearly worse block
        self.assertTrue(any("2026 clearly worse" in r for r in v["reasons"]))
        level = {s: self.season(0.002, 0.01) for s in range(2021, 2027)}
        v = OM.adopt_verdict(level, {"n": 300, "gain": -0.05, "se": 0.03, "z": -1.67}, sound="x")
        self.assertFalse(v["adopt"])                                        # worse on the rows it targets
        self.assertTrue(any("targets" in r for r in v["reasons"]))
        ok = OM.adopt_verdict(level, {"n": 300, "gain": -0.02, "se": 0.03, "z": -0.67}, sound="x")
        self.assertTrue(ok["adopt"])                                        # within 1 SE: not harmful


class Views(unittest.TestCase):
    """scripts/own_views.py: event subsets and the player-season catch-up view."""

    def test_events(self):
        import own_views as V
        r = {"om_newqb": 1.0, "om_mate_out": 0.0, "om_back": 1.0, "om_newteam": 0.0}
        self.assertEqual(V.events(r), {"qb_change": True, "teammate_out": False, "returner": True, "new_team": False})
        self.assertTrue(V.events({"qb_good_delta": -0.1})["qb_change"])     # a QB-quality change he hasn't absorbed
        self.assertFalse(V.events({"qb_good_delta": 0.05})["qb_change"])

    def test_subset_compare(self):
        import own_views as V
        rows = [{"season": 2025, "week": w, "team": f"T{i}", "actual": 10.0, "om_back": float(i % 2)}
                for w in range(2, 12) for i in range(6)]
        a = [12.0] * len(rows)
        b = [11.0 if r["om_back"] else 12.0 for r in rows]
        got = V.subset_compare(rows, a, b, lambda r: V.events(r)["returner"])
        self.assertEqual(got["n"], 30)
        self.assertAlmostEqual(got["gain"], 1.0)                            # b better by a point on those rows
        none = V.subset_compare(rows, a, b, lambda r: not V.events(r)["returner"])
        self.assertEqual(none["gain"], 0.0)

    def test_halving(self):
        import own_views as V
        self.assertEqual(V.halving([6, 6, 6, 6, 3, 1, 0]), 7)              # trailing 3: (6+3+1)/3 > 3, then (3+1+0)/3 <= 3
        self.assertIsNone(V.halving([6, 6, 6, 6, 6, 6]))
        self.assertEqual(V.halving([-4, -4, -4, -1, -1, -1]), 5)

    def test_catch_up_rewards_the_faster_model(self):
        """A breakout: from week 2 he scores 10 more than before. 'slow' never adjusts, 'fast' moves
        half the gap a game. The view picks him (symmetric selection), and fast halves sooner."""
        import own_views as V
        items = []
        for p in range(20):
            gap = 10.0 if p == 0 else 0.0
            fast = 5.0
            for w in range(1, 15):
                act = 5.0 + gap + (p % 3 - 1) * 0.1
                items.append({"key": f"p{p}", "season": 2026, "week": w, "actual": act, "slow": 5.0, "fast": fast})
                fast += 0.5 * (act - fast)
        out = V.player_season_view(items, "slow", "fast")
        self.assertEqual(out["player_seasons"], 20)
        self.assertIn("p0 2026", out["over"]["examples"][0])
        self.assertIsNone(out["over"]["slow"]["halves_median"])            # never catches up
        self.assertLessEqual(out["over"]["fast"]["halves_median"], 5)
        self.assertGreater(out["over"]["late_gain"], 4)                    # the decile of 20 is p0 (+10) and one near 0
        track = V.player_track(items, "p0", 2026, ["slow", "fast"])
        self.assertEqual(len(track), 14)
        self.assertGreater(track[-1]["cum_slow"], track[-1]["cum_fast"])


class Median(unittest.TestCase):
    def test_about_half_score_under_at_scored_positions(self):
        rows = synth(seasons=(2023, 2024, 2025), seed=9)
        s, w = 2025, 9
        om = OM.OwnModels([r for r in rows if r["season"] < s or r["week"] < w], s)
        test = [r for r in rows if r["season"] == s and r["week"] >= w and r["played"]]
        for pos in ("RB", "WR", "TE"):
            k = [r for r in test if r["pos"] == pos]
            under = sum(r["actual"] < om.predict(r)[0] for r in k) / len(k)
            self.assertGreater(under, 0.35, pos)
            self.assertLess(under, 0.65, pos)
            if OM.FIT_MODE[pos] == "median":      # fitted as the median: no shift on top
                self.assertNotIn("calib", om.model(pos))
            else:
                self.assertTrue(om.model(pos)["calib"]["knots" if OM.CALIB_MODE != "step" else "offsets"], pos)
        self.assertNotIn("K", OM.CALIB_POS)
        self.assertEqual(om.model("K")["offsets"], {})
        self.assertNotIn("calib", om.model("K"))

    def test_mean_value_removes_only_the_offset(self):
        p = mock.patch.dict(OM.FIT_MODE, {k: "mean_shift" for k in OM.POSITIONS})   # the mean fit + shift's options
        p.start()
        self.addCleanup(p.stop)
        rows = synth()
        om = OM.OwnModels([r for r in rows if r["week"] < 8], 2025)
        r = next(r for r in rows if r["season"] == 2025 and r["week"] == 8 and r["pos"] == "WR")
        v, contrib = om.predict(r)
        calib = sum(c["points"] for c in contrib if c["factor"] == "calib")
        self.assertAlmostEqual(om.mean_value(r), max(v - calib, 0.0))

    def test_qb_backup_share(self):
        rows = synth()
        om = OM.OwnModels([r for r in rows if r["week"] < 8], 2025)
        r = dict(next(r for r in rows if r["pos"] == "QB"), season=2025, week=8, qb_start=0.0, qb_own=1.7)
        self.assertEqual(om.predict(r)[0], 1.7)


class Switch(unittest.TestCase):
    def test_defaults_off(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "own_switch.json"
            self.assertEqual(OM.load_switch(p), {pos: False for pos in OM.POSITIONS})   # missing file
            p.write_text("{not json")
            self.assertEqual(OM.load_switch(p), {pos: False for pos in OM.POSITIONS})   # unreadable
            p.write_text(json.dumps({"positions": {"RB": "yes", "WR": 1}}))
            self.assertEqual(OM.load_switch(p), {pos: False for pos in OM.POSITIONS})   # only true booleans
            p.write_text(json.dumps({"positions": {"TE": True}}))
            self.assertTrue(OM.use_own("TE", OM.load_switch(p)))
            self.assertFalse(OM.use_own("RB", OM.load_switch(p)))

    def test_switch_rule(self):
        def season(gain, se, mae=5.0, n=500):
            return {"gain": gain, "se": se, "z": gain / se if se else 0.0, "mae_a": mae, "mae_b": mae - gain,
                    "n": n, "pct": gain / mae}
        level = {s: season(0.0, 0.0) for s in range(2021, 2027)}
        self.assertTrue(OM.switch_verdict(level)["switch"])                 # identical: may switch
        worse = {s: season(-0.15, 0.04) for s in range(2021, 2027)}        # -3% a season, z -3.75
        v = OM.switch_verdict(worse)
        self.assertFalse(v["switch"])
        self.assertEqual(len(v["reasons"]), 3 + 6)                         # loss, z, count; six seasons below -2
        small = {s: season(-0.01, 0.03) for s in range(2021, 2027)}        # -0.2%, within noise
        self.assertTrue(OM.switch_verdict(small)["switch"])
        # the season rule (owner, 24 Dec 2026; protocol.season_check): the current season is one season
        late = {**small, 2026: season(-0.06, 0.04)}                # this season worse by 1.5 SE: no veto now
        self.assertTrue(OM.switch_verdict(late)["switch"], OM.switch_verdict(late)["reasons"])
        for y in (2026, 2022):                                     # one season at z -2.1: a guard (owner, 25 Dec 2026)
            v = OM.switch_verdict({**small, y: season(-0.084, 0.04)})
            self.assertEqual((v["switch"], v["verdict"], v["guard"]["season"]), (True, "switch with guard", y))
            self.assertAlmostEqual(v["guard"]["z"], -2.1)
            self.assertEqual([b["season"] for b in v["season_block"]], [y])
            v = OM.switch_verdict({**small, y: season(-0.084, 0.04), 2024: season(-0.084, 0.04)})   # two block
            self.assertFalse(v["switch"])
            self.assertLessEqual({f"{y} clearly worse (z -2.1, below -2)", "2024 clearly worse (z -2.1, below -2)"},
                                 set(v["reasons"]))
            self.assertIsNone(v["guard"])
        edge = {**small, 2026: {**season(-0.08, 0.04), "z": -2.0}}  # exactly -2.0 does not block
        self.assertTrue(OM.switch_verdict(edge)["switch"])
        gone = {s: d for s, d in small.items() if s != 2026}       # no current rows: a broken frame
        v = OM.switch_verdict(gone)
        self.assertFalse(v["switch"])
        self.assertIn("no 2026 rows", v["reasons"])
        self.assertLessEqual({"switch", "reasons", "pooled", "wins_or_ties", "seasons"}, set(v))

    @staticmethod
    def switch_passes(rep: dict) -> dict:
        """{pos: passes switch_verdict} from reports/own_model.json, recomputed from the saved per-season rows
        (tables.own_model_vs_live, else switch.<pos>.seasons) so a report written before a rule change cannot
        hide a failing position; the stored flag only when the rows lack what switch_verdict reads."""
        need = {"gain", "se", "n", "mae_a", "mae_b"}
        tables = (rep.get("tables") or {}).get("own_model_vs_live") or {}
        out = {}
        for pos, v in rep["switch"].items():
            for rows in ((tables.get(pos) or {}).get("seasons"), v.get("seasons")):
                if rows and all(need <= set(d) for d in rows.values()):
                    out[pos] = OM.switch_verdict({int(s): d for s, d in rows.items()})["switch"]
                    break
            else:
                out[pos] = bool(v.get("switch"))
        return out

    @staticmethod
    def switch_unexplained(on: set, passed: set, overrides: dict) -> set:
        """Positions switched on that neither pass switch_verdict nor carry a written (non-empty) owner override."""
        return {p for p in on - passed if not str(overrides.get(p) or "").strip()}

    def test_committed_switch_follows_the_rule(self):
        """The owner turns positions on; only ones that pass switch_verdict over 2021-26
        (reports/own_model.json, recomputed under today's season rule) or carry a written owner override may be
        on. Owner, 30 Nov 2026: every position on our own model, always."""
        on = {p for p, v in OM.load_switch().items() if v}
        root = Path(__file__).resolve().parent.parent
        rep = json.loads((root / "reports" / "own_model.json").read_text())
        passed = {p for p, ok in self.switch_passes(rep).items() if ok}
        overrides = json.loads((root / "data" / "own_switch.json").read_text()).get("owner_overrides") or {}
        self.assertEqual(self.switch_unexplained(on, passed, overrides), set(),
                         "switched on without passing the rule or a written owner override")
        self.assertEqual(on, {"QB", "RB", "WR", "TE", "K", "DEF"})     # owner, 30 Nov: everything, always
        # QB fails under the season rule (2023 z -2.04, 24 Dec 2026) and is on by the owner's standing rule
        self.assertIn("30 Nov 2026", overrides.get("QB", ""))

    def test_a_failing_position_needs_an_override(self):
        """Synthetic: a position that fails the season rule is unexplained until an override says why."""
        def rows(zs):
            return {str(2021 + i): {"n": 400, "gain": z * 0.05, "se": 0.05, "z": z, "pct": z * 0.01,
                                    "mae_a": 5.0, "mae_b": 5.0 - z * 0.05} for i, z in enumerate(zs)}
        rep = {"switch": {"QB": {"switch": True, "seasons": rows([1.1, 2.4, -2.04, -2.1, 1.0, 1.0])},   # two seasons below -2
                          "TE": {"switch": False, "seasons": {"2021": {"n": 1, "gain": 0.1}}}},
               "tables": {"own_model_vs_live": {}}}
        passed = {p for p, ok in self.switch_passes(rep).items() if ok}
        self.assertEqual(passed, set())                                  # the stale stored True does not count
        self.assertEqual(self.switch_unexplained({"QB", "TE"}, passed, {}), {"QB", "TE"})
        self.assertEqual(self.switch_unexplained({"QB", "TE"}, passed, {"QB": " ", "TE": "why"}), {"QB"})
        self.assertEqual(self.switch_unexplained({"QB", "TE"}, passed, {"QB": "why", "TE": "why"}), set())
        rep["switch"]["QB"]["seasons"]["2023"].update(z=-1.9, gain=-0.095)
        self.assertEqual({p for p, ok in self.switch_passes(rep).items() if ok}, {"QB"})


@NEEDS_NUMPY
class Parity(unittest.TestCase):
    """own_model_eval.fit_np is own_model.fit, vectorised."""

    def test_predictions_match(self):
        import matrix as M
        M.use_numpy()           # model.wls via numpy: the same normal equations
        rows = synth(seasons=(2023, 2024, 2025), seed=4)
        D = C.Data(rows)
        cols = E.Cols(D)
        s, w = 2025, 7
        train = (D.season < s) | ((D.season == s) & (D.week < w))
        om = OM.OwnModels([r for r, k in zip(rows, train) if k], s)
        for pos in OM.POSITIONS:
            m = E.fit_np(D, cols, train, pos, s, OM.FEATURES[pos], OM.ridge(pos), True)
            test = D.trainable & (D.season == s) & (D.week == w) & (D.pos == pos)
            got = E.predict_np(D, cols, m, test, pos)
            want = [om.predict(rows[i])[0] for i in np.where(test)[0]]
            np.testing.assert_allclose(got, want, rtol=1e-7, atol=1e-7, err_msg=pos)


class Experiments(unittest.TestCase):
    """scripts/own_experiments.py: config parsing, the verdict and table, the full-check log (no numpy)."""

    @staticmethod
    def seasons(gain, se, n=500):
        return {s: Adoption.season(gain, se, n=n) for s in range(2021, 2027)}

    def test_shipped_config_parses(self):
        import own_experiments as XP
        vs = XP.load_config()
        self.assertTrue(vs)
        self.assertEqual(len({v["name"] for v in vs}), len(vs))

    def test_config_validation(self):
        import own_experiments as XP
        ok = {"variants": [{"name": "a", "change": {"add": ["om_x"]}, "target": "qb_change"}]}
        v = XP.parse_config(ok)[0]
        self.assertEqual((v["positions"], v["status"]), (("RB", "WR", "TE"), "pending"))
        for bad in ({"variants": [{"name": "a", "change": {}}]},
                    {"variants": [{"name": "a", "change": {"nope": 1}}]},
                    {"variants": [{"name": "a", "change": {"add": ["x"]}, "target": "weather"}]},
                    {"variants": [{"name": "a", "change": {"add": ["x"]}, "target": "changed"}]},
                    {"variants": [{"name": "a", "change": {"add": ["x"]}, "positions": ["QB"]}]},
                    {"variants": [{"name": "a", "change": {"add": ["x"]}}, {"name": "a", "change": {"add": ["y"]}}]},
                    {"variants": [{"name": "a", "change": {"add": ["zz"]}}]}):
            with self.assertRaises(ValueError):
                XP.parse_config(bad, known_inputs={"x", "y"})

    def test_fit_options_and_sleeper_gap_target(self):
        import own_experiments as XP
        v = XP.parse_config({"variants": [{"name": "a", "target": "sleeper_gap",
                                           "change": {"fit": {"calib_tier": "om_hiue", "calib_max": 15}}}]})[0]
        self.assertEqual(v["change"]["fit"], {"calib_tier": "om_hiue", "calib_max": 15})
        self.assertTrue(XP.changes_inputs(v))
        with self.assertRaises(ValueError):
            XP.parse_config({"variants": [{"name": "a", "change": {"fit": {"lambda": 3}}}]})
        b = XP.parse_config({"variants": [{"name": "b", "positions": ["RB"], "target": "backup",
                                           "change": {"add": ["om_rb_esh"]}}]})[0]
        self.assertEqual(b["target"], "backup")

    @NEEDS_NUMPY
    def test_fit_np_options(self):
        """No options = own_model.fit; calib_tier gives offsets per bin and tier; calib_max drops them."""
        p = mock.patch.dict(OM.FIT_MODE, {k: "mean_shift" for k in OM.POSITIONS})   # the mean fit + shift's options
        p.start()
        self.addCleanup(p.stop)
        rows = synth()
        for r in rows:
            r["om_hiue"] = 1.0 if r["vol"] > 12 else 0.0
        D = C.Data(rows)
        cols = E.Cols(D)
        train = D.season == 2024
        test = (D.season == 2025) & (D.pos == "WR")
        names = ["vol", "recent"]
        a = E.predict_np(D, cols, E.fit_np(D, cols, train, "WR", 2025, names), test, "WR")
        b = E.predict_np(D, cols, E.fit_np(D, cols, train, "WR", 2025, names, opts={}), test, "WR")
        self.assertTrue(np.allclose(a, b))
        m = E.fit_np(D, cols, train, "WR", 2025, names, opts={"calib_tier": "om_hiue"})
        self.assertTrue(any(isinstance(k, tuple) for k in m["offsets"]))
        top = E.predict_np(D, cols, E.fit_np(D, cols, train, "WR", 2025, names, opts={"calib_max": 0.0}), test, "WR")
        raw = E.predict_np(D, cols, E.fit_np(D, cols, train, "WR", 2025, names, calib=False), test, "WR")
        self.assertTrue(np.allclose(top, raw))                       # no offset at or above 0: none at all

    def test_names_fn_and_select(self):
        import own_experiments as XP
        first = OM.FEATURES["WR"][0]
        v = XP.parse_config({"variants": [{"name": "a", "positions": ["WR"],
                                           "change": {"remove": [OM.FEATURES["WR"][1]], "replace": {first: "zz"},
                                                      "add": ["new1"]}},
                                          {"name": "b", "status": "done", "change": {"add": ["q"]}}]})
        got = XP.names_fn(v[0])
        self.assertEqual(got("WR")[0], "zz")
        self.assertNotIn(OM.FEATURES["WR"][1], got("WR"))
        self.assertEqual(got("WR")[-1], "new1")
        self.assertEqual(got("RB"), OM.FEATURES["RB"])           # other positions untouched
        self.assertEqual([x["name"] for x in XP.select(v, None)], ["a"])   # only pending
        self.assertEqual([x["name"] for x in XP.select(v, ["b"])], ["b"])

    def test_verdict_paths_and_full_check_flag(self):
        import own_experiments as XP
        v = XP.parse_config({"variants": [{"name": "a", "change": {"add": ["x"]}}]})[0]
        big = XP.judge_position(self.seasons(0.06, 0.02), None, None, v)          # z 3 every season
        self.assertTrue(big["adopt"])
        self.assertEqual(big["path"], "2-SE")
        self.assertTrue(big["full_check"])                                        # adopts + changes inputs
        level = XP.judge_position(self.seasons(0.002, 0.01), {"n": 300, "gain": 0.0, "se": 0.02, "z": 0.0}, "why", v)
        self.assertEqual(level["path"], "sound")
        no = XP.judge_position(self.seasons(0.002, 0.01), None, None, v)
        self.assertFalse(no["adopt"])
        clear = XP.judge_position(self.seasons(-0.05, 0.01), None, None, v)        # z about -12: nowhere near a bar
        self.assertFalse(clear["adopt"] or clear["full_check"])
        near = XP.judge_position({s: Adoption.season(0.008, 0.01) for s in range(2021, 2027)}, None, None, v)
        self.assertTrue(near["full_check"])                                       # pooled z within 1 of 2 or -1

    def test_table_and_log(self):
        import own_experiments as XP
        v = XP.parse_config({"variants": [{"name": "a", "change": {"add": ["x"]}}]})[0]
        r = XP.judge_position(self.seasons(0.06, 0.02), {"n": 40, "gain": 0.1, "se": 0.05, "z": 2.0, "pct": 0.02}, None, v)
        t = XP.render_all({"alpha": {"positions": {"WR": r}}})
        self.assertIn("[WR]", t)
        self.assertNotIn("[RB]", t)
        self.assertEqual(len(t.splitlines()), 4)                                  # header, rule, one row
        self.assertIn("2-SE", t)
        self.assertIn("full check needed", t)
        self.assertIn("n40", t)
        entry = {"name": "alpha", "pooled": "p", "cur": "c", "sub": "s", "views": "v", "result": "no"}
        text = "## 2. X\n- [ ] item\n\n## 3. Y\n"
        once = XP.log_full_check(text, [entry], "2026-11-27")
        self.assertLess(once.index("#### Full checks"), once.index("## 3."))
        twice = XP.log_full_check(once, [dict(entry, name="beta")], "2026-12-01")
        self.assertEqual(twice.count("#### Full checks"), 1)
        self.assertLess(twice.index("| alpha"), twice.index("| beta"))
        self.assertLess(twice.index("| beta"), twice.index("## 3."))


class Backfield(unittest.TestCase):
    """RB on our own model (research Dec 2026, reports/research_rb_2026_12.md): the experts' share of
    the backfield and last game's snap jump, point-in-time; no jump for a returner."""

    def _hist(self, extra=(), snaps_extra=()):
        pw, sn = [], []
        for w in range(1, 6):
            pw += [dict(_stat("rb2", "RB", w, 1, car=4), player_display_name="Back Up")]
            sn += [{"player": "Back Up", "team": "T0", "week": str(w), "game_type": "REG",
                    "offense_pct": "0.2" if w < 5 else "0.6"}]          # the jump: week 5
        pw += list(extra)
        sn += list(snaps_extra)
        return OM.History({2026: pw}, _sched(), snaps={2026: sn})

    def test_snap_jump_is_last_game_against_the_three_before(self):
        f = OM.trend(self._hist(), "rb2", 2026, 6, "RB", "T0", 4.0)
        self.assertAlmostEqual(f["b_snap_jump"], 0.6 - 0.2)
        self.assertNotIn("b_snap_jump", OM.trend(self._hist(), "rb2", 2026, 2, "RB", "T0", 4.0))   # one game: none
        # point-in-time: later games change nothing
        later = [dict(_stat("rb2", "RB", 6, 1, car=20), player_display_name="Back Up")]
        sn = [{"player": "Back Up", "team": "T0", "week": "6", "game_type": "REG", "offense_pct": "0.9"}]
        self.assertEqual(OM.trend(self._hist(later, sn), "rb2", 2026, 6, "RB", "T0", 4.0)["b_snap_jump"],
                         f["b_snap_jump"])

    def test_a_last_game_without_published_snaps_is_pending(self):
        """Snap counts come out days after the stats. A played game with stats and no snaps yet: no jump (the
        missing value, as before the published-source attempt was withdrawn) and the row is snap_pending."""
        played = [dict(_stat("rb2", "RB", 6, 1, car=4), player_display_name="Back Up")]   # no week-6 snaps
        h = self._hist(played)
        self.assertTrue(h.snap_pending("rb2", 2026, 7))
        self.assertFalse(h.snap_pending("rb2", 2026, 6))         # week 6's row: his last game is week 5
        self.assertFalse(h.snap_pending(None, 2026, 7))
        self.assertFalse(h.snap_pending("nobody", 2026, 7))
        self.assertNotIn("b_snap_jump", OM.trend(h, "rb2", 2026, 7, "RB", "T0", 4.0))   # never weeks 2-5's jump
        # his team's week-6 snaps out: not pending, and week 6 is his jump
        sn6 = [{"player": "Back Up", "team": "T0", "week": "6", "game_type": "REG", "offense_pct": "0.5"}]
        h6 = self._hist(played, sn6)
        self.assertFalse(h6.snap_pending("rb2", 2026, 7))
        self.assertAlmostEqual(OM.trend(h6, "rb2", 2026, 7, "RB", "T0", 4.0)["b_snap_jump"], 0.5 - (0.2 + 0.2 + 0.6) / 3)
        # another team's week-6 game out does not publish his
        other = [{"player": "Someone", "team": "T1", "week": "6", "game_type": "REG", "offense_pct": "0.5"}]
        self.assertTrue(self._hist(played, other).snap_pending("rb2", 2026, 7))
        # the snap counts are past week 6 (a later week out): a true gap, not pending
        later = [{"player": "Someone", "team": "T1", "week": "7", "game_type": "REG", "offense_pct": "0.5"}]
        self.assertFalse(self._hist(played, later).snap_pending("rb2", 2026, 7))
        # no snap counts at all: nothing is pending
        self.assertFalse(OM.History({2026: played}, _sched()).snap_pending("rb2", 2026, 7))

    def test_no_jump_for_a_returner(self):
        r = {"season": 2026, "om_shr": 4.0, "om_rookie": 0.0, "om_back": 0.0}
        self.assertAlmostEqual(OM.trend_fields({"b_snap_jump": 0.4}, r, "RB")["om_b_snap_jump"], 0.4)
        self.assertEqual(OM.trend_fields({"b_snap_jump": 0.4}, {**r, "om_back": 1.0}, "RB")["om_b_snap_jump"], 0.0)
        self.assertEqual(OM.trend_fields({}, r, "RB")["om_b_snap_jump"], 0.0)

    def test_inputs_and_refill(self):
        """The snap jump and the experts' share of the backfield are RB inputs (ranks back, 7 Dec 2026); rows
        packed without the rank fields get them (None without a usable scrape) on the cheap refill."""
        self.assertIn("om_b_snap_jump", OM.FEATURES["RB"])
        self.assertIn("om_rb_esh", OM.FEATURES["RB"])
        self.assertIn("om_rb_esh", OM.NEEDS)
        self.assertIn("om_rb_esh", OM.NEW_FIELDS)
        rows = [r for r in synth(seasons=(2025,), weeks=(3,)) if r["pos"] in OM.SKILL]
        for r in rows:
            for k in list(OM.RANK_FIELDS) + [OM.ECR_AGE]:
                r.pop(k, None)
            r.update({k: 0.0 for k in OM._FORM + OM._COND + OM._QBCH + OM._QBV + OM._TREND + ["om_shr"]})
            r[OM.FIELDS_VERSION_ROW] = OM.FIELDS_VERSION
        OM.set_ecr_source(False)
        try:
            OM.ensure_fields(rows, OM.History({}, []))
        finally:
            OM.set_ecr_source(None)
        self.assertTrue(all("ecr_wk_l" in r and r["ecr_wk_l"] is None and r[OM.ECR_AGE] is None for r in rows))
        self.assertTrue(all(r["om_rb_esh"] is None for r in rows if r["pos"] == "RB"))

    def test_backfield_share(self):
        """om_rb_esh: his 1/weekly rank over his team's backs' (unranked backs count 0), per team and week."""
        rows = [{"pos": "RB", "season": 2026, "week": 5, "team": "T0", "ecr_wk_l": 0.0, "ecr_wk_inv": 1.0,
                 "ecr_wk_na": 0.0},
                {"pos": "RB", "season": 2026, "week": 5, "team": "T0", "ecr_wk_l": math.log(3), "ecr_wk_inv": 1 / 3,
                 "ecr_wk_na": 0.0},
                {"pos": "RB", "season": 2026, "week": 5, "team": "T0", "ecr_wk_l": math.log(90), "ecr_wk_inv": 1 / 90,
                 "ecr_wk_na": 1.0},
                {"pos": "RB", "season": 2026, "week": 5, "team": "T1", "ecr_wk_l": None}]
        OM.add_backfield(rows)
        self.assertAlmostEqual(rows[0]["om_rb_esh"], 0.75)
        self.assertAlmostEqual(rows[1]["om_rb_esh"], 0.25)
        self.assertEqual(rows[2]["om_rb_esh"], 0.0)
        self.assertIsNone(rows[3]["om_rb_esh"])


class ExpertRanks(unittest.TestCase):
    """FantasyPros ranks (scripts/ecr_hist.py, research only since 5 Dec 2026): dated, point-in-time.
    No model reads them: NoExpertRanks below."""

    def packed(self):
        import ecr_hist as EH
        rows = [  # weekly WR page scraped Friday 2026-11-20 and Sunday 2026-11-29 (game day)
            {"fp_page": "/nfl/rankings/ppr-wr.php", "id": "a", "ecr": "1.5", "scrape_date": "2026-11-20"},
            {"fp_page": "/nfl/rankings/ppr-wr.php", "id": "b", "ecr": "3.0", "scrape_date": "2026-11-20"},
            {"fp_page": "/nfl/rankings/ppr-wr.php", "id": "b", "ecr": "1.0", "scrape_date": "2026-11-29"},
            {"fp_page": "/nfl/rankings/ppr-wr.php", "id": "a", "ecr": "2.0", "scrape_date": "2026-11-29"},
            {"fp_page": "/nfl/rankings/ppr-cheatsheets.php", "id": "a", "pos": "WR", "ecr": "4", "scrape_date": "2026-09-04"},
            {"fp_page": "/nfl/rankings/ppr-cheatsheets.php", "id": "c", "pos": "WR", "ecr": "2", "scrape_date": "2026-09-04"},
            {"fp_page": "/nfl/rankings/ppr-cheatsheets.php", "id": "c", "pos": "WR", "ecr": "1", "scrape_date": "2026-09-12"},
        ]
        return EH.pack_rows(rows, {2026: "2026-09-10"}), {"a": "sa", "b": "sb", "c": "sc"}

    def test_latest_scrape_strictly_before_the_game(self):
        import ecr_hist as EH
        p, ids = self.packed()
        e = EH.ECR(p, ids)
        f = e.features("sa", "WR", 2026, "2026-11-29")          # Sunday's own scrape is not before kickoff
        self.assertAlmostEqual(f["ecr_wk_l"], math.log(1))      # Friday's: a ranked 1st of 2
        self.assertEqual(f["ecr_wk_na"], 0.0)
        self.assertAlmostEqual(f["ecr_wk_l2"], f["ecr_wk_l"] ** 2)
        self.assertAlmostEqual(f["ecr_wk_inv"], 1.0)
        g = e.features("sa", "WR", 2026, "2026-11-30")          # Monday: Sunday's scrape counts (b first)
        self.assertAlmostEqual(g["ecr_wk_l"], math.log(2))
        self.assertIsNone(e.features("sa", "WR", 2026, "2026-12-20")["ecr_wk_l"])   # older than MAX_AGE: missing
        u = e.features("zz", "WR", 2026, "2026-11-22")          # on no page: unranked (the cap), flagged
        self.assertAlmostEqual(u["ecr_wk_l"], math.log(EH.CAP["WR"]))
        self.assertEqual(u["ecr_wk_na"], 1.0)
        self.assertIsNone(e.features("sa", "WR", 2026, "2026-11-01")["ecr_wk_l"])   # before any scrape

    def test_preseason_is_the_last_cheatsheet_before_the_first_kickoff(self):
        import ecr_hist as EH
        p, ids = self.packed()
        self.assertEqual(p["pre"]["2026"]["date"], "2026-09-04")   # 09-12 is after the 09-10 kickoff
        e = EH.ECR(p, ids)
        f = e.features("sc", "WR", 2026, "2026-11-22", games=8)
        self.assertAlmostEqual(f["ecr_pre_l"], math.log(1))          # c ahead of a on 09-04
        self.assertAlmostEqual(f["ecr_pre_fade"], f["ecr_pre_l"] / 3.0)
        self.assertIsNone(e.features("sc", "WR", 2025, "2025-11-22")["ecr_pre_l"])

    def test_published_versions_count_from_their_publish_date(self):
        import ecr_hist as EH
        body = "fp_page,id,ecr,scrape_date\n/nfl/rankings/ppr-wr.php,a,1,2026-11-20\n"
        with tempfile.TemporaryDirectory() as d:
            b, c = Path(d) / "batch", Path(d) / "versions"
            b.write_bytes(("abc blob %d\n%s\n" % (len(body), body)).encode())
            c.write_text("abc 2026-11-22T02:00:00+00:00\n")
            rows = list(EH.version_rows(b, c))
        self.assertEqual(rows[0]["scrape_date"], "2026-11-22")      # published two days after the scrape

    def test_sleeper_keyed_scrapes(self):
        import ecr_hist as EH
        p, ids = self.packed()
        e = EH.ECR(p, ids)
        e.add("wk", "2026-12-04", "WR", {"sa": 5.0, "sb": 9.0, "sd": 1.0})
        self.assertAlmostEqual(e.features("sa", "WR", 2026, "2026-12-06")["ecr_wk_l"], math.log(2))


class RankGate(unittest.TestCase):
    """Expert ranks back in the Base (owner, 7 Dec 2026; reports/research_ranks_back.md): RB/WR weekly + ROS +
    preseason, TE weekly, om_rb_esh at RB, used only through NEEDS. At RB and WR a row runs on the rank model only
    when its weekly scrape is at most RANK_FRESH_DAYS (3) days before his game's date (and strictly before it);
    TE is ungated; a row with no usable scrape runs on the rank-free model. Both models are median fits."""

    @staticmethod
    def poisoned(rows, seed=5):
        rnd = random.Random(seed)
        out = copy.deepcopy(rows)
        for r in out:
            for k in OM.RANK_FIELDS:
                if r.get(k) is not None:
                    r[k] = rnd.uniform(-50, 50)
        return out

    def models(self):
        rows = synth(seasons=(2024, 2025))
        tr = [r for r in rows if r["season"] < 2025 or r["week"] < 8]
        test = [r for r in rows if r["season"] == 2025 and r["week"] == 8 and r["played"]]
        return OM.OwnModels(tr, 2025), tr, test

    def test_inputs(self):
        for pos in ("RB", "WR"):
            self.assertTrue(set(OM._ECR) <= set(OM.FEATURES[pos]), pos)
        self.assertTrue(set(OM._ECR_WK) <= set(OM.FEATURES["TE"]))
        self.assertFalse((set(OM._ECR_ROS) | set(OM._ECR_PRE)) & set(OM.FEATURES["TE"]))
        self.assertIn("om_rb_esh", OM.FEATURES["RB"])
        for pos, names in OM.FEATURES.items():
            self.assertTrue((OM.RANK_FIELDS & set(names)) <= OM.NEEDS, pos)     # a rank is only ever a NEEDS input
            self.assertFalse(OM.RANK_FIELDS & set(OM.rank_free(pos)), pos)
        self.assertFalse(OM.RANK_FIELDS & (set(OM.FEATURES["QB"]) | set(OM.FEATURES["K"]) | set(OM.FEATURES["DEF"])))
        self.assertNotIn(OM.ECR_AGE, [n for v in OM.FEATURES.values() for n in v])   # the age gates, never an input
        self.assertEqual(OM.RANK_FRESH_DAYS, 3)
        self.assertEqual(set(OM.RANK_GATED_POS), {"RB", "WR"})
        self.assertEqual(OM.FIELDS_VERSION, 22)

    def test_both_models_are_median_fits(self):
        om, _, test = self.models()
        for pos in OM.SKILL:
            r = next(x for x in test if x["pos"] == pos)
            stale = dict(r, **{OM.ECR_AGE: 9})
            self.assertEqual(om.model(pos)["fit"], "median", pos)
            self.assertEqual(om.model(pos, without_needs=True)["fit"], "median", pos)
            if pos != "TE":
                self.assertIs(om.model_for(stale), om.model(pos, without_needs=True))

    def test_fresh_ranks_move_the_number(self):
        om, _, test = self.models()
        for pos in OM.SKILL:
            rows = [r for r in test if r["pos"] == pos]
            for age in (1, 2, 3):
                fresh = [dict(r, **{OM.ECR_AGE: age}) for r in rows]
                for r in fresh:
                    self.assertTrue(OM.rank_fresh(r) and OM.uses_ranks(r), (pos, age))
                    self.assertIs(om.model_for(r), om.model(pos))
                    self.assertTrue(set(OM.NEEDS & set(OM.FEATURES[pos])) <= set(om.model_for(r)["names"]))
                moved = sum(abs(om.predict(r)[0] - om.predict(q)[0]) > 0.01
                            for r, q in zip(fresh, self.poisoned(fresh)))
                self.assertGreater(moved, len(rows) // 2, (pos, age))

    def test_stale_ranks_are_ignored_at_rb_and_wr(self):
        """A scrape 4+ days before the game (the midweek state: last week's): the rank-free model, identical to the
        row with no ranks at all, whatever the ranks say."""
        om, _, test = self.models()
        for pos in ("RB", "WR"):
            rows = [r for r in test if r["pos"] == pos]
            for age in (4, 5, 7, 10, None):
                stale = [dict(r, **{OM.ECR_AGE: age}) for r in rows]
                for r, q in zip(stale, self.poisoned(stale)):
                    self.assertFalse(OM.rank_fresh(r), (pos, age))
                    bare = {k: v for k, v in r.items() if k not in OM.RANK_FIELDS}
                    self.assertIs(om.model_for(r), om.model(pos, without_needs=True))
                    self.assertEqual(om.predict(r), om.predict(q))
                    self.assertEqual(om.predict(r), om.predict(bare))
                    self.assertEqual(om.mean_value(r), om.mean_value(q))
                    self.assertFalse([c for c in om.predict(q)[1] if c["factor"] in OM.RANK_FIELDS])

    def test_te_is_ungated(self):
        om, _, test = self.models()
        rows = [r for r in test if r["pos"] == "TE"]
        for age in (2, 4, 9, None):
            for r in (dict(x, **{OM.ECR_AGE: age}) for x in rows):
                self.assertTrue(OM.rank_fresh(r))
                self.assertIs(om.model_for(r), om.model("TE"))
        olds = [dict(x, **{OM.ECR_AGE: 9}) for x in rows]
        self.assertTrue(any(abs(om.predict(r)[0] - om.predict(q)[0]) > 0.01 for r, q in zip(olds, self.poisoned(olds))))

    def test_no_usable_scrape_runs_without_ranks(self):
        om, _, test = self.models()
        for pos in OM.SKILL:
            for r in (x for x in test if x["pos"] == pos):
                bare = {k: v for k, v in r.items() if k not in OM.RANK_FIELDS and k != OM.ECR_AGE}
                nulls = dict(r, **dict.fromkeys(OM.RANK_FIELDS), **{OM.ECR_AGE: None})
                self.assertIs(om.model_for(bare), om.model(pos, without_needs=True))
                self.assertEqual(om.predict(bare), om.predict(nulls))

    def test_stale_rows_still_train_the_rank_model(self):
        """Training is not gated: every row with the ranks trains the rank model (research: base_walk)."""
        _, tr, _ = self.models()
        aged = [dict(r, **{OM.ECR_AGE: 8}) for r in tr]
        a, b = OM.OwnModels(tr, 2025), OM.OwnModels(aged, 2025)
        for pos in OM.SKILL:
            self.assertEqual(a.model(pos)["beta"], b.model(pos)["beta"], pos)

    def ecr(self):
        import ecr_hist as EH
        rows = [{"fp_page": "/nfl/rankings/ppr-wr.php", "id": "a", "ecr": "1.5", "scrape_date": "2026-11-20"},
                {"fp_page": "/nfl/rankings/ppr-wr.php", "id": "b", "ecr": "3.0", "scrape_date": "2026-11-20"},
                {"fp_page": "/nfl/rankings/ppr-wr.php", "id": "b", "ecr": "1.0", "scrape_date": "2026-11-27"},
                {"fp_page": "/nfl/rankings/ppr-wr.php", "id": "a", "ecr": "2.0", "scrape_date": "2026-11-27"},
                {"fp_page": "/nfl/rankings/ppr-te.php", "id": "c", "ecr": "1.0", "scrape_date": "2026-11-20"}]
        return EH.ECR(EH.pack_rows(rows, {2026: "2026-09-10"}), {"a": "sa", "b": "sb", "c": "sc"})

    def test_add_ecr_dates_the_scrape(self):
        """The age is from the scrape add_ecr reads (the latest strictly before the game's date): a scrape on game
        day is never used, and the gate opens only within 3 days."""
        e = self.ecr()
        want = {"2026-11-27": (7, False), "2026-11-28": (1, True), "2026-11-30": (3, True),
                "2026-12-01": (4, False), "2026-11-23": (3, True), "2026-11-24": (4, False)}
        for day, (age, fresh) in want.items():
            r = {"pos": "WR", "season": 2026, "week": 12, "team": "T0", "sleeper_id": "sa", "gameday": day, "om_g": 8}
            OM.add_ecr([r], None, e)
            self.assertEqual(r[OM.ECR_AGE], age, day)
            self.assertEqual(OM.rank_fresh(r), fresh, day)
        r = {"pos": "WR", "season": 2026, "week": 12, "team": "T0", "sleeper_id": "sa", "gameday": "2026-11-27"}
        OM.add_ecr([r], None, e)                       # game-day scrape (11-27) not read: 11-20's, a 1st of 2
        self.assertAlmostEqual(r["ecr_wk_l"], math.log(1))
        r = {"pos": "TE", "season": 2026, "week": 12, "team": "T0", "sleeper_id": "sc", "gameday": "2026-11-27"}
        OM.add_ecr([r], None, e)
        self.assertEqual((r[OM.ECR_AGE], OM.rank_fresh(r)), (7, True))     # TE: a week old still counts
        r = {"pos": "WR", "season": 2026, "week": 12, "team": "T0", "sleeper_id": "sa", "gameday": "2026-11-15"}
        OM.add_ecr([r], None, e)                       # before any scrape: no ranks, no age
        self.assertIsNone(r["ecr_wk_l"])
        self.assertIsNone(r[OM.ECR_AGE])
        self.assertFalse(OM.uses_ranks(r))

    @NEEDS_NUMPY
    def test_walk_follows_the_gate(self):
        """own_model_eval's walk (and the champion walk) serve each row as OwnModels does: fresh, stale and missing."""
        import matrix as M
        M.use_numpy()
        rows = synth(seasons=(2023, 2024, 2025), seed=4)
        rnd = random.Random(3)
        for r in rows:
            if r["pos"] in OM.SKILL:
                r[OM.ECR_AGE] = rnd.choice([1, 3, 4, 8])
                if rnd.random() < 0.15:
                    r.update(dict.fromkeys(OM.RANK_FIELDS))
        D = C.Data(rows)
        cols = E.Cols(D)
        s, w = 2025, 7
        train = (D.season < s) | ((D.season == s) & (D.week < w))
        om = OM.OwnModels([r for r, k in zip(rows, train) if k], s)
        for pos in OM.SKILL:
            pair = E.fit_gated(D, cols, train, pos, s, OM.FEATURES[pos], OM.ridge(pos))
            test = D.trainable & (D.season == s) & (D.week == w) & (D.pos == pos)
            got = E.predict_gated(D, cols, pair, test, pos, OM.FEATURES[pos])
            want = [om.predict(rows[i])[0] for i in np.where(test)[0]]
            np.testing.assert_allclose(got, want, rtol=1e-7, atol=1e-7, err_msg=pos)


class NoExpertRanks(unittest.TestCase):
    """Outside the Base (where RankGate rules), no FantasyPros rank reaches a keeper value or the page
    (owner, 5 Dec 2026). Breaking any of it must fail here."""

    def poisoned(self, rows, seed=5):
        rnd = random.Random(seed)
        out = copy.deepcopy(rows)
        for r in out:
            for k in OM.RANK_FIELDS:
                r[k] = rnd.choice([None, rnd.uniform(-1e6, 1e6)])
            r.update({"dyn_l": rnd.uniform(-1e6, 1e6), "dyn_na": 1e9, "experts": {"weekly": "WR1"}})
        return out


    def test_keeper_prospect_dynasty_rank_wr_only(self):
        """Restored 8 Dec 2026 (reports/research_ranks_back.md §7): the keeper prospect model reads the
        dynasty rank at WR only; RB and TE never do (tests/test_keepers.py holds the rules)."""
        import keepers as K
        for pos in K.PROSPECT_POS:
            has = [k for k in K.prospect_feature_list(pos) if k.startswith("dyn")]
            self.assertEqual(has, ["dyn_l", "dyn_na"] if pos == "WR" else [], pos)
        for pos, m in (K.load_params().get("prospect") or {}).items():
            if isinstance(m, dict) and "coef" in m and pos != "WR":
                self.assertFalse([k for k in list(m["coef"]) + list(m.get("fill") or {}) if k.startswith("dyn")], pos)

    def test_live_signals_carry_no_display_ranks(self):
        """The FantasyPros file is still fetched, for the ledger's record only: `experts` (the page's
        chips, the keeper and trade rows) stays empty."""
        import features as F

        class Fake:
            refreshed = {}

            def _csv(self, label, url, max_age=0, keep=()):
                if "playerids" in url:
                    return [{"fantasypros_id": "f1", "sleeper_id": "s1"}]
                return [{"page_type": "weekly-wr", "id": "f1", "pos": "WR", "ecr": "3", "scrape_date": "2026-12-04",
                         "team": "KC"},
                        {"page_type": "dynasty-wr", "id": "f1", "pos": "WR", "ecr": "9", "scrape_date": "2026-12-04",
                         "team": "KC"}]

            def sleeper(self, path):
                return []
        out = F.live_signals(Fake())
        self.assertEqual(out["experts"], {})
        self.assertEqual(out["ecr"], {"s1": {"pos": "WR", "wk": 3.0}})     # the ledger's record
        self.assertEqual(out["experts_date"], "2026-12-04")

    @NEEDS_NUMPY
    def test_numpy_walk_ignores_stale_ranks(self):
        """RankGate in the numpy walk: RB/WR rows whose scrape is 4+ days old score the same whatever the ranks."""
        rows = synth(seasons=(2024, 2025))
        for r in rows:
            r[OM.ECR_AGE] = 5
        bad = RankGate.poisoned(rows)
        pa = E.walk(C.Data(rows), E.Cols(C.Data(rows)), lambda p: OM.FEATURES[p], seasons=[2025], positions=("WR", "RB"))
        Db = C.Data(bad)
        pb = E.walk(Db, E.Cols(Db), lambda p: OM.FEATURES[p], seasons=[2025], positions=("WR", "RB"))
        self.assertTrue(np.array_equal(np.isnan(pa), np.isnan(pb)))
        self.assertTrue(np.allclose(pa[~np.isnan(pa)], pb[~np.isnan(pb)]))
        s, w = 2025, 6
        om = OM.OwnModels([r for r in rows if r["season"] < s or (r["season"] == s and r["week"] < w)], s)
        n = 0
        for i, r in enumerate(rows):
            if r["season"] == s and r["week"] == w and r["pos"] == "WR" and not np.isnan(pa[i]):
                self.assertAlmostEqual(pa[i], om.predict(r)[0], places=3)
                n += 1
        self.assertGreater(n, 5)


class TestedSources(unittest.TestCase):
    """Next Gen Stats and route share (tested 29 Nov 2026, not inputs): earlier weeks only; route
    share is dormant until nflverse publishes the season's participation."""

    def test_ngs_uses_only_earlier_weeks(self):
        import ngs
        rec = [{"season": "2026", "season_type": "REG", "week": str(w), "player_gsis_id": "g", "targets": "8",
                "avg_separation": str(sep), "avg_cushion": "6", "avg_intended_air_yards": "9",
                "percent_share_of_intended_air_yards": "30", "avg_yac_above_expectation": "1"}
               for w, sep in ((1, 2.0), (2, 4.0), (3, 9.0))]
        rec += [{"season": "2025", "season_type": "REG", "week": "5", "player_gsis_id": "h", "targets": "8",
                 "avg_separation": "3", "avg_cushion": "6", "avg_intended_air_yards": "9",
                 "percent_share_of_intended_air_yards": "20", "avg_yac_above_expectation": "0"}]
        n = ngs.NGS(ngs.pack_rows(rec, []))
        f3 = n.features("g", 2026, 3)
        prior = 3.0                      # 2025's league mean
        want = (ngs.K_REC * prior + 8 * 2.0 + 8 * 4.0) / (ngs.K_REC + 16)
        self.assertAlmostEqual(f3["ngs_sep"], want)          # week 3's own 9.0 is not known before it
        self.assertAlmostEqual(n.features("zz", 2026, 3)["ngs_sep"], prior)

    def test_route_share_is_dormant_without_the_season(self):
        import route_share as RS
        rs = RS.RouteShare({"2025": {"g": {"1": ["T0", 30, 40], "2": ["T0", 20, 40]}}})
        self.assertTrue(all(v is None for v in rs.features("g", 2026, 3, "WR").values()))
        f = rs.features("g", 2025, 3, "WR")
        self.assertAlmostEqual(f["rs_l4"], (0.75 + 0.5) / 2)


class UnplayedWeek(unittest.TestCase):
    """A scheduled team game without stats (next week's rows are built while this week is
    unplayed, or nflverse hasn't published it yet) is not a game anyone missed: rows for week
    N+1 carry the same history inputs as week N's. A game the team played without him still counts."""

    N = 12

    def _hist(self, wr_weeks=range(1, 12)):
        import news as NW
        pw, sn = [], []
        for w in range(1, self.N):            # stats published through week N-1; week N scheduled only
            pw.append(_stat("qb1", "QB", w, att=35))
            pw.append(_stat("rb", "RB", w, 2, 15))
            sn.append({"player": "Wide Out", "team": "T0", "week": str(w), "game_type": "REG",
                       "offense_pct": "0.9" if w == self.N - 1 else "0.6"})   # a snap jump in his last game
        pw += [dict(_stat("wr", "WR", w, 8), player_display_name="Wide Out") for w in wr_weeks]
        h = OM.History({2026: pw}, _sched(range(1, 18)), snaps={2026: sn})
        # listed (hamstring, Questionable) two weeks ago: an injury returner if he were "back"
        h.news = NW.News({2026: [{"season": 2026, "week": str(self.N - 2), "game_type": "REG", "gsis_id": "wr",
                                  "report_status": "Questionable", "practice_status": "Limited Participation in Practice",
                                  "report_primary_injury": "Hamstring"}]}, {})
        return h

    def _row(self, h, week):
        rows = [{"season": 2026, "week": week, "pos": "QB", "team": "T0", "gsis": "qb1", "p_play": 1.0, "qb_start": 1.0},
                {"season": 2026, "week": week, "pos": "WR", "team": "T0", "gsis": "wr", "p_play": 1.0,
                 "status": None, "practice": None}]
        return OM.add_fields(rows, h)[-1]

    KEYS = ("om_miss", "om_back", "om_b_snap_jump", "nw_r_inj", "nw_r_inj_shr", "om_newqb", "om_g", "om_shr")

    def test_next_week_rows_match_this_weeks(self):
        h = self._hist()
        a, b = self._row(h, self.N), self._row(h, self.N + 1)
        self.assertEqual({k: a[k] for k in self.KEYS}, {k: b[k] for k in self.KEYS})
        self.assertEqual((b["om_miss"], b["om_back"], b["nw_r_inj"]), (0.0, 0.0, 0.0))
        self.assertGreater(b["om_b_snap_jump"], 0.0)            # not zeroed as for a returner
        self.assertEqual(h.new_qb("qb1", "T0", 2026, self.N + 1), h.new_qb("qb1", "T0", 2026, self.N))
        self.assertEqual(h.team_recent("T0", 2026, self.N + 1), h.team_recent("T0", 2026, self.N))

    def test_a_game_the_team_played_without_him_still_counts(self):
        h = self._hist(wr_weeks=range(1, self.N - 1))           # the team played week N-1; he didn't
        r = self._row(h, self.N)
        self.assertEqual((r["om_miss"], r["om_back"]), (1.0, 1.0))
        self.assertEqual(r["nw_r_inj"], 1.0)                     # listed hurt: an injury returner
        self.assertEqual(r["om_b_snap_jump"], 0.0)
        nxt = self._row(h, self.N + 1)                           # week N unplayed: still one game missed
        self.assertEqual((nxt["om_miss"], nxt["om_back"], nxt["nw_r_inj"]), (1.0, 1.0, 1.0))

    def test_returner_news_is_read_as_of_the_next_game(self):
        """The absence's injury listings are looked up back from the game his team plays next
        (History.news_week), so an unplayed week doesn't push an early listing out of the window."""
        import news as NW
        h = self._hist(wr_weeks=range(1, self.N - 1))           # missed week N-1
        h.news = NW.News({2026: [{"season": 2026, "week": str(self.N - 3), "game_type": "REG", "gsis_id": "wr",
                                  "report_status": "Questionable", "practice_status": "Limited Participation in Practice",
                                  "report_primary_injury": "Hamstring"}]}, {})
        self.assertEqual(h.news_week("T0", 2026, self.N + 1), self.N)
        self.assertEqual(h.news_week("T0", 2026, self.N), self.N)
        a, b = self._row(h, self.N), self._row(h, self.N + 1)
        self.assertEqual(a["nw_r_inj"], 1.0)
        self.assertEqual({k: a[k] for k in self.KEYS}, {k: b[k] for k in self.KEYS})

class BackupQBMean(unittest.TestCase):
    """A QB who isn't the expected starter is valued at his backup share (qb_backup), which replaces
    the model's value; his mean (for sums) must not lose a median offset that played no part in it."""

    def test_mean_of_a_backup_is_his_backup_share(self):
        contrib = [{"factor": "pass_att", "points": 3.0},
                   {"factor": "calib", "points": -5.24},
                   {"factor": "qb_change", "value": 0.9, "points": -0.4},
                   {"factor": "qb_backup", "value": 1.45, "points": -3.6}]
        self.assertEqual(OM.mean_of(1.45, contrib), 1.45)
        # A starter keeps the rule: the offset comes off, the QB layer's multiplier stays.
        self.assertAlmostEqual(OM.mean_of(9.0, contrib[:3]), (9.0 / 0.9 + 5.24) * 0.9)

    def test_mean_value_of_a_backup_qb(self):
        rows = synth()
        om = OM.OwnModels([r for r in rows if r["week"] < 8], 2025)
        r = dict(next(r for r in rows if r["pos"] == "QB"), season=2025, week=8, qb_start=0.0, qb_own=1.7)
        om.model("QB")["calib"] = {"mode": "step"}               # a large offset, as live QB bins have
        om.model("QB")["offsets"] = {b: -4.0 for b in range(10)}
        v, contrib = om.predict(r)
        self.assertEqual(v, 1.7)
        self.assertIn("calib", [c["factor"] for c in contrib])
        self.assertEqual(om.mean_value(r), 1.7)


class Calibration(unittest.TestCase):
    """The median calibration (code review OM-4, reports/research_offsets.md): the monotone modes never
    put a lower ridge value above a higher one; the step mode is the old per-bin offset exactly."""

    @staticmethod
    def sample(seed, n):
        rnd = random.Random(seed)
        vals = [max(0.0, rnd.gauss(8, 5)) * rnd.choice((1, 1, 1, 0.3, 2)) for _ in range(n)]
        # skewed, noisy actuals with bin-to-bin swings that make the step offsets jump around
        acts = [max(0.0, v + rnd.choice((-3, 4, -2, 6)) * (int(v) % 3 - 1) + rnd.expovariate(0.2) - 4)
                for v in vals]
        return vals, acts

    def test_monotone_modes_never_reverse_on_random_inputs(self):
        for mode in ("interp", "isotonic"):
            for seed in range(40):
                vals, acts = self.sample(seed, random.Random(seed).randint(40, 900))
                cal = OM.calib_fit(vals, acts, mode)
                ks = cal["knots"]
                self.assertTrue(all(b[0] > a[0] for a, b in zip(ks, ks[1:])), (mode, seed))
                self.assertTrue(all(b[1] >= a[1] for a, b in zip(ks, ks[1:])), (mode, seed))
                grid = sorted(random.Random(seed + 7).uniform(-1, 45) for _ in range(400)) + [0.0, 3.0, 9.0, 20.0]
                grid.sort()
                out = [max(OM.calib_value(cal, v), 0.0) for v in grid]
                for v0, v1, a, b in zip(grid, grid[1:], out, out[1:]):
                    self.assertGreaterEqual(b, a - 1e-9, f"{mode} seed {seed}: {v0:.3f}->{a:.3f}, {v1:.3f}->{b:.3f}")

    def test_live_calibration_is_the_adopted_monotone_mode(self):
        """reports/research_offsets.md: "interp" is adopted on the sound path (owner, 2 Dec 2026): the
        median must not fall as the projection rises. The step offsets reverse; the live mode must not."""
        self.assertEqual(OM.CALIB_MODE, "interp")

    def test_fitted_monotone_modes_never_reverse(self):
        """Every monotone mode, fitted by OwnModels: a higher ridge value is never published lower."""
        rows = synth(seasons=(2023, 2024, 2025), seed=11)
        saved = OM.CALIB_MODE
        try:
            for mode in OM.CALIB_MODES:
                if mode == "step":
                    continue
                OM.CALIB_MODE = mode
                om = OM.OwnModels([r for r in rows if r["season"] < 2025 or r["week"] < 6], 2025)
                for pos in OM.CALIB_POS:
                    m = om.model(pos)
                    grid = [i / 20 for i in range(0, 700)]
                    out = [max(v + OM.calib_offset(m, v), 0.0) for v in grid]
                    self.assertTrue(all(b >= a - 1e-9 for a, b in zip(out, out[1:])), (mode, pos))
        finally:
            OM.CALIB_MODE = saved

    def test_pool_adjacent_violators(self):
        """Medians 1, 5, 3, 7: the 5 and 3 blocks pool (median of their rows), the rest stay."""
        blocks = [[[1.0], [1.0]], [[2.0, 2.1], [5.0, 5.0]], [[3.0, 3.1], [2.0, 3.0]], [[4.0], [7.0]]]
        out = OM._pav_median(blocks)
        self.assertEqual([statistics.median(b[1]) for b in out], [1.0, 4.0, 7.0])
        ks = OM._knots(out)
        self.assertEqual([k[1] for k in ks], [1.0, 4.0, 7.0])
        # the random samples do produce falling bins before pooling (so the monotone test bites)
        falls = 0
        for seed in range(40):
            vals, acts = self.sample(seed, random.Random(seed).randint(40, 900))
            st = OM.calib_fit(vals, acts, "step")["offsets"]
            ys = [(b, OM.CALIB_EDGES[b - 1] if b else 0.0) for b in sorted(st)]
            falls += any(st[b1] - st[b0] < -(e1 - e0) for (b0, e0), (b1, e1) in zip(ys, ys[1:]))
        self.assertGreater(falls, 0)

    def test_step_mode_can_reverse(self):
        """The reason for the monotone modes: a falling offset at a bin edge reverses two players."""
        m = {"offsets": {3: 1.0, 4: -0.5}}   # bins 7-9 and 9-12
        self.assertGreater(8.99 + OM.calib_offset(m, 8.99), 9.0 + OM.calib_offset(m, 9.0))

    def test_step_mode_is_the_old_bin_offset(self):
        vals, acts = self.sample(3, 600)
        cal = OM.calib_fit(vals, acts, "step")
        res = {}
        for v, a in zip(vals, acts):
            res.setdefault(OM.calib_bin(v), []).append(a - v)
        self.assertEqual(cal["offsets"], {b: statistics.median(x) for b, x in res.items() if len(x) >= OM.CALIB_MIN})
        for v in (0.5, 4.0, 8.99, 9.0, 30.0):
            self.assertEqual(OM.calib_value(cal, v), v + cal["offsets"].get(OM.calib_bin(v), 0.0))

    def test_isotonic_is_the_median_where_flat(self):
        """Isotonic on data whose median actual is a constant c puts every knot at about c."""
        rnd = random.Random(1)
        vals = [rnd.uniform(0, 20) for _ in range(3000)]
        acts = [10.0 + rnd.choice((-1, 1)) * rnd.expovariate(0.5) for _ in vals]
        ks = OM.calib_fit(vals, acts, "isotonic")["knots"]
        self.assertTrue(all(abs(y - 10.0) < 1.5 for _, y in ks))

    def test_extrapolation_keeps_the_end_offsets(self):
        cal = {"mode": "isotonic", "knots": [[2.0, 1.0], [10.0, 12.0]]}
        self.assertAlmostEqual(OM.calib_value(cal, 30.0), 32.0)    # top: offset +2 held (slope 1)
        self.assertAlmostEqual(OM.calib_value(cal, 0.5), -0.5)     # bottom: offset -1 held
        self.assertAlmostEqual(OM.calib_value(cal, 6.0), 6.5)      # straight line between knots

    def test_unknown_mode_and_too_few_rows(self):
        with self.assertRaises(ValueError):
            OM.calib_fit([1.0], [1.0], "bins")
        self.assertEqual(OM.calib_fit([1.0] * 5, [2.0] * 5, "isotonic")["knots"], [])
        self.assertEqual(OM.calib_value({"mode": "isotonic", "knots": []}, 4.0), 4.0)

    def test_every_mode_through_the_model(self):
        """fit + predict in each mode: ridge order kept by the monotone modes, the factor table adds up,
        and mean_value removes exactly the calibration."""
        rows = synth(seasons=(2023, 2024, 2025), seed=9)
        test = [r for r in rows if r["season"] == 2025 and r["week"] == 9 and r["played"]]
        saved = OM.CALIB_MODE
        try:
            for mode in OM.CALIB_MODES:
                OM.CALIB_MODE = mode
                om = OM.OwnModels([r for r in rows if r["season"] < 2025 or r["week"] < 9], 2025)
                for pos in (p for p in ("RB", "WR", "TE") if OM.FIT_MODE[p] == "mean_shift"):
                    self.assertEqual(om.model(pos)["calib"]["mode"], mode)
                    out = []
                    for r in (r for r in test if r["pos"] == pos):
                        v, contrib = om.predict(r)
                        base = om.model_for(r)["beta"][0]
                        if v > 0 and om.mean_value(r) > 0:     # no floor at 0 in play
                            self.assertAlmostEqual(base + sum(c["points"] for c in contrib), v, places=1)
                        self.assertAlmostEqual(om.mean_value(r), max(v - sum(c["points"] for c in contrib
                                                                                 if c["factor"] == "calib"), 0.0))
                        raw = om.mean_value(r)
                        mult = next((c["value"] for c in contrib if c["factor"] == "qb_change"), 1.0)
                        out.append((raw / mult, v / mult))
                    if mode != "step":
                        out.sort()
                        self.assertTrue(all(b[1] >= a[1] - 1e-6 for a, b in zip(out, out[1:])), (mode, pos))
        finally:
            OM.CALIB_MODE = saved

    @NEEDS_NUMPY
    def test_numpy_twin_in_every_mode(self):
        import matrix as M
        M.use_numpy()
        rows = synth(seasons=(2023, 2024, 2025), seed=4)
        D = C.Data(rows)
        cols = E.Cols(D)
        s, w = 2025, 7
        train = (D.season < s) | ((D.season == s) & (D.week < w))
        saved = OM.CALIB_MODE
        try:
            for mode in OM.CALIB_MODES:
                OM.CALIB_MODE = mode
                om = OM.OwnModels([r for r, k in zip(rows, train) if k], s)
                for pos in OM.CALIB_POS:
                    m = E.fit_np(D, cols, train, pos, s, OM.FEATURES[pos], OM.ridge(pos), True)
                    m2 = E.fit_np(D, cols, train, pos, s, OM.FEATURES[pos], OM.ridge(pos), True,
                                  opts={"calib_mode": mode})
                    test = D.trainable & (D.season == s) & (D.week == w) & (D.pos == pos)
                    want = [om.predict(rows[i])[0] for i in np.where(test)[0]]
                    for mm in (m, m2):
                        np.testing.assert_allclose(E.predict_np(D, cols, mm, test, pos), want, rtol=1e-7, atol=1e-7,
                                                   err_msg=f"{mode} {pos}")
        finally:
            OM.CALIB_MODE = saved


class FitMode(unittest.TestCase):
    """own_model.FIT_MODE: one table says how each position's shown number is fitted. "median" is a
    direct median fit (fit_median) with no shift on top; the mean stays the ridge fit."""

    def setUp(self):
        self.saved = dict(OM.FIT_MODE)
        self.rows = synth(seasons=(2023, 2024, 2025), seed=9)
        self.train = [r for r in self.rows if r["season"] < 2025 or r["week"] < 9]
        self.test = [r for r in self.rows if r["season"] == 2025 and r["week"] == 9 and r["played"]]

    def tearDown(self):
        OM.FIT_MODE.clear()
        OM.FIT_MODE.update(self.saved)

    def mode(self, **kw):
        OM.FIT_MODE.update(kw)

    def test_the_table(self):
        """The adopted modes (reports/research_median_fit.md): TE on the median fit, the rest on the
        mean fit + shift. Removing the switch, or moving a position without a full check, fails here."""
        self.assertEqual(set(OM.FIT_MODE), set(OM.POSITIONS))
        self.assertTrue(all(v in OM.FIT_MODES for v in OM.FIT_MODE.values()))
        self.assertEqual({p for p, v in OM.FIT_MODE.items() if v == "median"}, {"RB", "WR", "TE"})
        m = OM.OwnModels(self.train, 2025).model("TE")
        self.assertEqual((m["fit"], OM.fit_label(m)), ("median", "median"))

    def test_the_switch_is_general(self):
        """Any position can be switched: the same code path, no position named in the logic."""
        for pos in ("RB", "WR", "TE", "QB", "DEF"):
            self.mode(**{p: "mean_shift" for p in OM.POSITIONS})
            a = OM.OwnModels(self.train, 2025)
            self.assertIn("calib", a.model(pos))
            self.assertEqual(OM.fit_label(a.model(pos)), "mean_shift")
            self.mode(**{pos: "median"})
            b = OM.OwnModels(self.train, 2025)
            m = b.model(pos)
            self.assertEqual(m["fit"], "median")
            self.assertNotIn("calib", m)
            self.assertEqual(m["offsets"], {})
            self.assertEqual(m["mean_beta"], a.model(pos)["beta"])
            self.assertNotEqual(m["beta"], m["mean_beta"])
            rows = [r for r in self.test if r["pos"] == pos and r.get("qb_start", 1.0) != 0.0]
            self.assertTrue(any(abs(a.predict(r)[0] - b.predict(r)[0]) > 0.05 for r in rows), pos)
            for r in rows:
                v, contrib = b.predict(r)
                self.assertFalse([c for c in contrib if c["factor"] == "calib"])     # no shift row
                if v > 0:                                                             # the table adds up
                    self.assertAlmostEqual(m["beta"][0] + sum(c["points"] for c in contrib), v, places=1)
                # the mean is the ridge fit's, layer multiplier kept: the mean model's value before its shift
                mult = next((c["value"] for c in contrib if c["factor"] == "qb_change"), 1.0)
                va, ca = a.predict(r)
                multa = next((c["value"] for c in ca if c["factor"] == "qb_change"), 1.0)
                if va > 0:       # (the mean model's own mean is rebuilt from its rounded shift row)
                    self.assertAlmostEqual(b.mean_value(r) / mult, a.mean_value(r) / multa, delta=0.02)

    def test_it_is_a_median_fit(self):
        """About half the training results fall under the median fit, its absolute error is no worse
        than the ridge's, and it has converged."""
        self.mode(TE="median")
        om = OM.OwnModels(self.train, 2025)
        m = om.model("TE")
        data, xs = OM._train(om.rows, "TE", m["names"])
        mean = {**m, "beta": m["mean_beta"]}
        lad = [OM._ridge(m, x) for x in xs]
        rdg = [OM._ridge(mean, x) for x in xs]
        y = [r["actual"] for r in data]
        under = sum(a < v for a, v in zip(y, lad)) / len(y)
        self.assertGreater(under, 0.44)
        self.assertLess(under, 0.56)
        self.assertLessEqual(sum(abs(a - v) for a, v in zip(y, lad)), sum(abs(a - v) for a, v in zip(y, rdg)))
        more = OM.fit_median(om.rows, "TE", 2025, mean, iters=OM.LAD_ITERS + 10)
        self.assertLess(max(abs(a - b) for a, b in zip(more, m["beta"])), 0.05)
        self.assertEqual(OM.fit_median(om.rows, "TE", 2025, mean, iters=0), m["mean_beta"])   # starts at the ridge

    def test_one_pass_is_the_named_rule(self):
        """The rule named before the full check, pinned without numpy: a row's working weight is its
        data weight / max(|miss|, LAD_EPS), and the penalty keeps the ridge fit's ratio to the total
        weight (lam x sum(a) / sum(w)). One pass from the ridge solution, solved here by model.wls."""
        from model import wls
        self.mode(TE="mean_shift")
        om = OM.OwnModels(self.train, 2025)
        m = om.model("TE")
        data, xs = OM._train(om.rows, "TE", m["names"])
        w = OM._shares(data, 2025)
        k = len(m["names"])
        X = [[1.0] + [(x[i] - m["mu"][i]) / m["sd"][i] for i in range(k)] for x in xs]
        y = [float(r["actual"]) for r in data]
        a = [wi / max(abs(yi - sum(b * z for b, z in zip(m["beta"], r))), OM.LAD_EPS) for r, yi, wi in zip(X, y, w)]
        lam = OM.RIDGE["TE"] * sum(w) / len(data) * sum(a) / sum(w)
        pen = [[1.0 if j == i + 1 else 0.0 for j in range(k + 1)] for i in range(k)]
        want = wls(X + pen, y + [0.0] * k, a + [lam] * k)
        got = OM.fit_median(om.rows, "TE", 2025, m, iters=1)
        for p, q in zip(want, got):
            self.assertAlmostEqual(p, q, places=7)
        self.assertEqual((OM.LAD_EPS, OM.LAD_ITERS), (0.25, 30))       # the tested constants

    def test_cache_and_fast_build_fallback(self):
        self.mode(TE="median")
        fits = []
        real = OM.fit_median
        OM.fit_median = lambda *a, **k: (fits.append(1), real(*a, **k))[1]
        try:
            with tempfile.TemporaryDirectory() as d:
                # a fast build with no cached fit: the mean fit + shift, labelled, with a warning
                f = OM.OwnModels(self.train, 2025, cache_dir=d, fast=True)
                m = f.model("TE")
                self.assertEqual((fits, OM.fit_label(m)), ([], OM.FIT_FALLBACK))
                self.assertIn("calib", m)
                self.assertNotIn("mean_beta", m)
                self.assertTrue(f.warnings and "TE" in f.warnings[0] and "mean fit" in f.warnings[0])
                self.mode(TE="mean_shift")
                plain = OM.OwnModels(self.train, 2025)
                r = next(r for r in self.test if r["pos"] == "TE")
                self.assertEqual(f.predict(r), plain.predict(r))
                self.assertAlmostEqual(f.mean_value(r), plain.mean_value(r))
                self.mode(TE="median")
                # a full build fits once and keeps it; the next build with the same rows reads it
                a = OM.OwnModels(self.train, 2025, cache_dir=d)
                ma = a.model("TE")
                self.assertEqual((len(fits), ma["fit"], a.warnings), (1, "median", []))
                b = OM.OwnModels(self.train, 2025, cache_dir=d)
                self.assertEqual((b.model("TE")["beta"], len(fits)), (ma["beta"], 1))
                f = OM.OwnModels(self.train, 2025, cache_dir=d, fast=True)
                self.assertEqual((f.model("TE")["beta"], len(fits), f.warnings), (ma["beta"], 1, []))
                # revised data, same week: a full build refits; a fast build keeps the week's cached fit
                rev = [dict(r, actual=r["actual"] + 1.0) if r.get("actual") is not None and r["pos"] == "TE"
                       and r["week"] == 5 else r for r in self.train]
                f = OM.OwnModels(rev, 2025, cache_dir=d, fast=True)
                self.assertEqual((f.model("TE")["beta"], len(fits), f.warnings), (ma["beta"], 1, []))
                self.assertNotEqual(f.model("TE")["mean_beta"], ma["mean_beta"])
                c = OM.OwnModels(rev, 2025, cache_dir=d)
                self.assertNotEqual(c.model("TE")["beta"], ma["beta"])
                self.assertEqual(len(fits), 2)
                # a week added since the last full build: a fast build serves the latest earlier week's
                # median fit for the same inputs, labelled, with a warning; a full build fits
                later = [r for r in self.rows if r["season"] < 2025 or r["week"] < 10]
                f = OM.OwnModels(later, 2025, cache_dir=d, fast=True)
                ml = f.model("TE")
                self.assertEqual((OM.fit_label(ml), ml["fit"], len(fits)), (OM.FIT_EARLIER, "median", 2))
                self.assertEqual(ml["beta"], c.model("TE")["beta"])
                self.assertTrue(f.warnings and "median fit of" in f.warnings[0])
                # never a later week's fit (a replay), and never a fit made under other constants
                early = [r for r in self.rows if r["season"] < 2025 or r["week"] < 8]
                f = OM.OwnModels(early, 2025, cache_dir=d, fast=True)
                self.assertEqual(OM.fit_label(f.model("TE")), OM.FIT_FALLBACK)
                with mock.patch.object(OM, "LAD_EPS", 0.5):
                    f = OM.OwnModels(self.train, 2025, cache_dir=d, fast=True)
                    self.assertEqual(OM.fit_label(f.model("TE")), OM.FIT_FALLBACK)
                with mock.patch.object(OM, "FIELDS_VERSION", OM.FIELDS_VERSION + 1):
                    f = OM.OwnModels(later, 2025, cache_dir=d, fast=True)
                    self.assertEqual(OM.fit_label(f.model("TE")), OM.FIT_FALLBACK)
                # an unreadable cache file is a miss, never an error
                for p in Path(d).glob("own_median_*.json"):
                    p.write_text("{broken")
                self.assertEqual(OM.OwnModels(self.train, 2025, cache_dir=d).model("TE")["fit"], "median")
            # without a cache folder every fit is made in place
            n = len(fits)
            self.assertEqual(OM.OwnModels(self.train, 2025).model("TE")["fit"], "median")
            self.assertEqual(len(fits), n + 1)
        finally:
            OM.fit_median = real

    def test_one_warning_line_per_reason(self):
        """Positions falling back for one reason share one line, named in POSITIONS order (a fast
        build without a cached fit showed one near-identical line per position)."""
        self.mode(RB="median", WR="median", TE="median")
        f = OM.OwnModels(self.train, 2025, fast=True)
        for pos in ("TE", "WR", "RB"):
            self.assertEqual(OM.fit_label(f.model(pos)), OM.FIT_FALLBACK)
        self.assertEqual(f.warnings, ["RB, WR and TE use the mean fit + median shift on this build "
                                      "(no cached median fit on a fast build)."])
        two = OM.OwnModels(self.train, 2025, fast=True)
        two.model("WR"), two.model("RB")
        self.assertEqual(len(two.warnings), 1)
        self.assertTrue(two.warnings[0].startswith("RB and WR use the mean fit"))
        one = OM.OwnModels(self.train, 2025, fast=True)
        one.model("TE")
        self.assertTrue(one.warnings[0].startswith("TE uses the mean fit"))
        # the earlier-fit case: one line per number of weeks, each reason once
        rk = lambda p: (p, any(n in OM.NEEDS for n in OM.FEATURES.get(p, [])))    # the fit model(p) makes
        f._fit_notes.update({rk("DEF"): ("earlier", 11), rk("WR"): ("earlier", 11), rk("K"): ("earlier", 10)})
        w = f.warnings
        self.assertEqual(len(w), 3)
        self.assertIn("RB and TE use the mean fit + median shift", w[0])
        self.assertTrue(w[1].startswith("WR and DEF use the median fit of 11 weeks (this build has"))
        self.assertTrue(w[2].startswith("K uses the median fit of 10 weeks"))
        f._fit_notes.update({rk(p): ("fallback", "the median fit could not be solved") for p in OM.POSITIONS})
        self.assertEqual(len(f.warnings), 1)
        self.assertLessEqual(max(len(x) for x in f.warnings), 140)

    def test_rank_safe_drops_every_rank_value(self):
        """Owner's rule: expert ranks are model inputs, never a number outside the Draft board. A factor
        table leaving the model keeps each rank input's points (it still sums) but not its value or
        the rank in its label; every other row is untouched."""
        rows = [{"factor": f, "label": OM.LABELS.get(f, f), "value": 0.25, "points": 0.5}
                for f in sorted(OM.RANK_FIELDS)]
        other = {"factor": "implied", "label": "Team implied points", "value": 24.5, "points": 1.2}
        got = OM.rank_safe(rows + [other])
        self.assertEqual(got[-1], other)
        for c in got[:-1]:
            self.assertNotIn("value", c, c)
            self.assertEqual(c["label"], OM.RANK_LABEL)
            self.assertNotIn("rank", c["label"].lower())
        self.assertAlmostEqual(sum(c["points"] for c in got), sum(c["points"] for c in rows + [other]))
        self.assertIn("value", rows[0])                     # a copy: the in-process table keeps it
        self.assertIsNone(OM.rank_safe(None))

    def test_fit_notes_keyed_by_fit(self):
        """Two median fits per position with NEEDS inputs (ranked and rank-free): one fit's note
        never overwrites the other's, and a position whose two fits agree is named once."""
        self.mode(RB="median", WR="median", TE="median")
        pos = next(p for p in ("RB", "WR", "TE") if any(n in OM.NEEDS for n in OM.FEATURES[p]))
        f = OM.OwnModels(self.train, 2025, fast=True)
        f.model(pos), f.model(pos, without_needs=True)
        self.assertEqual(set(f._fit_notes), {(pos, True), (pos, False)})
        self.assertEqual(f.warnings, [f"{pos} uses the mean fit + median shift on this build "
                                      "(no cached median fit on a fast build)."])
        # different notes: both kept, each fit named
        f._fit_notes[(pos, False)] = ("earlier", 7)
        self.assertEqual(f._fit_notes[(pos, True)][0], "fallback")
        w = f.warnings
        self.assertEqual(len(w), 2, w)
        self.assertTrue(w[0].startswith(f"{pos} (with ranks) uses the mean fit"), w)
        self.assertTrue(w[1].startswith(f"{pos} (rank-free) uses the median fit of 7 weeks"), w)
        # a position with no NEEDS input has one note key whatever the caller asked
        plain = next(p for p in OM.POSITIONS if OM.FEATURES.get(p) and not any(n in OM.NEEDS for n in OM.FEATURES[p]))
        self.mode(**{plain: "median"})
        g = OM.OwnModels(self.train, 2025, fast=True)
        g.model(plain), g.model(plain, without_needs=True)
        self.assertTrue(set(g._fit_notes) <= {(plain, False)}, g._fit_notes)

    def test_one_model_per_position(self):
        """Since the ranks left (5 Dec 2026) a median position has one model, the median fit, on every row."""
        self.mode(TE="median", QB="median")
        om = OM.OwnModels(self.train, 2025)
        self.assertEqual(om.model("TE")["fit"], "median")
        r = dict(next(r for r in self.test if r["pos"] == "TE"))
        self.assertIs(om.model_for(r), om.model("TE"))
        self.assertTrue(OM.uses_median("TE", OM.FEATURES["TE"]))
        self.assertEqual(om.model("QB")["fit"], "median")

    def test_stdlib_only(self):
        """The median fit runs without numpy (CI has none): the module never imports it."""
        src = (ROOT / "scripts" / "own_model.py").read_text()
        self.assertNotIn("import numpy", src)
        self.assertNotIn("np.", src)

    @NEEDS_NUMPY
    def test_matches_the_numpy_twin(self):
        """own_model_eval.fit_np (the full checks' walker) fits the same median model."""
        self.mode(TE="median")
        D = C.Data(self.rows, None)
        cols = E.Cols(D)
        names = OM.FEATURES["TE"]
        train = (D.season < 2025) | (D.week < 9)
        got = E.fit_np(D, cols, train, "TE", 2025, names)
        want = OM.OwnModels(self.train, 2025).model("TE")
        self.assertIn("calib", E.fit_np(D, cols, train, "TE", 2025, names, plain=True))   # research walkers' mean fit
        self.assertNotIn("calib", got)
        for a, b in zip(want["beta"], got["beta"]):
            self.assertAlmostEqual(a, float(b), places=6)
        # asked for the mean (calib=False: the range table's projection), it is the ridge fit in every mode
        mean = E.fit_np(D, cols, train, "TE", 2025, names, calib=False)
        for a, b in zip(want["mean_beta"], mean["beta"]):
            self.assertAlmostEqual(a, float(b), places=8)
        self.mode(TE="mean_shift")
        self.assertIn("calib", E.fit_np(D, cols, train, "TE", 2025, names))


class PlayerEffect(unittest.TestCase):
    """own_model.PLAYER_EFFECT (reports/research_player_effect.md): a shrunk, point-in-time player effect
    added to the shown number of a switched position, as one factor row; the mean never moves."""

    def setUp(self):
        self.rows = synth(seasons=(2023, 2024, 2025), seed=9)
        self.train = [r for r in self.rows if r["season"] < 2025 or r["week"] < 9]
        self.test = [r for r in self.rows if r["season"] == 2025 and r["week"] == 9 and r["played"]]
        self.key = lambda r: "g" + r["sleeper_id"]

    def resid(self, pos, cfg=None, through=None, shift=3.0):
        """Every player of `pos` but p-last: games in 2024 and 2025 (and one AT the test week, one long ago)."""
        ids = sorted({r["sleeper_id"] for r in self.rows if r["pos"] == pos})
        d = {}
        for j, sid in enumerate(ids[:-1]):
            x = shift * (1 if j % 2 else -1) * (1 + j % 3)
            d["g" + sid] = [[2022, 4, 500.0], [2024, 6, x], [2025, 3, x + 1], [2025, 8, x - 1], [2025, 9, 900.0]]
        return OM.Residuals({pos: d}, cfg, through), "g" + ids[-1]

    def test_the_table(self):
        """One switch per position, all off (owner, 4 Dec 2026: WR passed the full check but is testing only).
        Switching any on without the owner's go-ahead fails here."""
        self.assertEqual(set(OM.PLAYER_EFFECT), set(OM.POSITIONS))
        self.assertEqual({p for p, v in OM.PLAYER_EFFECT.items() if v}, set())
        self.assertEqual((OM.PE_K, OM.PE_PAST_W), (30.0, 0.7))

    def test_the_effect_by_hand(self):
        """n/(n+30) x (his weighted mean residual - the position's): games strictly before the week, this
        season at 1 and last at 0.7; nothing older, nothing at or after the week."""
        res = OM.Residuals({"WR": {"a": [[2023, 9, 50.0], [2024, 5, 10.0], [2025, 3, 4.0], [2025, 8, 100.0], [2025, 9, 7.0]],
                                   "b": [[2024, 5, -2.0], [2025, 3, 0.0], [2025, 8, -100.0]]}})
        e, n = res.effect("WR", "a", 2025, 8)
        self.assertAlmostEqual(n, 1.7)
        pm = (0.7 * (10 - 2) + (4 + 0)) / (0.7 * 2 + 2)
        self.assertAlmostEqual(e, 1.7 / 31.7 * ((0.7 * 10 + 4) / 1.7 - pm), places=9)
        self.assertAlmostEqual(e, 0.19558, places=4)
        e9, n9 = res.effect("WR", "a", 2025, 9)          # week 8 is now known; week 9 itself never
        self.assertAlmostEqual(n9, 2.7)
        self.assertAlmostEqual(e9, 2.7 / 32.7 * ((0.7 * 10 + 4 + 100) / 2.7 - (0.7 * 8 + 4 + 0) / 5.4), places=9)
        self.assertEqual(res.effect("WR", "a", 2025, 8, k=0.0)[0], (0.7 * 10 + 4) / 1.7 - pm)
        self.assertEqual(res.effect("WR", None, 2025, 8), (0.0, 0.0))        # no key
        self.assertEqual(res.effect("WR", "nobody", 2025, 8), (0.0, 0.0))    # no games
        self.assertEqual(res.effect("RB", "a", 2025, 8), (0.0, 0.0))         # another position's history
        self.assertEqual(res.effect("WR", "a", 2027, 8), (0.0, 0.0))         # two seasons on: nothing counts
        self.assertAlmostEqual(res.effect("WR", "a", 2026, 1)[1], 0.7 * 3)   # a new season: last season's games at 0.7

    def test_the_switch_is_general(self):
        """Any position can be switched: shown = max(before + effect, 0), one factor row, the table adds
        up, the mean is the one without the effect; off, unknown players and backup QBs are untouched."""
        for pos in ("WR", "RB", "TE", "QB", "K"):
            res, missing = self.resid(pos)
            plain = OM.OwnModels(self.train, 2025)
            rows = [r for r in self.test if r["pos"] == pos]
            with mock.patch.dict(OM.PLAYER_EFFECT, {p: p == pos for p in OM.POSITIONS}):
                om = OM.OwnModels(self.train, 2025, residuals=res, key_of=self.key)
                moved = 0
                for r in rows:
                    v0, c0 = plain.predict(r)
                    v, c = om.predict(r)
                    pe = [x for x in c if x["factor"] == OM.PE_FACTOR]
                    if self.key(r) == missing or any(x["factor"] == "qb_backup" for x in c0):
                        self.assertEqual((v, c), (v0, c0))
                        continue
                    e, n = res.effect(pos, self.key(r), 2025, 9)
                    self.assertAlmostEqual(n, 2.7)
                    self.assertLess(abs(e), 5.0)                       # the 900 at week 9 and the 500 of 2022 are not in it
                    self.assertAlmostEqual(v, max(v0 + e, 0.0), places=9)
                    self.assertEqual(len(pe), 1)
                    self.assertEqual(c[:-1], c0)
                    self.assertEqual((pe[0]["points"], pe[0]["value"], pe[0]["label"]),
                                     (round(v - v0, 2), 2.7, OM.LABELS[OM.PE_FACTOR]))
                    # the table adds up exactly as well as it did before the effect (a floor at 0 has no row)
                    self.assertAlmostEqual(sum(x["points"] for x in c) - v, sum(x["points"] for x in c0) - v0, delta=0.006)
                    self.assertAlmostEqual(om.mean_value(r), plain.mean_value(r), delta=0.011)   # the mean never moves
                    moved += abs(v - v0) > 0.05
                self.assertGreater(moved, 3, pos)
                self.assertEqual(om.warnings, [])
            with mock.patch.dict(OM.PLAYER_EFFECT, {p: False for p in OM.POSITIONS}):
                om = OM.OwnModels(self.train, 2025, residuals=res, key_of=self.key)
                self.assertTrue(all(om.predict(r) == plain.predict(r) for r in rows))

    def test_never_below_zero(self):
        res, _ = self.resid("WR", shift=400.0)
        with mock.patch.dict(OM.PLAYER_EFFECT, {"WR": True}):
            om = OM.OwnModels(self.train, 2025, residuals=res, key_of=self.key)
            plain = OM.OwnModels(self.train, 2025)
            out = [(om.predict(r), plain.predict(r)[0]) for r in self.test if r["pos"] == "WR"]
        zero = [(v, c, v0) for (v, c), v0 in out if v == 0.0 and v0 > 0]
        self.assertTrue(zero)
        for v, c, v0 in zero:
            self.assertEqual(c[-1]["points"], round(-v0, 2))

    def test_missing_history_is_no_effect_and_says_so(self):
        """No pack, a position not in it, or residuals of another model: the number before the effect,
        with one warning. The default (no residuals passed) is no effect."""
        plain = OM.OwnModels(self.train, 2025)
        rows = [r for r in self.test if r["pos"] == "WR"]
        good, _ = self.resid("WR", cfg={"WR": OM.pe_cfg("WR")})
        other, _ = self.resid("WR", cfg={"WR": ["an earlier model"]})
        elsewhere, _ = self.resid("RB")
        with mock.patch.dict(OM.PLAYER_EFFECT, {"WR": True}):
            for res, why in ((None, "no residual history"), (elsewhere, "no residual history"),
                             (other, "earlier model")):
                om = OM.OwnModels(self.train, 2025, residuals=res, key_of=self.key)
                self.assertTrue(all(om.predict(r) == plain.predict(r) for r in rows))
                self.assertEqual(len(om.warnings), 1)
                self.assertIn(why, om.warnings[0])
            om = OM.OwnModels(self.train, 2025, residuals=good, key_of=self.key)
            self.assertTrue(any(om.predict(r) != plain.predict(r) for r in rows))
            self.assertEqual(om.warnings, [])
            with mock.patch.object(OM, "FIELDS_VERSION", OM.FIELDS_VERSION + 1):     # the model changed since the pack
                self.assertFalse(good.usable("WR"))
            om = OM.OwnModels(self.train, 2025, residuals=good)                      # rows carry no gsis: no key, no effect
            self.assertTrue(all(om.predict(r) == plain.predict(r) for r in rows))
            self.assertIsNone(OM.Residuals.load(Path(tempfile.gettempdir()) / "no_such_player_effect.json.gz"))

    def test_a_stale_pack_warns_once(self):
        """Residuals that end before the training rows do are used as they are, with one warning."""
        with mock.patch.dict(OM.PLAYER_EFFECT, {"WR": True}):
            for through, n in (((2025, 8), 0), ((2025, 6), 1), (None, 0)):
                res, _ = self.resid("WR", through=through)
                om = OM.OwnModels(self.train, 2025, residuals=res, key_of=self.key)
                for r in self.test:
                    om.predict(r)
                self.assertEqual(len(om.warnings), n, through)
                if n:
                    self.assertIn("Week 6", om.warnings[0])

    def test_the_pack_reads_back(self):
        import gzip
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "pe.json.gz"
            f.write_bytes(gzip.compress(json.dumps({"resid": {"WR": {"a": [[2025, 3, 4.0]]}}, "cfg": {"WR": OM.pe_cfg("WR")},
                                                    "through": [2025, 3]}).encode()))
            res = OM.Residuals.load(f)
            self.assertTrue(res.usable("WR"))
            self.assertFalse(res.usable("RB"))
            self.assertEqual((res.through, res.effect("WR", "a", 2025, 4)[1]), ((2025, 3), 1.0))
            f.write_bytes(b"not gzip")
            self.assertIsNone(OM.Residuals.load(f))

    def test_the_shipped_pack(self):
        """The pack in the repo covers every switched position under today's model (repack after a model change)."""
        res = OM.Residuals.load()
        self.assertIsNotNone(res)
        for pos, on in OM.PLAYER_EFFECT.items():
            if on or pos == "WR":                          # WR: the cell under test, ready to switch
                self.assertTrue(res.usable(pos), f"{pos}: run scripts/research_player_effect.py pack")
                self.assertGreater(len(res.resid[pos]), 50)


@NEEDS_NUMPY
class RanksBackExportPath(unittest.TestCase):
    """research_ranks_back.served reads the RB stack's export from the path it is given (review of 8 Dec
    2026: the checked-out file is the refit export, so "today's weights" needs the pre-refit one). The
    default is unchanged: the checked-out data/models/blend_RB/export.json."""

    def test_served_reads_the_given_export(self):
        import research_ranks_back as RB
        default = Path(RB.ROOT) / "data" / "models" / "blend_RB" / "export.json"
        self.assertEqual(RB.RB_EXPORT, default)
        F = type("F", (), {"pos": "RB", "n": 3, "ser": lambda self, k: np.zeros(3)})()
        with tempfile.TemporaryDirectory() as d:
            gone = Path(d) / "pre_refit_export.json"
            with self.assertRaises(FileNotFoundError) as cm:
                RB.served(F, np.zeros(3), export_path=gone)
            self.assertIn("pre_refit_export.json", str(cm.exception))
            # --rb-export sets the default the verify script's score reads, and leaves the command
            saved = RB.RB_EXPORT
            try:
                self.assertEqual(RB.rb_export_arg(["x", "score", "--rb-export", str(gone)]), ["x", "score"])
                self.assertEqual(RB.RB_EXPORT, gone)
                with self.assertRaises(FileNotFoundError):
                    RB.served(F, np.zeros(3))
            finally:
                RB.RB_EXPORT = saved


class ElimLateSwitch(unittest.TestCase):
    """Time of season (own_model.ELIM_LATE_POS, reports/research_time_of_season.md): off = today's inputs and
    numbers exactly; on adds the stored elim_late (team eliminated, Week 13 on) at the named positions only."""
    TODAY = ["model", "opp_implied", "wind", "def_nq_late"]       # DEF's inputs with the switch off

    def _rows(self):
        rnd = random.Random(11)
        rows = []
        for i in range(400):
            week = 1 + i % 17
            elim = 1.0 if (week >= 13 and i % 3 == 0) else 0.0
            m = 5.0 + rnd.random() * 4
            rows.append({"season": 2025 + (i % 2), "week": week, "pos": "DEF", "team": f"T{i % 32}", "played": True,
                         "p_play": 1.0, "model": m, "opp_implied": 18.0 + rnd.random() * 8, "wind": 5.0,
                         "def_nq_late": 0.0, "elim_late": elim, "actual": m - 2.0 * elim + rnd.gauss(0, 1.0)})
        return rows

    def test_on_at_def_only(self):
        self.assertEqual(OM.ELIM_LATE_POS, ("DEF",))              # owner, 16 Dec 2026: "Switch on now"
        for pos, names in OM.FEATURES.items():
            if pos != "DEF":
                self.assertNotIn(OM.ELIM_LATE, names, pos)
        self.assertEqual(OM.FEATURES["DEF"], self.TODAY + [OM.ELIM_LATE])
        self.assertEqual(OM.elim_late_features(OM.FEATURES)["DEF"], OM.FEATURES["DEF"])   # never twice

    def test_off_is_todays_numbers(self):
        rows = self._rows()
        off = OM.elim_late_features({"DEF": self.TODAY}, on=())["DEF"]
        a, b = OM.fit(rows, "DEF", 2026, names=off), OM.fit(rows, "DEF", 2026, names=self.TODAY)
        self.assertEqual(a["names"], self.TODAY)
        self.assertEqual(a["beta"], b["beta"])
        r = dict(rows[12], actual=None)
        self.assertEqual(r["elim_late"], 1.0)
        self.assertEqual(OM.predict(a, r)[0], OM.predict(b, r)[0])
        self.assertNotIn(OM.ELIM_LATE, [f["factor"] for f in OM.predict(a, r)[1]])

    def test_on_adds_the_step_only_where_named(self):
        on = OM.elim_late_features({**OM.FEATURES, "DEF": self.TODAY}, on=("DEF",))
        self.assertEqual(on["DEF"], self.TODAY + [OM.ELIM_LATE])
        for pos in ("QB", "RB", "WR", "TE", "K"):
            self.assertIs(on[pos], OM.FEATURES[pos])
        self.assertEqual(OM.elim_late_features(on, on=("DEF",))["DEF"], on["DEF"])      # never twice
        rows = self._rows()
        off, fit = OM.fit(rows, "DEF", 2026, names=self.TODAY), OM.fit(rows, "DEF", 2026, names=on["DEF"])
        elim, alive = dict(rows[12], actual=None), dict(rows[12], actual=None, elim_late=0.0)
        self.assertAlmostEqual(OM.predict(off, elim)[0], OM.predict(off, alive)[0])     # off: the field is not read
        step = OM.predict(fit, elim)[0] - OM.predict(fit, alive)[0]
        self.assertLess(step, -1.0)                                                     # the planted -2, shrunk
        self.assertGreater(step, -2.6)
        self.assertEqual(OM.value({}, OM.ELIM_LATE), 0.0)                               # a row without it reads 0


class Wind15Switch(unittest.TestCase):
    """Strong wind as a step (own_model.WIND15_POS, reports/research_strong_wind.md): off = today's inputs and
    numbers exactly; on adds om_w15 (wind 15+ mph, derived from `wind`) at the named positions only."""
    TODAY = {"QB": ["recent", "xfp", "implied", "coach", "wind", "short_rest", "li", "spread", "total", "opp_allowed",
                    "rec_out", "qb_own", "qb_start"],
             "DEF": ["model", "opp_implied", "wind", "def_nq_late", "elim_late"]}

    def _rows(self):
        rnd = random.Random(7)
        rows = []
        for i in range(400):
            wind = (0.0, 6.0, 9.0, 12.0, 16.0, 22.0)[i % 6]
            m = 5.0 + rnd.random() * 4
            rows.append({"season": 2025 + (i % 2), "week": 1 + i % 12, "pos": "DEF", "team": f"T{i % 32}",
                         "played": True, "p_play": 1.0, "model": m, "opp_implied": 18.0 + rnd.random() * 8,
                         "wind": wind, "def_nq_late": 0.0,
                         "actual": m + (3.0 if wind >= 15 else 0.0) + rnd.gauss(0, 1.0)})
        return rows

    def test_off_is_todays_inputs(self):
        self.assertEqual(OM.WIND15_POS, ())                       # a switch changes on the owner's word
        for pos, names in OM.FEATURES.items():
            self.assertNotIn(OM.W15, names, pos)
        for pos, names in self.TODAY.items():
            self.assertEqual(OM.FEATURES[pos], names)
        self.assertIs(OM.wind15_features(OM.FEATURES)["DEF"], OM.FEATURES["DEF"])

    def test_off_is_todays_numbers(self):
        rows = self._rows()
        a, b = OM.fit(rows, "DEF", 2026), OM.fit(rows, "DEF", 2026, names=self.TODAY["DEF"])
        self.assertEqual(a["names"], self.TODAY["DEF"])
        self.assertEqual(a["beta"], b["beta"])
        r = dict(rows[4], actual=None)
        self.assertEqual(OM.predict(a, r)[0], OM.predict(b, r)[0])
        self.assertNotIn(OM.W15, [f["factor"] for f in OM.predict(a, r)[1]])

    def test_flag_is_derived_from_the_rows_wind(self):
        self.assertEqual(OM.value({"wind": 15.0}, OM.W15), 1.0)
        self.assertEqual(OM.value({"wind": 22.4}, OM.W15), 1.0)
        self.assertEqual(OM.value({"wind": 14.9}, OM.W15), 0.0)
        self.assertEqual(OM.value({"wind": 0.0, "dome": 1.0}, OM.W15), 0.0)      # a dome or closed roof reads 0
        self.assertEqual(OM.value({}, OM.W15), 0.0)                               # no wind read: not strong wind
        self.assertEqual(OM.value({"wind": None}, OM.W15), 0.0)

    def test_on_adds_the_step_only_where_named(self):
        on = OM.wind15_features(OM.FEATURES, on=("QB", "DEF"))
        self.assertEqual(on["DEF"], self.TODAY["DEF"] + [OM.W15])
        self.assertEqual(on["QB"], self.TODAY["QB"] + [OM.W15])
        for pos in ("RB", "WR", "TE", "K"):
            self.assertIs(on[pos], OM.FEATURES[pos])
        self.assertEqual(OM.wind15_features(on, on=("QB", "DEF")), on)            # never added twice
        rows = self._rows()
        off, m = OM.fit(rows, "DEF", 2026), OM.fit(rows, "DEF", 2026, names=on["DEF"])
        calm, windy = dict(rows[2], actual=None, model=7.0, opp_implied=22.0), None
        windy = dict(calm, wind=16.0)
        step = OM.predict(m, windy)[0] - OM.predict(m, dict(calm, wind=14.0))[0]
        self.assertGreater(step, 1.0)                                              # the 3-point step is found
        self.assertLess(abs(OM.predict(off, windy)[0] - OM.predict(off, dict(calm, wind=14.0))[0]), step)
        self.assertIn(OM.W15, [f["factor"] for f in OM.predict(m, windy)[1]])
        self.assertIn(OM.W15, OM.LABELS)


if __name__ == "__main__":
    unittest.main()
