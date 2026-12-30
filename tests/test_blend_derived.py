"""The blend's derived inputs (blendfix2 round, reports/blendfix2_round.md): an event's flag times the player's
level (blend_model.DERIVED_X), computed by the training matrix from its own store columns and by the scorer from the
row's two fields, with the same float32 rounding. Standard library (the numpy parity check skips without numpy)."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "scripts" / "dev"), str(ROOT / "scripts" / "dev" / "bakeoff")]

import blend_live as BL  # noqa: E402
import blend_model as BM  # noqa: E402

TEST = {"t_x": ("a_flag", "lvl", None), "t_w": ("wind", "lvl", 15.0)}


sys.path.insert(0, str(Path(__file__).resolve().parent))  # tests/assets_skip.py
from assets_skip import needs_assets  # noqa: E402  (private assets: skip with the reason when absent)


def _exp(cols, pos="WR"):
    return {"pos": pos, "columns": sorted(cols), "recipes": {},
            "members": {"L2": {"kind": "linear", "b": 0.0, "clip": 6.0, "calib": None,
                               "cols": [["t_x", 0.0, 0.0, 10.0, 10.0]]}}}


class Registry(unittest.TestCase):
    def test_adopted_inputs_are_extra_inputs(self):
        """Every derived input is one of the position's extra inputs (the wf tag, export and matrix checks)."""
        for pos, d in BM.DERIVED_X.items():
            for n, (a, b, _thr) in d.items():
                self.assertIn(n, BM.INPUT_EXTRA[pos])
                self.assertNotIn(n, (a, b))

    def test_adopted_forms(self):
        """The forms adopted in the blendfix2 round (reports/blendfix2_round.md) and, at RB, the blend RB round
        (reports/blendrb_round.md): changing one needs a new test and a new evaluation."""
        self.assertEqual(BM.DERIVED_X, EXPECTED)

    def test_penalties_are_the_registered_ones(self):
        """L2's light penalties: the derived inputs (blendfix2, blend RB) and, at WR, the long-view columns (gap-wr
        round, K3: reports/research_mcconkey_douglas.md). Changing one needs a rebuilt walk-forward file, a refitted
        export and a new evaluation."""
        self.assertEqual(BM.L2_PENALTY, PENALTY)
        self.assertEqual(BM.WR_LONG_VIEW, ("p_fantasy_points_ppr_ps", "p_fantasy_points_ppr_c", "p_ep_rec_eff_c",
                                           "p_ep_tgt_share_c", "p_ep_tgt_share_ps", "om_pick"))
        for pos, d in BM.L2_PENALTY.items():
            allowed = set(BM.DERIVED_X[pos]) | (set(BM.WR_LONG_VIEW) if pos == "WR" else set())
            self.assertTrue(set(d) <= allowed, pos)
        try:
            import train_blend as TB
        except ImportError:
            self.skipTest("numpy")
        self.assertIs(TB.L2_PENALTY, BM.L2_PENALTY)          # one definition

    def test_rb_forms_are_rb_only(self):
        """RB's derived inputs (blend RB round, reports/blendrb_round.md) carry their own levels: the listing and the
        QB change by expected carries and expected targets separately, the swapped QB by targets, wind 15+ by the
        implied total. Their names are RB-only, so H5 (the columns all three matrices share, minus WR's and TE's extra
        inputs) never sees them and its pin is unchanged."""
        rb = BM.DERIVED_X["RB"]
        self.assertEqual({n: spec[1] for n, spec in rb.items()},
                         {"rqdc_x": "om_xcar_cq", "rqdt_x": "om_xtgt_cq", "rqbdc_x": "om_xcar_cq",
                          "rqbdt_x": "om_xtgt_cq", "rqswt_x": "om_xtgt_cq", "rw15i_x": "implied"})
        self.assertFalse(set(rb) & (set(BM.INPUT_EXTRA["WR"]) | set(BM.INPUT_EXTRA["TE"])))
        self.assertEqual(BM.INPUT_EXTRA["RB"], tuple(rb))          # only derived inputs at RB: nothing new stored
        try:
            import train_blend as TB
        except ImportError:
            self.skipTest("numpy")
        base = ["a", "b", "c"]
        common = TB.h5_columns({"RB": base + list(rb), "WR": base + list(BM.INPUT_EXTRA["WR"]),
                                "TE": base + list(BM.INPUT_EXTRA["TE"])})
        self.assertEqual(common, base)

    def test_rb_row_values(self):
        """An RB row: the listing scaled by carries and targets, wind 15+ by the implied total, the QB change by
        carries and targets, the swapped QB by targets."""
        row = {"a_rep_qd": 1.0, "om_xcar_cq": 12.0, "om_xtgt_cq": 3.0, "wind": 16.0, "implied": 24.5,
               "qb_good_delta": -0.25, "q_swap": 1.0}
        got = {n: BM.derived_value(row, "RB", n) for n in BM.DERIVED_X["RB"]}
        self.assertEqual(got, {"rqdc_x": 12.0, "rqdt_x": 3.0, "rqbdc_x": -3.0, "rqbdt_x": -0.75, "rqswt_x": 3.0,
                               "rw15i_x": 24.5})
        calm = dict(row, wind=14.0, a_rep_qd=0.0, q_swap=0.0)
        self.assertEqual(BM.derived_value(calm, "RB", "rw15i_x"), 0.0)
        self.assertEqual(BM.derived_value(calm, "RB", "rqdc_x"), 0.0)
        self.assertIsNone(BM.derived_value(dict(row, wind=None), "RB", "rw15i_x"))
        self.assertIsNone(BM.derived_value(dict(row, **{BM.NEUTRAL_GAME: True}), "RB", "rw15i_x"))

    def test_rb_rebuild_tool(self):
        """RB's history can't be rebuilt through extend (bake-off members with no exporter): the refusal names RB's
        own tool; WR and TE keep the from-scratch tool."""
        self.assertIn("blendrb/rebuild_rb.py", BM.rebuild_tool("RB"))
        for p in ("WR", "TE"):
            self.assertIn("blendfix/rebuild_wf.py", BM.rebuild_tool(p))
        self.assertTrue((ROOT / "scripts" / "dev" / "blendrb" / "rebuild_rb.py").exists())

    def test_not_stored_in_the_champion_group(self):
        sys.path.insert(0, str(ROOT / "tests"))
        from test_fs_champ import CH
        for pos, d in BM.DERIVED_X.items():
            for n in d:
                self.assertNotIn(n, CH.STORED.get(pos, []))


