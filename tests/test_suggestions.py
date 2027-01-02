"""Offline tests for the "What I'd do" suggestions (scripts/suggestions.py). No network."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import lineup as LU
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
        "matchup": {"win_prob": 0.38, "my_mean": 122.8, "their_mean": 123.9, "opponent": "Joshank Redemption"},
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
                 "scenarios": ["Ladd McConkey instead of Ryan Flournoy (WR): +18.6"],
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


def utc(s):
    from datetime import datetime
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def timed(now="2026-11-29T12:00:00Z") -> dict:
    """board() with the week's clock: every game at 18:00 UTC except McConkey's 21:05; last kickoff 21:05."""
    b = board()
    b["generated_at"] = now
    b["clock"] = {"built": now, "game_length_h": 4.0, "kickoffs": {"CHI": "2026-11-29T18:00:00Z", "OPP": "2026-11-29T21:05:00Z"},
                  "last_kickoff": "2026-11-29T21:05:00Z"}
    return b


class Expiry(unittest.TestCase):
    """Week timing audit D4: a suggestion says when it stops being true."""

    def test_lineup_item_expires_at_the_earliest_kickoff_it_names(self):
        b = timed()
        P = {p["id"]: p for p in b["players"]}
        P["te"]["slot"], P["bn2"]["slot"] = "BN", "TE"
        ln = next(x for x in SG.suggestions(b)["week"] if x["kind"] == "lineup")
        self.assertEqual(ln["expires_utc"], "2026-11-29T18:00:00Z")
        cc = next(x for x in SG.suggestions(timed())["week"] if x["kind"] == "close_call")
        self.assertEqual(cc["expires_utc"], "2026-11-29T18:00:00Z")      # Etienne 18:00 vs McConkey 21:05

    def test_keeper_stash_never_expires_on_a_kickoff(self):
        b = timed("2026-11-29T19:00:00Z")           # the drop (Douglas) has kicked off
        P = {p["id"]: p for p in b["players"]}
        b["waivers"]["keeper_stash"] = {"season": 2027, "rows": [{
            "id": "new", "name": "Drake Maye", "suggest": True, "line": "4th-round keeper", "adds": 13.9,
            "drop": {"id": "bn2", "name": "Tyler Warren", "ros_cost": 1.0}}]}
        out = SG.suggestions(b)["waivers"]
        st = next(x for x in out if x["kind"] == "keeper_stash")
        self.assertIsNone(st["expires_utc"])
        self.assertEqual(st["players"], ["new", "bn2"])       # the page still reads these until its job

    def test_waiver_claim_expires_at_the_adds_kickoff_and_wait_items_at_the_run(self):
        b = timed()
        out = SG.suggestions(b)["waivers"]
        run = next(x for x in out if x["kind"] == "timing")
        self.assertEqual(run["expires_utc"], "2026-11-26T15:06:00Z")
        b["waivers"]["plan"] = {"steps": [{"order": 1, "add": {"id": "fa", "name": "Free Agent", "pos": "WR",
                                                                "kickoff_utc": "2026-11-29T21:05:00Z"},
                                           "drop": {"id": "bn2", "name": "Tyler Warren"}, "gain_ros": 3.0,
                                           "importance": "starter_now", "bid": 5}], "skipped": []}
        out = SG.suggestions(b)["waivers"]
        cl = next((x for x in out if x["kind"] == "claim"), None)
        if cl:
            self.assertEqual(cl["expires_utc"], cl["kickoff_utc"])

    def test_trade_deadline_expires_at_its_deadline(self):
        b = timed()
        b["trades"]["accept_by_utc"] = "2026-12-01T01:00:00Z"
        x = next(x for x in SG.suggestions(b)["trades"] if x["kind"] == "deadline")
        self.assertEqual(x["expires_utc"], "2026-12-01T01:00:00Z")

    def test_other_tabs_do_not_expire(self):
        for tab, items in SG.suggestions(timed()).items():
            for x in items:
                if x["kind"] not in ("lineup", "late_swap", "close_call", "risk", "matchup", "timing", "deadline",
                                     "claim") and not x.get("kickoff_utc"):
                    self.assertIsNone(x["expires_utc"], (tab, x["kind"]))


class MatchupState(unittest.TestCase):
    """Week timing audit D3: the matchup line follows the matchup's state."""

    def mu(self, now, wp=0.38, **kw):
        b = timed(now)
        b["matchup"]["win_prob"] = wp
        for p in b["players"]:
            if p["slot"] not in ("BN", "IR") and utc(p["kickoff_utc"]) <= utc(now) and kw.get("actual"):
                p["actual_pts"] = p["exp_pts"]
        return next(x for x in SG.suggestions(b, utc(now))["week"] if x["kind"] == "matchup")

    def week_kinds(self, now, wp=0.38, **kw):
        b = timed(now)
        b["matchup"]["win_prob"] = wp
        return [x for x in SG.suggestions(b, utc(now))["week"] if x["kind"] == "matchup"]

    def test_no_win_chance_suggestion_while_the_hero_shows_it(self):
        """18 Dec 2026: the hero's ring said 37% and "Live vs X: 36% to win" sat under it. The chance lives in
        the hero alone: projected or live, no matchup suggestion states it (and none carries a percent)."""
        for now in ("2026-11-29T12:00:00Z", "2026-11-29T19:00:00Z"):
            for wp in (0.38, 0.365, 0.7):
                self.assertEqual(self.week_kinds(now, wp), [], (now, wp))
        b = timed("2026-11-29T19:00:00Z")
        for x in SG.suggestions(b, utc("2026-11-29T19:00:00Z"))["week"]:
            self.assertNotRegex(x["text"] + x["why"], r"\d+% to win")

    def test_one_rounding_for_a_chance(self):
        import stakes
        self.assertEqual(stakes.whole_pct(0.365), 37)   # the page's Math.round, not Python's round to even
        self.assertEqual(stakes.whole_pct(0.375), 38)
        self.assertEqual(SG.pct(0.365), "37%")

    def test_expires_when_the_last_game_is_final(self):
        b = timed("2026-11-30T01:05:00Z")
        self.assertEqual(SG._iso(SG._week_over_at(b)), "2026-11-30T01:05:00Z")

    def test_live_from_the_opponents_first_kickoff(self):
        # None of mine has played at 12:00, but the opponent's starter kicked off on Thursday.
        b = timed("2026-11-29T12:00:00Z")
        b["clock"]["kickoffs"]["THU"] = "2026-11-27T01:15:00Z"
        self.assertEqual(SG.matchup_state(b, utc("2026-11-29T12:00:00Z")), "projected")
        b["matchup"]["opponent_starters"] = [{"id": "x", "pos": "QB", "team": "THU"}]
        self.assertEqual(SG.matchup_state(b, utc("2026-11-29T12:00:00Z")), "live")
        self.assertEqual(SG.matchup_state(b, utc("2026-11-27T01:00:00Z")), "projected")

    def test_decided_when_the_odds_are_past_98(self):
        """Decided at 98%+ either way once games are under way. The hero says "As good as won/lost", so no
        matchup suggestion repeats it under the hero (review L5); the state stays on the board."""
        for wp in (0.995, 0.004):
            b = timed("2026-11-29T19:00:00Z")
            b["matchup"]["win_prob"] = wp
            self.assertEqual(SG.matchup_state(b, utc("2026-11-29T19:00:00Z")), "decided")
            self.assertFalse([x for x in SG.suggestions(b, utc("2026-11-29T19:00:00Z"))["week"] if x["kind"] == "matchup"])
        # but 99% before anything has played is still a projection, and says so
        b = timed("2026-11-29T12:00:00Z")
        b["matchup"]["win_prob"] = 0.995
        self.assertEqual(SG.matchup_state(b, utc("2026-11-29T12:00:00Z")), "projected")

    def test_over_after_the_last_game(self):
        x = self.mu("2026-11-30T01:05:00Z", wp=0.45, actual=True)
        self.assertEqual(x["matchup_state"], "over")
        self.assertEqual(x["text"], "Week 12 vs Joshank Redemption is over")
        # 99.9% odds are not a result (owner, 21 Dec 2026: "must be 100% accurate"): without Sleeper's points it is
        # only "over"; with them, the result.
        x = self.mu("2026-11-30T03:00:00Z", wp=0.999, actual=True)
        self.assertEqual(x["text"], "Week 12 vs Joshank Redemption is over")
        self.assertNotRegex(x["text"] + x["why"], "Favoured|Underdog|Coin flip|projected")
        # one second before the last game is final it is still live
        self.assertEqual(self.week_kinds("2026-11-30T01:04:59Z", 0.45), [])

    def test_now_comes_from_the_argument_not_the_wall_clock(self):
        b = timed("2026-11-29T12:00:00Z")
        x = next(x for x in SG.suggestions(b, utc("2026-11-30T05:00:00Z"))["week"] if x["kind"] == "matchup")
        self.assertEqual(x["matchup_state"], "over")


