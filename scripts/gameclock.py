"""gameclock.py: the one game clock (week timing audit, J1; reports/week_timing_audit.md).

A game is "upcoming" before its kickoff, "live" from kickoff until GAME_LENGTH after it, and "final"
from then on, unless a feed says it is still on (confirmed final, owner 25 Dec 2026: "It may not happen
again"; reports/final_confirmed.md). Kickoffs are UTC datetimes. Every function takes `now`: nothing
here reads the wall clock.

Confirmed final (`state(kickoff, now, confirmed)`): past GAME_LENGTH a game is final when
  - a feed confirms it over (`confirmed` True: Sleeper's schedule feed says "complete", or the nflverse
    schedule row has a result), or
  - no feed speaks for it (`confirmed` None: the clock rule, as before; the build warns), or
  - the wait has run out (GAME_LENGTH + CONFIRM_WAIT after kickoff; the build warns).
Past GAME_LENGTH with Sleeper saying the game is not complete and no nflverse result (`confirmed`
False), the game is still "live". nflverse can only confirm: an empty result alone is never "not
complete" (it lags by hours). Nothing is final before GAME_LENGTH, confirmed or not. `confirmed_of`
reads a schedule row stamped with Sleeper's status (`stamp`); every caller passes that, and a caller
that passes nothing gets the clock rule (history paths: grading, 2021-25).

The week rolls once every game of the week is final: the week a build serves is the earliest week
with a game that isn't final yet (`roll_week`).

Standard library only.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Iterable

from sources import SLEEPER_TO_NFLVERSE_TEAM, iso, kickoff_utc

# Kickoff to final. Measured on nflverse play-by-play (time of the last play, 2024-25, 570 games incl.
# playoffs): median 3 h 05, 90th percentile 3 h 22, 99th 3 h 47; 26 games (4.6%) were still on at
# 3 h 30 and 2 (0.4%) at 4 h (a weather delay and a long opener). 4 h also matches the week roll,
# the Wrap and the ledger grader.
GAME_LENGTH = timedelta(hours=4)

# How long past GAME_LENGTH a game the feed calls not complete stays "live" before the clock rules it
# final anyway (with a warning). ci_gate.WAIT_OUT is this same instant (kickoff + 7 h): from it the gate
# reads "not complete" as no feed, and its window (ci_gate.FINAL_WINDOW) stays open 30 minutes longer
# for the one build that shows the clock's final.
CONFIRM_WAIT = timedelta(hours=3)

UPCOMING, LIVE, FINAL = "upcoming", "live", "final"

# Sleeper's schedule feed (api.sleeper.app/schedule/nfl/regular/<season>), rows like {"status":
# "complete", "week": 1, "home": "CAR", "away": "CHI", ...}. "complete" confirms the game over; the
# strings below say it is not over (seen 25 Dec 2026: "complete", "pre_game"; the in-game string was not
# seen, "in_game" by Sleeper's naming, "in_progress" / "halftime" the other in-play words). Any other
# string speaks for nothing: the clock rule, with a warning.
SLEEPER_COMPLETE = "complete"
SLEEPER_OPEN = frozenset({"pre_game", "in_game", "in_progress", "halftime"})
SLEEPER_SCHEDULE = "/schedule/nfl/regular/{season}"
STATUS_KEY = "sleeper_status"     # a schedule row's Sleeper status, set by `stamp`


def state(kickoff: datetime | None, now: datetime, confirmed: bool | None = None) -> str | None:
    """"upcoming" before kickoff, "live" from kickoff for GAME_LENGTH, "final" after; None for no game.
    confirmed False (Sleeper says not complete, no nflverse result): "live" until GAME_LENGTH +
    CONFIRM_WAIT after kickoff. True or None (no feed): the clock, as before."""
    if kickoff is None:
        return None
    if now < kickoff:
        return UPCOMING
    if now < kickoff + GAME_LENGTH:
        return LIVE
    if confirmed is False and now < kickoff + GAME_LENGTH + CONFIRM_WAIT:
        return LIVE
    return FINAL


def _has_result(row: dict) -> bool:
    r = row.get("result")
    return r is not None and str(r).strip() not in ("", "NA", "nan", "None")


def confirmed_of(row: dict | None) -> bool | None:
    """One schedule row's confirmation: True when a feed says the game is over (nflverse result, or
    Sleeper "complete"), False when Sleeper says it is not and nflverse has no result, None when no
    feed speaks for it (no Sleeper status, or a string we don't know)."""
    if not row:
        return None
    if _has_result(row):
        return True
    st = row.get(STATUS_KEY)
    if st == SLEEPER_COMPLETE:
        return True
    if st in SLEEPER_OPEN:
        return False
    return None


def sleeper_status(rows) -> dict[tuple[int, str, str], str]:
    """{(week, home, away): status} from Sleeper's schedule feed, team codes as nflverse writes them
    (sources.SLEEPER_TO_NFLVERSE_TEAM). Rows that aren't readable are skipped; a feed that isn't a
    list raises ValueError (the build catches it: no feed)."""
    if not isinstance(rows, list):
        raise ValueError("Sleeper schedule feed is not a list")
    out: dict[tuple[int, str, str], str] = {}
    for r in rows:
        try:
            wk, home, away, st = int(r["week"]), str(r["home"]), str(r["away"]), r.get("status")
        except (TypeError, KeyError, ValueError, AttributeError):
            continue
        if not isinstance(st, str):
            continue
        out[(wk, SLEEPER_TO_NFLVERSE_TEAM.get(home, home), SLEEPER_TO_NFLVERSE_TEAM.get(away, away))] = st
    return out


def stamp(schedule: Iterable[dict], season: int | str, status: dict | None) -> int:
    """Write each of that season's schedule rows' Sleeper status (STATUS_KEY) from `sleeper_status`'s map;
    a row Sleeper doesn't match is left without one (no feed for it). Returns how many matched."""
    n = 0
    for g in schedule:
        if str(g.get("season")) != str(season):
            continue
        st = (status or {}).get((int(g["week"]), g.get("home_team"), g.get("away_team")))
        if st is None:
            g.pop(STATUS_KEY, None)
        else:
            g[STATUS_KEY] = st
            n += 1
    return n


def kicked_off(kickoff: datetime | None, now: datetime) -> bool:
    """The game has started (live or final). No game (a bye): False."""
    return kickoff is not None and now >= kickoff


def game_over(kickoff: datetime | None, now: datetime, confirmed: bool | None = None) -> bool:
    """The game is final (`state` with its confirmation). No game (a bye): False."""
    return state(kickoff, now, confirmed) == FINAL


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


def team_confirmations(schedule: Iterable[dict], season: int | str, week: int) -> dict[str, bool | None]:
    """{team: confirmed_of(its game row)} for the week (nflverse codes); a team on bye is absent."""
    out: dict[str, bool | None] = {}
    for g in week_games(schedule, season, week):
        c = confirmed_of(g)
        for t in (g.get("home_team"), g.get("away_team")):
            if t:
                out[t] = c
    return out


def open_teams(clock: dict | None) -> dict[str, bool]:
    """{team: False} for the teams whose game a build saw past GAME_LENGTH and not complete
    (board.clock.unconfirmed): the confirmation readers of a built board pass to `game_over`."""
    return {t: False for t in ((clock or {}).get("unconfirmed") or [])}


def team_kicked_off(kickoffs: dict[str, datetime], team: str | None, now: datetime) -> bool:
    """Has this team's game this week kicked off? A team on bye (absent): False."""
    return kicked_off(kickoffs.get(team) if team else None, now)


def last_kickoff(kickoffs: Iterable[datetime]) -> datetime | None:
    """The week's last kickoff; None with no games."""
    return max(kickoffs, default=None)


def week_over(kickoffs: Iterable[datetime] | dict, now: datetime, confirmed: dict | None = None) -> bool:
    """Every game of the week is final. No games: False. kickoffs: a list of kickoffs (the clock), or
    {team: kickoff} with `confirmed` {team: confirmation} (a team absent: None, the clock)."""
    if isinstance(kickoffs, dict):
        items = [(k, (confirmed or {}).get(t)) for t, k in kickoffs.items() if k]
    else:
        items = [(k, None) for k in kickoffs if k]
    return bool(items) and all(game_over(k, now, c) for k, c in items)


def roll_week(schedule: list[dict], now: datetime) -> int:
    """The week a build serves: the earliest week with a game that isn't final yet, so the board
    rolls to next week once the week's last game is over (confirmed, `confirmed_of`); after the season,
    its last week. `schedule` holds one season's games."""
    future = [int(g["week"]) for g in schedule if not game_over(kickoff_utc(g), now, confirmed_of(g))]
    return min(future) if future else max(int(g["week"]) for g in schedule)


def week_done(schedule: Iterable[dict], now: datetime) -> dict[int, bool]:
    """{week: every game of it final (confirmed)} for one season's schedule rows."""
    done: dict[int, bool] = {}
    for g in schedule:
        w = int(g["week"])
        done[w] = done.get(w, True) and game_over(kickoff_utc(g), now, confirmed_of(g))
    return done


def last_finished_week(schedule: list[dict], now: datetime) -> int | None:
    """The latest week whose games are all final; None before any. `schedule` holds one season's games."""
    done = [w for w, d in week_done(schedule, now).items() if d]
    return max(done) if done else None


def fallbacks(schedule: Iterable[dict], season: int | str, week: int, now: datetime) -> dict[str, list[str]]:
    """The week's games final by the clock alone, for the build's warning: {"no_feed": [game ids past
    GAME_LENGTH with no feed speaking], "wait_out": [game ids Sleeper still calls not complete past
    GAME_LENGTH + CONFIRM_WAIT]}."""
    out: dict[str, list[str]] = {"no_feed": [], "wait_out": []}
    for g in week_games(schedule, season, week):
        ko, c = kickoff_utc(g), confirmed_of(g)
        if ko is None or now < ko + GAME_LENGTH or c is True:
            continue
        if c is None:
            out["no_feed"].append(g.get("game_id"))
        elif now >= ko + GAME_LENGTH + CONFIRM_WAIT:
            out["wait_out"].append(g.get("game_id"))
    return out


def fallback_warning(schedule: Iterable[dict], season: int | str, week: int, now: datetime,
                     feed_ok: bool) -> str | None:
    """The one build warning for games called final by the clock alone (none: None)."""
    fb = fallbacks(schedule, season, week, now)
    parts = []
    if fb["no_feed"]:
        n = len(fb["no_feed"])
        why = "no game feed matched" if feed_ok else "Sleeper's game feed unavailable"
        parts.append(f"{n} game{'s' if n != 1 else ''} called final by the clock ({why})")
    if fb["wait_out"]:
        n = len(fb["wait_out"])
        parts.append(f"{n} game{'s' if n != 1 else ''} called final {int(CONFIRM_WAIT.total_seconds() // 3600)} h"
                     " after Sleeper's expected end, not confirmed")
    return ("Final scores: " + "; ".join(parts)) if parts else None


def board_clock(schedule: Iterable[dict], season: int | str, week: int, now: datetime,
                feed: str | None = None) -> dict:
    """`board.clock`: what the page needs to time every line. Bye teams are absent from `kickoffs`.
    What the build saw of each game past GAME_LENGTH (for the final-whistle gate and the page):
    `confirmed` teams whose game a feed confirmed over, `unconfirmed` teams whose game Sleeper calls not
    complete (still "live"), `clock_final` teams final by the clock alone (no feed, or the wait ran
    out); `feed` "sleeper" (Sleeper's feed was read), "nflverse" (only nflverse results), "none"."""
    rows = week_games(schedule, season, week)
    kos = team_kickoffs(rows, season, week)
    seen: dict[str, list[str]] = {"confirmed": [], "unconfirmed": [], "clock_final": []}
    for g in rows:
        ko, c = kickoff_utc(g), confirmed_of(g)
        if ko is None or now < ko + GAME_LENGTH:
            continue
        key = ("confirmed" if c is True else "unconfirmed" if state(ko, now, c) == LIVE else "clock_final")
        seen[key] += [g["home_team"], g["away_team"]]
    if feed is None:
        feed = "nflverse" if any(_has_result(g) for g in rows) else "none"
    return {"built": iso(now), "week": int(week),
            "game_length_h": GAME_LENGTH.total_seconds() / 3600,
            "kickoffs": {t: iso(k) for t, k in sorted(kos.items())},
            "last_kickoff": iso(last_kickoff(kos.values())),
            "confirm_wait_h": CONFIRM_WAIT.total_seconds() / 3600, "feed": feed,
            **{k: sorted(v) for k, v in seen.items()}}
