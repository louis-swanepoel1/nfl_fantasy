"""Offline tests for the simulator's fit inputs (scripts/sim_fit.py) and the two parameter files it and
research_ranges.py write (data/sim_params.json, data/range_params.json). No network, no numpy.

The rule (owner, 23 Dec 2026, "Refit both now"; reports/sim_params_refit.md): a fit reads only a projection known
before kickoff, and a player on a reserve list is ruled out. The old projection (.cache/sim_proj.json) read
Sleeper's number as stored after the game, about 0 for a man who sat, so every sitter fell into the lowest level
and a low-projected RB or WR was capped at 61% to play."""
import csv
import json
import random
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import sim  # noqa: E402
import sim_fit as SF  # noqa: E402


sys.path.insert(0, str(Path(__file__).resolve().parent))  # tests/assets_skip.py
from assets_skip import needs_assets  # noqa: E402  (private assets: skip with the reason when absent)


def raw_rows(seed=3, seasons=(2020, 2021, 2022), weeks=range(2, 12), n=40):
    """Matrix-style rows. `sleeper` is the after-the-game number: 0 for a man who sat."""
    rnd = random.Random(seed)
    out = []
    for s in seasons:
        for w in weeks:
            for pos in ("RB", "WR"):
                for k in range(n):
                    level = 2.0 + 16.0 * k / n
                    played = rnd.random() > 0.05
                    out.append({"season": s, "week": w, "pos": pos, "team": "T%d" % (k % 8), "sleeper_id": f"{pos}{k}",
                                "name": f"{pos} {k}", "recent": round(level * (0.8 + 0.4 * rnd.random()), 2),
                                "p_play": 1.0, "played": played,
                                "actual": round(level * rnd.lognormvariate(0, 0.5), 2) if played else None,
                                "sleeper": round(level, 1) if played else 0.0})
    return out


def own_of(rows, first=2021, skip=()):
    """A stand-in for our own model's walk-forward mean: a pre-kickoff number for every row from `first`."""
    return {SF.row_key(r): 1.0 + 0.9 * r["recent"] for r in rows
            if r["season"] >= first and (r["season"], r["week"]) not in skip}


