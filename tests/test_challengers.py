"""Offline tests for the own-model upgrade (new factors, median calibration),
man/zone coverage, the champion/challenger loop and ledger-based grading.
No network.
    python -m unittest tests.test_challengers -v
"""
import json
import random
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import challengers as CH  # noqa: E402

try:
    import numpy  # noqa: F401
    HAVE_NUMPY = True
except ImportError:
    HAVE_NUMPY = False
import coverage as COV  # noqa: E402
import ledger  # noqa: E402
import matrix as M  # noqa: E402
import wrap  # noqa: E402


# ---------------------------------------------------------------------------
# New factors: point-in-time
# ---------------------------------------------------------------------------
def game(season, week, share, snap, pts_row=None, healthy=True, tgt=5, car=0):
    return {"season": season, "week": week, "share": share, "carry_share": 0.0, "snap": snap, "healthy": healthy,
            "targets": tgt, "carries": car, "team_tgt": 35, "team_car": 25, "row": pts_row}


class UsageForm(unittest.TestCase):
    def prof(self, games):
        healthy = [g for g in games if g["healthy"]]
        return {"pos": "WR", "role": {"window": healthy[:4], "games": games}}

    def test_slope_known_answers(self):
        self.assertAlmostEqual(M._slope([0.1, 0.2, 0.3]), 0.1)
        self.assertEqual(M._slope([0.1, 0.3]), 0.0)  # under 3 games: no trend
        self.assertAlmostEqual(M._slope([1, 1, 1, 1]), 0.0)

    def test_window_only_and_trend_direction(self):
        # Most recent first: share rising 0.10 -> 0.25 over four healthy games; an injury game is skipped.
        gs = [game(2026, 9, 0.25, 0.8), game(2026, 8, 0.05, 0.2, healthy=False), game(2026, 7, 0.20, 0.75),
              game(2026, 6, 0.15, 0.7), game(2026, 5, 0.10, 0.65)]
        U = mock.Mock(pbp={2026: {"rz": {}}})
        with mock.patch("model.total_points", return_value=10.0):
            x = M.usage_form(U, self.prof(gs), "g1", 2026, {})
        self.assertAlmostEqual(x["snap4"], (0.8 + 0.75 + 0.7 + 0.65) / 4)  # the 0.2-snap game is not in it
        self.assertGreater(x["tgt_slope"], 0.04)
        self.assertGreater(x["snap_slope"], 0)
        self.assertAlmostEqual(x["opp_share"], 20 / 240)

    def test_form_ratio_needs_three_games_and_is_bounded(self):
        U = mock.Mock(pbp={2026: {"rz": {}}})
        two = [game(2026, 3, 0.2, 0.7, {"x": 1}), game(2026, 2, 0.2, 0.7, {"x": 1})]
        with mock.patch("model.total_points", return_value=30.0):
            self.assertEqual(M.usage_form(U, self.prof(two), "g", 2026, {})["form_ratio"], 1.0)
        hot = [game(2026, w, 0.2, 0.7, {"w": w}) for w in (8, 7, 6, 5, 4, 3)]
        pts = {8: 40, 7: 40, 6: 2, 5: 2, 4: 2, 3: 2}
        with mock.patch("model.total_points", side_effect=lambda row, s, p: pts[row["w"]]):
            r = M.usage_form(U, self.prof(hot), "g", 2026, {})["form_ratio"]
        self.assertGreater(r, 1.5)
        self.assertLessEqual(r, 2.0)

    def test_qb_factors_and_fallbacks(self):
        import qb_context
        import qb_proj
        ctx = mock.Mock()
        ctx.expected_starter.return_value = ("g1", "depth")
        with mock.patch.object(qb_proj, "qb_value", return_value={"pts": 19.5}), \
                mock.patch.object(qb_context, "context_for", return_value=ctx):
            x = M.qb_factors(object(), 2026, 9, "g1", "BUF", 17.0)
            self.assertEqual({k: x[k] for k in ("qb_own", "qb_start")}, {"qb_own": 19.5, "qb_start": 1.0})
            self.assertEqual(M.qb_factors(object(), 2026, 9, "g2", "BUF", 6.0)["qb_start"], 0.0)
        with mock.patch.object(qb_proj, "qb_value", side_effect=RuntimeError("no pbp")), \
                mock.patch.object(qb_context, "context_for", side_effect=RuntimeError("no data")):
            x = M.qb_factors(object(), 2026, 9, "g1", "BUF", 17.0)
            self.assertEqual({k: x[k] for k in ("qb_own", "qb_start")}, {"qb_own": 17.0, "qb_start": 1.0})
        self.assertTrue({"qb_own", "qb_start"} <= set(M.spec("own", "QB")[2]))
        self.assertNotIn("sleeper", M.spec("own", "QB")[2])

    def test_new_factors_are_packed_and_in_the_own_design(self):
        for k in ("snap4", "snap_x_imp", "opp_x_imp", "form_ratio", "tgt_slope", "cov_edge", "playoff_prob"):
            self.assertIn(k, M.PACK_KEYS)
        own = M.spec("own", "WR")[2]
        self.assertTrue({"snap4", "snap_x_imp", "opp_x_imp"} <= set(own))
        self.assertNotIn("form_ratio", own)  # challengers stay out of the champion until promoted


class Calibration(unittest.TestCase):
    def skewed(self, n=600, seed=4, season=2026):
        rnd = random.Random(seed)
        out = []
        for i in range(n):
            v = rnd.uniform(1, 8)
            # Right-skewed: mostly a bit under v, sometimes a big game.
            a = v * 0.6 + (rnd.expovariate(1 / (v * 0.8)) if rnd.random() < 0.5 else 0)
            out.append({"season": season, "week": 2 + i % 8, "pos": "WR", "sleeper": v, "vol": v, "recent": v,
                        "played": True, "actual": a, "p_play": 1.0})
        return out

    def test_median_calibration_lowers_mae_on_skewed_points(self):
        train, test = self.skewed(seed=4), self.skewed(seed=5)
        with mock.patch.dict(M.FACTORS, {"skill": ["vol", "sleeper"]}):
            on = M.Models(train, 2026)
            with mock.patch.object(M, "CALIBRATE_OWN", False):
                off = M.Models(train, 2026)
                raw = [off.predict(r, "own")[0] for r in test]
            cal = [on.predict(r, "own")[0] for r in test]
        mae = lambda ps: sum(abs(p - r["actual"]) for p, r in zip(ps, test)) / len(test)  # noqa: E731
        self.assertLess(mae(cal), mae(raw))

    def test_offsets_come_from_training_rows_only(self):
        train = self.skewed(seed=4)
        with mock.patch.dict(M.FACTORS, {"skill": ["vol", "sleeper"]}):
            m = M.Models(train, 2026)
            r = dict(train[0], actual=999.0)  # a test row with a wild outcome
            a = m.predict(r, "own")[0]
            b = m.predict(dict(r, actual=-50.0), "own")[0]
        self.assertEqual(a, b)

    def test_median_calibration_where_it_applies(self):
        """Own designs everywhere, and every design at CALIBRATE_POS (QB/RB/WR/TE);
        outside those positions a non-own design isn't calibrated."""
        train = self.skewed(seed=4)
        pos = train[1]["pos"]
        with mock.patch.dict(M.FACTORS, {"skill": ["vol", "sleeper"]}):
            m = M.Models(train, 2026)
            _, own_contrib, _ = m.predict(train[1], "own")
            _, on, _ = m.predict(train[1], "all")
            with mock.patch.object(M, "CALIBRATE_POS", tuple(p for p in M.CALIBRATE_POS if p != pos)):
                m2 = M.Models(train, 2026)
                _, off, _ = m2.predict(train[1], "all")
        self.assertIn("calib", [c["factor"] for c in own_contrib])
        self.assertIn("calib", [c["factor"] for c in on])
        self.assertNotIn("calib", [c["factor"] for c in off])


