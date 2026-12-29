"""Rule 1's WR carry-over share (owner, 25 Dec 2026: "I believe recent targets matter"; reports/wr_carryover_share.md,
registry reports/registry/wr_carryover_share.jsonl). Behind model.WR_CARRY_ON, ON since 26 Dec 2026 (owner; FIELDS_VERSION 21): from a WR's 3rd healthy game,
last season's healthy games sit inside this season's target share at c of a game, fading to game k
(model.WR_CARRY_FORM). Off is today's share exactly; on, the share follows F*'s formula, at WR only, and only at a new
FIELDS_VERSION (the WR Blend store and walk-forward rebuilt), never silently. Standard library, no network.

The data here are synthetic: a minimal Data with rows and team totals, and rule 3's noise marked by a fixed rule
(a 45+ pass game is noise), so the hand formula below is independent of the code under test."""
from __future__ import annotations

import random
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import model  # noqa: E402
import own_model as OM  # noqa: E402

LIVE = (model.WR_CARRY_ON, model.WR_CARRY_POS, dict(model.WR_CARRY_FORM))   # read before any test patches it
MEASURED_AT = 20          # the FIELDS_VERSION stage 2's arms were measured against (ON is built at 21)
BIG = model.BIG_PASS_GAME


def data(season, games, pos="WR", team="AAA", week=None, gsis="G1"):
    """games: (week, targets, team targets, team attempts), any order. A Data with his rows and his team's totals."""
    rows, tm = {}, {}
    for wk, tg, ttg, att in games:
        rows[wk] = {"targets": tg, "carries": 1.0, "team": team, "position": pos}
        tm[(team, wk)] = {"att": att, "tgt": ttg, "car": 25.0}
    last = max((g[0] for g in games), default=0)
    return SimpleNamespace(season=season, week=week or last + 1, rows={gsis: rows}, team=tm, snap={},
                           reported=set(), last_team={gsis: team}, hurt={}, out_now=set())


def mark(d, games, *a, **k):
    """Rule 3 for these tests: a 45+ pass game is noise, nothing else."""
    for g in games:
        g["noise"] = ["big"] if g["team_att"] >= BIG else []


def role(d, prev, gsis="G1"):
    with mock.patch.object(model, "_mark_noise", mark), mock.patch.object(model.HS, "on", lambda pos: False):
        return model.role(d, gsis, "Some Receiver", "AAA", prev=prev)


def season_games(n, seed, start=1, big_every=0):
    r = random.Random(seed)
    return [(start + i, float(r.randint(2, 11)), float(r.randint(28, 40)),
             (BIG + 3) if big_every and i % big_every == 1 else 33.0) for i in range(n)]


def hand(cur, prev, n_from=3, form=None, carry=True):
    """The served share by hand: the 4-game window (4-3-2-1 x noise weight, last season's fill x0.5) and the season
    share (noise-weighted); from game 3 0.25 window + 0.75 season share, the season share carrying last season's games
    under F* when `carry`."""
    nw = lambda att: model.NOISE_WEIGHT if att >= BIG else 1.0          # noqa: E731
    cur_l = sorted(cur, key=lambda g: -g[0])          # latest first
    prev_l = sorted(prev, key=lambda g: -g[0])
    win = [(g[1] / g[2], nw(g[3])) for g in cur_l[:4]]
    win += [(g[1] / g[2], 0.5 * nw(g[3])) for g in prev_l[:4 - len(win)]]
    wts = [w * f for w, (_, f) in zip((4, 3, 2, 1), win)]
    r4 = sum(w * s for w, (s, _) in zip(wts, win)) / sum(wts)
    n = len(cur_l)
    if n < n_from:
        return r4
    q = [nw(g[3]) for g in cur_l]
    num, den = sum(a * g[1] / g[2] for a, g in zip(q, cur_l)), sum(q)
    F = form or LIVE[2]
    if carry and prev_l and n <= F["k"]:
        last = prev_l[:F["last"]]
        fc = F["c"] * (F["k"] + 1 - n) / (F["k"] - 2)
        num += fc * sum(nw(g[3]) * g[1] / g[2] for g in last)
        den += fc * sum(nw(g[3]) for g in last)
    return 0.25 * r4 + 0.75 * num / den


