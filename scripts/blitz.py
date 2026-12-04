"""The opponent's point-in-time blitz rate (research, 4 Dec 2026; reports/research_blitz_share.md,
pre-registered in reports/registry/blitz_share_20261204.json). Standard library only.

OFF by default (BLITZ = False): nothing on the board reads it. When on, two own_model inputs
per RB/WR/TE row (FEATURES):
  om_blitz_dev          the opponent's blitz rate before this game, shrunk, minus the league prior
  om_blitz_dev_x_share  that times his volume-model target share (the matrix's `share`, rule 1)

Definitions (the registry, followed exactly):
  * blitz      n_blitzers > 0 on a dropback charted by FTN with 3-11 pass rushers, joined to
               play-by-play on (game id, play id): REG, qb_dropback, no two-point tries.
  * lag        FTN week w is usable for games in week >= w + LAG. LAG = 1 for Saturday-Monday
               games; LAG = 2 for a Thursday game or any game within 3 days of the previous week's
               last game (a Thursday pull can land after kickoff). Live, a week also needs its
               date_pulled before kickoff (week_usable).
  * rate       (k + PRIOR_N * base) / (n + PRIOR_N): k blitzes on n dropbacks in this season's
               weeks <= w - LAG; base = the team's last-season rate, else the league prior.
  * prior      the league rate of the previous season (the first FTN season: its own weeks
               <= w - LAG).
  * no data    before FTN (2022), or with no charted dropback usable at all: every input 0.
"""
from __future__ import annotations

import csv
import datetime
import gzip
import json
from collections import defaultdict
from pathlib import Path

BLITZ = False                 # the switch: off, nothing reads these inputs
FEATURES = ["om_blitz_dev", "om_blitz_dev_x_share"]
FIRST_SEASON = 2022           # FTN charting starts here
PRIOR_N = 150.0               # dropbacks of shrinkage toward last season's rate
LAG = 1
LAG_SHORT = 2                 # Thursday, or within SHORT_DAYS of the previous week's last game
SHORT_DAYS = 3
TARGETED = 0.10               # |om_blitz_dev| from here: the targeted rows of the adoption test


# ---------------------------------------------------------------- counts
def _int(x, default=0):
    try:
        return int(float(x))
    except (TypeError, ValueError):
        return default


def ftn_dropbacks(lines) -> dict:
    """FTN charting rows -> {(game id, play id): (blitz 0/1, week, date_pulled)} for 3-11 rushers."""
    out = {}
    for r in csv.DictReader(lines):
        rush = _int(r.get("n_pass_rushers"))
        if 3 <= rush <= 11:
            out[(r["nflverse_game_id"], str(_int(r["nflverse_play_id"])))] = (
                1 if _int(r.get("n_blitzers")) > 0 else 0, _int(r.get("week")), r.get("date_pulled") or "")
    return out


def team_week_counts(ftn: dict, pbp_lines) -> dict:
    """Play-by-play rows joined to FTN -> {(defense, week): [dropbacks, blitzes]} (REG, no 2-pt)."""
    out = defaultdict(lambda: [0, 0])
    rd = csv.reader(pbp_lines)
    h = {k: i for i, k in enumerate(next(rd))}
    gi, pi, st, db, tp, dt, wk = (h[k] for k in ("game_id", "play_id", "season_type", "qb_dropback",
                                                 "two_point_attempt", "defteam", "week"))
    for row in rd:
        if row[st] != "REG" or row[db] != "1" or row[tp] == "1":
            continue
        f = ftn.get((row[gi], str(_int(row[pi]))))
        if f is None or not row[dt]:
            continue
        c = out[(row[dt], _int(row[wk]))]
        c[0] += 1
        c[1] += f[0]
    return dict(out)


def pulled_by_week(ftn: dict) -> dict:
    """{week: latest date_pulled} (live check that a week was published before kickoff)."""
    out = {}
    for b, w, d in ftn.values():
        if d and d > out.get(w, ""):
            out[w] = d
    return out


def load_counts(seasons, ftn_dir: Path, pbp_dir: Path, cache: Path | None = None) -> dict:
    """{season: {"teams": {team: {week: [n, k]}}, "pulled": {week: iso}}}; cached as JSON."""
    if cache is not None and cache.exists():
        got = json.loads(cache.read_text())
        if all(str(s) in got for s in seasons):
            return {int(s): v for s, v in got.items()}
    out = {}
    for s in seasons:
        fp = Path(ftn_dir) / f"ftn_charting_{s}.csv"
        if not fp.exists():
            continue
        pp = next((p for p in (Path(ftn_dir) / f"play_by_play_{s}.csv.gz", Path(pbp_dir) / f"play_by_play_{s}.csv.gz")
                   if p.exists()), None)
        if pp is None:
            continue
        with fp.open(newline="") as fh:
            ftn = ftn_dropbacks(fh)
        with gzip.open(pp, "rt", newline="") as fh:
            tw = team_week_counts(ftn, fh)
        teams = defaultdict(dict)
        for (t, w), c in tw.items():
            teams[t][str(w)] = c
        out[s] = {"teams": dict(teams), "pulled": {str(w): d for w, d in pulled_by_week(ftn).items()}}
    if cache is not None:
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps({str(s): v for s, v in out.items()}))
    return out


