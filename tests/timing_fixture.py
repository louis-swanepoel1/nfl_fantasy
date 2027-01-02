"""The week-timing fixture (week timing audit J8/J9): one board per build moment, with every kind of line the
audit found stale after a game: my starters and bench, an opponent starter, a waiver add, a drop candidate, a
gamble, a hold, a K/DEF row with a DEF card for this week and one for next, and suggestions of each expiry kind.

Timeline (UTC, Week 5 of the fixture league):
    Oct 11 09:30  EEE (the opponent's QB; a London game)     Oct 13 00:15  CCC, DDD (Monday night)
    Oct 11 17:00  AAA, BBB (my early games)                  final = kickoff + 4 h

Moments the page is read at (`MOMENTS`): before the first kickoff, mid-slate (only the opponent's game played),
mid-slate (my early games on), a stale board read after Sunday, after the last game, after the roll.
`board("pre")` is built Friday Oct 9 12:00; `board("live")` is built mid-slate at Oct 11 19:00 (my early games on,
one starter with no score yet).
"""
import copy
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import fixtures  # noqa: E402
import suggestions as SG  # noqa: E402
from model import build_board  # noqa: E402

UTC = timezone.utc
Z = lambda s: s  # noqa: E731  (ISO strings are written out)
EEE = "2026-10-11T09:30:00Z"
EARLY = "2026-10-11T17:00:00Z"
MNF = "2026-10-13T00:15:00Z"

MOMENTS = [
    {"name": "m1_before_first_kickoff", "now": "2026-10-10T12:00:00Z"},
    {"name": "m2_opponent_played", "now": "2026-10-11T14:00:00Z", "noHero": ["Favoured", "Underdog"]},
    {"name": "m3_mid_slate", "now": "2026-10-11T19:00:00Z"},
    {"name": "m4_stale_read_after_sunday", "now": "2026-10-12T12:00:00Z"},
    {"name": "m5_after_last_game", "now": "2026-10-13T05:00:00Z", "hero": ["vs Opponent", "Week over"], "shots": ["week", "waivers"]},
    {"name": "m6_after_the_roll", "now": "2026-10-15T12:00:00Z", "hero": ["Week over"]},
]

# Stale final (owner, 25 Dec 2026: a board built mid PHI-HOU showed Smith's 1.9 as "Final", real 7.4): `board("midgame")`
# is built Sun Oct 11 21:10, after the early games went final (AAA rows: game_state "final") and while a late game
# (BBB, moved to 20:25) was on (game_state "live", a score so far). It is read after that late game is over by the
# clock: the late row says "As of <build time>", never "Final"; the early rows the build saw final say "Final".
LATE = "2026-10-11T20:25:00Z"
MIDGAME_BUILT = "2026-10-11T21:10:00Z"
MIDGAME_MOMENTS = [{"name": "m7_built_midgame_read_after", "now": "2026-10-12T00:30:00Z"}] + \
    [m for m in MOMENTS if m["now"] >= "2026-10-12T00:30:00Z"]

# Confirmed final (owner, 25 Dec 2026, a game longer than 4 h): `board("unconfirmed")` is built at BBB's kickoff + 4 h 08
# (Oct 12 00:33) while Sleeper's feed still calls BBB's game not complete: its rows stay game_state "live" and
# board.clock.unconfirmed names BBB. Read at kickoff + 4 h 20 and later, past the page's 4 h clock: "As of <build
# time>", never "Final".
UNCONFIRMED_BUILT = "2026-10-12T00:33:00Z"
# Final follow-up R3 (issue 7): the page's own clock holds BBB's game "live" until kickoff + game_length_h +
# confirm_wait_h (7 h, Oct 12 03:25): Start/Sit stays on this week's game ("Game on", never "at the last update"),
# the row says "Live", nothing reads it over; from 7 h 00 the clock rules ("As of <build time>", never "Final").
UNCONFIRMED_HELD = [{"name": "m8_unconfirmed_long_game", "now": "2026-10-12T00:45:00Z"},     # 4 h 20
                    {"name": "m8b_unconfirmed_5h30", "now": "2026-10-12T01:55:00Z"},
                    {"name": "m8c_unconfirmed_6h59", "now": "2026-10-12T03:24:00Z"}]
UNCONFIRMED_MOMENTS = UNCONFIRMED_HELD + [{"name": "m8d_unconfirmed_7h00_clock_rules", "now": "2026-10-12T03:25:00Z"}] + \
    [m for m in MOMENTS if m["now"] >= "2026-10-12T03:25:00Z"]


def _items(*xs):
    return [x for x in xs]


