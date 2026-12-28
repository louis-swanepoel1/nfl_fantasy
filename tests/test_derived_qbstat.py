"""derived_qbstat: the derived QB stat-line constants' one switch (reports/research_qb_statline.md).

Off (as in the tree): get() hands back today's very object and every wired reader gives the same output as the
code before the switch (get replaced by the identity). On (patched here only): each derived value moves its
reader's output on a synthetic league. Standard library only (runs with numpy hidden)."""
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


class Switch(unittest.TestCase):
    def test_off_in_the_tree(self):
        self.assertIs(DQ.ON, False)
        self.assertEqual(DQ.state(), "")

    def test_off_returns_the_very_object(self):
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

    def test_on_state_names_the_values(self):
        with mock.patch.object(DQ, "ON", True):
            self.assertIn("qb_proj.K_GAMES", DQ.state())
            self.assertEqual(DQ.get("qb_proj.K_GAMES", 6), DQ.DERIVED["qb_proj.K_GAMES"])


class Readers(unittest.TestCase):
    """Each reader: off is byte-identical to today's code path; each value on alone moves the output."""

    @classmethod
    def setUpClass(cls):
        cls.off = {f: f() for f in set(READER.values())}
        with mock.patch.object(DQ, "get", _identity):
            cls.plain = {f: f() for f in set(READER.values())}

    def test_off_is_byte_identical(self):
        for f in self.off:
            self.assertEqual(self.off[f], self.plain[f], f.__name__)

    def test_each_value_moves_its_reader(self):
        for name, v in DQ.DERIVED.items():
            with mock.patch.object(DQ, "ON", True), mock.patch.object(DQ, "DERIVED", {name: v}):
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