class Value(unittest.TestCase):
    def test_threshold_flag(self):
        with mock.patch.dict(BM.DERIVED_X, {"WR": TEST}):
            self.assertEqual(BM.derived_value({"wind": 15.0, "lvl": 4.0}, "WR", "t_w"), 4.0)
            self.assertEqual(BM.derived_value({"wind": 14.9, "lvl": 4.0}, "WR", "t_w"), 0.0)
            self.assertEqual(BM.derived_value({"wind": 30, "lvl": 2.5}, "WR", "t_w"), 2.5)
            self.assertIsNone(BM.derived_value({"wind": None, "lvl": 2.5}, "WR", "t_w"))

    def test_product_and_missing(self):
        with mock.patch.dict(BM.DERIVED_X, {"WR": TEST}):
            self.assertEqual(BM.derived_value({"a_flag": 1, "lvl": 7.25}, "WR", "t_x"), 7.25)
            self.assertEqual(BM.derived_value({"a_flag": 0, "lvl": 7.25}, "WR", "t_x"), 0.0)
            for r in ({"a_flag": None, "lvl": 3.0}, {"a_flag": 1}, {"a_flag": float("nan"), "lvl": 1.0},
                      {"a_flag": 1, "lvl": float("inf")}):
                self.assertIsNone(BM.derived_value(r, "WR", "t_x"), r)

    def test_float32_rounding_matches_the_matrix(self):
        try:
            import numpy as np
        except ImportError:
            self.skipTest("numpy")
        with mock.patch.dict(BM.DERIVED_X, {"WR": TEST}):
            for a, b in ((0.1, 6.536), (1.0, 16.4911), (0.3333333, 2.71828), (-0.0812, 9.137)):
                want = float(np.float32(a) * np.float32(b))
                self.assertEqual(BM.derived_value({"a_flag": a, "lvl": b}, "WR", "t_x"), want)

    def test_matrix_appends_the_same_columns(self):
        try:
            import numpy as np
            import data as D
        except ImportError:
            self.skipTest("numpy")
        X = np.array([[1.0, 6.5, 20.0], [0.0, 3.25, np.nan], [np.nan, 4.0, 15.0], [1.0, 0.123456, 14.99]],
                     np.float32)
        with mock.patch.dict(BM.DERIVED_X, {"WR": TEST}):
            X2, cols = D.add_derived(X, ["a_flag", "lvl", "wind"], "WR")
            self.assertEqual(cols, ["a_flag", "lvl", "wind", "t_x", "t_w"])
            self.assertEqual(X2.dtype, np.float32)
            for i in range(len(X)):
                row = {c: None if np.isnan(X[i, j]) else float(X[i, j]) for j, c in enumerate(["a_flag", "lvl", "wind"])}
                for j, n in ((3, "t_x"), (4, "t_w")):
                    v = BM.derived_value(row, "WR", n)
                    self.assertTrue((v is None and np.isnan(X2[i, j])) or v == float(X2[i, j]), (i, n))
        with mock.patch.dict(BM.DERIVED_X, {}, clear=True):
            X3, cols3 = D.add_derived(X, ["a_flag", "lvl", "wind"], "RB")        # none registered: unchanged
            self.assertEqual(cols3, ["a_flag", "lvl", "wind"])

    def test_scorer_reads_the_derived_input_from_its_fields(self):
        with mock.patch.dict(BM.DERIVED_X, {"WR": TEST}):
            m = BM.Blend(_exp(["t_x"]))
            mem, _ = m.member_numbers({"a_flag": 1.0, "lvl": 9.5, "pid": "x"}, champ=(0.0, 0.0))
            self.assertAlmostEqual(mem["L2"], 9.5, places=5)
            mem, _ = m.member_numbers({"a_flag": 0.0, "lvl": 9.5, "t_x": 50.0, "pid": "x"}, champ=(0.0, 0.0))
            self.assertAlmostEqual(mem["L2"], 0.0, places=6)          # computed, never a stale stored value

    def test_derive_in_place(self):
        with mock.patch.dict(BM.DERIVED_X, {"WR": TEST}):
            rows = [{"a_flag": 1, "lvl": 2.0}, {"a_flag": None, "lvl": 2.0}]
            self.assertIs(BM.derive(rows, "WR"), rows)
            self.assertEqual([r["t_x"] for r in rows], [2.0, None])
            self.assertEqual(BM.derive([{"a": 1}], "QB"), [{"a": 1}])


class Live(unittest.TestCase):
    def test_missing_cols_asks_for_the_two_fields(self):
        with mock.patch.dict(BM.DERIVED_X, {"WR": TEST}):
            m = BM.Blend(_exp(["t_x", "c"]))
            self.assertEqual(BL.missing_cols(m, {"a_flag", "lvl", "c"}), [])
            self.assertEqual(BL.missing_cols(m, {"a_flag", "c", "t_x"}), ["lvl"])


N = 30
W = 13


def _rows(flag=None, lvl=5.0, qbd=0.0, derive=True):
    rows = [{"pid": f"p{i}", "sleeper_id": f"s{i}", "a_rep_qd": flag if not callable(flag) else flag(i),
             "om_xpts_cq": lvl + i * 0.1, "qb_good_delta": qbd, "q_swap": 0.0, "wind": 8.0} for i in range(N)]
    return BM.derive(rows, "WR") if derive else rows


def _guarded(inputs=None, columns=None):
    return type("M", (), {"pos": "WR", "exp": {"guards": {"inputs": {"cols": inputs or {}},
                                                       "columns": {"cols": columns or {}}}}})()


