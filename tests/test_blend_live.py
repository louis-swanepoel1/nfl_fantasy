"""The model blend in the live build (scripts/blend_live.py, model.blend_values; Phase 5 job 2). Standard library
only, no network: synthetic exports (tests/test_blend_model.py's) and synthetic rows stand in for data/models and
the feature store. Covers: switch off = the board unchanged; switch on = the numbers reach this week, before
kickoff, next week, later weeks and the mean, with the chance of playing on top; every fallback warns and keeps
own_model; RB's rank member only on a scrape at most 3 days old, TE's always; nothing but the whitelist reaches
the public board."""
from __future__ import annotations

import copy
import json
import math
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import blend_live as BL  # noqa: E402
import blend_model as BM  # noqa: E402
import ecr_hist as H  # noqa: E402
import fixtures  # noqa: E402
import fs_live  # noqa: E402
import model  # noqa: E402
from display import public_board  # noqa: E402
from test_blend_model import TREES, linear, rb_export, te_export  # noqa: E402

S, W = 2026, 5
NOW = datetime(2026, 10, 10, 12, 0, tzinfo=timezone.utc)         # Saturday before the fixture's Week 5
GAMEDAY = "2026-10-11"
POS_OF = {pid: pos for pid, (_, pos, _) in fixtures.PLAYERS.items() if pos in BL.POSITIONS}
# Deliberate leaks the public board must never carry: member and series names, rank columns, the private copy.
FORBIDDEN = ("R3m", "ecr_wk", "om_rb_esh", "members", "series", "unshifted", "champ_mean", "\"_m\"", "\"_x\"",
             "\"L2\"", "\"M1\"", "\"A4\"", "\"H1\"")


def wr_export():
    exp = te_export(pos="WR")
    del exp["members"]["R3m"]
    plain = {"kind": "mean", "members": ["L2", "M1"], "shift": -0.1, "series": "E4"}
    exp["recipes"] = {"this_week": plain, "later": dict(plain)}
    return exp


def rb_live_export():
    exp = rb_export()
    rbs = [fixtures.GSIS[s] for s in POS_OF if POS_OF[s] == "RB"]
    exp["members"]["A4"]["state"] = {g: [6.0, 2.0] for g in rbs}         # keyed by the store's id, as fitted
    exp["members"]["H1"]["player"]["intercept"] = {rbs[0]: 0.5}
    exp["members"]["H1"]["player"]["slope"] = {rbs[0]: 2.0}
    exp["recipes"]["later"] = {"kind": "mean", "members": ["champ", "L2", "M1"], "shift": -0.2, "series": "E6"}
    return exp


def write_exports(root, week=W, which=("RB", "WR", "TE")):
    for p, fn in (("RB", rb_live_export), ("WR", wr_export), ("TE", te_export)):
        if p in which:
            BM.save(fn(week=week, season=S) if p == "TE" else dict(fn(), week=week, season=S), BM.model_path(p, root))


def row(sid, kind="this", **kw):
    """A joined feature row for a fixture player (pid = his gsis id, as the store keys him)."""
    r = {"pid": fixtures.GSIS.get(sid, f"00-9{sid}"), "sleeper_id": sid, "season": S, "week": W + (kind == "next"),
         "pos": POS_OF[sid], "team": fixtures.PLAYERS.get(sid, ("", "", "BBB"))[2], "gameday": GAMEDAY if kind != "next" else "2026-10-18",
         "a": 1.0 + int(sid) / 10, "b": 0.0, "c": 4.0, "om_g": 6.0, "om_lead": 1.0, "om_yrs": 2.0, "vol": 1.0}
    r.update(kw)
    return r


def rows_for(sids=None):
    sids = sids or list(POS_OF)
    out = {k: {p: [] for p in BL.POSITIONS} for k in BL.KINDS}
    for k in BL.KINDS:
        for s in sids:
            out[k][POS_OF[s]].append(row(s, k, c=2.0) if k == "neutral" else row(s, k))
    return out


