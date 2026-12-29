"""Offline tests for the tuned simulator settings behind a switch (scripts/sim.py: load_params, apply_tuned,
tune_on; data/sim_params_tuned.json, data/sim_tune_switch.json; reports/sim_tune_clean.md). No network, no numpy.

The rule: the candidate spread, lineup_dnp_factor and corr_scale are read only while the switch says JSON true.
Shipped on (owner, 23 Dec 2026: "Switch on"). Off, the live parameters are data/sim_params.json exactly as fitted;
a broken candidate file never serves; the card's range table never takes them."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import sim  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))  # tests/assets_skip.py
from assets_skip import load_or_none, needs_assets  # noqa: E402  (private assets: skip with the reason when absent)

RAW = json.loads(sim.PARAMS_PATH.read_text()) if sim.PARAMS_PATH.exists() else None
TUNED = load_or_none(sim.TUNED_PATH)


def lineups():
    a = [{"pos": "QB", "team": "KC", "opp": "BUF", "proj": 19.0, "p_play": 1.0},
         {"pos": "WR", "team": "KC", "opp": "BUF", "proj": 14.0, "p_play": 0.7},
         {"pos": "TE", "team": "DAL", "opp": "NYG", "proj": 9.0, "p_play": 1.0},
         {"pos": "DEF", "team": "NYG", "opp": "DAL", "proj": 7.0, "p_play": 1.0}]
    b = [{"pos": "QB", "team": "BUF", "opp": "KC", "proj": 20.0, "p_play": 1.0},
         {"pos": "RB", "team": "BUF", "opp": "KC", "proj": 13.0, "p_play": 0.6},
         {"pos": "WR", "team": "DAL", "opp": "NYG", "proj": 12.0, "p_play": 1.0},
         {"pos": "K", "team": "NYG", "opp": "DAL", "proj": 8.0, "p_play": 1.0}]
    return a, b


@needs_assets("data/sim_params_tuned.json", "data/sim_params.json", "data/range_params.json")
class Files(unittest.TestCase):
    def test_switch_in_the_repo_is_on(self):
        """Shipped state (owner, 23 Dec 2026, "Switch on"): the live read serves the candidate's three settings."""
        self.assertIs(json.loads(sim.TUNE_SWITCH_PATH.read_text())["on"], True)
        self.assertTrue(sim.tune_on())
        sim._CACHE.clear()
        self.addCleanup(sim._CACHE.clear)
        live = sim.load_params()
        self.assertNotIn("tune_error", live)
        self.assertEqual(live["spread"], TUNED["spread"])
        self.assertEqual(live["lineup_dnp_factor"], TUNED["lineup_dnp_factor"])
        self.assertEqual(live["tuned"]["corr_scale"], TUNED["corr_scale"])

    def test_candidate_file_is_complete_and_inside_the_searched_grids(self):
        self.assertEqual(set(TUNED["spread"]), set(sim.POSITIONS))
        for v in TUNED["spread"].values():
            self.assertTrue(0.6 < v < 1.4, v)          # never a grid edge (0.60-1.40)
        self.assertTrue(0.0 < TUNED["lineup_dnp_factor"] < 1.0)
        self.assertTrue(0.0 <= TUNED["corr_scale"] < 2.5)
        self.assertIn("replaces", TUNED["derived"])

    def test_candidate_was_derived_on_the_chance_that_is_served(self):
        """The candidate was derived on the recalibrated chance of playing (play_calib, on since PR 128): the
        expected sitters behind lineup_dnp_factor and the in-doubt rows behind the spread read it. If the pair is
        switched off, the candidate no longer matches the served chance and the tune must be rerun."""
        import play_calib
        self.assertIn("play_calib", TUNED["derived"]["chance"])
        self.assertTrue(play_calib.is_on(), "PLAY_CALIB is off: rerun scripts/sim_tune.py without --pair")
        self.assertIn("before_pair", TUNED["derived"])

    @unittest.skipIf(RAW is None, "data/sim_params.json not built")
    def test_candidate_records_the_values_it_replaces(self):
        """The 'today' it was judged against is the fitted file's: a refit that changes them needs a new tune."""
        was = TUNED["derived"]["replaces"]
        self.assertEqual(was["spread"], RAW["spread"])
        self.assertEqual(was["lineup_dnp_factor"], RAW["lineup_dnp_factor"])
        self.assertEqual(was["corr_scale"], RAW["fitted"]["corr_scale"])


