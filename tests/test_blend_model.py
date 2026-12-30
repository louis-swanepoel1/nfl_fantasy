"""The blend scorer (scripts/blend_model.py), standard library only: hand-built exports with every member kind and
recipe, missing values, the rank fallback, version and column refusals, the rank dating rule, determinism. Runs
with numpy hidden. The training job's own checks (scripts/train_blend.py) skip where numpy is missing."""
from __future__ import annotations

import copy
import gzip
import json
import math
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import blend_model as BM  # noqa: E402
import ecr_hist as H  # noqa: E402

try:
    import numpy  # noqa: F401
    HAVE_NP = True
except ImportError:
    HAVE_NP = False
try:
    import numpy  # noqa: F401,F811
    import scipy  # noqa: F401
    HAVE_NUMPY = True
except ImportError:
    HAVE_NUMPY = False


sys.path.insert(0, str(Path(__file__).resolve().parent))  # tests/assets_skip.py
from assets_skip import needs_assets  # noqa: E402  (private assets: skip with the reason when absent)


def load_(src, **kw):
    """BM.load for history-row checks (no build week)."""
    kw.setdefault("build", None)
    return BM.load(src, **kw)


def linear(cols, b=1.0, calib=None, player=None):
    m = {"kind": "linear", "b": b, "clip": 6.0, "cols": cols, "calib": calib}
    if player:
        m["player"] = player
    return m


def champion(names, beta, beta_mean):
    n = len(names)
    return {"kind": "champion", "names": names, "mu": [0.0] * n, "sd": [1.0] * n, "beta": beta,
            "beta_mean": beta_mean, "calib": None, "qb_layer": False}


# one tree on `a`: a <= 0.5 -> 1.0 else 3.0; a gap goes right; a second tree on `b` with no missing direction
TREES = {"kind": "trees", "init": 0.0, "cols": ["a", "b"],
         "trees": [[[0, 0.5, False, 1, 2], [-1, 1.0], [-1, 3.0]],
                   [[1, -0.25, None, 1, 2], [-1, 0.5], [-1, -0.5]]]}
RANK = {"kind": "rank", "b": 10.0, "clip": 6.0, "knots": [math.log(2.0)], "esh": False,
        "cols": [["ecr_wk_l", 0.0, 0.0, 1.0, -2.0], ["ecr_wk_l>2", 0.0, 0.0, 1.0, 0.0],
                 ["ecr_wk_na", 0.0, 0.0, 1.0, -3.0]]}


def te_export(**kw):
    exp = {"format": BM.FORMAT, "pos": "TE", "season": 2026, "week": 8, "columns": ["a", "b", "c", "om_g", "om_lead"],
           "registry_hash": "reg1", "store_manifest": "man1", "champion_version": "cv1",
           "members": {"champ": champion(["c"], [2.0, 1.0], [3.0, 1.0]),
                       "L2": linear([["a", 0.25, 0.0, 2.0, 4.0], ["b", 0.0, 1.0, 1.0, -1.0]]),
                       "M1": TREES, "R3m": RANK},
           "recipes": {"this_week": {"ranked": {"kind": "mean", "members": ["champ", "L2", "M1", "R3m"], "shift": 0.5,
                                                "series": "R3"},
                                     "unranked": {"kind": "mean", "members": ["champ", "L2", "M1"], "shift": -0.2,
                                                  "series": "E6"}},
                       "later": {"kind": "mean", "members": ["champ", "L2", "M1"], "shift": -0.2, "series": "E6"}}}
    exp.update(kw)
    return exp


def rb_export():
    """Stack recipe, a credibility member on L2, a player-effects linear member."""
    exp = te_export(pos="RB")
    exp["columns"] = exp["columns"] + ["om_yrs", "vol"]
    m = exp["members"]
    m["H1"] = linear([["a", 0.0, 0.0, 1.0, 1.0]], b=2.0,
                     player={"intercept": {"p1": 0.5}, "slope": {"p1": 2.0}, "slope_col": ["vol", 1.0, 2.0]})
    m["A4"] = {"kind": "credibility", "base": "L2", "band_col": "om_yrs", "band_fill": 3.0, "band_edges": [1.0, 3.0],
               "k": {"0": None, "1": None, "2": [10.0, 0.5]}, "state": {"p1": [6.0, 2.0]}}
    stack = {"kind": "stack", "members": ["champ", "L2", "H1"], "splits": ["lead", "early", "low"],
             "weights": [[[1.0, 0.0, 0.0], [0.0, 1.0, 0.0]], [[0.0, 0.0, 1.0], [0.5, 0.5, 0.0]],
                         [[0.2, 0.3, 0.5], [1.0, 0.0, 0.0]]], "shift": 0.1, "series": "E3"}
    ranked = dict(stack, members=["champ", "L2", "H1", "R3m"], series="R3",
                  weights=[[[0.25] * 4, [0.25] * 4], [[0.25] * 4, [0.25] * 4], [[0.0, 0.0, 0.0, 1.0], [0.25] * 4]])
    exp["recipes"]["this_week"] = {"ranked": ranked, "unranked": stack}
    return exp


ROW = {"pid": "p1", "a": 1.0, "b": 0.0, "c": 4.0}