def entry(h, p_play=0.8, fit="median"):
    """A values entry as matrix.live writes one (own_model switched on: `fit` set)."""
    e = {"healthy": h, "p_play": p_play, "value": round(h * p_play, 2), "mean": h + 0.6, "own": h, "neutral": h - 1.0,
         "sleeper": None, "base": h, "factors": [{"factor": "x", "label": "X", "value": 1.0, "points": 1.0}],
         "intercept": h - 1.0, "design": "own", "status": None}
    if fit:
        e["fit"] = fit
    return e


def values(sids=None, h=10.0):
    return {s: entry(h + int(s) / 10) for s in (sids or POS_OF)}


def ecr(days_before=2):
    """Weekly ranks for every fixture RB/TE (keyed by Sleeper id), scraped `days_before` the game."""
    d = (datetime.fromisoformat(GAMEDAY) - timedelta(days=days_before)).date().isoformat()
    by = {"RB": {f"f{s}": float(i + 1) for i, s in enumerate(s for s in POS_OF if POS_OF[s] == "RB")},
          "TE": {f"f{s}": float(i + 1) for i, s in enumerate(s for s in POS_OF if POS_OF[s] == "TE")}}
    return H.ECR({"wk": {d: by}, "ros": {}, "pre": {}}, {f"f{s}": s for s in POS_OF}, key_space="sleeper")


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.cache = self.root / "cache"
        self.cache.mkdir()
        write_exports(self.root)
        self.patches = [mock.patch.object(BM, "MODELS", self.root),
                        mock.patch.object(fs_live, "registry_hash", lambda reg=None: "reg1"),
                        mock.patch.object(BM, "champion_version", lambda pos, OM=None: "cv1")]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.tmp.cleanup()

    def run_apply(self, switch=None, rows=None, mv=None, pv=None, nv=None, fast=False, now=NOW, ranks=None,
                  rows_fn=None, locked=()):
        switch = {"RB": True, "WR": True, "TE": True} if switch is None else switch
        mv = values() if mv is None else mv
        nv = values(h=8.0) if nv is None else nv
        pv = {} if pv is None else pv
        rows = rows_for() if rows is None else rows
        return BL.apply(None, S, W, now, set(locked), mv, pv, nv, live=True, fast=fast, cache_dir=self.cache,
                        switch=switch, rows_fn=rows_fn or (lambda: rows), ecr_fn=lambda: ranks or ecr(),
                        positions=dict(POS_OF))


class SwitchOff(Base):
    def test_off_returns_the_same_values_and_loads_nothing(self):
        mv, pv, nv = values(), {"1": entry(3.0)}, values(h=7.0)
        snap = copy.deepcopy((mv, pv, nv))

        def boom():
            raise AssertionError("rows loaded with the switch off")
        out = BL.apply(None, S, W, NOW, set(), mv, pv, nv, switch={"RB": False, "WR": False, "TE": False},
                       rows_fn=boom, ecr_fn=boom, cache_dir=self.cache)
        self.assertIs(out[0], mv)
        self.assertIs(out[1], pv)
        self.assertIs(out[2], nv)
        self.assertEqual(out[3], [])
        self.assertEqual((mv, pv, nv), snap)
        self.assertEqual(list(self.cache.iterdir()), [])

    def test_missing_or_broken_switch_file_is_off(self):
        self.assertEqual(BL.load_switch(self.root / "nope.json"), {"RB": False, "WR": False, "TE": False})
        bad = self.root / "bad.json"
        bad.write_text("{not json")
        self.assertEqual(BL.load_switch(bad), {"RB": False, "WR": False, "TE": False})
        bad.write_text(json.dumps({"positions": {"WR": True, "QB": True, "TE": "yes"}}))
        self.assertEqual(BL.load_switch(bad), {"RB": False, "WR": True, "TE": False})

    def test_committed_switch_is_off(self):
        """This job ships the switch off (the owner turns it on)."""
        self.assertEqual(BL.load_switch(), {"RB": False, "WR": False, "TE": False})


