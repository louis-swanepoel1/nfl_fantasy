"""The blend's event-rate guard (reports/event_rate_guard.md; blendrb review N1): an event input (a derived input
whose flag is an event, blend_model.event_inputs) that silently loses its event trips the position back to own_model,
judged against the export's event profile (train_blend.event_profile). Standard library, synthetic rows (the export
side's check skips without numpy)."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "scripts" / "dev"), str(ROOT / "scripts" / "dev" / "bakeoff")]

import blend_live as BL  # noqa: E402
import blend_model as BM  # noqa: E402

WEEK = 10


def _model(pos="WR", events=None, with_events=True):
    inputs = {"weeks": [], "fields": [], "cols": {}}
    if with_events:
        inputs["events"] = events if events is not None else {
            c: [0.1, 0.06, 8] for c in BM.event_inputs(pos)}
    return SimpleNamespace(pos=pos, exp={"guards": {"inputs": inputs}})


def _rows(pos="WR", n=120, listed_every=10, windy_every=8, swap_every=12, final=1):
    """n rows of one position: every `listed_every`th listed Q/D, every `windy_every`th in wind 15+, every
    `swap_every`th on a swapped QB (0: never). Levels non-zero, so a flag gives an event row."""
    rows = []
    for i in range(n):
        r = {"pid": f"p{i:03d}", "team": f"T{i % 30:02d}", "a_report_final": final,
             "a_rep_qd": 1 if listed_every and i % listed_every == 0 else 0,
             "wind": 18.0 if windy_every and i % windy_every == 0 else 6.0,
             "q_swap": 1 if swap_every and i % swap_every == 0 else 0,
             "qb_good_delta": 0.1 * ((i % 7) - 3),
             "om_xpts_cq": 8.0 + i % 5, "om_xpts_q": 6.0 + i % 3,
             "om_xcar_cq": 10.0 + i % 4, "om_xtgt_cq": 3.0 + i % 3, "implied": 22.5}
        rows.append(r)
    return BM.derive(rows, pos)


class Registry(unittest.TestCase):
    def test_event_inputs_cover_every_position_less_quantities(self):
        """Every derived input whose flag is an event is judged, influential or not; the QB-quality change (a
        quantity, whole-week tests in column_guard) is not."""
        self.assertEqual(BM.event_inputs("WR"), ["qd_x", "qsw_x", "rn1_x", "rn1t_x", "w15_x"])   # rain: 19 Dec 2026
        self.assertEqual(BM.event_inputs("TE"), ["qd_x", "rn1_x", "rn1t_x", "w15_x"])
        self.assertEqual(BM.event_inputs("RB"), ["rqdc_x", "rqdt_x", "rqswt_x", "rw15i_x"])
        for pos in BM.DERIVED_X:
            for c in BM.event_inputs(pos):
                self.assertNotIn(BM.DERIVED_X[pos][c][0], BM.DERIVED_QUANTITY)

    def test_thresholds(self):
        self.assertEqual(BL.EVENT_SHARE_MIN, 0.02)
        self.assertEqual(BL.EVENT_MIN_EXPECTED, 8.0)
        self.assertEqual(BL.EVENT_MIN_ROWS, BL.GUARD_MIN_ROWS)


class EventGuard(unittest.TestCase):
    def test_a_normal_week_passes(self):
        for pos in ("WR", "TE", "RB"):
            ok, det = BL.event_guard(_model(pos), _rows(pos), WEEK)
            self.assertTrue(ok, (pos, det))
            # the swapped QB (a team flag) expects 0.1 x 5 swapped of 30 teams = 3 events: unjudged
            per_row = [c for c in BM.event_inputs(pos) if BM.DERIVED_X[pos][c][0] not in BM.EVENT_TEAM]
            self.assertEqual(det["checked"], len(per_row), (pos, det))

    def test_a_flag_stuck_at_zero_trips(self):
        """WR's listing stuck at 0 (a broken report join): the position trips, naming the column."""
        ok, det = BL.event_guard(_model("WR"), _rows("WR", listed_every=0), WEEK)
        self.assertFalse(ok)
        self.assertEqual([c for c, _ in det["tripped"]], ["qd_x"])

    def test_every_position_and_event_is_covered(self):
        for pos, flag, kw in (("TE", "w15_x", {"windy_every": 0}), ("RB", "rqdc_x", {"listed_every": 0}),
                              ("RB", "rqdt_x", {"listed_every": 0}), ("RB", "rw15i_x", {"windy_every": 0})):
            ok, det = BL.event_guard(_model(pos), _rows(pos, **kw), WEEK)
            self.assertFalse(ok, (pos, flag))
            self.assertIn(flag, [c for c, _ in det["tripped"]])

    def test_missing_on_event_rows_only_trips(self):
        """The flag field missing exactly on the event rows: the derived input is missing there, the rest read 0."""
        rows = _rows("TE")
        for r in rows:
            if r["a_rep_qd"] == 1:
                r["a_rep_qd"] = None
        BM.derive(rows, "TE")
        ok, det = BL.event_guard(_model("TE"), rows, WEEK)
        self.assertFalse(ok)
        self.assertEqual([c for c, _ in det["tripped"]], ["qd_x"])

    def test_a_rare_profile_never_trips(self):
        """A profile share under EVENT_SHARE_MIN: a week without the event is plausible, never a trip."""
        ev = {c: [0.019, 0.01, 8] for c in BM.event_inputs("WR")}
        ok, det = BL.event_guard(_model("WR", ev), _rows("WR", n=1000, listed_every=0, windy_every=0, swap_every=0),
                                 WEEK)
        self.assertTrue(ok, det)
        self.assertEqual(det["checked"], 0)

    def test_a_guard_week_without_the_event_never_trips(self):
        """A clustered event (wind 15+) whose guard weeks include a calm one: a calm week now is plausible."""
        ev = {c: [0.12, 0.0, 8] for c in BM.event_inputs("WR")}
        ok, det = BL.event_guard(_model("WR", ev), _rows("WR", windy_every=0), WEEK)
        self.assertTrue(ok, det)

    def test_too_few_rows_or_events_expected(self):
        ok, det = BL.event_guard(_model("WR"), _rows("WR", n=BL.GUARD_MIN_ROWS - 1, listed_every=0), WEEK)
        self.assertTrue(ok, det)
        # 40 rows at a 10% share: 4 events expected, under EVENT_MIN_EXPECTED
        ok, det = BL.event_guard(_model("WR"), _rows("WR", n=40, listed_every=0), WEEK)
        self.assertTrue(ok, det)

    def test_listing_read_on_final_reports_only(self):
        """Mid-week (no team's final report yet), a listing of 0 everywhere is not judged."""
        ok, det = BL.event_guard(_model("WR"), _rows("WR", listed_every=0, final=0), WEEK)
        self.assertTrue(ok, det)
        self.assertIn("qd_x", [c for c, _ in det["unjudged"]])

    def test_an_export_without_the_event_profile_passes_with_a_note(self):
        ok, det = BL.event_guard(_model("WR", with_events=False), _rows("WR", listed_every=0), WEEK)
        self.assertTrue(ok)
        self.assertIn("older export", det["note"])
        ok, det = BL.event_guard(_model("WR", events={}), _rows("WR", listed_every=0), WEEK)
        self.assertTrue(ok)
        self.assertEqual(det["unjudged"][0], ("qd_x", "no profile entry"))
        ok, det = BL.event_guard(_model("WR", events={"qd_x": [0.1]}), _rows("WR", listed_every=0), WEEK)
        self.assertTrue(ok, det)

    def test_early_weeks_are_not_checked(self):
        ok, det = BL.event_guard(_model("WR"), _rows("WR", listed_every=0), BL.GUARD_FROM_WEEK - 1)
        self.assertTrue(ok)
        self.assertEqual(det["checked"], 0)

    def test_same_answer_every_run(self):
        rows = _rows("RB", listed_every=0, windy_every=0, swap_every=0)
        a = BL.event_guard(_model("RB"), rows, WEEK)
        b = BL.event_guard(_model("RB"), list(reversed(rows)), WEEK)
        self.assertEqual(a, b)
        self.assertEqual([c for c, _ in a[1]["tripped"]], ["rqdc_x", "rqdt_x", "rw15i_x"])

    def test_one_event_row_is_enough(self):
        """1 event row of 120 at a 10% profile share: the event is there, no trip."""
        rows = _rows("WR", listed_every=0)
        rows[7]["a_rep_qd"] = 1
        BM.derive(rows, "WR")
        ok, det = BL.event_guard(_model("WR"), rows, WEEK)
        self.assertTrue(ok, det)
        self.assertEqual(det["tripped"], [])

    def test_a_flag_missing_on_every_row_is_unjudged(self):
        """The flag None on every row: no value to read (column_guard's null share covers it), unjudged."""
        rows = _rows("WR")
        for r in rows:
            r["a_rep_qd"] = None
        BM.derive(rows, "WR")
        ok, det = BL.event_guard(_model("WR"), rows, WEEK)
        self.assertTrue(ok, det)
        self.assertIn(("qd_x", "0 rows with a value"), det["unjudged"])

    def test_a_realistic_listing_share(self):
        """The listing at its real share (about 4.5% of rows): stuck at 0 trips once 8 events are expected (180
        final-report rows); at 150 rows only 6.75 are expected, so it is unjudged."""
        ev = {c: [0.045, 0.02, 8] for c in BM.event_inputs("WR")}
        ok, det = BL.event_guard(_model("WR", ev), _rows("WR", n=180, listed_every=0), WEEK)
        self.assertFalse(ok, det)
        self.assertEqual([c for c, _ in det["tripped"]], ["qd_x"])
        ok, det = BL.event_guard(_model("WR", ev), _rows("WR", n=150, listed_every=0), WEEK)
        self.assertTrue(ok, det)
        self.assertIn("qd_x", [c for c, _ in det["unjudged"]])