class TestMembers(unittest.TestCase):
    def setUp(self):
        self.m = load_(te_export())

    def test_linear_by_hand_fill_and_clip(self):
        L2 = te_export()["members"]["L2"]
        # 1 + 4 * (1 - 0) / 2 - 1 * (0 - 1) / 1 = 4
        self.assertAlmostEqual(BM.score_linear(L2, {"a": 1.0, "b": 0.0}), 4.0, places=12)
        # a missing -> fill 0.25: 1 + 4 * 0.125 + 1 = 2.5
        self.assertAlmostEqual(BM.score_linear(L2, {"a": None, "b": 0.0}), 2.5, places=12)
        # z clipped at +6: a = 100 -> 1 + 4 * 6 + 1 = 26
        self.assertAlmostEqual(BM.score_linear(L2, {"a": 100.0, "b": 0.0}), 26.0, places=12)
        # floored at 0
        self.assertEqual(BM.score_linear(L2, {"a": -100.0, "b": 0.0}), 0.0)

    def test_nan_and_infinity_read_as_missing(self):
        for bad in (float("nan"), float("inf"), -float("inf"), None, "x"):
            o = self.m.score([dict(ROW, a=bad)])["p1"]
            self.assertAlmostEqual(o["members"]["L2"], 1 + 4 * 0.125 + 1, places=12, msg=repr(bad))
            self.assertEqual(o["members"]["M1"], 3.0 - 0.5, msg=repr(bad))   # gap -> right (3.0); b=0 -> right (-0.5)

    def test_trees_missing_direction(self):
        self.assertEqual(BM.score_trees(TREES, {"a": 0.5, "b": -0.25}), 1.5)
        self.assertEqual(BM.score_trees(TREES, {"a": 0.6, "b": -0.2}), 2.5)
        # b missing with no missing direction reads as 0: 0 <= -0.25 is false -> right (-0.5)
        self.assertEqual(BM.score_trees(TREES, {"a": 0.6, "b": None}), 2.5)
        self.assertEqual(BM.score_trees(TREES, {"a": None, "b": -1.0}), 3.5)

    def test_store_columns_rounded_to_float32(self):
        """0.5000000001 is 0.5 in float32: it goes left, as the tree saw it in training."""
        o = self.m.score([dict(ROW, a=0.5000000001)])["p1"]
        self.assertEqual(o["members"]["M1"], 1.0 - 0.5)
        o = self.m.score([dict(ROW, a=0.50001)])["p1"]
        self.assertEqual(o["members"]["M1"], 3.0 - 0.5)

    def test_champion_median_and_mean(self):
        o = self.m.score([ROW])["p1"]
        self.assertAlmostEqual(o["members"]["champ"], 2.0 + 4.0, places=12)
        self.assertAlmostEqual(o["champ_mean"], 3.0 + 4.0, places=12)

    def test_calibration_knots(self):
        cal = {"mode": "interp", "knots": [[2.0, 3.0], [6.0, 5.0]]}
        L = linear([["a", 0.0, 0.0, 10.0, 10.0]], b=0.0, calib=cal)              # v = a (no clip)
        self.assertAlmostEqual(BM.score_linear(L, {"a": 4.0}), 4.0, places=12)     # between knots: 3 + 2 * 2/4
        self.assertAlmostEqual(BM.score_linear(L, {"a": 1.0}), 2.0, places=12)     # below: + (3 - 2)
        self.assertAlmostEqual(BM.score_linear(L, {"a": 8.0}), 7.0, places=12)     # above: - 1

    def test_calibration_step_mode_json_keys(self):
        cal = {"mode": "step", "offsets": {"2": 1.5}}                               # bin 2 = [5, 7)
        L = linear([["a", 0.0, 0.0, 1.0, 1.0]], b=0.0, calib=cal)
        self.assertAlmostEqual(BM.score_linear(L, {"a": 6.0}), 7.5, places=12)
        self.assertAlmostEqual(BM.score_linear(L, {"a": 4.0}), 4.0, places=12)


class TestRecipes(unittest.TestCase):
    def test_ranked_mean_shift_and_mean(self):
        m = load_(te_export())
        row = dict(ROW, ecr_wk_l=math.log(3.0), ecr_wk_na=0.0)
        o = m.score([row])["p1"]
        r3 = 10.0 - 2.0 * math.log(3.0)
        blend = (6.0 + 4.0 + 2.5 + r3) / 4
        self.assertEqual(o["recipe"], "ranked")
        self.assertAlmostEqual(o["members"]["R3m"], r3, places=12)
        self.assertAlmostEqual(o["unshifted"], blend, places=12)
        self.assertAlmostEqual(o["median"], blend + 0.5, places=12)
        self.assertAlmostEqual(o["mean"], blend + (7.0 - 6.0), places=12)
        # later weeks: the rank-free recipe even with a rank
        self.assertAlmostEqual(o["later"]["median"], (6.0 + 4.0 + 2.5) / 3 - 0.2, places=12)

    def test_missing_rank_takes_the_rank_free_recipe(self):
        m = load_(te_export())
        o = m.score([dict(ROW, ecr_wk_l=None, ecr_wk_na=None)])["p1"]
        self.assertIsNone(o["members"]["R3m"])
        self.assertEqual(o["recipe"], "unranked")
        self.assertAlmostEqual(o["median"], (6.0 + 4.0 + 2.5) / 3 - 0.2, places=12)
        o2 = m.score([dict(ROW, ecr_wk_l=float("nan"))])["p1"]
        self.assertEqual(o2["recipe"], "unranked")

    def test_floors(self):
        exp = te_export()
        exp["members"]["champ"] = champion(["c"], [20.0, 0.0], [-5.0, 0.0])   # mean far under the median
        exp["recipes"]["later"]["shift"] = -50.0
        m = load_(exp)
        o = m.score([dict(ROW, c=1.0)], recipe="later")["p1"]
        self.assertEqual(o["median"], 0.0)
        self.assertEqual(o["mean"], 0.0)

    def test_stack_splits_by_hand(self):
        import own_model as OM
        m = load_(rb_export())
        row = dict(ROW, om_lead=1.0, om_g=2.0, om_yrs=5.0, vol=3.0)
        o = m.score([row])["p1"]
        champ, l2 = 6.0, 4.0
        h1 = 2.0 + 1.0 + 0.5 + 2.0 * (3.0 - 1.0) / 2.0
        self.assertAlmostEqual(o["members"]["H1"], h1, places=12)
        lead = OM.value(row, "om_lead") >= 0.5
        early = OM.value(row, "om_g") < 4
        self.assertTrue(lead and early)
        parts = [champ, h1, 1.0 * champ]           # lead: champ; early: H1; low (champ 6 is not < 6): champ
        self.assertAlmostEqual(o["unshifted"], sum(parts) / 3, places=12)
        self.assertAlmostEqual(o["median"], sum(parts) / 3 + 0.1, places=12)
        self.assertEqual(o["recipe"], "unranked")
        # a back who is not the lead, past week 4, with a low champion number
        row2 = dict(ROW, c=-1.0, om_lead=0.0, om_g=9.0, om_yrs=5.0, vol=3.0)
        o2 = m.score([row2])["p1"]
        c2 = 1.0
        parts2 = [l2, 0.5 * c2 + 0.5 * l2, 0.2 * c2 + 0.3 * l2 + 0.5 * h1]
        self.assertAlmostEqual(o2["unshifted"], sum(parts2) / 3, places=12)

    def test_credibility(self):
        m = load_(rb_export())
        row = dict(ROW, om_yrs=5.0, vol=3.0)
        a4 = m.score([row])["p1"]["members"]["A4"]
        self.assertAlmostEqual(a4, 4.0 + 2.0 / 12.0 * (6.0 / 2.0 - 0.5), places=12)
        # band 1 (2 years) has no constant: the base; an unknown player: the base; a gap reads 3.0 (band 1)
        self.assertEqual(m.score([dict(row, om_yrs=2.0)])["p1"]["members"]["A4"], 4.0)
        self.assertEqual(m.score([dict(row, pid="p9")])["p9"]["members"]["A4"], 4.0)
        self.assertEqual(m.score([dict(row, om_yrs=None)])["p1"]["members"]["A4"], 4.0)

    def test_champion_override(self):
        m = load_(te_export())
        o = m.score([ROW], champ={"p1": (2.0, 2.5)})["p1"]
        self.assertEqual(o["members"]["champ"], 2.0)
        self.assertAlmostEqual(o["mean"], (2.0 + 4.0 + 2.5) / 3 + 0.5, places=12)