class GuardsUnreadReport(unittest.TestCase):
    """Review S1: a derived input whose event field is live-different (the week's report, the forecast wind) is
    missing wherever that field is; an unread report must not trip the guards, a broken derived input must."""
    PROF = {"qd_x": [0.3, 1.0, 0.0, 9.0, 0.0], "qbd_x": [0.0, 0.1, -0.5, 0.5, 0.0]}
    COLS = {"qd_x": [0.3, 1.0, 0.0, 9.0, 0.3, 1.0, 0.0]}

    def test_event_fields_are_live_different(self):
        """The rule reads the guard's own live-different list: the listing and the wind are on it today."""
        self.assertTrue(BL._live_different("a_rep_qd") and BL._live_different("wind"))
        self.assertFalse(BL._live_different("qd_x") or BL._live_different("w15_x"))

    def test_unread_report_passes(self):
        rows = _rows(flag=None)                                     # no team's report read
        self.assertTrue(all(r["qd_x"] is None for r in rows))
        ok, det = BL.input_guard(_guarded(self.PROF), rows, W)
        self.assertTrue(ok, det)
        ok, det = BL.column_guard(_guarded(columns=self.COLS), rows, W)
        self.assertTrue(ok, det)

    def test_read_report_passes(self):
        rows = _rows(flag=lambda i: 1.0 if i % 10 == 0 else 0.0)
        self.assertTrue(BL.input_guard(_guarded(self.PROF), rows, W)[0])
        self.assertTrue(BL.column_guard(_guarded(columns=self.COLS), rows, W)[0])

    def test_broken_derived_input_still_trips(self):
        """The report is read but the derived input is missing (never derived, or broken): a fault."""
        rows = _rows(flag=0.0, derive=False)
        ok, det = BL.input_guard(_guarded(self.PROF), rows, W)
        self.assertFalse(ok)
        self.assertIn("qd_x", [c for c, *_ in det["null_jumps"]])
        ok, det = BL.column_guard(_guarded(columns=self.COLS), rows, W)
        self.assertFalse(ok)
        self.assertEqual(det["tripped"][0][0], "qd_x")

    def test_other_event_fields_are_read_on_every_row(self):
        """qbd_x's event (the expected QB's quality change) is not live-different: missing is a fault."""
        rows = _rows(flag=0.0, qbd=None)
        ok, det = BL.input_guard(_guarded(self.PROF), rows, W)
        self.assertFalse(ok)
        self.assertEqual([c for c, *_ in det["null_jumps"]], ["qbd_x"])


def _rb_rows(flag=None, wind=8.0, qbd=0.0, derive=True):
    rows = [{"pid": f"p{i}", "sleeper_id": f"s{i}", "a_rep_qd": flag, "om_xcar_cq": 8.0 + i * 0.1,
             "om_xtgt_cq": 2.0 + i * 0.01, "qb_good_delta": qbd, "q_swap": 0.0, "wind": wind, "implied": 22.0}
            for i in range(N)]
    return BM.derive(rows, "RB") if derive else rows


class GuardsRB(unittest.TestCase):
    """The same guard rule at RB (blend RB round): the listing's and the wind's forms are read only where the report
    or the forecast is known; the QB change's are read on every row."""
    PROF = {"rqdc_x": [0.3, 1.0, 0.0, 9.0, 0.0], "rw15i_x": [0.5, 1.0, 0.0, 25.0, 0.0],
            "rqbdc_x": [0.0, 0.1, -2.0, 2.0, 0.0]}

    def _m(self):
        return type("M", (), {"pos": "RB", "exp": {"guards": {"inputs": {"cols": self.PROF}, "columns": {"cols": {}}}}})()

    def test_unread_report_and_forecast_pass(self):
        rows = _rb_rows(flag=None, wind=None)
        self.assertTrue(all(r["rqdc_x"] is None and r["rw15i_x"] is None for r in rows))
        ok, det = BL.input_guard(self._m(), rows, W)
        self.assertTrue(ok, det)

    def test_broken_rb_input_trips(self):
        rows = _rb_rows(flag=0.0, derive=False)                 # the report read, never derived
        ok, det = BL.input_guard(self._m(), rows, W)
        self.assertFalse(ok)
        self.assertIn("rqdc_x", [c for c, *_ in det["null_jumps"]])

    def test_qb_change_read_on_every_row(self):
        rows = _rb_rows(flag=0.0, qbd=None)
        ok, det = BL.input_guard(self._m(), rows, W)
        self.assertFalse(ok)
        self.assertEqual([c for c, *_ in det["null_jumps"]], ["rqbdc_x"])


def _ev_rows(pos, share, n=120, seed=0):
    """One synthetic week of a position: a `share` of its rows carry every registered event (a threshold flag above
    its threshold, any other flag 1), the rest none; levels vary by row. Fields only from blend_model.DERIVED_X."""
    specs = BM.DERIVED_X[pos].values()
    k = round(share * n)
    rows = []
    for i in range(n):
        ev = (i * 7 + seed) % n < k
        r = {"pid": f"p{i}", "sleeper_id": f"s{i}"}
        for fa, fb, thr in specs:
            r[fa] = (thr + 5.0 if ev else thr - 7.0) if thr is not None else (1.0 if ev else 0.0)
            r[fb] = 2.0 + ((i * 13 + seed) % 17)
        rows.append(r)
    return BM.derive(rows, pos)


def _q(v, q):
    v = sorted(v)
    return v[min(len(v) - 1, max(0, round(q * (len(v) - 1))))]


