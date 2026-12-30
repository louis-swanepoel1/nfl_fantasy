"""Offline tests for the published range (sim.published_range, data/range_params.json). No network,
no numpy. Evidence: reports/research_ranges.md."""
import json
import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import sim  # noqa: E402

KEYS = ("p10", "p25", "p50", "p75", "p90")


sys.path.insert(0, str(Path(__file__).resolve().parent))  # tests/assets_skip.py
from assets_skip import needs_assets  # noqa: E402  (private assets: skip with the reason when absent)


def rows(sigma, seed, n=12, seasons=(2024, 2025, 2026), sit=0.0):
    """Player-weeks whose result is the projection x a lognormal of width sigma (median 1)."""
    rnd = random.Random(seed)
    out = []
    for s in seasons:
        for w in range(2, 14):
            for pos, projs in (("RB", (6, 9, 13, 17)), ("WR", (6, 9, 13, 17)), ("TE", (6, 9, 12))):
                for k in range(n):
                    proj = projs[k % len(projs)] * (0.9 + 0.2 * rnd.random())
                    played = rnd.random() >= sit
                    out.append({"season": s, "week": w, "pos": pos, "proj": proj, "p_play": 1.0, "played": played,
                                "actual": proj * rnd.lognormvariate(0.0, sigma) if played else 0.0})
    return out


WIDE, NARROW = 0.8, 0.3
SIM = sim.fit(rows(NARROW, 1), 2026, 14)            # the simulator believes results sit close to the projection
RANGE = sim.fit(rows(WIDE, 2), 2026, 14)            # the published range's table, fitted on what really happens
FRESH = rows(WIDE, 3, seasons=(2027,))              # results it has not seen


def coverage(range_params):
    below = inside = above = 0
    for r in FRESH:
        g = sim.published_range(r["pos"], r["proj"], 1.0, SIM, range_params)
        below += r["actual"] < g["p10"]
        above += r["actual"] > g["p90"]
        inside += g["p10"] <= r["actual"] <= g["p90"]
    n = len(FRESH)
    return below / n, inside / n, above / n


