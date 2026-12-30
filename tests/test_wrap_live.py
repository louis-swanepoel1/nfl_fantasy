"""Offline tests for the Wrap during the week under way (scripts/wrap_live.py, build_board.wrap_week).
No network.    python -m unittest tests.test_wrap_live -v
"""
import json
import sys
import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import build_board as BB  # noqa: E402
import suggestions as SG  # noqa: E402
import wrap_live as WL  # noqa: E402
from sources import ET  # noqa: E402

UTC = timezone.utc
SLOTS = ["QB", "RB", "WR", "WR", "TE", "FLEX", "FLEX", "K", "DEF"]
SCORING = {"rec": 1.0, "rec_yd": 0.1, "rec_td": 6.0, "rush_yd": 0.1, "rush_td": 6.0, "pass_yd": 0.04,
           "pass_td": 4.0, "pass_int": -2.0}
EARLY = datetime(2026, 12, 6, 18, 0, tzinfo=UTC)       # Sun 13:00 ET
LATE = datetime(2026, 12, 6, 21, 25, tzinfo=UTC)       # Sun 16:25 ET
LATE2 = datetime(2026, 12, 6, 21, 5, tzinfo=UTC)       # Sun 16:05 ET: same window
MNF = datetime(2026, 12, 8, 1, 15, tzinfo=UTC)         # Mon 20:15 ET
NOW = datetime(2026, 12, 7, 2, 0, tzinfo=UTC)          # Sunday's games final, Monday to come
KO = {"AAA": EARLY, "BBB": EARLY, "CCC": LATE, "DDD": LATE2, "EEE": MNF, "FFF": MNF}
RNG = {"p10": 4.0, "p25": 8.0, "p50": 12.0, "p75": 16.0, "p90": 22.0}


def sched_game(week, ko: datetime):
    et = ko.astimezone(ET)
    return {"season": "2026", "week": str(week), "gameday": et.strftime("%Y-%m-%d"), "gametime": et.strftime("%H:%M")}


def row(pid, name, pos, team, pre=12.0, **kw):
    r = {"id": pid, "name": name, "pos": pos, "team": team, "range": dict(RNG), "exp_pts": pre, "healthy_pts": pre,
         "mean_pts": pre, "p_play": 1.0, "injury": {"status": None}, "suggested_pre": "start", "vol": None}
    r.update(kw)
    return r


def wr_line(tgt, rec, yds, td=0, snp=60, tm=64):
    return {"gp": 1, "off_snp": snp, "tm_off_snp": tm, "rec_tgt": tgt, "rec": rec, "rec_yd": yds, "rec_td": td}


PRIOR_WR = [wr_line(6, 4, 50) for _ in range(4)]       # 6 targets, 4 catches, 50 yards a game


class Switch(unittest.TestCase):
    """From the new week's first kickoff the Wrap's week is that week (owner, 7 Dec 2026)."""
    SCHED = [sched_game(12, datetime(2026, 11, 27, 1, 15, tzinfo=UTC)), sched_game(12, datetime(2026, 12, 1, 1, 15, tzinfo=UTC)),
             sched_game(13, datetime(2026, 12, 4, 1, 15, tzinfo=UTC)), sched_game(13, EARLY), sched_game(13, MNF)]

    def test_before_first_kickoff_last_finished_week(self):
        self.assertEqual(BB.wrap_week(self.SCHED, datetime(2026, 12, 4, 1, 0, tzinfo=UTC)), (12, False))

    def test_at_first_kickoff_this_week(self):
        self.assertEqual(BB.wrap_week(self.SCHED, datetime(2026, 12, 4, 1, 15, tzinfo=UTC)), (13, True))
        self.assertEqual(BB.wrap_week(self.SCHED, NOW), (13, True))

    def test_finished_week_after_its_last_game(self):
        self.assertEqual(BB.wrap_week(self.SCHED, MNF + timedelta(hours=4, minutes=1)), (13, False))

    def test_compose_keeps_the_finished_week_as_prev(self):
        fin = {"week": 12, "lineup": {"result": "won"}, "challengers": {"table": []}}
        out = WL.compose(fin, {"week": 13}, 13, 2026)
        self.assertEqual((out["week"], out["live"]["week"], out["prev"]), (13, 13, fin))
        self.assertIs(WL.compose(fin, None, 13, 2026), fin)
        self.assertIs(WL.finished(out), fin)
        self.assertIs(SG._finished_wrap({"wrap": out}), fin, "suggestions read the finished week's wrap")
        self.assertIs(SG._finished_wrap({"wrap": fin}), fin)


class Verdict(unittest.TestCase):
    def test_hit_under_over(self):
        self.assertEqual(WL.verdict(22.0, RNG), "hit")      # the ceiling itself is in range
        self.assertEqual(WL.verdict(22.1, RNG), "over")
        self.assertEqual(WL.verdict(4.0, RNG), "hit")
        self.assertEqual(WL.verdict(3.9, RNG), "under")
        self.assertIsNone(WL.verdict(10.0, None))
        self.assertEqual(WL.band(12.0, RNG), "middle")
        self.assertEqual(WL.band(20.0, RNG), "edge")
        self.assertIsNone(WL.band(30.0, RNG))

    def test_in_doubt_and_played_judged_on_the_plays_range(self):
        rng = {**RNG, "p10": 0.0, "plays": {"p10": 6.0, "p25": 9.0, "p50": 13.0, "p75": 17.0, "p90": 24.0}}
        self.assertEqual(WL.verdict(5.0, WL.range_for(rng, True)), "under")
        self.assertEqual(WL.verdict(5.0, WL.range_for(rng, False)), "hit")