class TestRefusals(unittest.TestCase):
    def test_versions_and_columns(self):
        exp = te_export()
        load_(exp, expect={"registry_hash": "reg1", "store_manifest": "man1", "champion_version": "cv1",
                             "columns": exp["columns"] + ["extra"], "pos": "TE"})
        for exp2, kw in ((exp, {"registry_hash": "reg2"}), (exp, {"store_manifest": "x"}),
                         (exp, {"champion_version": "cv2"}), (exp, {"columns": ["a", "b"]}), (exp, {"pos": "RB"}),
                         (dict(exp, format=99), {}), (dict(exp, pos="QB"), {})):
            with self.assertRaises(BM.ExportMismatch, msg=str(kw)):
                load_(exp2, expect=kw)

    def test_current_champion_version(self):
        exp = te_export(champion_version="stale")
        with self.assertRaises(BM.ExportMismatch):
            load_(exp, expect={"champion_version": "current"})
        load_(te_export(champion_version=BM.champion_version("TE")), expect={"champion_version": "current"})

    def test_inconsistent_exports(self):
        exp = te_export()
        exp["columns"] = ["a", "c"]                         # L2 and M1 read b
        with self.assertRaises(BM.ExportMismatch):
            load_(exp)
        exp = te_export()
        exp["recipes"]["later"]["members"] = ["champ", "L9"]
        with self.assertRaises(BM.ExportMismatch):
            load_(exp)
        exp = te_export()
        del exp["recipes"]["later"]
        with self.assertRaises(BM.ExportMismatch):
            load_(exp)

    def test_saved_folder_round_trip_and_bytes(self):
        with tempfile.TemporaryDirectory() as d:
            f = BM.save(te_export(), Path(d, "blend_TE"))
            self.assertEqual(sorted(x.name for x in f.iterdir()),
                             ["L2.json", "M1.json", "R3m.json", "champ.json", "export.json"])
            first = {x.name: x.read_bytes() for x in f.iterdir()}
            self.assertEqual(json.dumps(BM._read(f), sort_keys=True), json.dumps(te_export(), sort_keys=True))
            self.assertEqual(load_(f).score([ROW])["p1"]["median"], load_(te_export()).score([ROW])["p1"]["median"])
            BM.save(json.loads(json.dumps(te_export())), f)                     # same export: same bytes
            self.assertEqual({x.name: x.read_bytes() for x in f.iterdir()}, first)
            self.assertNotIn(b"\x1f\x8b", first["M1.json"][:2])               # uncompressed: git deltas it
            exp = te_export()
            del exp["members"]["R3m"]
            exp["recipes"]["this_week"] = exp["recipes"]["later"]
            BM.save(exp, f)                                                    # a member dropped: its file goes
            self.assertFalse(Path(f, "R3m.json").exists())

    def test_saved_folder_integrity(self):
        with tempfile.TemporaryDirectory() as d:
            f = BM.save(te_export(), Path(d, "blend_TE"))
            raw = Path(f, "L2.json").read_bytes()
            Path(f, "L2.json").write_bytes(raw.replace(b'"b":1.0', b'"b":2.0'))  # a member from another fit
            with self.assertRaises(BM.ExportMismatch):
                load_(f)
            Path(f, "L2.json").unlink()
            with self.assertRaises(BM.ExportMismatch):
                load_(f)

    def test_load_from_gzip_file(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d, "blend_TE.json.gz")
            p.write_bytes(gzip.compress(json.dumps(te_export()).encode()))
            self.assertEqual(load_(p).score([ROW])["p1"]["later"]["median"], load_(te_export()).score([ROW])["p1"]["later"]["median"])


class TestBuildWeek(unittest.TestCase):
    """te_export() is fitted for 2026 week 8 (graded rows before week 8)."""

    def test_build_week_required(self):
        with self.assertRaisesRegex(TypeError, r"build=\(season, week\)"):
            BM.load(te_export())

    def test_same_week_and_next_week_load_quietly(self):
        for w in (8, 9):
            warn = []
            m = BM.load(te_export(), build=(2026, w), warnings=warn)
            self.assertEqual(warn, [])
            self.assertEqual(m.warnings, [])

    def test_in_sample_export_refused(self):
        for w in (7, 2):            # a --replay build of an earlier week: the export's rows include it
            with self.assertRaises(BM.ExportMismatch, msg=w):
                BM.load(te_export(), build=(2026, w))

    def test_other_season_refused(self):
        for b in ((2027, 1), (2025, 12)):
            with self.assertRaises(BM.ExportMismatch, msg=b):
                BM.load(te_export(), build=b)

    def test_stale_export_warns(self):
        warn = []
        m = BM.load(te_export(), build=(2026, 10), warnings=warn)
        self.assertEqual(len(warn), 1)
        self.assertIn("2 weeks old", warn[0])
        self.assertEqual(m.warnings, warn)

    def test_score_checks_the_build_too(self):
        m = BM.load(te_export(), build=(2026, 8))
        with self.assertRaises(BM.ExportMismatch):
            m.score([ROW], build=(2026, 6))
        o = m.score([ROW], build=(2026, 11))
        self.assertEqual(len(o.warnings), 1)
        self.assertEqual(m.score([ROW], build=(2026, 8)).warnings, [])


