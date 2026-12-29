"""derived_qbstat: the derived QB stat-line constants' one switch (reports/research_qb_statline.md).

ON in the tree (owner, 28 Dec 2026: "Switch on all six"; reports/calib_season_on.md "Round 4, task 1"): the six
values are pinned, and the tree's switch moves every reader's output on a synthetic league (flip ON back, or break
a reader so it stops reading get(), and test_tree_moves_every_reader fails). Off (patched here only): get() hands
back today's very object and every wired reader gives the same output as the code before the switch (get replaced
by the identity). The qb_own caches key on the state (overlay, matrix.cached_rows). Standard library only."""
from __future__ import annotations

import importlib
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))

import derived_qbstat as DQ  # noqa: E402
import qb_proj as Q  # noqa: E402
import qb_quality  # noqa: E402
import test_qb_proj as TP  # noqa: E402
import test_qb_rush as TR  # noqa: E402

LONG = (2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026)   # more seasons than today's CAL_SEASONS


def _proj():
    """Two QBs' full projections (one facing the leaky defense), calibrated, on an eight-season league."""
    with mock.patch.object(TP, "SEASONS", LONG):
        pbp, stats, schedule = TP.league()
    for s in pbp:                        # AAA's QB runs more than the league: per-game shrinkage shows
        for k, g in pbp[s]["run"].items():
            if "QB-AAA" in g:
                g["QB-AAA"] = [8, 50, 0.6, 0.2, 0, 0]
    pj = Q.QBProjector(pbp, stats, schedule, TP.SCORING, starter=lambda t, s, w: f"QB-{t}")
    out = {}
    for t in ("BBB", "AAA"):
        out[t] = pj.project(f"QB-{t}", t, 2026, 12)
    out["opp_leaky"] = pj.project("QB-CCC", "CCC", 2026, 12)
    return json.dumps(out, sort_keys=True, default=str)


def _rush():
    pbp, schedule = TR.league()
    for s in pbp:                        # AAA's QB scrambles more than the league: the shrinkage shows
        for g in pbp[s]["qb"].values():
            if "QB-AAA" in g:
                g["QB-AAA"][TR.R.IV["scr"]] = 6
    m = TR.R.RushModel(pbp, schedule, TR.SCORING, starter=lambda t, s, w: f"QB-{t}")
    return json.dumps([m.project(f"QB-{t}", t, 2026, 12) for t in ("AAA", "CCC")], sort_keys=True, default=str)


def _ppt():
    return repr(qb_quality.pts_effect(1.2, 1.0, 7.0, 1.8, 0.2))


READER = {"qb_proj.K_GAMES": _proj, "qb_proj.K_DEF": _proj, "qb_proj.CAL_SEASONS": _proj,
          "qb_proj.SEASON_WEIGHT": _proj, "qb_rush.K_SCR_DB": _rush, "qb_quality.PPT_EFFECT": _ppt}


def _identity(name, today):
    return today


SIX = {"qb_proj.K_GAMES": 3, "qb_proj.K_DEF": 12800, "qb_proj.CAL_SEASONS": 8,
       "qb_proj.SEASON_WEIGHT": (1.0, 3.0, 9.0), "qb_rush.K_SCR_DB": 12, "qb_quality.PPT_EFFECT": 1.0}


class Switch(unittest.TestCase):
    def test_on_in_the_tree_with_the_six(self):
        self.assertIs(DQ.ON, True)                      # owner, 28 Dec 2026: "Switch on all six"
        self.assertEqual(DQ.DERIVED, SIX)
        self.assertIn("qb_proj.K_GAMES", DQ.state())
        self.assertEqual(len(DQ.stamp()), 10)
        for name, v in SIX.items():
            mod, attr = name.split(".")
            self.assertEqual(DQ.get(name, getattr(importlib.import_module(mod), attr)), v, name)

    def test_packs_are_read_only_under_their_state(self):
        # data/training/rows_2020-25 hold the switched-on qb_own with no stamp: off must refuse them, never mix
        import matrix as M
        try:
            import calibrate                                    # offline fitting (numpy): not in the build gate
        except ImportError:
            calibrate = None
        self.assertIs(DQ.PACKS_ON, DQ.ON)
        DQ.check_packs()
        with mock.patch.object(DQ, "ON", not DQ.PACKS_ON):
            with self.assertRaises(RuntimeError):
                DQ.check_packs()
            if calibrate:
                with self.assertRaises(RuntimeError):
                    calibrate.load_rows()
            with self.assertRaises(RuntimeError):
                M.training_rows(None, 2026, 2)
            with mock.patch.object(DQ, "PACKS_ON", not DQ.PACKS_ON):
                DQ.check_packs()                                # packs re-made under that state: read

    def test_off_returns_the_very_object(self):
        with mock.patch.object(DQ, "ON", False):
            self.assertEqual((DQ.state(), DQ.stamp()), ("", ""))
            for name in DQ.DERIVED:
                mod, attr = name.split(".")
                today = getattr(importlib.import_module(mod), attr)
                self.assertIs(DQ.get(name, today), today, name)
        obj = object()
        self.assertIs(DQ.get("no.such", obj), obj)

    def test_names_exist_and_differ_from_today(self):
        self.assertEqual(set(DQ.DERIVED), set(READER), "every derived value has a reader case here")
        for name, v in DQ.DERIVED.items():
            mod, attr = name.split(".")
            m = importlib.import_module(mod)
            self.assertTrue(hasattr(m, attr), name)
            today = getattr(m, attr)
            self.assertNotEqual(v, today, name)
            self.assertEqual(type(v), type(today), name)


