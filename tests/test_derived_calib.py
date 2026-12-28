"""Offline tests for scripts/derived_calib.py: the calib-season derived values, each part behind its own switch.

Shipped: own_model.RIDGE on at QB, WR and DEF (owner, 27 Dec 2026; reports/calib_season_on.md Step 1; WR from
FIELDS_VERSION 22, round 4 task 2), matrix.RIDGE on; the Blend's Base member reads own_model.ridge too; the card range's season weights on (owner, 28 Dec 2026:
"Ranges only (Recommended)": sim.fit(ranges=True) reads 0.9 a season; the odds fit and corr_fit never do).
Off (every part off, as before the wiring): every wired number is byte-identical to before the wiring (own_model fit,
median fit and predictions at QB/WR/DEF, matrix.fit at QB/K/DEF/WR, sim.fit), the accessor hands
back today's objects, and the cache fingerprints are today's. On: each derived value is read,
exactly (a fit on the switch equals a fit with the constant set to the derived value), and
nothing else moves (RB/TE/K ridge, pooled matrix fits, corr_fit's season weights).

The captured hashes (BEFORE) were taken on synthetic rows before the wiring. If a fit changes
on purpose later, recapture them with the switch off.

    python -m unittest tests.test_derived_calib -v
"""
import hashlib
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import derived_calib as DC  # noqa: E402
import matrix as M  # noqa: E402
import own_model as OM  # noqa: E402
import sim  # noqa: E402
from test_own_model import synth  # noqa: E402

try:  # calibrate.py is offline analysis (numpy); the runtime stays stdlib
    import numpy as np
    import calibrate as C  # noqa: E402
except ImportError:
    np = C = None

# Captured on synthetic rows with the code before the wiring (switch off).
BEFORE = {"om_QB": "25ad4b9d6a5c7c4e", "om_pred_QB": "d86d598b3ae3a3eb", "om_WR": "92da99a289e0c4bc",
          "om_pred_WR": "ef8882a58068c1b7", "om_median_WR": "3d2cb53d6ea75cac", "om_DEF": "798f45f233c70c0b",
          "om_pred_DEF": "03b6e1c5874140ad", "mx_QB": "db82274a79543b95", "mx_K": "50399f8c3f52b12a",
          "mx_DEF": "0be28a029f8611e6", "mx_WR": "2a3a44b74fc2f225", "sim_fit": "26fca0ccf813f214"}
TODAY_SHARE = [0.50, 0.20, 0.12, 0.08, 0.05, 0.03, 0.02]

_ROWS = None


def rows():
    global _ROWS
    if _ROWS is None:
        _ROWS = synth(seasons=(2024, 2025), weeks=range(2, 12))
    return _ROWS


def h(x):
    return hashlib.sha1(json.dumps(x, sort_keys=True).encode()).hexdigest()[:16]


def sim_rows():
    return [{"season": r["season"] - (1 if i % 3 == 0 else 0), "week": r["week"], "pos": r["pos"], "proj": r["vol"],
             "p_play": 1.0, "played": r["played"], "actual": r["actual"] or 0.0} for i, r in enumerate(rows())]


def numbers() -> dict:
    """The wired numbers on the synthetic rows, hashed (as captured in BEFORE)."""
    rs, out = rows(), {}
    for pos in ("QB", "WR", "DEF"):
        m = OM.fit(rs, pos, 2025)
        out[f"om_{pos}"] = h([round(b, 9) for b in m["beta"]])
        out[f"om_pred_{pos}"] = h([round(OM.predict(m, r)[0], 9) for r in rs if r["pos"] == pos][:60])
        if pos == "WR":
            out["om_median_WR"] = h([round(b, 9) for b in OM.fit_median(rs, "WR", 2025, m)])
    for pos in ("QB", "K", "DEF", "WR"):
        out[f"mx_{pos}"] = h([round(b, 9) for b in M.fit(rs, (pos,), 2025, ["vol", "recent", "implied"])["beta"]])
    out["sim_fit"] = h(sim.fit(sim_rows(), 2025, 8))
    return out