class TestRanks(unittest.TestCase):
    """The rank member's inputs: the latest weekly scrape dated strictly before the game's date (and the build's)."""

    def ecr(self):
        packed = {"wk": {"2026-11-05": {"RB": {"f1": 2.0, "f2": 1.0, "f3": 9.0}},
                         "2026-11-08": {"RB": {"f1": 1.0, "f2": 2.0}}}, "ros": {}, "pre": {}}
        return H.ECR(packed, {"f1": "p1", "f2": "p2", "f3": "p3"})

    def rows(self, gameday):
        return [{"pid": p, "season": 2026, "week": 10, "team": "KC", "gameday": gameday} for p in ("p1", "p2", "p3")]

    def test_scrape_on_game_day_never_used(self):
        rows = BM.add_ranks(self.rows("2026-11-08"), self.ecr(), "RB")
        self.assertAlmostEqual(rows[0]["ecr_wk_l"], math.log(2.0))           # the 5th's rank (2nd), not the 8th's
        self.assertAlmostEqual(rows[1]["ecr_wk_l"], math.log(1.0))

    def test_scrape_after_game_day_never_used(self):
        rows = BM.add_ranks(self.rows("2026-11-06"), self.ecr(), "RB")
        self.assertAlmostEqual(rows[0]["ecr_wk_l"], math.log(2.0))

    def test_day_after_scrape_used(self):
        rows = BM.add_ranks(self.rows("2026-11-09"), self.ecr(), "RB")
        self.assertAlmostEqual(rows[0]["ecr_wk_l"], math.log(1.0))
        self.assertEqual(rows[2]["ecr_wk_na"], 1.0)                          # p3 not on the newer page

    def test_build_date_bounds_too(self):
        rows = BM.add_ranks(self.rows("2026-11-09"), self.ecr(), "RB", now="2026-11-08T16:10:00Z")
        self.assertAlmostEqual(rows[0]["ecr_wk_l"], math.log(2.0))

    def test_no_usable_scrape(self):
        rows = BM.add_ranks(self.rows("2026-11-05"), self.ecr(), "RB")       # nothing before the 5th
        self.assertTrue(all(r["ecr_wk_l"] is None and r["om_rb_esh"] is None for r in rows))
        rows = BM.add_ranks(self.rows("2026-11-20"), self.ecr(), "RB")       # 12 days: past MAX_AGE
        self.assertTrue(all(r["ecr_wk_l"] is None for r in rows))
        rows = BM.add_ranks(self.rows("2026-11-09"), None, "RB")
        self.assertTrue(all(r["ecr_wk_l"] is None for r in rows))

    def test_optional_freshness_gate(self):
        rows = BM.add_ranks(self.rows("2026-11-09"), self.ecr(), "RB", now="2026-11-08T16:10:00Z", max_age_days=3)
        self.assertTrue(all(r["ecr_wk_l"] is None for r in rows))          # the 5th's scrape is 4 days old
        rows = BM.add_ranks(self.rows("2026-11-08"), self.ecr(), "RB", max_age_days=3)
        self.assertAlmostEqual(rows[0]["ecr_wk_l"], math.log(2.0))           # 3 days: kept

    def test_backfield_share(self):
        rows = BM.add_ranks(self.rows("2026-11-07"), self.ecr(), "RB")
        inv = [0.5, 1.0, 1.0 / 3.0]                               # ordinal ranks 2, 1, 3
        for r, v in zip(rows, inv):
            self.assertAlmostEqual(r["om_rb_esh"], v / sum(inv))

    def test_kickoff_date_eastern(self):
        self.assertEqual(BM.game_date({"kickoff_utc": "2026-11-10T01:15:00Z"}), "2026-11-09")   # Monday night
        self.assertEqual(BM.game_date({"kickoff_utc": "2026-11-08T14:30:00Z"}), "2026-11-08")   # London
        self.assertEqual(BM.rank_before({"gameday": "2026-11-09"}, "2026-11-12T00:00:00+00:00"), "2026-11-09")


class TestScrapeInHand(unittest.TestCase):
    """A scrape counts from when a build first had it (the ledger's first_seen), not from the day after its date;
    the game-date rule (scrape dated strictly before the game's date) stays."""

    def ecr(self, seen_fri=None, seen_sun=None):
        packed = {"wk": {"2026-11-03": {"RB": {"f1": 2.0, "f2": 1.0}}}, "ros": {}, "pre": {}}
        e = H.ECR(packed, {"f1": "p1", "f2": "p2"}, key_space="sleeper")
        e.add("wk", "2026-11-06", "RB", {"p1": 1.0, "p2": 2.0}, seen=seen_fri)    # Friday's scrape
        e.add("wk", "2026-11-08", "RB", {"p1": 2.0, "p2": 1.0}, seen=seen_sun)    # Sunday's
        return e

    def rows(self):
        return [{"pid": p, "season": 2026, "week": 10, "team": "KC", "gameday": "2026-11-08"} for p in ("p1", "p2")]

    def test_friday_evening_build_gets_fridays_scrape(self):
        rows = BM.add_ranks(self.rows(), self.ecr(seen_fri="2026-11-06T14:05:00Z"), "RB", now="2026-11-06T22:10:00Z")
        self.assertAlmostEqual(rows[0]["ecr_wk_l"], 0.0)                     # Friday's rank 1
        rows = BM.add_ranks(self.rows(), self.ecr(seen_fri="2026-11-06T14:05:00Z"), "RB", now="2026-11-06T12:00:00Z")
        self.assertAlmostEqual(rows[0]["ecr_wk_l"], math.log(2.0))           # not seen yet: Tuesday's

    def test_without_a_sighting_the_day_after(self):
        rows = BM.add_ranks(self.rows(), self.ecr(), "RB", now="2026-11-06T22:10:00Z")
        self.assertAlmostEqual(rows[0]["ecr_wk_l"], math.log(2.0))
        rows = BM.add_ranks(self.rows(), self.ecr(), "RB", now="2026-11-07T04:10:00Z")
        self.assertAlmostEqual(rows[0]["ecr_wk_l"], 0.0)

    def test_game_date_rule_stays(self):
        e = self.ecr(seen_fri="2026-11-06T14:05:00Z", seen_sun="2026-11-08T09:00:00Z")
        rows = BM.add_ranks(self.rows(), e, "RB", now="2026-11-08T16:10:00Z")
        self.assertAlmostEqual(rows[0]["ecr_wk_l"], 0.0)                     # Friday's, never game day's
        nxt = [dict(r, gameday="2026-11-09") for r in self.rows()]             # a Monday game: Sunday's is in hand
        rows = BM.add_ranks(nxt, e, "RB", now="2026-11-08T16:10:00Z")
        self.assertAlmostEqual(rows[0]["ecr_wk_l"], math.log(2.0))

    def test_earliest_sighting_kept(self):
        e = self.ecr(seen_fri="2026-11-06T20:00:00Z")
        e.add("wk", "2026-11-06", "RB", {"p1": 1.0}, seen="2026-11-06T14:00:00Z")
        e.add("wk", "2026-11-06", "RB", {"p1": 1.0}, seen="2026-11-07T14:00:00Z")
        self.assertEqual(e.seen[("wk", "RB", "2026-11-06")], "2026-11-06T14:00:00Z")

    @needs_assets("data/training/ecr_hist.json.gz")
    def test_provider_reads_first_seen(self):
        with tempfile.TemporaryDirectory() as d:          # 2030: no history scrape near it
            led = Path(d, "ledger", "2030")
            led.mkdir(parents=True)
            (led / "signals_week_10.json").write_text(json.dumps({"ecr": {"2030-11-08": {
                "first_seen": "2030-11-08T14:05:00Z", "ranks": {"p1": ["RB", 1.0, None], "p2": ["RB", 2.0, None]}}}}))
            e = H.provider(cache_dir=Path(d), ledger_dir=Path(d, "ledger"))
            self.assertEqual(e.key_space, "sleeper")
            self.assertEqual(e.seen[("wk", "RB", "2030-11-08")], "2030-11-08T14:05:00Z")
            rows = [{"pid": p, "season": 2030, "week": 10, "team": "KC", "gameday": "2030-11-10"} for p in ("p1", "p2")]
            out = BM.add_ranks(copy.deepcopy(rows), e, "RB", now="2030-11-08T22:10:00Z")
            self.assertAlmostEqual(out[0]["ecr_wk_l"], 0.0)
            out = BM.add_ranks(copy.deepcopy(rows), e, "RB", now="2030-11-08T12:10:00Z")
            self.assertIsNone(out[0]["ecr_wk_l"])