def _profiles(pos, weeks):
    """(input profile, column profile) of the derived inputs and their fields over synthetic weeks, as
    train_blend.input_profile and column_profile build them (standard library)."""
    der = BM.DERIVED_X[pos]
    fields = {f for spec in der.values() for f in spec[:2]}
    allr = [r for wk in weeks for r in wk]
    inp, col = {}, {}
    for c in fields | set(der):
        v = [r[c] for r in allr if r.get(c) is not None]
        means = [sum(r[c] for r in wk) / len(wk) for wk in weeks]
        mu = sum(means) / len(means)
        sdm = (sum((m - mu) ** 2 for m in means) / (len(means) - 1)) ** 0.5
        inp[c] = [mu, sdm, _q(v, 0.005), _q(v, 0.995), 0.0]
        if c in der:
            mabs = sum(sum(abs(r[c]) for r in wk) / len(wk) for wk in weeks) / len(weeks)
            sdw = sum((sum((r[c] - m) ** 2 for r in wk) / len(wk)) ** 0.5 for wk, m in zip(weeks, means)) / len(weeks)
            col[c] = [mu, sdm, _q(v, 0.005), _q(v, 0.995), mabs, sdw, 0.0]
    return inp, col


class GuardsEventColumns(unittest.TestCase):
    """Review S2 (blend RB round): a derived input is 0 on every row without its event, so its whole-week mean |x| and
    spread follow the week's event count. Made influential, every registered one must pass a calm week (no event) and
    an event-heavy week, judged on its event rows against the bound from its fields' ranges; a broken one (far
    outside on its event rows, or missing) must still trip."""
    TRAIN = (0.02, 0.05, 0.08, 0.03, 0.06, 0.10, 0.04, 0.05)        # the guard weeks' event shares

    def _model(self, pos, c, train=TRAIN):
        inp, col = _profiles(pos, [_ev_rows(pos, sh, seed=j) for j, sh in enumerate(train)])
        return type("M", (), {"pos": pos, "exp": {"guards": {"inputs": {"cols": inp},
                                                            "columns": {"cols": {c: col[c]}}}}})()

    def _each(self):
        for pos, der in BM.DERIVED_X.items():
            for c in der:
                yield pos, c

    def test_registry_is_covered(self):
        self.assertEqual({p for p, _ in self._each()}, {"RB", "WR", "TE"})

    def test_calm_and_event_heavy_weeks_pass(self):
        for pos, c in self._each():
            if BM.DERIVED_X[pos][c][0] in BM.DERIVED_QUANTITY:
                continue                                        # dense by design: its own test below
            m = self._model(pos, c)
            for share in (0.0, 0.3):
                with self.subTest(pos=pos, col=c, share=share):
                    ok, det = BL.column_guard(m, _ev_rows(pos, share, seed=99), W)
                    self.assertTrue(ok, det)
            ok, det = BL.column_guard(m, _ev_rows(pos, 0.3, seed=99), W)
            self.assertEqual(det["checked"], 1)                    # judged on its event rows, not skipped

    def test_far_outside_on_event_rows_trips(self):
        for pos, c in self._each():
            m = self._model(pos, c)
            rows = _ev_rows(pos, 0.3, seed=99)
            for r in rows:
                r[c] = r[c] * 10 if r[c] else r[c]
            with self.subTest(pos=pos, col=c):
                ok, det = BL.column_guard(m, rows, W)
                self.assertFalse(ok)
                self.assertIn("event rows", det["tripped"][0][1])

    def test_missing_column_trips(self):
        for pos, c in self._each():
            rows = _ev_rows(pos, 0.05, seed=99)
            for r in rows:
                r[c] = None
            with self.subTest(pos=pos, col=c):
                self.assertFalse(BL.column_guard(self._model(pos, c), rows, W)[0])

    def test_few_event_rows_not_judged(self):
        pos, c = "RB", "rw15i_x"
        rows = _ev_rows(pos, (BL.DERIVED_MIN_EVENTS - 1) / 120, seed=99)
        for r in rows:
            r[c] = r[c] * 10 if r[c] else r[c]
        ok, det = BL.column_guard(self._model(pos, c), rows, W)
        self.assertTrue(ok, det)
        self.assertEqual(det.get("events_unjudged"), [c])

    def test_dense_week_reads_the_whole_week_tests_too(self):
        """A week where most values are non-zero is not event-shaped (the QB-quality change): its scale is judged."""
        pos, c = "WR", "qbd_x"
        m = self._model(pos, c, train=(0.55, 0.6, 0.7, 0.65, 0.75, 0.6, 0.5, 0.65))
        rows = _ev_rows(pos, 0.6, seed=99)
        self.assertTrue(BL.column_guard(m, rows, W)[0])
        cut = [dict(r, **{c: r[c] * 0.05}) for r in rows]          # inside the bound, but the scale is wrong
        ok, det = BL.column_guard(m, cut, W)
        self.assertFalse(ok, det)
        self.assertIn("mean |x|", det["tripped"][0][1])

    def test_a_quantity_column_collapsed_to_zero_trips(self):
        """Review R1: the QB-quality change is non-zero on most rows; stuck at 0 it is broken, not a calm week."""
        dense = (0.55, 0.6, 0.7, 0.65, 0.75, 0.6, 0.5, 0.65)
        seen = 0
        for pos, c in self._each():
            if BM.DERIVED_X[pos][c][0] not in BM.DERIVED_QUANTITY:
                continue
            seen += 1
            m = self._model(pos, c, train=dense)
            with self.subTest(pos=pos, col=c):
                self.assertTrue(BL.column_guard(m, _ev_rows(pos, 0.6, seed=99), W)[0])
                ok, det = BL.column_guard(m, _ev_rows(pos, 0.0, seed=99), W)
                self.assertFalse(ok, det)
                self.assertIn("mean |x|", det["tripped"][0][1])
        self.assertGreaterEqual(seen, 3)                            # RB carries and targets, WR

    def test_old_profile_without_field_ranges_uses_the_column_range(self):
        pos, c = "WR", "qd_x"
        m = self._model(pos, c)
        m.exp["guards"]["inputs"] = {}
        self.assertTrue(BL.column_guard(m, _ev_rows(pos, 0.3, seed=99), W)[0])
        rows = _ev_rows(pos, 0.3, seed=99)
        for r in rows:
            r[c] = r[c] * 10 if r[c] else r[c]
        self.assertFalse(BL.column_guard(m, rows, W)[0])