class Driver(unittest.TestCase):
    def test_largest_points_gap_wins(self):
        pr = WL.priors([WL.line(x) for x in PRIOR_WR])
        exp = WL.expected("WR", {"snap": 0.9, "tgt": 6.0, "td": 0.4}, pr)
        ln = WL.line(wr_line(7, 5, 129, td=2, snp=46, tm=64))
        cks = WL.checks("WR", ln, exp, WL.units("WR", pr, SCORING, 11.6))
        d = WL.driver(cks, 33.9, 11.6)
        self.assertEqual(d["k"], "td")
        self.assertEqual(d["label"], "2 TDs")
        self.assertEqual({c["k"]: c["gap"] for c in cks}["snap"], "down")   # a gap, but not the driver

    def test_driver_moves_points_the_way_he_missed(self):
        cks = [{"k": "snap", "exp": 0.9, "act": 0.7, "gap": "down", "impact": -9.0, "fmt": "pct"},
               {"k": "tgt", "exp": 6.0, "act": 10.0, "gap": "up", "impact": 6.0, "fmt": "n0"}]
        self.assertEqual(WL.driver(cks, 20.0, 12.0)["k"], "tgt")
        self.assertEqual(WL.driver(cks, 13.0, 12.0)["k"], "snap", "a close week: the biggest gap")

    def test_nothing_clear_no_driver(self):
        cks = [{"k": "tgt", "exp": 6.0, "act": 7.0, "gap": None, "impact": 1.6, "fmt": "n0"}]
        self.assertIsNone(WL.driver(cks, 13.0, 12.0))

    def test_in_game_injury_is_the_reason(self):
        ln = WL.line({"gp": 1, "off_snp": 9, "tm_off_snp": 53, "pass_att": 4})
        self.assertTrue(WL.hurt_in_game(ln, 1.0, True, "Out"))
        self.assertFalse(WL.hurt_in_game(ln, 1.0, True, None), "not listed: low snaps alone aren't an injury")
        self.assertFalse(WL.hurt_in_game(WL.line({"gp": 1, "off_snp": 40, "tm_off_snp": 53}), 1.0, True, "Out"))
        self.assertFalse(WL.hurt_in_game(ln, 0.2, True, "Out"), "a part-timer isn't judged on snaps")
        d = WL.driver([], -0.6, 17.1, True, ln, "Out")
        self.assertEqual((d["k"], d["reason"], d["label"]), ("snap", "hurt", "9 snaps"))


def week(lines=None, players=None, pub_matchup=None, now=NOW, prior=None):
    """My team (roster 1) v roster 2, with roster 3 for the median. My starters: WR a (AAA, early),
    WR b (CCC, late), RB c (EEE, MNF), QB q (BBB, early); bench WR d (AAA) suggested to start over b."""
    players = players or [
        row("a", "Ann", "WR", "AAA", vol={"snap": 0.9, "tgt": 6.0, "td": 0.4}),
        row("b", "Bob", "WR", "CCC", suggested_pre="bench"),
        row("c", "Cid", "RB", "EEE"),
        row("q", "Quin", "QB", "BBB", pre=18.0),
        row("d", "Dee", "WR", "AAA", pre=11.0, suggested_pre="start"),
    ]
    starters = ["q", "c", "a", "b", "0", "0", "0", "0", "0"]
    mine = {"roster_id": 1, "name": "Me", "starters": starters, "players": [p["id"] for p in players],
            "points": {"a": 25.0, "b": 9.0, "c": 0.0, "q": 15.0, "d": 6.0}}
    theirs = {"roster_id": 2, "name": "Them", "starters": ["x", "y"], "players": ["x", "y"], "points": {"x": 20.0, "y": 0.0}}
    others = {"x": {"name": "Xi", "pos": "WR", "team": "BBB", "mean": 10.0, "p_play": 1.0},
              "y": {"name": "Yu", "pos": "RB", "team": "FFF", "mean": 8.0, "p_play": 0.5}}
    league = [{"roster_id": 1, "points": 49.0, "starter_teams": ["BBB", "EEE", "AAA", "CCC"]},
              {"roster_id": 2, "points": 20.0, "starter_teams": ["BBB", "FFF"]},
              {"roster_id": 3, "points": 60.0, "starter_teams": ["AAA"]},
              {"roster_id": 4, "points": 30.0, "starter_teams": ["DDD"]}]
    lines = lines if lines is not None else {
        "a": wr_line(11, 8, 120, td=1, snp=58, tm=64), "b": wr_line(5, 3, 30), "d": wr_line(4, 3, 30),
        "q": {"gp": 1, "off_snp": 60, "tm_off_snp": 62, "pass_att": 33, "pass_yd": 250, "pass_td": 1}}
    return WL.build(week=13, season=2026, now=now, slots=SLOTS, mine=mine, theirs=theirs, players=players,
                    others=others, lines=lines, prior_lines=prior if prior is not None else {"a": PRIOR_WR, "b": PRIOR_WR, "d": PRIOR_WR},
                    kickoffs=KO, scoring=SCORING, league=league, names={1: "Me", 2: "Them", 3: "Top", 4: "Low"},
                    pregame_matchup=pub_matchup, live_matchup={"win_prob": 0.8})


