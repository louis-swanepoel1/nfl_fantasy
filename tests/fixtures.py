"""A small synthetic league for offline tests: no network, same result every run.

Four teams (AAA, BBB, CCC, DDD), 2026 Weeks 1-4 played, Week 5 is the target.
My roster (id 1) is built so each rule has something to catch:
  - Ace (AAA WR1), Deuce (AAA WR2, left Week 2 hurt, missed Week 3), Trey (AAA WR3
    on an 8-point favourite: volume risk), Tight (AAA TE), Runner (AAA RB)
  - Quest (BBB WR, questionable, Sunday 13:00), Late (CCC RB, Monday night)
  - Rookie (DDD WR, only one 2026 game: last season fills his window)
  - Hurt (DDD WR, Out), Kick (AAA K), defense AAA
AAA is on bye in Week 14 (Ace, Trey and Tight share it).
"""
from __future__ import annotations

import copy
from datetime import datetime, timedelta, timezone

from model import Inputs

SEASON, WEEK = 2026, 5
TEAMS = ["AAA", "BBB", "CCC", "DDD"]

SCORING = {
    "rec": 1.0, "rec_yd": 0.1, "rec_td": 6.0, "rush_yd": 0.1, "rush_td": 6.0, "pass_yd": 0.04,
    "pass_td": 4.0, "pass_int": -2.0, "fum_lost": -2.0, "kr_yd": 1 / 15, "pr_yd": 1 / 15, "st_td": 6.0,
    "fgm_0_19": 3.0, "fgm_20_29": 3.0, "fgm_30_39": 3.0, "fgm_40_49": 4.0, "fgm_50p": 5.0,
    "fgmiss": -1.0, "xpm": 1.0, "xpmiss": -1.0,
    "sack": 1.0, "int": 2.0, "fum_rec": 2.0, "ff": 1.0, "def_td": 6.0, "def_st_td": 6.0, "safe": 2.0,
    "blk_kick": 3.0, "pts_allow_0": 10.0, "pts_allow_1_6": 8.0, "pts_allow_7_13": 6.0,
    "pts_allow_14_20": 2.0, "pts_allow_21_27": 0.0, "pts_allow_28_34": -2.0, "pts_allow_35p": -4.0,
    "yds_allow_0_100": 10.0,
}
LEAGUE = {
    "name": "Fixture League", "season": str(SEASON),
    "roster_positions": ["QB", "RB", "WR", "WR", "TE", "FLEX", "FLEX", "K", "DEF", "BN", "BN", "BN", "BN"],
    "scoring_settings": SCORING,
    "settings": {"waiver_budget": 250, "daily_waivers_hour": 7, "waiver_clear_days": 1, "waiver_type": 2},
}

# Sleeper-style players: id -> record
PLAYERS = {
    "1": ("Ace Alpha", "WR", "AAA"), "2": ("Deuce Bravo", "WR", "AAA"), "3": ("Trey Charlie", "WR", "AAA"),
    "4": ("Tight Delta", "TE", "AAA"), "5": ("Runner Echo", "RB", "AAA"), "6": ("Quest Foxtrot", "WR", "BBB"),
    "7": ("Late Golf", "RB", "CCC"), "8": ("Rookie Hotel Jr.", "WR", "DDD"), "9": ("Hurt India", "WR", "DDD"),
    "10": ("Kick Juliet", "K", "AAA"), "11": ("Signal Kilo", "QB", "AAA"),
    # free agents
    "20": ("Free Lima", "WR", "BBB"), "21": ("Free Mike", "RB", "CCC"), "22": ("Foot November", "K", "BBB"),
    "23": ("Bench Oscar", "WR", "CCC"),
}
MY_ROSTER = ["11", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "AAA"]
GSIS = {pid: f"00-00{int(pid):05d}" for pid in PLAYERS}

