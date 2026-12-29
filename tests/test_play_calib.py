"""The recalibrated chance of playing (reports/play_chance_calib.md; scripts/play_calib.py) sits behind derived_r6's
PLAY_CALIB switch. Off (the default) no row moves and every cut reads today's value; on, an RB/WR/TE's own chance
from a final-report line reads the layer, teammates' roles and every other row stay as they were, and the cuts are
read on the recalibrated scale. Standard library, no network."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import derived_r6 as R6  # noqa: E402
import play_calib as PC  # noqa: E402
import status as AV  # noqa: E402

COEF = {"b0": -0.2, "b1": 1.2, "active": 0.25, "starter": 0.85, "unlisted": 0.45}
PARAMS = {"version": 1, "coef": COEF, "fitted": {"season": 2026, "through_week": 11}}


sys.path.insert(0, str(Path(__file__).resolve().parent))  # tests/assets_skip.py
from assets_skip import needs_assets  # noqa: E402  (private assets: skip with the reason when absent)


def on(*names):
    return mock.patch.object(R6, "ON", frozenset(names))


def row(gsis, pos="WR", p=0.92, status=None, practice="Full Participation in Practice", recent=10.0, **kw):
    return {"gsis": gsis, "pos": pos, "p_play": p, "p_play_roles": p, "status": status, "practice": practice,
            "recent": recent, **kw}


class Default(unittest.TestCase):
    """On by the owner's word (23 Dec 2026, option card: "Review, then on", the pair with PLAYS_HURT). Switching
    either half off by default fails here."""

    def test_on(self):
        self.assertTrue(PC.is_on())
        self.assertTrue(R6.named_on("PLAY_CALIB") and R6.named_on("PLAY_CALIB_CUTS"))

    def test_every_derived_constant_on_does_not_reach_it(self):
        with mock.patch.object(R6, "ON", True):
            self.assertFalse(PC.is_on())
            self.assertEqual(AV.in_doubt_p(), 0.45)          # the served-scale value, on today's chance

    def test_the_cuts_read_the_recalibrated_values(self):
        self.assertEqual((AV.in_doubt_p(), AV.slight_miss(), AV.sub_sound_p()), (0.95, 0.70, 0.5))

    def test_switched_off_the_cuts_read_todays_values(self):
        with on():
            self.assertFalse(PC.is_on())
            self.assertEqual((AV.in_doubt_p(), AV.slight_miss(), AV.sub_sound_p()), (0.95, 0.10, 0.5))

    @needs_assets("data/play_calib.json")
    def test_the_shipped_layer_is_dated_before_this_week(self):
        d = PC.load(PC.PARAMS_PATH)
        f = d["fitted"]
        self.assertIsInstance(f["season"], int)
        self.assertIsInstance(f["through_week"], int)
        self.assertGreaterEqual((f["season"], f["through_week"]), (2026, 1))

    def test_the_week_rows_hook_is_behind_the_switch(self):
        src = (ROOT / "scripts" / "matrix.py").read_text()
        self.assertEqual(src.count("PC.apply("), 1)
        self.assertIn("if live and PC.is_on():\n", src)

    @needs_assets("data/play_calib.json")
    def test_the_shipped_layer_loads_and_rises(self):
        d = PC.load(PC.PARAMS_PATH)
        self.assertIsNotNone(d)
        self.assertGreater(d["coef"]["b1"], 0)
        self.assertGreater(d["coef"]["starter"], 0)


class Layer(unittest.TestCase):
    def test_a_regular_with_a_full_practice_reads_higher(self):
        q = PC.chance(0.92, True, True, False, COEF)
        self.assertGreater(q, 0.975)
        self.assertLess(q, 1.0)

    def test_order_is_kept_and_level_counts(self):
        ps = (0.05, 0.39, 0.68, 0.76, 0.92)
        for flags in ((False, False, True), (True, False, True), (True, True, True), (True, True, False)):
            qs = [PC.chance(p, *flags, COEF) for p in ps]
            self.assertEqual(qs, sorted(qs))
        self.assertLess(PC.chance(0.68, False, False, True, COEF), PC.chance(0.68, True, False, True, COEF))
        self.assertLess(PC.chance(0.68, True, False, True, COEF), PC.chance(0.68, True, True, True, COEF))

    def test_certain_rows_are_certain(self):
        self.assertEqual(PC.chance(1.0, True, True, False, COEF), 1.0)
        self.assertEqual(PC.chance(0.0, True, True, True, COEF), 0.0)

    def test_doubtful_stays_out_of_reach(self):
        self.assertLess(PC.chance(0.01, True, True, True, COEF), 0.05)


class Apply(unittest.TestCase):
    def rows(self):
        return [row("a", recent=18.0), row("b", recent=3.0), row("c", p=0.68, status="Questionable", recent=15.0),
                row("d", p=1.0, practice=None), row("e", p=0.0, status="Out"),
                row("f", p=0.3, status="IR (off report)", practice=None), row("g", p=0.4, status="Out", p_basis="hurt"),
                row("h", pos="QB", p=0.9), row("i", p=0.7, practice_midweek=True),
                row("j", pos="TE", p=0.92, recent=9.0)]

    def test_only_report_lines_of_backs_and_receivers_move(self):
        rs = self.rows()
        before = {r["gsis"]: r["p_play"] for r in rs}
        n = PC.apply(rs, {"a", "c", "j"}, 2026, 14, PARAMS, {"WR": 2, "RB": 2, "TE": 1})
        self.assertEqual(n, 4)
        moved = {r["gsis"] for r in rs if r["p_play"] != before[r["gsis"]]}
        self.assertEqual(moved, {"a", "b", "c", "j"})
        for r in rs:
            self.assertEqual(r["p_play_roles"], before[r["gsis"]])        # teammates' roles never read the layer
            if r["gsis"] in moved:
                self.assertEqual(r["p_play_report"], before[r["gsis"]])

    def test_starter_level_reads_above_a_backup(self):
        rs = self.rows()
        PC.apply(rs, {"a", "c", "j"}, 2026, 14, PARAMS, {"WR": 2, "RB": 2, "TE": 1})
        by = {r["gsis"]: r["p_play"] for r in rs}
        self.assertGreater(by["a"], by["b"])
        self.assertGreater(by["a"], 0.975)
        self.assertGreater(by["c"], 0.68)

    def test_starters_break_ties_on_the_id(self):
        rs = [row("z", recent=10.0), row("y", recent=10.0), row("x", recent=10.0)]
        self.assertEqual(PC.starters(rs, {"x", "y", "z"}, {"WR": 2}), {"x", "y"})
        self.assertEqual(PC.starters(list(reversed(rs)), {"x", "y", "z"}, {"WR": 2}), {"x", "y"})

    def test_a_starter_must_have_played_recently(self):
        """The top-N points a game count only among players active in the last two weeks: a long-absent scorer is
        not starter-level (dropping the `active` requirement fails here)."""
        rs = [row("x", recent=25.0), row("y", recent=10.0), row("z", recent=8.0)]
        self.assertEqual(PC.starters(rs, {"y", "z"}, {"WR": 1}), {"y"})
        self.assertEqual(PC.starters(rs, set(), {"WR": 1}), set())

    def test_an_undated_layer_is_refused(self):
        """N1: a layer without integer fitted.season and through_week is refused by load and apply (no TypeError
        comparing None with the week), so the matrix build serves the report's chance."""
        for fitted in (None, {}, {"season": 2026}, {"season": None, "through_week": None},
                       {"season": 2026, "through_week": "11"}):
            p = {"version": 1, "coef": COEF}
            if fitted is not None:
                p["fitted"] = fitted
            with tempfile.TemporaryDirectory() as t:
                f = Path(t) / "x.json"
                f.write_text(json.dumps(p))
                self.assertIsNone(PC.load(f))
            rs = self.rows()
            self.assertEqual(PC.apply(rs, {"a"}, 2026, 14, p), 0)
            self.assertNotIn("p_play_report", rs[0])

    def test_a_layer_fitted_on_this_week_or_later_is_refused(self):
        for s, w in ((2026, 11), (2026, 5), (2025, 14)):
            rs = self.rows()
            self.assertEqual(PC.apply(rs, {"a"}, s, w, PARAMS), 0)
            self.assertNotIn("p_play_report", rs[0])

    def test_no_layer_no_change(self):
        with tempfile.TemporaryDirectory() as t:
            bad = Path(t) / "x.json"
            self.assertIsNone(PC.load(bad))
            bad.write_text(json.dumps({"coef": {**COEF, "b1": -1.0}}))
            PC._cache.pop(str(bad), None)
            self.assertIsNone(PC.load(bad))                       # a falling layer would reverse the report
        rs = self.rows()
        with mock.patch.object(PC, "load", return_value=None):
            self.assertEqual(PC.apply(rs, {"a"}, 2026, 14), 0)