class SwitchOn(Base):
    def expected(self, pos, sid, kind, champ=None, ranks=None):
        m = BM.load(BM.model_path(pos), build=(S, W))
        r = row(sid, kind, c=2.0) if kind == "neutral" else row(sid, kind)
        rs = [r]
        if kind == "this" and pos in ("RB", "TE"):
            rs = [row(s) for s in POS_OF if POS_OF[s] == pos]
            BM.add_ranks(rs, ranks or ecr(), pos, now=NOW, key=lambda x: x["sleeper_id"],
                         max_age_days=BL.RANK_MAX_AGE[pos])
            r = next(x for x in rs if x["sleeper_id"] == sid)
        return m.score_row(r, BL.RECIPE[kind], champ=champ)

    def test_numbers_flow_to_this_week_next_week_neutral_and_mean(self):
        mv, nv = values(), values(h=8.0)
        out_mv, out_pv, out_nv, warn, summ = self.run_apply(mv=mv, nv=nv)
        self.assertEqual(warn, [])
        for sid, pos in POS_OF.items():
            e, b = out_mv[sid], self.expected(pos, sid, "this", champ=(mv[sid]["healthy"], mv[sid]["mean"]))
            self.assertAlmostEqual(e["healthy"], round(b["median"], 2))
            self.assertAlmostEqual(e["mean"], round(b["mean"], 2))
            self.assertAlmostEqual(e["value"], round(b["median"] * mv[sid]["p_play"], 2))   # chance of playing on top
            self.assertEqual(e["p_play"], mv[sid]["p_play"])
            self.assertEqual(e["factors"], mv[sid]["factors"])                              # own_model's table kept
            self.assertEqual(e["own"], mv[sid]["own"])
            n = self.expected(pos, sid, "neutral")                                          # the export's champion
            self.assertAlmostEqual(e["neutral"], round(n["mean"], 2))
            x = self.expected(pos, sid, "next", champ=(nv[sid]["healthy"], nv[sid]["mean"]))
            self.assertAlmostEqual(out_nv[sid]["healthy"], round(x["median"], 2))
            self.assertAlmostEqual(out_nv[sid]["mean"], round(x["mean"], 2))
            self.assertTrue(out_nv[sid]["recipe"].endswith("+s"))
        self.assertEqual(out_mv["1"]["recipe"], "E4+s")          # WR
        self.assertEqual(out_mv["4"]["recipe"], "R3+s")          # TE ranked
        self.assertEqual(out_nv["4"]["recipe"], "E6+s")          # TE later: rank-free
        self.assertEqual(out_nv["5"]["recipe"], "E6+s")          # RB later
        self.assertNotEqual(out_mv["1"]["healthy"], mv["1"]["healthy"])
        self.assertEqual(mv, values())                           # inputs untouched

    def test_pregame_entries_use_their_own_champion(self):
        mv, pv = values(), {"4": entry(4.0, p_play=1.0)}                  # TE: the champion is a member
        out_mv, out_pv, *_ = self.run_apply(mv=mv, pv=pv, locked=["AAA"])
        b = self.expected("TE", "4", "this", champ=(4.0, 4.6))
        self.assertAlmostEqual(out_pv["4"]["healthy"], round(b["median"], 2))
        self.assertNotAlmostEqual(out_pv["4"]["healthy"], out_mv["4"]["healthy"])

    def test_qb_k_def_and_unswitched_positions_untouched(self):
        mv = values()
        mv["11"] = entry(20.0)                                   # the fixture's QB
        out, *_ = self.run_apply(mv=mv, switch={"RB": False, "WR": True, "TE": False})
        self.assertEqual(out["11"], mv["11"])
        for sid, pos in POS_OF.items():
            self.assertEqual(out[sid] == mv[sid], pos != "WR", sid)

    def test_rb_rank_only_within_three_days_te_always(self):
        for days, rb in ((2, "R3+s"), (3, "R3+s"), (4, "E3+s"), (6, "E3+s")):
            out, *_ = self.run_apply(ranks=ecr(days))
            self.assertEqual(out["5"]["recipe"], rb, days)       # RB
            self.assertEqual(out["4"]["recipe"], "R3+s", days)   # TE: every age

    def test_absence_pricing_reads_the_blended_numbers(self):
        """Ctx.live_values / skill_ros_live (the one rest-of-season path) read the blended entries."""
        mv, nv = values(), values(h=8.0)
        out_mv, _, out_nv, *_ = self.run_apply(mv=mv, nv=nv)
        ctx = model.Ctx.__new__(model.Ctx)
        ctx.matrix_values, ctx.next_values, ctx.pregame_values, ctx.locked_teams = out_mv, out_nv, {}, set()
        weeks = {w: 5.0 for w in range(W, model.LAST_REG_WEEK + 1)}
        ctx.skill_ros = lambda prof, start, k=1.0: {"weekly": dict(weeks)}
        ctx.ros = model.Ctx.ros.__get__(ctx)
        r = ctx.skill_ros_live({"team": "AAA"}, "1", W)
        self.assertEqual(r["weekly"][W], round(out_mv["1"]["mean"], 1))
        self.assertEqual(r["weekly"][W + 1], round(out_nv["1"]["mean"], 1))
        import later_weeks as LW
        self.assertAlmostEqual(r["weekly"][W + 2], round(LW.later_value(out_nv["1"]["mean"], out_mv["1"]["neutral"],
                                                                        out_mv["1"]["mean"]), 1), places=6)

    def test_with_without_ratio(self):
        out, *_ = self.run_apply()
        self.assertAlmostEqual(BL.ratio(out["1"]), out["1"]["healthy"] / out["1"]["own"])
        self.assertEqual(BL.ratio(values()["1"]), 1.0)


