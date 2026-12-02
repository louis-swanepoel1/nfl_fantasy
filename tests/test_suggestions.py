"""Offline tests for the "What I'd do" suggestions (scripts/suggestions.py). No network."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import suggestions as SG  # noqa: E402


def pl(pid, name, pos, slot, pts, ko="2026-11-29T18:00:00Z", status=None, p_play=1.0, weekly=None, flags=None):
    return {"id": pid, "name": name, "pos": pos, "slot": slot, "exp_pts": pts, "healthy_pts": pts, "p_play": p_play,
            "kickoff_utc": ko, "injury": {"status": status}, "flags": flags or [], "on_ir": slot == "IR",
            "ros": {"weekly": weekly or {str(w): pts for w in range(12, 18)}}}


def board() -> dict:
    players = [
        pl("qb", "Caleb Williams", "QB", "QB", 22.8),
        pl("rb", "Chase Brown", "RB", "RB", 14.7),
        pl("wr1", "George Pickens", "WR", "WR", 13.5, weekly={"12": 15.1, "13": 13.2, "14": None, "15": 13.5,
                                                              "16": 14.3, "17": 15.8}),
        pl("wr2", "Rome Odunze", "WR", "WR", 12.3),
        pl("te", "Chig Okonkwo", "TE", "TE", 8.8),
        pl("fx1", "DeVonta Smith", "WR", "FLEX", 12.1),
        pl("fx2", "Ladd McConkey", "WR", "FLEX", 9.7, ko="2026-11-29T21:05:00Z"),
        pl("k", "Jake Bates", "K", "K", 8.7),
        pl("d", "Cleveland Browns", "DEF", "DEF", 8.9, weekly={"12": 8.9, "13": 4.7, "14": 6.9, "15": 6.7, "16": 8.0,
                                                               "17": 8.4}),
        pl("bn1", "Travis Etienne Jr.", "RB", "BN", 9.6, weekly={str(w): 11.9 for w in range(12, 18)}),
        pl("bn2", "Tyler Warren", "TE", "BN", 7.0),
        pl("ir", "De'Zhaun Stribling", "WR", "IR", 0.0),
    ]
    lineup = [{"slot": s, "player_id": i} for s, i in (("QB", "qb"), ("RB", "rb"), ("WR", "wr1"), ("WR", "wr2"),
                                                        ("TE", "te"), ("FLEX", "fx1"), ("FLEX", "fx2"), ("K", "k"),
                                                        ("DEF", "d"))]
    rows = [{"player_id": p["id"], "name": p["name"], "pos": p["pos"], "starter": p["slot"] not in ("BN", "IR"),
             "cells": [{"week": w, "bye": (p["id"] == "wr1" and w == 14), "opp": "X"} for w in range(12, 18)]}
            for p in players]
    return {
        "week": 12, "season": 2026, "team": {"name": "Questionable at Best", "roster_id": 11},
        "players": players, "lineup": lineup, "late_swap": [],
        "byes": {"weeks": list(range(12, 18)), "rows": rows, "clashes": []},
        "matchup": {"win_prob": 0.48, "my_mean": 122.8, "their_mean": 123.9, "opponent": "Joshank Redemption"},
        "league_odds": {"teams": [{"roster_id": 11, "me": True, "playoff_prob": 0.30, "title_prob": 0.06, "rank_now": 9,
                                   "wins": 12.7}],
                        "swing": [{"week": 12, "opponent": 2, "opponent_name": "Joshank Redemption", "win_prob": 0.45,
                                   "playoff_if_win": 0.57, "playoff_if_lose": 0.09},
                                  {"week": 13, "opponent": 8, "opponent_name": "O-Bijan Kenobi", "win_prob": 0.37,
                                   "playoff_if_win": 0.58, "playoff_if_lose": 0.14}]},
        "waivers": {"timing": {"daily": True, "next_run_sast": "Thu 26 Nov 17:06", "next_run_utc": "2026-11-26T15:06:00Z"},
                    "plan": {"steps": [], "skipped": []},
                    "kicker": {"advice": [{"kind": "hold", "text": "Keep Jake Bates: no free agent is clearly better"}]},
                    "defense": {"advice": [{"kind": "hold", "text": "Keep Cleveland Browns: no free agent is clearly better"}]}},
        "keepers": {"season": 2027, "keep": 2, "best": ["TB"],
                    "mine": [{"id": "TB", "name": "Tampa Bay Buccaneers", "cost_round": 7, "value": 1.2}]},
        "trades": {"deadline_week": 12, "deadline_utc": "2026-12-01T04:45:00+00:00",
                   "accept_by_utc": "2026-11-30T04:45:00+00:00",
                   "deadline_note": "Week 12 is the last trade week: Sleeper locks trades when Week 12's last game ends.",
                   "targets": [{"player": {"name": "Caleb Douglas", "owner_name": "Skattle Ranch"}, "offers": [
                       {"give": [{"kind": "player", "name": "Chase Brown"}, {"kind": "player", "name": "DeVonta Smith"}],
                        "get": [{"kind": "player", "name": "Caleb Douglas"}], "my_gain": 3.2, "my_ros": 2.2,
                        "my_keeper": 0.9, "their_gain": -2.7, "favours": "you"}]}],
                   "ideas": [{"give": [{"kind": "player", "name": "Jayden Daniels"}, {"kind": "player", "name": "Ladd McConkey"}],
                              "get": [{"kind": "player", "name": "Jonah Coleman"}], "my_gain": 22.0, "my_ros": 10.8,
                              "my_keeper": 11.2, "their_gain": -0.5, "favours": "you",
                              "partner": {"roster": 4, "name": "Brown's Recovery Centre"}},
                             {"give": [{"kind": "player", "name": "Jayden Daniels"}], "acquire_pick": 6,
                              "get": [{"kind": "pick", "round": 6, "name": "2027 round 6"}], "my_gain": 1.5,
                              "their_gain": 30.0, "favours": "them", "partner": {"roster": 2, "name": "Joshank Redemption"}}],
                   "reacquire": [{"round": 6, "season": 2027, "worth": True, "keep": ["qb"], "cost": 14.8, "gain": 2.2,
                                  "holders_text": "Brown's Recovery Centre holds two",
                                  "players": [{"id": "qb", "name": "Caleb Williams", "keeper_value": 2.2},
                                              {"id": "bn2", "name": "Tyler Warren", "keeper_value": -2.9}],
                                  "offers": [{"partner": "Joshank Redemption", "give": ["Jayden Daniels"], "my_gain": 1.5}]},
                                 {"round": 11, "season": 2027, "worth": False, "keep": [], "cost": 9.9, "gain": None,
                                  "players": [{"id": "k", "name": "Jake Bates", "keeper_value": -3.1}]}]},
        "wrap": {"week": 11, "lineup": {"started_points": 91.46, "best_points": 116.74, "left_on_bench": 25.3,
                                        "opponent_points": 124.4, "opponent": "Tee'z Nuts", "result": "lost"},
                 "scenarios": ["Starting Ladd McConkey instead of Ryan Flournoy (WR) would have added 18.6 points."],
                 "players": [{"name": "Ryan Flournoy", "started": True,
                              "lesson": {"miss": -9.4, "reason": "role change", "text": "Target share 3% vs 12%.",
                                         "watch": "His role shrank: check the depth chart."}},
                             {"name": "Jake Bates", "started": True,
                              "lesson": {"miss": -1.0, "reason": "close to projection", "text": "Close.", "watch": ""}}],
                 "challengers": {"promotions": [], "table": [
                     {"pos": "TE", "challenger": "own_split", "gain_pct": 1.82, "se_pct": 1.83, "z": 1.0, "watch": True,
                      "eligible": False}]}},
    }


def texts(items):
    return [x["text"] for x in items]


class Contract(unittest.TestCase):
    def test_shape_and_limits(self):
        out = SG.suggestions(board())
        self.assertEqual(set(out), set(SG.TABS))
        for tab, items in out.items():
            self.assertLessEqual(len(items), 3, tab)
            self.assertEqual([x["priority"] for x in items], sorted(x["priority"] for x in items), tab)
            for x in items:
                self.assertLessEqual({"text", "why", "priority", "kind"}, set(x))
                self.assertLessEqual(set(x), {"text", "why", "priority", "kind", "players"})
                self.assertLessEqual(len(x["text"].split()), SG.MAX_WORDS, x["text"])
                self.assertIn(x["priority"], (1, 2, 3))
                self.assertTrue(x["why"].endswith((".", "!", "?")), x["why"])
        json.dumps(out)

    def test_missing_sections_give_empty_lists(self):
        out = SG.suggestions({})
        self.assertEqual(out, {t: [] for t in SG.TABS})
        self.assertEqual(SG.suggestions(None), {t: [] for t in SG.TABS})
        b = board()
        for k in ("byes", "waivers", "trades", "keepers", "league_odds", "wrap", "matchup"):
            b.pop(k)
        out = SG.suggestions(b)
        for t in ("coming", "waivers", "trades", "league", "wrap"):
            self.assertEqual(out[t], [], t)
        self.assertTrue(out["week"])            # the lineup still has a close call

    def test_broken_section_does_not_crash(self):
        b = board()
        b["players"][0] = {"id": "qb", "exp_pts": "garbage"}
        b["waivers"]["plan"] = {"steps": [{"order": "x", "add": None}]}
        b["trades"]["targets"] = [{"offers": [{"my_gain": None}]}]
        b["wrap"]["lineup"] = {"left_on_bench": "?"}
        out = SG.suggestions(b)
        self.assertEqual(set(out), set(SG.TABS))

    def test_at_most_three(self):
        b = board()
        b["byes"]["clashes"] = [{"week": w, "players": ["A B", "C D"]} for w in (13, 14, 15, 16)]
        self.assertEqual(len(SG.suggestions(b)["coming"]), 3)


class Week(unittest.TestCase):
    def test_lineup_change_from_sleeper(self):
        b = board()
        # Sleeper has Warren at TE and Okonkwo on the bench; the board starts Okonkwo.
        P = {p["id"]: p for p in b["players"]}
        P["te"]["slot"], P["bn2"]["slot"] = "BN", "TE"
        out = SG.suggestions(b)["week"]
        self.assertEqual(out[0]["text"], "Start Okonkwo at TE; bench Warren")
        self.assertEqual(out[0]["priority"], 1)
        self.assertIn("Okonkwo 8.8 vs Warren 7.0", out[0]["why"])

    def test_lineup_line_names_slots_not_pairs(self):
        """Owner, 28 Nov: 'Start Etienne over Warren' paired a RB with a TE. One line: who starts
        where, who sits; a close swap folds into it instead of a contradicting close call."""
        b = board()
        P = {p["id"]: p for p in b["players"]}
        # Sleeper: Warren at TE, McConkey at FLEX; the board: Okonkwo at TE, Etienne at FLEX.
        P["te"]["slot"], P["bn2"]["slot"] = "BN", "TE"
        fx = next(l for l in b["lineup"] if l["player_id"] == "fx2")
        fx["player_id"] = "bn1"
        P["bn1"]["slot"], P["fx2"]["slot"] = "BN", "FLEX"
        out = SG.suggestions(b)["week"]
        ln = next(x for x in out if x["kind"] == "lineup")
        self.assertRegex(ln["text"], r"^Start \w+ at (TE|FLEX) and \w+ at (TE|FLEX); bench \w+ and \w+$")
        self.assertNotIn(" over ", ln["text"])
        self.assertIn("Etienne over McConkey is close;", ln["why"])          # paired within FLEX
        self.assertNotIn("Okonkwo over McConkey", ln["why"])               # never across positions
        self.assertFalse(any(x["kind"] == "close_call" and ("Etienne" in x["text"] or "McConkey" in x["text"])
                             for x in out))

    def test_close_call_and_matchup(self):
        out = SG.suggestions(board())["week"]
        self.assertIn("Close call at FLEX: start McConkey, Etienne is next", texts(out))
        cc = next(x for x in out if x["kind"] == "close_call")
        self.assertIn("McConkey plays later", cc["why"])
        m = next(x for x in out if x["kind"] == "matchup")
        self.assertIn("48% to win", m["text"])
        self.assertNotIn("with a win", m["why"])          # no per-week conditional odds (owner, 30 Nov)
        self.assertFalse(any(x["kind"] == "lineup" for x in out))   # nothing to change in Sleeper

    def test_late_swap_first(self):
        b = board()
        b["late_swap"] = [{"player_id": "fx2", "name": "Ladd McConkey", "in_suggested_lineup": True,
                           "kickoff_sast": "Sun 23:05", "hours_after_first_lock": 70.1, "inactives_sast": "Sun 21:35",
                           "backup": {"name": "Tyler Warren", "slot": "FLEX", "kickoff_sast": "Mon 03:15"}}]
        out = SG.suggestions(b)["week"]
        self.assertEqual(out[0]["kind"], "late_swap")
        self.assertIn("Warren is your late swap", out[0]["text"])

    def test_played_players_get_no_advice(self):
        """Williams played (Thanksgiving) but still showed "Close call at QB: Williams or Daniels" and
        "Check news on Williams before his lock" (Week 12 of 2026). Once a game kicks off, nothing names him."""
        b = board()
        daniels = pl("bn3", "Jayden Daniels", "QB", "BN", 22.0, ko="2026-11-29T21:25:00Z")
        b["players"].append(daniels)
        qb = next(p for p in b["players"] if p["id"] == "qb")
        qb.update({"injury": {"status": "Questionable"}, "p_play": 0.72, "exp_pts": 21.0, "healthy_pts": 29.0})
        before = SG.suggestions(b)["week"]
        self.assertTrue(any("Williams" in x["text"] for x in before), texts(before))   # advice while he's still to play
        cc = next(x for x in before if x["kind"] == "close_call")
        self.assertEqual(set(cc["players"]), {"qb", "bn3"})
        for state in ({"locked": True, "game_state": "final", "actual_pts": 27.3}, {"game_state": "live"},
                      {"kickoff_utc": "2026-11-26T21:30:00Z"}):
            bb = json.loads(json.dumps(b))
            bb["generated_at"] = "2026-11-27T15:48:35Z"
            next(p for p in bb["players"] if p["id"] == "qb").update(state)
            # a late swap built for him before kickoff is gone too
            bb["late_swap"] = [{"player_id": "qb", "name": "Caleb Williams", "in_suggested_lineup": True,
                                "kickoff_utc": "2026-11-26T21:30:00Z",
                                "backup": {"player_id": "bn3", "name": "Jayden Daniels", "slot": "QB"}}]
            out = SG.suggestions(bb)["week"]
            self.assertFalse([x for x in out if "Williams" in x["text"] or "Williams" in x["why"]], (state, texts(out)))

    def test_played_player_not_a_lineup_change(self):
        b = board()
        P = {p["id"]: p for p in b["players"]}
        P["te"]["slot"], P["bn2"]["slot"] = "BN", "TE"
        P["bn2"].update({"locked": True, "game_state": "final"})     # Warren played on my Sleeper lineup
        out = SG.suggestions(b)["week"]
        self.assertFalse([x for x in out if x["kind"] == "lineup" and "Warren" in x["text"]], texts(out))

    def test_late_swap_gone_once_backup_kicked_off(self):
        b = board()
        P = {p["id"]: p for p in b["players"]}
        P["bn2"].update({"locked": True, "game_state": "live"})
        b["late_swap"] = [{"player_id": "fx2", "name": "Ladd McConkey", "in_suggested_lineup": True,
                           "kickoff_sast": "Sun 23:05", "hours_after_first_lock": 70.1, "inactives_sast": "Sun 21:35",
                           "backup": {"player_id": "bn2", "name": "Tyler Warren", "slot": "FLEX", "kickoff_sast": "Mon 03:15"}}]
        self.assertFalse([x for x in SG.suggestions(b)["week"] if x["kind"] == "late_swap"])


class Byes(unittest.TestCase):
    def test_single_bye_covered_and_playoffs(self):
        out = SG.suggestions(board())["coming"]
        bye = next(x for x in out if x["kind"] == "bye")
        self.assertEqual(bye["text"], "Week 14: cover Pickens' bye")
        self.assertIn("Etienne projects 11.9", bye["why"])
        po = [x for x in out if x["kind"] == "playoffs"]
        self.assertTrue(any("Browns" in x["text"] and "+" in x["text"] for x in po))

    def test_clash_comes_first(self):
        b = board()
        b["byes"]["clashes"] = [{"week": 14, "players": ["George Pickens", "Ryan Flournoy"],
                                 "text": "Week 14: George Pickens, Ryan Flournoy share a bye"}]
        out = SG.suggestions(b)["coming"]
        self.assertEqual(out[0]["text"], "Plan Week 14: Pickens and Flournoy share a bye")
        self.assertEqual(out[0]["priority"], 1)
        self.assertFalse(any(x["kind"] == "bye" and "14" in x["text"] for x in out))


class Waivers(unittest.TestCase):
    def test_nothing_to_claim_and_timing(self):
        out = SG.suggestions(board())["waivers"]
        self.assertEqual(texts(out), ["Nothing worth claiming this week", "Next waiver run: Thu 26 Nov 17:06 SAST"])
        self.assertIn("free add after that day's run", out[1]["why"])
        self.assertIn("Bates", out[0]["why"])

    def test_claim_plan_first(self):
        b = board()
        b["waivers"]["plan"]["steps"] = [
            {"order": 1, "kind": "claim", "add": {"id": "TB", "name": "Tampa Bay Buccaneers"},
             "drop": {"name": "Cleveland Browns"}, "bid": 16, "likely": 6, "gain_week": 3.1, "gain_ros": 1.3,
             "fallback_of": None, "importance": {"class": "starter now"}},
            {"order": 2, "kind": "claim", "add": {"name": "Washington Commanders"}, "drop": {"name": "Cleveland Browns"},
             "bid": 2, "fallback_of": 1}]
        b["waivers"]["defense"]["advice"] = [{"kind": "pivot", "player_id": "TB", "text": "Switch to Tampa Bay"}]
        out = SG.suggestions(b)["waivers"]
        self.assertEqual(out[0]["text"], "Claim Buccaneers for $16, drop Browns")
        self.assertIn("Starter now", out[0]["why"])
        self.assertIn("likely winning bid $6", out[0]["why"])
        self.assertFalse(any("Commanders" in t for t in texts(out)))    # a fallback isn't a separate move
        self.assertFalse(any(x["kind"].startswith("def_") for x in out))  # the plan already has the switch


    def held(self, x):
        """The page cap for a suggestion's why: 140 characters, 2 sentences."""
        self.assertLessEqual(len(x["why"]), 140, x["why"])
        self.assertLessEqual(x["why"].count(". ") + 1, 2, x["why"])

    def test_a_bench_depth_claim_says_so(self):
        b = board()
        b["waivers"]["plan"]["steps"] = [
            {"order": 1, "kind": "claim", "add": {"id": "g", "name": "Kenny Gainwell"}, "drop": {"name": "Brenton Strange"},
             "bid": 1, "likely": 3, "gain_week": None, "gain_ros": 2.9, "fallback_of": None,
             "importance": {"class": "bench", "value_dollars": 2.1}}]
        out = SG.suggestions(b)["waivers"]
        self.assertEqual(out[0]["text"], "Claim Gainwell for $1, drop Strange")
        self.assertEqual(out[0]["why"], "Bench depth: he wouldn't start, so $1 at most. +2.9 a week over Strange rest of season.")
        self.held(out[0])
        b["waivers"]["plan"]["steps"][0].update(kind="now", bid=None)         # a free agent: no bid to explain
        out = SG.suggestions(b)["waivers"]
        self.assertEqual((out[0]["text"], out[0]["why"]), ("Add Gainwell now, drop Strange",
                         "Bench depth: he wouldn't start. +2.9 a week over Strange rest of season."))

    def test_nothing_to_claim_names_the_best_row_left(self):
        b = board()
        b["waivers"]["plan"]["best_unclaimed"] = {"name": "Kenny Gainwell", "gain": 2.9, "drop": "Brenton Strange",
                                                  "value_dollars": 0.6, "short_of": "worth under $1 to your lineup"}
        out = SG.suggestions(b)["waivers"]
        self.assertEqual(out[0]["text"], "Nothing worth claiming this week")
        self.assertEqual(out[0]["why"], "Best is Gainwell, +2.9 a week over Strange, but worth under $1 to your lineup. "
                                        "K and DEF hold: Bates, Browns.")
        self.held(out[0])

    def test_never_nothing_to_claim_beside_a_stream(self):
        """A stream or switch the page advises outside the plan: the "nothing" line is about RB/WR/TE
        alone and names only the position that holds (either position, either move)."""
        for key, lab, other, kind in (("defense", "DEF", "K holds: Bates", "stream"), ("kicker", "K", "DEF holds: Browns", "pivot")):
            b = board()
            b["waivers"][key] = {"advice": [{"kind": kind, "player_id": "X1", "text": "Stream Some Team this week: 10.0 vs 8.5 projected"}],
                                 kind: [{"player_id": "X1", "name": "Some Team"}]}
            out = SG.suggestions(b)["waivers"]
            self.assertIn(f"{lab.lower()}_{kind}", [x["kind"] for x in out])
            none = next(x for x in out if x["kind"] == "waivers_none")
            self.assertEqual(none["text"], "No RB, WR or TE worth claiming")
            self.assertTrue(none["why"].endswith(other + "."), none["why"])
            self.assertFalse(any("Nothing worth claiming" in t for t in texts(out)))
            self.assertNotIn("K and DEF hold", none["why"])
            self.held(none)

    def test_a_move_the_plan_turned_down_is_not_suggested(self):
        for field, val in (("refused", ["X1"]), ("not_needed", [{"add": {"id": "X1", "name": "Some Team"}, "fallback_of": None}])):
            b = board()
            b["waivers"]["kicker"] = {"advice": [{"kind": "pivot", "player_id": "X1", "text": "Switch to Some Kicker"}],
                                      "pivot": [{"player_id": "X1", "name": "Some Kicker"}]}
            self.assertIn("k_pivot", [x["kind"] for x in SG.suggestions(b)["waivers"]])
            b["waivers"]["plan"][field] = val
            out = SG.suggestions(b)["waivers"]
            self.assertNotIn("k_pivot", [x["kind"] for x in out], field)
            if field == "refused":      # and then nothing is advised, so the plain line is back
                self.assertEqual(out[0]["text"], "Nothing worth claiming this week")