class OneClock(unittest.TestCase):
    """The Wrap's states ride the one game clock (scripts/gameclock.py, 4 h), not a length of its own (week timing J8)."""
    def test_state_follows_gameclock_at_every_boundary(self):
        import gameclock as GC
        f = WL.state
        self.assertEqual(f(EARLY, EARLY - timedelta(seconds=1)), "to come")
        self.assertEqual(f(EARLY, EARLY), "live")
        self.assertEqual(f(EARLY, EARLY + timedelta(hours=3, minutes=30)), "live", "3 h 30 is no longer final")
        self.assertEqual(f(EARLY, EARLY + GC.GAME_LENGTH - timedelta(seconds=1)), "live")
        self.assertEqual(f(EARLY, EARLY + GC.GAME_LENGTH), "final")
        self.assertIsNone(f(None, EARLY))

    def test_no_length_of_its_own(self):
        import gameclock as GC
        self.assertFalse(hasattr(WL, "GAME_LENGTH"))
        self.assertEqual(WL.SETTLE, GC.GAME_LENGTH)

    def test_teams_left_in_the_median_follow_the_clock(self):
        ko = {"AAA": EARLY}
        league = [{"roster_id": 1, "points": 10.0, "starters": ["a"], "starter_teams": ["AAA"]}]
        at = lambda d: WL.median_block(1, league, ko, EARLY + d)["table"][0]["left"]   # noqa: E731
        self.assertEqual(at(timedelta(hours=3, minutes=45)), 1)
        self.assertEqual(at(timedelta(hours=4)), 0)


class Block(unittest.TestCase):
    def test_states_windows_and_running_score(self):
        out = week()
        st = {p["id"]: p["state"] for p in out["players"]}
        self.assertEqual(st, {"a": "final", "b": "final", "c": "to come", "q": "final", "d": "final"})
        self.assertEqual([w["name"] for w in out["windows"]], ["Early games", "Late games", "Monday night"])
        early, late, mnf = out["windows"]
        self.assertEqual(early["label"], "Sun 20:00")
        self.assertEqual((early["me"], early["them"], early["me_exp"]), (40.0, 20.0, 30.0))
        self.assertEqual((late["cum_me"], mnf["state"], mnf["them_exp"]), (49.0, "to come", 4.0))
        self.assertEqual(out["matchup"]["state"], "leading")
        self.assertEqual(out["matchup"]["my_left"], ["Cid"])
        self.assertIsNone(next(p for p in out["players"] if p["id"] == "c")["pts"], "a game to come has no points")

    def test_late_kickoffs_share_one_window(self):
        m = WL.windows_of([LATE, LATE2, EARLY])
        self.assertEqual(m[LATE], LATE2)
        self.assertEqual(m[EARLY], EARLY)

    def test_per_stat_counts_over_played_final_starters(self):
        out = week()
        m = {x["k"]: x for x in out["metrics"]}
        # Ann (11 targets v 6: a miss) and Bob (5 v 6: hit); Dee is on the bench, Cid to come, Quin a QB.
        # Two players only, so Targets is published because Ann's miss drove her week (7.5 points).
        self.assertEqual((m["tgt"]["hit"], m["tgt"]["n"]), (1, 2))
        self.assertEqual(m["tgt"]["misses"], [{"id": "a", "name": "Ann", "gap": "up", "impact": 7.5}])
        self.assertEqual(m["tgt"]["miss_n"], 1)
        self.assertEqual(out["range_hits"]["n"], 3)   # Ann, Bob, Quin: final starters with a range
        self.assertEqual(out["range_hits"]["over"], 1)

    def test_lineup_against_our_suggestion(self):
        lu = week()["lineup"]
        self.assertEqual(len(lu["changes"]), 1)
        c = lu["changes"][0]
        self.assertEqual((c["started_name"], c["instead_of_name"], c["gain"]), ("Bob", "Dee", 3.0))
        self.assertEqual((lu["yours"], lu["ours"], lu["net"]), (49.0, 46.0, 3.0))

    def test_unknown_suggestion_makes_no_claim(self):
        ps = [row("a", "Ann", "WR", "AAA"), row("b", "Bob", "WR", "CCC", suggested_pre=None),
              row("d", "Dee", "WR", "AAA", suggested_pre=None)]
        lu = week(players=ps)["lineup"]
        self.assertEqual(lu["changes"], [])
        self.assertEqual(lu["known"], 1)

    def test_median_rank_and_teams_left(self):
        md = week()["median"]
        self.assertEqual((md["rank"], md["teams"], md["above"]), (2, 4, True))
        self.assertEqual(md["margin"], 19.0)                 # 49 v the 3rd team's 30
        self.assertEqual(md["my_left"], 1)                   # Cid's Monday game
        self.assertEqual({t["roster_id"]: t["left"] for t in md["table"]}, {1: 1, 2: 1, 3: 0, 4: 0})

    def test_biggest_swing(self):
        sw = week()["swing"]
        self.assertEqual((sw["name"], sw["side"], sw["diff"]), ("Ann", "mine", 13.0))

    def test_numbers_are_the_pre_kickoff_ones(self):
        """Every number judged against is the board row's (published before kickoff), never a later one."""
        out = week(pub_matchup={"win_prob": 0.39})
        a = next(p for p in out["players"] if p["id"] == "a")
        self.assertEqual(a["pre"]["range"], RNG)
        self.assertEqual(a["verdict"], "over")               # 25 over the published 22 ceiling
        self.assertEqual(out["matchup"]["win_prob_before"], 0.39)
        self.assertEqual(out["matchup"]["win_prob_now"], 0.8)


