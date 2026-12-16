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


def find(fas, *a, **kw):
    """G.find with every free agent given a Best adds row that starts for me now (owner, 16 Dec 2026: Go for it only
    when he'd play for me), unless the test gives his row; a given row without weeks_in_lineup starts this week
    when its class is "starter now"."""
    a = list(a)
    targets = dict((a[6] if len(a) > 6 else kw.pop("targets", None)) or {})
    for f in fas:
        pid = str(f["player_id"])
        row = dict(targets.get(pid) or {"importance": {"class": "starter now"}})
        if "weeks_in_lineup" not in row:
            row["weeks_in_lineup"] = [{"week": 16, "in": (row.get("importance") or {}).get("class") == "starter now"}]
        targets[pid] = row
    if len(a) > 6:
        a[6] = targets
    else:
        while len(a) < 6:
            a.append(None)
        a.append(targets)
    return G.find(fas, *a, **kw)


PRICES = {"RB": {"median": 20, "bid": 37, "chase": 50, "n": 40, "basis": "first"},
          "WR/TE": {"median": 7, "bid": 14, "chase": 25, "n": 70, "basis": "first"}}


class Trigger(unittest.TestCase):
    def setUp(self):
        self.counts = G.starter_counts(LEAGUE, 12)
        self.vals = pool("RB", 40) + pool("WR", 50) + pool("TE", 20)

    def test_a_free_agent_inside_the_cut_is_flagged_the_first_time_only(self):
        rows = find([fa("RB10", "RB"), fa("RB30", "RB")], self.vals, self.counts, {}, 2026, PRICES, 200)
        self.assertEqual([r["player_id"] for r in rows], ["RB10"])          # RB30 is outside the top 24
        again = find([fa("RB10", "RB")], self.vals, self.counts, {(2026, "RB10"): 9}, 2026, PRICES, 200)
        self.assertEqual(again, [])                                           # he qualified in Week 9 already
        other_season = find([fa("RB10", "RB")], self.vals, self.counts, {(2025, "RB10"): 9}, 2026, PRICES, 200)
        self.assertEqual(len(other_season), 1)                                # last season doesn't count

    def test_qb_k_and_def_never_qualify(self):
        vals = self.vals + [("Q1", "QB", 99.0), ("K1", "K", 99.0), ("D1", "DEF", 99.0)]
        rows = find([fa("Q1", "QB"), fa("K1", "K"), fa("D1", "DEF")], vals, self.counts, {}, 2026, PRICES, 200)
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
        # his game this week has kicked off: the rank names its week, never "this week" (owner, 14 Dec 2026)
        self.assertEqual(G.reason("WR", 30, [], [], None, 14, True), "Our numbers had him WR30 for Week 14")
        self.assertEqual(G.reason("WR", 30, [], [], None, 14, False), "Our numbers have him WR30 this week")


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
        got = find([fa("RB3", "RB")], pool("RB", 30), counts, {}, 2026, PRICES, 30, {"RB3": row})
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

    def run_rows(self, history_prices=PRICES, faab=200.0, kickoff=None):
        import waivers
        vals = pool("RB", 30) + pool("WR", 40)
        mv = {pid: {"value": v} for pid, _, v in vals}
        sps = {pid: {"position": pos, "team": "MIA"} for pid, pos, _ in vals}
        ctx = SimpleNamespace(matrix_values=mv, live_values=lambda pid, team: (mv.get(pid), mv.get(pid), None))
        inp = SimpleNamespace(league={"roster_positions": LEAGUE}, waiver={"history": []}, sleeper_players=sps,
                              season=2026, week=14, warnings=[])
        cands = [{"id": p, "name": f"Player {p}", "pos": pos, "team": "MIA", "games": [], "mates_out": [],
                  "availability": {"status": "waivers"}, "week": 14, "kickoff_utc": kickoff}
                 for p, pos in (("RB5", "RB"), ("RB8", "RB"), ("WR40", "WR"))]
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

    def test_the_rank_names_the_week_once_his_game_kicked_off(self):
        """Owner, 14 Dec 2026: a game under way or over is never "this week". Before kickoff the rank says this week
        and carries the words for after it (why_after, week_ko: the page's clock); after it, the week by name.
        Break: a played game still reads "this week"."""
        from datetime import datetime, timedelta, timezone
        z = lambda d: d.strftime("%Y-%m-%dT%H:%M:%SZ")  # noqa: E731
        now = datetime.now(timezone.utc)
        out, _ = self.run_rows(kickoff=z(now + timedelta(hours=3)))
        self.assertEqual(out[0]["why"], "Our numbers have him RB5 this week")
        self.assertEqual(out[0]["why_after"], "Our numbers had him RB5 for Week 14")
        self.assertEqual(out[0]["week_ko"], z(now + timedelta(hours=3)))
        for ago in (1, 30):                                   # under way, and final
            out, _ = self.run_rows(kickoff=z(now - timedelta(hours=ago)))
            self.assertEqual(out[0]["why"], "Our numbers had him RB5 for Week 14", ago)
            self.assertNotIn("why_after", out[0])
        out, _ = self.run_rows()                              # no kickoff known: as before, nothing for the page
        self.assertEqual(out[0]["why"], "Our numbers have him RB5 this week")
        self.assertNotIn("why_after", out[0])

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