class SwappedQB(unittest.TestCase):
    def test_swap_is_read_on_final_reports(self):
        """q_swap is report-derived (fsg/cross.py): mid-week it reads 0 live, so it isn't judged there."""
        self.assertEqual(BM.EVENT_BASE["q_swap"], "a_report_final")
        ev = {c: [0.5, 0.3, 8] for c in BM.event_inputs("WR")}
        ok, det = BL.event_guard(_model("WR", ev), _rows("WR", swap_every=0, final=0), WEEK)
        self.assertTrue(ok, det)
        self.assertIn(("qsw_x", "0 rows with a value"), det["unjudged"])

    def test_swap_counts_teams_not_rows(self):
        """A team flag: share x distinct teams. 0.3 x 30 teams = 9 is judged and trips; 0.3 x 20 teams = 6 is not,
        though 0.3 x 120 rows would be 36."""
        self.assertEqual(BM.EVENT_TEAM, {"q_swap": "team", "rain_mm": "team"})    # rain is a game's, like a swapped QB
        ev = {c: [0.3, 0.2, 8] for c in BM.event_inputs("RB")}
        ok, det = BL.event_guard(_model("RB", ev), _rows("RB", swap_every=0), WEEK)
        self.assertFalse(ok, det)
        self.assertEqual([c for c, _ in det["tripped"]], ["rqswt_x"])
        rows = _rows("RB", swap_every=0)
        for i, r in enumerate(rows):
            r["team"] = f"T{i % 20:02d}"
        ok, det = BL.event_guard(_model("RB", ev), rows, WEEK)
        self.assertTrue(ok, det)
        self.assertIn(("rqswt_x", "6.0 events expected (20 teams)"), det["unjudged"])
        # no team field on the rows: no team counted, unjudged
        for r in rows:
            r.pop("team")
        ok, det = BL.event_guard(_model("RB", ev), rows, WEEK)
        self.assertTrue(ok, det)
        self.assertIn(("rqswt_x", "0.0 events expected (0 teams)"), det["unjudged"])


