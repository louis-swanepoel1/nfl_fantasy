"""Go for it (scripts/go_for_it.py, bid_value.go_for_it_bid, waivers.go_for_it_rows; owner, 13 Dec 2026).

The trigger's cut follows the league's live slots and team count, only the first week counts, K/DEF/QB never
qualify, the price comes from the claim history's percentiles and is capped at my FAAB, and a bid rises only
for a Go for it player who starts for me now."""
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts")]

import bid_value  # noqa: E402
import go_for_it as G  # noqa: E402
import suggestions as S  # noqa: E402

LEAGUE = ["QB", "RB", "WR", "WR", "TE", "FLEX", "FLEX", "K", "DEF", "BN", "BN", "BN", "BN", "IR"]


def pool(pos: str, n: int, top: float = 30.0, step: float = 0.5, prefix: str = ""):
    """n players at pos with falling values: (pid, pos, value)."""
    return [(f"{prefix or pos}{i + 1}", pos, top - step * i) for i in range(n)]


class Cut(unittest.TestCase):
    def test_twelve_team_cut_is_the_research_cut(self):
        self.assertEqual(G.starter_counts(LEAGUE, 12), {"RB": 24, "WR": 36, "TE": 12})

    def test_ten_teams_and_two_rb_slots_change_it(self):
        self.assertEqual(G.starter_counts(LEAGUE, 10), {"RB": 20, "WR": 30, "TE": 10})
        two_rb = ["QB", "RB", "RB", "WR", "WR", "TE", "FLEX", "K", "DEF"]
        self.assertEqual(G.starter_counts(two_rb, 12), {"RB": 30, "WR": 30, "TE": 12})

    def test_superflex_goes_to_the_qb_and_bench_never_counts(self):
        sf = ["QB", "RB", "WR", "TE", "SUPER_FLEX", "BN", "BN", "IR", "TAXI"]
        self.assertEqual(G.starter_counts(sf, 12), {"RB": 12, "WR": 12, "TE": 12})

    def test_the_cut_moves_who_qualifies(self):
        vals = pool("RB", 30)
        twelve = G.ranks(vals, G.starter_counts(LEAGUE, 12))
        ten = G.ranks(vals, G.starter_counts(LEAGUE, 10))
        self.assertIn("RB24", twelve)
        self.assertNotIn("RB25", twelve)
        self.assertIn("RB20", ten)
        self.assertNotIn("RB21", ten)
        self.assertEqual(twelve["RB1"], 1)


def fa(pid, pos, **kw):
    return {"player_id": pid, "name": f"Player {pid}", "pos": pos, "team": "MIA", **kw}


PRICES = {"RB": {"median": 20, "bid": 37, "chase": 50, "n": 40, "basis": "first"},
          "WR/TE": {"median": 7, "bid": 14, "chase": 25, "n": 70, "basis": "first"}}