OFF = {"own_model.RIDGE": False, "matrix.RIDGE": False, "sim.RANGE_SEASON_SHARE": False}


class Shipped(unittest.TestCase):
    """The state on the branch: own_model.RIDGE on at QB 1000, WR 3, DEF 100 (WR from FIELDS_VERSION 22, round 4
    task 2; owner, 27 Dec 2026: "... WR shrink 1 -> 3"), matrix.RIDGE and the card range's season weights on."""

    def test_shipped_switch_table(self):
        self.assertEqual(DC.ON, {"own_model.RIDGE": ("QB", "WR", "DEF"), "matrix.RIDGE": True,
                                 "sim.RANGE_SEASON_SHARE": True})

    def test_qb_wr_and_def_shrink_on_rest_today(self):
        self.assertEqual(OM.ridge("QB"), 1000.0)
        self.assertEqual(OM.ridge("WR"), 3.0)
        self.assertEqual(OM.ridge("DEF"), 100.0)
        for p in ("RB", "TE", "K"):
            self.assertEqual(OM.ridge(p), OM.RIDGE[p])
        self.assertEqual(OM.RIDGE, {"QB": 1.0, "RB": 1.0, "WR": 1.0, "TE": 1.0, "K": 1.0, "DEF": 1.0})
        self.assertEqual((M.ridge(("QB",)), M.ridge(("K",)), M.ridge(("DEF",))), (1000.0, 10.0, 3.0))
        self.assertIs(M.ridge(("WR",)), M.RIDGE)

    def test_wr_off_hands_back_todays_very_object(self):
        today = object()
        with mock.patch.dict(DC.ON, {"own_model.RIDGE": ("QB", "DEF")}):
            self.assertIs(DC.get("own_model.RIDGE", today, "WR"), today)
            self.assertEqual(OM.ridge("WR"), OM.RIDGE["WR"])

    def test_on_moves_the_wr_base_fit_off_is_todays(self):
        got = numbers()
        for k in ("om_WR", "om_pred_WR", "om_median_WR", "om_QB", "om_pred_QB", "om_DEF", "om_pred_DEF",
                  "mx_QB", "mx_K", "mx_DEF"):
            self.assertNotEqual(got[k], BEFORE[k], k)
        for k in ("mx_WR", "sim_fit"):
            self.assertEqual(got[k], BEFORE[k], k)
        with mock.patch.dict(DC.ON, {"own_model.RIDGE": ("QB", "DEF")}):
            off = numbers()
        for k in ("om_WR", "om_pred_WR", "om_median_WR"):
            self.assertEqual(off[k], BEFORE[k], k)

    def test_only_qb_wr_and_def_cache_keys_move(self):
        m = {"names": ["a"], "n": 10, "beta": [0.1, 0.2]}
        on = {p: (OM.median_cfg(p), OM.pe_cfg(p), OM.median_key(m, p)) for p in OM.RIDGE}
        with mock.patch.object(DC, "ON", OFF):
            off = {p: (OM.median_cfg(p), OM.pe_cfg(p), OM.median_key(m, p)) for p in OM.RIDGE}
        self.assertEqual(sorted(p for p in OM.RIDGE if on[p] != off[p]), ["DEF", "QB", "WR"])


