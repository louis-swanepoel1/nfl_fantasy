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
import re
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import blend_live as BL  # noqa: E402
import blend_model as BM  # noqa: E402
import ecr_hist as H  # noqa: E402
import fixtures  # noqa: E402
import fs_live  # noqa: E402
import model  # noqa: E402
import own_model as OM  # noqa: E402
from display import public_board  # noqa: E402
from test_blend_model import TREES, linear, rb_export, te_export  # noqa: E402

S, W = 2026, 5
NOW = datetime(2026, 10, 10, 12, 0, tzinfo=timezone.utc)         # Saturday before the fixture's Week 5
GAMEDAY = "2026-10-11"
POS_OF = {pid: pos for pid, (_, pos, _) in fixtures.PLAYERS.items() if pos in BL.POSITIONS}
# Deliberate leaks the public board must never carry: member and series names, rank columns, the private copy.
FORBIDDEN = ("R3m", "ecr_wk", "om_rb_esh", "members", "series", "unshifted", "champ_mean", "\"_m\"", "\"_x\"",
             "\"L2\"", "\"M1\"", "\"A4\"", "\"H1\"")


sys.path.insert(0, str(Path(__file__).resolve().parent))  # tests/assets_skip.py
from assets_skip import needs_assets  # noqa: E402  (private assets: skip with the reason when absent)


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
                        mock.patch.object(BM, "champion_version", lambda pos, OM=None: "cv1"),
                        # the synthetic exports' own bands judge next week too (the repo's band is real-data scale)
                        mock.patch.object(BL, "NEXT_BAND", self.root / "next_week_band.json")]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.tmp.cleanup()

    def run_apply(self, switch=None, rows=None, mv=None, pv=None, nv=None, fast=False, now=NOW, ranks=None,
                  rows_fn=None, locked=(), fast_fn=None, U=None):
        switch = {"RB": True, "WR": True, "TE": True} if switch is None else switch
        mv = values() if mv is None else mv
        nv = values(h=8.0) if nv is None else nv
        pv = {} if pv is None else pv
        rows = rows_for() if rows is None else rows
        return BL.apply(U, S, W, now, set(locked), mv, pv, nv, live=True, fast=fast, cache_dir=self.cache,
                        switch=switch, rows_fn=rows_fn or (lambda: rows), ecr_fn=lambda: ranks or ecr(),
                        positions=dict(POS_OF), fast_fn=fast_fn)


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

    def test_committed_switch_is_as_the_owner_set_it(self):
        """RB, WR and TE on (owner, 6 Dec 2026: "Turn it on across the board"). A switch changes only on his word."""
        self.assertEqual(BL.load_switch(), {"RB": True, "WR": True, "TE": True})


class SwitchOn(Base):
    def expected(self, pos, sid, kind, champ=None, ranks=None):
        m = BM.load(BM.model_path(pos), build=(S, W))
        r = row(sid, kind, c=2.0) if kind == "neutral" else row(sid, kind)
        rs = [r]
        if kind == "this" and pos in ("RB", "TE"):
            rs = [row(s) for s in POS_OF if POS_OF[s] == pos]
            BM.add_ranks(rs, ranks or ecr(), pos, now=NOW, key=lambda x: x["sleeper_id"],
                         fresh=OM.rank_fresh)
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

    def test_with_without_shift(self):
        out, *_ = self.run_apply()
        self.assertAlmostEqual(BL.shift(out["1"]), out["1"]["healthy"] - out["1"]["own"])
        self.assertEqual(BL.shift(values()["1"]), 0.0)                    # not blended: no shift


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
        self.assertIn("TE numbers use the earlier model this build: the new model's weekly file wasn't fetched from "
                      "the private assets.", warn)          # an absent export is the private assets not fetched
        self.assertNotEqual(out["1"], mv["1"])                   # WR still blended

    def test_in_sample_and_other_season_exports_refused(self):
        write_exports(self.root, week=W + 1)                     # fitted on rows that include this week
        mv = values()
        out, _, _, warn, summ = self.run_apply(mv=mv)
        self.assertEqual(out, mv)
        self.assertEqual(sum("use the earlier model" in w for w in warn), 3, warn)
        self.assertTrue(any("in sample" in x for x in summ["log"]), summ["log"])

    def test_stale_export_warns_but_is_used(self):
        write_exports(self.root, week=W - 2)
        mv = values()
        out, _, _, warn, _ = self.run_apply(mv=mv)
        self.assertNotEqual(out["1"], mv["1"])
        self.assertIn("WR numbers come from the new model as fitted 2 weeks ago: its weekly refit hasn't run since.", warn)

    def test_export_two_missed_fits_still_served_three_refused(self):
        """blend_model.MAX_MISSED_FITS = 2: an export as of W-3 (two weekly fits missed) serves with a warning; one
        as of W-4 (three missed) is refused and the position stays on own_model."""
        write_exports(self.root, week=W - 3)
        mv = values()
        out, _, _, warn, _ = self.run_apply(mv=mv)
        self.assertNotEqual(out["1"], mv["1"])
        self.assertIn("WR numbers come from the new model as fitted 3 weeks ago: its weekly refit hasn't run since.", warn)
        write_exports(self.root, week=W - 4)
        out, _, _, warn, summ = self.run_apply(mv=mv)
        self.assertEqual(out, mv)
        self.assertIn("WR numbers use the earlier model this build: the new model's weekly file is out of date.", warn)
        self.assertTrue(any("weekly fits behind" in x for x in summ["log"]), summ["log"])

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
            out, _, _, warn, summ = self.run_apply(mv=mv)
        self.assertEqual(out, mv)
        self.assertEqual(len(warn), 3, warn)
        self.assertTrue(all("doesn't match this week or this code" in w for w in warn), warn)
        self.assertTrue(any("champion_version" in x for x in summ["log"]), summ["log"])

    def test_rows_missing_an_export_column_refused(self):
        rows = rows_for()
        for k in BL.KINDS:
            for p in BL.POSITIONS:
                for r in rows[k][p]:
                    r.pop("b")
        mv = values()
        out, _, _, warn, summ = self.run_apply(mv=mv, rows=rows)
        self.assertEqual(out, mv)
        self.assertTrue(any("not in the rows' column list" in x for x in summ["log"]), summ["log"])
        self.assertEqual(len(warn), 3, warn)

    def test_rows_unavailable(self):
        def boom():
            raise OSError("store facts missing")
        mv = values()
        out, pv, nv, warn, _ = self.run_apply(mv=mv, rows_fn=boom)
        self.assertEqual(out, mv)
        self.assertEqual(warn, ["RB, WR and TE numbers use the earlier model this build: the new model hit an "
                                "unexpected error."])

    def test_memory_guard(self):
        with mock.patch.object(BL, "_avail_gb", lambda: 1.0):
            mv = values()
            out, _, _, warn, _ = BL.apply(object(), S, W, NOW, set(), mv, {}, {}, live=True, cache_dir=self.cache,
                                          switch={"RB": False, "WR": True, "TE": False}, positions=dict(POS_OF))
        self.assertEqual(out, mv)
        self.assertEqual(warn, ["WR numbers use the earlier model this build: there wasn't enough memory to load the "
                                "player data it needs."])

    def test_coverage_guard(self):
        sids = [s for s in POS_OF if POS_OF[s] == "WR"]
        mv = values()
        out, _, _, warn, _ = self.run_apply(mv=mv, rows=rows_for([sids[0]] + [s for s in POS_OF if POS_OF[s] != "WR"]))
        self.assert_own(out, mv, "WR")
        self.assertIn("WR numbers use the earlier model this build: it could value too few of the players.", warn)
        self.assertNotEqual(out["4"], mv["4"])                   # TE fully covered: blended

    def test_a_player_without_a_row_keeps_own_model(self):
        extra = [str(100 + i) for i in range(9)]               # 9 more WRs the blend has rows for
        mv = values()
        mv.update({s: entry(5.0) for s in extra})
        POS_OF.update({s: "WR" for s in extra})
        try:
            rows = rows_for()
            rows["this"]["WR"] = [r for r in rows["this"]["WR"] if r["sleeper_id"] != "1"]   # no game this week
            out, _, _, warn, summ = self.run_apply(mv=mv, rows=rows)
        finally:
            for s in extra:
                POS_OF.pop(s)
        self.assertEqual(out["1"], mv["1"])
        self.assertNotEqual(out["2"], mv["2"])
        self.assertTrue(any("1 of 17 projections have no blend row" in x for x in summ["log"]), summ["log"])
        self.assertEqual(warn, [])                               # one player: the log only

    def test_rank_key_space_wrong_takes_rank_free_and_warns(self):
        bad = H.ECR({"wk": {"2026-10-09": {"TE": {"zz": 1.0}, "RB": {"zz": 1.0}}}, "ros": {}, "pre": {}},
                    {"zz": "nobody"}, key_space="sleeper")
        out, _, _, warn, summ = self.run_apply(ranks=bad)
        self.assertEqual(out["5"]["recipe"], "E3+s")          # RB (3 rows: the guard's floor)
        self.assertIn("RB numbers this week use the new model without the experts' weekly rankings: the rankings "
                      "couldn't be matched to players.", warn)
        self.assertTrue(any("RB ranks off" in x for x in summ["log"]), summ["log"])

    def test_own_model_not_switched_keeps_entry(self):
        mv = values()
        mv["1"] = entry(9.0, fit=None)                           # the matrix's design: no champion to blend
        out, *_ = self.run_apply(mv=mv)
        self.assertEqual(out["1"], mv["1"])


TOL = 0.01      # a fast build's number against a full build on the same news (the rows are the same: 0 in practice)
OUT_SID = "1"   # the WR ruled out between the full and the fast build (team AAA: WRs 2, 3, TE 4, RB 5 are his mates)


