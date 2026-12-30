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


CONTRACT = {"deadline_week", "deadline_note", "season", "rules", "my_keepers", "chart", "picks", "sell",
            "faab_value_per_dollar", "targets", "ideas", "past_trades", "notes", "reacquire", "pick_hunt", "keeper_market",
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

    def test_keeper_value_is_the_option(self):
        """A player's keeper worth in a this-season trade is the option on keeping him next August
        (keepers.option_value on proj_par - pick at sd_proj), not max(0, par - pick)."""
        u = universe()
        u["players"]["cd"].update({"proj_par": 20.0, "sd_proj": 40.0})
        L = T.League(u)
        pv = L.pv[10]
        self.assertAlmostEqual(L.keeper_value("cd"), K.option_value(20.0 - pv, 40.0), places=9)
        self.assertNotAlmostEqual(L.keeper_value("cd"), max(0.0, u["players"]["cd"]["par"] - pv), places=1)
        self.assertAlmostEqual(L.keeper_p("cd"), K.p_worth(20.0 - pv, 40.0), places=9)
        u["players"]["cd"].update({"proj_par": -200.0})       # far below the pick: worth about nothing
        self.assertLess(T.League(u).keeper_value("cd"), 0.01)

    def test_consecutive_limit_blocks_keeper_value(self):
        L = T.League(universe())
        self.assertEqual(L.keeper_value("c_wr3"), 0.0)
        self.assertNotIn("c_wr3", L.keepers_of(L.R[3]["players"], L.R[3]["picks"]))
        chart = {r["id"]: r for r in build()["chart"]}
        self.assertFalse(chart["c_wr3"]["keepable"])
        self.assertIn("back in the draft pool", chart["c_wr3"]["why"])  # the why says why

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


# ---------------------------------------------------------------------------
# One rest-of-season path for every roster (code review 30 Nov 2026, TK-1)
# ---------------------------------------------------------------------------
from datetime import datetime, timezone  # noqa: E402
from types import SimpleNamespace  # noqa: E402
from unittest import mock  # noqa: E402

import waivers as WV  # noqa: E402

WK = 13
LATER = (14, 15, 16, 17)
QB_ROS = {13: 24.0, 14: 19.5, 15: 18.0, 16: 21.0, 17: 19.0}     # per opponent, anchored on next week
CURVE = {13: 0.0, 14: 0.2, 15: 0.5, 16: 0.8, 17: 0.9}           # returns.py: chance of being back
# The no-timeline rule's curves, fixed for these tests (waivers.status_curves reads the fitted ones):
# the chance a player with that status is back by his team's j-th game after this week.
CURVES = {"Out": [0.0, 0.25, 0.5, 0.75, 0.875, 0.875, 0.875, 0.875, 0.875],
          "Doubtful": [0.0, 0.5, 0.75, 0.875, 0.875, 0.875, 0.875, 0.875, 0.875],
          "IR": [0.0] * 9}                                # a reserve list: later weeks count 0


def _twins():
    """Identical players in pairs: ...A on roster 11, ...B on roster 3, plus free agents."""
    sps, ros, now = {}, {}, {}

    def add(pid, pos, team, weekly, mean, p_play=1.0, status=None, base=None):
        sps[pid] = {"position": pos, "team": team, "full_name": pid.upper(), "injury_status": status, "gsis": pid}
        ros[pid] = {"weekly": dict(weekly), "value": 0.0}
        if mean is not None:
            now[pid] = {"healthy": mean, "mean": mean, "p_play": p_play, "base": base or mean}
    for x, team in (("A", "MIA"), ("B", "NYJ")):
        add("qb" + x, "QB", team, QB_ROS, 24.0, 0.9)
        add("qi" + x, "QB", team, {w: 20.0 for w in QB_ROS}, 20.0, 0.0, "IR")       # QB on IR, no timeline
        add("qo" + x, "QB", team, {w: 20.0 for w in QB_ROS}, 20.0, 0.0, "Out")      # QB Out, no timeline
        add("wr" + x, "WR", team, {w: 12.0 for w in QB_ROS}, 12.0, 0.0, "Out")      # WR Out, no timeline
        add("wi" + x, "WR", team, {w: 12.0 for w in QB_ROS}, 12.0, 0.0, "IR")       # WR on IR, no timeline
        add("te" + x, "TE", team, {w: 10.0 for w in QB_ROS}, 10.0, 0.0, "IR")       # TE on IR with a return curve
        add("rb" + x, "RB", team, {w: 14.0 for w in QB_ROS}, 14.0)
    # Free agents. QBs: a big game this week says little about the rest of the season.
    add("f1", "QB", "BUF", {13: 30.0, 14: 15.0, 15: 15.0, 16: 15.0, 17: 15.0}, 30.0)
    add("f2", "QB", "BUF", {13: 28.0, 14: 14.0, 15: 14.0, 16: 14.0, 17: 14.0}, 28.0)
    add("f3", "QB", "BUF", {13: None, 14: 17.0, 15: 17.0, 16: 17.0, 17: 17.0}, None)   # on his bye this week
    add("f4", "WR", "BUF", {w: 8.0 for w in QB_ROS}, 8.0)
    add("f5", "WR", "BUF", {w: 7.0 for w in QB_ROS}, 7.0)
    return sps, ros, now


class RosCtx:
    """The parts of model.Ctx that trades.collect reads; Ctx.ros_live is scripted per player."""

    def __init__(self, ros, now, pre=None, locked=(), broken=()):
        ko = datetime(2026, 12, 6, 18, tzinfo=timezone.utc)
        games = {(t, w): {"kickoff": ko, "opp": "ZZZ", "home": True}
                 for t in ("MIA", "NYJ", "BUF") for w in range(WK, 18)}
        self.cur = SimpleNamespace(games=games, rows={p: {WK - 1: {}} for p in ros}, gsis_for=lambda sp: sp.get("gsis"))
        self._ros, self.matrix_values, self.next_values = ros, now, {"f3": {"healthy": 17.0, "mean": 17.0}}
        self.pregame_values, self.locked_teams, self.broken = pre or {}, set(locked), set(broken)
        self.calls = []

    def ros_live(self, pid, sp=None, wk=None):
        self.calls.append(pid)
        if pid in self.broken:
            raise KeyError("no such player")
        return self._ros.get(pid)

    def live_values(self, pid, team):       # as model.Ctx.live_values
        now = self.matrix_values.get(pid)
        pre = self.pregame_values.get(pid) if team in self.locked_teams else None
        return pre or now, now or pre, self.next_values.get(pid)

    def profile(self, pid, sp):
        return {"pos": sp["position"], "team": sp["team"], "gsis": pid, "role": {}}


class CurveRet:
    """returns.Returns for the two TEs on IR: each week counts by his chance of being back."""

    def adjust(self, prof, k=1.0):
        if not prof["gsis"].startswith("te"):
            return None
        weekly = {w: round(10.0 * p, 1) for w, p in CURVE.items()}
        return {"value": 5.0, "playoff_avg": 7.0, "byes": [], "weekly": weekly, "leaders": [], "share_factor": {},
                "own": {"p_back": dict(CURVE), "status": "IR", "body": "knee", "missed": 2}}


def _inp(sps, me, warnings=None):
    league = {"settings": {"trade_review_days": 1, "waiver_budget": 250, "trade_deadline": 14},
              "roster_positions": ["QB", "RB", "WR", "WR", "TE", "FLEX", "FLEX", "K", "DEF", "BN", "BN", "BN", "BN", "IR"]}
    rosters = [{"roster_id": 11, "players": [p for p in sps if p.endswith("A")], "reserve": ["qiA"]},
               {"roster_id": 3, "players": [p for p in sps if p.endswith("B")]}]
    return SimpleNamespace(week=WK, season=2026, now=datetime(2026, 12, 2, tzinfo=timezone.utc), league=league,
                           sleeper_players=sps, rosters=rosters, waiver=None, team_names={}, roster_id=me,
                           keeper_inputs=None, matchups_by_week={}, injury_source="sleeper", matrix=None,
                           warnings=[] if warnings is None else warnings)


def _collect(me=11, ctx=None, cards=(), ret=None, **kw):
    sps, ros, now = _twins()
    ctx = ctx or RosCtx(ros, now, **kw)
    with mock.patch.object(WV, "returns_context", lambda *_: ret):
        return T.collect(_inp(sps, me), ctx, list(cards), board={}, trade_inputs={}), ctx


def D(v, w, pos="QB"):
    """A healthy player's later week as trades read it: delivered (delivery.delivery, pooled)."""
    import delivery
    return round(v * delivery.delivery(pos, w - WK), 2)


def _weeks(u):
    return {pid: x["weekly"] for pid, x in u["players"].items()}


class OneRestOfSeasonForEveryRoster(unittest.TestCase):
    def test_same_player_same_weeks_on_any_roster(self):
        w = _weeks(_collect(ret=CurveRet())[0])
        for kind in ("qb", "qi", "qo", "wr", "wi", "te", "rb"):
            self.assertEqual(w[kind + "A"], w[kind + "B"], kind)
            self.assertEqual(set(w[kind + "A"]), set(range(WK, 18)), kind)
        # A QB's later weeks are Ctx.ros_live's (per opponent, anchored on next week), never this
        # week's mean carried flat to Week 17.
        self.assertEqual({k: w["qbB"][k] for k in LATER}, {k: D(QB_ROS[k], k) for k in LATER})
        self.assertAlmostEqual(w["qbB"][WK], 24.0 * 0.9)          # this week: mean x chance of playing

    def test_same_league_from_two_owners_views(self):
        """Each team's board is built with its own `mine` (league_boards.py): a player's weeks and
        the replacement levels must not depend on whose board it is, or on that board's cards."""
        cards = [{"id": "qbA", "ros": {"weekly": {w: 99.0 for w in range(WK, 18)}}, "exp_pts": 99.0},
                 {"id": "wrA", "ros": {"weekly": {w: 99.0 for w in range(WK, 18)}}, "exp_pts": 99.0}]
        mine, _ = _collect(11, cards=cards, ret=CurveRet())
        theirs, _ = _collect(3, ret=CurveRet())
        self.assertEqual(_weeks(mine), _weeks(theirs))
        self.assertEqual(mine["repl"], theirs["repl"])
        self.assertEqual(mine["my_roster"], 11)
        self.assertEqual(theirs["my_roster"], 3)
        self.assertNotIn(99.0, [v for x in _weeks(mine).values() for v in x.values()])

    def test_twelve_boards_value_each_player_once(self):
        first, ctx = _collect(11)
        n = len(ctx.calls)
        self.assertEqual(n, len(set(ctx.calls)))                  # replacement level reuses the same values
        second, _ = _collect(3, ctx=ctx)
        self.assertEqual(len(ctx.calls), n)                       # league-wide: model.shared, once a build
        self.assertEqual(_weeks(first), _weeks(second))
        first["players"]["qbA"]["weekly"][14] = -1.0              # a board can't change the shared values
        self.assertEqual(_collect(3, ctx=ctx)[0]["players"]["qbA"]["weekly"][14], D(QB_ROS[14], 14))

    def test_one_no_timeline_rule_for_mine_and_theirs_qbs_included(self):
        """The no-timeline rule is the measured return by status, game by game, when Out or
        Doubtful (Dec 2026; before, half of every later week), and nothing on a reserve list.
        Weeks 14-17 are his team's games 1-4 after this week."""
        self.assertEqual([WV.status_class(s) for s in ("IR", "PUP", "NFI", "Sus", "COV", "DNR", "NA", "Out", "Doubtful",
                                                       "Questionable", None)],
                         ["IR", "IR", "IR", "IR", "IR", "IR", "IR", "Out", "Doubtful", None, None])
        self.assertEqual(WV.status_curves()["IR"], [0.0] * 9)     # the served curve, from the model file
        with mock.patch.object(WV, "status_curves", lambda: CURVES):
            self.assertEqual([WV.absent_share(s, 2) for s in ("IR", "PUP", "Out", "Doubtful", "Questionable", None)],
                             [0.0, 0.0, 0.5, 0.75, 1.0, 1.0])
            w = _weeks(_collect()[0])
        for x in "AB":                                            # A is mine (qiA in my IR slot), B another roster's
            self.assertEqual([w["qi" + x][k] for k in LATER], [0.0, 0.0, 0.0, 0.0])     # QB on a reserve list
            self.assertEqual([w["qo" + x][k] for k in LATER], [5.0, 10.0, 15.0, 17.5])  # QB Out
            self.assertEqual([w["wr" + x][k] for k in LATER], [3.0, 6.0, 9.0, 10.5])    # WR Out
            self.assertEqual([w["wi" + x][k] for k in LATER], [0.0, 0.0, 0.0, 0.0])     # WR on a reserve list
            self.assertEqual([w["rb" + x][k] for k in LATER], [D(14.0, k) for k in LATER])   # healthy: delivered
            self.assertEqual(w["wr" + x][WK], 0.0)                            # this week: ruled out
        # trades.py has no rule of its own: breaking the shared one changes both sides alike.
        with mock.patch.object(WV, "absent_share", lambda status, j=1: 1.0):
            w = _weeks(_collect()[0])
        self.assertEqual([w["qiA"][14], w["qiB"][14], w["wrA"][14], w["wrB"][14]], [20.0, 20.0, 12.0, 12.0])

    def test_return_curve_comes_before_the_no_timeline_rule(self):
        with mock.patch.object(WV, "status_curves", lambda: CURVES):
            w = _weeks(_collect(ret=CurveRet())[0])
            for x in "AB":
                self.assertEqual([w["te" + x][k] for k in LATER], [2.0, 5.0, 8.0, 9.0])   # value x chance of being back
                self.assertEqual([w["wi" + x][k] for k in LATER], [0.0, 0.0, 0.0, 0.0])   # no curve: the shared rule
                self.assertEqual([w["wr" + x][k] for k in LATER], [3.0, 6.0, 9.0, 10.5])  # Out, no curve: the same
            w = _weeks(_collect(ret=None)[0])                     # no return parameters at all: the fallback
        self.assertEqual([w["teA"][k] for k in LATER], [0.0, 0.0, 0.0, 0.0])
        self.assertEqual(w["teA"], w["teB"])

    def test_this_week_is_the_pre_kickoff_value_for_a_game_under_way(self):
        pre = {"rbB": {"healthy": 14.0, "mean": 14.0, "p_play": 0.9, "base": 14.0}}
        sps, ros, now = _twins()
        now["rbB"] = {"healthy": 0.0, "mean": 0.0, "p_play": 0.0, "base": 14.0}     # hurt in the game, ruled out
        with mock.patch.object(WV, "returns_context", lambda *_: None):
            u = T.collect(_inp(sps, 11), RosCtx(ros, now, pre=pre, locked={"NYJ"}), [], board={}, trade_inputs={})
        self.assertAlmostEqual(u["players"]["rbB"]["weekly"][WK], 14.0 * 0.9)
        self.assertEqual(u["players"]["rbB"]["weekly"][15], D(14.0, 15))

    def test_free_agent_qbs_set_replacement_by_rest_of_season(self):
        u, ctx = _collect()
        # f1 30 this week then 15s (avg 18), f3 on his bye then 17s (avg 17), f2 28 then 14s (avg 16.8):
        # the second best is f3. It was the second-best mean this week: 28, with f3 not counted.
        # Delivered (refit 29 Dec 2026): later weeks count 0.94, 0.91, 0.883, 0.856, so f1 16.77, f2 15.65 and
        # f3 15.25 (four later weeks, none this week): the second best is f2.
        self.assertEqual(u["repl"]["QB"], round((28.0 + sum(D(14.0, k) for k in LATER)) / 5, 2))
        self.assertEqual(u["repl"]["WR"], round((7.0 + sum(D(7.0, k, "WR") for k in LATER)) / 5, 2))
        self.assertLessEqual({"f1", "f2", "f3"}, set(ctx.calls))

    def test_every_rostered_skill_player_is_on_the_chart_or_named(self):
        """Owner, 2 Dec 2026: a top-10 back looked missing from the chart. A rostered player is on
        it, or the note names him: an id the player file lacks, or a position we don't value."""
        sps, ros, now = _twins()
        sps["8A"] = {"position": "FB", "team": "MIA", "full_name": "Full Back"}        # a position outside ours
        inp = _inp(sps, 11)
        inp.rosters[0]["players"].append("9999")                                         # not in the player file
        with mock.patch.object(WV, "returns_context", lambda *_: None):
            u = T.collect(inp, RosCtx(ros, now), [], board={}, trade_inputs={})
        chart = {r["id"] for r in T.chart_rows(T.League(u), {}, {})}
        note = T.unvalued_note(u) or ""
        for r in inp.rosters:
            for pid in r["players"]:
                sp = sps.get(pid, {})
                if sp.get("position") in T.TRADE_POS:
                    self.assertIn(pid, chart, pid)
                elif sp.get("position") not in ("K", "DEF"):
                    self.assertIn(sp.get("full_name") or pid, note, pid)
        self.assertIn("9999 (not in the player file)", note)
        self.assertIn("Full Back (FB)", note)
        self.assertEqual(len(u["unvalued"]), 2, u["unvalued"])        # nobody healthy and valued is named

    def test_a_player_we_cannot_value_is_named_not_fatal(self):
        sps, ros, now = _twins()
        ctx = RosCtx(ros, now, broken={"rbB"})
        warn = []
        with mock.patch.object(WV, "returns_context", lambda *_: None):
            u = T.collect(_inp(sps, 11, warn), ctx, [], board={}, trade_inputs={})
            other = T.collect(_inp(sps, 3, warn), ctx, [], board={}, trade_inputs={})
        self.assertEqual(u["players"]["rbB"]["weekly"], {})
        self.assertEqual(u["players"]["rbA"]["weekly"][14], D(14.0, 14))
        # The failure travels in the universe, on every board built on the same Ctx (the values
        # are league-wide and computed once): the other team's offers count him 0 as well.
        self.assertEqual(len(u["unvalued"]), 1)
        self.assertIn("rbB", u["unvalued"][0])
        self.assertIn("KeyError", u["unvalued"][0])
        self.assertEqual(other["unvalued"], u["unvalued"])
        # Never inp.warnings: build_board copied that list before trades ran, so it reaches no board.
        self.assertEqual(warn, [])
        note = T.unvalued_note(u)
        self.assertIn("rbB", note)
        self.assertIn("count 0", note)
        # Everyone valued: nothing to say.
        clean, _ = _collect()
        self.assertEqual(clean["unvalued"], [])
        self.assertIsNone(T.unvalued_note(clean))
        many = {"unvalued": [f"P{i} (KeyError)" for i in range(8)]}
        self.assertIn("P4 (KeyError) and 3 more", T.unvalued_note(many))
        self.assertNotIn("P5", T.unvalued_note(many))

    def test_an_unvalued_player_is_on_every_boards_warnings_and_trade_notes(self):
        """The whole path through model.build_board (code review 30 Nov 2026): the line was appended
        to inp.warnings, which build_board had already copied, so no board showed it and a rostered
        player silently counted 0 in the chart, the offers and Future lineups."""
        sys.path.insert(0, str(ROOT / "tests"))
        import fixtures
        import league_boards as LB
        from model import Ctx, build_board
        real = Ctx.ros_live

        def broken(ctx, pid, sp=None, wk=None):
            if pid == "21":                                       # the other roster's back
                raise KeyError("malformed row")
            return real(ctx, pid, sp, wk)

        def boards(patched):
            inp = fixtures.league_inputs()
            inp.trade_inputs = {}
            ctx = Ctx(inp)
            rival = next(r for r in inp.rosters if r["roster_id"] == 2)
            with tempfile.TemporaryDirectory() as d, \
                    mock.patch.object(T, "history_path", lambda: Path(d) / "h.json"), \
                    mock.patch.object(Ctx, "ros_live", broken if patched else real):
                mine = build_board(inp, ctx)
                theirs = build_board(LB.team_inputs(inp, rival, {u["user_id"]: u for u in inp.users}, [], None), ctx)
            return mine, theirs

        said = lambda b: [w for w in b["warnings"] if w.startswith("Trades: no rest-of-season value")]  # noqa: E731
        for b in boards(patched=True):
            self.assertEqual(len(said(b)), 1, b["warnings"])
            self.assertIn("Free Mike (KeyError)", said(b)[0])
            self.assertEqual(b["trades"]["notes"][0], said(b)[0] + ".")
            row = next(r for r in b["trades"]["chart"] if r["id"] == "21")
            self.assertEqual(row["ros_value"], 0.0)               # what the line warns about
        for b in boards(patched=False):                           # the control: a clean build says nothing
            self.assertEqual(said(b), [])
            self.assertFalse([n for n in b["trades"]["notes"] if "no rest-of-season value" in n])

    def test_real_ctx_two_owners(self):
        """The synthetic league through model.build_board: every player's weeks in the trade
        universe are the same on the owner's board and on the other team's."""
        sys.path.insert(0, str(ROOT / "tests"))
        import fixtures
        import league_boards as LB
        from model import Ctx, build_board
        views, raw, mine = [], None, None
        for rid in (1, 2):
            inp = fixtures.league_inputs()
            if rid != 1:
                roster = next(r for r in inp.rosters if r["roster_id"] == rid)
                inp = LB.team_inputs(inp, roster, {u["user_id"]: u for u in inp.users}, [], None)
            ctx = Ctx(inp)
            board = build_board(inp, ctx)
            views.append(T.collect(inp, ctx, board["players"], board=board, trade_inputs={}))
            raw = raw or ctx.ros_live("9")["weekly"]
            mine = mine or (inp, ctx, board)
        a, b = views
        self.assertEqual(_weeks(a), _weeks(b))
        self.assertEqual(a["repl"], b["repl"])
        self.assertTrue(any(v for v in a["players"]["1"]["weekly"].values()))
        self.assertTrue(any(v for v in a["players"]["21"]["weekly"].values()))   # the other roster's back
        # "9" is Out on the OWNER's roster and has missed no game: on his return curve on both boards
        # (Dec 2026; before, half of every later week), and the same weeks as his card and as bids
        # (waivers.lineup_entry). The owner's own injured players once counted in full on his board.
        hurt = a["players"]["9"]
        self.assertEqual(hurt["status"], "Out")
        inp, ctx, board = mine
        card = next(p for p in board["players"] if p["id"] == "9")
        back = card["ros"]["p_back"]
        later = [w for w in sorted(raw) if w > inp.week and raw[w] is not None]
        self.assertTrue(later)
        self.assertEqual(hurt["weekly"][inp.week], 0.0)           # this week: ruled out
        for w in later:
            self.assertAlmostEqual(hurt["weekly"][w], raw[w] * back[w], delta=0.06 + 0.006 * raw[w], msg=w)
        self.assertEqual({w: hurt["weekly"][w] for w in later}, {w: card["ros"]["weekly"][w] for w in later})
        bid = WV.lineup_entry(card, inp.week, WV.team_byes(ctx, inp.week))["weekly"]
        self.assertEqual({w: bid[w] for w in range(inp.week, 18)}, {w: hurt["weekly"][w] for w in range(inp.week, 18)})
        self.assertLess(hurt["weekly"][later[0]], 0.5 * raw[later[0]])       # not half of every week
        self.assertGreater(hurt["weekly"][later[-1]], 0.5 * raw[later[-1]])


def sixth_keepers(skattle_sixths=2):
    """no_sixth(), and both other teams have a keeper who costs a 6th."""
    u = no_sixth()
    u["rosters"][10]["picks"][6] = skattle_sixths
    u["players"]["t_rb"].update(keep_round=6, keepable=True, par=30.0)
    u["players"]["c_rb"].update(keep_round=6, keepable=True, par=40.0)
    return u


class KeeperCount(unittest.TestCase):
    """Owner, 2 Dec 2026: other teams have keepers and won't trade the pick they need."""
    def test_holder_who_needs_his_only_pick_ranks_last_and_is_marked(self):
        b = build(sixth_keepers())
        six = b["pick_hunt"]["rounds"]["6"]
        self.assertEqual([t["name"] for t in six["teams"]], ["Skattle Ranch", "Contender"])
        sk, co = six["teams"]
        self.assertTrue(sk["spare"])                               # a keeper there, but two picks
        self.assertEqual((sk["mark"], sk.get("needs_for")), ("spare", None))
        self.assertEqual((co["needs_for"], co["mark"]), (["C RB"], "needs it for C RB"))
        self.assertTrue(co["options"])
        self.assertTrue(all("Contender needs it for C RB" in o["why"] for o in co["options"]))
        self.assertGreater(co["options"][0]["my_gain"], 0)
        self.assertIn("to Skattle Ranch", six["head"])
        q = b["reacquire"][0]
        self.assertTrue(q["worth"] and q["available"])
        self.assertEqual(q["holders_text"], "Skattle Ranch holds two")
        self.assertEqual({o["partner"]["name"] for o in b["ideas"] if o.get("acquire_pick") == 6}, {"Skattle Ranch"})
        self.assertEqual({o["partner"] for o in q["offers"]}, {"Skattle Ranch"})

    def test_no_keeper_in_the_round_is_spare(self):
        six = build(no_sixth())["pick_hunt"]["rounds"]["6"]
        self.assertEqual({t["name"]: t["mark"] for t in six["teams"]}, {"Skattle Ranch": "spare", "Contender": "spare"})
        self.assertTrue(all(t.get("spare") and not t.get("needs_for") for t in six["teams"]))

    def test_every_holder_needs_it(self):
        b = build(sixth_keepers(skattle_sixths=1))
        six = b["pick_hunt"]["rounds"]["6"]
        self.assertTrue(all(t["mark"].startswith("needs it for ") for t in six["teams"]))
        self.assertTrue(six["head"].startswith("No team can spare a 2027 6th"))
        q = b["reacquire"][0]
        self.assertTrue(q["worth"])
        self.assertFalse(q["available"])
        self.assertTrue(q["text"].startswith("No team can spare a 2027 6th to keep My RB1"))
        self.assertFalse([o for o in b["ideas"] if o.get("acquire_pick") == 6])
        k = next(x for x in b["my_keepers"] if x["id"] == "m_rb1")
        self.assertIn("no team can spare one", k["why"])
        self.assertFalse(k["reacquire"]["worth"])

    def test_sellers_and_the_off_season_offer(self):
        u = universe()
        u["players"]["c_rb"].update(keep_round=3, keepable=True, par=50.0)     # +30 over a 3rd
        u["players"]["c_wr"].update(keep_round=4, keepable=True, par=40.0)     # +25
        u["players"]["c_te"].update(keep_round=9, keepable=True, par=25.0)     # +18.3: the third, surplus
        m = build(u)["keeper_market"]
        self.assertEqual(m["basis"], T.KEEPER_BASIS)
        self.assertIn("FAAB 0", m["basis"])
        self.assertEqual([(s["team"], s["count"], [p["id"] for p in s["players"]]) for s in m["sellers"]],
                         [("Contender", 3, ["c_te"])])
        p = m["sellers"][0]["players"][0]
        self.assertEqual((p["round"], p["value"]), (9, 18.3))
        o = p["offer"]                              # he'd replace My RB2 (+11.4) in my best two: +6.9 before the price
        self.assertTrue(o["give"] and all(x["kind"] == "pick" for x in o["give"]))
        self.assertGreater(o["my_gain"], 0)
        self.assertGreaterEqual(o["their_gain"], 0)
        self.assertEqual(T.favours(o["my_gain"], o["their_gain"]), "even")
        paid = sum(60.0 / x["round"] for x in o["give"])
        self.assertAlmostEqual(o["my_gain"], 6.9 - paid, places=0)             # next-season terms only
        self.assertAlmostEqual(o["their_gain"], paid, places=0)                # he was worth 0 to them: beyond their two
        # The cheapest pick isn't always a fair offer: then a dearer one is asked.
        u["players"]["c_te"]["par"] = 60.0                # now their best; C WR (+25 over a 4th) is the surplus
        p = build(u)["keeper_market"]["sellers"][0]["players"][0]
        o = p["offer"]                                    # +13.6 over My RB2: my 13th (4.6) would leave me +9.0 to their +4.6
        self.assertEqual(p["id"], "c_wr")
        self.assertEqual(T.favours(o["my_gain"], o["their_gain"]), "even")
        self.assertEqual([x["round"] for x in o["give"]], [11])                # 5.5: +8.1 to +5.4, inside the even band
        u["players"]["c_te"]["par"] = 25.0
        # A surplus player who gains me less than the cheapest pick costs gets no offer.
        u["players"]["c_te"]["par"] = 15.0                                     # +8.3 < My RB2's +11.4
        p = build(u)["keeper_market"]["sellers"][0]["players"][0]
        self.assertIsNone(p["offer"])
        self.assertEqual(p["offer_note"], "not worth a pick to you")
        self.assertEqual(build()["keeper_market"]["sellers"], [])              # nobody has three


class WaveTwo(unittest.TestCase):
    """One method per quantity, second wave (reports/helpers_wave2.md)."""

    def test_json_round_trip_gives_the_same_league(self):
        """Week keys read through weekkeys: the universe read back from JSON (str weeks, rosters,
        rounds) values every roster and player as the in-memory one does."""
        a, b = T.League(universe()), T.League(json.loads(json.dumps(universe())))
        for rid in a.R:
            ros = frozenset(a.R[rid]["players"])
            self.assertAlmostEqual(a.lineup_value(rid, ros), b.lineup_value(rid, ros), places=9)
        for pid in a.P:
            self.assertAlmostEqual(a.ros_value(pid), b.ros_value(pid), places=9)
            self.assertEqual(b.P[pid]["weekly"], a.P[pid]["weekly"])

    def test_score_history_reads_str_weeks(self):
        hist = {"weeks": {"2026-12": {"values": {f"p{i}": [0, 0, 0, 10.0 + i] for i in range(12)}}}}
        wp = {f"p{i}": {11: 3.0, 12: 9.0 + i, 13: 11.0 + i} for i in range(12)}
        want = T.score_history(hist, wp, 2026)
        self.assertEqual(len(want), 1)
        self.assertEqual(T.score_history(hist, {p: {str(w): v for w, v in d.items()} for p, d in wp.items()}, 2026), want)

    def test_lineup_points_follow_the_leagues_slots(self):
        """trades.lineup_points fills the slots the league lists (read live: lineup.starting_slots),
        so a SUPER_FLEX starts a second QB and two TE slots start two TEs."""
        repl = {"QB": 10.0, "RB": 7.0, "WR": 7.0, "TE": 5.0}
        qbs = [("QB", 20.0), ("QB", 15.0)]
        self.assertEqual(T.lineup_points(qbs, ["QB", "SUPER_FLEX"], repl), 35.0)
        self.assertEqual(T.lineup_points(qbs, ["QB", "FLEX"], repl), 27.0)
        tes = [("TE", 9.0), ("TE", 6.0)]
        self.assertEqual(T.lineup_points(tes, ["TE", "TE"], repl), 15.0)
        self.assertEqual(T.lineup_points(tes, ["TE", "WR"], repl), 16.0)


if __name__ == "__main__":
    unittest.main()