@unittest.skipIf(RAW is None, "data/sim_params.json not built")
@needs_assets("data/sim_params_tuned.json", "data/sim_params.json", "data/range_params.json")
class Switch(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.addCleanup(sim._CACHE.clear)
        sim._CACHE.clear()

    def switch(self, doc, name="switch.json"):
        p = Path(self.dir.name) / name
        p.write_text(doc if isinstance(doc, str) else json.dumps(doc))
        return p

    def test_off_is_the_fitted_file_exactly(self):
        off = sim.load_params(switch=self.switch({"on": False}))
        self.assertEqual(off, RAW)
        self.assertNotIn("tuned", off)
        self.assertEqual(off["lineup_dnp_factor"], TUNED["derived"]["replaces"]["lineup_dnp_factor"])

    def test_live_and_explicit_reads_never_share_a_cache_entry(self):
        """The live read (switch on in the repo) and an explicit read of the same file, in either order."""
        for first_live in (True, False):
            sim._CACHE.clear()
            if first_live:
                live, explicit = sim.load_params(), sim.load_params(sim.PARAMS_PATH)
            else:
                explicit, live = sim.load_params(sim.PARAMS_PATH), sim.load_params()
            self.assertEqual(explicit, RAW, first_live)
            self.assertEqual(live["lineup_dnp_factor"], TUNED["lineup_dnp_factor"], first_live)

    def test_every_reader_sees_the_same_factor(self):
        """Matchup sim, covers (attach_covers / covered_moments) and league odds all take the live read."""
        import league_sim
        live = sim.load_params()
        self.assertIs(sim._params(None), live)
        st = {"slot": "WR", "pos": "WR", "proj": 14.0, "p_play": 0.6, "id": "s", "team": "KC"}
        bn = {"pos": "WR", "proj": 10.0, "p_play": 1.0, "id": "b", "team": "DAL"}
        (row,) = sim.attach_covers([dict(st)], [dict(bn)])
        self.assertAlmostEqual(row["sub_share"], 1.0 - TUNED["lineup_dnp_factor"])
        (row_off,) = sim.attach_covers([dict(st)], [dict(bn)], params=RAW)
        self.assertAlmostEqual(row_off["sub_share"], 1.0 - RAW["lineup_dnp_factor"])
        a, b = lineups()
        self.assertEqual(sim.simulate_matchup(a, b, [a, b], n=300),
                         sim.simulate_matchup(a, b, [a, b], n=300, params=live))
        self.assertNotEqual(sim.simulate_matchup(a, b, [a, b], n=300),
                            sim.simulate_matchup(a, b, [a, b], n=300, params=RAW))
        starters = [("WR", "WR", 14.0, 0.6, False)]
        bench = [("WR", 10.0, 1.0, False)]
        self.assertNotEqual(league_sim.covered_moments(starters, bench, live),
                            league_sim.covered_moments(starters, bench, RAW))

    def test_card_ranges_are_untouched(self):
        """The bar the page draws (rangeOf: range.plays when in doubt, else the range), called as
        sim.attach_ranges calls it (shown = exp_pts, healthy = healthy_pts): floor and ceiling from
        data/range_params.json, the median his number or the simulator's healthy median (spread scales around
        it), so on and off draw the same bar. Only an in-doubt player's mixture p50 (board JSON, not drawn) is
        the simulator's and moves with the spread, as it did under the fitted spread."""
        on, rp = sim.load_params(), sim.load_range_params()
        for pos in sim.POSITIONS:
            for proj in (0.5, 4, 9, 15.5, 24):
                for pp in (None, 1.0, 0.95, 0.9, 0.6, 0.2, 0.0):
                    c = 1.0 if pp is None else pp
                    kw = dict(shown=round(proj * c, 1), healthy=proj)
                    a = sim.published_range(pos, proj, pp, on, rp, **kw)
                    b = sim.published_range(pos, proj, pp, RAW, rp, **kw)
                    self.assertEqual(a.get("plays", a), b.get("plays", b), (pos, proj, pp))
                    self.assertEqual((a["p10"], a["p90"], a.get("p_zero")), (b["p10"], b["p90"], b.get("p_zero")))
                    if c >= sim.EXPECTED_P:
                        self.assertEqual(a, b, (pos, proj, pp))

    def test_off_odds_and_ranges_are_identical(self):
        a, b = lineups()
        off = sim.load_params(switch=self.switch({"on": False}))
        self.assertEqual(sim.simulate_matchup(a, b, [a, b], n=400, params=off),
                         sim.simulate_matchup(a, b, [a, b], n=400, params=RAW))
        for pos, proj in (("QB", 18), ("RB", 11), ("WR", 9), ("TE", 7), ("K", 8), ("DEF", 7)):
            self.assertEqual(sim.player_range(pos, proj, 1.0, off), sim.player_range(pos, proj, 1.0, RAW))

    def test_only_json_true_is_on(self):
        for i, doc in enumerate(({"on": "true"}, {"on": 1}, {"on": None}, {}, "not json", "[]", "true")):
            sim._CACHE.clear()
            self.assertEqual(sim.load_params(switch=self.switch(doc, f"s{i}.json")), RAW, doc)
        self.assertFalse(sim.tune_on(Path(self.dir.name) / "missing.json"))

    def test_on_replaces_the_three_settings_and_nothing_else(self):
        on = sim.load_params(switch=self.switch({"on": True}))
        self.assertEqual(on["spread"], TUNED["spread"])
        self.assertEqual(on["lineup_dnp_factor"], TUNED["lineup_dnp_factor"])
        was = RAW["fitted"]["corr_scale"]
        for k, v in RAW["corr"].items():
            self.assertAlmostEqual(on["corr"][k], v * TUNED["corr_scale"] / was, places=4)
        self.assertEqual(on["marginals"], RAW["marginals"])
        self.assertEqual(set(on) - set(RAW), {"tuned"})
        self.assertEqual(json.loads(sim.PARAMS_PATH.read_text()), RAW)      # the fitted file is never rewritten
        self.assertEqual(sim.load_params(sim.PARAMS_PATH), RAW)             # an explicit path is read as it is

    def test_on_moves_the_simulator(self):
        on = sim.load_params(switch=self.switch({"on": True}))
        moved = [p for p in sim.POSITIONS if TUNED["spread"][p] != RAW["spread"].get(p, 1.0)]
        self.assertTrue(moved)
        for pos in moved:
            proj = {"QB": 18, "K": 8, "DEF": 7}.get(pos, 12)
            a, b = sim.player_range(pos, proj, 1.0, on), sim.player_range(pos, proj, 1.0, RAW)
            wider = TUNED["spread"][pos] > RAW["spread"].get(pos, 1.0)
            self.assertEqual((a["p90"] - a["p10"]) > (b["p90"] - b["p10"]), wider, pos)
        # A starter in doubt: more of his would-be zeros reach the lineup under a larger factor.
        x = {"pos": "WR", "proj": 14.0, "p_play": 0.5}
        m_on, m_off = sim._sim_input(x, on, on["lineup_dnp_factor"]), sim._sim_input(x, RAW, RAW["lineup_dnp_factor"])
        self.assertEqual(m_on["pp"] < m_off["pp"], TUNED["lineup_dnp_factor"] > RAW["lineup_dnp_factor"])

    def test_corr_scale_rescales_from_the_scale_the_file_was_written_at(self):
        t = self.switch({**TUNED, "corr_scale": 0.5}, "tuned.json")
        on = sim.load_params(switch=self.switch({"on": True}), tuned=t)
        k = max(RAW["corr"], key=lambda k: abs(RAW["corr"][k]))
        self.assertAlmostEqual(on["corr"][k], RAW["corr"][k] * 0.5 / RAW["fitted"]["corr_scale"], places=4)
        base = {**RAW, "fitted": {**RAW["fitted"], "corr_scale": 2.0}}
        self.assertAlmostEqual(sim.apply_tuned(base, TUNED)["corr"][k], RAW["corr"][k] * TUNED["corr_scale"] / 2.0, places=4)

    def test_a_broken_candidate_never_serves(self):
        on = self.switch({"on": True})
        bad = [{}, {**TUNED, "spread": {"QB": 0.9}}, {**TUNED, "lineup_dnp_factor": 1.6},
               {**TUNED, "lineup_dnp_factor": True}, {**TUNED, "corr_scale": None},
               {**TUNED, "spread": {**TUNED["spread"], "TE": 3.0}}, "not json", "[]", "1.0"]
        for i, doc in enumerate(bad):
            sim._CACHE.clear()
            p = sim.load_params(switch=on, tuned=self.switch(doc, f"t{i}.json"))
            self.assertIn("tune_error", p, doc)
            self.assertEqual({k: v for k, v in p.items() if k != "tune_error"}, RAW, doc)
        sim._CACHE.clear()
        p = sim.load_params(switch=on, tuned=Path(self.dir.name) / "missing.json")
        self.assertEqual({k: v for k, v in p.items() if k != "tune_error"}, RAW)
        with self.assertRaises(ValueError):
            sim.apply_tuned(RAW, {"spread": TUNED["spread"]})

    def test_the_range_table_never_takes_the_tuned_settings(self):
        """The card's floor and ceiling come from data/range_params.json; the simulator's tuned settings
        (data/sim_params_tuned.json) never reach it, switch on or off. Its spread comes only from
        data/range_spread.json, while the range-spread switch is on (reports/card_range_spread.md)."""
        raw = json.loads(sim.RANGE_PATH.read_text())
        card = json.loads(sim.RANGE_SPREAD_PATH.read_text())["spread"]
        for on in (True, False):
            sim._CACHE.clear()
            rp = sim.load_range_params(switch=self.switch({"on": on}, f"range_{on}.json"))
            self.assertNotIn("tuned", rp)
            self.assertNotIn("tune_error", rp)
            self.assertEqual({k: v for k, v in rp.items() if k not in ("spread", "range_spread")}, raw)
            if on:
                self.assertEqual(rp["spread"], {p: [v["lo"], v["hi"]] for p, v in card.items()})
            else:
                self.assertFalse(rp.get("spread"))
            self.assertNotEqual(rp.get("spread"), TUNED["spread"])
        sim._CACHE.clear()
        live = sim.load_range_params()
        self.assertNotIn("tuned", live)
        self.assertNotEqual(live.get("spread"), TUNED["spread"])


if __name__ == "__main__":
    unittest.main()
