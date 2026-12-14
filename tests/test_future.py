"""Future weeks (scripts/future.py): the lineup I'd set each coming week and what to do. Offline, synthetic."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import future as F  # noqa: E402


def pl(pid, name, pos, slot, weekly=None, byes=(), status=None):
    return {"id": pid, "name": name, "pos": pos, "slot": slot, "team": "T" + pid,
            "ros": None if weekly is None else {"weekly": {str(w): v for w, v in weekly.items()}, "byes": list(byes)},
            "injury": {"status": status} if status else {}}


WEEKS = range(12, 18)


def board():
    flat = lambda v: {w: v for w in WEEKS}  # noqa: E731
    players = [
        pl("qb", "Caleb Williams", "QB", "QB"),                      # no ros: the trade model's weekly value
        pl("rb1", "Chase Brown", "RB", "RB", flat(13.0)),
        pl("wr1", "Rome Odunze", "WR", "WR", flat(14.0)),
        pl("wr2", "George Pickens", "WR", "WR", {**flat(15.0), 14: None}, byes=[14]),
        pl("te1", "Brenton Strange", "TE", "TE", flat(12.0)),
        pl("te2", "Tyler Warren", "TE", "BN", {**flat(11.0), 13: None}, byes=[13]),
        pl("fx1", "Ladd McConkey", "WR", "FLEX", flat(12.5)),
        pl("fx2", "Travis Etienne Jr.", "RB", "FLEX", {**flat(11.5), 13: 13.5}),
        pl("bn1", "DeVonta Smith", "WR", "BN", flat(12.0)),
        pl("ir", "De'Zhaun Stribling", "WR", "IR", flat(0.0), status="IR"),
        pl("k", "Jake Bates", "K", "K", flat(8.5)),
        pl("def", "Tampa Bay Buccaneers", "DEF", "DEF", flat(9.0)),
    ]
    lineup = [{"slot": s, "player_id": i} for s, i in (("QB", "qb"), ("RB", "rb1"), ("WR", "wr1"), ("WR", "wr2"),
                                                        ("TE", "te1"), ("FLEX", "fx1"), ("FLEX", "fx2"), ("K", "k"),
                                                        ("DEF", "def"))]
    return {"week": 12, "players": players, "lineup": lineup,
            "trades": {"engine": {"weeks": list(WEEKS), "players": {"qb": {"w": [14.4, 20.0, 21.0, 22.0, 23.0, 24.0]}}}},
            "byes": {"rows": [{"player_id": "wr1", "cells": [{"week": w, "opp": "@DET" if w == 13 else "GB"} for w in WEEKS]}]},
            "league_odds": {"swing": [{"week": 13, "opponent_name": "O-Bijan Kenobi", "win_prob": 0.39,
                                       "playoff_if_win": 0.60, "playoff_if_lose": 0.15},
                                      {"week": 14, "opponent_name": "Brock You", "win_prob": 0.43,
                                       "playoff_if_win": 0.40, "playoff_if_lose": 0.30}],
                            "playoff_swing": [{"week": 15, "win_prob": 0.52, "p_play": 0.6}]},
            "waivers": {"targets": []}}


class Future(unittest.TestCase):
    def wk(self, b, w):
        return next(x for x in F.future_block(b)["weeks"] if x["week"] == w)

    def test_ir_is_its_own_band_and_the_bench_keeps_the_rest(self):
        """Owner, 4 Dec 2026: "For future weeks: show the bench. Basically same view as lineup": each week has
        Starters (lineup), Bench and IR. The IR-slot player is in ir, not bench; nobody is in two lists or
        missing, and the numbers are the week's (Stribling 0 on IR)."""
        b = board()
        for w in F.future_block(b)["weeks"]:
            self.assertEqual([q["id"] for q in w["ir"]], ["ir"])
            self.assertEqual(w["ir"][0]["out"], "IR")
            self.assertEqual(w["ir"][0]["proj"], 0.0)
            self.assertNotIn("ir", [q["id"] for q in w["bench"]])
            ids = [l["id"] for l in w["lineup"] if l["id"]] + [q["id"] for q in w["bench"] + w["ir"]]
            self.assertEqual(sorted(ids), sorted(p["id"] for p in b["players"]))
        # on_ir counts too, and the split never moves a starter.
        b2 = board()
        next(p for p in b2["players"] if p["id"] == "bn1")["on_ir"] = True
        w13 = self.wk(b2, 13)
        self.assertIn("bn1", [q["id"] for q in w13["ir"]])
        self.assertNotIn("bn1", [q["id"] for q in w13["bench"]])

    def test_every_week_after_this_one(self):
        f = F.future_block(board())
        self.assertEqual([w["week"] for w in f["weeks"]], [13, 14, 15, 16, 17])
        self.assertIn("update", f["note"])

    def test_lineup_uses_each_weeks_projection(self):
        w13 = self.wk(board(), 13)
        slots = {l["slot"] + str(i): l["name"] for i, l in enumerate(w13["lineup"])}
        self.assertEqual(w13["lineup"][0]["name"], "Caleb Williams")       # QB from the trade model
        self.assertEqual(w13["lineup"][0]["proj"], 20.0)
        self.assertIn("Travis Etienne Jr.", slots.values())                # 13.5 that week
        self.assertEqual(w13["lineup"][1]["opp"] if w13["lineup"][1]["id"] == "wr1" else
                         next(l["opp"] for l in w13["lineup"] if l["id"] == "wr1"), "@DET")
        warren = next(q for q in w13["bench"] if q["id"] == "te2")
        self.assertEqual((warren["proj"], warren["out"]), (0.0, "bye"))
        self.assertEqual(next(q for q in w13["ir"] if q["id"] == "ir")["out"], "IR")   # its own band since 4 Dec
        self.assertAlmostEqual(w13["total"], sum(l["proj"] for l in w13["lineup"]), places=1)

    def test_bye_week_changes_and_must_win(self):
        w14 = self.wk(board(), 14)
        self.assertNotIn("wr2", [l["id"] for l in w14["lineup"]])         # Pickens on bye
        texts = [s["text"] for s in w14["suggestions"]]
        self.assertTrue(any(t.startswith("Start ") and "bench Pickens (bye)" in t for t in texts), texts)
        self.assertNotIn("must_win", w14)                                    # no per-week must-win (owner, 30 Nov)
        self.assertTrue(self.wk(board(), 15)["playoff"])

    def test_close_calls_one_per_slot_up_to_two(self):
        b = board()
        P = {p["id"]: p for p in b["players"]}
        # Daniels (QB2) close to Williams in Week 13; Smith close to McConkey at FLEX.
        b["players"].append(pl("qb2", "Jayden Daniels", "QB", "BN", {w: 19.0 for w in WEEKS}))
        P["qb"]["ros"] = {"weekly": {str(w): 20.0 for w in WEEKS}, "byes": []}
        calls = [s for s in self.wk(b, 13)["suggestions"] if s["kind"] == "close_call"]
        # One QB on the bench: he is the only one who could be next, so the line doesn't say it
        # (owner, 4 Dec 2026); the why still names him.
        qb = [c for c in calls if c["text"].startswith("Close call at QB")]
        self.assertEqual([c["text"] for c in qb], ["Close call at QB: start Williams"], calls)
        self.assertIn("Daniels 19.0", qb[0]["why"])
        self.assertFalse(any("is next" in c["text"] for c in calls if c["text"].startswith("Close call at QB")))
        self.assertLessEqual(len(calls), 3)
        self.assertEqual(len({c["text"].split(":")[0] for c in calls}), len(calls))   # one per slot

    def test_empty_slot_is_flagged(self):
        b = board()
        for p in b["players"]:
            if p["pos"] == "TE":
                p["ros"]["byes"] = [16]
                p["ros"]["weekly"]["16"] = None
        w16 = self.wk(b, 16)
        self.assertIsNone(next(l for l in w16["lineup"] if l["slot"] == "TE")["id"])
        self.assertEqual(w16["suggestions"][0]["kind"], "hole")
        self.assertTrue(w16["suggestions"][0]["text"].startswith("No TE for Week 16"))
        self.assertIn("Strange (bye)", w16["suggestions"][0]["why"])

    def test_at_most_three_and_no_crash_without_data(self):
        for w in F.future_block(board())["weeks"]:
            self.assertLessEqual(len(w["suggestions"]), 3)
        self.assertIsNone(F.future_block({"week": 12, "players": []}))
        b = board()
        del b["trades"]
        del b["league_odds"]
        self.assertEqual(len(F.future_block(b)["weeks"]), 5)