class TestRankKey(unittest.TestCase):
    """A key in the wrong id space must not read as "not on the page" for everyone (the ranked recipe with the rank
    member at its floor): the coverage guard switches ranks off for the call and warns."""

    def ecr(self):
        # ten backs on the 5th's page, keyed (after the id map) by Sleeper-style ids s0..s9
        packed = {"wk": {"2026-11-05": {"RB": {f"f{i}": float(i + 1) for i in range(10)}}}, "ros": {}, "pre": {}}
        return H.ECR(packed, {f"f{i}": f"s{i}" for i in range(10)}, key_space="sleeper")

    def rows(self, n=12):
        return [{"pid": f"g{i}", "sid": f"s{i}", "season": 2026, "week": 10, "team": "KC" if i < 6 else "BUF",
                 "gameday": "2026-11-08"} for i in range(n)]

    def test_wrong_key_space_falls_back_to_rank_free_and_warns(self):
        warn = []
        rows = BM.add_ranks(self.rows(), self.ecr(), "RB", warnings=warn)      # default key: the gsis pid
        self.assertTrue(rows.coverage["fallback"])
        self.assertEqual(rows.coverage["matched"], 0)
        self.assertTrue(all(r[c] is None for r in rows for c in ("ecr_wk_l", "ecr_wk_na", "ecr_wk_inv", "om_rb_esh")))
        self.assertEqual(len(warn), 1)
        self.assertIn("rank-free", warn[0])
        self.assertEqual(rows.warnings, warn)
        o = load_(rb_export()).score([dict(r, a=1.0, b=0.0, c=4.0) for r in rows])
        self.assertTrue(all(v["recipe"] == "unranked" for v in o.values()))

    def test_right_key_space_keeps_not_on_the_page(self):
        rows = BM.add_ranks(self.rows(), self.ecr(), "RB", key=lambda r: r["sid"])
        self.assertFalse(rows.coverage["fallback"])
        self.assertEqual(rows.warnings, [])
        self.assertEqual(rows.coverage["matched"], 10)
        self.assertAlmostEqual(rows[0]["ecr_wk_l"], 0.0)
        # s10, s11 are not on a page that exists: a legitimate "not on the page" (the ranked recipe)
        self.assertEqual(rows[10]["ecr_wk_na"], 1.0)
        self.assertAlmostEqual(rows[11]["ecr_wk_l"], math.log(H.CAP["RB"]))

    def test_low_share_falls_back_and_threshold_edges(self):
        ecr = self.ecr()
        # 2 of 10 keyed rows on the page (20%): off
        rows = [dict(r, sid=(r["sid"] if i < 2 else f"x{i}")) for i, r in enumerate(self.rows(10))]
        self.assertTrue(BM.add_ranks(rows, ecr, "RB", key=lambda r: r["sid"]).coverage["fallback"])
        # 3 of 10 (30%): kept
        rows = [dict(r, sid=(r["sid"] if i < 3 else f"x{i}")) for i, r in enumerate(self.rows(10))]
        self.assertFalse(BM.add_ranks(rows, ecr, "RB", key=lambda r: r["sid"]).coverage["fallback"])
        # a small call (3 rows) with no match at all: off; 1 of 3 matched: kept
        rows = [dict(r, sid=f"x{i}") for i, r in enumerate(self.rows(3))]
        self.assertTrue(BM.add_ranks(rows, ecr, "RB", key=lambda r: r["sid"]).coverage["fallback"])
        rows = [dict(r, sid=(r["sid"] if i == 0 else f"x{i}")) for i, r in enumerate(self.rows(3))]
        self.assertFalse(BM.add_ranks(rows, ecr, "RB", key=lambda r: r["sid"]).coverage["fallback"])

    def test_no_key_is_missing_not_unranked(self):
        rows = self.rows()
        rows[0]["sid"] = None
        out = BM.add_ranks(rows, self.ecr(), "RB", key=lambda r: r["sid"])
        self.assertIsNone(out[0]["ecr_wk_l"])
        self.assertIsNone(out[0]["ecr_wk_na"])
        self.assertEqual(out.coverage["no_key"], 1)
        self.assertEqual(len(out.warnings), 1)
        self.assertAlmostEqual(out[1]["ecr_wk_l"], math.log(2.0))

    def test_provider_and_research_key_spaces_are_stated(self):
        self.assertEqual(self.ecr().key_space, "sleeper")
        import inspect
        self.assertIn('key_space="sleeper"', inspect.getsource(H.provider))