class Coverage(unittest.TestCase):
    def data(self):
        player = {"g1|3": [10, 30.0, 10, 10.0], "g1|9": [50, 500.0, 0, 0.0]}  # week 9 must not leak into week 5
        defense = {f"BUF|{w}": [40, 20] for w in range(1, 10)}
        defense.update({f"MIA|{w}": [10, 50] for w in range(1, 10)})
        return {2025: {"available": True, "player": player, "defense": defense}, 2026: {"available": False}}

    def test_point_in_time_and_fallback_to_last_season(self):
        c = COV.Coverage(self.data())
        early = c.split("g1", 2025, 5)
        self.assertGreater(early, 0)                   # better against man (3.0 vs 1.0 a target)
        self.assertLess(early, 3.0 - 1.0)              # shrunk toward the average
        self.assertGreater(c.man_rate("BUF", 2025, 5), 0)
        self.assertLess(c.man_rate("MIA", 2025, 5), 0)
        # 2026 has no participation data: last season's rate is used.
        self.assertAlmostEqual(c.man_rate("BUF", 2026, 4), c.man_rate("BUF", 2025, 99))
        self.assertGreater(c.edge("g1", "BUF", 2026, 4, 8.0), 0)
        self.assertEqual(c.edge("unknown", "BUF", 2026, 4, 8.0), 0.0)

    def test_seasons_before_data_are_neutral(self):
        c = COV.Coverage({2020: {"available": False}})
        self.assertEqual(c.edge("g1", "BUF", 2020, 5, 8.0), 0.0)


# ---------------------------------------------------------------------------
# Champion / challenger: own_model is the champion (INF-1)
# ---------------------------------------------------------------------------
import own_model as OM  # noqa: E402
import protocol as P  # noqa: E402

# A small own_model for synthetic rows: two plain inputs, one NEEDS input (an expert rank),
# a column that is always 0, and an input only a challenger adds.
SMALL = {"RB": ["vol", "recent", "ecr_wk_l", "depth1"], "QB": ["recent", "implied"]}


def syn_rows(seed=3, seasons=(2024, 2025, 2026), weeks=range(2, 11), per=40, pos="RB"):
    rnd = random.Random(seed)
    out = []
    for s in seasons:
        for w in weeks:
            for i in range(per):
                vol = rnd.uniform(2, 18)
                rec = vol + rnd.gauss(0, 3)
                ecr = rnd.uniform(0, 4)
                extra = rnd.gauss(0, 1)
                actual = max(0.0, 0.7 * vol + 0.2 * rec - 0.8 * ecr + 1.5 * extra + rnd.gauss(0, 4))
                out.append({"season": s, "week": w, "pos": pos, "team": f"T{i % 16}", "sleeper_id": f"{pos}{i}",
                            "played": rnd.random() > 0.05, "actual": round(actual, 2), "vol": vol, "recent": rec,
                            "ecr_wk_l": None if i % 7 == 0 else ecr, "depth1": 0.0, "implied": 21 + rnd.gauss(0, 3),
                            "tgt_slope": extra, "sleeper": vol + 1.0})
    return out


def comp(gain, se, mae=5.0, n=400):
    return {"gain": gain, "se": se, "z": gain / se if se else (0.0 if gain == 0 else None),
            "mae_a": mae, "mae_b": mae - gain, "n": n, "pct": gain / mae}


def evidence(gain=0.05, se=0.015, cur=None, subset=None, key="k1", control=True):
    seasons = {y: comp(gain, se) for y in P.ADOPT_SEASONS}
    if cur is not None:
        seasons[P.CURRENT] = cur
    return {"model_key": key, "control": {"WR": control},
            "comparisons": {"WR|+form": {"seasons": seasons, "subset": subset}}}


class Engine(unittest.TestCase):
    """The weekly loop's fit is own_model.fit: same weights, standardisation, ridge and offsets."""

    def setUp(self):
        self.rows = syn_rows()
        p = mock.patch.dict(OM.FEATURES, SMALL)
        p.start()
        self.addCleanup(p.stop)
        # the engine is the mean fit + shift: compared with own_model on that mode
        q = mock.patch.dict(OM.FIT_MODE, {k: "mean_shift" for k in OM.POSITIONS})
        q.start()
        self.addCleanup(q.stop)

    def engine(self, week=8, rows=None):
        rows = rows if rows is not None else self.rows
        e = CH.Engine(2026, 2026, {"RB": SMALL["RB"] + ["tgt_slope"]})
        e.add([r for r in rows if r["season"] < 2026 or r["week"] < week])
        return e

    def test_fit_matches_own_model(self):
        """The Engine's model is own_model.fit's, calibration included, in every CALIB_MODE."""
        train = [r for r in self.rows if r["season"] < 2026 or r["week"] < 8]
        test = [OM.clean_row(r) for r in self.rows if r["season"] == 2026 and r["week"] == 8]
        live = OM.CALIB_MODE
        seen = {}
        try:
            for mode in OM.CALIB_MODES:
                OM.CALIB_MODE = mode
                e = self.engine()
                for names in (SMALL["RB"], ["vol", "recent", "depth1"],
                              ["vol", "recent", "ecr_wk_l", "depth1", "tgt_slope"]):
                    need = [n for n in names if n in OM.NEEDS]
                    rows = [OM.clean_row(r) for r in train if all(r.get(n) is not None for n in need)]
                    want = OM.fit(rows, "RB", 2026, names)
                    got = e.fit("RB", names, 8)
                    self.assertEqual(want["n"], got["n"])
                    for k in ("mu", "sd", "beta"):
                        for a, b in zip(want[k], got[k]):
                            self.assertAlmostEqual(a, b, places=8, msg=(mode, names, k))
                    self.assertEqual(want["calib"]["mode"], mode)
                    self.assertEqual(got["calib"]["mode"], mode, (mode, names))
                    self.assertEqual(set(want["offsets"]), set(got["offsets"]), mode)
                    for b in want["offsets"]:
                        self.assertAlmostEqual(want["offsets"][b], got["offsets"][b], places=8)
                    kw, kg = want["calib"].get("knots") or [], got["calib"].get("knots") or []
                    self.assertEqual(len(kw), len(kg), (mode, names))
                    for a, b in zip(kw, kg):
                        self.assertAlmostEqual(a[0], b[0], places=8, msg=(mode, names))
                        self.assertAlmostEqual(a[1], b[1], places=8, msg=(mode, names))
                    self.assertTrue(want["offsets"] or kw, (mode, names))   # a real calibration
                    for r in test:
                        if all(r.get(n) is not None for n in need):
                            self.assertAlmostEqual(OM.predict(want, r)[0], OM.predict(got, r)[0], places=8,
                                                   msg=(mode, names))
                seen[mode] = [OM.predict(e.fit("RB", SMALL["RB"], 8), r)[0] for r in test]
                # the cache never serves another mode's fit
                OM.CALIB_MODE = [x for x in OM.CALIB_MODES if x != mode][0]
                self.assertEqual(e.fit("RB", SMALL["RB"], 8)["calib"]["mode"], OM.CALIB_MODE)
        finally:
            OM.CALIB_MODE = live
        self.assertNotEqual(seen["step"], seen["interp"])   # the modes do differ on these rows

    def test_champion_predicts_as_own_models(self):
        train = [r for r in self.rows if r["season"] < 2026 or r["week"] < 8]
        om = OM.OwnModels(train, 2026)
        v = CH.Variant(self.engine(), 8, {"RB": SMALL["RB"]})
        test = [r for r in self.rows if r["season"] == 2026 and r["week"] == 8]
        self.assertTrue(any(r["ecr_wk_l"] is None for r in test))   # rows without the NEEDS input too
        for r in test:
            self.assertAlmostEqual(om.predict(r)[0], v.predict(r), places=8)

    def test_settings_change_the_fit(self):
        e = self.engine()
        base = e.fit("RB", SMALL["RB"], 8)
        self.assertNotEqual(base["beta"], e.fit("RB", SMALL["RB"], 8, ridge=2.0)["beta"])
        off = e.fit("RB", SMALL["RB"], 8, calib=False)       # "no_median_offsets": no calibration at all
        self.assertEqual(off["offsets"], {})
        self.assertNotIn("calib", off)
        self.assertEqual(OM.calib_offset(off, 12.0), 0.0)
        self.assertTrue(base["offsets"] or base["calib"].get("knots"))
        self.assertEqual(base["calib"]["mode"], OM.CALIB_MODE)

    def test_point_in_time(self):
        """A week's fit never reads that week or later: changing later points changes nothing."""
        e = self.engine(week=11)
        a = e.fit("RB", SMALL["RB"], 6)
        rows = [dict(r, actual=r["actual"] + (50 if r["season"] == 2026 and r["week"] >= 6 else 0)) for r in self.rows]
        b = self.engine(week=11, rows=rows).fit("RB", SMALL["RB"], 6)
        self.assertEqual(a["beta"], b["beta"])
        self.assertEqual(a["offsets"], b["offsets"])