class TestBlendReadsTheBaseShrink(unittest.TestCase):
    """The Blend's Base member reads the same shrink as Base (own_model.ridge), never the raw table: the export
    spec (blend_model.champion_spec, so champion_version), train_blend's champion fit, the champion walk
    (setup_champ.py) and the bakeoff engines' champion fit."""

    READERS = ("scripts/train_blend.py", "scripts/blend_model.py", "scripts/blend_live.py",
               "scripts/dev/bakeoff/setup_champ.py", "scripts/dev/bakeoff/engines.py")

    def test_no_reader_of_the_raw_table(self):
        for f in self.READERS:
            src = (ROOT / f).read_text()
            self.assertNotIn("OM.RIDGE.get", src, f)
            self.assertNotIn("OM.RIDGE[", src, f)
        for f in self.READERS[:2] + self.READERS[3:]:
            self.assertIn("OM.ridge(pos)", (ROOT / f).read_text(), f)

    def test_export_spec_follows_the_wr_switch(self):
        import blend_model as BM
        on = {p: BM.champion_version(p) for p in ("RB", "WR", "TE")}
        with mock.patch.dict(DC.ON, {"own_model.RIDGE": ("QB", "DEF")}):
            off = {p: BM.champion_version(p) for p in ("RB", "WR", "TE")}
        self.assertNotEqual(on["WR"], off["WR"])
        self.assertEqual((on["RB"], on["TE"]), (off["RB"], off["TE"]))

    def test_a_reader_of_the_raw_table_would_be_caught(self):
        """Breaking blend_model's spec back to the raw table loses the WR shrink (this suite would fail)."""
        import blend_model as BM
        on = BM.champion_version("WR")
        with mock.patch.object(OM, "ridge", lambda pos: OM.RIDGE.get(pos, 1.0)):
            self.assertNotEqual(BM.champion_version("WR"), on)


class Off(unittest.TestCase):
    def setUp(self):
        p = mock.patch.object(DC, "ON", OFF)
        p.start()
        self.addCleanup(p.stop)

    def test_switch_is_off(self):
        self.assertFalse(any(DC.on_for(n, k) for n in DC.DERIVED for k in (None, "QB", "WR", "DEF", "K")))

    def test_accessor_returns_todays_objects(self):
        for name, d in DC.DERIVED.items():
            today = object()
            self.assertIs(DC.get(name, today), today)
            for k in (d if isinstance(d, dict) else ()):
                self.assertIs(DC.get(name, today, k), today)
        for p in OM.RIDGE:
            self.assertEqual(OM.ridge(p), OM.RIDGE[p])
        self.assertIs(M.ridge(("QB",)), M.RIDGE)
        self.assertIs(M.ridge(("RB", "WR", "TE")), M.RIDGE)
        for back in range(-1, 9):
            self.assertEqual(sim.fit_share(2025 - back, 2025), sim.season_share(2025 - back, 2025))
        self.assertEqual(list(sim.SEASON_SHARE), TODAY_SHARE)

    def test_numbers_byte_identical_to_before(self):
        self.assertEqual(numbers(), BEFORE)

    def test_cache_fingerprints_are_todays(self):
        for p in OM.RIDGE:
            self.assertEqual(OM.median_cfg(p), [OM.FIELDS_VERSION, OM.LAD_EPS, OM.LAD_ITERS, OM.RIDGE.get(p, 1.0)])
            self.assertEqual(OM.pe_cfg(p)[3], OM.RIDGE.get(p, 1.0))

    def test_breaking_the_off_path_fails(self):
        """An accessor that ignores the switch changes the captured numbers (this suite would fail)."""
        def broken(name, today, key=None):
            d = DC.DERIVED[name]
            return d if key is None else d.get(key, today)
        with mock.patch.object(DC, "get", broken):
            got = numbers()
        self.assertNotEqual(got, BEFORE)
        self.assertNotEqual(OM.median_cfg("WR")[3], 3.0)       # restored after the patch

    def test_a_bare_false_switch_is_off_too(self):
        with mock.patch.object(DC, "ON", False):
            self.assertEqual(numbers(), BEFORE)


