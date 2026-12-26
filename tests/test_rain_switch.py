"""The WR/TE rain input's switch-on plumbing (owner, 19 Dec 2026: "Build switch-on now"; reports/rain_switch_build.md):
the flag-only store column, next week's and the neutral game's rows without rain, the served-forecast log in the
ledger's signals, the archive fallback, and the version steps that make older stores and fast states refused.
Standard library."""
from __future__ import annotations

import importlib.util
import json
import pickle
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts")]

import blend_live as BL  # noqa: E402
import blend_model as BM  # noqa: E402
import build_board as BB  # noqa: E402
import game_wx as WX  # noqa: E402
import ledger as LG  # noqa: E402
import matrix as MX  # noqa: E402
import own_model as OM  # noqa: E402

ON = ("WR", "TE")


def load_with(switch):
    """blend_model loaded afresh from its source with RAIN_X_POS set to `switch` (never left in sys.modules)."""
    src = (ROOT / "scripts" / "blend_model.py").read_text()
    lines = [ln for ln in src.splitlines() if ln.startswith("RAIN_X_POS: tuple = ")]
    assert len(lines) == 1, lines
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "blend_model_rain_sw.py"
        p.write_text(src.replace(lines[0], f"RAIN_X_POS: tuple = {switch!r}"))
        spec = importlib.util.spec_from_file_location("blend_model_rain_sw", p)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    return mod


def game(gid="2026_15_AAA_BBB", roof="outdoors", day="2026-12-20", t="13:00", **kw):
    return {"game_id": gid, "season": "2026", "week": "15", "roof": roof, "gameday": day, "gametime": t,
            "home_team": "BBB", "away_team": "AAA", "stadium_id": "BUF00", **kw}


class Switch(unittest.TestCase):
    def test_on_at_wr_and_te_only(self):
        self.assertEqual(BM.RAIN_X_POS, ON)
        for p in ON:
            self.assertEqual(list(BM.DERIVED_X[p])[-2:], ["rn1t_x", "rn1_x"])
            self.assertEqual(BM.INPUT_EXTRA[p][-2:], ("rn1t_x", "rn1_x"))
            self.assertEqual(BM.L2_PENALTY[p]["rn1_x"], BM.RAIN_X_PENALTY)
            self.assertEqual(BM.input_tag(p)["extra"][-2:], ["rn1t_x", "rn1_x"])
        self.assertNotIn("rn1_x", BM.DERIVED_X.get("RB", {}))
        self.assertNotIn("rn1_x", BM.INPUT_EXTRA.get("RB", ()))
        self.assertEqual(BM.RAIN_LAYER_POS, ())          # the RB layer of the first report stays off

    def test_one_position_can_be_switched_off(self):
        m = load_with(("WR",))
        self.assertIn("rn1_x", m.DERIVED_X["WR"])
        self.assertNotIn("rn1_x", m.DERIVED_X["TE"])
        self.assertEqual(m.FLAG_ONLY, {"WR": ("rain_mm",)})
        off = load_with(())
        self.assertEqual(off.FLAG_ONLY, {})
        self.assertNotIn("rn1_x", off.INPUT_EXTRA["WR"])