def mates(sid=OUT_SID):
    team = fixtures.PLAYERS[sid][2]
    return [s for s in POS_OF if s != sid and fixtures.PLAYERS[s][2] == team]


def news_rows(sid=OUT_SID):
    """This week's rows after the news: his teammates' share column `a` rises (the vacated targets), as the
    status-dependent and champion columns do on a rebuild."""
    rows = rows_for()
    for k in ("this", "neutral"):
        for p in BL.POSITIONS:
            for r in rows[k][p]:
                if r["sleeper_id"] in mates(sid):
                    r["a"] += 1.0
    return rows


def news_values(sid=OUT_SID):
    """own_model after the news: he is ruled out, his teammates' numbers rise."""
    mv = values()
    mv[sid] = entry(3.0, p_play=0.0)
    for s in mates(sid):
        mv[s] = entry(mv[s]["healthy"] + 2.0)
    return mv


class FastBuild(Base):
    def full_on(self, rows, mv):
        """A full build on these rows and values (no copy written)."""
        return BL.apply(None, S, W, NOW, set(), mv, {}, values(h=8.0), live=False, switch={p: True for p in BL.POSITIONS},
                        rows_fn=lambda: rows, ecr_fn=lambda: ecr(), positions=dict(POS_OF))[0]

    def test_team_news_moves_wr_rb_and_te_as_a_full_build_does(self):
        """Item 1 of the job 2 review: a WR ruled out between the full build and the fast build. The fast build
        rebuilds this week's rows with today's statuses and scores them: his teammates (WR, TE, RB) move up, as far
        as a full build on the same news moves them (within TOL)."""
        before = self.run_apply()[0]                             # the morning's full build writes the copy
        news = news_rows()

        def boom():
            raise AssertionError("a fast build loads no facts")
        fast, _, _, warn, summ = self.run_apply(mv=news_values(), fast=True, now=NOW + timedelta(hours=5),
                                                rows_fn=boom, fast_fn=lambda: {"this": news["this"],
                                                                               "neutral": news["neutral"]})
        self.assertEqual(warn, [])
        self.assertTrue(summ["fast_rows"])
        full = self.full_on(news, news_values())
        for sid in mates():
            self.assertGreater(fast[sid]["healthy"], before[sid]["healthy"] + 0.1, sid)       # the right direction
            self.assertAlmostEqual(fast[sid]["healthy"], full[sid]["healthy"], delta=TOL)     # as far as a full build
            self.assertAlmostEqual(fast[sid]["neutral"], full[sid]["neutral"], delta=TOL)
        self.assertEqual({POS_OF[s] for s in mates()}, {"WR", "TE", "RB"})
        self.assertEqual(fast[OUT_SID]["value"], 0.0)

    def test_rebuild_failure_refinishes_the_copy_and_says_so(self):
        """Without the saved player data the fast build re-finishes the full build's members with today's own_model
        (the champion member): a WR (no champion member) can't move, so the page says the news is only in part."""
        before = self.run_apply()[0]
        out, _, _, warn, summ = self.run_apply(mv=news_values(), fast=True, now=NOW + timedelta(hours=5))
        self.assertFalse(summ["fast_rows"])
        self.assertEqual(out["2"]["healthy"], before["2"]["healthy"])                 # WR: E4 has no champion
        self.assertGreater(out["4"]["healthy"], before["4"]["healthy"])               # TE: through the champion
        self.assertTrue(any(w.startswith("Team news since the full build of") and "only in part" in w for w in warn),
                        warn)
        self.assertTrue(any("fast rebuild failed" in x for x in summ["log"]), summ["log"])

    def test_fast_without_a_copy_falls_back(self):
        mv = values()
        out, _, _, warn, _ = self.run_apply(mv=mv, fast=True)
        self.assertEqual(out, mv)
        self.assertEqual(warn, ["RB, WR and TE numbers use the earlier model this build: there is no earlier full build "
                                "of this week to start from."])

    def test_old_copy_warns(self):
        self.run_apply()
        rows = rows_for()
        out, _, _, warn, _ = self.run_apply(fast=True, now=NOW + timedelta(hours=31),
                                            fast_fn=lambda: {"this": rows["this"], "neutral": rows["neutral"]})
        self.assertTrue(any("over 30 hours ago" in w for w in warn), warn)
        self.assertNotEqual(out["1"], values()["1"])

    def test_copy_for_another_week_or_export_refused(self):
        self.run_apply()
        write_exports(self.root, week=W - 1)                     # the weekly fit ran since
        out, _, _, warn, _ = self.run_apply(fast=True)
        self.assertEqual(out, values())
        self.assertEqual(warn, ["RB, WR and TE numbers use the earlier model this build: the new model's weekly file "
                                "changed since the last full build."])

    def test_failed_full_build_reads_the_copy(self):
        self.run_apply()

        def boom():
            raise MemoryError()
        out, _, _, warn, summ = self.run_apply(rows_fn=boom)
        self.assertNotEqual(out["1"], values()["1"])
        self.assertTrue(any("reuse the new model's full build of" in w for w in warn), warn)
        self.assertTrue(any("MemoryError" in x for x in summ["log"]), summ["log"])

    def test_failed_full_build_with_an_old_copy_is_flagged_stale(self):
        self.run_apply()

        def boom():
            raise OSError("facts")
        _, _, _, warn, _ = self.run_apply(rows_fn=boom, now=NOW + timedelta(hours=31))
        self.assertTrue(any("over 30 hours ago" in w for w in warn), warn)

    def test_copy_stays_private(self):
        self.run_apply()
        f = next(self.cache.glob("blend_live_*.json"))
        self.assertTrue(f.name.startswith("blend_live_2026_05"))


class FastState(Base):
    """The full build's saved state for a fast build (save_fast_state / load_fast_state) and the rebuild's rows."""

    def facts(self):
        import features_store as FS
        f = FS.Facts({S: "stamp1"}, "loader1")
        f.add("injuries", "report", [{"known": (S, W), "pid": "00-0000001", "team": "AAA", "status": "Out",
                                      "utc": "2026-10-09T12:00:00Z"}])
        f.add("snaps", "game", [{"known": (S, W - 1), "season": S, "week": W - 1, "pid": "00-0000001", "team": "AAA"}])
        f.add("ngs_rec", "game", [{"known": (S, W - 1), "season": S, "week": W - 1, "pid": "00-0000001"}])
        return f

    def save(self, build_id="b1", week=W):
        reg = type("R", (), {"features": [type("F", (), {"status_dependent": True, "legacy": False,
                                                          "sources": ["snaps"]})()]})()
        res = {"registry_hash": "reg1", "tables": {"pw": {"rows": [], "cols": {}}}, "facts": object()}
        return BL.save_fast_state(BL.fast_state_path(self.cache, S, week), self.facts(), res, reg, S, week, build_id)

    def test_round_trip_keeps_only_the_sources_a_rebuild_reads(self):
        self.save()
        with mock.patch("fs_build.loader_version", lambda: "loader1"):
            st = BL.load_fast_state(BL.fast_state_path(self.cache, S, W), S, W, "b1")
        self.assertEqual(sorted(st["facts"].sources()), ["injuries", "snaps"])       # not ngs_rec
        self.assertNotIn("facts", st["prev"])
        self.assertEqual(st["stamps"], {S: "stamp1"})

    def test_refused_for_another_build_week_or_loader(self):
        self.save()
        p = BL.fast_state_path(self.cache, S, W)
        with mock.patch("fs_build.loader_version", lambda: "loader1"):
            for bid, wk in (("b2", W), ("b1", W + 1)):
                with self.assertRaises(BL.Unavailable):
                    BL.load_fast_state(p if wk == W else BL.fast_state_path(self.cache, S, wk), S, wk, bid)
        with mock.patch("fs_build.loader_version", lambda: "loader2"), self.assertRaises(BL.Unavailable):
            BL.load_fast_state(p, S, W, "b1")
        with mock.patch("fs_build.loader_version", lambda: "loader1"), mock.patch.object(BL, "_avail_gb", lambda: 1.0), \
                self.assertRaises(BL.Unavailable):
            BL.load_fast_state(p, S, W, "b1")

    def test_refused_for_another_state_format_or_week_in_the_file(self):
        """N4 of the second review: the state's own version and week, not only the copy's build id."""
        self.save()
        p = BL.fast_state_path(self.cache, S, W)
        with mock.patch("fs_build.loader_version", lambda: "loader1"):
            BL.load_fast_state(p, S, W, "b1")
            with mock.patch.object(BL, "FAST_STATE_VERSION", BL.FAST_STATE_VERSION + 1), \
                    self.assertRaisesRegex(BL.Unavailable, "version"):
                BL.load_fast_state(p, S, W, "b1")                # code deployed since the full build
            moved = BL.fast_state_path(self.cache, S, W + 1)
            p.rename(moved)                                      # same build id, another week's file name
            with self.assertRaisesRegex(BL.Unavailable, f"week {W}"):
                BL.load_fast_state(moved, S, W + 1, "b1")

    def test_only_this_weeks_state_is_kept(self):
        self.save(week=W - 1)
        self.save()
        self.assertEqual([f.name for f in self.cache.glob("blend_facts_*.pkl")], ["blend_facts_2026_05.pkl"])

    def test_rebuild_reads_todays_champion_rows_on_the_full_builds_universe(self):
        """fs_live.fast_rows gets the fresh champion rows and the full build's pw rows, less any player the
        champion no longer lists; a player new since the full build is left out (he keeps own_model's number)."""
        got = {}

        def fake_fast(prev, U, season, week, statuses=None, facts=None, reg=None, champ_rows=None, now=None,
                      pw_rows=None, champ=None):
            got.update(statuses=statuses, champ_rows=champ_rows, pw=[r["pid"] for r in pw_rows], facts=facts)
            return {"tables": {}}
        state = {"prev": {"tables": {"pw": {"rows": [{"pid": "a"}, {"pid": "b"}]}}}, "facts": "F"}
        with mock.patch.object(fs_live, "fast_rows", fake_fast), mock.patch.object(fs_live, "registry", lambda r=None: "R"), \
                mock.patch.object(BL, "_kinds_from", lambda res, reg, kinds=("this", "neutral"): {"this": {}, "neutral": {}}):
            BL.fast_rows(None, S, W, {"x": {"injury_status": "Out"}}, NOW, state,
                         champ_rows=[{"pid": "a"}, {"pid": "c"}])
        self.assertEqual(got["pw"], ["a"])
        self.assertEqual(got["facts"], "F")
        self.assertEqual(got["statuses"], {"x": {"injury_status": "Out"}})