class TestStateIds(unittest.TestCase):
    """The per-player state (A4, H1) is keyed by the store's gsis id: rows keyed otherwise must not quietly score
    every player as unknown."""

    def export(self):
        exp = rb_export()
        exp["members"]["A4"]["state"] = {f"g{i}": [6.0, 2.0] for i in range(10)}
        exp["members"]["H1"]["player"]["intercept"] = {f"g{i}": 0.5 for i in range(10)}
        exp["members"]["H1"]["player"]["slope"] = {}
        return exp

    def rows(self, ids):
        return [dict(ROW, pid=p, om_yrs=5.0, vol=1.0) for p in ids]

    def test_state_used_when_ids_match(self):
        o = load_(self.export()).score(self.rows([f"g{i}" for i in range(10)]))
        self.assertEqual(o.warnings, [])
        self.assertAlmostEqual(o["g0"]["members"]["A4"], 4.0 + 2.0 / 12.0 * (3.0 - 0.5), places=12)
        self.assertAlmostEqual(o["g0"]["members"]["H1"], 2.0 + 1.0 + 0.5, places=12)

    def test_wrong_id_space_scores_unknown_players_and_warns(self):
        warn = []
        ids = [f"g{i}" for i in range(2)] + [f"s{i}" for i in range(8)]       # 2 of 10 known: under 30%
        o = load_(self.export()).score(self.rows(ids), warnings=warn)
        self.assertEqual(len(warn), 1)
        self.assertEqual(o.warnings, warn)
        self.assertTrue(o.checks["state"]["state_off"])
        self.assertEqual(o["g0"]["members"]["A4"], 4.0)                    # the base, as for an unknown player
        self.assertAlmostEqual(o["g0"]["members"]["H1"], 3.0, places=12)    # no intercept
        o = load_(self.export()).score(self.rows(["s1", "s2", "s3"]))     # a small call, none known
        self.assertEqual(len(o.warnings), 1)

    def test_some_unknown_players_are_normal(self):
        ids = [f"g{i}" for i in range(3)] + [f"rookie{i}" for i in range(7)]   # 30%: kept
        o = load_(self.export()).score(self.rows(ids))
        self.assertEqual(o.warnings, [])
        self.assertAlmostEqual(o["g0"]["members"]["H1"], 3.5, places=12)
        self.assertAlmostEqual(o["rookie0"]["members"]["H1"], 3.0, places=12)


class TestRankedRule(unittest.TestCase):
    def test_caller_rule_chooses_the_recipe_per_row(self):
        m = load_(te_export())
        rows = [dict(ROW, pid="p1", ecr_wk_l=math.log(3.0), ecr_wk_na=0.0, age=1),
                dict(ROW, pid="p2", ecr_wk_l=math.log(3.0), ecr_wk_na=0.0, age=5)]
        o = m.score(rows, ranked_rule=lambda r: r["age"] <= 3)
        self.assertEqual(o["p1"]["recipe"], "ranked")
        self.assertEqual(o["p2"]["recipe"], "unranked")
        self.assertAlmostEqual(o["p2"]["median"], (6.0 + 4.0 + 2.5) / 3 - 0.2, places=12)
        self.assertIn("R3+s", o["p2"]["series"])                  # every series still returned
        self.assertEqual(m.score(rows)["p2"]["recipe"], "ranked")


class TestDeterminism(unittest.TestCase):
    def test_same_rows_same_numbers(self):
        m1, m2 = load_(te_export()), load_(json.loads(json.dumps(te_export())))
        rows = [dict(ROW, pid=f"p{i}", a=0.1 * i, ecr_wk_l=math.log(1 + i), ecr_wk_na=0.0) for i in range(20)]
        a = m1.score(copy.deepcopy(rows))
        b = m2.score(list(reversed(copy.deepcopy(rows))))
        self.assertEqual(json.dumps(a, sort_keys=True), json.dumps(b, sort_keys=True))

    def test_scores_with_numpy_hidden(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, "numpy.py").write_text("raise ImportError('numpy hidden')\n")
            code = ("import sys, json; sys.path.insert(0, %r)\n"
                    "import blend_model as BM\n"
                    "exp = json.loads(sys.stdin.read())\n"
                    "o = BM.load(exp, build=None).score([{'pid': 'p1', 'a': 1.0, 'b': 0.0, 'c': 4.0}])\n"
                    "assert 'numpy' not in sys.modules, 'numpy loaded'\n"
                    "print(round(o['p1']['median'], 9))\n") % str(ROOT / "scripts")
            r = subprocess.run([sys.executable, "-c", code], input=json.dumps(te_export()),
                               env=dict(os.environ, PYTHONPATH=d), capture_output=True, text=True, timeout=120)
            self.assertEqual(r.returncode, 0, r.stderr[-2000:])
            self.assertEqual(float(r.stdout), round((6.0 + 4.0 + 2.5) / 3 - 0.2, 9))


@unittest.skipUnless(HAVE_NUMPY, "the training job needs numpy and scipy (offline only)")
class TestTrainingJob(unittest.TestCase):
    def test_dump_is_byte_identical(self):
        import train_blend as T
        exp = rb_export()
        self.assertEqual(T.dump(exp), T.dump(json.loads(json.dumps(exp))))
        self.assertEqual(T.dump(exp)[:2], b"\x1f\x8b")

    def test_shift_and_stack_weights_on_a_toy_matrix(self):
        import numpy as np
        import train_blend as T

        class M:
            pass
        m = M()
        m.n = 1000
        rng = np.random.default_rng(1)
        m.season = np.array([2021] * 500 + [2022] * 500)
        m.week = np.tile(np.repeat(np.arange(2, 12), 50), 2)
        m.pid = np.array([f"p{i % 50}" for i in range(1000)])
        m.y = rng.gamma(2.0, 3.0, 1000)
        m.graded = np.ones(1000, bool)
        m.champ = m.y + rng.normal(0, 2, 1000)
        m.before = lambda s, w: (m.season < s) | ((m.season == s) & (m.week < w))

        class I:
            pass
        inp = I()
        inp.M = m
        inp.pos = "RB"
        good = m.y + rng.normal(0, 0.5, 1000)
        series = {"champ": m.champ, "good": good, "E3": good - 1.0}
        inp.wf = lambda n: series[n]
        inp.split = lambda n: m.week < 7
        c, n = T.shift_const(inp, "E3", 2022, 5)
        k = m.before(2022, 5)
        self.assertEqual(n, int(k.sum()))
        self.assertAlmostEqual(c, float(np.median((m.y - series["E3"])[k])))
        self.assertEqual(T.shift_const(inp, "E3", 2021, 4), (0.0, 100))   # 300 rows or fewer: no shift
        w = T.stack_weights(inp, ["good"], 2022, 5)
        self.assertEqual(len(w), 3)
        for ws in w:
            for side in ws:
                self.assertAlmostEqual(sum(side), 1.0, places=6)
            self.assertGreater(ws[0][1], ws[0][0])                 # 400 rows: the better member carries the weight
            self.assertEqual(ws[1], [0.5, 0.5])                    # 250 rows (under 300): equal weights