class Cuts(unittest.TestCase):
    def test_on_the_recalibrated_chance_the_cuts_keep_todays_values_until_named(self):
        with on("PLAY_CALIB", "IN_DOUBT_P", "SLIGHT_MISS", "SUB_SOUND_P"):
            # the served-scale derived values belong to today's chance: never read on the recalibrated one
            self.assertEqual((AV.in_doubt_p(), AV.slight_miss(), AV.sub_sound_p()), (0.95, 0.10, 0.5))

    def test_the_recalibrated_cuts(self):
        with on("PLAY_CALIB", "PLAY_CALIB_CUTS"):
            self.assertEqual((AV.in_doubt_p(), AV.slight_miss(), AV.sub_sound_p()), (0.95, 0.70, 0.5))
            self.assertFalse(AV.in_doubt(None, 0.98))            # an unlisted regular, a full practice: no star
            self.assertTrue(AV.in_doubt(None, 0.80))
            self.assertTrue(AV.slight_doubt(None, 0.80, calibrated=True))   # unlisted: the star only
            self.assertTrue(AV.in_doubt("Questionable", 0.97))   # any listing is in doubt, whatever the chance

    def test_the_cuts_alone_do_nothing(self):
        with on("PLAY_CALIB_CUTS"):
            self.assertEqual((AV.in_doubt_p(), AV.slight_miss()), (0.95, 0.10))


