"""K/DEF streams and switches (rule 8, CLAUDE.md "Streams"), offline on the synthetic league.

- A K/DEF whose game this week has kicked off, or whose claim can't land before it, is never a
  this-week stream; a switch to him is valued from the first week he can play for me, mine too.
- A one-week stream may only drop a bench player worth no more than the best free agent still on
  waivers at his position (the whole pool); with no pool, no stream drop; never a starter.
- My K/DEF and a free-agent K/DEF are valued by the same steps (waivers.kdef_ros_live).
"""
from __future__ import annotations

import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import fixtures  # noqa: E402
import waivers  # noqa: E402
from model import Ctx, build_board, shared  # noqa: E402

UTC = timezone.utc


def _move_game(inp, week: int, team: str, gameday: str, weekday: str, gametime: str) -> None:
    """Move a team's game in the fixture schedule (e.g. to a Thursday that's already been played)."""
    for g in inp.schedule:
        if g["season"] == str(inp.season) and g["week"] == str(week) and team in (g["away_team"], g["home_team"]):
            g.update(gameday=gameday, weekday=weekday, gametime=gametime)


class DailyClaimThisWeek(unittest.TestCase):
    """Daily waivers: the runs that help are those before his game THIS week; a team that has
    already played this week doesn't read as claimable because its next game is later."""

    games = {("AAA", 12): {"kickoff": datetime(2026, 11, 29, 18, 0, tzinfo=UTC)},     # Sunday: played
             ("BBB", 12): {"kickoff": datetime(2026, 12, 1, 1, 15, tzinfo=UTC)},      # Monday night
             ("AAA", 13): {"kickoff": datetime(2026, 12, 6, 18, 0, tzinfo=UTC)},
             ("BBB", 13): {"kickoff": datetime(2026, 12, 6, 18, 0, tzinfo=UTC)},
             ("CCC", 13): {"kickoff": datetime(2026, 12, 6, 18, 0, tzinfo=UTC)}}    # CCC on bye in Week 12
    runs = ["2026-11-30T15:06:00Z", "2026-12-02T15:06:00Z"]
    tm = {"daily": True, "runs_utc": runs, "runs_sast": ["Mon", "Wed"],
          "last_run_utc": "2026-11-29T15:06:00Z", "next_run_sast": "Mon"}
    now = datetime(2026, 11, 30, 13, 0, tzinfo=UTC)                                    # Monday, before MNF

    def ctx(self):
        return SimpleNamespace(cur=SimpleNamespace(games=self.games))

    def test_played_this_week_has_no_run_for_this_week(self):
        a = waivers.availability(self.ctx(), "AAA", "x", [], self.tm, self.now)
        self.assertEqual(a["status"], "waivers")
        self.assertEqual(a["runs_utc"], [])                        # not the runs before his Week 13 game
        self.assertIn("helps from next week", a["why"])
        self.assertIsNone(a["free_from_sast"])
        self.assertFalse(waivers.helps_this_week(self.ctx(), "AAA", 12, a, self.tm, self.now))

    def test_still_to_play_lists_the_runs_before_his_game(self):
        b = waivers.availability(self.ctx(), "BBB", "y", [], self.tm, self.now)
        self.assertEqual(b["runs_utc"], self.runs[:1])             # Monday's run is before Monday night
        self.assertTrue(waivers.helps_this_week(self.ctx(), "BBB", 12, b, self.tm, self.now))

    def test_bye_has_no_run_for_this_week(self):
        c = waivers.availability(self.ctx(), "CCC", "z", [], self.tm, self.now)
        self.assertEqual(c["runs_utc"], [])
        self.assertIn("bye", c["why"])


class StreamsLandBeforeKickoff(unittest.TestCase):
    """A K/DEF who can't play for me this week is no stream, however well his week scored."""

    def test_defense_whose_game_has_kicked_off_is_no_stream(self):
        inp = fixtures.inputs()
        wk = inp.week
        # The free-agent defense DDD played on Thursday; mine (AAA) plays Sunday.
        _move_game(inp, wk, "DDD", "2026-10-08", "Thursday", "20:15")
        b = build_board(inp)
        d = b["waivers"]["defense"]
        self.assertFalse(d["mine"]["locked"])
        ddd = [c for c in d["stream"] + d["pivot"] if c["player_id"] == "DDD"]
        self.assertTrue(ddd)
        self.assertNotIn("DDD", [c["player_id"] for c in d["stream"]])
        for c in ddd:
            self.assertIsNone(c["this_week"])
            self.assertEqual(c["ros_from_week"], wk + 1)            # a switch counts from next week
        self.assertFalse(any(a["kind"] == "stream" and a.get("player_id") == "DDD" for a in d["advice"]))
        self.assertNotIn("DDD", [s["add"]["id"] for s in b["waivers"]["plan"]["steps"] if s["drop"]["id"] != "AAA"])

    def test_switch_compares_mine_over_the_same_weeks(self):
        inp = fixtures.inputs()
        wk = inp.week
        _move_game(inp, wk, "DDD", "2026-10-08", "Thursday", "20:15")
        ctx = Ctx(inp)
        b = build_board(inp, ctx)
        d = b["waivers"]["defense"]
        c = next(c for c in d["pivot"] if c["player_id"] == "DDD")
        _, dm = shared(ctx, "kdef", lambda: None)
        mine = waivers.kdef_ros_live(ctx, "AAA", dm.ros("AAA", wk)["weekly"], wk)
        later = {w: v for w, v in mine["weekly"].items() if w >= wk + 1}
        self.assertAlmostEqual(c["my_ros"], ctx.ros(later)["value"], places=6)   # mine from Week wk+1 too

    def test_my_slot_locked_means_no_stream(self):
        """Once my starting K/DEF's game has kicked off, the slot is locked: nobody streams."""
        inp = fixtures.inputs()
        inp.now = datetime(2026, 10, 12, 4, 0, tzinfo=UTC)       # after Sunday's games, before Monday's
        b = build_board(inp)
        for key in ("kicker", "defense"):
            kd = b["waivers"][key]
            self.assertTrue(kd["mine"]["locked"], key)
            self.assertEqual(kd["stream"], [], key)
            self.assertTrue(all(c["ros_from_week"] == inp.week + 1 for c in kd["pivot"]), key)
            self.assertFalse(any(a["kind"] == "stream" for a in kd["advice"]), key)