class Trigger(unittest.TestCase):
    def setUp(self):
        self.counts = G.starter_counts(LEAGUE, 12)
        self.vals = pool("RB", 40) + pool("WR", 50) + pool("TE", 20)

    def test_a_free_agent_inside_the_cut_is_flagged_the_first_time_only(self):
        rows = G.find([fa("RB10", "RB"), fa("RB30", "RB")], self.vals, self.counts, {}, 2026, PRICES, 200)
        self.assertEqual([r["player_id"] for r in rows], ["RB10"])          # RB30 is outside the top 24
        again = G.find([fa("RB10", "RB")], self.vals, self.counts, {(2026, "RB10"): 9}, 2026, PRICES, 200)
        self.assertEqual(again, [])                                           # he qualified in Week 9 already
        other_season = G.find([fa("RB10", "RB")], self.vals, self.counts, {(2025, "RB10"): 9}, 2026, PRICES, 200)
        self.assertEqual(len(other_season), 1)                                # last season doesn't count

    def test_qb_k_and_def_never_qualify(self):
        vals = self.vals + [("Q1", "QB", 99.0), ("K1", "K", 99.0), ("D1", "DEF", 99.0)]
        rows = G.find([fa("Q1", "QB"), fa("K1", "K"), fa("D1", "DEF")], vals, self.counts, {}, 2026, PRICES, 200)
        self.assertEqual(rows, [])
        self.assertEqual(set(G.ranks(vals, self.counts)) & {"Q1", "K1", "D1"}, set())

    def test_first_weeks_and_week_ranks_from_model_rows(self):
        rows = [{"season": 2026, "week": w, "pos": "RB", "sleeper_id": pid, "v": v, "p_play": p}
                for w, pid, v, p in ((5, "a", 20.0, 1.0), (5, "b", 3.0, 1.0), (7, "b", 22.0, 1.0), (8, "a", 25.0, 0.0))]
        counts = {"RB": 1, "WR": 0, "TE": 0}
        wr = G.week_ranks(rows, lambda r: r["v"] * r["p_play"], counts)
        self.assertEqual(wr[(2026, 5)], {"a": 1})
        self.assertEqual(wr[(2026, 7)], {"b": 1})
        self.assertEqual(wr[(2026, 8)], {})                                  # 0 to play never qualifies
        self.assertEqual(G.first_weeks(wr), {(2026, "a"): 5, (2026, "b"): 7})

    def test_reason_words(self):
        mates = [{"name": "Starter Back", "share": 0.6, "status": "out"}]
        self.assertEqual(G.reason("RB", 9, [], mates), "Starter's role with Starter Back out")
        games = [{"played": True, "snap": 0.8}, {"played": True, "snap": 0.3}, {"played": True, "snap": 0.2}]
        self.assertEqual(G.reason("RB", 9, games, []), "First starter's workload of his season")
        games2 = games + [{"played": True, "snap": 0.6}]
        self.assertEqual(G.reason("RB", 9, games2, [], ["Snap share 80% last game, up from 25%"]),
                         "Snap share 80% last game, up from 25%")
        self.assertEqual(G.reason("WR", 30, [], []), "Our numbers have him WR30 this week")


def claim(season, leg, pid, bid, processed=None):
    return {"season": season, "leg": leg, "player_id": pid, "bid": bid, "roster_id": 1, "processed": processed or 0}