class Registry(unittest.TestCase):
    def test_median_fit_position_is_not_served_or_promotable(self):
        """The engine's champion is the mean fit + shift. Where the shown number is the median fit
        (own_model.FIT_MODE) a result is research only, and the fit mode is part of the model key."""
        on = {p: True for p in OM.POSITIONS}
        with mock.patch.dict(OM.FIT_MODE, {"RB": "median", "WR": "mean_shift"}):
            reg = CH.registry(on)
            self.assertEqual((reg["RB"]["served"], reg["RB"]["comparable"]), (False, False))
            self.assertEqual((reg["WR"]["served"], reg["WR"]["comparable"]), (True, True))
            k = CH.model_key()
        with mock.patch.dict(OM.FIT_MODE, {"RB": "mean_shift", "WR": "mean_shift"}):
            self.assertNotEqual(CH.model_key(), k)                 # old evidence goes stale
            self.assertTrue(CH.registry(on)["RB"]["served"])
        src = (ROOT / "scripts" / "challengers.py").read_text()
        self.assertIn('"promote": best if info.get("comparable", True) else None', src)

    def test_champion_is_own_model_and_each_challenger_one_change(self):
        reg = CH.registry({p: True for p in OM.POSITIONS})
        self.assertEqual(set(reg), {p for p in OM.POSITIONS if OM.FEATURES.get(p)})
        for pos, info in reg.items():
            self.assertEqual(info["champion"], "own_model")
            base = OM.FEATURES[pos]
            ids = [c["id"] for c in info["challengers"]]
            self.assertEqual(len(ids), len(set(ids)))
            ctl = next(c for c in info["challengers"] if c["id"] == "control")
            self.assertEqual((ctl["names"], ctl["ridge"], ctl["calib"]), (base, 1.0, True))
            for c in info["challengers"]:
                self.assertFalse([n for n in c["names"] if OM.is_sleeper_field(n)], c["id"])
                self.assertNotIn("design", c)                 # never a matrix design
                added, dropped = set(c["names"]) - set(base), set(base) - set(c["names"])
                setting = (c["ridge"], c["calib"]) != (1.0, True)
                if c["kind"] == "add":
                    self.assertTrue(added and not dropped and not setting, c["id"])
                elif c["kind"] == "drop":
                    self.assertTrue(dropped and not added and not setting, c["id"])
                elif c["kind"] == "setting":
                    self.assertTrue(setting != bool(added or dropped), c["id"])   # one or the other
        self.assertIn("-injury_news", [c["id"] for c in reg["RB"]["challengers"]])
        for pos, info in reg.items():          # no challenger adds an expert rank the champion lacks (gated use only)
            for c in info["challengers"]:
                self.assertTrue(OM.RANK_FIELDS & set(c["names"]) <= set(OM.FEATURES.get(pos, [])), (pos, c["id"]))
        self.assertIn("+form", [c["id"] for c in reg["WR"]["challengers"]])

    def test_matrix_registry_is_benchmark_only(self):
        self.assertIn("all+form", [c["design"] for c in CH.matrix_registry({"WR": "all"})["WR"]["challengers"]])

    @unittest.skipUnless(HAVE_NUMPY, "arch_eval is offline research (numpy)")
    def test_arch_eval_registry_has_designs(self):
        import arch_eval
        choice = {p: "all" for p in CH.POSITIONS}
        reg = arch_eval.design_registry(choice)
        self.assertTrue(all("design" in c for r in reg.values() for c in r["challengers"]))
        self.assertIn("all+form", arch_eval.designs_of(reg, choice))


def recs(n_weeks=8, edge=0.85, control_off=0.0, seed=9):
    rnd = random.Random(seed)
    out = []
    for w in range(2, 2 + n_weeks):
        for g in range(14):
            for i in range(4):
                actual = rnd.uniform(2, 25)
                champ = actual + rnd.gauss(0, 5)
                out.append({"week": w, "pos": "WR", "actual": actual, "champion": champ, "sleeper_id": f"p{g}{i}",
                            "cluster": f"{w}-{g}", "bench": actual + rnd.gauss(0, 5),
                            "pred": {"+form": actual + (champ - actual) * edge, "control": champ + control_off}})
    return out


REG = {"WR": {"champion": "own_model", "served": True,
              "challengers": [{"id": "control", "kind": "control", "group": None, "change": "none", "sound": None},
                              {"id": "+form", "kind": "add", "group": "form", "change": "add form_ratio",
                               "sound": None}]}}