class StreamDrops(unittest.TestCase):
    """A one-week stream drops only a bench player worth no more than the best free agent still
    on waivers at his position, measured on the whole free-agent pool."""

    market = {"uncontested": {"n": 20, "median": 1, "max": 10},
              "contested": {"n": 20, "median": 8, "p75": 11, "max": 18}}

    @staticmethod
    def cand(pid, name, wk, ros, status="waivers"):
        return {"player_id": pid, "name": name, "team": pid, "this_week": wk, "ros": ros, "playoff_avg": 7.0,
                "opp": "X", "availability": {"status": status}, "ros_from_week": 12, "my_ros": 6.4}

    def out(self, pool):
        dfn = {"mine": {"id": "KC", "name": "Chiefs", "this_week": 4.7, "ros": 6.4, "playoff_avg": 7.2},
               "stream": [self.cand("WAS", "Washington", 9.1, 6.6)], "pivot": [self.cand("WAS", "Washington", 9.1, 6.6)],
               "advice": [{"kind": "stream", "player_id": "WAS"}]}
        return {"faab_left": 48, "timing": {"next_run_sast": "Wed"}, "defense": dfn, "kicker": {}, "_fa_pool": pool}

    top = {"player_id": "50", "name": "Target", "pos": "RB", "team": "CLE", "ros": 9.0, "gain": 2.0, "this_week": 9,
           "stash": False, "availability": {"status": "waivers"}, "bid": {"suggested": 3, "likely": 2},
           "drop": {"player_id": "12", "name": "Warren", "ros": 7.0},
           "importance": {"class": "starter now", "value_dollars": 10, "pts_over_lineup": 3, "why": "x", "weeks": []}}

    def plan(self, pool, drops, rows=None):
        return waivers.build_plan(self.out(pool), drops, [self.top] if rows is None else rows, {"DEF": self.market})

    def test_single_skill_row_still_caps_the_stream_drop(self):
        """The only RB/WR/TE row is the plan's top target: the cap comes from the pool, not from it."""
        pool = [{"player_id": "50", "pos": "RB", "ros": 9.0}, {"player_id": "51", "pos": "RB", "ros": 8.0},
                {"player_id": "52", "pos": "WR", "ros": 6.0}]
        drops = [{"player_id": "12", "name": "Warren", "pos": "TE", "ros": 7.0, "starter": False},
                 {"player_id": "77", "name": "Etienne", "pos": "RB", "ros": 12.5, "starter": False}]
        p = self.plan(pool, drops)
        streamed = [s for s in p["steps"] if s["add"]["pos"] == "DEF"]
        self.assertEqual(streamed, [], [(s["add"]["name"], s["drop"]["name"]) for s in p["steps"]])
        # A bench back worth no more than the best RB left (8.0, the target excluded) may go.
        drops.append({"player_id": "78", "name": "Spare Back", "pos": "RB", "ros": 7.5, "starter": False})
        p = self.plan(pool, drops)
        self.assertEqual([s["drop"]["name"] for s in p["steps"] if s["add"]["pos"] == "DEF"], ["Spare Back"])

    def test_never_drops_a_starter(self):
        pool = [{"player_id": "60", "pos": "TE", "ros": 12.0}]
        drops = [{"player_id": "12", "name": "Warren", "pos": "TE", "ros": 7.0, "starter": False},
                 {"player_id": "30", "name": "Starting TE", "pos": "TE", "ros": 9.0, "starter": True}]
        p = self.plan(pool, drops)    # Warren goes to the target; the starter is never the stream drop
        self.assertNotIn("Starting TE", [s["drop"]["name"] for s in p["steps"]])
        self.assertEqual([s["add"]["pos"] for s in p["steps"]], ["RB"])
        # claim_plan itself refuses a starter too.
        blk = self.out(pool)["defense"]
        cp = waivers.claim_plan(blk, "DEF", self.market, 48, [drops[1]], set(), blk["stream"], "Wed")
        self.assertEqual(cp["steps"], [])

    def test_no_pool_no_stream_drop(self):
        drops = [{"player_id": "78", "name": "Spare Back", "pos": "RB", "ros": 1.0, "starter": False}]
        p = self.plan([], drops, rows=[])
        self.assertEqual(p["steps"], [])

    def test_stream_caps_use_the_whole_pool(self):
        pool = [{"player_id": "a", "pos": "RB", "ros": 9.0}, {"player_id": "b", "pos": "RB", "ros": 11.0},
                {"player_id": "c", "pos": "WR", "ros": 7.0, "stash": True}]
        caps = waivers.stream_caps(pool, {"defense": {"pivot": [{"ros": 6.6}]}}, {"b"})
        self.assertEqual(caps, {"RB": 9.0, "DEF": 6.6})            # claimed target and stash left out