class On(unittest.TestCase):
    def setUp(self):
        p = mock.patch.object(DC, "ON", True)
        p.start()
        self.addCleanup(p.stop)

    def test_derived_values_are_read(self):
        self.assertEqual(OM.ridge("QB"), 1000.0)
        self.assertEqual(OM.ridge("WR"), 3.0)
        self.assertEqual(OM.ridge("DEF"), 100.0)
        for p in ("RB", "TE", "K"):
            self.assertEqual(OM.ridge(p), OM.RIDGE[p])
        self.assertEqual(M.ridge(("QB",)), 1000.0)
        self.assertEqual(M.ridge(("K",)), 10.0)
        self.assertEqual(M.ridge(("DEF",)), 3.0)
        self.assertIs(M.ridge(("WR",)), M.RIDGE)
        self.assertIs(M.ridge(("QB", "K")), M.RIDGE)           # a pooled fit keeps today's
        self.assertAlmostEqual(sim.range_share(2023, 2025), 0.81)
        self.assertEqual(sim.range_share(2018, 2025), 0.0)
        self.assertEqual(sim.fit_share(2023, 2025), 0.12)       # the odds keep today's table (owner, 28 Dec 2026)
        self.assertEqual(sim.season_share(2024, 2025), 0.20)    # corr_fit keeps today's table

    def test_only_the_derived_numbers_move(self):
        got = numbers()
        moved = {k for k in BEFORE if got[k] != BEFORE[k]}
        self.assertEqual(moved, set(BEFORE) - {"mx_WR", "sim_fit"})   # sim_fit is the odds fit: never moves

    def test_on_equals_the_constant_set_to_the_derived_value(self):
        rs = rows()
        on = {p: OM.fit(rs, p, 2025)["beta"] for p in ("QB", "WR", "DEF")}
        on_mx = M.fit(rs, ("K",), 2025, ["vol", "recent", "implied"])["beta"]
        on_sim = sim.fit(sim_rows(), 2025, 8, ranges=True)
        with mock.patch.object(DC, "ON", OFF), \
                mock.patch.dict(OM.RIDGE, DC.DERIVED["own_model.RIDGE"]), \
                mock.patch.object(M, "RIDGE", 10.0), \
                mock.patch.object(sim, "SEASON_SHARE", DC.DERIVED["sim.RANGE_SEASON_SHARE"]):
            for p in ("QB", "WR", "DEF"):
                self.assertEqual(OM.fit(rs, p, 2025)["beta"], on[p])
            self.assertEqual(M.fit(rs, ("K",), 2025, ["vol", "recent", "implied"])["beta"], on_mx)
            self.assertEqual(sim.fit(sim_rows(), 2025, 8, ranges=True), on_sim)

    def test_cache_fingerprints_follow_the_switch(self):
        self.assertEqual(OM.median_cfg("WR")[3], 3.0)
        self.assertEqual(OM.pe_cfg("QB")[3], 1000.0)
        self.assertEqual(OM.pe_cfg("RB")[3], OM.RIDGE["RB"])
        m = {"names": ["a"], "n": 10, "beta": [0.1, 0.2]}
        key_on = OM.median_key(m, "WR")
        with mock.patch.object(DC, "ON", OFF):
            self.assertNotEqual(OM.median_key(m, "WR"), key_on)

    @unittest.skipIf(C is None, "numpy not installed")
    def test_stdlib_matrix_fit_equals_its_numpy_twin(self):
        from test_calibrate import synth as csynth
        crows = csynth()
        D = C.Data(crows)
        train = (D.season < 2025) | ((D.season == 2025) & (D.week < 6))
        trows = [r for r, k in zip(crows, train) if k]
        for pos in ("QB", "K", "DEF"):
            ref = M.fit(trows, (pos,), 2025, ["sleeper", "vol", "implied"])
            got = C.fit_np(D, train, (pos,), 2025, ["sleeper", "vol", "implied"], C.DEFAULT,
                           DC.DERIVED["matrix.RIDGE"][pos])
            np.testing.assert_allclose(got["beta"], ref["beta"], rtol=1e-9, atol=1e-9)