class QBWeeks(unittest.TestCase):
    """Owner, 30 Nov: Daniels vs Tennessee should beat Williams vs Jacksonville in Week 13, but the future
    view held each QB at this week's level. Later weeks follow the component model's opponent and game."""

    def test_later_weeks_follow_the_component_ratio(self):
        import model as MD
        caleb = MD.qb_weekly(21.0, {12: 19.6, 13: 18.2, 14: 16.7, 15: None}, 12, {15})
        daniels = MD.qb_weekly(19.0, {12: 17.3, 13: 19.7, 14: 16.2, 15: 16.6}, 12, set())
        self.assertEqual(caleb[12], 21.0)                       # this week: the live level as is
        self.assertAlmostEqual(caleb[13], 21.0 * 18.2 / 19.6, places=6)
        self.assertGreater(daniels[13], caleb[13])              # the tougher defense costs Williams
        self.assertIsNone(caleb[15])                            # bye
        wild = MD.qb_weekly(20.0, {12: 10.0, 13: 30.0, 14: 1.0}, 12, set())
        self.assertEqual((wild[13], wild[14]), (20.0 * MD.QB_WEEK_CLIP[1], 20.0 * MD.QB_WEEK_CLIP[0]))
        self.assertEqual(MD.qb_weekly(20.0, {12: None, 13: 18.0}, 12, set())[13], 20.0)   # no base: flat

    def test_next_week_anchor(self):
        """Owner, 30 Nov: scaling from this week carried Williams's shootout boost into Week 13. With our
        model run directly on Week 13 (Williams 19.0, Daniels 21.3), later weeks scale from that."""
        import model as MD
        comp = {12: 19.6, 13: 18.2, 14: 16.7, 15: None}
        w = MD.qb_weekly(23.4, comp, 12, {15}, anchor=(13, 19.0))
        self.assertEqual((w[12], w[13]), (23.4, 19.0))
        self.assertAlmostEqual(w[14], 19.0 * 16.7 / 18.2, places=6)
        self.assertIsNone(w[15])
        d = MD.qb_weekly(18.0, {12: 17.3, 13: 19.7, 14: 16.2}, 12, set(), anchor=(13, 21.3))
        self.assertGreater(d[13], w[13])                       # Daniels @TEN over Williams v JAX