class SameMethodForMineAndFreeAgents(unittest.TestCase):
    """My K/DEF and a free-agent K/DEF go through the same steps: our K/DEF model's weeks x k,
    then next week from our matrix on that week's game."""

    @staticmethod
    def fake_values(week, wk):
        out = {}
        for pid, pos in (("10", "K"), ("22", "K"), ("AAA", "DEF"), ("DDD", "DEF")):
            v = 8.0 if week == wk else 11.0
            out[pid] = {"healthy": v, "mean": v, "p_play": 1.0, "value": v, "own": v, "sleeper": v,
                        "base": 6.0, "intercept": 0.0, "design": "own model", "factors": []}
        return out

    def test_identical_inputs_identical_rest_of_season(self):
        weekly = {5: 7.0, 6: 6.5, 7: None, 8: 7.2, 15: 8.0, 16: 7.5, 17: 7.0}
        ctx = SimpleNamespace(matrix_values={"X": {"base": 6.0, "healthy": 7.5, "mean": 7.5},
                                             "Y": {"base": 6.0, "healthy": 7.5, "mean": 7.5}},
                              next_values={"X": {"healthy": 9.0}, "Y": {"healthy": 9.0}},
                              ros=Ctx.ros.__get__(object()))
        a, b = waivers.kdef_ros_live(ctx, "X", weekly, 5), waivers.kdef_ros_live(ctx, "Y", weekly, 5)
        self.assertEqual(a, b)
        self.assertEqual(a["weekly"][6], 9.0)                       # next week: our matrix on that game
        self.assertEqual(a["weekly"][5], round(7.0 * 7.5 / 6.0, 1))   # this week's k on every other week
        self.assertIsNone(a["weekly"][7])
        self.assertTrue(a["next_direct"])

    def test_free_agent_valued_like_my_rostered_kdef(self):
        inp = fixtures.inputs()
        inp.matrix = object()
        wk = inp.week
        ctx = Ctx(inp)
        with mock.patch("matrix.live", side_effect=lambda U, s, w, sp=None: (self.fake_values(w, wk), {})):
            b = build_board(inp, ctx)
        km, dm = shared(ctx, "kdef", lambda: None)
        me = {p["id"]: p for p in b["players"]}
        sps = inp.sleeper_players
        # Mine as the board publishes it (model.build_board) = the shared helper on our K/DEF model.
        mine_def = waivers.kdef_ros_live(ctx, "AAA", dm.ros("AAA", wk)["weekly"], wk)
        self.assertEqual(me["AAA"]["ros"]["value"], mine_def["value"])
        self.assertTrue(me["AAA"]["ros"].get("next_direct") and mine_def["next_direct"])
        self.assertEqual(b["waivers"]["defense"]["mine"]["ros"], mine_def["value"])
        mine_k = waivers.kdef_ros_live(ctx, "10", km.ros("10", sps["10"], "AAA", wk)["weekly"], wk)
        self.assertEqual(me["10"]["ros"]["value"], mine_k["value"])
        # The free agents get the same steps, next week from our matrix included.
        fa_def = waivers.kdef_ros_live(ctx, "DDD", dm.ros("DDD", wk)["weekly"], wk)
        self.assertEqual(fa_def["weekly"][wk + 1], 11.0)
        c = next(c for c in b["waivers"]["defense"]["pivot"] if c["player_id"] == "DDD")
        self.assertEqual(c["ros_from_week"], wk)
        self.assertEqual(c["ros"], fa_def["value"])
        fa_k = waivers.kdef_ros_live(ctx, "22", km.ros("22", sps["22"], "BBB", wk)["weekly"], wk)
        ck = next(c for c in b["waivers"]["kicker"]["pivot"] if c["player_id"] == "22")
        self.assertEqual(ck["ros"], fa_k["value"])
        self.assertEqual(fa_k["weekly"][wk + 1], 11.0)


