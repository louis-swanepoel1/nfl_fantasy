"""Block moves (scripts/block_value.py; owner, 17 Dec 2026, on Daniels: "if he picks him up on waivers today,
I gave him that player. So, keeping him could have been a nice block move"). A drop's cost adds what he'd
give this week's opponent; a free agent the opponent would start can be claimed as a block; a player I
dropped this week comes back only that way. Synthetic league, no network."""
import os
import sys
import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import block_value as BV  # noqa: E402
import bid_value  # noqa: E402
import waivers  # noqa: E402
from model import LAST_REG_WEEK  # noqa: E402

WK = 16
NOW = datetime(2026, 12, 17, 12, tzinfo=timezone.utc)
SLOTS = ["QB", "RB", "WR", "WR", "TE", "FLEX", "K", "DEF"]
LATER = range(WK + 1, LAST_REG_WEEK + 1)


def card(pid, pos, this, later, name=None):
    weekly = {WK: this, **{w: later.get(w, later.get("all")) for w in LATER}}
    vals = [v or 0.0 for v in weekly.values()]
    return {"id": pid, "name": name or pid.title(), "pos": pos,
            "ros": {"weekly": weekly, "value": round(sum(vals) / len(vals), 2), "byes": []}}


def my_cards():
    """Williams starts every week; Daniels is a spare QB who never starts; a bench WR covers one later week."""
    return [card("williams", "QB", 20.0, {"all": 20.0}), card("4881", "QB", 19.0, {"all": 19.0}, "Jayden Daniels"),
            card("rb1", "RB", 14.0, {"all": 14.0}), card("rb2", "RB", 12.0, {"all": 12.0}),
            card("wr1", "WR", 13.0, {"all": 13.0}), card("wr2", "WR", 12.0, {"all": 0.0, 17: 0.0}),
            card("wr_bench", "WR", 6.0, {"all": 6.0}, "Bench Guy"), card("te", "TE", 9.0, {"all": 9.0})]


OPP_WEAK = [("QB", 12.0), ("RB", 15.0), ("RB", 11.0), ("WR", 14.0), ("WR", 10.0), ("TE", 8.0), ("WR", 5.0)]
OPP_STRONG = [("QB", 25.0)] + OPP_WEAK[1:]
INFO = {"4881": ("QB", 19.0), "wr_bench": ("WR", 6.0), "9001": ("QB", 18.0), "9002": ("WR", 4.0)}


def block(roster=OPP_WEAK, weight=1.5, share=1.0, team="Once Upon a Time", addable=lambda pid: True):
    return BV.Block(SLOTS, team, roster, weight, share, True, INFO.get, addable)


def drops(cards):
    return [c for c in cards if c["id"] in ("4881", "wr_bench")]


