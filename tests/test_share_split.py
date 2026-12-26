"""Rule 1's share split (reports/research_share_games.md, research_share_split.md; owner, 22 Dec 2026: "Re-derive it";
23 Dec: "It must be derived from data"): the 75/25 split from a receiver's first game is served while
model.SHARE_SPLIT_TUNED is off; on, the season weight follows his healthy games this season (the window alone until the
table's game count: targets 0.75 from the 3rd game at WR and TE, the 4th at RB; a back's carries 0.35 from the 6th).
The split shapes `vol`, `share`, `carry_share` and `exp_targets`, which the Base model and the Blend's stores read, so
the switch may only be on at a new FIELDS_VERSION (stores rebuilt), never silently. Standard library, no network."""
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


def parts(pid="1", week=fixtures.WEEK):
    """(served target share, served carry share, the window's two, the season's two, season games) of a fixture
    player at `week`, under the switches as they are when called."""
    ctx = Ctx(fixtures.inputs(week))
    sp = ctx.inp.sleeper_players[pid]
    r = ctx.profile(pid, sp)["role"]
    with mock.patch.object(model, "SEASON_SHARE_BLEND", 0.0), mock.patch.object(model, "SHARE_SPLIT_TUNED", False):
        w = Ctx(fixtures.inputs(week)).profile(pid, sp)["role"]
    games = [g for g in r["games"] if g["healthy"] and g["season"] == ctx.cur.season]
    k = [model.noise_weight(g, sp["position"]) for g in games]
    sea = [sum(x * g[f] for x, g in zip(k, games)) / sum(k) for f in ("share", "carry_share")]
    return r["share"], r["carry_share"], w["share"], w["carry_share"], sea[0], sea[1], len(games)


LIVE = (model.SHARE_SPLIT_TUNED, model.SHARE_SPLIT_POS)      # the shipped switch, read before any test patches it