class NeutralGame(unittest.TestCase):
    """Review S2: a neutral game (the later weeks) carries no event of this week's: its derived inputs are missing
    (the training fill, an average game); this week's and next week's rows keep theirs."""

    def test_derived_value_on_a_neutral_row(self):
        r = {"a_rep_qd": 1.0, "om_xpts_cq": 9.5, "wind": 20.0, "qb_good_delta": 0.2, "q_swap": 1.0, "om_yrs": 7.0,
             "rain_mm": 2.0, "om_xtgt_cq": 6.0}
        for n in BM.DERIVED_X["WR"]:
            self.assertIsNotNone(BM.derived_value(r, "WR", n), n)
            if n in BM.DERIVED_STEADY:        # not this week's event: a later week keeps it (class Veteran)
                continue
            self.assertIsNone(BM.derived_value(dict(r, **{BM.NEUTRAL_GAME: True}), "WR", n), n)

    def test_fs_live_neutral_marks_the_row(self):
        import features_store as FS
        import fs_live as L
        row = {"pos": "WR", "home": 1, "opp": "BBB", "game_id": "g", "a_rep_qd": 1.0, "om_xpts_cq": 9.5,
               "wind": 20.0, "q_swap": 1.0, "qb_good_delta": 0.2, "om_yrs": 7.0, "rain_mm": 2.0, "om_xtgt_cq": 6.0}
        n = L.neutral(row, {}, reg=FS.Registry())
        self.assertIs(n[BM.NEUTRAL_GAME], True)
        self.assertNotIn(BM.NEUTRAL_GAME, row)                       # the joined row itself is untouched
        self.assertEqual((n["a_rep_qd"], n["wind"]), (1.0, 20.0))    # the flat columns are kept (decision 8)
        for nm in BM.DERIVED_X["WR"]:
            self.assertEqual(BM.derived_value(n, "WR", nm) is None, nm not in BM.DERIVED_STEADY, nm)
            self.assertIsNotNone(BM.derived_value(row, "WR", nm))

    def test_scorer_takes_the_fill_on_a_neutral_row(self):
        with mock.patch.dict(BM.DERIVED_X, {"WR": TEST}):
            m = BM.Blend(_exp(["t_x"]))
            r = {"a_flag": 1.0, "lvl": 9.5, "pid": "x"}
            self.assertAlmostEqual(m.member_numbers(r, champ=(0.0, 0.0))[0]["L2"], 9.5, places=5)
            mem, _ = m.member_numbers(dict(r, **{BM.NEUTRAL_GAME: True}), champ=(0.0, 0.0))
            self.assertAlmostEqual(mem["L2"], 0.0, places=6)          # the fill (0.0 here), not this week's 9.5


def _scoring_export():
    """A WR export whose L2 reads qd_x and whose input profile holds it (as the shipped exports' do)."""
    spec = {"kind": "mean", "members": ["champ", "L2"], "series": "E4", "shift": 0.0}
    return {"pos": "WR", "recipes": {"this_week": spec, "later": spec},
            "members": {"champ": {"kind": "champion"},
                        "L2": {"kind": "linear", "b": 4.0, "clip": 6.0, "calib": None,
                               "cols": [["qd_x", 0.0, 0.0, 1.0, 1.0]]}},
            "guards": {"inputs": {"cols": {"qd_x": [0.3, 1.0, 0.0, 9.0, 0.0]}}}}


class ScoreDerives(unittest.TestCase):
    """Review S3: _score derives every kind's rows before the guards read them. Without it, every live week the
    input guard sees the derived inputs 100% missing and drops the position to own_model."""

    def test_score_derives_before_the_guard(self):
        m = BM.Blend(_scoring_export())
        this = _rows(flag=lambda i: 1.0 if i % 10 == 0 else 0.0, derive=False)
        rows = {"this": {"WR": this}}
        models, rep = {"WR": m}, BL.Report()
        champs = {"this": {r["sleeper_id"]: (6.0, 6.5) for r in this}}
        out = BL._score(rows, models, None, champs, None, ("this",), rep, W, positions=("WR",))
        self.assertIn("WR", models, rep.page)                                 # the guard passed
        self.assertEqual(rep.page, [])
        for r in rows["this"]["WR"]:                                          # the rows carry the computed values
            self.assertEqual(r["qd_x"], BM.derived_value(r, "WR", "qd_x"))
        self.assertTrue(any(r["qd_x"] for r in rows["this"]["WR"]))
        self.assertEqual(len(out["this"]), N)

    def test_neutral_kind_scores_the_fill(self):
        m = BM.Blend(_scoring_export())
        this = _rows(flag=1.0, derive=False)
        neut = [dict(r, **{BM.NEUTRAL_GAME: True}) for r in _rows(flag=1.0, derive=False)]
        rows = {"this": {"WR": this}, "neutral": {"WR": neut}}
        champs = {"this": {r["sleeper_id"]: (6.0, 6.5) for r in this}, "neutral": {}}
        with mock.patch.object(BM.Blend, "member_numbers", autospec=True,
                               side_effect=lambda self, row, champ=None, state=True: (
                                   {"champ": 6.0, "L2": BM.score_linear(self.members["L2"], {
                                       "qd_x": BM.derived_value(row, "WR", "qd_x")})}, 6.5)):
            out = BL._score(rows, {"WR": m}, None, champs, None, ("this", "neutral"), BL.Report(), W,
                            positions=("WR",))
        for r in neut:
            self.assertIsNone(r["qd_x"])
            self.assertAlmostEqual(out["neutral"][r["sleeper_id"]]["mean"], (6.0 + 4.0) / 2 + 0.5)   # fill: L2 = b
        self.assertAlmostEqual(out["this"]["s0"]["m"]["L2"], 4.0 + 5.0)                    # this week's: b + 1 x 5.0