# Per-player weekly (targets, carries, snap pct, kick-return yards); None = didn't play
USAGE = {
    "1": [(10, 0, .95, 0), (11, 0, .96, 0), (12, 0, .94, 0), (10, 0, .95, 0)],
    "2": [(7, 0, .90, 0), (2, 0, .30, 0), None, (7, 0, .88, 0)],
    "3": [(3, 0, .55, 0), (4, 1, .60, 0), (5, 0, .62, 0), (3, 0, .58, 0)],
    "4": [(5, 0, .80, 0), (6, 0, .82, 0), (5, 0, .79, 0), (6, 0, .81, 0)],
    "5": [(3, 18, .70, 0), (4, 20, .72, 0), (2, 17, .69, 0), (3, 19, .71, 0)],
    "6": [(8, 0, .90, 0), (7, 0, .88, 0), (9, 0, .91, 0), (8, 0, .90, 0)],
    "7": [(2, 14, .60, 0), (3, 15, .61, 0), (2, 13, .58, 0), (3, 16, .62, 0)],
    "8": [None, None, None, (6, 0, .80, 0)],
    "9": [(6, 0, .85, 0), (5, 0, .80, 0), (6, 0, .84, 0), (5, 0, .82, 0)],
    "20": [(7, 0, .85, 60), (8, 0, .86, 45), (7, 0, .84, 50), (9, 0, .88, 55)],
    "21": [(3, 12, .55, 0), (2, 13, .56, 0), (3, 14, .57, 0), (2, 12, .55, 0)],
    "23": [(1, 0, .30, 0), (2, 0, .32, 0), (1, 0, .31, 0), (1, 0, .30, 0)],
}
TEAM_ATT = {"AAA": [34, 36, 46, 35], "BBB": [33, 32, 34, 35], "CCC": [30, 31, 29, 32], "DDD": [36, 35, 37, 34]}


def _ko(day: datetime, weekday: str, time: str) -> tuple[str, str, str]:
    return day.strftime("%Y-%m-%d"), weekday, time


def schedule() -> list[dict]:
    rows = []
    base = datetime(2026, 9, 13)  # a Sunday
    for season in (2025, 2026):
        start = base if season == 2026 else datetime(2025, 9, 14)
        for wk in range(1, 18):
            sunday = start + timedelta(weeks=wk - 1)
            games = [("BBB", "AAA", "Sunday", "13:00", sunday), ("DDD", "CCC", "Monday", "20:15", sunday + timedelta(days=1))]
            if wk == 14:  # AAA and BBB on bye
                games = [games[1]]
            for away, home, wd, tm, day in games:
                played = season == 2025 or wk < WEEK
                lines = played or wk == WEEK
                rows.append({
                    "game_id": f"{season}_{wk:02d}_{away}_{home}", "season": str(season), "game_type": "REG",
                    "week": str(wk), "gameday": day.strftime("%Y-%m-%d"), "weekday": wd, "gametime": tm,
                    "away_team": away, "home_team": home,
                    "away_score": "17" if played else "", "home_score": "27" if played else "",
                    "spread_line": ("8" if home == "AAA" else "-3") if lines else "",
                    "total_line": "48" if lines else "", "roof": "dome" if home == "AAA" else "outdoors",
                })
    return rows


def _opp(team: str) -> str:
    return {"AAA": "BBB", "BBB": "AAA", "CCC": "DDD", "DDD": "CCC"}[team]


def _stat_row(season, wk, pid, team, tgts, cars, ret):
    name, pos, _ = PLAYERS[pid]
    rec = round(tgts * 0.65)
    return {
        "player_id": GSIS[pid], "player_display_name": name.replace(" Jr.", ""), "position": pos,
        "season": str(season), "week": str(wk), "season_type": "REG", "game_id": f"{season}_{wk:02d}",
        "team": team, "opponent_team": _opp(team), "attempts": "0", "completions": "0",
        "passing_yards": "0", "passing_tds": "0", "passing_interceptions": "0", "passing_2pt_conversions": "0",
        "carries": str(cars), "rushing_yards": str(cars * 4), "rushing_tds": "1" if cars > 15 else "0",
        "rushing_2pt_conversions": "0", "receptions": str(rec), "targets": str(tgts),
        "receiving_yards": str(rec * 11), "receiving_tds": "1" if tgts >= 10 else "0",
        "receiving_2pt_conversions": "0", "target_share": "", "fumbles_lost_total": "0",
        "punt_return_yards": "0", "kickoff_return_yards": str(ret), "special_teams_tds": "0",
        "fantasy_points_ppr": "0", "fg_att": "0", "fg_made_0_19": "0", "fg_made_20_29": "0",
        "fg_made_30_39": "0", "fg_made_40_49": "0", "fg_made_50_59": "0", "fg_made_60_": "0",
        "fg_missed": "0", "pat_made": "0", "pat_missed": "0",
    }