class Trades(unittest.TestCase):
    def test_deadline_best_trade_and_keeper_pick(self):
        out = SG.suggestions(board())["trades"]
        self.assertEqual(out[0]["text"], "Get trades accepted by Mon 30 Nov 06:45 SAST")
        self.assertIn("Tue 01 Dec 06:45", out[0]["why"])
        kinds = [x["kind"] for x in out]
        self.assertIn("keeper_pick", kinds)
        self.assertIn("trade_idea", kinds)        # the +22 idea beats the +3.2 target offer
        self.assertNotIn("target_offer", kinds)
        kp = next(x for x in out if x["kind"] == "keeper_pick")
        self.assertEqual(kp["text"], "Trade for a 2027 6th to keep Williams")
        self.assertIn("+2.2 over the pick", kp["why"])
        self.assertIn("a 6th costs about 14.8", kp["why"])      # who holds it gives way to the cap here (Cap, below)
        self.assertIn("Daniels to Joshank Redemption", kp["why"])
        idea = next(x for x in out if x["kind"] == "trade_idea")
        self.assertEqual(idea["text"], "Offer Daniels + McConkey for Coleman")
        self.assertIn("With Brown's Recovery Centre: +22.0 for you", idea["why"])
        self.assertIn("+22.0 for you", idea["why"])

    def test_keeper_pick_yields_to_a_trade_that_sends_him_away(self):
        b = board()
        b["trades"]["ideas"][0]["give"] = [{"kind": "player", "name": "Caleb Williams"}]
        kp = next(x for x in SG.suggestions(b)["trades"] if x["kind"] == "keeper_pick")
        self.assertEqual(kp["priority"], 2)
        self.assertIn("sends Williams away", kp["why"])

    def test_keeper_pick_only_when_worth_it(self):
        b = board()
        b["trades"]["reacquire"][0]["worth"] = False
        self.assertFalse(any(x["kind"] == "keeper_pick" for x in SG.suggestions(b)["trades"]))

    def test_after_the_deadline(self):
        b = board()
        b["week"] = 13
        out = SG.suggestions(b)["trades"]
        self.assertFalse(any(x["kind"] == "deadline" for x in out))
        kp = next(x for x in out if x["kind"] == "keeper_pick")
        self.assertIn("trades reopen after the season", kp["why"])

    def test_keepers_block_fallback(self):
        b = board()
        b["keepers"]["reacquire"] = b["trades"].pop("reacquire")
        self.assertTrue(any(x["kind"] == "keeper_pick" for x in SG.suggestions(b)["trades"]))


