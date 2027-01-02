"""Render index.html in a real browser with several boards (tests/smoke.mjs).

Skips when Node or Playwright is missing, unless REQUIRE_BROWSER=1 (CI sets it,
so a missing browser fails the deploy instead of passing quietly).
"""
import copy
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import fixtures  # noqa: E402
from model import build_board  # noqa: E402
import model  # noqa: E402
from smoke_split import on_purpose  # noqa: E402  (deliberate-break tests: off the deploy path)


def _browser_ready() -> bool:
    if not shutil.which("node"):
        return False
    probe = subprocess.run(["node", "-e", "require('playwright')"], cwd=ROOT, capture_output=True)
    return probe.returncode == 0


def trades_block(my_roster: int = 1) -> dict:
    """A realistic board.trades (the Trades tab): targets with several offers each,
    picks and FAAB in some of them, ideas, keepers, a 60-player chart."""
    me = {"owner_roster": my_roster, "owner_name": "Questionable at Best"}
    sk = {"owner_roster": 4, "owner_name": "Skattle Ranch"}
    douglas = {"id": "13001", "name": "Caleb Douglas", "pos": "WR", "team": "MIA", **sk}
    pl = lambda i, n, p: {"kind": "player", "id": i, "name": n, "pos": p}  # noqa: E731
    pick = lambda r: {"kind": "pick", "round": r, "name": f"2027 round {r}"}  # noqa: E731
    offer = lambda give, get, mg, mr, mk, tg, tr, tk, fav, why: {  # noqa: E731
        "give": give, "get": get, "my_gain": mg, "my_ros": mr, "my_keeper": mk,
        "their_gain": tg, "their_ros": tr, "their_keeper": tk, "favours": fav, "why": why}
    get_d = [pl("13001", "Caleb Douglas", "WR")]
    chart = [
        {"id": "13001", "name": "Caleb Douglas", "pos": "WR", "team": "MIA", **sk, "value": 48.6, "ros_value": 14.2,
         "keeper_value": 34.4, "keep_round": 10, "keepable": True, "trend": 3.1,
         "why": "WR2 on his team with a 21% target share over his last four healthy games; keepable in round 10, where picks usually return 6 points over replacement."},
        {"id": "2", "name": "Deuce Bravo", "pos": "WR", "team": "AAA", **me, "value": 22.4, "ros_value": 18.0,
         "keeper_value": 4.4, "keep_round": 6, "keepable": True, "trend": -1.4, "why": "Steady target share; costs a round-6 pick to keep."},
        {"id": "5", "name": "Runner Echo", "pos": "RB", "team": "AAA", **me, "value": 31.0, "ros_value": 26.5,
         "keeper_value": None, "keep_round": None, "keepable": False, "trend": 0.0, "why": "Kept in 2025 and 2026: not keepable in 2027."},
        {"id": "CHI", "name": "Chicago Bears", "pos": "DEF", "team": "CHI", "owner_roster": None, "owner_name": None,
         "value": 3.1, "ros_value": 3.1, "keeper_value": 0.0, "keep_round": 7, "keepable": True, "trend": "up", "why": ""},
    ]
    owners = ["Skattle Ranch", "Gridiron Gurus of the Greater Johannesburg Metropolitan Area", "Team Three", "Hail Murray"]
    for i in range(56):
        pos = ["QB", "RB", "WR", "TE", "K"][i % 5]
        chart.append({"id": f"x{i}", "name": f"Christopher Longname-Hyphenated {i}", "pos": pos, "team": "KC",
                      "owner_roster": 2 + i % 4, "owner_name": owners[i % 4], "value": round(60 - i * 0.9, 1),
                      "ros_value": round(30 - i * 0.4, 1), "keeper_value": round(30 - i * 0.5, 1), "keep_round": 1 + i % 12,
                      "keepable": i % 7 != 0, "trend": round(((i * 7) % 11 - 5) / 2, 1), "why": f"Reason {i}."})
    return {
        "deadline_week": 12, "season": 2026,
        "deadline_note": "Trades close at the Week 12 deadline: Wednesday 25 Nov, 17:00 SAST. Offers below must be accepted before then.",
        "rules": ["Value = rest-of-season points over replacement (playoff Weeks 15-17 count 1.5x) plus next season's keeper value.",
                  "A kept player costs the round before the one he was drafted or kept in; a waiver pickup costs round 7.",
                  "An offer must leave both lineups legal and gain the other team at least 0 points this season."],
        "my_keepers": [
            {"id": "5", "name": "Runner Echo", "pos": "RB", "keep_round": None, "keepable": False,
             "why": "Kept in 2025 and 2026: not keepable in 2027.", "keeper_value": None},
            {"id": "2", "name": "Deuce Bravo", "pos": "WR", "keep_round": 6, "keepable": True,
             "why": "Drafted in round 7: keep in round 6.", "keeper_value": 4.4},
            {"id": "8", "name": "Rookie Hotel Jr.", "pos": "WR", "keep_round": 7, "keepable": True,
             "why": "Waiver pickup: costs round 7.", "keeper_value": 19.8}],
        "chart": chart,
        "picks": [{"round": r, "value": round(40 / r, 1)} for r in range(1, 15)],
        "faab_value_per_dollar": 0.12,
        "targets": [
            {"player": douglas, "offers": [
                offer([pl("2", "Deuce Bravo", "WR")], get_d, 9.6, -3.8, 13.4, 1.2, 4.4, -3.2, "you",
                      "Douglas is keepable in round 10; Bravo helps Skattle Ranch's WR2 spot more this season."),
                offer([pl("2", "Deuce Bravo", "WR"), pick(9)], get_d + [pick(11)], 7.1, -3.8, 10.9, 3.3, 4.4, -1.1, "even",
                      "Swapping your round 9 for their round 11 evens it up."),
                offer([pl("8", "Rookie Hotel Jr.", "WR"), {"kind": "faab", "amount": 15}], get_d, 4.0, 1.5, 2.5, 2.0, -0.2, 2.2, "even",
                      "Hotel Jr. plus $15 FAAB; Skattle Ranch has $3 left."),
                offer([pl("5", "Runner Echo", "RB")], get_d + [pl("x9", "Christopher Longname-Hyphenated 9", "RB")], -2.5, -4.1, 1.6,
                      8.9, 7.0, 1.9, "them", "Too much for them: Echo is their RB1 for the playoffs."),
            ]},
            {"player": {"id": "x2", "name": "Christopher Longname-Hyphenated 2", "pos": "WR", "team": "KC",
                        "owner_roster": 4, "owner_name": owners[2]}, "offers": [
                offer([pick(4)], [pl("x2", "Christopher Longname-Hyphenated 2", "WR")], 6.0, 6.0, 0.0, 4.2, -2.0, 6.2, "you",
                      "A round-4 pick for a rental."),
            ]},
        ],
        "ideas": [
            {**offer([pl("7", "Late Golf", "RB")], [pl("x4", "Christopher Longname-Hyphenated 4", "K"), pick(8)],
                     2.2, 0.9, 1.3, 2.0, 2.4, -0.4, "even", "You have RB depth; they need a back for the bye in Week 14."),
             "partner": {"roster": 3, "name": owners[1]}},
            {**offer([pl("3", "Trey Charlie", "WR")], [pl("x1", "Christopher Longname-Hyphenated 1", "RB")],
                     3.5, 3.5, 0.0, 1.1, 1.1, 0.0, "you", "Both teams fill a need."), "partner": {"roster": 2, "name": "Hail Murray"}},
        ],
        "past_trades": [
            {"season": 2025, "week": 9, "teams": ["Skattle Ranch", "Hail Murray"],
             "summary": "Skattle Ranch got a WR1 for a round-3 pick and a backup RB.", "verdict": "Favoured Skattle Ranch by 11.2"},
            {"season": 2024, "week": 4, "teams": "Team Three ↔ Questionable at Best", "summary": "Two-for-one RB swap.", "verdict": "Even"}],
        "notes": ["The chart updates every build: this season's values come from the rest-of-season projections, keeper values from next season's projection.",
                  "Picks are valued from this league's 2023-26 drafts."],
    }


def draft_block(n: int = 60) -> dict:
    """A board.draft (scripts/draft_board.py, reports/draft_board_build.md): n players listed in ADP order (the
    page re-orders them by expert rank), two other teams' likely keepers and mine, my picks 1.05, 2.08 (my keeper)
    and 4.08 with no third-round pick, expert ranks well away from the ADP rank for two of them, three players
    with no expert rank (they follow the ranked ones in ADP order), one with no number of ours and one we
    don't value."""
    pos = ["RB", "WR", "WR", "RB", "QB", "TE", "WR", "RB", "K", "DEF"]
    players = []
    for i in range(n):
        p = {"id": f"d{i}", "name": f"Draftee Number{i}", "pos": pos[i % 10], "team": "KC", "adp": round(1.3 + i * 1.07, 1),
             "adp_rank": i + 1, "xr": max(1, i + (i % 3)), "xr_pos": f"{pos[i % 10]}{i // 10 + 1}",
             "ours": {"proj_pts": 250.0 - i, "par": 120.0 - i, "sd": 40.0, "rank": i + 1, "pos_rank": f"{pos[i % 10]}{i // 10 + 1}"}}
        players.append(p)
    players[2].update(xr=30)                                      # experts 27 spots lower than the drafters
    players[25].update(xr=9)                                      # and 17 higher
    players[3]["ours"].update(rank=40)                            # we have him 36 spots lower
    players[5]["ours"] = {"none": "No 2026 games: no number until he plays"}
    players[6].pop("ours")
    for i in (6, 15, 40):                                         # no expert rank: after every ranked player
        players[i].pop("xr"); players[i].pop("xr_pos")
    players[12]["name"] = "Christopher Rodriguez-Washington III"
    keep = lambda rid, team, rnd, pick, me=False: {  # noqa: E731
        "roster_id": rid, "team": team, "round": rnd, "cost_round": rnd, "pick": pick, "me": me,
        "label": f"Your keeper · rd {rnd}" if me else f"Likely keeper · {team} · rd {rnd}"}
    long_team = "Gridiron Gurus of the Greater Johannesburg Metropolitan Area"
    players[9]["keeper"] = keep(4, "Skattle Ranch", 5, "5.09")
    players[30]["keeper"] = keep(3, long_team, 6, "6.03")
    players[33]["keeper"] = keep(1, "Questionable at Best", 2, "2.08", me=True)
    return {
        "season": 2027,
        "adp": {"source": "Sleeper", "list": "PPR ADP", "updated": "2026-12-07T08:51:00Z", "fetched_at": "2026-12-07T09:00:00Z", "n": n},
        "experts": {"source": "FantasyPros via DynastyProcess", "list": "dynasty",
                    "label": "FantasyPros dynasty overall (no redraft list yet)", "scrape_date": "2026-12-04", "matched": n - 1},
        "order": {"basis": "standings", "after_week": 12, "my_slot": 5, "rounds": 14, "type": "snake", "illustrative": True,
                  "note": "Projected from the standings after Week 12", "slots": []},
        "my_picks": [{"overall": 5, "round": 1, "label": "1.05", "after": 4, "likely": ["d4", "d5", "d6"]},
                     {"overall": 20, "round": 2, "label": "2.08", "after": 19, "keeper": "d33"},
                     {"overall": 44, "round": 4, "label": "4.08", "after": 40, "likely": ["d43", "d44", "d45"]},
                     {"overall": 53, "round": 5, "label": "5.05", "after": 48, "likely": ["d51", "d52", "d53"]}],
        "no_pick_rounds": [3, 6],
        "keepers": [], "players": players}


def live_wrap_block(week: int = 13) -> dict:
    """A board.wrap.live (scripts/wrap_live.py, reports/wrap_live_build.md) from the real Week 13: an early window
    mostly done, a late window under way, Monday night to come; a hurt quarterback, a receiver who beat his ceiling,
    a starter who didn't play, one with no number from us before kickoff, and a bench quarterback."""
    rng = lambda m: {"p10": round(m * .3, 1), "p25": round(m * .6, 1), "p50": m, "p75": round(m * 1.5, 1), "p90": round(m * 2.0, 1)}  # noqa: E731
    st = lambda k, label, exp, act, gap=None, imp=0.0, fmt="n0": {"k": k, "label": label, "exp": exp, "act": act, "fmt": fmt, "gap": gap, "impact": imp}  # noqa: E731

    def pl(i, name, pos, team, started, win, state, pts, pre, verdict=None, band=None, played=True, driver=None, stats=(), hurt=False, sugg="start", slot=None):
        return {"id": i, "name": name, "pos": pos, "team": team, "started": started, "slot": slot or (pos if started else "BN"),
                "state": state, "kickoff_utc": win, "window": win, "pts": pts, "played": played if state != "to come" else None,
                "pre": {"exp_pts": pre, "healthy_pts": pre, "mean_pts": pre, "p_play": 1.0, "range": rng(pre) if pre is not None else None,
                        "suggested": sugg if pre is not None else None, "source": "ledger" if pre is not None else None},
                "verdict": verdict, "band": band, "hurt": hurt, "driver": driver, "stats": list(stats)}

    E, Lt, M = "2026-12-06T18:00:00Z", "2026-12-06T21:05:00Z", "2026-12-08T01:15:00Z"
    drv = lambda k, label, gap, why, reason="stat": {"k": k, "label": label, "gap": gap, "reason": reason, "why": why}  # noqa: E731
    players = [
        pl("11620", "Rome Odunze", "WR", "CHI", True, E, "final", 33.9, 11.6, "over", None,
           driver=drv("td", "2 TDs", "up", "2 TDs against the 0.3 we expected."),
           stats=[st("snap", "Snaps", .912, .719, "down", -2.5, "pct"), st("tgt", "Targets", 6, 7, None, 1.7), st("td", "TDs", .3, 2, "up", 10.2)]),
        pl("9001", "Jayden Daniels", "QB", "WAS", True, E, "final", -0.6, 17.1, "under", None, hurt=True,
           driver=drv("snap", "9 snaps", "down", "Hurt on his 9th snap (ankle). Not knowable before kickoff.", "hurt"),
           stats=[st("snap", "Snaps", .9, .17, "down", -12.0, "pct")]),
        pl("9002", "Caleb Williams", "QB", "CHI", False, E, "final", 30.2, 16.2, "hit", "edge",
           driver=drv("td", "3 passing TDs", "up", "Three passing touchdowns against the 1.5 he averages."), stats=[st("td", "TDs", 1.5, 3, "up", 6.0)], sugg="start"),
        pl("9003", "Ladd McConkey", "WR", "LAC", True, E, "final", 17.2, 7.6, "hit", "edge",
           driver=drv("tgt", "9 targets", "up", "9 targets against the 6 we expected."), stats=[st("tgt", "Targets", 6, 9, "up", 3.0)], sugg="bench"),
        pl("9004", "Travis Etienne Jr.", "RB", "NO", True, E, "final", 13.4, 8.5, "hit", "middle",
           driver=drv("car", "17 carries", "up", "17 carries against the 6 we expected.", "stat"), stats=[st("car", "Carries", 6, 17, "up", 5.5)], sugg="bench"),
        pl("9005", "Tampa Bay Buccaneers", "DEF", "TB", True, E, "final", 12.0, 8.8, "hit", "middle",
           driver=drv("pts_allow", "12 points allowed", "down", "12 points allowed against the 21 we expected."),
           stats=[st("pts_allow", "Points allowed", 21, 12, "down", 2.2)]),
        pl("9006", "Jake Bates", "K", "DET", True, E, "final", 7.0, 8.3, "hit", "middle"),
        pl("9007", "Chig Okonkwo", "TE", "WAS", True, E, "final", 3.2, 7.8, "hit", "edge"),
        pl("9008", "Rookie Nobody", "WR", "NYJ", True, E, "final", 0.0, 6.0, None, None, played=False),
        pl("9009", "Chase Brown", "RB", "CIN", False, E, "final", 10.3, 12.3, "hit", "middle", sugg="start",
           driver=drv("car", "4 carries", "down", "4 carries against the 12 we expected."), stats=[st("car", "Carries", 12, 4, "down", -4.0)]),
        pl("9010", "DeVonta Smith", "WR", "PHI", True, Lt, "live", 9.0, 13.4),
        pl("9011", "Unknown Newcomer", "TE", "PHI", True, E, "final", 2.0, None, played=True),
        pl("9012", "George Pickens", "WR", "DAL", True, M, "to come", None, 13.4),
    ]
    opp = [{"id": "o1", "name": "George Kittle", "pos": "TE", "team": "SF", "state": "final", "window": E, "kickoff_utc": E, "pts": 15.8, "exp": 9.0},
           {"id": "o2", "name": "Tee Robinson", "pos": "RB", "team": "CIN", "state": "final", "window": E, "kickoff_utc": E, "pts": 15.2, "exp": 9.0},
           {"id": "o3", "name": "Joe Burrow", "pos": "QB", "team": "CIN", "state": "final", "window": E, "kickoff_utc": E, "pts": 5.2, "exp": 18.0},
           {"id": "o4", "name": "Dalton Swift", "pos": "RB", "team": "PHI", "state": "final", "window": E, "kickoff_utc": E, "pts": 3.5, "exp": 12.0},
           {"id": "o5", "name": "Bass", "pos": "K", "team": "PHI", "state": "live", "window": Lt, "kickoff_utc": Lt, "pts": 7.0, "exp": 8.0}]
    return {"season": 2026, "week": week, "as_of": "2026-12-07T23:14:00Z",
            "matchup": {"me": 112.1, "them": 63.7, "opponent": "O-Bijan Kenobi", "opponent_roster_id": 4, "me_exp": 115.7, "them_exp": 125.5,
                        "state": "leading", "my_left": ["Pickens"], "their_left": [], "win_prob_before": 0.39, "win_prob_now": 0.999, "beat_median_now": 0.7},
            "median": {"rank": 6, "teams": 12, "above": True, "points": 112.1, "cut_points": 103.1, "margin": 9.0, "my_left": 1, "table": []},
            "windows": [
                {"key": E, "label": "Sun 20:00", "name": "Early games", "kickoff_utc": E, "state": "final", "me": 86.1, "them": 56.7, "me_exp": 69.7, "them_exp": 106.3,
                 "cum_me": 86.1, "cum_them": 56.7, "cum_me_exp": 69.7, "cum_them_exp": 106.3, "net": 29.4, "mine": [p["id"] for p in players if p["window"] == E and p["started"]], "theirs": ["o1", "o2", "o3", "o4"]},
                {"key": Lt, "label": "Sun 23:05", "name": "Late games", "kickoff_utc": Lt, "state": "live", "me": 11.0, "them": 7.0, "me_exp": 13.4, "them_exp": 8.0,
                 "cum_me": 97.1, "cum_them": 63.7, "cum_me_exp": 83.1, "cum_them_exp": 114.3, "net": 4.0, "mine": ["9010"], "theirs": ["o5"]},
                {"key": M, "label": "Tue 03:15", "name": "Monday night", "kickoff_utc": M, "state": "to come", "me": 0.0, "them": 0.0, "me_exp": 13.4, "them_exp": 0.0,
                 "cum_me": 97.1, "cum_them": 63.7, "cum_me_exp": 96.5, "cum_them_exp": 114.3, "net": 0.0, "mine": ["9012"], "theirs": []}],
            "players": players, "opponent_players": opp,
            "metrics": [{"k": "snap", "label": "Snaps", "hit": 6, "n": 7, "miss_n": 1, "misses": [{"id": "11620", "name": "Rome Odunze", "gap": "down", "impact": -2.5}]},
                        {"k": "tgt", "label": "Targets", "hit": 2, "n": 8, "miss_n": 6, "misses": [{"id": "9003", "name": "Ladd McConkey", "gap": "up", "impact": 3.0}] + [
                            {"id": f"t{i}", "name": nm, "gap": "up", "impact": 1.0} for i, nm in enumerate(["Aa Ant", "Bo Bee", "Cy Cat", "Di Dog", "Ed Elk"])]},
                        {"k": "car", "label": "Carries", "hit": 0, "n": 2, "miss_n": 1, "misses": [{"id": "9004", "name": "Travis Etienne Jr.", "gap": "up", "impact": 7.0}]}],
            "range_hits": {"hit": 6, "n": 8, "middle": 3, "over": 1, "under": 1},
            "swing": None, "swings": [],
            "lineup": {"yours": 102.1, "ours": 92.8, "net": 9.3, "followed": 4, "known": True, "starters": 9,
                       "changes": [{"slot": "FLEX", "started": "9004", "started_name": "Travis Etienne Jr.", "started_pts": 13.4, "instead_of": "9009",
                                    "instead_of_name": "Chase Brown", "instead_of_pts": 10.3, "gain": 3.1, "state": "final"},
                                   {"slot": "FLEX", "started": "9010", "started_name": "DeVonta Smith", "started_pts": 9.0, "instead_of": "9013",
                                    "instead_of_name": "Some Bench", "instead_of_pts": None, "gain": None, "state": "live"}]}}


def start_sit_block(week: int) -> dict:
    """A Start/Sit section (scripts/start_sit.py schema) for the page tests: valued, tied, ruled-out, bye and
    no-projection rows, a QB (no shared slot with a WR), a pair of games under way, and an accented name.
    Each row is the player's next game still to play (owner, 14 Dec 2026): Moved Fred's game this week was over when
    the build ran (wk = next week, gn); Clock Carl's ended after the build (the page's clock moves him, from nx); Next
    None's ended too, with no next-week number. The board's generated_at is 6 hours ago (ss_board)."""
    now = datetime.now(timezone.utc)
    z = lambda d: d.strftime("%Y-%m-%dT%H:%M:%SZ")  # noqa: E731
    live_ko, over_ko = z(now - timedelta(hours=1)), z(now - timedelta(hours=5))

    def R(i, n, p, t, v, **k):
        d = {"id": i, "n": n, "p": p, "t": t, "o": "fa", "v": v}
        d.update(k)
        return d
    return {
        "week": week, "slots": ["QB", "RB", "WR", "WR", "TE", "FLEX", "FLEX", "K", "DEF"],
        "ps": {"QB": ["QB"], "RB": ["RB", "FLEX"], "WR": ["WR", "FLEX"], "TE": ["TE", "FLEX"], "K": ["K"], "DEF": ["DEF"]},
        "g": {"AAA": {"op": "BBB", "ko": "2099-10-11T17:00:00Z", "spr": 6.5, "tot": 48.5, "imp": 27.5, "wx": {"f": 54, "w": 12, "r": 1.2}},
              "BBB": {"op": "@AAA", "ko": "2099-10-11T17:00:00Z", "spr": -6.5, "tot": 48.5, "imp": 21.0, "wx": {"f": 54, "w": 12, "r": 1.2}},
              "CCC": {"op": "DDD", "ko": live_ko, "spr": 3.0, "tot": 41.5, "imp": 22.3, "wx": {"rf": "dome"}},
              "DDD": {"op": "@CCC", "ko": live_ko, "spr": -3.0, "tot": 41.5, "imp": 19.3, "wx": {"w": 9, "r": 0.4}},
              "FFF": {"op": "GGG", "ko": over_ko, "spr": 1.0, "tot": 40.0, "imp": 20.5},
              "GGG": {"op": "@FFF", "ko": over_ko, "spr": -1.0, "tot": 40.0, "imp": 19.5}},
        "wn": week + 1,
        "gn": {"EEE": {"op": "DAL", "ko": "2099-10-18T17:00:00Z", "spr": -2.5, "tot": 45.0, "imp": 21.3, "px": 1},
               "FFF": {"op": "@HHH", "ko": "2099-10-18T17:00:00Z", "spr": 4.0, "tot": 47.0, "imp": 25.5},
               "GGG": {"op": "III", "ko": "2099-10-18T17:00:00Z"}},
        "rows": [
            R("1", "Amon-Ra St. Brown", "WR", "AAA", 14.2, h=14.2, pp=1, r=[6.1, 13.8, 24.0], sh=0.27, s4=0.31, sn=0.88, l3=17.7),
            R("2", "José Ramírez", "WR", "BBB", 11.4, d=1, pp=0.7, st="Questionable", bp="Hamstring", r=[0, 9, 20], sh=0.19, s4=0.22, sn=0.74),
            R("3", "Tie Guy", "RB", "AAA", 11.4, r=[4, 10, 19]),
            R("4", "Out Man", "TE", "AAA", 0, why="ruled out", x=1),
            R("5", "No Proj", "TE", "BBB", None, why="no projection", x=1),
            R("6", "Bye Man", "RB", "ZZZ", None, why="on bye", x=1),
            R("7", "Pat Quarterback", "QB", "AAA", 18.0, r=[8, 17, 29], sn=1.0, l3=21.4, at=33.7, ca=4.0),
            R("14", "Rush Rob", "RB", "AAA", 9.9, r=[3, 9, 18], sh=0.08, s4=0.1, cs=0.61, sn=0.7, l3=13.6),
            R("8", "Locked Lou", "WR", "CCC", 9.0, lk=1, gs="live", pts=12.3, r=[3, 8, 16], nx={"v": 9.5, "h": 9.5, "pp": 1, "r": [3, 9, 17]}),
            R("9", "Locked Max", "RB", "DDD", 7.0, lk=1, gs="live", pts=20.5, r=[2, 6, 14]),
            # this week's game over when the build ran: next week's game and number (scripts/start_sit.py)
            R("15", "Moved Fred", "WR", "EEE", 13.0, h=13.0, pp=1, wk=week + 1, wp=21.4, r=[4, 12, 23], sh=0.22),
            # this week's game ended after the build: the page's clock moves him to next week (nx)
            R("16", "Clock Carl", "WR", "FFF", 10.0, h=10.0, pp=1, r=[3, 10, 18], nx={"v": 8.0, "h": 8.0, "pp": 1, "r": [2, 8, 15]}),
            R("17", "Next None", "WR", "GGG", 6.0, h=6.0, pp=1, r=[1, 6, 12]),
            R("10", "Low Wide", "WR", "BBB", 8.5, r=[2, 8, 15]),
            R("11", "Another Out", "WR", "AAA", 0, why="ruled out", x=1),
            # Doubtful: a number, but the lineup won't start him (x); he loses to anyone it would start
            R("12", "Doubt Dan", "WR", "BBB", 15.5, h=31.0, pp=0.5, d=1, x=1, st="Doubtful", bp="Ankle", r=[0, 10, 30]),
            # released: no NFL team, so no game; not a bye
            R("13", "Cut Carl", "RB", None, None, why="no team", x=1),
        ],
    }


def ss_pairs(week: int) -> list:
    """SS_PAIRS plus the next-game pairs, whose labels name the weeks."""
    nw = week + 1
    return SS_PAIRS + [
        {"a": "15", "b": "1", "win": "b", "aText": [f"Week {nw} vs DAL", f"Week {week}: 21.4 pts", "13.0"], "aNotText": ["Final", "so far"],
         "notes": [f"Different weeks: Amon-Ra St. Brown plays Week {week} (", f"Moved Fred's next game is Week {nw}."]},
        {"a": "16", "b": "1", "win": "b", "aText": [f"Week {nw} @ HHH", "8.0"], "aNotText": ["vs GGG", "10.0", "Final"],
         "notes": [f"Clock Carl's next game is Week {nw}."]},
        {"a": "15", "b": "16", "win": "a", "notNotes": ["Different weeks"]},
        {"a": "17", "b": "1", "win": None, "aText": [f"Week {nw}"], "aNotText": ["@FFF", "6.0"], "notes": [f"No projection yet for Next None in Week {nw}"]},
        {"a": "8", "b": "15", "win": "b", "notes": [f"Different weeks: Locked Lou is playing Week {week} now, Moved Fred's next game is Week {nw}."]},
    ]


def ss_expect(week: int) -> dict:
    return {"startSit": {"pairs": ss_pairs(week)}}


SS_PAIRS = [
    {"a": "1", "b": "2", "win": "a", "shot": "two", "aText": ["14.2", "Favoured by 6.5", "Over/Under48.5", "Team total27.5", "54°F · wind 12 mph · rain 1.2 mm", "Target share31%", "Snap share88%", "Last 3 games17.7 pts", "AAA | WR"],
     "bText": ["70% to play", "Questionable (Hamstring)", "+6.5 underdog", "Team total21.0", "Target share22%", "Last 3 games–"], "bNotText": ["2099", "Oct", "SAST"], "aNotText": ["2099", "Oct", "SAST"], "notNotes": ["Too close"]},
    {"a": "14", "b": "7", "win": "b", "aText": ["Carry share61%", "Target share10%"], "bText": ["Passes / runs a game33.7 / 4.0", "Last 3 games21.4 pts"], "notes": ["They can't fill the same lineup spot in this league"]},
    {"a": "2", "b": "1", "win": "b", "notNotes": ["Too close"]},
    {"a": "3", "b": "2", "win": None, "notes": ["Too close to call"]},
    {"a": "4", "b": "3", "win": "b", "notes": ["Out Man is ruled out"]},
    {"a": "5", "b": "1", "win": None, "notes": ["No projection for No Proj this week"]},
    # A bye has no next game to name: no "Different weeks" line naming one (review, 14 Dec 2026)
    {"a": "6", "b": "1", "win": None, "notes": ["Bye Man is on bye"], "notNotes": ["Different weeks"]},
    {"a": "4", "b": "11", "win": None, "notes": ["Out Man is ruled out", "Another Out is ruled out"]},
    {"a": "7", "b": "1", "win": "a", "notes": ["They can't fill the same lineup spot in this league"]},
    {"a": "10", "b": "1", "win": "b", "notNotes": ["They can't fill"]},
    {"a": "12", "b": "1", "win": "b", "notes": ["Doubt Dan is Doubtful"]},
    {"a": "12", "b": "4", "win": "a", "notes": ["Out Man is ruled out"]},
    {"a": "13", "b": "1", "win": None, "notes": ["Cut Carl isn't on a team"], "aNotText": ["Bye week"]},
    {"a": "8", "b": "9", "win": "a", "notes": ["Both games have started"], "aText": ["12.3 so far", "Game on", "Dome", "Favoured by 3.0"], "bText": ["20.5 so far", "+3.0 underdog", "wind 9 mph", "rain 0.4 mm"], "aNotText": ["2020", "SAST"], "bNotText": ["°F", "NaN", "snow"]},
]
SS_EXPECT = {"startSit": {"pairs": SS_PAIRS}}


class PageWords(unittest.TestCase):
    """Words the page can draw, read from index.html with its comments taken out (no browser needed)."""

    @staticmethod
    def drawable() -> str:
        import re
        src = (ROOT / "index.html").read_text()
        src = re.sub(r"<!--.*?-->", " ", src, flags=re.S)
        src = re.sub(r"/\*.*?\*/", " ", src, flags=re.S)
        return re.sub(r"(^|[\s;,(){}])//[^\n]*", r"\1", src, flags=re.M)

    def test_no_page_text_says_the_owners(self):
        """Board parity test 15 (owner, 29 Dec 2026: "Other teams' boars should look the same as mine"): no string the
        page can draw says "the owner's", "once a day" or "few hours older" (rows 4 and 5: reasonText, openTeams)."""
        text = self.drawable().lower().replace("\u2019", "'")
        for w in ("the owner's", "once a day", "few hours older"):
            hits = [ln.strip()[:120] for ln in text.splitlines() if w in ln]
            self.assertEqual(hits, [], w)