class Whitelist(Base):
    def test_merge_reads_only_the_whitelist(self):
        e = entry(10.0)
        leak = {"median": 11.0, "mean": 12.0, "recipe": "E4+s", "members": {"R3m": 1.0}, "ecr_wk_l": 0.3,
                "series": {"R3": 2.0}, "_m": {"L2": 1.0}, "median_raw": 11.5, "lean": 0.2, "hi_line": 0.05}
        out = BL.merged(e, {k: leak[k] for k in BL.KEEP if k not in BL.KEEP_OPTIONAL})
        self.assertEqual(set(out) - set(e), {"recipe", "lean", "median_raw"})
        out = BL.merged(e, {k: leak.get(k) for k in BL.KEEP} | {"trig": 1.05})     # triggered recency's factor
        self.assertEqual(set(out) - set(e), {"recipe", "lean", "median_raw", "trig", "hi_line"})
        self.assertEqual((out["lean"], out["median_raw"], out["healthy"]), (0.2, 11.5, 11.0))
        for k in ("members", "ecr_wk_l", "series", "_m"):
            self.assertNotIn(k, out)

    def test_neutral_median_never_own_models_beside_the_blends_mean(self):
        """Future weeks' later weeks on the median (week_value): the blend's neutral game replaces own_model's
        neutral mean and median together. A saved copy with no neutral median leaves none (later weeks then hold
        next week's median), never own_model's median beside the blend's mean; an entry without the field
        (an older matrix.live) gains none."""
        e = dict(entry(10.0), neutral=9.0, neutral_med=8.0)
        b = {"median": 11.0, "mean": 12.0, "recipe": "E4+s"}
        out = BL.merged(e, b, {"mean": 10.5, "median": 9.5, "pos": "WR"})
        self.assertEqual((out["neutral"], out["neutral_med"]), (10.5, 9.5))
        out = BL.merged(e, b, {"mean": 10.5, "pos": "WR"})            # a copy saved before the median was kept
        self.assertEqual(out["neutral"], 10.5)
        self.assertIsNone(out["neutral_med"])
        out = BL.merged(dict(entry(10.0), neutral=9.0), b, {"mean": 10.5, "median": 9.5, "pos": "WR"})
        self.assertNotIn("neutral_med", out)
        out = BL.merged(e, b, None)                                      # no blend neutral: own_model's pair stands
        self.assertEqual((out["neutral"], out["neutral_med"]), (9.0, 8.0))

    def test_blended_values_carry_nothing_but_the_whitelist(self):
        out_mv, out_pv, out_nv, *_ = self.run_apply(pv={"1": entry(4.0)})
        # next week on this week's recipe (data/next_week_switch.json, WR on) adds only today's next-week number
        # beside the new one and the recipe's name (blend_live module docstring), never a member or rank
        nxt = {"next_recipe", "later_healthy", "later_mean"}
        for vals, src, extra in ((out_mv, values(), set()), (out_nv, values(h=8.0), nxt)):
            for sid, e in vals.items():
                self.assertLessEqual(set(e) - set(src[sid]), {"recipe", "lean", "median_raw"} | extra, sid)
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

    def test_freed_matrices_qb_context_never_reaches_a_later_board(self):
        """CI flake, 26 Dec 2026 (reports/board_test_determinism.md): qb_context's cache was keyed by
        id(U) alone, so the board's stub matrix, given the id of a matrix an earlier test had freed,
        read that matrix's QB context on one build and not the next. Freed matrices' contexts (built
        the production way, through context_for) must reach neither build."""
        import gc

        import qb_context
        inp = fixtures.inputs()
        teams = sorted({p.get("team") for p in inp.sleeper_players.values() if p.get("team")} | {
            t for g in getattr(inp, "schedule", []) or [] for t in (g.get("home"), g.get("away")) if t})

        class Stale:   # what an earlier test's matrix left: a QB context for every team, every week
            status, _starter = {}, {}
            kickoffs = [(inp.season, w, t) for w in range(1, 19) for t in teams]

            def team_week(self, team, season, week):
                return {"starter": "stale", "new_qb": False, "starts_last6": 6, "qb_quality": 0.77, "source": "stale"}
        with mock.patch.object(qb_context, "build", lambda *a, **k: Stale()):
            for _ in range(500):                         # freed stubs shaped like the board's own matrix
                qb_context.context_for(type("U", (), {"f": type("F", (), {"cache_dir": self.cache})(), "id_map": {},
                                                      "raw": {}, "schedule": [], "scoring": {}, "current": 0})())
        gc.collect()
        boards = [self.board(False), self.board(False)]
        for b in boards:
            self.assertFalse([p["id"] for p in b["players"] if (p.get("qb") or {}).get("source") == "stale"])
        drop = ("generated_at",)
        self.assertEqual(*(json.dumps({k: v for k, v in b.items() if k not in drop}, sort_keys=True, default=str)
                           for b in boards))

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

    def test_no_rank_value_reaches_the_board(self):
        """A rank input's value (e.g. 1/rank) and rank label never reach the board's factor tables, the
        published copy or the ledger; its points stay, so each table still sums to the number."""
        rank = {"factor": "ecr_wk_inv", "label": "Expert rank this week (1/rank)", "value": 0.0714, "points": 0.9}
        esh = {"factor": "om_rb_esh", "label": "Experts' share of the backfield", "value": 0.3717, "points": 0.2}

        def live(*a, **k):
            vals, meta = fake_live(*a, **k)
            for v in vals.values():
                v["factors"] = v["factors"] + [dict(rank), dict(esh)]
            return vals, meta
        inp = fixtures.inputs()
        inp.matrix = type("U", (), {"f": type("F", (), {"cache_dir": self.cache})(), "id_map": {}})()
        with mock.patch("matrix.live", side_effect=live), \
                mock.patch.object(BL, "load_switch", lambda path=None: dict(RB=False, WR=False, TE=False)), \
                mock.patch.object(model, "with_without_rows", lambda *a, **k: None), \
                mock.patch.dict("os.environ", {"FAST_BUILD": "0"}):
            b = model.build_board(inp)
        tables = [p["matrix"]["factors"] for p in b["players"] if (p.get("matrix") or {}).get("factors")]
        self.assertTrue(tables)
        import own_model as OM
        for t in tables:
            for c in t:
                if c["factor"] in OM.RANK_FIELDS:
                    self.assertNotIn("value", c)
                    self.assertEqual(c["label"], OM.RANK_LABEL)
            self.assertIn(0.9, [c["points"] for c in t])
        for text in (json.dumps(b), json.dumps(public_board(b))):
            for bad in ("0.0714", "0.3717", "Expert rank", "1/rank"):
                self.assertNotIn(bad, text)
        import ledger
        with tempfile.TemporaryDirectory() as d:
            ledger.update(b, Path(d), now=NOW)
            text = "".join(f.read_text() for f in Path(d).rglob("*.json"))
        for bad in ("0.0714", "0.3717", "Expert rank"):
            self.assertNotIn(bad, text)

    def test_ledger_records_blend_and_recipe_only(self):
        import ledger
        on = self.board(True)
        with tempfile.TemporaryDirectory() as d:
            rec = ledger.update(on, Path(d), now=NOW)
        e = next(v for k, v in rec["players"].items() if k in POS_OF and v.get("recipe"))
        self.assertEqual(e["own_model"], "blend")
        self.assertTrue(e["recipe"].endswith("+s"))
        # Review S2: the lean's weight and the median before it, so a leaned number can be graded apart
        for k, v in rec["players"].items():
            if v.get("recipe"):
                self.assertIn("lean", v, k)
                self.assertIsNotNone(v["median_raw"], k)
                if v["lean"] == 0:
                    self.assertAlmostEqual(v["median_raw"], v["healthy_pts"], delta=0.051)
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


# ---------------------------------------------------------------------------------------------- guards
def guarded(rows, cols=("a", "b", "c", "om_g", "om_lead"), band=None):
    """An export's guards from these rows: each column's range and null share, and an output band."""
    prof = {}
    for c in cols:
        vals = [r[c] for r in rows if r.get(c) is not None]
        prof[c] = [sum(vals) / len(vals), 0.1, min(vals), max(vals), 1 - len(vals) / len(rows)]
    out = band or {"mean_diff": [-50.0, 50.0], "mad": [0.0, 50.0]}
    return {"inputs": {"weeks": [[S, W - 1]], "cols": prof}, "output": {"this_week": out, "later": out}}


def add_guards(root, pos, guards):
    for p in pos:
        exp = BM._read(BM.model_path(p, root))
        exp["guards"] = guards
        BM.save(exp, BM.model_path(p, root))