class WhatHit(unittest.TestCase):
    """What hit publishes a stat only with WHAT_HIT_MIN_N players or when one miss drove the result."""

    def three_receivers(self, tgts, tds=0):
        ps = [row(i, i.upper(), "WR", "AAA", vol={"snap": 0.9, "tgt": 6.0, "td": 0.4}) for i in "abc"]
        lines = {i: wr_line(t, t - 1, 20, td=tds) for i, t in zip("abc", tgts)}
        prior = {i: PRIOR_WR for i in "abc"}
        return week(players=ps, lines=lines, prior=prior)

    def test_a_stat_with_three_players_is_published(self):
        out = self.three_receivers([6, 6, 6])
        self.assertIn("tgt", [m["k"] for m in out["metrics"]])
        self.assertTrue(all(m["n"] >= WL.WHAT_HIT_MIN_N or m["drove"] for m in out["metrics"]))

    def test_a_stat_with_fewer_players_and_no_driving_miss_is_left_out(self):
        out = week(lines={"a": wr_line(6, 4, 50), "b": wr_line(5, 3, 30)})      # nobody missed anything
        self.assertEqual(out["metrics"], [])

    def test_one_miss_that_drove_the_result_is_published_alone(self):
        out = week()    # Ann: 11 targets v 6, her driver, 7.5 points
        self.assertEqual([m["k"] for m in out["metrics"] if m["n"] < WL.WHAT_HIT_MIN_N], ["tgt"])
        self.assertGreaterEqual(WL.DRIVE_IMPACT, WL.NEAR_MISS)

    def test_a_small_miss_in_a_short_list_is_not_published(self):
        # 8 targets v 6 (a gap of 2 is under the 2-target tolerance's 30%, so use 9: gap, impact ~4.8 < DRIVE_IMPACT)
        out = week(lines={"a": wr_line(9, 6, 50, td=0), "b": wr_line(5, 3, 30)})
        self.assertNotIn("tgt", [m["k"] for m in out["metrics"]])

    def test_every_miss_is_counted_for_the_and_n_more(self):
        out = self.three_receivers([12, 12, 12])
        m = next(x for x in out["metrics"] if x["k"] == "tgt")
        self.assertEqual((m["miss_n"], len(m["misses"])), (3, 3))

    def test_a_player_hurt_in_his_game_counts_once_under_the_range_check(self):
        ps = [row("a", "Ann", "WR", "AAA", vol={"snap": 0.9, "tgt": 6.0, "td": 0.4}, injury={"status": "Out"}),
              row("b", "Bob", "WR", "AAA", vol={"snap": 0.9, "tgt": 6.0, "td": 0.4}),
              row("c", "Cy", "WR", "AAA", vol={"snap": 0.9, "tgt": 6.0, "td": 0.4}),
              row("d", "Di", "WR", "AAA", vol={"snap": 0.9, "tgt": 6.0, "td": 0.4})]
        lines = {"a": wr_line(0, 0, 0, snp=8, tm=64), "b": wr_line(6, 4, 50), "c": wr_line(6, 4, 50), "d": wr_line(6, 4, 50)}
        out = week(players=ps, lines=lines, prior={i: PRIOR_WR for i in "abcd"})
        a = next(p for p in out["players"] if p["id"] == "a")
        self.assertTrue(a["hurt"])
        for m in out["metrics"]:
            self.assertNotIn("a", [x["id"] for x in m["misses"]])
            self.assertEqual(m["n"], 3, "he is not in any stat's count")
        self.assertIn("a", [p["id"] for p in out["players"] if p["verdict"]], "he is judged once, on the range")

    def test_a_starter_who_didnt_play_has_no_verdict_and_is_not_counted_in_range(self):
        out = week(lines={"a": wr_line(6, 4, 50), "q": {"gp": 1, "off_snp": 60, "tm_off_snp": 62, "pass_att": 33, "pass_yd": 250}})
        b = next(p for p in out["players"] if p["id"] == "b")        # a starter, final, no line, points 9.0
        self.assertIs(b["played"], False)
        self.assertEqual((b["verdict"], b["band"]), (None, None))
        self.assertEqual(out["range_hits"]["n"], 2, "Ann and Quin only")

    def test_unknown_who_played_without_stat_lines_still_judges_on_range(self):
        out = week(lines={})
        self.assertTrue(all(p["played"] is None for p in out["players"] if p["state"] == "final"))
        self.assertEqual(out["range_hits"]["n"], 3)