class Contract(unittest.TestCase):
    def test_shape_and_limits(self):
        out = SG.suggestions(board())
        self.assertEqual(set(out), set(SG.TABS))
        for tab, items in out.items():
            self.assertLessEqual(len(items), 3, tab)
            self.assertEqual([x["priority"] for x in items], sorted(x["priority"] for x in items), tab)
            for x in items:
                self.assertLessEqual({"text", "why", "priority", "kind"}, set(x))
                self.assertLessEqual(set(x), {"text", "why", "priority", "kind", "players", "expires_utc",
                                     "matchup_state", "kickoff_utc", "after_kickoff"})
                self.assertIn("expires_utc", x)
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
        for t in ("coming", "waivers", "trades", "league", "keepers", "wrap"):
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
        # 38% to win is the hero's ring alone (18 Dec 2026: ring 37%, suggestion 36%)
        self.assertFalse([x for x in out if x["kind"] == "matchup"])
        # A coin-flip game: the hero's ring says it, no suggestion repeats it (owner, 16 Dec 2026).
        b = board()
        b["matchup"]["win_prob"] = 0.48
        flip = SG.suggestions(b)["week"]
        self.assertFalse(any(x["kind"] == "matchup" for x in flip))
        self.assertNotIn("Coin flip", " ".join(x["text"] for x in flip))
        self.assertFalse(any(x["kind"] == "lineup" for x in out))   # nothing to change in Sleeper

    def test_close_call_names_next_only_with_two_alternatives(self):
        """Owner, 4 Dec 2026: "Close call at QB: start Daniels, Williams is next -- Obviously Williams
        is next. Remove that part." One bench player who fits the slot: the line doesn't name him
        (the why does). Two or more (FLEX here: Etienne and Warren): it says who is next."""
        b = board()
        b["players"].append(pl("bn3", "Jayden Daniels", "QB", "BN", 22.8))
        cc = [x for x in SG.suggestions(b)["week"] if x["kind"] == "close_call"]
        self.assertEqual([x["text"] for x in cc], ["Close call at QB: start Williams"], texts(cc))
        self.assertIn("Daniels 22.8 projected", cc[0]["why"])
        self.assertIn("Close call at FLEX: start McConkey, Etienne is next", texts(SG.suggestions(board())["week"]))
        self.assertEqual(LU.close_call_line("K", "Bates", "Gay", 1), "Close call at K: start Bates")
        self.assertEqual(LU.close_call_line("WR", "A", "B", 2), "Close call at WR: start A, B is next")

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

    def test_kicked_off_auto_sub_not_named_in_lineup_why(self):
        """Live, 25 Dec: "Projected: Brown 13.5 with Smith as his auto-sub" after Smith had played. After
        kickoff nothing but his score mentions him: the slot's number stays, his name goes."""
        b = board()
        P = {p["id"]: p for p in b["players"]}
        P["te"]["slot"], P["bn2"]["slot"] = "BN", "TE"
        P["te"]["slot_value"] = {"pts": 9.1, "p_play": 0.8, "sub_id": "bn1", "sub_name": "Travis Etienne Jr."}
        line = next(x for x in SG.suggestions(b)["week"] if x["kind"] == "lineup")
        self.assertIn("with Etienne as his auto-sub", line["why"])           # not kicked off yet: named
        P["bn1"].update({"locked": True, "game_state": "final"})
        line = next(x for x in SG.suggestions(b)["week"] if x["kind"] == "lineup")
        self.assertNotIn("Etienne", line["why"])
        self.assertIn("Okonkwo 9.1", line["why"])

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
        self.assertIn("Starts now", out[0]["why"])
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
        # Owner, 1 Jan 2027 ("Every waiver needs a reason. If no reason, it's a "gamble""): a bench step is a claim
        # only with a reason (waivers.add_reason), which leads it; a gamble is never a claim suggestion.
        b["waivers"]["plan"]["steps"][0]["add_reason"] = {"kind": "keeper", "text": "Keeper: rd 10",
                                                          "to": "as a keeper (rd 10)"}
        out = SG.suggestions(b)["waivers"]
        self.assertEqual(out[0]["text"], "Claim Gainwell for $1 as a keeper (rd 10); drop Strange")
        self.assertEqual(out[0]["why"], "+2.9 a week rest of season, likely winning bid $3.")
        self.held(out[0])
        b["waivers"]["plan"]["steps"][0]["add_reason"] = {"kind": "gamble", "text": "Gamble", "to": ""}
        out = SG.suggestions(b)["waivers"]
        self.assertFalse([x for x in out if x.get("kind") == "claim"])

    def test_nothing_to_claim_names_the_best_row_left(self):
        b = board()
        b["waivers"]["plan"]["best_unclaimed"] = {"name": "Kenny Gainwell", "gain": 2.9, "drop": "Brenton Strange",
                                                  "value_dollars": 0.6, "short_of": "worth under $1 to your lineup"}
        out = SG.suggestions(b)["waivers"]
        self.assertEqual(out[0]["text"], "Nothing worth claiming this week")
        self.assertEqual(out[0]["why"], "Best is Gainwell, +2.9 a week over Strange, but worth under $1 to your lineup. "
                                        "K and DEF hold: Bates, Browns.")
        self.held(out[0])

    def test_no_drop_no_stream_suggestion(self):
        """A stream with nobody to drop is never suggested: a move that can't be made (fault seen on two
        boards, 1 Dec 2026: "Stream Eagles at DEF" with no drop and no bid, outside the plan)."""
        b = board()
        b["waivers"]["defense"] = {"advice": [{"kind": "stream", "player_id": "X1", "text": "Stream Some Team this week"}],
                                   "stream": [{"player_id": "X1", "name": "Some Team"}]}
        out = SG.suggestions(b)["waivers"]
        self.assertNotIn("def_stream", [x["kind"] for x in out])
        self.assertFalse(any("Stream" in t for t in texts(out)))

    def test_never_nothing_to_claim_beside_a_stream(self):
        """A stream or switch the page advises outside the plan: the "nothing" line is about RB/WR/TE
        alone and names only the position that holds (either position, either move)."""
        for key, lab, other, kind in (("defense", "DEF", "K holds: Bates", "stream"), ("kicker", "K", "DEF holds: Browns", "pivot")):
            b = board()
            # a stream comes with the drop the plan named for it (waivers.kdef_advice_from_plan)
            b["waivers"][key] = {"advice": [{"kind": kind, "player_id": "X1", "text": "Stream Some Team this week: 10.0 vs 8.5 projected",
                                             **({"drop": "Spare"} if kind == "stream" else {})}],
                                 kind: [{"player_id": "X1", "name": "Some Team"}]}
            out = SG.suggestions(b)["waivers"]
            self.assertIn(f"{lab.lower()}_{kind}", [x["kind"] for x in out])
            none = next(x for x in out if x["kind"] == "waivers_none")
            self.assertEqual(none["text"], "No QB, RB, WR or TE worth claiming")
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