class Fallbacks(Base):
    def assert_own(self, out, mv, pos):
        for sid, p in POS_OF.items():
            if p == pos:
                self.assertEqual(out[sid], mv[sid], sid)

    def test_missing_export(self):
        import shutil
        shutil.rmtree(BM.model_path("TE", self.root))
        mv = values()
        out, _, _, warn, _ = self.run_apply(mv=mv)
        self.assert_own(out, mv, "TE")
        self.assertTrue(any("TE shows our own model alone" in w for w in warn), warn)
        self.assertNotEqual(out["1"], mv["1"])                   # WR still blended

    def test_in_sample_and_other_season_exports_refused(self):
        write_exports(self.root, week=W + 1)                     # fitted on rows that include this week
        mv = values()
        out, _, _, warn, _ = self.run_apply(mv=mv)
        self.assertEqual(out, mv)
        self.assertEqual(sum("own model alone" in w for w in warn), 3, warn)

    def test_stale_export_warns_but_is_used(self):
        write_exports(self.root, week=W - 2)
        mv = values()
        out, _, _, warn, _ = self.run_apply(mv=mv)
        self.assertNotEqual(out["1"], mv["1"])
        self.assertTrue(any("2 weeks old" in w for w in warn), warn)

    def test_registry_change_is_noted_not_refused(self):
        """Design 3.9: a registry hash that moved (any edit in the champion's code closure) is noted, never an
        error; the champion's own version and the columns are what refuse."""
        with mock.patch.object(fs_live, "registry_hash", lambda reg=None: "other"):
            mv = values()
            out, _, _, warn, summ = self.run_apply(mv=mv)
        self.assertNotEqual(out["1"], mv["1"])
        self.assertEqual(summ["registry_changed"], ["RB", "TE", "WR"])

    def test_champion_of_another_version_refused(self):
        with mock.patch.object(BM, "champion_version", lambda pos, OM=None: "cv2"):
            mv = values()
            out, _, _, warn, _ = self.run_apply(mv=mv)
        self.assertEqual(out, mv)
        self.assertTrue(all("champion_version" in w for w in warn if "alone" in w), warn)

    def test_rows_missing_an_export_column_refused(self):
        rows = rows_for()
        for k in BL.KINDS:
            for p in BL.POSITIONS:
                for r in rows[k][p]:
                    r.pop("b")
        mv = values()
        out, _, _, warn, _ = self.run_apply(mv=mv, rows=rows)
        self.assertEqual(out, mv)
        self.assertTrue(any("not in the rows' column list" in w for w in warn), warn)

    def test_rows_unavailable(self):
        def boom():
            raise OSError("store facts missing")
        mv = values()
        out, pv, nv, warn, _ = self.run_apply(mv=mv, rows_fn=boom)
        self.assertEqual(out, mv)
        self.assertEqual(len(warn), 1)
        self.assertIn("RB, WR and TE show our own model alone", warn[0])

    def test_memory_guard(self):
        with mock.patch.object(BL, "_avail_gb", lambda: 1.0):
            mv = values()
            out, _, _, warn, _ = BL.apply(object(), S, W, NOW, set(), mv, {}, {}, live=True, cache_dir=self.cache,
                                          switch={"RB": False, "WR": True, "TE": False}, positions=dict(POS_OF))
        self.assertEqual(out, mv)
        self.assertIn("GB of memory free", warn[0])

    def test_coverage_guard(self):
        sids = [s for s in POS_OF if POS_OF[s] == "WR"]
        mv = values()
        out, _, _, warn, _ = self.run_apply(mv=mv, rows=rows_for([sids[0]] + [s for s in POS_OF if POS_OF[s] != "WR"]))
        self.assert_own(out, mv, "WR")
        self.assertTrue(any(f"covers only 1 of {len(sids)} WR" in w for w in warn), warn)
        self.assertNotEqual(out["4"], mv["4"])                   # TE fully covered: blended

    def test_a_player_without_a_row_keeps_own_model(self):
        extra = [str(100 + i) for i in range(9)]               # 9 more WRs the blend has rows for
        mv = values()
        mv.update({s: entry(5.0) for s in extra})
        POS_OF.update({s: "WR" for s in extra})
        try:
            rows = rows_for()
            rows["this"]["WR"] = [r for r in rows["this"]["WR"] if r["sleeper_id"] != "1"]   # no game this week
            out, _, _, warn, _ = self.run_apply(mv=mv, rows=rows)
        finally:
            for s in extra:
                POS_OF.pop(s)
        self.assertEqual(out["1"], mv["1"])
        self.assertNotEqual(out["2"], mv["2"])
        self.assertTrue(any(w.startswith("1 of 17 WR projections show our own model alone") for w in warn), warn)

    def test_rank_key_space_wrong_takes_rank_free_and_warns(self):
        bad = H.ECR({"wk": {"2026-10-09": {"TE": {"zz": 1.0}, "RB": {"zz": 1.0}}}, "ros": {}, "pre": {}},
                    {"zz": "nobody"}, key_space="sleeper")
        out, _, _, warn, _ = self.run_apply(ranks=bad)
        self.assertEqual(out["5"]["recipe"], "E3+s")          # RB (3 rows: the guard's floor)
        self.assertTrue(any("RB ranks off" in w for w in warn), warn)

    def test_own_model_not_switched_keeps_entry(self):
        mv = values()
        mv["1"] = entry(9.0, fit=None)                           # the matrix's design: no champion to blend
        out, *_ = self.run_apply(mv=mv)
        self.assertEqual(out["1"], mv["1"])