# ---------------------------------------------------------------------------
# Go big research (owner, 14 Dec 2026; reports/research_go_big_tier.md): corrected rates, the rookie mark, the
# reserve-list heir line, the all-in record
# ---------------------------------------------------------------------------
class Rates(unittest.TestCase):
    def test_corrected_rates(self):
        self.assertEqual(G.RATE, {"RB": {"held": 0.58, "season": 0.17}, "WR/TE": {"held": 0.57, "season": 0.18}})
        self.assertIn("58% of the time; 17% became season-long starters", G.rate_text("RB"))
        self.assertIn("57% of the time; 18% became season-long starters", G.rate_text("TE"))


class Rookie(unittest.TestCase):
    def setUp(self):
        self.counts = G.starter_counts(LEAGUE, 12)
        self.vals = pool("RB", 40) + pool("WR", 50) + pool("TE", 20)

    def test_rookie_detection(self):
        self.assertTrue(G.is_rookie({"metadata": {"rookie_year": "2026"}}, 2026))
        self.assertFalse(G.is_rookie({"metadata": {"rookie_year": "2025"}}, 2026, draft_year=2026))   # Sleeper's year first
        self.assertTrue(G.is_rookie({}, 2026, draft_year=2026))           # no rookie year: the draft year
        self.assertFalse(G.is_rookie({}, 2026, draft_year=2024))
        self.assertFalse(G.is_rookie(None, 2026))
        self.assertFalse(G.is_rookie({"metadata": {"rookie_year": ""}}, 2026))
        # an undrafted second-year the ID map dates to this year's draft, with no Sleeper rookie year: not a rookie
        self.assertFalse(G.is_rookie({"years_exp": 1}, 2026, draft_year=2026))
        self.assertTrue(G.is_rookie({"years_exp": 0}, 2026, draft_year=2026))

    def test_rookie_sorts_first_with_the_mark(self):
        rows = find([fa("RB2", "RB"), fa("WR30", "WR", rookie=True), fa("TE3", "TE")], self.vals, self.counts, {},
                      2026, PRICES, 200)
        self.assertEqual([r["player_id"] for r in rows], ["WR30", "RB2", "TE3"])
        self.assertEqual((rows[0]["mark"], rows[0]["rookie"]), ("Higher ceiling", True))
        self.assertEqual(rows[0]["upside"], "1 in 3 like him scored like a top starter for the rest of the season; "
                                            "2 in 3 did not.")
        self.assertIsNone(rows[1]["mark"])
        self.assertIsNone(rows[1]["upside"])

    def bid(self, rookie, starts=True, faab=200.0, free=False):
        row = {"importance": {"class": "starter now" if starts else "bench"}}
        f = fa("WR3", "WR", rookie=rookie, availability={"status": "free_agent" if free else "waivers"})
        return find([f], self.vals, self.counts, {}, 2026, PRICES, faab, {"WR3": row})[0]

    def test_ninetieth_percentile_only_for_a_rookie_who_starts_now(self):
        r = self.bid(True)
        self.assertEqual((r["bid"], r["bid_text"], r["chase"]), (25, "Bid $25", None))    # the 90th, no chase above it
        self.assertIn("9 in 10", r["basis"])
        o = self.bid(False)
        self.assertEqual((o["bid"], o["bid_text"]), (14, "Bid $14; $25 if others chase"))  # others: the 75th, unchanged
        self.assertNotIn("9 in 10", o["basis"])
        with self.assertRaises(IndexError):    # he wouldn't start for me: no Go for it row (owner, 16 Dec 2026)
            self.bid(True, starts=False)
        self.assertEqual(self.bid(True, free=True)["bid_text"], "Free to add now")

    def test_rookie_bid_capped_at_faab_and_goes_through_the_bid_rule(self):
        self.assertEqual(self.bid(True, faab=19.6)["bid"], 19)
        seen = []
        row = {"importance": {"class": "starter now"}}
        find([fa("WR3", "WR", rookie=True)], self.vals, self.counts, {}, 2026, PRICES, 200, {"WR3": row},
               lambda pid, target: seen.append(target) or target)
        self.assertEqual(seen, [25])                       # bid_value.go_for_it_bid is asked for the 90th
        seen.clear()
        find([fa("WR3", "WR")], self.vals, self.counts, {}, 2026, PRICES, 200, {"WR3": row},
               lambda pid, target: seen.append(target) or target)
        self.assertEqual(seen, [14])