class SwitchWaitsForMyGame(unittest.TestCase):
    """A rest-of-season switch who can't play for me this week replaces mine only from next week:
    the claim waits until mine's game this week is over, so mine's points this week aren't
    thrown away, and the plan never leaves me without a defense this week. Live case, Mon 30 Nov:
    my DEF plays Monday night; the switch played Sunday."""

    market = {"uncontested": {"n": 20, "median": 1, "max": 10},
              "contested": {"n": 20, "median": 8, "p75": 11, "max": 18}}
    runs = ["2026-11-30T15:06:00Z", "2026-12-02T15:06:00Z", "2026-12-03T15:06:00Z"]
    tm = {"daily": True, "runs_utc": runs, "runs_sast": ["Mon 17:06", "Wed 17:06", "Thu 17:06"],
          "next_run_utc": runs[0], "next_run_sast": "Mon 17:06"}

    def block(self, mine_ko="2026-12-01T01:15:00Z", this_week=None, from_week=13):
        ko = datetime.fromisoformat(mine_ko.replace("Z", "+00:00")) if mine_ko else None
        mine = {"id": "TB", "name": "Bucs", "this_week": 7.5, "ros": 6.0, "playoff_avg": 6.2, "bye": None,
                "locked": False, "game_utc": mine_ko,
                "game_over_utc": (ko + waivers.GAME_LENGTH).isoformat().replace("+00:00", "Z") if ko else None}
        ne = {"player_id": "NE", "name": "Patriots", "team": "NE", "this_week": this_week, "ros": 8.5,
              "my_ros": 6.0, "ros_from_week": from_week, "playoff_avg": 8.0, "opp": "X",
              "availability": {"status": "waivers", "runs_utc": [] if this_week is None else self.runs[:1]}}
        return {"mine": mine, "stream": [] if this_week is None else [ne], "pivot": [ne],
                "advice": [{"kind": "pivot", "player_id": "NE"}]}

    def plan(self, blk, tm=None):
        return waivers.claim_plan(blk, "DEF", self.market, 48, [], set(), blk["stream"], "Mon 17:06", faab=48,
                                  tm=self.tm if tm is None else tm)

    def test_claim_waits_for_the_first_run_after_my_game(self):
        blk = self.block()
        p = self.plan(blk)
        (st,) = p["steps"]
        self.assertEqual((st["add"]["id"], st["drop"]["id"]), ("NE", "TB"))
        self.assertEqual(st["run_utc"], self.runs[1])             # Wednesday: after Monday night, not Monday 17:06
        self.assertEqual(st["run_sast"], "Wed 17:06")
        self.assertIn("after Bucs's game", st["if"])
        self.assertEqual(st["gain_week"], 0.0)                     # never -7.5: mine still plays this week
        self.assertEqual(st["from_week"], 13)
        # Whatever happens to the claim, mine starts this week.
        outs = waivers.def_outcomes(blk, p["steps"])
        self.assertEqual({o["start_def"] for o in outs}, {"Bucs"})
        self.assertEqual({o["week_pts"] for o in outs}, {7.5})
        won = next(o for o in outs if "Patriots wins" in o["if"])
        self.assertIn("Patriots replaces Bucs from Week 13", won["roster"])

    def test_no_wait_once_my_game_is_over_or_on_bye(self):
        # Mine played Sunday: Monday's run is after his game, so claim at the next run.
        st = self.plan(self.block(mine_ko="2026-11-29T18:00:00Z"))["steps"][0]
        self.assertIsNone(st["run_utc"])
        self.assertIsNone(st["if"])
        self.assertEqual(st["gain_week"], 0.0)
        # Mine on bye (no game this week): nothing to wait for.
        st = self.plan(self.block(mine_ko=None))["steps"][0]
        self.assertIsNone(st["run_utc"])
        self.assertIsNone(st["if"])

    def test_no_run_after_my_game_listed_still_waits(self):
        tm = {**self.tm, "runs_utc": self.runs[:1], "runs_sast": ["Mon 17:06"]}
        st = self.plan(self.block(), tm=tm)["steps"][0]
        self.assertIsNone(st["run_utc"])
        self.assertIn("Claim at the first run, after Bucs's game", st["if"])
        self.assertEqual(st["gain_week"], 0.0)

    def test_switch_who_plays_this_week_claims_now(self):
        """He replaces mine this week too: no wait, and this week's gain is counted as before."""
        st = self.plan(self.block(this_week=9.0, from_week=12))["steps"][0]
        self.assertIsNone(st["run_utc"])
        self.assertIsNone(st["if"])
        self.assertEqual(st["gain_week"], 1.5)

    def test_build_board_records_my_game_end(self):
        inp = fixtures.inputs()
        wk = inp.week
        _move_game(inp, wk, "DDD", "2026-10-08", "Thursday", "20:15")
        ctx = Ctx(inp)
        b = build_board(inp, ctx)
        mine = b["waivers"]["defense"]["mine"]
        ko = ctx.cur.games[("AAA", wk)]["kickoff"]
        self.assertEqual(mine["game_over_utc"], waivers.iso(ko + waivers.GAME_LENGTH))
        # No plan step drops my DEF for a switch who can't play this week before mine's game is over.
        for s in b["waivers"]["plan"].get("steps", []):
            if s["drop"]["id"] == "AAA" and s["this_week"] is None and s.get("run_utc"):
                self.assertGreaterEqual(s["run_utc"], mine["game_over_utc"])


class LaterRunsTellTooLateFromNextWeek(unittest.TestCase):
    """At a later run, only a one-week stream is too late; a rest-of-season claim whose game this
    week has gone is repeated (now helping from next week), and a claim planned for a later run
    isn't repeated before that run."""

    runs = SwitchWaitsForMyGame.runs

    def test_later_runs(self):
        tm = {"daily": True, "runs_utc": self.runs, "runs_sast": ["Mon", "Wed", "Thu"]}
        piv = {"kind": "claim", "add": {"id": "NE", "name": "Patriots"}, "drop": {"name": "Bucs"}, "bid": 19,
               "gain_ros": 2.5, "this_week_only": False, "run_utc": self.runs[1]}
        top = {"kind": "claim", "add": {"id": "50", "name": "Target"}, "drop": {"name": "Warren"}, "bid": 3,
               "gain_ros": 2.0, "this_week_only": False}
        stream = {"kind": "claim", "add": {"id": "WAS", "name": "Washington"}, "drop": {"name": "Spare"}, "bid": 2,
                  "gain_ros": None, "this_week_only": True}
        out = {"timing": tm, "defense": {"pivot": [{"player_id": "NE", "availability": {"runs_utc": []}}],
                                         "stream": [{"player_id": "WAS", "availability": {"runs_utc": self.runs[:1]}}]}}
        rows = [{"player_id": "50", "availability": {"runs_utc": []}, "importance": {"class": "starter now"},
                 "gain": 2.0, "name": "Target", "pos": "RB", "team": "CLE", "bid": {"suggested": 3},
                 "drop": {"name": "Warren"}}]
        res = waivers.later_runs(out, [piv, top, stream], rows)
        wed, thu = res
        self.assertEqual(wed["too_late"], ["Washington"])               # a one-week stream: too late
        self.assertEqual([x["name"] for x in wed["retry"]], ["Target"])  # Patriots is first claimed at this run
        self.assertTrue(wed["retry"][0]["from_next_week"])
        self.assertEqual([x["name"] for x in thu["retry"]], ["Patriots", "Target"])
        self.assertTrue(all(x["from_next_week"] for x in thu["retry"]))
        self.assertNotIn("Patriots", thu["too_late"])