class ShareSplit(unittest.TestCase):
    def setUp(self):          # each test starts from the research state (off, every position listed) and patches from there
        # WR_CARRY_ON off here: the split's formula alone (the WR carry-over, shipped on 26 Dec 2026, adds last season's
        # games inside the season share and has its own tests, tests/test_wr_carry.py)
        for name, v in (("SHARE_SPLIT_TUNED", False), ("SHARE_SPLIT_POS", ("WR", "TE", "RB")), ("WR_CARRY_ON", False)):
            p = mock.patch.object(model, name, v)
            p.start()
            self.addCleanup(p.stop)

    def test_shipped_on_at_all_three_positions(self):
        """Owner, 23 Dec 2026: "WR/TE on, check RB" (FIELDS_VERSION 19); 25 Dec 2026: "I believe the rb split must go
        on since only in one season it was different" (FIELDS_VERSION 20, reports/rb_split_on.md)."""
        self.assertEqual(LIVE, (True, ("WR", "TE", "RB")))
        self.assertGreaterEqual(OM.FIELDS_VERSION, 20)
        with mock.patch.object(model, "SHARE_SPLIT_TUNED", LIVE[0]), mock.patch.object(model, "SHARE_SPLIT_POS", LIVE[1]):
            f = model.season_share_blend
            self.assertEqual([f("WR", g) for g in (1, 2, 3, 9)], [0.0, 0.0, 0.75, 0.75])
            self.assertEqual([f("TE", g) for g in (2, 3)], [0.0, 0.75])
            self.assertEqual([f("RB", g) for g in (2, 3, 4, 9)], [0.0, 0.0, 0.75, 0.75])
            self.assertEqual([f("RB", g, "carries") for g in (4, 5, 6, 9)], [0.0, 0.0, 0.35, 0.35])
            share, cshare, wt, wc, st, sc, n = parts("1", 3)       # a receiver with two games: the window alone
            self.assertEqual((n, share), (2, wt))
            share, cshare, wt, wc, st, sc, n = parts("5", 4)       # a back, three games: the window alone
            self.assertEqual((n, share, cshare), (3, wt, wc))
            share, cshare, wt, wc, st, sc, n = parts("5", 5)       # his fourth: targets 75/25, carries wait for the 6th
            self.assertEqual(n, 4)
            self.assertNotAlmostEqual(wt, st, places=3)
            self.assertAlmostEqual(share, 0.25 * wt + 0.75 * st, places=9)
            self.assertEqual(cshare, wc)

    def test_off_serves_today_s_split(self):
        self.assertIs(model.SHARE_SPLIT_TUNED, False)
        self.assertEqual(model.SEASON_SHARE_BLEND, 0.75)
        for g in (None, 1, 2, 3, 6, 12):
            self.assertEqual([model.season_share_blend(p, g) for p in ("WR", "TE", "RB", "QB", None)],
                             [0.75, 0.75, 0.0, 0.0, 0.0])
            self.assertEqual([model.season_share_blend(p, g, "carries") for p in ("WR", "TE", "RB")], [0.0, 0.0, 0.0])
        for week in (3, 5):                     # two season games, and four: 75/25 either way
            share, cshare, wt, wc, st, sc, n = parts("1", week)
            self.assertEqual(n, week - 1)
            self.assertNotAlmostEqual(wt, st, places=4)        # else the test could not tell the splits apart
            self.assertAlmostEqual(share, 0.25 * wt + 0.75 * st, places=9)
        share, cshare, wt, wc, st, sc, n = parts("5")           # a back: the window alone
        self.assertEqual((share, cshare), (wt, wc))

    def test_on_weights_the_season_by_games_played(self):
        self.assertEqual(model.SEASON_SHARE_BY_GAMES, {"WR": (0.75, 3), "TE": (0.75, 3), "RB": (0.75, 4)})
        self.assertEqual(model.SEASON_CARRY_BY_GAMES, {"RB": (0.35, 6)})
        with mock.patch.object(model, "SHARE_SPLIT_TUNED", True):
            f = model.season_share_blend
            self.assertEqual([f("WR", g) for g in (1, 2, 3, 4, 12)], [0.0, 0.0, 0.75, 0.75, 0.75])
            self.assertEqual([f("TE", g) for g in (2, 3)], [0.0, 0.75])
            self.assertEqual([f("RB", g) for g in (3, 4, 9)], [0.0, 0.75, 0.75])
            self.assertEqual([f("RB", g, "carries") for g in (5, 6, 14)], [0.0, 0.35, 0.35])
            self.assertEqual([f(p, 12, "carries") for p in ("WR", "TE", "QB", None)], [0.0, 0.0, 0.0, 0.0])
            self.assertEqual([f(p, 12) for p in ("QB", "K", None)], [0.0, 0.0, 0.0])
            share, cshare, wt, wc, st, sc, n = parts("1", 3)       # a receiver with two games: the window alone
            self.assertEqual((n, share), (2, wt))
            self.assertNotAlmostEqual(share, 0.25 * wt + 0.75 * st, places=4)
            share, cshare, wt, wc, st, sc, n = parts("1", 4)       # from his third game: 75/25
            self.assertEqual(n, 3)
            self.assertAlmostEqual(share, 0.25 * wt + 0.75 * st, places=9)
            self.assertEqual(cshare, wc)                           # a receiver's carries: never
            share, cshare, wt, wc, st, sc, n = parts("5", 4)       # a back with three games: the window alone
            self.assertEqual((n, share, cshare), (3, wt, wc))
            share, cshare, wt, wc, st, sc, n = parts("5", 5)       # his fourth: targets 75/25, carries wait for six
            self.assertEqual(n, 4)
            self.assertNotAlmostEqual(wt, st, places=3)
            self.assertAlmostEqual(share, 0.25 * wt + 0.75 * st, places=9)
            self.assertEqual(cshare, wc)
            with mock.patch.dict(model.SEASON_CARRY_BY_GAMES, {"RB": (0.35, 4)}):     # the carry path, on the fixture's 4 games
                share, cshare, wt, wc, st, sc, n = parts("5", 5)
                self.assertNotAlmostEqual(wc, sc, places=3)
                self.assertAlmostEqual(cshare, 0.65 * wc + 0.35 * sc, places=9)

    def test_on_covers_only_the_named_positions(self):
        self.assertEqual(model.SHARE_SPLIT_POS, ("WR", "TE", "RB"))
        with mock.patch.object(model, "SHARE_SPLIT_TUNED", True), mock.patch.object(model, "SHARE_SPLIT_POS", ("WR", "TE")):
            f = model.season_share_blend
            self.assertEqual([f("WR", 2), f("WR", 3), f("TE", 2)], [0.0, 0.75, 0.0])
            self.assertEqual([f("RB", 9), f("RB", 9, "carries")], [0.0, 0.0])          # a back: today's, the window alone
            share, cshare, wt, wc, st, sc, n = parts("5", 5)
            self.assertEqual((share, cshare), (wt, wc))
        with mock.patch.object(model, "SHARE_SPLIT_TUNED", True), mock.patch.object(model, "SHARE_SPLIT_POS", ("RB",)):
            self.assertEqual([model.season_share_blend("WR", g) for g in (1, 2, 9)], [0.75, 0.75, 0.75])   # today's

    def test_on_needs_a_new_fields_version(self):
        self.assertFalse(LIVE[0] and OM.FIELDS_VERSION == MEASURED_AT,
                         "the share split changed at the measured FIELDS_VERSION: bump it and rebuild the Blend's stores")


if __name__ == "__main__":
    unittest.main()