class KdefHoldWords(unittest.TestCase):
    """Week 16 of 2026 (K/DEF priors on): "K and DEF and DEF hold: Little, Chiefs, Chiefs." A DEF card that
    holds for two reasons (a refused stream and a refused switch, both "Keep Chiefs: ...") names DEF and
    Chiefs once; a best row with no gain over its drop is never "+0.0 a week over"."""

    NEG_OVER = r"(?<![\w.$])([-\u2212]\d+(\.\d+)?|[+]?0(\.0+)?)\s+(\w+\s+){0,3}over\b"

    def board(self):
        b = board()
        b["waivers"]["kicker"]["advice"] = [{"kind": "hold", "text": "Keep Cam Little: no free agent is clearly better"}]
        b["waivers"]["defense"]["advice"] = [
            {"kind": "hold", "streamed": "CAR", "text": "Keep Chiefs: no stream of Panthers, worth under $1 to your lineup"},
            {"kind": "hold", "switched": "BUF", "text": "Keep Chiefs: switching to Bills isn't worth a claim. Worth under $1."}]
        b["waivers"]["plan"]["best_unclaimed"] = {"name": "Emanuel Wilson", "gain": 2.9, "drop": "Jets",
                                                  "short_of": "worth under $1 to your lineup"}
        return b

    def test_each_label_and_name_once(self):
        import re
        none = next(x for x in SG.suggestions(self.board())["waivers"] if x["kind"] == "waivers_none")
        self.assertTrue(none["why"].endswith(". K and DEF hold: Little, Chiefs."), none["why"])
        self.assertNotIn("DEF and DEF", none["why"])
        hold = none["why"].rsplit(". ", 1)[-1]
        labels = re.match(r"(.*) holds?: (.*)\.$", hold)
        for part in (labels.group(1).split(" and "), labels.group(2).split(", ")):
            self.assertEqual(len(part), len(set(part)), hold)
        Waivers.held(self, none)

    def test_one_position_reads_holds(self):
        b = self.board()
        b["waivers"]["kicker"]["advice"] = [{"kind": "stream", "player_id": "X1", "text": "Stream X", "drop": "Spare"}]
        b["waivers"]["kicker"]["stream"] = [{"player_id": "X1", "name": "X"}]
        none = next(x for x in SG.suggestions(b)["waivers"] if x["kind"] == "waivers_none")
        self.assertTrue(none["why"].endswith(". DEF holds: Chiefs."), none["why"])

    def test_no_zero_or_negative_over(self):
        import re
        for g in (0.0, -1.2, None):
            b = self.board()
            b["waivers"]["plan"]["best_unclaimed"]["gain"] = g
            none = next(x for x in SG.suggestions(b)["waivers"] if x["kind"] == "waivers_none")
            self.assertNotRegex(none["why"], self.NEG_OVER, g)
            self.assertTrue(none["why"].startswith("No free agent adds 0.5+ points a week"), none["why"])
            for x in SG.suggestions(b)["waivers"]:
                self.assertNotRegex(x["text"] + " " + (x.get("why") or ""), self.NEG_OVER)