def board(kind: str = "pre") -> dict:
    """kind: "pre" (built Fri Oct 9 12:00, nothing played), "live" (built Sun Oct 11 19:00, my early games on) or
    "midgame" (built Sun Oct 11 21:10: the early games final, BBB's late game on; no live wrap, so the Wrap view
    shows its "so far" table)."""
    if kind == "unconfirmed":
        b = board("midgame")
        b["generated_at"] = b["clock"]["built"] = UNCONFIRMED_BUILT
        b["clock"].update({"confirm_wait_h": 3.0, "feed": "sleeper", "confirmed": ["AAA"], "unconfirmed": ["BBB"],
                           "clock_final": []})
        # Start/Sit as the build writes it at 4 h 08 (scripts/start_sit.py): BBB's game at its late kickoff, his
        # locked row live with points so far and a next-week number (nx) the page moves to once the game is over.
        S = b["start_sit"]
        S["g"]["BBB"] = {**S["g"]["BBB"], "ko": LATE}
        for r in S["rows"]:
            p = next((x for x in b["players"] if str(x["id"]) == str(r["id"])), None)
            if r.get("t") == "BBB" and p and p.get("locked"):
                r.update(lk=1, gs="live", pts=p.get("actual_pts"), v=round(p.get("exp_pts") or 9.0, 1), x=0, pp=1,
                         nx={"v": 8.8, "h": 8.8, "pp": 1, "r": [2.0, 8.0, 16.0]})
                r.pop("why", None)
        return b
    if kind == "unconfirmed_old":
        # The same moment on a board from before the confirmed-final fields (no confirm_wait_h, no unconfirmed
        # list): the page's 4 h clock, exactly as before ("As of" from 4 h, Start/Sit on his next game).
        b = board("unconfirmed")
        for k in ("confirm_wait_h", "feed", "confirmed", "unconfirmed", "clock_final"):
            b["clock"].pop(k, None)
        return b
    if kind == "midgame":
        b = board("live")
        b["generated_at"] = b["clock"]["built"] = MIDGAME_BUILT
        b["clock"]["kickoffs"]["BBB"] = LATE
        for p in b["players"]:
            if p.get("team") == "AAA":
                p["game_state"] = "final"
            elif p.get("team") == "BBB":
                p["kickoff_utc"] = LATE
        b["wrap"].pop("live", None)
        return b
    b = build_board(fixtures.inputs())
    live = kind == "live"
    b["generated_at"] = "2026-10-11T19:00:00Z" if live else "2026-10-09T12:00:00Z"
    built = datetime.fromisoformat(b["generated_at"].replace("Z", "+00:00"))
    b["clock"] = {"built": b["generated_at"], "week": b["week"], "game_length_h": 4.0,
                  "kickoffs": {"AAA": EARLY, "BBB": EARLY, "CCC": MNF, "DDD": MNF, "EEE": EEE}, "last_kickoff": MNF}
    P = {p["id"]: p for p in b["players"]}
    for p in b["players"]:
        p["kickoff_utc"] = p.get("kickoff_utc") or (EARLY if p.get("team") in ("AAA", "BBB") else MNF)
    # The opponent: a QB whose game (EEE) is before mine, a WR on Monday night.
    b["matchup"] = {"opponent": "Opponent Squad", "opponent_roster_id": 4, "win_prob": 0.62, "my_mean": 112.0, "their_mean": 104.0,
                    "my_p10": 90.0, "my_p90": 135.0, "their_p10": 82.0, "their_p90": 128.0, "beat_median_prob": 0.57, "n": 20000,
                    "opponent_starters": [{"id": "o1", "pos": "QB", "team": "EEE"}, {"id": "o2", "pos": "WR", "team": "CCC"}]}
    if live:
        for p in b["players"]:
            if p["team"] in ("AAA", "BBB"):
                p["locked"], p["game_state"] = True, "live"
                p.pop("qb_matchup", None)
                p.pop("def_card", None)
                if p["id"] not in ("4",):                      # Tight Delta has no score yet (stats not in)
                    p["actual_pts"] = round((p.get("exp_pts") or 0) * 0.6, 2)
    # Waivers: a drop, a gamble and a hold, in the build's shape for each moment.
    W = b["waivers"]
    for d in W["drop_candidates"]:
        d["player_id"] = d.get("player_id") or "3"
        if live and P.get(str(d["player_id"]), {}).get("team") in ("AAA", "BBB"):
            d["this_week"], d["this_week_played"], d["value_from_week"], d["value_from"] = None, True, b["week"] + 1, round(d["ros"], 1)
            d["cost_wk"], d["cost_from"] = d.get("cost_wk") or 0.1, b["week"] + 1      # review L5: one week label
    played_fa = {"this_week": None, "this_week_played": True, "value_from_week": b["week"] + 1, "value_from": 6.1} if live else \
        {"this_week": 2.5, "this_week_played": False, "value_from_week": b["week"], "value_from": 2.5}
    W["spikes"] = [{"player_id": "30", "name": "Gamble Golf", "team": "AAA", "pos": "WR", "why": "A teammate is out.", "codes": ["mate_out"],
                    "rate": 0.4, "reasons": ["A core teammate is out."], "ros": 6.1, "kickoff_utc": EARLY, "is_target": False,
                    "availability": {"status": "free_agent", "clears_sast": None, "kickoff_utc": EARLY}, **played_fa}]
    held_ends = "2026-10-11T21:00:00Z"
    W["held"] = [{"player_id": "6", "name": "Foxtrot Quest", "pos": "WR", "ends_utc": held_ends,
                  "why": "AAA starts a new QB (Newguy Qb) this week: wait a game to see"}] if not live else []
    # K/DEF rows: a this-week matchup and its QB (valid until his game kicks off), and one valued from next week.
    for kd, team in (("defense", "AAA"), ("kicker", "AAA")):
        k = W[kd]
        base = copy.deepcopy((k.get("stream") or k.get("pivot") or [{}])[0])
        card = {"opp": "BBB", "opp_qb": {"name": "Joe Burrow", "sack_rate": 0.05, "int_rate": 0.02, "sack_pct": 50},
                "components": {"sacks": 2.1, "int": 0.6, "fum_rec": 0.4}, "opp_line": {"out": []}, "defense": {}} if kd == "defense" else None
        this = {**base, "player_id": f"{kd[0]}1", "name": f"Played {kd.title()}", "team": team, "opp": "BBB", "home": True, "opp_week": b["week"],
                "availability": {"status": "waivers", "clears_sast": "Wed 14 Oct 16:06", "kickoff_utc": EARLY},
                "this_week": None, "ros": 7.7, "playoff_avg": 7.0, "bid": {"suggested": 0, "likely": 0},
                # A listed row has a reason (owner, 1 Jan 2027: a reason-less K/DEF is named once as a Gamble, not listed).
                "add_reason": {"kind": "start_week", "text": "Starts over Mine", "to": "to start over Mine"}}
        nxt = {**this, "player_id": f"{kd[0]}2", "name": f"Later {kd.title()}", "opp": "CCC", "opp_week": b["week"] + 1,
               "ros_from_week": b["week"] + 1}
        if card:
            this["def_card"], this["def_card_week"] = card, b["week"]
            nxt["def_card"], nxt["def_card_week"] = {**card, "opp": "CCC", "opp_qb": {**card["opp_qb"], "name": "Next Week Qb"}}, b["week"] + 1
        if live:
            this.update(opp="CCC", opp_week=b["week"] + 1, ros_from_week=b["week"] + 1)
            if card:
                this["def_card"], this["def_card_week"] = nxt["def_card"], b["week"] + 1
        bye = {**nxt, "player_id": f"{kd[0]}3", "name": f"Bye {kd.title()}", "opp": None, "home": None}
        bye.pop("def_card", None)
        bye.pop("def_card_week", None)
        k["pivot"] = [this, nxt, bye]                          # review L4: a row whose first counted week is his bye
        if k.get("mine") and live:
            k["mine"].update(this_week_played=True, value_from_week=b["week"] + 1)
    # The suggestions, built by the build's own rules on this board, plus one of each kind of expiry the rules cover.
    b["suggestions"] = SG.suggestions(b, now=built)
    S = b["suggestions"]
    stash = {"text": "Stash Maye as a keeper; drop Charlie", "why": "4th-round keeper: 28% worth it.", "priority": 2, "kind": "keeper_stash",
             "expires_utc": None, "players": ["3", "20"]}
    S["waivers"] = [stash] + [x for x in S.get("waivers") or [] if x.get("kind") != "keeper_stash"]
    S["wrap"] = [{"text": "Week 4: 18.4 points left on your bench", "why": "Scored 100.1 to 88.0.", "priority": 2, "kind": "wrap_bench", "expires_utc": None},
                 {"text": "On watch: matchup at RB", "why": "+0.30% over 2021-26.", "priority": 3, "kind": "watch", "expires_utc": None}]
    # A wrap in the "week under way" shape, so its strip is held to the same rule.
    from test_page import live_wrap_block  # noqa: E402
    import json
    old = json.loads((ROOT / "tests" / "data" / "wrap_week10.json").read_text())
    b["wrap"] = {"season": 2026, "week": b["week"], "live": live_wrap_block(13), "prev": old}
    return b