# ---- Week keys (30 Nov 2026 review, DEC-5 / BM-9) ------------------------------------------------
# model.py builds players[].ros.weekly with int week keys; the same board read from data/board.json
# has str keys. future.py read str(w) only, so on the in-memory board every week came from the trades
# engine, and was 0 "no projection" without it.
import json  # noqa: E402

import weekkeys as WK  # noqa: E402


def in_memory(b):
    """The board as model.build_board hands it over: int week keys in ros.weekly."""
    for p in b["players"]:
        if p.get("ros"):
            p["ros"]["weekly"] = {int(w): v for w, v in p["ros"]["weekly"].items()}
    return b


def as_json(x):
    return json.loads(json.dumps(x))


class WeekKeys(unittest.TestCase):
    def test_accessor_reads_int_and_str_keys(self):
        for d in ({13: 9.5, 14: None}, {"13": 9.5, "14": None}):
            self.assertEqual((WK.wk_get(d, 13), WK.wk_get(d, "13")), (9.5, 9.5))
            self.assertIsNone(WK.wk_get(d, 14))
            self.assertEqual(WK.wk_get(d, 15, "none"), "none")
            self.assertTrue(WK.wk_has(d, 14))                 # listed with no value: no game that week
            self.assertFalse(WK.wk_has(d, 15))
            self.assertEqual(WK.wk_items(d), [(13, 9.5), (14, None)])
        self.assertEqual(WK.wk_items({"17": 1, 5: 2, "10": 3, "note": 4}), [(5, 2), (10, 3), (17, 1)])
        self.assertTrue(WK.wk_in([13, 14], "14") and WK.wk_in(["13"], 13))
        self.assertFalse(WK.wk_in([13], 14) or WK.wk_in(None, 14))
        self.assertEqual((WK.wk_get(None, 13), WK.wk_get({}, None), WK.wk_items(None)), (None, None, []))

    def test_same_block_on_int_keys_and_json(self):
        mem = in_memory(board())
        self.assertEqual({type(k) for p in mem["players"] if p["ros"] for k in p["ros"]["weekly"]}, {int})
        a, b, c = F.future_block(mem), F.future_block(as_json(mem)), F.future_block(board())
        self.assertEqual(as_json(a), as_json(b))
        self.assertEqual(as_json(a), as_json(c))
        self.assertGreater(a["weeks"][0]["total"], 100)

    def test_ros_weekly_first_engine_only_as_fallback(self):
        """Without the Trades block the lineups still project: only a player with no rest-of-season
        week at all says 'no projection'."""
        for make in (lambda: in_memory(board()), board):
            b = make()
            del b["trades"]
            w13 = next(x for x in F.future_block(b)["weeks"] if x["week"] == 13)
            rows = {q["id"]: q for q in w13["lineup"] + w13["bench"] if q["id"]}
            self.assertEqual((rows["rb1"]["proj"], rows["rb1"]["out"]), (13.0, None))
            self.assertEqual((rows["fx2"]["proj"], rows["te2"]["out"]), (13.5, "bye"))
            self.assertEqual([i for i, q in rows.items() if q["out"] == "no projection"], ["qb"])   # no ros, no engine
            self.assertEqual(rows["qb"]["proj"], 0.0)
        # With both, his own rest-of-season week wins over the trade model's.
        b = in_memory(board())
        b["trades"]["engine"]["players"]["rb1"] = {"w": [1.0] * 6}
        w13 = next(x for x in F.future_block(b)["weeks"] if x["week"] == 13)
        self.assertEqual(next(q for q in w13["lineup"] if q["id"] == "rb1")["proj"], 13.0)

    def test_listed_week_without_a_value_is_a_bye(self):
        for keys in (int, str):
            p = pl("x", "X Y", "WR", "BN", {13: None, 14: 9.0})
            p["ros"]["weekly"] = {keys(w): v for w, v in p["ros"]["weekly"].items()}
            self.assertEqual(F.week_projection(p, 13, {}), (0.0, "bye"))
            self.assertEqual(F.week_projection(p, 14, {}), (9.0, None))
            self.assertEqual(F.week_projection(p, 15, {}), (0.0, "no projection"))

    def test_built_board_needs_no_trades_block(self):
        """model.build_board's own in-memory board (no Trades block in the offline fixture)."""
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import fixtures
        from model import build_board
        b = build_board(fixtures.inputs())
        self.assertNotIn("trades", b)
        P = {p["id"]: p for p in b["players"]}
        self.assertTrue(any(isinstance(k, int) for p in b["players"] for k in ((p.get("ros") or {}).get("weekly") or {})))
        f = F.future_block(b)
        self.assertEqual(as_json(f), as_json(F.future_block(as_json(b))))
        self.assertEqual(as_json(f), as_json(b["future"]))               # what the build published
        checked = 0
        for wk in f["weeks"]:
            for q in wk["lineup"] + wk["bench"]:
                if not q["id"]:
                    continue
                ros = P[q["id"]].get("ros") or {}
                v = F.DL.if_plays(ros).get(wk["week"])        # if he plays: never the delivered week
                if q["out"] is None:
                    # the week's total sums the card's week (the mean); the row shows and is picked on the
                    # shown week (week_value: median x chance, This week's basis), where the card has one
                    self.assertEqual(q["mean"], round(v, 1), (q["name"], wk["week"]))
                    s = (P[q["id"]].get("weeks_shown") or {}).get(wk["week"])
                    self.assertEqual(q["proj"], s["v"] if s else round(v, 1), (q["name"], wk["week"]))
                    checked += 1
                elif q["out"] == "no projection":
                    self.assertIsNone(v, (q["name"], wk["week"]))        # truly none
        self.assertGreater(checked, 20)
        self.assertTrue(all(wk["total"] > 0 for wk in f["weeks"] if wk["week"] != 14), [wk["total"] for wk in f["weeks"]])