class Guards(Base):
    def wide(self, n=40, k=30):
        """n rows of k columns c0..c{k-1}, values 0..n-1."""
        return [{f"c{j}": float(i) for j in range(k)} for i in range(n)]

    def model(self, rows, k=30):
        prof = {f"c{j}": [19.5, 1.0, 0.0, 39.0, 0.0] for j in range(k)}
        prof["g_total"] = [44.0, 1.0, 38.0, 52.0, 0.0]
        return type("M", (), {"exp": {"guards": {"inputs": {"cols": prof}}}})()

    def test_input_guard_passes_rows_like_its_history(self):
        rows = self.wide()
        ok, det = BL.input_guard(self.model(rows), rows, W)
        self.assertTrue(ok, det)
        self.assertEqual(det["out_of_range"], 0)

    def test_a_column_gone_null_trips(self):
        rows = self.wide()
        for r in rows:
            r["c3"] = None
        ok, det = BL.input_guard(self.model(rows), rows, W)
        self.assertFalse(ok)
        self.assertEqual(det["null_jumps"][0][0], "c3")

    def test_many_columns_out_of_range_trip_a_few_do_not(self):
        for k, want in ((BL.GUARD_OUT_COLS, False), (BL.GUARD_OUT_COLS - 1, True)):
            rows = self.wide()
            for r in rows:
                for j in range(k):
                    r[f"c{j}"] *= 100.0                  # a feed changed its units
            ok, det = BL.input_guard(self.model(rows), rows, W)
            self.assertEqual(ok, want, (k, det["out_of_range"]))

    def test_columns_legitimately_different_live_are_not_read(self):
        rows = self.wide()
        for r in rows:
            r["g_total"] = None                          # lines not out yet: not a fault
        self.assertTrue(BL.input_guard(self.model(rows), rows, W)[0])

    def test_early_weeks_and_exports_without_a_profile_pass(self):
        rows = self.wide()
        for r in rows:
            r["c3"] = None
        self.assertTrue(BL.input_guard(self.model(rows), rows, BL.GUARD_FROM_WEEK - 1)[0])
        self.assertTrue(BL.input_guard(type("M", (), {"exp": {}})(), rows, W)[0])

    def test_output_guard_band(self):
        m = type("M", (), {"exp": {"guards": {"output": {"this_week": {"mean_diff": [-0.5, 0.5], "mad": [0.2, 1.5]}}}}})()
        pairs = [(10.0 + (0.8 if i % 2 else -0.8), 10.0) for i in range(30)]
        self.assertTrue(BL.output_guard(m, pairs, "this_week")[0])                          # mean 0, mad 0.8
        self.assertFalse(BL.output_guard(m, [(b + 1.0, o) for b, o in pairs], "this_week")[0])  # mean +1
        self.assertFalse(BL.output_guard(m, [(o + 3.0 * (1 if i % 2 else -1), o) for i, (_, o) in enumerate(pairs)],
                                         "this_week")[0])                                    # mad 3
        self.assertTrue(BL.output_guard(m, [(o, o) for _, o in pairs], "this_week")[0])     # no change is never a fault

    def test_apply_falls_back_on_a_column_gone_null(self):
        rows = rows_for()
        add_guards(self.root, BL.POSITIONS, guarded(rows["this"]["WR"] + rows["this"]["RB"] + rows["this"]["TE"]))
        for r in rows["this"]["WR"]:
            r["a"] = None
        mv = values()
        with mock.patch.object(BL, "GUARD_MIN_ROWS", 1):
            out, _, _, warn, summ = self.run_apply(mv=mv, rows=rows)
        self.assertEqual([out[s] for s in POS_OF if POS_OF[s] == "WR"], [mv[s] for s in POS_OF if POS_OF[s] == "WR"])
        self.assertEqual(warn, ["WR numbers use the earlier model this build: its player data looks unusual (a data "
                                "feed may have changed)."])
        self.assertNotEqual(out["4"], mv["4"])                   # TE's rows are fine: blended
        self.assertTrue(any("WR input guard" in x for x in summ["log"]), summ["log"])

    def test_apply_falls_back_on_numbers_far_from_own_model(self):
        rows = rows_for()
        g = guarded(rows["this"]["TE"])
        add_guards(self.root, ["RB", "WR"], g)
        add_guards(self.root, ["TE"], dict(g, output={"this_week": {"mean_diff": [-0.01, 0.01], "mad": [0.0, 0.01]},
                                                     "later": {"mean_diff": [-50.0, 50.0], "mad": [0.0, 50.0]}}))
        mv = values()
        with mock.patch.object(BL, "GUARD_MIN_ROWS", 1):
            out, _, nv, warn, summ = self.run_apply(mv=mv)
        self.assertEqual(out["4"], mv["4"])
        self.assertEqual(nv["4"], values(h=8.0)["4"])            # the whole position, next week too
        self.assertEqual(warn, ["TE numbers use the earlier model this build: its numbers moved unusually far from the "
                                "earlier model's."])
        self.assertNotEqual(out["1"], mv["1"])

    # S1 of the second review: one influential column changing its units
    def col_model(self, cols=("c0", "c1")):
        """The per-column profile of rows like wide(): values 0..39, mean 19.5, weekly SD 1, mean |x| 19.5."""
        prof = {c: [19.5, 1.0, 0.0, 39.0, 19.5] for c in cols}
        return type("M", (), {"exp": {"guards": {"columns": {"cols": prof}}}})()

    def test_column_guard_passes_clean_rows(self):
        rows = self.wide()
        ok, det = BL.column_guard(self.col_model(), rows, W)
        self.assertTrue(ok, det)
        self.assertEqual(det["checked"], 2)

    def test_one_influential_column_scaled_trips(self):
        for f in (0.01, 10.0):                           # /100 (inside the range, small) and x10
            rows = self.wide()
            for r in rows:
                r["c1"] *= f
            ok, det = BL.column_guard(self.col_model(), rows, W)
            self.assertFalse(ok, (f, det))
            self.assertEqual([c for c, _ in det["tripped"]], ["c1"])
            self.assertIn("mean |x|", det["tripped"][0][1])
            # the input guard alone lets it through: one column out of range is under GUARD_OUT_COLS
            self.assertTrue(BL.input_guard(self.model(rows), rows, W)[0])

    def test_column_guard_each_rule(self):
        rows = self.wide()
        for r in rows:                                   # a shift: mean 29.5 (10 SDs + 0), range share 0.75
            r["c0"] += 10.0
        ok, det = BL.column_guard(self.col_model(("c0",)), rows, W)
        self.assertTrue(ok, det)                         # exactly at the bars: not a fault
        for r in rows:
            r["c0"] += 0.5
        ok, det = BL.column_guard(self.col_model(("c0",)), rows, W)
        self.assertFalse(ok)
        self.assertIn("inside", det["tripped"][0][1])
        self.assertIn("mean 30", det["tripped"][0][1])

    def test_column_guard_skips_sparse_columns_early_weeks_and_old_exports(self):
        rows = self.wide()
        for r in rows[5:]:
            r["c1"] = None                               # 5 values: too few to judge (the null rule covers it)
        for r in rows:
            r["c0"] *= 0.01
        ok, det = BL.column_guard(self.col_model(("c1",)), rows, W)
        self.assertTrue(ok)
        self.assertEqual(det["skipped"], ["c1"])
        self.assertTrue(BL.column_guard(self.col_model(), rows, BL.GUARD_FROM_WEEK - 1)[0])
        self.assertTrue(BL.column_guard(type("M", (), {"exp": {"guards": {}}})(), rows, W)[0])

    def test_apply_falls_back_on_one_column_divided_by_100(self):
        rows = rows_for()
        g = guarded(rows["this"]["WR"])
        vals = [r["a"] for r in rows["this"]["WR"]]
        cprof = {"a": [sum(vals) / len(vals), 0.1, min(vals), max(vals), sum(abs(v) for v in vals) / len(vals)]}
        add_guards(self.root, ["WR"], dict(g, columns={"cols": cprof}))
        mv = values()
        with mock.patch.object(BL, "GUARD_MIN_ROWS", 1):
            out, _, _, warn, summ = self.run_apply(mv=mv, rows=rows)
            self.assertEqual(warn, [])                   # clean rows pass
            self.assertNotEqual(out["1"], mv["1"])
            for r in rows["this"]["WR"]:
                r["a"] /= 100.0
            out, _, nv, warn, summ = self.run_apply(mv=mv, rows=rows)
        wrs = [s for s in POS_OF if POS_OF[s] == "WR"]
        self.assertEqual([out[s] for s in wrs], [mv[s] for s in wrs])
        self.assertEqual([nv[s] for s in wrs], [values(h=8.0)[s] for s in wrs])
        self.assertEqual(warn, ["WR numbers use the earlier model this build: its player data looks unusual (a data "
                                "feed may have changed)."])
        self.assertTrue(any("WR column guard" in x and '["a", ' in x for x in summ["log"]), summ["log"])
        self.assertNotEqual(out["4"], mv["4"])          # TE has no per-column profile: blended

    def next_week_setup(self):
        """WR's per-column profile on "a" (both weeks' rows alike) and a status column ("a_room_n": this week's rows
        carry it; next week's rows, without statuses, don't)."""
        rows = rows_for()
        for r in rows["this"]["WR"]:
            r["a_room_n"] = 3.0 + int(r["sleeper_id"]) % 3
        vals = [r["a"] for r in rows["this"]["WR"]]
        rv = [r["a_room_n"] for r in rows["this"]["WR"]]
        mu, ra = sum(vals) / len(vals), sum(rv) / len(rv)
        cprof = {"a": [mu, 0.1, min(vals), max(vals), mu, 0.0, 0.0],
                 "a_room_n": [ra, 0.1, min(rv), max(rv), ra, 0.0, 0.0]}
        add_guards(self.root, ["WR"], dict(guarded(rows["this"]["WR"]), columns={"cols": cprof}))
        return rows

    def test_next_week_rows_are_checked_too(self):
        """Item 5 of the third review: a fault reaching only next week's rows is caught; the position falls back."""
        rows = self.next_week_setup()
        mv = values()
        with mock.patch.object(BL, "GUARD_MIN_ROWS", 1):
            out, _, nv, warn, summ = self.run_apply(mv=mv, rows=rows)
            self.assertEqual(warn, [])                   # a status column None next week: by design, not a fault
            self.assertTrue(any("WR column guard (next week)" in x for x in summ["log"]), summ["log"])
            for r in rows["next"]["WR"]:
                r["a"] *= 10.0
            out, _, nv, warn, summ = self.run_apply(mv=mv, rows=rows)
        wrs = [s for s in POS_OF if POS_OF[s] == "WR"]
        self.assertEqual([out[s] for s in wrs], [mv[s] for s in wrs])
        self.assertEqual([nv[s] for s in wrs], [values(h=8.0)[s] for s in wrs])
        self.assertEqual(warn, [BL.fallback_line(["WR"], "inputs")])
        self.assertNotEqual(out["4"], mv["4"])          # TE: blended

    def test_next_week_null_share_reads_only_columns_not_built_from_statuses(self):
        rows = self.next_week_setup()
        for r in rows["next"]["WR"]:
            r["a"] = None                                # a column gone null next week only: a fault
        with mock.patch.object(BL, "GUARD_MIN_ROWS", 1):
            warn = self.run_apply(rows=rows)[3]
            self.assertEqual(warn, [BL.fallback_line(["WR"], "inputs")])
            with mock.patch.object(BL, "status_dependent_cols", lambda: None):   # registry unreadable: no null test
                self.assertEqual(self.run_apply(rows=rows)[3], [])
        self.assertIn("a_room_n", BL.status_dependent_cols())

    def test_rank_columns_are_checked_once_added(self):
        """The expert-rank columns exist only after the ranks are added: the guard reads them there."""
        rows = rows_for()
        exp = BM._read(BM.model_path("TE", self.root))
        exp["guards"] = {"columns": {"cols": {"ecr_wk_na": [0.0, 0.1, 0.0, 1.0, 0.5]}}}   # ranked: 0 (not 0.5)
        BM.save(exp, BM.model_path("TE", self.root))
        with mock.patch.object(BL, "GUARD_MIN_ROWS", 1):
            out, _, _, warn, summ = self.run_apply(rows=rows)
        self.assertEqual(warn, ["TE numbers use the earlier model this build: its player data looks unusual (a data "
                                "feed may have changed)."])
        self.assertTrue(any("TE column guard" in x and "ecr_wk_na" in x for x in summ["log"]), summ["log"])

    # Third review: SF1 (the mean test's relative floor) and SF2 (within-week spread, null share)
    SD40 = math.sqrt((40 ** 2 - 1) / 12.0)         # the within-week SD of wide()'s values 0..39

    def col7(self, cols=("c0",), pos="WR", **over):
        """A 7-field profile of rows like wide(): mean 19.5, weekly SD 1, range 0..39, mean |x| 19.5, within-week
        SD SD40, null share 0; `over` replaces fields by name."""
        names = ["mean", "sd_weekly", "q005", "q995", "mean_abs", "sd_within", "null"]
        base = dict(zip(names, [19.5, 1.0, 0.0, 39.0, 19.5, self.SD40, 0.0]))
        base.update(over)
        prof = {c: [base[n] for n in names] for c in cols}
        return type("M", (), {"pos": pos, "exp": {"guards": {"columns": {"cols": prof}}}})()

    def test_mean_shift_needs_both_ten_sds_and_the_relative_floor(self):
        """SF1: a tight weekly SD (8 weekly means) must not trip on a small real drift: the mean test trips only
        past COL_MEAN_SD weekly SDs AND COL_MEAN_REL of the profile's mean |x|."""
        m = self.col7(sd_weekly=0.1, q005=-100.0, q995=200.0)
        rows = self.wide()
        for r in rows:
            r["c0"] += 3.0                               # 30 weekly SDs, but 15% of mean |x|
        ok, det = BL.column_guard(m, rows, W)
        self.assertTrue(ok, det)
        for r in rows:
            r["c0"] += 3.0                               # 60 weekly SDs and 31% of mean |x|
        ok, det = BL.column_guard(m, rows, W)
        self.assertFalse(ok, det)
        self.assertIn("mean 25.5", det["tripped"][0][1])

    def test_a_column_stuck_at_one_value_trips(self):
        """SF2 (a): every value the week's median (inside the range, mean and scale unchanged) trips the spread test."""
        rows = self.wide()
        self.assertTrue(BL.column_guard(self.col7(), rows, W)[0])
        for r in rows:
            r["c0"] = 19.5
        ok, det = BL.column_guard(self.col7(), rows, W)
        self.assertFalse(ok, det)
        self.assertIn("within-week SD", det["tripped"][0][1])
        self.assertNotIn("inside", det["tripped"][0][1])
        self.assertNotIn("mean |x|", det["tripped"][0][1])

    def test_a_column_spread_too_wide_trips(self):
        rows = [{"c0": 19.5 + 5.0 * (i - 19.5)} for i in range(40)]      # same mean, 5 x the spread
        ok, det = BL.column_guard(self.col7(q005=None, q995=None, mean_abs=40.0), rows, W)
        self.assertFalse(ok, det)
        self.assertIn("within-week SD", det["tripped"][0][1])
        rows = [{"c0": 19.5 + 3.5 * (i - 19.5)} for i in range(40)]      # 3.5 x: under COL_SPREAD_HI
        self.assertTrue(BL.column_guard(self.col7(q005=None, q995=None, mean_abs=40.0), rows, W)[0])

    def test_a_near_constant_column_has_no_spread_test(self):
        """A column whose within-week SD is tiny against its level (a league-average shrink) may be constant."""
        rows = [{"c0": 3.33} for _ in range(40)]
        m = self.col7(mean=3.33, q005=3.2, q995=3.6, mean_abs=3.33, sd_within=0.04)        # SD / level 0.012
        self.assertTrue(BL.column_guard(m, rows, W)[0])
        m = self.col7(mean=3.33, q005=3.2, q995=3.6, mean_abs=3.33, sd_within=0.4)         # SD / level 0.12
        self.assertFalse(BL.column_guard(m, rows, W)[0])

    def test_an_influential_column_half_null_trips(self):
        """SF2 (b): a null-share rise over COL_NULL_JUMP trips (input_guard's all-column bar is 0.6); a column wholly
        null trips too, though it has too few values for the other tests."""
        for nulls, want in ((10, True), (20, False), (40, False)):
            rows = self.wide()
            for r in rows[:nulls]:
                r["c0"] = None
            ok, det = BL.column_guard(self.col7(), rows, W)
            self.assertEqual(ok, want, (nulls, det))
            if not want:
                self.assertIn("null share", det["tripped"][0][1])
            self.assertTrue(BL.input_guard(self.model(rows), rows, W)[0] or nulls == 40)

    def test_rank_columns_null_share_is_read_on_rows_with_a_scrape(self):
        """RB's ranks are None when the scrape is over 3 days old (or the row's game is): not a fault. A rank column
        None where the row has a usable scrape is."""
        m = self.col7(cols=("ecr_wk_l",), pos="RB", mean=3.6, sd_weekly=0.08, q005=0.0, q995=4.5, mean_abs=3.6,
                      sd_within=0.9)
        rows = [{"ecr_wk_l": 2.0 + (i % 10) * 0.25, "ecr_wk_na": 0.0} for i in range(40)]
        self.assertTrue(BL.column_guard(m, rows, W)[0])
        absent = [{"ecr_wk_l": None, "ecr_wk_na": None} for _ in range(40)]            # no fresh scrape at all
        ok, det = BL.column_guard(m, absent, W)
        self.assertTrue(ok, det)
        self.assertEqual(det["skipped"], ["ecr_wk_l"])
        part = [dict(r) if i < 25 else {"ecr_wk_l": None, "ecr_wk_na": None} for i, r in enumerate(rows)]
        self.assertTrue(BL.column_guard(m, part, W)[0])                                 # later games: no scrape yet
        half = [dict(r, ecr_wk_l=None) if i % 2 else dict(r) for i, r in enumerate(rows)]
        ok, det = BL.column_guard(m, half, W)
        self.assertFalse(ok, det)
        self.assertIn("null share", det["tripped"][0][1])

    def test_old_profiles_without_spread_and_null_still_work(self):
        rows = self.wide()
        for r in rows:
            r["c0"] = 19.5
        self.assertTrue(BL.column_guard(self.col_model(("c0",)), rows, W)[0])          # 5 fields: no spread test

    @needs_assets("data/models/blend_RB", "data/models/blend_TE", "data/models/blend_WR")
    def test_committed_exports_carry_the_column_guard(self):
        for p in BL.POSITIONS:
            exp = BM._read(BM.model_path(p, ROOT / "data" / "models"))
            g = exp["guards"]["columns"]
            self.assertEqual(sorted(g["top"]), ["later", "this_week"])
            self.assertGreaterEqual(len(g["cols"]), 10, p)
            self.assertEqual(g["fields"], ["mean", "sd_weekly", "q005", "q995", "mean_abs", "sd_within", "null"])
            self.assertTrue(all(len(v) == 7 and v[4] and v[5] is not None and 0.0 <= v[6] <= 1.0
                                for v in g["cols"].values()), p)
            self.assertEqual(set(g["cols"]), {c for v in g["top"].values() for c, _ in v})

    @needs_assets("data/models/blend_RB", "data/models/blend_TE", "data/models/blend_WR")
    def test_committed_exports_carry_both_guards(self):
        for p in BL.POSITIONS:
            exp = BM._read(BM.model_path(p, ROOT / "data" / "models"))
            g = exp.get("guards") or {}
            cols = g.get("inputs", {}).get("cols", {})
            self.assertGreater(len(cols), 0.95 * len(exp["columns"]), p)
            self.assertTrue(all(len(v) == 5 for v in cols.values()), p)
            for rec in ("this_week", "later"):
                b = g["output"][rec]
                self.assertLess(b["mean_diff"][0], b["centre"][0])
                self.assertLess(b["centre"][0], b["mean_diff"][1])
                self.assertLess(b["centre"][1], b["mad"][1])