class Fallback(unittest.TestCase):
    def test_a_trip_falls_back_to_own_model_with_the_page_line(self):
        """_score: an event-guard trip removes the position (own_model serves) with the plain inputs warning."""
        from unittest import mock
        rows = {"this": {"WR": _rows("WR", listed_every=0)}}
        models = {"WR": _model("WR")}
        warned = []
        rep = SimpleNamespace(warn=warned.append, note=lambda t: None)
        with mock.patch.object(BL, "input_guard", return_value=(True, {"checked": 0})), \
                mock.patch.object(BL, "column_guard", return_value=(True, {"checked": 0})), \
                mock.patch.object(BL, "healthy", return_value={}):
            BL._score(rows, models, None, {"this": {}}, None, ("this",), rep, WEEK, positions=("WR",))
        self.assertNotIn("WR", models)
        self.assertEqual(warned, [BL.fallback_line(["WR"], "inputs")])

    def test_a_normal_week_keeps_the_blend(self):
        from unittest import mock
        rows = {"this": {"WR": _rows("WR")}}
        models = {"WR": _model("WR")}
        warned = []
        rep = SimpleNamespace(warn=warned.append, note=lambda t: None)
        with mock.patch.object(BL, "input_guard", return_value=(True, {"checked": 0})), \
                mock.patch.object(BL, "column_guard", return_value=(True, {"checked": 0})), \
                mock.patch.object(BL, "healthy", return_value={}):
            BL._score(rows, models, None, {"this": {}}, None, ("this",), rep, WEEK, positions=("WR",))
        self.assertIn("WR", models)
        self.assertEqual(warned, [])