class Hist:
    """A tiny own_model.History: games {gsis: [((s, w), game)]}, team_week, team_players, team_games."""

    def __init__(self, games: dict, team_games: dict):
        self.games = {g: sorted(v, key=lambda x: x[0]) for g, v in games.items()}
        self.team_week, self.team_players = {}, {}
        for g, v in self.games.items():
            for (s, w), gm in v:
                tw = self.team_week.setdefault((gm["team"], s, w), {"played": 1.0, "rb_car": 0.0})
                if gm["pos"] == "RB":
                    tw["rb_car"] += gm.get("car", 0)
                self.team_players.setdefault((gm["team"], s, w), set()).add(g)
        self.team_games = team_games


def gm(team, pos, pts=10.0, car=0):
    return {"team": team, "pos": pos, "pts": pts, "car": car}


class Heir(unittest.TestCase):
    def mates(self, reserve=True, share=0.6, doubt=None):
        m = {"name": "Lead Back", "status": "on IR", "share": share}
        if reserve:
            m["reserve"] = True
        if doubt:
            m["doubt"] = doubt
        return [m]

    def test_heir_line_only_on_an_rb_with_a_long_term_absent_key_teammate(self):
        self.assertIsNotNone(G.heir_mate("RB", self.mates()))
        self.assertIsNone(G.heir_mate("WR", self.mates()))                    # receivers: never
        self.assertIsNone(G.heir_mate("RB", self.mates(reserve=False)))       # out this week only
        self.assertIsNone(G.heir_mate("RB", self.mates(share=0.3)))           # not the lead back
        self.assertIsNone(G.heir_mate("RB", self.mates(doubt="questionable")))
        counts = G.starter_counts(LEAGUE, 12)
        vals = pool("RB", 40) + pool("WR", 50)
        rows = find([fa("RB2", "RB", mates=self.mates()), fa("RB3", "RB", mates=self.mates(reserve=False)),
                       fa("WR3", "WR", mates=self.mates())], vals, counts, {}, 2026, PRICES, 200, heir_max=201)
        by = {r["player_id"]: r for r in rows}
        self.assertEqual(by["RB2"]["heir"], "The league has paid up to $201 for backs like this; 1 in 25 became a top-12 back.")
        self.assertIsNone(by["RB3"]["heir"])
        self.assertIsNone(by["WR3"]["heir"])
        none = find([fa("RB2", "RB", mates=self.mates())], vals, counts, {}, 2026, PRICES, 200, heir_max=None)
        self.assertIsNone(none[0]["heir"])                                    # no such claim in history: no line

    def test_x_is_the_top_winning_bid_on_past_heir_claims(self):
        # SF 2024: L leads the backs (weeks 1-3) and is on a reserve list in Week 4; H is claimed for Week 4.
        games = {"L": [((2024, w), gm("SF", "RB", car=18)) for w in (1, 2, 3)],
                 "H": [((2024, w), gm("SF", "RB", car=3)) for w in (1, 2, 3, 4)],
                 "K": [((2024, w), gm("KC", "RB", car=15)) for w in (1, 2, 3, 4)],
                 "K2": [((2024, w), gm("KC", "RB", car=2)) for w in (1, 2, 3, 4)]}
        hist = Hist(games, {("SF", 2024): [1, 2, 3, 4], ("KC", 2024): [1, 2, 3, 4]})
        reserve = lambda s, w, g: (s, w, g) == (2024, 4, "L")   # noqa: E731
        claims = [claim(2024, 4, "sH", 201), claim(2024, 4, "sK2", 300), claim(2024, 2, "sH", 400),
                  claim(2024, 4, "sL", 500)]
        pos_of = lambda p: "RB"        # noqa: E731
        gsis_of = lambda p: p[1:]      # noqa: E731
        bids = G.heir_bids(claims, pos_of, gsis_of, hist, reserve)
        # H in Week 4 only: K2's lead is healthy, H in Week 2 had no one on a reserve list, L is the lead himself
        self.assertEqual(bids, [201.0])
        self.assertEqual(G.heir_bids(claims, lambda p: "WR", gsis_of, hist, reserve), [])
        self.assertEqual(G.heir_bids(claims, pos_of, gsis_of, hist, reserve, current=2024, week=4), [])  # not history yet