class Page(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not _browser_ready():
            if os.environ.get("REQUIRE_BROWSER") == "1":
                raise RuntimeError("Node + Playwright are required for the page smoke test")
            raise unittest.SkipTest("Node + Playwright not installed")

    def test_a_free_agent_qb_renders_in_best_adds_and_your_moves(self):
        """BACKLOG M4: a free-agent QB as the top Best adds row and the plan's step (my QB ruled out
        for good). The smoke rules hold (44px, 140 characters, no "slot", schedule tags) and the row
        shows no receiver-only tile."""
        import test_waivers_qb as TQ
        b = TQ.board(my_out=True, full=True)
        self.assertEqual(b["waivers"]["targets"][0]["pos"], "QB")
        self.assertEqual(b["waivers"]["plan"]["steps"][0]["add"]["pos"], "QB")
        # smoke.mjs: no QB Best adds row carries a "Target share L4" tile, and at least one QB row was checked.
        self.assertIsNone(b["waivers"]["targets"][0]["share_l4"])
        self.render(b, "fa-qb", {"qbRows": 1})

    @staticmethod
    def as_built(board: dict, stamp: bool = True) -> dict:
        """The build's last word on each player (model.stamp_in_doubt: players[].in_doubt from
        status.in_doubt), so a fixture edited after build_board (a new p_play or listing) carries the
        flag the build would write. stamp=False keeps the fixture's own flags (the page must read them).
        board.score always (stamp or not; a board without the field stays without): my side recomputed from the edited rows by the build's own function
        (team_score.board_score), the opponent's keys kept as the fixture wrote them."""
        if isinstance(board, dict):
            if stamp:
                from model import stamp_in_doubt
                stamp_in_doubt(board.get("players"))
            sc = board.get("score")
            if isinstance(sc, dict):
                import team_score
                mine = {k: v for k, v in team_score.board_score(board).items() if not k.endswith("_them") and k != "them"}
                theirs = {k: sc[k] for k in ("them", "left_them", "rows_them", "played_them") if k in sc}
                board["score"] = {**mine, **theirs, "final": not mine["left_me"] and not sc.get("left_them")}
        return board

    def render(self, board: dict, label: str, expect: dict | None = None, extra: dict | None = None,
               stamp: bool = True) -> None:
        """extra: more files under data/ (e.g. "teams.json", "boards/4.json") as JSON-able objects."""
        self.as_built(board, stamp)
        for obj in (extra or {}).values():
            self.as_built(obj, stamp)
        with tempfile.TemporaryDirectory() as site:
            shutil.copy(ROOT / "index.html", site)
            (Path(site) / "data").mkdir()
            (Path(site) / "data" / "board.json").write_text(json.dumps(board))
            for rel, obj in (extra or {}).items():
                f = Path(site) / "data" / rel
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_text(json.dumps(obj))
            out = subprocess.run(["node", str(ROOT / "tests" / "smoke.mjs"), site, label, json.dumps(expect or {})],
                                 cwd=ROOT, capture_output=True, text=True, timeout=120)
            self.assertEqual(out.returncode, 0, out.stderr or out.stdout)

    def test_good_stashes_render(self):
        """Good stashes (owner, 16 Dec 2026): the fold renders from waivers.good_stashes, at most 5 rows. Owner, 24 Dec
        2026 ("Good stashes spacing is wrong"): the Waivers row layout at 360x640 and 390x664 (padding inside the card,
        the number on the name's line and stated once, 44px rows, a divider), the line "<Lead>'s backup, if he sits",
        and a stash sharing his lead's surname reads the lead's fuller name. Breaks: the old line with the number, the
        lead named by surname alone, the old flush markup."""
        b = build_board(fixtures.inputs())
        rows = [{"id": str(900 + i), "name": f"Stash Player{i}", "pos": "RB", "team": "AAA", "behind": f"Lead{i}",
                 "if_starter": 12.0 - i, "reason": f"Lead{i}'s backup, if he sits"} for i in range(6)]
        rows[1].update(name="Brian Robinson Jr.", behind="Bijan Robinson", reason="Bijan Robinson's backup, if he sits")
        rows[2].update(name="Christopher Rodriguez-Washington III")      # a long name still keeps the number on his line
        b.setdefault("waivers", {})["good_stashes"] = rows
        self.render(b, "good-stashes", {"firstScreen": {}, "views": [["waivers", ["Good stashes"]]]})
        html = Path(ROOT / "index.html").read_text()
        self.assertIn("goodStashCard(w)", html)
        self.assertIn(".slice(0, 5)", html.split("function goodStashCard", 1)[1].split("}", 1)[0])
        old = copy.deepcopy(b)                                   # the old line repeats the number
        for r in old["waivers"]["good_stashes"]:
            r["reason"] = f"{r['behind']}'s backup: {r['if_starter']:.1f} a week if he sits"
        out = self.run_smoke(old, "good-stashes old words")
        self.assertNotEqual(out.returncode, 0, "the number stated twice passed")
        self.assertIn("states its number", out.stderr + out.stdout)
        own = copy.deepcopy(b)                                   # "Robinson's backup" under Brian Robinson Jr.
        own["waivers"]["good_stashes"][1].update(behind="Robinson", reason="Robinson's backup, if he sits")
        out = self.run_smoke(own, "good-stashes own surname")
        self.assertNotEqual(out.returncode, 0, "a stash named as his own lead passed")
        self.assertIn("names himself as the lead", out.stderr + out.stdout)
        out = self.run_smoke(b, "good-stashes flush rows", {"firstScreen": {}}, page=lambda h: h.replace(
            '<div class="row static noslot" data-gstash="${esc(r.id)}"><span class="who"><span class="nm one">',
            '<div class="row" data-gstash="${esc(r.id)}"><span class="who" style="display:block"><span class="nm one">'))
        self.assertNotEqual(out.returncode, 0, "the flush rows passed")
        self.assertIn("off the name's line", out.stderr + out.stdout)

    def test_mate_out_card(self):
        """Teammate out (owner, 24 Dec 2026): waivers.mate_out renders as a closed fold "Teammate out (N)" right after
        Players to gamble on, each row in the Good stashes row layout (same classes, computed padding and grid), the
        number once on the name's line and none after his kickoff, no "start"/"slot"/"if he plays", lines within the
        cap, nobody also in Players to gamble on, at 360x640 and 390x664; no card when there are no rows. Breaks: the
        card open, the number stated twice, a row repeated in the gamble list, a card with no rows."""
        b = build_board(fixtures.inputs())
        w = b.setdefault("waivers", {})
        w["good_stashes"] = [{"id": "950", "name": "Stash Player", "pos": "RB", "team": "AAA", "behind": "Lead",
                              "if_starter": 9.0, "reason": "Lead's backup, if he sits"}]
        mk = lambda pid, name, pos, mate, tw, line, played=False: {  # noqa: E731
            "player_id": pid, "name": name, "pos": pos, "team": "AAA", "this_week": None if played else tw,
            "this_week_played": played, "kickoff_utc": None, "mate": {"name": mate, "share": 0.3, "status": "out"},
            "since": 1, "rate": 0.6, "n": 354, "line": line, "likely": pos != "RB"}
        w["mate_out"] = [
            mk("960", "Malik Washington", "WR", "Parker Washington", 7.4, "Parker Washington out · beats our number 60% of the time"),
            mk("961", "Christopher Rodriguez-Washin", "TE", "Lead Tight", 5.1, "Tight out · beats our number 54% of the time"),
            mk("962", "Kicked Off", "RB", "Lead Back", 6.0, "Back out · beats our number 53% of the time", played=True)]
        w["mate_out_likely"] = {"REC": True, "RB": False}
        self.render(b, "teammate-out", {"firstScreen": {}, "views": [["waivers", ["Teammate out", "Good stashes"]]]})
        html = Path(ROOT / "index.html").read_text()
        self.assertIn("spikesCard(w) + mateOutCard(w)", html)
        card = html.split("function mateOutCard", 1)[1].split("\n}\n", 1)[0]
        self.assertNotRegex(card.lower(), r"\bstart")
        self.assertIn('"vs our number"', card)                       # an RB row present: no "likely" in the sub-label
        self.assertIn("R.every(r => r.likely === true)", card)      # every row's own cell must allow "likely"
        empty = copy.deepcopy(b)                                     # no rows: no card (smoke: a card with no rows fails)
        empty["waivers"]["mate_out"] = []
        self.render(empty, "teammate-out none", {"firstScreen": {}})
        out = self.run_smoke(b, "teammate-out open", {"firstScreen": {}}, page=lambda h: h.replace(
            "false, ' id=\"mateout\"'", "true, ' id=\"mateout\"'"))
        self.assertNotEqual(out.returncode, 0, "an open Teammate out card passed")
        self.assertIn("open by default", out.stderr + out.stdout)
        out = self.run_smoke(b, "teammate-out twice", {"firstScreen": {}}, page=lambda h: h.replace(
            '${esc(r.team || "")} · ${esc(r.line || "")}</span></span><span class="pts">${num(r)}',
            '${esc(r.team || "")} · ${esc(r.line || "")} ${num(r)}</span></span><span class="pts">${num(r)}'))
        self.assertNotEqual(out.returncode, 0, "the number stated twice passed")
        self.assertIn("states its number", out.stderr + out.stdout)
        dup = copy.deepcopy(b)                                       # the same player in both lists
        dup["waivers"]["spikes"] = [{"player_id": "960", "name": "Malik Washington", "pos": "WR", "team": "AAA",
                                     "codes": ["mate_out"], "why": "Washington is out", "rate": 0.65, "reasons": ["x"],
                                     "this_week": 7.4, "ros": 5.0, "key_mate_out": {"name": "Parker Washington", "share": 0.3}}]
        out = self.run_smoke(dup, "teammate-out both", {"firstScreen": {}})
        self.assertNotEqual(out.returncode, 0, "a player in both lists passed")
        self.assertIn("also in Players to gamble on", out.stderr + out.stdout)
        out = self.run_smoke(empty, "teammate-out empty card", {"firstScreen": {}}, page=lambda h: h.replace(
            "if (!R.length) return \"\";\n  noteOnce(\"Teammate out\"", "noteOnce(\"Teammate out\""))
        self.assertNotEqual(out.returncode, 0, "a card with no rows passed")
        self.assertIn("with no waivers.mate_out rows", out.stderr + out.stdout)

    def test_stash_next_block(self):
        """Stash for next week (owner, 23 Dec 2026): after Best adds, one line a row (week, reason, gain, bid), the
        drop one tap away, at most 3; a stash row isn't repeated in Best adds; no block when the list is empty."""
        b = build_board(fixtures.inputs())
        w = b.setdefault("waivers", {})
        tg = (w.get("targets") or [{}])[0]
        sid = str(tg.get("player_id") or "901")
        w["stash_next"] = [
            {"id": sid if i == 0 else str(901 + i), "name": f"Stashy {i}", "pos": "TE", "team": "NO", "week": b["week"] + 1,
             "gain": 3.5 + i, "reason": f"covers Mate{i}'s bye", "bid": 2 if i else None, "drop": {"id": "1", "name": "Dropme"}}
            for i in range(4)]
        self.render(b, "stash next", {
            "exact": {"#stashnext details.gbrow": 3},
            "text": {"#stashnext summary": [f"Week {b['week'] + 1}: covers Mate1's bye, +4.5", "$2", "Free"],
                     "#stashnext .gbody": ["Drop Dropme."]},
            **({"notext": {"#adds details.row summary": [tg["name"]]}} if tg.get("name") else {})})
        w["stash_next"] = []
        self.render(b, "stash next empty", {"exact": {"#stashnext": 0}})

    @staticmethod
    def reasons_board(final: bool = True) -> dict:
        """The fixture board, built as the season's last week when final (waivers.last_week patched to the fixture's
        week, so the build's own words are the final week's), with one demoted row in waivers.gamble (a copy of the
        first target, add_reason "Gamble", never in targets or the plan) and one block row with its reason."""
        import waivers
        if final:
            with mock.patch.object(waivers, "last_week", return_value=fixtures.WEEK):
                b = build_board(fixtures.inputs())
        else:
            b = build_board(fixtures.inputs())
        # Today's clock: the fixture's week is read as now (every ISO time moved by the same amount), so its games are
        # still to come and the rows are this week's, not kicked off.
        import re
        shift = datetime.now(timezone.utc) - timedelta(hours=1) - fixtures.inputs().now
        iso = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2})?Z$")

        def move(o):
            if isinstance(o, dict):
                return {k: move(v) for k, v in o.items()}
            if isinstance(o, list):
                return [move(v) for v in o]
            if isinstance(o, str) and iso.match(o):
                t = datetime.strptime(o.replace("Z", "") + ("" if o.count(":") == 2 else ":00"), "%Y-%m-%dT%H:%M:%S")
                return (t.replace(tzinfo=timezone.utc) + shift).strftime("%Y-%m-%dT%H:%M:%SZ")
            return o
        b = move(b)
        w = b["waivers"]
        assert w.get("final_week") is final, w.get("final_week")
        t0 = w["targets"][0]
        g = copy.deepcopy(t0)
        g.update(player_id="977", name="Gambler Gus", add_reason=dict(waivers.GAMBLE))
        w["gamble"] = [g]
        w["targets"].append(copy.deepcopy(g))    # an older board may still list him: the page keeps him out of Best adds
        drop = t0.get("drop") or {}
        w["blocks"] = [{"player_id": "978", "name": "Blocky Bo", "pos": "RB", "team": "NO", "bid": 1,
                        "mark": "Block: keeps Bo from Daybreakers", "drop": {"id": drop.get("player_id"), "name": drop.get("name")},
                        "add_reason": {"kind": "block", "text": "Blocks Daybreakers", "to": "to block Daybreakers"}}]
        return b

    def test_waiver_rows_lead_with_their_reason(self):
        """Owner, 1 Jan 2027 ("How is this a suggested waiver? This player would not start, would he? If he would, state
        that as the reason. Every waiver needs a reason. If no reason, it's a "gamble". Also, no more weeks after this
        one."): every Best adds row, Your moves step and block row opens with waivers.add_reason's text (smoke.mjs, on
        every board); the gamble row is under Players to gamble on, labelled Gamble, never a Best add; in the season's
        last week the Waivers view and its suggestions say no later week (no /wk, a week, rest of season, playoff,
        W18, Week 18), its tap tiles drop Rest of season/wk and Playoff avg, and the step reads this week's gain only."""
        b = self.reasons_board(final=True)
        t0, s0 = b["waivers"]["targets"][0], b["waivers"]["plan"]["steps"][0]
        self.render(b, "waiver reasons, final week", {
            "text": {"#adds details.row > summary .who > .meta": [t0["add_reason"]["text"], " this week"],
                     "#plan .rsnline": [s0["add_reason"]["text"] + " · " + f"+{s0['gain_week']:.1f} this week"],
                     "#spikes .gamble": ["Gambler Gus", "Gamble"], "#blocks .blockrow .meta": ["Blocks Daybreakers"]},
            "notext": {"#adds": ["Gambler Gus", "Rest of season/wk", "Playoff avg"], "#plan": ["/wk"]},
            "exact": {"#spikes .gamble": 1}})
        # An ordinary week keeps its rest-of-season words; the reason still leads and the gamble is still listed.
        b = self.reasons_board(final=False)
        t0 = b["waivers"]["targets"][0]
        self.render(b, "waiver reasons, a regular week", {
            "text": {"#adds details.row > summary .who > .meta": [t0["add_reason"]["text"], "/wk"], "#spikes .gamble": ["Gamble"]},
            "notext": {"#adds": ["Gambler Gus"]}})
        # A gamble with no spikes still shows the section.
        b["waivers"]["spikes"] = []
        self.render(b, "waiver reasons, gambles only", {"text": {"#spikes .gamble": ["Gambler Gus", "Gamble"]}})

    @staticmethod
    def gamble_target_board() -> dict:
        """The final-week reasons board with a gamble among waivers.targets (add_reason Gamble) and not in
        waivers.gamble: only Best adds' own filter (gambleIds reads the targets too) keeps it off that list."""
        import waivers
        b = Page.reasons_board(final=True)
        w = b["waivers"]
        g = copy.deepcopy(w["targets"][0])
        g.update(player_id="978", name="Target Gamby", add_reason=dict(waivers.GAMBLE))
        w["targets"].append(g)
        assert not any(str(x.get("player_id")) == "978" for x in w.get("gamble") or [])
        return b

    GAMBLE_FROM_TARGETS = ", ...(w.targets || []).filter(isGamble)"

    def test_best_adds_skip_a_gamble_in_targets(self):
        """Owner, 1 Jan 2027 ("If no reason, it's a \"gamble\""): a gamble row that reaches waivers.targets is never
        a Best add, even when waivers.gamble does not list it."""
        b = self.gamble_target_board()
        t0 = b["waivers"]["targets"][0]
        self.render(b, "gamble in targets, not a Best add", {
            "text": {"#adds details.row > summary .who > .meta": [t0["add_reason"]["text"]]},
            "notext": {"#adds": ["Target Gamby", "T. Gamby"]}})

    @on_purpose
    def test_best_adds_gamble_filter_is_load_bearing(self):
        """Dropping the targets' gambles from Best adds' gambleIds (Fable re-check batch A, mutant N3d') fails the
        smoke test."""
        html = (ROOT / "index.html").read_text()
        self.assertEqual(html.count(self.GAMBLE_FROM_TARGETS), 1)
        out = self.run_smoke(self.gamble_target_board(), "Best adds without the targets' gamble filter",
                             {"notext": {"#adds": ["Target Gamby", "T. Gamby"]}},
                             page=lambda h: h.replace(self.GAMBLE_FROM_TARGETS, "", 1))
        self.assertNotEqual(out.returncode, 0, "the smoke test passed Best adds listing a gamble from targets")

    def test_kdef_tables_list_only_reasoned_rows(self):
        """Owner, 1 Jan 2027 ("Every waiver needs a reason"): a K/DEF free agent with no reason (add_reason Gamble: he
        wouldn't start over mine) is never a table row; the tables list the reasoned ones and name the rest once,
        "Gamble: G. Kicky"."""
        import waivers
        b = self.reasons_board(final=True)
        k = b["waivers"].get("kicker") or {}
        self.assertTrue(k.get("stream"), "fixture board has no kicker stream")
        ok = copy.deepcopy(k["stream"][0])
        ok.update(player_id="981", name="Reason Rex", add_reason={"kind": "start_now", "text": "Starts at K over Mine",
                                                                  "to": "to start over Mine"})
        gam = copy.deepcopy(ok)
        gam.update(player_id="982", name="Gamble Kicky", add_reason=dict(waivers.GAMBLE))
        k["stream"], k["pivot"] = [ok, gam], [copy.deepcopy(gam)]
        self.render(b, "K/DEF gambles named, not listed", {
            "text": {"table.mini": ["Reason Rex", "Starts at K over Mine"], ".kdgam": ["Gamble: G. Kicky"]},
            "notext": {"table.mini": ["Gamble Kicky"]}})

    @on_purpose
    def test_waiver_reason_rules_are_load_bearing(self):
        """Deliberately breaking each rule fails the smoke test: the reason no longer leading a Best adds row, a gamble
        rendered as a Best add, and the final week's "/wk" back on a row."""
        html = (ROOT / "index.html").read_text()
        lead = "const rsn = addReason(x) && leadReason(x, r.gone);"
        self.assertEqual(html.count(lead), 1)
        gam = "const gambleIds = new Set("
        self.assertEqual(html.count(gam), 1)
        unit = 'unit: WK_UNIT(),'
        self.assertEqual(html.count(unit), 1)
        for name, page in (("reason not leading", lambda h: h.replace(lead, 'const rsn = "";', 1)),
                           ("gamble in Best adds", lambda h: h.replace(gam, "const gambleIds = new Set([]) || new Set(", 1)),
                           ("final week says /wk", lambda h: h.replace(unit, 'unit: "/wk",', 1))):
            out = self.run_smoke(self.reasons_board(final=True), name, {}, page=page)
            self.assertNotEqual(out.returncode, 0, f"{name}: the smoke test passed a deliberately broken page")

    def test_full_board(self):
        b = build_board(fixtures.inputs())
        b["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.render(b, "full", {"noLeague": True, "views": [["coming", ["What you need", "Week by week", "Playoff opponents"]]]})

    def test_build_warnings_only_in_how_this_works(self):
        """Owner, 14 Dec 2026: build warnings sit in How this works only, never as a banner on every view."""
        b = build_board(fixtures.inputs())
        b["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        b["warnings"] = ["Next Gen Stats: no update for 8 days (newest: Week 13)."]
        self.render(b, "warnings in how", {"exact": {"#build-warnings li": 1},
                                           "text": {"#build-warnings": ["Next Gen Stats: no update for 8 days"]},
                                           "notext": {"#alerts": ["Next Gen Stats", "of this build had a problem"]}})

    def test_matrix_board(self):
        """A board built with the decision matrix: factor tables, chance of
        playing and the "How players are ranked" card."""
        fake = {pid: {"healthy": 12.0, "p_play": 0.6 if pid == "6" else 1.0, "value": 12.0 * (0.6 if pid == "6" else 1.0),
                      "base": 10.0, "intercept": 9.0, "design": "every factor",
                      "factors": [{"factor": "sleeper", "label": "Sleeper projection", "value": 11.2, "points": 2.4},
                                  {"factor": "wind", "label": "Wind (mph)", "value": 14, "points": -0.6}]}
                for pid in fixtures.MY_ROSTER}
        summary = {"rows": 50000, "choice": {"WR": "all", "QB": "raw_sleeper"},
                   "importance": {"WR": {"design": "every factor; RB/WR/TE share one model",
                                         "factors": [{"factor": "sleeper", "label": "Sleeper projection", "points_per_sd": 3.1}]},
                                  "QB": {"design": "Sleeper's projection as is", "factors": []}}}
        inp = fixtures.inputs()
        inp.matrix = object()
        inp.signals = {"experts": {"1": {"weekly": "WR12", "ros": "WR15", "dynasty": "WR20"}}, "trending": {"20": 4100}}
        inp.wrap = json.loads((ROOT / "tests" / "data" / "wrap_week10.json").read_text())
        # Player review (wrap.review): expected vs actual by stat group on a receiver.
        inp.wrap["players"][3]["review"] = [
            {"k": "Snaps", "exp": 0.81, "act": 0.64, "fmt": "pct", "gap": "down"},
            {"k": "Targets", "exp": 7.4, "act": 11, "fmt": "n1", "gap": "up"},
            {"k": "Receptions", "exp": 4.9, "act": 8, "fmt": "n1", "gap": "up"},
            {"k": "Catch rate", "exp": 0.66, "act": 0.73, "fmt": "pct", "gap": None},
            {"k": "Yards per target", "exp": 8.1, "act": 10.2, "fmt": "n1", "gap": "up"},
            {"k": "TDs", "exp": 0.4, "act": 0, "fmt": "n1", "gap": None},
            {"k": "Points", "exp": 12.0, "act": 19.2, "fmt": "n1", "gap": "up"}]
        inp.wrap["challengers"] = {
            "season": 2026, "week": 10, "rule": {"se_threshold": 2.0, "watch_z": 1.5, "hold_z": 1.0, "min_gain_pct": 0.5,
                                                 "realised": {"2-SE": 0.69, "small win": 0.15, "sound": 0.16}, "min_seasons": 4,
                                                 "min_weeks": 4, "recent_weeks": 4},
            "champions": {"QB": "raw_sleeper", "RB": "sleeper", "WR": "all", "TE": "raw_sleeper", "K": "raw_model", "DEF": "own"},
            "promotions": [{"pos": "TE", "from": "raw_sleeper", "to": "own_split", "path": "small win",
                            "text": "TE: add split (small win path): expect +0.05% of the error a season (measured +0.33%)."}],
            "table": [{"pos": "TE", "challenger": "own_split", "gain_pct": 3.7, "se_pct": 1.2, "z": 3.1, "last4_gain_pct": 2.0,
                       "eligible": True, "watch": True},
                      {"pos": "WR", "challenger": "all+form_against_a_very_long_matchup_name", "gain_pct": 0.4, "se_pct": 0.3,
                       "z": 1.3, "last4_gain_pct": -0.2, "eligible": False, "watch": True},
                      {"pos": "RB", "challenger": "sleeper+trend", "gain_pct": -0.1, "se_pct": 0.2, "z": -0.5,
                       "last4_gain_pct": None, "eligible": False, "watch": False}]}
        with mock.patch("matrix.live", return_value=(fake, summary)):
            b = build_board(inp)
        # expert ranks in the signals never reach the board (owner, 5 Dec 2026)
        self.assertFalse([p["id"] for p in b["players"] if "experts" in p])
        self.assertNotIn("WR12", json.dumps(b))
        b["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.render(b, "matrix + wrap", {"views": [["wrap", ["Player review", "Scorecard", "Challengers", "Model suggestions"]]],
                                         "text": {"#wrap #review": ["player review", "Targets", "Yards per target", "Catch rate"],
                                                  "#about": ["How players are ranked", "Accuracy against Sleeper"]},
                                         "notext": {"#wrap": ["Sleeper error"]}})

    def practice_board(self):
        b = build_board(fixtures.inputs())
        b["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        live = [p for p in b["players"] if p.get("exp_pts") is not None and not p.get("bye") and p["pos"] != "DEF"]
        listed = next(p for p in live if p["injury"].get("status"))
        clear = next(p for p in live if not p["injury"].get("status"))
        listed["injury"].update(practice="Did Not Participate In Practice", practice_note="DNP Thursday; final report Friday")
        clear["injury"].update(practice="Did Not Participate In Practice",
                               practice_note="DNP Thursday, not injury related: not counted; final report Friday")
        clear.update(in_doubt=False, p_play=1.0)      # unlisted, not in doubt: his note alone, neutral
        return b

    def test_practice_notes(self):
        """Which day's practice line, and a mid-week line not counted (model.PracticeLines; owner, 5 Dec 2026):
        the opened row shows the board's note, with or without a listing, never the raw practice text beside it."""
        self.render(self.practice_board(), "practice notes")

    @on_purpose
    def test_unlisted_practice_note_is_neutral(self):
        """Broken on purpose (review nit): an unlisted player's note in the in-doubt line must fail the smoke test."""
        old = '"doubt" : "prac"'
        self.assertEqual((ROOT / "index.html").read_text().count(old), 1)
        out = self.run_smoke(self.practice_board(), "unlisted practice note (broken)",
                             page=lambda h: h.replace(old, '"doubt" : "doubt"'))
        self.assertNotEqual(out.returncode, 0)
        self.assertRegex(out.stderr + out.stdout, r"unlisted and not in doubt, but his practice note takes the in-doubt line")

    def test_matchup_board(self):
        """Win odds card and floor-ceiling bars (board.matchup, players[].range)."""
        b = build_board(fixtures.inputs())
        b["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        ranged = 0
        for p in b["players"]:
            if p.get("exp_pts") is not None and not p.get("bye"):
                e = p["exp_pts"]
                p["range"] = {"p10": round(e * 0.35, 1), "p50": round(e * 0.9, 1), "p90": round(e * 1.8, 1)}
                ranged += 1
        b["matchup"] = {"opponent": "A Very Long Opponent Team Name That Should Not Overflow", "win_prob": 0.6234,
                        "my_mean": 118.4, "their_mean": 109.9, "my_p10": 92.1, "my_p90": 146.0,
                        "their_p10": 84.3, "their_p90": 137.2, "beat_median_prob": 0.571, "n": 20000,
                        "unprojected": ["999"]}
        self.assertGreater(ranged, 3)
        by_id = {p["id"]: p for p in b["players"]}
        lined = sum(1 for l in b["lineup"] if by_id.get(l["player_id"], {}).get("range"))
        self.assertGreater(lined, 3)  # floor-ceiling bars in the suggested lineup rows
        # Situational adjustments and the player's quarterback on roster cards.
        skill = [p for p in b["players"] if p["pos"] in ("WR", "TE", "RB")]
        # The public form (display.public_board): a whole percent and a tone (owner, 6 Dec 2026), and the
        # teammates out by name behind Injuries around him; the next card's has more than four.
        skill[0]["adjustments"] = [
            {"label": "Game script", "pct": 4, "tone": "good", "detail": "shootout, total 55.5, underdog by 3.5"},
            {"label": "Matchup", "pct": -6, "tone": "bad", "detail": "opponent allows 0.88x average to the position"},
            {"label": "Injuries around him", "pct": 9, "tone": "good", "detail": "teammates out",
             "out": [{"name": "Parker Washington", "pos": "WR", "status": "Out"},
                     {"name": "Brian Thomas Jr. With A Rather Long Suffix", "pos": "WR", "status": "IR"}]},
            {"label": "Weather", "pct": -2, "tone": "meh", "detail": "wind 21 mph"}]
        skill[1]["adjustments"] = [
            {"label": "Injuries around him", "pct": 2, "tone": "meh", "detail": "teammates out",
             "out": [{"name": f"Teammate Number {i}", "pos": "WR", "status": s} for i, s in
                     enumerate(("Out", "Doubtful", "Suspended", "PUP"))], "out_more": 2}]
        skill[0]["qb"] = {"starter": "Fernando Mendoza", "new_qb": True, "quality": 0.85, "player_delta": -1.2}
        skill[1]["qb"] = {"starter": "Patrick Mahomes", "new_qb": False, "quality": 1.12, "player_delta": None}
        skill[0]["team_state"] = {"playoff_prob": 0.34, "eliminated": False, "clinched": False, "seed_locked": False,
                                  "tank_signal": 0.0, "form": -4.2, "bother": True, "draft_slot_proj": 14.2}
        skill[1]["team_state"] = {"playoff_prob": 1.0, "eliminated": False, "clinched": True, "seed_locked": True,
                                  "tank_signal": 0.0, "form": 1.0, "bother": False}
        # League odds (League tab).
        teams = [{"roster_id": i, "team": ("Questionable at Best" if i == 11 else f"A Rather Long Team Name {i}"),
                  "me": i == 11, "rank_now": i, "wins_now": 22 - i, "losses_now": i, "points_for_now": 1400 - 10 * i,
                  "wins": 24.3 - i, "points_for": 1700.0, "playoff_prob": max(0.0, 1 - i / 10), "bye_prob": 0.9 / i,
                  "title_prob": 0.3 / i} for i in range(1, 13)]
        b["league_odds"] = {"week": 12, "teams": teams, "n": 10000, "seed": 7, "tau": 12, "playoff_teams": 6,
                            "playoff_week_start": 15, "median_game": True,
                            "swing": [{"week": w, "opponent": 3, "opponent_name": "A Rather Long Team Name 3",
                                       "win_prob": 0.48, "playoff_if_win": 0.71, "playoff_if_lose": 0.42,
                                       "title_if_win": 0.09, "title_if_lose": 0.05} for w in (12, 13, 14)],
                            "path": {"most": 6, "likely": 3, "safe": 4, "rows": [
                                {"points": k, "p": p, "playoffs": o, "last": l} for k, p, o, l in
                                ((0, .05, 0, .3), (1, .15, .05, .1), (2, .3, .4, .02), (3, .3, .8, 0), (4, .15, .97, 0),
                                 (5, .04, 1, 0), (6, .01, 1, 0))]},
                            "backtest": {"tau": 12, "skill_all_weeks": {"playoff": 0.27, "bye": 0.2, "title": 0.1}}}
        # Keeper values (Keepers card on the League tab).
        mine = [{"id": p["id"], "name": p["name"], "pos": p["pos"], "team": p["team"], "cost_round": (5 if i else None),
                 "cost_why": "drafted in round 6: round 5" if i else "drafted in round 1: no earlier round to keep him in",
                 "ppg": 14.2 - i, "games": 10, "age": 25.5, "proj_pts": 150.0 - 9 * i, "par": 30.0 - 4 * i,
                 "pick": 54.5 if i else None, "pick_value": 18.4 if i else None, "value": (12.0 - 5 * i) if i else None,
                 "sd": 54.9 if i else None,
                 "keep_round": 5 if i else None, "keepable": bool(i), "p_worth": (0.6 - 0.1 * i) if i else None,
                 "option": (20.0 - 2 * i) if i else None, "margin": (12.0 - 5 * i) if i else None,
                 "possible": 0 < i and 0.6 - 0.1 * i >= 0.25}
                for i, p in enumerate(b["players"][:8])]
        b["keepers"] = {"season": 2027, "keep": 2, "rule": "A keeper costs the round before ...", "mine": mine,
                        "best": [mine[1]["id"], mine[2]["id"]],
                        "league": [{"roster_id": r, "team": f"A Rather Long Team Name {r}", "me": r == 11,
                                    "best": [{"id": "x", "name": "Jaxon Smith-Njigba", "pos": "WR", "cost_round": 6,
                                              "round": 6, "value": 108.7}], "count": 3 if r == 4 else 1,
                                    "needs": [{"round": 6, "players": [{"id": "x", "name": "Jaxon Smith-Njigba"}]}],
                                    "held": {str(k): (2 if (r, k) == (4, 9) else 1) for k in range(1, 14)},
                                    "spare": [k for k in range(1, 14) if k != 6]} for r in range(1, 13)],
                        "surplus": [{"roster_id": 4, "team": "A Rather Long Team Name 4", "me": False, "count": 3,
                                     "players": [{"id": "y", "name": "Chuba Hubbard", "pos": "RB", "round": 8, "value": 6.2,
                                                  "offer": {"give": [{"kind": "pick", "round": 12}], "my_gain": 2.1,
                                                            "their_gain": 4.6}}]}],
                        "surplus_basis": "After the season a trade is valued on next-season terms only."}
        # Keepers live in their own view under More (owner, 4 Dec 2026); League has none of them.
        self.render(b, "matchup + league", {
            "views": [["league", ["Playoff odds", "Your path to the playoffs"]],
                      ["keepers", ["Keep ", "Your candidates", "Every team's keepers"]]],
            "text": {"#league #path": ["Aim for 3 of the 6", "80%", "head-to-head win and a win over the league median"],
                     "#keepers": ["Keepers for 2027", "Every team's keepers", "Smith-Njigba rd 6", "two 9ths",
                                  "Teams with keepers to spare", "Chuba Hubbard rd 8 +6 · your 12th: you +2.1, them +4.6",
                                  "50% worth it", "option pts"],
                     "#about": ["After the season a trade is valued on next-season terms only."]},
            "notext": {"#league": ["must-win", "Keepers", "keeper", "if you win or lose it"],
                       "#keepers": ["Gamble on", "After the season a trade is valued on next-season terms only."]},
            "count": {"#week #matchup": 1, "#week .range": ranged, "#week .winbar": 1, "#week .chip": 7, "#league tr.me": 2,
                      "#keepers #keep-all table.keep tr.me": 2, "#keepers table.kteams tr.kt": 12, "#keepers #keep-cands details.row": 6,
                      "#keepers #keep-hero": 1,
                      "#league table.path tr": 8,
                      "#week #compare details.row .lrange": ranged}})
        # Round 3 (24 Dec 2026): the keepers' method sentence (surplus_basis) drawn back in the view fails the smoke test.
        out = self.run_smoke(b, "keepers basis in view", page=lambda h: h.replace(
            'fold("Teams with keepers to spare", `${sellers.length}`, surplus,',
            'fold("Teams with keepers to spare", `${sellers.length}`, `${surplus}<p class="meta">${esc(K.surplus_basis || "")}</p>`,'))
        self.assertNotEqual(out.returncode, 0)
        self.assertIn("a method sentence is here", out.stderr + out.stdout)
        # QBs are ranked by the matrix now; only K and DEF are kept as set in Sleeper.
        html = (ROOT / "index.html").read_text()
        self.assertNotIn("QB/K/DEF kept", html)
        self.assertIn("K and DEF kept as set in Sleeper", html)
        # Without the fields nothing is drawn (and nothing breaks): covered by test_full_board.

    def test_plan_board(self):
        """The newer fields: a waiver claim plan, a QB-vs-defense block, Sleeper's and our own
        no-Sleeper projections beside ours, the per-position accuracy note, and the
        lineup-vs-bench compare view with floor-ceiling bars and a close call."""
        b = build_board(fixtures.inputs())
        b["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        by_id = {p["id"]: p for p in b["players"]}
        started = {l["player_id"] for l in b["lineup"]}
        bench = [p for p in b["players"] if p["id"] not in started and p["slot"] != "IR" and p["pos"] in ("WR", "RB", "TE")
                 and not (p["injury"] or {}).get("status")]
        self.assertTrue(bench)
        flex = [by_id[l["player_id"]] for l in b["lineup"] if l["slot"] in ("WR", "FLEX") and by_id.get(l["player_id"])]
        weakest = min(p["exp_pts"] for p in flex if p.get("exp_pts") is not None)
        bench[0]["exp_pts"] = round(weakest * 0.95, 1)  # a close call: within 10% of the weakest WR/FLEX starter
        for p in b["players"]:
            e = p.get("exp_pts")
            if e is None and p["pos"] == "QB":
                e = p["exp_pts"] = 19.8
                p["healthy_pts"], p["p_play"] = 19.8, 1.0
            if e is not None:
                p["range"] = {"p10": round(e * 0.35, 1), "p50": round(e * 0.9, 1), "p90": round(e * 1.8, 1)}
                p["sleeper_pts"] = round(e * 1.04, 1)
                p["own_pts"] = round(e * 0.97, 1) if p["pos"] != "K" else None
        qb = next(p for p in b["players"] if p["pos"] == "QB")
        qb["qb_matchup"] = {"opp": "DET", "own_pts": 19.5, "sleeper_pts": 22.0, "dropbacks": 38.7, "sacks": 2.5, "rush_yds": 19.0,
                            "opp_factor": {"yds": 0.99, "td": 1.03, "int": 0.96, "sack": 1.08},
                            "def_out": [{"name": "Aidan Hutchinson", "pos": "DE", "status": "IR",
                                         "note": "Leads the team in pressures; out since Week 6"}],
                            # Traded away: its own line, never under "Defenders out".
                            "def_gone": [{"name": "Kerby Joseph", "pos": "S", "status": "now with NYJ", "note": ""}],
                            "notes": ["the spread moves his dropbacks by -0.1 once the total is in"]}
        # An old board's weights (owner, 5 Dec 2026: none of them may render): factor table, chip %, QB rating,
        # expert ranks.
        old = next(p for p in b["players"] if p["pos"] in ("WR", "RB", "TE") and p.get("exp_pts") is not None)
        old["matrix"] = {"intercept": 9.1, "factors": [{"factor": "implied", "label": "Team implied points", "value": 27.5, "points": 1.4}]}
        old["adjustments"] = [{"label": "Game script", "pct": 6.1, "points": 0.4, "detail": "shootout, total 51.5"},
                              {"label": "Injuries around him", "pct": 2.0, "points": 0.3, "detail": "+0.3 pts from teammates out"}]
        old["qb"] = {"starter": "Jared Goff", "new_qb": False, "quality": 1.04, "pts_effect": 0.7, "good_pct": 70}
        old["experts"] = {"weekly": "WR12", "ros": "WR15", "dynasty": "WR20"}
        b["accuracy"] = {"season": 2026, "weeks": "2-11", "source": "backtest", "positions": {
            "QB": {"n": 260, "ours_mae": 6.41, "sleeper_mae": 6.41, "own_mae": 6.67, "own_pct_better": -4.1, "pct_better": 0.0,
                   "design": "Sleeper's projection as is", "uses_sleeper": True},
            "RB": {"n": 820, "ours_mae": 5.02, "sleeper_mae": 5.04, "own_mae": 5.05, "pct_better": 0.4, "design": "only factors that helped"},
            "WR": {"n": 1002, "ours_mae": 5.22, "sleeper_mae": 5.33, "own_mae": 5.30, "pct_better": 2.1, "design": "every factor"},
            "TE": {"n": 480, "ours_mae": 4.10, "sleeper_mae": 4.26, "own_mae": 4.10, "pct_better": 3.7, "design": "our own"}}}
        steps = [
            {"order": 1, "kind": "now", "add": {"id": "20", "name": "Free Lima", "pos": "WR", "team": "BBB"},
             "drop": {"id": "3", "name": "Trey Charlie", "pos": "WR"}, "bid": None, "likely": None, "contested": None,
             "fallback_of": None, "this_week": 16.5, "ros": 15.49, "gain_week": 11.4, "gain_ros": 10.9,
             "why": "Free agent now: add him before anyone else can.", "if": None},
            {"order": 2, "kind": "claim", "add": {"id": "TB", "name": "Tampa Bay Buccaneers", "pos": "DEF", "team": "TB"},
             "drop": {"id": "AAA", "name": "Aaa Defense", "pos": "DEF"}, "bid": 16, "likely": 6, "contested": 15,
             "fallback_of": None, "this_week": 7.8, "ros": 7.78, "gain_week": 3.1, "gain_ros": 1.3,
             "why": "Better defense for the rest of the season, playoff weeks counted 1.5x.", "if": None},
            {"order": 3, "kind": "claim", "add": {"id": "WAS", "name": "Washington Commanders", "pos": "DEF", "team": "WAS"},
             "drop": {"id": "AAA", "name": "Aaa Defense", "pos": "DEF"}, "bid": 2, "likely": 1, "contested": 4,
             "fallback_of": 2, "this_week": 9.1, "ros": 6.2, "gain_week": 4.4, "gain_ros": -0.3,
             "why": "Streams this week if the Tampa Bay claim fails.", "if": "Only if the Tampa claim fails"}]
        b["waivers"]["plan"] = {"run_sast": "Wed 25 Nov 17:06", "faab_left": 48, "spend": 18, "left_after": 30, "steps": steps,
                                "outcomes": [{"if": "Tampa wins", "roster": "TB in; Aaa Defense out", "start_def": "TB", "week_pts": 7.8},
                                             {"if": "Tampa fails, Washington wins", "roster": "WAS in; Aaa Defense out",
                                              "start_def": "WAS", "week_pts": 9.1}],
                                "notes": ["Sleeper processes claims from the highest bid down; once the drop player is gone, "
                                          "the remaining claims with that drop fail."]}
        b["waivers"]["spikes"] = [
            {"player_id": "31", "name": "Jack Bech", "pos": "WR", "team": "LV", "score": 0.91, "codes": ["snap", "mate_out", "trending"],
             "reasons": ["Snap share 72% last game, up from 51%", "Brock Bowers (24% of the targets) is out", "4,100 Sleeper adds in 24h"],
             "why": "Snap share 72% last game, up from 51%; 2 more signs",
             "history": "Players with this sign beat their level over the next 4 games 70% of the time",
             "ros": 8.4, "this_week": 9.1, "trending": 4100, "is_target": False,
             "availability": {"status": "waivers", "clears_sast": "Wed 25 Nov 17:06"}},
            {"player_id": "32", "name": "A Very Long Name Indeed-Hyphenated", "pos": "RB", "team": "NYG", "score": 0.66,
             "codes": ["usage"], "reasons": ["41% of the carries in his last two games"],
             "why": "41% of the carries in his last two games",
             "history": "Players with this sign beat their level over the next 4 games 65% of the time", "ros": 6.1,
             "this_week": 7.0, "trending": None, "is_target": True, "availability": {"status": "free_agent"}}]
        self.render(b, "plan + qb + accuracy", {
            "views": [["waivers", ["Best adds", "Your moves", "Players to gamble on"]]],
            "count": {"#waivers .plan-step": 3, "#waivers .plan-step.fallback": 1, "#week .qbm": 1,
                      "#week #compare details.row": len(b["players"]), "#week #compare .row.close-call": 2,
                      "#week #compare .span u": 1, "#waivers #adds details.row": 2, "#waivers #spikes details.row": 2,
                      "#waivers #adds .verdict": 2},
            "goneShown": True,
            "notext": {"#week": ["Slp", "Sleeper 22", "Sleeper projects", "19.5", "spread moves", "How it's built", "WR12", "+6.1%", "1.04×", "70th pct"], "#waivers": ["Slp", "beats your roster by enough"],
                       "#waivers #spikes details.row > summary": ["%", "sign"]},
            "text": {"#week #compare": ["Your lineup", "Starters", "Bench", "Close call",
                                        "Game script · shootout", "Injuries · teammates out", "QB Goff"],
                     "#about #benchmark": ["WR this season: the Model 5.22 pts error vs Sleeper 5.33 (2.1% better)",
                                           "QB: we use Sleeper's number", "our QB model is 4.1% less accurate so far"],
                     "#waivers #adds": ["Tampa Bay Buccaneers", "Drop"],
                     "#waivers #spikes": ["Players to gamble on", "Jack Bech", "Snap share 72% last game, up from 51%",
                                          "beat their level over the next 4 games 70% of the time"],
                     # Gamble rows (owner, 4 Dec 2026): closed, the name and team; the reason and signs opened.
                     '#waivers #spikes details.row[data-pid="31"] > summary': ["Jack Bech", "LV"],
                     '#waivers #spikes details.row[data-pid="31"] .rowbody': ["Snap share 72% last game, up from 51%; 2 more signs", "3 signs"],
                     "#week .qbm": ["DET defense", "Aidan Hutchinson", "38.7",
                                    "No longer on DET: Kerby Joseph (now with NYJ)"],
                     "#waivers #plan": ["Free Lima", "Fallback for #2", "Only if the Tampa claim fails", "$16", "contested $15",
                                        "What you end up with"]}})

    def test_photos_strip_usage_and_dry_lines(self):
        """UI batch 2 (owner, 16 Dec 2026): Sleeper photos with an initials fallback and no other image host, the week
        strip and the TL;DR on Best adds, the Team usage view from data/usage.json, and dry lines that are deterministic,
        unique on a page, within 140 characters and sporadic."""
        b = build_board(fixtures.inputs())
        b["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        wk = b["week"]
        for t in b["waivers"]["targets"]:
            imp = t.get("importance") or {}
            imp.update({"start_weeks": [wk, wk + 2] if wk + 2 <= 17 else [wk], "replaces_now": ["Trey Charlie"]})
            t["importance"] = imp
        rid = b["team"]["roster_id"]
        mine = next(r for r in b["start_sit"]["rows"] if r["o"] == rid)
        fa = next(r for r in b["start_sit"]["rows"] if r["o"] == "fa")
        pid = str(mine["id"])
        row = lambda i, n, **k: {"id": i, "n": n, "g4": 4, "sn4": .7, "rt4": None, "tg4": 20, "ts4": .2, "rc4": 14, "ca4": 0, "cs4": 0.0,
                                 "rz4": 3, "pp4": 12.5, "sn": .6, "ts": .15, "pp": 9.1, "st": None,
                                 "l": {"sn": .8, "tg": 9, "ts": .3, "rc": 6, "ca": 0, "cs": 0.0, "rz": 1, "pp": 14.2}, **k}
        usage = {"season": 2026, "through_week": wk - 1, "teams": {"BBB": {"WR": [row(pid, mine["n"]), row(str(fa["id"]), fa["n"], sn4=.5, tg4=9, ts4=.1, pp4=6.0),
                                                                                  row("998", "Third Man", sn4=.3, tg4=3, ts4=.03, pp4=2.0, g4=3, l=None)],
                                                                    "RB": [row("997", "Back One", ca4=40, cs4=.6)], "TE": []}, "AAA": {}},
                 "last_games": {"BBB": {"w": wk - 1, "opp": "AAA"}}}
        self.render(b, "photos strip usage quips", {
            "noLeague": True,
            "extra": {"photos": True, "strip": True, "quips": True,
                      "usage": {"team": "BBB", "pos": "WR", "rows": 3, "text": ["Mine", "FA", "3 of 4 games", "Snaps", "Targets"]}}},
            extra={"usage.json": usage}, stamp=True)

    def test_one_win_chance_on_this_week(self):
        """18 Dec 2026: the hero's ring said 37% and a suggestion under it 36% (Python rounded 36.5 to even). The
        chance is the hero's alone: no This week suggestion states a win chance, and no two differ."""
        import re
        import suggestions as SG
        b = build_board(fixtures.inputs())
        b["matchup"] = {**(b.get("matchup") or {}), "opponent": "Rivals", "my_mean": 120.0, "their_mean": 118.0}
        for now_wp in (0.38, 0.365, 0.375, 0.7):
            b["matchup"]["win_prob"] = now_wp
            seen = set()
            for tab, items in SG.suggestions(b).items():
                for x in items:
                    if tab == "week" or x["kind"] == "matchup":
                        seen |= set(re.findall(r"(\d+)% to win", x["text"] + " " + x["why"]))
                    self.assertNotEqual(x["kind"], "matchup" if tab == "week" and x.get("matchup_state") in ("projected", "live") else "", x)
            self.assertLessEqual(len(seen), 0, (now_wp, seen))

    def test_no_complementary_percentages(self):
        """Owner, 16 Dec 2026: a chance and its opposite in consecutive sentences is repetition ("1 in 3 ... 2 in 3 don't"). The
        check reads every text the page builds from a board; breaking it on purpose must trip it."""
        import re
        def pairs(text: str) -> list[tuple[int, int]]:
            sents = [x for x in re.split(r"(?<=[.!?])\s+|\s+·\s+|;\s+", text) if x.strip()]
            hits = []
            for a, c in zip(sents, sents[1:]):
                pa = [int(x) for x in re.findall(r"(\d{1,3})%", a)]
                pc = [int(x) for x in re.findall(r"(\d{1,3})%", c)]
                hits += [(x, y) for x in pa for y in pc if abs(x + y - 100) <= 1 and x not in (0, 100)]
            return hits
        self.assertTrue(pairs("34% to play. 66% he sits."))              # the deliberate break: it fires
        self.assertTrue(pairs("Plays 40% of the time · 60% he doesn't"))
        self.assertFalse(pairs("30% of the targets in his last two games."))
        b = build_board(fixtures.inputs())
        texts: list[str] = []
        def walk(o):
            if isinstance(o, dict):
                for k, v in o.items():
                    if k in ("why", "text", "rate", "risk", "upside", "history", "say", "note") and isinstance(v, str):
                        texts.append(v)
                    walk(v)
            elif isinstance(o, list):
                for x in o:
                    walk(x)
        walk(b)
        bad = [(t, pairs(t)) for t in texts if pairs(t)]
        self.assertEqual(bad, [], bad)

    def test_sparse_board(self):
        """Optional fields missing everywhere: the page still draws every tab without an error."""
        b = build_board(fixtures.inputs())
        b["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        for k in ("model", "sources", "late_swap", "warnings", "matchup", "accuracy"):
            b.pop(k, None)
        for p in b["players"]:
            for k in ("flags", "injury", "range", "matrix", "ros", "adjustments", "qb", "team_state", "p_play", "news_url", "experts"):
                p.pop(k, None)
        w = b["waivers"]
        for k in ("targets", "timing", "league", "drop_candidates", "kicker", "defense", "bid_model", "returns_demoted"):
            w.pop(k, None)
        w["plan"] = {"steps": [{"order": 1, "kind": "claim", "add": {"name": "Free Lima"}}]}
        self.render(b, "sparse", {"count": {"#waivers .plan-step": 1}})

    def test_waivers_keeper_stashes(self):
        """Keeper stashes (owner, 7 Dec 2026): a fold after Players to gamble on, at most 5 rows, one line
        each (name, team, "7th-round keeper: N% worth it", the drop), the why one tap away; with nobody
        qualifying, one line."""
        b = build_board(fixtures.inputs())
        b["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        b["waivers"]["spikes"] = [{"player_id": "31", "name": "Jack Bech", "pos": "WR", "team": "LV", "codes": ["snap"],
                                   "reasons": ["Snap share up"], "why": "Snap share up", "rate": 0.7, "ros": 8.4,
                                   "this_week": 9.1, "availability": {"status": "waivers"}}]
        rows = [{"id": f"9{i}", "name": f"Stash Player {i}", "pos": "WR", "team": "MIA", "round": 7, "kind": "cheap",
                 "option": 6.0 - i, "p_worth": 0.12, "adds": 2.0, "p_in": 0.1, "proj_pts": 120.0, "ppg": 7.0, "games": 10,
                 "why": "not drafted: round 7", "line": "7th-round keeper: 12% worth it",
                 "drop": {"id": "3", "name": "Trey Charlie", "pos": "WR", "ros_cost": 1.2, "playoff_cost": 0.003}}
                for i in range(6)]
        rows[0].update(kind="contender", p_in=0.4, adds=6.5, name="Caleb Douglas")
        b["waivers"]["keeper_stash"] = {"rows": rows, "qualified": 6, "season": 2027, "keep": 2, "open_spots": 0,
                                        "keepers": [{"id": "1", "name": "Keeper One", "round": 5}],
                                        "second": None, "last_run": {"week": 17, "run_utc": "2027-01-03T15:00:00Z"}}
        self.render(b, "keeper-stash", {
            "views": [["waivers", ["Players to gamble on", "Keeper stashes"]]],
            "count": {"#waivers details#stash details.row": 5, "#waivers #spikes ~ #stash": 1},
            "text": {'#waivers #stash details.row[data-pid="90"] > summary': ["Caleb Douglas", "MIA",
                                                                               "7th-round keeper: 12% worth it",
                                                                               "drop Trey Charlie"],
                     '#waivers #stash details.row[data-pid="90"] .rowbody': ["Could beat your second keeper",
                                                                              "an empty spot", "1.2 lineup pts"],
                     "#waivers #stash": ["Keeper One (rd 5)", "Week 17"]},
            "notext": {"#waivers #stash": ["Stash Player 5", "Sleeper"]}})
        b["waivers"]["keeper_stash"]["rows"] = []
        self.render(b, "keeper-stash-none", {
            "views": [["waivers", ["Keeper stashes"]]],
            "text": {"#waivers #stash": ["nobody qualifies", "No free agent could beat your keepers"]}})

    def test_keepers_view_with_a_gamble_list(self):
        """Keepers under More (owner, 4 Dec 2026): the verdict first, my candidates one line each, and with
        fewer possible keepers than spots the gamble-on list (keepers.gamble_list) with honest odds."""
        b = build_board(fixtures.inputs())
        b["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        ps = b["players"]
        mine = [{"id": p["id"], "name": p["name"], "pos": p["pos"], "team": p["team"], "cost_round": 9 + i,
                 "keep_round": 9 + i, "keepable": True, "cost_why": f"drafted in round {10 + i}: round {9 + i}",
                 "ppg": 8.0, "games": 11, "proj_pts": 120.0, "proj_par": -20.0, "pick_value": 12.0, "value": -12.0,
                 "sd": 40.0, "margin": -30.0 - i, "option": 6.0 - i, "p_worth": 0.2 - 0.02 * i, "possible": False}
                for i, p in enumerate(ps[:3])]
        mine[1].update(keepable=False, needs_pick=10)        # a traded-away round: Get a pick only with Trades
        b.pop("trades", None)
        b["keepers"] = {"season": 2027, "keep": 2, "rule": "A keeper costs the round before ...", "mine": mine,
                        "best": [], "possible": [], "possible_p": 0.25,
                        "verdict": "Keep nobody: no one beats his pick (closest: X -12).",
                        "league": [], "surplus": [], "reacquire": [],
                        "gamble": [{"id": "13001", "name": "Caleb Douglas", "pos": "WR", "team": "MIA", "src": "fa",
                                    "round": 10, "option": 4.1, "p_worth": 0.061, "margin": -40.0, "proj_pts": 110.0,
                                    "pick_value": 12.0, "ppg": 7.1, "games": 12, "why": "drafted in round 11: round 10",
                                    "odds": "about 6% to beat a 10th-round pick"},
                                   {**{k: mine[0][k] for k in ("id", "name", "pos", "team")}, "src": "mine", "round": 9,
                                    "option": 3.0, "p_worth": 0.05, "odds": "about 5% to beat a 9th-round pick"}],
                        "gamble_open": True, "gamble_note": "A long-shot list, not advice to keep."}
        self.render(b, "keepers-gamble", {
            "views": [["keepers", ["Keep nobody", "Your candidates", "Gamble on"]]],
            "text": {"#keepers section#keep-gamble": ["Caleb Douglas", "Free agent", "about 6% to beat a 10th-round pick"],
                     "#keepers #keep-hero": ["Keepers for 2027", "No possible keepers", "long shots below"]},
            "count": {"#keepers section#keep-gamble details.row": 2, "#keepers #keep-cands details.row": 2},
            "notext": {"#league": ["Keepers"], "#week": ["Gamble on"], "#keepers": ["Long shots (", "Get a pick in Trades"],
                       "#keepers section#keep-gamble": ["A long-shot list"],    # what the list is lives behind ⓘ (24 Dec 2026)
                       "#keepers #keep-cands": [mine[0]["name"]]}})     # on the gamble list, so not a candidate too
        # 2+ possible keepers (a needs-a-pick one counts): still listed, folded as "Long shots (N)".
        b["keepers"]["gamble_open"] = False
        b["trades"] = trades_block(b["team"]["roster_id"])
        self.render(b, "keepers-gamble-folded", {
            "views": [["keepers", ["Your candidates", "Long shots (2)"]]],
            "text": {"#keepers details#keep-gamble": ["Caleb Douglas", "about 6% to beat a 10th-round pick"],
                     "#keepers #keep-cands": ["Get a pick in Trades"]},
            "notext": {"#keepers #keep-hero": ["long shots below"]},
            "count": {"#keepers details#keep-gamble:not([open]) details.row": 2}})

    # ---- The experts' price on keeper rows (adp.attach; owner, 29 Dec 2026: "compared to the pro's adp") ----
    ADP_NOTE = "Experts' prices from February."
    ADP_LONG = "Experts 14 Feb: 11th-round price · costs an 11th you'd need back"

    def adp_board(self, state: str = "ok") -> dict:
        """A Keepers board (two candidates, a gamble row) and a Waivers chip, with task 1's `adp` fields in `state`:
        "ok" (a read list), "failed" (today's read failed, yesterday's dated list used) or "not_yet" (before February:
        no line, the section note). Every field carries a distinctive FantasyPros ADP (56.37) that must never show."""
        with fixtures.rb21_starts_once():
            b = build_board(fixtures.inputs())
        b["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        ps = b["players"]
        mine = [{"id": p["id"], "name": p["name"], "pos": p["pos"], "team": p["team"], "cost_round": 9 + 2 * i,
                 "keep_round": 9 + 2 * i, "keepable": True, "cost_why": f"drafted in round {10 + 2 * i}: round {9 + 2 * i}",
                 "ppg": 8.0, "games": 11, "proj_pts": 120.0, "proj_par": -20.0, "pick_value": 12.0, "value": -12.0,
                 "sd": 40.0, "margin": -30.0 - i, "option": 6.0 - i, "p_worth": 0.4 - 0.02 * i, "possible": True}
                for i, p in enumerate(ps[:2])]
        mine[1].update(keepable=False, needs_pick=11)
        dated = state == "failed"
        lines = ["Experts: 5th-round price · costs a 9th", self.ADP_LONG if dated else "Experts: 11th-round price · costs an 11th you'd need back"]
        for x, line, rnd in zip(mine, lines, (5, 11)):
            x["adp"] = {"adp": 56.37, "round": rnd, "cost_round": x["cost_round"], "gap": x["cost_round"] - rnd,
                        "as_of": "2027-02-14", "state": state, "line": line} if state != "not_yet" else \
                {"adp": None, "round": None, "cost_round": x["cost_round"], "gap": None, "as_of": None, "state": state, "line": None}
        gam = {"id": "13001", "name": "Caleb Douglas", "pos": "WR", "team": "MIA", "src": "fa", "round": 10, "option": 4.1,
               "p_worth": 0.061, "margin": -40.0, "proj_pts": 110.0, "pick_value": 12.0, "ppg": 7.1, "games": 12,
               "why": "drafted in round 11: round 10", "odds": "about 6% to beat a 10th-round pick",
               "adp": {"adp": None, "round": None, "cost_round": 10, "gap": None, "as_of": None, "state": state,
                       "line": None if state == "not_yet" else ("Experts 14 Feb: undrafted · costs a 10th" if dated else "Experts: undrafted · costs a 10th")}}
        b["keepers"] = {"season": 2027, "keep": 2, "rule": "A keeper costs the round before ...", "mine": mine,
                        "best": [], "possible": [x["id"] for x in mine], "possible_p": 0.35,
                        "verdict": "Keep nobody: no one beats his pick (closest: X -12).", "league": [], "surplus": [],
                        "reacquire": [], "gamble": [gam], "gamble_open": False,
                        "adp_note": self.ADP_NOTE if state == "not_yet" else None}
        tg = b["waivers"]["targets"]
        tg[0]["keeper"] = {"round": 10, "value": 4.2, "keepable": True, "needs_pick": None, "why": "drafted in round 11: round 10",
                           "adp": {**mine[0]["adp"], "round": 8 if state != "not_yet" else None, "cost_round": 10}}
        for t in tg[1:]:
            t.pop("keeper", None)
        return b

    def adp_expect(self, b: dict, state: str) -> dict:
        m0, m1 = b["keepers"]["mine"]
        sel = lambda pid: f'#keep-cands details.row[data-pid="{pid}"] .rowbody'  # noqa: E731
        chip = f'#adds details.row[data-pid="{b["waivers"]["targets"][0]["player_id"]}"] > summary .chip'
        if state == "not_yet":
            return {"views": [["keepers", ["Your candidates"]]],
                    "text": {"#keepers #keep-hero": [self.ADP_NOTE], chip: ["Keeps rd 10 · +4.2"],
                             "#about": ["Experts' price: the round where FantasyPros' consensus ADP has him"]},
                    "notext": {"#keepers details.row .rowbody": ["Experts"], chip: ["experts rd"], "body": ["56.37"]}}
        return {"views": [["keepers", ["Your candidates"]]],
                "text": {sel(m0["id"]): [m0["adp"]["line"]], sel(m1["id"]): [m1["adp"]["line"]],
                         "#keepers #keep-gamble .rowbody": [b["keepers"]["gamble"][0]["adp"]["line"]],
                         chip: ["Keeps rd 10 · +4.2 · experts rd 8"]},
                "notext": {"#keepers": [self.ADP_NOTE], "body": ["56.37"]}}

    def test_keepers_show_the_experts_price(self):
        """A read list: each opened keeper row ends with its experts' line (built in Python, printed as is), the
        Waivers chip gains " · experts rd N", no section note, no FantasyPros number anywhere."""
        b = self.adp_board("ok")
        self.render(b, "keepers adp ok", self.adp_expect(b, "ok"))

    def test_keepers_experts_price_before_february(self):
        """Before the list is published: "Experts' prices from February." once in the hero, no per-row line, the
        Waivers chip unchanged."""
        b = self.adp_board("not_yet")
        self.render(b, "keepers adp not yet", self.adp_expect(b, "not_yet"))

    def test_keepers_experts_price_dated_after_a_failed_read(self):
        """Today's read failed: the cached list's dated line renders (the longest line, no sideways scroll at 360),
        and the Waivers chip still gains the experts' round."""
        b = self.adp_board("failed")
        self.render(b, "keepers adp failed", self.adp_expect(b, "failed"))

    def test_keepers_experts_price_on_another_teams_board(self):
        """?team=<other>: the same lines on that team's board, no owner's team named in Keepers."""
        owner, files = self.league_site()
        other = self.adp_board("ok")
        other["team"] = files[f"boards/{self.OTHER}.json"]["team"]
        files[f"boards/{self.OTHER}.json"] = other
        exp = self.adp_expect(other, "ok")
        exp["notext"]["#keepers"] = exp["notext"]["#keepers"] + [owner["team"]["name"]]
        self.render(owner, "keepers adp other team", {**exp, "url": f"?team={self.OTHER}", "board": f"boards/{self.OTHER}.json"}, files)

    @on_purpose
    def test_the_experts_price_is_load_bearing(self):
        """Printing the line twice, showing FantasyPros' ADP, dropping the line, or the chip's round before February
        each fail the smoke test."""
        ok, nyet = self.adp_board("ok"), self.adp_board("not_yet")
        nyet["waivers"]["targets"][0]["keeper"]["adp"]["round"] = 8     # the page must gate on the state, not the round
        row = '${x.basis ? `<div class="meta">${esc(keepBasis(x.basis))}</div>` : ""}${needs}${expLine(x)}</div></details>`;'
        breaks = [
            ("twice", ok, lambda h: h.replace(row, row.replace("${expLine(x)}", "${expLine(x)}${expLine(x)}"), 1)),
            ("fp number", ok, lambda h: h.replace("`<div class=\"meta kexp\">${esc(x.adp.line)}</div>`",
                                                 "`<div class=\"meta kexp\">${esc(x.adp.line)} (${x.adp.adp})</div>`", 1)),
            ("no line", ok, lambda h: h.replace(row, row.replace("${expLine(x)}", ""), 1)),
            ("chip before February", nyet, lambda h: h.replace('(a.state === "ok" || a.as_of)', "true", 1)),
            ("note twice", nyet, lambda h: h.replace("const kNote = K.adp_note ?", "const kNote = K.adp_note ? esc(K.adp_note) + ", 1)),
        ]
        for name, b, page in breaks:
            with self.subTest(name):
                bb = json.loads(json.dumps(b))
                out = self.run_smoke(bb, f"adp break {name}", page=page)
                self.assertNotEqual(out.returncode, 0, f"{name}: the smoke test passed a deliberately broken page")

    def test_a_waiver_row_shows_its_keeper_mark(self):
        """Owner, 2 Dec 2026: the row says the round he keeps at and his points over that pick; the
        closed row carries the chip only when that is above 0. Two rows: "21" gets a real start week
        (fixtures.rb21_starts_once; owner, 11 Dec 2026: a row lists only when he'd play for me)."""
        with fixtures.rb21_starts_once():
            b = build_board(fixtures.inputs())
        b["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        tg = b["waivers"]["targets"]
        self.assertGreaterEqual(len(tg), 2)
        tg[0]["keeper"] = {"round": 10, "value": 4.2, "keepable": True, "needs_pick": None, "why": "drafted in round 11: round 10"}
        tg[1]["keeper"] = {"round": 7, "value": -3.1, "keepable": True, "needs_pick": None, "why": "not drafted: round 7"}
        for t in tg[2:]:
            t.pop("keeper", None)
        self.render(b, "keeper-mark", {
            "text": {"#adds details.row > summary .chip": ["Keeps rd 10 · +4.2"],
                     "#adds details.row .rowbody": ["Keeps rd 10 · +4.2 pts over that pick", "Keeps rd 7 · ", "3.1 pts over that pick next season"]},
            "notext": {"#adds details.row > summary": ["Keeps rd 7"]}})

    def test_a_flagged_waiver_row_says_return_yards(self):
        """Owner, 13 Dec 2026: a suggested player whose points lean on returns says so (ret_note, scripts/ret_note.py):
        a chip beside the name on the closed row and one sentence when it opens. An unflagged row shows neither, and a
        board with no flag shows nothing at all."""
        b = self.ret_board()
        tg = b["waivers"]["targets"]
        flagged, other = str(tg[0]["player_id"]), str(tg[1]["player_id"])
        sel = lambda pid: f'#adds details.row[data-pid="{pid}"]'  # noqa: E731
        self.render(b, "return note", {
            "count": {f"{sel(flagged)} > summary .chip.ret": 1},
            "text": {f"{sel(flagged)} > summary .nm": ["Return yards"],
                     f"{sel(flagged)} .rowbody": ["came from kick and punt returns"]},
            "notext": {sel(other): ["Return yards", "kick and punt returns"]}})
        self.no_ret_notes(b["waivers"])
        for x in tg:
            x.pop("ret_note", None)
        self.render(b, "no return note", {"notext": {"#waivers": ["Return yards", "kick and punt returns"]}})

    @on_purpose
    def test_the_return_note_is_load_bearing(self):
        """A page that stops drawing the chip, or draws it on every row, fails the smoke test."""
        b = self.ret_board()
        flagged = str(b["waivers"]["targets"][0]["player_id"])
        other = str(b["waivers"]["targets"][1]["player_id"])
        sel = lambda pid: f'#adds details.row[data-pid="{pid}"]'  # noqa: E731
        expect = {"count": {f"{sel(flagged)} > summary .chip.ret": 1}, "notext": {sel(other): ["Return yards"]}}
        out = self.run_smoke(b, "return note (no chip)", expect, page=lambda h: h.replace(
            'const retChip = x => x && x.ret_note ?', 'const retChip = x => false && x.ret_note ?', 1))
        self.assertNotEqual(out.returncode, 0)
        self.assertRegex(out.stderr + out.stdout, r"chip\.ret")
        out = self.run_smoke(b, "return note (every row)", expect, page=lambda h: h.replace(
            'const retChip = x => x && x.ret_note ?', 'const retChip = x => x ?', 1))
        self.assertNotEqual(out.returncode, 0)
        self.assertRegex(out.stderr + out.stdout, r"shows .Return yards")

    # ---- Go for it (waivers.go_for_it, scripts/go_for_it.py; owner, 13 Dec 2026) ----
    def go_for_it_board(self) -> dict:
        """The fixture board with two Go for it rows: the top Best adds row (his bid in the band, "Go for it" in his box)
        and a free agent who wouldn't start for me (the price only)."""
        with fixtures.rb21_starts_once():
            b = build_board(fixtures.inputs())
        b["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        W = b["waivers"]
        self.assertEqual(W.get("go_for_it"), [], "the fixture board has no model rows: no Go for it rows of its own")
        t = W["targets"][0]
        t["go_for_it"] = True
        record = "Since 2023, five claims over $63 in this league; one became a season-long starter."
        W["go_for_it"] = [
            {"player_id": "gb-rookie", "name": "Rookie Receiver", "pos": "WR", "team": "MIA", "rank": 20,
             "why": "First starter's workload of his season", "rate": "Receivers like this held a starter's workload in 3 of "
             "their next 4 games 57% of the time; 18% became season-long starters.", "risk": "",
             "starts_for_me": False, "free": False, "price": {"median": 9, "bid": 21, "chase": 27, "n": 70, "basis": "first"},
             "bid": None, "chase": None, "bid_text": "Goes for about $27; he wouldn't start for you now",
             "basis": "Price from 70 receivers claimed here in the week they first ranked as starters: half went for $9 or "
             "less; a rookie's price is what 9 in 10 of them went for or less.",
             "rookie": True, "mark": "Higher ceiling",
             "upside": "1 in 3 like him scored like a top starter for the rest of the season.", "heir": None,
             "all_in": {"record": record, "faab": "You have $180.", "call": "How much is your call."},
             "drop": None, "kickoff_utc": None},
            {"player_id": t["player_id"], "name": t["name"], "pos": t["pos"], "team": t["team"], "rank": 14,
             "why": "Starter's role with Lead Back out", "rate": "RBs like this held a starter's workload in 3 of "
             "their next 4 games 58% of the time; 17% became season-long starters.", "risk": "",
             "starts_for_me": True, "free": False, "price": {"median": 20, "bid": 37, "chase": 50, "n": 40, "basis": "first"},
             "bid": 37, "chase": 50, "bid_text": "Bid $37; $50 if others chase",
             "basis": "Price from 40 RBs claimed here in the week they first ranked as starters: half went for $20 or less.",
             "rookie": False, "mark": None, "upside": None,
             "heir": "The league has paid up to $201 for backs like this; 1 in 25 became a top-12 back.",
             "all_in": {"record": record, "faab": "You have $180.", "call": "How much is your call."},
             "drop": (t.get("drop") or {}).get("name"), "kickoff_utc": None},
            {"player_id": "gb-other", "name": "Second Receiver", "pos": "WR", "team": "MIA", "rank": 30,
             "why": "Our numbers have him WR30 this week", "rate": "Receivers like this held a starter's workload in 3 of "
             "their next 4 games 57% of the time; 18% became season-long starters.", "risk": "",
             "starts_for_me": False, "free": False, "price": {"median": 7, "bid": 14, "chase": 25, "n": 70, "basis": "first"},
             "bid": None, "chase": None, "bid_text": "Goes for about $14; he wouldn't start for you now",
             "basis": "Price from 70 receivers claimed here in the week they first ranked as starters: half went for $7 or less.",
             "rookie": False, "mark": None, "upside": None, "heir": None,
             "all_in": {"record": record, "faab": "You have $180.", "call": "How much is your call."},
             "drop": None, "kickoff_utc": None}]
        return b

    # ---- Stud down, one heir (waivers.stud_heirs, go_for_it.stud_heir_text; owner, 16 Dec 2026) ----
    STUD = {"label": "Stud down, one heir", "record": "13 since 2016: 1 kept the job"}

    def stud_board(self) -> dict:
        """The Go for it fixture with two triggered heirs, as the build writes them: the band's top add (stud_heir on his
        band row and his Best adds row) and a Best adds row outside the band."""
        b = self.go_for_it_board()
        W = b["waivers"]
        W["targets"][0]["stud_heir"] = dict(self.STUD)
        W["targets"][1]["stud_heir"] = dict(self.STUD)
        next(g for g in W["go_for_it"] if g["player_id"] == W["targets"][0]["player_id"])["stud_heir"] = dict(self.STUD)
        return b

    def test_stud_heir_line(self):
        """One line, the board's label in bold then its record, once a player: on his Go for it row when he has one
        (never also on his Best adds row), else on his Best adds row; no other row says it; the All in buttons stay.
        Without stud_heir on any row, no "Stud down" anywhere."""
        b = self.stud_board()
        t0, t1 = (str(t["player_id"]) for t in b["waivers"]["targets"][:2])
        line = "Stud down, one heir · 13 since 2016: 1 kept the job"
        self.render(b, "stud heir", {
            "count": {"#adds .studheir": 2, f'#goforit details.gbrow[data-pid="{t0}"] .studheir b': 1,
                      f'#adds details.row[data-pid="{t0}"] .studheir': 0, f'#adds details.row[data-pid="{t1}"] .studheir': 1,
                      "#goforit details.allin": 3},
            "text": {f'#goforit details.gbrow[data-pid="{t0}"] > summary': [line],
                     f'#adds details.row[data-pid="{t1}"] > summary': [line]}})
        for x in b["waivers"]["targets"] + b["waivers"]["go_for_it"]:
            x.pop("stud_heir", None)
        self.render(b, "no stud heir", {"count": {"#adds .studheir": 0}, "notext": {"#waivers": ["Stud down"]}})

    @on_purpose
    def test_the_stud_heir_rules_are_load_bearing(self):
        """Breaks: the line gone; on every row; on both his rows; over the cap; the All in button gone."""
        b = self.stud_board()
        for label, page, want in (
                ("no line", lambda h: h.replace("const studLine = s => s && s.label ?", "const studLine = s => false ?", 1),
                 r"has stud_heir but no"),
                ("every row", lambda h: h.replace("const studLine = s => s && s.label ?",
                                                  'const studLine = s => (s = s || { label: "Stud down, one heir" }) ?', 1),
                 r"with no stud_heir"),
                ("both rows", lambda h: h.replace('${studInBand.has(String(r.id)) ? "" : studLine(x.stud_heir)}',
                                                  "${studLine(x.stud_heir)}", 1), r"shown 2 times"),
                ("record dropped", lambda h: h.replace('${s.record ? ` · <span class="rec">${esc(s.record)}</span>` : ""}', "", 1), r"lacks the label or record"),
                ("over the cap", lambda h: h.replace('${esc(s.label)}</b>', '${esc(s.label)}. ${esc(s.label)}. ${esc(s.label)}.</b>', 1),
                 r"over the cap"),
                ("no all in", lambda h: h.replace('const allIn = a => a && a.record ?', 'const allIn = a => false ?', 1), r"no All in button")):
            out = self.run_smoke(b, f"stud heir ({label})", page=page)
            self.assertNotEqual(out.returncode, 0, label)
            self.assertRegex(out.stderr + out.stdout, want, label)

    def test_stud_heir_reaches_the_published_board(self):
        """display.public_board keeps stud_heir on both rows (it holds no weights)."""
        import display
        b = display.public_board(self.stud_board())
        self.assertEqual(b["waivers"]["targets"][1]["stud_heir"], self.STUD)
        self.assertEqual(next(g for g in b["waivers"]["go_for_it"] if g.get("stud_heir"))["stud_heir"], self.STUD)

    def test_go_for_it_band(self):
        """The band shows its rows at the top of Best adds (smoke.mjs: only when there are rows, above the list, each
        figure once, the band's bid not said again in the Best adds box), with the rate and the risk one tap away;
        a board without rows shows no band."""
        b = self.go_for_it_board()
        top = str(b["waivers"]["targets"][0]["player_id"])
        self.render(b, "go for it", {
            "count": {"#adds #goforit details.gbrow": 3, "#goforit details.gbrow .gbmark": 1, "#goforit details.allin": 3},
            "text": {"#goforit details.gbrow > summary": ["Bid $37; $50 if others chase", "First starter's workload",
                                                        "Goes for about $14", "Higher ceiling", "Goes for about $27"],
                     "#goforit .gbody": ["58% of the time",
                                         "1 in 3 like him scored like a top starter", "up to $201 for backs like this",
                                         "five claims over $63", "You have $180", "How much is your call"],
                     f'#adds details.row[data-pid="{top}"] .addbox': ["Go for it"]}})
        b["waivers"]["go_for_it"] = []
        b["waivers"]["targets"][0].pop("go_for_it")
        self.render(b, "no go for it", {"notext": {"#waivers": ["Go for it on", "if others chase"]}})

    @on_purpose
    def test_the_go_for_it_rules_are_load_bearing(self):
        """A band that says a figure twice, or a Best adds box that repeats the band's bid, fails the smoke test."""
        b = self.go_for_it_board()
        out = self.run_smoke(b, "go for it (figure twice)", page=lambda h: h.replace(
            '<span class="gbid">${esc(bidWords(x))}</span>', '<span class="gbid">${esc(bidWords(x))} ${esc(bidWords(x))}</span>', 1))
        self.assertNotEqual(out.returncode, 0)
        self.assertRegex(out.stderr + out.stdout, r"repeats a figure")
        out = self.run_smoke(b, "go for it (bid twice)", page=lambda h: h.replace(
            '<b>${goForItHere(x) ? "Go for it" :', '<b>${false ? "Go for it" :', 1))
        self.assertNotEqual(out.returncode, 0)
        self.assertRegex(out.stderr + out.stdout, r"Best adds box says")
        out = self.run_smoke(b, "go for it (no band)", page=lambda h: h.replace(
            "if (!G.length) return \"\";", "return \"\";", 1))
        self.assertNotEqual(out.returncode, 0)
        self.assertRegex(out.stderr + out.stdout, r"no Go for it band")
        # Go big research (owner, 14 Dec 2026): the rookie mark, rookies first, the All in record (opens, 44px, no amount)
        for label, page, want in (
                ("no mark", lambda h: h.replace('${x.mark ? chip(esc(x.mark), "good gbmark") : ""}', "", 1), r"no Higher ceiling mark"),
                ("rookie last", lambda h: h.replace("const G = (w.go_for_it || []).filter(x => x && x.name);",
                                                    "const G = (w.go_for_it || []).filter(x => x && x.name).reverse();", 1),
                 r"rookie Go for it row sits below"),
                ("no all in", lambda h: h.replace('const allIn = a => a && a.record ?', 'const allIn = a => false ?', 1), r"no All in button"),
                ("all in names a bid", lambda h: h.replace('<p class="meta">${esc(a.call || "")}</p>', '<p>Bid $99 to win.</p>', 1),
                 r"All in names an amount"),
                ("all in small", lambda h: h.replace("details.allin > summary { display: inline-flex; align-items: center; justify-content: center; min-height: 44px; min-width: 44px;",
                                                     "details.allin > summary { display: inline-flex; align-items: center; justify-content: center; min-height: 20px; height: 20px;", 1),
                 r"All in button is"),
                ("record twice", lambda h: h.replace('<p>${esc(a.record)}</p>', '<p>${esc(a.record)} ${esc(a.record)}</p>', 1), r"repeats a figure")):
            out = self.run_smoke(b, f"go for it ({label})", page=page)
            self.assertNotEqual(out.returncode, 0, label)
            self.assertRegex(out.stderr + out.stdout, want, label)

    def test_go_for_it_rank_names_the_week_after_kickoff(self):
        """Owner, 14 Dec 2026 ("These matchups have passed already ... It must be perfect site-wide"): a Go for it row
        whose reason is this week's rank says "this week" only while his game is to come. His game kicked off after the
        build: the page's clock shows the build's why_after ("had him WR30 for Week N"). Break: the page ignores it."""
        b = self.go_for_it_board()
        now = datetime.now(timezone.utc)
        b["generated_at"] = (now - timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
        g = next(x for x in b["waivers"]["go_for_it"] if x["player_id"] == "gb-other")
        g.update(why_after=f"Our numbers had him WR30 for Week {b['week']}",
                 week_ko=(now - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ"))
        expect = {"text": {"#goforit": [f"had him WR30 for Week {b['week']}"]}, "notext": {"#goforit": ["WR30 this week"]}}
        self.render(b, "go for it after kickoff", expect)
        out = self.run_smoke(b, "go for it (page clock ignored)", expect, page=lambda h: h.replace(
            "const goWhy = x => x.why_after && playedP({ kickoff_utc: x.week_ko }) ? x.why_after : (x.why || \"\");",
            "const goWhy = x => x.why || \"\";", 1))
        self.assertNotEqual(out.returncode, 0)
        self.assertIn("WR30 this week", out.stderr + out.stdout)

    def ret_board(self) -> dict:
        with fixtures.rb21_starts_once():
            b = build_board(fixtures.inputs())
        b["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        tg = b["waivers"]["targets"]
        self.assertGreaterEqual(len(tg), 2)
        self.no_ret_notes(b["waivers"])
        for i, x in enumerate(tg):
            x["ret_share"], x["ret_note"] = (0.4, True) if i == 0 else (0.0, False)
        return b

    @staticmethod
    def no_ret_notes(node) -> None:
        """Every ret_note in the waivers block off (the fixture's own stat lines may flag a real returner)."""
        if isinstance(node, dict):
            if "ret_note" in node:
                node["ret_note"] = False
            for v in node.values():
                Page.no_ret_notes(v)
        elif isinstance(node, list):
            for v in node:
                Page.no_ret_notes(v)

    def test_trades_board(self):
        """The Trades tab without the trade tools: the chart search leads ("Find a trade player"), up to 3
        suggested trades, a watch list (config trade_targets; top 3 offers each), the chart and past trades."""
        b = build_board(fixtures.inputs())
        b["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        b["trades"] = trades_block(b["team"]["roster_id"])
        self.render(b, "trades", {
            "views": [["trades", ["Find a trade player", "Suggested trades", "Your watch list", "Past trades"]]],
            "count": {"#trades .offer": 6, "#trades details.tgt": 2, "#trades #tc-body tr.pr": 60,
                      "#trades #tc-body tr.me": 2, "#trades .offer .chip.good": 2,
                      "#trades #trade-chart .tile": 14, "#trades #trade-ideas .offer": 2},
            "text": {"#trades": ["Caleb Douglas", "owned by Skattle Ranch", "Leans to you", "Fair",
                                 "You give", "You get", "2027 round 9", "15 FAAB", "Needs a pick", "deadline",
                                 "not keepable", "keep rd 10", "With Hail Murray", "$1 is worth 0.12",
                                 "Favoured Skattle Ranch by 11.2"],
                     "#about": ["Value = rest-of-season points over replacement"]},
            # The chart row's why (keeper weight) is no longer shown (owner, 5 Dec 2026).
            "notext": {"#trades": ["Your keepers for next season", "this season −3.8", "Leans to them", "not keepable in 2027"]}})

    def test_pick_hunt_board(self):
        """Get a pick (owner, 29 Nov): a round selector over every round of next season's draft, opening
        on the round a keeper needs; each holder with its cheapest fair offers (trades.build on the
        synthetic league in test_trades)."""
        import test_trades as TTR
        b = build_board(fixtures.inputs())
        b["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        b["trades"] = TTR.build(TTR.sixth_keepers())      # Contender needs its only 6th for its own keeper
        six = b["trades"]["pick_hunt"]["rounds"]["6"]
        self.render(b, "pick hunt", {
            "views": [["trades", ["Get a pick"]]],
            "count": {"#pick-hunt #ph-body details.row": len(six["teams"]), "#pick-hunt #ph-body .ph-mark": len(six["teams"]),
                      "#pick-hunt #ph-round option": 14},
            "text": {"#pick-hunt": ["2027 6th · a keeper needs it", "My RB1 as a 6th-round keeper", "Cheapest:",
                                    "Skattle Ranch", "holds 2", "Spare", "Needs it for C RB", "FAAB", "You give", "You get", "2027 round 6"],
                     "#about": ["A pick swap must give them about chart value"]},
            "notext": {"#trades": ["A pick swap must give them about chart value", "Why only these offers", "FAAB is worth about nothing"]}})
        # Round 3 (24 Dec 2026): the method sentences are behind How this works; drawn back in the view, the smoke test fails.
        self.assertIn("A pick swap must give them about chart value", " ".join(b["trades"]["pick_hunt"]["notes"]))
        out = self.run_smoke(b, "pick hunt notes in view", page=lambda h: h.replace(
            '<div id="ph-body">${pickHuntBody(H)}</div>', '<div id="ph-body">${pickHuntBody(H)}</div>${(H.notes || []).map(n => `<p class="meta">${esc(n)}</p>`).join("")}'))
        self.assertNotEqual(out.returncode, 0)
        self.assertIn("a method sentence is here", out.stderr + out.stdout)

    def test_sell_line_board(self):
        """Sell when out (owner, 23 Dec 2026: "Yes, under 10%"; trades.sell_block): a team under 10% for the
        playoffs sees one line leading Trades, its offers one tap away; a board without it shows none."""
        import test_sell_line as TSL
        import test_trades as TTR
        b = build_board(fixtures.inputs())
        b["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        b["trades"] = TTR.build(TSL.spare(0.005))
        sell = b["trades"]["sell"]
        self.assertTrue(sell and sell["offers"])
        n = len(sell["offers"])
        self.render(b, "sell line", {
            "exact": {"#trades > #trade-sell": 1, "#trades #trade-sell .offer": n,
                      "#trades > details:first-child#trade-sell": 1},
            "text": {"#trade-sell summary": [sell["line"]], "#trade-sell": ["With Contender", "You give", "You get"]}})
        b["trades"] = TTR.build(TSL.spare(0.20))
        self.assertIsNone(b["trades"]["sell"])
        self.render(b, "no sell line", {"exact": {"#trade-sell": 0}})
        b["trades"].pop("sell")
        self.render(b, "sell key absent", {"exact": {"#trade-sell": 0}})

    def test_trade_tools_board(self):
        """Suggested trades, the search box and the analyser (board.trades from a real
        trades.build + trade_tools.tools_block on the synthetic league in test_trade_tools)."""
        import test_trade_tools as TTT
        import trade_tools
        b = build_board(fixtures.inputs())
        b["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        u = TTT.league()
        blk = TTT.chart_block(u)
        blk.update(trade_tools.tools_block(u, blk))
        self.assertTrue(blk["suggested"])
        b["trades"] = blk
        n = min(3, len(blk["suggested"]))
        self.render(b, "trade tools", {
            "count": {"#trade-suggest .offer": n, "#trade-tools [data-tt-load]": n},
            "text": {"#trade-tools": ["Suggested trades", "Find a trade player", "Analyse an offer", "Analyse this trade"]}})
        # Suggested trades are fair (trade_tools.fair): every one is "even" by both sides' gains.
        self.assertTrue(all(o["fav"] == "even" for o in blk["suggested"]), blk["suggested"])

    def test_trades_sparse_board(self):
        """A trades block missing optional keys still draws (no chart, keepers, ideas or notes)."""
        b = build_board(fixtures.inputs())
        b["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        b["trades"] = {"targets": [{"player": {"name": "Caleb Douglas"},
                                    "offers": [{"give": [{"kind": "pick"}], "get": [{"name": "Caleb Douglas"}]}, {}]},
                                   {"player": {"name": "Nobody Offered"}}, {"offers": []}],
                       "ideas": [{"give": [{"kind": "faab"}], "partner": {"roster": 7}}],
                       "chart": [{"name": "Caleb Douglas"}, {"name": "No Numbers", "pos": "WR", "trend": None}],
                       "my_keepers": [{"name": "Kept Twice", "keepable": False}]}
        self.render(b, "trades sparse", {"count": {"#trades .offer": 3, "#trades #tc-body tr.pr": 2},
                                         "text": {"#trades": ["Caleb Douglas", "No offer we'd suggest", "With Roster 7"]}})

    def test_suggestions_board(self):
        """Suggestions cards: three long suggestions on every view, with the matchup card,
        a waiver plan and the Trades tab's deadline flag, still leave the lineup comparison,
        the ranked adds and the trade search on the first screen; a view without suggestions has no card."""
        import suggestions as SG
        b = build_board(fixtures.inputs())
        b["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        b["matchup"] = {"opponent": "A Very Long Opponent Team Name That Should Not Overflow", "win_prob": 0.48,
                        "my_mean": 118.4, "their_mean": 119.9, "my_p10": 92.1, "my_p90": 146.0,
                        "their_p10": 84.3, "their_p90": 137.2, "beat_median_prob": 0.571, "n": 20000}
        b["trades"] = trades_block(b["team"]["roster_id"])
        b["league_odds"] = {"week": 12, "playoff_teams": 6, "playoff_week_start": 15, "n": 1000, "teams": [
            {"roster_id": i, "team": f"Team {i}", "me": i == b["team"]["roster_id"], "rank_now": i, "wins_now": 12 - i,
             "losses_now": i, "playoff_prob": 0.3, "bye_prob": 0.0, "title_prob": 0.06, "wins": 12.6} for i in range(1, 13)],
            "swing": [{"week": 12, "opponent": 2, "opponent_name": "Joshank Redemption", "win_prob": 0.45,
                       "playoff_if_win": 0.57, "playoff_if_lose": 0.09}]}
        real = SG.suggestions(b)
        self.assertTrue(real["league"] and real["trades"])
        long_why = ("Etienne projects 9.6 vs 9.7 for McConkey at FLEX; McConkey plays later on Sunday night, "
                    "so check news before that kickoff and swap if out.")
        self.assertTrue(130 <= len(long_why) <= 140, len(long_why))      # as long as the cap allows (the smoke test holds it)
        three = [{"text": "Trade for a 2027 6th to keep Caleb Williams-Longname Junior today",
                  "why": long_why, "priority": p, "kind": "test"} for p in (1, 2, 3)]
        b["suggestions"] = {t: list(three) for t in ("week", "coming", "waivers", "trades", "league")}
        b["suggestions"]["wrap"] = []
        self.render(b, "suggestions", {
            "views": [["league", ["Playoff odds"]]],
            "count": {".sugg": 5, ".sugg details.sg": 15, ".sugg .sg.p1": 5, "#wrap .sugg": 0},
            "text": {"#sugg-week": ["Suggestions", "Trade for a 2027 6th", "Do now:"]},
            "notext": {"body": ["What I'd do"]}})
        b["suggestions"] = real
        self.render(b, "suggestions (computed)", {"views": [["league", ["Playoff odds"]]]})

    def odds_week_board(self, kick_h: float, state: str | None = None) -> dict:
        """The fixture board 6 hours after its build, with "Each week on its own" rows for this week and next; every game
        of the week kicks off kick_h hours from now (negative: before now); state: the build's matchup_state."""
        b = build_board(fixtures.inputs())
        now = datetime.now(timezone.utc)
        z = lambda d: d.strftime("%Y-%m-%dT%H:%M:%SZ")  # noqa: E731
        b["generated_at"] = z(now - timedelta(hours=6))
        b["clock"] = {**b["clock"], "built": b["generated_at"],
                      "kickoffs": {t: z(now + timedelta(hours=kick_h)) for t in b["clock"]["kickoffs"]}}
        b["matchup"] = {"opponent": "Roster Two", "win_prob": 0.58, "my_mean": 110.0, "their_mean": 104.0, "my_p10": 90.0,
                        "my_p90": 130.0, "their_p10": 85.0, "their_p90": 125.0, **({"matchup_state": state} if state else {})}
        w = b["week"]
        b["league_odds"] = {"week": w, "playoff_teams": 6, "playoff_week_start": 15, "n": 1000, "teams": [
            {"roster_id": i, "team": f"Team {i}", "me": i == b["team"]["roster_id"], "rank_now": i, "wins_now": 12 - i,
             "losses_now": i, "playoff_prob": 0.3, "bye_prob": 0.0, "title_prob": 0.06, "wins": 12.6} for i in range(1, 13)],
            "swing": [{"week": w, "opponent": 2, "opponent_name": "Roster Two", "win_prob": 0.58, "playoff_if_win": 0.57, "playoff_if_lose": 0.09},
                      {"week": w + 1, "opponent": 3, "opponent_name": "Roster Three", "win_prob": 0.51, "playoff_if_win": 0.6, "playoff_if_lose": 0.2}]}
        b.pop("suggestions", None)
        return b

    def test_each_week_on_its_own_follows_the_clock(self):
        """Owner, 14 Dec 2026 ("These matchups have passed already ... It must be perfect site-wide"): League's "Each week
        on its own" never shows this week's game as to come. Over by the page's clock (its last game ended after the build):
        the row is gone; under way: it says so; to come: as before. Break: the clock ignored, each case fails."""
        w = build_board(fixtures.inputs())["week"]
        over, live, ahead = self.odds_week_board(-5), self.odds_week_board(30, "live"), self.odds_week_board(30)
        self.render(over, "odds week over", {"views": [["league", ["Playoff odds"]]],
                                            "text": {"#league": [f"Week {w + 1} vs Roster Three"]},
                                            "notext": {"#league": [f"Week {w} vs Roster Two"]}})
        self.render(live, "odds week under way", {"views": [["league", ["Playoff odds"]]],
                                                  "text": {"#league": [f"Week {w} vs Roster Two", "Under way: odds at the last update"]}})
        self.render(ahead, "odds week to come", {"views": [["league", ["Playoff odds"]]],
                                                 "text": {"#league": [f"Week {w} vs Roster Two"]}, "notext": {"#league": ["Under way"]}})
        brk = lambda h: h.replace('const oddsWeekState = (b, w) => { if (!(b && isNum(w) && w === b.week)) return "projected"; const s = matchStates(b).now; return s === "settled" ? "over" : s; };',
                                  'const oddsWeekState = (b, w) => "projected";', 1)
        out = self.run_smoke(over, "odds week over (clock ignored)", {"views": [["league", ["Playoff odds"]]]}, page=brk)
        self.assertNotEqual(out.returncode, 0)
        self.assertIn("which is over", out.stderr + out.stdout)
        out = self.run_smoke(live, "odds week under way (clock ignored)", {"views": [["league", ["Playoff odds"]]]}, page=brk)
        self.assertNotEqual(out.returncode, 0)
        self.assertIn("under way but its row doesn't say so", out.stderr + out.stdout)

    def test_auto_sub_board(self):
        """A league with Sleeper's AutoSubs and a questionable starter: the card is "Auto-subs",
        names his sub and says how many are used (model._auto_subs)."""
        inp = fixtures.inputs()
        inp.league["settings"] = {**inp.league["settings"], "max_subs": 2}
        inp.sleeper_players["6"].update(injury_status="Questionable", injury_body_part="Hamstring")
        b = build_board(inp)
        b["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        a = [s for s in b["late_swap"] if s["kind"] == "auto_sub"]
        self.assertTrue(a)
        # The words are for seasoned managers (owner, 1 Dec 2026): the action and the numbers, as the
        # board wrote them; nothing about how Sleeper works. smoke.mjs holds every item to the cap.
        self.assertRegex(a[0]["text"], r"^(Auto-sub \w|Move \w+ to \w+)")
        # The deadline is stated once, in the words (owner, 24 Dec 2026: "Screenshot shows the auto sub time so
        # repetitively. State it once only"): no "Kicks off" line and no " · sub " time beside them.
        self.assertRegex(a[0]["text"], r"\b\d{1,2}:\d\d\b")
        self.render(b, "auto-subs", {"text": {"#late-swap": ["Auto-subs", a[0]["sub"]["name"], "1 of 2 used", a[0]["text"]]},
                                     "count": {"#late-swap .item .say": len(b["late_swap"])},
                                     "exact": {"#late-swap .item .meta": 0},
                                     "notext": {"#late-swap": ["Late swap", "swap in", "Sleeper", "mobile app", "inactive",
                                                               "after the first lock", " · sub ", "Kicks off"]}})

    def test_late_swap_deadline_once(self):
        """Owner, 24 Dec 2026 ("State it once only"): a late-swap item keeps its one "Kicks off" line while its words
        give no time, and drops it when its words already state that kickoff (a no-cover item: "by Sun 19:00")."""
        inp = fixtures.inputs()
        inp.league["settings"] = {**inp.league["settings"], "max_subs": 2}
        inp.sleeper_players["6"].update(injury_status="Questionable", injury_body_part="Hamstring")
        b = build_board(inp)
        b["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        s = next(x for x in b["late_swap"] if x["kind"] == "auto_sub")
        b["late_swap"] = [s]
        # The page's short(kickoff_utc) in SAST: the fixture's 17:00 UTC Sunday kickoff reads "Sun 19:00".
        self.assertEqual(s["kickoff_utc"], "2026-10-11T17:00:00Z")
        last = s["name"].split()[-1]
        s.update(kind="late_swap", sub=None, backup=None, auto_subs_used=None, auto_subs_allowed=None)
        s["text"] = f"Close call: {last} or Hotel."
        self.render(b, "late swap, no time in the words", {"week": ["Late swap"],
            "text": {"#late-swap .item": ["Kicks off", "19:00 SAST", s["text"]]},
            "exact": {"#late-swap .item .meta": 1}})
        s["text"] = f"Auto-sub a free agent for {last} by Sun 19:00. No bench player can cover him."
        s["no_cover"] = True
        self.render(b, "no cover, kickoff in the words", {"week": ["Late swap"],
            "text": {"#late-swap .item": [s["text"]]},
            "exact": {"#late-swap .item .meta": 0},
            "notext": {"#late-swap": ["Kicks off"]}})
        # Its words give another player's time only: his own kickoff stays, once.
        s["text"] = f"Close call: {last} or Hotel; decide by Sun 15:00."
        self.render(b, "late swap, another time in the words", {"week": ["Late swap"],
            "text": {"#late-swap .item": ["Kicks off", "19:00 SAST", s["text"]]},
            "exact": {"#late-swap .item .meta": 1}})

    def run_smoke(self, board: dict, label: str, expect: dict | None = None, page=None, timeout: int = 120,
                  stamp: bool = True):
        """The smoke test's own result (render() asserts it passes): for checks that must fail.
        page: a function that breaks index.html on purpose (its text in, the broken text out)."""
        self.as_built(board, stamp)
        with tempfile.TemporaryDirectory() as site:
            html = (ROOT / "index.html").read_text()
            if page:
                broken = page(html)
                self.assertNotEqual(broken, html, "the deliberate break changed nothing")
                html = broken
            (Path(site) / "index.html").write_text(html)
            (Path(site) / "data").mkdir()
            (Path(site) / "data" / "board.json").write_text(json.dumps(board))
            return subprocess.run(["node", str(ROOT / "tests" / "smoke.mjs"), site, label, json.dumps(expect or {})],
                                  cwd=ROOT, capture_output=True, text=True, timeout=timeout)

    # ---- Start/Sit tab (owner, 14 Dec 2026) and Trades in More ----
    def ss_board(self, trades: bool = True, section: bool = True) -> dict:
        b = build_board(fixtures.inputs())
        # 6 hours ago: Clock Carl's game (kicked off 5 hours ago) ended after the build (start_sit_block)
        b["generated_at"] = (datetime.now(timezone.utc) - timedelta(hours=6)).strftime("%Y-%m-%dT%H:%M:%SZ")
        if trades:
            b["trades"] = trades_block()
        if section:
            b["start_sit"] = start_sit_block(b["week"])
        else:
            b.pop("start_sit", None)
        return b

    def test_start_sit_flow(self):
        """smoke.mjs startSitFlow: the bar is This week, Waivers, Start/Sit, Wrap, More; Trades is in More and #trades
        still opens it; both halves open empty (and after a reload); the chooser finds accents, teams and positions,
        shows at most 50 and keeps 44px targets; two players light exactly one half green with Start (the other Sit),
        none when equal, none with a missing number, a ruled-out player loses, a no-shared-slot line, 'Both games have
        started'; no Sleeper numbers, no team name, no sideways scroll, no JS error."""
        b = self.ss_board()
        self.render(b, "start/sit", ss_expect(b["week"]))

    def test_start_sit_without_trades(self):
        b = self.ss_board(trades=False)
        self.render(b, "start/sit, no trades", ss_expect(b["week"]))

    def test_start_sit_missing_section(self):
        """No section on the board: a plain message, no halves, no JS error (the smoke fails on one)."""
        self.render(self.ss_board(section=False), "start/sit missing")

    def test_start_sit_wrong_week_is_unavailable(self):
        """The section's week must be the week the header shows; another week reads as not available."""
        b = self.ss_board()
        b["start_sit"]["week"] = b["week"] + 1
        self.render(b, "start/sit wrong week")

    def test_start_sit_many_rows(self):
        """900 rows: the chooser still shows 50 (smoke checks the cap) and the page draws."""
        b = self.ss_board()
        b["start_sit"]["rows"] += [{"id": f"x{i}", "n": f"Filler {i}", "p": "WR", "t": "AAA", "o": "fa", "v": 1.0 + i / 1000, "r": [0, 1, 3]} for i in range(900)]
        self.render(b, "start/sit 900 rows", ss_expect(b["week"]))

    def ss_breaks(self, name, page, expect=None):
        b = self.ss_board()
        out = self.run_smoke(b, name, expect or ss_expect(b["week"]), page=page)
        self.assertNotEqual(out.returncode, 0, f"{name}: the smoke test passed a deliberately broken page")
        return out

    def test_start_sit_note_stays_out(self):
        """The note under the halves is gone (owner, 24 Dec 2026: "Remove the explanation below. The "week 16"
        things. KISS"); its one sentence lives behind ⓘ. Putting it back fails the smoke test."""
        b = self.ss_board()
        self.render(b, "start/sit no note", {**ss_expect(b["week"]), "text": {"#about": ["is lit green"]},
                                             "notext": {"#startsit": ["lit green", "Spread and total are our estimate"]}})
        out = self.ss_breaks("note back", lambda h: h.replace(
            '`<div class="ss-verdict" role="status" hidden></div>`}`;',
            '`<div class="ss-verdict" role="status" hidden></div>`}<p class="meta">Week ${esc(S.week)}: the higher number is lit green. It\'s his chance to play times his healthy points.</p>`;'))
        self.assertIn("the view explains itself", out.stderr + out.stdout)

    @on_purpose
    def test_start_sit_deliberate_breaks(self):
        """Each rule fails the smoke test when broken: a preselected player, the lower number lit, equal numbers lit,
        a ruled-out player not losing, the slot line gone, the word "slot", a Doubtful player lit to start, a player with no
        team read as on bye, Trades missing from More, Trades back in the bar."""
        pre = self.ss_breaks("preselect", lambda h: h.replace("  ssDraw();\n}\ndocument.getElementById(\"startsit\")", "  SS.a = SS.rows[0]; ssDraw();\n}\ndocument.getElementById(\"startsit\")"))
        self.assertIn("preselected", pre.stderr)
        low = self.ss_breaks("lower lit", lambda h: h.replace('win = a.v > b.v ? "a" : "b"', 'win = a.v < b.v ? "a" : "b"'))
        self.assertIn("lit green", low.stderr + "Start")
        self.ss_breaks("equal lit", lambda h: h.replace('if (n1(a.v) === n1(b.v)) notes.push("Too close to call");', 'if (false) notes.push("Too close to call");'))
        self.ss_breaks("ruled out wins", lambda h: h.replace('win = ra > rb ? "a" : "b"; notes.push(ssWhy(l));', 'win = ra > rb ? "b" : "a"; notes.push(ssWhy(l));'))
        self.ss_breaks("no slot line", lambda h: h.replace('notes.push("They can\'t fill the same lineup spot in this league")', 'void 0'))
        self.ss_breaks("the word slot", lambda h: h.replace("They can't fill the same lineup spot in this league", "They can't fill the same slot in this league"))
        self.ss_breaks("doubtful starts", lambda h: h.replace('const ra = ssRank(ka), rb = ssRank(kb);', 'const ra = ssRank(ka === "doubt" ? "ok" : ka), rb = ssRank(kb === "doubt" ? "ok" : kb);'))
        self.ss_breaks("no team reads bye", lambda h: h.replace('const game = g ? "" : !r.t || r.why', 'const game = g ? "" : false || r.why'))
        self.ss_breaks("trades gone from More", lambda h: h.replace('btn.hidden = false; el.dataset.off = "";', 'btn.hidden = true; el.dataset.off = "";'))
        self.ss_breaks("trades back in the bar", lambda h: h.replace('<button type="button" data-view="startsit">', '<button type="button" data-view="trades"><span>Trades</span></button><button type="button" data-view="startsit">'))
        kick = self.ss_breaks("kickoff shown again", lambda h: h.replace('const game = g ? "" : !r.t ||', 'const game = g && g.ko ? esc(localWhen(g.ko)) : g ? "" : !r.t ||'))
        self.assertIn("kickoff", kick.stderr)
        nctx = self.ss_breaks("table rows missing", lambda h: h.replace('<div class="ss-head">', '<div class="ss-head" data-x="1">').replace('${rows}', '').replace('${tag}</div>${rows}', '${tag}</div>'))
        self.assertIn("Matchup", nctx.stderr)
        self.ss_breaks("rows not aligned", lambda h: h.replace('grid-template-rows: subgrid;', ''))
        self.ss_breaks("missing side not a dash", lambda h: h.replace('${lines[x.key] ? esc(lines[x.key]) : "–"}', '${lines[x.key] ? esc(lines[x.key]) : ""}'))
        self.ss_breaks("winner column not green", lambda h: h.replace('.ss-half.win .ss-head { background: var(--good); color: var(--on-good); }', ''))
        self.ss_breaks("green on colour only", lambda h: h.replace('<span class="ss-tag">Start</span>', '<span class="ss-tag"></span>'))

    @on_purpose
    def test_future_weeks_name_breaks(self):
        """Owner, 14 Dec 2026 ("I want coming weeks name changed to future weeks"): the old name shown anywhere, or
        #/future-weeks not opening the view, fails the smoke test."""
        old = self.ss_breaks("old name in More", lambda h: h.replace("<b>Future weeks</b>", "<b>Coming weeks</b>", 1))
        self.assertIn("Future weeks", old.stderr)
        note = self.ss_breaks("old name in a note", lambda h: h.replace('note("Future weeks", "For each week', 'note("Coming weeks", "For each week', 1))
        self.assertIn("Coming weeks", note.stderr)
        alias = self.ss_breaks("no #/future-weeks", lambda h: h.replace('const HASH_ALIAS = { "future-weeks": "coming" };', "const HASH_ALIAS = {};", 1))
        self.assertIn("#/future-weeks", alias.stderr)
        # The page writes the new name (review, 15 Dec 2026): writing the old #/coming fails.
        writes = self.ss_breaks("writes #/coming", lambda h: h.replace('const VIEW_HASH = { coming: "future-weeks" };', "const VIEW_HASH = {};", 1))
        self.assertIn("not #/future-weeks", writes.stderr)

    @on_purpose
    def test_dec24_page_trims_breaks(self):
        """Owner, 24 Dec 2026 ("Remove future weeks from bottom of this week tab ... State it once only"): a Future weeks
        card back on This week, or the auto-sub's kickoff line back beside its words, fails the smoke test."""
        html = (ROOT / "index.html").read_text()
        tail = "+ ccAlert + swapCard;"
        self.assertEqual(html.count(tail), 1)
        card = ('+ ccAlert + swapCard + `<section class="card"><div class="ch"><h2>Future weeks</h2>'
                '<a class="meta" href="#/future-weeks" data-goto="coming">Open ›</a></div></section>`;')
        fw = self.ss_breaks("Future weeks card back", lambda h: h.replace(tail, card, 1))
        self.assertIn("This week still has a Future weeks block", fw.stderr)
        # A week with no game (a bye) has none either.
        head = "noGameWeek(b) ? noGameCard(b)\n"
        self.assertEqual(html.count(head), 1)
        bye = self.run_smoke(self.playoff_board("bye"), "Future weeks card back on a bye", {},
                             page=lambda h: h.replace(head, "noGameWeek(b) ? noGameCard(b) + " + card[len("+ ccAlert + swapCard + "):-1] + "\n", 1))
        self.assertNotEqual(bye.returncode, 0)
        self.assertIn("This week still has a Future weeks block", bye.stderr + bye.stdout)
        kl = "      ${kickLine(s)}\n"
        self.assertEqual(html.count(kl), 1)
        old_meta = ('      <div class="meta">Kicks off ${when(s.kickoff_utc)} SAST${s.kind === "auto_sub" && s.sub && s.sub.kickoff_utc'
                    ' ? ` · sub ${short(s.sub.kickoff_utc)}` : ""}</div>\n')
        inp = fixtures.inputs()
        inp.league["settings"] = {**inp.league["settings"], "max_subs": 2}
        inp.sleeper_players["6"].update(injury_status="Questionable", injury_body_part="Hamstring")
        b = build_board(inp)
        b["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.assertTrue(any(s["kind"] == "auto_sub" for s in b["late_swap"]))
        out = self.run_smoke(b, "auto-sub kickoff line back", page=lambda h: h.replace(kl, old_meta, 1))
        self.assertNotEqual(out.returncode, 0)
        self.assertIn("states its deadline", out.stderr + out.stdout)

    @on_purpose
    def test_start_sit_next_game_breaks(self):
        """Owner, 14 Dec 2026 ("These matchups have passed already ... This should never happen"): each break fails the
        smoke test: a game that ended after the build kept as the matchup (the page's clock ignored), a later week's
        game without its week, the build's next-week game read from this week's games, no "Different weeks" line."""
        clk = self.ss_breaks("page clock ignored", lambda h: h.replace('  if (!(g ? ssState(r) === "final" : SS.under)) return r;', '  return r;'))
        self.assertIn("a game that is over", clk.stderr)
        lab = self.ss_breaks("no week label", lambda h: h.replace('return o && ssNext(r) ? `Week ${r.wk} ${o}` : o;', 'return o;'))
        self.assertIn("doesn't say Week", lab.stderr)
        self.ss_breaks("this week's games only", lambda h: h.replace("(ssNext(r) ? SS.S.gn : SS.S.g || {})?.[r.t]", "(SS.S.g || {})[r.t]"))
        dw = self.ss_breaks("no different-weeks line", lambda h: h.replace("if (wa !== wb && ra !== undefined", "if (false && ra !== undefined"))
        self.assertIn("Different weeks", dw.stderr)
        # a bye named as a next game ("Bye Man's next game is Week N" beside "Bye Man is on bye in Week N")
        bye = self.ss_breaks("bye named as a next game", lambda h: h.replace("if (wa !== wb && ra !== undefined && rb !== undefined)", 'if (wa !== wb && ssKind(a) !== "none" && ssKind(b) !== "none")'))
        self.assertIn('says "Different weeks"', bye.stderr)

    def ss_unconfirmed_board(self) -> dict:
        """ss_board plus Long Larry: locked, his game (JJJ) kicked off 4 h 20 ago, the build saw it past 4 h with
        Sleeper's feed still calling it not complete (board.clock.unconfirmed, confirm_wait_h 3)."""
        b = self.ss_board()
        ko = (datetime.now(timezone.utc) - timedelta(hours=4, minutes=20)).strftime("%Y-%m-%dT%H:%M:%SZ")
        S = b["start_sit"]
        S["g"]["JJJ"] = {"op": "KKK", "ko": ko, "spr": 1.0, "tot": 44.0, "imp": 22.5}
        S["rows"].append({"id": "18", "n": "Long Larry", "p": "WR", "t": "JJJ", "o": "fa", "v": 9.0, "lk": 1, "gs": "live", "pts": 7.4,
                          "r": [2, 8, 16], "nx": {"v": 8.5, "h": 8.5, "pp": 1, "r": [2, 8, 15]}})
        c = dict(b.get("clock") or {})
        c.update(game_length_h=4.0, confirm_wait_h=3.0, kickoffs={**(c.get("kickoffs") or {}), "JJJ": ko}, unconfirmed=["JJJ"])
        b["clock"] = c
        return b

    def test_start_sit_unconfirmed_game_stays_this_week(self):
        """Final follow-up R3 (issue 7): a game the build saw unconfirmed is on for the page until kickoff + 7 h, so
        at 4 h 20 Start/Sit keeps it as his matchup ("7.4 so far · Game on"), never "at the last update", his next
        week, "Final" or "As of". The page ignoring board.clock.unconfirmed fails the smoke test."""
        b = self.ss_unconfirmed_board()
        nw = b["week"] + 1
        pair = {"a": "18", "b": "1", "win": "b", "aText": ["7.4 so far", "Game on", "vs KKK"],
                "aNotText": ["at the last update", f"Week {nw}", "Final", "As of"], "notNotes": ["Different weeks"]}
        self.render(b, "start/sit, unconfirmed game", {"startSit": {"pairs": [pair]}})
        out = self.run_smoke(b, "start/sit, unconfirmed ignored", {"startSit": {"pairs": [pair]}},
                             page=lambda h: h.replace("CLOCK.unconf = new Set(Array.isArray(c.unconfirmed) ? c.unconfirmed.map(String) : []);",
                                                      "CLOCK.unconf = new Set();"))
        self.assertNotEqual(out.returncode, 0, "the page called an unconfirmed game over and the smoke test passed")
        self.assertIn("Game on", out.stderr)

    # ---- Wrap during a week under way (board.wrap.live, owner, 7 Dec 2026) ----
    def live_wrap_board(self, prev: bool = True, mutate=None) -> dict:
        b = build_board(fixtures.inputs())
        b["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        old = json.loads((ROOT / "tests" / "data" / "wrap_week10.json").read_text())
        live = live_wrap_block(13)
        if mutate:
            mutate(live)
        b["wrap"] = {"season": 2026, "week": 13, "live": live, "prev": old if prev else None}
        return b

    LIVE_EXPECT = {
        "views": [["wrap", ["Biggest misses", "Your calls"]]],
        "text": {"#wrap": ["Biggest misses", "scored", "projected", "Hurt in game" if False else "Before kickoff we gave you 39%", "6th of 12",
                           "Travis Etienne Jr.", "against the Model's lineup", "Week 10 wrap"],
                 "#wrap > details.fold": ["Week 10 wrap", "Week 10 player review"]},
        "notext": {"#wrap .wv-lede": ["Sleeper", "Slp", "slot"], "#wrap": ["Game by game", "What hit", "Your changes beat ours", "Ours would"]},
        "count": {"#wrap > details.fold": 1, "#wrap .wv-worm svg": 1, "#wrap #wrap-misses": 1}}

    # ---- One team score, every view (owner, 28 Dec 2026: "Wrap and this week give me different point totals.
    # Fix it. ... Is should be pulled from one source, should it not?") ----
    def team_score_board(self, final: bool = False) -> tuple[dict, dict]:
        """A mid-week board (or a final one): my starters played but Late Golf (to play), the opponent with two
        still to play, the simulation mean apart from the rows, and the Wrap on this week. Returns the board and
        what every view must print (board.score, written out here from the rows, independently of the build)."""
        b = build_board(fixtures.inputs())
        now = datetime.now(timezone.utc)
        z = lambda d: d.strftime("%Y-%m-%dT%H:%M:%SZ")  # noqa: E731
        b["generated_at"] = z(now)
        by = {p["id"]: p for p in b["players"]}
        total, left = 0.0, []
        for i, l in enumerate(b["lineup"]):
            p = by[l["player_id"]]
            p.pop("slot_value", None)
            p["in_doubt"] = False
            if p["name"] == "Late Golf" and not final:
                p.update(kickoff_utc=z(now + timedelta(days=1)), locked=False, game_state=None, actual_pts=None,
                         exp_pts=11.04)
                total += 11.0
                left.append("Golf")
            else:
                pts = round(5.13 + 2.1 * i, 2)
                p.update(kickoff_utc=z(now - timedelta(hours=5)), locked=True, game_state="final", actual_pts=pts)
                total += pts
        me = float(f"{total:.1f}")
        them, left_them = (101.3, []) if final else (104.2, ["Smith", "Jones"])
        b["late_swap"], b["suggestions"] = [], {}
        b["score"] = {"me": me, "them": them, "left_me": left, "left_them": left_them, "final": final}
        b["matchup"] = {"opponent": "Rivals", "win_prob": 0.61, "my_mean": round(me + 3.3, 1), "their_mean": 99.9,
                        "my_p10": 80.0, "my_p90": 150.0, "their_p10": 70.0, "their_p90": 140.0, "n": 20000,
                        "my_points": round(total - (0 if final else 11.0), 2), "their_points": 77.7}
        live = live_wrap_block(13)
        live["week"] = b["week"]
        live["matchup"].update({"me": round(total - (0 if final else 11.0), 2), "them": 77.7,
                                "my_left": ["Late Golf"] if not final else [], "their_left": ["A Smith", "B Jones"] if not final else []})
        b["wrap"] = {"season": 2026, "week": b["week"], "live": live, "prev": None}
        f1 = lambda v: f"{v:.1f}"  # noqa: E731
        expect = {"me": f1(me), "them": f1(them), "markMe": "" if final else "Golf to play",
                  "markThem": "" if final else "Smith, Jones to play"}
        return b, expect

    def test_team_score_reads_the_same_in_every_view(self):
        """The team score and the opponent's read the same in This week's hero (h2 and both bars), the Starters band
        and the Wrap hero, with the same to-play mark; the simulation mean (3.3 more) is printed nowhere."""
        b, t = self.team_score_board()
        self.render(b, "team score, mid-week", {"teamScore": t, "notext": {"#matchup": [f"{b['matchup']['my_mean']:.1f}"]}})

    def test_team_score_final_is_points_scored(self):
        b, t = self.team_score_board(final=True)
        self.assertEqual(t["me"], f"{b['score']['me']:.1f}")
        self.render(b, "team score, final", {"teamScore": {**t, "where": [["week", "#compare #grp-start"], ["wrap", "#wrap .wv-lede"]]}})

    def test_one_source_every_view(self):
        """Each number the audit found in two views (reports/one_source_audit.md) reads one field everywhere, on a
        board whose second copies disagree on purpose: Wrap's "now N%" is the hero ring's matchup.win_prob (its own
        copy says 55%); the median line's "N to play" is board.score's (its own count says 5); the FAAB tile is
        waivers.faab_left (the plan's copy says $7); a player in doubt reads "13.8*" (his healthy number) on his row
        and in Start/Sit, never value x chance (11.3)."""
        b, _ = self.team_score_board()
        live = b["wrap"]["live"]
        live["matchup"]["win_prob_now"] = 0.55
        live["median"] = {"rank": 4, "teams": 12, "margin": 3.2, "above": True, "my_left": 5}
        b["waivers"]["plan"]["faab_left"] = 7.0
        faab = f"${round(b['waivers']['faab_left'])}FAAB now"
        golf = next(p for p in b["players"] if p["name"] == "Late Golf")
        golf.update(in_doubt=True, healthy_pts=13.8, exp_pts=11.3, p_play=0.82,
                    injury={**(golf.get("injury") or {}), "status": "Questionable"})
        row = next(r for r in b["start_sit"]["rows"] if r["id"] == golf["id"])
        row.update(v=11.3, h=13.8, d=1, pp=0.82, r={"p10": 0.0, "p50": 10.0, "p90": 25.0},
                   rp={"p10": 5.0, "p50": 13.8, "p90": 27.0})
        row.pop("x", None)
        half = (f'(d => {{ d.innerHTML = ssHalf("a", {json.dumps(row)}, null, 40, []); return d.textContent.replace(/\\s+/g, " "); }})'
                '(document.createElement("div"))')
        same = [{"q": "win % this week", "value": "now 61%", "not": ["now 55%"], "where": [["wrap", "#wrap .wv-lede"]]},
                {"q": "win % this week, ring", "value": "61", "where": [["week", "#matchup"]]},
                {"q": "left to play, median line", "value": ", 1 to play", "not": [", 5 to play"], "where": [["wrap", "#wrap"]]},
                {"q": "FAAB", "value": faab, "not": ["$7FAAB now"], "where": [["waivers", "#waivers .tile"]]},
                {"q": "a player in doubt, this week", "value": "13.8*", "not": ["11.3"],
                 "where": [["week", f'#compare [data-pid="{golf["id"]}"] summary'], ["js", half]]}]
        self.render(b, "one source, every view", {"same": same})

    def ros_board(self) -> tuple[dict, dict]:
        """The fixture board (kicker Kick Juliet: rest of season 10.6 delivered, 12.1 if he plays; drop Trey Charlie
        4.3 / 5.0) plus a spare DEF among the drop candidates whose rest of season is its gain over the kept one
        (0.0). Returns the board and the texts each view must print."""
        b = build_board(fixtures.inputs())
        b["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        P = {p["id"]: p for p in b["players"]}
        w = b["waivers"]
        k, d = P[w["kicker"]["mine"]["id"]], next(p for p in b["players"] if p["name"] == "Trey Charlie")
        f1 = lambda v: f"{v:.1f}"  # noqa: E731
        t = {"k": f1(k["ros"]["value_if_plays"]), "k_po": f1(k["ros"]["playoff_avg_if_plays"]),
             "k_old": f1(w["kicker"]["mine"]["ros"]), "d": f1(d["ros"]["value_if_plays"]), "d_old": f1(d["ros"]["value"]),
             "k_id": k["id"], "d_id": d["id"]}
        assert t["k"] != t["k_old"] and t["d"] != t["d_old"], "the fixture's delivered and if-plays weeks must differ"
        w["drop_candidates"].append({"player_id": "GB", "name": "Packers", "pos": "DEF", "ros": 0.0, "spare": True,
                                     "this_week": None, "this_week_played": False, "byes": [], "starter": False,
                                     "reason": "spare DEF: Defense is better; Packers adds 0.0 a week over him"})
        return b, t

    def test_rest_of_season_one_basis(self):
        """Audit row 7 ("The page shows if-plays per week"; owner, 28 Dec 2026: "Is should be pulled from one
        source"): my kicker's rest of season reads the lineup row's if-plays week on This week and on Waivers ("Yours
        ... ROS", "Playoffs"), never the delivered 10.6; a drop line reads the dropped player's row number, never the
        delivered 4.3; a spare DEF's weekly gain (0.0) never prints as a value with "/wk"."""
        b, t = self.ros_board()
        same = [{"q": "kicker rest of season", "value": f"ROS {t['k']} · Playoffs {t['k_po']}", "not": [f"ROS {t['k_old']}"],
                 "where": [["waivers", "#waivers .meta"]]},
                {"q": "kicker rest of season, row", "value": t["k"], "where": [["week", f'#compare [data-pid="{t["k_id"]}"]']]},
                {"q": "drop line", "value": f"{t['d']}/wk", "not": [f"{t['d_old']}/wk"],
                 "where": [["waivers", '#adds li[data-drop="Trey Charlie"]']]},
                {"q": "drop's row", "value": f"Rest of season {t['d']}/wk", "where": [["week", f'#compare [data-pid="{t["d_id"]}"]']]},
                {"q": "spare DEF", "value": "Packers", "not": ["0.0/wk"], "where": [["waivers", '#waivers [data-drop="Packers"]']]}]
        self.render(b, "rest of season, one basis", {"same": same})

    @on_purpose
    def test_rest_of_season_one_basis_break(self):
        """Deliberate break: Waivers' "Yours" line back on the K/DEF card's own delivered number fails the smoke test."""
        b, _ = self.ros_board()
        out = self.run_smoke(b, "rest of season, Yours delivered", page=lambda h: h.replace(
            "ROS ${n1(rosWk(k.mine.id, k.mine.ros))}", "ROS ${n1(k.mine.ros)}"))
        self.assertNotEqual(out.returncode, 0, "Waivers showed the delivered rest of season and the smoke test passed")
        self.assertIn("the lineup row's rest of season", out.stderr)

    def test_opponent_kicked_off_since_the_build_comes_off_his_total(self):
        """One rule for both sides (week timing D2): an opponent starter still to play at the build whose game has
        kicked off since comes off his total (his row number, never kept as projection) and leaves the "Them:" mark,
        in This week's hero and in the Wrap alike, by the same page code as my side (board.score.rows_them)."""
        b, t = self.team_score_board()
        now = datetime.now(timezone.utc)
        z = lambda d: d.strftime("%Y-%m-%dT%H:%M:%SZ")  # noqa: E731
        b["generated_at"] = z(now - timedelta(hours=2))
        b["score"]["rows_them"] = [{"name": "Smith", "kickoff": z(now - timedelta(hours=1)), "pts": 12.3},
                                   {"name": "Jones", "kickoff": z(now + timedelta(days=1)), "pts": 9.0}]
        t = {**t, "them": f"{b['score']['them'] - 12.3:.1f}", "markThem": "Jones to play",
             "where": [["week", "#matchup"], ["wrap", "#wrap .wv-lede"]]}
        self.render(b, "team score, opponent kicked off since the build", {"teamScore": t})

    def test_team_score_odd_rosters(self):
        """Odd rosters (proof r2): shared surnames to play on both sides (first and last name, the build's
        short_names), a long name, no opponent (score.them null), an unknown listing string and a starter in doubt
        with no cover each render with no JS error and print one team score per side in the hero, the Starters band
        and the Wrap."""
        now = datetime.now(timezone.utc)
        later = (now + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ")

        def to_play(b, name, exp, **kw):
            p = next(p for p in b["players"] if p["id"] == b["lineup"][0]["player_id"])
            p.update(name=name, kickoff_utc=later, locked=False, game_state=None, actual_pts=None, exp_pts=exp, **kw)
            return p

        def shared(b):
            to_play(b, "Ace Golf", 9.0)
            next(p for p in b["players"] if p["name"] == "Late Golf")["name"] = "Bo Golf"
            b["score"].update(left_them=["Ka Smith", "Le Smith"], rows_them=[{"name": "Ka Smith", "kickoff": later, "pts": 50.0},
                                                                             {"name": "Le Smith", "kickoff": later, "pts": 54.2}])
            return "Ace Golf, Bo Golf to play", "Ka Smith, Le Smith to play"

        def long_name(b):
            next(p for p in b["players"] if p["name"] == "Late Golf")["name"] = "Christopher Rodriguez-Washington III"
            return "Rodriguez-Washington to play", "Smith, Jones to play"

        def no_opponent(b):
            b["score"].update(them=None, left_them=[], rows_them=[])
            b["matchup"].update(opponent=None, their_mean=None)
            return "Golf to play", None

        def listing(status, cover):
            def f(b):
                g = next(p for p in b["players"] if p["name"] == "Late Golf")
                g.update(p_play=0.8, healthy_pts=13.8, exp_pts=11.04, injury={**(g.get("injury") or {}), "status": status})
                b["late_swap"] = [] if cover else b["late_swap"]
                return "Golf to play", "Smith, Jones to play"
            return f

        for label, edit in (("shared surnames", shared), ("long name", long_name), ("no opponent", no_opponent),
                            ("unknown listing", listing("Day-To-Day?", True)), ("in doubt, no cover", listing("Questionable", False))):
            with self.subTest(label):
                b, _ = self.team_score_board()
                mark_me, mark_them = edit(b)
                self.as_built(b)
                f1 = lambda v: None if v is None else f"{v:.1f}"  # noqa: E731
                self.render(b, f"team score, {label}", {"teamScore": {"me": f1(b["score"]["me"]), "them": f1(b["score"]["them"]),
                                                                      "markMe": mark_me, "markThem": mark_them or ""}})

    def test_no_board_score_prints_no_total(self):
        """A board built before board.score (another team's kept last-good board): no team total anywhere, no
        second computation, no JS error."""
        b, _ = self.team_score_board()
        b.pop("score")
        self.render(b, "team score, none", {"teamScore": {"none": True}}, stamp=False)

    def test_wrap_live(self):
        """From the first kickoff the Wrap is that week: running score, game by game in kickoff order (beats for
        players who played, one quiet line for those still to play, no projection), what hit, my calls; last week's
        wrap is one fold. smoke.mjs: no JS error, 44px, no sideways scroll, no Sleeper numbers, the heading rules."""
        self.render(self.live_wrap_board(), "wrap live", self.LIVE_EXPECT)

    def test_wrap_live_drops_last_weeks_suggestions(self):
        """While a week is under way (wrap.live) the Wrap's lines about the finished earlier week (wrap_bench,
        wrap_lesson) are last week's: the page drops them and shows the rest (index.html renderSuggestions,
        WRAP_PAST). smoke.mjs counts what the page should show by the same rule (viewSugg), so a board with
        three Wrap suggestions, two of them last week's, shows one with no "more" control. The live board of
        11 Dec 2026 failed here: the smoke expected all three ("Suggestions shows 1 items, expected 3")."""
        b = self.live_wrap_board()
        b["suggestions"]["wrap"] = [
            {"text": "Week 12: 18.4 points left on your bench", "why": "Scored 100.1 to 88.0.", "priority": 2, "kind": "wrap_bench", "expires_utc": None},
            {"text": "Lesson: start the RB with the carries", "why": "Volume beat matchup again.", "priority": 2, "kind": "wrap_lesson", "expires_utc": None},
            {"text": "A challenger beat our WR number", "why": "By 0.3 points a game over 4 weeks.", "priority": 3, "kind": "wrap_challenger", "expires_utc": None}]
        self.render(b, "wrap live, last week's suggestions", {"views": [["wrap", ["Biggest misses"]]],
                                                              "text": {"#wrap": ["A challenger beat our WR number"]},
                                                              "notext": {"#wrap": ["18.4 points left on your bench", "Lesson: start the RB"]},
                                                              "count": {"#wrap > #sugg-wrap details.sg": 1}})

    def test_wrap_live_without_last_week(self):
        """A live week with no finished wrap behind it (the season's first weeks): no fold, nothing breaks."""
        b = self.live_wrap_board(prev=False)
        self.render(b, "wrap live, no prev", {"views": [["wrap", ["Biggest misses"]]], "notext": {"#wrap": ["Sleeper", "Week 10 wrap"]},
                                              "count": {"#wrap > details.fold": 0}})

    def test_wrap_live_sparse(self):
        """Only Thursday's game is on: one window, nothing else; and a block with its optional parts missing."""
        def thurs(L):
            L["windows"] = L["windows"][:1]
            L["players"] = [p for p in L["players"] if p["window"] == L["windows"][0]["key"]]
            L.update(median=None, metrics=[], range_hits={"hit": 0, "n": 0, "middle": 0, "over": 0, "under": 0}, lineup={"known": False, "changes": []})
            L["matchup"].update(win_prob_before=None, win_prob_now=None, my_left=[], their_left=[])
        self.render(self.live_wrap_board(mutate=thurs), "wrap live, sparse", {"views": [["wrap", ["Biggest misses"]]], "notext": {"#wrap .wv-lede": ["Sleeper", "NaN", "undefined"], "#wrap": ["NaN", "undefined"]}})
        self.render(self.live_wrap_board(mutate=lambda L: [L.pop(k) for k in ("windows", "players", "opponent_players", "metrics", "median", "lineup", "range_hits")]),
                    "wrap live, bare", {"notext": {"#wrap": ["NaN", "undefined"]}})

    def test_wrap_live_trailing_without_odds(self):
        """Trailing with no win chance on the board (null) is "Behind, and still live", never "As good as lost"
        (null <= 0.01 is true in JavaScript)."""
        def behind(L):
            L["matchup"].update(state="trailing", win_prob_now=None, win_prob_before=None)
        self.render(self.live_wrap_board(mutate=behind), "wrap live, trailing no odds",
                    {"text": {"#wrap .wv-lede": ["Behind, and still live."]}, "notext": {"#wrap .wv-lede": ["As good as lost"]}})

    def frozen_wrap_board(self, review: bool = True) -> dict:
        """The week's games are over: the last live block, kept (frozen), with the finished review of the same week."""
        def over(L):
            L["frozen"] = True
            L["matchup"].update(state="won", my_left=[], their_left=[])
            L["median"]["my_left"] = 0
            for w in L["windows"]:
                w["state"] = "final"
            for p in L["players"]:
                if p["state"] != "final":
                    p.update(state="final", pts=11.0, played=True, verdict="hit", band="middle")
        b = self.live_wrap_board(mutate=over)
        if review:
            b["wrap"]["prev"] = {**b["wrap"]["prev"], "week": 13}
        return b

    def test_wrap_frozen_reads_as_a_result(self):
        """After the week's games: "Week 13: won", the score once, no live words, the review as "Week 13 review"."""
        self.render(self.frozen_wrap_board(), "wrap frozen", {
            "views": [["wrap", ["Your calls"]]],
            "text": {"#wrap .wv-lede": ["Week 13: won", "Before kickoff we gave you 39%."], "#wrap > details.fold": ["Week 13 review"]},
            "notext": {"#wrap .wv-lede": ["Scores as of", "now 99.9%", "Sleeper"], "#wrap": ["Playing now"]},
            "count": {"#wrap > details.fold": 1}})

    def test_wrap_frozen_before_the_review_is_ready(self):
        """Last week's wrap still rides along, labelled as last week's, until this week's review exists."""
        b = self.frozen_wrap_board(review=False)
        self.render(b, "wrap frozen, review pending", {"text": {"#wrap .wv-lede": ["Week 13: won"], "#wrap > details.fold": ["Week 10 wrap"]},
                                                      "notext": {"#wrap > details.fold": ["Week 13 review"]}})

    def test_wrap_frozen_before_the_final_whistle(self):
        """The kept block's last build ran while a game was on (live.over false: the Tuesday 04:10 build with Monday
        night under way, the usual case): the week is over, the score is as of that build, and no result or live words."""
        def cut(L):
            L["frozen"], L["over"] = True, False
        self.render(self.live_wrap_board(mutate=cut), "wrap frozen, cut short", {
            "text": {"#wrap .wv-lede": ["Week 13 is over", "Final scores aren't in yet; they land after the next build."]},
            "notext": {"#wrap .wv-lede": ["Scores as of", "still live", "final", "As good as won", "Week 13: won", "now 99.9%"]}})

    def test_wrap_frozen_read_before_the_last_games_final(self):
        """Owner, 16 Dec 2026: "It can't still say data as of before last game ended." A kept block whose scores were
        read before the last game's final (live.final_in false) never reads as the result, even when every one of our
        players had finished; once a build after the final has them (final_in true) it reads normally."""
        b = self.frozen_wrap_board()
        b["wrap"]["live"]["final_in"] = False
        self.render(b, "wrap frozen, finals not in", {
            "text": {"#wrap .wv-lede": ["Week 13 is over", "Final scores aren't in yet"]},
            "notext": {"#wrap .wv-lede": ["Week 13: won", "Scores as of"]}})
        b["wrap"]["live"]["final_next"] = False      # kept without inputs: no build will bring them
        self.render(b, "wrap frozen, finals not in, none coming", {
            "text": {"#wrap .wv-lede": ["Final scores aren't in yet."]},
            "notext": {"#wrap .wv-lede": ["after the next build", "Week 13: won"]}})
        b["wrap"]["live"]["final_in"] = True
        self.render(b, "wrap frozen, finals in", {"text": {"#wrap .wv-lede": ["Week 13: won"]},
                                                  "notext": {"#wrap .wv-lede": ["Final scores aren't in yet", "Scores as of"]}})

    def test_wrap_live_read_after_a_kickoff_it_had_to_come(self):
        """A board built before Monday night's kickoff and read after it (other teams' boards are rebuilt at 04:10 only):
        the block's scores are the build's, so "Scores as of" shows even when it equals Updated."""
        b = self.live_wrap_board()
        b["generated_at"] = b["wrap"]["live"]["as_of"]          # built (and scored) before the Monday window's kickoff
        self.render(b, "wrap live, read after a kickoff", {"text": {"#wrap .wv-lede": ["Scores as of"]}})

    def test_best_adds_after_his_game(self):
        """A free agent whose game this week kicked off before the build (waivers.targets[].this_week_played): no
        This week number or in-doubt words; the build is the authority on games before it, so the flag, not the
        page clock, says so. The unflagged row keeps its This week tile. The second row is "21", given a
        real start week (fixtures.rb21_starts_once; a row lists only when he'd play for me)."""
        with fixtures.rb21_starts_once():
            b = build_board(fixtures.inputs())
        b["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        t0, t1 = b["waivers"]["targets"][:2]
        t0.update(this_week_played=True, in_doubt=True, this_week_p_play=0.6, injury="Questionable")
        t1["this_week_played"] = False
        self.render(b, "best adds, played", {
            "text": {f'#adds details[data-pid="{t1["player_id"]}"]': ["This week"], f'#adds details[data-pid="{t0["player_id"]}"]': ["Kicked off"]},
            "notext": {f'#adds details[data-pid="{t0["player_id"]}"]': ["This week", "to play"]}})

    def test_wrap_live_repeats_are_cut(self):
        """The stat appears once per player (one mark), no "As expected" list, no "Scores as of" when it equals Updated."""
        def same(L):
            L["as_of"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.render(self.live_wrap_board(mutate=same), "wrap live, no repeats", {
            "notext": {"#wrap .wv-lede": ["Scores as of"], "#wrap": ["As expected:"]}})

    def test_wrap_old_shape(self):
        """No live block (a finished week): the Wrap draws as before, player review first, no live parts."""
        b = self.live_wrap_board()
        b["wrap"] = b["wrap"]["prev"]
        self.render(b, "wrap old shape", {"views": [["wrap", ["Player review"]]],
                                          "count": {"#wrap #wrap-misses": 0, "#wrap #review": 1}, "notext": {"#wrap": ["Game by game", "Still to play"]}})

    @on_purpose
    def test_wrap_live_breaks(self):
        """Each rule broken on purpose fails the smoke test: a JS error on either shape, a sideways scroll, and a
        projection (or a beat) for a player who hasn't played."""
        html = (ROOT / "index.html").read_text()
        # a JS error in the live Wrap
        out = self.run_smoke(self.live_wrap_board(), "wrap live (js error)", self.LIVE_EXPECT,
                             page=lambda h: h.replace("function wvMisses(L) {", "function wvMisses(L) { null.boom;"))
        self.assertNotEqual(out.returncode, 0, "a JS error in the live Wrap passed")
        # ... and in the old shape
        old = self.live_wrap_board()
        old["wrap"] = old["wrap"]["prev"]
        out = self.run_smoke(old, "wrap old (js error)", {"views": [["wrap", ["Player review"]]]},
                             page=lambda h: h.replace("function wrapBody(w, b) {", "function wrapBody(w, b) { null.boom;"))
        self.assertNotEqual(out.returncode, 0, "a JS error in the old Wrap passed")
        # a sideways scroll
        out = self.run_smoke(self.live_wrap_board(), "wrap live (scroll)", self.LIVE_EXPECT,
                             page=lambda h: h.replace(".wv-worm svg {", ".wv-worm svg { min-width: 900px;"))
        self.assertNotEqual(out.returncode, 0, "a sideways scroll in the live Wrap passed")
        # an arrow marking over or under, a miss with no colour, the game-by-game section back
        out = self.run_smoke(self.live_wrap_board(), "wrap live (arrow)", self.LIVE_EXPECT,
                             page=lambda h: h.replace('<b class="tone-${tone}">scored', '<b class="tone-${tone}">${gap > 0 ? "▲ " : "▼ "}scored'))
        self.assertNotEqual(out.returncode, 0, "an arrow in the Wrap passed")
        out = self.run_smoke(self.live_wrap_board(), "wrap live (no colour)", self.LIVE_EXPECT,
                             page=lambda h: h.replace('<b class="tone-${tone}">scored', '<b>scored'))
        self.assertNotEqual(out.returncode, 0, "a miss with no colour passed")
        out = self.run_smoke(self.live_wrap_board(), "wrap live (ours)", self.LIVE_EXPECT,
                             page=lambda h: h.replace("against the Model\'s lineup</span>", "ours vs yours</span>"))
        self.assertNotEqual(out.returncode, 0, "'Ours' in Your calls passed")
        self.assertIn("Wrap", html)

    # ---- Draft board (More; board.draft, owner, 7 Dec 2026) ----
    def draft_board(self) -> dict:
        b = build_board(fixtures.inputs())
        b["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        b["draft"] = draft_block()
        return b

    def test_draft_board(self):
        """Next season's draft under More: the hero names who is likely there at my first pick, position chips,
        rows in expert-rank order (the unranked last, in ADP order) with the ADP small, a band at each of my
        picks (a round without one says so), likely keepers struck through and mine marked, and a tap opens
        one line: this season's scoring rank. smoke.mjs checks every row against the
        board, the chips, the keepers switch, "Show all", 44px controls and no sideways scroll."""
        b = self.draft_board()
        self.render(b, "draft", {
            "views": [["draft", ["At 1.05, likely there: Draftee Number4, Draftee Number5, Draftee Number6", "Draft board"]]],
            "text": {"#draft #draft-hero": ["2027 draft"],
                     "#draft #draft-src": ["Expert rank: FantasyPros dynasty overall (no redraft list yet), 04 Dec · Sleeper PPR ADP, 07 Dec",
                                           "order from the standings after Week 12"],
                     "#draft #draft-list .grp": ["Your pick 1.05", "Your pick 2.08", "keeper: Draftee Number33", "Round 3", "no pick",
                                                 "Your pick 4.08"],
                     "#draft details.row.minekeep": ["Your keeper · rd 2"],
                     "#draft details.row.kept": ["likely kept · Skattle Ranch"],
                     "#draft details.row[data-pid=d3] .rowbody": ["On this season's scoring: #40 overall, RB1"],
                     "#draft details.row[data-pid=d0] .rowbody": ["On this season's scoring: #1 overall, RB1"],
                     "#draft details.row[data-pid=d0] .dnum": ["1", "ADP 1.3"],
                     "#draft details.row[data-pid=d2] .dnum": ["30", "ADP 3.4"],
                     "#draft details.row[data-pid=d5] .rowbody": ["No 2026 games: no number until he plays"],
                     "#sheet [data-go=draft]": ["Draft board", "2027 · your first pick 1.05"]},
            "count": {"#draft .dchip": 7, "#draft #draft-list .grp.mine": 3, "#draft details.row.kept": 2,
                      "#draft details.row.minekeep": 1},
            "notext": {"#draft": ["Your pick 5.05", "Round 6", "pts", "Likely keeper ·", "spots", "than drafters", "Experts #", "▲", "▼"], "#about": ["ADP"], "#keepers": ["ADP"]}})

    def test_draft_board_for_another_team_and_without_picks(self):
        """Another member's board (?team=) draws its own draft block; a board with no likely keepers has no
        switch, and one with no picks still has a hero."""
        b = self.draft_board()
        d = b["draft"]
        for p in d["players"]:
            p.pop("keeper", None)
        d["my_picks"], d["no_pick_rounds"], d["experts"] = [], [], None
        self.render(b, "draft-bare", {
            "views": [["draft", ["You hold no picks in this draft yet"]]],
            "text": {"#draft #draft-src": ["Sleeper PPR ADP, 07 Dec · order from the standings after Week 12."],
                     "#draft #draft-list details.row[data-pid=d0] .dnum": ["1.3"]},   # no expert list: the ADP is the number
            "notext": {"#draft": ["Experts", "Show likely keepers", "Your pick"]}})

    @on_purpose
    def test_draft_board_rules_are_load_bearing(self):
        """Each rule broken on purpose fails the smoke test: an entry with no board.draft, a keeper not struck
        through, rows left in ADP order, an arrow beside the ADP, a second number in the opened row, the ADP on another view,
        and a Sleeper projection beside the ADP."""
        b = self.draft_board()
        bare = {k: v for k, v in b.items() if k != "draft"}
        entry = '<button type="button" class="mi" data-go="draft" hidden>'
        out = self.run_smoke(bare, "draft-entry", page=lambda h: h.replace(entry, entry.replace(" hidden", "")).replace(
            """item = document.querySelector('[data-go="draft"]');""", "item = null;"))
        self.assertIn("Draft board in the menu without board.draft", out.stderr)
        for label, brk, said in (
                ("draft-strike", lambda h: h.replace("#draft details.row.kept > summary .n { text-decoration: line-through;", "#draft details.row.kept > summary .n {"),
                 "isn't struck through"),
                ("draft-adp-order", lambda h: h.replace("const order = [...D.players].sort((a, c)", "const order = [...D.players]; void ((a, c)"), "(expert order)"),
                ("draft-arrow", lambda h: h.replace("""? `<small>ADP ${n1(p.adp)}</small>`""", """? `<small>▲ ADP ${n1(p.adp)}</small>`"""), "drafter-gap arrow"),
                ("draft-verdict", lambda h: h.replace("""${o.pos_rank ? `, ${esc(o.pos_rank)}` : ""}</div>`;""", """${o.pos_rank ? `, ${esc(o.pos_rank)}` : ""}. About where drafters take him.</div>`;"""),
                 "verdict on the drafters"),
                ("draft-cut", lambda h: h.replace("DRAFT_FIRST = 46;", "DRAFT_FIRST = 20;"), 'rows before "Show all"'),
                ("draft-tiles", lambda h: h.replace("""${o.pos_rank ? `, ${esc(o.pos_rank)}` : ""}</div>`;""", """${o.pos_rank ? `, ${esc(o.pos_rank)}` : ""}</div><div class="meta">${n1(o.proj_pts)} pts</div>`;"""),
                 "opened row"),
                ("draft-sleeper", lambda h: h.replace("<span>Show likely keepers</span>", "<span>Show likely keepers. Sleeper projects 250.1</span>"),
                 "shows Sleeper's numbers"),
                ("draft-small", lambda h: h.replace(".dchip { min-width: 44px; min-height: 44px;", ".dchip { min-width: 30px; min-height: 30px;"), "under 44px")):
            out = self.run_smoke(b, label, page=brk)
            self.assertNotEqual(out.returncode, 0, f"{label}: the break passed")
            self.assertIn(said, out.stderr, label)
        b["suggestions"] = {**(b.get("suggestions") or {}), "week": [{"priority": 3, "text": "His ADP is 5.4", "why": "x", "players": []}]}
        out = self.run_smoke(b, "draft-adp-elsewhere")
        self.assertIn("shows the ADP outside the draft board", out.stderr)

    # ---- Your lineup starts on the first screen: every board shape, and a small phone (360x640) ----
    SIZES = [[360, 640], [390, 664]]

    def crowded_board(self) -> dict:
        """What sits above Your lineup, at its longest: a build-problem notice (the taller of the two
        notices; with the age warning as well a 360x640 phone is 25px short, see BACKLOG), the matchup
        with a long opponent name and three suggestions of 139 characters each."""
        b = build_board(fixtures.inputs())
        b["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        b["warnings"] = ["Trades: left out of this build"]
        b["matchup"] = {"opponent": "A Very Long Opponent Team Name That Should Not Overflow", "win_prob": 0.6234,
                        "my_mean": 118.4, "their_mean": 109.9, "my_p10": 92.1, "my_p90": 146.0,
                        "their_p10": 84.3, "their_p90": 137.2, "beat_median_prob": 0.571, "n": 20000}
        long = " ".join(["lineup"] * 20)
        self.assertEqual(len(long), 139)
        b["suggestions"]["week"] = [{"text": long, "why": long, "priority": p, "kind": "lineup"} for p in (1, 2, 3)]
        return b

    # The fold's rule in index.html (fitSuggestions), broken on purpose both ways.
    NEVER_FOLD = ("window.innerHeight * 0.75) fold(true)", "window.innerHeight * 75) fold(true)")
    ALWAYS_FOLD = ("window.scrollY > window.innerHeight * 0.75) fold(true)", "window.scrollY > -1) fold(true)")

    def test_lineup_starts_on_the_first_screen_under_three_long_suggestions(self):
        """Where three suggestions would push Your lineup below the first screen, the first shows and
        "2 more" opens the rest, so the lineup starts on the first screen at 360x640 and 390x664 even
        on the most crowded board; unfolding shows all three and the control is 44px (firstScreen).
        With the fold broken on purpose (all three shown), the check fails."""
        b = self.crowded_board()
        first = {"firstScreenOnly": True, "firstScreen": {"sizes": self.SIZES, "folded": True}}
        out = self.run_smoke(b, "first screen (crowded)", first)
        self.assertEqual(out.returncode, 0, out.stderr or out.stdout)
        out = self.run_smoke(b, "first screen (fold broken)", first, page=lambda h: h.replace(*self.NEVER_FOLD))
        self.assertNotEqual(out.returncode, 0)
        self.assertRegex(out.stderr + out.stdout, r"first screen/board\.json at 360×640: #compare starts \d+px down")
        b["warnings"] = []
        self.render(b, "crowded", {"noLeague": True, "count": {"#sugg-week details.sg": 3, "#sugg-week .sg-more:not([hidden])": 1},
                                   "text": {"#sugg-week .sg-more": ["2 more"]}})

    def test_three_short_suggestions_all_show_with_nothing_folded(self):
        """The fold applies only where it is needed (review, 2 Dec 2026: it hid a "do now" on boards
        where everything fitted). The owner's fixture board with three short suggestions and no notice
        shows all three and no "N more" at both phone sizes, with the lineup on the first screen.
        Folding everywhere, as before, fails the check."""
        b = build_board(fixtures.inputs())
        b["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        b["warnings"] = []
        b["suggestions"]["week"] = [{"text": t, "why": "The why, one tap away.", "priority": p, "kind": "test"}
                                    for p, t in enumerate(("Set an auto-sub for a starter in doubt", "Check news before the late game",
                                                           "One close call at FLEX"), 1)]
        first = {"firstScreenOnly": True, "firstScreen": {"sizes": self.SIZES, "folded": False}}
        out = self.run_smoke(b, "first screen (three short)", first)
        self.assertEqual(out.returncode, 0, out.stderr or out.stdout)
        self.assertRegex(out.stdout, r"at 360×640: #compare \d+px \(limit 480px\), 3 of 3 suggestions showing\n")
        out = self.run_smoke(b, "first screen (always folded)", first, page=lambda h: h.replace(*self.ALWAYS_FOLD))
        self.assertNotEqual(out.returncode, 0)
        self.assertRegex(out.stderr + out.stdout, r"at 360×640: suggestions folded, expected all showing and no \"more\" control")
        self.assertRegex(out.stderr + out.stdout, r"at 360×640: suggestions folded though #compare starts \d+px down with all 3 showing")

    def test_lineup_starts_on_the_first_screen_on_every_built_board(self):
        """A dev check, never part of the deploy gate (owner first: another team's board must not fail
        the owner's deploy, and 12 boards at two sizes cost Actions minutes): it runs only when
        PAGE_BOARDS names a build's folder (scripts/dev/boards.py build --out), and reads each board
        in its boards/ as data/board.json at both phone sizes. The lineup starts on the first screen
        and the suggestions fold only where they must. Three boards or more, so several shapes are read.
        The owner's built board has its own check (test_live_board_if_built)."""
        if not os.environ.get("PAGE_BOARDS"):
            self.skipTest("a dev check: set PAGE_BOARDS=<a build's folder> (scripts/dev/README.md)")
        src = Path(os.environ["PAGE_BOARDS"])
        boards = sorted((src / "boards").glob("*.json"), key=lambda p: (len(p.stem), p.stem)) if (src / "boards").is_dir() else []
        self.assertGreaterEqual(len(boards), 3, f"{src}: fewer than three boards")
        with tempfile.TemporaryDirectory() as site:
            shutil.copy(ROOT / "index.html", site)
            (Path(site) / "data" / "boards").mkdir(parents=True)
            for p in boards:
                shutil.copy(p, Path(site) / "data" / "boards" / p.name)
            shutil.copy(boards[0], Path(site) / "data" / "board.json")
            expect = {"firstScreenOnly": True, "firstScreen": {"boards": [f"boards/{p.name}" for p in boards], "sizes": self.SIZES}}
            out = subprocess.run(["node", str(ROOT / "tests" / "smoke.mjs"), site, f"first screen ({len(boards)} boards)", json.dumps(expect)],
                                 cwd=ROOT, capture_output=True, text=True, timeout=600)
            self.assertEqual(out.returncode, 0, out.stderr or out.stdout)

    def test_every_importance_class_has_a_label(self):
        """Waivers: the class "starter soon" reads "Starts soon" on its chip (was "auto-sub", a class gone
        since the owner's 11 Dec 2026 rule: a starter in doubt is no waiver need); a class the page has no
        label for fails the smoke test (the chip would show the build's raw word), "auto-sub" included."""
        b = build_board(fixtures.inputs())
        b["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        imp = b["waivers"]["targets"][0]["importance"]
        imp["class"], imp["why"] = "starter soon", "Starts soon · W14"
        for st in b["waivers"]["plan"]["steps"]:
            if (st.get("importance") or {}).get("why", "").startswith("Starts now"):
                st["importance"] = {**st["importance"], "class": "starter soon", "why": "Starts soon · W14"}
        self.render(b, "importance label", {"noLeague": True, "text": {"#waivers .chips": ["Starts soon"]}, "notext": {"#waivers .chips": ["starter soon"]}})
        imp["class"] = "auto-sub"
        self.assertNotEqual(self.run_smoke(b, "importance label (auto-sub gone)", {"noLeague": True}).returncode, 0)
        imp["class"] = "mystery"
        out = self.run_smoke(b, "importance label (missing)", {"noLeague": True})
        self.assertNotEqual(out.returncode, 0)
        self.assertIn('importance class "mystery" has no label', out.stderr + out.stdout)

    def test_the_questionable_line_sits_last_in_waivers(self):
        """Owner, 11 Dec 2026: one line at the end of Waivers names my starters in doubt
        (waivers.questionable_line). The fixture's Questionable WR "6" gives it; it is the view's last
        element, within 140 characters, and survives display.public_board."""
        import display
        b = build_board(fixtures.inputs())
        line = b["waivers"].get("questionable_line")
        self.assertTrue(line and line.startswith("Questionable: Foxtrot"), line)
        self.assertLessEqual(len(line), 140)
        pub = display.public_board(b)
        self.assertEqual(pub["waivers"]["questionable_line"], line)
        pub["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.render(pub, "questionable line", {"noLeague": True, "count": {"#waivers > #questionable:last-child": 1},
                                                "text": {"#waivers > #questionable:last-child": [line]}})
        b["waivers"].pop("questionable_line")
        self.render(b, "no questionable line", {"noLeague": True, "notext": {"#waivers": ["Questionable:"]}})

    # ---- Schedule tags (board.sched): a later week's opponent and its rank against his position ----
    # Owner, 1 Dec 2026: "upcoming schedule makes me think Okonkwo can be dropped next week instead of
    # Strange." Later weeks' numbers don't price the opponent, so the page shows him beside each one.
    def sched_board(self) -> dict:
        """The fixture board with one synthetic cell of each kind in the three places a later week shows
        (Future lineups, Playoff opponents, a Best-adds row and its drop): away and home, both edges of
        the thirds of 32 teams (10th tough, 11th and 22nd middle, 23rd soft), no rank yet, and a bye."""
        b = build_board(fixtures.inputs())
        b["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        b["sched"]["games"] = {f"T{i:02d}": {} for i in range(32)}
        w = b["future"]["weeks"][0]
        rows = [l for l in w["lineup"] if l.get("name") and not l.get("out")]
        cells = [("DAL", False, 22), ("KC", True, 10), ("NYJ", False, 23), ("HOU", True, 11), ("SEA", True, None)]
        self.assertGreaterEqual(len(rows), len(cells))
        for l, (opp, home, rank) in zip(rows, cells):
            l["sched"] = {"week": w["week"], "opp": opp, "home": home, "rank": rank, "games": 5 if rank else 2}
        po = b["coming"]["playoffs"][0]
        po["starter"] = True
        po["opps"] = [{"week": 15, "opp": "@DAL", "home": False, "rank": 22, "games": 5}, {"week": 16, "opp": None},
                      {"week": 17, "opp": "SEA", "home": True, "rank": None, "games": 2}]
        t = b["waivers"]["targets"][0]
        self.assertTrue(t["drop"]["sched_sum"]["next"])
        late = [{"week": 15, "opp": "DAL", "home": False, "rank": 22, "games": 5}, {"week": 16, "bye": True},
                {"week": 17, "opp": "KC", "home": True, "rank": 1, "games": 5}]
        # Week 14 is one of the next four and Weeks 15-17 are in both lists: four cells, not seven.
        t["sched_sum"] = {"next": [{"week": 14, "opp": "NYJ", "home": True, "rank": 32, "games": 5}] + late, "playoffs": late}
        return b

    def test_schedule_tags_show_beside_later_weeks(self):
        b = self.sched_board()
        pid = b["waivers"]["targets"][0]["player_id"]
        self.render(b, "schedule tags", {"noLeague": True,
                    "text": {"#fw-body": ["@DAL 22nd", "KC 10th", "@NYJ 23rd", "HOU 11th", "SEA"], "table.po": ["@DAL 22nd", "BYE", "SEA"],
                             f'#adds details.row[data-pid="{pid}"] .rowbody > .sstrip': ["W14", "NYJ 32nd", "W15", "@DAL 22nd", "W16", "BYE", "W17", "KC 1st"],
                             "#about": ["1st = toughest", "Projections after next week don't use them"]},
                    "count": {"#fw-body .st.tough": 1, "#fw-body .st.soft": 1, "#fw-body .st.mid": 2,
                              f'#adds details.row[data-pid="{pid}"] .rowbody > .sstrip .sc': 4, "#adds .droplist li .sstrip": 1}})

    # Each rule of the tags, broken on purpose in index.html: what the page loses, and the smoke test's words.
    SCHED_BREAKS = {
        "a Future-lineups row without its tag": (("</b>${tag}</span></summary>", "</b></span></summary>"),
                                                 r"Future lineups Week \d+: .+ plays @DAL but shows no opponent tag"),
        "a tag without its rank": (('<span class="r">${ordinal(c.rank)}</span>', ""), r"tag \"@DAL\" has no rank number \(the board ranks that opponent 22nd\)"),
        "the thirds moved": (('fromTough <= k ? "tough"', 'fromTough < k ? "tough"'), r"tag \"KC 10th\" is coloured \"mid\", not \"tough\""),
        "Playoff opponents without tags": (("schedTag(o) || esc(o.opp)", "esc(o.opp)"), r"Playoff opponents: .+ Week 15 plays @DAL but shows no opponent tag"),
        "a drop row without its strip": (("${schedStrip(x.drop.sched_sum)}", ""), r"drop row: .+ shows no schedule strip"),
        "an add without its strip": (("const strip = schedStrip(x.sched_sum);", 'const strip = "";'), r"Best adds: .+ shows no schedule strip"),
        "a week counted twice in the strip": (("&& !seen.has(c.week) && seen.add(c.week)).sort((a, c) => a.week - c.week);\n  return cells.length", "&& seen.add(c.week)).sort((a, c) => a.week - c.week);\n  return cells.length"),
                                              r"schedule strip has 7 weeks, not 4"),
        "How this works without the rank's line": ((" Projections after next week don't use them.", ""), r"How this works doesn't say what the opponent rank is"),
    }

    @on_purpose
    def test_a_broken_schedule_tag_fails_the_smoke_test(self):
        b = self.sched_board()
        for what, ((old, new), words) in self.SCHED_BREAKS.items():
            with self.subTest(what):
                out = self.run_smoke(b, f"schedule tags ({what})", {"noLeague": True}, page=lambda h: h.replace(old, new))
                self.assertNotEqual(out.returncode, 0, what)
                self.assertRegex(out.stderr + out.stdout, words)

    # ---- The free-agent check (scripts/fa_check.py, owner 13 Dec 2026): How this works only ----
    def fa_board(self) -> dict:
        b = build_board(fixtures.inputs())
        b["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        b["waivers"]["fa_check"] = [
            {"name": "Ann Back", "pos": "RB", "team": "DAL", "ours_listed": True, "reason": None},
            {"name": "Bo Wide", "pos": "WR", "team": "KC", "ours_listed": False, "reason": "we have him lower"},
            {"name": "Cy End", "pos": "TE", "team": "SEA", "ours_listed": False, "reason": "his game has kicked off"}]
        return b

    def test_the_free_agent_check_shows_in_how_this_works_only(self):
        self.render(self.fa_board(), "free-agent check",
                    {"text": {"#about #fa-check": ["Free agents Sleeper projects highest at FLEX this week", "Ann Back", "on your list",
                                                    "Bo Wide", "we have him lower", "Cy End", "his game has kicked off"]},
                     "notext": {"#waivers": ["Free agents Sleeper projects highest"], "#week": ["Free agents Sleeper projects"]}})

    def test_a_board_without_the_check_draws_no_list(self):
        b = self.fa_board()
        b["waivers"]["fa_check"] = []
        self.render(b, "free-agent check empty", {"notext": {"#about": ["Free agents Sleeper projects highest"]}})

    @on_purpose
    def test_the_free_agent_check_outside_how_this_works_fails_the_smoke_test(self):
        b = self.fa_board()
        for what, page, words in (
                ("on another view", lambda h: h.replace('<div id="coming" class="view" hidden></div>',
                 '<div id="coming" class="view" hidden><details id="fa-check"><summary>Free agents Sleeper projects highest at FLEX this week</summary></details></div>', 1)
                 .replace('el.innerHTML = buildStatus(b) + `<section class="card about"><h2>How this works', 'document.getElementById("coming").insertAdjacentHTML("beforeend", "<p>Free agents Sleeper projects highest at FLEX this week</p>"); el.innerHTML = buildStatus(b) + `<section class="card about"><h2>How this works', 1),
                 r"shows the free-agent check outside How this works"),
                ("missing from How this works", lambda h: h.replace("+ model + bench + faCheck + notes", "+ model + bench + notes"),
                 r"the free-agent check has 0 of 3 rows"),
                ("a number on a row", lambda h: h.replace('esc(r.reason || "not listed")', 'esc(r.reason || "not listed") + " 12.4 pts"'),
                 r"row too long or carries a number")):
            with self.subTest(what):
                out = self.run_smoke(b, f"free-agent check ({what})", {}, page=page)
                self.assertNotEqual(out.returncode, 0, what)
                self.assertRegex(out.stderr + out.stdout, words)

    # ---- Concise rows (owner, 2 Dec 2026): one fact, one place, in the fewest marks ----

    def concise_board(self) -> dict:
        """The fixture board with the owner's screenshot on it: a QB with his own qb entry, a receiver in doubt
        with the three adjustment sentences, his quarterback and his team's odds."""
        b = build_board(fixtures.inputs())
        b["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        P = {p["id"]: p for p in b["players"]}
        qb = P[next(l["player_id"] for l in b["lineup"] if l["slot"] == "QB")]
        wr = P[next(l["player_id"] for l in b["lineup"] if l["slot"] == "WR")]
        game = {"opp": "TEN", "home": False, "spread": 5.5, "total": 47.5, "implied": 26.5, "locked": False, "game_state": None, "actual_pts": None,
                "kickoff_utc": (datetime.now(timezone.utc) + timedelta(days=2)).strftime("%Y-%m-%dT%H:%M:%SZ")}
        qb.update(game, exp_pts=19.6, healthy_pts=20.5, p_play=0.954, injury={}, slot_value=None,
                  qb={"starter": qb["name"], "new_qb": False, "quality": 0.84},
                  team_state={"playoff_prob": 0.23, "eliminated": False, "clinched": False})
        wr.update(game, home=True, spread=-3.0, implied=22.3, exp_pts=8.7, healthy_pts=12.1, p_play=0.723, slot_value=None,
                  injury={"status": "Questionable", "body_part": "Back", "practice": None},
                  flags=[{"code": "p_play", "level": "medium", "text": "72% to play (status and practice, 2020+ reports): 12.1 healthy"},
                         {"code": "injury", "level": "medium", "text": "Questionable (Back). Ranked on his healthy role"}],
                  adjustments=[{"label": "Game script", "pct": 7.6, "points": 1.2, "detail": "shootout, total 47.5, underdog by 3"},
                               {"label": "Matchup", "pct": 3.0, "points": 0.4, "detail": "opponent allows 1.52x average to the position"},
                               {"label": "Weather", "pct": -0.9, "points": -0.1, "detail": "wind 8 mph", "wind_dir_deg": 225},
                               # The public form (owner, 6 Dec 2026): a whole percent, a tone and the teammates out.
                               {"label": "Injuries around him", "pct": 9, "tone": "good", "detail": "teammates out",
                                "out": [{"name": "Parker Washington", "pos": "WR", "status": "Out"},
                                        {"name": "Brian Thomas", "pos": "WR", "status": "IR"}]}],
                  qb={"starter": "J.Daniels", "new_qb": False, "quality": 0.84, "good_pct": 52, "pts_effect": 0.4})
        b["late_swap"], b["suggestions"] = [], {}
        self.qb_row, self.wr_row = (f'#compare details.row[data-pid="{p["id"]}"]' for p in (qb, wr))
        return b

    def test_rows_are_concise(self):
        """The opponent beside the name, no matchup or "Ours" line, the game line in one tile, chips as title,
        number and a short mark, no QB rating on the QB's own row, and an asterisk for a player in doubt
        whose opened row has the one chance line. smoke.mjs holds every board's rows to the same rules."""
        b = self.concise_board()
        q, w = self.qb_row, self.wr_row
        self.render(b, "concise rows", {
            "text": {f"{q} > summary .nm": ["@TEN"], f"{q} .rowbody > .tiles": ["Team 26.5", "O/U 47.5"],
                     f"{q} .rowbody": ["Playoff odds 23%"],
                     f"{w} > summary .nm": ["vs TEN"], f"{w} > summary .pts": ["12.1*"], f"{w} .doubt": ["* 72% to play; 12.1 is his healthy number · Questionable (Back)"],
                     f"{w} .rowbody > .tiles": ["Team 22.3", "O/U 47.5"],
                     # Plain facts only: no factor %, points, QB rating or percentile (owner, 5 Dec 2026).
                     f"{w} .rowbody": ["Game script · shootout", "Matchup · 1.52× allowed", "Weather · ↑ 8 mph", "QB Daniels",
                                       "Injuries +9%", "Teammates out: Parker Washington (WR), Brian Thomas (WR)"],
                     "#about": ["* on a number = in doubt", "green helps by 3% or more", "his team's implied points and the game's total (O/U)"]},
            "count": {f"{w} > summary .ast": 1, f"{w} .rowbody .qbline": 1, f"{q} .rowbody > .tiles .tile": 2,
                      f'{q} .rowbody .tile [aria-label="Team implied 26.5 points, over/under 47.5"]': 1,
                      f'{w} .rowbody .tile [aria-label="Team implied 22.3 points, over/under 47.5"]': 1,
                      # from the south-west (225°): the arrow points where it blows, north-east (45°)
                      f'{w} .rowbody [aria-label="wind 8 mph from the south-west"] .windarrow[style*="rotate(45deg)"]': 1},
            "notext": {f"{q} .rowbody > .tiles": ["▲", "▼", "±", "−5.5", "5.5 ", "PK", "Team implied"],
                                 f"{w} .rowbody > .tiles": ["▲", "▼", "±", "+3", "−3", "PK", "Team implied"],
                       "#about": ["▲ favoured", "the spread", "− favoured", "counting missed games"], "#week": ["left out of averages", "counting missed games"],
                       f"{q} .rowbody": ["QB:", "quality", "0.84×", "Ours", "own model", "to play", "SAST", "Spread", "NFL"],
                       f"{q} > summary": ["*"],
                       f"{w} .rowbody": ["if active", "if he", "total 47.5", "underdog by", "opponent allows", "wind", "quality", "Ours", "SAST", "Ranked on his healthy role"],
                       f"{w} > summary": ["to play", "WR ·"]}})

    def played_board(self) -> dict:
        b = self.concise_board()
        P = {p["id"]: p for p in b["players"]}
        P[self.wr_row.split('"')[1]].update(locked=True, game_state="final", actual_pts=14.2, injury={}, flags=[],
                                            p_play=1.0, exp_pts=12.1)
        return b

    def test_teammates_out_not_named_after_kickoff(self):
        """After kickoff the row shows only what he scored (CLAUDE.md): no effect chips and no names
        (owner, 6 Dec 2026)."""
        b = self.played_board()
        w = self.wr_row
        self.render(b, "effects after kickoff",
                    {"noLeague": True, "notext": {f"{w} .rowbody": ["Teammates out", "Parker Washington", "Injuries around him",
                                                                    "Game script", "Matchup", "Weather"]}})

    def test_projection_under_the_score_when_opened(self):
        """Owner, 1 Jan 2027: "when I select a player, I want his projection to come up small under what he actually
        received". Opened, a played row shows "Proj 12.1" under the 14.2 it scored, and no "before kickoff" line; closed,
        only the score (the smoke test checks both states on every played row)."""
        b = self.played_board()
        w = self.wr_row
        self.render(b, "projection under the score",
                    {"noLeague": True, "exact": {f"{w} > summary .pts .pre": 1},
                     "text": {f"{w} > summary .pts .pre": ["Proj 12.1"], f"{w} > summary .pts b.done": ["14.2"]},
                     "notext": {f"{w} .rowbody": ["before kickoff", "Projected 12.1"]}})

    @on_purpose
    def test_projection_shown_on_a_closed_played_row_fails_the_smoke_test(self):
        """Broken on purpose: the projection left showing on a closed played row must fail the smoke test."""
        old = "details:not([open]) > summary .pts .pre { display: none; }"
        html = (ROOT / "index.html").read_text()
        self.assertEqual(html.count(old), 1)
        out = self.run_smoke(self.played_board(), "projection under the score (broken)", {"noLeague": True},
                             page=lambda h: h.replace(old, ""))
        self.assertNotEqual(out.returncode, 0)
        self.assertRegex(out.stderr + out.stdout, r"closed row shows his projection beside the score")

    def test_life_support_only_when_the_season_is_in_danger(self):
        """Owner, 26 Dec 2026: "Season on life support is not accurate for the bengals" (96% playoff odds, a form
        slump). The chip shows only under 10% playoff odds; a slump alone is the form chip's fact."""
        for odds, shown in ((0.96, False), (0.34, False), (0.05, True)):
            b = self.concise_board()
            q = self.qb_row
            qb = next(p for p in b["players"] if p["pos"] == "QB" and p.get("team_state"))
            qb["team_state"] = {"playoff_prob": odds, "eliminated": False, "clinched": False, "form": -15.0, "bother": True}
            want = {f"{q} .rowbody": ["season on life support"]}
            self.render(b, f"life support at {odds:.0%}",
                        {"text": want} if shown else {"notext": want, "text": {f"{q} .rowbody": ["form −15.0 pts/game"]}})

    @on_purpose
    def test_effect_chips_after_kickoff_fail_the_smoke_test(self):
        """Broken on purpose: chips on a played row must fail the smoke test's own check."""
        old = "const chips = (playedP(p) ? [] : (p.adjustments || []))"
        html = (ROOT / "index.html").read_text()
        self.assertEqual(html.count(old), 1)
        out = self.run_smoke(self.played_board(), "effects after kickoff (broken)", {"noLeague": True},
                             page=lambda h: h.replace(old, "const chips = ((p.adjustments || []))").replace(
                                 '${done ? "" : adjLine(p) + qbMatchup', '${false ? "" : adjLine(p) + qbMatchup'))
        self.assertNotEqual(out.returncode, 0)
        self.assertRegex(out.stderr + out.stdout, r"still shows effect chips")

    # Each rule broken on purpose in index.html, and the smoke test's words for it.
    CONCISE_BREAKS = {
        "no asterisk on a player in doubt": (("<b>${n1(shownPts(p))}</b>${AST}</span>`;", "<b>${n1(shownPts(p))}</b></span>`;"), r"is in doubt but his number has no asterisk"),
        "no chance line": ((': doubt ? `<div class="meta ${chance || inj.status ? "doubt" : "prac"}">${doubt}</div>` : "";', ': "";'), r"row, opened, lacks his chance line"),
        "no opponent beside the name": (('<span class="n">${esc(p.name)}</span>${oppTag(p)}</span>${ch ?', '<span class="n">${esc(p.name)}</span></span>${ch ?'), r"shows \"nothing\" beside his name, not \"@TEN\""),
        "a chip repeating the tiles": (('const m = named ? "" : adjMark(a);', "const m = a.detail;"), r"repeats the spread or total from the tiles"),
        # Owner, 6 Dec 2026: each adjustment's effect in its tone's colour, and the teammates out by name.
        "an effect without its colour": (('const ADJ_TONE = { good: "good", bad: "bad", meh: "warn" };', 'const ADJ_TONE = { good: "info", bad: "info", meh: "info" };'),
                                         r"chip isn't coloured"),
        "the teammates out not named": (("if (named) names += named;", ""), r"injuries line is \[\]"),
        "the QB rated on his own row": (('const q = p.pos === "QB" ? null : p.qb;', "const q = p.qb;"), r"own row rates his quarterback"),
        "NFL playoff odds": (("`Playoff odds ${Math.round(t.playoff_prob * 100)}%`", "`NFL playoff odds ${Math.round(t.playoff_prob * 100)}%`"), r"row says \"NFL playoff odds\""),
        "a tile for points if he plays": (('[[n1(p.recent_pts), "Avg pts L4"], line]', '[[n1(p.recent_pts), "Avg pts L4"], line, [n1(p.healthy_pts), "Pts if he plays"]]'), r"row says \"if he plays\""),
        "the game line in two tiles": (('[n1(p.exp_targets), "Exp targets"], line]', '[n1(p.exp_targets), "Exp targets"], line, line]'), r"shows the game line in 2 tiles, not 1"),
        "the spread back in the game tile": (('aria-label="${words}">Team ${isNum(i) ? n1(i) : "–"}</i>', 'aria-label="${words}">${isNum(p.spread) ? (p.spread > 0 ? "−" : "+") + Math.abs(p.spread) : "–"}</i>'),
                                             r"line tile lacks Team|line tile shows the spread"),
        "the implied points as a separate tile": (('[n1(p.exp_targets), "Exp targets"], line]', '[n1(p.exp_targets), "Exp targets"], line, [n1(p.implied), "Team implied"]]'),
                                                  r"separate \"Team implied\" tile"),
        "no total under the team's points": (('`<span class="nw">O/U ${isNum(t) ? t : "–"}</span>`', '"Game"'), r"line tile lacks O/U"),
        "the Ours line back": (("  return `${head}\n", '  return `<div class="meta">Ours <b>${n1(p.exp_pts)}</b> · own model</div>${head}\n'), r"row has an \"Ours\" line"),
        "the chance spelled out on the closed row": (('${AST}</span>`;', '${AST}<small>${Math.round(p.p_play * 100)}% to play</small></span>`;'),
                                                     r"closed row spells out his chance instead of the asterisk"),
    }

    @on_purpose
    def test_a_row_that_repeats_itself_fails_the_smoke_test(self):
        b = self.concise_board()
        html = (ROOT / "index.html").read_text()
        for what, ((old, new), words) in self.CONCISE_BREAKS.items():
            with self.subTest(what):
                self.assertEqual(html.count(old), 1, what)
                out = self.run_smoke(b, f"concise rows ({what})", {"noLeague": True}, page=lambda h: h.replace(old, new))
                self.assertNotEqual(out.returncode, 0, what)
                self.assertRegex(out.stderr + out.stdout, words)

    # The range bar's shading (owner, 2 Dec 2026), broken on purpose in index.html.
    SHADE_BREAKS = {
        "one flat colour": (("const a = k => Math.exp(", "const a = k => 1 + 0 * Math.exp("), r"is one flat colour, not shaded by likelihood"),
        "no shading at all": (("%${shadeMask(r)}\"></i>", "%\"></i>"), r"is one flat colour, not shaded by likelihood"),
        "strongest at the middle of the bar, not the median": (("const m = Math.max(0, Math.min(1, (r.p50 - r.p10) / w)) * 100;", "const m = 50;"),
                                                               r"is strongest at [\d.]+% of the track, the median tick is at"),
        "a bar that starts at 0, not the floor": (("<i style=\"left:${x(r.p10)}%;width:${Math.max(1, x(r.p90) - x(r.p10))}%${shadeMask(r)}\"></i>${isNum(r.p50)",
                                                    "<i style=\"left:0%;width:${Math.max(1, x(r.p90))}%${shadeMask(r)}\"></i>${isNum(r.p50)"),
                                                   r"starts at 0.0% of the track, its floor is at"),
        "a bar for a range with no width": (("isNum(r.p90) && r.p90 > 0 && r.p90 > r.p10;", "isNum(r.p90);"), r"is drawn for a range with no width"),
        "How this works without the shading's line": (("Darker = more likely", "Shaded"), r"How this works doesn't say what the bar's shading means"),
    }

    def shaded_board(self) -> dict:
        """Ranges with a short floor side and a long ceiling side, as the board's are."""
        b = build_board(fixtures.inputs())
        b["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        for p in b["players"]:
            if p.get("exp_pts") is not None and not p.get("bye"):
                e = p["exp_pts"]
                p["range"] = {"p10": round(e * 0.35, 1), "p50": round(e * 0.9, 1), "p90": round(e * 1.8, 1)}
        # A player at 0 (IR, ruled out): a range with no width, which draws no bar.
        started = {l["player_id"] for l in b["lineup"]}
        zero = next(p for p in b["players"] if p.get("range") and p["id"] not in started)
        zero["range"] = {"p10": 0.0, "p50": 0.0, "p90": 0.0, "mean": 0.0}
        return b

    def test_range_bars_are_shaded_by_likelihood(self):
        b = self.shaded_board()
        self.render(b, "range shading", {"noLeague": True, "count": {"#week .lrange .span i": 4, "#week .range .span i": 4}})

    @on_purpose
    def test_a_flat_or_misplaced_range_bar_fails_the_smoke_test(self):
        b = self.shaded_board()
        for what, ((old, new), words) in self.SHADE_BREAKS.items():
            with self.subTest(what):
                out = self.run_smoke(b, f"range shading ({what})", {"noLeague": True}, page=lambda h: h.replace(old, new))
                self.assertNotEqual(out.returncode, 0, what)
                self.assertRegex(out.stderr + out.stdout, words)

    def test_a_board_without_schedule_fields_still_draws(self):
        """A team whose last update failed keeps its last good board, so one from before the schedule view can be
        served with this page: no tags, the opponent as plain text, and nothing else missing."""
        b = self.sched_board()

        def strip(o):
            if isinstance(o, list):
                for x in o:
                    strip(x)
            elif isinstance(o, dict):
                for k in ("sched", "sched_sum", "ros_sched"):
                    o.pop(k, None)
                for x in o.values():
                    strip(x)
        strip(b)
        for r in b["coming"]["playoffs"]:
            r["opps"] = [{"week": o["week"], "opp": o.get("opp")} for o in r["opps"]]
        self.render(b, "no schedule fields", {"noLeague": True, "text": {"table.po": ["@DAL"]}, "notext": {"#about": ["Opponent tags"], "#fw-body": ["22nd"]}})

    def test_qb_changes_rows_line_up_with_the_header(self):
        """QB changes: a row starts where the card's header does. With the old full-bleed list put
        back on purpose (rows 16px to the left), the smoke test fails."""
        b = build_board(fixtures.inputs())
        now = datetime.now(timezone.utc)
        b["generated_at"] = now.strftime("%Y-%m-%dT%H:%M:%SZ")
        b["qb_changes"] = [{"team": "AAA", "old": "Sam Star", "new": "Ben Backup Jr.", "change": True, "kind": "change",
                            "note": "Star Out; 0 starts in last 6", "mine": [{"name": "My Receiver"}],
                            "kickoff_utc": (now + timedelta(hours=30)).strftime("%Y-%m-%dT%H:%M:%SZ")}]
        self.render(b, "qb rows", {"noLeague": True, "count": {"#week #qb-changes .item": 1}})
        out = self.run_smoke(b, "qb rows (full bleed)", {"noLeague": True}, page=lambda h: h.replace('<div class="qc-rows">', '<div class="list">'))
        self.assertNotEqual(out.returncode, 0)
        self.assertIn("QB-changes rows start", out.stderr + out.stdout)

    def test_caller_changes_alert_and_notes(self):
        """New play caller (owner, 14 Dec 2026): one team touches the board (AAA: my players) and one does not
        (ZZZ, no player of mine, no free agent): the first shows as a line, the second folds under "1 other
        team". The note sits on the player's row (chip, sentence opened) and on Players to gamble on. A team
        whose game has kicked off drops out and its rows lose the note. Deliberate breaks fail: no alert, an
        unrelated team unfolded, no note."""
        b = build_board(fixtures.inputs())
        now = datetime.now(timezone.utc)
        iso = lambda d: d.strftime("%Y-%m-%dT%H:%M:%SZ")  # noqa: E731
        b["generated_at"] = iso(now)
        for p in b["players"]:
            p["kickoff_utc"] = iso(now + timedelta(hours=30))
            p.pop("game_state", None)
        b["clock"] = {**b["clock"], "built": iso(now), "kickoffs": {t: iso(now + timedelta(hours=30)) for t in b["clock"]["kickoffs"]}}
        note = "New play caller (Shane Day, 1 game): roles can shift."
        hist = "After 26 changes since 2020, scoring and target shares didn't move on average."
        row = lambda team, mine, fa: {  # noqa: E731
            "team": team, "role": "play caller", "old": "Mike McDaniel", "new": "Shane Day", "games": 1, "first_week": 14,
            "coming_week": 15, "changes": [], "mine": mine, "free_agents": fa, "teammate_out": [],
            "teammate_out_text": ["Tre Harris (16% of targets before) missed Week 14"], "fetched_at": iso(now - timedelta(hours=3)),
            "source_updated_at": None, "history": hist, "note": note,
            "text": f"{team}: new play caller, Mike McDaniel -> Shane Day (1 game under the new one)",
            "shares": [{"name": "Quentin Johnston", "pos": "WR", "before": 0.124, "before_last4": 0.1, "after": 0.32, "games_after": 1},
                       {"name": "Ladd McConkey", "pos": "WR", "before": 0.146, "before_last4": 0.1, "after": 0.28, "games_after": 1}]}
        mine_ids = [p for p in b["players"] if p["team"] == "AAA" and p["pos"] == "WR"]
        two = {**row("ZZZ", [], []), "role": "play caller and head coach",
               "changes": [{"role": "play caller", "old": "Mike McDaniel", "new": "Shane Day", "games": 1, "first_week": 14},
                           {"role": "head coach", "old": "Brian Daboll", "new": "Mike Kafka", "games": 1, "first_week": 14}]}
        b["caller_changes"] = [row("AAA", [{"player_id": mine_ids[0]["id"], "name": mine_ids[0]["name"], "pos": "WR"}], []), two]
        for p in b["players"]:
            if p["team"] == "AAA" and p["pos"] in ("QB", "RB", "WR", "TE"):
                p["caller_note"] = note
        b["waivers"]["spikes"] = [{"player_id": "31", "name": "Jack Bech", "pos": "WR", "team": "AAA", "why": "Snap share up.",
                                   "codes": ["snap_jump"], "rate": 0.4, "reasons": ["Snap share 72% last game"], "ros": 8.0,
                                   "this_week": 7.0, "caller_note": note, "kickoff_utc": iso(now + timedelta(hours=30)),
                                   "availability": {"status": "free_agent"}}]
        exp = {"noLeague": True,
               "exact": {"#week #caller-changes > .cc-rows > .cc-item": 1, "#week #caller-changes .cc-rest > .cc-item": 1},
               "text": {"#week #caller-changes": ["AAA: new play caller, Mike McDaniel → Shane Day", "1 game under him",
                                                  "Quentin Johnston", "12%", "32%", "Tre Harris (16% of targets before) missed Week 14",
                                                  "Your players:", "Play-caller list as of",
                                                  "our numbers don't change", "1 other team",
                                                  "head coach Brian Daboll → Mike Kafka"],
                        "#week #compare": ["New play caller", "roles can shift"], "#spikes": ["New play caller", "roles can shift"],
                        "#about": ["New play caller research: After 26 changes since 2020"]},
               "notext": {"#week #caller-changes": ["Sleeper"], "#week": ["After 26 changes since 2020", "Our number still counts"],
                          "#spikes": ["After 26 changes since 2020", "Our number still counts"]}}
        self.render(b, "caller alert", exp)
        # Round 3 breaks (24 Dec 2026): the research line back in the card, or the old second sentence on the note, fails.
        out = self.run_smoke(b, "caller history in view", exp, page=lambda h: h.replace(
            '<div class="cc-body">${tbl}${out}${who}${fa}', '<div class="cc-body">${tbl}${out}${who}${fa}<div class="meta">${esc(c.history || "")}</div>'))
        self.assertNotEqual(out.returncode, 0)
        self.assertIn("a method sentence is here", out.stderr + out.stdout)
        two = json.loads(json.dumps(b))
        old_note = note + " Our number still counts the earlier games."
        for p in two["players"]:
            if p.get("caller_note"):
                p["caller_note"] = old_note
        two["waivers"]["spikes"][0]["caller_note"] = old_note
        out = self.run_smoke(two, "caller note two sentences", exp)
        self.assertNotEqual(out.returncode, 0)
        self.assertIn("keeps its second sentence", out.stderr + out.stdout)
        # Kicked off: the team's alert and its rows' notes go (the lineup rows drop to "played").
        kicked = json.loads(json.dumps(b))
        for p in kicked["players"]:
            if p["team"] == "AAA":
                p["kickoff_utc"] = iso(now - timedelta(hours=1))
                p["game_state"] = "live"
        kicked["suggestions"] = {"week": []}
        kicked["late_swap"] = []
        # A free-agent-only team (CCC, no board player on its row's lineup flags) whose game kicked off before the
        # build: the clock alone drops it, and the gamble row's note goes with it.
        kicked["caller_changes"].append(row("CCC", [], [{"player_id": "31", "name": "Jack Bech", "pos": "WR"}]))
        kicked["clock"]["kickoffs"]["CCC"] = iso(now - timedelta(hours=1))
        for p in kicked["players"]:
            if p["team"] == "CCC":
                p["kickoff_utc"] = iso(now + timedelta(hours=30))   # a stale row time: the team's clock still rules
                p.pop("caller_note", None)
        kicked["waivers"]["spikes"][0]["kickoff_utc"] = iso(now - timedelta(hours=1))
        kexp = {"noLeague": True, "exact": {"#week #caller-changes > .cc-rows > .cc-item": 0},
                "notext": {"#week #compare": ["roles can shift"], "#spikes": ["roles can shift", "New play caller"]}}
        self.render(kicked, "caller kicked off", kexp)
        # Breaks: the clock ignored for an unflagged team (the old rule), the gamble note kept after kickoff.
        out = self.run_smoke(kicked, "caller clock ignored", kexp, page=lambda h: h.replace(
            "|| ccKicked(c.kickoff_utc, c.team) ", ""))
        self.assertNotEqual(out.returncode, 0)
        out = self.run_smoke(kicked, "caller gamble note kept", kexp, page=lambda h: h.replace(
            "${spikeCaller(x) ? chip(", "${x.caller_note ? chip("))
        self.assertNotEqual(out.returncode, 0)
        # Deliberate breaks.
        gone = json.loads(json.dumps(b))
        gone["caller_changes"] = []
        out = self.run_smoke(gone, "caller missing", exp)
        self.assertNotEqual(out.returncode, 0)
        out = self.run_smoke(b, "caller unfolded", exp, page=lambda h: h.replace("const ccShow = ccAll.filter(ccTouch)", "const ccShow = ccAll"))
        self.assertNotEqual(out.returncode, 0)
        self.assertIn("doesn't touch the board", out.stderr + out.stdout)
        nonote = json.loads(json.dumps(b))
        for p in nonote["players"]:
            p.pop("caller_note", None)
        out = self.run_smoke(nonote, "caller note missing", exp)
        self.assertNotEqual(out.returncode, 0)

    def test_late_swap_words_are_capped_on_the_page(self):
        """No Auto-subs / Late swap item on the page is over two sentences and 140 characters. The
        board's own text passes; an article in its place fails the smoke test."""
        inp = fixtures.inputs()
        inp.sleeper_players["6"].update(injury_status="Questionable", injury_body_part="Hamstring")
        b = build_board(inp)
        b["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.assertTrue(b["late_swap"])
        for s in b["late_swap"]:
            self.assertLessEqual(len(s["text"]), 140, s["text"])
        self.render(b, "late swap words", {"count": {"#late-swap .item .say": len(b["late_swap"])},
                                           "text": {"#late-swap": [b["late_swap"][0]["text"]]},
                                           "notext": {"#late-swap": ["after the first lock", " · sub "]}})
        article = ("Set Hotel (8.0) as Foxtrot's auto-sub. If Foxtrot is inactive, Sleeper puts Hotel in for you. Set it in the "
                   "Sleeper mobile app before Sun 06 Dec 20:00 SAST. Hotel plays first, so the pair locks at his kickoff.")
        for bad, said in ((article, "explains how Sleeper works"), ("One. Two. Three.", "over the cap (16 characters, 3 sentences)"),
                          (" ".join(["word"] * 30) + ".", "over the cap (150 characters, 1 sentences)")):
            b["late_swap"][0]["text"] = bad
            out = self.run_smoke(b, "late swap words (broken)")
            self.assertNotEqual(out.returncode, 0, bad)
            self.assertIn("an Auto-subs / Late swap item", out.stderr + out.stdout)
            self.assertIn(said, out.stderr + out.stdout)

    @on_purpose
    def test_suggestion_words_are_capped_on_the_page(self):
        """No suggestion's line or why on the loaded board is over 140 characters: the build caps them
        (model.say_cap), and the smoke test fails on a board where one isn't."""
        b = build_board(fixtures.inputs())
        b["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        said = [x for items in b["suggestions"].values() for x in items]
        said += [x for w in (b.get("future") or {}).get("weeks") or [] for x in w.get("suggestions") or []]
        self.assertTrue(said)
        for x in said:
            for k in ("text", "why"):
                self.assertLessEqual(len(x[k]), 140, x[k])
        tab = next(t for t, items in b["suggestions"].items() if items)
        b["suggestions"][tab][0]["why"] = " ".join(["word"] * 30) + "."
        b["suggestions"][tab][0]["text"] = " ".join(["line"] * 29)
        out = self.run_smoke(b, "suggestion words (broken)")
        self.assertNotEqual(out.returncode, 0)
        self.assertIn(f"board/{tab}: a suggestion's why is over the cap (150 characters)", out.stderr + out.stdout)
        self.assertIn(f"board/{tab}: a suggestion's text is over the cap (144 characters)", out.stderr + out.stdout)

    def test_qb_changes_board(self):
        """QB changes, effects only (owner, 24 Dec 2026: "QB changes block: remove all the explanations. Just list
        what the projected affect is. I.e. better for defense, worse for wode receiver, etc. based on players
        owned"): a change reads "TEAM: New for Old", then one "Better for / Worse for" line per owned player and
        one for my DEF facing the team; a check (the same starter, Sleeper lists another QB first) reads "TEAM:
        expect New" only; no reasons; never the same man on both sides (owner, 1 Dec 2026). The sign and colour are
        the player's own "QB change" chip's (Alpha: +2%, orange) over the row's effect word (AAA's new QB is
        worse: Bravo, with no chip, reads "Worse"; EEE's is better: worse for my DEF facing him). The rows are
        qb_changes.rows' own, plus the rows an older board still holds. Only teams that touch the roster are
        there (owner, 3 Dec 2026); with no such team there is no QB-changes section at all."""
        import qb_changes as QC
        b = build_board(fixtures.inputs())
        now = datetime.now(timezone.utc)
        b["generated_at"] = now.strftime("%Y-%m-%dT%H:%M:%SZ")
        ko = (now + timedelta(hours=30)).strftime("%Y-%m-%dT%H:%M:%SZ")
        qbc = {"AAA": {"starter": "Ben Backup Jr.", "prev_starter": "Sam Star", "source": "injury report", "starts_last6": 0,
                       "skipped": [{"name": "Sam Star", "status": "Out"}], "quality_delta": -0.2},
               "BBB": {"starter": "Bee Qb", "prev_starter": "Bee Qb", "source": "injury report", "starts_last6": 2,
                       "skipped": [{"name": "Hurt Starter", "status": "IR"}]},
               "CCC": {"starter": "Cee Qb", "prev_starter": "Cee Qb", "source": "depth chart", "starts_last6": 6, "skipped": [],
                       "quality_delta": -0.4},
               "DDD": {"starter": "Dee Qb", "prev_starter": "Dee Qb", "source": "injury report", "starts_last6": 1,
                       "skipped": [{"name": "Dee Starter", "status": "Out"}]},
               # The chart's QB1 is back and last game's starter is listed Out (review, 2 Dec 2026); two Allens.
               "EEE": {"starter": "Eli Allen", "prev_starter": "Kyle Allen", "source": "depth chart", "starts_last6": 4,
                       "skipped": [], "listed": [{"name": "Kyle Allen", "status": "Out"}], "quality_delta": 0.15}}
        P = {p["id"]: p for p in b["players"]}
        # Signal Kilo (QB) on AAA: an owned QB takes no receiver's sign, so without his own chip he has no line (round 3,
        # 24 Dec 2026: a name without Better/Worse is noise).
        roster = [{"id": i, "name": P[i]["name"], "pos": P[i]["pos"], "team": t} for i, t in (("1", "AAA"), ("2", "AAA"), ("11", "AAA"), ("7", "CCC"))]
        roster.append({"id": "AAA", "name": "AAA Defense", "pos": "DEF", "team": "FFF"})
        P["1"]["adjustments"] = [{"label": "QB change", "pct": 2, "tone": "meh", "detail": "new QB"}]
        rows = QC.rows(qbc, roster, opponents={"FFF": "EEE", "EEE": "FFF"},
                       sleeper_qb1={"AAA": "Sam Star", "BBB": "Hurt Starter", "CCC": "Rookie Arm", "DDD": "Dee Starter"},
                       kickoffs={t: ko for t in qbc}, now_iso=b["generated_at"])
        self.assertEqual([(r["team"], r["kind"], r["effect"]) for r in rows],
                         [("AAA", "first start", "worse"), ("EEE", "back as starter", "better"), ("CCC", "check news", None)])
        old = [{"team": "LAC", "old": "DJ Uiagalelei", "new": "DJ Uiagalelei", "kind": "check news", "sleeper_qb1": "Justin Herbert",
                "played": False, "kickoff_utc": ko, "mine": [{"name": "Old Row"}],
                "text": "LAC: Sleeper's depth chart has Justin Herbert first, we expect DJ Uiagalelei"},
               {"team": "SF", "old": "Mac Jones", "new": "Mac Jones", "kind": "first start", "sleeper_qb1": "Mac Jones",
                "played": False, "kickoff_utc": ko, "mine": [{"name": "Old Row"}]}]
        # Nobody of mine on those teams and no defence against them: the board has no rows, the page no section.
        self.assertEqual(QC.rows(qbc, [{"id": "9", "name": "Elsewhere", "pos": "WR", "team": "ZZZ"}], opponents={"FFF": "EEE"},
                                 kickoffs={t: ko for t in qbc}, now_iso=b["generated_at"]), [])
        b["qb_changes"] = []
        self.render(b, "no qb changes", {"notext": {"#week": ["QB changes", "Your defence:"]}})
        # A change whose owned players all lack a sign (no chip, no effect word): its head alone, no effect line.
        head_only = {"team": "GGG", "old": "Gil Oldham", "new": "Gus Newman", "kind": "first start", "change": True, "effect": None,
                     "played": False, "kickoff_utc": ko, "mine": [{"player_id": "7", "name": P["7"]["name"], "pos": P["7"]["pos"]}]}
        b["qb_changes"] = rows + old + [head_only]
        self.render(b, "qb changes", {
            "count": {"#week #qb-changes .item": 5, "#week #qb-changes .qc-eff": 3, "#week #qb-changes .qc-eff .chip.warn": 1,
                      "#week #qb-changes .qc-eff .chip.bad": 2, "#week #qb-changes .qc-eff .chip.good": 0},
            "text": {"#week #qb-changes": ["AAA: Backup for Star", "Better for Alpha (WR)", "Worse for Bravo (WR)",
                                           "EEE: Eli Allen for Kyle Allen", "Worse for your DEF (FFF)",
                                           "CCC: expect Qb", "LAC: expect Uiagalelei", "GGG: Newman for Oldham", "5 teams"]},
            "notext": {"#week #qb-changes": ["→", "Out", "starts in last", "depth chart", "Sleeper lists", "Your players",
                                             "Your defence", "faces", "Golf", "Mac Jones", "SF", "BBB", "DDD", "On waivers",
                                             "for Kilo", "Kilo", P["7"]["name"].split()[-1]]}})
        self.qb_changes_board = b

    def test_qb_changes_deliberate_breaks(self):
        """Putting a reason line back, or the old "Your players" line, fails the smoke test; so does a better/worse
        line that disagrees with the player's own QB change chip."""
        self.test_qb_changes_board()
        b = self.qb_changes_board
        why = self.run_smoke(b, "qb reason back", page=lambda h: h.replace(
            '<div class="qc-head">${qbHead(c)}</div>', '<div class="qc-head">${qbHead(c)}</div>${c.note ? `<div class="meta">${esc(c.note)}</div>` : ""}'))
        self.assertNotEqual(why.returncode, 0)
        self.assertIn("the QB-changes card explains itself", why.stderr + why.stdout)
        yours = self.run_smoke(b, "qb your players back", page=lambda h: h.replace(
            '${qbEffLines(c)}</div>`).join("")}', '${qbEffLines(c)}<div class="meta">Your players: ${(c.mine || []).map(m => esc(m.name)).join(", ")}</div></div>`).join("")}'))
        self.assertNotEqual(yours.returncode, 0)
        self.assertIn("Your players", yours.stderr + yours.stdout)
        # A bare name (the round 2 line for a player with no sign) fails: every effect line has its Better/Worse.
        bare = self.run_smoke(b, "qb bare name", page=lambda h: h.replace(
            'return w ? `<div class="qc-eff"><span class="chip ${cls}">${w} for ${esc(label)}</span></div>` : "";',
            'return `<div class="qc-eff">${w ? `<span class="chip ${cls}">${w} for ${esc(label)}</span>` : esc(label)}</div>`;'))
        self.assertNotEqual(bare.returncode, 0)
        self.assertIn("a QB effect line reads", bare.stderr + bare.stdout)
        chip = self.run_smoke(b, "qb chip ignored", page=lambda h: h.replace("if (a) return Number(a.pct) > 0", "if (false) return Number(a.pct) > 0"))
        self.assertNotEqual(chip.returncode, 0)
        self.assertIn("his QB change chip", chip.stderr + chip.stdout)

    def test_auto_sub_slot_board(self):
        """The lineup rows judge close calls and the Starters total on a covered starter's slot worth
        (players[].slot_value, scripts/model.slot_value), as the lineup and the suggestions do: Foxtrot is
        the weakest WR by his bare 9.0 but his slot is worth 13.7, so India's close call is with Bravo
        (10.8), and his sub (Hotel Jr.) counts net of the cover he'd take away: all of it when nobody
        else could be Foxtrot's sub, none of it when the starter he'd replace could (slot_value.subs_ok,
        scripts/suggestions.cover_lost)."""
        inp = fixtures.inputs()
        inp.league["settings"] = {**inp.league["settings"], "max_subs": 2}
        inp.sleeper_players["6"].update(injury_status="Questionable", injury_body_part="Hamstring")
        b = build_board(inp)
        b["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        P = {p["id"]: p for p in b["players"]}
        self.assertEqual(P["6"]["slot_value"]["sub_id"], "8")
        P["6"].update(exp_pts=9.0, healthy_pts=11.2)
        P["6"]["slot_value"]["pts"] = 13.7
        # 13.7, not a round number: the row must not show the slot worth, and a round 13.0 can collide with
        # another figure on his row (his rest-of-season number read 13.0 once the WR carry-over went on).
        P["9"]["exp_pts"] = 9.8                  # close to the weakest slot, Bravo's 10.8 (not Foxtrot's 13.7)
        P["8"]["exp_pts"] = 10.0                 # Foxtrot's sub: 10.0, but 6.0 net of the 4.0 cover he gives
        self.assertIn("2", P["6"]["slot_value"]["subs_ok"])     # the board says Bravo could be his sub too
        P["6"]["slot_value"]["subs_ok"] = []     # nobody else could cover Foxtrot: the whole cover goes
        total = sum(P[l["player_id"]]["exp_pts"] or 0 for l in b["lineup"] if l["player_id"] != "6") + 13.7
        # He is in doubt: his row leads with his healthy 11.2* and his sub named (the 13.7 the total counts is
        # not shown: owner, 5 Dec 2026, "Remove the numbers of the auto sub"); the sub's bench row says who he covers (smoke.mjs adds up every
        # board's expected points against its total, which carries the mark).
        self.render(b, "auto-sub slot", {"text": {"#grp-start": [f"{total:.1f} pts*"],
                                                  '#compare details.row[data-pid="6"] > summary': ["11.2*", "Auto-sub: R. Hotel"],
                                                  '#compare details.row[data-pid="8"] > summary': ["10.0", "Auto-sub for Q. Foxtrot"],
                                                  "#compare .close-call": ["India", "Bravo"]},
                                         # No auto-sub numbers on the row (owner, 5 Dec 2026): the 13.7 is counted, never shown.
                                         "count": {"#compare .slotline": 0},
                                         "notext": {"#compare .close-call": ["Foxtrot", "Hotel"], "#compare .chip": ["Jr."],
                                                    '#compare details.row[data-pid="6"]': ["13.7", "with Hotel"]}})
        # Bravo (10.8) could be Foxtrot's sub once he is benched: starting Hotel (10.0) for him costs
        # Foxtrot's slot nothing, so Hotel is a close call with Bravo on the plain numbers (-0.8).
        P["6"]["slot_value"]["subs_ok"] = ["2"]
        self.render(b, "auto-sub cover passes on", {"text": {"#compare .close-call": ["Hotel", "Bravo", "-0.8 vs"]},
                                                    "notext": {"#compare .close-call .n": ["Foxtrot"]}})
        # His own sub is one piece of advice with him (the Auto-subs card), never his close call.
        P["6"]["slot_value"]["pts"], P["9"]["exp_pts"] = 9.5, 5.0
        self.render(b, "auto-sub own sub", {"notext": {"#compare .close-call": ["Foxtrot", "Hotel"]}})

    def slot_board(self, starter_slot: str, sub_pos: str | None = None, keep_bench: bool = True):
        """A board whose starter in `starter_slot` is in doubt with an auto-sub behind him: the numbers are
        written onto the built board (the page reads only players[].slot_value), so any position can be
        the covered slot. Returns (board, starter, sub)."""
        b = build_board(fixtures.inputs())
        b["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        P = {p["id"]: p for p in b["players"]}
        started = {l["player_id"] for l in b["lineup"]}
        q = P[next(l["player_id"] for l in b["lineup"] if l["slot"] == starter_slot)]
        sub = next(p for p in b["players"] if p["id"] not in started and p["slot"] != "IR")
        if sub_pos:
            sub["pos"] = sub_pos
        if not keep_bench:      # a thin bench: the sub is the only player on it
            b["players"] = [p for p in b["players"] if p["id"] in started or p["id"] == sub["id"]]
        q.update(exp_pts=5.1, healthy_pts=12.7, p_play=0.4, injury={"status": "Questionable", "body_part": "Knee", "practice": None})
        sub["exp_pts"] = 8.0
        q["slot_value"] = {"pts": 9.9, "mean": 10.3, "p_play": 0.4, "sub_id": sub["id"], "sub_name": sub["name"], "subs_ok": []}
        b["late_swap"] = [{"kind": "auto_sub", "player_id": q["id"], "name": q["name"], "kickoff_utc": q.get("kickoff_utc"),
                           "slot": starter_slot, "auto_subs_used": 1, "auto_subs_allowed": 2, "in_suggested_lineup": True,
                           "sub": {"player_id": sub["id"], "name": sub["name"], "kickoff_utc": sub.get("kickoff_utc")},
                           "text": f"Auto-sub {sub['name'].split()[1]} for {q['name'].split()[1]} by Sun 20:00."}]   # no numbers (5 Dec 2026)
        b["suggestions"] = {}
        return b, q, sub

    def test_rows_add_to_the_starters_total(self):
        """One number per row that adds to the total (owner's board, 2 Dec 2026: "Starters 105.6 pts" over
        nine rows adding to 103.3; the 2.3 was Smith's slot with his auto-sub, counted and never shown).
        A starter in doubt with an auto-sub leads with his healthy number and the asterisk (owner, 3 Dec),
        what his slot counts small under it ("slot 9.9") and his sub named; the total counts the slot and
        carries the mark; the sub's bench row says who he covers. Any slot: a QB, a TE with the only bench player
        behind him. smoke.mjs adds the shown rows against the shown total on every board."""
        for slot, sub_pos, keep in (("QB", "QB", True), ("TE", "TE", False), ("FLEX", None, True)):
            with self.subTest(slot=slot):
                b, q, sub = self.slot_board(slot, sub_pos, keep)
                P = {p["id"]: p for p in b["players"]}
                total = sum(P[l["player_id"]]["exp_pts"] or 0 for l in b["lineup"] if l["player_id"] != q["id"]) + 9.9
                row, srow = f'#compare details.row[data-pid="{q["id"]}"]', f'#compare details.row[data-pid="{sub["id"]}"]'
                self.render(b, f"rows add up ({slot})", {
                    "text": {"#grp-start": [f"{total:.1f} pts*"], f"{row} > summary": ["12.7*", "Auto-sub: "], f"{row} .doubt": ["40% to play"],
                             f"{srow} > summary": ["8.0", "Auto-sub for "]},
                    "count": {"#compare #grp-bench": 1},
                    "notext": {"#compare .chip": ["Jr."], f"{row} > summary": ["9.9"], "#compare": ["spot is worth"]}})
        # His sub has kicked off since the build (a board can't choose a played sub: owner, 26 Dec 2026,
        # "Already played players aren't allowed to be selected as auto subs"): the card is gone, the sub's row is his score.
        now = datetime.now(timezone.utc)
        iso = lambda t: t.strftime("%Y-%m-%dT%H:%M:%SZ")  # noqa: E731
        b, q, sub = self.slot_board("TE", "TE")
        sub.update(locked=True, game_state="final", actual_pts=6.4)
        self.render(b, "rows add up (sub played)", {
            "text": {f'#compare details.row[data-pid="{sub["id"]}"] > summary': ["6.4", "Final"]},
            "notext": {f'#compare details.row[data-pid="{sub["id"]}"] > summary': ["Auto-sub for"],
                       "#late-swap": [f"Auto-sub {sub['name'].split()[1]}"]}})
        # He has kicked off since the build with no score yet: a dash, and the total counts him 0 (week timing D2: never the projection).
        b, q, sub = self.slot_board("TE", "TE")
        b["generated_at"] = iso(now - timedelta(hours=2))
        q["kickoff_utc"] = iso(now - timedelta(hours=1))
        b["late_swap"][0]["kickoff_utc"] = q["kickoff_utc"]
        P = {p["id"]: p for p in b["players"]}
        total = sum(P[l["player_id"]]["exp_pts"] or 0 for l in b["lineup"] if l["player_id"] != q["id"])
        self.render(b, "rows add up (starter kicked off)", {
            "text": {"#grp-start": [f"{total:.1f} pts"], f'#compare details.row[data-pid="{q["id"]}"] > summary': ["–"]},
            "count": {"#compare .slotline": 0},
            "notext": {"#compare": ["alone", "Auto-sub"]}})
        # A game under way: the row is what he has scored so far, and that is what the total counts.
        b = build_board(fixtures.inputs())
        b["generated_at"] = iso(now)
        P = {p["id"]: p for p in b["players"]}
        live = P[next(l["player_id"] for l in b["lineup"] if l["slot"] == "RB")]
        live.update(locked=True, game_state="live", actual_pts=4.26, kickoff_utc=iso(now - timedelta(hours=1)))   # under way by the clock too
        total = sum(P[l["player_id"]]["exp_pts"] or 0 for l in b["lineup"] if l["player_id"] != live["id"]) + 4.3
        self.render(b, "rows add up (live game)", {
            "text": {"#grp-start": [f"{total:.1f} pts"], f'#compare details.row[data-pid="{live["id"]}"] > summary': ["4.3", "Live"]}})

    # ---- A player in doubt shows his healthy number (owner's decision, 3 Dec 2026) ----
    def doubt_board(self):
        """A WR starter and a bench player in doubt, no auto-subs: value x chance on the board (exp_pts),
        the healthy number beside it, and both ranges (the whole week's, and range.plays if he plays).
        Returns (board, starter, bench player, a healthy starter)."""
        b = build_board(fixtures.inputs())
        b["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        P = {p["id"]: p for p in b["players"]}
        started = {l["player_id"] for l in b["lineup"]}
        q = P[next(l["player_id"] for l in b["lineup"] if l["slot"] == "TE")]
        ok = P[next(l["player_id"] for l in b["lineup"] if l["slot"] == "RB")]
        bn = next(p for p in b["players"] if p["id"] not in started and p["slot"] != "IR" and p.get("exp_pts"))
        for p in b["players"]:
            p["injury"] = {}                         # nobody else is listed: these two are the only doubts
        for p, exp, h, c, st in ((q, 3.7, 7.4, 0.4959, "Out"), (bn, 2.9, 5.8, 0.5, "Questionable")):
            p.pop("slot_value", None)
            p.update(exp_pts=exp, healthy_pts=h, p_play=c, p_basis="hurt", injury={"status": st, "body_part": "Concussion", "practice": None},
                     range={"p10": 0.0, "p25": 0.0, "p50": 0.0, "p75": round(h, 1), "p90": round(h * 1.8, 1), "p_zero": round(1 - c, 3),
                            "plays": {"p10": round(h * 0.2, 1), "p25": round(h * 0.5, 1), "p50": h, "p75": round(h * 1.7, 1), "p90": round(h * 2.5, 1)}})
        ok.pop("slot_value", None)
        ok.update(exp_pts=12.3, healthy_pts=12.3, p_play=1.0, injury={},
                  range={"p10": 4.0, "p25": 8.0, "p50": 11.6, "p75": 16.0, "p90": 22.0, "p_zero": 0.0,
                         "plays": {"p10": 4.0, "p25": 8.0, "p50": 11.6, "p75": 16.0, "p90": 22.0}})
        b["late_swap"], b["suggestions"] = [], {}
        return b, q, bn, ok

    def test_with_without_line_only_in_the_opened_row(self):
        """Owner, 3 Dec 2026 (Rodriguez, Tuten Questionable): a player whose key teammate is in doubt gets one line
        in his opened row, "If Tuten sits 14.2 · plays 9.1 (Tuten 60% to play)", from players[].with_without;
        nothing on the closed row, the row's number as the board gives it (the mix of the two, with_without.mix;
        no "shown as if he sits" since 7 Dec 2026), and no line for a player without the field.
        smoke.mjs checks every board's lines against the field."""
        b, q, bn, ok = self.doubt_board()
        P = {p["id"]: p for p in b["players"]}
        P[ok["id"]]["with_without"] = [{"teammate_id": "x", "teammate": "Tuten", "chance": 0.6,
                                        "if_sits": 14.2, "if_plays": 9.1}]
        P[bn["id"]]["with_without"] = [{"teammate_id": "y", "teammate": "Smith", "chance": 0.5,
                                        "if_sits": 8.0, "if_plays": 6.5}]
        row = lambda p: f'#compare details.row[data-pid="{p["id"]}"]'  # noqa: E731
        self.render(b, "with/without", {"noLeague": True,
            "text": {f"{row(ok)} .ww": ["If Tuten sits 14.2 · plays 9.1 (Tuten 60% to play)"],
                     f"{row(ok)} > summary": [f'{P[ok["id"]]["exp_pts"]:.1f}'],
                     f"{row(bn)} .ww": ["If Smith sits 8.0 · plays 6.5 (Smith 50% to play)"]},
            "count": {f"{row(ok)} > summary .ww": 0, f"{row(q)} .ww": 0, "#compare .ww": 2},
            "notext": {"#compare": ["shown as if he sits"]}})

    def test_a_player_in_doubt_shows_his_healthy_number(self):
        """Owner, 3 Dec 2026 ("Show healthy number with asterisk"): Strange at 50% to play showed "3.7*", a
        score he will almost never post, over a bar reading "Median 0.0". His row now shows 7.4*, his bar
        is his range if he plays (range.plays, median 7.4), and his chance stays in the opened row's one
        line. The Starters total still adds expected points (3.7 for him) and says so with one mark. A
        healthy player is unchanged; a board without healthy_pts or range.plays keeps the old row and bar."""
        b, q, bn, ok = self.doubt_board()
        P = {p["id"]: p for p in b["players"]}
        total = sum(P[l["player_id"]]["exp_pts"] or 0 for l in b["lineup"])
        row = lambda p: f'#compare details.row[data-pid="{p["id"]}"]'  # noqa: E731
        self.render(b, "healthy number in doubt", {"noLeague": True,
            "text": {"#grp-start": [f"{total:.1f} pts*", "counts each player in doubt at his chance to play"],
                     f"{row(q)} > summary": ["7.4*"], f"{row(q)} .doubt": ["50% to play", "Listed Out (concussion)"],
                     f"{row(q)} .range": ["Floor 1.5", "Median 7.4", "Ceiling 18.5"],
                     f"{row(bn)} > summary": ["5.8*"], f"{row(bn)} .range": ["Median 5.8"],
                     f"{row(ok)} > summary": ["12.3"], f"{row(ok)} .range": ["Floor 4.0", "Median 11.6", "Ceiling 22.0"]},
            "count": {f"{row(q)} > summary .pts small": 0, f"{row(ok)} > summary .ast": 0},
            "notext": {f"{row(q)} > summary": ["3.7", "% to play", "slot"], f"{row(q)} .range": ["Median 0.0"],
                       f"{row(ok)} > summary": ["*"]}})
        # Nobody in doubt: no mark on the total.
        for p in (q, bn):
            p.update(exp_pts=p["healthy_pts"], p_play=1.0, injury={})
            p.pop("p_basis")
        total = sum(P[l["player_id"]]["exp_pts"] or 0 for l in b["lineup"])
        self.render(b, "healthy number, nobody in doubt", {"noLeague": True, "text": {"#grp-start": [f"{total:.1f} pts"]},
                                                           "count": {"#compare .ast": 0}, "notext": {"#grp-start": ["*"]}})
        # An older board (no healthy_pts, no range.plays): today's row and bar, still with the asterisk.
        b, q, bn, ok = self.doubt_board()
        for p in (q, bn):
            del p["healthy_pts"], p["range"]["plays"]
        self.render(b, "healthy number (old board)", {"noLeague": True,
            "text": {f"{row(q)} > summary": ["3.7*"], f"{row(q)} .range": ["Median 0.0"]}})

    # Each rule broken on purpose in index.html, and the smoke test's words for it.
    HEALTHY_BREAKS = {
        "value x chance on the row": (("const shownPts = p => (inDoubt(p) && isNum(p.healthy_pts) ? p.healthy_pts : p.exp_pts);", "const shownPts = p => p.exp_pts;"),
                                      r"row shows 3\.7, not his healthy 7\.4 \(he is in doubt\)"),
        "the whole-week bar under a healthy number": (("return r && inDoubt(p) && q && isNum(q.p10) && isNum(q.p50) && isNum(q.p90) ? q : r;", "return r;"),
                                                      r"closed bar has its median at 0\.0, not 7\.4 \(his range if he plays\)"),
        "the opened bar left on the whole week": (("${rangeBar(rangeOf(p), Math.max(1, +(rangeOf(p)?.p90) || 1) * 1.05)}", "${rangeBar(p.range, Math.max(1, +(p.range?.p90) || 1) * 1.05)}"),
                                                  r"opened bar has its median at 0\.0, not 7\.4"),
        "a total of its own instead of board.score": (('${TS ? `<span class="tn">${tsNum(TS, "me")} pts', '${TS ? `<span class="tn">${tsNum({ ...TS, me: n1(TS.meV + 1) }, "me")} pts'),
                                                      r"the Starters total says \"[\d.]+ pts.*\" but board.score.me is"),
        "a total without its mark": (("pts${sumMark}</span>", "pts</span>"), r"lacks the mark that it counts a starter in doubt at his chance"),
        "the mark on every total": (("&& isNum(P[l.player_id].exp_pts)) ? AST_SUM : \"\";", "&& isNum(P[l.player_id].exp_pts)) || true ? AST_SUM : \"\";"), None),
    }

    @on_purpose
    def test_a_wrong_number_bar_or_total_for_a_player_in_doubt_fails_the_smoke_test(self):
        b, q, bn, ok = self.doubt_board()
        calm = self.doubt_board()[0]
        for p in calm["players"]:                       # the same board with nobody in doubt
            if p.get("p_basis") == "hurt":
                p.update(exp_pts=p["healthy_pts"], p_play=1.0, injury={})
                p.pop("p_basis")
        html = (ROOT / "index.html").read_text()
        for what, ((old, new), words) in self.HEALTHY_BREAKS.items():
            with self.subTest(what):
                self.assertEqual(html.count(old), 1, what)
                out = self.run_smoke(b if words else calm, f"healthy number ({what})", {"noLeague": True}, page=lambda h: h.replace(old, new))
                self.assertNotEqual(out.returncode, 0, what)
                self.assertRegex(out.stderr + out.stdout, words or r"carries the in-doubt mark with no starter in doubt")

    ELIG = {"QB": ["QB", "SUPER_FLEX"], "RB": ["RB", "FLEX", "WRRB_FLEX", "SUPER_FLEX"], "WR": ["WR", "FLEX", "WRRB_FLEX", "REC_FLEX", "SUPER_FLEX"],
            "TE": ["TE", "FLEX", "REC_FLEX", "SUPER_FLEX"], "K": ["K"], "DEF": ["DEF"]}

    def test_the_page_reads_the_boards_in_doubt_flag(self):
        """Coverage audit P2 (4 Dec 2026): one "in doubt" rule (status.in_doubt), written by the build as
        players[].in_doubt, which the auto-subs and the suggestions also read. The flag decides: a player the
        board flags is starred whatever his chance, one it doesn't flag is not."""
        b, q, bn, ok = self.doubt_board()
        model.stamp_in_doubt(b["players"])
        row = lambda p: f'#compare details.row[data-pid="{p["id"]}"]'  # noqa: E731
        ok.update(p_play=0.92, injury={}, in_doubt=True)        # Okonkwo: 92%, unlisted, flagged by the build
        bn.update(in_doubt=False)                                # the build says not in doubt: no star
        self.render(b, "in doubt from the board", {"noLeague": True,
            "count": {f"{row(ok)} > summary .ast": 1}, "notext": {f"{row(bn)} > summary": ["*"]}}, stamp=False)
        html = (ROOT / "index.html").read_text()
        old = '  if (p.in_doubt !== undefined) return p.in_doubt === true;'
        self.assertEqual(html.count(old), 1)
        # A page that ignores the flag (its old rule only) stars nobody here, so the smoke test fails.
        out = self.run_smoke(b, "in doubt recomputed (broken)", {"noLeague": True, "count": {f"{row(ok)} > summary .ast": 1}},
                             page=lambda h: h.replace(old, '  if (false) return false;'), stamp=False)
        self.assertNotEqual(out.returncode, 0)
        # A board from before the flag (review, 5 Dec 2026): the page falls back to its old rule, listed
        # or under 95% to play, and the smoke test checks the rows on that rule.
        for p in b["players"]:
            p.pop("in_doubt", None)
        ok.update(p_play=0.92, injury={})
        bn.update(p_play=1.0, injury={})
        self.render(b, "in doubt, older board", {"noLeague": True,
            "count": {f"{row(ok)} > summary .ast": 1}, "notext": {f"{row(bn)} > summary": ["*"]}}, stamp=False)

    def test_the_pages_fallback_reads_the_boards_cut(self):
        """Chief of staff, round 2 of the QB in-doubt cut: a row without players[].in_doubt falls back to the same rule
        on the build's cut for his position (board.in_doubt_p, status.in_doubt_cuts), so the page's own 0.95 can never
        disagree with status.in_doubt for a QB. With QB_IN_DOUBT_P on in-process (QB 0.83): an unlisted QB at 90%
        has no star, an unlisted RB at 90% has one, an unlisted QB at 80% has one. A board without the key: 95% for all."""
        import derived_r6 as R6
        import status as AV
        with mock.patch.object(R6, "ON", frozenset(R6.ON) | {"QB_IN_DOUBT_P"}):
            b, q, bn, ok = self.doubt_board()
            self.assertEqual(b["in_doubt_p"], {"default": 0.95, "QB": 0.83})
            self.assertTrue(AV.in_doubt(None, 0.90, False, "RB"))
            self.assertFalse(AV.in_doubt(None, 0.90, False, "QB"))
            self.assertTrue(AV.in_doubt(None, 0.80, False, "QB"))
        P = {p["id"]: p for p in b["players"]}
        qb = P[next(l["player_id"] for l in b["lineup"] if l["slot"] == "QB")]
        row = lambda p: f'#compare details.row[data-pid="{p["id"]}"] > summary .ast'  # noqa: E731

        def at(c_qb):
            qb.pop("slot_value", None)
            qb.update(p_play=c_qb, p_basis=None, injury={}, exp_pts=round(16.0 * c_qb, 1), healthy_pts=16.0,
                      range={"p10": 0.0, "p25": 9.0, "p50": 14.4, "p75": 19.0, "p90": 25.0, "p_zero": round(1 - c_qb, 3),
                             "plays": {"p10": 8.0, "p25": 12.0, "p50": 16.0, "p75": 20.0, "p90": 26.0}})
            ok.update(p_play=0.90, injury={}, healthy_pts=round(ok["exp_pts"] / 0.90, 1))
            for p in b["players"]:
                p.pop("in_doubt", None)                 # every row on the page's fallback
            return b
        self.render(at(0.90), "fallback on the board's cut", {"noLeague": True, "exact": {row(qb): 0, row(ok): 1}}, stamp=False)
        # The page's own 95% restored in the fallback: the QB at 90% is starred, though status.in_doubt says he isn't.
        html = (ROOT / "index.html").read_text()
        old = "c > 0 && (c < doubtCut(p.pos) || !!st)"
        self.assertEqual(html.count(old), 1)
        out = self.run_smoke(at(0.90), "fallback on the page's own 0.95 (broken)", {"noLeague": True, "exact": {row(qb): 0}},
                             page=lambda h: h.replace(old, "c > 0 && (c < 0.95 || !!st)"), stamp=False)
        self.assertNotEqual(out.returncode, 0, "the page's own 0.95 can disagree with status.in_doubt for a QB")
        self.render(at(0.80), "fallback on the board's cut, QB at 80%", {"noLeague": True, "exact": {row(qb): 1, row(ok): 1}}, stamp=False)
        # A board from before the cut: the page's old rule, 95% for everyone.
        old_board = at(0.90)
        del old_board["in_doubt_p"]
        self.render(old_board, "fallback, board without the cut", {"noLeague": True, "exact": {row(qb): 1, row(ok): 1}}, stamp=False)

    def test_the_lineup_note_reads_the_boards_cut(self):
        """How this works' Lineup note states the in-doubt rule from the board's cuts (board.in_doubt_p through
        doubtCut), never a number of its own: a QB clause only when his cut differs from the default."""
        b, q, bn, ok = self.doubt_board()
        about = "#about"
        b["in_doubt_p"] = {"default": 0.95, "QB": 0.83}
        self.render(b, "lineup note, QB cut 0.83", {"noLeague": True,
            "text": {about: ["in doubt (a listing, or under 95% to play; a QB under 83%)"]}})
        b["in_doubt_p"] = {"default": 0.95, "QB": 0.95}
        self.render(b, "lineup note, one cut", {"noLeague": True,
            "text": {about: ["in doubt (a listing, or under 95% to play):"]}, "notext": {about: ["a QB under"]}})
        b["in_doubt_p"] = {"default": 0.9, "QB": 0.8}           # both read from the board, the default too
        self.render(b, "lineup note, other cuts", {"noLeague": True,
            "text": {about: ["in doubt (a listing, or under 90% to play; a QB under 80%)"]}})
        del b["in_doubt_p"]                                    # a board from before the key: the old 95% for all
        self.render(b, "lineup note, board without the cut", {"noLeague": True,
            "text": {about: ["in doubt (a listing, or under 95% to play):"]}, "notext": {about: ["a QB under"]}})

    def test_a_waiver_rows_fallback_reads_the_boards_cut_for_his_position(self):
        """The Waivers row's This week tile without in_doubt (wkDoubt) passes his position to the fallback: a QB at 90%
        on a board whose QB cut is 0.83 has no star (smoke.mjs checks each tile on the board's cut); a page that drops
        the position reads the default 95% and stars him."""
        import test_waivers_qb as TQ
        b = TQ.board(my_out=True, full=True)
        b["in_doubt_p"] = {"default": 0.95, "QB": 0.83}
        t = b["waivers"]["targets"][0]
        self.assertEqual(t["pos"], "QB")
        self.assertIsInstance(t.get("this_week"), (int, float))
        t.pop("in_doubt", None)
        t.update(this_week_p_play=0.90, injury=None, this_week_played=False, this_week_healthy=round(t["this_week"] / 0.9, 1))
        later = (datetime.now(timezone.utc) + timedelta(days=3)).strftime("%Y-%m-%dT%H:%M:%SZ")

        def unplayed(o):                                # every game still to come on the viewer's clock
            if isinstance(o, dict):
                for k, v in o.items():
                    if k == "kickoff_utc" and v:
                        o[k] = later
                    else:
                        unplayed(v)
            elif isinstance(o, list):
                for v in o:
                    unplayed(v)
        unplayed(b)
        b["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.render(b, "waiver fallback on the board's cut", stamp=False)
        old = "inDoubt({ pos: x.pos, injury:"
        self.assertEqual((ROOT / "index.html").read_text().count(old), 1)
        out = self.run_smoke(b, "waiver fallback without the position (broken)", page=lambda h: h.replace(old, "inDoubt({ injury:"), stamp=False)
        self.assertNotEqual(out.returncode, 0)
        self.assertRegex(out.stderr + out.stdout, r"This week tile shows")

    def mark_board(self, chance: float = 0.61, short: float = 0.8, ceiling: float = 2.5):
        """doubt_board with its bench player in doubt a close call: `short` expected points under the weakest
        starter he could replace, at `chance` to play. Returns (board, bench player, that starter's expected points)."""
        b, q, bn, ok = self.doubt_board()
        P = {p["id"]: p for p in b["players"]}
        ref = min(P[l["player_id"]]["exp_pts"] for l in b["lineup"]
                  if l["slot"] in self.ELIG[bn["pos"]] and P[l["player_id"]].get("exp_pts") is not None)
        exp = round(ref - short, 1)
        h = round(exp / chance, 1)
        bn.update(exp_pts=exp, healthy_pts=h, p_play=chance)
        bn["range"]["plays"] = {"p10": round(h * 0.3, 1), "p25": round(h * 0.6, 1), "p50": h, "p75": round(h * 1.6, 1), "p90": round(h * ceiling, 1)}
        return b, bn, ref

    def test_the_starter_to_beat_mark_is_on_the_bars_scale(self):
        """Owner, 3 Dec 2026: bench close calls stay chance-weighted, "with the mark moved onto the bar's
        scale". A bench player in doubt shows his healthy number over his range if he plays, so the dashed
        mark is the score he'd need in that game for his expected points to match the starter's (the
        starter's ÷ his chance), and the chip says the gap is in expected points. The smoke test checks the
        mark's place and the chip's number on every board; here the words, the mark beyond his ceiling, and
        a bench player not in doubt, who is unchanged."""
        b, bn, ref = self.mark_board()
        row = f'#compare details.row[data-pid="{bn["id"]}"] > summary'
        self.render(b, "mark on the bar's scale", {"noLeague": True, "text": {row: [f'{bn["healthy_pts"]:.1f}*', "-0.8 exp vs "]},
                                                   "attr": {f"{row} .lrange .span": {"aria-label": f"needs {ref / 0.61:.1f} if he plays to match the starter's {ref:.1f}"}}})
        b, bn, ref = self.mark_board(chance=0.3, short=3.0, ceiling=1.2)  # he'd need more than his ceiling
        self.render(b, "mark above his ceiling", {"noLeague": True, "attr": {f"{row} .lrange .span": {"aria-label": "above his ceiling"}}})
        b, bn, ref = self.mark_board()
        bn.update(healthy_pts=bn["exp_pts"], p_play=1.0, injury={})
        bn.pop("p_basis")
        bn["range"] = dict(bn["range"]["plays"], p50=bn["exp_pts"], p90=round(bn["exp_pts"] * 2.5, 1), p_zero=0.0)
        self.render(b, "mark, not in doubt", {"noLeague": True, "text": {row: ["-0.8 vs "]}, "notext": {row: ["*", " exp "]},
                                              "attr": {f"{row} .lrange .span": {"aria-label": f"starter to beat {ref:.1f}"}}})

    MARK_BREAKS = {
        "the mark left on expected points": (("const need = ref / c;", "const need = ref;"),
                                             r"starter-to-beat mark sits at [\d.]+ on his bar, not [\d.]+ \(the starter's [\d.]+ expected ÷ his 61% to play"),
        "the chip on the healthy difference": (("target[p.id] = { ...w, close, ref, diff: net - ref };", "target[p.id] = { ...w, close, ref, diff: shownPts(p) - ref };"),
                                               r"close-call chip says \+?[\d.]+, not the expected-points gap -0\.8"),
        "the chip silent about expected points": (("const onExp = inDoubt(p) && n1(shownPts(p)) !== n1(p.exp_pts);", "const onExp = false;"),
                                                  r"doesn't say it compares expected points"),
    }

    @on_purpose
    def test_a_mark_or_chip_on_the_wrong_basis_fails_the_smoke_test(self):
        b, bn, ref = self.mark_board()
        html = (ROOT / "index.html").read_text()
        for what, ((old, new), words) in self.MARK_BREAKS.items():
            with self.subTest(what):
                self.assertEqual(html.count(old), 1, what)
                out = self.run_smoke(b, f"mark ({what})", {"noLeague": True}, page=lambda h: h.replace(old, new))
                self.assertNotEqual(out.returncode, 0, what)
                self.assertRegex(out.stderr + out.stdout, words)

    # The same rule on the other rows that carry the asterisk: Future lineups and a waiver row's This week tile.
    OTHER_ROW_BREAKS = {
        "a later week's priced number under the asterisk": (("const shown = star && isNum(l.healthy) ? l.healthy : l.proj;", "const shown = l.proj;"), r"Future lineups Week \d+: .* row shows \"5\.5\* in doubt\", not \"12\.0\* in doubt\""),
        "a later week's total without its mark": (('${(w.lineup || []).some(l => l.doubt && !l.out) ? AST_SUM : ""}', ""), r"total \".*\" lacks the mark that it counts a starter in doubt"),
        "value x chance on the waiver tile": (("n1(wkDoubt && isNum(x.this_week_healthy) ? x.this_week_healthy : x.this_week)", "n1(x.this_week)"), r"This week tile shows \"6\.1\* in doubt\", not \"8\.4\* in doubt\""),
    }

    def other_rows_board(self):
        """A later week's starter in doubt (priced 5.5, 12.0 if he plays) and a Questionable waiver target
        (6.1 this week, 8.4 if he plays)."""
        b = build_board(fixtures.inputs())
        b["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        w = next(x for x in b["future"]["weeks"] if x.get("lineup"))
        l = next(x for x in w["lineup"] if x.get("id") and not x.get("out"))
        w["total"] = round(w["total"] - l["proj"] + 5.5, 1)
        l.update(proj=5.5, healthy=12.0, doubt=f"Out: 46% back by Week {w['week']}")
        t = b["waivers"]["targets"][0]
        t.update(injury="Questionable", this_week=6.1, this_week_healthy=8.4, in_doubt=True)   # in_doubt: status.in_doubt
        return b, w, l, t

    def test_future_and_waiver_rows_show_the_healthy_number_in_doubt(self):
        b, w, l, t = self.other_rows_board()
        self.render(b, "healthy number (other rows)", {"noLeague": True,
            "text": {f'#adds details.row[data-pid="{t["player_id"]}"] .rowbody .tiles': ["8.4*"]},
            "notext": {f'#adds details.row[data-pid="{t["player_id"]}"] .rowbody .tiles': ["6.1"]}})
        html = (ROOT / "index.html").read_text()
        for what, ((old, new), words) in self.OTHER_ROW_BREAKS.items():
            with self.subTest(what):
                self.assertEqual(html.count(old), 1, what)
                out = self.run_smoke(b, f"healthy number ({what})", {"noLeague": True}, page=lambda h: h.replace(old, new))
                self.assertNotEqual(out.returncode, 0, what)
                self.assertRegex(out.stderr + out.stdout, words)
        # An older board (no healthy on the row, no this_week_healthy): the priced numbers, still marked.
        del l["healthy"], t["this_week_healthy"], t["in_doubt"]
        self.render(b, "healthy number (other rows, old board)", {"noLeague": True,
            "text": {f'#adds details.row[data-pid="{t["player_id"]}"] .rowbody .tiles': ["6.1*"]}})

    # ---- Owner, 4 Dec 2026 (BACKLOG §3, five items, 1-3): the asterisk in words, no "Low total", Future lineups
    # with Starters / Bench / IR bands, and no "Week N lineup" teaser on This week.
    def dec4_board(self):
        """mark_board (a bench player in doubt at 61% on This week) plus other_rows_board's later-week starter
        in doubt and Questionable waiver target, a game-script adjustment with the "low total" word, and a
        player in my IR slot (Future lineups' IR band)."""
        b, bn, _ = self.mark_board()
        w = next(x for x in b["future"]["weeks"] if x.get("lineup"))
        l = next(x for x in w["lineup"] if x.get("id") and not x.get("out"))
        w["total"] = round(w["total"] - l["proj"] + 5.5, 1)
        l.update(proj=5.5, healthy=12.0, chance=0.46, doubt=f"Out: 46% back by Week {w['week']}")
        t = b["waivers"]["targets"][0]
        t.update(injury="Questionable", this_week=6.1, this_week_healthy=8.4, in_doubt=True)   # in_doubt: status.in_doubt
        gs = next(p for p in b["players"] if p.get("id") and p["id"] != bn["id"] and p.get("exp_pts"))
        gs["adjustments"] = [{"label": "Game script", "pct": 3.2, "points": 0.4, "detail": "low total, total 38.5, favoured by 4.5"}]
        for x in b["future"]["weeks"]:
            if not x.get("ir"):
                x["ir"] = [{"id": "irx", "name": "Ira Reserve", "pos": "WR", "team": "SF", "proj": 0.0, "out": "IR", "opp": None}]
            if not x.get("bench"):
                x["bench"] = [{"id": "bnx", "name": "Ben Ch", "pos": "RB", "team": "SF", "proj": 4.2, "out": None, "opp": "LA"}]
        return b, bn, w, l, t, gs

    def test_dec4_page_changes(self):
        b, bn, w, l, t, gs = self.dec4_board()
        self.render(b, "4 Dec page changes", {"noLeague": True,
            "text": {f'#compare details.row[data-pid="{bn["id"]}"] .rowbody .astx': [f'* 61% to play; {bn["healthy_pts"]:.1f} is his healthy number'],
                     f'#adds details.row[data-pid="{t["player_id"]}"] .rowbody .astx': ["* Questionable; 8.4 is his healthy number"],
                     "#fw-body .fw-list": ["Starters", "Bench", "IR"],
                     f'#fw-body .fw-row[data-pid="{l["id"]}"] .rowbody .astx': ["* 46% to play; 12.0 is his healthy number"]},
            "notext": {"#week": ["low total", "Low total", f"Week {w['week']} lineup", "+3.2%"]}})

    DEC4_BREAKS = {
        "no asterisk explainer on This week": (("const starred = !done && inDoubt(p) && isNum(p.exp_pts);", "const starred = false;"),
                                               r"/week: .+'s row, opened, explains the asterisk as .null."),
        "no asterisk explainer on a waiver row": (("${wkDoubt && !played ? `<div class=\"meta astx\">", "${false ? `<div class=\"meta astx\">"),
                                                  r"/waivers: .+'s starred row, opened, explains the asterisk as .null."),
        "no asterisk explainer in Future lineups": (('star ? `<div class="meta doubt"><span class="astx">', 'false ? `<div class="meta doubt"><span class="astx">'),
                                                    r"Future lineups Week \d+: .+'s row explains its asterisk as .null."),
        "the low-total word back": (("|low total\\b|high total\\b)/i", ")/i"), r"/week: says .low total."),
        "Future lineups without the Bench band": (('${bench.length ? band("fw-bench"', '${false ? band("fw-bench"'), r"Future lineups Week \d+ has bands \[.Starters.,.IR.\]"),
        "the Week N lineup teaser back": (("+ ccAlert + swapCard;", '+ ccAlert + swapCard + `<section class="card" id="next-week"><h2>Week 99 lineup</h2></section>`;'),
                                          r"/week: still has the .Week N lineup. teaser"),
    }

    @on_purpose
    def test_dec4_changes_reverted_fail_the_smoke_test(self):
        b = self.dec4_board()[0]
        html = (ROOT / "index.html").read_text()
        for what, ((old, new), words) in self.DEC4_BREAKS.items():
            with self.subTest(what):
                self.assertEqual(html.count(old), 1, what)
                out = self.run_smoke(b, f"4 Dec ({what})", {"noLeague": True}, page=lambda h: h.replace(old, new))
                self.assertNotEqual(out.returncode, 0, what)
                self.assertRegex(out.stderr + out.stdout, words)

    def test_hurt_in_his_last_game_is_listed_not_out(self):
        """Hurt in the game just played and not ruled on yet (model.hurt_pending: p_basis "hurt", a chance
        above 0): the lineup starts him as a player in doubt, so his row can't carry a red "Out" beside
        "46% to play". The chip reads "Listed Out" in the in-doubt colour, starter or bench, any position, and
        the opened row says "Listed Out (knee)" as the chip and the flag do (model.injury_words), not a bold "Out (Knee)".
        Outside the state (ruled out by the report: no p_basis, chance 0) the chip is "Out" as before."""
        b = build_board(fixtures.inputs())
        b["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        P = {p["id"]: p for p in b["players"]}
        started = {l["player_id"] for l in b["lineup"]}
        te = P[next(l["player_id"] for l in b["lineup"] if l["slot"] == "TE")]
        bench = [p for p in b["players"] if p["id"] not in started and p["slot"] != "IR"]
        te.update(exp_pts=4.7, healthy_pts=10.1, p_play=0.4608, p_basis="hurt", injury={"status": "Out", "body_part": "Knee", "practice": None})
        bench[0].update(exp_pts=3.8, p_play=0.4959, p_basis="hurt", injury={"status": "Doubtful", "body_part": "Concussion", "practice": None})
        bench[1].update(exp_pts=0.0, p_play=0.0, injury={"status": "Out", "body_part": "Ankle", "practice": None})
        b["late_swap"], b["suggestions"] = [], {}
        row = lambda p: f'#compare details.row[data-pid="{p["id"]}"] > summary'  # noqa: E731
        body = lambda p: f'#compare details.row[data-pid="{p["id"]}"] .rowbody'  # noqa: E731
        self.render(b, "listed, not out", {
            "text": {f"{row(te)} .chip.warn": ["Listed Out"], row(te): ["10.1*"],
                     f"{row(bench[0])} .chip.warn": ["Listed Doubtful"], f"{row(bench[1])} .chip.bad": ["Out"],
                     body(te): ["Listed Out (knee)", "46% to play"], body(bench[0]): ["Listed Doubtful (concussion)"],
                     body(bench[1]): ["Out (Ankle)"]},
            "notext": {f"{row(te)} .chip.bad": ["Out"], f"{row(bench[0])} .chip.bad": ["Doubtful", "D"],
                       f"{row(bench[1])} .chip": ["Listed"], row(te): ["% plays", "% to play"],
                       body(te): ["Out (Knee)"], body(bench[0]): ["Doubtful (Concussion)"], body(bench[1]): ["Listed"]}})

    def test_waivers_failed_board(self):
        with mock.patch("waivers.build", side_effect=RuntimeError("boom")):
            b = build_board(fixtures.inputs())
        self.render(b, "no-waivers")

    def test_played_board(self):
        """Week 12 of 2026: Williams played on Thursday but still showed a Q chip, "Close call at QB" and
        "Check news on Williams before his lock". Played rows show just the score; a game that kicks off
        after the build counts as played too; the header shows only when the board was built."""
        now = datetime.now(timezone.utc)
        iso = lambda t: t.strftime("%Y-%m-%dT%H:%M:%SZ")  # noqa: E731
        b = build_board(fixtures.inputs())
        b["generated_at"] = iso(now - timedelta(hours=2))
        by_id = {p["id"]: p for p in b["players"]}
        starters = [by_id[l["player_id"]] for l in b["lineup"] if by_id.get(l["player_id"])]
        skill = [p for p in starters if p["pos"] in ("RB", "WR", "TE") and p.get("exp_pts")]
        done, since = skill[0], skill[1]
        done.update({"locked": True, "game_state": "final", "actual_pts": 27.3, "p_play": 0.72,
                     "injury": {"status": "Questionable", "body_part": "Ankle", "practice": None},
                     "flags": [{"code": "injury", "level": "high", "text": "Questionable (Ankle): check inactives"},
                               {"code": "volume_risk", "level": "high", "text": "Third receiver on a big favourite"}]})
        # Kicked off an hour ago, after the build: the page treats him as played.
        since.update({"kickoff_utc": iso(now - timedelta(hours=1)), "injury": {"status": "Doubtful"}, "p_play": 0.3})
        bench = [p for p in b["players"] if p["id"] not in {s["id"] for s in starters} and p["slot"] != "IR"
                 and p["pos"] in ("RB", "WR", "TE") and p.get("exp_pts")]
        bench[0]["exp_pts"] = round(done["exp_pts"] * 0.98, 1)     # would be a close call if done hadn't played
        b["late_swap"] = [{"player_id": since["id"], "name": since["name"], "kickoff_utc": since["kickoff_utc"],
                           "hours_after_first_lock": 3, "in_suggested_lineup": True,
                           "text": f"Start {since['name']}; if he's inactive swap in a later player."}]
        last = lambda p: p["name"].split()[-1]  # noqa: E731
        b["suggestions"] = {"week": [
            {"text": f"Check news on {last(since)} before his lock", "why": "30% to play.", "priority": 2, "kind": "risk",
             "players": [since["id"]], "expires_utc": since["kickoff_utc"]},
            {"text": "Underdog vs Rivals: 38% to win", "why": "Even.", "priority": 3, "kind": "matchup"}]}
        # QB changes: a team whose game kicked off since the build drops out of the alert (29 Nov: Warren,
        # McConkey and Stribling still listed under QB changes after their games had started).
        b["qb_changes"] = [{"team": "LAC", "old": "Justin Herbert", "new": "DJ Uiagalelei", "played": False,
                            "kickoff_utc": iso(now - timedelta(hours=1)), "mine": [{"name": since["name"]}]},
                           {"team": "SEA", "old": "Drew Lock", "new": "Sam Darnold", "played": False,
                            "kickoff_utc": iso(now + timedelta(hours=3)), "mine": [], "my_def": {"name": "Denver Broncos", "team": "DEN", "faces": "Darnold"}}]
        self.render(b, "played", {
            "count": {"#week #compare details.row.played": 2, "#sugg-week details.sg": 1, "#compare #grp-bench": 1,
                      "#week #qb-changes .item": 1},
            "text": {"#subtitle": ["Updated "], "#week #compare": ["27.3", "Final"]},
            "notext": {"#subtitle": ["lock", "SAST"], "#week #compare": ["final ·", "proj ", "Questionable"],
                       "#week": ["Check news on", f"Start {since['name']}", "DJ Uiagalelei"]}})

    def waivers_kicked_board(self) -> dict:
        """BACKLOG §6 P1: a free agent (Gainwell, the plan's "Add now") and a DEF stream (Delta Dragons) whose
        games kicked off an hour ago, after a build two hours ago; another free agent still to play ("21",
        given a real start week by fixtures.rb21_starts_once: a row lists only when he'd play for me)."""
        import suggestions as SG
        now = datetime.now(timezone.utc)
        iso = lambda t: t.strftime("%Y-%m-%dT%H:%M:%SZ")  # noqa: E731
        with fixtures.rb21_starts_once():
            b = build_board(fixtures.inputs())
        b["generated_at"] = iso(now - timedelta(hours=2))
        gone, later = iso(now - timedelta(hours=1)), iso(now + timedelta(hours=3))
        w = b["waivers"]
        t0, t1 = w["targets"][0], w["targets"][1]
        t0.update(name="Kenny Gainwell")
        t0["availability"] = {**t0["availability"], "status": "free_agent", "kickoff_utc": gone}
        t1.update(name="Mike Later")
        t1["availability"] = {**t1["availability"], "status": "free_agent", "kickoff_utc": later}
        step = next(s for s in w["plan"]["steps"] if s["add"]["id"] == t0["player_id"])
        step["add"].update(name="Kenny Gainwell", kickoff_utc=gone)
        for x in (t0, step["add"]):   # this test is about kickoffs: the fixture player's return note would change the words
            x.pop("ret_note", None)
        self.assertEqual(step["kind"], "now")
        bench = next(p for p in b["players"] if p["slot"] == "BN")
        dragons = {"player_id": "DDD", "name": "Delta Dragons", "team": "DDD", "opp": "BBB", "this_week": 12.0, "ros": 8.0,
                   "playoff_avg": 8.0, "availability": {"status": "free_agent", "kickoff_utc": gone}}
        w["defense"]["stream"] = [dragons]
        w["defense"]["advice"] = [{"kind": "stream", "player_id": "DDD", "drop": bench["name"],
                                   "text": "Stream Delta Dragons this week: 12.0 vs 8.5 projected"}]
        w["plan"]["steps"].append({"kind": "now", "order": len(w["plan"]["steps"]) + 1, "fallback_of": None,
                                   "add": {"id": "DDD", "name": "Delta Dragons", "pos": "DEF", "team": "DDD", "kickoff_utc": gone},
                                   "drop": {"id": bench["id"], "name": bench["name"], "pos": bench["pos"]}, "bid": None,
                                   "this_week": 12.0, "gain_week": 3.5, "gain_ros": None, "this_week_only": True, "why": "Stream"})
        b["suggestions"] = SG.suggestions(b)
        # Every claim leads with its reason (owner, 1 Jan 2027: waivers.add_reason's "to").
        self.assertEqual(b["suggestions"]["waivers"][0]["text"],
                         f"Add Gainwell now {step['add_reason']['to']}; drop " + step["drop"]["name"].split()[-1])
        return b

    WAIVERS_KICKED = {
        "text": {"#sugg-waivers": ["Claim Gainwell at the next run"], "#plan": ["Claim Kenny Gainwell"],
                 "#adds": ["Kicked off"], "#adds details.row[data-pid='21'] > summary": ["free now", "Free"],
                 "#adds details.row[data-pid='20'] > summary .who > .meta": ["Kicked off ·"]},
        "notext": {"#waivers": ["Add Gainwell now", "Add Kenny Gainwell now", "Delta Dragons", "Dragons"],
                   "#adds details.row[data-pid='20'] > summary": ["Free", "free now", "Add now", "Starts at"],
                   # opened, his row says nothing about this week: not "Starts now", not this week's start
                   "#adds details.row[data-pid='20'] .rowbody": ["Starts now", "This week", "starts W5"]}}

    def test_waivers_after_kickoff(self):
        """BACKLOG §6 P1: once a free agent's game has kicked off since the build, his row and the
        suggestions no longer say "free now" / "Add now" (a claim valued on later weeks stays, reworded),
        and a this-week-only K/DEF stream about him is gone; a free agent still to play keeps "free now"."""
        self.render(self.waivers_kicked_board(), "waivers after kickoff", self.WAIVERS_KICKED)

    @on_purpose
    def test_waivers_after_kickoff_rule_is_load_bearing(self):
        """Deliberately breaking the page's rule fails the smoke test: the kickoff check, or the deadline
        the waiver suggestions carry."""
        b = self.waivers_kicked_board()
        for name, old, new in (
                ("kickoff check", "const koGone = ko => !!ko && playedP({ kickoff_utc: ko });", "const koGone = ko => false;"),
                ("suggestion deadline", "at > nowMs() || at <= BUILT) return x;", "true) return x;")):
            out = self.run_smoke(b, f"waivers after kickoff, broken {name}", self.WAIVERS_KICKED,
                                 page=lambda h, o=old, n=new: h.replace(o, n))
            self.assertNotEqual(out.returncode, 0, f"breaking the {name} went unnoticed")

    def drop_kicked_board(self) -> dict:
        """Mid-slate (the 6 Dec 20:12 team-news build): the plan's add still to play, the player it drops
        on a game that kicked off after the build. The claim goes stale on its own deadline (the add's
        kickoff, suggestions.waiver_item), not on its drop's, so the page keeps it; a lineup item naming
        the drop ("Bench ...") is gone."""
        import suggestions as SG
        now = datetime.now(timezone.utc)
        iso = lambda t: t.strftime("%Y-%m-%dT%H:%M:%SZ")  # noqa: E731
        b = build_board(fixtures.inputs())
        b["generated_at"] = iso(now - timedelta(hours=2))
        gone, later = iso(now - timedelta(hours=1)), iso(now + timedelta(hours=3))
        w = b["waivers"]
        step = next(s for s in w["plan"]["steps"] if s.get("fallback_of") is None)
        step["add"]["kickoff_utc"] = later
        for t in w["targets"]:
            if str(t["player_id"]) == str(step["add"]["id"]):
                t["availability"] = {**t["availability"], "kickoff_utc": later}
        drop = next(p for p in b["players"] if p["id"] == step["drop"]["id"])
        drop.update(kickoff_utc=gone, game_state=None, locked=False)
        b["suggestions"] = SG.suggestions(b)
        claim = b["suggestions"]["waivers"][0]
        self.assertEqual(claim["kickoff_utc"], later)
        self.assertIn(drop["id"], claim["players"])
        self.assertGreater(len(b["suggestions"]["waivers"]), 1)
        return b

    def test_waiver_claim_outlives_its_drops_kickoff(self):
        """The smoke counts and reads a view's suggestions by the page's rule (index.html renderSuggestions):
        a waiver item whose drop has kicked off stays (the 20:12 build's "Suggestions shows 3 items,
        expected 1"); a lineup item about him is gone."""
        b = self.drop_kicked_board()
        claim = b["suggestions"]["waivers"][0]["text"]
        gone_lineup = [x["text"] for x in b["suggestions"]["week"]
                       if b["suggestions"]["waivers"][0]["players"][1] in (x.get("players") or [])]
        self.render(b, "waiver claim after its drop's kickoff",
                    {"text": {"#sugg-waivers": [claim]}, "notext": {"#sugg-week": gone_lineup} if gone_lineup else {}})

    def test_waiver_suggestions_every_state(self):
        """One list holding every state at once, more than 3 drawn: a claim whose drop kicked off (kept),
        a claim past its deadline (its after-kickoff words), a stream past its deadline with none (hidden),
        a claim with no deadline naming a kicked-off player (kept), then a fourth drawn item (cut by the
        cap of 3). The page shows the first three it keeps, in order; the smoke expects exactly those."""
        b = self.drop_kicked_board()
        now = datetime.now(timezone.utc)
        iso = lambda t: t.strftime("%Y-%m-%dT%H:%M:%SZ")  # noqa: E731
        gone, later = iso(now - timedelta(hours=1)), iso(now + timedelta(hours=3))
        claim = b["suggestions"]["waivers"][0]
        kicked = claim["players"][1]
        b["suggestions"]["waivers"] = [
            claim,
            {"text": "Add Late now", "why": "Starts now.", "priority": 1, "kind": "claim", "players": ["20"],
             "kickoff_utc": gone, "after_kickoff": {"text": "Claim Late at the next run", "why": "From next week."}},
            {"text": "Stream Gone this week", "why": "This week only.", "priority": 2, "kind": "kdef", "players": [],
             "kickoff_utc": gone},
            {"text": "Claim Spare at the next run", "why": "Later weeks.", "priority": 2, "kind": "claim",
             "players": ["20", kicked], "kickoff_utc": None},
            {"text": "Next waiver run: soon", "why": "Daily runs.", "priority": 3, "kind": "timing"},
            {"text": "Add Fresh now", "why": "Starts later.", "priority": 3, "kind": "claim", "players": [],
             "kickoff_utc": later}]
        self.render(b, "waiver suggestions in every state",
                    {"text": {"#sugg-waivers": [claim["text"], "Claim Late at the next run", "Claim Spare at the next run"]},
                     "notext": {"#sugg-waivers": ["Add Late now", "Stream Gone", "Next waiver run", "Add Fresh now"]}})

    @on_purpose
    def test_smoke_counts_suggestions_by_the_pages_rule(self):
        """Breaking the page's rule fails the smoke on the mid-slate board: a waiver item judged by its
        players' kickoffs (the drop) is dropped, and the smoke's expected list says it should show."""
        b = self.drop_kicked_board()
        out = self.run_smoke(b, "waiver claim judged by its drop, broken", {},
                             page=lambda h: h.replace("at > nowMs() || at <= BUILT) return x;", "true) return x;"))
        self.assertNotEqual(out.returncode, 0, "a waiver claim hidden on its drop's kickoff went unnoticed")
        self.assertIn("Suggestions shows", out.stderr + out.stdout)

    def test_stale_board(self):
        """A board 2 days old: the build status says so (How this works); no age notice or old warning on the page and
        no age in the header (board parity: one status rule for every board)."""
        b = build_board(fixtures.inputs())
        b["generated_at"] = (datetime.now(timezone.utc) - timedelta(days=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.render(b, "stale", {"notext": {"#alerts": ["This board is", "update may have failed"], "#subtitle": ["ago"]}})

    # ---- Every league member's board (multi-user page): data/teams.json + data/boards/{id}.json ----
    OWNER, OTHER, STALE, MISSING = 1, 4, 7, 9

    def league_site(self) -> tuple[dict, dict]:
        """The owner's board (with league odds, so records show), other teams' boards (one built with the owner's,
        the rest 3 days old, kept after a failed update) and teams.json with 12 teams, one of them without a board.
        Every board's next build is due 3 h after it was built (board.build_due_utc)."""
        now = datetime.now(timezone.utc)
        stamp = lambda d: d.strftime("%Y-%m-%dT%H:%M:%SZ")  # noqa: E731
        names = {i: f"Team Number {i}" for i in range(1, 13)}
        names.update({self.OWNER: "Questionable at Best", self.OTHER: "O-Bijan Kenobi", self.STALE: "Skattle Ranch",
                      self.MISSING: "We will we will Brock you", 12: "A Very Long Team Name That Must Not Push The Page Sideways"})
        odds_teams = [{"roster_id": i, "team": names[i], "me": i == self.OWNER, "rank_now": i, "wins_now": 22 - i,
                       "losses_now": i, "points_for_now": 1400 - 10 * i, "wins": 24.3 - i, "points_for": 1700.0,
                       "playoff_prob": max(0.0, 1 - i / 10), "bye_prob": 0.9 / i, "title_prob": 0.3 / i} for i in names]

        def board_for(rid: int, built: datetime, prefix: str) -> dict:
            b = build_board(fixtures.inputs())
            b["generated_at"] = stamp(built)
            b["build_due_utc"] = stamp(built + timedelta(hours=3))
            b["team"] = {"name": names[rid], "roster_id": rid}
            for p in b["players"]:
                p["name"] = prefix + p["name"]
            b["matchup"] = {"opponent": names[(rid % 12) + 1], "win_prob": 0.54, "my_mean": 121.6, "their_mean": 117.9,
                            "my_p10": 95.0, "my_p90": 150.0, "their_p10": 90.0, "their_p90": 146.0, "n": 20000}
            b["league_odds"] = {"week": b["week"], "teams": [{**t, "me": t["roster_id"] == rid} for t in odds_teams],
                                "n": 10000, "playoff_teams": 6, "playoff_week_start": 15, "median_game": True, "swing": []}
            return b

        owner = board_for(self.OWNER, now, "")
        boards = {f"boards/{self.OWNER}.json": owner,
                  f"boards/{self.OTHER}.json": board_for(self.OTHER, now, "Zed "),
                  f"boards/{self.STALE}.json": board_for(self.STALE, now - timedelta(days=3), "Old ")}
        teams = []
        for i in names:
            row = {"roster_id": i, "team": names[i], "owner": f"manager_{i}", "board": True, "stale": False}
            if i == self.MISSING:
                row.update(board=False, stale=True, built_at=None, reason="skipped: time budget")
            elif i not in (self.OWNER, self.OTHER):
                row.update(stale=True, built_at=stamp(now - timedelta(days=3)), reason="failed: KeyError: 'x'")
                boards.setdefault(f"boards/{i}.json", board_for(i, now - timedelta(days=3), "Old "))
            teams.append(row)
        teams_json = {"league": "Test League", "season": owner["season"], "week": owner["week"], "owner_roster_id": self.OWNER,
                      "generated_at": stamp(now), "teams": teams}
        self.names = list(names.values())
        return owner, {"teams.json": teams_json, **boards}

    def multi_expect(self, owner: dict, files: dict) -> dict:
        starter = lambda b: next(p["name"] for p in b["players"] if p["id"] == b["lineup"][0]["player_id"])  # noqa: E731
        other = files[f"boards/{self.OTHER}.json"]
        return {"n": 12, "records": True, "shots": os.environ.get("SHOTS_DIR") or None,
                "owner": {"id": self.OWNER, "name": owner["team"]["name"], "starter": starter(owner)},
                "other": {"id": self.OTHER, "name": other["team"]["name"], "starter": starter(other)},
                "stale": {"id": self.STALE, "name": files[f"boards/{self.STALE}.json"]["team"]["name"], "days": 3},
                "missing": {"id": self.MISSING, "name": "We will we will Brock you"},
                "names": sorted(self.names, key=len, reverse=True), "prefixes": ["Zed ", "Old "]}

    def test_league_default_owner(self):
        """The owner's plain link: his board, no picker, every page check, no age notice."""
        owner, files = self.league_site()
        self.render(owner, "league: owner default", {"notext": {"#alerts": ["This board is"]}}, files)

    def test_league_other_team(self):
        """?team=<other>: that team's name, lineup and every page check; no owner's name in the header; then the
        picker flow (smoke.mjs multiFlow): Switch team from More, ?team=, remembered choice, the same look as the
        owner's page at 360x640 and 390x664 (headings, bottom bar, More menu, build status; board parity test 16),
        a kept board's reason under the build status, missing board, ?pick."""
        owner, files = self.league_site()
        other = files[f"boards/{self.OTHER}.json"]
        self.render(owner, "league: other team", {
            "url": f"?team={self.OTHER}", "board": f"boards/{self.OTHER}.json", "multi": self.multi_expect(owner, files),
            "text": {"#title": [other["team"]["name"]], "#mi-team": [other["team"]["name"]], "#week #compare": ["Zed "]},
            "notext": {"header": [owner["team"]["name"]], "#alerts": ["This board is", "update may have failed"],
                       "#subtitle": ["ago"]}}, files)

    def test_league_stale_team(self):
        """A team that kept its last good board (3 days old, its update failed): no age notice of its own; the build
        status with the teams.json reason in words under it; every page check (lineup still on the first screen)."""
        owner, files = self.league_site()
        self.render(owner, "league: stale team", {
            "url": f"?team={self.STALE}", "board": f"boards/{self.STALE}.json",
            "text": {"#about #build-why": ["Its last update didn't finish."]},
            "notext": {"#alerts": ["update may have failed", "This board is", "Check Sleeper"], "#subtitle": ["ago"]}}, files)

    def test_one_build_status_for_every_board(self):
        """Board parity test 14 (owner, 29 Dec 2026: "Same look, same schedule"): the owner's page and ?team=<id>, from
        boards with the same build time, show the same build status, notices and header line at +1, +9, +20 and +44 h
        (green, orange, red, red: next build due 3.5 h after the build); no age notice; OTHER_STALE_H is gone."""
        self.assertNotIn("OTHER_STALE_H", (ROOT / "index.html").read_text())
        now = datetime.now(timezone.utc)
        iso = lambda d: d.strftime("%Y-%m-%dT%H:%M:%SZ")  # noqa: E731
        for hours, want in ((1, "good"), (9, "warn"), (20, "bad"), (44, "bad")):
            with self.subTest(hours=hours):
                owner, files = self.league_site()
                built = now - timedelta(hours=hours)
                for b in (owner, files[f"boards/{self.OWNER}.json"], files[f"boards/{self.OTHER}.json"]):
                    b["generated_at"], b["build_due_utc"] = iso(built), iso(built + timedelta(hours=3.5))
                self.render(owner, f"one build status +{hours} h", {
                    "buildStatus": {"want": want}, "buildStatusOnly": True,
                    "bsSame": {"team": self.OTHER, "names": sorted(self.names, key=len, reverse=True), "prefixes": ["Zed "]}}, files)

    # ---- Build status (owner, 28 Dec 2026; scripts/build_due.py, board.build_due_utc) ----
    LONGEST_GEN, LONGEST_SAST = "2026-09-16T21:59:00Z", "Wed, 16 Sept, 23:59 SAST"

    def status_board(self, due_h: float | None, age_h: float = 2.0, raw=None, raw_gen=None) -> dict:
        """The fixture board built age_h hours ago, its next scheduled build due_h hours ago (None: field left out;
        raw: the field's literal value; raw_gen: generated_at's literal value)."""
        now = datetime.now(timezone.utc)
        iso = lambda d: d.strftime("%Y-%m-%dT%H:%M:%SZ")  # noqa: E731
        b = build_board(fixtures.inputs())
        b["generated_at"] = iso(now - timedelta(hours=age_h))
        if raw_gen is not None:
            b["generated_at"] = raw_gen
        b.pop("build_due_utc", None)
        if raw is not None:
            b["build_due_utc"] = raw
        elif due_h is not None:
            b["build_due_utc"] = iso(now - timedelta(hours=due_h))
        return b

    def test_build_status(self):
        """Owner, 28 Dec 2026: "Remove the warning from the main page and add it in the info tab at the top ... green
        ... Orange for a little behind and red for faaar behind". No main view shows the old "update may have failed" /
        "Build time unknown" for a board 2 h or 40 h old; How this works starts with one status line read from
        board.build_due_utc: green to due + 1 h, orange to due + 6 h, red beyond, red when the field is missing or
        garbage, green when due is still ahead even on a 20 h old board; words carry the state, 4.5:1 words and 3:1
        dot, light and dark (smoke.mjs buildStatusCheck). One line at 360x640 and 390x664 (chief of staff, 29 Dec 2026:
        the round-1 orange words wrapped at 390 px), the longest time the page prints ("Wed, 16 Sept, 23:59") included.
        SHOTS_DIR saves status-<colour>-<theme>-<width>.png."""
        shots = os.environ.get("SHOTS_DIR") or None
        cases = [("green", "good", self.status_board(0.5, 2.0), "Up to date"),
                 ("orange", "warn", self.status_board(3.0, 5.0), "A little behind · "),
                 ("red", "bad", self.status_board(8.0, 40.0), "Far behind · "),
                 # either side of each cut-off, so a one-hour move of BUILD_OK_H or BUILD_FAR_H fails
                 ("orange 1.5 h", "warn", self.status_board(1.5, 3.0), "A little behind · "),
                 ("orange 5.5 h", "warn", self.status_board(5.5, 7.0), "A little behind · "),
                 ("red 6.5 h", "bad", self.status_board(6.5, 8.0), "Far behind · "),
                 ("missing", "bad", self.status_board(None, 2.0), "Far behind · "),
                 ("garbage", "bad", self.status_board(None, 2.0, raw="soon"), "Far behind"),
                 ("ahead", "good", self.status_board(-3.0, 20.0), "Up to date"),
                 # the longest time when() prints (a Wednesday in September, 23:59 SAST), orange and red
                 ("orange longest", "warn", self.status_board(3.0, raw_gen=self.LONGEST_GEN), f"A little behind · {self.LONGEST_SAST}"),
                 ("red longest", "bad", self.status_board(8.0, raw_gen=self.LONGEST_GEN), f"Far behind · {self.LONGEST_SAST}")]
        for colour, want, b, words in cases:
            with self.subTest(colour):
                self.render(b, f"build status {colour}", {
                    "buildStatus": {"want": want, "colour": colour, "shots": shots if colour in ("green", "orange", "red") else None},
                    "buildStatusOnly": True, "text": {"#about #build-status": [words]}})
        no_time = self.status_board(None, 2.0)
        no_time["generated_at"] = "not a time"
        self.render(no_time, "build status no time", {"buildStatus": {"want": "bad"}, "buildStatusOnly": True,
                                                       "text": {"#about #build-status": ["Far behind · build time unknown"]}})

    @on_purpose
    def test_build_status_breaks(self):
        """Each colour boundary moved once, and the old warning put back, fails the smoke test."""
        breaks = [("ok cut-off 0.25 h", self.status_board(0.5), "good", lambda h: h.replace("const BUILD_OK_H = 1,", "const BUILD_OK_H = 0.25,")),
                  ("ok cut-off 4 h", self.status_board(3.0, 5.0), "warn", lambda h: h.replace("const BUILD_OK_H = 1,", "const BUILD_OK_H = 4,")),
                  ("far cut-off 2 h", self.status_board(3.0, 5.0), "warn", lambda h: h.replace("BUILD_FAR_H = 6;", "BUILD_FAR_H = 2;")),
                  ("far cut-off 10 h", self.status_board(8.0, 40.0), "bad", lambda h: h.replace("BUILD_FAR_H = 6;", "BUILD_FAR_H = 10;")),
                  ("ok cut-off 2 h", self.status_board(1.5, 3.0), "warn", lambda h: h.replace("const BUILD_OK_H = 1,", "const BUILD_OK_H = 2,")),
                  ("far cut-off 5 h", self.status_board(5.5, 7.0), "warn", lambda h: h.replace("BUILD_FAR_H = 6;", "BUILD_FAR_H = 5;")),
                  ("far cut-off 7 h", self.status_board(6.5, 8.0), "bad", lambda h: h.replace("BUILD_FAR_H = 6;", "BUILD_FAR_H = 7;")),
                  ("missing reads green", self.status_board(None), "bad", lambda h: h.replace('!isFinite(late) ? "bad"', '!isFinite(late) ? "good"')),
                  ("old warning back", self.status_board(0.5, 40.0), "good", lambda h: h.replace(
                      "  // the build's own status is the first line of How this works",
                      '  { const ageH = (nowMs() - new Date(b.generated_at).getTime()) / 3600000; if (!(ageH <= 8)) alerts.unshift(`<div class="flag high">Built ${Math.round(ageH)}h ago: the update may have failed.</div>`); }\n  //'))]
        for name, b, want, page in breaks:
            with self.subTest(name):
                out = self.run_smoke(b, f"build status break: {name}", {"buildStatus": {"want": want}, "buildStatusOnly": True}, page=page)
                self.assertNotEqual(out.returncode, 0, f"{name} passed")
        # Bar W: the round-1 words back (they wrapped at 390 px) fail on the one-line check itself, the smoke's words
        # pattern widened to accept them so only the height can catch it.
        round1 = lambda h: h.replace(  # noqa: E731
            '`${tone === "warn" ? "A little behind" : "Far behind"} · ${gen ? `${gen} SAST` : "build time unknown"}`',
            '`${tone === "warn" ? "A little behind" : "Far behind"}: ${gen ? `last update ${gen} SAST` : "build time unknown"}`')
        for colour, want, due in (("orange", "warn", 3.0), ("red", "bad", 8.0)):
            with self.subTest(f"round-1 words {colour}"):
                out = self.run_smoke(self.status_board(due, raw_gen=self.LONGEST_GEN), f"build status break: round-1 words {colour}",
                                     {"buildStatus": {"want": want}, "buildStatusOnly": True, "bsWordsAny": True}, page=round1)
                self.assertNotEqual(out.returncode, 0, f"round-1 {colour} words passed")
                self.assertIn("taller than one line", out.stdout + out.stderr)

    # ---- Playoff weeks 15-17 (board.bracket, league_odds.bracket; reports/playoff_page.md) ----
    # Synthetic boards in the shapes the build writes (scripts/bracket.py, bracket_odds.py): the fixture board
    # moved to Week 15 with a bracket state for roster 11.
    PO_WINNERS, PO_LOSERS = (8, 7, 3, 5, 2, 9), (10, 11, 1, 6, 4, 12)

    def playoff_board(self, kind: str) -> dict:
        """kind: winners (round 1 game), toilet (round 1 game), bye (toilet-bowl bye, later weeks to come),
        out (season over, Week 17), place (a 5th-place game), title (the final), tbd (opponent not set)."""
        b = build_board(fixtures.inputs())
        b["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        week = 17 if kind in ("out", "title") else 16 if kind in ("place", "tbd", "after_bye") else 15
        b["week"] = week
        me = 11
        names = {i: f"A Rather Long Team Name {i}" for i in range(1, 13)}
        names[me] = "Questionable at Best"
        win = kind in ("winners", "place", "title")
        st = {"winners": ("game", "winners", 1, "title", None), "toilet": ("game", "losers", 1, "last", None),
              "bye": ("bye", "losers", 1, None, None), "out": ("out", None, 3, None, None),
              "place": ("game", "winners", 2, "place", 5), "title": ("game", "winners", 3, "title", 1),
              "tbd": ("tbd", "losers", 2, "last", None), "after_bye": ("game", "losers", 2, "last", None)}[kind]
        opp = 5 if win else 10

        def entry(w, state, bracket, rnd, stakes, place):
            return {"week": w, "round": rnd, "bracket": bracket, "state": state,
                    "opponent": opp if state == "game" else None, "stakes": stakes, "place": place, "game": 1}
        now = entry(week, *st)
        weeks = {week: now}
        if kind == "bye":
            weeks[16] = entry(16, "game", "losers", 2, "last", None)
            weeks[17] = entry(17, "tbd", "losers", 3, "last", None)
        elif kind == "winners":
            weeks[16] = entry(16, "tbd", "winners", 2, None, None)
            weeks[17] = entry(17, "tbd", "winners", 3, None, None)
        elif kind == "toilet":
            weeks[16] = entry(16, "tbd", "losers", 2, "last", None)
            weeks[17] = entry(17, "tbd", "losers", 3, "last", None)
        elif kind == "place":
            weeks[17] = entry(17, "out", None, 3, None, None)
        elif kind == "after_bye":
            weeks[17] = entry(17, "tbd", "losers", 3, "last", None)
        elif kind == "tbd":
            weeks[17] = entry(17, "tbd", "losers", 3, "last", None)
        b["bracket"] = {"weeks": weeks, "now": now}
        # Matchup: none on a bye or when the season is over; none while the opponent is not set.
        if st[0] == "game":
            b["matchup"] = {"opponent": names[opp], "win_prob": 0.48, "my_mean": 118.4, "their_mean": 119.9, "my_p10": 92.1,
                            "my_p90": 146.0, "their_p10": 84.3, "their_p90": 137.2, "n": 20000, "playoff": True}
        else:
            b["matchup"] = None
        # League odds: the brackets played out (league_sim.bracket_block).
        teams = []
        for i in range(1, 13):
            br = "winners" if i in self.PO_WINNERS else "losers" if i in self.PO_LOSERS else None
            if kind in ("out", "place") and i == me:
                br = None
            teams.append({"roster_id": i, "team": names[i], "me": i == me, "rank_now": i, "wins_now": 14 - i // 2, "losses_now": i // 2,
                          "points_for_now": 1400 - 10 * i, "wins": 14.0 - i // 2, "points_for": 1400.0 - 10 * i, "bracket": br,
                          "playoff_prob": 1.0 if br == "winners" else 0.0, "bye_prob": 1.0 if i in (8, 7) else 0.0,
                          "title_prob": round(0.22 / (1 + self.PO_WINNERS.index(i)), 4) if br == "winners" else 0.0,
                          "last_prob": round(0.31 / (1 + self.PO_LOSERS.index(i)), 4) if br == "losers" else 0.0, "week_goal": {}})
        if kind in ("winners", "place", "title"):
            for t in teams:
                if t["me"] and kind == "winners":
                    t["bracket"], t["title_prob"], t["playoff_prob"] = "winners", 0.1384, 1.0
        mine = next(t for t in teams if t["me"])
        if kind in ("toilet", "bye", "tbd", "after_bye"):
            mine.update(bracket="losers", last_prob=0.1384, title_prob=0.0)
        sw = []
        if kind == "toilet":
            sw = [{"week": 15, "round": 1, "p_play": 1.0, "win_prob": 0.48, "p_title_game": 0.0, "p_last_game": 0.5, "title_if_win": 0.0,
                   "title_if_lose": 0.0, "last_if_win": 0.0, "last_if_lose": 0.1667, "opponent": 10, "opponent_name": names[10]},
                  {"week": 16, "round": 2, "p_play": 0.8, "win_prob": 0.5, "p_title_game": 0.0, "p_last_game": 0.5, "title_if_win": 0.0,
                   "title_if_lose": 0.0, "last_if_win": 0.05, "last_if_lose": 0.2, "opponent": None, "opponent_name": None}]
        elif kind == "winners":
            sw = [{"week": 15, "round": 1, "p_play": 1.0, "win_prob": 0.46, "p_title_game": 0.0, "p_last_game": 0.0, "title_if_win": 0.27,
                   "title_if_lose": 0.0, "last_if_win": 0.0, "last_if_lose": 0.0, "opponent": 5, "opponent_name": names[5]}]
        elif kind == "bye":
            sw = [{"week": 15, "round": 1, "p_play": 0.0, "win_prob": 0.5, "p_title_game": 0.0, "p_last_game": 0.0, "title_if_win": 0.0,
                   "title_if_lose": 0.0, "last_if_win": 0.1, "last_if_lose": 0.1, "opponent": None, "opponent_name": None}]
        b["league_odds"] = {"week": week, "teams": teams, "swing": [], "playoff_swing": sw, "path": None, "bracket": True,
                            "toilet_bowl": [], "n": 10000, "seed": 7, "tau": 12, "playoff_teams": 6, "playoff_week_start": 15,
                            "last_week": 17, "median_game": True}
        # Weeks the team does not play (build: future.no_game, coming.no_game).
        why = {"bye": "Bye in the toilet bowl", "out": "No game: your season is over"}
        fw = (b.get("future") or {}).get("weeks") or []
        coming = dict(b.get("coming") or {})
        cw = [w for w in coming.get("weeks", [])]
        if kind == "place":      # Week 16 is a place game, Week 17 no game at all
            b["future"] = {"from_week": week, "weeks": [{**fw[0], "week": 17}][:0], "no_game": [{"week": 17, "why": "No game: your season is over"}], "path": None, "note": "x"}
            coming["weeks"] = [{**cw[0], "week": 16}]
            coming["no_game"] = [{"week": 17, "why": "No game: your season is over"}]
        elif kind == "out":
            b["future"] = None
            coming["weeks"] = []
            coming["no_game"] = [{"week": 17, "why": "No game: your season is over"}]
        elif kind == "bye":
            b["future"] = {"from_week": week, "weeks": [{**fw[0], "week": 16}], "path": None, "note": "x"}
            coming["weeks"] = [{**cw[0], "week": 15}, {**cw[0], "week": 16}]
        else:
            b["future"] = {"from_week": week, "weeks": [{**fw[0], "week": week + 1}] if week < 17 else [], "path": None, "note": "x"}
            coming["weeks"] = [{**cw[0], "week": week}]
        if coming.get("no_game"):      # the build lists no opponent for a week with no game
            gone = {x["week"] for x in coming["no_game"]}
            coming["playoffs"] = [{**r, "opps": [o for o in r.get("opps", []) if o["week"] not in gone]} for r in coming.get("playoffs", [])]
        coming["summary"] = {"out": "No game for you from here"}.get(kind, "Week %d: nothing short" % week)
        b["coming"] = coming
        why = {"bye": "Bye in the toilet bowl", "out": "No game: your season is over"}
        # Suggestions the build writes for the state (suggestions.py): one line on a week with no game.
        if st[0] in ("bye", "out"):
            b["suggestions"]["week"] = [{"text": "No game this week", "why": why[kind] + "; your lineup doesn't count this week",
                                         "priority": 1, "kind": "no_game"}]
            b["late_swap"] = []
        else:
            b["suggestions"]["week"] = []
        # League: the build's line for the playoff weeks (suggestions.bracket_odds_item), which the card also says.
        import suggestions as SG
        b["suggestions"]["league"] = SG.league_odds(b)
        # Waivers: the plan's no_stakes decision (stakes.no_stakes) on a bye, the season over or a place game.
        plan = (b.get("waivers") or {}).get("plan")
        if plan and kind in ("bye", "out", "place"):
            plan["decided"], plan["steps"] = "no_stakes", []
            plan["decided_why"] = {"bye": why["bye"][0].lower() + why["bye"][1:], "out": "no game: your season is over",
                                   "place": "your Week 16 game is the 5th-place game: it decides none of your goals"}[kind]
            plan["not_needed"] = []
        # Wrap: a bye week has no result.
        if kind == "after_bye":
            b["wrap"] = {"week": 15, "lineup": {"started_points": 101.2, "opponent": None, "opponent_points": None, "result": None,
                                                "left_on_bench": 4.1, "best_points": 110.0, "board_points": 100.0, "board_projected": 99.0,
                                                "started_projected": 98.0}, "players": [], "scenarios": []}
        return b

    def test_playoff_boards_render(self):
        """A winners-bracket team, a toilet-bowl team, a bye, a place game, the final, an opponent not set and an
        eliminated team: no JS error, the League view stays, the card or label for the state, no lineup advice on a
        week with no game, and every existing page rule (44px, no sideways scroll, no Sleeper numbers)."""
        cases = {
            "winners": {"text": {"#week #bracket-label": ["Playoffs, round 1"],
                                 "#league #bracket-odds": ["Title odds", "Chance to win the title"],
                                 "#league #week-line": ["Win and the title"]},
                        "views": [["league", ["Title odds"]]], "notext": {"#league": ["Your path to the playoffs", "Bye"]}},
            "toilet": {"text": {"#week #bracket-label": ["Toilet bowl, round 1"],
                                "#league #week-line": ["Win and you can't finish last", "lose and last place is about 1 in 6"],
                                "#league #bracket-odds": ["Last place", "Toilet bowl"]},
                       "views": [["league", ["Last place"]]], "notext": {"#league": ["Your path to the playoffs"]}},
            "bye": {"text": {"#week #no-game": ["Bye this week", "Next game: Week 16, toilet bowl, round 2"]},
                    "count": {"#week #no-game": 1, "#week #compare": 0, "#week #late-swap": 0}},
            "after_bye": {"text": {"#week #bracket-label": ["Toilet bowl, round 2"], "#wrap #wrap-head": ["Bye week", "no result to review"]},
                          "views": [["wrap", ["Bye week"]]]},
            "place": {"text": {"#week #bracket-label": ["5th-place game"],
                               "#coming [data-nogame='17']": ["No game: your season is over"]}},
            "title": {"text": {"#week #bracket-label": ["Title game"]}},
            "tbd": {"text": {"#week #no-game": ["Opponent not set yet", "Week 15"]}, "count": {"#week #compare": 1}},
            "out": {"text": {"#week #no-game": ["Your season is over", "next season's keepers"],
                             "#coming [data-nogame='17']": ["No game: your season is over"]},
                    "count": {"#week #compare": 0}},
        }
        for kind, expect in cases.items():
            with self.subTest(kind):
                b = self.playoff_board(kind)
                self.render(b, f"playoffs: {kind}", expect)

    def test_playoff_later_week_with_same_rounded_odds(self):
        """League tab repeated odds (owner, 17 Dec 2026): a winners-bracket team whose Week 16 row in "Each week on
        its own" rounds to this week's title odds (19% with a win, 0% with a loss; team 2's live board) is not a
        repeat: the card's week line says Week 15 once, the fold says Week 16 only, and the page passes the smoke
        test. Week 15's own row in the fold would still fail it."""
        b = self.playoff_board("winners")
        sw = b["league_odds"]["playoff_swing"]
        sw[0].update(title_if_win=0.1916, title_if_lose=0.0, win_prob=0.445)
        sw.append({**sw[0], "week": 16, "round": 2, "title_if_win": 0.1938, "opponent": None, "opponent_name": None})
        self.render(b, "playoffs: later week same odds",
                    {"text": {"#league #week-line": ["Win and the title is about 1 in 5"],
                              "#league details.fold": ["Week 16", "the title 19% with a win, 0% with a loss"]},
                     "notext": {"#league details.fold": ["Week 15"]}})

    def test_playoff_future_lineups_list_no_game_weeks(self):
        b = self.playoff_board("place")
        self.assertTrue(b["future"].get("no_game"))
        self.render(b, "playoffs: future no_game", {"text": {"#coming": ["W17", "No game: your season is over"]}})

    def test_playoff_waivers_say_why_no_moves(self):
        for kind in ("bye", "out", "place"):
            with self.subTest(kind):
                b = self.playoff_board(kind)
                self.assertEqual(b["waivers"]["plan"]["decided"], "no_stakes")
                self.render(b, f"playoffs waivers: {kind}", {"text": {"#waivers #decided": ["No moves needed this week"]}})

    def test_playoff_picker_records_come_from_teams_json(self):
        """With no league odds at all (Week 15 before Sleeper scores round 1), the picker still has records."""
        owner, files = self.league_site()
        owner.pop("league_odds", None)
        for rel, o in files.items():
            if rel.startswith("boards/"):
                o.pop("league_odds", None)
        for row in files["teams.json"]["teams"]:
            row["record"] = f"{14 - row['roster_id'] // 2}–{row['roster_id'] // 2}"
        self.render(owner, "playoffs: picker records", {"multi": self.multi_expect(owner, files)}, files)

    @on_purpose
    def test_playoff_rules_are_load_bearing(self):
        """Each playoff rule fails the smoke test when broken on purpose."""
        def broken(label, kind, page, why):
            out = self.run_smoke(self.playoff_board(kind), f"break: {label}", {}, page=page)
            self.assertNotEqual(out.returncode, 0, f"{label}: the smoke test passed with the rule broken")
            if why:
                self.assertIn(why, out.stdout + out.stderr, label)
        broken("league hidden", "toilet", lambda h: h.replace("function renderLeague(L, b) {", "function renderLeague(L, b) {\n  if (L && L.bracket) L = null;", 1),
               None)      # the smoke test cannot even open the hidden view: it times out on the click
        broken("no bye card", "bye", lambda h: h.replace("function noGameCard(b) {", "function noGameCard(b) {\n  return \"\";", 1), "no card for a week with no game")
        broken("lineup on a bye", "bye", lambda h: h.replace("noGameWeek(b) ? noGameCard(b)\n", "false ? noGameCard(b)\n", 1),
               "lineup or lineup advice shown on a week with no game")
        broken("no label", "toilet", lambda h: h.replace("const L = bracketLabel(n); return L ?", "const L = null; return L ?", 1), "no label saying which bracket")
        broken("playoff columns", "toilet", lambda h: h.replace("if (L.bracket) return bracketOdds(L, b);", "", 1), "columns shown once seeding is fixed")
        broken("menu line", "toilet", lambda h: h.replace('`last place ${pOdds(me.last_prob || 0)}`', '"playoffs 0%"', 1), "the League menu line reads")
        broken("future no_game", "place", lambda h: h.replace("const NG = ((F && F.no_game)", "const NG = ((null && F.no_game)", 1), "no-game Week 17")
        broken("coming no_game", "out", lambda h: h.replace("data-nogame=", "data-nogam=", 2), "doesn't list Week 17 as no game")
        broken("league suggestion repeats the card", "toilet", lambda h: h.replace('league: ["#bracket-odds"', 'league: ["#nothing"', 1),
               "a suggestion repeats the card's odds")
        broken("no-game suggestion repeats the card", "bye", lambda h: h.replace('week: ["#no-game"', 'week: ["#nothing"', 1), "said twice")
        # This week has no Future weeks block (owner, 24 Dec 2026); one back on a season-over week that repeats the card fails.
        broken("season over, Future weeks line repeats the card", "out", lambda h: h.replace(
            "noGameWeek(b) ? noGameCard(b)\n",
            'noGameWeek(b) ? noGameCard(b) + `<section class="card"><div class="ch"><h2>Future weeks</h2></div><div class="flag good">Your season is over.</div></section>`\n', 1),
            "said twice")
        broken("fold repeats this week's line", "toilet", lambda h: h.replace("!(sentence && wk && x.week === wk.week)", "true", 1),
               "appear again under the card's week line")
        broken("bye wrap", "after_bye", lambda h: h.replace("if (wrapBye(w, b)) return", "if (false) return", 1), "doesn't say \"Bye week\"")
        broken("no_stakes line", "bye", lambda h: h.replace('P.decided === "no_stakes" ? "No moves needed this week" : ', "", 1), "the no-stakes line reads")

    def test_live_board_if_built(self):
        live = ROOT / "data" / "board.json"
        if not live.exists():
            self.skipTest("no data/board.json built")
        self.render(json.loads(live.read_text()), "live")


if __name__ == "__main__":
    unittest.main()