class ExportProfile(unittest.TestCase):
    def test_event_profile_shares(self):
        """train_blend.event_profile: share of non-zero finite values on the base rows, lowest weekly share."""
        try:
            import numpy as np
            import train_blend as TB
        except ImportError:
            self.skipTest("numpy")
        # WR: qd_x (base a_report_final), qsw_x, w15_x; 2 weeks x 10 rows
        season = np.array([2026] * 20)
        week = np.array([5] * 10 + [6] * 10)
        qd = np.array([1, 0, 0, 0, 0, 0, 0, 0, 0, 0] + [1, 1, 0, 0, 0, 0, 0, 0, 0, np.nan], float)
        fin = np.array([1] * 10 + [1] * 8 + [0, 1], float)       # row 18 not on a final report: not read
        qsw = np.zeros(20)
        cols = {"qd_x": qd, "a_report_final": fin, "qsw_x": qsw}
        M = SimpleNamespace(season=season, week=week)
        I = SimpleNamespace(M=M, pos="WR")
        orig = TB.col_values
        TB.col_values = lambda I, c: cols.get(c)
        try:
            out = TB.event_profile(I, [(2026, 5), (2026, 6)])
        finally:
            TB.col_values = orig
        # week 5: 1 of 10; week 6: rows 10-17 (18 off the final report, 19 missing) -> 2 of 8
        self.assertEqual(out["qd_x"], [round(3 / 18, 4), 0.1, 2])
        self.assertEqual(out["qsw_x"], [0.0, 0.0, 2])
        self.assertNotIn("w15_x", out)
        # no base field in the matrix: the listing and the swap get no entry (live reads none of their rows)
        del cols["a_report_final"]
        cols["w15_x"] = np.array([1.0] + [0.0] * 19)
        TB.col_values = lambda I, c: cols.get(c)
        try:
            out = TB.event_profile(I, [(2026, 5), (2026, 6)])
        finally:
            TB.col_values = orig
        self.assertEqual(sorted(out), ["w15_x"])
        self.assertEqual(out["w15_x"], [0.05, 0.0, 2])


if __name__ == "__main__":
    unittest.main()