class FastBuild(Base):
    def test_fast_reuses_members_with_todays_champion(self):
        full_mv = values()
        self.run_apply(mv=full_mv)                               # the full build writes the copy
        news = values()
        news["1"] = entry(3.0, p_play=0.0)                       # team news: own_model moved, ruled out

        def boom():
            raise AssertionError("a fast build loads no rows")
        out, _, _, warn, _ = self.run_apply(mv=news, fast=True, now=NOW + timedelta(hours=5), rows_fn=boom)
        self.assertEqual(warn, [])
        want = BL.apply(None, S, W, NOW, set(), news, {}, values(h=8.0), live=False, switch={"WR": True},
                        rows_fn=lambda: rows_for(), ecr_fn=lambda: ecr(), positions=dict(POS_OF))[0]
        self.assertAlmostEqual(out["1"]["healthy"], want["1"]["healthy"])
        self.assertEqual(out["1"]["value"], 0.0)
        self.assertAlmostEqual(out["4"]["healthy"], self.run_apply(mv=news)[0]["4"]["healthy"])

    def test_fast_without_a_copy_falls_back(self):
        mv = values()
        out, _, _, warn, _ = self.run_apply(mv=mv, fast=True)
        self.assertEqual(out, mv)
        self.assertIn("no full build's blend", warn[0])

    def test_old_copy_warns(self):
        self.run_apply()
        out, _, _, warn, _ = self.run_apply(fast=True, now=NOW + timedelta(hours=31))
        self.assertTrue(any("from the full build of" in w for w in warn), warn)
        self.assertNotEqual(out["1"], values()["1"])

    def test_copy_for_another_week_or_export_refused(self):
        self.run_apply()
        write_exports(self.root, week=W - 1)                     # the weekly fit ran since
        out, _, _, warn, _ = self.run_apply(fast=True)
        self.assertEqual(out, values())
        self.assertIn("export changed", warn[0])

    def test_failed_full_build_reads_the_copy(self):
        self.run_apply()

        def boom():
            raise MemoryError()
        out, _, _, warn, _ = self.run_apply(rows_fn=boom)
        self.assertNotEqual(out["1"], values()["1"])
        self.assertTrue(any("failed this build" in w for w in warn), warn)

    def test_copy_stays_private(self):
        self.run_apply()
        f = next(self.cache.glob("blend_live_*.json"))
        self.assertTrue(f.name.startswith("blend_live_2026_05"))


