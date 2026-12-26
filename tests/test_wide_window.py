"""The wide adoption window in the experiment harness (own_model_eval.walk_window / by_pos_season(window=)):
the control scores exactly 0 in every scored season at every position, seasons from 2021 are the six-season
harness's to the bit, the default path is unchanged, and pre-2021 fits (QB, K, DEF only) lift the six-season cut
whatever data/fit_seasons.json says. Synthetic rows; numpy (skips without it)."""
import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import history_window as HW  # noqa: E402
import own_model as OM  # noqa: E402

try:
    import numpy as np
    import calibrate as C  # noqa: E402
    import own_model_eval as E  # noqa: E402
    from test_own_model import synth  # noqa: E402
except ImportError:
    np = C = E = synth = None
NEEDS_NUMPY = unittest.skipIf(E is None, "numpy not installed")
WEEKS = range(2, 7)
W = HW.Window("wide")


def rows_wide():
    wide = synth(seasons=tuple(range(2012, 2021)), weeks=WEEKS, seed=8)
    for r in wide:
        r["_wide"] = True
        r.pop("sleeper", None)            # no Sleeper projection before 2020
    return wide


def data(rows):
    D = C.Data(rows)
    D.is_wide = np.array([bool(r.get("_wide")) for r in rows])
    return D, E.Cols(D)


def fn(p):
    return OM.FEATURES[p]