class SlightMissOnlyOnTheRecalibratedChance(unittest.TestCase):
    """B2: the 0.70 slight-miss cut was derived on play_calib's chance; a chance the layer never touched (QB, K, a
    row it skips, a non-live build) keeps today's 0.10, so an unlisted QB at 60% keeps his check-news line and his
    no-cover card."""

    def player(self, pos, p, recal=None):
        m = {"factors": [], "intercept": 0.0}
        if recal is not None:
            m["p_play_report"] = recal
        return {"id": pos.lower(), "pos": pos, "p_play": p, "injury": {"status": None}, "matrix": m}

    def test_the_cut_by_scale(self):
        with on("PLAY_CALIB", "PLAY_CALIB_CUTS"):
            self.assertEqual((AV.slight_miss(), AV.slight_miss(calibrated=False)), (0.70, 0.10))
            self.assertFalse(AV.slight_doubt(None, 0.6))                    # an unlisted QB at 60%: the full card
            self.assertTrue(AV.slight_doubt(None, 0.75, calibrated=True))  # a recalibrated WR at 75%: the star only
            self.assertTrue(AV.slight_doubt(None, 0.92))                    # today's rule still holds uncalibrated
        with on():
            self.assertFalse(AV.slight_doubt(None, 0.75, calibrated=True))  # pair off: today's 0.10 either way

    def test_board_players(self):
        import model
        qb, wr = self.player("QB", 0.6), self.player("WR", 0.75, recal=0.55)
        with on("PLAY_CALIB", "PLAY_CALIB_CUTS"):
            self.assertTrue(model.chance_recalibrated(wr))
            self.assertFalse(model.chance_recalibrated(qb))
            self.assertTrue(model.player_in_doubt(qb) and not model.slight_doubt(qb))
            self.assertTrue(model.slight_doubt(wr))
            self.assertFalse(model.slight_doubt(self.player("WR", 0.75)))  # an RB/WR/TE row the layer skipped

    def test_the_check_news_line_for_an_uncalibrated_qb(self):
        import suggestions as SG
        self.assertIn("chance_recalibrated", SG.__dict__)
        qb = self.player("QB", 0.6)
        with on("PLAY_CALIB", "PLAY_CALIB_CUTS"):
            self.assertFalse(AV.slight_doubt(None, qb["p_play"], False, SG.chance_recalibrated(qb)))
            wr = self.player("WR", 0.75, recal=0.55)
            self.assertTrue(AV.slight_doubt(None, wr["p_play"], False, SG.chance_recalibrated(wr)))

    def test_week_risks(self):
        import suggestions as SG

        def risks(p):
            return SG.week_risks({"players": [dict(p, name="Al Bee", slot=p["pos"])],
                                  "lineup": [{"slot": p["pos"], "player_id": p["id"]}]})
        with on("PLAY_CALIB", "PLAY_CALIB_CUTS"):
            self.assertTrue(any("Check news" in r.get("text", "") for r in risks(self.player("QB", 0.6))))
            self.assertEqual(risks(self.player("WR", 0.75, recal=0.55)), [])     # the star only

    def test_the_mark_stays_private(self):
        import display
        import ledger
        wr = dict(self.player("WR", 0.75, recal=0.55), name="W", team="KC", kickoff_utc="2026-12-27T18:00:00Z",
                  exp_pts=7.0)
        wr["matrix"]["plays_hurt"] = 0.06
        board = {"season": 2026, "week": 17, "generated_at": "2026-12-26T10:00:00Z", "players": [wr]}
        pub = display.public_board(board)
        self.assertNotIn("p_play_report", json.dumps(pub))
        self.assertNotIn("plays_hurt", json.dumps(pub))
        with tempfile.TemporaryDirectory() as d:
            from datetime import datetime, timezone
            rec = ledger.update(board, Path(d), now=datetime(2026, 12, 26, 10, tzinfo=timezone.utc))
        e = rec["players"]["wr"]
        self.assertEqual((e["p_play_report"], e["plays_hurt"]), (0.55, 0.06))


if __name__ == "__main__":
    unittest.main()
