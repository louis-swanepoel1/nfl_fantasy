"""Next week on this week's recipe (blend_live next_week_switch; data/next_week_switch.json: WR on by the owner's
word of 26 Dec 2026 after the version-21 re-check, reports/next_week_wr_on.md; RB and TE off;
reports/future_next_week.md, test A). Standard library only, no network: test_blend_live's synthetic exports and
rows. Covers: off, missing or unreadable switch = next week's numbers exactly today's; on for one position = that
position's next week from this week's recipe on next week's row (no ranks), other positions untouched, this week
untouched; weeks after next still read today's next-week number (Ctx.skill_ros_live, with_without.mix); a new
number that can't be made falls back to today's with a page warning; the ledger records the recipe and no
published board carries it."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import blend_live as BL  # noqa: E402
import blend_model as BM  # noqa: E402
import ledger  # noqa: E402
import model  # noqa: E402
import with_without as WW  # noqa: E402
from display import public_board  # noqa: E402
from test_blend_live import NOW, POS_OF, S, W, Base, row, rows_for, values, wr_export  # noqa: E402

OFF = {"RB": False, "WR": False, "TE": False}
WRS = [s for s, p in POS_OF.items() if p == "WR"]
RBS = [s for s, p in POS_OF.items() if p == "RB"]


sys.path.insert(0, str(Path(__file__).resolve().parent))  # tests/assets_skip.py
from assets_skip import needs_assets  # noqa: E402  (private assets: skip with the reason when absent)


def wr_export_distinct():
    """The synthetic WR export with this week's recipe apart from the later one (a different shift), so a switch
    that is on shows in WR's next-week number."""
    exp = wr_export()
    exp["recipes"]["this_week"] = dict(exp["recipes"]["this_week"], shift=-0.6)
    return exp


class NextWeek(Base):
    def setUp(self):
        super().setUp()
        BM.save(dict(wr_export_distinct(), week=W, season=S), BM.model_path("WR", self.root))

    def run_next(self, next_switch, **kw):
        switch = {"RB": True, "WR": True, "TE": True}
        mv, nv = values(), values(h=8.0)
        return BL.apply(None, S, W, NOW, set(), mv, {}, nv, live=True, cache_dir=self.cache, switch=switch,
                        rows_fn=lambda: rows_for(), ecr_fn=lambda: __import__("test_blend_live").ecr(),
                        positions=dict(POS_OF), next_switch=next_switch, **kw)

    def expected_this_on_next(self, pos, sid):
        m = BM.load(BM.model_path(pos), build=(S, W))
        nv = values(h=8.0)
        return m.score_row(row(sid, "next"), "this_week", champ=(nv[sid]["healthy"], nv[sid]["mean"]), lean=True)


