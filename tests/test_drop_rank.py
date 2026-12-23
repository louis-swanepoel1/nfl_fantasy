"""Drops are ranked on what the best lineup loses without them (waivers.DropCost), in the weeks after
this one, Weeks 15-17 at 1.5x (owner, 4 Dec 2026: "Drop warren is still a suggestion in waivers. This
is wrong ... He is the Te to play for me rest of season, right?"). Warren was on bye in Week 13, so
the board's lineup benched him that week and every drop rule read "this week's starter" only: a TE
who starts every week after his bye read as a bench player. A player who starts in any week left is
never a stream's bench drop (waivers.bench_drop), and every drop choice reads the same method."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
sys.path.insert(0, os.path.dirname(__file__))
import waivers  # noqa: E402
from model import LAST_REG_WEEK, PLAYOFF_WEEKS, PLAYOFF_WEIGHT  # noqa: E402

WK = 13
LATER = range(WK + 1, LAST_REG_WEEK + 1)
SLOTS = ["QB", "RB", "WR", "WR", "TE", "FLEX", "K", "DEF"]


def card(pid, pos, weekly):
    vals = [v or 0.0 for v in weekly.values()]
    return {"id": pid, "name": pid.upper(), "pos": pos,
            "ros": {"weekly": weekly, "value": round(sum(vals) / len(vals), 2), "byes": []}}


def flat(v, this=None):
    return {WK: v if this is None else this, **{w: v for w in LATER}}


def roster(te_bye=11.0, te_backup=9.0, wr_bench=8.0):
    """Two TEs: one on bye this week who starts every week after it, one who starts this week only;
    a WR who never starts. The flex is taken by a better back."""
    return [card("qb", "QB", flat(18.0)), card("rb1", "RB", flat(14.0)), card("rb2", "RB", flat(12.0)),
            card("wr1", "WR", flat(13.0)), card("wr2", "WR", flat(12.0)),
            card("te_bye", "TE", {WK: None, **{w: te_bye for w in LATER}}),
            card("te_now", "TE", flat(te_backup, this=10.0)),
            card("wr_bench", "WR", flat(wr_bench)),
            card("k", "K", flat(8.0)), card("def", "DEF", flat(7.0))]


def drop_rows(cards, dc, this_week_lineup=("te_now",)):
    rows = []
    for c in cards:
        if c["pos"] not in ("RB", "WR", "TE"):
            continue
        rows.append(dc.mark({"player_id": c["id"], "name": c["name"], "pos": c["pos"], "ros": c["ros"]["value"],
                             "starter": c["id"] in this_week_lineup, "keeper_loss": 0.0}))
    return rows


_SWITCH_OFF = []


def setUpModule():
    """These tests pin today's mechanics with team_weight.MODE "today" (rule 8's old 1.5 x playoff chance on Weeks
    15-17); the flat mode (owner, 23 Dec 2026: "Flat now, log per-team") is tested in tests/test_team_weight.py."""
    from unittest import mock as _m
    p = _m.patch("team_weight.MODE", "today")
    p.start()
    _SWITCH_OFF.append(p)


def tearDownModule():
    while _SWITCH_OFF:
        _SWITCH_OFF.pop().stop()


class DropCostRank(unittest.TestCase):
    def setUp(self):
        self.cards = roster()
        self.dc = waivers.DropCost(SLOTS, self.cards, WK)
        self.rows = drop_rows(self.cards, self.dc)
        self.by = {d["player_id"]: d for d in self.rows}
        # The bye costs him rest of season: he reads lower than the TE who starts this week.
        self.assertLess(self.by["te_bye"]["ros"], self.by["te_now"]["ros"] + 0.5)

    def test_a_te_on_bye_who_starts_later_is_not_the_first_drop(self):
        out = waivers.drop_candidates_by_cost(list(self.rows), WK)
        ids = [d["player_id"] for d in out]
        self.assertEqual(ids, ["wr_bench", "te_now"])          # te_bye starts later weeks: not listed
        self.assertEqual(self.by["te_bye"]["start_weeks"], list(LATER))
        self.assertEqual(self.by["te_now"]["start_weeks"], [])
        # Losing him puts the other TE in: 2 a week, playoff weeks 1.5x.
        weeks = sum(PLAYOFF_WEIGHT if w in PLAYOFF_WEEKS else 1.0 for w in LATER)
        self.assertAlmostEqual(self.by["te_bye"]["lineup_cost"], round(2.0 * weeks, 1))

    def test_a_bench_player_who_never_starts_is_still_the_first_drop(self):
        d = self.by["wr_bench"]
        self.assertEqual(d["start_weeks"], [])
        self.assertEqual(d["lineup_cost"], 0.0)
        self.assertTrue(waivers.bench_drop(d))
        self.assertEqual(waivers.drop_candidates_by_cost(list(self.rows), WK)[0]["player_id"], "wr_bench")

    def test_never_a_stream_drop(self):
        """Rule 8: a one-week stream drops a bench player only, and bench means every week left."""
        self.assertFalse(waivers.bench_drop(self.by["te_bye"]))     # not this week's starter, but starts later
        self.assertFalse(self.by["te_bye"]["starter"])
        self.assertFalse(waivers.bench_drop(self.by["te_now"]))     # this week's starter
        self.assertTrue(waivers.bench_drop(self.by["wr_bench"]))
        self.assertFalse(waivers.bench_drop({**self.by["wr_bench"], "auto_sub_for": "X"}))

    def test_the_plan_never_streams_over_him(self):
        """build_plan's one-week DEF stream (the bench drop rule, then claim_plan): a back on bye this
        week who starts in weeks to come is never its drop; the same back with no start weeks is."""
        from test_waiver_streams import StreamDrops
        sd = StreamDrops()
        pool = [{"player_id": "51", "pos": "RB", "ros": 8.0}]
        later = {"player_id": "78", "name": "Bye Back", "pos": "RB", "ros": 7.5, "starter": False,
                 "start_weeks": list(LATER)}
        p = sd.plan(pool, [later])
        self.assertEqual([s["drop"]["name"] for s in p["steps"] if s["add"]["pos"] == "DEF"], [])
        p = sd.plan(pool, [{**later, "start_weeks": []}])
        self.assertEqual([s["drop"]["name"] for s in p["steps"] if s["add"]["pos"] == "DEF"], ["Bye Back"])
        # claim_plan on its own refuses him too.
        blk = sd.out(pool)["defense"]
        cp = waivers.claim_plan(blk, "DEF", sd.market, 48, [{**later, "cost": 0.0}], set(), blk["stream"], "Wed")
        self.assertEqual(cp["steps"], [])

    def test_a_target_takes_the_drop_the_lineup_misses_least(self):
        """A TE pickup better than both: the bye TE's drop costs nothing once the pickup starts in
        his place, but the bench WR still costs less (nobody starts there)."""
        te = ("TE", {w: 12.0 for w in LATER})
        cands = [self.by["te_bye"], self.by["te_now"], self.by["wr_bench"]]
        self.assertEqual(self.dc.best_drop(cands, te)["player_id"], "wr_bench")
        # Without the bench WR, either TE leaves a 12 TE in his place: the same loss, and the tie
        # goes to the player who isn't in this week's lineup.
        self.assertAlmostEqual(self.dc.loss("te_bye", te), self.dc.loss("te_now", te), places=6)
        self.assertEqual(self.dc.best_drop(cands[:2], te)["player_id"], "te_bye")
        # A pickup who never starts: never the TE who starts later.
        rb = ("RB", {w: 5.0 for w in LATER})
        self.assertEqual(self.dc.best_drop([self.by["te_bye"], self.by["te_now"]], rb)["player_id"], "te_now")

    def test_playoff_weeks_count_one_and_a_half(self):
        """Two bench backs who each start one week: the one who starts in a playoff week costs more."""
        po, reg = PLAYOFF_WEEKS[0], min(LATER)
        self.assertNotIn(reg, PLAYOFF_WEEKS)
        cards = [card("rb1", "RB", flat(14.0)), card("rb2", "RB", flat(10.0)),
                 card("a", "RB", {w: (12.0 if w == reg else 1.0) for w in [WK, *LATER]}),
                 card("b", "RB", {w: (12.0 if w == po else 1.0) for w in [WK, *LATER]})]
        dc = waivers.DropCost(["RB", "FLEX"], cards, WK)
        # Each is 2 over rb2 in his one week, with the same rest of season: only the weight differs.
        self.assertAlmostEqual(dc.loss("a"), 2.0)
        self.assertAlmostEqual(dc.loss("b"), 2.0 * PLAYOFF_WEIGHT)
        rows = [r for r in drop_rows(cards, dc, ()) if r["player_id"] in ("a", "b")]
        self.assertEqual(rows[0]["ros"], rows[1]["ros"])
        self.assertTrue(all(r["start_weeks"] for r in rows))     # each starts one week: neither is listed,
        b_, a_ = sorted(rows, key=lambda r: r["name"], reverse=True)   # but a target's drop is ranked on it
        self.assertEqual(dc.best_drop([b_, a_])["player_id"], "a")

    def test_a_bye_cover_no_better_than_waivers_is_still_bench(self):
        """With the waiver floor (the free agent still there), a back who starts only to cover a
        bye, at the pool's level or below, is a bench drop; the TE who starts after his bye is not."""
        bye_wk = min(LATER)
        cards = [c for c in roster() if c["id"] not in ("rb1", "rb2")] + [
            card("rb1", "RB", {w: (None if w == bye_wk else 14.0) for w in [WK, *LATER]}),
            card("rb2", "RB", {w: (None if w == bye_wk else 12.0) for w in [WK, *LATER]}),
            card("cover", "RB", flat(6.0))]
        bare = waivers.DropCost(SLOTS, cards, WK)
        self.assertEqual(bare.starts("cover"), [bye_wk])                  # no floor: he covers the bye
        dc = waivers.DropCost(SLOTS, cards, WK, {"RB": 7.0, "WR": 7.0, "TE": 6.0})
        self.assertEqual(dc.starts("cover"), [])
        self.assertEqual(dc.loss("cover"), 0.0)
        self.assertEqual(dc.starts("te_bye"), list(LATER))
        # Losing the bye TE now costs what he adds over the better of the other TE and the pool.
        self.assertGreater(dc.loss("te_bye"), 0.0)

    def test_a_spare_k_covering_a_bye_is_bench_with_a_k_floor(self):
        """B1: a second K who starts only in the kept K's bye week, no better than a free-agent K,
        is a bench drop once K has a waiver floor (DropCost's floors come from every position)."""
        bye_wk = min(LATER)
        cards = [c for c in roster() if c["id"] != "k"] + [
            card("k", "K", {w: (None if w == bye_wk else 9.0) for w in [WK, *LATER]}),
            card("k2", "K", flat(7.0))]
        bare = waivers.DropCost(SLOTS, cards, WK, {"RB": 7.0, "WR": 7.0, "TE": 6.0})
        self.assertEqual(bare.starts("k2"), [bye_wk])                       # no K floor: a starter
        self.assertGreater(bare.loss("k2"), 0.0)
        dc = waivers.DropCost(SLOTS, cards, WK, {"RB": 7.0, "WR": 7.0, "TE": 6.0, "K": 7.5})
        self.assertEqual(dc.starts("k2"), [])
        self.assertEqual(dc.loss("k2"), 0.0)
        d = dc.mark({"player_id": "k2", "name": "K2", "pos": "K", "ros": 7.0, "starter": False})
        self.assertTrue(waivers.bench_drop(d))
        # A hair over the floor in his one week (under MIN_GAIN) is still bench; a clear edge is not.
        edge = lambda v: waivers.DropCost(SLOTS, cards[:-1] + [card("k2", "K", flat(v))], WK,  # noqa: E731
                                          {"K": 7.5}).starts("k2")
        self.assertEqual(edge(7.5 + waivers.MIN_GAIN - 0.1), [])
        self.assertEqual(edge(7.5 + waivers.MIN_GAIN + 0.1), [bye_wk])

    def test_a_pickup_who_plays_this_week_counts_this_week(self):
        """N1: X, a back who starts only this week (the other back is on bye), costs nothing after
        it, so on the later weeks alone he is the drop. For a free agent who plays this week the
        claim lands before X's game: losing X this week costs more than losing Y, a bench back who
        starts later weeks only as a flex."""
        rb1 = card("rb1", "RB", {WK: None, **{w: 14.0 for w in LATER}})
        x = card("x", "RB", flat(5.0, this=10.0))
        y = card("y", "RB", flat(6.0, this=1.0))
        cards = [rb1, x, y]
        this = {"rb1": 0.0, "x": 10.0, "y": 1.0}
        dc = waivers.DropCost(["RB", "FLEX"], cards, WK, this_week=this)
        fa = ("WR", {WK: 8.0, **{w: 4.0 for w in LATER}})
        rows = [{"player_id": "x", "name": "X", "ros": 6.0, "starter": True},
                {"player_id": "y", "name": "Y", "ros": 5.0, "starter": False}]
        self.assertEqual(dc.best_drop(rows, fa)["player_id"], "x")              # later weeks only
        self.assertEqual(dc.best_drop(rows, fa, now=True)["player_id"], "y")    # this week counts
        self.assertAlmostEqual(dc.loss("x", fa, now=True), 2.0)                 # 11 -> 9 this week
        # Once X's game has kicked off his points are banked: this week costs nothing for him.
        locked = waivers.DropCost(["RB", "FLEX"], cards, WK, this_week=this, locked={"x"})
        self.assertEqual(locked.best_drop(rows, fa, now=True)["player_id"], "x")

    def test_number_shown_is_the_ranking_number(self):
        out = waivers.drop_candidates_by_cost(list(self.rows), WK)
        weeks = sum(PLAYOFF_WEIGHT if w in PLAYOFF_WEEKS else 1.0 for w in LATER)
        for d in out:
            self.assertAlmostEqual(d["cost_wk"], d["lineup_cost"] / weeks, places=2)
            self.assertEqual(d["cost_from"], WK + 1)
        self.assertEqual([d["cost_wk"] for d in out], sorted(d["cost_wk"] for d in out))

    def test_keeper_value_counts(self):
        d = {**self.by["wr_bench"], "keeper_loss": 30.0}
        self.dc.mark(d)
        self.assertEqual(d["lineup_cost"], 30.0)
        out = waivers.drop_candidates_by_cost([d, self.by["te_now"], self.by["te_bye"]], WK)
        self.assertEqual(out[-1]["player_id"], "wr_bench")

    def test_ties_and_missing_cost(self):
        a = {**self.by["wr_bench"], "player_id": "a", "name": "A", "ros": 9.0}
        b = {**self.by["wr_bench"], "player_id": "b", "name": "B", "ros": 8.0}
        s = {**self.by["wr_bench"], "player_id": "s", "name": "S", "ros": 1.0, "starter": True}
        none = {**self.by["wr_bench"], "player_id": "n", "name": "N", "lineup_cost": None}
        out = waivers.drop_candidates_by_cost([none, s, a, b], WK, n=4)
        self.assertEqual([d["player_id"] for d in out], ["b", "a", "s", "n"])   # this week's starter after
        self.assertIsNone(out[-1]["cost_wk"])

    def test_keeps_the_input_order(self):
        rows = list(self.rows)
        before = [d["player_id"] for d in rows]
        waivers.drop_candidates_by_cost(rows, WK)
        self.assertEqual([d["player_id"] for d in rows], before)   # the plan reads it