class DropSide(unittest.TestCase):
    def test_a_drop_that_starts_for_my_opponent_costs_more(self):
        cards = my_cards()
        base = waivers.DropCost(SLOTS, cards, WK)
        self.assertEqual(base.best_drop(drops(cards))["id"], "4881")    # a spare QB: free to drop today
        blk = block()
        self.assertAlmostEqual(blk.gain("4881"), 7.0)
        self.assertAlmostEqual(blk.value("4881"), 1.5 * 7.0)
        dc = waivers.DropCost(SLOTS, cards, WK, block={c["id"]: blk.value(c["id"]) for c in drops(cards)})
        self.assertEqual(dc.best_drop(drops(cards))["id"], "wr_bench")
        row = dc.mark({"player_id": "4881", "name": "Jayden Daniels", "pos": "QB", "keeper_loss": 0.0})
        self.assertAlmostEqual(row["lineup_cost"], round(base.loss("4881") + 10.5, 1))
        self.assertAlmostEqual(row["block"], 10.5)

    def test_b_no_start_for_them_changes_nothing(self):
        cards = my_cards()
        blk = block(OPP_STRONG)
        self.assertEqual(blk.value("4881"), 0.0)
        self.assertEqual(blk.value("wr_bench"), 0.0)       # 6 doesn't beat any of their WR/FLEX starters
        dc = waivers.DropCost(SLOTS, cards, WK, block={c["id"]: blk.value(c["id"]) for c in drops(cards)})
        self.assertEqual(dc.best_drop(drops(cards))["id"], "4881")

    def test_p_add_scales_below_full_gain(self):
        self.assertEqual(BV.p_add(0.0), 0.0)
        self.assertAlmostEqual(BV.p_add(1.0), 1.0 / BV.FULL_GAIN)
        self.assertEqual(BV.p_add(BV.FULL_GAIN + 3), 1.0)

    def test_c_bye_or_finished_week_counts_zero(self):
        wts = bid_value.week_weights(WK, {15: 1.0, 16: 0.0, 17: 0.0})      # a bracket bye / place game / out
        self.assertEqual(block(weight=wts[WK]).value("4881"), 0.0)
        self.assertEqual(block(team=None).value("4881"), 0.0)             # no opponent this week
        self.assertEqual(block(addable=lambda pid: False).value("4881"), 0.0)   # his game kicks off first

    def test_d_regular_season_is_the_h2h_opponent_only(self):
        ko = NOW + timedelta(days=3)
        games = {("WAS", WK): {"kickoff": ko}, ("CHI", WK): {"kickoff": ko}}
        sps = {"4881": {"position": "QB", "team": "WAS"}, "q2": {"position": "QB", "team": "CHI"},
               "q3": {"position": "QB", "team": "CHI"}}
        mv = {"4881": {"healthy": 19.0, "value": 19.0}, "q2": {"healthy": 25.0, "value": 25.0},
              "q3": {"healthy": 10.0, "value": 10.0}}
        rosters = [{"roster_id": 1, "owner_id": "u1", "players": ["4881"], "settings": {}},
                   {"roster_id": 2, "owner_id": "u2", "players": ["q2"], "settings": {}},     # my opponent: a 25 QB
                   {"roster_id": 3, "owner_id": "u3", "players": ["q3"], "settings": {}}]     # a weak QB, not my game
        matchups = [{"roster_id": 1, "matchup_id": 1}, {"roster_id": 2, "matchup_id": 1},
                    {"roster_id": 3, "matchup_id": 2}, {"roster_id": 4, "matchup_id": 2}]
        users = [{"user_id": f"u{i}", "metadata": {"team_name": f"Team {i}"}} for i in (1, 2, 3)]

        def build(mups, median):
            inp = SimpleNamespace(waiver={"rosters": rosters, "users": users}, matchups=mups, roster_id=1,
                                  sleeper_players=sps, week=10,
                                  league={"settings": {"league_average_match": int(median), "playoff_week_start": 15,
                                                       "waiver_budget": 100}})
            ctx = SimpleNamespace(matrix_values=mv, cur=SimpleNamespace(games={(t, 10): g for (t, _), g in games.items()}))
            return BV.from_inputs(ctx, inp, SLOTS, {}, NOW, 1.0, False)
        b = build(matchups, False)
        self.assertEqual(b.team, "Team 2")
        self.assertEqual(b.value("4881"), 0.0)          # team 3 would start him; it isn't my game
        swapped = [{"roster_id": 1, "matchup_id": 1}, {"roster_id": 3, "matchup_id": 1},
                   {"roster_id": 2, "matchup_id": 2}]
        self.assertAlmostEqual(build(swapped, False).value("4881"), 9.0)
        self.assertAlmostEqual(build(swapped, True).value("4881"), 4.5)    # the median game: H2H is half
        self.assertIsNone(build([{"roster_id": 1, "matchup_id": None}], False))   # a bye: no opponent