class FlagOnly(unittest.TestCase):
    def test_the_flag_is_stored_only_where_the_switch_is_on(self):
        self.assertEqual(BM.FLAG_ONLY, {p: ("rain_mm",) for p in ON})
        self.assertNotIn("RB", BM.FLAG_ONLY)

    def test_no_member_or_export_column_is_the_raw_flag(self):
        for p in ("RB", "WR", "TE"):
            self.assertNotIn("rain_mm", BM.INPUT_EXTRA.get(p, ()))
            self.assertNotIn("rain_mm", BM.L2_PENALTY.get(p, {}))
            exp = ROOT / "data" / "models" / f"blend_{p}" / "export.json"
            if exp.exists():
                self.assertNotIn("rain_mm", json.loads(exp.read_text()).get("columns") or [])

    def test_the_store_lists_it_for_wr_and_te_never_rb(self):
        src = (ROOT / "scripts" / "fsg" / "champ.py").read_text()
        self.assertIn("BM.FLAG_ONLY.get(p, ())", src.split("STORED = ")[1].split("LEGACY")[0])
        try:
            import features_store as FS
            FS.discover()
            CH = sys.modules["fsg_champ"]
        except Exception as e:  # noqa: BLE001
            self.skipTest(f"feature store modules unavailable: {e}")
        for p in ON:
            self.assertIn("rain_mm", CH.STORED[p])
            self.assertNotIn("rain_mm", CH.NEEDS[p])        # never a champion (Base) input
        for p in ("RB", "QB", "K", "DEF"):
            self.assertNotIn("rain_mm", CH.STORED[p])

    def test_the_matrix_drops_it_after_the_derived_inputs(self):
        src = (ROOT / "scripts" / "dev" / "bakeoff" / "data.py").read_text()
        body = src.split("def build(pos, out=None):")[1]
        self.assertLess(body.index("add_derived(X, cols, pos)"), body.index("drop_flag_only(X, cols, pos)"))
        self.assertLess(body.index("drop_flag_only(X, cols, pos)"), body.index("L = np.column_stack"))
        self.assertIn('**({"flags": FL, "flag_names": np.array(flag_names)} if flag_names else {})', body)

    def test_history_rows_are_joined_to_the_games_rain(self):
        try:
            import features_store as FS
            FS.discover()
            CH = sys.modules["fsg_champ"]
        except Exception as e:  # noqa: BLE001
            self.skipTest(f"feature store modules unavailable: {e}")
        c = CH.Champion.__new__(CH.Champion)
        c._rain = {(2026, 3, "AAA"): 2.5, (2026, 3, "DOM"): 0.0}
        rows = [{"season": 2026, "week": 3, "team": "AAA", "pos": "WR", "rain_mm": None},
                {"season": 2026, "week": 3, "team": "AAA", "pos": "RB"},
                {"season": 2026, "week": 3, "team": "DOM", "pos": "TE"},
                {"season": 2026, "week": 4, "team": "AAA", "pos": "TE", "rain_mm": 9.0}]
        c.rain(rows)
        self.assertEqual(rows[0]["rain_mm"], 2.5)            # a cached null is replaced by the archive's value
        self.assertNotIn("rain_mm", rows[1])                 # RB: no rain column
        self.assertEqual(rows[2]["rain_mm"], 0.0)
        self.assertIsNone(rows[3]["rain_mm"])                # not held: missing, never a stale value

    def test_packed_rows_keep_it(self):
        self.assertIn("rain_mm", MX.PACK_KEYS)


class WalkForwardRows(unittest.TestCase):
    """The scorer makes a derived input from the row's own fields, so the training job's rows must carry the flag
    though the matrix's member columns do not (found in the full check: without it every rain input read the fill)."""

    def setUp(self):
        try:
            import numpy as np
            sys.path[:0] = [str(ROOT / "scripts" / "dev"), str(ROOT / "scripts" / "dev" / "bakeoff")]
            import data as D
            import train_blend as TB
        except Exception as e:  # noqa: BLE001  (the deploy gate has no numpy; the numpy job runs this)
            self.skipTest(f"numpy or the training modules unavailable: {e}")
        self.np, self.D, self.TB = np, D, TB

    def mat(self, pos, with_flags=True):
        np = self.np
        X = np.array([[8.0, 12.0, 3.0], [5.0, 7.0, 0.0], [6.0, 9.0, np.nan]], np.float32)
        lv, xt = BM._LV[pos], BM.RAIN_X_TARGETS[pos]
        wet = np.where(np.isnan(X[:, 2]), np.nan, (X[:, 2] >= 1.0).astype(np.float32))
        X = np.column_stack([X, wet * X[:, 0], wet * X[:, 1]]).astype(np.float32)     # as data.add_derived makes them
        X, cols, FL, names = self.D.drop_flag_only(X, [xt, lv, "rain_mm", "rn1t_x", "rn1_x"], pos)

        class M:
            pass
        m = M()
        m.X, m.cols, m.L, m.legacy = X, cols, np.zeros((3, 0)), []
        m.pid, m.season, m.week, m.team = ["a", "b", "c"], [2026] * 3, [5] * 3, ["AAA"] * 3
        if with_flags and names:
            m.flags, m.flag_names = FL, names

        class I:
            pass
        i = I()
        i.pos, i.M = pos, m
        return i

    def test_the_flag_leaves_the_member_columns_and_stays_beside_them(self):
        for p in ON:
            i = self.mat(p)
            self.assertNotIn("rain_mm", i.M.cols)
            self.assertEqual(i.M.cols[-2:], ["rn1t_x", "rn1_x"])
            self.assertEqual(i.M.flag_names, ["rain_mm"])
            self.assertEqual(i.M.flags.shape, (3, 1))
        X, cols, FL, names = self.D.drop_flag_only(self.np.zeros((2, 2), self.np.float32), ["a", "rain_mm"], "RB")
        self.assertEqual((cols, FL, names), (["a", "rain_mm"], None, []))      # RB: nothing is a flag-only column

    def test_the_rows_the_job_scores_carry_the_flag_and_the_scorer_reads_rain(self):
        keep = self.TB.BM.RANK_COLS
        try:
            self.TB.BM.RANK_COLS = dict(keep, WR=[], TE=[])
            for p in ON:
                rows = self.TB.hist_rows(self.mat(p), [0, 1, 2])
                self.assertEqual([r["rain_mm"] for r in rows], [3.0, 0.0, None])
                self.assertEqual([BM.derived_value(r, p, "rn1_x") for r in rows], [12.0, 0.0, None])
                self.assertEqual([BM.derived_value(r, p, "rn1t_x") for r in rows], [8.0, 0.0, None])
                with self.assertRaises(self.TB.WalkForwardGap):                # a matrix built before the flag: refused
                    self.TB.hist_rows(self.mat(p, with_flags=False), [0])
        finally:
            self.TB.BM.RANK_COLS = keep