class Whitelist(Base):
    def test_merge_reads_only_the_whitelist(self):
        e = entry(10.0)
        leak = {"median": 11.0, "mean": 12.0, "recipe": "E4+s", "members": {"R3m": 1.0}, "ecr_wk_l": 0.3,
                "series": {"R3": 2.0}, "_m": {"L2": 1.0}}
        out = BL.merged(e, {k: leak[k] for k in BL.KEEP})
        self.assertEqual(set(out) - set(e), {"recipe"})
        for k in ("members", "ecr_wk_l", "series", "_m"):
            self.assertNotIn(k, out)

    def test_blended_values_carry_nothing_but_the_whitelist(self):
        out_mv, out_pv, out_nv, *_ = self.run_apply(pv={"1": entry(4.0)})
        for vals, src in ((out_mv, values()), (out_nv, values(h=8.0))):
            for sid, e in vals.items():
                self.assertLessEqual(set(e) - set(src[sid]), {"recipe"}, sid)
        self.assertEqual(leaks(out_mv), [])

    def test_the_scan_catches_a_deliberate_leak(self):
        out_mv, *_ = self.run_apply()
        bad = copy.deepcopy(out_mv)
        bad["1"]["members"] = {"R3m": 2.0}
        self.assertTrue(leaks(bad))
        bad = copy.deepcopy(out_mv)
        bad["4"]["ecr_wk_l"] = 0.7
        self.assertTrue(leaks(bad))


def leaks(obj) -> list:
    text = json.dumps(obj)
    return [t for t in FORBIDDEN if t in text]


# ---------------------------------------------------------------------------------------------- the board
def fake_live(U, season, week, sleeper_players=None, only=None, force=None):
    vals = values(h=9.0 if week > W else 10.0)
    for s in vals:
        vals[s]["p_play"] = 0.0 if s == "9" else vals[s]["p_play"]       # the fixture's Out player
        vals[s]["value"] = round(vals[s]["healthy"] * vals[s]["p_play"], 2)
    return vals, {"rows": 0, "own_switch": {p: True for p in ("QB", "RB", "WR", "TE", "K", "DEF")}}