def _kicker_row(season, wk, pid, team):
    r = _stat_row(season, wk, pid, team, 0, 0, 0)
    r.update({"fg_att": "3", "fg_made_30_39": "1", "fg_made_40_49": "1", "fg_made_50_59": "1",
              "fg_missed": "0", "pat_made": "3"})
    return r


def season_data(season: int, weeks: range):
    pw, tw, sn, inj = [], [], [], []
    for wk in weeks:
        for team in TEAMS:
            if season == 2026 and wk == 14 and team in ("AAA", "BBB"):
                continue
            idx = (wk - 1) % 4
            att = TEAM_ATT[team][idx] if season == 2026 else 34
            team_tgts = 0
            team_car = 0
            for pid, use in USAGE.items():
                if PLAYERS[pid][2] != team:
                    continue
                u = use[idx] if season == 2026 else (use[idx] or use[0] or (5, 0, .8, 0))
                if u is None:
                    continue
                if season == 2025 and pid == "8":
                    u = (5, 0, .80, 0)  # the rookie played college... pretend 2025 snaps exist
                tg, ca, snap, ret = u
                pw.append(_stat_row(season, wk, pid, team, tg, ca, ret))
                sn.append({"game_type": "REG", "week": str(wk), "player": PLAYERS[pid][0].replace(" Jr.", ""),
                           "team": team, "position": PLAYERS[pid][1], "offense_pct": str(snap)})
                team_tgts += tg
                team_car += ca
            if team == "AAA":
                pw.append(_kicker_row(season, wk, "10", "AAA"))
            if team == "BBB":
                pw.append(_kicker_row(season, wk, "22", "BBB"))
            team_tgts = max(team_tgts, att - 2)
            tw.append({
                "season": str(season), "week": str(wk), "team": team, "season_type": "REG",
                "opponent_team": _opp(team), "attempts": str(att), "targets": str(team_tgts),
                "carries": str(max(team_car, 22)), "passing_yards": "240", "rushing_yards": "110",
                "sacks_suffered": "2", "def_sacks": "3", "def_interceptions": "1", "fumble_recovery_opp": "1",
                "def_fumbles_forced": "1", "def_tds": "0", "special_teams_tds": "0", "def_safeties": "0",
                "def_punt_blocks": "0", "def_fg_blocks": "0", "def_pat_blocks": "0", "fg_made": "2", "fg_att": "3",
            })
    if season == 2026:
        inj.append({"season": "2026", "week": "3", "team": "AAA", "gsis_id": GSIS["2"], "full_name": "Deuce Bravo",
                    "position": "WR", "report_primary_injury": "Hamstring", "report_status": "Questionable",
                    "practice_status": "Limited"})
    return pw, tw, sn, inj


def sleeper_players() -> dict:
    out = {}
    for pid, (name, pos, team) in PLAYERS.items():
        first, last = name.split(" ", 1)
        out[pid] = {"player_id": pid, "full_name": name, "first_name": first, "last_name": last,
                    "position": pos, "team": team, "status": "Active", "injury_status": None,
                    "injury_body_part": None}
    out["6"].update(injury_status="Questionable", injury_body_part="Hamstring")
    out["9"].update(injury_status="Out", injury_body_part="Knee")
    for t in TEAMS:
        out[t] = {"player_id": t, "position": "DEF", "team": t, "first_name": t.title(), "last_name": "Defense"}
    return out


