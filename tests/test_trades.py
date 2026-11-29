"""Offline tests for the Trades tab (scripts/trades.py, scripts/trades_fit.py). No network."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import keepers as K  # noqa: E402
import trades as T  # noqa: E402
import trades_fit as TF  # noqa: E402

WEEKS = list(range(12, 18))


def flat(v, bye=None):
    return {w: (None if w == bye else v) for w in WEEKS}


def player(name, pos, pts, keep_round=None, keepable=False, par=0.0, bye=None, locked=False, why=""):
    return {"name": name, "pos": pos, "team": "MIA", "weekly": flat(pts, bye), "locked": locked, "ir_ok": False,
            "keep_round": keep_round, "keepable": keepable, "keep_why": why, "par": par}


def universe():
    P = {
        # me (roster 11): deep at RB, thin at WR and TE
        "m_qb": player("My QB", "QB", 18), "m_qb2": player("My QB2", "QB", 12),
        "m_rb1": player("My RB1", "RB", 16, 6, True, 40), "m_rb2": player("My RB2", "RB", 14, 7, True, 20),
        "m_rb3": player("My RB3", "RB", 12, 8, True, 5), "m_wr1": player("My WR1", "WR", 13),
        "m_wr2": player("My WR2", "WR", 8), "m_te": player("My TE", "TE", 6),
        # them (roster 10): out of the race, deep at WR, keepable target
        "t_qb": player("Their QB", "QB", 16), "t_rb": player("Their RB", "RB", 9),
        "cd": player("Caleb Douglas", "WR", 12, 10, True, 30), "t_wr2": player("Their WR2", "WR", 14),
        "t_wr3": player("Their WR3", "WR", 11), "t_wr4": player("Their WR4", "WR", 10),
        "t_te": player("Their TE", "TE", 9),
        # a contender (roster 3)
        "c_qb": player("Their QB C", "QB", 20), "c_rb": player("C RB", "RB", 15), "c_rb2": player("C RB2", "RB", 6),
        "c_wr": player("C WR", "WR", 15), "c_wr2": player("C WR2", "WR", 12), "c_te": player("C TE", "TE", 11),
        "c_wr3": player("Spent WR", "WR", 13, 5, False, 60, why="kept 2025 and 2026: back in the draft pool for 2027"),
    }
    picks = {r: 1 for r in range(1, 14)}
    no10 = {r: 1 for r in range(1, 14) if r != 10}
    return {
        "season": 2026, "next_season": 2027, "week": 12, "weeks": WEEKS,
        "slots": ["QB", "RB", "WR", "WR", "TE", "FLEX", "FLEX"], "active_max": 8, "ir_max": 1, "teams": 3,
        "rounds": 13, "my_roster": 11, "players": P,
        "rosters": {
            11: {"name": "Questionable at Best", "players": [p for p in P if p.startswith("m_")], "reserve": [],
                 "faab": 100.0, "picks": dict(picks), "record": "6-5", "playoff_prob": 0.5, "title_prob": 0.08},
            10: {"name": "Skattle Ranch", "players": [p for p in P if p.startswith("t_") or p == "cd"], "reserve": [],
                 "faab": 40.0, "picks": dict(no10), "record": "2-9", "playoff_prob": 0.01, "title_prob": 0.0},
            3: {"name": "Contender", "players": [p for p in P if p.startswith("c_")], "reserve": [],
                "faab": 10.0, "picks": dict(picks), "record": "9-2", "playoff_prob": 0.99, "title_prob": 0.3},
        },
        "repl": {"QB": 10.0, "RB": 7.0, "WR": 7.0, "TE": 5.0},
        "c": {11: 1.0, 10: 0.1, 3: 1.6}, "delta": 0.3, "sims": {"source": "test"},
        "faab_per_dollar": 0.2, "pick_value": {r: round(60.0 / r, 2) for r in range(1, 14)},
        "deadline_week": 12, "review_days": 1, "now": "2026-11-25T12:00:00+00:00",
        "clears": "2026-11-26T12:00:00+00:00", "deadline_utc": "2026-12-01T04:45:00+00:00",
    }


CONTRACT = {"deadline_week", "deadline_note", "season", "rules", "my_keepers", "chart", "picks",
            "faab_value_per_dollar", "targets", "ideas", "past_trades", "notes", "reacquire", "pick_hunt",
            "deadline_utc", "accept_by_utc"}
CHART_KEYS = {"id", "name", "pos", "team", "owner_roster", "owner_name", "value", "ros_value", "keeper_value",
              "keep_round", "keepable", "trend", "why"}
OFFER_KEYS = {"give", "get", "my_gain", "my_ros", "my_keeper", "their_gain", "their_ros", "their_keeper",
              "favours", "why"}
ITEM_KEYS = {"kind", "id", "name", "pos", "round", "amount"}


def build(u=None, **kw):
    with tempfile.TemporaryDirectory() as d:
        return T.build(u or universe(), targets=["Caleb Douglas"], write_history=False,
                       hist_path=Path(d) / "h.json", report={}, **kw)


class Lineups(unittest.TestCase):
    def test_replacement_fills_holes(self):
        slots = ["QB", "RB", "WR", "WR", "TE", "FLEX"]
        repl = {"QB": 10, "RB": 7, "WR": 7, "TE": 5}
        self.assertEqual(T.lineup_points([], slots, repl), 10 + 7 + 7 + 7 + 5 + 7)
        self.assertEqual(T.lineup_points([("WR", 20), ("WR", 3)], slots, repl), 10 + 7 + 20 + 7 + 5 + 7)
        # A third good RB plays the flex.
        self.assertEqual(T.lineup_points([("RB", 15), ("RB", 12)], slots, repl), 10 + 15 + 7 + 7 + 5 + 12)

    def test_need_is_built_in(self):
        L = T.League(universe())
        # A second QB adds nothing to a team that has one; a WR adds plenty to a WR-thin team.
        base = frozenset(L.R[11]["players"])
        self.assertAlmostEqual(L.lineup_value(11, base | {"t_qb"}) - L.lineup_value(11, base), 0.0)
        self.assertGreater(L.lineup_value(11, base | {"t_wr2"}) - L.lineup_value(11, base), 20)


class Keepers(unittest.TestCase):
    def test_pick_traded_away_means_no_keeper_value(self):
        u = universe()
        L = T.League(u)
        # Skattle Ranch traded its round-10 pick: Douglas (a round-10 keeper) is worth nothing to them next season.
        r = L.R[10]
        with_pick = L.next_value(frozenset(r["players"]), tuple(sorted({**r["picks"], 10: 1}.items())))
        without = L.next_value(frozenset(r["players"]), tuple(sorted(r["picks"].items())))
        self.assertAlmostEqual(with_pick - without, 30 - 6.0 + 6.0, places=4)  # the pick itself + keeper surplus
        self.assertNotIn("cd", L.keepers_of(r["players"], r["picks"]))
        self.assertIn("cd", L.keepers_of(r["players"], {**r["picks"], 10: 1}))

    def test_consecutive_limit_blocks_keeper_value(self):
        L = T.League(universe())
        self.assertEqual(L.keeper_value("c_wr3"), 0.0)
        self.assertNotIn("c_wr3", L.keepers_of(L.R[3]["players"], L.R[3]["picks"]))
        chart = {r["id"]: r for r in build()["chart"]}
        self.assertFalse(chart["c_wr3"]["keepable"])
        self.assertIn("not keepable", chart["c_wr3"]["why"])

    def test_douglas_original_round_and_limit_through_keepers(self):
        # Drafted round 11 by roster 11, dropped Week 3, claimed by roster 10 Week 7 ($26).
        picks = [{"player_id": "cd", "round": 11, "roster_id": 11, "is_keeper": False},
                 {"player_id": "x", "round": 6, "roster_id": 4, "is_keeper": True}]
        tx = [{"status": "complete", "type": "waiver", "leg": 3, "adds": {"y": 11}, "drops": {"cd": 11}},
              {"status": "complete", "type": "waiver", "leg": 7, "adds": {"cd": 10}, "drops": {"z": 10}}]
        st = K.keep_status("cd", 10, picks, tx, 2026, {2025: set(), 2026: {"x"}})
        self.assertEqual((st["round"], st["keepable"]), (10, True))
        # Traded to me, he carries the round and I hold a round-10 pick: keepable for me.
        tx.append({"status": "complete", "type": "trade", "leg": 12, "adds": {"cd": 11}})
        st = K.keep_status("cd", 11, picks, tx, 2026, {2025: set(), 2026: {"x"}}, {10: 2})
        self.assertEqual((st["round"], st["keepable"]), (10, True))
        # Kept 2025 and 2026 elsewhere: not keepable for anyone in 2027.
        st = K.keep_status("x", 11, picks, [{"status": "complete", "type": "trade", "leg": 9, "adds": {"x": 11}}],
                           2026, {2025: {"x"}, 2026: {"x"}})
        self.assertFalse(st["keepable"])


class Offers(unittest.TestCase):
    def test_contract_keys(self):
        b = build()
        self.assertEqual(set(b), CONTRACT)
        self.assertTrue(b["chart"])
        for r in b["chart"]:
            self.assertEqual(set(r), CHART_KEYS)
        self.assertTrue(b["targets"])
        t = b["targets"][0]
        self.assertEqual(set(t["player"]), {"id", "name", "pos", "team", "owner_roster", "owner_name"})
        self.assertTrue(t["offers"])
        for o in t["offers"] + b["ideas"]:
            self.assertTrue(OFFER_KEYS <= set(o))
            self.assertIn(o["favours"], ("you", "them", "even"))
            for it in o["give"] + o["get"]:
                self.assertEqual(set(it), ITEM_KEYS)
                self.assertIn(it["kind"], ("player", "pick", "faab"))
        for o in b["ideas"]:
            self.assertTrue(set(o) - {"acquire_pick"} == OFFER_KEYS | {"partner"})
            self.assertEqual(set(o["partner"]), {"roster", "name"})
        for k in b["my_keepers"]:
            self.assertEqual(set(k) - {"needs_pick", "reacquire"},
                             {"id", "name", "pos", "keep_round", "keepable", "why", "keeper_value"})
        self.assertEqual({p["round"] for p in b["picks"]}, set(range(1, 14)))
        json.dumps(b)

    def test_offers_are_realistic_and_mine_to_win(self):
        b = build()
        for o in b["targets"][0]["offers"]:
            got = [x["id"] for x in o["get"] if x["kind"] == "player"]
            self.assertIn("cd", got)
            self.assertGreater(o["my_gain"], 0)
            given = sum(next(c["value"] for c in b["chart"] if c["id"] == p) for p in got)
            self.assertGreaterEqual(o["their_gain"], -T.tolerance(given) - 1e-6)
            self.assertAlmostEqual(o["my_gain"], o["my_ros"] + o["my_keeper"], delta=0.11)

    def test_offers_keep_rosters_legal(self):
        u = universe()
        L = T.League(u)
        b = build(u)
        for o in b["targets"][0]["offers"] + b["ideas"]:
            them = o.get("partner", {}).get("roster", 10)
            give = [x["id"] for x in o["give"] if x["kind"] == "player"]
            get = [x["id"] for x in o["get"] if x["kind"] == "player"]
            ev = L.evaluate(11, them, give, get,
                            my_picks_out=tuple(x["round"] for x in o["give"] if x["kind"] == "pick"),
                            their_picks_out=tuple(x["round"] for x in o["get"] if x["kind"] == "pick"))
            self.assertIsNotNone(ev)
            for rid, send, recv in ((11, give, get), (them, get, give)):
                after = (set(L.R[rid]["players"]) - set(send)) | set(recv)
                after -= set(ev[rid]["drops"])
                self.assertLessEqual(len(after), u["active_max"])
                for pos, need in (("QB", 1), ("RB", 1), ("WR", 2), ("TE", 1)):
                    self.assertGreaterEqual(sum(1 for p in after if L.P[p]["pos"] == pos), need, (rid, pos))

    def test_illegal_trades_rejected(self):
        L = T.League(universe())
        self.assertIsNone(L.evaluate(11, 10, ["m_te"], ["t_wr2"]))            # leaves me without a TE
        self.assertIsNone(L.evaluate(11, 10, ["m_wr1"], ["m_rb1"]))           # not their player
        self.assertIsNone(L.evaluate(11, 10, ["m_rb3"], ["cd"], their_picks_out=(10,)))  # pick they don't hold
        self.assertIsNone(L.evaluate(11, 10, ["m_rb3"], ["cd"], my_faab=500))  # more FAAB than I have
        # Three for one: they must drop to fit the roster limit, and the drop is reported.
        ev = L.evaluate(11, 10, ["m_rb2", "m_rb3", "m_qb2"], ["cd"])
        self.assertIsNotNone(ev)
        self.assertEqual(len(ev[10]["drops"]), 1)

    def test_out_of_race_team_values_keepers_more(self):
        L = T.League(universe())
        # The same trade, judged by a 2-9 team (c 0.1) and a contender (c 1.6).
        u = universe()
        u["c"] = {11: 1.0, 10: 1.6, 3: 1.6}
        L2 = T.League(u)
        a = L.evaluate(11, 10, ["m_rb3"], ["t_wr3"])
        b = L2.evaluate(11, 10, ["m_rb3"], ["t_wr3"])
        self.assertLess(abs(a[10]["ros"]), abs(b[10]["ros"]))
        self.assertAlmostEqual(a[10]["next"], b[10]["next"])

    def test_favours(self):
        self.assertEqual(T.favours(10, 9), "even")
        self.assertEqual(T.favours(30, 2), "you")
        self.assertEqual(T.favours(-1, 25), "them")


class PointInTime(unittest.TestCase):
    def test_only_remaining_weeks_count(self):
        u = universe()
        L = T.League(u)
        v = L.ros_value("cd")
        u2 = copy.deepcopy(u)
        u2["players"]["cd"]["weekly"][11] = 500.0     # a past week can't move the chart
        u2["players"]["cd"]["weekly"][3] = 500.0
        self.assertAlmostEqual(T.League(u2).ros_value("cd"), v)

    def test_locked_players_stay_with_old_team_this_week(self):
        u = universe()
        u["players"]["t_wr2"]["locked"] = True       # his Week 12 game kicks off before the trade clears
        L = T.League(u)
        free = T.League(universe()).evaluate(11, 10, ["m_rb3"], ["t_wr2"])
        lock = L.evaluate(11, 10, ["m_rb3"], ["t_wr2"])
        self.assertLess(lock[11]["ros"], free[11]["ros"])

    def test_past_trade_values_use_only_earlier_weeks(self):
        S = {"pos": {"p": "WR"}, "pts": {"p": {1: 10.0, 2: 12.0, 3: 8.0, 6: 40.0, 9: 50.0}},
             "team": {"p": {1: "MIA", 2: "MIA", 3: "MIA", 6: "MIA"}}, "tx": [], "picks": []}
        params = K.load_params()
        kw = dict(T=5, season=2025, repl={"WR": 7.0}, proj={}, tw={"MIA": set(range(1, 18))}, delta_rule=True,
                  kept={}, sps={}, params=params, teams=12, roster_id=1)
        a = TF.then_value("p", S=S, **kw)
        S2 = copy.deepcopy(S)
        S2["pts"]["p"][6] = 0.0
        S2["pts"]["p"][9] = 0.0
        b = TF.then_value("p", S=S2, **kw)
        self.assertEqual(a["ros"], b["ros"])
        self.assertEqual(a["keep"], b["keep"])


def no_sixth(par=40.0, ratio=None):
    """I've traded my 2027 6th to Skattle Ranch (they hold two); My RB1 costs a 6th."""
    u = universe()
    u["rosters"][11]["picks"].pop(6)
    u["rosters"][10]["picks"][6] = 2
    u["players"]["m_rb1"]["par"] = par
    if ratio is not None:
        u["pick_market"] = {"n": 3, "ratio": ratio}
    return u