if __name__ == "__main__":
    unittest.main()


import coming as C  # noqa: E402


def doubt_board(te1=None, te2=None, bye14=False):
    """One TE slot, Week 12 now. te1: the starter this week; te2: an optional second TE.
    Each is a dict of card fields (ros.weekly priced as chance x value, ros.p_back, p_play, injury)."""
    weeks = list(range(12, 18))
    players, rows = [], []
    for pid, extra in (("te1", te1 or {}), ("te2", te2)):
        if extra is None:
            continue
        p = {"id": pid, "name": "Tight " + pid.upper(), "pos": "TE", "team": "T" + pid,
             "slot": "TE" if pid == "te1" else "BN", "injury": {}, **extra}
        players.append(p)
        rows.append({"player_id": pid, "name": p["name"], "pos": "TE", "team": p["team"], "starter": pid == "te1",
                     "cells": [{"week": w, "opp": "GB", "bye": bool(bye14 and w == 14 and pid == "te1")} for w in weeks]})
    return {"week": 12, "players": players, "lineup": [{"slot": "TE", "player_id": "te1"}],
            "byes": {"weeks": weeks, "rows": rows}, "waivers": {"targets": []}}


def hurt(p13=0.46, value=12.0, p_play=0.46, status="Out"):
    """A TE in doubt: this week p_play, Week 13 back by p13, later weeks back. Weekly = chance x value."""
    pb = {12: p_play, 13: p13, 14: 0.8, 15: 1.0, 16: 1.0, 17: 1.0}
    return {"injury": {"status": status}, "p_play": p_play, "p_basis": "hurt",
            "ros": {"weekly": {str(w): round(value * c, 2) for w, c in pb.items() if w > 12},
                    "p_back": {str(w): c for w, c in pb.items() if w > 12}}}