class SnapPending(Base):
    """Snap counts come out days after the stats (reports/snapjump_round.md, review fixes). A row whose last played
    game's snaps aren't out is marked (BL.SNAP_PENDING, from own_model.History.snap_pending); own_model's snap
    columns (BL.SNAP_PENDING_COLS) can't carry a value there (the jump is 0), so the guards read them on the
    unmarked rows only, and skip them with a log note when too few are left. A broken column among the unmarked
    rows still trips."""

    JUMP = [0.0, 1.0, -1.0, 1.0, 0.1]          # om_b_snap_jump: mean 0, range -1..1, mean |x| 0.1 (no spread/null)

    def jump_model(self):
        return type("M", (), {"pos": "RB", "exp": {"guards": {"columns": {"cols": {"om_b_snap_jump": self.JUMP}},
                                                            "inputs": {"cols": {"om_b_snap_jump": self.JUMP[:4] + [0.0]}}}}})()

    def jump_rows(self, n_pending, n_clean, level=0.1):
        """n_pending marked rows at the missing value (0) and n_clean unmarked rows with jumps of mean |x| `level`."""
        return ([{"om_b_snap_jump": 0.0, BL.SNAP_PENDING: True} for _ in range(n_pending)]
                + [{"om_b_snap_jump": level * (1 if i % 2 else -1), BL.SNAP_PENDING: False} for i in range(n_clean)])

    def test_the_constants(self):
        import own_model as OM
        self.assertEqual(BL.SNAP_PENDING, OM.SNAP_PENDING_ROW)
        self.assertEqual(set(BL.SNAP_PENDING_COLS), {"om_b_snap_jump", "om_b_snap_step"})
        self.assertGreaterEqual(BL.SNAP_PENDING_MIN, BL.GUARD_MIN_ROWS)
        self.assertFalse(any(BL.SNAP_PENDING in v for v in OM.FEATURES.values()))

    def test_most_rows_pending_does_not_trip(self):
        rows = self.jump_rows(70, 30)
        ok, det = BL.column_guard(self.jump_model(), rows, W)
        self.assertTrue(ok, det)
        self.assertEqual(det["checked"], 1)
        # control: the same rows unmarked trip, as PR 66's CI build did (mean |x| 0.03 vs 0.1)
        bare = [{"om_b_snap_jump": r["om_b_snap_jump"]} for r in rows]
        ok, det = BL.column_guard(self.jump_model(), bare, W)
        self.assertFalse(ok, det)
        self.assertIn("mean |x|", det["tripped"][0][1])

    def test_a_broken_column_among_unmarked_rows_trips(self):
        for level in (0.01, 1.0):                         # /10 and x10 on the rows that carry the value
            ok, det = BL.column_guard(self.jump_model(), self.jump_rows(70, 30, level), W)
            self.assertFalse(ok, (level, det))
            self.assertEqual(det["tripped"][0][0], "om_b_snap_jump")

    def test_too_few_unmarked_rows_are_skipped_with_a_note(self):
        rows = self.jump_rows(90, BL.SNAP_PENDING_MIN - 1, level=5.0)   # even a broken few are not judged
        ok, det = BL.column_guard(self.jump_model(), rows, W)
        self.assertTrue(ok, det)
        self.assertEqual(det["pending_skipped"], [("om_b_snap_jump", 90, 90 + BL.SNAP_PENDING_MIN - 1)])
        ok, det = BL.input_guard(self.jump_model(), rows, W)
        self.assertTrue(ok, det)
        self.assertEqual([c for c, _, _ in det["pending_skipped"]], ["om_b_snap_jump"])
        rep = BL.Report()
        BL._pending_note("RB", "column guard (next week)", det, rep)
        self.assertEqual(len(rep.log), 1)
        self.assertIn("om_b_snap_jump not judged", rep.log[0])
        self.assertEqual(rep.page, [])

    def test_other_columns_read_every_row(self):
        """The rule is only for the snap columns: another column's zeros on marked rows still count."""
        m = type("M", (), {"pos": "RB", "exp": {"guards": {"columns": {"cols": {"c0": self.JUMP}}}}})()
        rows = [{"c0": r["om_b_snap_jump"], BL.SNAP_PENDING: r[BL.SNAP_PENDING]} for r in self.jump_rows(70, 30)]
        self.assertFalse(BL.column_guard(m, rows, W)[0])

    # through the build: History marks the rows (mark_snap_pending) before the guards read them
    @staticmethod
    def history(pending_teams):
        """own_model History on the fixture league, 2026 weeks 1-5 played, week 5's snap counts out for every team
        but `pending_teams`."""
        import own_model as OM
        pw, sn = [], []
        for wk in range(1, 6):
            p, _, s_, _ = fixtures.season_data(2026, range(wk, wk + 1))
            pw += p
            sn += [r for r in s_ if not (wk == 5 and r["team"] in pending_teams)]
        return OM.History({2026: pw}, fixtures.schedule(), snaps={2026: sn})

    def build_setup(self, next_level=0.09):
        """RB's profile on om_b_snap_jump; this week's rows (week 5, reading week 4: all out) carry real jumps; next
        week's (week 6, reading week 5) carry 0 where CCC's snaps aren't out (Late Golf, Free Mike) and
        `next_level` for Runner Echo (AAA)."""
        rows = rows_for()
        for r in rows["this"]["RB"]:
            r["om_b_snap_jump"] = 0.09
        for r in rows["next"]["RB"]:
            r["om_b_snap_jump"] = next_level if r["team"] == "AAA" else 0.0
        exp = BM._read(BM.model_path("RB", self.root))
        exp["guards"] = {"columns": {"cols": {"om_b_snap_jump": self.JUMP}}}
        BM.save(exp, BM.model_path("RB", self.root))
        return rows

    def run_build(self, rows, U):
        with mock.patch.object(BL, "GUARD_MIN_ROWS", 1), mock.patch.object(BL, "SNAP_PENDING_MIN", 1):
            return self.run_apply(rows=rows, U=U)

    def test_the_build_marks_pending_rows_and_serves_the_blend(self):
        rows = self.build_setup()
        U = SimpleNamespace(_own_history=self.history({"CCC"}))
        out, _, nv, warn, summ = self.run_build(rows, U)
        self.assertEqual(warn, [], summ["log"])
        self.assertEqual({r["sleeper_id"]: r[BL.SNAP_PENDING] for r in rows["next"]["RB"]},
                         {"5": False, "7": True, "21": True})
        self.assertFalse(any(r[BL.SNAP_PENDING] for r in rows["this"]["RB"]))     # week 4's snaps are all out
        self.assertTrue(any("RB next-week rows: 2 of 3 wait" in x for x in summ["log"]), summ["log"])
        self.assertNotEqual(nv["5"], values(h=8.0)["5"])                         # RB next week: blended
        # control: without the marks (no History) the same rows trip next week's guard
        rows = self.build_setup()
        warn = self.run_build(rows, None)[3]
        self.assertEqual(warn, [BL.fallback_line(["RB"], "inputs")])

    def test_the_build_still_trips_on_a_broken_unmarked_column(self):
        rows = self.build_setup(next_level=0.9)                                   # x10 on the row that carries it
        U = SimpleNamespace(_own_history=self.history({"CCC"}))
        out, _, nv, warn, summ = self.run_build(rows, U)
        self.assertEqual(warn, [BL.fallback_line(["RB"], "inputs")])
        self.assertEqual(nv["5"], values(h=8.0)["5"])

    def test_a_fast_build_marks_this_weeks_rows(self):
        """Tuesday to Friday: this week's rows (week 5) read week 4, whose snaps may not be out yet. A fast build
        marks its rebuilt rows the same way before this week's guards read them."""
        rows = self.build_setup()
        for r in rows["next"]["RB"]:
            r["om_b_snap_jump"] = 0.09
        U = SimpleNamespace(_own_history=self.history(()))
        self.assertEqual(self.run_build(rows, U)[3], [])                           # the morning's full build
        news = copy.deepcopy(rows)
        for r in news["this"]["RB"]:
            r["om_b_snap_jump"] = 0.09 if r["team"] == "AAA" else 0.0
        h4 = self.history(())
        h4.snap_tw = {k for k in h4.snap_tw if not (k[0] == "CCC" and k[2] >= 4)}   # CCC's week-4 snaps not out ...
        h4.snap_last = (2026, 4)                                                     # ... and nothing later yet
        fast_fn = lambda: {"this": news["this"], "neutral": news["neutral"]}       # noqa: E731
        with mock.patch.object(BL, "GUARD_MIN_ROWS", 1), mock.patch.object(BL, "SNAP_PENDING_MIN", 1):
            out, _, _, warn, summ = self.run_apply(rows=rows, fast=True, now=NOW + timedelta(hours=5), fast_fn=fast_fn,
                                                   U=SimpleNamespace(_own_history=h4))
            self.assertEqual(warn, [], summ["log"])
            self.assertTrue(summ["fast_rows"])
            self.assertEqual({r["sleeper_id"]: r[BL.SNAP_PENDING] for r in news["this"]["RB"]},
                             {"5": False, "7": True, "21": True})
            news = copy.deepcopy(news)                                                 # control: unmarked, it trips
            for r in news["this"]["RB"]:
                del r[BL.SNAP_PENDING]
            warn = self.run_apply(rows=rows, fast=True, now=NOW + timedelta(hours=5),
                                  fast_fn=lambda: {"this": news["this"], "neutral": news["neutral"]})[3]
        self.assertEqual(warn, [BL.fallback_line(["RB"], "inputs")])

    def test_the_input_guard_notes_its_skips_too(self):
        rows = self.build_setup()
        exp = BM._read(BM.model_path("RB", self.root))
        exp["guards"]["inputs"] = {"cols": {"om_b_snap_jump": self.JUMP[:4] + [0.0]}}
        BM.save(exp, BM.model_path("RB", self.root))
        h = self.history(())
        h.snap_tw = {k for k in h.snap_tw if k[2] < 4}           # week 4's snaps not out for anyone, nothing later
        h.snap_last = (2026, 3)
        out, _, nv, warn, summ = self.run_build(rows, SimpleNamespace(_own_history=h))
        self.assertTrue(all(r[BL.SNAP_PENDING] for r in rows["this"]["RB"]))
        self.assertTrue(any("RB input guard: om_b_snap_jump not judged" in x for x in summ["log"]), summ["log"])
        self.assertTrue(any("RB column guard: om_b_snap_jump not judged" in x for x in summ["log"]), summ["log"])

    def test_the_build_skips_with_a_note_when_too_few_rows_carry_the_value(self):
        rows = self.build_setup(next_level=5.0)                                   # broken, but every RB row pending
        U = SimpleNamespace(_own_history=self.history({"AAA", "CCC"}))
        out, _, nv, warn, summ = self.run_build(rows, U)
        self.assertEqual(warn, [], summ["log"])
        self.assertTrue(any("RB column guard (next week): om_b_snap_jump not judged" in x for x in summ["log"]),
                        summ["log"])


