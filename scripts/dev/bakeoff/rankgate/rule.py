"""Rank gate test (offline research): the gate conditions and their point-in-time dates. Standard library only.

A row's weekly-rank scrape is the latest scrape dated strictly before a build state's date (ecr_hist.ECR.scrape).
The gates decide, per row, whether the rank member is used (registry.json in this folder):

  own_week  the scrape is dated strictly after the last game date of week w-1 (league-wide, regular season)
  age3      game date - scrape date <= 3 days

Build states: `final` reads the latest scrape strictly before the game date; `midweek` the latest strictly before
min(game date, the Wednesday of the game week = the week's first Sunday - 4 days); `missed` drops the game week's
latest scrape (the Friday file is absent) and reads the one before it, within MAX_AGE days of the game date.
"""
from __future__ import annotations

import csv
from bisect import bisect_left
from collections import defaultdict
from datetime import date, timedelta

MAX_AGE_WK = 10      # ecr_hist.MAX_AGE["wk"]
AGE_CUT = 3          # G2 / G4's bin edge, days


def _d(x) -> date:
    return x if isinstance(x, date) else date.fromisoformat(str(x))


# ----------------------------------------------------------------------------------------------- schedule dates
def week_dates(games) -> dict:
    """{(season, week): sorted game dates} from schedule rows (dicts with season, week, gameday, game_type REG)."""
    out = defaultdict(list)
    for g in games:
        if (g.get("game_type") or "REG") != "REG" or not g.get("gameday"):
            continue
        out[(int(g["season"]), int(g["week"]))].append(_d(g["gameday"]))
    return {k: sorted(v) for k, v in out.items()}


def load_games(path) -> dict:
    with open(path, newline="") as fh:
        return week_dates(csv.DictReader(fh))


def prev_last(wd: dict, season: int, week: int) -> date | None:
    """The last game date of week - 1 (None for week 1 or an unknown week)."""
    ds = wd.get((int(season), int(week) - 1))
    return ds[-1] if ds else None


def wednesday(dates) -> date | None:
    """The Wednesday 16:10 UTC build's date for a week: its first Sunday - 4 days (the first game date if no Sunday)."""
    ds = sorted(_d(x) for x in dates if x)
    if not ds:
        return None
    sun = next((d for d in ds if d.weekday() == 6), ds[0])
    return sun - timedelta(days=4)


# ----------------------------------------------------------------------------------------------- scrapes
def scrape_before(dates_sorted, before, max_age=MAX_AGE_WK, age_from=None) -> date | None:
    """The latest scrape date strictly before `before`, at most `max_age` days older than `age_from` (default
    `before`, as ecr_hist.ECR.scrape). dates_sorted: ascending ISO strings or dates."""
    ds = [_d(x) for x in dates_sorted]
    b = _d(before)
    i = bisect_left(ds, b)
    if not i:
        return None
    d = ds[i - 1]
    ref = _d(age_from) if age_from is not None else b
    if (ref - d) > timedelta(days=max_age):
        return None
    return d


def state_scrape(state, dates_sorted, gameday, wed=None, prev=None) -> date | None:
    """The scrape a build in `state` reads for a row (final / midweek / thursday / missed)."""
    g = _d(gameday)
    if state in ("final", "thursday"):
        return scrape_before(dates_sorted, g)
    if state == "midweek":
        return scrape_before(dates_sorted, min(g, _d(wed)) if wed is not None else g)
    if state == "missed":
        d = scrape_before(dates_sorted, g)
        if d is None or not fresh_own_week(d, prev):
            return d                     # the game week's file is not the one this row reads: nothing changes
        return scrape_before(dates_sorted, d, age_from=g)
    raise ValueError(state)


# ----------------------------------------------------------------------------------------------- gates
def fresh_own_week(scrape, prev) -> bool:
    """G1: the scrape is from the row's own game week (dated after week w-1's last game)."""
    if scrape is None:
        return False
    if prev is None:
        return True
    return _d(scrape) > _d(prev)


def age_days(scrape, gameday) -> int | None:
    return None if scrape is None else (_d(gameday) - _d(scrape)).days


def fresh_age(scrape, gameday, cut=AGE_CUT) -> bool:
    """G2: the scrape is at most `cut` days old at the game date."""
    a = age_days(scrape, gameday)
    return a is not None and a <= cut


def use_ranked(rule, scrape, gameday, prev) -> bool:
    """Whether a row takes the ranked recipe under a rule (G0 always when it has a scrape)."""
    if scrape is None:
        return False
    if rule in ("G0", "G4"):
        return True
    if rule in ("G1", "G3"):
        return fresh_own_week(scrape, prev)
    if rule == "G2":
        return fresh_age(scrape, gameday)
    raise ValueError(rule)