class ClaimSide(unittest.TestCase):
    def setUp(self):
        self.cards = my_cards()
        self.ctx = SimpleNamespace(matrix_values={"4881": {}, "9001": {}, "9002": {}, "rb1": {}},
                                   cur=SimpleNamespace(games={}))
        self.sps = {"4881": {"position": "QB", "full_name": "Jayden Daniels"},
                    "9001": {"position": "QB", "full_name": "Free Quarterback"},
                    "9002": {"position": "WR", "full_name": "Free Receiver"}, "rb1": {"position": "RB"}}
        self.owned = {c["id"] for c in self.cards} | {"rb1"}

    def claims(self, blk, rows=(), dropped=frozenset({"4881"}), plan=None):
        cards = [c for c in self.cards if c["id"] != "4881"]
        dc = waivers.DropCost(SLOTS, cards, WK)
        pool = [c for c in cards if c["id"] in ("wr_bench",)]
        return waivers.block_claims(self.ctx, blk, list(rows), plan or {}, pool, dc, self.owned | set(dropped),
                                    set(dropped), self.sps, 40.0, bid_value.week_weights(WK, 1.0), WK)

    def test_e_a_recent_drop_comes_back_only_as_a_block(self):
        out = self.claims(block())
        ids = [r["player_id"] for r in out]
        self.assertEqual(ids[0], "4881")
        r = out[0]
        self.assertTrue(r["recent_drop"])
        self.assertEqual(r["mark"], "Block: keeps Daniels from Once Upon a Time")
        self.assertLessEqual(len(r["mark"]), 140)
        self.assertGreaterEqual(r["block_net"], BV.MIN_NET)
        self.assertGreaterEqual(r["bid"], 1)
        self.assertEqual(r["drop"]["player_id"], "wr_bench")
        self.assertNotIn("9002", ids)                     # 4 points start for nobody
        self.assertNotIn("rb1", ids)                       # rostered

    def test_zero_faab_still_claims_at_the_minimum_bid(self):
        cards = [c for c in self.cards if c["id"] != "4881"]
        dc = waivers.DropCost(SLOTS, cards, WK)
        pool = [c for c in cards if c["id"] == "wr_bench"]
        out = waivers.block_claims(self.ctx, block(), [], {}, pool, dc, self.owned | {"4881"}, {"4881"}, self.sps,
                                   0.0, bid_value.week_weights(WK, 1.0), WK, 0.0)
        self.assertEqual([(r["player_id"], r["bid"]) for r in out][:1], [("4881", 0)])
        self.assertEqual(waivers.block_claims(self.ctx, block(), [], {}, pool, dc, self.owned | {"4881"}, {"4881"},
                                              self.sps, 0.0, bid_value.week_weights(WK, 1.0), WK, 1.0), [])

    def test_no_block_rows_when_they_would_not_start(self):
        self.assertEqual(self.claims(block(OPP_STRONG)), [])

    def test_a_real_add_keeps_its_row_and_gets_the_mark(self):
        rows = [{"player_id": "9001", "name": "Free Quarterback", "gain": 1.0}]
        out = self.claims(block(), rows)
        self.assertNotIn("9001", [r["player_id"] for r in out])
        self.assertEqual(rows[0]["block_mark"], "Block: keeps Quarterback from Once Upon a Time")
        self.assertEqual(rows[0]["gain"], 1.0)

    def test_the_drop_costs_this_week_too(self):
        """A block claim lands before this week's games, so a drop who starts this week (only) costs this week."""
        cards = [c for c in self.cards if c["id"] != "4881"]
        cards.append(card("wk_only", "WR", 20.0, {"all": 0.0}, "This Week Only"))   # starts now (+8 over the FLEX), never later
        dc = waivers.DropCost(SLOTS, cards, WK, this_week={c["id"]: c["ros"]["weekly"][WK] for c in cards},
                              weights=bid_value.week_weights(WK, 1.0))
        pool = [c for c in cards if c["id"] == "wk_only"]
        out = waivers.block_claims(self.ctx, block(weight=1.0), [], {}, pool, dc, self.owned | {"4881", "wk_only"},
                                   {"4881"}, self.sps, 40.0, bid_value.week_weights(WK, 1.0), WK)
        self.assertEqual(out, [])          # 7 points kept from them < the starter's points lost this week

    def test_a_row_that_plays_for_me_is_never_also_a_block_row(self):
        rows = [{"player_id": "4881", "name": "Jayden Daniels", "gain": 1.0}]
        out = self.claims(block(), rows)
        self.assertNotIn("4881", [r["player_id"] for r in out])
        self.assertTrue(rows[0]["block_mark"])

    def test_a_small_gain_is_priced_at_its_chance_of_an_add(self):
        blk = BV.Block(SLOTS, "T", [("QB", 18.0)], 1.0, 1.0, True, {"q": ("QB", 19.0)}.get)
        self.assertAlmostEqual(blk.value("q"), 1.0 * BV.p_add(1.0))     # gain 1 x a 50% add

    def test_block_points_never_reach_the_page(self):
        import display
        b = display.public_board({"waivers": {"blocks": [{"player_id": "1", "name": "A B", "pos": "QB", "block": 3.2,
                                                          "block_net": 2.9, "mark": "Block: keeps B from T", "bid": 0}]}})
        r = b["waivers"]["blocks"][0]
        self.assertNotIn("block", r)
        self.assertNotIn("block_net", r)
        self.assertEqual(r["mark"], "Block: keeps B from T")

    def test_plan_adds_and_drops_are_left_alone(self):
        plan = {"steps": [{"add": {"id": "4881"}, "drop": {"id": "wr_bench"}}]}
        self.assertEqual(self.claims(block(), plan=plan), [])


if __name__ == "__main__":
    unittest.main()