class LaterWeeks(unittest.TestCase):
    def rows(self):
        return [{"pid": "a", "rain_mm": 3.0, "om_xtgt_cq": 8.0, "om_xpts_cq": 12.0, "om_xtgt_q": 8.0, "om_xpts_q": 12.0},
                {"pid": "b", "rain_mm": 0.0, "om_xtgt_cq": 5.0, "om_xpts_cq": 7.0, "om_xtgt_q": 5.0, "om_xpts_q": 7.0},
                {"pid": "c"}]

    def test_this_week_keeps_its_rain(self):
        for p in ON:
            r = BM.derive(BL.no_rain(self.rows(), "this"), p)
            self.assertEqual((r[0]["rain_mm"], r[0]["rn1t_x"], r[0]["rn1_x"]), (3.0, 8.0, 12.0))
            self.assertEqual((r[1]["rn1t_x"], r[1]["rn1_x"]), (0.0, 0.0))

    def test_next_week_and_the_neutral_game_carry_no_rain(self):
        self.assertEqual(BL.RAIN_KINDS, ("this",))
        for kind in ("next", "neutral"):
            for p in ON:
                r = BM.derive(BL.no_rain(self.rows(), kind), p)
                for x in r[:2]:
                    self.assertIsNone(x["rain_mm"], kind)
                    self.assertIsNone(x["rn1t_x"], kind)       # missing: the training fill, an average game
                    self.assertIsNone(x["rn1_x"], kind)
                self.assertNotIn("rain_mm", r[2])

    def test_a_neutral_row_reads_no_rain_even_with_the_flag_left(self):
        row = {"rain_mm": 3.0, "om_xtgt_cq": 8.0, "om_xpts_cq": 12.0, BM.NEUTRAL_GAME: True}
        self.assertIsNone(BM.derived_value(row, "WR", "rn1_x"))

    def test_next_weeks_column_guard_does_not_read_their_nulls(self):
        """Found in the live Week 15 build: every next-week rain input is null by design, the guard read a null
        share of 1.00 against the profile's and sent WR back to the Base model."""
        for p in ON:
            self.assertEqual(BL.rain_cols(p), {"rain_mm", "rn1t_x", "rn1_x"})
        self.assertEqual(BL.rain_cols("RB"), set())
        src = (ROOT / "scripts" / "blend_live.py").read_text()
        self.assertIn("no_null=True if sdep is None else set(sdep) | rain_cols(p))", src)
        cols = {"rn1_x": [0.2, 1.5, 0.0, 20.0, 0.2, 1.0, 0.03], "om_xpts_cq": [8.0, 4.0, 0.0, 30.0, 8.0, 4.0, 0.0]}

        class M:
            pos, exp = "WR", {"guards": {"columns": {"cols": cols}}}
        rows = [{"sleeper_id": str(i), "om_xpts_cq": 4.0 + (i % 9), "rn1_x": None, "rain_mm": None} for i in range(80)]
        ok, det = BL.column_guard(M(), rows, 15, no_null=BL.rain_cols("WR"))
        self.assertTrue(ok, det)
        bad, det = BL.column_guard(M(), rows, 15, no_null=set())
        self.assertFalse(bad, det)                                  # without the exemption it trips, as it did live
        self.assertEqual(det["tripped"][0][0], "rn1_x")

    def test_the_rain_exemption_never_hides_another_columns_nulls(self):
        """Review: next week's exemption covers the rain inputs only; a null jump on any other column still trips."""
        cols = {"rn1_x": [0.2, 1.5, 0.0, 20.0, 0.2, 1.0, 0.03], "om_xpts_cq": [8.0, 4.0, 0.0, 30.0, 8.0, 4.0, 0.0]}

        class M:
            pos, exp = "WR", {"guards": {"columns": {"cols": cols}}}
        rows = [{"sleeper_id": str(i), "om_xpts_cq": None if i % 2 else 4.0 + (i % 9), "rn1_x": None,
                 "rain_mm": None} for i in range(80)]
        bad, det = BL.column_guard(M(), rows, 15, no_null=BL.rain_cols("WR"))
        self.assertFalse(bad, det)
        self.assertEqual([t[0] for t in det["tripped"]], ["om_xpts_cq"])
        for p in ("RB", "WR", "TE"):
            self.assertFalse(BL.rain_cols(p) - {"rain_mm"} - set(BM.DERIVED_X.get(p) or {}), p)
            self.assertTrue(all(BM.DERIVED_X[p][c][0] == "rain_mm" for c in BL.rain_cols(p) - {"rain_mm"}), p)

    def test_the_scorer_calls_it_for_every_kind(self):
        src = (ROOT / "scripts" / "blend_live.py").read_text().split("def _score(")[1].split("\ndef ")[0]
        self.assertLess(src.index("no_rain(rows.get(kind, {}).get(p) or [], kind)"), src.index("BM.derive("))