class BuildReadsDropCost(unittest.TestCase):
    """waivers.build on the fixture board: DropCost gets the waiver floors, each target's drop is
    chosen with the pickup in his place, and a possible keeper is never a drop anywhere."""

    @staticmethod
    def build(**patches):
        from unittest import mock
        from test_waiver_streams import ImportanceIsBounded
        made, adds = [], []
        real_init, real_best = waivers.DropCost.__init__, waivers.DropCost.best_drop

        def init(self, *a, **kw):
            real_init(self, *a, **kw)
            made.append(self)

        def best(self, drops, add=None, now=False):
            adds.append(add)
            return real_best(self, drops, add, now)
        import contextlib
        with contextlib.ExitStack() as st:
            st.enter_context(mock.patch.object(waivers.DropCost, "__init__", init))
            st.enter_context(mock.patch.object(waivers.DropCost, "best_drop", best))
            for k, v in patches.items():
                st.enter_context(mock.patch(k, v))
            w, _, _ = ImportanceIsBounded.build()
        return w, made, adds

    def test_floors_and_the_pickup_in_place(self):
        w, made, adds = self.build()
        self.assertEqual(len(made), 1)
        dc = made[0]
        later = [dc.floors[x] for x in dc.weeks]
        self.assertTrue(later and all(f is not None and max(f) > 0 for f in later), later)   # M6: no floors
        for pos in ("K", "DEF"):                                     # B1: K and DEF floors too
            j = dc.slots.index(pos)
            self.assertTrue(any(f[j] > 0 for f in later), (pos, later))
        self.assertTrue(w["targets"])
        self.assertTrue(adds and all(a is not None and a[0] in ("RB", "WR", "TE") for a in adds), adds)   # M8
        # The page's asterisk in words reads each target's chance to play this week (astWords).
        self.assertTrue(all("this_week_p_play" in t for t in w["targets"]))

    def test_a_possible_keeper_is_never_a_drop(self):
        base, _, _ = self.build()
        first = base["drop_candidates"][0]["player_id"]
        self.assertIn(first, [t["drop"]["player_id"] for t in base["targets"]])
        w, _, _ = self.build(**{"keepers.is_possible_keeper": lambda kc, pid: pid == first})
        name = base["drop_candidates"][0]["name"]
        self.assertNotIn(first, [d["player_id"] for d in w["drop_candidates"]])
        self.assertNotIn(first, [t["drop"]["player_id"] for t in w["targets"]])
        self.assertNotIn(name, [s.get("drop") for s in w["second_look"]])
        steps = w["plan"].get("steps") or []
        self.assertNotIn(first, [str((s.get("drop") or {}).get("id")) for s in steps])
        runs = [x.get("drop") for r in w["plan"].get("later_runs") or [] for x in r.get("retry", []) + r.get("alternatives", [])]
        self.assertNotIn(name, runs)


