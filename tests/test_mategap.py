"""Mate-out gap, Stage 1: the pure helpers of scripts/dev/mategap/lib.py on synthetic cases (standard library)."""
import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "dev" / "mategap"))
import lib as L  # noqa: E402


def tw(season, week, team, absent, group="REC"):
    return {"season": season, "week": week, "team": team, "group": group,
            "absent": [{"gsis": g, "share": s, "cls": c} for g, s, c in absent]}


class Since(unittest.TestCase):
    def test_run_counts_from_first_game_out(self):
        tws = [tw(2024, 1, "AAA", []), tw(2024, 2, "AAA", [("k", 0.30, "out_row")]),
               tw(2024, 3, "AAA", [("k", 0.25, "res_roster")]), tw(2024, 5, "AAA", [("k", 0.21, "res_roster")])]
        t = L.since_table(tws, "REC")
        self.assertNotIn((2024, 1, "AAA"), t)
        self.assertEqual(t[(2024, 2, "AAA")], ("k", 1))
        self.assertEqual(t[(2024, 3, "AAA")], ("k", 2))
        self.assertEqual(t[(2024, 5, "AAA")], ("k", 3))          # the bye (no week 4) is not a game

    def test_broken_run_restarts(self):
        tws = [tw(2024, 1, "AAA", [("k", 0.30, "out_row")]), tw(2024, 2, "AAA", []),
               tw(2024, 3, "AAA", [("k", 0.30, "out_row")]), tw(2024, 4, "AAA", [("k", 0.30, "out_row")])]
        t = L.since_table(tws, "REC")
        self.assertEqual([t[(2024, w, "AAA")][1] for w in (1, 3, 4)], [1, 1, 2])

    def test_season_boundary_never_counts(self):
        tws = [tw(2023, 17, "AAA", [("k", 0.30, "res_roster")]), tw(2023, 18, "AAA", [("k", 0.30, "res_roster")]),
               tw(2024, 1, "AAA", [("k", 0.30, "res_roster")])]
        t = L.since_table(tws, "REC")
        self.assertEqual(t[(2023, 18, "AAA")][1], 2)
        self.assertEqual(t[(2024, 1, "AAA")][1], 1)

    def test_other_team_group_and_unknown_class(self):
        tws = [tw(2024, 1, "BBB", [("k", 0.30, "out_row")]), tw(2024, 1, "AAA", [("k", 0.30, "out_row")], "RB"),
               tw(2024, 1, "AAA", [("k", 0.30, "dnp_row")]),       # a did-not-play, not known out: no event, no run
               tw(2024, 2, "AAA", [("k", 0.30, "out_row"), ("j", 0.10, "out_row"), ("z", 0.50, "dnp_row")])]
        t = L.since_table(tws, "REC")
        self.assertNotIn((2024, 1, "AAA"), t)
        self.assertEqual(t[(2024, 2, "AAA")], ("k", 1))          # the largest KNOWN-out share, and week 1 broke it

    def test_follows_the_largest_share_man(self):
        tws = [tw(2024, 1, "AAA", [("j", 0.10, "out_row")]),
               tw(2024, 2, "AAA", [("j", 0.10, "out_row"), ("k", 0.30, "out_row")])]
        self.assertEqual(L.since_table(tws, "REC")[(2024, 2, "AAA")], ("k", 1))

    def test_buckets(self):
        self.assertEqual([L.bucket(n) for n in (1, 2, 3, 9)], ["1st", "2nd", "3rd+", "3rd+"])
        self.assertIsNone(L.bucket(None))


def row(season, week, team, actual, served, our=None, bk="WR"):
    return {"season": season, "week": week, "team": team, "bk": bk, "actual": actual, "served": served,
            "our": served if our is None else our}


def rows(season, n, lift, team0=0, bk="WR", spread=1.0):
    return [row(season, 1 + i % 17, f"T{team0 + i}", 10.0 + lift + spread * ((i % 5) - 2), 10.0, bk=bk)
            for i in range(n)]