class PregameOnly(unittest.TestCase):
    def setUp(self):
        self.rows = raw_rows()
        self.own = own_of(self.rows)

    def test_post_game_fields_cannot_move_a_projection(self):
        """Scrambling every post-game field of every row leaves every projection exactly as it was."""
        base = SF.pregame_pick(self.rows, self.own)
        rnd = random.Random(1)
        mixed = [dict(r, sleeper=rnd.random() * 30, actual=rnd.random() * 40, played=not r["played"],
                      sleeper_pts=99.0) for r in self.rows]
        self.assertEqual(base, SF.pregame_pick(mixed, self.own))
        self.assertTrue(base)

    def test_pregame_view_drops_every_post_game_field(self):
        v = SF.pregame_view({"sleeper": 1.0, "sleeper_pts": 2.0, "actual": 3.0, "played": True, "sleeper_id": "9",
                             "recent": 4.0})
        self.assertEqual(v, {"sleeper_id": "9", "recent": 4.0})
        for k in ("sleeper", "actual", "played"):
            self.assertIn(k, SF.POST_GAME_FIELDS)

    def test_precedence_ledger_then_own_then_recent(self):
        r0 = next(r for r in self.rows if r["season"] == 2021)
        hole = next(r for r in self.rows if r["season"] == 2021 and r["week"] != r0["week"])
        own = dict(self.own)
        del own[SF.row_key(hole)]
        # the ledger holds every row of r0's week, and one row of another week
        led = {(r["season"], r["week"], r["sleeper_id"]): 12.3 for r in self.rows
               if (r["season"], r["week"]) == (r0["season"], r0["week"])}
        part = next(r for r in self.rows if r["season"] == 2022)
        led[(part["season"], part["week"], part["sleeper_id"])] = 55.0
        got = SF.pregame_pick(self.rows, own, led)
        self.assertEqual(got[SF.row_key(r0)], [12.3, "ledger"])
        self.assertEqual(got[SF.row_key(part)][1], "own")       # one source per week: a part-covered week stays ours
        self.assertEqual(got[SF.row_key(hole)][1], "recent")
        self.assertAlmostEqual(got[SF.row_key(hole)][0], 1.0 + 0.9 * hole["recent"], places=2)
        self.assertEqual({v[1] for k, v in got.items() if k.startswith("2020|")}, {"recent"})
        self.assertEqual({v[1] for k, v in got.items() if k.startswith("2022|")}, {"own"})

    def test_a_week_our_model_has_not_walked_is_left_out(self):
        """Not even its ledger rows count: the ledger holds rostered players only, not the whole pool."""
        own = own_of(self.rows, skip={(2022, 11)})
        r0 = next(r for r in self.rows if (r["season"], r["week"]) == (2022, 11))
        got = SF.pregame_pick(self.rows, own, {(2022, 11, r0["sleeper_id"]): 9.0})
        self.assertFalse([k for k in got if k.startswith("2022|11|")])

    def test_the_old_projection_file_is_refused(self):
        """Plain numbers (the matrix's value, which read Sleeper's after-the-game projection) carry no source."""
        leaked = {SF.row_key(r): r["sleeper"] for r in self.rows}
        with self.assertRaises(SF.LeakError):
            SF.attach(self.rows, leaked)
        with self.assertRaises(SF.LeakError):
            SF.attach(self.rows, {SF.row_key(self.rows[0]): [3.0, "sleeper"]})
        with self.assertRaises(SF.LeakError):
            SF.check_pregame({})
        bench = SF.attach(self.rows, leaked, leaked_ok=True)          # a benchmark may read it ...
        self.assertEqual({r["src"] for r in bench}, {"leaked"})
        with self.assertRaises(SF.LeakError):                          # ... but never write live parameters
            SF.require_pregame(bench)
        with self.assertRaises(SF.LeakError):
            SF.write_params(bench, {}, {})

    def test_the_leak_and_its_fix(self):
        """Leaked: sitters pile into the lowest level. Pre-kickoff: about 5% sit at every level."""
        leaked = SF.attach(self.rows, {SF.row_key(r): r["sleeper"] for r in self.rows}, leaked_ok=True)
        clean = SF.attach(self.rows, SF.pregame_pick(self.rows, self.own))
        SF.require_pregame(clean)
        bl = sim.fit(leaked, 2023, 2)["marginals"]["RB"]["buckets"]
        bc = sim.fit(clean, 2023, 2)["marginals"]["RB"]["buckets"]
        self.assertGreater(bl[0]["dnp"], 0.2)
        self.assertLess(max(b["dnp"] for b in bl[1:]), 0.01)
        for b in bc:
            self.assertLess(b["dnp"], 0.12)
        self.assertGreater(min(b["dnp"] for b in bc[1:]), 0.01)


class ThinCap(unittest.TestCase):
    """A handful of rows, or one season's, can't set the chance that an unlisted player sits (sim.fit)."""

    @staticmethod
    def rows(sure_by_season, sit_every=4, pos="RB", extra=()):
        out = []
        for s, n_sure in sure_by_season.items():
            for k in range(200):
                sure = k < n_sure
                played = not (sure and k % sit_every == 0)
                for proj in (4.0,) + tuple(extra):
                    out.append({"season": s, "week": 2 + k % 10, "pos": pos, "proj": proj, "p_play": 1.0 if sure else 0.9,
                                "played": played, "actual": proj if played else 0.0})
        return out

    def dnps(self, rows):
        return [b["dnp"] for b in sim.fit(rows, 2026, 2)["marginals"]["RB"]["buckets"]]

    def test_one_season_cannot_set_a_cap(self):
        self.assertEqual(self.dnps(self.rows({2024: 200})), [0.0])
        self.assertEqual(self.dnps(self.rows({2024: 200, 2025: sim.SURE_SEASON_ROWS - 1})), [0.0])

    def test_too_few_rows_cannot_set_a_cap(self):
        n = sim.MIN_SURE_ROWS // 2 - 1
        self.assertEqual(self.dnps(self.rows({2024: n, 2025: n})), [0.0])

    def test_enough_rows_over_two_seasons_set_it(self):
        d = self.dnps(self.rows({2024: 100, 2025: 100}))
        self.assertAlmostEqual(d[0], 0.25, places=2)

    def test_a_thin_level_reads_the_pooled_rate(self):
        rows = self.rows({2024: 100, 2025: 100})                      # level 3-6: 25% sit, enough rows
        thin = [dict(r, proj=13.0, p_play=0.9) for r in rows]          # level 12-15: no 99%+ row ...
        for r in thin[:6]:
            r.update(p_play=1.0, played=False, actual=0.0)             # ... but six, who all sat
        b = sim.fit(rows + thin, 2026, 2)["marginals"]["RB"]["buckets"]
        self.assertEqual(len(b), 2)
        self.assertLess(b[1]["dnp"], 0.35)                             # not 100%: the pooled rate
        self.assertGreater(b[1]["dnp"], 0.2)