def driver_share(rec, form=None):
    """scripts/dev/wrcarry/search.py's candidate share for family (p), on a dump-shaped record (win: [share, carry,
    weight, this season]; sea: [share, carry, noise weight, week]; prev: [share, noise weight, week]), in plain
    Python: control = R4 under 3 games, else 0.25 R4 + 0.75 S; (p) for 3 <= n <= k with last season's games."""
    F = form or LIVE[2]
    win, sea, pv = rec["win"], rec["sea"], rec["prev"]
    r4 = sum(g[0] * g[2] for g in win) / sum(g[2] for g in win)
    n = len(sea)
    if n < 3:
        return r4
    Q, QS = sum(g[2] for g in sea), sum(g[2] * g[0] for g in sea)
    pq = sum(g[1] for g in pv[:F["last"]])
    if n <= F["k"] and pq > 0:
        fc = F["c"] * (F["k"] + 1 - n) / (F["k"] - 2)
        return 0.25 * r4 + 0.75 * (QS + fc * sum(g[1] * g[0] for g in pv[:F["last"]])) / (Q + fc * pq)
    return 0.25 * r4 + 0.75 * QS / Q


class Base(unittest.TestCase):
    def setUp(self):           # each test starts from the research state: today's split as shipped, the carry off
        for name, v in (("WR_CARRY_ON", False), ("WR_CARRY_POS", ("WR",)), ("WR_CARRY_FORM", dict(LIVE[2])),
                        ("SHARE_SPLIT_TUNED", True), ("SHARE_SPLIT_POS", ("WR", "TE", "RB"))):
            p = mock.patch.object(model, name, v)
            p.start()
            self.addCleanup(p.stop)

    def case(self, n, m, seed, pos="WR", big_every=0):
        cur = season_games(n, seed, big_every=big_every)
        prev = season_games(m, seed + 1000, big_every=big_every)
        d = data(2026, cur, pos)
        p = data(2025, prev, pos, week=19) if m else None
        return cur, prev, d, p


class Shipped(Base):
    def test_committed_switch_is_on_at_wr_only(self):
        """Shipped ON (owner, 26 Dec 2026: "Switch on, push when ready (Recommended)"; reports/wr_carry_on.md), WR only,
        at FIELDS_VERSION 21. Switching it back off (or widening it to TE/RB) without new stores fails here."""
        self.assertIs(LIVE[0], True)
        self.assertEqual(LIVE[1], ("WR",))
        self.assertGreaterEqual(OM.FIELDS_VERSION, MEASURED_AT + 1)   # 21 built it; 22: K/DEF priors (no WR store change)
        self.assertEqual(LIVE[2], {"from_game": 3, "c": 0.4, "k": 24, "last": 17})

    def test_on_is_refused_at_the_measured_version(self):
        """On changes `vol`, `share` and `exp_targets` on WR rows, which the Base model and the WR Blend's stores read:
        on only at a new FIELDS_VERSION (21+), with the WR store and walk-forward rebuilt, on the owner's word."""
        if LIVE[0]:
            self.assertGreater(OM.FIELDS_VERSION, MEASURED_AT, "WR_CARRY_ON needs FIELDS_VERSION 21+ (stores rebuilt)")
        self.assertFalse(LIVE[0] and OM.FIELDS_VERSION <= MEASURED_AT)


class Off(Base):
    def test_off_is_today_s_share(self):
        for n, m, big in ((1, 10, 0), (2, 17, 0), (3, 17, 0), (4, 0, 0), (5, 3, 2), (9, 17, 3), (13, 12, 0), (25, 17, 4)):
            cur, prev, d, p = self.case(n, m, 40 + n, big_every=big)
            r = role(d, p)
            self.assertAlmostEqual(r["share"], hand(cur, prev, carry=False), places=12, msg=(n, m))

    def test_off_ignores_last_season_beyond_the_fill(self):
        cur, prev, d, p = self.case(6, 17, 7)
        a = role(d, p)
        p2 = data(2025, [(w, t * 3, tt, att) for w, t, tt, att in prev], week=19)   # last season's shares tripled
        b = role(d, p2)
        self.assertEqual(a["share"], b["share"])           # six games: no fill, so last season does not count
        self.assertEqual(a["window"], b["window"])