@NEEDS_NUMPY
class WideWindow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.today = synth(seasons=(2020, 2021, 2022), weeks=WEEKS, seed=4)
        cls.wide = rows_wide()
        cls.D, cls.cols = data(copy.deepcopy(cls.today) + copy.deepcopy(cls.wide))
        cls.n = len(cls.today)
        cls.base = E.walk_window(cls.D, cls.cols, fn, W)
        cls.D6 = C.Data(copy.deepcopy(cls.today))
        cls.cols6 = E.Cols(cls.D6)
        cls.base6 = E.walk(cls.D6, cls.cols6, fn)

    def test_control_zero_everywhere(self):
        tab = E.by_pos_season(self.D, self.base, self.base, window=W)
        for p in OM.POSITIONS + ("ALL",):
            seas = tab[p]["seasons"]
            want = [s for s in W.seasons_for(p) if s <= 2022]
            self.assertEqual(sorted(seas), want, p)
            for s, d in seas.items():
                self.assertGreater(d["n"], 0)
                self.assertEqual((d["gain"], d["se"]), (0, 0), (p, s))
            self.assertEqual((tab[p]["pooled"]["gain"], tab[p]["pooled"]["se"]), (0, 0), p)

    def test_2021_on_identical_to_six_season_harness(self):
        k = np.isin(self.D6.season, E.TARGETS)
        self.assertTrue(np.array_equal(self.base[:self.n][k], self.base6[k], equal_nan=True))
        alt6 = E.walk(self.D6, self.cols6, fn, ridge={p: 3.0 for p in OM.POSITIONS})
        altw = E.walk_window(self.D, self.cols, fn, W, ridge={p: 3.0 for p in OM.POSITIONS})
        t6 = E.by_pos_season(self.D6, self.base6, alt6)
        tw = E.by_pos_season(self.D, self.base, altw, window=W)
        for p in OM.POSITIONS:
            self.assertEqual({s: d for s, d in tw[p]["seasons"].items() if s >= 2021}, t6[p]["seasons"], p)

    def test_scored_seasons_and_sources(self):
        got = ~np.isnan(self.base)
        for p in OM.POSITIONS:
            first = HW.ADOPT_FROM[p]
            seas = set(self.D.season[got & (self.D.pos == p)].tolist())
            self.assertEqual(min(seas), first, p)
        # today's 2020 pack rows are never scored; wide rows are never scored from 2021
        self.assertFalse(got[:self.n][self.D.season[:self.n] == 2020].any())

    def test_pre2021_trains_on_wide_rows_only(self):
        rows = copy.deepcopy(self.today) + copy.deepcopy(self.wide)
        for r in rows[:self.n]:
            if r["season"] == 2020 and r.get("actual") is not None:
                r["actual"] = r["actual"] * 7 + 40          # today's 2020 rows poisoned
        D, cols = data(rows)
        got = E.walk_window(D, cols, fn, W)
        early = D.season < 2021
        self.assertTrue(np.array_equal(got[early & D.is_wide], self.base[early & self.D.is_wide], equal_nan=True))
        self.assertFalse(np.array_equal(got[~D.is_wide], self.base[~self.D.is_wide], equal_nan=True))

    def test_rb_wr_te_not_scored_before_2021(self):
        # QB, K and DEF only (idea qkd_window): RB/WR/TE wide rows are never scored or trained on
        rows = copy.deepcopy(self.today) + copy.deepcopy(self.wide)
        for r in rows[self.n:]:
            if r["pos"] in ("RB", "WR", "TE") and r.get("actual") is not None:
                r["actual"] = r["actual"] * 9 + 50
        D, cols = data(rows)
        got = E.walk_window(D, cols, fn, W)
        self.assertTrue(np.array_equal(got, self.base, equal_nan=True))
        skill = np.isin(D.pos, ["RB", "WR", "TE"])
        self.assertFalse((~np.isnan(got) & skill & (D.season < 2021)).any())

    def test_default_path_unchanged(self):
        self.assertTrue(np.array_equal(E.walk_window(self.D6, self.cols6, fn, None), self.base6, equal_nan=True))
        self.assertTrue(np.array_equal(E.walk_window(self.D6, self.cols6, fn, HW.Window("six")), self.base6,
                                       equal_nan=True))
        alt6 = self.base6 + 0.5
        self.assertEqual(E.by_pos_season(self.D6, self.base6, alt6),
                         E.by_pos_season(self.D6, self.base6, alt6, window=None))
        self.assertEqual(E.by_pos_season(self.D6, self.base6, alt6),
                         E.by_pos_season(self.D6, self.base6, alt6, window=HW.Window("six")))

    def test_lifted_cut_weights(self):
        import model
        D = self.D
        idx = D.is_wide & (D.pos == "QB") & D.trainable & (D.season <= 2020)
        saved = model._FIT_SEASONS
        try:
            # pin the cut ON here, whatever data/fit_seasons.json ships (the owner lifted it on 25 Dec)
            model._FIT_SEASONS = {"ramp_cut": True, "ramp_renorm": False, "warning": None}
            w_cut = E.ramp_weights(D, idx, 2020, first=2012)
            with E.lifted_cut():
                w_free = E.ramp_weights(D, idx, 2020, first=2012)
            old = D.season[idx] < 2014                  # seven and eight seasons back
            self.assertEqual(float(w_cut[old].sum()), 0.0)
            self.assertGreater(float(w_free[old].sum()), 0.0)
            self.assertTrue(model.fit_seasons()["ramp_cut"])      # restored after the block
            self.assertTrue(np.array_equal(E.ramp_weights(D, idx, 2020),
                                           E.ramp_weights(D, idx, 2020, first=None)))
        finally:
            model._FIT_SEASONS = saved

    def test_walk_window_lifts_the_cut_for_pre2021_fits_whatever_the_file_says(self):
        """walk_window fits every pre-2021 season with the six-season cut lifted (lifted_cut), seasons from 2021
        with the setting as loaded, and puts model._FIT_SEASONS back afterwards; under either file setting."""
        import model
        saved = model._FIT_SEASONS
        real_fit, real_pred = E.fit_gated, E.predict_gated
        try:
            for ramp_cut in (True, False):
                setting = {"ramp_cut": ramp_cut, "ramp_renorm": False, "warning": None}
                model._FIT_SEASONS = setting
                seen = []

                def fit(D, cols, train, pos, s, names, r, calib, opts=None):
                    seen.append((s, model.fit_seasons()["ramp_cut"], (opts or {}).get("ramp_first")))
                    return None

                E.fit_gated, E.predict_gated = fit, (lambda D, cols, pair, test, pos, names: 0.0)
                E.walk_window(self.D, self.cols, fn, W)
                E.fit_gated, E.predict_gated = real_fit, real_pred
                self.assertIs(model._FIT_SEASONS, setting, ramp_cut)                    # restored
                early = [x for x in seen if x[0] < 2021]
                late = [x for x in seen if x[0] >= 2021]
                self.assertTrue(early and late)
                self.assertEqual({x[1] for x in early}, {False}, ramp_cut)               # cut lifted
                self.assertEqual({x[2] for x in early}, {2012})                          # QB/K/DEF fit from 2012
                self.assertEqual({x[1] for x in late}, {ramp_cut})                       # as the file has it
                self.assertEqual({x[2] for x in late}, {None})
        finally:
            E.fit_gated, E.predict_gated = real_fit, real_pred
            model._FIT_SEASONS = saved


if __name__ == "__main__":
    unittest.main()