def _card(pid="p", pos="WR", pts=12.0, team="AAA", status=None, **kw):
    """A board card as model.build_board leaves it (Week 12; AAA's bye is Week 14)."""
    card = {"id": pid, "pos": pos, "team": team, "exp_pts": pts, "mean_pts": pts, "healthy_pts": pts,
            "bye": False, "on_ir": False, "injury": {"status": status},
            "ros": {"value": pts, "weekly": {w: (None if w == 14 else pts) for w in range(12, 18)}}}
    card.update(kw)
    return card


class LineupEntryLaterWeeks(unittest.TestCase):
    """waivers.lineup_entry (my lineup's later weeks, for bids): ros.weekly first, an explicit
    fallback that never turns a valued player into 0, and the one no-timeline injury rule
    (waivers.absent_share) that trades.py uses too (code review 30 Nov 2026, TK-1 / BM-3)."""

    byes = {"AAA": {14}}

    def later(self, card):
        w = waivers.lineup_entry(card, 12, self.byes)["weekly"]
        return [w[k] for k in (13, 14, 15, 16, 17)]

    def test_ros_weekly_is_the_first_choice(self):
        self.assertEqual(self.later(_card()), [12.0, None, 12.0, 12.0, 12.0])
        strs = _card(ros={"weekly": {str(w): 9.0 for w in range(12, 18)}})    # a board read back from JSON
        self.assertEqual(self.later(strs), [9.0] * 5)
        e = waivers.lineup_entry(_card(pts=12.0), 12, self.byes)
        self.assertEqual((e["id"], e["pos"], e["weekly"][12]), ("p", "WR", 12.0))

    def test_qb_on_bye_without_weekly_is_not_zero_for_the_rest_of_the_season(self):
        # No number this week (bye) and no ros.weekly: his rest-of-season value a week stands in.
        qb = _card("q", "QB", None, bye=True, ros={"value": 18.0})
        w = waivers.lineup_entry(qb, 12, {"AAA": {12}})["weekly"]
        self.assertEqual(w, {12: None, 13: 18.0, 14: 18.0, 15: 18.0, 16: 18.0, 17: 18.0})
        # With the card's ros.weekly (Ctx.ros_live gives a QB on bye his later weeks) that is used.
        qb = _card("q", "QB", None, bye=True, ros={"value": 18.0, "weekly": {12: None, 13: 17.0, 14: 19.0}})
        w = waivers.lineup_entry(qb, 12, {"AAA": {12}})["weekly"]
        self.assertEqual((w[12], w[13], w[14], w[15]), (None, 17.0, 19.0, None))

    def test_fallback_order_without_ros_weekly(self):
        self.assertEqual(self.later(_card(ros=None)), [12.0, None, 12.0, 12.0, 12.0])           # this week's mean
        self.assertEqual(self.later(_card(ros={}, mean_pts=None, healthy_pts=11.0)), [11.0, None, 11.0, 11.0, 11.0])
        self.assertEqual(self.later(_card(ros={}, mean_pts=None, healthy_pts=None, exp_pts=7.0)),
                         [7.0, None, 7.0, 7.0, 7.0])
        self.assertEqual(self.later(_card(ros={"value": 5.0}, mean_pts=None, healthy_pts=None, exp_pts=None)),
                         [5.0, None, 5.0, 5.0, 5.0])
        # Only a player we have no value for anywhere counts 0.
        self.assertEqual(self.later(_card(ros=None, mean_pts=None, healthy_pts=None, exp_pts=None)),
                         [0.0, None, 0.0, 0.0, 0.0])

    def test_my_qbs_bye_week_does_not_make_a_free_agent_qb_a_season_long_starter(self):
        import bid_value
        slots = ["QB", "RB", "WR"]
        cards = [_card("q", "QB", None, team="BBB", bye=True, ros={"value": 20.0}),
                 _card("r", "RB", 14.0, team="BBB"), _card("w", "WR", 13.0, team="BBB")]
        roster = [waivers.lineup_entry(c, 12, {"BBB": {12}}) for c in cards]
        cand = {"id": "c", "pos": "QB", "weekly": {w: 16.0 for w in range(12, 18)}}
        weeks = bid_value.lineup_impact(roster, cand, None, slots, 12, sims=50)["weeks"]
        self.assertEqual([x["week"] for x in weeks if x["starts"]], [12])     # the bye only, not Weeks 13-17
        self.assertEqual([x["week"] for x in weeks if x["fills_hole"]], [12])

    def test_one_no_timeline_rule_by_status_qbs_included(self):
        for pos in ("WR", "QB"):
            self.assertEqual(self.later(_card(pos=pos, status="IR")), [0.0, None, 0.0, 0.0, 0.0], pos)
            self.assertEqual(self.later(_card(pos=pos, status="Out")), [6.0, None, 6.0, 6.0, 6.0], pos)
            self.assertEqual(self.later(_card(pos=pos, status="Doubtful")), [6.0, None, 6.0, 6.0, 6.0], pos)
            self.assertEqual(self.later(_card(pos=pos, status="Questionable")), [12.0, None, 12.0, 12.0, 12.0], pos)
        # By status, not by slot: a healthy player parked in my IR slot keeps his later weeks, one
        # who is Out there counts half (the league allows Out on IR), as on any other roster.
        self.assertEqual(self.later(_card(on_ir=True)), [12.0, None, 12.0, 12.0, 12.0])
        self.assertEqual(self.later(_card(on_ir=True, status="Out")), [6.0, None, 6.0, 6.0, 6.0])
        self.assertEqual(waivers.lineup_entry(_card(on_ir=True), 12, self.byes)["weekly"][12], 0.0)   # can't start now
        # The fallback level gets the same rule.
        self.assertEqual(self.later(_card(ros=None, status="Out")), [6.0, None, 6.0, 6.0, 6.0])

    def test_a_return_curve_comes_first(self):
        curve = {"value": 4.0, "weekly": {12: 0.0, 13: 2.0, 14: None, 15: 6.0, 16: 9.0, 17: 10.0},
                 "p_back": {12: 0.0, 13: 0.2, 15: 0.5, 16: 0.8, 17: 0.9}}
        self.assertEqual(self.later(_card(status="IR", on_ir=True, ros=curve)), [2.0, None, 6.0, 9.0, 10.0])

    def test_the_rule_lives_in_one_place(self):
        """trades.py and lineup_entry both call waivers.absent_share: breaking it changes both."""
        import trades
        self.assertNotIn("LONG_OUT", vars(trades))
        self.assertFalse(hasattr(trades, "_p_later"))
        with mock.patch.object(waivers, "absent_share", lambda status: 0.25):
            self.assertEqual(self.later(_card(status="IR")), [3.0, None, 3.0, 3.0, 3.0])
            ctx = SimpleNamespace(ros_live=lambda pid, sp, wk: {"weekly": {12: 12.0, 13: 12.0}},
                                  live_values=lambda pid, team: (None, None, None))
            sp = {"position": "QB", "team": "AAA", "injury_status": "IR"}
            self.assertEqual(trades.ros_weekly(ctx, SimpleNamespace(week=12), "q", sp), {12: 3.0, 13: 3.0})