class DevBase(unittest.TestCase):
    def test_research_base_is_pinned_to_the_store_commit(self):
        """Review N11: the round's research base (PR 64's walk-forward files) is read from blend-train 77de5da,
        never from the bt worktree, which now holds the new store."""
        src = (ROOT / "scripts" / "dev" / "blendfix2" / "common2.py").read_text()
        self.assertNotIn("worktrees/bt", src)
        self.assertIn('BASE_COMMIT = "77de5da"', src)
        self.assertIn('f"{commit}:wf/{pos}.json.gz"', src)


def _te(pos="TE"):
    spec = {"kind": "mean", "members": ["champ", "L2"], "series": "E6", "shift": 0.0}
    return BM.Blend({"pos": pos, "members": {}, "recipes": {"this_week": spec, "later": spec}})


class QBLean(unittest.TestCase):
    """The QB-change lean (TE, and WR from the wrqb round, reports/research_wr_qb_lean.md): this week's row of a team
    whose expected QB changed takes the line lean's full weight. RB has none."""

    def test_registered(self):
        self.assertEqual((BM.QB_LEAN_POS, BM.QB_LEAN_W, BM.QB_LEAN_DELTA), (("TE", "WR"), 0.5, 0.08))
        self.assertEqual(BL.QB_LEAN_KINDS, ("this",))
        for c in BM.QB_LEAN_COLS:
            self.assertIn(c, BL.ROW_KEEP)       # a fast build re-leans from the private copy

    def test_qb_change(self):
        for r, want in (({"qb_good_delta": 0.08}, True), ({"qb_good_delta": -0.09}, True),
                        ({"qb_good_delta": 0.079}, False), ({"q_swap": 1}, True), ({"q_swap": 0}, False),
                        ({"om_newqb": 1.0}, True), ({}, False), (None, False),
                        ({"qb_good_delta": None, "q_swap": None, "om_newqb": float("nan")}, False)):
            self.assertEqual(BM.qb_change(r), want, r)

    def test_weight(self):
        q = {"q_swap": 1}
        self.assertEqual(BM.lean_weight_for(22.0, "TE", q), 0.5)
        self.assertEqual(BM.lean_weight_for(None, "TE", q), 0.5)
        self.assertEqual(BM.lean_weight_for(22.0, "TE", {"q_swap": 0}), 0.0)
        self.assertEqual(BM.lean_weight_for(22.0, "TE", None), 0.0)            # next week / neutral: line only
        self.assertEqual(BM.lean_weight_for(22.0, "WR", q), 0.5)               # WR: the wrqb round's lean
        self.assertEqual(BM.lean_weight_for(22.0, "WR", {"qb_good_delta": -0.15}), 0.5)
        self.assertEqual(BM.lean_weight_for(22.0, "WR", {"q_swap": 0}), 0.0)
        self.assertEqual(BM.lean_weight_for(22.0, "WR", None), 0.0)            # next week: the line lean only
        self.assertEqual(BM.lean_weight_for(29.5, "WR", q), 0.5)               # max(line lean, QB lean)
        self.assertEqual(BM.lean_weight_for(22.0, "RB", q), 0.0)               # RB prices it in its members
        self.assertEqual(BM.lean_weight_for(29.5, "TE", {}), BM.lean_weight(29.5, "TE"))

    def test_recipe_and_finish(self):
        m = _te()
        mem = {"champ": 10.0, "L2": 6.0}
        o = m.from_members(mem, 11.0, {}, implied=22.0, qb_row={"q_swap": 1})
        self.assertEqual(o["lean"], 0.5)
        self.assertAlmostEqual(o["median"], 9.0)                  # (10 + 6) / 2 = 8, half way to 10
        self.assertAlmostEqual(o["median_raw"], 8.0)
        x = {"implied": 22.0, "q_swap": 1.0}
        self.assertEqual(BL.finish(m, mem, 11.0, x, "this")["lean"], 0.5)
        self.assertEqual(BL.finish(m, mem, 11.0, x, "next")["lean"], 0.0)
        wr = BL.finish(_te("WR"), mem, 11.0, x, "this")
        self.assertEqual(wr["lean"], 0.5)
        self.assertAlmostEqual(wr["median"], 9.0)                 # the same served form as TE
        self.assertAlmostEqual(wr["median_raw"], 8.0)             # the output guard's basis is unleaned
        self.assertEqual(BL.finish(_te("WR"), mem, 11.0, x, "next")["lean"], 0.0)
        self.assertEqual(BL.finish(_te("WR"), mem, 11.0, {"implied": 22.0, "q_swap": 0.0}, "this")["lean"], 0.0)
        self.assertEqual(BL.finish(_te("RB"), mem, 11.0, x, "this")["lean"], 0.0)

    def test_wr_fast_equals_full(self):
        """A fast build re-finishes from the private copy's kept fields (ROW_KEEP): a WR QB-change row leans the same
        way on both paths."""
        m = _te("WR")
        row = {"implied": 22.0, "qb_good_delta": -0.12, "q_swap": 0, "om_newqb": 0.0, "om_lead": None, "om_g": 9}
        x = {c: row.get(c) for c in BL.ROW_KEEP}
        mem = {"champ": 12.0, "L2": 8.0}
        full = m.from_members(mem, 12.5, row, "this_week", implied=row["implied"], qb_row=row)
        fast = BL.finish(m, mem, 12.5, x, "this")
        self.assertEqual(full["lean"], 0.5)
        self.assertAlmostEqual(fast["median"], full["median"])
        self.assertAlmostEqual(fast["mean"], full["mean"])
        self.assertAlmostEqual(fast["median"], 11.0)               # (12 + 8) / 2 = 10, half way to 12