def waiver_context(now: datetime) -> dict:
    # Waivers processed on the last three Wednesdays at 07:06 Pacific (14:06 UTC in PDT, 15:06 in PST)
    runs = [now - timedelta(days=d) for d in (2, 9, 16)]  # now is a Friday: these are Wednesdays
    tx = []
    for i, r in enumerate(runs):
        ms = int(r.replace(hour=14, minute=6, second=0, microsecond=0).timestamp() * 1000)
        tx.append({"type": "waiver", "status": "complete", "roster_ids": [2], "adds": {"23": 2},
                   "drops": None, "settings": {"waiver_bid": 5 + i}, "status_updated": ms, "leg": WEEK - 1 - i,
                   "created": ms - 3600000})
    rosters = [
        {"roster_id": 1, "owner_id": "u1", "players": MY_ROSTER, "starters": [], "reserve": [],
         "settings": {"waiver_budget_used": 202, "waiver_position": 3}},
        {"roster_id": 2, "owner_id": "u2", "players": ["BBB", "CCC"], "starters": [], "reserve": [],
         "settings": {"waiver_budget_used": 25, "waiver_position": 1}},
    ]
    users = [{"user_id": "u1", "display_name": "me", "metadata": {"team_name": "Questionable at Best"}},
             {"user_id": "u2", "display_name": "rival", "metadata": {"team_name": "Rivals"}}]
    history = []
    for season in (2025, 2026):
        for wk in range(2, 5):
            for pid, bid in (("20", 12), ("21", 8), ("22", 0)):
                history.append({"season": season, "leg": wk, "player_id": pid, "roster_id": 2, "bid": bid,
                                "processed": int((now - timedelta(days=40 - wk)).timestamp() * 1000)})
    return {"rosters": rosters, "users": users, "transactions": tx, "history": history}


def inputs(week: int = WEEK, with_waivers: bool = True) -> Inputs:
    sched = schedule()
    now = datetime(2026, 10, 9, 12, 0, tzinfo=timezone.utc)  # Friday before Week 5
    pw, tw, sn, inj = season_data(2026, range(1, WEEK))
    hp, ht, hs, hi = season_data(2025, range(1, 18))
    # Starters in roster_positions order: QB RB WR WR TE FLEX FLEX K DEF
    starters = ["11", "5", "1", "6", "4", "3", "7", "10", "AAA"]
    inp = Inputs(
        season=SEASON, week=week, league=copy.deepcopy(LEAGUE), roster_name="Questionable at Best", roster_id=1,
        roster_players=list(MY_ROSTER), starters=starters, reserve=[], sleeper_players=sleeper_players(),
        player_weeks=pw, team_weeks=tw, snaps=sn, injuries=inj, schedule=sched, injury_source="sleeper",
        history={2025: {"player_weeks": hp, "team_weeks": ht, "snaps": hs, "injuries": hi}}, now=now,
    )
    if with_waivers:
        inp.waiver = waiver_context(now)
    return inp


RIVAL_ROSTER = ["21", "23", "22", "BBB", "CCC"]   # roster 2 ("Rivals"); "20" stays a free agent


def league_inputs() -> Inputs:
    """Two teams with their own players, for every member's board (scripts/league_boards.py):
    roster 1 (the owner, "Questionable at Best") and roster 2 ("Rivals")."""
    inp = inputs()
    r2 = next(r for r in inp.waiver["rosters"] if r["roster_id"] == 2)
    r2.update(players=list(RIVAL_ROSTER), starters=["0", "21", "23", "0", "0", "0", "0", "22", "BBB"])
    inp.rosters = inp.waiver["rosters"]
    inp.users = inp.waiver["users"]
    inp.team_names = {1: "Questionable at Best", 2: "Rivals"}
    return inp


# ---- bid_value: a small roster with weekly projections ---------------------
BID_SLOTS = ["QB", "RB", "WR", "WR", "TE", "FLEX", "FLEX", "K", "DEF"]