def board_inp(published=None, live_lines=None):
    sp = {"a": {"full_name": "Ann", "position": "WR", "team": "AAA"}, "x": {"full_name": "Xi", "position": "WR", "team": "BBB"}}
    inp = SimpleNamespace(
        sleeper_players=sp, roster_id=1, primary=True, starters=["0", "0", "a"], team_names={1: "Me", 2: "Them"},
        league={"roster_positions": SLOTS, "scoring_settings": SCORING}, published=published or {},
        live_lines=live_lines, prior_lines={12: {"a": wr_line(6, 4, 50)}}, pregame_matchup={"win_prob": 0.4},
        wrap_live_week=13, wrap={"week": 12, "lineup": {}},
        matchups=[{"roster_id": 1, "matchup_id": 1, "starters": ["0", "0", "a"], "players": ["a"], "points": 25.0,
                   "players_points": {"a": 25.0}},
                  {"roster_id": 2, "matchup_id": 1, "starters": ["x"], "players": ["x"], "points": 7.0,
                   "players_points": {"x": 7.0}}])
    board = {"week": 13, "season": 2026, "matchup": {"win_prob": 0.9},
             "players": [{"id": "a", "name": "Ann", "pos": "WR", "team": "AAA", "range": RNG, "exp_pts": 12.0,
                          "mean_pts": 12.5, "healthy_pts": 12.0, "p_play": 1.0, "injury": {"status": None},
                          "suggested": "start", "pregame": {"source": "ledger"}}]}
    return board, inp


class FromBoard(unittest.TestCase):
    def test_locked_player_reads_the_ledgers_suggestion(self):
        board, inp = board_inp(published={"a": {"suggested": "bench"}})
        WL.attach(board, inp, {"a": {"vol": {"tgt": 6.0}, "mean": 99.0}, "x": {"mean": 8.0, "p_play": 1.0}},
                  {"AAA": EARLY, "BBB": EARLY}, NOW, EARLY, [])
        live = board["wrap"]["live"]
        a = live["players"][0]
        self.assertEqual(a["pre"]["suggested"], "bench", "as published before his kickoff, not the board's now")
        self.assertEqual(a["pre"]["source"], "ledger")
        self.assertEqual(live["matchup"]["me_exp"], 12.5, "the board's pre-kickoff mean, not a later value")
        self.assertEqual(live["matchup"]["them_exp"], 8.0)
        self.assertEqual(board["wrap"]["prev"], {"week": 12, "lineup": {}})

    def test_no_switch_before_first_kickoff(self):
        board, inp = board_inp()
        board["wrap"] = inp.wrap
        WL.attach(board, inp, {}, {"AAA": EARLY}, EARLY - timedelta(minutes=1), EARLY, [])
        self.assertIs(board["wrap"], inp.wrap)

    def test_no_stat_lines_still_builds_points_only(self):
        board, inp = board_inp(live_lines=None)
        WL.attach(board, inp, {}, {"AAA": EARLY, "BBB": EARLY}, NOW, EARLY, [])
        a = board["wrap"]["live"]["players"][0]
        self.assertEqual((a["pts"], a["stats"], a["verdict"]), (25.0, [], "over"))

    def test_block_failure_warns_and_keeps_the_finished_wrap(self):
        board, inp = board_inp()
        board["wrap"] = inp.wrap
        inp.matchups = "broken"
        warnings = []
        WL.attach(board, inp, {}, {"AAA": EARLY}, NOW, EARLY, warnings)
        self.assertIs(board["wrap"], inp.wrap)
        self.assertTrue(warnings and "This week's wrap unavailable" in warnings[0])


class EveryTeam(unittest.TestCase):
    """Board parity (reports/board_parity.md 3.2 test 9; owner, 29 Dec 2026: "Other teams' boars should look the same
    as mine"): every team's Wrap keeps its own pre-kickoff win chance, frozen before the first lock."""
    GAMES = [{"a": 1, "b": 2, "a_win_prob": 0.4, "a_mean": 110.0, "b_mean": 115.0,
              "a_beat_median_prob": 0.45, "b_beat_median_prob": 0.55},
             {"a": 3, "b": 4, "a_win_prob": 0.7, "a_mean": 120.0, "b_mean": 101.0,
              "a_beat_median_prob": 0.6, "b_beat_median_prob": 0.3}]

    def test_every_team_keeps_its_pre_kickoff_win_chance(self):
        import tempfile
        board, inp = board_inp()
        inp.primary, inp.roster_id, inp.pregame_matchup = False, 1, {"win_prob": 0.4}
        WL.attach(board, inp, {"x": {"mean": 8.0, "p_play": 1.0}}, {"AAA": EARLY, "BBB": EARLY}, NOW, EARLY, [])
        self.assertEqual(board["wrap"]["live"]["matchup"]["win_prob_before"], 0.4, "another team's board keeps it")
        # The ledger's frozen snapshot of every game gives each roster its own side.
        rec = {"matchups": {"last": {"published_at": "2026-12-06T10:00:00Z", "league_games": self.GAMES}}}
        by = WL.pregame_from_ledger(rec, EARLY)
        self.assertEqual((by[2]["win_prob"], by[3]["win_prob"], by[4]["win_prob"]), (0.6, 0.7, 0.3))
        self.assertEqual(by[2]["my_mean"], 115.0)
        late = {"matchups": {"last": {"published_at": "2026-12-06T18:30:00Z", "league_games": self.GAMES}}}
        self.assertEqual(WL.pregame_from_ledger(late, EARLY), {}, "published after the first lock: not pre-kickoff")
        # Without the ledger: the store a pre-kickoff build keeps, never rewritten after the first lock.
        with tempfile.TemporaryDirectory() as d:
            pre = {"season": 2026, "week": 13, "generated_at": "2026-12-06T12:00:00Z",
                   "first_lock_utc": "2026-12-06T18:00:00Z", "team": {"roster_id": 1},
                   "matchup": {"win_prob": 0.4, "league_games": self.GAMES}}
            WL.keep_pregame(pre, d, EARLY - timedelta(hours=6))
            after = dict(pre, generated_at="2026-12-06T20:00:00Z",
                         matchup={"win_prob": 0.99, "league_games": [dict(g, a_win_prob=0.99) for g in self.GAMES]})
            WL.keep_pregame(after, d, EARLY + timedelta(hours=2))     # kicked off: never overwrites
            got = WL.read_pregame(d, 2026, 13, EARLY)
        self.assertEqual({r: v["win_prob"] for r, v in got.items()}, {1: 0.4, 2: 0.6, 3: 0.7, 4: 0.3})


