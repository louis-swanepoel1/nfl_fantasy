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
        self.assertEqual(next(q for q in w13["bench"] if q["id"] == "ir")["out"], "IR")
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
        self.assertTrue(any("start Williams, Daniels is next" in c["text"] for c in calls), calls)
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


if __name__ == "__main__":
    unittest.main()