class WaiversAfterKickoff(unittest.TestCase):
    """BACKLOG §6 P1: a waiver suggestion names its players and its deadline, so a board read after the
    add's kickoff never says "Add now" or "Stream"; a board built after it applies the rule itself."""
    KO = "2026-11-29T18:00:00Z"            # the add's kickoff (board() is built before it)

    def b(self, steps=(), kd=None, built=None):
        b = board()
        b["generated_at"] = built or "2026-11-28T10:00:00Z"
        b["waivers"]["targets"] = [{"player_id": "fa", "name": "Kenny Gainwell", "pos": "RB",
                                    "availability": {"status": "free_agent", "kickoff_utc": self.KO}}]
        b["waivers"]["plan"]["steps"] = list(steps)
        if kd:
            b["waivers"]["defense"] = kd
        return b

    def now_step(self, **kw):
        return {"order": 1, "kind": "now", "add": {"id": "fa", "name": "Kenny Gainwell", "pos": "RB"},
                "drop": {"id": "bn2", "name": "Tyler Warren"}, "bid": None, "likely": 3, "gain_week": 2.0,
                "gain_ros": 2.9, "fallback_of": None, "importance": {"class": "starter now"}, **kw}

    def stream_kd(self, ko=KO):
        return {"mine": {"id": "d"}, "advice": [{"kind": "stream", "player_id": "X1", "drop": "Tyler Warren",
                                                 "text": "Stream Some Team this week: 10.0 vs 8.9 projected"}],
                "stream": [{"player_id": "X1", "name": "Some Team",
                            "availability": {"status": "free_agent", "kickoff_utc": ko}}]}

    def test_every_waiver_move_names_its_players_and_deadline(self):
        out = SG.suggestions(self.b([self.now_step()]))["waivers"]
        add = out[0]
        self.assertEqual(add["text"], "Add Gainwell now, drop Warren")
        self.assertEqual(add["players"], ["fa", "bn2"])
        self.assertEqual(add["kickoff_utc"], self.KO)
        self.assertEqual(add["after_kickoff"]["text"], "Claim Gainwell at the next run, drop Warren")
        self.assertNotIn("this week", add["after_kickoff"]["why"].replace("next week", ""))
        self.assertNotIn("now", add["after_kickoff"]["text"])
        st = SG.suggestions(self.b(kd=self.stream_kd()))["waivers"]
        s = next(x for x in st if x["kind"] == "def_stream")
        self.assertEqual(s["players"], ["X1", "bn2", "d"])
        self.assertIn("kickoff_utc", s)
        self.assertNotIn("after_kickoff", s)                 # a stream is this week only: hidden after

    def test_a_this_week_only_move_has_no_after(self):
        for one in ({"gain_ros": None}, {"this_week_only": True}, {"gain_ros": 0.0}):
            out = SG.suggestions(self.b([self.now_step(**one)]))["waivers"]
            self.assertNotIn("after_kickoff", out[0], one)
            self.assertEqual(out[0]["kickoff_utc"], self.KO)

    def test_stream_deadline_is_my_slot_lock_when_earlier(self):
        b = self.b(kd=self.stream_kd(ko="2026-11-30T01:20:00Z"))     # his game Sunday night, my DEF's at 18:00
        s = next(x for x in SG.suggestions(b)["waivers"] if x["kind"] == "def_stream")
        self.assertEqual(s["kickoff_utc"], "2026-11-29T18:00:00Z")

    def test_built_after_kickoff(self):
        """The build applies the rule: the claim is reworded, the stream is gone (rule 8)."""
        late = "2026-11-29T19:00:00Z"
        out = SG.suggestions(self.b([self.now_step()], built=late))["waivers"]
        self.assertEqual(out[0]["text"], "Claim Gainwell at the next run, drop Warren")
        self.assertIsNone(out[0]["kickoff_utc"])
        self.assertFalse(any("now" in x["text"].split() for x in out))
        out = SG.suggestions(self.b([self.now_step(gain_ros=None)], kd=self.stream_kd(), built=late))["waivers"]
        self.assertFalse(any(x["kind"] in ("claim", "def_stream") for x in out), texts(out))

    def claim_step(self, **kw):
        return {"order": 1, "kind": "claim", "add": {"id": "fa", "name": "Kenny Gainwell", "pos": "RB"},
                "drop": {"id": "bn2", "name": "Tyler Warren"}, "bid": 1, "likely": 3, "gain_week": None,
                "gain_ros": 1.0, "fallback_of": None, "importance": {"class": "starter soon"}, **kw}

    def test_a_claim_from_next_week_has_no_deadline_and_says_so(self):
        """Owner, 7 Dec 2026 (Shaheed for McConkey on the Monday of Week 13, his game that night): a claim
        that can't land before his game this week is valued from next week (waivers ros_from_week), so his
        kickoff ends nothing (no deadline, no after-kickoff rewording) and the words say from which week."""
        out = SG.suggestions(self.b([self.claim_step(from_week=13, gain_week=0.0)]))["waivers"]
        c = out[0]
        self.assertEqual(c["text"], "Claim Gainwell for $1, drop Warren")
        self.assertIsNone(c["kickoff_utc"])
        self.assertNotIn("after_kickoff", c)
        self.assertEqual(c["why"], "Starts soon, +1.0 a week from Week 13 (the claim lands after "
                                   "his Week 12 game), likely winning bid $3.")
        # On bye this week: the reason says so.
        b = self.b([self.claim_step(from_week=13)])
        b["waivers"]["targets"][0]["bye"] = 12
        self.assertIn("from Week 13 (he is on bye in Week 12)", SG.suggestions(b)["waivers"][0]["why"])
        c = SG.suggestions(self.b([self.claim_step(from_week=13, add={"id": "CLE", "name": "Browns", "pos": "DEF"})]))
        self.assertIn("(the claim lands after their Week 12 game)", c["waivers"][0]["why"])
        # Bench depth reads the same (owner, 1 Jan 2027: no "Bench: he wouldn't start" branch; the generic words).
        c = SG.suggestions(self.b([self.claim_step(from_week=13, importance={"class": "bench"})]))["waivers"][0]
        self.assertIsNone(c["kickoff_utc"])
        self.assertIn("a week from Week 13 (the claim lands after his Week 12 game)", c["why"])
        # A claim that lands before his game this week keeps its deadline and the after-kickoff words.
        c = SG.suggestions(self.b([self.claim_step(from_week=12)]))["waivers"][0]
        self.assertEqual(c["kickoff_utc"], self.KO)
        self.assertIn("after_kickoff", c)
        self.assertNotIn("from Week", c["why"])
        self.assertIn("rest of season", c["why"])

    def test_a_free_add_from_next_week_is_a_claim_at_the_next_run(self):
        """Review, 7 Dec 2026: a free agent valued from next week (his game has kicked off) is never "Add
        now", built before or after the kickoff; on bye, "Add now" stands."""
        for built in (None, "2026-11-29T19:00:00Z"):
            c = SG.suggestions(self.b([self.now_step(from_week=13)], built=built))["waivers"][0]
            self.assertEqual(c["text"], "Claim Gainwell at the next run, drop Warren", built)
            self.assertIsNone(c["kickoff_utc"])
            self.assertNotIn("this week", c["why"])
        b = self.b([self.now_step(from_week=13)])
        b["waivers"]["targets"][0]["bye"] = 12
        c = SG.suggestions(b)["waivers"][0]
        self.assertEqual(c["text"], "Add Gainwell now, drop Warren")
        self.assertIn("(he is on bye in Week 12)", c["why"])

    def test_a_kdef_switch_from_next_week_gives_its_own_reason(self):
        """Review, 7 Dec 2026: a DEF switch's bye is read from the DEF candidates, and a switch valued
        from next week because my DEF's game has kicked off says so, not "the claim lands after"."""
        step = self.claim_step(from_week=13, add={"id": "X1", "name": "Some Team", "pos": "DEF"})
        b = self.b([step], kd={"mine": {"id": "d"}, "advice": [], "pivot": [{"player_id": "X1", "bye": 12}]})
        self.assertIn("(they are on bye in Week 12)", SG.suggestions(b)["waivers"][0]["why"])
        b = self.b([step], built="2026-11-29T19:00:00Z")      # my DEF kicked off at 18:00
        self.assertIn("(your DEF's Week 12 game has kicked off)", SG.suggestions(b)["waivers"][0]["why"])

    def test_later_moves_keep_no_deadline(self):
        """A switch or a claim for a later run is valued on later weeks: his kickoff doesn't end it."""
        kd = {"mine": {"id": "d"}, "advice": [{"kind": "pivot", "player_id": "X1", "text": "Switch to Some Team"}],
              "pivot": [{"player_id": "X1", "name": "Some Team", "availability": {"kickoff_utc": self.KO}}]}
        s = next(x for x in SG.suggestions(self.b(kd=kd))["waivers"] if x["kind"] == "def_pivot")
        self.assertIsNone(s["kickoff_utc"])
        self.assertEqual(s["players"], ["X1", "d"])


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
        sg = SG.suggestions(board())
        out = sg["league"]
        # 9% with a loss is not "must" (owner, 21 Dec 2026: "100% accurate"): a big swing.
        self.assertEqual(out[0]["text"], "Week 12 vs Joshank Redemption is a big swing")
        self.assertIn("57% with a win, 9% with a loss", out[0]["why"])
        self.assertFalse(any(x["kind"] == "keepers" for x in out))      # keepers have their own view (4 Dec 2026)
        k = next(x for x in sg["keepers"] if x["kind"] == "keepers")
        self.assertEqual(k["text"], "Keepers for 2027: Buccaneers (rd 7)")
        self.assertIn("Williams with a 6th back", k["why"])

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
        # the win chance is the hero's; the path stays on the League tab
        self.assertFalse([x for x in out["week"] if x["kind"] == "matchup"])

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
        self.assertIn("over 2021-26", out[2]["why"])       # the rule's watch list (pooled), not this season's lead
        b = board()
        for r in b["wrap"]["challengers"]["table"]:
            r["watch"] = False                              # ahead this season is not "on watch"
        self.assertFalse([x for x in SG.suggestions(b)["wrap"] if x["kind"] == "watch"])

    def test_promotion_says_the_expected_realised_gain(self):
        b = board()
        text = "TE: add split (small win path): expect +0.05% of the error a season (measured +0.33%)."
        b["wrap"]["challengers"]["promotions"] = [{"pos": "TE", "from": "split", "to": "own_split", "text": text}]
        out = SG.suggestions(b)["wrap"]
        self.assertEqual(out[0]["why"], text)
        self.assertLessEqual(len(out[0]["why"]), 140)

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
            self.assertIn("No bench player can fill his spot", bye["why"])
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
        self.assertIn("No bench player can fill his spot", bye_item(b)["why"])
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


