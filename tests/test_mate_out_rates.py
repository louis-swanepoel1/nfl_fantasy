"""Teammate-out beat rates: scripts/mate_out_rates.py is pinned to reports/mate_out_list.json and to the registered
rules; the measurement's surfacing and beat functions on synthetic rows. Offline, standard library."""
import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "dev" / "matelist"))
import importlib.util  # noqa: E402

import mate_out_rates as MR  # noqa: E402

_spec = importlib.util.spec_from_file_location("matelist_measure", ROOT / "scripts" / "dev" / "matelist" / "measure.py")
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)

JSON = ROOT / "reports" / "mate_out_list.json"
REG = ROOT / "reports" / "registry" / "mate_out_list.jsonl"
IDEA = "mate_out_beat_rate"
VARIANTS = {"served_top3", "own_top3", "all_standins", "by_position", "since_3", "nosign", "margin", "loso"}


def row(gsis, served, actual, season=2024, week=3, team="AAA", group="REC", bucket="1st", pos="WR"):
    return {"season": season, "week": week, "team": team, "group": group, "pos": pos, "gsis": gsis,
            "served": served, "actual": actual, "bucket": bucket}


class Constants(unittest.TestCase):
    def setUp(self):
        self.R = json.loads(JSON.read_text())
        self.cells = self.R["primary"]["cells"]

    def test_primary_is_the_registered_variant(self):
        self.assertEqual(self.R["primary"]["variant"], "served_top3")
        self.assertEqual(sorted(self.cells), sorted(f"{g}|{s}" for g in ("REC", "RB") for s in ("1st", "2nd+", "all")))
        self.assertEqual(self.R["rule"], {"keep": 3, "min_n": 40, "likely_z": 2.0, "season_z_blocks_below": -2.0,
                                          "boot": 1000, "seed": 20261224})

    def test_every_constant_follows_the_registered_rule(self):
        """Recomputed here from the json's beats and n, not through measure.constants."""
        self.assertEqual(sorted(MR.BEAT_RATE), ["RB", "REC"])
        for g in ("REC", "RB"):
            a = self.cells[f"{g}|all"]
            self.assertEqual(a["n"], self.cells[f"{g}|1st"]["n"] + self.cells[f"{g}|2nd+"]["n"])
            grp = math.floor(100 * a["beats"] / a["n"] + 0.5) / 100 if a["n"] >= 40 else None
            self.assertEqual(sorted(MR.BEAT_RATE[g]), ["1st", "2nd+", "all"])
            for s in ("1st", "2nd+", "all"):
                c, k = self.cells[f"{g}|{s}"], MR.BEAT_RATE[g][s]
                self.assertEqual(sorted(k), ["from", "n", "rate"])
                self.assertEqual(k["n"], c["n"], (g, s))
                if grp is None:
                    want, frm = None, "none"
                elif c["n"] < 40:
                    want, frm = grp, "group"
                else:
                    want, frm = math.floor(100 * c["beats"] / c["n"] + 0.5) / 100, "cell"
                self.assertEqual(k["rate"], want, (g, s))
                self.assertEqual(k["from"], frm, (g, s))

    def test_likely_follows_the_registered_rule(self):
        for g in ("REC", "RB"):
            a = self.cells[f"{g}|all"]
            ok = a["n"] >= 40 and a["beats"] / a["n"] > 0.5 and a["z"] is not None and a["z"] >= 2.0
            for d in a["seasons"].values():
                if d["n"] and d["beats"] / d["n"] < 0.5 and d["z"] is not None and d["z"] < -2.0:
                    ok = False
            self.assertIs(MR.LIKELY[g], ok, g)
        self.assertEqual(sorted(MR.LIKELY), ["RB", "REC"])

    def test_json_constants_equal_the_module(self):
        k = self.R["constants"]
        self.assertEqual(k["BEAT_RATE"], MR.BEAT_RATE)
        self.assertEqual(k["LIKELY"], MR.LIKELY)
        self.assertEqual(M.constants(self.cells)["BEAT_RATE"], MR.BEAT_RATE)
        self.assertEqual(M.constants(self.cells)["LIKELY"], MR.LIKELY)

    def test_rates_are_consistent_in_the_json(self):
        for k, c in self.cells.items():
            self.assertAlmostEqual(c["rate"], c["beats"] / c["n"], places=4)
            self.assertAlmostEqual(c["z"], (c["beats"] / c["n"] - 0.5) / c["se"], delta=0.02)
            self.assertEqual(sum(d["n"] for d in c["seasons"].values()), c["n"])
            self.assertEqual(sum(d["beats"] for d in c["seasons"].values()), c["beats"])
            self.assertEqual(sorted(c["seasons"]), ["2021", "2022", "2023", "2024", "2025", "2026"])
            self.assertEqual(c["skew"], c["margin_mean"] > 0 and c["beats"] / c["n"] <= 0.5)

    def test_pack_is_the_one_measured(self):
        self.assertEqual(self.R["pack_sha256"], M.sha(M.PACK))
        self.assertEqual(self.R["pack_sha256"], self.R["join_pack_sha256"])