class Rule(unittest.TestCase):
    def test_control_must_score_exactly_zero(self):
        rows = recs()
        self.assertTrue(CH.control_ok(rows))
        self.assertFalse(CH.control_ok(recs(control_off=1e-9)))
        self.assertFalse(CH.control_ok([dict(r, pred={"+form": 1.0}) for r in rows]))   # control missing a row
        self.assertIsNone(CH.control_ok([]))
        good = CH.score(rows, REG, 9, evidence(), key="k1")["WR"]
        self.assertEqual(good["promote"], "+form")
        broken = CH.score(recs(control_off=0.01), REG, 9, evidence(), key="k1")["WR"]
        self.assertIsNone(broken["promote"])
        self.assertIn("control", broken["challengers"][0]["reasons"][0])

    def test_two_se_path_with_this_seasons_weeks(self):
        best, v = CH.decide({"+form": {"current": comp(0.05, 0.02)}}, True,
                            {"+form": evidence()["comparisons"]["WR|+form"]})
        self.assertEqual(best, "+form")
        self.assertEqual(v[0]["path"], "2-SE")
        # This season a little worse (z -0.5) is one season, not a veto (protocol.RULE): still promoted.
        best, v = CH.decide({"+form": {"current": comp(-0.01, 0.02)}}, True,
                            {"+form": evidence()["comparisons"]["WR|+form"]})
        self.assertEqual(best, "+form")
        # This season's graded weeks clearly worse (z -2.5), the only season: promoted with a guard that
        # remembers it (owner, 25 Dec 2026; protocol.season_guard).
        best, v = CH.decide({"+form": {"current": comp(-0.05, 0.02)}}, True,
                            {"+form": evidence()["comparisons"]["WR|+form"]})
        self.assertEqual((best, v[0]["guard"]["season"]), ("+form", P.CURRENT))
        self.assertAlmostEqual(v[0]["guard"]["z"], -2.5)
        # Too noisy pooled: neither path (no stated reason, so the sound path is closed).
        best, v = CH.decide({"+form": {"current": comp(0.05, 0.05)}}, True,
                            {"+form": evidence(se=0.1)["comparisons"]["WR|+form"]})
        self.assertIsNone(best)
        self.assertTrue(any(r.startswith("sound path: closed") for r in v[0]["reasons"]))

    def test_sound_path_needs_a_reason_and_no_harm(self):
        ev = {"+form": evidence(gain=0.0, se=0.02, subset={"n": 300, "gain": 0.01, "se": 0.02, "z": 0.5})
              ["comparisons"]["WR|+form"]}
        cur = {"+form": {"current": comp(0.0, 0.02)}}
        self.assertIsNone(CH.decide(cur, True, ev)[0])                                   # no reason
        best, v = CH.decide(cur, True, ev, {"+form": "models something real"})
        self.assertEqual((best, v[0]["path"]), ("+form", "sound"))
        harm = {"+form": {"current": comp(-0.05, 0.02)}}                                 # 2026 z -2.5
        self.assertIsNone(CH.decide(harm, True, ev, {"+form": "real"})[0])
        bad_subset = {"+form": dict(ev["+form"], subset={"n": 300, "gain": -0.05, "se": 0.02, "z": -2.5})}
        self.assertIsNone(CH.decide(cur, True, bad_subset, {"+form": "real"})[0])

    def test_one_implementation_of_the_rule(self):
        # own_model's verdict and the weekly loop both go through protocol.verdict, and the bars
        # are written nowhere else.
        e = evidence()["comparisons"]["WR|+form"]
        with mock.patch.object(P, "verdict", wraps=P.verdict) as spy:
            OM.adopt_verdict(e["seasons"])
            self.assertEqual(spy.call_count, 1)
            CH.decide({"+form": {"current": comp(0.05, 0.02)}}, True, {"+form": e})
            self.assertEqual(spy.call_count, 2)
            P.adopt(e["seasons"])
            self.assertEqual(spy.call_count, 3)
        sentinel = dict(P.verdict(e["seasons"]), adopt=True, path="sentinel")
        with mock.patch.object(P, "verdict", return_value=sentinel):
            self.assertEqual(OM.adopt_verdict({})["path"], "sentinel")
            self.assertEqual(CH.decide({"+form": {"current": comp(0, 1)}}, True, {"+form": e})[1][0]["path"], "sentinel")
        self.assertEqual((CH.SE_THRESHOLD, CH.MIN_GAIN_PCT, OM.SOUND_Z), (P.SE_BAR, 100 * P.MIN_PCT, P.SOUND_Z))
        import inspect
        for fn in (OM.adopt_verdict, CH.verdict, CH.decide):
            src = inspect.getsource(fn)
            for word in ("SE_BAR", "MIN_PCT", "MIN_SEASONS", "wins_or_ties(", "0.005", "> 2"):
                self.assertNotIn(word, src, fn.__name__)

    def test_small_win_is_promoted_and_says_what_to_expect(self):
        small = evidence(gain=0.01, se=0.002)["comparisons"]["WR|+form"]      # +0.2%, z 12
        best, v = CH.decide({"+form": {"current": comp(0.01, 0.002)}}, True, {"+form": small})
        self.assertEqual((best, v[0]["path"]), ("+form", "small win"))
        self.assertAlmostEqual(v[0]["expected_realised"], 0.002 * P.REALISED["small win"], delta=1e-5)
        res = {"WR": dict(CH.score(recs(), REG, 9, evidence(), key="k1")["WR"])}
        c = next(c for c in res["WR"]["challengers"] if c["id"] == res["WR"]["promote"])
        t = P.promotion_text("WR", c["change"], c)
        self.assertLessEqual(len(t), 140)
        self.assertIn("expect", t)
        self.assertIn("2-SE path", t)

    def test_watch_list_comes_from_the_rule_and_never_promotes(self):
        se = 0.02
        g = 1.7 * se / 6 ** 0.5                                               # pooled z 1.7
        e = evidence(gain=g, se=se)["comparisons"]["WR|+form"]
        best, v = CH.decide({"+form": {"current": comp(g, se)}}, True, {"+form": e})
        self.assertIsNone(best)
        self.assertTrue(v[0]["pooled_watch"])
        self.assertFalse(v[0]["eligible"])
        g = 1.9 * se / 6 ** 0.5
        e = evidence(gain=g, se=se)["comparisons"]["WR|+form"]
        best, v = CH.decide({"+form": {"current": comp(-0.0001, se)}}, True, {"+form": e})  # this season a tie
        self.assertGreaterEqual(v[0]["pooled"]["z"], P.WATCH_Z)
        self.assertTrue(v[0]["pooled_watch"])                  # one season, not a veto (protocol.RULE)
        g = 1.3 * se                                                     # 5 seasons at z 1.3; pooled z 1.8
        e = evidence(gain=g, se=se)["comparisons"]["WR|+form"]
        best, v = CH.decide({"+form": {"current": comp(-2.1 * se, se)}}, True, {"+form": e})  # this season clearly worse
        self.assertTrue(P.WATCH_Z <= v[0]["pooled"]["z"] <= P.SE_BAR, v[0]["pooled"]["z"])
        self.assertFalse(v[0]["pooled_watch"])

    def test_a_removal_is_promoted_only_when_the_adopted_change_no_longer_holds(self):
        kinds = {"-grp": "drop"}
        # the adopted group is clearly bad everywhere: its removal clears the rule and it no longer holds
        bad = {"seasons": {y: comp(0.05, 0.015) for y in P.ADOPT_SEASONS}, "subset": None}
        best, v = CH.decide({"-grp": {"current": comp(0.05, 0.015)}}, True, {"-grp": bad}, kinds=kinds)
        self.assertEqual(best, "-grp")
        self.assertFalse(v[0]["holds"])
        # one bad season for the adopted group (removal +, z 3 this season), fine pooled: kept
        good = {"seasons": {y: comp(-0.03, 0.015) for y in P.ADOPT_SEASONS}, "subset": None}
        best, v = CH.decide({"-grp": {"current": comp(0.045, 0.015)}}, True, {"-grp": good}, kinds=kinds)
        self.assertIsNone(best)
        self.assertTrue(v[0]["holds"])
        self.assertGreaterEqual(v[0]["adopted_z"], P.HOLD_Z)
        # the gate itself: a removal verdict that passes while the change still holds is refused
        with mock.patch.object(P, "still_holds", return_value=True):
            best, v = CH.decide({"-grp": {"current": comp(0.05, 0.015)}}, True, {"-grp": bad}, kinds=kinds)
        self.assertIsNone(best)
        self.assertIn("still holds", v[0]["reasons"][0])
        # an "add" challenger is not re-checked this way
        self.assertNotIn("holds", CH.decide({"+form": {"current": comp(0.05, 0.015)}}, True, {"+form": bad})[1][0])

    def test_evidence_is_for_this_champion_only(self):
        e = evidence(key="k1")
        self.assertIsNotNone(CH.evidence_for(e, "WR", "+form", "k1"))
        self.assertIsNone(CH.evidence_for(e, "WR", "+form", "k2"))            # own_model changed since
        self.assertIsNone(CH.evidence_for(evidence(control=False), "WR", "+form", "k1"))
        self.assertIsNone(CH.score(recs(), REG, 9, evidence(key="old"), key="k1")["WR"]["promote"])
        self.assertIsNone(CH.score(recs(), REG, 9, {}, key="k1")["WR"]["promote"])
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "ev.json"
            self.assertEqual(CH.load_evidence(path), {})
            CH.save_evidence(e, path)
            self.assertEqual(CH.load_evidence(path)["model_key"], "k1")

    def test_evidence_stores_no_verdict(self):
        verdict_keys = {"adopt", "path", "sound", "reasons", "pooled", "wins_or_ties"}
        entry = CH.evidence_entry({2021: comp(0.05, 0.015)}, None)
        self.assertEqual(set(entry), set(CH.EVIDENCE_FIELDS))
        # a file written with a frozen verdict (before 2 Dec 2026): the verdict is never read back
        stale = evidence()
        stale["verdicts"] = stale.pop("comparisons")
        stale["verdicts"]["WR|+form"].update(adopt=True, path="sound", sound="frozen reason")
        got = CH.evidence_for(stale, "WR", "+form", "k1")
        self.assertFalse(verdict_keys & set(got))
        # the committed evidence file: comparisons only
        ev = CH.load_evidence()
        for k, e in ((ev.get("comparisons") or ev.get("verdicts")) or {}).items():
            self.assertFalse(verdict_keys & set(e), k)

    def test_sound_path_closed_while_sound_is_empty(self):
        # A comparison that would pass the sound path with a reason never takes it while SOUND is
        # empty: the verdict reads the registry's reasons at read time, not a stored one.
        ev = evidence(gain=0.0, se=0.02, subset={"n": 300, "gain": 0.01, "se": 0.02, "z": 0.5})
        e = CH.evidence_for(ev, "WR", "+form", "k1")
        cur = {"+form": {"current": comp(0.0, 0.02)}}
        self.assertEqual(CH.decide(cur, True, {"+form": e}, {"+form": "real"})[1][0]["path"], "sound")
        with mock.patch.dict(CH.SOUND, {}, clear=True):
            reg = CH.registry()
            snd = {c["id"]: c["sound"] for c in reg["WR"]["challengers"]}
            self.assertTrue(all(v is None for v in snd.values()))
            best, v = CH.decide(cur, True, {"+form": e}, {"+form": snd.get("+form")})
            self.assertIsNone(best)
            self.assertIsNone(v[0]["path"])
            self.assertNotEqual(CH.verdict(e, None, snd.get("+form"), P.CURRENT)["path"], "sound")

    def test_one_promotion_per_position_highest_pooled_z(self):
        ev = evidence()["comparisons"]["WR|+form"]
        strong = dict(ev, seasons={y: comp(0.08, 0.015) for y in P.ADOPT_SEASONS})
        best, _ = CH.decide({"a": {"current": comp(0.05, 0.015)}, "b": {"current": comp(0.08, 0.015)}}, True,
                            {"a": ev, "b": strong})
        self.assertEqual(best, "b")

    def test_benchmark_and_published_stay_outside_the_rule(self):
        rows = recs()
        a = CH.score(rows, REG, 9, evidence(), key="k1")["WR"]
        b = CH.score([dict(r, bench=r["actual"] + 0.1) for r in rows], REG, 9, evidence(), key="k1")["WR"]
        self.assertEqual(a["challengers"], b["challengers"])
        self.assertEqual(a["promote"], b["promote"])
        self.assertAlmostEqual(b["benchmark"]["mae_matrix"], 0.1)
        self.assertLess(b["benchmark"]["champion_gain_pct"], 0)     # the matrix "wins": shown, nothing else

    def test_ahead_is_display_only(self):
        self.assertTrue(CH.ahead({"z": 1.2, "gain_pct": 0.4}))
        self.assertFalse(CH.ahead({"z": 0.9, "gain_pct": 0.4}))
        self.assertFalse(CH.ahead({"z": None, "gain_pct": None}))

    def test_log_and_promotions_history(self):
        res = CH.score(recs(), REG, 9, evidence(), key="k1")
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "log.json"
            path.write_text(json.dumps([{"season": 2026, "week": 8, "pos": "WR", "decision": "keep"}]))
            self.assertEqual(CH.append_log(res, 2026, 9, path), 1)
            self.assertEqual(CH.append_log(res, 2026, 9, path), 0)
            log = json.loads(path.read_text())
            self.assertEqual([e["week"] for e in log], [8, 9])
            self.assertEqual((log[1]["decision"], log[1]["challenger"], log[1]["champion"]),
                             ("promote", "+form", "own_model"))
            pro = Path(d) / "promotions.json"
            done = CH.apply_promotions(res, 2026, 9, pro)
            self.assertEqual([(x["pos"], x["from"], x["to"]) for x in done], [("WR", "own_model", "+form")])
            self.assertEqual(CH.apply_promotions(res, 2026, 9, pro), [])        # recorded once
            self.assertEqual(len(json.loads(pro.read_text())), 1)