# ---------------------------------------------------------------------------
# The cap: every line, why and flag is at most two sentences and model.SAY_MAX characters
# (model.say_cap / say_fit / _say), and what gives way is never the important part.
# ---------------------------------------------------------------------------
LONG = "Featherstonehaugh-Cholmondeley"
HURT = "Hurt in Week 12 (knee): 46% back by Week 14"


def long_names(x, key=None):
    """The same board with every player's and team's name made long, each still its own."""
    if isinstance(x, dict):
        return {k: long_names(v, k) for k, v in x.items()}
    if isinstance(x, list):
        return [long_names(v, key) for v in x]
    if isinstance(x, str) and key == "name" and " " in x and not x[:4].isdigit():
        first, *rest = x.split()
        return f"{first} {'-'.join(r.rstrip('.') for r in rest)}-{LONG}"
    if isinstance(x, str) and key in ("opponent", "opponent_name", "owner_name", "partner", "holders_text"):
        return f"{x} of the {LONG} Recovery and Redemption Centre"
    return x


def three_benched(b: dict) -> dict:
    """Two starters come in at FLEX and three sit: both FLEX starters and the TE (his slot is left empty)."""
    b["lineup"] = [{"slot": l["slot"], "player_id": {"fx1": "bn1", "fx2": "bn2", "te": None}.get(l["player_id"], l["player_id"])}
                   for l in b["lineup"]]
    return b