class Helpers(unittest.TestCase):
    def test_group(self):
        self.assertEqual([MR.group(p) for p in ("WR", "TE", "RB", "QB", "K", "DEF", None)],
                         ["REC", "REC", "RB", None, None, None, None])

    def test_bucket(self):
        self.assertEqual([MR.bucket(x) for x in (1, 2, 5, None, "x", 0, True, float("nan"))],
                         ["1st", "2nd+", "2nd+", "all", "all", "all", "all", "all"])

    def test_rate(self):
        for pos, g in (("WR", "REC"), ("TE", "REC"), ("RB", "RB")):
            self.assertIs(MR.rate(pos, 1), MR.BEAT_RATE[g]["1st"])
            self.assertIs(MR.rate(pos, 2), MR.BEAT_RATE[g]["2nd+"])
            self.assertIs(MR.rate(pos, 5), MR.BEAT_RATE[g]["2nd+"])
            self.assertIs(MR.rate(pos, None), MR.BEAT_RATE[g]["all"])
            self.assertIs(MR.rate(pos), MR.BEAT_RATE[g]["all"])
        self.assertIsNone(MR.rate("QB", 1))

    def test_no_numpy_no_board_imports(self):
        src = (ROOT / "scripts" / "mate_out_rates.py").read_text()
        self.assertNotIn("import numpy", src)
        self.assertEqual([l for l in src.splitlines() if l.startswith(("import ", "from "))],
                         ["from __future__ import annotations"])


class Registry(unittest.TestCase):
    def test_one_primary_and_a_result_for_every_variant(self):
        es = [json.loads(l) for l in REG.read_text().splitlines() if l.strip()]
        reg = [e for e in es if e["kind"] == "register" and e["idea"] == IDEA]
        res = [e for e in es if e["kind"] == "result" and e["idea"] == IDEA]
        self.assertEqual([e["variant"] for e in reg if e["primary"]], ["served_top3"])
        self.assertEqual({e["variant"] for e in reg}, VARIANTS)
        self.assertEqual(sorted(e["variant"] for e in res), sorted(VARIANTS))       # each once
        self.assertEqual({e["idea"] for e in es}, {IDEA})
        first_result = min(e["at"] for e in res)
        self.assertTrue(all(e["at"] < first_result for e in reg))                  # registered before any result
        self.assertEqual(set(M.VARIANTS), VARIANTS)