class ListedNow(unittest.TestCase):
    def test_hurt_reads_sleepers_status_today_not_the_locked_row(self):
        board, inp = board_inp(live_lines={"a": wr_line(1, 0, 0, snp=8, tm=64)})
        inp.sleeper_players["a"]["injury_status"] = "Out"       # ruled out after the game; the row keeps None
        WL.attach(board, inp, {"a": {"vol": {"snap": 0.9}}}, {"AAA": EARLY, "BBB": EARLY}, NOW, EARLY, [])
        a = board["wrap"]["live"]["players"][0]
        self.assertTrue(a["hurt"])
        self.assertEqual(a["driver"]["reason"], "hurt")


class SourceFailure(unittest.TestCase):
    def test_stat_lines_failure_is_a_warning(self):
        class F:
            refreshed = {}

            def sleeper_root_cached(self, path, max_age):
                raise OSError("down")
        inp = SimpleNamespace(week=13, season=2026, warnings=[], wrap_live_week=None, live_lines=None, pregame_matchup=None)
        sched = [sched_game(13, EARLY), sched_game(13, MNF)]
        BB.live_wrap_inputs(inp, F(), sched, NOW)
        self.assertEqual(inp.wrap_live_week, 13)
        self.assertIsNone(inp.live_lines)
        self.assertTrue(any("stat lines unavailable" in w for w in inp.warnings))

    def test_reader_keys_lines_by_player(self):
        class F:
            refreshed = {}

            def sleeper_root_cached(self, path, max_age):
                self.path, self.age = path, max_age
                return [{"player_id": "a", "stats": {"rec": 3}}, {"player_id": None}]
        f = F()
        self.assertEqual(BB.live_lines(f, 2026, 13), {"a": {"rec": 3}})
        self.assertIn("/stats/nfl/2026/13", f.path)
        self.assertLessEqual(f.age, 300, "a live line is refetched every build")

    def test_not_under_way_fetches_nothing(self):
        class F:
            def sleeper_root_cached(self, *a):
                raise AssertionError("fetched before kickoff")
        inp = SimpleNamespace(week=13, season=2026, warnings=[], wrap_live_week=None)
        BB.live_wrap_inputs(inp, F(), [sched_game(13, EARLY)], EARLY - timedelta(hours=1))
        self.assertIsNone(inp.wrap_live_week)


