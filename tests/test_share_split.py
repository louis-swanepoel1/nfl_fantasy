"""Rule 1's share split (reports/research_share_split.md; owner, 22 Dec 2026: "Re-derive it"): the 75/25 split is
served while model.SHARE_SPLIT_TUNED is off; on, WR and TE read the re-derived 60/40. The split shapes `vol`, `share`
and `exp_targets` on every WR/TE row, which the Base model and the Blend's stores read, so the switch may only be on
at a new FIELDS_VERSION (stores rebuilt), never silently. Standard library, no network."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))

import fixtures  # noqa: E402
import model  # noqa: E402
import own_model as OM  # noqa: E402
from model import Ctx  # noqa: E402

MEASURED_AT = 18     # the FIELDS_VERSION the report's walks ran on


def parts(pid="1"):
    """(served share, the recent window's share, the season share) of a fixture receiver."""
    ctx = Ctx(fixtures.inputs())
    sp = ctx.inp.sleeper_players[pid]
    r = ctx.profile(pid, sp)["role"]
    with mock.patch.object(model, "SEASON_SHARE_BLEND", 0.0), mock.patch.object(model, "SHARE_SPLIT_TUNED", False):
        recent = Ctx(fixtures.inputs()).profile(pid, sp)["role"]["share"]
    games = [g for g in r["games"] if g["healthy"] and g["season"] == ctx.cur.season]
    w = [model.noise_weight(g, sp["position"]) for g in games]
    return r["share"], recent, sum(x * g["share"] for x, g in zip(w, games)) / sum(w)


class ShareSplit(unittest.TestCase):
    def test_off_serves_today_s_split(self):
        self.assertIs(model.SHARE_SPLIT_TUNED, False)
        self.assertEqual(model.SEASON_SHARE_BLEND, 0.75)
        self.assertEqual([model.season_share_blend(p) for p in ("WR", "TE", "RB", "QB", None)], [0.75, 0.75, 0.0, 0.0, 0.0])
        share, recent, season = parts()
        self.assertNotAlmostEqual(recent, season, places=3)       # else the test could not tell the splits apart
        self.assertAlmostEqual(share, 0.25 * recent + 0.75 * season, places=9)

    def test_on_serves_the_derived_split_at_wr_and_te_only(self):
        self.assertEqual(model.SEASON_SHARE_DERIVED, {"WR": 0.6, "TE": 0.6})
        base = Ctx(fixtures.inputs())
        back0 = base.profile("5", base.inp.sleeper_players["5"])["role"]
        with mock.patch.object(model, "SHARE_SPLIT_TUNED", True):
            self.assertEqual([model.season_share_blend(p) for p in ("WR", "TE", "RB", None)], [0.6, 0.6, 0.0, 0.0])
            share, recent, season = parts()
            ctx = Ctx(fixtures.inputs())
            back = ctx.profile("5", ctx.inp.sleeper_players["5"])["role"]
        self.assertAlmostEqual(share, 0.4 * recent + 0.6 * season, places=9)
        self.assertNotAlmostEqual(share, 0.25 * recent + 0.75 * season, places=4)
        self.assertEqual((back["share"], back["carry_share"]), (back0["share"], back0["carry_share"]))   # a back: unchanged

    def test_on_needs_a_new_fields_version(self):
        self.assertFalse(model.SHARE_SPLIT_TUNED and OM.FIELDS_VERSION == MEASURED_AT,
                         "the share split changed at the measured FIELDS_VERSION: bump it and rebuild the Blend's stores")


if __name__ == "__main__":
    unittest.main()