class PublishedRange(unittest.TestCase):
    def test_fitted_table_covers_80_percent(self):
        below, inside, above = coverage(RANGE)
        self.assertAlmostEqual(inside, 0.80, delta=0.04)
        self.assertAlmostEqual(below, 0.10, delta=0.035)
        self.assertAlmostEqual(above, 0.10, delta=0.035)

    def test_without_the_table_the_range_is_the_simulators_and_too_narrow(self):
        # the deliberate break: drop the range table and coverage on the same results collapses
        _, inside, _ = coverage({})
        self.assertLess(inside, 0.60)
        for r in FRESH[:50]:
            g = sim.published_range(r["pos"], r["proj"], 1.0, SIM, {})
            q = sim.player_quantiles(r["pos"], r["proj"], 1.0, SIM)["q"]
            self.assertEqual([g[k] for k in KEYS], [sim._r1(x) for x in q])

    def test_inside_the_quartiles_is_half(self):
        mid = sum(1 for r in FRESH
                  if (lambda g: g["p25"] <= r["actual"] <= g["p75"])(sim.published_range(r["pos"], r["proj"], 1.0, SIM, RANGE)))
        self.assertAlmostEqual(mid / len(FRESH), 0.50, delta=0.05)

    def test_without_a_row_number_the_median_is_the_simulators(self):
        for r in FRESH[:300]:
            for pp in (1.0, 0.7, 0.4):
                old = sim.player_range(r["pos"], r["proj"], pp, SIM)
                new = sim.published_range(r["pos"], r["proj"], pp, SIM, RANGE)
                self.assertEqual(new["p50"], round(old["p50"], 1))

    @needs_assets("data/range_params.json")
    def test_quantiles_are_ordered(self):
        live, table = sim.load_params(), sim.load_range_params()
        for pos in sim.POSITIONS:
            for proj in (0.0, 0.5, 2, 4, 6.5, 9, 12, 15.5, 19, 24, 30):
                for pp in (None, 1.0, 0.9, 0.6, 0.3, 0.05, 0.0):
                    for tab in (table, RANGE, {}):
                        g = sim.published_range(pos, proj, pp, live, tab)
                        v = [g[k] for k in KEYS]
                        self.assertEqual(v, sorted(v), (pos, proj, pp, g))

    def test_order_survives_a_table_that_disagrees_with_the_median(self):
        # a table whose every quantile sits far above (or below) the simulator's median
        for shift in (5.0, 0.05):
            bad = json.loads(json.dumps(RANGE))
            for m in bad["marginals"].values():
                for b in m["buckets"]:
                    b["q"] = [x * shift for x in b["q"]]
            for r in FRESH[:200]:
                g = sim.published_range(r["pos"], r["proj"], 1.0, SIM, bad)
                v = [g[k] for k in KEYS]
                self.assertEqual(v, sorted(v))
                self.assertEqual(g["p50"], round(sim.player_range(r["pos"], r["proj"], 1.0, SIM)["p50"], 1))

    def test_chance_of_sitting_stays_the_simulators(self):
        # a table fitted where a third of healthy-looking players sat must not put a zero floor
        # under a player the simulator expects to play
        sits = sim.fit(rows(WIDE, 4, sit=0.34), 2026, 14)
        self.assertGreater(sits["marginals"]["RB"]["buckets"][-1]["dnp"], 0.25)
        g = sim.published_range("RB", 15.0, 1.0, SIM, sits)
        self.assertGreater(g["p25"], 0.0)
        self.assertGreater(g["p10"], 0.0)

    @needs_assets("data/range_params.json")
    def test_committed_table(self):
        t = sim.load_range_params()
        self.assertEqual(set(t.get("marginals", {})), set(sim.POSITIONS))
        for pos, m in t["marginals"].items():
            self.assertTrue(m["buckets"], pos)
            for b in m["buckets"]:
                self.assertEqual(len(b["q"]), sim.NQ)
                self.assertEqual(b["q"], sorted(b["q"]))
        g = sim.published_range("RB", 15.0, 1.0)
        self.assertEqual(set(g), set(KEYS))
        self.assertTrue(g["p10"] < g["p25"] < g["p50"] < g["p75"] < g["p90"])

    @needs_assets("data/range_params.json")
    def test_another_table_on_disk_leaves_the_matchup_block_alone(self):
        # the break "the simulation draws from the range table": swap the table the loader returns
        # (the default path, no range_params argument) and the block must not move
        import tempfile
        from unittest import mock
        players = [{"id": str(i), "pos": pos, "team": team, "opp": opp, "mean_pts": 11.0, "exp_pts": 10.0,
                    "healthy_pts": 10.0, "p_play": 1.0, "injury": {"status": None}}
                   for i, (pos, team, opp) in enumerate([("RB", "KC", "BUF"), ("WR", "DAL", "PHI"), ("TE", "SF", "SEA")])]
        sp = {"100": {"position": "RB", "team": "PHI"}, "101": {"position": "WR", "team": "BUF"}}
        matchups = [{"roster_id": 1, "matchup_id": 3, "starters": ["0", "1", "2"]},
                    {"roster_id": 2, "matchup_id": 3, "starters": ["100", "101"]}]
        values = {"100": {"healthy": 12.0, "p_play": 1.0}, "101": {"healthy": 9.0, "p_play": 1.0}}
        wild = json.loads(json.dumps(RANGE))
        for m in wild["marginals"].values():
            for b in m["buckets"]:
                b["q"] = [x * 3.0 for x in b["q"]]
                b["dnp"] = 0.5
        out = []
        with tempfile.TemporaryDirectory() as d:
            for i, tab in enumerate((RANGE, wild)):
                path = Path(d) / f"range_{i}.json"
                path.write_text(json.dumps(tab))
                b = {"team": {"roster_id": 1}, "players": json.loads(json.dumps(players)),
                     "lineup": [{"slot": s, "player_id": str(j)} for j, s in enumerate(["RB", "WR", "TE"])]}
                with mock.patch.object(sim, "RANGE_PATH", path):
                    bare = lambda t: {k: v for k, v in t.items() if k not in ("spread", "range_spread")}  # noqa: E731
                    self.assertEqual(bare(sim.load_range_params()), bare(tab))   # + the card's spread while on
                    m = sim.matchup_block(b, matchups, values, sp, params=SIM, n=2000)
                out.append((m, [p["range"] for p in b["players"]]))
        self.assertEqual(out[0][0], out[1][0])
        self.assertNotEqual(out[0][1], out[1][1])

    @needs_assets("data/range_params.json")
    def test_chance_of_playing_reaches_the_floor_side(self):
        # the break "p_play ignored on the floor side": at 60% to play, four results in ten are 0
        for tab in (RANGE, sim.load_range_params()):
            for pos, proj in (("RB", 13.0), ("WR", 9.0), ("TE", 9.0)):
                params = SIM if tab is RANGE else sim.load_params()
                g = sim.published_range(pos, proj, 0.6, params, tab, shown=proj * 0.6, healthy=proj)
                self.assertEqual((g["p10"], g["p25"]), (0.0, 0.0), (pos, g))
                self.assertGreater(g["p75"], 0.0)
                full = sim.published_range(pos, proj, 1.0, params, tab)
                self.assertGreater(full["p10"], 0.0)

    def test_expected_to_play_median_is_the_rows_number(self):
        for pos, proj in (("RB", 13.0), ("WR", 9.0), ("TE", 9.0)):
            for pp in (1.0, 0.95, 0.9):
                base = sim.published_range(pos, proj, pp, SIM, RANGE)
                for shown in (base["p25"] + 0.1, proj * pp * 0.9, base["p75"] - 0.1):
                    g = sim.published_range(pos, proj, pp, SIM, RANGE, shown=shown, healthy=proj)
                    self.assertEqual(g["p50"], round(shown, 1))
                    self.assertEqual({k: g[k] for k in ("p10", "p25", "p75", "p90")},
                                     {k: base[k] for k in ("p10", "p25", "p75", "p90")})
                    self.assertNotIn("plays", g)
                # a number outside the quartiles is clipped into them, never past them
                self.assertEqual(sim.published_range(pos, proj, pp, SIM, RANGE, shown=99.0)["p50"], base["p75"])
                self.assertEqual(sim.published_range(pos, proj, pp, SIM, RANGE, shown=-5.0)["p50"], base["p25"])

    def test_in_doubt_carries_the_range_if_he_plays_and_the_chance_of_a_zero(self):
        for pos, proj in (("RB", 13.0), ("TE", 9.0)):
            healthy = proj * 0.9
            plays_fully = sim.published_range(pos, proj, 1.0, SIM, RANGE, shown=healthy)
            for pp in (0.89, 0.5, 0.2):
                mixed = sim.published_range(pos, proj, pp, SIM, RANGE)
                g = sim.published_range(pos, proj, pp, SIM, RANGE, shown=healthy * pp, healthy=healthy)
                self.assertEqual({k: g[k] for k in KEYS}, {k: mixed[k] for k in KEYS})        # the mixed keys: as without a row number
                self.assertAlmostEqual(g["p_zero"], 1 - pp, places=2)
                self.assertEqual(g["plays"]["p50"], round(healthy, 1))
                v = [g["plays"][k] for k in KEYS]
                self.assertEqual(v, sorted(v))
                self.assertGreater(g["plays"]["p10"], 0.0)
                # if he plays, his range does not depend on the chance that he does
                self.assertEqual(g["plays"], {k: plays_fully[k] for k in KEYS})
        g = sim.published_range("TE", 9.0, 0.3, SIM, RANGE, shown=2.4, healthy=8.0)
        self.assertEqual(g["p50"], 0.0)                                 # the mixture's median is the zero
        self.assertEqual(g["plays"]["p50"], 8.0)
        self.assertNotIn("plays", sim.published_range("TE", 9.0, 0.0, SIM, RANGE, shown=0.0, healthy=8.0))

    def test_no_distribution_no_range(self):
        self.assertIsNone(sim.published_range("RB", 10.0, 1.0, {}, RANGE))
        self.assertIsNone(sim.published_range("RB", None, 1.0, SIM, RANGE))

    def test_simulations_do_not_read_the_table(self):
        players = [{"id": str(i), "pos": pos, "team": team, "opp": opp, "mean_pts": 11.0, "exp_pts": 10.0,
                    "p_play": 1.0, "injury": {"status": None}}
                   for i, (pos, team, opp) in enumerate([("RB", "KC", "BUF"), ("WR", "DAL", "PHI"), ("TE", "SF", "SEA")])]
        sp = {"100": {"position": "RB", "team": "PHI"}, "101": {"position": "WR", "team": "BUF"}}
        matchups = [{"roster_id": 1, "matchup_id": 3, "starters": ["0", "1", "2"]},
                    {"roster_id": 2, "matchup_id": 3, "starters": ["100", "101"]}]
        values = {"100": {"healthy": 12.0, "p_play": 1.0}, "101": {"healthy": 9.0, "p_play": 1.0}}
        out = []
        for tab in (RANGE, {}):
            b = {"team": {"roster_id": 1}, "players": json.loads(json.dumps(players)),
                 "lineup": [{"slot": s, "player_id": str(i)} for i, s in enumerate(["RB", "WR", "TE"])]}
            m = sim.matchup_block(b, matchups, values, sp, params=SIM, n=2000, range_params=tab)
            out.append((m, [p["range"] for p in b["players"]]))
        self.assertEqual(out[0][0], out[1][0])            # the odds and team ranges: identical
        self.assertNotEqual(out[0][1], out[1][1])         # the published player ranges: not
        for a, b in zip(out[0][1], out[1][1]):
            self.assertLess(a["p10"], b["p10"])
            self.assertGreater(a["p90"], b["p90"])


if __name__ == "__main__":
    unittest.main()