class League(unittest.TestCase):
    def test_swing_and_keepers(self):
        out = SG.suggestions(board())["league"]
        self.assertEqual(out[0]["text"], "Week 12 vs Joshank Redemption is a must-win")
        self.assertIn("57% with a win, 9% with a loss", out[0]["why"])
        k = next(x for x in out if x["kind"] == "keepers")
        self.assertEqual(k["text"], "Keepers for 2027: Buccaneers (rd 7)")
        self.assertIn("with a 6th traded back, Williams too", k["why"])

    def test_decided_week_is_not_a_must_win(self):
        """Owner, 28 Nov: This week said 100% to win while League said 'must-win, 46% to win'.
        The current week uses the live matchup odds, and a decided week says so (won or lost)."""
        for wp, word in ((0.999, "as good as won"), (0.01, "as good as lost")):
            b = board()
            b["matchup"]["win_prob"] = wp
            out = SG.suggestions(b)["league"]
            self.assertEqual(out[0]["text"], f"Week 12 vs Joshank Redemption: {word}")
            self.assertNotIn("must-win", " ".join(x["text"] for x in out))

    def test_path_replaces_must_win(self):
        """Owner, 30 Nov: "how can every week be a must win… rather something like, 3 win points over the
        next 6 likely goes to playoffs". With the simulation's path, the League line says how many."""
        b = board()
        b["league_odds"]["median_game"] = True
        b["league_odds"]["path"] = {"most": 6, "likely": 3, "safe": 4, "rows": [
            {"points": 0, "p": 0.05, "playoffs": 0.0, "last": 0.4}, {"points": 1, "p": 0.15, "playoffs": 0.05, "last": 0.2},
            {"points": 2, "p": 0.3, "playoffs": 0.35, "last": 0.05}, {"points": 3, "p": 0.3, "playoffs": 0.8, "last": 0.0},
            {"points": 4, "p": 0.15, "playoffs": 0.97, "last": 0.0}, {"points": 5, "p": 0.04, "playoffs": 1.0, "last": 0.0},
            {"points": 6, "p": 0.01, "playoffs": 1.0, "last": 0.0}]}
        out = SG.suggestions(b)
        lg = out["league"][0]
        self.assertEqual(lg["text"], "Playoffs: aim for 3 of your 6 win points left")
        self.assertIn("3 of the 6 win points", lg["why"])
        self.assertIn("about 80% of the time; 2 about 35%; 4+ about 97%", lg["why"])
        self.assertNotIn("must-win", " ".join(x["text"] for t in out.values() for x in t))
        m = next(x for x in out["week"] if x["kind"] == "matchup")
        self.assertIn("3 of the 6 win points", m["why"])

    def test_no_swing(self):
        b = board()
        b["league_odds"].pop("swing")
        out = SG.suggestions(b)["league"]
        self.assertEqual(out[0]["kind"], "odds")
        self.assertIn("30%", out[0]["text"])