class Caches(unittest.TestCase):
    """Offline row caches holding qb_own key on the switch: the overlay (own_model_eval) and matrix.cached_rows."""

    def _rows(self):
        return [{"season": 2026, "week": 3, "gsis": "G1", "team": "AAA", "pos": "QB", "qb_own": 10.0},
                {"season": 2015, "week": 3, "gsis": "G1", "team": "AAA", "pos": "QB", "qb_own": 9.0, "_wide": True},
                {"season": 2026, "week": 3, "gsis": "G2", "team": "AAA", "pos": "WR", "qb_own": 10.0}]

    def test_overlay(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            rows = self._rows()
            with self.assertRaises(FileNotFoundError):
                DQ.overlay(rows, d, lambda r: r["gsis"])
            p = DQ.overlay_path(d)
            p.parent.mkdir(parents=True)
            p.write_text(json.dumps({"six": {"2026|3|G1|AAA": 12.5}, "wide": {"2015|3|G1|AAA": 7.5}}))
            self.assertEqual(DQ.overlay(rows, d, lambda r: r["gsis"]), 2)
            self.assertEqual([r["qb_own"] for r in rows], [12.5, 7.5, 10.0])     # QB rows only
            with mock.patch.object(DQ, "ON", False):
                rows = self._rows()
                self.assertEqual(DQ.overlay(rows, d, lambda r: r["gsis"]), 0)
                self.assertEqual([r["qb_own"] for r in rows], [10.0, 9.0, 10.0])
            with mock.patch.object(DQ, "DERIVED", {**SIX, "qb_rush.K_SCR_DB": 150}):
                self.assertNotEqual(DQ.overlay_path(d), p)                       # another state, another file

    def test_cached_rows_remade_under_another_state(self):
        import tempfile
        import types
        import matrix as M
        with tempfile.TemporaryDirectory() as d:
            U = types.SimpleNamespace(f=types.SimpleNamespace(cache_dir=Path(d)), current=2026)
            (Path(d) / "matrix_rows_2026_03.json").write_text(json.dumps([{"pos": "QB", "qb_own": 1.0}]))
            fresh = [{"pos": "QB", "qb_own": 2.0}, {"pos": "WR"}]
            with mock.patch.object(M, "week_rows", lambda U, s, w: [dict(r) for r in fresh]):
                got = M.cached_rows(U, 2026, 3)                 # made while off: re-made on
                self.assertEqual([r.get("qb_own") for r in got], [2.0, None])
                self.assertEqual(got[0][DQ.QB_STAMP_FIELD], DQ.stamp())
                self.assertNotIn(DQ.QB_STAMP_FIELD, got[1])
                (Path(d) / "matrix_rows_2026_03.json").write_text(json.dumps([dict(got[0], qb_own=3.0)]))
                self.assertEqual(M.cached_rows(U, 2026, 3)[0]["qb_own"], 3.0)   # same stamp: read
                with mock.patch.object(DQ, "ON", False):
                    self.assertNotIn(DQ.QB_STAMP_FIELD, M.cached_rows(U, 2026, 3)[0])   # stamped, read off: re-made


class Readers(unittest.TestCase):
    """Each reader: off is byte-identical to today's code path; each value on alone moves the output."""

    @classmethod
    def setUpClass(cls):
        cls.tree = {f: f() for f in set(READER.values())}
        with mock.patch.object(DQ, "ON", False):
            cls.off = {f: f() for f in set(READER.values())}
        with mock.patch.object(DQ, "get", _identity):
            cls.plain = {f: f() for f in set(READER.values())}

    def test_off_is_byte_identical(self):
        for f in self.off:
            self.assertEqual(self.off[f], self.plain[f], f.__name__)

    def test_tree_moves_every_reader(self):
        for f in self.tree:
            self.assertNotEqual(self.tree[f], self.off[f], f"{f.__name__}: the switch in the tree does not move it")

    def test_each_value_moves_its_reader(self):
        for name, v in DQ.DERIVED.items():
            with mock.patch.object(DQ, "DERIVED", {name: v}):
                got = READER[name]()
            self.assertNotEqual(got, self.off[READER[name]], f"{name} on does not move its reader")

    def test_module_constants_keep_today(self):
        import qb_proj
        import qb_rush
        self.assertEqual((qb_proj.K_GAMES, qb_proj.K_DEF, qb_proj.CAL_SEASONS, qb_proj.SEASON_WEIGHT),
                         (6, 400, 3, (1.0, 0.5, 0.25)))
        self.assertEqual(qb_rush.K_SCR_DB, 150)
        self.assertEqual(qb_quality.PPT_EFFECT, 0.63)


if __name__ == "__main__":
    unittest.main()