class TestChallengersFollowTheSwitch(unittest.TestCase):
    """challengers.py (weekly champions and challengers) reads own_model.ridge(pos): its model fingerprint, its
    standard-library fit and its walks, so its caches and fits move with the champion's when the switch turns."""

    def test_fingerprint_is_todays_when_off_and_moves_when_on(self):
        import challengers as CH
        with mock.patch.object(DC, "ON", OFF):
            self.assertEqual(CH.model_config()["ridge"], dict(OM.RIDGE))
            off = json.dumps(CH.model_config(), sort_keys=True, default=str)
        with mock.patch.object(DC, "ON", True):
            on = CH.model_config()
            self.assertEqual(on["ridge"]["QB"], 1000.0)
            self.assertEqual(on["ridge"]["WR"], 3.0)
            self.assertEqual(on["ridge"]["DEF"], 100.0)
            self.assertEqual(on["ridge"]["RB"], OM.RIDGE["RB"])
            self.assertNotEqual(json.dumps(on, sort_keys=True, default=str), off)

    def test_no_reader_of_the_raw_table(self):
        src = (ROOT / "scripts" / "challengers.py").read_text()
        self.assertNotIn("OM.RIDGE.get", src)
        self.assertNotIn('"ridge": OM.RIDGE,', src)


if __name__ == "__main__":
    unittest.main()


class RangesOnly(unittest.TestCase):
    """Owner, 28 Dec 2026: "Ranges only (Recommended)". The card range's fit (sim.fit(ranges=True): data/range_params.json
    and its walk-forward scorers) reads 0.9 a season behind "sim.RANGE_SEASON_SHARE"; the odds fit (sim_fit.py params,
    data/sim_params.json), corr_fit and everything else keep SEASON_SHARE, switch on or off."""

    def test_shipped_on_and_the_range_table_moves(self):
        self.assertTrue(DC.on_for("sim.RANGE_SEASON_SHARE"))
        self.assertNotEqual(sim.fit(sim_rows(), 2025, 8, ranges=True), sim.fit(sim_rows(), 2025, 8))
        self.assertAlmostEqual(sim.range_share(2023, 2025), 0.81)

    def test_off_the_range_fit_equals_todays_shares_byte_for_byte(self):
        with mock.patch.object(DC, "ON", OFF):
            got = json.dumps(sim.fit(sim_rows(), 2025, 8, ranges=True), sort_keys=True)
            self.assertEqual(got, json.dumps(sim.fit(sim_rows(), 2025, 8), sort_keys=True))
            self.assertEqual(h(sim.fit(sim_rows(), 2025, 8, ranges=True)), BEFORE["sim_fit"])
            for back in range(-1, 9):
                self.assertEqual(sim.range_share(2025 - back, 2025), sim.season_share(2025 - back, 2025))

    def test_odds_fit_and_corr_fit_identical_on_and_off(self):
        import sim_fit as SF
        pr = {"opp:QB-DEF": [(s, w, 0.1 * w - 0.3, 0.05 * s - 101.2) for s in (2023, 2024, 2025) for w in range(2, 12)]}
        odds_on, corr_on = sim.fit(sim_rows(), 2025, 8), SF.corr_fit(pr, 2025, 8)
        with mock.patch.object(DC, "ON", OFF):
            self.assertEqual(json.dumps(sim.fit(sim_rows(), 2025, 8), sort_keys=True), json.dumps(odds_on, sort_keys=True))
            self.assertEqual(SF.corr_fit(pr, 2025, 8), corr_on)
        self.assertEqual(h(odds_on), BEFORE["sim_fit"])                      # the odds read today's table
        for back in range(-1, 9):
            self.assertEqual(sim.fit_share(2025 - back, 2025), sim.season_share(2025 - back, 2025))

    def test_writers_pick_the_right_table(self):
        """research_ranges and card_range_tune fit the card range (ranges=True); sim_fit.py params and sim_tune never do."""
        import re
        src = lambda name: (ROOT / "scripts" / name).read_text()   # noqa: E731
        self.assertIn("sim.fit(ownrows, season, last + 1, ranges=True)", src("research_ranges.py"))
        self.assertIn("sim.fit(rows, s, w, ranges=True)", src("card_range_tune.py"))
        for name in ("sim_fit.py", "sim_tune.py", "league_sim.py", "league_backtest.py"):
            self.assertIsNone(re.search(r"ranges\s*=\s*True", src(name)), name)