class Wrap(unittest.TestCase):
    def test_bench_lesson_and_watch(self):
        out = SG.suggestions(board())["wrap"]
        self.assertEqual(texts(out)[:2], ["Week 11: 25.3 points left on your bench",
                                          "Lesson: Flournoy missed by 9.4 (role change)"])
        self.assertIn("Lost 91.5–124.4 vs Tee'z Nuts", out[0]["why"])
        self.assertIn("his role shrank", out[1]["why"])
        self.assertEqual(out[2]["text"], "On watch: own_split at TE")

    def test_promotion_comes_first(self):
        b = board()
        b["wrap"]["challengers"]["promotions"] = [{"pos": "TE", "from": "split", "to": "own_split"}]
        out = SG.suggestions(b)["wrap"]
        self.assertEqual(out[0]["text"], "Promote own_split at TE")
        self.assertEqual(out[0]["priority"], 1)


class Live(unittest.TestCase):
    def test_live_board_if_built(self):
        live = ROOT / "data" / "board.json"
        if not live.exists():
            self.skipTest("no data/board.json built")
        out = SG.suggestions(json.loads(live.read_text()))
        for items in out.values():
            self.assertLessEqual(len(items), 3)
            for x in items:
                self.assertLessEqual(len(x["text"].split()), SG.MAX_WORDS)