class Price(unittest.TestCase):
    def test_percentiles_of_the_class_claims(self):
        bids = [0, 2, 5, 10, 12, 20, 25, 30, 37, 40, 50, 60]
        claims, wr = [], {}
        for i, b in enumerate(bids):
            pid = f"r{i}"
            claims.append(claim(2025, 5, pid, b))
            wr.setdefault((2025, 5), {})[pid] = 1
            claims.append(claim(2025, 9, pid, 99))            # a later claim on him: not his first week
            wr.setdefault((2025, 9), {})[pid] = 1
        pos_of = lambda pid: "RB"  # noqa: E731
        cb = G.class_bids(claims, pos_of, wr, current=2026, week=14)
        self.assertEqual(cb["RB"]["basis"], "first")
        self.assertEqual(sorted(cb["RB"]["bids"]), bids)
        pr = G.price(cb["RB"])
        self.assertEqual((pr["median"], pr["bid"], pr["chase"], pr["n"]),
                         (G.quantile(bids, 0.5), G.quantile(bids, 0.75), G.quantile(bids, 0.9), 12))
        self.assertEqual((pr["bid"], pr["chase"]), (40, 50))
        self.assertIsNone(cb["WR/TE"]["basis"])               # no receiver claims: no price
        self.assertIsNone(G.price(cb["WR/TE"]))

    def test_claims_this_week_or_later_are_not_history(self):
        claims = [claim(2026, 14, f"p{i}", 80) for i in range(10)]
        wr = {(2026, 14): {f"p{i}": 1 for i in range(10)}}
        self.assertEqual(G.class_bids(claims, lambda p: "RB", wr, current=2026, week=14)["RB"]["bids"], [])
        self.assertEqual(len(G.class_bids(claims, lambda p: "RB", wr, current=2026, week=15)["RB"]["bids"]), 10)

    def test_too_few_first_week_claims_fall_back_to_starter_weeks(self):
        claims, wr = [], {}
        for i in range(G.MIN_CLAIMS):
            claims.append(claim(2025, 6, f"x{i}", 10 + i))
            wr.setdefault((2025, 4), {})[f"x{i}"] = 1          # first qualified in Week 4, claimed for Week 6
            wr.setdefault((2025, 6), {})[f"x{i}"] = 1
        cb = G.class_bids(claims, lambda p: "WR", wr)
        self.assertEqual(cb["WR/TE"]["basis"], "starter")
        self.assertEqual(len(cb["WR/TE"]["bids"]), G.MIN_CLAIMS)

    def test_the_claim_week_follows_the_kickoff(self):
        t = datetime(2025, 10, 1, 14, tzinfo=timezone.utc)
        kos = {(2025, "p"): {4: t - timedelta(days=4), 5: t + timedelta(days=3)}}
        c = claim(2025, 4, "p", 30, processed=t.timestamp() * 1000)
        self.assertEqual(G.claim_week(c, kos), 5)              # the next game after the run
        self.assertEqual(G.claim_week(c, None), 4)             # no kickoffs: Sleeper's leg

    def test_bid_is_capped_at_my_faab_and_says_each_figure_once(self):
        pr = PRICES["RB"]
        self.assertEqual(G.capped(pr, 200), (37, 50))
        self.assertEqual(G.capped(pr, 41.5), (37, 41))
        self.assertEqual(G.capped(pr, 20), (20, 20))
        self.assertEqual(G.bid_text(pr, 200, 37, True, False), ("Bid $37; $50 if others chase", 50))
        self.assertEqual(G.bid_text(pr, 20, 20, True, False), ("Bid $20 (all your FAAB)", None))
        self.assertEqual(G.bid_text(pr, 200, None, False, False)[0], "Goes for about $37; he wouldn't start for you now")
        self.assertEqual(G.bid_text(pr, 200, None, True, True)[0], "Free to add now")
        self.assertIn("Too few", G.bid_text(None, 200, None, True, False)[0])
        # the basis leaves out a median the band already says
        same = {**pr, "median": 37}
        self.assertNotIn("half went", G.basis_text(same, "RB", "Bid $37; $50 if others chase"))
        self.assertIn("half went for $20", G.basis_text(pr, "RB", "Bid $37; $50 if others chase"))
        self.assertIn("RBs claimed here", G.basis_text(pr, "RB", ""))                     # not "rbs"

    def test_find_without_bid_of_caps_a_starter_now_row(self):
        counts = G.starter_counts(LEAGUE, 12)
        row = {"importance": {"class": "starter now"}, "drop": {"name": "Bench Guy"}}
        got = G.find([fa("RB3", "RB")], pool("RB", 30), counts, {}, 2026, PRICES, 30, {"RB3": row})
        self.assertEqual((got[0]["bid"], got[0]["bid_text"], got[0]["drop"]), (30, "Bid $30 (all your FAAB)", "Bench Guy"))


def imp(cls="starter now", suggested=7, value=12.0, verdict="bid to win"):
    return {"class": cls, "suggested": suggested, "value_dollars": value, "verdict": verdict,
            "why": f"Starts now · +3.1 over X. Worth ${value:.0f} · market $6 · bid ${suggested} (over 75% of similar wins)."}


class Bids(unittest.TestCase):
    def test_only_a_starter_now_go_for_it_row_rises(self):
        up = bid_value.go_for_it_bid(imp(), 37, 200)
        self.assertEqual((up["suggested"], up["verdict"]), (37, "go for it"))
        self.assertIn("bid $37 (go for it", up["why"])
        self.assertEqual(up["why"].count("$37"), 1)
        for other in (imp("starter soon"), imp("bench", 1), imp("future", 2)):
            self.assertIsNone(bid_value.go_for_it_bid(other, 37, 200), other["class"])

    def test_never_above_faab_never_lowered_and_goals_still_count(self):
        self.assertEqual(bid_value.go_for_it_bid(imp(), 37, 25.9)["suggested"], 25)
        self.assertIsNone(bid_value.go_for_it_bid(imp(suggested=45), 37, 200))              # already over the price
        self.assertIsNone(bid_value.go_for_it_bid(imp(value=0.4), 37, 200))                 # worth nothing to my goals
        self.assertIsNone(bid_value.go_for_it_bid(imp(verdict="free agent", suggested=0), 37, 200))
        self.assertIsNone(bid_value.go_for_it_bid(imp(), None, 200))