class NoUsableExport(Base):
    """S2 of the second review: a full build checks the model files before it loads the player data."""

    def test_player_data_not_loaded_when_every_export_is_refused(self):
        calls = {"n": 0}

        def loader(*a, **k):
            calls["n"] += 1
            return rows_for()
        write_exports(self.root, week=W - 4)                     # three weekly fits missed: refused
        with mock.patch.object(BL, "facts_rows", loader):
            out, _, _, warn, summ = BL.apply(None, S, W, NOW, set(), values(), {}, values(h=8.0), live=True,
                                             cache_dir=self.cache, switch={"RB": True, "WR": True, "TE": True},
                                             ecr_fn=ecr, positions=dict(POS_OF))
        self.assertEqual(calls["n"], 0)
        self.assertEqual(out, values())
        self.assertEqual(warn, [BL.fallback_line([p], "file_old") for p in BL.POSITIONS])
        self.assertEqual(list(self.cache.glob("blend_facts_*.pkl")), [])
        write_exports(self.root)                                 # a usable export: the data is loaded
        with mock.patch.object(BL, "facts_rows", loader):
            BL.apply(None, S, W, NOW, set(), values(), {}, values(h=8.0), live=True, cache_dir=self.cache,
                     switch={"WR": True}, ecr_fn=ecr, positions=dict(POS_OF))
        self.assertEqual(calls["n"], 1)

    def test_rows_missing_an_export_column_still_refuse_that_position(self):
        rows = rows_for()
        for r in rows["this"]["RB"] + rows["this"]["WR"] + rows["this"]["TE"]:
            r.pop("b")
        out, _, _, warn, summ = Base.run_apply(self, rows=rows)
        self.assertEqual(out, values())
        self.assertEqual(warn, [BL.fallback_line([p], "file_mismatch") for p in BL.POSITIONS])

    def test_fast_build_after_a_full_build_with_no_usable_export_says_one_thing(self):
        """SF3 of the third review: the full build used no export (its copy has no position and no saved player
        data); the fast build that follows gives only the fallback lines, not "team news ... only in part"."""
        write_exports(self.root, week=W - 4)                     # three weekly fits missed: refused
        full = BL.apply(None, S, W, NOW, set(), values(), {}, values(h=8.0), live=True, cache_dir=self.cache,
                        switch={"RB": True, "WR": True, "TE": True}, ecr_fn=ecr, positions=dict(POS_OF))
        self.assertEqual(full[3], [BL.fallback_line([p], "file_old") for p in BL.POSITIONS])
        self.assertEqual(list(self.cache.glob("blend_facts_*.pkl")), [])
        out, _, _, warn, summ = BL.apply(None, S, W, NOW + timedelta(hours=3), set(), values(), {}, values(h=8.0),
                                         live=True, fast=True, cache_dir=self.cache,
                                         switch={"RB": True, "WR": True, "TE": True}, ecr_fn=ecr,
                                         positions=dict(POS_OF))
        self.assertEqual(out, values())
        self.assertEqual(warn, [BL.fallback_line([p], "file_old") for p in BL.POSITIONS])
        self.assertFalse(any("only in part" in w for w in warn), warn)
        self.assertFalse(any("fast rebuild failed" in x for x in summ["log"]), summ["log"])

    def test_missing_columns_checked_per_position_on_a_full_build(self):
        """Note of the third review: the first switched-on position (RB) has no rows; WR's rows lacking an export
        column still refuse WR (the check used to read RB's rows only, and skip every position)."""
        rows = rows_for()
        rows["this"]["RB"] = []
        for r in rows["this"]["WR"]:
            r.pop("b")
        out, _, _, warn, summ = Base.run_apply(self, rows=rows)
        self.assertIn(BL.fallback_line(["WR"], "file_mismatch"), warn)
        self.assertTrue(any("WR not loaded (file_mismatch)" in x for x in summ["log"]), summ["log"])
        self.assertNotEqual(out["4"], values()["4"])            # TE: blended

    def test_missing_columns_checked_per_position_on_a_fast_build(self):
        """The fast path read the column list from the last position's rows: RB's rebuilt rows lacking a column
        passed when TE's had it."""
        self.run_apply()
        rows = rows_for()
        for r in rows["this"]["RB"]:
            r.pop("b")
        out, _, _, warn, summ = self.run_apply(fast=True, now=NOW + timedelta(hours=2),
                                               fast_fn=lambda: {"this": rows["this"], "neutral": rows["neutral"]})
        self.assertFalse(summ["fast_rows"])
        self.assertTrue(any("RB: rebuilt rows lack" in x for x in summ["log"]), summ["log"])