EXPECTED = {"WR": {"qd_x": ("a_rep_qd", "om_xpts_cq", None), "qbd_x": ("qb_good_delta", "om_xpts_cq", None),
                   "qsw_x": ("q_swap", "om_xpts_cq", None), "w15_x": ("wind", "om_xpts_cq", 15.0),
                   "vet_x": ("om_yrs", "om_xpts_cq", 6.0),
                   # rain 1+ mm x expected targets and x level (owner, 19 Dec 2026; reports/rain_switch_build.md)
                   "rn1t_x": ("rain_mm", "om_xtgt_cq", 1.0), "rn1_x": ("rain_mm", "om_xpts_cq", 1.0)},
            "TE": {"qd_x": ("a_rep_qd", "om_xpts_q", None), "w15_x": ("wind", "om_xpts_q", 15.0),
                   "rn1t_x": ("rain_mm", "om_xtgt_q", 1.0), "rn1_x": ("rain_mm", "om_xpts_q", 1.0)},
            "RB": {"rqdc_x": ("a_rep_qd", "om_xcar_cq", None), "rqdt_x": ("a_rep_qd", "om_xtgt_cq", None),
                   "rqbdc_x": ("qb_good_delta", "om_xcar_cq", None), "rqbdt_x": ("qb_good_delta", "om_xtgt_cq", None),
                   "rqswt_x": ("q_swap", "om_xtgt_cq", None), "rw15i_x": ("wind", "implied", 15.0)}}
PENALTY = {"WR": {"qd_x": 0.01, "vet_x": 0.01, "p_fantasy_points_ppr_ps": 0.01, "p_fantasy_points_ppr_c": 0.01,
                  "p_ep_rec_eff_c": 0.01, "p_ep_tgt_share_c": 0.01, "p_ep_tgt_share_ps": 0.01, "om_pick": 0.01,
                  "rn1t_x": 0.01, "rn1_x": 0.01},
           "TE": {"qd_x": 0.01, "w15_x": 0.01, "rn1t_x": 0.01, "rn1_x": 0.01}, "RB": {"rw15i_x": 0.01}}


class Veteran(unittest.TestCase):
    """WR's veteran input (reports/wr_fix.md): six or more seasons in the league x his level. Not an event."""

    def test_value(self):
        row = {"om_yrs": 6.0, "om_xpts_cq": 9.5}
        self.assertAlmostEqual(BM.derived_value(row, "WR", "vet_x"), 9.5, places=5)
        self.assertEqual(BM.derived_value(dict(row, om_yrs=5.0), "WR", "vet_x"), 0.0)
        self.assertIsNone(BM.derived_value({"om_xpts_cq": 9.5}, "WR", "vet_x"))
        self.assertEqual((BM.VET_X, BM.VET_YEARS), ("vet_x", 6.0))

    def test_a_neutral_later_week_keeps_it(self):
        row = {"om_yrs": 8.0, "om_xpts_cq": 7.0, BM.NEUTRAL_GAME: True}
        self.assertAlmostEqual(BM.derived_value(row, "WR", "vet_x"), 7.0, places=5)
        self.assertEqual(BM.DERIVED_STEADY, frozenset({"vet_x"}))
        self.assertIsNone(BM.derived_value(dict(row, a_rep_qd=1.0), "WR", "qd_x"))     # an event still doesn't

    def test_it_is_not_an_event_and_is_wr_only(self):
        self.assertNotIn("vet_x", BM.event_inputs("WR"))
        self.assertIn("om_yrs", BM.DERIVED_QUANTITY)
        self.assertIn("vet_x", BM.INPUT_EXTRA["WR"])
        self.assertNotIn("vet_x", BM.DERIVED_X["TE"])
        self.assertNotIn("vet_x", BM.DERIVED_X["RB"])
        self.assertEqual(BM.L2_PENALTY["WR"]["vet_x"], 0.01)