class Walk(unittest.TestCase):
    """walk() on a synthetic universe: identical rows, cached records, ledger never inside."""

    def setUp(self):
        for p in (mock.patch.dict(OM.FEATURES, SMALL, clear=False),
                  mock.patch.object(CH.M, "load_selection", return_value=({}, {}))):
            p.start()
            self.addCleanup(p.stop)
        self.rows = syn_rows(seasons=(2025, 2026))
        self.by = {}
        for r in self.rows:
            self.by.setdefault((r["season"], r["week"]), []).append(r)
        self.reg = {"RB": {"champion": "own_model", "served": True, "challengers": [
            {"id": "control", "kind": "control", "names": SMALL["RB"], "ridge": 1.0, "calib": True, "inputs": [],
             "sound": None, "group": None, "change": "none"},
            {"id": "+trend", "kind": "add", "names": SMALL["RB"] + ["tgt_slope"], "ridge": 1.0, "calib": True,
             "inputs": ["tgt_slope"], "sound": None, "group": "trend", "change": "add tgt_slope"}]}}

    def universe(self, d):
        from types import SimpleNamespace
        return SimpleNamespace(f=SimpleNamespace(cache_dir=Path(d)), schedule=[], current=2026)

    def fns(self, calls):
        def rows_fn(U, s, w):
            calls.append(("week", w))
            return [dict(r) for r in self.by.get((s, w), [])]

        def train_fn(U, s, w):
            calls.append(("train", w))
            return [dict(r) for (y, x), rs in sorted(self.by.items()) if y < s or (y == s and x < w) for r in rs]
        return rows_fn, train_fn

    def test_records_cached_and_new_week_only(self):
        calls = []
        rows_fn, train_fn = self.fns(calls)
        with tempfile.TemporaryDirectory() as d:
            U = self.universe(d)
            a = CH.walk(U, 2026, [4, 5, 6], self.reg, rows_fn=rows_fn, train_fn=train_fn)
            self.assertEqual(calls.count(("train", 4)), 1)
            self.assertTrue(a and all(r["pred"]["control"] == r["champion"] for r in a))
            self.assertTrue(CH.control_ok(a))
            calls.clear()
            self.assertEqual(CH.walk(U, 2026, [4, 5, 6], self.reg, rows_fn=rows_fn, train_fn=train_fn), a)
            self.assertEqual(calls, [])                                     # all cached
            CH.walk(U, 2026, [4, 5, 6, 7], self.reg, rows_fn=rows_fn, train_fn=train_fn)
            self.assertEqual(calls, [("train", 7), ("week", 7)])            # only the new week
        for r in a:   # every record is a graded row, champion and challenger on the same row
            self.assertTrue(r["actual"] is not None and "+trend" in r["pred"])

    def test_champion_is_recomputed_even_with_a_ledger(self):
        """The published number is never inside the paired statistic (INF-1)."""
        rows_fn, train_fn = self.fns([])
        with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as led:
            board = {"season": 2026, "week": 5, "generated_at": "2026-10-04T12:00:00Z",
                     "players": [{"id": r["sleeper_id"], "exp_pts": 99.0, "healthy_pts": 99.0, "p_play": 1.0,
                                  "kickoff_utc": "2026-10-05T17:00:00Z"} for r in self.by[(2026, 5)]]}
            ledger.update(board, Path(led))
            a = CH.walk(self.universe(d), 2026, [5], self.reg, ledger_dir=led, rows_fn=rows_fn, train_fn=train_fn)
            self.assertTrue(a)
            self.assertFalse([r for r in a if r["champion"] == 99.0])
            card = CH.published_scorecard(a, led, 2026)
            self.assertEqual(card["RB"]["n"], len(a))
            self.assertGreater(card["RB"]["mae_published"], card["RB"]["mae_champion_recomputed"])
            self.assertEqual(CH.published_scorecard(a, None, 2026), {"available": False})

    def test_records_key_follows_the_model(self):
        reg = self.reg
        k = CH.records_key(reg)
        with mock.patch.dict(OM.FEATURES, {"RB": SMALL["RB"] + ["tgt_slope"]}):
            self.assertNotEqual(CH.records_key(reg), k)                     # feature configuration
        with mock.patch.dict(OM.RIDGE, {"RB": 3.0}):
            self.assertNotEqual(CH.records_key(reg), k)
        with tempfile.TemporaryDirectory() as d:
            sw = Path(d) / "own_switch.json"
            sw.write_text(json.dumps({"positions": {"RB": False}}))
            with mock.patch.object(OM, "SWITCH", sw):
                k2 = CH.records_key(reg)
                self.assertNotEqual(k2, k)                                  # data/own_switch.json
                sw.write_text(json.dumps({"positions": {"RB": True}}))
                self.assertNotEqual(CH.records_key(reg), k2)
            src = Path(d) / "own_model.py"
            src.write_bytes(Path(OM.__file__).read_bytes() + b"\n# changed\n")
            with mock.patch.object(OM, "__file__", str(src)):
                self.assertNotEqual(CH.records_key(reg), k)                 # scripts/own_model.py
        self.assertEqual(CH.records_key(reg), k)

    def test_run_output_keeps_the_wraps_interface(self):
        rows_fn, train_fn = self.fns([])
        with tempfile.TemporaryDirectory() as d, \
                mock.patch.object(CH, "registry", return_value=self.reg), \
                mock.patch.object(CH, "load_evidence", return_value={}):
            res = CH.run(self.universe(d), 2026, 6, log=False, rows_fn=rows_fn, train_fn=train_fn)
        for k in ("rule", "champions", "promotions", "table", "benchmark", "published", "control_ok",
                  "champion_error", "graded_weeks"):
            self.assertIn(k, res)
        self.assertEqual(res["champions"], {"RB": "own_model"})
        self.assertEqual(res["promotions"], [])
        row = res["table"][0]
        for k in ("pos", "challenger", "gain_pct", "se_pct", "z", "last4_gain_pct", "eligible", "watch", "reasons"):
            self.assertIn(k, row)
        self.assertIn("no 2021-26 evidence", row["reasons"][0])