# ---------------------------------------------------------------------------------------------- plain words
JARGON = re.compile(r"export|member|champion|ECR|recipe|registry|gsis|\bpid\b|blend|Error|Exception|\.json|\.pkl|_")


class PlainWords(Base):
    """Item 5 of the job 2 review: the page's lines carry no exception text, file or column names or jargon."""

    def collect(self):
        warn = []

        def run(**kw):
            warn.extend(self.run_apply(**kw)[3])

        def boom():
            raise OSError("store facts missing at /x/fs/part_2026.json.gz")
        run(fast=True)                                           # no copy yet
        run(rows_fn=boom)
        with mock.patch.object(BL, "_avail_gb", lambda: 1.0):
            warn.extend(BL.apply(object(), S, W, NOW, set(), values(), {}, {}, live=True, cache_dir=self.cache,
                                 switch={"WR": True}, positions=dict(POS_OF))[3])
        bad = H.ECR({"wk": {"2026-10-09": {"TE": {"zz": 1.0}, "RB": {"zz": 1.0}}}, "ros": {}, "pre": {}},
                    {"zz": "nobody"}, key_space="sleeper")
        run(ranks=bad)
        run(rows=rows_for([s for s in POS_OF if POS_OF[s] != "WR"] + ["1"]))   # one WR of six: too few
        run()                                                    # writes the copy
        write_exports(self.root, week=W - 1)                     # the weekly fit ran since
        run(fast=True)
        write_exports(self.root)
        run()
        run(fast=True, now=NOW + timedelta(hours=31))            # rebuild fails, old copy
        run(rows_fn=boom)                                        # failed full build, reads the copy
        with mock.patch.object(BM, "champion_version", lambda pos, OM=None: "cv2"):
            run()
        for wk in (W - 2, W - 4, W + 1):
            write_exports(self.root, week=wk)
            run()
        write_exports(self.root)
        rows = rows_for()
        for k in BL.KINDS:
            for p in BL.POSITIONS:
                for r in rows[k][p]:
                    r.pop("b")
        run(rows=rows)
        rows = rows_for()
        add_guards(self.root, BL.POSITIONS, guarded(rows["this"]["WR"] + rows["this"]["RB"] + rows["this"]["TE"],
                                                    band={"mean_diff": [-0.01, 0.01], "mad": [0.0, 0.01]}))
        for r in rows["this"]["WR"]:
            r["a"] = None
        with mock.patch.object(BL, "GUARD_MIN_ROWS", 1):
            run(rows=rows)
        run(fast=True, rows=rows)
        import shutil
        shutil.rmtree(BM.model_path("TE", self.root))
        run()
        warn.append(BL.fallback_line(["RB", "WR", "TE"], "failed"))            # model.blend_values' own line
        return warn

    def test_no_warning_carries_jargon(self):
        warn = self.collect()
        self.assertGreaterEqual(len(set(warn)), 20, warn)
        bad = [w for w in warn if JARGON.search(w)]
        self.assertEqual(bad, [])
        self.assertTrue(all(w.endswith(".") and w[0].isupper() for w in warn), warn)

    def test_the_scan_catches_jargon(self):
        for w in ("Model blend unavailable (OSError: x)", "RB export is 3 weeks old", "ecr_wk_l missing",
                  "champion version moved"):
            self.assertTrue(JARGON.search(w), w)