class Net(unittest.TestCase):
    def test_net_is_each_row_less_its_seasons_baseline(self):
        ev = rows(2021, 10, 3.0) + rows(2022, 30, 1.0)
        base = rows(2021, 50, 1.0, 100) + rows(2022, 50, 0.5, 100)
        s = L.net_stats(ev, base, seasons=(2021, 2022), n_boot=50)
        self.assertAlmostEqual(s["served"]["bias"], (10 * 3.0 + 30 * 1.0) / 40, places=4)
        self.assertAlmostEqual(s["served"]["net"], (10 * 2.0 + 30 * 0.5) / 40, places=4)
        self.assertAlmostEqual(s["seasons"][2021]["served"]["net"], 2.0, places=4)
        self.assertAlmostEqual(s["seasons"][2022]["served"]["net"], 0.5, places=4)
        self.assertEqual((s["n"], s["base_n"], s["seasons"][2021]["n"]), (40, 100, 10))

    def test_baseline_key_separates_positions(self):
        ev = rows(2021, 10, 2.0, bk="WR") + rows(2021, 10, 2.0, 50, bk="TE")
        base = rows(2021, 20, 0.0, 100, bk="WR") + rows(2021, 20, 2.0, 200, bk="TE")
        self.assertAlmostEqual(L.net_stats(ev, base, n_boot=0)["served"]["net"], 1.0, places=4)

    def test_no_sign_against_itself_is_exactly_zero(self):
        base = rows(2021, 37, 1.3, spread=2.7) + rows(2022, 41, -0.4, spread=1.9) + rows(2022, 9, 0.7, 60, bk="TE")
        s = L.net_stats(base, base, seasons=(2021, 2022), n_boot=20)
        self.assertLess(abs(s["served"]["net"]), 1e-12)
        for y in (2021, 2022):
            self.assertLess(abs(s["seasons"][y]["served"]["net"]), 1e-12)

    def test_mae_and_second_number(self):
        ev = [row(2021, 1, "A", 12.0, 10.0, 15.0), row(2021, 2, "B", 6.0, 10.0, 7.0)]
        base = [row(2021, 1, "C", 10.0, 10.0, 10.0)]
        s = L.net_stats(ev, base, n_boot=0)
        self.assertEqual((s["served"]["mae"], s["our"]["mae"]), (3.0, 2.0))
        self.assertEqual((s["served"]["bias"], s["our"]["bias"]), (-1.0, -2.0))

    def test_bootstrap_is_seeded_and_scales(self):
        ev, base = rows(2021, 60, 2.0), rows(2021, 300, 0.0, 100)
        a = L.net_stats(ev, base, seasons=(2021,), n_boot=200)
        b = L.net_stats(ev, base, seasons=(2021,), n_boot=200)
        self.assertEqual(a, b)
        self.assertGreater(a["served"]["z"], 5)                  # a clean +2 on 60 rows is far from 0
        self.assertTrue(0.1 < a["served"]["se"] < 0.4)           # sd of the lifts is ~1.41: 1.41 / sqrt(60) = 0.18
        self.assertEqual(a["served"]["boot_used"], 200)
        none = L.net_stats(rows(2021, 60, 0.0), base, n_boot=200)
        self.assertLess(abs(none["served"]["z"]), 2.5)

    def test_bootstrap_clusters_by_team_game(self):
        # the same 60 lifts packed into 6 team-games of 10 identical-direction rows: the SE must grow
        ev = [row(2021, 1 + i // 10, "T", 10.0 + (4.0 if (i // 10) % 2 else 0.0), 10.0) for i in range(60)]
        spread = [row(2021, 1 + i % 17, f"U{i}", 10.0 + (4.0 if i % 2 else 0.0), 10.0) for i in range(60)]
        base = rows(2021, 300, 0.0, 100)
        se_c = L.net_stats(ev, base, n_boot=300)["served"]["se"]
        se_s = L.net_stats(spread, base, n_boot=300)["served"]["se"]
        self.assertGreater(se_c, 2 * se_s)


def cell(n=60, net=0.8, z=2.5, seasons=None):
    return {"n": n, "served": {"net": net, "z": z},
            "seasons": {y: {"served": {"z": zz}} for y, zz in (seasons or {2021: 1.0, 2022: -1.5, 2023: None}).items()}}


class Gate(unittest.TestCase):
    def test_opens_only_when_every_condition_holds(self):
        self.assertEqual(L.gate_cell(cell()), (True, []))
        self.assertTrue(L.gate_cell(cell(n=40, net=0.31, z=2.0, seasons={2021: -2.0}))[0])

    def test_each_condition_closes_it(self):
        self.assertFalse(L.gate_cell(cell(n=39))[0])                                  # the 40-row floor
        self.assertFalse(L.gate_cell(cell(net=0.3))[0])                               # > +0.3, not >=
        self.assertFalse(L.gate_cell(cell(net=-0.8, z=-2.5))[0])                      # an over-shoot never opens
        self.assertFalse(L.gate_cell(cell(z=1.99))[0])
        self.assertFalse(L.gate_cell(cell(z=None))[0])
        self.assertFalse(L.gate_cell(cell(net=None))[0])
        self.assertFalse(L.gate_cell(cell(seasons={2021: 3.0, 2026: -2.01}))[0])      # one season clearly worse
        self.assertEqual(len(L.gate_cell(cell(n=10, net=0.1, z=0.5, seasons={2021: -3.0}))[1]), 4)

    def test_a_broken_rule_fails(self):
        """Deliberately breaking any one constant of the gate must flip a case above."""
        cases = {"GATE_MIN_N": (0, cell(n=39)), "GATE_NET": (-9.0, cell(net=0.3)), "GATE_Z": (-9.0, cell(z=1.99)),
                 "GATE_SEASON_Z": (-99.0, cell(seasons={2026: -2.01}))}
        for name, (broken, c) in cases.items():
            keep = getattr(L, name)
            self.assertFalse(L.gate_cell(copy.deepcopy(c))[0], name)
            setattr(L, name, broken)
            try:
                self.assertTrue(L.gate_cell(copy.deepcopy(c))[0], name + " is not what closes this case")
            finally:
                setattr(L, name, keep)

    def test_gate_lists_open_cells(self):
        g = L.gate({"a": cell(), "b": cell(n=5), "c": cell()})
        self.assertEqual((g["open"], g["cells"]), (True, ["a", "c"]))
        self.assertIn("b", g["why"])
        self.assertEqual(L.gate({"b": cell(n=5)})["open"], False)
        self.assertEqual(L.gate({"b": cell(n=5)})["cells"], [])


if __name__ == "__main__":
    unittest.main()


# ------------------------------------------------------------------------------------------------ Stage 2: lean.py
import lean as LN  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import pairwise  # noqa: E402


def lrow(season, y, served, v, team="AAA", week=1, cell="standin|WR|1st"):
    return {"season": season, "week": week, "team": team, "y": y, "served": served, "v": v, "cell": cell}


class LeanHelpers(unittest.TestCase):
    def test_extra_split_sums_to_absent(self):
        absent, present = [0.25, 0.07], [0.20, 0.10, 0.05, 0.15]
        parts = [LN.extra_share(absent, p, present) for p in present]
        self.assertAlmostEqual(sum(parts), 0.32, places=12)
        self.assertAlmostEqual(parts[0], 0.32 * 0.20 / 0.50, places=12)
        self.assertEqual(LN.extra_share(absent, 0.1, [0.0, 0.0]), 0.0)

    def test_v_and_lean(self):
        self.assertAlmostEqual(LN.v_number(0.10, 0.05, 32.0, 1.8), 0.15 * 32.0 * 1.8)
        self.assertEqual(LN.lean_num(7.3, 20.0, 0.0), 7.3)                  # control: exactly unchanged
        self.assertAlmostEqual(LN.lean_num(8.0, 12.0, 0.25), 9.0)
        self.assertEqual(LN.lean_num(1.0, -10.0, 0.5), 0.0)                 # floored at 0

    def test_nested_pick_uses_earlier_seasons_only(self):
        # 2021 rows reward w 0.5 (V right, served low); 2022 rows punish any lean (served right, V wild)
        rows = [lrow(2021, 10.0, 6.0, 10.0) for _ in range(5)] + [lrow(2022, 5.0, 5.0, 30.0) for _ in range(50)]
        p = LN.nested_picks(rows, seasons=(2021, 2022, 2023))
        self.assertEqual(p[2021], 0.0)                                      # nothing earlier: unchanged
        self.assertEqual(p[2022], 0.5)                                      # chosen on 2021 alone, not 2022's rows
        self.assertEqual(p[2023], 0.1)                                      # 2021-22 together: the smallest lean
        rows2 = rows + [lrow(2023, 0.0, 0.0, 99.0) for _ in range(500)]     # a later season never moves an earlier pick
        self.assertEqual(LN.nested_picks(rows2, seasons=(2021, 2022, 2023)), p)

    def test_control_scores_zero(self):
        rows = [lrow(s, float(i % 7), float(i % 5), float(i % 3), team=f"T{i % 9}", week=i % 4)
                for s in (2021, 2022) for i in range(60)]
        y = [r["y"] for r in rows]
        a = [r["served"] for r in rows]
        b = [LN.lean_num(r["served"], r["v"], 0.0) for r in rows]
        c = LN.compare(y, a, b, [r["season"] for r in rows], [(r["season"], r["week"], r["team"]) for r in rows],
                       seasons=(2021, 2022))
        self.assertEqual(c["gain"], 0.0)
        self.assertTrue(all(d["gain"] == 0.0 and d["z"] == 0.0 for d in c["per"].values()))
        b2 = [LN.lean_num(r["served"], r["v"], 0.5) for r in rows]
        self.assertNotEqual(LN.compare(y, a, b2, [r["season"] for r in rows],
                                       [(r["season"], r["week"], r["team"]) for r in rows], seasons=(2021, 2022))
                            ["gain"], 0.0)

    def test_pair_tally_matches_pairwise(self):
        import random
        rng = random.Random(3)
        rows = [("WR", (2024, w), rng.uniform(0, 20), rng.uniform(0, 20), rng.uniform(0, 25), rng.random() < 0.2)
                for w in (1, 2) for _ in range(30)]
        t = LN.pair_tally(rows)
        s = LN.pick_summary(t, boot=50)
        hb = pairwise.hit_rate([((r[0],) + r[1], r[2], r[4]) for r in rows])
        ha = pairwise.hit_rate([((r[0],) + r[1], r[3], r[4]) for r in rows])
        self.assertEqual(s["own_b"]["close_pairs"], hb["close_pairs"])
        self.assertAlmostEqual(s["own_b"]["close_hit"], round(hb["close_hit"], 5))
        self.assertAlmostEqual(s["own_a"]["close_hit"], round(ha["close_hit"], 5))
        same = LN.pick_summary(LN.pair_tally([r[:3] + (r[2],) + r[4:] for r in rows]), boot=20)
        self.assertEqual(same["diff_same"]["diff"], 0.0)                     # after == before: no difference

    def test_plateau(self):
        curve = {0.1: {"gain": 0.10, "se": 0.05}, 0.25: {"gain": 0.12, "se": 0.05}, 0.5: {"gain": 0.01, "se": 0.05}}
        self.assertEqual(LN.plateau(curve), 0.175)
