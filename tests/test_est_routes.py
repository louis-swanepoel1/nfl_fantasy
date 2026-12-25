"""Estimated routes (scripts/dev/estroutes/est.py, BACKLOG I1): a season's rows never read that
season's participation, a player without history reads the role prior, share stays in [0, 1].
Synthetic data only; standard library only."""
import copy
import gzip
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts" / "dev" / "estroutes"))
sys.path.insert(0, str(ROOT / "scripts"))
import est as E  # noqa: E402


def season(year, rate, n_weeks=6):
    """Two teams, 3 WR + 2 TE + 2 RB each; real routes = rate[pos] x pass snaps (+ a player quirk)."""
    games, truth = [], {}
    for team in ("AAA", "BBB"):
        for wk in range(1, n_weeks + 1):
            plays, db = 60 + wk, 36 + (wk % 3)
            for pos, n in (("WR", 3), ("TE", 2), ("RB", 2)):
                for i in range(n):
                    g = f"{team}-{pos}{i}"
                    snaps = int(plays * (0.9 - 0.25 * i))
                    quirk = 0.1 if i == 0 else -0.05
                    routes = round((rate[pos] + quirk) * snaps * db / plays)
                    games.append([g, wk, team, pos, snaps, plays, db, 2 + (wk + i) % 4, 3 if pos == "RB" else 0,
                                  float((wk % 5) - 2) * 3, 0])
                    truth.setdefault(g, {})[str(wk)] = [team, routes, db]
    return {"season": year, "games": E.add_roles(games), "truth": truth}


def world():
    rate = {"WR": 0.85, "TE": 0.6, "RB": 0.5}
    return {y: season(y, rate) for y in (2019, 2020, 2021)}


def poison(a):
    """The same season with every real route tripled (what a leak would read)."""
    b = copy.deepcopy(a)
    b.pop("_tdb", None)
    for wks in b["truth"].values():
        for v in wks.values():
            v[1] *= 3
    return b


def estimates(aggs, s, hist_season=None):
    e = E.Estimator(aggs, s)
    if hist_season is not None:
        e.h = E.History(aggs, hist_season)
    return [(e.routes(r, "E0"), e.routes(r, "E1")) for r in aggs[s]["games"]]


class NoOwnSeason(unittest.TestCase):
    def test_scored_season_participation_is_never_read(self):
        aggs = world()
        base = estimates(aggs, 2021)
        leaked = dict(aggs)
        leaked[2021] = poison(aggs[2021])
        self.assertEqual(base, estimates(leaked, 2021))
        gone = dict(aggs)
        gone[2021] = dict(aggs[2021], truth=None)            # 2026: no participation at all
        self.assertEqual(base, estimates(gone, 2021))

    def test_earlier_seasons_are_read(self):
        aggs = world()
        earlier = dict(aggs)
        earlier[2020] = poison(aggs[2020])
        self.assertNotEqual(estimates(aggs, 2021), estimates(earlier, 2021))

    def test_a_leak_would_be_caught(self):
        """The check above has teeth: a history that includes the season itself moves with it."""
        aggs = world()
        leaked = dict(aggs)
        leaked[2021] = poison(aggs[2021])
        self.assertNotEqual(estimates(aggs, 2021, hist_season=2022), estimates(leaked, 2021, hist_season=2022))

    def test_history_lists_only_earlier_seasons(self):
        aggs = world()
        for s in (2019, 2020, 2021, 2022):
            self.assertTrue(all(u < s for u in E.History(aggs, s).used))
        self.assertEqual(E.History(aggs, 2021).used, [2019, 2020])

    def test_k_and_fit_ignore_the_scored_season(self):
        aggs = world()
        leaked = dict(aggs)
        leaked[2021] = poison(aggs[2021])
        self.assertEqual(E.choose_k(aggs, 2021), E.choose_k(leaked, 2021))
        k = E.choose_k(aggs, 2021)
        self.assertEqual(E.fit_e1(aggs, 2021, k), E.fit_e1(leaked, 2021, k))


class Prior(unittest.TestCase):
    def test_no_history_reads_the_role_prior(self):
        aggs = world()
        h = E.History(aggs, 2021)
        r = ["ROOKIE", 1, "AAA", "TE", 40, 60, 36, 3, 0, 0.0, 2]
        self.assertFalse(h.known("ROOKIE"))
        for k in (0.0, 40.0, 640.0):
            self.assertAlmostEqual(E.e0_routes(h, r, k), h.prior("TE", 2) * 40 * 36 / 60)
        self.assertNotEqual(h.prior("TE", 1), h.prior("TE", 2))
        self.assertAlmostEqual(h.prior("TE", 9), h.role[("TE", 0)])       # unseen role: the position's rate

    def test_no_season_before_reads_the_default(self):
        h = E.History(world(), 2019)
        self.assertEqual(h.used, [])
        self.assertEqual(h.prior("WR", 1), E.PRIOR_DEFAULT["WR"])

    def test_history_pulls_away_from_the_prior(self):
        aggs = world()
        h = E.History(aggs, 2021)
        self.assertGreater(h.trait("AAA-WR0", "WR", 1, 0.0), h.trait("AAA-WR1", "WR", 1, 0.0))
        self.assertAlmostEqual(h.trait("AAA-WR0", "WR", 1, 1e9), h.prior("WR", 1), places=4)


class Bounds(unittest.TestCase):
    def test_share_is_within_0_1(self):
        aggs = world()
        e = E.Estimator(aggs, 2021)
        rows = list(aggs[2021]["games"]) + [
            ["X", 1, "AAA", "WR", 70, 60, 20, 30, 0, 40.0, 1],      # more snaps than plays, targets over dropbacks
            ["Y", 1, "AAA", "RB", 1, 60, 36, 0, 25, -40.0, 4],
            ["Z", 1, "AAA", "TE", 30, 60, 0, 0, 0, 0.0, 2]]           # no dropbacks
        for r in rows:
            for which in ("E0", "E1"):
                self.assertGreaterEqual(e.routes(r, which), 0.0)
                self.assertTrue(0.0 <= e.share(r, which) <= 1.0, (r, which))
        self.assertEqual(e.share(rows[-1], "E1"), 0.0)

    def test_targets_are_a_floor(self):
        r = ["X", 1, "AAA", "WR", 10, 60, 36, 5, 0, 0.0, 3]
        self.assertEqual(E.e1_routes(r, 0.5, [0.0] * len(E.E1_COLS)), 5.0)

    def test_synthetic_estimate_is_close(self):
        aggs = world()
        e = E.Estimator(aggs, 2021)
        a = aggs[2021]
        err = [abs(e.share(r, "E1") - E.share(*E.real_routes(a, r))) for r in a["games"]]
        self.assertLess(sum(err) / len(err), 0.03)


class Packed(unittest.TestCase):
    def test_load_mirrors_route_share(self):
        import route_share as RS
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "est.json.gz"
            p.write_bytes(gzip.compress(json.dumps({"2026": {"g1": {"3": ["AAA", 21.5, 40]}}}).encode()))
            packed = E.load(p)
            self.assertEqual(packed, RS.load(p))
            self.assertTrue(RS.RouteShare(packed).covers(2026))
            self.assertIsNone(E.load(Path(d) / "missing.json.gz"))


if __name__ == "__main__":
    unittest.main()