class PenaltyDesign(unittest.TestCase):
    """gap-wr round (reports/research_mcconkey_douglas.md, "Full check"): L2's penalty multipliers are part of the
    input design. A walk-forward file or an export fitted with other multipliers is refused, never used silently."""

    def _st(self, pos, file_tag, week_tags):
        return {"inputs": file_tag, "weeks": {f"2026|{w}": {"inputs": t} for w, t in week_tags.items()}}

    def test_untagged_files_read_as_the_penalties_before_the_tag(self):
        self.assertEqual(BM.L2_PENALTY_UNTAGGED, {"WR": {"qd_x": 0.01}, "TE": {"qd_x": 0.01, "w15_x": 0.01},
                                                  "RB": {"rw15i_x": 0.01}})

    def test_the_tag_carries_the_penalty(self):
        for pos in ("WR", "TE", "RB"):
            tag = BM.input_tag(pos)
            want = {"extra": list(BM.INPUT_EXTRA[pos]), "l2_penalty": BM.l2_penalty_of(pos),
                    "fields": BM.champion_fields()}
            if BM.rank_extra(pos):                          # WR's rank member reads om_ret (RANK_RET_POS, on)
                want["rank_extra"] = list(BM.rank_extra(pos))
            self.assertEqual(tag, want)
            self.assertIsNone(BM.wf_input_problem(self._st(pos, tag, {11: tag, 12: tag}), pos))

    def test_a_wr_file_fitted_before_the_long_view_penalty_is_refused(self):
        old = {"extra": list(BM.INPUT_EXTRA["WR"])}          # what blendfix2's rebuild and extend wrote
        why = BM.wf_input_problem(self._st("WR", old, {11: old}), "WR")
        self.assertIn("L2 penalties", why or "")
        new = BM.input_tag("WR")
        why = BM.wf_input_problem(self._st("WR", new, {11: new, 12: old}), "WR")      # older code extended it
        self.assertIn("2026|12", why or "")
        other = dict(new, l2_penalty={"qd_x": 0.01, "om_pick": 1.0})
        self.assertIn("2026|12", BM.wf_input_problem(self._st("WR", new, {11: new, 12: other}), "WR") or "")
        self.assertIn("L2 penalties", BM.wf_input_problem(self._st("WR", other, {11: new}), "WR") or "")

    def test_te_and_rb_files_tagged_before_the_penalty_tag_still_load(self):
        """RB's penalties did not change: an untagged file reads as L2_PENALTY_UNTAGGED, which equals its own. TE's
        did on 19 Dec 2026 (the rain inputs, reports/rain_switch_build.md): an untagged TE file is now refused."""
        old = {"extra": list(BM.INPUT_EXTRA["RB"]), "fields": BM.champion_fields()}
        self.assertIsNone(BM.wf_input_problem(self._st("RB", old, {11: old, 12: BM.input_tag("RB")}), "RB"))
        old = {"extra": list(BM.INPUT_EXTRA["TE"]), "fields": BM.champion_fields()}
        self.assertIn("L2 penalties", BM.wf_input_problem(self._st("TE", old, {11: old, 12: BM.input_tag("TE")}), "TE"))

    def test_a_file_fitted_on_another_champion_is_refused(self):
        """The matrix's om_* columns and the champion's walk-forward numbers are made under own_model.FIELDS_VERSION
        (league points history, reports/league_points_build.md): a file or week fitted under another is refused."""
        self.assertEqual(BM.FIELDS_UNTAGGED, 13)
        import own_model as OM
        self.assertEqual(BM.champion_fields(), OM.FIELDS_VERSION)
        for pos in ("WR", "TE", "RB"):
            new = BM.input_tag(pos)
            untagged = {k: v for k, v in new.items() if k != "fields"}     # written before the field was recorded
            self.assertIn("fields version", BM.wf_input_problem(self._st(pos, untagged, {11: new}), pos) or "")
            why = BM.wf_input_problem(self._st(pos, new, {11: new, 12: untagged}), pos)   # older code extended it
            self.assertIn("2026|12", why or "")
            with mock.patch.object(OM, "FIELDS_VERSION", OM.FIELDS_VERSION + 1):
                self.assertIn("fields version", BM.wf_input_problem(self._st(pos, new, {11: new}), pos) or "")

    def test_an_export_fitted_with_other_penalties_is_refused(self):
        sys.path.insert(0, str(ROOT / "scripts" / "dev"))
        import train_weekly as TW
        ok = {"fit": {"params": {"lam": 3000, "penalty": BM.l2_penalty_of("WR")}}}
        self.assertIsNone(BM.export_penalty_problem("WR", ok))
        old = {"fit": {"params": {"lam": 3000, "penalty": {"qd_x": 0.01}}}}
        self.assertIn("penalties", BM.export_penalty_problem("WR", old) or "")
        self.assertIn("penalties", BM.export_penalty_problem("TE", {"fit": {"params": {"lam": 1}}}) or "")
        import json
        import tempfile
        d = Path(tempfile.mkdtemp())
        (d / "L2.json").write_text(json.dumps(old))
        with self.assertRaises(SystemExit):
            TW.check_export_penalty("WR", d)
        (d / "L2.json").write_text(json.dumps(ok))
        TW.check_export_penalty("WR", d)

    @needs_assets("data/models/blend_RB", "data/models/blend_TE", "data/models/blend_WR")
    def test_the_shipped_exports_were_fitted_with_the_current_penalties(self):
        import json
        for pos in ("WR", "TE", "RB"):
            l2 = json.loads((BM.MODELS / f"blend_{pos}" / "L2.json").read_text())
            self.assertIsNone(BM.export_penalty_problem(pos, l2), pos)

    def test_fit_l2_applies_the_long_view_penalty(self):
        try:
            import numpy as np
            import train_blend as TB
        except ImportError:
            self.skipTest("numpy")
        cols = ["a", "p_fantasy_points_ppr_c", "om_pick", "qd_x", "b"]
        M = type("M", (), {"pos": "WR", "cols": cols})()
        P = type("P", (), {"keep": np.arange(len(cols))})()
        self.assertEqual(list(TB.l2_penalty(M, P, 100.0, "WR")), [100.0, 1.0, 1.0, 1.0, 100.0])
        self.assertEqual(TB.l2_penalty(M, P, 100.0, "QB"), 100.0)

    def test_fit_l2_records_the_penalty_in_its_params(self):
        """Review nit (train_blend.fit_l2): the export's L2 records the multipliers it was fitted with, which
        export_penalty_problem reads; without them every new WR export would be refused."""
        try:
            import numpy as np
            import train_blend as TB
            import variants as VS
        except ImportError:
            self.skipTest("numpy")
        cols = ["a", "qd_x", "om_pick"]
        M = SimpleNamespace(pos="WR", cols=cols, n=4, before=lambda s, w: np.ones(4, bool))
        P = SimpleNamespace(keep=np.ones(3, bool), fill=np.zeros(3), mu=np.zeros(3), sd=np.ones(3))
        prep = SimpleNamespace(prep=lambda *a: (P, np.zeros((4, 3)), None, np.zeros(4), np.ones(4)))
        for pos, has in (("WR", True), ("QB", False)):
            I = SimpleNamespace(M=M, pos=pos)
            with mock.patch.object(TB, "choose", lambda *a: '{"lam": 3.0}'), \
                    mock.patch.dict(VS.VARIANTS, {"L2": prep}), \
                    mock.patch.object(TB.E, "ridge", lambda *a: None), \
                    mock.patch.object(TB.E, "lad", lambda *a, **k: [(0.5, np.zeros(3))]):
                params = TB.fit_l2(I, 2026, 13)["fit"]["params"]
            self.assertEqual(params["lam"], 3.0)
            if has:
                self.assertEqual(params["penalty"], BM.l2_penalty_of("WR"))
                self.assertIsNone(BM.export_penalty_problem("WR", {"fit": {"params": params}}))
            else:
                self.assertNotIn("penalty", params)


_SWITCH_OFF = []


def setUpModule():
    """These tests pin today's mechanics with blend_model.DERIVED_R1 off; its ON state (owner, 23 Dec 2026) is tested in tests/test_redo_r1.py."""
    from unittest import mock as _m
    p = _m.patch("blend_model.DERIVED_R1", False)
    p.start()
    _SWITCH_OFF.append(p)


def tearDownModule():
    while _SWITCH_OFF:
        _SWITCH_OFF.pop().stop()


if __name__ == "__main__":
    unittest.main()