class SelectDesign(unittest.TestCase):
    """MX-8: the design in use is compared through the adoption rule, and the history is kept."""

    def setUp(self):
        import select_design
        self.SD = select_design

    def test_a_promoted_design_is_replaced_only_through_the_rule(self):
        fail = {"adopt": False, "reasons": ["pooled gain not above 2 SE"]}
        ok = {"adopt": True, "reasons": []}
        seen = []

        def vf(p, prev, new):
            seen.append((p, prev, new))
            return fail if p == "WR" else ok
        choice, adoption = self.SD.live_choice({"WR": "all", "TE": "own", "QB": "all"},
                                               {"WR": "all+form", "TE": "split", "QB": "all"}, vf)
        self.assertEqual(choice, {"WR": "all+form", "TE": "own", "QB": "all"})
        self.assertIn(("WR", "all+form", "all"), seen)                   # compared, not skipped
        self.assertEqual(set(adoption), {"WR", "TE"})
        self.assertFalse(adoption["WR"]["adopt"])
        choice, adoption = self.SD.live_choice({"WR": "all"}, {"WR": "gone+x"}, lambda *a: None)
        self.assertEqual(choice, {"WR": "all"})
        self.assertIn("can't be scored", adoption["WR"]["reasons"][0])

    def test_promotions_are_carried_forward(self):
        old = {"promotions": [{"season": 2026, "week": 8, "pos": "WR", "from": "all", "to": "all+form"}]}
        adoption = {"WR": {"from": "all+form", "to": "all", "adopt": False, "reasons": ["x"]},
                    "TE": {"from": "split", "to": "own", "adopt": True, "reasons": []}}
        hist = self.SD.carry_promotions(old, adoption, "2026-12-01")
        self.assertEqual(hist[0], old["promotions"][0])
        self.assertEqual([(h["pos"], h["from"], h["to"]) for h in hist[1:]], [("TE", "split", "own")])
        self.assertEqual(self.SD.carry_promotions({}, {}, "d"), [])