class Roll(unittest.TestCase):
    """What board.wrap holds at each clock: mid-week live, after the last game (review not ready, then ready),
    after the next week's first kickoff."""
    NEXT = datetime(2026, 12, 11, 1, 15, tzinfo=UTC)      # Thursday night, week 14
    SCHED = [sched_game(12, datetime(2026, 12, 1, 1, 15, tzinfo=UTC)), sched_game(13, EARLY), sched_game(13, MNF),
             sched_game(14, NEXT), sched_game(14, NEXT + timedelta(days=4))]
    AFTER = MNF + timedelta(hours=4, minutes=1)           # the board has rolled to week 14

    def setUp(self):
        import tempfile
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def board(self, wk, wrap, **kw):
        board, inp = board_inp(live_lines={"a": wr_line(6, 4, 50)})
        board["week"] = wk
        inp.wrap_live_week = kw.get("live_week")
        inp.wrap = wrap
        inp.schedule = self.SCHED
        board["wrap"] = wrap
        return board, inp

    def attach(self, board, inp, now, first_lock):
        WL.attach(board, inp, {}, {"AAA": EARLY, "BBB": EARLY}, now, first_lock, [], cache_dir=self.tmp.name)

    REVIEW12 = {"week": 12, "lineup": {"result": "won"}, "players": []}
    REVIEW13 = {"week": 13, "lineup": {"result": "lost"},
                "players": [{"started": True, "review": [{"k": "x"}]}, {"started": True, "review": []}]}

    def live_week(self):
        board, inp = self.board(13, self.REVIEW12, live_week=13)
        self.attach(board, inp, NOW, EARLY)
        return board

    def test_frozen_week_follows_the_roll(self):
        f = lambda now: WL.frozen_week(self.SCHED, 2026, now)  # noqa: E731
        self.assertIsNone(f(NOW), "under way: not frozen")
        self.assertIsNone(f(MNF + timedelta(hours=3, minutes=59)), "still under way until the last game + 4 h")
        self.assertEqual(f(self.AFTER), 13)
        self.assertEqual(f(self.NEXT - timedelta(minutes=1)), 13, "kept until the next week's first kickoff")
        self.assertIsNone(f(self.NEXT), "the next week is under way")

    def test_mid_week_live_holds_live_and_last_weeks_review(self):
        w = self.live_week()["wrap"]
        self.assertEqual((w["week"], w["live"]["week"], w["prev"]["week"]), (13, 13, 12))
        self.assertNotIn("frozen", w["live"])

    def test_after_the_last_game_review_not_ready_the_frozen_block_leads(self):
        self.live_week()
        board, inp = self.board(14, {"week": 13, "lineup": {"result": "lost"}, "players": []})   # built, but no box score yet
        self.attach(board, inp, self.AFTER, self.NEXT)
        w = board["wrap"]
        self.assertEqual((w["week"], w["live"]["week"], w["live"]["frozen"]), (13, 13, True))
        self.assertEqual(w["prev"]["week"], 12, "last week's wrap stays until this week's review is ready")

    def test_after_the_review_is_ready_it_replaces_last_weeks_wrap(self):
        self.live_week()
        board, inp = self.board(14, self.REVIEW13)
        self.attach(board, inp, self.AFTER, self.NEXT)
        w = board["wrap"]
        self.assertEqual((w["live"]["frozen"], w["prev"]["week"]), (True, 13))
        self.assertTrue(WL.review_ready(self.REVIEW13, 13))
        self.assertFalse(WL.review_ready(self.REVIEW13, 14), "another week's review isn't this week's")
        self.assertFalse(WL.review_ready({**self.REVIEW13, "lineup": {}}, 13))
        empty = {**self.REVIEW13, "players": [{"started": True, "review": []}, {"started": True, "review": []}]}
        self.assertFalse(WL.review_ready(empty, 13), "box score not in yet: the review is thin")

    def test_after_the_next_weeks_first_kickoff_it_is_that_week(self):
        self.live_week()
        board, inp = self.board(14, self.REVIEW13, live_week=14)
        inp.matchups = [{**m} for m in inp.matchups]
        WL.attach(board, inp, {}, {"AAA": self.NEXT, "BBB": self.NEXT}, self.NEXT + timedelta(hours=1), self.NEXT, [], cache_dir=self.tmp.name)
        w = board["wrap"]
        self.assertEqual((w["live"]["week"], w["prev"]["week"]), (14, 13))
        self.assertNotIn("frozen", w["live"])

    def test_no_frozen_block_the_finished_wrap_stands(self):
        board, inp = self.board(14, self.REVIEW13)           # no live week was ever cached
        self.attach(board, inp, self.AFTER, self.NEXT)
        self.assertIs(board["wrap"], self.REVIEW13)

    def test_the_frozen_block_is_read_not_rebuilt(self):
        self.live_week()
        board, inp = self.board(14, self.REVIEW13)
        inp.matchups = "broken"                              # a rebuild would fail; the cached block is used
        self.attach(board, inp, self.AFTER, self.NEXT)
        self.assertTrue(board["wrap"]["live"]["frozen"])

    def test_other_teams_freeze_apart(self):
        self.live_week()
        board, inp = self.board(14, self.REVIEW13)
        inp.roster_id = 2
        self.attach(board, inp, self.AFTER, self.NEXT)
        self.assertIs(board["wrap"], self.REVIEW13, "team 2 has its own frozen block (none here)")