class ForecastLog(unittest.TestCase):
    NOW = datetime(2026, 12, 18, 10, 0, tzinfo=timezone.utc)

    def log(self, d):
        p = Path(d) / "wx.json"
        g = game()
        ko = WX.kickoff_utc(g).strftime("%Y-%m-%dT%H:%M:%SZ")
        p.write_text(json.dumps({g["game_id"]: {"wind": 9.0, "temp_f": 40.0, "rain_mm": 1.4, "wind_dir_deg": 10,
                                               "fetched": "2026-12-18T09:00:00Z", "kickoff": ko}}))
        return p, g, ko

    def test_served_forecasts_names_what_was_served_and_what_is_missing(self):
        with tempfile.TemporaryDirectory() as d:
            p, g, ko = self.log(d)
            games = [g, game("2026_15_CCC_DDD"), game("2026_15_EEE_FFF", roof="dome"),
                     game("2026_15_GGG_HHH", day="2026-12-17")]             # kicked off, never logged: not "missing"
            rec = WX.served_forecasts(games, now=self.NOW, path=p)
        self.assertEqual(rec["games"], {g["game_id"]: {"rain_mm": 1.4, "wind": 9.0, "temp_f": 40.0,
                                                      "fetched": "2026-12-18T09:00:00Z", "kickoff": ko}})
        self.assertEqual(rec["missing"], ["2026_15_CCC_DDD"])
        self.assertEqual(rec["at"], "2026-12-18T10:00:00Z")

    def test_a_forecast_fetched_after_kickoff_is_never_recorded(self):
        with tempfile.TemporaryDirectory() as d:
            p, g, ko = self.log(d)
            late = json.loads(p.read_text())
            late[g["game_id"]]["fetched"] = ko
            p.write_text(json.dumps(late))
            rec = WX.served_forecasts([g], now=datetime(2026, 12, 21, tzinfo=timezone.utc), path=p)
        self.assertEqual((rec["games"], rec["missing"]), ({}, []))

    def test_the_ledger_keeps_each_change_dated_and_point_in_time(self):
        with tempfile.TemporaryDirectory() as d:
            ko = "2026-12-20T18:00:00Z"

            def sig(fetched, rain, missing=()):
                return {"season": 2026, "week": 15, "wx": {"at": fetched, "missing": list(missing), "games": {
                    "G1": {"rain_mm": rain, "wind": 9.0, "temp_f": 40.0, "fetched": fetched, "kickoff": ko}}}}
            LG.update_signals(sig("2026-12-17T04:10:00Z", 0.2), Path(d))
            LG.update_signals(sig("2026-12-18T04:10:00Z", 0.2), Path(d))      # unchanged: not kept twice
            LG.update_signals(sig("2026-12-19T04:10:00Z", 1.6, ["G2"]), Path(d))
            rec = LG.update_signals(sig("2026-12-20T19:00:00Z", 5.0), Path(d))  # after kickoff: refused
        seen = rec["wx"]["G1"]["seen"]
        self.assertEqual([ln[:2] for ln in seen], [["2026-12-17T04:10:00Z", 0.2], ["2026-12-19T04:10:00Z", 1.6]])
        self.assertEqual(rec["wx_missing"], {"G2": ["2026-12-19T04:10:00Z"]})
        self.assertEqual(LG.wx_forecast_before(rec, "G1")[:2], ["2026-12-19T04:10:00Z", 1.6])
        self.assertEqual(LG.wx_forecast_before(rec, "G1", "2026-12-18T00:00:00Z")[:2], ["2026-12-17T04:10:00Z", 0.2])
        self.assertIsNone(LG.wx_forecast_before(rec, "G1", "2026-12-17T00:00:00Z"))
        self.assertIsNone(LG.wx_forecast_before(rec, "G9"))

    def test_the_build_records_it_and_warns_in_its_log_only(self):
        said, signals = [], {}
        sched = [game("2099_15_AAA_BBB", season="2099", day="2099-12-20"), game("2026_14_AAA_BBB", week="14")]
        rec = BB.wx_signals(sched, 2099, 15, signals, now=self.NOW, log=said.append)
        self.assertEqual(rec["missing"], ["2099_15_AAA_BBB"])
        self.assertEqual(signals["wx"]["missing"], ["2099_15_AAA_BBB"])
        self.assertEqual(len(said), 1)
        self.assertIn("no weather forecast for 1 game(s) to come", said[0])
        quiet, s2 = [], {}
        BB.wx_signals([game("2099_15_E_F", season="2099", roof="dome")], 2099, 15, s2, now=self.NOW, log=quiet.append)
        self.assertEqual((quiet, s2), ([], {}))               # nothing to say: no key, no line

    def test_write_signals_keeps_wx(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "signals.json"
            BB.write_signals(p, {"season": 2026, "week": 15}, {"wx": {"at": "t", "games": {}, "missing": ["G"]}})
            self.assertEqual(json.loads(p.read_text())["wx"]["missing"], ["G"])


class ArchiveFallback(unittest.TestCase):
    def test_a_later_game_reads_the_builds_archive_fill(self):
        g = game("2099_01_AAA_BBB")
        keep = WX._STORE
        try:
            WX._STORE = {"games": {g["game_id"]: {"wind_raw": 7.0, "rain_mm": 1.8}}, "calibration": None}
            self.assertEqual(WX.rain_at(g), 1.8)
            WX._STORE = {"games": {g["game_id"]: {"wind_raw": 7.0}}, "calibration": None}
            self.assertEqual(WX.rain_at(g), 0.0)              # read, and dry
            WX._STORE = {"games": {}, "calibration": None}
            self.assertIsNone(WX.rain_at(g))                  # not read: missing, never 0
            self.assertEqual(WX.rain_at(dict(g, roof="dome")), 0.0)
            WX._STORE = {"games": {g["game_id"]: {"wind_raw": 7.0, "rain_mm": 1.8}}, "calibration": None}
            self.assertIsNone(WX.rain_at(dict(g, roof="open")))   # an open retractable roof is never read
        finally:
            WX._STORE = keep


class Versions(unittest.TestCase):
    def test_fields_version_is_21_and_the_tag_carries_it(self):
        self.assertEqual(OM.FIELDS_VERSION, 21)
        for p in ("RB", "WR", "TE"):
            self.assertEqual(BM.input_tag(p)["fields"], 21)

    def test_a_version_17_file_is_refused(self):
        for p in ("RB", "WR", "TE"):
            tag = dict(BM.input_tag(p), fields=17)
            why = BM.wf_input_problem({"inputs": tag}, p)
            self.assertIn("fields version 17", why or "")
            self.assertIsNone(BM.wf_input_problem({"inputs": BM.input_tag(p)}, p))

    def test_a_file_fitted_without_the_rain_inputs_is_refused(self):
        for p in ON:
            tag = BM.input_tag(p)
            old = dict(tag, extra=[n for n in tag["extra"] if n not in ("rn1t_x", "rn1_x")])
            self.assertIn("extra inputs", BM.wf_input_problem({"inputs": old}, p) or "")
            pen = dict(tag, l2_penalty={k: v for k, v in tag["l2_penalty"].items() if k not in ("rn1t_x", "rn1_x")})
            self.assertIn("L2 penalties", BM.wf_input_problem({"inputs": pen}, p) or "")

    def test_an_older_fast_state_is_refused(self):
        self.assertEqual(BL.FAST_STATE_VERSION, 2)
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "state.json"
            p.write_bytes(pickle.dumps({"version": 1, "season": 2026, "week": 15, "build_id": "b"}))
            with self.assertRaises(BL.Unavailable) as cm:
                BL.load_fast_state(p, 2026, 15, "b")
            self.assertIn("version 1", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