def path_board(b: dict) -> dict:
    b["league_odds"].update(median_game=True, path={"banked": 0, "most": 4, "likely": 3, "safe": 4, "rows": [
        {"points": k, "p": 0.2, "playoffs": v} for k, v in enumerate((0.01, 0.12, 0.57, 0.92, 1.0))]})
    b["league_odds"]["teams"][0]["last_prob"] = 0.12
    return b


class Cap(unittest.TestCase):
    def held(self, text: str, where: str = ""):
        import re
        import model
        self.assertLessEqual(len(text), model.SAY_MAX, (where, text))
        self.assertLessEqual(len(re.split(r"(?<=[.!?])\s+(?=[A-Z(])", text.strip())), 2, (where, text))
        self.assertNotRegex(text, r"(?i)[ ,;:](and|or|vs|at|for|to|the|of|with|by|over)[.]?$", where)   # never a cut list

    def test_one_cap(self):
        import future
        import model
        self.assertEqual(SG.WHY_MAX, model.SAY_MAX)
        self.assertIs(SG.say_cap, model.say_cap)                  # one helper: suggestions and future.py call model's
        self.assertIs(future.say_cap, model.say_cap)

    def test_say_cap_keeps_what_fits_and_gives_up_the_end(self):
        import model
        cap, n = model.say_cap, model.SAY_MAX
        for fits in ("Bye in Week 9", "One. Two; three.", "Out (Knee); practice: DNP. Check again on Friday",
                     "Starting Travis Etienne Jr. instead of A.J. Brown (WR) would have added 7.9 points."):
            self.assertEqual(cap(fits), fits)                     # within the cap: exactly as written
        self.assertEqual(cap("One. Two. Three."), "One. Two.")    # a third sentence goes
        a, b_, c = "A" * 60, "b" * 50, "c" * 50
        self.assertEqual(cap(f"{a}; {b_}; {c}."), f"{a}; {b_}.")                    # the last clause first
        self.assertEqual(cap(f"{a}. {b_}; {c}"), f"{a}. {b_}")                      # no full stop given, none added
        self.assertEqual(cap(f"{'A' * 120}. {b_}."), "A" * 120 + ".")               # then the sentence
        self.assertEqual(len(cap("A" * 300)), n)
        cut = cap(" ".join(["Gordon,", "Watson"] * 9 + ["and"] + ["Featherstonehaugh"] * 3))
        self.held(cut)
        self.assertTrue(cut.endswith("Watson"), cut)              # cut at a word, no "and" or comma left hanging
        # A full stop inside a name is not the end of a sentence.
        self.assertEqual(model._sentences("Start A.J. Brown Jr. over Amon-Ra St. Brown. T. Hill is next."),
                         ["Start A.J. Brown Jr. over Amon-Ra St. Brown", "T. Hill is next"])

    def test_say_fit_takes_the_fullest_wording_that_fits(self):
        import model
        long, mid, short_ = "x" * 150, "y" * 100, "z" * 20
        self.assertEqual(model.say_fit(long, mid, short_), mid)
        self.assertEqual(model.say_fit(mid, short_), mid)
        self.assertEqual(len(model.say_fit(long, "w" * 200)), model.SAY_MAX)
        self.assertEqual(model.say_fit("One. Two. Three.", "One. Two."), "One. Two.")   # two sentences at most

    def test_item_never_ends_a_line_on_a_joining_word(self):
        """Teams 5 and 6, 2 Dec 2026: "Start Downs at FLEX and Samuel at FLEX; bench Gordon, Watson and"."""
        x = SG.item("Start Downs at FLEX and Samuel at FLEX; bench Gordon, Watson and Kupp", "Why", 1, "lineup")
        self.assertEqual(x["text"], "Start Downs at FLEX and Samuel at FLEX; bench Gordon, Watson")
        self.assertEqual(SG.item("Short line", "One. Two. Three.", 1, "k")["why"], "One. Two.")
        self.held(SG.item("Line", "; ".join(["a clause of some length"] * 9), 1, "k")["why"])

    def test_lineup_line_with_three_benched_names_them_all(self):
        ln = SG.week_lineup(three_benched(board()))[0]
        self.assertEqual(ln["text"], "Start Etienne and Warren; bench Smith, McConkey and Okonkwo")   # the slots gave way
        self.assertLessEqual(len(ln["text"].split()), SG.MAX_WORDS)
        self.assertEqual(SG.lineup_line(["A at RB", "B at FLEX"], ["A", "B"], ["C", "D"]), "Start A at RB and B at FLEX; bench C and D")
        self.assertEqual(SG.lineup_line([f"{x} at FLEX" for x in "ABCDE"], list("ABCDE"), list("FGHIJ")),
                         "Start A, B and 3 more; bench F, G and 3 more")           # counted, never cut short
        self.assertEqual(SG.lineup_line([], [], list("FGHIJ")), "Bench F, G, H, I and J")
        for n_in in range(0, 7):
            for n_out in range(0, 7):
                if n_in or n_out:
                    line = SG.lineup_line([f"P{i} at FLEX" for i in range(n_in)], [f"P{i}" for i in range(n_in)],
                                          [f"Q{i}" for i in range(n_out)])
                    self.assertLessEqual(len(line.split()), SG.MAX_WORDS, line)
                    self.held(line)

    def test_lineup_why_is_two_sentences_and_never_says_where_to_set_it(self):
        b = three_benched(board())
        why = SG.week_lineup(b)[0]["why"]
        self.held(why)
        # The comparison stays whole; "check news before the lock" is what gave way (it would be 144 characters).
        self.assertEqual(why, "Projected: Etienne 9.6, Warren 7.0 vs Smith 12.1, McConkey 9.7, Okonkwo 8.8. "
                              "Etienne over Smith and Warren over Okonkwo are close.")
        self.assertNotIn("Sleeper", why)
        next(p for p in b["players"] if p["id"] == "fx1")["injury"]["status"] = "Out"
        why = SG.week_lineup(b)[0]["why"]
        self.assertEqual(why, "Projected: Etienne 9.6, Warren 7.0 vs Smith 12.1, McConkey 9.7, Okonkwo 8.8. "
                              "Smith is out; Warren over Okonkwo is close.")
        self.held(why)
        # Long names: the starters' numbers stay, the last clauses give way.
        why = SG.week_lineup(long_names(b))[0]["why"]
        self.held(why)
        self.assertTrue(why.startswith(f"Projected: Etienne-Jr-{LONG} 9.6, Warren-{LONG} 7.0"), why)

    def test_path_text_gives_the_numbers_not_the_rules(self):
        import league_sim as LS
        b = path_board(board())
        t = LS.path_text(b["league_odds"]["path"], True)
        self.assertEqual(t, "3 of the 4 win points left gets you in about 92% of the time; 2 about 57%; 4+ about 100%")
        self.assertNotIn("(", t)
        self.assertNotIn("each count one", t)
        out = SG.suggestions(b)
        self.assertEqual(next(x for x in out["league"] if x["kind"] == "path")["why"],
                         t + ". Now 30% to make it (#9); last place 12%.")

    def test_every_suggestion_on_a_long_named_board_is_capped(self):
        b = path_board(three_benched(board()))
        b["wrap"]["players"][0]["lesson"].update(
            text="Volume roughly as expected (14 targets, 0 carries) but little came of it (4.3 yards per target).",
            watch="Efficiency swings week to week; keep ranking him on volume.")
        b["trades"]["pick_hunt"] = {"rounds": []}
        kinds = set()
        for week in (12, 13):                                     # before and after the trade deadline
            for make in (lambda x: x, long_names):
                bb = make(json.loads(json.dumps(b)))
                bb["week"] = week
                bb["wrap"]["scenarios"] = [s.replace("Ladd McConkey", f"Ladd McConkey-{LONG}") if make is long_names else s
                                           for s in bb["wrap"]["scenarios"]]
                for tab, items in SG.suggestions(bb).items():
                    for x in items:
                        kinds.add(x["kind"])
                        self.held(x["text"], (tab, x["kind"]))
                        self.held(x["why"], (tab, x["kind"]))
                        self.assertLessEqual(len(x["text"].split()), SG.MAX_WORDS, x["text"])
        self.assertLessEqual({"lineup", "path", "wrap_bench", "wrap_lesson", "keeper_pick", "trade_idea"}, kinds)

    def test_the_important_part_is_not_what_gets_cut(self):
        b = long_names(path_board(board()))
        b["wrap"]["players"][0]["lesson"].update(
            text="Volume roughly as expected (14 targets, 0 carries) but little came of it (4.3 yards per target).",
            watch="Efficiency swings week to week; keep ranking him on volume.")
        out = SG.suggestions(b)
        bench = next(x for x in out["wrap"] if x["kind"] == "wrap_bench")["why"]
        self.assertIn("Ladd McConkey instead of Ryan Flournoy (WR): +18.6", bench)
        b["wrap"]["scenarios"] = ["Starting Ladd McConkey instead of Ryan Flournoy (WR) would have added 18.6 points."]
        old = next(x for x in SG.suggestions(b)["wrap"] if x["kind"] == "wrap_bench")["why"]   # a wrap cached before 3 Dec
        self.assertIn("Ladd McConkey instead of Ryan Flournoy (WR): +18.6", old)      # the swap stays; the best lineup's total went
        self.assertTrue(bench.startswith("Lost 91.5–124.4"), bench)
        lesson = next(x for x in out["wrap"] if x["kind"] == "wrap_lesson")["why"]
        self.assertTrue(lesson.endswith("; keep ranking him on volume."), lesson)   # the call stays
        self.assertIn("4.3 yards per target", lesson)
        keep = next(x for x in out["trades"] if x["kind"] == "keeper_pick")["why"]
        self.assertIn("+2.2 over the pick", keep)
        # After the deadline, with the best trade sending him away: what changes the call stays.
        late = board()
        late["trades"]["ideas"][0]["give"] = [{"kind": "player", "name": "Caleb Williams"}]
        late["week"] = 13
        keep = next(x for x in SG.suggestions(late)["trades"] if x["kind"] == "keeper_pick")["why"]
        self.assertEqual(keep, "Williams as a 6th-round keeper is +2.2 over the pick; skip it if the trade above sends Williams "
                               "away; trades reopen after the season.")
        self.held(next(x for x in SG.suggestions(long_names(late))["trades"] if x["kind"] == "keeper_pick")["why"])
        # With room, everything is said (short names, before the deadline).
        short_board = board()
        short_board["trades"]["reacquire"][0]["holders_text"] = "Team 4 holds two"
        keep = next(x for x in SG.suggestions(short_board)["trades"] if x["kind"] == "keeper_pick")["why"]
        self.assertEqual(keep, "Williams as a 6th-round keeper is +2.2 over the pick; a 6th costs about 14.8 (Team 4 holds two); "
                               "e.g. Daniels to Joshank Redemption.")

    def test_future_lineups_suggestions_are_capped(self):
        import future as F
        hole = {"slot": "TE", "id": None}
        gone = [{"id": str(i), "name": f"Player Number{i}-{LONG}", "pos": "TE", "out": o, "proj": 0.0}
                for i, o in enumerate(("suspended", "out", "IR"))]
        fa = {"name": f"Free Agent-{LONG}", "pos": "TE", "importance": {"weeks": [{"week": 14, "starts": True}]}}
        for bench in (gone[:1], gone[:2], gone):
            for targets in ([], [fa]):
                x = F.suggestions(14, [hole], bench, set(), None, targets)[0]
                self.held(x["text"], "hole")
                self.held(x["why"], "hole")
                if len(bench) < 3:                                               # three 38-letter names alone are over it
                    self.assertIn(f"Number0-{LONG}", x["why"])
                    self.assertIn("can't play", x["why"])                        # who is missing stays; the reasons went
        one = F.suggestions(14, [hole], [{"id": "0", "name": "Colston Loveland", "pos": "TE", "out": "IR", "proj": 0.0}], set(), None,
                            [{**fa, "name": "Greg Dulcich"}])[0]["why"]
        self.assertEqual(one, "Loveland (IR) can't play; Greg Dulcich would start for you that week")   # the fullest wording fits
        # The change line and its why, and a close call, with three long names a side.
        lineup = [{"slot": "FLEX", "id": f"a{i}", "name": f"Starter In{i}-Smith-Schuster", "pos": "WR", "proj": 9.0 + i, "opp": "vs DAL"}
                  for i in range(3)] + [{"slot": "TE", "id": "t", "name": f"Tight End-{LONG}", "pos": "TE", "proj": 8.0, "opp": "@ NYG"}]
        bench = [{"id": f"x{i}", "name": f"Bench Out{i}-Smith-Schuster", "pos": "WR", "proj": 5.0, "out": o}
                 for i, o in enumerate((HURT, "Out: 24% back by Week 14", None))]
        bench.append({"id": "u", "name": f"Other End-{LONG}", "pos": "TE", "proj": 7.9, "opp": "vs SEA"})
        out = F.suggestions(14, lineup, bench, {"x0", "x1", "x2", "t"}, None, [])
        self.assertEqual([x["kind"] for x in out], ["lineup", "close_call"])
        for x in out:
            self.held(x["text"], x["kind"])
            self.held(x["why"], x["kind"])
        # The action is whole: the reasons in brackets gave way, then the slots.
        self.assertEqual(out[0]["text"], "Start In0-Smith-Schuster, In1-Smith-Schuster and In2-Smith-Schuster; "
                                         "bench Out0-Smith-Schuster, Out1-Smith-Schuster and Out2-Smith-Schuster")
        many = F.suggestions(14, lineup, bench + [{**bench[2], "id": "x3", "name": f"Bench Out3-{LONG}"},
                                                  {**bench[2], "id": "x4", "name": f"Bench Out4-{LONG}"}],
                             {"x0", "x1", "x2", "x3", "x4", "t"}, None, [])[0]["text"]
        self.held(many)
        self.assertTrue(many.endswith("; bench Out0-Smith-Schuster, Out1-Smith-Schuster and 3 more"), many)   # counted, not cut

    def test_flags_are_capped_hurt_note_included(self):
        """Every flag is held to the cap, the note for a player hurt in the game just played too (no
        exemption: returns.hurt_text composes it within the cap, and a composer's extra sentence goes)."""
        import model
        role = ("Role inflated: Al Bo out, 67% back by Week 15. Target share 20% → ~11% when he returns. "
                "More words that take this flag over the cap, well over it, in a third sentence.")
        absent = "Absent: Out (hamstring), missed 1 game. 55% back by Week 14, 74% by Week 15."
        hurt = ("Hurt in Week 12 (knee), not ruled on yet: 46% to play Week 13. 50% back by Week 14. Rest-of-season value "
                "counts each week by his chance of being back.")
        players = [
            {"flags": [{"code": "bye", "text": "Bye in Week 9"}, {"code": "returns", "text": role}], "ros": {"absence_rule": {"note": role}}},
            {"flags": [{"code": "returns", "text": absent}], "ros": {"absence_rule": {"note": absent}}},
            {"flags": [{"code": "injury", "text": "Out (Knee). One. Two. Three"}, {"code": "returns", "text": hurt}],
             "ros": {"absence_rule": {"note": hurt, "hurt": {"week": 12}}}},
        ]
        model.cap_flags(players)
        said = [[f["text"] for f in p["flags"]] for p in players]
        self.assertEqual(said[0][0], "Bye in Week 9")
        self.assertEqual(said[0][1], "Role inflated: Al Bo out, 67% back by Week 15. Target share 20% → ~11% when he returns.")
        self.assertEqual(said[1][0], absent)                      # within the cap: as written
        self.assertEqual(said[2], ["Out (Knee). One", "Hurt in Week 12 (knee), not ruled on yet: 46% to play Week 13. 50% back by Week 14."])
        for texts_ in said:
            for t in texts_:
                self.held(t)


class KeeperCount(unittest.TestCase):
    def test_no_keeper_pick_suggestion_when_every_holder_needs_the_pick(self):
        """Owner, 2 Dec 2026: other teams have keepers and won't trade the pick they need."""
        b = board()
        self.assertTrue(any(x["kind"] == "keeper_pick" for x in SG.suggestions(b)["trades"]))
        b["trades"]["reacquire"][0]["available"] = False
        b["trades"]["reacquire"][0]["holders_text"] = "no team can spare one"
        out = SG.suggestions(b)
        self.assertFalse(any(x["kind"] == "keeper_pick" for x in out["trades"]))
        k = next(x for x in out["keepers"] if x["kind"] == "keepers")
        self.assertIn("no team spares a 6th for Williams", k["why"])
        self.assertNotIn("traded back", k["why"])


if __name__ == "__main__":
    unittest.main()