class Board(Base):
    """build_board end to end on the fixture league, with matrix.live faked."""

    def board(self, switch):
        inp = fixtures.inputs()
        inp.matrix = type("U", (), {"f": type("F", (), {"cache_dir": self.cache})(), "id_map": {}})()
        sw = dict(RB=switch, WR=switch, TE=switch)
        with mock.patch("matrix.live", side_effect=fake_live), \
                mock.patch.object(BL, "load_switch", lambda path=None: sw), \
                mock.patch.object(BL, "facts_rows", lambda *a, **k: rows_for()), \
                mock.patch("ecr_hist.provider", lambda *a, **k: ecr()), \
                mock.patch.object(model, "with_without_rows", lambda *a, **k: None), \
                mock.patch.dict("os.environ", {"FAST_BUILD": "0"}):
            b = model.build_board(inp)
        return b

    def test_switch_off_board_identical_to_no_blend_step(self):
        off = self.board(False)
        with mock.patch.object(model, "blend_values", lambda *a, **k: None):
            ref = self.board(False)
        drop = ("generated_at",)
        self.assertEqual(json.dumps({k: v for k, v in off.items() if k not in drop}, sort_keys=True, default=str),
                         json.dumps({k: v for k, v in ref.items() if k not in drop}, sort_keys=True, default=str))
        self.assertEqual(list(self.cache.glob("blend_live_*")), [])

    def test_switch_on_numbers_reach_the_board_and_nothing_else_does(self):
        on, off = self.board(True), self.board(False)
        p_on = {p["id"]: p for p in on["players"]}
        p_off = {p["id"]: p for p in off["players"]}
        moved = [s for s in POS_OF if s in p_on and p_on[s].get("healthy_pts") is not None
                 and p_on[s]["healthy_pts"] != p_off[s]["healthy_pts"]]
        self.assertTrue(moved)
        for s in moved:
            self.assertEqual(p_on[s]["matrix"]["recipe"][-2:], "+s")
            self.assertAlmostEqual(p_on[s]["exp_pts"], round(p_on[s]["healthy_pts"] * p_on[s]["p_play"], 1), delta=0.06)
        self.assertEqual(p_on["9"]["exp_pts"], 0.0)                         # ruled out: 0 whatever the blend says
        pub = json.dumps(public_board(on))
        self.assertEqual([t for t in FORBIDDEN if t in pub], [])
        self.assertNotIn("recipe", pub)                                     # p["matrix"] never published
        self.assertFalse(any("blend" in w.lower() for w in on.get("warnings", [])), on.get("warnings"))

    def test_ledger_records_blend_and_recipe_only(self):
        import ledger
        on = self.board(True)
        with tempfile.TemporaryDirectory() as d:
            rec = ledger.update(on, Path(d), now=NOW)
        e = next(v for k, v in rec["players"].items() if k in POS_OF and v.get("recipe"))
        self.assertEqual(e["own_model"], "blend")
        self.assertTrue(e["recipe"].endswith("+s"))
        self.assertEqual([t for t in FORBIDDEN if t in json.dumps(rec)], [])

    def test_ledger_unchanged_when_off(self):
        import ledger
        off = self.board(False)
        with tempfile.TemporaryDirectory() as d:
            rec = ledger.update(off, Path(d), now=NOW)
        for v in rec["players"].values():
            self.assertNotIn("recipe", v)
            self.assertNotEqual(v.get("own_model"), "blend")

    def test_grader_splits_blend_rows(self):
        import grade_ledger as G
        rows = [{"pos": "WR", "own_model": True, "blend": b, "own_fit": "median", "projection": 10.0, "actual": a,
                 "played": True, "cluster": f"c{i}", "week": 13, "sleeper": None}
                for i, (b, a) in enumerate([(True, 8.0), (True, 12.0), (False, 9.0), (False, 11.0)])]
        g = G.grade(rows)["by_model"]["WR"]
        self.assertEqual(g["blend"]["n"], 2)
        self.assertEqual(g["own_model"]["n"], 2)


if __name__ == "__main__":
    unittest.main()