@unittest.skipUnless(HAVE_NP, "the tree export (dev/bakeoff/export.py) needs numpy")
class TestTreeExport(unittest.TestCase):
    def test_categorical_split_refused(self):
        sys.path.insert(0, str(ROOT / "scripts" / "dev" / "bakeoff"))
        import export as X
        leaf = {"leaf_value": 1.0}
        num = {"split_feature": 0, "threshold": 0.5, "decision_type": "<=", "missing_type": "NaN", "default_left": True,
               "left_child": leaf, "right_child": {"leaf_value": 2.0}}
        out = []
        X.flat_tree(num, out)
        self.assertEqual(out[0], [0, 0.5, True, 1, 2])
        with self.assertRaises(ValueError):
            X.flat_tree(dict(num, decision_type="=="), [])

@unittest.skipUnless(HAVE_NUMPY, "the training job needs numpy and scipy (offline only)")
class TestWalkForward(unittest.TestCase):
    """fit refuses when its walk-forward inputs miss a graded row before the fit week, or the matrix lacks the week
    before; the keyed walk-forward file is read by (season, week, player)."""

    def toy(self):
        import numpy as np
        import train_blend as T

        class M:
            pass
        m = M()
        m.season = np.array([2025] * 4 + [2026] * 6)
        m.week = np.array([1, 1, 2, 2, 1, 1, 2, 2, 3, 3])
        m.pid = np.array([f"p{i % 2}" for i in range(10)])
        m.y = np.arange(10.0)
        m.played = np.ones(10)
        m.graded = np.ones(10, bool)
        m.n = 10
        m.champ = np.ones(10)
        m.before = lambda s, w: m.graded & ((m.season < s) | ((m.season == s) & (m.week < w)))
        m.test = lambda s, w: m.graded & (m.season == s) & (m.week == w)
        inp = object.__new__(T.Inputs)
        inp.pos, inp.M, inp._wf, inp._store, inp._ranks = "TE", m, {}, None, None
        inp.wf_dir = Path(tempfile.mkdtemp())
        full = np.arange(10.0)
        inp._wf = {"E6": full.copy(), "R3": full.copy()}
        return T, np, inp

    def test_covered(self):
        T, np, inp = self.toy()
        self.assertEqual(T.coverage(inp, 2026, 4), {})
        T.check_coverage(inp, 2026, 4)

    def test_gap_refused_with_the_weeks_to_extend(self):
        T, np, inp = self.toy()
        inp._wf["R3"][6] = np.nan                         # 2026 week 2, one row
        self.assertEqual(T.coverage(inp, 2026, 4), {"R3": [(2026, 2, 1)]})
        self.assertEqual(T.coverage(inp, 2026, 2), {})      # the fit for week 2 does not read week 2
        with self.assertRaisesRegex(T.WalkForwardGap, r"extend TE 2026 2"):
            T.check_coverage(inp, 2026, 4)
        with self.assertRaises(T.WalkForwardGap):           # fit checks before fitting anything
            T.fit("TE", 2026, 4, I=inp)

    def test_matrix_without_the_week_before_refused(self):
        T, np, inp = self.toy()
        self.assertIn("matrix", T.coverage(inp, 2026, 5))   # no 2026 week 4 rows: the store was not rebuilt
        with self.assertRaisesRegex(T.WalkForwardGap, "rebuild the store rows"):
            T.fit("TE", 2026, 5, I=inp)

    def test_keyed_file_read_by_key(self):
        T, np, inp = self.toy()
        inp._wf = {}
        st = {"format": T.WF_FORMAT, "pos": "TE", "weeks": {},
              "series": {"E6": {T.wf_key(2026, 3, "p1"): 7.5, T.wf_key(2030, 1, "p1"): 1.0}}}
        T._write_store(inp, st)
        e6 = inp.wf("E6")
        self.assertEqual(e6[9], 7.5)                        # 2026 week 3, p1
        self.assertEqual(int(np.isnan(e6).sum()), 9)
        a = T._dump_store(st)
        self.assertEqual(a, T._dump_store(json.loads(json.dumps(st))))

    def test_frozen_choices_and_champion_fill(self):
        T, np, inp = self.toy()
        inp._wf = {}
        inp.M.champ[9] = np.nan                            # a new week the matrix's champion column lacks
        st = {"format": T.WF_FORMAT, "pos": "TE", "weeks": {}, "params": {"L2": {"2026": '{"lam": 7}'}},
              "series": {"champ": {T.wf_key(2026, 3, "p1"): 4.25, T.wf_key(2026, 3, "p0"): 9.0}}}
        T._write_store(inp, st)
        self.assertEqual(T.choose(inp, "L2", 2026), '{"lam": 7}')   # never the row-indexed tuning units
        with self.assertRaises(T.WalkForwardGap):
            T.choose(inp, "L2", 2027)
        ch = inp.wf("champ")
        self.assertEqual(ch[9], 4.25)                       # filled where empty
        self.assertEqual(ch[8], 1.0)                        # the matrix's own number kept

    def test_guards_refused_without_the_week_before(self):
        """N1 of the second review: `guards` follows fit's completeness rule, so a stale matrix (the default root
        without last week) never writes a profile of the wrong weeks."""
        T, np, inp = self.toy()
        real = T.Inputs
        T.Inputs = lambda pos, root=None: inp
        try:
            for wk, gap, msg in ((5, False, "rebuild the store rows"),      # no 2026 week 4 rows in the matrix
                                 (4, True, "extend TE 2026 2")):            # a walk-forward series gap
                with tempfile.TemporaryDirectory() as d:
                    BM.save(te_export(season=2026, week=wk), BM.model_path("TE", d))
                    before = {f.name: f.read_bytes() for f in BM.model_path("TE", d).iterdir()}
                    if gap:
                        inp._wf["E6"][6] = np.nan
                    with self.assertRaisesRegex(T.WalkForwardGap, msg):
                        T.add_guards(2026, wk, ["TE"], out=d)
                    self.assertEqual({f.name: f.read_bytes() for f in BM.model_path("TE", d).iterdir()}, before)
        finally:
            T.Inputs = real

    def test_units_on_another_matrix_refused(self):
        T, np, inp = self.toy()
        import run as R
        real = R.load_unit
        R.load_unit = lambda name, pos, s, kind: (np.array([0, 5]), {"{}": np.array([1.0, 2.0])}, {}) if s == 2025 else None
        try:
            with self.assertRaises(T.WalkForwardGap):
                inp.units("L2")                             # row 5 is a 2026 row: the matrix moved
        finally:
            R.load_unit = real

