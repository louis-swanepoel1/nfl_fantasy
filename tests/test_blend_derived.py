"""The blend's derived inputs (blendfix2 round, reports/blendfix2_round.md): an event's flag times the player's
level (blend_model.DERIVED_X), computed by the training matrix from its own store columns and by the scorer from the
row's two fields, with the same float32 rounding. Standard library (the numpy parity check skips without numpy)."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "scripts" / "dev"), str(ROOT / "scripts" / "dev" / "bakeoff")]

import blend_live as BL  # noqa: E402
import blend_model as BM  # noqa: E402

TEST = {"t_x": ("a_flag", "lvl", None), "t_w": ("wind", "lvl", 15.0)}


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
        try:
            import train_blend as TB
        except ImportError:
            self.skipTest("numpy")
        self.assertEqual(TB.L2_PENALTY, PENALTY)
        for pos, d in TB.L2_PENALTY.items():
            self.assertTrue(set(d) <= set(BM.DERIVED_X[pos]))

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


class NeutralGame(unittest.TestCase):
    """Review S2: a neutral game (the later weeks) carries no event of this week's: its derived inputs are missing
    (the training fill, an average game); this week's and next week's rows keep theirs."""

    def test_derived_value_on_a_neutral_row(self):
        r = {"a_rep_qd": 1.0, "om_xpts_cq": 9.5, "wind": 20.0, "qb_good_delta": 0.2, "q_swap": 1.0}
        for n in BM.DERIVED_X["WR"]:
            self.assertIsNotNone(BM.derived_value(r, "WR", n), n)
            self.assertIsNone(BM.derived_value(dict(r, **{BM.NEUTRAL_GAME: True}), "WR", n), n)

    def test_fs_live_neutral_marks_the_row(self):
        import features_store as FS
        import fs_live as L
        row = {"pos": "WR", "home": 1, "opp": "BBB", "game_id": "g", "a_rep_qd": 1.0, "om_xpts_cq": 9.5,
               "wind": 20.0, "q_swap": 1.0, "qb_good_delta": 0.2}
        n = L.neutral(row, {}, reg=FS.Registry())
        self.assertIs(n[BM.NEUTRAL_GAME], True)
        self.assertNotIn(BM.NEUTRAL_GAME, row)                       # the joined row itself is untouched
        self.assertEqual((n["a_rep_qd"], n["wind"]), (1.0, 20.0))    # the flat columns are kept (decision 8)
        for nm in BM.DERIVED_X["WR"]:
            self.assertIsNone(BM.derived_value(n, "WR", nm))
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
    """TE's QB-change lean: this week's row of a team whose expected QB changed takes the line lean's full weight."""

    def test_registered(self):
        self.assertEqual((BM.QB_LEAN_POS, BM.QB_LEAN_W, BM.QB_LEAN_DELTA), (("TE",), 0.5, 0.08))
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
        self.assertEqual(BM.lean_weight_for(22.0, "WR", q), 0.0)               # WR prices it in its members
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
        self.assertEqual(BL.finish(_te("WR"), mem, 11.0, x, "this")["lean"], 0.0)


EXPECTED = {"WR": {"qd_x": ("a_rep_qd", "om_xpts_cq", None), "qbd_x": ("qb_good_delta", "om_xpts_cq", None),
                   "qsw_x": ("q_swap", "om_xpts_cq", None), "w15_x": ("wind", "om_xpts_cq", 15.0)},
            "TE": {"qd_x": ("a_rep_qd", "om_xpts_q", None), "w15_x": ("wind", "om_xpts_q", 15.0)},
            "RB": {"rqdc_x": ("a_rep_qd", "om_xcar_cq", None), "rqdt_x": ("a_rep_qd", "om_xtgt_cq", None),
                   "rqbdc_x": ("qb_good_delta", "om_xcar_cq", None), "rqbdt_x": ("qb_good_delta", "om_xtgt_cq", None),
                   "rqswt_x": ("q_swap", "om_xtgt_cq", None), "rw15i_x": ("wind", "implied", 15.0)}}
PENALTY = {"WR": {"qd_x": 0.01}, "TE": {"qd_x": 0.01, "w15_x": 0.01}, "RB": {"rw15i_x": 0.01}}


if __name__ == "__main__":
    unittest.main()