# ---------------------------------------------------------------- point in time
def lag_for(gameday: str, prev_last_day: str | None, lag: int | None = None) -> int:
    """LAG_SHORT for a Thursday game or one within SHORT_DAYS of the previous week's last game."""
    if lag is not None:
        return lag
    try:
        d = datetime.date.fromisoformat(gameday[:10])
    except (TypeError, ValueError):
        return LAG
    if d.weekday() == 3:
        return LAG_SHORT
    if prev_last_day:
        try:
            if (d - datetime.date.fromisoformat(prev_last_day[:10])).days <= SHORT_DAYS:
                return LAG_SHORT
        except ValueError:
            pass
    return LAG


def _sum(weeks: dict, last: int | None = None):
    n = k = 0
    for w, c in weeks.items():
        if last is None or int(w) <= last:
            n += c[0]
            k += c[1]
    return n, k


def league_rate(counts: dict, season: int, last: int | None = None):
    """The league's blitz rate over a season's weeks <= last (all weeks when None); None without data."""
    sd = counts.get(season)
    if not sd:
        return None
    n = k = 0
    for weeks in sd["teams"].values():
        a, b = _sum(weeks, last)
        n, k = n + a, k + b
    return k / n if n else None


def team_rate(counts: dict, season: int, team: str, last: int | None = None):
    sd = counts.get(season)
    if not sd or team not in sd["teams"]:
        return None, 0
    n, k = _sum(sd["teams"][team], last)
    return (k / n if n else None), n


def opp_blitz(counts: dict, season: int, week: int, opp: str, lag: int = LAG) -> dict | None:
    """{"rate", "prior", "dev", "n"} for the opponent before this game; None (inputs 0) without data."""
    if season < FIRST_SEASON or not opp:
        return None
    last = week - lag
    prior = league_rate(counts, season - 1)
    if prior is None:                       # the first FTN season: its own weeks so far
        prior = league_rate(counts, season, last)
    if prior is None:
        return None
    sd = counts.get(season) or {"teams": {}}
    n, k = _sum(sd["teams"].get(opp, {}), last)
    base, _ = team_rate(counts, season - 1, opp)
    if base is None:
        base = prior
    if n == 0 and counts.get(season - 1) is None:
        return None                         # nothing charted for him before this game
    rate = (k + PRIOR_N * base) / (n + PRIOR_N)
    return {"rate": rate, "prior": prior, "dev": rate - prior, "n": n}


def week_usable(counts: dict, season: int, week: int, kickoff_iso: str) -> bool:
    """Live: FTN week `week` counts only if it was pulled before kickoff (ISO strings compare)."""
    d = ((counts.get(season) or {}).get("pulled") or {}).get(str(week))
    return bool(d) and d < kickoff_iso


def fields(dev: float | None, share: float | None) -> dict:
    d = float(dev or 0.0)
    return {"om_blitz_dev": d, "om_blitz_dev_x_share": d * float(share or 0.0)}


# ---------------------------------------------------------------- rows
def schedule(games_lines) -> tuple[dict, dict]:
    """games.csv -> ({(season, week, team): (opp, gameday)}, {(season, week): last gameday}) for REG."""
    opp, last = {}, {}
    for g in csv.DictReader(games_lines):
        if g.get("game_type") != "REG":
            continue
        s, w, d = _int(g["season"]), _int(g["week"]), g.get("gameday") or ""
        opp[(s, w, g["home_team"])] = (g["away_team"], d)
        opp[(s, w, g["away_team"])] = (g["home_team"], d)
        if d > last.get((s, w), ""):
            last[(s, w)] = d
    return opp, last


def add_fields(rows, counts: dict, sched: tuple[dict, dict], lag: int | None = None,
               positions=("RB", "WR", "TE"), oracle: bool = False) -> None:
    """Set FEATURES on every row in `positions` (0 where there is no data). oracle=True uses the
    rate the opponent showed in that very game, unshrunk (diagnostic only, never adopted)."""
    opp_of, last = sched
    cache = {}
    for r in rows:
        if r.get("pos") not in positions:
            continue
        s, w = int(r["season"]), int(r["week"])
        o, day = opp_of.get((s, w, r.get("team")), (None, None))
        dev = None
        if o:
            if oracle:
                key = ("o", s, w, o)
                if key not in cache:
                    c = ((counts.get(s) or {}).get("teams") or {}).get(o, {}).get(str(w))
                    prior = league_rate(counts, s - 1)
                    if prior is None:
                        prior = league_rate(counts, s, w)
                    cache[key] = (c[1] / c[0] - prior) if (c and c[0] and prior is not None) else None
                dev = cache[key]
            else:
                lg = lag_for(day, last.get((s, w - 1)), lag)
                key = (s, w, o, lg)
                if key not in cache:
                    got = opp_blitz(counts, s, w, o, lg)
                    cache[key] = got["dev"] if got else None
                dev = cache[key]
        r.update(fields(dev, r.get("share")))