class Measure(unittest.TestCase):
    def test_beat_is_strict(self):
        self.assertTrue(M.beat(row("a", 5.0, 5.1)))
        self.assertFalse(M.beat(row("a", 5.0, 5.0)))
        self.assertFalse(M.beat(row("a", 5.0, 4.9)))

    def test_top3_by_served_per_event(self):
        rows = [row("a", 4, 0), row("b", 9, 0), row("c", 7, 0), row("d", 8, 0), row("e", 1, 0),
                row("f", 2, 0, team="BBB"), row("g", 3, 0, week=4), row("h", 3, 0, group="RB")]
        sur, ties = M.surface(rows)
        self.assertEqual(sorted(r["gsis"] for r in sur), ["b", "c", "d", "f", "g", "h"])
        self.assertEqual(ties, 0)

    def test_tie_break_prior_share_then_gsis(self):
        rows = [row("a", 9, 0), row("b", 8, 0), row("c", 5, 0), row("d", 5, 0), row("e", 5, 0)]
        k = lambda g: (2024, 3, "AAA", g)          # noqa: E731
        sur, ties = M.surface(rows, {k("c"): 0.05, k("d"): 0.12, k("e"): 0.12})
        self.assertEqual([r["gsis"] for r in sur], ["a", "b", "d"])       # higher prior share, then the lower gsis
        self.assertEqual(ties, 1)
        sur, _ = M.surface(rows)                                          # no prior shares: gsis alone
        self.assertEqual([r["gsis"] for r in sur], ["a", "b", "c"])
        sur, ties = M.surface(rows[:3])                                   # three or fewer: all, no tie at the cut
        self.assertEqual((len(sur), ties), (3, 0))

    def test_second_and_third_merge(self):
        self.assertEqual([M.since2(b) for b in ("1st", "2nd", "3rd+", None)], ["1st", "2nd+", "2nd+", None])
        rows = [row("a", 1, 2, bucket="1st"), row("b", 1, 0, bucket="2nd", week=4), row("c", 1, 2, bucket="3rd+", week=5),
                row("d", 1, 2, bucket="2nd", week=4, group="RB", pos="RB")]
        c = M.cells(rows)
        self.assertEqual({k: len(v) for k, v in c.items()},
                         {"REC|1st": 1, "REC|2nd+": 2, "REC|all": 3, "RB|1st": 0, "RB|2nd+": 1, "RB|all": 1})
        s = M.rate_cells(c, n_boot=0)
        self.assertEqual((s["REC|2nd+"]["beats"], s["REC|2nd+"]["n"], s["REC|2nd+"]["rate"]), (1, 2, 0.5))
        self.assertEqual(s["REC|all"]["seasons"]["2024"]["beats"], 2)
        self.assertIsNone(s["RB|1st"]["rate"])

    def test_bootstrap_is_seeded_and_by_team_game(self):
        rows = [row(f"p{i}", 5.0, 5.0 + (1 if i % 3 else -1), week=1 + i % 6, team="T%d" % (i % 4)) for i in range(60)]
        a = M.rate_cells({"x": rows}, n_boot=50)
        b = M.rate_cells({"x": rows}, n_boot=50)
        self.assertEqual(a, b)
        self.assertGreater(a["x"]["se"], 0)
        one = [dict(r, week=1, team="T0") for r in rows]                  # one team-game: every draw is the same
        self.assertEqual(M.rate_cells({"x": one}, n_boot=20)["x"]["se"], 0.0)

    def test_constants_rules(self):
        def c(b, n, z, seasons=None):
            return {"beats": b, "n": n, "rate": round(b / n, 4), "z": z, "seasons": seasons or {}}
        k = M.constants({"REC|1st": c(30, 50, 1.5), "REC|2nd+": c(10, 39, 0.1), "REC|all": c(40, 89, 2.4),
                         "RB|1st": c(20, 30, 2.5), "RB|2nd+": c(5, 9, 0.2), "RB|all": c(25, 39, 2.6)})
        self.assertEqual(k["BEAT_RATE"]["REC"]["1st"], {"rate": 0.6, "n": 50, "from": "cell"})
        self.assertEqual(k["BEAT_RATE"]["REC"]["2nd+"], {"rate": 0.45, "n": 39, "from": "group"})
        self.assertEqual(k["BEAT_RATE"]["RB"]["all"], {"rate": None, "n": 39, "from": "none"})
        self.assertEqual(k["BEAT_RATE"]["RB"]["1st"]["rate"], None)
        self.assertEqual(k["LIKELY"], {"REC": False, "RB": False})        # 44.9% is not above 50%; RB has no rate
        bad = {"2022": {"beats": 3, "n": 10, "z": -2.1}}
        ok = {"2022": {"beats": 3, "n": 10, "z": -1.9}}
        f = lambda s, z=2.0, b=60: M.constants({"REC|1st": c(b, 100, z), "REC|2nd+": c(0, 0, None) if False else c(b, 100, z),  # noqa: E731
                                                "REC|all": c(b, 100, z, s)}, groups=("REC",))["LIKELY"]["REC"]
        self.assertTrue(f(ok))
        self.assertFalse(f(bad))
        self.assertFalse(f(ok, z=1.99))
        self.assertFalse(f(ok, z=5.0, b=50))
        self.assertEqual(M.pct2(0.535), 0.54)
        self.assertEqual(M.pct2(0.5449), 0.54)


if __name__ == "__main__":
    unittest.main()