class SwitchFile(unittest.TestCase):
    def test_repo_file_has_wr_on_and_rb_te_off(self):
        # owner, 26 Dec 2026: "Re-check, then on (Recommended)": WR only, after the version-21 re-check passed
        self.assertEqual(BL.load_next_switch(), {"RB": False, "WR": True, "TE": False})
        doc = json.loads(BL.NEXT_SWITCH.read_text())
        self.assertIs(doc["positions"]["WR"], True)
        self.assertIs(doc["positions"]["RB"], False)
        self.assertIs(doc["positions"]["TE"], False)
        self.assertEqual(set(doc["positions"]), {"RB", "WR", "TE"})
        for ref in ("reports/future_next_week.md", "reports/next_week_wr_on.md", "owner", "26 Dec 2026"):
            self.assertIn(ref, doc["note"])

    def test_missing_or_unreadable_is_off(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(BL.load_next_switch(Path(d) / "nope.json"), OFF)
            bad = Path(d) / "bad.json"
            bad.write_text("{not json")
            self.assertEqual(BL.load_next_switch(bad), OFF)
            bad.write_text(json.dumps({"positions": {"WR": "yes", "TE": 1}}))
            self.assertEqual(BL.load_next_switch(bad), OFF)          # only a literal true switches on


class Off(NextWeek):
    def test_off_missing_and_default_give_todays_numbers(self):
        base = self.run_next({})
        out = self.run_next(OFF)
        self.assertEqual(out[:4], base[:4])
        with mock.patch.object(BL, "NEXT_SWITCH", self.root / "missing.json"):
            self.assertEqual(self.run_next(None)[:4], base[:4])
        mv, pv, nv, warn, summ = base
        self.assertEqual(warn, [])
        self.assertNotIn("next_recipe", summ)
        for e in nv.values():
            self.assertFalse({"later_healthy", "later_mean", "next_recipe"} & set(e))

    def test_off_is_the_later_recipe(self):
        nv = self.run_next(OFF)[2]
        m = BM.load(BM.model_path("WR"), build=(S, W))
        for sid in WRS:
            x = m.score_row(row(sid, "next"), "later", champ=(values(h=8.0)[sid]["healthy"], values(h=8.0)[sid]["mean"]))
            self.assertAlmostEqual(nv[sid]["healthy"], round(x["median"], 2))


class On(NextWeek):
    def test_default_reads_the_repo_file_wr_on(self):
        """No next_switch argument: the repo file (WR on, RB and TE off) decides, exactly as {"WR": True}."""
        self.assertEqual(self.run_next(None)[:4], self.run_next({"WR": True})[:4])
        self.assertEqual(self.run_next(None)[4]["next_recipe"], {"WR": "this_week"})

    def test_on_for_wr_uses_this_weeks_recipe_on_next_weeks_row(self):
        off = self.run_next(OFF)
        mv, pv, nv, warn, summ = self.run_next({"WR": True})
        self.assertEqual(warn, [])
        self.assertEqual(summ["next_recipe"], {"WR": "this_week"})
        self.assertEqual(mv, off[0])                                 # this week untouched
        for sid in WRS:
            x = self.expected_this_on_next("WR", sid)
            self.assertAlmostEqual(nv[sid]["healthy"], round(x["median"], 2))
            self.assertAlmostEqual(nv[sid]["mean"], round(x["mean"], 2))
            self.assertAlmostEqual(nv[sid]["value"], round(x["median"] * nv[sid]["p_play"], 2))
            self.assertNotEqual(nv[sid]["healthy"], off[2][sid]["healthy"])     # the switch shows
            self.assertEqual(nv[sid]["later_healthy"], off[2][sid]["healthy"])  # today's kept beside it
            self.assertEqual(nv[sid]["later_mean"], off[2][sid]["mean"])
            self.assertEqual(nv[sid]["next_recipe"], "this_week")
        for sid, pos in POS_OF.items():
            if pos != "WR":
                self.assertEqual(nv[sid], off[2][sid])               # RB and TE untouched

    def test_rb_failed_the_test_and_is_never_wired(self):
        off = self.run_next(OFF)
        out = self.run_next({"RB": True})
        self.assertEqual(out[2], off[2])                             # RB on in the file: nothing moves
        self.assertNotIn("next_recipe", out[4])
        self.assertEqual(BL.NEXT_POSITIONS, ("WR", "TE"))

    def test_a_position_the_blend_does_not_serve_is_untouched(self):
        mv0, nv0 = values(), values(h=8.0)
        out = BL.apply(None, S, W, NOW, set(), mv0, {}, nv0, live=True, cache_dir=self.cache,
                       switch={"RB": True, "WR": False, "TE": True}, rows_fn=lambda: rows_for(),
                       ecr_fn=lambda: __import__("test_blend_live").ecr(), positions=dict(POS_OF),
                       next_switch={"WR": True})
        for sid in WRS:
            self.assertEqual(out[2][sid], nv0[sid])
        self.assertNotIn("next_recipe", out[4])


class FallsBack(NextWeek):
    def test_new_number_that_cannot_be_made_keeps_todays_with_a_warning(self):
        off = self.run_next(OFF)
        real = BL.finish

        def no_this_on_next(m, mem, cm, x, kind):
            if kind == "this" and x.get("week") == W + 1:            # next week's row finished as this week
                return None
            return real(m, mem, cm, x, kind)
        with mock.patch.object(BL, "finish", no_this_on_next):
            mv, pv, nv, warn, summ = self.run_next({"WR": True})
        self.assertEqual(nv, off[2])
        self.assertEqual(mv, off[0])
        self.assertTrue(any(w.startswith("WR next-week numbers use the later-weeks method") for w in warn), warn)
        self.assertNotIn("next_recipe", summ)

    def test_output_guard_trip_keeps_todays_with_a_warning(self):
        off = self.run_next(OFF)
        real = BL.output_guard

        def trip_next(m, pairs, recipe, **kw):
            if recipe == "this_week" and getattr(m, "pos", None) == "WR" and trip_next.calls.append(1) is None \
                    and len(trip_next.calls) > 1:                    # the first call is this week's own guard
                return False, {"tripped": True}
            return real(m, pairs, recipe, **kw)
        trip_next.calls = []
        with mock.patch.object(BL, "output_guard", trip_next):
            mv, pv, nv, warn, summ = self.run_next({"WR": True})
        self.assertEqual(nv, off[2])
        self.assertTrue(any("unusually far" in w and w.startswith("WR next-week") for w in warn), warn)


class NextBand(NextWeek):
    """The next-week guard's own band (data/next_week_band.json; reports/next_week_wr_on.md, "Output guard band"):
    next week's row on this week's recipe against own_model's next-week number, not the export's this-week band."""
    REPO = ROOT / "data" / "next_week_band.json"          # Base points NEXT_BAND at the synthetic exports' folder
    EXPORT_BAND = {"mean_diff": [-1.29134, 0.65144], "mad": [-0.0247152, 1.63987]}    # the WR export's of 2026 Week 16

    @staticmethod
    def pairs(shift, spread=1.0, n=60):
        """n (blend, own) pairs whose mean difference is `shift` and mean absolute difference about spread."""
        return [(10.0 + shift + (spread if i % 2 else -spread), 10.0) for i in range(n)]

    def model(self):
        return SimpleNamespace(pos="WR", exp={"guards": {"output": {"this_week": dict(self.EXPORT_BAND)}}})

    @needs_assets("data/next_week_band.json", "data/models/blend_RB", "data/models/blend_TE", "data/models/blend_WR")
    def test_repo_file_has_a_wr_band_apart_from_the_export(self):
        b = BL.next_band("WR", self.REPO)
        self.assertIsNotNone(b)
        self.assertGreater(b["mean_diff"][1], 1.2)                   # 2021-26 weeks reach +0.71 (2025), 2026 +0.58
        self.assertLess(b["mean_diff"][1], 2.0)
        self.assertLess(b["mad"][1], 2.0)
        self.assertGreaterEqual(b["weeks"], 70)

    @needs_assets("data/next_week_band.json", "data/models/blend_RB", "data/models/blend_TE", "data/models/blend_WR")
    def test_an_ordinary_week_passes_and_tripped_the_export_band(self):
        """2026 Week 16's +0.75 (mad about 1): inside next week's band, outside the export's this-week band."""
        m, pr = self.model(), self.pairs(0.75, 0.25)
        self.assertFalse(BL.output_guard(m, pr, "this_week")[0])     # the old comparison: a page warning
        ok, det = BL.output_guard(m, pr, "this_week", band=BL.next_band("WR", self.REPO))
        self.assertTrue(ok, det)
        for shift in (-0.6, 0.0, 0.4, 0.71):                         # the frame's weekly range, 2021-26
            self.assertTrue(BL.output_guard(m, self.pairs(shift, 0.5), "this_week", band=BL.next_band("WR", self.REPO))[0])

    def test_a_broken_export_still_trips(self):
        m, b = self.model(), BL.next_band("WR", self.REPO)
        self.assertFalse(BL.output_guard(m, self.pairs(2.5, 0.25), "this_week", band=b)[0])     # every row +2.5
        self.assertFalse(BL.output_guard(m, self.pairs(-2.5, 0.25), "this_week", band=b)[0])
        self.assertFalse(BL.output_guard(m, self.pairs(0.0, 2.5), "this_week", band=b)[0])      # scattered 2.5 apart

    def test_missing_unreadable_or_absent_reads_the_export_band(self):
        with tempfile.TemporaryDirectory() as d:
            bad = Path(d) / "b.json"
            self.assertIsNone(BL.next_band("WR", bad))
            bad.write_text("{nope")
            self.assertIsNone(BL.next_band("WR", bad))
            bad.write_text(json.dumps({"TE": {"mean_diff": [-1, 1], "mad": [0, 1]}}))
            self.assertIsNone(BL.next_band("WR", bad))
            bad.write_text(json.dumps({"WR": {"mean_diff": [1, -1], "mad": [0, 1]}}))
            self.assertIsNone(BL.next_band("WR", bad))

    @needs_assets("data/next_week_band.json", "data/models/blend_RB", "data/models/blend_TE", "data/models/blend_WR")
    def test_the_next_week_guard_reads_its_own_band(self):
        """Wiring: a band nothing can pass makes the next-week guard warn; a missing file falls back to the export's
        band, as before; the summary names which band judged it."""
        with tempfile.TemporaryDirectory() as d, mock.patch.object(BL, "GUARD_MIN_ROWS", 1):   # few synthetic WRs
            f = Path(d) / "band.json"
            f.write_text(json.dumps({"WR": {"mean_diff": [100.0, 101.0], "mad": [0.0, 200.0]}}))
            with mock.patch.object(BL, "NEXT_BAND", f):
                mv, pv, nv, warn, summ = self.run_next({"WR": True})
            self.assertTrue(any("unusually far" in w and w.startswith("WR next-week") for w in warn), warn)
            self.assertEqual(summ["output_guard"]["WR:next_as_this"]["band"], "next_week_band")
            self.assertEqual(summ["output_guard"]["WR:next_as_this"]["band_mean_diff"], [100.0, 101.0])
            with mock.patch.object(BL, "NEXT_BAND", Path(d) / "missing.json"):
                mv, pv, nv, warn, summ = self.run_next({"WR": True})
            self.assertEqual(summ["output_guard"]["WR:next_as_this"]["band"], "export_this_week")
            self.assertEqual(summ["next_recipe"], {"WR": "this_week"})
        with mock.patch.object(BL, "GUARD_MIN_ROWS", 1), mock.patch.object(BL, "NEXT_BAND", self.REPO):
            summ = self.run_next({"WR": True})[4]
        self.assertEqual(summ["output_guard"]["WR:next_as_this"]["band"], "next_week_band")


class LaterWeeks(NextWeek):
    def ros(self, nv_entry, basis):
        """Ctx.skill_ros_live on a stand-in Ctx: this week 9.0, next week from nv_entry, a neutral game."""
        m = {"healthy": 9.0, "mean": 9.5, "neutral": 7.0, "neutral_med": 6.5, "base": 9.5}
        fake = SimpleNamespace(
            live_values=lambda pid, team: (m, m, nv_entry),
            skill_ros=lambda prof, start, k: {"weekly": {w: 5.0 for w in range(start, 18)}},
            ros=lambda weekly: {}, base_later=lambda pid, basis: {}, base_own=lambda pid, basis: (None, None, None),
            season_points=lambda prof, before: [])
        return model.Ctx.skill_ros_live(fake, {"team": "AAA", "pos": "WR"}, "1", W, basis)["weekly"]

    def test_weeks_after_next_keep_todays_next_week_number(self):
        off = self.run_next(OFF)[2]
        on = self.run_next({"WR": True})[2]
        for sid in WRS:
            for basis in ("mean", "median"):
                a, b = self.ros(off[sid], basis), self.ros(on[sid], basis)
                key = "mean" if basis == "mean" else "healthy"
                self.assertEqual(b[W + 1], round(on[sid][key], 1))          # next week: the new number
                self.assertNotEqual(a[W + 1], b[W + 1])
                self.assertEqual({w: v for w, v in a.items() if w > W + 1},
                                 {w: v for w, v in b.items() if w > W + 1})  # weeks after next: today's

    def test_later_next_value(self):
        e = {"healthy": 8.0, "mean": 8.6, "later_healthy": 7.0, "later_mean": 7.4}
        self.assertEqual(model.later_next_value(e, "median"), 7.0)
        self.assertEqual(model.later_next_value(e, "mean"), 7.4)
        self.assertEqual(model.later_next_value({"healthy": 8.0, "mean": 8.6}, "mean"), 8.6)
        self.assertEqual(model.later_next_value({"healthy": 8.0}, "mean"), 8.0)

    def test_teammate_mix_moves_todays_number_with_the_new_one(self):
        today = {"healthy": 10.0, "mean": 10.5, "own": 10.0, "p_play": 1.0, "later_healthy": 9.0, "later_mean": 9.4}
        ent = [{"teammate_id": "9", "chance": 0.5, "sits": {"healthy": 12.0, "mean": 12.5, "own": 12.0},
                "plays": {"healthy": 10.0, "mean": 10.5, "own": 10.0}}]
        out = WW.mix(today, ent)
        self.assertAlmostEqual(out["healthy"] - today["healthy"], out["later_healthy"] - today["later_healthy"])
        self.assertAlmostEqual(out["mean"] - today["mean"], out["later_mean"] - today["later_mean"])
        plain = WW.mix({k: v for k, v in today.items() if not k.startswith("later")}, ent)
        self.assertNotIn("later_healthy", plain)


class LedgerAndPage(unittest.TestCase):
    def board(self, **kw):
        return dict({"season": S, "week": W, "players": [], "generated_at": "2026-10-10T12:00:00Z"}, **kw)

    def test_ledger_records_the_recipe_only_while_on(self):
        with tempfile.TemporaryDirectory() as d:
            rec = ledger.update(self.board(next_week_recipe={"WR": "this_week"}), Path(d),
                                now=datetime(2026, 10, 10, 12, tzinfo=timezone.utc))
            self.assertEqual(rec["next_week_recipe"], {"WR": "this_week"})
            rec = ledger.update(self.board(generated_at="2026-10-10T16:00:00Z"), Path(d),
                                now=datetime(2026, 10, 10, 16, tzinfo=timezone.utc))
            self.assertNotIn("next_week_recipe", rec)
        with tempfile.TemporaryDirectory() as d:
            rec = ledger.update(self.board(), Path(d), now=datetime(2026, 10, 10, 12, tzinfo=timezone.utc))
            self.assertNotIn("next_week_recipe", rec)

    def test_published_board_never_carries_it(self):
        pub = public_board(self.board(next_week_recipe={"WR": "this_week"}))
        self.assertNotIn("next_week_recipe", json.dumps(pub))


if __name__ == "__main__":
    unittest.main()
