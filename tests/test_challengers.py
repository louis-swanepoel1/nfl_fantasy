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
# Champion / challenger
# ---------------------------------------------------------------------------
def st(z, gain_pct, last4_gain):
    return {"season": {"z": z, "gain_pct": gain_pct, "gain": gain_pct / 100}, "last4": {"gain": last4_gain}}


OK = {"adopt": True, "reasons": []}


def ev(*ids, verdict=OK):
    return {i: verdict for i in ids}


class Rule(unittest.TestCase):
    def test_promotes_only_when_every_condition_holds(self):
        best, v = CH.decide({"a": st(2.5, 1.0, 0.1)}, graded_weeks=6, evidence=ev("a"))
        self.assertEqual(best, "a")
        for stats, weeks in ((st(2.5, 1.0, 0.1), 3),      # too few weeks
                             (st(1.9, 1.0, 0.1), 6),      # not 2 SE
                             (st(2.5, 0.3, 0.1), 6),      # too small to matter
                             (st(2.5, 1.0, -0.01), 6)):   # behind over the last 4 weeks
            self.assertIsNone(CH.decide({"a": stats}, weeks, evidence=ev("a"))[0])

    def test_multi_season_evidence_is_required(self):
        """Season so far isn't enough: the challenger must also clear protocol.adopt
        rolling-origin over 2021-2026 (select_design.py writes the verdicts)."""
        good = st(3.0, 1.5, 0.2)
        best, v = CH.decide({"a": good}, 8)                       # no evidence at all
        self.assertIsNone(best)
        self.assertIn("no multi-season evidence", v[0]["reasons"][0])
        fail = {"adopt": False, "reasons": ["wins or ties in 3 of 6 seasons (needs 4)"]}
        best, v = CH.decide({"a": good}, 8, evidence=ev("a", verdict=fail))
        self.assertIsNone(best)
        self.assertIn("not confirmed over 2021-2026", v[0]["reasons"][0])
        self.assertIn("3 of 6", v[0]["reasons"][0])
        self.assertEqual(CH.decide({"a": good}, 8, evidence=ev("a"))[0], "a")

    def test_evidence_file_and_keys(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "protocol.json"
            self.assertEqual(CH.load_evidence(path), {})            # not run yet: nothing promotes
            path.write_text(json.dumps({"challengers": {"verdicts": {"WR|all|all+form": OK}}}))
            e = CH.load_evidence(path)
        self.assertEqual(CH.evidence_for(e, "WR", "all", "all+form"), OK)
        self.assertIsNone(CH.evidence_for(e, "WR", "own", "all+form"))   # another champion: no evidence

    def test_one_promotion_per_position_highest_z(self):
        best, _ = CH.decide({"a": st(2.5, 1.0, 0.1), "b": st(3.4, 0.9, 0.2)}, 8, evidence=ev("a", "b"))
        self.assertEqual(best, "b")

    def test_threshold_is_one_constant(self):
        with mock.patch.object(CH, "SE_THRESHOLD", 1.0):
            self.assertEqual(CH.decide({"a": st(1.5, 1.0, 0.1)}, 6, evidence=ev("a"))[0], "a")
        self.assertIsNone(CH.decide({"a": st(1.5, 1.0, 0.1)}, 6, evidence=ev("a"))[0])

    def test_watch_at_one_se_promotion_at_two(self):
        """1 SE puts a challenger on watch (shown, no weight); promotion still needs 2 SE."""
        self.assertTrue(CH.watch({"z": 1.2, "gain_pct": 0.4}))
        self.assertFalse(CH.watch({"z": 0.9, "gain_pct": 0.4}))
        self.assertFalse(CH.watch({"z": None, "gain_pct": None}))
        self.assertIsNone(CH.decide({"a": st(1.2, 1.0, 0.1)}, 6, evidence=ev("a"))[0])
        self.assertEqual((CH.WATCH_SE, CH.SE_THRESHOLD), (1.0, 2.0))

    def records(self, fluke=None, weeks=range(2, 11), seed=9):
        rnd = random.Random(seed)
        out = []
        for w in weeks:
            for g in range(14):
                for i in range(4):
                    actual = rnd.uniform(2, 25)
                    champ = actual + rnd.gauss(0, 5)
                    if fluke:  # identical to the champion except one week where it nails everything
                        chall = actual if w == fluke else champ
                    else:
                        chall = actual + (champ - actual) * 0.85
                    out.append({"week": w, "pos": "WR", "actual": actual, "champion": champ, "source": "recomputed",
                                "cluster": f"{w}-{g}", "pred": {"x": chall}})
        return out

    def test_real_gain_is_promoted_a_one_week_fluke_is_not(self):
        reg = {"WR": {"champion": "all", "challengers": [{"id": "x", "design": "all+form", "kind": "variable",
                                                          "group": "form"}]}}
        e = {"WR|all|all+form": OK}
        real = CH.score(self.records(), reg, 10, evidence=e)
        self.assertEqual(real["WR"]["promote"], "x")
        self.assertIsNone(CH.score(self.records(), reg, 10)["WR"]["promote"])   # no multi-season evidence
        for week in (6, 10):  # a fluke week early (last 4 flat) or inside the last 4
            fluke = CH.score(self.records(fluke=week), reg, 10, evidence=e)
            self.assertIsNone(fluke["WR"]["promote"], week)
        late = next(c for c in CH.score(self.records(fluke=10), reg, 10, evidence=e)["WR"]["challengers"])
        self.assertIn("the whole gain comes from one week", late["reasons"])
        early = CH.score(self.records(weeks=range(2, 5)), reg, 4, evidence=e)
        self.assertIsNone(early["WR"]["promote"])  # 3 graded weeks

    def test_log_is_append_only_and_idempotent(self):
        reg = {"WR": {"champion": "all", "challengers": [{"id": "x", "design": "all+form", "kind": "variable",
                                                          "group": "form"}]}}
        res = CH.score(self.records(), reg, 10, evidence={"WR|all|all+form": OK})
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "log.json"
            path.write_text(json.dumps([{"season": 2026, "week": 9, "pos": "WR", "decision": "keep"}]))
            self.assertEqual(CH.append_log(res, 2026, 10, path), 1)
            self.assertEqual(CH.append_log(res, 2026, 10, path), 0)  # same week again: nothing added
            log = json.loads(path.read_text())
            self.assertEqual([e["week"] for e in log], [9, 10])     # history kept, in order
            self.assertEqual(log[1]["decision"], "promote")
            self.assertEqual(log[1]["challenger"], "all+form")

    def test_registry(self):
        reg = CH.registry({"QB": "raw_sleeper", "WR": "all+form", "K": "raw_model", "DEF": "raw_model"})
        qb = [c["design"] for c in reg["QB"]["challengers"]]
        self.assertIn("raw_sleeper+contender", qb)
        wr = [c["design"] for c in reg["WR"]["challengers"]]
        self.assertNotIn("all+form+form", wr)
        self.assertIn("all+form+trend", wr)
        self.assertIn("all+form+rookie_late", wr)
        self.assertIn("raw_model+late_cold", [c["design"] for c in reg["K"]["challengers"]])
        self.assertIn("raw_model+elim_late", [c["design"] for c in reg["DEF"]["challengers"]])
        # A raw champion gains a group as Sleeper recalibrated + the group.
        key, members, names = M.spec("raw_sleeper+contender", "QB")
        self.assertEqual(names, ["sleeper", "playoff_prob"])
        self.assertEqual(M.spec("all+form+trend", "WR")[2][-3:], ["tgt_slope", "snap_slope", "rz_slope"])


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


class RecordCache(unittest.TestCase):
    def test_graded_weeks_are_fitted_once(self):
        """A finished week's records are cached: a second run fits nothing, and a
        new week fits only that week. Changing a design changes the key."""
        from types import SimpleNamespace
        fits = []

        class FakeModels:
            def __init__(self, train, season, helped):
                fits.append(len(train))

            def predict(self, r, design):
                return (r["actual"] + (1.0 if design == "all" else 0.5), [], 0.0)

        def rows(U, season, w):
            return [{"pos": "WR", "played": True, "actual": 10.0 + w, "sleeper": 9.0, "team": "AAA",
                     "sleeper_id": f"p{w}"}]

        reg = {"WR": {"champion": "all", "challengers": [{"id": "x", "design": "all+form"}]}}
        with tempfile.TemporaryDirectory() as d:
            U = SimpleNamespace(f=SimpleNamespace(cache_dir=Path(d)), schedule=[])
            with mock.patch.object(CH.M, "training_rows", side_effect=lambda *a: []), \
                    mock.patch.object(CH.M, "cached_rows", side_effect=rows), \
                    mock.patch.object(CH.M, "Models", FakeModels), \
                    mock.patch.object(CH, "game_keys", return_value={}):
                a = CH.walk(U, 2026, [2, 3, 4], reg, {})
                self.assertEqual(len(fits), 3)
                b = CH.walk(U, 2026, [2, 3, 4], reg, {})
                self.assertEqual(len(fits), 3)                 # all cached
                self.assertEqual(a, b)
                CH.walk(U, 2026, [2, 3, 4, 5], reg, {})
                self.assertEqual(len(fits), 4)                 # only the new week
                self.assertEqual(fits[-1], 3)                  # trained on weeks 2-4
                reg2 = {"WR": {"champion": "all", "challengers": [{"id": "y", "design": "all+trend"}]}}
                CH.walk(U, 2026, [2, 3], reg2, {})
                self.assertEqual(len(fits), 6)                 # new registry: refitted
        self.assertNotEqual(CH.records_key(reg, {}), CH.records_key(reg2, {}))


if __name__ == "__main__":
    unittest.main()