@unittest.skipUnless(HAVE_NUMPY, "the training job needs numpy and scipy (offline only)")
class TestInfluence(unittest.TestCase):
    """S1 of the second review: the per-column guard's influence scan equals re-scoring every row with the column
    scaled (the scorer itself), with own_model's number (the champion) held."""

    def toy(self):
        import numpy as np
        import train_blend as T

        class M:
            pass
        rng = np.random.default_rng(3)
        m = M()
        n = 48
        m.n = n
        m.season = np.array([2026] * n)
        m.week = np.repeat(np.arange(1, 5), n // 4)
        m.pid = np.array([f"p{i % 3}" for i in range(n)])
        m.team = np.array(["AAA"] * n)
        m.cols = ["a", "b", "c", "om_g", "om_lead", "om_yrs", "vol"]
        m.ci = {c: j for j, c in enumerate(m.cols)}
        X = np.column_stack([rng.normal(0.5, 1.0, n), rng.normal(0, 1, n), rng.normal(4, 1, n), rng.uniform(0, 8, n),
                             rng.uniform(0, 1, n), rng.uniform(0, 5, n), rng.normal(1, 1, n)]).astype(np.float32)
        X[::7, 0] = np.nan                                  # gaps: the fill and the trees' missing direction
        X[::5, 6] = np.nan
        m.X = X
        m.legacy, m.L = [], np.zeros((n, 0))
        inp = object.__new__(T.Inputs)
        inp.pos, inp.M, inp._wf, inp._store = "RB", m, {}, None
        R = np.column_stack([np.log(rng.integers(1, 40, n)), np.zeros(n), rng.uniform(0, 1, n)])
        R[::4, 0] = np.nan
        inp._ranks = (R, ["ecr_wk_l", "ecr_wk_na", "om_rb_esh"])
        exp = rb_export()
        exp["members"]["A4"]["state"] = {"p1": [6.0, 2.0], "p2": [1.0, 3.0]}
        exp["members"]["A4"]["k"] = {"0": [5.0, 0.2], "1": [8.0, 0.1], "2": [10.0, 0.5]}
        return T, np, inp, exp

    def brute(self, T, np, inp, exp, rec, c, f):
        model = BM.load(exp, build=None)
        idx = np.arange(inp.M.n)
        rows = T.hist_rows(inp, idx)
        state = model.state_check(rows)[0]
        tot = 0.0
        for r in rows:
            mem, cm = model.member_numbers(r, None, state)
            ch = (mem["champ"], cm)
            a = model.score_row(r, rec, ch, state=state)["median"]
            r2 = dict(r, **{c: r[c] * f if r.get(c) is not None else None})
            b = model.score_row(r2, rec, ch, state=state)["median"]
            tot += abs(b - a)
        return tot / len(rows)

    def test_scan_equals_rescoring_and_holds_the_champion(self):
        T, np, inp, exp = self.toy()
        got = T.influence(inp, 2026, 5, exp)
        self.assertNotIn("c", got["this_week"])            # read only by the champion: no influence
        for rec in BM.RECIPES:
            for c in ("a", "b", "om_g", "om_lead", "om_yrs", "vol", "ecr_wk_l", "ecr_wk_na"):
                want = max(self.brute(T, np, inp, exp, rec, c, f) for f in T.INFLUENCE_FACTORS)
                self.assertAlmostEqual(got[rec].get(c, 0.0), want, places=9, msg=(rec, c))
        self.assertGreater(got["this_week"]["a"], 0)
        self.assertGreater(got["this_week"]["ecr_wk_l"], 0)

    def test_influential_profile_and_determinism(self):
        T, np, inp, exp = self.toy()
        g = T.influential(inp, 2026, 5, exp, top=3, floor=0.0)
        self.assertEqual(g["weeks"], [[2026, 1], [2026, 2], [2026, 3], [2026, 4]])
        for rec, top in g["top"].items():
            self.assertLessEqual(len(top), 3)
            self.assertEqual([v for _, v in top], sorted((v for _, v in top), reverse=True))
        self.assertEqual(set(g["cols"]), {c for v in g["top"].values() for c, _ in v})
        a = g["cols"]["a"]
        x = inp.M.X[:, 0].astype(float)
        self.assertAlmostEqual(a[2], float(np.quantile(x[~np.isnan(x)], 0.005)), places=3)
        self.assertAlmostEqual(a[4], float(np.mean([np.nanmean(np.abs(x[inp.M.week == k])) for k in range(1, 5)])),
                               places=3)
        self.assertEqual(json.dumps(g, sort_keys=True), json.dumps(T.influential(inp, 2026, 5, exp, top=3, floor=0.0),
                                                                   sort_keys=True))

    def test_profile_spread_and_null_share(self):
        """SF2 of the third review: the within-week SD (mean of the weekly population SDs) and the null share (mean
        of the weekly shares); a rank column's null share is read on the rows with a usable scrape only."""
        T, np, inp, exp = self.toy()
        R, rc = inp._ranks
        R = R.copy()
        R[::4, 1] = np.nan                                  # no usable scrape on these rows: the rank is None there
        inp._ranks = (R, rc)
        keep = [[2026, k] for k in range(1, 5)]
        prof = T.column_profile(inp, keep, ["a", "ecr_wk_l"])
        x = inp.M.X[:, 0].astype(float)
        wk = [x[inp.M.week == k] for k in range(1, 5)]
        self.assertAlmostEqual(prof["a"][5], float(np.mean([np.std(v[~np.isnan(v)]) for v in wk])), places=3)
        self.assertAlmostEqual(prof["a"][6], float(np.mean([np.isnan(v).mean() for v in wk])), places=3)
        self.assertGreater(prof["a"][6], 0.0)
        self.assertEqual(prof["ecr_wk_l"][6], 0.0)          # None only where there was no scrape
        R[1::4, 0] = np.nan                                 # ... and now also on rows with one
        prof = T.column_profile(inp, keep, ["ecr_wk_l"])
        self.assertAlmostEqual(prof["ecr_wk_l"][6], 1 / 3, places=3)
        self.assertEqual(len(prof["ecr_wk_l"]), len(T.COLUMN_FIELDS))


if __name__ == "__main__":
    unittest.main()