class Wiring(unittest.TestCase):
    """waivers.go_for_it_rows on a stub board: the band's rows, and only the Go for it starter-now row's bid moves."""

    def run_rows(self, history_prices=PRICES, faab=200.0):
        import waivers
        vals = pool("RB", 30) + pool("WR", 40)
        mv = {pid: {"value": v} for pid, _, v in vals}
        sps = {pid: {"position": pos, "team": "MIA"} for pid, pos, _ in vals}
        ctx = SimpleNamespace(matrix_values=mv, live_values=lambda pid, team: (mv.get(pid), mv.get(pid), None))
        inp = SimpleNamespace(league={"roster_positions": LEAGUE}, waiver={"history": []}, sleeper_players=sps,
                              season=2026, week=14, warnings=[])
        cands = [{"id": p, "name": f"Player {p}", "pos": pos, "team": "MIA", "games": [], "mates_out": [],
                  "availability": {"status": "waivers"}} for p, pos in (("RB5", "RB"), ("RB8", "RB"), ("WR40", "WR"))]
        rows = [{"player_id": "RB5", "importance": imp(), "bid": {"suggested": 7}, "drop": {"name": "D1"}},
                {"player_id": "RB8", "importance": imp("starter soon", 4), "bid": {"suggested": 4}},
                {"player_id": "WR40", "importance": imp(), "bid": {"suggested": 7}},
                {"player_id": "RB29", "importance": imp(), "bid": {"suggested": 9}}]
        with mock.patch.object(waivers, "go_for_it_history", return_value=({(2026, "RB8"): 3}, history_prices)):
            out = waivers.go_for_it_rows(ctx, inp, cands, rows, faab, 12)
        return out, {r["player_id"]: r for r in rows}

    def test_band_rows_and_the_bid_rule(self):
        out, rows = self.run_rows()
        self.assertEqual([g["player_id"] for g in out], ["RB5"])     # RB8 qualified before; WR40 is outside 36
        self.assertEqual((out[0]["bid"], out[0]["bid_text"]), (37, "Bid $37; $50 if others chase"))
        self.assertEqual((rows["RB5"]["bid"]["suggested"], rows["RB5"]["importance"]["suggested"]), (37, 37))
        self.assertTrue(rows["RB5"]["go_for_it"])
        for pid, was in (("RB8", 4), ("WR40", 7), ("RB29", 9)):       # every other bid unchanged
            self.assertEqual(rows[pid]["bid"]["suggested"], was, pid)
            self.assertNotIn("go_for_it", rows[pid])

    def test_no_price_history_leaves_the_bid_alone(self):
        out, rows = self.run_rows({"RB": None, "WR/TE": None})
        self.assertIsNone(out[0]["bid"])
        self.assertEqual(rows["RB5"]["bid"]["suggested"], 7)

    def test_each_team_its_own_faab(self):
        out, rows = self.run_rows(faab=12.0)
        self.assertEqual((out[0]["bid"], rows["RB5"]["bid"]["suggested"]), (12, 12))


class Suggestion(unittest.TestCase):
    def test_the_claim_leads_with_go_for_it(self):
        step = {"order": 1, "fallback_of": None, "kind": "claim", "bid": 37, "gain_week": 3.1, "gain_ros": 2.0,
                "likely": 6, "add": {"id": "RB5", "name": "Ollie Back", "pos": "RB"},
                "drop": {"id": "D1", "name": "Dee Drop"}, "importance": {"class": "starter now"}}
        b = {"week": 14, "waivers": {"plan": {"steps": [step]}, "targets": [],
                                     "go_for_it": [{"player_id": "RB5", "bid": 37, "why": "First starter's workload of his season",
                                                 "rate": G.rate_text("RB")}]}}
        got = S.waivers_plan(b)
        self.assertTrue(got[0]["text"].startswith("Go for it on"), got[0]["text"])
        self.assertIn("$37", got[0]["text"])
        self.assertNotIn("likely winning bid", got[0]["why"])
        b["waivers"]["go_for_it"] = []
        self.assertTrue(S.waivers_plan(b)[0]["text"].startswith("Claim"))


if __name__ == "__main__":
    unittest.main()