class Graded(unittest.TestCase):
    def test_graded_rows(self):
        base = {"pos": "WR", "played": True, "actual": 4.0, "vol": 3.5, "recent": 1.0, "sleeper": None}
        self.assertTrue(CH.graded(base))
        self.assertFalse(CH.graded(dict(base, played=False)))
        self.assertFalse(CH.graded(dict(base, actual=None)))
        self.assertFalse(CH.graded(dict(base, vol=2.0)))
        self.assertTrue(CH.graded(dict(base, vol=None, recent=float("nan"), sleeper=3.0)))


class Ledger(unittest.TestCase):
    def test_published_numbers_are_graded_when_the_ledger_has_them(self):
        with tempfile.TemporaryDirectory() as d:
            board = {"season": 2026, "week": 5, "generated_at": "2026-10-04T12:00:00Z",
                     "players": [{"id": "p1", "exp_pts": 7.5, "healthy_pts": 9.0, "p_play": 0.83,
                                  "kickoff_utc": "2026-10-05T17:00:00Z"}]}
            ledger.update(board, Path(d))
            self.assertEqual(CH.published_healthy(d, 2026, 5), {"p1": 9.0})
            self.assertEqual(CH.published_healthy(d, 2026, 6), {})
            recs = [{"season": 2026, "week": w, "pos": "WR", "sleeper_id": sid, "played": True, "actual": 10.0,
                     "p_play": 1.0, "sleeper": 8.0, "base": 8.0, "pred": {"all": 12.0}, "alt": {},
                     "cluster": f"c{w}{sid}"} for w in (5, 6) for sid in ("p1", "p2")]
            card = wrap.season_scorecard(recs, {"WR": "all"}, ledger_dir=d)
            self.assertEqual(card["source"], {"published": 1, "recomputed": 3})
            no = wrap.season_scorecard(recs, {"WR": "all"})
            self.assertEqual(no["source"], {"published": 0, "recomputed": 4})
            # Published 7.5 vs recomputed 12.0 for p1 in week 5: the bias moves accordingly.
            self.assertGreater(card["overall"]["bias"], no["overall"]["bias"])




# ---------------------------------------------------------------------------
# Shadow challengers: the WR player effect, graded on live weeks, never on the page
# ---------------------------------------------------------------------------
def shadow_recs(seed=5, weeks=range(2, 12), per=30):
    """Served-champion records (shadow_walk's format) with a persistent per-player edge."""
    rnd = random.Random(seed)
    edge = {f"G{i}": rnd.gauss(0, 2.5) for i in range(per)}
    out = []
    for w in weeks:
        for i in range(per):
            ch = rnd.uniform(1, 18)
            out.append({"week": w, "pos": "WR", "actual": round(max(0.0, ch + edge[f"G{i}"] + rnd.gauss(0, 4)), 2),
                        "champion": ch, "key": f"G{i}", "sleeper_id": str(i), "cluster": f"c{w}-{i % 8}"})
    return out


def strong_prior():
    return {"seasons": {y: comp(0.03, 0.008) for y in P.ADOPT_SEASONS}, "subset": None}


