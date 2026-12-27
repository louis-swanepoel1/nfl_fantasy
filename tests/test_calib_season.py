"""The calib-season selection rule (scripts/dev/calibseason/rule.py): synthetic curves. Standard library only."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "dev" / "calibseason"))

import rule as R  # noqa: E402

GRID = [0.03, 0.1, 0.3, 1, 3, 10, 30, 100, 300]


def se_const(se):
    return lambda best, v: se


class TestRule(unittest.TestCase):
    def test_sharp_curve_takes_the_lowest(self):
        curve = {v: abs(i - 6) * 1.0 for i, v in enumerate(GRID)}          # best at 30, steep
        r = R.pick(GRID, curve, se_const(0.1), today=1)
        self.assertEqual((r["pick"], r["kind"], r["flat"], r["inert"], r["edge"]), (30, "lowest", False, False, False))
        self.assertEqual(r["plateau"], [30])

    def test_flat_curve_takes_the_plateau_centre_not_the_lowest(self):
        # five of nine values within 1 SE of the best (the best is the plateau's last value): centre, not best
        curve = dict(zip(GRID, [5, 5, 0.09, 0.08, 0.07, 0.06, 0.0, 5, 5]))
        r = R.pick(GRID, curve, se_const(0.1), today=1)
        self.assertEqual(r["plateau"], [0.3, 1, 3, 10, 30])
        self.assertTrue(r["flat"])
        self.assertEqual((r["pick"], r["kind"]), (3, "plateau centre"))
        self.assertNotEqual(r["pick"], r["best"])

    def test_even_plateau_takes_the_middle_value_nearer_the_best(self):
        curve = dict(zip(GRID, [5, 5, 0.05, 0.05, 0.05, 0.05, 0.0, 0.05, 5]))   # six within; best 30
        r = R.pick(GRID, curve, se_const(0.1), today=1)
        self.assertEqual(r["plateau"], [0.3, 1, 3, 10, 30, 100])
        self.assertEqual(r["pick"], 10)                                   # middles 3 and 10; 10 is nearer 30

    def test_whole_grid_within_is_inert_and_today_stands(self):
        curve = {v: 0.01 * i for i, v in enumerate(GRID)}
        r = R.pick(GRID, curve, se_const(1.0), today=1)
        self.assertEqual((r["pick"], r["kind"], r["inert"], r["edge"]), (1, "inert", True, False))

    def test_just_under_half_the_grid_is_not_flat(self):
        curve = dict(zip(GRID, [5, 5, 5, 0.05, 0.0, 0.05, 0.05, 5, 5]))     # four of nine within
        r = R.pick(GRID, curve, se_const(0.1), today=1)
        self.assertFalse(r["flat"])
        self.assertEqual(r["pick"], 3)

    def test_a_value_exactly_one_se_away_is_within(self):
        curve = dict(zip(GRID, [5, 5, 5, 0.1, 0.0, 5, 5, 5, 5]))
        self.assertEqual(R.plateau(GRID, curve, se_const(0.1)), [1, 3])
        self.assertEqual(R.plateau(GRID, curve, se_const(0.0999)), [3])

    def test_per_value_se_is_read(self):
        curve = dict(zip(GRID, [5, 5, 5, 0.1, 0.0, 0.1, 5, 5, 5]))
        se = lambda best, v: 0.2 if v == 10 else 0.01                      # noqa: E731
        self.assertEqual(R.plateau(GRID, curve, se), [3, 10])

    def test_edge_pick_is_flagged_and_extended(self):
        curve = {v: -i for i, v in enumerate(GRID)}                        # falls all the way: best at 300
        r = R.pick(GRID, curve, se_const(0.1), today=1)
        self.assertTrue(r["edge"])
        g2 = R.extend(GRID, r["pick"], lambda g, side: g[-1] * 3 if side == "high" else g[0] / 3)
        self.assertEqual(g2[-1], 900)
        self.assertIsNone(R.extend(GRID, 3, lambda g, side: 1))
        self.assertIsNone(R.extend(GRID, 300, lambda g, side: None))

    def test_pooled_curve_weighs_seasons_equally(self):
        by = {2021: {1: 4.0, 3: 2.0}, 2022: {1: 2.0, 3: 6.0}}
        self.assertEqual(R.pooled_curve(by, [2021, 2022]), {1: 3.0, 3: 4.0})
        self.assertEqual(R.pooled_curve(by, [2021]), {1: 4.0, 3: 2.0})

    def test_nested_path_never_reads_the_season_it_scores(self):
        g = [1, 3, 10]
        # 2021 and 2022 say 3; 2023 says 10 loudly: 2023 must still be scored at 3, 2024 only then moves
        by = {2021: {1: 5.0, 3: 1.0, 10: 5.0}, 2022: {1: 5.0, 3: 1.0, 10: 5.0},
              2023: {1: 50.0, 3: 40.0, 10: 0.0}, 2024: {1: 0.0, 3: 9.0, 10: 9.0}}
        n = R.nested(by, g, by, lambda S: se_const(0.1), today=1)
        self.assertEqual([n[y]["value"] for y in (2021, 2022, 2023, 2024)], [1, 3, 3, 10])
        self.assertEqual(n[2023]["seasons"], [2021, 2022])
        by[2024] = {1: 99.0, 3: 99.0, 10: 99.0}                            # the scored season never moves its own pick
        self.assertEqual(R.nested(by, g, by, lambda S: se_const(0.1), today=1)[2024]["value"], 10)

    def test_pass_rule(self):
        ok = dict(adopt=True, derived=3, today=1, edge=False, inert=False, fixed_gain=0.01, pick_right_z=-0.4)
        self.assertEqual(R.passes(**ok), (True, []))
        for change in (dict(adopt=False), dict(derived=1), dict(edge=True), dict(inert=True), dict(fixed_gain=-0.001),
                       dict(pick_right_z=-1.2), dict(guards=2)):
            self.assertFalse(R.passes(**{**ok, **change})[0], change)
        self.assertTrue(R.passes(**{**ok, "guards": 1})[0])

    def test_a_deliberately_wrong_rule_fails(self):
        """Mutations of the rule: each must give a different answer on a curve above."""
        flat = dict(zip(GRID, [5, 5, 0.09, 0.08, 0.07, 0.06, 0.0, 5, 5]))
        right = R.pick(GRID, flat, se_const(0.1), today=1)["pick"]
        self.assertNotEqual(R.best_of(GRID, flat), right)                  # "always the lowest" is wrong here
        saved = R.FLAT_SHARE
        try:
            R.FLAT_SHARE = 0.9                                             # "flat needs 90% of the grid"
            self.assertNotEqual(R.pick(GRID, flat, se_const(0.1), today=1)["pick"], right)
        finally:
            R.FLAT_SHARE = saved
        saved = R.TOL_SE
        try:
            R.TOL_SE = 100.0                                               # "within 100 SE": everything inert
            self.assertNotEqual(R.pick(GRID, flat, se_const(0.1), today=1)["pick"], right)
        finally:
            R.TOL_SE = saved


class TestEqualCountEdges(unittest.TestCase):
    """own_model_eval's calib_bins option: its default is today's behaviour (numpy; skipped when numpy is hidden)."""

    def test_default_is_unchanged_and_bins_are_equal_count(self):
        try:
            import numpy as np
            import own_model_eval as E
        except ImportError:
            self.skipTest("numpy hidden")
        import own_model as OM
        v = np.arange(1.0, 101.0)
        self.assertEqual(E.equal_count_edges(v, 1), ())
        e = E.equal_count_edges(v, 4)
        self.assertEqual(len(e), 3)
        counts = np.bincount(np.searchsorted(np.array(e), v, side="right"))
        self.assertTrue((counts == 25).all(), counts)
        saved = OM.CALIB_EDGES
        with E.calib_edges_as(e):
            self.assertEqual(tuple(OM.CALIB_EDGES), tuple(e))
        self.assertEqual(OM.CALIB_EDGES, saved)
        import inspect
        src = inspect.getsource(E.fit_np)
        self.assertIn('opts.get("calib_bins")', src)                        # read only as an option


class TestSideFits(unittest.TestCase):
    """Part B harness helpers (scripts/dev/calibseason/side_fits.py), standard library."""

    @classmethod
    def setUpClass(cls):
        import side_fits
        cls.S = side_fits

    def test_decay_tables(self):
        S = self.S
        self.assertEqual(S.decay_table(1.0), [1.0] * 7)
        t = S.decay_table(0.5)
        self.assertEqual(len(t), len(S.TODAY))
        self.assertTrue(all(abs(t[b + 1] / t[b] - 0.5) < 1e-12 for b in range(6)))
        self.assertAlmostEqual(sum(S.normalised(t)), 1.0, places=3)
        # with two seasons in a fit today's table is d = 0.4 exactly (0.20 / 0.50): the 2021 sim rows score 0 there
        self.assertAlmostEqual(S.TODAY[1] / S.TODAY[0], S.decay_table(0.4)[1])
        self.assertEqual(S.scheme_table("today"), S.TODAY)
        self.assertEqual(S.scheme_name(S.TABLE), "today")
        self.assertEqual(S.scheme_table(S.scheme_name(0.7)), S.decay_table(0.7))

    def test_each_fit_holds_todays_table_and_the_context_restores_it(self):
        S = self.S
        import keepers
        import sim
        import def_absences
        import model
        for mod, name in ((sim, "SEASON_SHARE"), (keepers, "SEASON_SHARE"), (def_absences, "DATA_POLICY")):
            self.assertEqual(list(getattr(mod, name)), S.TODAY)
            self.assertEqual(list(getattr(mod, name)), list(model.SEASON_SHARE))
            kind = type(getattr(mod, name))
            try:
                with S.table(mod, name, S.decay_table(0.7)):
                    self.assertEqual(list(getattr(mod, name)), S.decay_table(0.7))
                    self.assertIs(type(getattr(mod, name)), kind)
                    raise RuntimeError("inside")
            except RuntimeError:
                pass
            self.assertEqual(list(getattr(mod, name)), S.TODAY)
        with S.table(sim, "SEASON_SHARE", S.decay_table(0.5)):
            self.assertAlmostEqual(sim.season_share(2024, 2026), 0.25)
        with S.table(def_absences, "DATA_POLICY", S.decay_table(0.5)):
            self.assertAlmostEqual(def_absences._policy(2026, 2024), 0.25)
            self.assertEqual(def_absences._policy(2026, 2026), 0.0)       # never the target season's own rows

    def test_ramp_without_current_rows_is_d07(self):
        S = self.S
        import model
        d = S.decay_table(0.7)
        k = S.ramp_past(1) / d[1]
        for back in range(1, 7):
            self.assertAlmostEqual(S.ramp_past(back), k * d[back])
            self.assertAlmostEqual(model.ramp_share(2026 - back, 2026, 0), S.ramp_past(back))
        self.assertEqual(S.ramp_past(0), 0.0)

    def test_paired_sign_and_clustered_se(self):
        S = self.S
        p = S.paired([1.0, 1.0, 3.0, 3.0], ["a", "a", "b", "b"])
        self.assertAlmostEqual(p["gain"], 2.0)
        self.assertAlmostEqual(p["se"], 1.0)          # two clusters with sums 2 and 6: sqrt(2 * (4 + 4)) / 4
        self.assertLess(p["se"], 2.0)
        self.assertGreater(p["se"], S.paired([1.0, 1.0, 3.0, 3.0], ["a", "b", "c", "d"])["se"])
        per = S.per_season([2.0, 2.0, 2.0, 2.0], [1.0, 1.5, 2.0, 2.5], [1, 1, 2, 2], ["a", "b", "c", "d"])
        self.assertGreater(per[1]["gain"], 0)         # + = the change misses by less
        self.assertLess(per[2]["gain"], 0)
        same = S.per_season([1.0, 2.0], [1.0, 2.0], [1, 1], ["a", "b"])
        self.assertEqual(same[1]["gain"], 0)
        self.assertEqual(same[1]["z"], 0.0)
        pooled = S.pool_equal(per)
        self.assertAlmostEqual(pooled["gain"], (per[1]["gain"] + per[2]["gain"]) / 2)   # seasons equal

    def test_pinball(self):
        S = self.S
        self.assertAlmostEqual(S.pinball(10.0, [10.0] * 5), 0.0)
        self.assertAlmostEqual(S.pinball(12.0, [10.0], (0.9,)), 1.8)
        self.assertAlmostEqual(S.pinball(8.0, [10.0], (0.9,)), 0.2)

    def _cell(self, n_per=80, better=0.7, seasons=(2021, 2022, 2023, 2024, 2025, 2026)):
        import random
        S = self.S
        rnd = random.Random(7)
        meta = {"season": [], "cluster": [], "subset": []}
        loss = {S.scheme_name(d): [] for d in [S.TABLE] + S.GRID}
        for s in seasons:
            for i in range(n_per):
                base = 5.0 + rnd.random()
                meta["season"].append(s); meta["cluster"].append(f"{s}-{i}"); meta["subset"].append(i % 2)
                loss["today"].append(base)
                for d in S.GRID:
                    loss[S.scheme_name(d)].append(base - 0.2 + abs(d - better) + 0.01 * rnd.random())
        return meta, loss

    def test_score_cell_reads_the_curve(self):
        S = self.S
        meta, loss = self._cell()
        c = S.score_cell("x", meta, loss, S.GRID)
        self.assertEqual(c["derived"]["d"], 0.7)
        self.assertEqual(c["nested"]["picks"][2021], S.TABLE)          # the first target season at today's table
        self.assertEqual(c["nested"]["picks"][2026], 0.7)
        self.assertTrue(c["verdict"]["adopt"])
        self.assertTrue(c["passes"], c["why_stands"])
        self.assertEqual(c["derived"]["table"], S.normalised(S.decay_table(0.7)))
        self.assertIsNone(S.needs_extension(c))

    def test_score_cell_edges_thin_cells_and_the_control(self):
        S = self.S
        meta, loss = self._cell(better=1.0)
        c = S.score_cell("x", meta, loss, S.GRID)
        self.assertEqual(c["derived"]["d"], 1.0)
        self.assertFalse(c["passes"])                                   # a grid edge is not an answer
        meta, loss = self._cell(better=0.4)
        c = S.score_cell("x", meta, loss, S.GRID)
        self.assertEqual(S.needs_extension(c), 0.3)                     # a pick at 0.4 extends to 0.3
        meta, loss = self._cell(n_per=40)                               # 240 rows: under 300
        c = S.score_cell("x", meta, loss, S.GRID)
        self.assertTrue(c["thin"])
        self.assertFalse(c["passes"])
        meta, loss = self._cell(seasons=(2024, 2025, 2026), n_per=200)  # three target seasons: thin
        self.assertTrue(S.score_cell("x", meta, loss, S.GRID)["thin"])
        meta, loss = self._cell()
        flat = {k: list(loss["today"]) for k in loss}                   # nothing moves: inert, today's stands
        c = S.score_cell("x", meta, flat, S.GRID)
        self.assertEqual(c["derived"]["d"], S.TABLE)
        self.assertFalse(c["passes"])
        self.assertTrue(all(v["gain"] == 0 for v in c["curve"].values()))

    def test_late_keeper_proxy_and_the_def_evaluator_probe(self):
        S = self.S
        self.assertIsNone(S.late_keeper({}, 2024, "a"))
        self.assertEqual(S.late_keeper({2024: {"a": 3}}, 2024, "a"), 0)   # drafted in round 3: keeps at 2
        self.assertEqual(S.late_keeper({2024: {"a": 8}}, 2024, "a"), 1)   # round 8: keeps at 7
        self.assertEqual(S.late_keeper({2024: {"a": 8}}, 2024, "b"), 1)   # undrafted: round 7
        readers = S.defabs_readers()
        # the DEF evaluator behind research_def_gone.md does not read def_absences' fitted effects, so
        # def_absences.DATA_POLICY is "not read" by DEF MAE; if this fails the registered loss must be scored
        self.assertNotIn("def_components_eval.py", readers)
        self.assertNotIn("def_components.py", readers)
        self.assertIn("qb_defense_eval.py", readers)


class TestRampSchemeReachesSimFit(unittest.TestCase):
    """The Part B scorer's ramp scheme must patch what sim.fit reads (sim.fit_share since the derived_calib
    wiring); patching only sim.season_share silently scores today's table."""

    def test_ramp_share_fn(self):
        import side_fits as S
        import model as MD
        f = S.ramp_share_fn({"week": 9})
        self.assertEqual(f(2024, 2025), MD.ramp_share(2024, 2025, 8))
        self.assertEqual(f(2025, 2025), MD.ramp_share(2025, 2025, 8))

    def test_sim_fit_reads_fit_share_not_season_share(self):
        from unittest import mock
        import side_fits as S
        import sim
        from test_derived_calib import sim_rows
        rows = sim_rows()
        today = sim.fit(rows, 2025, 8)
        ramp = S.ramp_share_fn({"week": 8})
        with mock.patch.object(sim, "season_share", ramp):
            self.assertEqual(sim.fit(rows, 2025, 8), today)       # the old patch point no longer reaches fit()
        with mock.patch.object(sim, "fit_share", ramp):
            self.assertNotEqual(sim.fit(rows, 2025, 8), today)    # the one run_sim's ramp scheme must set

    def test_run_sim_patches_fit_share(self):
        import inspect
        import side_fits as S
        src = inspect.getsource(S.run_sim)
        self.assertIn("sim.season_share = sim.fit_share = ramp_share_fn(state)", src)
        self.assertIn("sim.season_share, sim.fit_share, sim._marginal = orig_share, orig_fit_share, orig_marg", src)


if __name__ == "__main__":
    unittest.main()