class Reacquire(unittest.TestCase):
    def test_keepable_if_i_trade_for_the_pick(self):
        b = build(no_sixth())
        q = b["reacquire"][0]
        self.assertEqual((q["round"], q["picks_needed"], q["keep"]), (6, 1, ["m_rb1"]))
        # gain = keeper surplus (40 - 10) + the pick's own value (10) - its cost (10)
        self.assertAlmostEqual(q["cost"], 10.0)
        self.assertAlmostEqual(q["gain"], 30.0, places=1)
        self.assertTrue(q["worth"])
        self.assertIn("Skattle Ranch holds two", q["text"])
        self.assertTrue(q["text"].startswith("Trade for a 2027 6th"))
        k = next(x for x in b["my_keepers"] if x["id"] == "m_rb1")
        self.assertFalse(k["keepable"])            # still not keepable without the pick
        self.assertEqual(k["needs_pick"], 6)
        self.assertTrue(k["reacquire"]["worth"])
        self.assertIn("Needs a 6th: trade for one", k["why"])
        # Trade ideas that bring a 2027 6th back.
        pk = [o for o in b["ideas"] if o.get("acquire_pick") == 6]
        self.assertTrue(pk)
        for o in pk:
            self.assertTrue(any(x["kind"] == "pick" and x["round"] == 6 for x in o["get"]))
            self.assertGreater(o["my_gain"], 0)
            self.assertIn(o["partner"]["roster"], (10, 3))
            if all(x["kind"] == "pick" for x in o["give"]):   # pick for pick: about chart value
                self.assertGreaterEqual(sum(60.0 / x["round"] for x in o["give"]), T.PICK_FAIR * 10.0)

    def test_pick_hunt_any_round(self):
        """Owner, 29 Nov: a segment for trades where the priority is a pick, and any pick can be chosen.
        Every round another team holds is there; the default is the round my keeper needs; each
        holder gets its cheapest fair offer per currency (FAAB, picks, a player)."""
        b = build(no_sixth())
        h = b["pick_hunt"]
        self.assertEqual(h["default"], 6)
        self.assertEqual(set(h["rounds"]), {str(r) for r in range(1, 14)})     # not just the needed one
        six = h["rounds"]["6"]
        self.assertEqual({t["name"] for t in six["teams"]}, {"Skattle Ranch", "Contender"})
        self.assertIn("My RB1 as a 6th-round keeper", six["lines"][0])
        for t in six["teams"]:
            kinds = [o["kind"] for o in t["options"]]
            self.assertEqual(len(kinds), len(set(kinds)))                     # one per currency
            gains = [o["my_gain"] for o in t["options"]]
            self.assertEqual(gains, sorted(gains, reverse=True))              # cheapest for me first
            for o in t["options"]:
                self.assertTrue(any(x["kind"] == "pick" and x["round"] == 6 for x in o["get"]))
                self.assertGreater(o["my_gain"], 0)
                if o["kind"] == "faab":
                    self.assertTrue(all(x["kind"] == "faab" for x in o["give"]))
                    self.assertEqual(o["give"][0]["amount"] % T.FAAB_STEP, 0)
        self.assertTrue(six["head"].startswith("Cheapest:"))
        # A round nobody needs is still there, with no keeper lines.
        self.assertEqual(h["rounds"]["3"]["lines"], [])
        self.assertTrue(h["rounds"]["3"]["teams"])
        # No keeper needs a pick: still every round, no default.
        self.assertIsNone(build()["pick_hunt"]["default"])

    def test_pick_hunt_after_the_deadline(self):
        u = no_sixth()
        u["week"] = 13
        b = build(u)
        six = b["pick_hunt"]["rounds"]["6"]
        self.assertFalse(six["open"])
        self.assertTrue(all(not t["options"] for t in six["teams"]))
        self.assertIn("off-season", six["head"])

    def test_not_suggested_when_the_pick_costs_more(self):
        # Keeper surplus 2 (par 12 vs a 10-point pick), but the league pays 1.5x for picks: cost 15.
        b = build(no_sixth(par=12.0, ratio=1.5))
        q = b["reacquire"][0]
        self.assertAlmostEqual(q["cost"], 15.0)
        self.assertAlmostEqual(q["gain"], 2.0 + 10.0 - 15.0, places=1)
        self.assertFalse(q["worth"])
        self.assertTrue(q["text"].startswith("Not worth"))
        self.assertFalse([o for o in b["ideas"] if o.get("acquire_pick")])
        self.assertFalse(next(x for x in b["my_keepers"] if x["id"] == "m_rb1")["reacquire"]["worth"])

    def test_nothing_when_picks_held(self):
        b = build()
        self.assertEqual(b["reacquire"], [])
        self.assertFalse(any("needs_pick" in k for k in b["my_keepers"]))
        self.assertTrue(b["accept_by_utc"] < b["deadline_utc"])


class History(unittest.TestCase):
    def test_trend_and_scoring(self):
        with tempfile.TemporaryDirectory() as d:
            hp = Path(d) / "h.json"
            u = universe()
            u["week"] = 11
            u["weeks"] = [11] + WEEKS
            for x in u["players"].values():
                x["weekly"][11] = x["weekly"][12]
            T.build(u, write_history=True, hist_path=hp, report={})
            u2 = universe()
            u2["players"]["cd"]["weekly"] = flat(20)
            b = T.build(u2, write_history=True, hist_path=hp, report={})
            chart = {r["id"]: r for r in b["chart"]}
            self.assertGreater(chart["cd"]["trend"], 0)
            hist = json.loads(hp.read_text())
            self.assertEqual(sorted(hist["weeks"]), ["2026-11", "2026-12"])
            wp = {pid: {w: (20.0 if pid == "cd" else 8.0) for w in (11, 12)} for pid in u["players"]}
            sc = T.score_history(hist, wp, 2026)
            self.assertTrue(sc and sc[0]["players"] >= 10)


if __name__ == "__main__":
    unittest.main()