# ---- Week keys and slot eligibility (30 Nov 2026 review, DEC-4) ----------------------------------
# suggestions() runs on the in-memory board, whose ros.weekly has int week keys; the JSON board has
# str keys. byes_single read str(w) only, so it always said "look on waivers"; and it let a QB cover
# a WR through a SUPER_FLEX slot this league doesn't have.
def in_memory(b):
    """The board as model.build_board hands it over: int week keys in ros.weekly."""
    for p in b["players"]:
        p["ros"]["weekly"] = {int(w): v for w, v in p["ros"]["weekly"].items()}
    return b


def as_json(x):
    return json.loads(json.dumps(x))


def bye_item(b):
    return next(x for x in SG.suggestions(b)["coming"] if x["kind"] == "bye")


class WeekKeys(unittest.TestCase):
    def test_same_suggestions_on_int_keys_and_json(self):
        mem = in_memory(board())
        self.assertEqual({type(k) for p in mem["players"] for k in p["ros"]["weekly"]}, {int})
        a, b, c = SG.suggestions(mem), SG.suggestions(as_json(mem)), SG.suggestions(board())
        self.assertEqual(as_json(a), as_json(b))
        self.assertEqual(as_json(a), as_json(c))

    def test_bye_cover_found_on_the_in_memory_board(self):
        bye = bye_item(in_memory(board()))
        self.assertIn("Etienne projects 11.9", bye["why"])
        self.assertEqual(bye["priority"], 2)
        po = [x for x in SG.suggestions(in_memory(board()))["coming"] if x["kind"] == "playoffs"]
        self.assertTrue(any("Browns" in x["text"] and "+" in x["text"] for x in po))

    def test_built_board_round_trip(self):
        """model.build_board's own in-memory board against its JSON round trip."""
        import fixtures
        from model import build_board
        b = build_board(fixtures.inputs())
        self.assertTrue(any(isinstance(k, int) for p in b["players"] for k in ((p.get("ros") or {}).get("weekly") or {})))
        out = SG.suggestions(b)
        self.assertEqual(as_json(out), as_json(SG.suggestions(as_json(b))))
        self.assertEqual(as_json(out), as_json(b["suggestions"]))        # what the build published
        # A lone bye inside three weeks: the cover is the same on both boards, and it has a number.
        b["week"], b["byes"]["clashes"] = 12, []
        row = next(r for r in b["byes"]["rows"] if r["starter"] and r["pos"] in ("RB", "WR", "TE")
                   and any(c["bye"] for c in r["cells"]))
        for r in b["byes"]["rows"]:
            if r is not row:
                r["cells"] = [{**c, "bye": False} for c in r["cells"]]
        one, two = SG.byes_single(b), SG.byes_single(as_json(b))
        self.assertEqual(as_json(one), two)
        self.assertEqual(len(one), 1)


