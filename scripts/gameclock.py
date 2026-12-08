"""gameclock.py: the one game clock (week timing audit, J1; reports/week_timing_audit.md).

A game is "upcoming" before its kickoff, "live" from kickoff until GAME_LENGTH after it, and "final"
from then on. Kickoffs are UTC datetimes. Every function takes `now`: nothing here reads the wall clock.

The week rolls once every game of the week is final: the week a build serves is the earliest week
with a game that isn't final yet (`roll_week`).

Standard library only.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Iterable

from sources import iso, kickoff_utc

# Kickoff to final. Measured on nflverse play-by-play (time of the last play, 2024-25, 570 games incl.
# playoffs): median 3 h 05, 90th percentile 3 h 22, 99th 3 h 47; 26 games (4.6%) were still on at
# 3 h 30 and 2 (0.4%) at 4 h (a weather delay and a long opener). 4 h also matches the week roll,
# the Wrap and the ledger grader.
GAME_LENGTH = timedelta(hours=4)

UPCOMING, LIVE, FINAL = "upcoming", "live", "final"


def state(kickoff: datetime | None, now: datetime) -> str | None:
    """"upcoming" before kickoff, "live" from kickoff for GAME_LENGTH, "final" after; None for no game."""
    if kickoff is None:
        return None
    if now < kickoff:
        return UPCOMING
    return LIVE if now < kickoff + GAME_LENGTH else FINAL


def kicked_off(kickoff: datetime | None, now: datetime) -> bool:
    """The game has started (live or final). No game (a bye): False."""
    return kickoff is not None and now >= kickoff


def game_over(kickoff: datetime | None, now: datetime) -> bool:
    """The game is final. No game (a bye): False."""
    return state(kickoff, now) == FINAL


def week_games(schedule: Iterable[dict], season: int | str, week: int) -> list[dict]:
    """That season's games of that week (nflverse schedule rows)."""
    return [g for g in schedule if str(g["season"]) == str(season) and int(g["week"]) == int(week)]


def team_kickoffs(schedule: Iterable[dict], season: int | str, week: int) -> dict[str, datetime]:
    """{team: kickoff (UTC)} for the week; a team on bye is absent."""
    out: dict[str, datetime] = {}
    for g in week_games(schedule, season, week):
        ko = kickoff_utc(g)
        out[g["home_team"]] = ko
        out[g["away_team"]] = ko
    return out


def team_kicked_off(kickoffs: dict[str, datetime], team: str | None, now: datetime) -> bool:
    """Has this team's game this week kicked off? A team on bye (absent): False."""
    return kicked_off(kickoffs.get(team) if team else None, now)


def last_kickoff(kickoffs: Iterable[datetime]) -> datetime | None:
    """The week's last kickoff; None with no games."""
    return max(kickoffs, default=None)


def week_over(kickoffs: Iterable[datetime], now: datetime) -> bool:
    """Every game of the week is final (its last kickoff is GAME_LENGTH old). No games: False."""
    return game_over(last_kickoff(kickoffs), now)


def roll_week(schedule: list[dict], now: datetime) -> int:
    """The week a build serves: the earliest week with a game that isn't final yet, so the board
    rolls to next week once the week's last game is over; after the season, its last week.
    `schedule` holds one season's games."""
    future = [int(g["week"]) for g in schedule if not game_over(kickoff_utc(g), now)]
    return min(future) if future else max(int(g["week"]) for g in schedule)


def last_finished_week(schedule: list[dict], now: datetime) -> int | None:
    """The latest week whose games are all final; None before any. `schedule` holds one season's games."""
    last: dict[int, datetime] = {}
    for g in schedule:
        w, ko = int(g["week"]), kickoff_utc(g)
        last[w] = max(last.get(w, ko), ko)
    done = [w for w, ko in last.items() if game_over(ko, now)]
    return max(done) if done else None


def board_clock(schedule: Iterable[dict], season: int | str, week: int, now: datetime) -> dict:
    """`board.clock`: what the page needs to time every line. Bye teams are absent from `kickoffs`."""
    kos = team_kickoffs(schedule, season, week)
    return {"built": iso(now), "week": int(week),
            "game_length_h": GAME_LENGTH.total_seconds() / 3600,
            "kickoffs": {t: iso(k) for t, k in sorted(kos.items())},
            "last_kickoff": iso(last_kickoff(kos.values()))}