class FinalWhistle(Roll):
    """A kept block read before the last game ended is rebuilt from fresh scores by the next build after it
    (owner, 16 Dec 2026: "It can't still say data as of before last game ended"), else marked not final."""
    SCHED = [dict(g, home_team="AAA", away_team="BBB") if g["week"] == "13" and g["gametime"] == "20:15" else
             dict(g, home_team="CCC", away_team="DDD") for g in Roll.SCHED]      # Ann (AAA) plays Monday night

    def finals(self, pts):
        def fetch(season, week):
            self.fetched.append((season, week))
            return ([{"roster_id": 1, "matchup_id": 1, "starters": ["0", "0", "a"], "players": ["a"], "points": pts,
                      "players_points": {"a": pts}},
                     {"roster_id": 2, "matchup_id": 1, "starters": ["x"], "players": ["x"], "points": 7.0,
                      "players_points": {"x": 7.0}}], {"a": wr_line(9, 7, 80)})
        self.fetched = []
        return fetch

    def test_final_time_is_the_last_kickoff_plus_a_game_length(self):
        self.assertEqual(WL.final_at(self.SCHED, 2026, 13), MNF + timedelta(hours=4))
        done = MNF + timedelta(hours=4)
        self.assertTrue(WL.has_finals({"as_of": WL._iso(done)}, done))
        self.assertFalse(WL.has_finals({"as_of": WL._iso(done - timedelta(minutes=1))}, done))

    def test_without_fresh_scores_the_kept_block_says_its_not_final(self):
        self.live_week()                                   # last built Sunday night, before Monday night
        board, inp = self.board(14, self.REVIEW12)
        warnings = []
        WL.attach(board, inp, {}, {}, self.AFTER, self.NEXT, warnings, cache_dir=self.tmp.name)
        self.assertIs(board["wrap"]["live"]["final_in"], False)
        self.assertTrue(any("final scores unavailable" in w for w in warnings))

    def test_frozen_scores_warning_reaches_every_team(self):
        """Board parity 3.2 test 11: the 'final scores unavailable' line goes on the board of the team it concerns."""
        self.live_week()
        board, inp = self.board(14, self.REVIEW12)
        inp.primary = False
        warnings = []
        WL.attach(board, inp, {}, {}, self.AFTER, self.NEXT, warnings, cache_dir=self.tmp.name)
        self.assertTrue(any("final scores unavailable" in w for w in warnings), warnings)

    def test_the_first_build_after_the_final_whistle_rebuilds_it(self):
        self.live_week()
        board, inp = self.board(14, self.REVIEW12)
        inp.fetch_scores = self.finals(31.0)
        self.attach(board, inp, self.AFTER, self.NEXT)
        L = board["wrap"]["live"]
        self.assertEqual(self.fetched, [(2026, 13)])
        self.assertEqual((L["final_in"], L["frozen"], L["matchup"]["me"], L["matchup"]["state"]), (True, True, 31.0, "won"))
        ann = next(p for p in L["players"] if p["id"] == "a")
        self.assertEqual((ann["pre"]["exp_pts"], ann["pre"]["suggested"]), (12.0, None), "pre-kickoff numbers kept")
        # Kept again: the next build reads it and fetches nothing.
        board, inp = self.board(14, self.REVIEW12)
        inp.fetch_scores = self.finals(99.0)
        self.attach(board, inp, self.AFTER + timedelta(hours=2), self.NEXT)
        self.assertEqual((board["wrap"]["live"]["matchup"]["me"], self.fetched), (31.0, []))

    def test_refresh_keeps_the_live_blocks_pairs_not_sleepers_placeholders(self):
        """A playoff week: Sleeper's raw matchups can keep a regular-schedule placeholder pair (playoff_audit #2).
        The refresh keeps the pairs the live block had (bracket-applied), so a bye never gets an opponent."""
        board, inp = self.board(13, self.REVIEW12, live_week=13)
        inp.matchups = [{**m, "matchup_id": None} for m in inp.matchups]        # my bye, from the brackets
        self.attach(board, inp, NOW, EARLY)
        board, inp = self.board(14, self.REVIEW12)
        inp.fetch_scores = self.finals(31.0)                                    # raw: paired with roster 2
        self.attach(board, inp, self.AFTER, self.NEXT)
        L = board["wrap"]["live"]
        self.assertTrue(L["final_in"])
        self.assertIsNone(L["matchup"].get("them"), "a bye: no placeholder opponent")
        self.assertNotIn(L["matchup"].get("state"), ("won", "lost", "tied"))

    def test_a_block_kept_without_inputs_promises_no_next_build(self):
        board, inp = self.board(13, self.REVIEW12, live_week=13)
        self.attach(board, inp, NOW, EARLY)
        path = WL.freeze_path(self.tmp.name, 2026, 13, inp.roster_id)
        rec = json.loads(path.read_text())
        rec.pop("inputs")                                                       # written before 16 Dec 2026
        path.write_text(json.dumps(rec))
        board, inp = self.board(14, self.REVIEW12)
        inp.fetch_scores = self.finals(31.0)
        self.attach(board, inp, self.AFTER, self.NEXT)
        L = board["wrap"]["live"]
        self.assertEqual((L["final_in"], L["final_next"], self.fetched), (False, False, []))

    def test_no_refresh_before_the_final_whistle(self):
        self.assertIsNone(WL.frozen_week(self.SCHED, 2026, MNF + timedelta(hours=3)), "still under way: the live path")


class BoardEndToEnd(unittest.TestCase):
    def test_build_board_nests_the_live_week(self):
        import fixtures
        from model import build_board
        inp = fixtures.inputs()
        ko = min(BB.kickoff_utc(g) for g in inp.schedule if g["season"] == "2026" and int(g["week"]) == inp.week)
        inp.now = ko + timedelta(hours=4)
        inp.wrap = {"week": inp.week - 1, "lineup": {"result": "won"}}
        inp.wrap_live_week = inp.week
        inp.live_lines = {"1": wr_line(10, 7, 90, td=1)}
        inp.matchups = [{"roster_id": 1, "matchup_id": 1, "starters": inp.starters, "players": inp.roster_players,
                         "points": 20.0, "players_points": {"1": 20.0}}]
        b = build_board(inp)
        self.assertEqual(b["wrap"]["week"], inp.week)
        self.assertEqual(b["wrap"]["prev"]["week"], inp.week - 1)
        ann = next(p for p in b["wrap"]["live"]["players"] if p["id"] == "1")
        self.assertEqual((ann["state"], ann["pts"]), ("final", 20.0))
        json.dumps(b)


if __name__ == "__main__":
    unittest.main()