class Shadow(unittest.TestCase):
    def score(self, recs, prior=None):
        res, _ = CH.shadow_residuals(recs, 2026, None)
        return CH.shadow_score(recs, res, 2026, 11, prior or {})

    def test_registered_and_player_effect_stays_off(self):
        ids = {c["id"]: c for c in CH.SHADOW}
        self.assertEqual(set(ids), {"pe30_lt8", "pe30"})
        reg = json.loads((ROOT / "reports" / "registry" / "player_effect_banded.json").read_text())
        self.assertEqual(ids["pe30_lt8"]["cut"], float(reg["primary"]["cut"]))
        self.assertIsNone(ids["pe30"]["cut"])
        self.assertTrue(all(c["pos"] == "WR" for c in CH.SHADOW))
        self.assertFalse(any(OM.PLAYER_EFFECT.values()))                 # owner, 4 Dec 2026: off
        live = {c["id"] for info in CH.registry().values() for c in info["challengers"]}
        self.assertFalse(live & set(ids))                                # never in the promotable loop

    def test_prior_evidence_is_fed_like_other_challengers(self):
        for c in CH.SHADOW:
            ev = CH.shadow_evidence(c, "k")
            self.assertIsNotNone(ev, c["id"])
            self.assertEqual(len(ev["seasons"]), 6)
            self.assertTrue(all("gain" in d and "se" in d for d in ev["seasons"].values()))
        with mock.patch.dict(OM.FIT_MODE, {"WR": "mean_shift"}):        # another champion: no prior
            self.assertIsNone(CH.shadow_evidence(CH.SHADOW[0], "k"))

    def test_identical_rows_and_only_wr_under_8_move(self):
        recs = shadow_recs()
        before = json.loads(json.dumps(recs))
        out = self.score(recs)
        self.assertEqual(recs, before)                                   # the champion's numbers untouched
        a, b = out["pe30_lt8"], out["pe30"]
        self.assertEqual(a["n"], b["n"])
        self.assertEqual(a["n"], len(recs))
        self.assertTrue(a["control_ok"] and b["control_ok"])
        self.assertEqual(a["max_abs_diff_at_or_above_cut"], 0.0)
        self.assertEqual(a["bands"]["8+"]["gain"], 0.0)                 # 8+ graded separately, unchanged
        self.assertNotEqual(b["bands"]["8+"]["gain"], 0.0)               # the full effect moves 8+ rows
        self.assertGreater(a["rows_moved"], 0)
        self.assertGreater(b["rows_moved"], a["rows_moved"])
        res, _ = CH.shadow_residuals(recs, 2026, None)
        for r in recs:                                                    # direct check of the rule
            e, _ = res.effect("WR", r["key"], 2026, r["week"])
            self.assertEqual(CH.shadow_value(r["champion"], e, 8.0),
                             r["champion"] if r["champion"] >= 8.0 else max(r["champion"] + e, 0.0))
        rb = [dict(r, pos="RB") for r in recs]
        self.assertEqual(self.score(rb)["pe30"]["n"], 0)                 # WR only

    def test_never_promoted_even_when_it_would_pass(self):
        recs = shadow_recs()
        out = self.score(recs, {c["id"]: strong_prior() for c in CH.SHADOW})
        for c in out.values():
            self.assertFalse(c["eligible"])
            self.assertIsNone(c["promote"])
            self.assertEqual(c["reasons"][0], CH.SHADOW_NOTE)
        self.assertTrue(any(c["would_pass"] for c in out.values()))
        fake = {"note": CH.SHADOW_NOTE, "residuals": {}, "challengers": out}
        with mock.patch.object(CH, "walk", return_value=[]), mock.patch.object(CH, "shadow_run", return_value=fake), \
                mock.patch.object(CH, "load_evidence", return_value={}):
            res = CH.run(object(), 2026, 11, log=False)
        self.assertEqual(res["promotions"], [])
        rows = [t for t in res["table"] if t.get("shadow")]
        self.assertEqual({t["challenger"] for t in rows}, {"pe30_lt8", "pe30"})
        self.assertTrue(all(not t["eligible"] and not t["watch"] for t in rows))
        self.assertTrue(all(set(t["bands"]) == {"under 8", "8+"} for t in rows))

    def test_point_in_time_effect_uses_only_earlier_weeks(self):
        recs = shadow_recs()
        W = 7
        a = self.score(recs)
        poisoned = [dict(r, actual=r["actual"] + 100.0) if r["week"] >= W else r for r in recs]
        res_a, _ = CH.shadow_residuals(recs, 2026, None)
        res_b, _ = CH.shadow_residuals(poisoned, 2026, None)
        for r in recs:
            if r["week"] <= W:
                self.assertEqual(res_a.effect("WR", r["key"], 2026, r["week"]),
                                 res_b.effect("WR", r["key"], 2026, r["week"]))
        self.assertTrue(a["pe30"]["rows_moved"])

    def test_residuals_pack_for_last_season_walk_for_this_one(self):
        pack = OM.Residuals({"WR": {"G1": [(2025, 10, 4.0), (2026, 3, 50.0)], "G2": [(2024, 9, 9.0)]}},
                            cfg=None, through=(2026, 3))
        recs = [{"week": 3, "pos": "WR", "actual": 10.0, "champion": 7.0, "key": "G1"},
                {"week": 5, "pos": "WR", "actual": 2.0, "champion": 7.0, "key": "G1"}]
        res, prov = CH.shadow_residuals(recs, 2026, pack)
        self.assertEqual(sorted(res.resid["WR"]["G1"]), [(2025, 10, 4.0), (2026, 3, 3.0), (2026, 5, -5.0)])
        self.assertNotIn("G2", res.resid["WR"])                           # older seasons weigh 0 anyway
        self.assertEqual(prov["last_season"], "pack")
        self.assertEqual(prov["this_season_through"], [2026, 5])
        self.assertEqual(prov["walk_vs_pack"]["max_abs"], 47.0)           # the overlap is reported
        _, prov = CH.shadow_residuals(recs, 2026, None)
        self.assertEqual(prov["last_season"], "no pack: none")

    def test_walk_champion_is_the_served_number_before_any_effect(self):
        rows = syn_rows(seasons=(2025, 2026), pos="WR")
        by = {}
        for r in rows:
            by.setdefault((r["season"], r["week"]), []).append(r)
        feats = {"WR": ["vol", "recent", "depth1"]}

        def rows_fn(U, s, w):
            return [dict(r) for r in by.get((s, w), [])]

        def train_fn(U, s, w):
            return [dict(r) for (y, x), rs in sorted(by.items()) if y < s or (y == s and x < w) for r in rs]
        from types import SimpleNamespace
        with mock.patch.dict(OM.FEATURES, feats), mock.patch.dict(OM.FIT_MODE, {"WR": "mean_shift"}), \
                mock.patch.dict(OM.PLAYER_EFFECT, {"WR": True}), tempfile.TemporaryDirectory() as d:
            U = SimpleNamespace(f=SimpleNamespace(cache_dir=Path(d)), schedule=[], current=2026, id_map={})
            big = OM.Residuals({"WR": {r["sleeper_id"]: [(2026, 2, 40.0 if r["sleeper_id"][-1] in "02468" else -40.0)]
                                       for r in rows}}, cfg=None)   # a large effect, were it applied
            recs = CH.shadow_walk(U, 2026, [6, 7], rows_fn, train_fn, models_fn=lambda t: OM.OwnModels(
                t, 2026, residuals=big, key_of=lambda r: r.get("sleeper_id")))
            self.assertTrue(recs)
            for w in (6, 7):
                om = OM.OwnModels([r for r in rows if r["season"] < 2026 or r["week"] < w], 2026)
                want = {r["sleeper_id"]: OM.predict(om.model_for(OM.clean_row(r)), OM.clean_row(r))[0]
                        for r in by[(2026, w)] if CH.graded(r)}
                got = {r["sleeper_id"]: r["champion"] for r in recs if r["week"] == w}
                self.assertEqual(set(got), set(want))
                for k, v in got.items():
                    self.assertAlmostEqual(v, want[k], places=9)

    def test_walk_never_writes_the_live_median_cache(self):
        """A fast build serves the latest earlier median fit in the live cache: the shadow's own fits go elsewhere."""
        rows = syn_rows(seasons=(2025, 2026), pos="WR")
        train = [r for r in rows if r["season"] < 2026 or r["week"] < 7]
        with mock.patch.dict(OM.FEATURES, {"WR": ["vol", "recent", "depth1"]}), \
                mock.patch.dict(OM.FIT_MODE, {"WR": "median"}), tempfile.TemporaryDirectory() as d:
            live, own = Path(d) / "live", Path(d) / "own"
            live.mkdir()
            om = CH.shadow_models(train, 2026, live_dir=live, own_dir=own)
            r = next(x for x in rows if x["season"] == 2026 and x["week"] == 7)
            v = OM.predict(om.model_for(OM.clean_row(r)), OM.clean_row(r))[0]
            self.assertIsNotNone(v)
            self.assertEqual(list(live.iterdir()), [])                       # nothing written to the live cache
            made = sorted(own.glob("own_median_*_WR_*.json"))
            self.assertEqual(len(made), 1)
            (own / made[0].name).unlink()                                     # a live fit of the same set is reused
            (live / made[0].name).write_text(made[0].name and json.dumps({"stale": True}))
            CH.shadow_models(train, 2026, live_dir=live, own_dir=own)
            self.assertTrue((own / made[0].name).exists())

    def test_walk_fits_a_bounded_prefix_of_new_weeks(self):
        rows = syn_rows(seasons=(2025, 2026), pos="WR")
        by = {}
        for r in rows:
            by.setdefault((r["season"], r["week"]), []).append(r)
        fits = []

        def rows_fn(U, s, w):
            return [dict(r) for r in by.get((s, w), [])]

        def train_fn(U, s, w):
            return [dict(r) for (y, x), rs in sorted(by.items()) if y < s or (y == s and x < w) for r in rs]

        def models_fn(t):
            fits.append(1)
            return OM.OwnModels(t, 2026)
        from types import SimpleNamespace
        with mock.patch.dict(OM.FEATURES, {"WR": ["vol", "recent", "depth1"]}), \
                mock.patch.dict(OM.FIT_MODE, {"WR": "mean_shift"}), tempfile.TemporaryDirectory() as d:
            U = SimpleNamespace(f=SimpleNamespace(cache_dir=Path(d)), schedule=[], current=2026, id_map={})
            st = {}
            a = CH.shadow_walk(U, 2026, [4, 5, 6, 7], rows_fn, train_fn, models_fn=models_fn, max_new=2, status=st)
            self.assertEqual((st["walked"], st["pending"], len(fits)), ([4, 5], [6, 7], 2))
            self.assertEqual({r["week"] for r in a}, {4, 5})
            with mock.patch.dict("os.environ", {"FAST_BUILD": "1"}):          # a team-news build fits nothing
                CH.shadow_walk(U, 2026, [4, 5, 6, 7], rows_fn, train_fn, models_fn=models_fn, status=st)
            self.assertEqual((st["pending"], len(fits)), ([6, 7], 2))
            CH.shadow_walk(U, 2026, [4, 5, 6, 7], rows_fn, train_fn, models_fn=models_fn, max_new=2, status=st)
            self.assertEqual((st["walked"], st["pending"], len(fits)), ([4, 5, 6, 7], [], 4))


if __name__ == "__main__":
    unittest.main()