class ReviewFixes2(unittest.TestCase):
    """Review fixes 2 (11 Dec 2026): S1 DropCost weighs weeks as the rows and bids do
    (bid_value.week_weights); S2 a chance-scaled later week counts in full at 50%+, else a hole."""

    def test_s1_the_cheaper_drop_flips_with_my_playoff_chance(self):
        a = card("a", "RB", {15: 3.0, 16: 3.0, 17: 3.0})
        b = card("b", "RB", {14: 4.0})
        low = waivers.bid_value.week_weights(WK, 0.2)
        dc = waivers.DropCost(["FLEX"], [a, b], WK, weights=low)
        self.assertAlmostEqual(dc.loss("a"), 2.7)
        self.assertEqual(dc.best_drop([a, b])["id"], "a")
        flat_ = waivers.DropCost(["FLEX"], [a, b], WK)              # a playoff chance of 1: 1.5x
        self.assertEqual(flat_.best_drop([a, b])["id"], "b")
        rows = [{"player_id": "a", "lineup_cost": dc.loss("a")}, {"player_id": "b", "lineup_cost": dc.loss("b")}]
        out = waivers.drop_candidates_by_cost(rows, WK, weights=low)
        self.assertEqual(out[0]["player_id"], "a")
        self.assertAlmostEqual(out[0]["cost_wk"], round(2.7 / sum(low[w] for w in LATER), 2))

    def test_s2_a_chance_scaled_week_counts_in_full_or_as_a_hole(self):
        def qb(pb):
            c = card("q", "QB", {14: 20.0 * pb, 15: 20.0})
            c["ros"]["p_back"] = {14: pb, 15: 1.0}
            return c
        for pb, want in ((0.6, 20.0), (0.5, 20.0), (0.4, None), (0.0, None)):
            dc = waivers.DropCost(["QB"], [qb(pb)], WK)
            self.assertEqual(dc.val["q"].get(14), want, pb)
        dc = waivers.DropCost(["QB"], [qb(0.6)], WK)
        self.assertEqual(waivers.start_week_gain(dc, None, ("QB", {14: 14.0, 15: 14.0}), WK + 1), {})
        dc = waivers.DropCost(["QB"], [qb(0.4)], WK)
        self.assertEqual(waivers.start_week_gain(dc, None, ("QB", {14: 14.0, 15: 14.0}), WK + 1), {14: 14.0})


