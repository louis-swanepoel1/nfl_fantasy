"""The derived QB priors (reports/derive_qb_priors.md) sit behind two switches, both OFF:
own_model.DERIVED_QB (the QB's volume and catch-rate indices his receivers read: Base inputs, so Blend inputs) and
qb_context.DERIVED (the QB quality, EPA and form indices: no model input). Off, every reader returns today's
constant and every number is unchanged; on, the derived value. Standard library, synthetic data, no network.
    python -m unittest tests.test_derived_qb -v
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import own_model as OM  # noqa: E402
import qb_context as Q  # noqa: E402
from test_qb_context import S, game, league_games, make  # noqa: E402

VET, NEW = "00-VET", "00-NEW"
QC_TODAY = {"SHRINK_DB": 150, "SHRINK_DB_EPA": 150, "PRIOR": 0.85, "EPA_PRIOR": -0.08, "FORM_GAMES": 3,
            "FORM_SHRINK_DB": 100, "FORM_SHRINK_GAMES": 3}


def ctx():
    """VET: 12 starts for AAA (hot in his last 3); NEW: 2 starts for EEE. League rate about 0.40 a dropback."""
    games = league_games(range(1, 13))
    for w in range(1, 13):
        games[(S, w, "AAA")] = game(VET, rate=0.60 if w >= 10 else 0.45, epa=0.1, fpts=24 if w >= 10 else 16)
    for w in (11, 12):
        games[(S, w, "EEE")] = game(NEW, rate=0.45, epa=0.1)
    return make(games, kick_teams=("AAA", "BBB", "CCC", "DDD", "EEE"))


def numbers(c):
    return {g: (c.quality(g, S, 13), c.form(g, S, 13)) for g in (VET, NEW, None)}


class QbContextSwitch(unittest.TestCase):
    def test_off_by_default(self):
        self.assertIs(Q.DERIVED, False)

    def test_off_reads_todays_constants(self):
        for name, v in QC_TODAY.items():
            for new in (None, True, False):
                self.assertEqual(Q.prior(name, new), v, name)
                self.assertEqual(Q.prior(name, new, on=False), v, name)
        self.assertEqual((Q.SHRINK_DB, Q.PRIOR, Q.EPA_PRIOR, Q.FORM_GAMES, Q.FORM_SHRINK_DB, Q.FORM_SHRINK_GAMES),
                         (150, 0.85, -0.08, 3, 100, 3))

    def test_off_is_the_old_formula_exactly(self):
        c = ctx()
        lp, le = c.league_rate(S, 13)
        for g in (VET, NEW):
            games = c._own_games(g, S, 13)[:Q.QUALITY_GAMES]
            pts, epa, db = (sum(x[i] for x in games) for i in (5, 4, 3))
            want = ((pts + 150 * 0.85 * lp) / (db + 150) / lp, (epa + 150 * (le - 0.08)) / (db + 150) - le, db)
            self.assertEqual(c.quality(g, S, 13), want)
        recent, base = c._own_games(VET, S, 13)[:3], c._own_games(VET, S, 13)[3:13]
        b = (sum(x[5] for x in base) + 150 * 0.85 * lp) / (sum(x[3] for x in base) + 150)
        r = (sum(x[5] for x in recent) + 100 * b) / (sum(x[3] for x in recent) + 100)
        bf = sum(x[6] for x in base) / len(base)
        f = c.form(VET, S, 13)
        self.assertEqual(f["qb_form"], round(r / b, 3))
        self.assertEqual(f["qb_form_pts"], round((sum(x[6] for x in recent) + 3 * bf) / 6 / bf, 3))
        self.assertEqual(f["form_games"], 3)

    def test_on_reads_the_derived_values(self):
        self.assertEqual(Q.DERIVED_VALUES, {
            "SHRINK_DB": 250, "SHRINK_DB_EPA": 200, "PRIOR": {"new": 0.70, "vet": 1.05},
            "EPA_PRIOR": {"new": -0.12, "vet": 0.0}, "FORM_GAMES": 6, "FORM_SHRINK_DB": 300, "FORM_SHRINK_GAMES": 5})
        with mock.patch.object(Q, "DERIVED", True):
            self.assertEqual(Q.prior("SHRINK_DB"), 250)
            self.assertEqual(Q.prior("SHRINK_DB_EPA"), 200)
            self.assertEqual((Q.prior("PRIOR", True), Q.prior("PRIOR", False)), (0.70, 1.05))
            self.assertEqual((Q.prior("EPA_PRIOR", True), Q.prior("EPA_PRIOR", False)), (-0.12, 0.0))
            self.assertEqual((Q.prior("FORM_GAMES"), Q.prior("FORM_SHRINK_DB"), Q.prior("FORM_SHRINK_GAMES")), (6, 300, 5))

    def test_on_is_the_derived_formula(self):
        off = numbers(ctx())
        with mock.patch.object(Q, "DERIVED", True):
            c = ctx()
            self.assertTrue(c.is_new(NEW, S, 13) and c.is_new(None, S, 13))
            self.assertFalse(c.is_new(VET, S, 13))
            lp, le = c.league_rate(S, 13)
            for g, p, e in ((VET, 1.05, 0.0), (NEW, 0.70, -0.12)):
                games = c._own_games(g, S, 13)[:Q.QUALITY_GAMES]
                pts, epa, db = (sum(x[i] for x in games) for i in (5, 4, 3))
                want = ((pts + 250 * p * lp) / (db + 250) / lp, (epa + 200 * (le + e)) / (db + 200) - le, db)
                self.assertEqual(c.quality(g, S, 13), want)
            recent, base = c._own_games(VET, S, 13)[:6], c._own_games(VET, S, 13)[6:16]
            b = (sum(x[5] for x in base) + 250 * 1.05 * lp) / (sum(x[3] for x in base) + 250)
            r = (sum(x[5] for x in recent) + 300 * b) / (sum(x[3] for x in recent) + 300)
            bf = sum(x[6] for x in base) / len(base)
            f = c.form(VET, S, 13)
            self.assertEqual(f["qb_form"], round(r / b, 3))
            self.assertEqual(f["qb_form_pts"], round((sum(x[6] for x in recent) + 5 * bf) / 11 / bf, 3))
            self.assertEqual(f["form_games"], 6)
            on = numbers(c)
        # a new QB is rated lower and a veteran higher than under the one prior; an unknown QB reads the new-QB prior
        self.assertLess(on[NEW][0][0], off[NEW][0][0])
        self.assertGreater(on[VET][0][0], off[VET][0][0])
        self.assertAlmostEqual(on[None][0][0], 0.70)
        self.assertAlmostEqual(off[None][0][0], 0.85)
        self.assertEqual(numbers(ctx()), off)        # and off again: unchanged

    def test_a_start_counts_from_the_dropback_bar_and_only_before_the_week(self):
        games = league_games(range(1, 13))
        for w in range(1, 10):
            games[(S, w, "AAA")] = game(VET, db=35 if w <= 7 else 5)
        c = make(games)
        self.assertTrue(c.is_new(VET, S, 10))            # 7 starts with 10+ dropbacks, 2 cameos
        games[(S, 10, "AAA")] = game(VET)
        c = make(games)
        self.assertTrue(c.is_new(VET, S, 10))            # week 10 itself is not "before"
        self.assertFalse(c.is_new(VET, S, 11))


if __name__ == "__main__":
    unittest.main()