class AllIn(unittest.TestCase):
    def setUp(self):
        self.counts = {"RB": 2, "WR": 2, "TE": 1}
        # Week by week, 2023: two RBs score more than S's 12 only in week 1; B never plays after his claim
        games = {"S": [((2023, w), gm("LA", "WR", pts=30)) for w in range(2, 8)],
                 "B": [((2023, 1), gm("AZ", "RB", pts=5))],
                 "O1": [((2023, w), gm("NO", "WR", pts=20)) for w in range(1, 8)],
                 "O2": [((2023, w), gm("NO", "WR", pts=1)) for w in range(1, 8)],
                 "O3": [((2023, w), gm("NO", "WR", pts=0.5)) for w in range(1, 8)]}
        self.hist = Hist(games, {("LA", 2023): list(range(1, 8)), ("AZ", 2023): list(range(1, 8)),
                                 ("NO", 2023): list(range(1, 8))})
        self.claims = [claim(2023, 2, "sS", 250), claim(2023, 3, "sB", 150), claim(2024, 5, "sX", 63),
                       claim(2023, 4, "sD", 99), claim(2025, 3, "sQ", 120)]
        self.claims[3]["drafted"] = True                    # picked in the league draft: not the frenzy

    def rec(self, **kw):
        pos = {"sS": "WR", "sB": "RB", "sX": "RB", "sD": "RB", "sQ": "QB"}
        return G.all_in_record(self.claims, pos.get, lambda p: p[1:], self.hist, self.counts, 250, **kw)

    def test_record_from_the_claim_history(self):
        r = self.rec()
        # over a quarter of $250: S and B (X is $63, not over; D was drafted; Q is a QB); S a season-long starter
        self.assertEqual((r["n"], r["m"], r["since"], r["over"], r["source"]), (2, 1, 2023, 63, "claims"))
        self.assertEqual(self.rec(current=2023, week=3)["n"], 1)                # B's claim is this week: not yet
        fallback = G.all_in_record(self.claims, lambda p: "RB", lambda p: p, None, self.counts, 250)
        self.assertEqual((fallback["n"], fallback["m"], fallback["source"]), (5, 1, "research"))

    def test_a_claim_this_season_is_graded_only_once_its_games_settle_it(self):
        # 2026, Weeks 1-10 published, team games to Week 17: P claimed in Week 9 (2 starts so far, need 5 of 9)
        def hist(pts_after):
            games = {"P": [((2026, w), gm("LA", "WR", pts=pts_after)) for w in (9, 10)],
                     "O1": [((2026, w), gm("NO", "WR", pts=20)) for w in range(1, 11)],
                     "O2": [((2026, w), gm("NO", "WR", pts=1)) for w in range(1, 11)]}
            return Hist(games, {("LA", 2026): list(range(1, 18)), ("NO", 2026): list(range(1, 18))})
        claims = [claim(2026, 9, "sP", 100)]
        rec = lambda h, **kw: G.all_in_record(claims, lambda p: "WR", lambda p: p[1:], h, self.counts, 250, **kw)  # noqa: E731
        r = rec(hist(30), current=2026, week=11)
        self.assertEqual((r["n"], r["m"], r["pending"]), (0, 0, 1))          # 2 of 5 needed, 7 games left: open
        self.assertEqual(G.all_in_text(r, 50)["record"],
                         "Since 2026, one claim over $63 in this league, this season and too early to call.")
        # no starts in Weeks 9-10 and a long window: still open, never a miss on games not yet played
        self.assertEqual(rec(hist(0), current=2026, week=11)["pending"], 1)
        # a claim with too few games left to reach the bar is a decided miss
        G2 = G._Games(hist(0))
        self.assertIs(G.season_outcome(G2, "P", "WR", 2026, 16, self.counts), False)
        t = G.all_in_text({"n": 5, "m": 1, "since": 2023, "over": 63, "pending": 2}, 9)
        self.assertTrue(t["record"].endswith("one became a season-long starter. Two more this season are too early to call."))

    def test_panel_words_never_suggest_an_amount(self):
        t = G.all_in_text({"n": 5, "m": 1, "since": 2023, "over": 63}, 9.7)
        self.assertEqual(t["record"], "Since 2023, five claims over $63 in this league; one became a season-long starter.")
        self.assertEqual(t["faab"], "You have $9.")
        self.assertEqual(t["call"], "How much is your call.")
        import re
        for words in (t["record"], t["faab"], t["call"]):
            self.assertNotRegex(str(words), r"(?i)\bbid\b|suggest")
        self.assertIn("two became season-long starters", G.all_in_text({"n": 12, "m": 2, "since": 2023, "over": 63}, 9)["record"])
        self.assertIn("12 claims", G.all_in_text({"n": 12, "m": 0, "since": 2023, "over": 63}, 9)["record"])
        self.assertIn("none became", G.all_in_text({"n": 3, "m": 0, "since": 2023, "over": 63}, 9)["record"])
        self.assertIn("no claim in this league has gone over $63", G.all_in_text({"n": 0, "m": 0, "since": 2023, "over": 63}, 9)["record"])

    def test_each_dollar_figure_once_on_the_row(self):
        t = G.all_in_text({"n": 5, "m": 1, "since": 2023, "over": 63}, 9, bid=9, shown="Bid $9")
        self.assertEqual(t["faab"], "That bid is all the FAAB you have left.")
        t = G.all_in_text({"n": 5, "m": 1, "since": 2023, "over": 63}, 63, shown="Goes for about $63")
        self.assertNotIn("$63", t["record"] + t["faab"])
        rows = find([fa("RB2", "RB", mates=[{"name": "L", "share": 0.6, "reserve": True}])],
                      pool("RB", 30), G.starter_counts(LEAGUE, 12), {}, 2026, PRICES, 201,
                      {"RB2": {"importance": {"class": "bench"}, "weeks_in_lineup": [{"week": 16, "in": True}]}},
                      heir_max=201,
                      all_in={"n": 5, "m": 1, "since": 2023, "over": 63})
        r = rows[0]
        import re
        shown = re.findall(r"\$\d+", " ".join([r["bid_text"], r["heir"], r["basis"]] + [v for v in r["all_in"].values() if isinstance(v, str)]))
        self.assertEqual(len(shown), len(set(shown)), shown)        # $201 heir and $201 FAAB: said once

    def test_wiring_each_team_its_own_faab_and_a_failure_is_soft(self):
        import waivers
        vals = pool("RB", 30)
        mv = {pid: {"value": v} for pid, _, v in vals}
        sps = {pid: {"position": pos, "team": "MIA"} for pid, pos, _ in vals}
        ctx = SimpleNamespace(matrix_values=mv, live_values=lambda pid, team: (mv.get(pid), mv.get(pid), None))
        cands = [{"id": "RB5", "name": "Player RB5", "pos": "RB", "team": "MIA", "games": [], "mates_out": [],
                  "availability": {"status": "waivers"}}]
        market = {"heir_max": None, "all_in": {"n": 5, "m": 1, "since": 2023, "over": 63}}
        for faab, want in ((200.0, "You have $200."), (12.0, "You have $12.")):
            inp = SimpleNamespace(league={"roster_positions": LEAGUE}, waiver={"history": []}, sleeper_players=sps,
                                  season=2026, week=14, warnings=[])
            rows = [{"player_id": "RB5", "importance": {"class": "starter soon", "weeks": [
                {"week": 14, "starts": False}, {"week": 16, "starts": True}]}, "bid": {"suggested": 1}}]
            with mock.patch.object(waivers, "go_for_it_history", return_value=({}, PRICES)), \
                    mock.patch.object(waivers, "go_for_it_market", return_value=market):
                out = waivers.go_for_it_rows(ctx, inp, cands, rows, faab, 12)
            self.assertEqual(out[0]["all_in"]["faab"], want)
        inp.warnings = []
        with mock.patch.object(waivers, "go_for_it_history", return_value=({}, PRICES)), \
                mock.patch.object(waivers, "go_for_it_market", side_effect=RuntimeError("boom")):
            out = waivers.go_for_it_rows(ctx, inp, cands, rows, 50.0, 12)
        self.assertEqual(len(out), 1)
        self.assertIsNone(out[0]["all_in"])
        self.assertTrue(any("claim record unavailable" in w for w in inp.warnings), inp.warnings)

    def test_market_is_league_wide_once(self):
        import waivers
        calls = []
        ctx = SimpleNamespace()
        inp = SimpleNamespace(league={"settings": {"waiver_budget": 250}}, sleeper_players={}, season=2026, week=14)
        with mock.patch.object(G, "all_in_record", side_effect=lambda *a, **k: calls.append(1) or {"n": 0}):
            waivers.go_for_it_market(ctx, inp, [], {"RB": 24})
            waivers.go_for_it_market(ctx, inp, [], {"RB": 24})
        self.assertEqual(len(calls), 1)


class MatesReserve(unittest.TestCase):
    def test_spikes_marks_a_reserve_list_teammate(self):
        import spikes
        d = SimpleNamespace(gsis_for=lambda sp: sp.get("g"), out_now=())
        sps = {"a": {"full_name": "Lead", "position": "RB", "team": "SF", "injury_status": "IR", "g": "ga"},
               "b": {"full_name": "Other", "position": "RB", "team": "SF", "injury_status": "Out", "g": "gb"}}
        with mock.patch.object(spikes, "team_shares", return_value={"ga": (0.1, 0.6), "gb": (0.1, 0.3)}):
            got = {m["name"]: m for m in spikes.mates_out(d, sps, "SF", "RB", 10, "me", lambda t: t, {})}
        self.assertTrue(got["Lead"].get("reserve"))
        self.assertNotIn("reserve", got["Other"])


if __name__ == "__main__":
    unittest.main()