def bid_roster(week: int = 12, rb_out: bool = False, deep: bool = False) -> list[dict]:
    """My roster for bid_value (Weeks week..17): a full lineup with a weak flex
    (6-7 a week) unless deep (every starter 16+ and 9.5-point backups, so a
    10-point pickup sits).
    rb_out: both backs out this week and next (the injury crisis: no legal RB)."""
    flex = 16.0 if deep else 6.0
    base = [("q", "QB", 20.0), ("r1", "RB", 14.0 if not deep else 18.0), ("r2", "RB", flex + 1),
            ("w1", "WR", 15.0 if not deep else 18.0), ("w2", "WR", 15.0 if not deep else 18.0),
            ("w3", "WR", flex), ("t1", "TE", 9.0), ("k", "K", 8.0), ("d", "DEF", 7.0), ("b1", "WR", 4.0)]
    if deep:  # and depth behind them
        base += [("b2", "RB", 9.5), ("b3", "WR", 9.5)]
    out = []
    for pid, pos, pts in base:
        weekly = {w: pts for w in range(week, 18)}
        if rb_out and pos == "RB":
            weekly[week] = weekly[week + 1] = 0.0
        out.append({"id": pid, "pos": pos, "weekly": weekly})
    return out


def bid_cand(pid: str = "c", pos: str = "RB", pts: float = 12.0, week: int = 12) -> dict:
    return {"id": pid, "pos": pos, "weekly": {w: pts for w in range(week, 18)}}


def if_plays_ros(ros):
    """A card's rest of season as it was before the delivery factor (waivers.delivered): the
    invariant "a healthy card is Ctx.ros_live's answer" holds for these if-plays weeks."""
    if not ros or "delivery" not in ros:
        return ros
    out = {k: v for k, v in ros.items() if k not in ("delivery", "weekly_if_plays", "value_if_plays", "playoff_avg_if_plays")}
    out.update(weekly=ros["weekly_if_plays"], value=ros["value_if_plays"], playoff_avg=ros["playoff_avg_if_plays"])
    return out


def rb21_starts_once(wk: int = WEEK):
    """Real start weeks for the healthy free-agent back "21" (owner, 11 Dec 2026: a waiver row lists
    only when he'd play for me; simulated injury depth counts nothing): my RBs "5" and "7" out three
    and four weeks out (12 Dec 2026: "5" alone gave "21" 0.47 a weighted week, under the per-week bar;
    with "7" too he starts that week and Week 14, 0.90 a week; 23 Dec 2026: the Best adds list bar is
    waivers.LIST_BAR, 1.0 a week, so a second missed week gives him three starts and lists him; past
    week + 2, so he is an ordinary row, not a stand-out stash (waivers.stash_next)), and
    three weak waiver backs (2 a week) so DropCost's floor (the 4th-best free agent) is under him.
    Nothing about "20" changes. A context manager: build the board inside it."""
    import contextlib
    from unittest import mock

    import model
    real = model.Ctx.ros_live
    pool = {q: (f"Pool Back{q}", "RB", "CCC") for q in ("401", "402", "403")}

    def ros_live(self, pid, sp=None, wk_=None):
        if pid in pool:
            wkly = {w: 2.0 for w in range(self.inp.week if wk_ is None else wk_, 18)}
            return {**self.ros(wkly), "weekly": wkly, "byes": []}
        r = real(self, pid, sp, wk_)
        if pid in ("5", "7") and r:
            wkly = {**r["weekly"], wk + 3: None, wk + 4: None}
            r = {**r, **self.ros(wkly), "weekly": wkly}
        return r
    stack = contextlib.ExitStack()
    stack.enter_context(mock.patch.object(model.Ctx, "ros_live", ros_live))
    stack.enter_context(mock.patch.dict(PLAYERS, pool))
    stack.enter_context(mock.patch.dict(USAGE, {q: USAGE["21"] for q in pool}))
    stack.enter_context(mock.patch.dict(GSIS, {q: f"00-00{int(q):05d}" for q in pool}))
    return stack