class DropsUseTheNoTimelineRule(unittest.TestCase):
    """waivers.as_drop, the one place a drop's value is set (code review 30 Nov 2026, TK-1
    follow-up): one of my players who is absent with no return timeline is judged as a drop by the
    rule trades and bids use (waivers.absent_share), so a target and his drop are compared like for
    like. An Out player with no curve counted in full as a drop while trades and bids halved him."""

    @classmethod
    def setUpClass(cls):
        cls.ctx = Ctx(fixtures.inputs())

    def drop(self, **kw):
        card = _card(**kw)
        return card, waivers.as_drop(self.ctx, card, 12)

    def test_out_with_no_return_timeline_counts_half_and_nothing_this_week(self):
        card, d = self.drop(status="Out", p_play=0.0)
        self.assertEqual(d["ros"]["weekly"], {12: 0.0, 13: 6.0, 14: None, 15: 6.0, 16: 6.0, 17: 6.0})
        self.assertEqual(d["ros"]["value"], self.ctx.ros(d["ros"]["weekly"])["value"])
        self.assertLess(d["ros"]["value"], 0.5 * card["ros"]["value"])        # half, and nothing this week
        self.assertEqual((d["ros"]["absent_share"], d["ros"]["before_absent"]), (0.5, 12.0))
        self.assertIn("Out with no return timeline: later weeks count half", [f["text"] for f in d["flags"]])
        # The card is not changed: lineup_entry applies the rule to it, and twice is once too many.
        self.assertEqual(card["ros"]["weekly"][13], 12.0)
        self.assertEqual(card["ros"]["value"], 12.0)
        self.assertNotIn("flags", card)
        # Doubtful: half later, this week by his chance of playing.
        self.assertEqual(self.drop(status="Doubtful", p_play=0.25)[1]["ros"]["weekly"][12], 3.0)

    def test_a_reserve_list_counts_nothing(self):
        for status in ("IR", "PUP", "NFI", "Sus"):
            _, d = self.drop(status=status, p_play=0.0)
            self.assertEqual(d["ros"]["value"], 0.0, status)
            self.assertEqual([d["ros"]["weekly"][w] for w in (13, 15, 16, 17)], [0.0] * 4, status)
            self.assertIn("later weeks count nothing", d["flags"][-1]["text"])

    def test_healthy_or_on_a_return_curve_is_the_card_itself(self):
        for kw in ({}, {"status": "Questionable"}, {"ros": None, "status": "Out"}):
            card, d = self.drop(**kw)
            self.assertIs(d, card, kw)
        curve = {"value": 4.0, "weekly": {12: 0.0, 13: 2.0, 14: None, 15: 6.0, 16: 9.0, 17: 10.0},
                 "p_back": {12: 0.0, 13: 0.2, 15: 0.5, 16: 0.8, 17: 0.9}}
        card, d = self.drop(status="IR", ros=curve)                           # returns.py comes first
        self.assertIs(d, card)

    def test_same_weeks_as_trades_and_bids(self):
        import trades
        for status, p_play in (("Out", 0.0), ("IR", 0.0), ("Doubtful", 0.0), (None, 1.0)):
            card, d = self.drop(status=status, p_play=p_play)
            bid = waivers.lineup_entry(card, 12, {"AAA": {14}})["weekly"]
            stub = SimpleNamespace(ros_live=lambda pid, sp, wk: card["ros"],
                                   live_values=lambda pid, team: ({"mean": 12.0, "healthy": 12.0, "p_play": p_play},) * 2 + (None,))
            sp = {"position": "WR", "team": "AAA", "injury_status": status}
            trade = trades.ros_weekly(stub, SimpleNamespace(week=12), "p", sp)
            self.assertEqual(d["ros"]["weekly"], trade, status)
            self.assertEqual(d["ros"]["weekly"], bid, status)

    def test_the_rule_is_absent_share(self):
        with mock.patch.object(waivers, "absent_share", lambda status: 0.25):
            self.assertEqual(self.drop(status="Out", p_play=0.0)[1]["ros"]["weekly"][13], 3.0)
        with mock.patch.object(waivers, "absent_share", lambda status: 1.0):   # the old way: in full
            card, d = self.drop(status="Out", p_play=0.0)
            self.assertIs(d, card)

    def test_build_ranks_my_out_player_on_the_halved_value(self):
        """Through waivers.build on the synthetic league: "9" (Out, no missed game to place him on
        a return curve) is on my bench."""
        inp = fixtures.inputs()
        ctx = Ctx(inp)
        b = build_board(inp, ctx)
        card = next(p for p in b["players"] if p["id"] == "9")
        self.assertEqual(card["injury"]["status"], "Out")
        self.assertNotIn("p_back", card["ros"])
        want = waivers.as_drop(ctx, card, inp.week)["ros"]["value"]
        self.assertAlmostEqual(want, 0.5 * card["ros"]["value"], delta=0.05)
        rows = {r["player_id"]: r for r in b["waivers"]["drop_candidates"]}
        self.assertEqual(rows["9"]["ros"], want)
        self.assertEqual(b["waivers"]["drop_candidates"][0]["player_id"], "9")   # ranked on it: now my first drop
        self.assertIn("no return timeline", rows["9"]["reason"])
        # A target is compared with the same number, and the gain is over it.
        t = next(t for t in b["waivers"]["targets"] if t["drop"]["player_id"] == "9")
        self.assertEqual(t["drop"]["ros"], round(want, 2))
        self.assertAlmostEqual(t["gain"], t["ros"] - want, delta=0.06)
        # The card keeps its own rest of season (the page, and lineup_entry's input).
        self.assertGreater(card["ros"]["value"], want)
        # Breaking the rule: counted in full, he is no longer my first drop.
        with mock.patch.object(waivers, "absent_share", lambda status: 1.0):
            old = build_board(fixtures.inputs())["waivers"]["drop_candidates"]
        self.assertEqual({r["player_id"]: r["ros"] for r in old}["9"], card["ros"]["value"])
        self.assertNotEqual(old[0]["player_id"], "9")

    def test_spare_kicker_is_the_absent_one(self):
        """Two kickers, the better one on a reserve list: the healthy one is kept and the absent one
        is the spare, worth nothing (he was the kept one, and the healthy kicker the drop)."""
        hurt = _card("k1", "K", 10.0, status="IR", p_play=0.0, name="Hurt Kicker")
        fit = _card("k2", "K", 8.0, team="BBB", name="Fit Kicker")
        spares = waivers.spare_kdef(self.ctx, [waivers.as_drop(self.ctx, p, 12) for p in (hurt, fit)], 12)
        self.assertEqual([(x["id"], x["spare_of"], x["ros"]["value"]) for x in spares], [("k1", "Fit Kicker", 0.0)])
        raw = waivers.spare_kdef(self.ctx, [hurt, fit], 12)                   # without the rule
        self.assertEqual([x["id"] for x in raw], ["k2"])

    def test_build_measures_the_spare_against_the_kicker_who_can_play(self):
        """Through waivers.build: I hold two kickers and the better one ("10") is on a reserve list."""
        def drops(status):
            inp = fixtures.inputs()
            inp.roster_players = list(inp.roster_players) + ["22"]
            inp.waiver["rosters"][0] = {**inp.waiver["rosters"][0], "players": list(inp.roster_players)}
            inp.sleeper_players["10"].update(injury_status=status)
            return build_board(inp)["waivers"]["drop_candidates"]
        self.assertEqual(drops(None)[0]["player_id"], "22")                   # both fit: the lesser one is the spare
        hurt = drops("IR")[0]
        self.assertEqual((hurt["player_id"], hurt["ros"]), ("10", 0.0))
        self.assertIn("spare K: Foot November is better", hurt["reason"])


