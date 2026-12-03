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

    def test_median_is_unchanged(self):
        for r in FRESH[:300]:
            for pp in (1.0, 0.7, 0.4):
                old = sim.player_range(r["pos"], r["proj"], pp, SIM)
                new = sim.published_range(r["pos"], r["proj"], pp, SIM, RANGE)
                self.assertEqual(new["p50"], round(old["p50"], 1))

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
            self.assertEqual(a["p50"], b["p50"])
            self.assertLess(a["p10"], b["p10"])
            self.assertGreater(a["p90"], b["p90"])


if __name__ == "__main__":
    unittest.main()
