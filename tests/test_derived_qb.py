"""The derived QB priors (reports/derive_qb_priors.md) sit behind two switches:
own_model.DERIVED_QB (OFF; the QB's volume and catch-rate indices his receivers read: Base inputs, so Blend inputs) and
qb_context.DERIVED (the QB quality, EPA and form indices: no model input; ON since the owner's card of 23 Dec
2026). Off, every reader returns the old constant and every number is the old one; on, the derived value. Standard library, synthetic data, no network.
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
import test_own_model as T  # noqa: E402
from test_qb_context import S, game, league_games, make  # noqa: E402

WIRED: dict = {"QB_K": 6.0}      # own_model.QB_VALUES as committed (reports/derive_qb_priors.md)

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
    def test_on_is_the_shipped_state(self):
        """Owner, 23 Dec 2026 (option card "Test the rating as an input"): the split rating is on."""
        self.assertIs(Q.DERIVED, True)
        self.assertEqual((Q.prior("PRIOR", True), Q.prior("PRIOR", False), Q.prior("SHRINK_DB")), (0.70, 1.05, 250))

    def test_off_reads_todays_constants(self):
        for name, v in QC_TODAY.items():
            for new in (None, True, False):
                self.assertEqual(Q.prior(name, new, on=False), v, name)
                with mock.patch.object(Q, "DERIVED", False):
                    self.assertEqual(Q.prior(name, new), v, name)
        self.assertEqual((Q.SHRINK_DB, Q.PRIOR, Q.EPA_PRIOR, Q.FORM_GAMES, Q.FORM_SHRINK_DB, Q.FORM_SHRINK_GAMES),
                         (150, 0.85, -0.08, 3, 100, 3))

    def test_off_is_the_old_formula_exactly(self):
        with mock.patch.object(Q, "DERIVED", False):
            self._old_formula()

    def _old_formula(self):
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
        with mock.patch.object(Q, "DERIVED", False):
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
        with mock.patch.object(Q, "DERIVED", False):
            self.assertEqual(numbers(ctx()), off)    # and off again: unchanged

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


OM_TODAY = {"QB_K": 8.0, "QB_K_CR": 120.0, "QB_DECAY": 0.75, "QB_MAX_STARTS": 50, "QB_PRIOR_STARTS": 8,
            "QB_MIN_ATT": 10, "QB_START_SHARE": 0.8}
OTHER = {"QB_K": 2.0, "QB_K_CR": 30.0, "QB_DECAY": 0.4, "QB_MAX_STARTS": 4, "QB_PRIOR_STARTS": 3, "QB_MIN_ATT": 30,
         "QB_START_SHARE": 0.7}


def fields(starter="qb2"):
    """The Warren case of tests.test_own_model.QBVolume: a new low-volume QB starts for the TE's and WR's team."""
    case = T.QBVolume("test_same_qb_changes_nothing")
    # a backup throws 10 of T1's passes in four of qb2's 2025 games: 72% of the attempts, under today's 80%
    h = case._hist([T._stat("qbx", "QB", w, att=10, season="2025", team="T1") for w in range(1, 5)])
    rows = OM.add_fields(case._rows(starter), h)
    return rows, {q: h.qb_index(q, 2026, 9) for q in ("qb1", "qb2", "qb3", "nobody")}


class OwnModelSwitch(unittest.TestCase):
    def test_off_by_default(self):
        self.assertIs(OM.DERIVED_QB, False)

    def test_off_reads_todays_constants(self):
        for name, v in OM_TODAY.items():
            self.assertEqual(OM.qbv(name), v, name)
            self.assertEqual(OM.qbv(name, on=False), v, name)
            self.assertEqual(getattr(OM, name), v, name)

    def test_off_ignores_the_table(self):
        base = fields()
        with mock.patch.object(OM, "QB_VALUES", dict(OTHER)):
            self.assertEqual(fields(), base)

    def test_the_committed_table(self):
        self.assertEqual(OM.QB_VALUES, WIRED)
        self.assertTrue(set(OM.QB_VALUES) <= set(OM_TODAY))
        for name, v in OM_TODAY.items():
            self.assertEqual(OM.qbv(name, on=True), WIRED.get(name, v), name)

    def test_on_equals_the_constant_changed(self):
        """For every prior: the switch with one value listed gives exactly the fields and the QB indices that
        changing the module constant gives (so a research walk at a value is the switch at that value), and the
        other priors keep today's."""
        base = fields()
        moved = set()
        for name, v in OTHER.items():
            with mock.patch.object(OM, name, v):
                want = fields()
            with mock.patch.object(OM, "DERIVED_QB", True), mock.patch.object(OM, "QB_VALUES", {name: v}):
                self.assertEqual(OM.qbv(name), v)
                self.assertEqual([OM.qbv(n) for n in OM_TODAY if n != name], [x for n, x in OM_TODAY.items() if n != name])
                got = fields()
            self.assertEqual(got, want, name)
            if got != base:
                moved.add(name)
        self.assertEqual(fields(), base)                       # and off again: unchanged
        # deliberately breaking a reader (a prior that no longer reaches qb_index) fails here
        self.assertEqual(moved, set(OTHER) - {"QB_PRIOR_STARTS"})      # the prior's own case is below

    def test_prior_starts_reaches_the_prior(self):
        """Eight QBs' first seasons: 20 targets a game in their first three starts, 40 after. The prior of an
        unknown QB is the mean of the first QB_PRIOR_STARTS starts, so 3 reads lower than 8."""
        pw, sched = [], []
        for i in range(8):
            for w in range(1, 11):
                n = 20 if w <= 3 else 40
                pw += [T._stat(f"q{i}", "QB", w, att=n, season="2025", team=f"P{i}"),
                       dict(T._stat(f"w{i}", "WR", w, n, season="2025", team=f"P{i}"), receptions=str(n * 0.6))]
        for w in range(1, 11):          # a steady league around them
            for i in range(8, 16):
                pw += [T._stat(f"q{i}", "QB", w, att=40, season="2025", team=f"P{i}"),
                       dict(T._stat(f"w{i}", "WR", w, 40, season="2025", team=f"P{i}"), receptions=str(24))]
            sched += [{"season": "2025", "week": str(w), "game_type": "REG", "home_team": f"P{i}", "away_team": f"P{i + 8}"}
                      for i in range(8)]

        def prior():
            # the steady QBs are first-round picks: another draft group, so the unknown QB's prior is the eight's
            return OM.History({2025: pw, 2026: []}, sched,
                              draft={f"q{i}": (2020, 5, 1) for i in range(8, 16)}).qb_prior("nobody", 2026)

        base = prior()
        with mock.patch.object(OM, "QB_PRIOR_STARTS", 3):
            want = prior()
        with mock.patch.object(OM, "DERIVED_QB", True), mock.patch.object(OM, "QB_VALUES", {"QB_PRIOR_STARTS": 3}):
            got = prior()
        self.assertEqual(got, want)
        self.assertLess(got["tgt"], base["tgt"])
        self.assertEqual(prior(), base)

    def test_on_moves_the_receivers_of_a_new_qb_only(self):
        (rows, idx) = fields()
        with mock.patch.object(OM, "DERIVED_QB", True), mock.patch.object(OM, "QB_VALUES", {"QB_K": 2.0}):
            rows2, idx2 = fields()
            same, _ = fields("qb1")
        te, te2 = ({r["gsis"]: r for r in x}["te"] for x in (rows, rows2))
        self.assertLess(te2["om_qvol"], te["om_qvol"])         # less prior: his own low volume counts for more
        self.assertLess(idx2["qb2"]["tgt"], idx["qb2"]["tgt"])
        self.assertEqual(idx2["nobody"], idx["nobody"])        # no starts: the prior itself, whatever its weight
        self.assertEqual({r["gsis"]: r for r in same}["te"]["om_qvol"], 1.0)   # same QB as before: nothing to move
        for r, r2 in zip(rows, rows2):
            if r["pos"] == "QB":
                self.assertEqual(r, r2)                        # QB rows read none of these priors


if __name__ == "__main__":
    unittest.main()