class KDefByeKeepsItsScale(unittest.TestCase):
    """waivers.kdef_ros_live on a bye week: the matrix has no row this week, so k (the matrix's
    view of him over our K/DEF model) comes from next week's row. Before, the later weeks were
    scaled a week before the bye, unscaled on the bye and scaled again the week after."""

    raw = {13: 6.0, 14: None, 15: 7.0, 16: 8.0, 17: 5.0}       # our K/DEF model's weeks; bye in Week 14

    @staticmethod
    def row(mean, base):
        return {"healthy": mean, "mean": mean, "base": base}

    def ctx(self, this=None, nxt=None):
        return SimpleNamespace(matrix_values={"X": this} if this else {}, next_values={"X": nxt} if nxt else {},
                               ros=Ctx.ros.__get__(SimpleNamespace()))

    def test_same_later_weeks_the_week_before_the_bye_and_on_it(self):
        k = 1.25                                                               # the matrix rates him 25% over
        before = waivers.kdef_ros_live(self.ctx(this=self.row(7.5, 6.0)), "X", self.raw, 13)
        on_bye = waivers.kdef_ros_live(self.ctx(nxt=self.row(8.75, 7.0)),
                                       "X", {w: v for w, v in self.raw.items() if w >= 14}, 14)
        self.assertEqual(before["weekly"], {13: 7.5, 14: None, 15: 8.8, 16: 10.0, 17: 6.2})
        self.assertIsNone(on_bye["weekly"][14])
        for w in (16, 17):
            self.assertEqual(on_bye["weekly"][w], before["weekly"][w], w)
            self.assertEqual(on_bye["weekly"][w], round(self.raw[w] * k, 1), w)
        self.assertEqual(on_bye["weekly"][15], 8.8)                            # next week: the matrix on that game
        self.assertTrue(on_bye["next_direct"])
        # ...and the week after the bye (a row again this week): still the same weeks.
        after = waivers.kdef_ros_live(self.ctx(this=self.row(8.75, 7.0)),
                                      "X", {w: v for w, v in self.raw.items() if w >= 15}, 15)
        self.assertEqual([after["weekly"][w] for w in (16, 17)], [before["weekly"][w] for w in (16, 17)])

    def test_k_is_clipped_as_everywhere(self):
        on_bye = waivers.kdef_ros_live(self.ctx(nxt=self.row(21.0, 7.0)), "X", {14: None, 15: 7.0, 16: 8.0}, 14)
        self.assertEqual(on_bye["weekly"][16], 12.0)                           # matrix.scale: at most 1.5

    def test_without_next_weeks_row_the_bye_weeks_stand(self):
        on_bye = waivers.kdef_ros_live(self.ctx(), "X", {14: None, 15: 7.0, 16: 8.0}, 14)
        self.assertEqual(on_bye["weekly"], {14: None, 15: 7.0, 16: 8.0})
        self.assertFalse(on_bye["next_direct"])

    def test_a_week_with_a_game_still_scales_from_this_weeks_row(self):
        # This week's row decides when he plays this week, whatever next week's says.
        r = waivers.kdef_ros_live(self.ctx(this=self.row(6.0, 6.0), nxt=self.row(14.0, 7.0)), "X",
                                  {13: 6.0, 14: 7.0, 15: 8.0}, 13)
        self.assertEqual(r["weekly"], {13: 6.0, 14: 14.0, 15: 8.0})
        # No row this week though he plays (nothing to scale by): unscaled, as before.
        r = waivers.kdef_ros_live(self.ctx(nxt=self.row(14.0, 7.0)), "X", {13: 6.0, 14: 7.0, 15: 8.0}, 13)
        self.assertEqual(r["weekly"], {13: 6.0, 14: 14.0, 15: 8.0})

    def test_through_the_board_with_a_matrix_that_disagrees(self):
        """build_board on the synthetic league (AAA's K "10" and defense are on bye in Week 14),
        with a matrix that rates every K/DEF 1.5x our K/DEF model."""
        import model
        value = lambda v, base: {"healthy": v, "mean": v, "p_play": 1.0, "value": v, "own": v, "sleeper": None,  # noqa: E731
                                 "base": base, "neutral": None, "intercept": 0.0, "design": "own model", "factors": []}

        def build(week):
            inp = fixtures.inputs(week=week, with_waivers=False)
            inp.matrix = SimpleNamespace(id_map=dict(fixtures.GSIS), f=SimpleNamespace(cache_dir=None))
            games = {(t, int(g["week"])) for g in inp.schedule if int(g["season"]) == inp.season
                     for t in (g["home_team"], g["away_team"])}

            def live(U, season, wk, sleeper_players=None, only=None):
                out = {}
                for pid in ["10", "22"] + fixtures.TEAMS:
                    team = inp.sleeper_players[pid]["team"]
                    if (team, wk) in games:
                        out[pid] = value(9.0, 6.0)
                return out, {"rows": 1, "importance": {}, "choice": {}}
            ctx = Ctx(inp)
            with mock.patch("matrix.live", side_effect=live), mock.patch("matrix.live_pregame", return_value={}):
                b = build_board(inp, ctx)
            return ctx, {p["id"]: p for p in b["players"]}
        _, before = build(13)
        ctx, bye = build(14)
        km, dm = model.shared(ctx, "kdef", lambda: None)
        for pid, raw in (("10", km.ros("10", ctx.inp.sleeper_players["10"], "AAA", 14)), ("AAA", dm.ros("AAA", 14))):
            self.assertTrue(bye[pid]["bye"], pid)
            w = bye[pid]["ros"]["weekly"]
            for later in (16, 17):
                self.assertEqual(w[later], before[pid]["ros"]["weekly"][later], (pid, later))
                self.assertEqual(w[later], round(raw["weekly"][later] * 1.5, 1), (pid, later))
            self.assertEqual(w[15], 9.0)


if __name__ == "__main__":
    unittest.main()