class ReserveList(unittest.TestCase):
    def test_reserve_rows_are_ruled_out(self):
        rows = raw_rows(seasons=(2021,), weeks=range(2, 4), n=4)
        proj = SF.pregame_pick(rows, own_of(rows))
        r_res, r_ina = rows[0], rows[1]
        with tempfile.TemporaryDirectory() as d:
            with (Path(d) / "roster_weekly_2021.csv").open("w", newline="") as fh:
                w = csv.DictWriter(fh, ["season", "week", "game_type", "sleeper_id", "status"])
                w.writeheader()
                w.writerow({"season": 2021, "week": r_res["week"], "game_type": "REG", "sleeper_id": r_res["sleeper_id"], "status": "RES"})
                w.writerow({"season": 2021, "week": r_ina["week"], "game_type": "REG", "sleeper_id": r_ina["sleeper_id"], "status": "INA"})
                w.writerow({"season": 2021, "week": r_res["week"], "game_type": "POST", "sleeper_id": rows[2]["sleeper_id"], "status": "RES"})
            st = SF.reserve_status(Path(d), seasons=(2021,))
        out = {(r["week"], r["sleeper_id"], r["pos"]): r for r in SF.attach(rows, proj, st)}
        a = out[(r_res["week"], r_res["sleeper_id"], r_res["pos"])]
        self.assertEqual((a["p_play"], a.get("reserve")), (0.0, True))
        b = out[(r_ina["week"], r_ina["sleeper_id"], r_ina["pos"])]
        self.assertEqual((b["p_play"], b.get("reserve")), (1.0, None))     # inactive on game day: still a sitter
        self.assertEqual(sum(1 for r in out.values() if r.get("reserve")), 1)
        self.assertFalse(SF.on_reserve(rows[3], st))                        # no roster line: left as he is


class LiveFiles(unittest.TestCase):
    """The files the board reads carry the refit: loadable, tagged, and honest about who sits."""

    @needs_assets("data/sim_params.json")
    def test_sim_params(self):
        p = sim.load_params()
        f = p["fitted"]["projection"]
        self.assertEqual(f["kind"], "pregame")
        self.assertTrue(set(f["sources"]) <= set(SF.PREGAME_SOURCES))
        self.assertGreater(f["reserve_out"], 0)
        for pos in ("RB", "WR", "TE"):
            m = sim._marginal(pos, p)
            self.assertLess(m.dnp(1.0), 0.25, pos)            # was 0.39 (RB, WR): capped at 61% to play
            self.assertGreater(sim.play_prob(1.0, m.dnp(1.0)), 0.75)
            self.assertLess(m.dnp(16.0), 0.03, pos)
        b = p["marginals"]["RB"]["buckets"]
        self.assertGreater(b[1]["dnp"], 0.03)                 # the leak's mark: every level above the lowest read ~0
        self.assertEqual({r for r in ("ledger", "own", "recent") if r in f["sources"]} - {"ledger"}, {"own", "recent"})
        for pos in sim.POSITIONS:
            self.assertTrue(p["marginals"][pos]["buckets"], pos)
            self.assertIn(pos, p["spread"])
        self.assertIn("lineup_dnp_factor", p)
        self.assertTrue(p["corr"])
        self.assertIsNotNone(sim.player_quantiles("RB", 4.0, 1.0, p))
        for pos in ("QB", "K"):                               # too few 99%+ rows (one season's): no cap
            self.assertEqual({b["dnp"] for b in p["marginals"][pos]["buckets"]}, {0.0}, pos)

    @needs_assets("data/range_params.json")
    def test_range_params(self):
        p = sim.load_params(sim.RANGE_PATH)
        self.assertGreater(p["fitted"]["reserve_out"], 0)
        for pos in ("RB", "WR", "TE"):
            m = sim._marginal(pos, p)
            self.assertLess(m.dnp(4.0), 0.15, pos)            # was 0.18-0.24: reserve lists counted as sitters
        self.assertEqual({b["dnp"] for b in p["marginals"]["QB"]["buckets"]}, {0.0})   # was 50% at 8-12, from 4 rows
        r = sim.published_range("RB", 4.0, 1.0) if hasattr(sim, "published_range") else None
        self.assertTrue(r is None or r)


if __name__ == "__main__":
    unittest.main()