class InDoubtIsNotANeed(unittest.TestCase):
    """Dec 2026 (Loveland TE, 46% to play, started this week but was a need in Coming weeks and
    benched in Future lineups): every view reads a later week's number as the card's priced weekly
    value and picks the lineup on it; only a certain absence is a need."""

    def cw(self, b, w):
        return next(x for x in C.coming_block(b)["weeks"] if x["week"] == w)

    def fw(self, b, w):
        return next(x for x in F.future_block(b)["weeks"] if x["week"] == w)

    def test_a_starter_at_46_percent_this_week_is_in_doubt_not_a_need(self):
        c = self.cw(doubt_board(hurt()), 12)
        self.assertFalse(c["short"], c["text"])
        self.assertEqual(c["missing"], [])
        self.assertEqual(c["doubt"], [{"name": "Tight TE1", "pos": "TE", "why": "Out: 46% to play Week 12"}])
        self.assertIn("In doubt: TE1 (TE, 46% to play Week 12)", c["text"])

    def test_a_plain_doubtful_starter_this_week_is_still_a_need(self):
        """This week's lineup leaves a plain Out or Doubtful out (model._available: only hurt_pending
        is in doubt), so Coming weeks says the same, whatever his p_play."""
        te = {**hurt(p_play=0.2, status="Doubtful")}
        te.pop("p_basis")
        c = self.cw(doubt_board(te), 12)
        self.assertTrue(c["short"], c["text"])
        self.assertTrue(c["text"].startswith("Need 1 TE"), c["text"])
        self.assertEqual([m["why"] for m in c["missing"]], ["doubtful"])
        self.assertEqual(c["doubt"], [])

    def test_a_later_week_at_0_is_out_whatever_the_reason(self):
        p = {"ros": {"p_back": {"14": 0.0}, "absence_rule": {"hurt": {"week": 12, "body": "knee", "games": [13, 14],
                                                                        "curve": [0.0, 0.0]}}}}
        self.assertEqual(C.week_absence(p, 14), "out")
        self.assertEqual(C.classify(p, 14, 12, False), ("out", None))

    def test_in_doubt_is_its_own_sentence_with_his_position(self):
        b = doubt_board(hurt())
        b["players"].append({"id": "k1", "name": "Kick Er", "pos": "K", "team": "TK", "slot": "K", "injury": {},
                             "ros": {"weekly": {str(w): 8.0 for w in range(13, 18)}, "byes": [12]}})
        b["byes"]["rows"].append({"player_id": "k1", "name": "Kick Er", "pos": "K", "team": "TK", "starter": True,
                                  "cells": [{"week": w, "opp": "GB", "bye": w == 12} for w in range(12, 18)]})
        b["lineup"].append({"slot": "K", "player_id": "k1"})
        c = self.cw(b, 12)
        self.assertEqual(c["text"], "Need 1 K: Kick Er (bye). In doubt: TE1 (TE, 46% to play Week 12)")

    def test_a_player_at_0_on_ir_is_a_need(self):
        b = doubt_board({"injury": {"status": "IR"}, "p_play": 0.0, "slot": "IR",
                         "ros": {"weekly": {str(w): 0.0 for w in range(13, 18)}, "p_back": {str(w): 0.0 for w in range(13, 18)}}})
        for w in (12, 13):
            c = self.cw(b, w)
            self.assertTrue(c["short"], (w, c["text"]))
            self.assertIn("Need 1 TE", c["text"])
            self.assertEqual(c["doubt"], [])
        self.assertIsNone(next(l for l in self.fw(b, 13)["lineup"] if l["slot"] == "TE")["id"])

    def test_ruled_out_this_week_with_no_chance_is_a_need(self):
        c = self.cw(doubt_board(hurt(p_play=0.0)), 12)
        self.assertTrue(c["short"])
        self.assertEqual([m["why"] for m in c["missing"]], ["out"])

    def test_a_later_week_at_46_percent_keeps_chance_times_value_and_starts(self):
        b = doubt_board(hurt())
        w13 = self.fw(b, 13)
        te = next(l for l in w13["lineup"] if l["slot"] == "TE")
        self.assertEqual(te["id"], "te1")
        self.assertEqual(te["proj"], 5.5)                     # 12 x 0.46 once: not 0, not 12 x 0.46 x 0.46
        self.assertIsNone(te["out"])
        self.assertEqual(te["doubt"], "Out: 46% back by Week 13")
        self.assertEqual(w13["total"], 5.5)
        # Display only (owner, 3 Dec 2026): his row's number if he plays; the lineup and total stay priced.
        self.assertEqual(te["healthy"], 12.0)
        self.assertEqual(te["chance"], 0.46)                  # the asterisk in words (owner, 4 Dec 2026)
        self.assertFalse(any(s["kind"] == "hole" for s in w13["suggestions"]))
        c = self.cw(b, 13)
        self.assertFalse(c["short"], c["text"])
        self.assertIn("In doubt: TE1 (TE, 46% back by Week 13)", c["text"])

    def test_only_a_row_in_doubt_carries_a_healthy_number(self):
        """future.healthy_number: priced week / chance of being back; nothing for a healthy row, a week
        with no chance on the card, or a week priced 0."""
        b = doubt_board(hurt(), {"ros": {"weekly": {str(w): 9.0 for w in range(13, 18)}}})
        w13 = self.fw(b, 13)
        rows = {l["id"]: l for l in w13["lineup"] + w13["bench"]}
        self.assertNotIn("healthy", rows["te2"])
        self.assertEqual(rows["te1"]["healthy"], 12.0)
        self.assertEqual(rows["te1"]["proj"], 5.5)
        self.assertEqual(w13["lineup"][0]["id"], "te2")       # chosen on the priced 5.5, not the healthy 12.0
        self.assertIsNone(F.healthy_number({"ros": {"p_back": {}}}, 13, 5.5))
        self.assertIsNone(F.healthy_number({"ros": {"p_back": {"13": 0.0}}}, 13, 5.5))
        self.assertIsNone(F.healthy_number({"ros": {"p_back": {13: 0.5}}}, 13, 0.0))
        self.assertEqual(F.healthy_number({"ros": {"p_back": {13: 0.5}}}, 13, 5.5), 11.0)

    def test_a_better_healthy_player_at_the_slot_starts_and_the_doubtful_one_sits(self):
        flat = {"ros": {"weekly": {str(w): 8.0 for w in range(13, 18)}}}
        b = doubt_board(hurt(), flat)
        w13 = self.fw(b, 13)
        self.assertEqual(next(l for l in w13["lineup"] if l["slot"] == "TE")["id"], "te2")
        sat = next(q for q in w13["bench"] if q["id"] == "te1")
        self.assertEqual(sat["proj"], 5.5)
        c = self.cw(b, 13)
        self.assertEqual(c["doubt"], [])                    # only a starter in doubt is named
        self.assertFalse(c["short"])
        # Week 14 (80% back, 9.6): he is better than the healthy 8.0 and starts again.
        self.assertEqual(next(l for l in self.fw(b, 14)["lineup"] if l["slot"] == "TE")["id"], "te1")

    def test_a_bye_stays_a_need(self):
        b = doubt_board({"ros": {"weekly": {str(w): (None if w == 14 else 10.0) for w in range(13, 18)}, "byes": [14]}},
                        bye14=True)
        c = self.cw(b, 14)
        self.assertTrue(c["short"])
        self.assertEqual(c["missing"], [{"name": "Tight TE1", "pos": "TE", "why": "bye"}])
        te = next(l for l in self.fw(b, 14)["lineup"] if l["slot"] == "TE")
        self.assertIsNone(te["id"])