if __name__ == "__main__":
    unittest.main()


class SkippedBidIsNoClaim(unittest.TestCase):
    """A value rounded up to $1 (0.97) that the bid rule skips is no plan step (review N-A, 4 Dec)."""

    def row(self, cls):
        return {"gain": 0.59, "importance": {"class": cls, "value_dollars": 1.0, "verdict": "skip",
                                             "pts_over_lineup": 0.6}}

    def test_depth_and_plan_targets_follow_the_bid_verdict(self):
        import waivers as W
        # 11 Dec 2026: no depth_target; a row that plays is a plan target whatever his class
        self.assertFalse(W.plan_target(self.row("bench")))
        self.assertFalse(W.plan_target(self.row("starter_soon")))
        ok = self.row("bench"); ok["importance"]["verdict"] = "claim"
        self.assertTrue(W.plan_target(ok))

    def test_a_free_add_needs_no_dollar_value(self):
        """Game day, after the run, he's a free add: worth taking on points alone (owner, 4 Dec)."""
        import waivers as W
        for cls, fn in (("bench", W.plan_target), ("starter_soon", W.plan_target)):
            r = self.row(cls); r["importance"]["value_dollars"] = 0.4
            self.assertFalse(fn(r))
            r["availability"] = {"status": "free_agent"}
            self.assertTrue(fn(r))
            r["importance"]["pts_over_lineup"] = 0.2
            self.assertFalse(fn(r))