class On(Base):
    def setUp(self):
        super().setUp()
        p = mock.patch.object(model, "WR_CARRY_ON", True)
        p.start()
        self.addCleanup(p.stop)

    def test_formula_at_each_game_count(self):
        k = LIVE[2]["k"]
        for n in (1, 2, 3, 4, 5, 8, k, k + 1, k + 5):
            for big in (0, 3):
                cur, prev, d, p = self.case(n, 17, 300 + n, big_every=big)
                r = role(d, p)
                self.assertAlmostEqual(r["share"], hand(cur, prev), places=12, msg=(n, big))
                if n < 3 or n > k:          # outside 3..k: today's share exactly
                    with mock.patch.object(model, "WR_CARRY_ON", False):
                        self.assertEqual(r["share"], role(d, p)["share"], (n, big))

    def test_it_moves_the_share_where_it_applies(self):
        cur, prev, d, p = self.case(3, 17, 5)
        on = role(d, p)["share"]
        with mock.patch.object(model, "WR_CARRY_ON", False):
            off = role(d, p)["share"]
        self.assertNotAlmostEqual(on, off, places=4)

    def test_last_l_games_only(self):
        cur, prev, d, p = self.case(4, 17, 11)
        F = dict(LIVE[2], last=5)
        with mock.patch.object(model, "WR_CARRY_FORM", F):
            self.assertAlmostEqual(role(d, p)["share"], hand(cur, prev, form=F), places=12)

    def test_no_last_season_is_unchanged(self):
        for n in (3, 6, 12):
            cur, prev, d, p = self.case(n, 0, 70 + n)
            r = role(d, None)
            with mock.patch.object(model, "WR_CARRY_ON", False):
                self.assertEqual(r["share"], role(d, None)["share"])
            self.assertAlmostEqual(r["share"], hand(cur, []), places=12)

    def test_window_carry_and_other_outputs_unchanged(self):
        cur, prev, d, p = self.case(5, 17, 21)
        on = role(d, p)
        with mock.patch.object(model, "WR_CARRY_ON", False):
            off = role(d, p)
        for key in ("window", "weights", "carry_share", "share_l4", "used_prev_season", "excluded", "missed"):
            self.assertEqual(on[key], off[key], key)
        self.assertEqual(set(on), set(off))

    def test_healthy_share_path_drops_last_seasons_played_hurt_games(self):
        """The fully-healthy share (healthy_share on, a played-hurt game this season) carries last season's games
        without the weeks he played hurt, as its fill does: marking them hurt reads as if he never played them."""
        cur, prev, d, p = self.case(6, 17, 41)
        d.hurt, d.listed_now = {"G1": {2}}, set()
        hurt_weeks = {15, 16, 17}                      # among the latest 17: dropping them changes the carry
        p.hurt = {"G1": set(hurt_weeks)}
        gone = data(2025, [g for g in prev if g[0] not in hurt_weeks], week=19)

        def hs(prev_data):
            with mock.patch.object(model, "_mark_noise", mark), mock.patch.object(model.HS, "on", lambda pos: True):
                return model.role(d, "G1", "Some Receiver", "AAA", prev=prev_data)["healthy_share"]
        a, b = hs(p), hs(gone)
        self.assertIsNotNone(a)
        self.assertAlmostEqual(a["share_healthy"], b["share_healthy"], places=12)
        p.hurt = {}                                    # not marked hurt: those games count, so the share differs
        self.assertNotAlmostEqual(hs(p)["share_healthy"], a["share_healthy"], places=5)

    def test_te_and_rb_unchanged(self):
        for pos in ("TE", "RB"):
            for n in (3, 5, 10):
                cur, prev, d, p = self.case(n, 17, 90 + n, pos=pos)
                on = role(d, p)
                with mock.patch.object(model, "WR_CARRY_ON", False):
                    off = role(d, p)
                self.assertEqual(on, off, (pos, n))

    def test_stored_rows_fixture_matches_the_stage1_driver(self):
        """Store-against-live parity in small: 20 synthetic WRs as the stage-1 dump stores them (window, season games,
        last season's games), the driver's candidate formula against model.role with the switch on. The full check on
        every stored WR row is scripts/dev/wrcarry/parity.py (reports/wr_carryover_share.md, Stage 2)."""
        rng = random.Random(2026)
        for i in range(20):
            n, m = rng.randint(1, 27), rng.choice((0, 2, 5, 17, 17))
            cur, prev, d, p = self.case(n, m, 500 + i, big_every=rng.choice((0, 2, 4)))
            r = role(d, p)
            nw = lambda g: model.noise_weight(g, "WR")        # noqa: E731
            rec = {"win": [[g["share"], g["carry_share"], w, g["season"] == 2026] for g, w in zip(r["window"], r["weights"])],
                   "sea": [[g["share"], g["carry_share"], nw(g), g["week"]] for g in r["games"] if g["healthy"]],
                   "prev": [[g[1] / g[2], model.NOISE_WEIGHT if g[3] >= BIG else 1.0, g[0]]
                            for g in sorted(prev, key=lambda g: -g[0])] if m else []}
            self.assertAlmostEqual(r["share"], driver_share(rec), places=12, msg=(i, n, m))


class Breaks(Base):
    """The rule's edges are tested. Checked by hand when the switch was wired (reports/wr_carryover_share.md, Stage 2):
    applying it to TE fails test_te_and_rb_unchanged; applying it from game 2 fails test_formula_at_each_game_count;
    a wrong fade (k - n) fails three tests. Here: the formula really differs at game 2, so such a break is visible."""

    def test_a_break_would_show(self):
        cur, prev, d, p = self.case(2, 17, 3)
        self.assertNotAlmostEqual(hand(cur, prev, n_from=2), hand(cur, prev), places=4)


if __name__ == "__main__":
    unittest.main()