# ---------------------------------------------------------------------------------------------- with/without
class WithWithout(Base):
    """Item 2: own_model's what-ifs move to the blend's number by the blend's shift, not a ratio. Only matrix.live
    (the what-if source) is faked; with_without.compute, rows_for and the shift are the real ones."""

    def run_rows(self, blended):
        import matrix
        import with_without as WW
        import test_with_without as TW
        mv = TW.vals()
        if blended:                                              # a backup: own 0.1, the blend 1.6
            mv["11"].update(own=0.1, healthy=1.6, value=1.6, recipe="E3+s")
        players = [{"id": "11", "team": "AAA", "bye": False, "healthy_pts": mv["11"]["healthy"],
                    "exp_pts": mv["11"]["value"], "p_play": 1.0, "injury": {"status": None}}]
        ctx = SimpleNamespace(matrix_values=mv, cur=TW.team_data(TW.SHARES))
        inp = SimpleNamespace(matrix=SimpleNamespace(id_map=TW.IDS), injury_source="sleeper", season=2026,
                              sleeper_players=TW.SP)

        def run(force, only):
            out = "Out" in force.values()
            return {pid: {"healthy": (4.0 if out else 0.1) if pid == "11" else 10.0,
                          "value": (4.0 if out else 0.1) if pid == "11" else 10.0, "p_play": 1.0} for pid in only}
        with mock.patch.object(matrix, "live", lambda U, s, w, sp, only=None, force=None: (run(force, only), {})):
            model.with_without_rows(ctx, inp, 5, players, set(), [])
        self.assertTrue(WW.MIN_GAP > 0)
        return players[0]["with_without"][0]

    def test_backup_gets_sane_numbers(self):
        r = self.run_rows(True)
        self.assertAlmostEqual(r["if_plays"], 1.6)               # 0.1 + 1.5: the row's own number
        self.assertAlmostEqual(r["if_sits"], 5.5)                # 4.0 + 1.5 (a ratio gave 64)
        self.assertNotIn("row_assumes", r)                     # the row is the mix: neither number

    def test_switch_off_unchanged(self):
        r = self.run_rows(False)
        self.assertEqual((r["if_sits"], r["if_plays"]), (4.0, 0.1))

    def test_shifted_floors_at_zero_and_scales_by_the_chance(self):
        v = {"healthy": 2.0, "value": 1.0, "p_play": 0.5}
        self.assertEqual(BL.shifted(v, -3.0, True), 0.0)
        self.assertEqual(BL.shifted(v, 1.0, False), 1.5)
        self.assertEqual(BL.shifted(v, 0.0, False), 1.0)


# ---------------------------------------------------------------------------------------------- other teams
class OtherTeams(Base):
    """Item 8: every league member's board builds from the shared Ctx with the switch on; the blend runs once."""

    def test_other_teams_boards_build_with_the_switch_on(self):
        import league_boards as LB
        calls = {"n": 0}
        real = BL.apply

        def counting(*a, **k):
            calls["n"] += 1
            return real(*a, **k)
        inp = fixtures.league_inputs()
        inp.matrix = type("U", (), {"f": type("F", (), {"cache_dir": self.cache})(), "id_map": {}})()
        sw = {p: True for p in BL.POSITIONS}
        with tempfile.TemporaryDirectory() as d, mock.patch("matrix.live", side_effect=fake_live), \
                mock.patch.object(BL, "load_switch", lambda path=None: sw), \
                mock.patch.object(BL, "facts_rows", lambda *a, **k: rows_for()), \
                mock.patch.object(BL, "apply", counting), \
                mock.patch("ecr_hist.provider", lambda *a, **k: ecr()), \
                mock.patch.dict("os.environ", {"FAST_BUILD": "0"}):
            inp.all_teams = True
            ctx = model.Ctx(inp)
            owner = model.build_board(inp, ctx)
            status = LB.build_others(inp, ctx, Path(d) / "boards", 1, list(inp.warnings), 60.0, store=Path(d) / "store",
                                     log=lambda *_: None)
            other = json.loads((Path(d) / "boards" / "2.json").read_text())
        self.assertTrue(status[2]["built"], status)
        self.assertEqual(calls["n"], 1)                          # once, on the shared Ctx
        self.assertTrue(any((p.get("matrix") or {}).get("recipe") for p in owner["players"]))
        self.assertEqual([t for t in FORBIDDEN if t in json.dumps(other)], [])
        self.assertFalse(any("earlier model" in w for w in other.get("warnings", [])), other.get("warnings"))
        mine = {p["id"]: p for p in other["players"]}
        self.assertTrue(set(fixtures.RIVAL_ROSTER) & set(mine))

    def test_a_failure_is_cached_for_every_team(self):
        calls = {"n": 0}

        def boom(*a, **k):
            calls["n"] += 1
            raise RuntimeError("late failure")
        inp = fixtures.inputs()
        inp.matrix = type("U", (), {"f": type("F", (), {"cache_dir": self.cache})(), "id_map": {}})()
        ctx = SimpleNamespace(matrix_values=values(), pregame_values={}, next_values=values(h=8.0))
        with mock.patch.object(BL, "apply", boom), mock.patch.object(BL, "load_switch", lambda path=None: {"WR": True}):
            for _ in range(3):
                w = []
                model.blend_values(ctx, inp, W, NOW, set(), w)
        self.assertEqual(calls["n"], 1)
        self.assertEqual(w, ["WR numbers use the earlier model this build: the new model hit an unexpected error."])
        self.assertEqual(ctx.matrix_values, values())


# ---------------------------------------------------------------------------------------------- grader, display
class Grader(unittest.TestCase):
    def rows(self):
        out = []
        for i in range(12):
            b = i < 8
            out.append({"pos": "WR", "own_model": True, "blend": b, "own_fit": "median", "projection": 10.0,
                        "actual": 9.0 + (i % 3), "played": i != 7, "cluster": f"c{i // 2}", "week": 13,
                        "sleeper": None, "healthy_pts": 10.0 if b else None, "own_pts": 12.0})
        return out

    def test_blend_rows_leave_the_own_model_buckets(self):
        import grade_ledger as G
        g = G.grade(self.rows())["by_model"]["WR"]
        self.assertEqual(g["blend"]["n"], 8)
        self.assertEqual(g["own_model"]["n"], 4)
        self.assertEqual(g["own_model (median)"]["n"], 4)       # not 12

    def test_lean_graded_apart_and_old_entries_still_grade(self):
        """Review S2: rows with the lean's weight grade the leaned number against the one before it; rows from
        entries without the fields (before they were recorded) are left out of that table and grade as before."""
        import grade_ledger as G
        rows = self.rows()
        for i, r in enumerate(rows[:4]):
            r.update(lean=0.25, median_raw=11.0)        # leaned from 11 to the published 10
        g = G.grade(rows)
        lv = g["lean_vs_raw"]["WR"]
        hit = [r for r in rows[:4] if r["played"]]
        self.assertEqual(lv["n"], len(hit))
        self.assertAlmostEqual(lv["mae_raw"], round(sum(abs(11.0 - r["actual"]) for r in hit) / len(hit), 2))
        self.assertAlmostEqual(lv["mae_leaned"], round(sum(abs(10.0 - r["actual"]) for r in hit) / len(hit), 2))
        self.assertEqual(g["by_model"]["WR"]["blend"]["n"], 8)
        self.assertEqual(G.grade(self.rows())["lean_vs_raw"], {})        # old entries: no table, still graded
        md = G.markdown({"grade": g, "season": 2026, "built_at": "x", "ledger_source": "x", "evidence": [],
                         "jumps": [], "rows": [], "sleeper_note": "", "pending": [], "decisions": {}, "findings": []})
        self.assertIn("The line lean on its own", md)
        e = {"name": "X", "pos": "WR", "team": "A", "opp": "B", "kickoff_utc": "2026-11-29T18:00:00Z",
             "exp_pts": 9.0, "healthy_pts": 9.0, "p_play": 1.0, "published_at": "2026-11-29T16:00:00Z",
             "frozen": True, "own_model": "blend", "recipe": "E4+s"}
        from datetime import datetime, timezone
        now = datetime(2026, 12, 2, tzinfo=timezone.utc)
        for extra in ({}, {"lean": 0.1, "median_raw": 9.4}):
            rs, _ = G.player_rows(2026, 12, {"players": {"x": {**e, **extra}}}, {"x": {"gp": 1, "rec": 3}},
                                  {"rec": 1.0}, now)
            self.assertEqual((rs[0]["lean"], rs[0]["median_raw"]), (extra.get("lean"), extra.get("median_raw")))

    def test_blend_against_own_on_the_same_rows(self):
        import grade_ledger as G
        b = G.grade(self.rows())["blend_vs_own"]["WR"]
        played = [r for r in self.rows() if r["blend"] and r["played"]]
        self.assertEqual(b["n"], len(played))
        self.assertAlmostEqual(b["mae_blend"], round(sum(abs(10.0 - r["actual"]) for r in played) / len(played), 2))
        self.assertAlmostEqual(b["mae_own"], round(sum(abs(12.0 - r["actual"]) for r in played) / len(played), 2))
        self.assertGreater(b["diff"], 0)                         # the blend closer here
        md = G.markdown({"grade": G.grade(self.rows()), "season": 2026, "built_at": "x", "ledger_source": "x",
                         "evidence": [], "jumps": [], "rows": [], "sleeper_note": "", "pending": [], "decisions": {},
                         "findings": []})
        self.assertIn("The blend against our own model", md)


class DisplayStrip(unittest.TestCase):
    def test_challenger_rows_lose_their_raw_input_lists(self):
        b = {"wrap": {"challengers": {"table": [{"pos": "RB", "challenger": "-expert_weekly",
                                                 "change": "remove ecr_wk_l, ecr_wk_inv", "gain_pct": 0.1}],
                                      "shadow": [{"pos": "WR", "change": "remove om_rb_esh"}]}}}
        pub = json.dumps(public_board(b))
        for t in ("ecr_wk_l", "om_rb_esh", "\"change\""):
            self.assertNotIn(t, pub)
        self.assertIn("-expert_weekly", pub)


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


class StaleSourceWarning(unittest.TestCase):
    def test_facts_rows_warns_on_the_page_when_a_late_source_stopped_updating(self):
        """The freshness check's lines (fs_build.stale_warnings) must reach the page's warnings: without this
        call a source that stops updating only shifts its windows back and nothing says so."""
        import inspect
        src = inspect.getsource(BL.facts_rows)
        i, j = src.index("fs_build.load("), src.index("live_rows(")
        between = src[i:j]
        self.assertIn("fs_build.stale_warnings(facts)", between)
        self.assertIn("rep.warn(line)", between)