class ByeCoverEligibility(unittest.TestCase):
    """A bench player covers a bye only through a slot he can really play in this league."""

    def bench(self, b, *players):
        b["players"] = [p for p in b["players"] if p["slot"] != "BN"] + list(players)
        b["byes"]["rows"] = [r for r in b["byes"]["rows"] if r["player_id"] in {p["id"] for p in b["players"]}]
        return b

    def test_qb_never_covers_a_wr_without_superflex(self):
        for make in (board, lambda: in_memory(board())):
            b = self.bench(make(), pl("qb2", "Jayden Daniels", "QB", "BN", 17.6))
            bye = bye_item(b)
            self.assertNotIn("Daniels", bye["why"])
            self.assertIn("No bench player can fill his slot", bye["why"])
            self.assertEqual(bye["priority"], 1)

    def test_qb_covers_when_the_league_has_superflex(self):
        b = self.bench(board(), pl("qb2", "Jayden Daniels", "QB", "BN", 17.6))
        next(l for l in b["lineup"] if l["player_id"] == "fx1")["slot"] = "SUPER_FLEX"   # Smith (WR) can move to WR
        self.assertIn("Daniels projects 17.6", bye_item(b)["why"])

    def test_flex_reshuffle_counts_only_when_it_is_legal(self):
        # Both flexes hold WRs: a bench TE covers (a flex WR moves to the WR slot, the TE takes the flex).
        b = self.bench(board(), pl("bn2", "Tyler Warren", "TE", "BN", 7.0))
        self.assertIn("Warren projects 7.0", bye_item(b)["why"])
        # Both flexes hold RBs: nobody can move to the WR slot, so the TE doesn't cover it.
        b = self.bench(board(), pl("bn2", "Tyler Warren", "TE", "BN", 7.0))
        for p in b["players"]:
            if p["id"] in ("fx1", "fx2"):
                p["pos"] = "RB"
        self.assertIn("No bench player can fill his slot", bye_item(b)["why"])
        # A bench WR always does, and the best eligible cover is the one named.
        b["players"].append(pl("bn3", "Jalen Coker", "WR", "BN", 6.0))
        self.assertIn("Coker projects 6.0", bye_item(b)["why"])

    def test_slots_filled(self):
        slots = ["QB", "RB", "WR", "WR", "TE", "FLEX", "FLEX", "K", "DEF"]
        self.assertEqual(SG.slots_filled(slots, ["QB", "RB", "WR", "WR", "TE", "RB", "WR", "K", "DEF"]), 9)
        self.assertEqual(SG.slots_filled(slots, ["QB", "QB"]), 1)                    # no second QB slot
        self.assertEqual(SG.slots_filled(slots + ["SUPER_FLEX"], ["QB", "QB"]), 2)
        self.assertEqual(SG.slots_filled(["WR", "FLEX"], ["WR", "TE"]), 2)
        self.assertEqual(SG.slots_filled(["WR", "FLEX"], ["RB", "TE"]), 1)
        self.assertEqual(SG.slots_filled(["WRRB_FLEX", "REC_FLEX"], ["WR", "RB"]), 2)   # WR must take REC_FLEX
        self.assertEqual(SG.league_slots({"league": {"roster_positions": ["QB", "FLEX", "BN", "IR"]}}), ["QB", "FLEX"])

    def test_lineup_line_pairs_only_through_a_real_slot(self):
        """'Close: X over Y' pairs a starter coming in with the player he replaces. A QB and a WR share
        only SUPER_FLEX, so they pair only in a league that has one."""
        def make(slot):
            b = board()
            next(p for p in b["players"] if p["id"] == "qb")["slot"] = "BN"           # Sleeper has him benched
            b["players"].append(pl("wr9", "Puka Nacua", "WR", slot, 21.0))            # set in Sleeper, not in our lineup
            return b
        why = next(x for x in SG.suggestions(make("WR"))["week"] if x["kind"] == "lineup")["why"]
        self.assertNotIn("close", why)
        b = make("SUPER_FLEX")
        b["lineup"].append({"slot": "SUPER_FLEX", "player_id": None})
        why = next(x for x in SG.suggestions(b)["week"] if x["kind"] == "lineup")["why"]
        self.assertIn("Williams over Nacua is close", why)


if __name__ == "__main__":
    unittest.main()
