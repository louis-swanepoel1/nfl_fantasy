#!/usr/bin/env python3
"""fs_facts.py: the feature store's facts layer (design: reports/foundation_design.md, sections 1.1, 3.2, 3.5).

Each loader turns one free source into dated records for `features_store.Facts`: every record carries
`known=(season, week)` from its source's rule and, for same-week classes, a UTC time (`utc`).

    load(seasons, sources=None, history=True, cache_dir=None, fetch=True, log=None) -> features_store.Facts
    write_labels(seasons, root=None, ...)      the labels table `lb` (y_pts in league scoring on Sleeper's stat line)
    write_benchmarks(seasons, root=None, extra=None, ...)   the benchmark table `bm` (Sleeper's projection, scored)
    summary(facts, season=None)                per source: rows, weeks covered (the real-data check)
    python scripts/fs_facts.py check 2025      that summary with load times (reads .cache, may fetch a missing file)

Sources (class, known):
    schedule      pregame   (s, w); utc = kickoff - 90 min. Teams, kickoff, rest, roof, surface, stadium, coaches,
                            referee, the lines (`spread` = spread_line, `total` = total_line, moneylines, odds)
    results       game      (s, w): scores, margin, points total, overtime, weather as played, each side's starting QB
    player_stats  game      nflverse stats_player_week, every column (REG)
    team_stats    game      nflverse stats_team_week
    snaps         game      nflverse snap_counts (pid through the PFR id, else name + team + week)
    usage_ep      game      ffopportunity ep_weekly (expected points from usage)
    pfr_pass, pfr_rush, pfr_rec, pfr_def   lag1   PFR advanced stats (2018+)
    ngs_pass, ngs_rush, ngs_rec            game   Next Gen Stats (weekly rows only; week 0 = season totals dropped)
    injuries      report    (s, w); utc = kickoff - 24 h (the final report: Friday for Sunday, the day before at latest);
                            `final` = 1 (the live layer writes 0 on a mid-week report, so `a_report_final` can be built)
    rosters       roster_prev (s, w): visible from week w + 1 only (the week's own status is game-day); the status
                            fields are `roster_status` and `roster_status_abbr` (never plain `status`: that is a report's)
    bio           static    (s, w) of the player's first REG roster row, utc = his team's kickoff that week - 24 h:
                            birth date, height, weight, position, college, entry and rookie year, draft club/no.; a
                            value that changes in season is a new record from the week it first appears
    depth         snapshot  one chart per team-week, one shape for both formats (below)
    draft         static    (draft season, 1), utc 1 May: round, pick, team (PFR codes mapped to the store's: KAN -> KC),
                            position, college, age (no career outcomes)
    combine       static    (season, 1), utc 15 Mar: height, weight, 40, bench, vertical, broad, cone, shuttle

Never a fact: expert ranks of any kind, Sleeper's projection (only in `bm`, written by `write_benchmarks`), labels.
Every field name passes `features_store.banned_name` (`sleeper_id`, `pos_rank` and the like are dropped or renamed),
else `add` raises.

Blocked fields (design 3.5, item 4), enforced by `add` (BlockedField):
  - `away_qb_id`, `home_qb_id`, `*_qb_name`, `temp`, `wind` may only sit in a post-game class (`results`, known from the
    week after the game): a same-week record (pregame, report, snapshot, static) carrying one raises.
  - a roster status (`roster_status`, `roster_status_abbr`, in any source) may only sit in class `roster_prev`, known
    no earlier than its own week: anything else raises, so the row's own week's status can never be read.

Decisions (where the design left a choice; the simplest reading):
 1. History: every source from 2019 (PFR from 2018) through max(seasons) when `history` (career windows then don't
    depend on what was asked for). Regular season only; rows without a REG game in `games.csv` are dropped.
 2. Values: numbers become int or float; "" and "NA" fields are left out of the record (unknown); zeros stay.
    Ids, names and headshot URLs that no feature needs are dropped. The player id is `pid` (gsis), the team `team`.
 3. Same-week times are conservative constants before kickoff (`LINES_LEAD`, `REPORT_LEAD`): only the row's own
    game needs to see them, and a time too late only hides a record from an earlier game of the same week.
 4. The schedule record carries its lines, coaches and referee and is known in its own week (as the synthetic
    league), utc = kickoff - 90 min: a row sees its own game's line, never a later week's game. `spread`/`total`
    are games.csv's closing lines, while a live build reads the line of the moment: an accepted history-vs-live
    risk (history is a little sharper than what a live row can know).
 5. Depth charts, one shape {season, week, team, game_id, pid, name, group (offense/defense/special), slot, depth}:
    2019-24 weekly files (depth_team) with utc = kickoff - 24 h; 2025+ dated snapshots (pos_rank): the team's last
    snapshot dated before its kickoff that week, utc = that snapshot's time. Slots PK -> K, HB -> RB.
 6. PFR (`lag1`) is known as `game` offline (from the next week), so offline it is a week fresher than live, where
    the newest week is often not yet published; the live lag is the live job's.
 7. Snaps and PFR join to gsis through DynastyProcess's PFR id; snaps fall back to name + team + week in that
    season's player stats (as `own_model.History`). Unmatched rows keep `pid` absent.
 8. Draft picks keep only what is known on draft day (career outcomes `w_av`, `allpro`, `games`, ... are hindsight).
 9. Labels: every Sleeper stat line whose id maps to a gsis (DynastyProcess) plus team defenses (`DEF_<team>`);
    `y_pts` = `actuals.score` with the league's scoring settings, None without a stat line (as the champion rows'
    `actual`); `y_played` = `actuals.played`. Parts are Sleeper's stats (0 when absent from a non-empty line).
10. Benchmarks: `bm_sleeper` = Sleeper's projection (each line as served before kickoff where the cache holds one,
    `actuals.pregame_records`, never written back), scored with league scoring. The champion's walk-forward number
    and the matrix's number are added by the bake-off through `write_benchmarks(extra=...)`.
11. Stamps: per season, a hash of the source lines read for that season (and the pid each resolved to), so a new
    week or a stat correction rebuilds only its season. `LOADER_VERSION` is the code version.
12. A missing file is fetched (`sources._get`, written whole) when `fetch`. A live file (`Files.live`: one named for
    no season, e.g. Next Gen Stats, QBR, games, or for a season from `current` on) older than `LIVE_MAX_AGE` (20 h:
    at most once a day, so each day's first build refreshes it) is fetched again when `fetch`; a failed refetch
    keeps the old file and logs it (the stale-source warning then speaks). Past seasons' files are read as they
    are. Before 26 Dec 2026 every cached file was read as it was, so the board's day-keyed cache of the blend's
    source files kept Next Gen Stats and QBR at their first download (Week 13; reports/ngs_qbr_refresh.md).
Standard library only."""
from __future__ import annotations

import csv
import datetime as _dt
import gzip
import hashlib
import io
import json
import logging
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import features_store as FS  # noqa: E402
from sources import CACHE, NFLVERSE, kickoff_utc  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
LOADER_VERSION = "fs_facts-1"
FIRST = 2019          # stats, snaps, injuries, rosters, depth charts, usage, NGS, schedule
PFR_FIRST = 2018
LINES_LEAD = _dt.timedelta(minutes=90)
REPORT_LEAD = _dt.timedelta(hours=24)
SNAPSHOT_FROM = 2025  # depth charts: dated snapshots from this season, weekly files before

GAMES_URL = "https://raw.githubusercontent.com/nflverse/nfldata/master/data/games.csv"
XFP_URL = "https://github.com/ffverse/ffopportunity/releases/download/latest-data/ep_weekly_{season}.csv"
IDMAP_URL = "https://raw.githubusercontent.com/dynastyprocess/data/master/files/db_playerids.csv"
NGS_URL = NFLVERSE + "/nextgen_stats/ngs_{kind}.csv.gz"
LIVE_MAX_AGE = 20 * 3600   # decision 12: a live cached file is fetched again at most once a day
_SEASON_NAME = re.compile(r"_((?:19|20)\d\d)\.")   # stats_player_week_2026.csv -> 2026
TEAM_FIX = {"LAR": "LA", "JAC": "JAX", "WSH": "WAS"}
PFR_TEAM = {"GNB": "GB", "KAN": "KC", "NOR": "NO", "NWE": "NE", "SFO": "SF", "TAM": "TB", "LVR": "LV", "SDG": "SD",
            "RAM": "LA", "RAI": "OAK", "PHO": "ARI"}   # draft_picks.csv (PFR) -> the store's (nflverse) codes

BLOCKED_GAME = frozenset({"away_qb_id", "home_qb_id", "away_qb_name", "home_qb_name", "temp", "wind"})
ROSTER_STATUS = frozenset({"roster_status", "roster_status_abbr"})   # the roster's status fields, whatever the source

# source -> class (the order is the load order)
CLASS = {
    "schedule": "pregame", "results": "game", "player_stats": "game", "team_stats": "game", "snaps": "game",
    "usage_ep": "game", "pfr_pass": "lag1", "pfr_rush": "lag1", "pfr_rec": "lag1", "pfr_def": "lag1",
    "ngs_pass": "game", "ngs_rush": "game", "ngs_rec": "game", "injuries": "report", "rosters": "roster_prev",
    "bio": "static", "depth": "snapshot", "draft": "static", "combine": "static",
}
SOURCES = tuple(CLASS)


class BlockedField(ValueError):
    """A blocked field (design 3.5, item 4) where a row of its own week could read it."""


# ---------------------------------------------------------------------------------------------- values
_INT = re.compile(r"^-?\d+$")
_FLOAT = re.compile(r"^-?(\d+\.?\d*|\.\d+)([eE][-+]?\d+)?$")


def val(v):
    """A csv cell: int, float, str, or None for "" / "NA" (unknown)."""
    if v is None:
        return None
    v = v.strip()
    if v in ("", "NA", "NaN", "nan", "NULL"):
        return None
    if _INT.match(v) and not (len(v) > 1 and v.lstrip("-").startswith("0")):
        return int(v)
    if _FLOAT.match(v):
        return float(v)
    return sys.intern(v) if len(v) < 24 else v


def team(t):
    return TEAM_FIX.get(t, t) if t else t


def iso(t: _dt.datetime) -> str:
    return t.astimezone(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse(s: str) -> _dt.datetime:
    return _dt.datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=_dt.timezone.utc)


# ---------------------------------------------------------------------------------------------- the guard
def check(source: str, cls: str, rows: list) -> list:
    """The blocked and banned fields, for every record of a source. Returns the rows; raises on a violation."""
    same_week = cls in FS.SAME_WEEK
    seen = set()
    for r in rows:
        for k in r:
            if k in seen:
                continue
            if FS.banned_name(k):
                raise ValueError(f"{source}: field {k!r} is a banned name (ranks, Sleeper, projections)")
            seen.add(k)
        if same_week:
            bad = BLOCKED_GAME.intersection(r)
            if bad:
                raise BlockedField(f"{source}: {sorted(bad)} in a {cls} record: the row's own game could read it")
        if source == "rosters" or not ROSTER_STATUS.isdisjoint(r):
            if cls != "roster_prev":
                raise BlockedField(f"{source}: roster status must be class roster_prev, not {cls}")
            k = r.get("known")
            if k is None or tuple(k) < (int(r["season"]), int(r["week"])):
                raise BlockedField(f"{source}: a roster status known before its own week: {r}")
    return rows


def add(facts: FS.Facts, source: str, cls: str, rows: list) -> FS.Facts:
    """`Facts.add` behind the blocked-field and banned-name guard: the one way loaders add a source."""
    return facts.add(source, cls, check(source, cls, rows))


# ---------------------------------------------------------------------------------------------- files
class Files:
    """Cached files. A missing one is fetched when `fetch`, else None; a live one (decision 12) older than
    `max_age` seconds is fetched again when `fetch`, the old copy kept if that fails. `hashes[season]` accumulates
    what was read for each season (the stamps)."""

    def __init__(self, cache_dir=None, fetch=True, log=None, current=None, max_age=None):
        self.dir = Path(cache_dir or CACHE)
        self.fetch = fetch
        self.log = log
        self.current = int(current) if current is not None else None
        self.max_age = LIVE_MAX_AGE if max_age is None else float(max_age)
        self.missing: list = []
        self.kept: list = []          # live files whose refetch failed (the old copy was read)
        self.refetched: list = []
        self.hashes: dict = {}

    def live(self, name: str) -> bool:
        """Named for no season, or for a season from `current` on (any season when `current` is None)."""
        m = _SEASON_NAME.search(name)
        return m is None or self.current is None or int(m.group(1)) >= self.current

    def _download(self, p: Path, url: str, gz: bool) -> None:
        from sources import _get, _now, iso
        body, headers = _get(url)
        if not body:
            raise ValueError("empty body")
        tmp = p.with_name(p.name + ".tmp")
        tmp.write_bytes(body)
        tmp.replace(p)
        if not gz:   # as sources.Fetcher writes it
            (self.dir / (p.name + ".meta.json")).write_text(
                json.dumps({"fetched_at": iso(_now()), "last_modified": headers.get("Last-Modified")}))

    def path(self, name: str, url: str | None, gz=False) -> Path | None:
        p = self.dir / name
        if p.exists():
            if (self.fetch and url and self.live(name)
                    and time.time() - p.stat().st_mtime >= self.max_age):
                try:
                    self._download(p, url, gz)
                    self.refetched.append(name)
                except Exception as e:  # noqa: BLE001  (no network, a 5xx: the old copy is read, the warning speaks)
                    if self.log:
                        self.log(f"kept old {name}: refetch failed: {type(e).__name__}: {e}")
                    self.kept.append(name)
            return p
        if not (self.fetch and url):
            self.missing.append(name)
            return None
        try:
            self.dir.mkdir(parents=True, exist_ok=True)
            self._download(p, url, gz)
        except Exception as e:  # noqa: BLE001  (404: not published; recorded, the source season is absent)
            if self.log:
                self.log(f"missing {name}: {e}")
            self.missing.append(name)
            return None
        return p if p.exists() else None

    def csv(self, name, url=None, gz=False):
        """(header, rows as lists), or (None, []) when absent."""
        p = self.path(name, url, gz)
        if p is None:
            return None, []
        opener = (lambda: io.TextIOWrapper(gzip.open(p, "rb"), newline="")) if gz else (lambda: p.open(newline=""))
        with opener() as fh:
            rd = csv.reader(fh)
            head = [sys.intern(h) for h in next(rd, [])]
            return head, list(rd)

    def stamp(self, season, *parts):
        h = self.hashes.setdefault(int(season), hashlib.sha1())
        for x in parts:
            h.update(str(x).encode())
            h.update(b"\x1f")


def _records(head, rows, drop=(), rename=None, where=None):
    """csv lists -> dicts with typed values; `where(raw dict)` filters before typing."""
    rename = rename or {}
    keep = [(i, rename.get(h, h)) for i, h in enumerate(head) if h not in drop]
    hix = {h: i for i, h in enumerate(head)}
    out = []
    for row in rows:
        if where is not None and not where(row, hix):
            continue
        d = {}
        for i, k in keep:
            if i < len(row):
                x = val(row[i])
                if x is not None:
                    d[k] = x
        out.append(d)
    return out


# ---------------------------------------------------------------------------------------------- games
class Games:
    """REG games from games.csv: kickoffs by (season, week, team) and by game_id."""

    def __init__(self, head, rows):
        self.raw = _records(head, rows, where=lambda r, h: r[h["game_type"]] == "REG")
        self.by_team, self.by_id = {}, {}
        for g in self.raw:
            if not g.get("gametime") or not g.get("gameday"):
                continue
            ko = kickoff_utc({"gameday": str(g["gameday"]), "gametime": str(g["gametime"])})
            g["_ko"] = ko
            s, w = int(g["season"]), int(g["week"])
            for t in (team(g["home_team"]), team(g["away_team"])):
                self.by_team[(s, w, t)] = g
            self.by_id[g["game_id"]] = g

    def game(self, s, w, t):
        return self.by_team.get((int(s), int(w), team(t)))

    def team_games(self, s, t):
        return sorted(((w, g) for (ss, w, tt), g in self.by_team.items() if ss == s and tt == t), key=lambda x: x[0])


def schedule_rows(games: Games, seasons) -> tuple[list, list]:
    """(schedule records, results records). The blocked fields only ever reach `results` (post-game)."""
    sched, res = [], []
    ren = {"spread_line": "spread", "total_line": "total"}
    pre = ("gameday", "weekday", "gametime", "location", "away_rest", "home_rest", "div_game", "roof", "surface",
           "stadium_id", "stadium", "away_coach", "home_coach", "referee", "spread_line", "total_line",
           "away_moneyline", "home_moneyline", "away_spread_odds", "home_spread_odds", "under_odds", "over_odds")
    post = {"away_score": "away_score", "home_score": "home_score", "result": "margin", "total": "pts_total",
            "overtime": "overtime", "temp": "temp", "wind": "wind", "away_qb_id": "away_qb_id",
            "home_qb_id": "home_qb_id", "away_qb_name": "away_qb_name", "home_qb_name": "home_qb_name"}
    for g in games.raw:
        s = int(g["season"])
        if s not in seasons or "_ko" not in g:
            continue
        w, ko = int(g["week"]), g["_ko"]
        base = {"game_id": g["game_id"], "season": s, "week": w, "home": team(g["home_team"]),
                "away": team(g["away_team"]), "kickoff_utc": iso(ko), "known": (s, w)}
        rec = dict(base, utc=iso(ko - LINES_LEAD))
        for k in pre:
            if k in g:
                rec[ren.get(k, k)] = g[k]
        sched.append(rec)
        if g.get("home_score") is not None and g.get("away_score") is not None:
            r = dict(base)
            for k, n in post.items():
                if k in g:
                    r[n] = g[k]
            res.append(r)
    return sched, res


# ---------------------------------------------------------------------------------------------- loaders
def _attach_game(recs, games: Games, need_game=True):
    """Week, team -> game_id (when absent); drops records without a REG game of that team and week."""
    out = []
    for r in recs:
        if "team" in r:
            r["team"] = team(r["team"])
        g = games.game(r.get("season"), r.get("week"), r.get("team")) if r.get("week") is not None else None
        if g is None:
            if need_game:
                continue
        elif "game_id" not in r or r["game_id"] != g["game_id"]:
            r["game_id"] = g["game_id"]
        out.append(r)
    return out


def _game_known(recs):
    for r in recs:
        r["known"] = (int(r["season"]), int(r["week"]))
    return recs


def stats_rows(head, rows, games, files, season, kind="player"):
    drop = ("headshot_url", "player_name", "season_type")
    ren = {"player_id": "pid", "opponent_team": "opp"}
    recs = _records(head, rows, drop=drop, rename=ren,
                    where=lambda r, h: r[h["season_type"]] == "REG" if "season_type" in h else True)
    for r in recs:
        if "opp" in r:
            r["opp"] = team(r["opp"])
    recs = _game_known(_attach_game(recs, games))
    for r in recs:
        files.stamp(season, kind, r.get("pid", r.get("team")), r["week"], len(r), sum(
            v for v in r.values() if isinstance(v, (int, float)) and not isinstance(v, bool)))
    return recs


def snaps_rows(head, rows, games, files, season, pfr_map, names):
    recs = _records(head, rows, drop=("pfr_game_id",), rename={"opponent": "opp", "pfr_player_id": "pfr_id"},
                    where=lambda r, h: r[h["game_type"]] == "REG")
    for r in recs:
        r.pop("game_type", None)
        r["opp"] = team(r.get("opp"))
        pid = pfr_map.get(r.get("pfr_id")) or names.get((_norm(r.get("player")), team(r.get("team")), r["week"]))
        if pid:
            r["pid"] = pid
        files.stamp(season, "snap", r.get("pfr_id"), pid, r["week"], r.get("offense_snaps"), r.get("defense_snaps"),
                    r.get("st_snaps"))
    return _game_known(_attach_game(recs, games))


def usage_rows(head, rows, games, files, season):
    recs = _records(head, rows, rename={"player_id": "pid", "posteam": "team"})
    recs = _game_known(_attach_game(recs, games))
    for r in recs:
        files.stamp(season, "ep", r.get("pid"), r["week"], r.get("total_fantasy_points_exp"), len(r))
    return recs


def pfr_rows(head, rows, games, files, season, pfr_map, kind):
    recs = _records(head, rows, drop=("pfr_game_id",), rename={"pfr_player_id": "pfr_id", "opponent": "opp",
                                                                "pfr_player_name": "name"},
                    where=lambda r, h: r[h["game_type"]] == "REG")
    for r in recs:
        r.pop("game_type", None)
        r["opp"] = team(r.get("opp"))
        pid = pfr_map.get(r.get("pfr_id"))
        if pid:
            r["pid"] = pid
        files.stamp(season, "pfr" + kind, r.get("pfr_id"), pid, r["week"], len(r), sum(
            v for v in r.values() if isinstance(v, (int, float))))
    return _game_known(_attach_game(recs, games))


def ngs_rows(head, rows, games, files, seasons, kind):
    drop = ("player_first_name", "player_last_name", "player_short_name", "player_jersey_number", "season_type")
    recs = _records(head, rows, drop=drop, rename={"player_gsis_id": "pid", "team_abbr": "team",
                                                    "player_display_name": "name", "player_position": "position"},
                    where=lambda r, h: r[h["season_type"]] == "REG" and r[h["week"]] not in ("0", "")
                    and int(r[h["season"]]) in seasons)
    recs = _game_known(_attach_game(recs, games))
    for r in recs:
        files.stamp(r["season"], "ngs" + kind, r.get("pid"), r["week"], len(r), sum(
            v for v in r.values() if isinstance(v, (int, float))))
    return recs


def injury_rows(head, rows, games, files, season):
    ren = {"gsis_id": "pid", "report_status": "status", "practice_status": "practice",
           "report_primary_injury": "injury", "report_secondary_injury": "injury2",
           "practice_primary_injury": "practice_injury", "practice_secondary_injury": "practice_injury2"}
    recs = _records(head, rows, drop=("first_name", "last_name", "season_type"), rename=ren,
                    where=lambda r, h: r[h["game_type"]] == "REG")
    out = []
    for r in _attach_game(recs, games):
        r.pop("game_type", None)
        g = games.by_id[r["game_id"]]
        r["known"] = (int(r["season"]), int(r["week"]))
        r["utc"] = iso(g["_ko"] - REPORT_LEAD)
        r["final"] = 1          # the week's final report (the live layer writes 0 for a mid-week one)
        files.stamp(season, "inj", r.get("pid"), r["week"], r.get("status"), r.get("practice"), r.get("injury"))
        out.append(r)
    return out


ROSTER_KEEP = ("season", "team", "position", "depth_chart_position", "jersey_number", "status", "full_name",
               "gsis_id", "years_exp", "week", "game_type", "status_description_abbr", "entry_year", "rookie_year")
BIO_KEEP = ("birth_date", "height", "weight", "college", "entry_year", "rookie_year", "draft_club", "draft_number",
            "full_name", "position")


def _roster_utc(games: Games, season, week, t) -> str:
    """When a weekly roster row of (season, week, team) can be read: the team's kickoff that week - 24 h (as the
    weekly depth charts and the final report); a team without a game that week (bye), the week's first kickoff - 24 h."""
    g = games.game(season, week, t)
    if g is None:
        kos = [x["_ko"] for (s, w, _), x in games.by_team.items() if s == int(season) and w == int(week)]
        if not kos:
            return f"{int(season)}-08-01T00:00:00Z"
        return iso(min(kos) - REPORT_LEAD)
    return iso(g["_ko"] - REPORT_LEAD)


def roster_rows(head, rows, files, season, games: Games):
    """(rosters records, bio records). A week's status is known from the next week on (`roster_prev`)."""
    drop = [h for h in head if h not in ROSTER_KEEP]
    recs = _records(head, rows, drop=drop, rename={"gsis_id": "pid", "status": "roster_status",
                                                   "status_description_abbr": "roster_status_abbr", "full_name": "name"},
                    where=lambda r, h: r[h["game_type"]] == "REG" and r[h["gsis_id"]] not in ("", "NA"))
    hix = {h: i for i, h in enumerate(head)}
    out = []
    for r in recs:
        r.pop("game_type", None)
        r["team"] = team(r.get("team"))
        r["known"] = (int(r["season"]), int(r["week"]))
        files.stamp(season, "ros", r["pid"], r["week"], r.get("team"), r.get("roster_status"),
                    r.get("roster_status_abbr"))
        out.append(r)
    # Bio: each player's earliest regular-season row, known in that week (utc before his team's kickoff that week,
    # as the weekly depth charts and reports); a value that changes later (weight, position, ...) gets a new record
    # from the week it first appears, so an earlier week never sees it.
    by_pid: dict = {}
    gi, wi = hix.get("game_type"), hix.get("week")
    for row in rows:
        g = row[hix["gsis_id"]] if "gsis_id" in hix else ""
        if g in ("", "NA") or gi is None or row[gi] != "REG" or wi is None or not row[wi].isdigit():
            continue
        by_pid.setdefault(g, []).append(row)
    bio = []
    for g, prs in by_pid.items():
        prs.sort(key=lambda row: int(row[wi]))
        last = None
        for row in prs:
            vals = {}
            for k in BIO_KEEP:
                if k in hix:
                    x = val(row[hix[k]])
                    if x is not None:
                        vals["name" if k == "full_name" else k] = x
            if vals == last:
                continue
            last = vals
            w = int(row[wi])
            b = {"pid": g, "season": season, "week": w, "known": (season, w),
                 "utc": _roster_utc(games, season, w, row[hix["team"]] if "team" in hix else "")}
            b.update(vals)
            files.stamp(season, "bio", g, w, sorted(vals.items()))
            bio.append(b)
    return out, bio


SLOT_FIX = {"PK": "K", "HB": "RB"}


def _group(text):
    t = (text or "").lower()
    if t.startswith("special"):
        return "special"
    if t.startswith("def") or t.endswith(" d") or "base" in t:
        return "defense"
    return "offense"


def depth_weekly(raw: list, games: Games) -> list:
    """2019-24 weekly charts (dicts as read) -> the one shape; utc = the team's kickoff - 24 h."""
    out = []
    for r in raw:
        if r.get("game_type", "REG") != "REG" or not r.get("week"):
            continue
        s, w, t = int(r["season"]), int(r["week"]), team(r["club_code"])
        g = games.game(s, w, t)
        if g is None:
            continue
        slot = (r.get("depth_position") or "").strip() or (r.get("position") or "").strip()
        out.append(_depth_rec(s, w, t, g, r.get("gsis_id"), r.get("full_name"), _group(r.get("formation")), slot,
                              r.get("depth_team"), iso(g["_ko"] - REPORT_LEAD)))
    return out


def depth_snapshots(raw: list, games: Games, season: int) -> list:
    """2025+ dated snapshots -> the one shape: each team-week's last snapshot dated before its kickoff. One snapshot
    can be the last before several kickoffs (every unplayed week takes the latest chart), so it is written once
    per week it serves."""
    dts = {}
    for r in raw:
        dts.setdefault(team(r["team"]), set()).add(FS.canon_utc(r["dt"]))
    chosen = {}   # (team, utc) -> [(week, game), ...]
    for t, ds in dts.items():
        ds = sorted(ds)
        for w, g in games.team_games(season, t):
            ko = iso(g["_ko"])
            before = [d for d in ds if d < ko]
            if before:
                chosen.setdefault((t, before[-1]), []).append((w, g))
    out = []
    for r in raw:
        t = team(r["team"])
        d = FS.canon_utc(r["dt"])
        for w, g in chosen.get((t, d), ()):
            out.append(_depth_rec(season, w, t, g, r.get("gsis_id"), r.get("player_name"), _group(r.get("pos_grp")),
                                  (r.get("pos_abb") or "").strip(), r.get("pos_rank"), d))
    return out


def _depth_rec(s, w, t, g, pid, name, group, slot, depth, utc):
    rec = {"season": s, "week": w, "team": t, "game_id": g["game_id"], "group": group,
           "slot": SLOT_FIX.get(slot, slot), "depth": val(str(depth)) if depth not in (None, "") else None,
           "known": (s, w), "utc": utc}
    if pid and pid not in ("NA",):
        rec["pid"] = pid
    if name:
        rec["name"] = name
    return {k: v for k, v in rec.items() if v is not None}


def _dicts(head, rows):
    return [dict(zip(head, r)) for r in rows]


DRAFT_KEEP = ("season", "round", "pick", "team", "gsis_id", "pfr_player_id", "pfr_player_name", "position",
              "category", "side", "college", "age")


def draft_rows(head, rows, first, last):
    drop = [h for h in head if h not in DRAFT_KEEP]
    recs = _records(head, rows, drop=drop, rename={"gsis_id": "pid", "pfr_player_id": "pfr_id",
                                                   "pfr_player_name": "name"},
                    where=lambda r, h: r[h["season"]].isdigit() and int(r[h["season"]]) <= last)
    for r in recs:
        s = int(r["season"])
        if "team" in r:
            r["team"] = team(PFR_TEAM.get(r["team"], r["team"]))
        r["known"] = (s, 1)
        r["utc"] = f"{s}-05-01T00:00:00Z"
    return recs


def combine_rows(head, rows, last, pfr_map, draft_ids):
    """Combine results, known from mid-March of their season. The draft outcome columns (`draft_team`, `draft_round`,
    `draft_ovr`) are left out: they are known only on draft day (the `draft` source has them). `ht_in` = height
    in inches. pid through the PFR id, else the draft's PFR id or name and season."""
    drop = ("cfb_id", "draft_year", "draft_team", "draft_round", "draft_ovr")
    recs = _records(head, rows, drop=drop, rename={"player_name": "name"},
                    where=lambda r, h: r[h["season"]].isdigit() and int(r[h["season"]]) <= last)
    for r in recs:
        s = int(r["season"])
        pid = (pfr_map.get(r.get("pfr_id")) or draft_ids.get(r.get("pfr_id"))
               or draft_ids.get((_norm(r.get("name")), s)))
        if pid:
            r["pid"] = pid
        m = re.match(r"^(\d+)-(\d+)$", str(r.get("ht", "")))
        if m:
            r["ht_in"] = int(m.group(1)) * 12 + int(m.group(2))
        r["known"] = (s, 1)
        r["utc"] = f"{s}-03-15T00:00:00Z"
    return recs


# ---------------------------------------------------------------------------------------------- ids
def _norm(name):
    from sources import norm_name
    return norm_name(name or "")


def id_maps(files: Files) -> dict:
    """{"pfr": {pfr_id: gsis}, "sleeper": {sleeper_id: gsis}} from DynastyProcess's map (cached file as it is)."""
    head, rows = files.csv("db_playerids.csv", IDMAP_URL)
    out = {"pfr": {}, "sleeper": {}}
    if not head:
        return out
    h = {k: i for i, k in enumerate(head)}
    for r in rows:
        g = r[h["gsis_id"]]
        if g in ("", "NA"):
            continue
        for k, col in (("pfr", "pfr_id"), ("sleeper", "sleeper_id")):
            v = r[h[col]]
            if v not in ("", "NA"):
                out[k][v] = g
    return out


# ---------------------------------------------------------------------------------------------- load
def load(seasons, sources=None, history=True, cache_dir=None, fetch=True, log=None, timings=None) -> FS.Facts:
    """Every source's facts for `seasons` (plus history, from 2019 and PFR from 2018, when `history`).
    `timings`, a dict, receives {source: seconds}."""
    seasons = sorted({int(s) for s in seasons})
    last = max(seasons)
    span = list(range(min(FIRST, seasons[0]) if history else seasons[0], last + 1))
    pfr_span = list(range(min(PFR_FIRST, seasons[0]) if history else seasons[0], last + 1))
    want = list(sources or SOURCES)
    unknown = set(want) - set(SOURCES)
    if unknown:
        raise ValueError(f"unknown sources: {sorted(unknown)}")
    files = Files(cache_dir, fetch, log, current=max(int(x) for x in seasons))
    timings = timings if timings is not None else {}
    t0 = time.time()
    head, rows = files.csv("games.csv", GAMES_URL)
    if not head:
        raise FileNotFoundError("games.csv (the schedule) is required")
    games = Games(head, rows)
    for g in games.raw:
        if int(g["season"]) in set(span) | set(pfr_span):
            files.stamp(int(g["season"]), "game", *(g.get(k) for k in sorted(g) if k != "_ko"))
    ids = id_maps(files)
    timings["games+ids"] = time.time() - t0
    facts = FS.Facts(loader_version=LOADER_VERSION)
    acc = {s: [] for s in SOURCES}

    def timed(name, fn):
        t = time.time()
        fn()
        timings[name] = timings.get(name, 0.0) + time.time() - t

    sched, res = schedule_rows(games, set(span) | set(pfr_span))
    acc["schedule"], acc["results"] = sched, res
    names_by_season = {}
    for s in span:
        if {"player_stats", "snaps"} & set(want):
            def ps(s=s):
                h, rr = files.csv(f"stats_player_week_{s}.csv", f"{NFLVERSE}/stats_player/stats_player_week_{s}.csv")
                recs = stats_rows(h, rr, games, files, s) if h else []
                names_by_season[s] = {(_norm(r.get("player_display_name")), r.get("team"), r["week"]): r["pid"]
                                      for r in recs if r.get("pid")}
                if "player_stats" in want:
                    acc["player_stats"] += recs
            timed("player_stats", ps)
        if "team_stats" in want:
            def ts(s=s):
                h, rr = files.csv(f"stats_team_week_{s}.csv", f"{NFLVERSE}/stats_team/stats_team_week_{s}.csv")
                acc["team_stats"] += stats_rows(h, rr, games, files, s, "team") if h else []
            timed("team_stats", ts)
        if "snaps" in want:
            def sn(s=s):
                h, rr = files.csv(f"snap_counts_{s}.csv", f"{NFLVERSE}/snap_counts/snap_counts_{s}.csv")
                acc["snaps"] += snaps_rows(h, rr, games, files, s, ids["pfr"], names_by_season.get(s, {})) if h else []
            timed("snaps", sn)
        if "usage_ep" in want:
            def ue(s=s):
                h, rr = files.csv(f"ep_weekly_{s}.csv", XFP_URL.format(season=s))
                acc["usage_ep"] += usage_rows(h, rr, games, files, s) if h else []
            timed("usage_ep", ue)
        if "injuries" in want:
            def ij(s=s):
                h, rr = files.csv(f"injuries_{s}.csv", f"{NFLVERSE}/injuries/injuries_{s}.csv")
                acc["injuries"] += injury_rows(h, rr, games, files, s) if h else []
            timed("injuries", ij)
        if {"rosters", "bio"} & set(want):
            def ro(s=s):
                h, rr = files.csv(f"roster_weekly_{s}.csv", f"{NFLVERSE}/weekly_rosters/roster_weekly_{s}.csv")
                if h:
                    a, b = roster_rows(h, rr, files, s, games)
                    acc["rosters"] += a
                    acc["bio"] += b
            timed("rosters", ro)
        if "depth" in want:
            def dp(s=s):
                h, rr = files.csv(f"depth_charts_{s}.csv", f"{NFLVERSE}/depth_charts/depth_charts_{s}.csv")
                if not h:
                    return
                raw = _dicts(h, rr)
                recs = depth_snapshots(raw, games, s) if "dt" in h else depth_weekly(raw, games)
                for r in recs:
                    files.stamp(s, "depth", r.get("pid"), r["week"], r["slot"], r.get("depth"), r["utc"])
                acc["depth"] += recs
            timed("depth", dp)
    for s in pfr_span:
        for kind in ("pass", "rush", "rec", "def"):
            if f"pfr_{kind}" in want:
                def pf(s=s, kind=kind):
                    h, rr = files.csv(f"advstats_week_{kind}_{s}.csv",
                                      f"{NFLVERSE}/pfr_advstats/advstats_week_{kind}_{s}.csv")
                    acc[f"pfr_{kind}"] += pfr_rows(h, rr, games, files, s, ids["pfr"], kind) if h else []
                timed(f"pfr_{kind}", pf)
    for kind, name in (("passing", "ngs_pass"), ("rushing", "ngs_rush"), ("receiving", "ngs_rec")):
        if name in want:
            def ng(kind=kind, name=name):
                h, rr = files.csv(f"ngs_{kind}.csv.gz", NGS_URL.format(kind=kind), gz=True)
                acc[name] += ngs_rows(h, rr, games, files, set(span), kind) if h else []
            timed(name, ng)
    draft_pfr = {}
    if {"draft", "combine"} & set(want):
        def dr():
            h, rr = files.csv("draft_picks.csv", f"{NFLVERSE}/draft_picks/draft_picks.csv")
            recs = draft_rows(h, rr, span[0], last) if h else []
            for r in recs:
                if r.get("pid"):
                    if r.get("pfr_id"):
                        draft_pfr[r["pfr_id"]] = r["pid"]
                    draft_pfr[(_norm(r.get("name")), r["season"])] = r["pid"]
                if r["season"] in span:
                    files.stamp(r["season"], "draft", r.get("pid"), r.get("pick"))
            if "draft" in want:
                acc["draft"] = recs
        timed("draft", dr)
    if "combine" in want:
        def cb():
            h, rr = files.csv("combine.csv", f"{NFLVERSE}/combine/combine.csv")
            recs = combine_rows(h, rr, last, ids["pfr"], draft_pfr) if h else []
            for r in recs:
                if r["season"] in span:
                    files.stamp(r["season"], "combine", r.get("pid"), r.get("forty"), r.get("wt"))
            acc["combine"] = recs
        timed("combine", cb)
    for name in SOURCES:
        if name in want or name in ("schedule",):
            t = time.time()
            add(facts, name, CLASS[name], acc[name])
            timings[name] = timings.get(name, 0.0) + time.time() - t
    facts.stamps = {s: files.hashes[s].hexdigest()[:16] for s in sorted(files.hashes)}
    facts.fs_missing = sorted(set(files.missing))
    return facts


# ---------------------------------------------------------------------------------------------- labels, benchmarks
LABEL_PARTS = {
    "y_tgt": "rec_tgt", "y_rec": "rec", "y_rec_yd": "rec_yd", "y_rec_td": "rec_td", "y_car": "rush_att",
    "y_rush_yd": "rush_yd", "y_rush_td": "rush_td", "y_pass_att": "pass_att", "y_pass_cmp": "pass_cmp",
    "y_pass_yd": "pass_yd", "y_pass_td": "pass_td", "y_int": "pass_int", "y_fum": "fum_lost", "y_snaps": "off_snp",
    "y_fgm": "fgm", "y_fga": "fga", "y_xpm": "xpm", "y_def_pa": "pts_allow", "y_def_sack": "sack",
    "y_def_int": "int", "y_def_td": "def_td",
}


def league_scoring(cache_dir=None, league_id=None) -> dict:
    """The league's scoring settings from the cached league file (config.json's league id)."""
    if league_id is None:
        league_id = json.loads((ROOT / "config.json").read_text())["league_id"]
    p = Path(cache_dir or CACHE) / f"sleeper_league_{league_id}.json"
    if not p.exists():
        from sources import Fetcher
        return Fetcher(Path(cache_dir or CACHE)).sleeper_cached(f"/league/{league_id}", float("inf"))["scoring_settings"]
    return json.loads(p.read_text())["scoring_settings"]


LOG = logging.getLogger("fs_facts")


def _sleeper_file(files: Files, path: str, fetch_ok: bool):
    """A Sleeper root file from the cache as it is; fetched (and cached by the Fetcher) only when missing.
    A file neither cached nor fetched is recorded in `files.missing` (the caller decides how loud to be)."""
    from sources import Fetcher
    f = Fetcher(files.dir)
    p = f.root_cache_file(path)
    if p.exists():
        return json.loads(p.read_text()), p
    if files.fetch and fetch_ok:
        try:
            return f.sleeper_root_cached(path, float("inf")), p
        except Exception as e:  # noqa: BLE001  (not published)
            if files.log:
                files.log(f"missing {p.name}: {e}")
    files.missing.append(p.name)
    return None, None


def _sleeper_pid(player_id, sl_map):
    if not player_id:
        return None
    if player_id.isdigit():
        return sl_map.get(player_id)
    if player_id.startswith("TEAM_"):
        return None
    return "DEF_" + team(player_id)


def label_rows(season: int, week: int, recs: list, scoring: dict, sl_map: dict) -> dict:
    """{pid: label dict} for one week's Sleeper stat lines."""
    import actuals
    out = {}
    for r in recs:
        pid = _sleeper_pid(r.get("player_id"), sl_map)
        if pid is None:
            continue
        st = r.get("stats") or {}
        prev = out.get(pid)
        if prev is not None and prev["_n"] >= len(st):
            continue
        d = {"_n": len(st), "y_pts": actuals.score(st, scoring) if st else None,
             "y_played": int(actuals.played(st)) if st else 0}
        for k, s in LABEL_PARTS.items():
            d[k] = (st.get(s, 0) if st else None)
        snp, tm = st.get("off_snp"), st.get("tm_off_snp")
        d["y_snap_sh"] = round(snp / tm, 4) if snp is not None and tm else (0.0 if st and tm else None)
        out[pid] = d
    return out


def _weeks(season):
    return range(1, 18 if season <= 2020 else 19)


def _write(root, table, season, rows: dict, stamp):
    keys = sorted(rows)
    cols = sorted({c for d in rows.values() for c in d if not c.startswith("_")})
    kcols = {"season": [k[0] for k in keys], "week": [k[1] for k in keys], "pid": [k[2] for k in keys]}
    data = {c: [rows[k].get(c) for k in keys] for c in cols}
    header = {"v": FS.STORE_VERSION, "table": table, "season": season, "n": len(keys), "built": stamp,
              "facts_through": stamp, "loader": LOADER_VERSION}
    path = FS.part_path(root, table, season)
    FS.write_table(path, header, kcols, data)
    return path


def labels(season, cache_dir=None, fetch=True, scoring=None) -> tuple[dict, str]:
    """({(season, week, pid): label dict}, stamp) for one season."""
    files = Files(cache_dir, fetch)
    scoring = scoring or league_scoring(cache_dir)
    sl = id_maps(files)["sleeper"]
    out, h, absent = {}, hashlib.sha1(), []
    for w in _weeks(season):
        recs, p = _sleeper_file(files, f"/stats/nfl/{season}/{w}?season_type=regular", fetch)
        if not recs:
            absent.append(files.missing[-1] if p is None and files.missing else f"week {w} (empty)")
            continue
        for pid, d in label_rows(season, w, recs, scoring, sl).items():
            out[(season, w, pid)] = d
            h.update(f"{w}|{pid}|{d['y_pts']}|{d['y_played']}\x1f".encode())
    if absent:   # loud: a missing stat file leaves that week's rows without a label (unplayed weeks land here too)
        LOG.warning("labels %s: no Sleeper stat line for %d week(s), those rows get no label: %s",
                    season, len(absent), ", ".join(absent))
    return out, h.hexdigest()[:16]


def write_labels(seasons, root=None, cache_dir=None, fetch=True) -> list:
    root = Path(root or FS.STORE)
    scoring = league_scoring(cache_dir)
    out = []
    for s in seasons:
        rows, stamp = labels(s, cache_dir, fetch, scoring)
        if rows:
            out.append(_write(root, "lb", s, rows, stamp))
    return out


PROJ_POS = ("QB", "RB", "WR", "TE", "K", "DEF")


def benchmarks(season, cache_dir=None, fetch=False, scoring=None, games: Games | None = None) -> tuple[dict, str]:
    """({(season, week, pid): {"bm_sleeper": points}}, stamp): Sleeper's projection, each line as served before
    the player's kickoff where the cache holds one (actuals.pregame_records on a copy: nothing is written)."""
    import actuals
    files = Files(cache_dir, fetch)
    scoring = scoring or league_scoring(cache_dir)
    sl = id_maps(files)["sleeper"]
    if games is None:
        head, rows = files.csv("games.csv", GAMES_URL)
        games = Games(head, rows)
    out, h = {}, hashlib.sha1()
    for w in _weeks(season):
        served = []
        for pos in PROJ_POS:
            recs, p = _sleeper_file(files, f"/projections/nfl/{season}/{w}?season_type=regular&position%5B%5D={pos}",
                                    fetch)
            if recs:
                served.append((_dt.datetime.fromtimestamp(p.stat().st_mtime, _dt.timezone.utc), recs))
        if not served:
            continue
        kick = {t: g["_ko"] for (s, ww, t), g in games.by_team.items() if s == season and ww == w}
        sp = files.dir / actuals.PREGAME_FILE.format(season=season, week=w)
        store = json.loads(sp.read_text()) if sp.exists() else {}
        for r in actuals.pregame_records(served, kick, dict(store)):
            pid = _sleeper_pid(r.get("player_id"), sl)
            st = r.get("stats") or {}
            if pid is None or not st:
                continue
            v = actuals.score(st, scoring)
            out[(season, w, pid)] = {"bm_sleeper": v}
            h.update(f"{w}|{pid}|{v}\x1f".encode())
    return out, h.hexdigest()[:16]


def write_benchmarks(seasons, root=None, cache_dir=None, fetch=False, extra=None) -> list:
    """`bm_{season}.jsonl.gz`. extra: {column: {(season, week, pid): value}} (the champion's walk-forward number,
    the matrix's number), each column named `bm_*`."""
    root = Path(root or FS.STORE)
    scoring = league_scoring(cache_dir)
    out = []
    for s in seasons:
        rows, stamp = benchmarks(s, cache_dir, fetch, scoring)
        for col, vals in (extra or {}).items():
            if not col.startswith("bm_"):
                raise ValueError(f"{col}: benchmark columns are named bm_*")
            for k, v in vals.items():
                if k[0] == s:
                    rows.setdefault(tuple(k), {})[col] = v
        if rows:
            out.append(_write(root, "bm", s, rows, stamp))
    return out


# ---------------------------------------------------------------------------------------------- summary, CLI
def summary(facts: FS.Facts, season=None) -> dict:
    """{source: {"rows": n, "weeks": (first, last, distinct)}} for one season (all when None)."""
    out = {}
    for src in facts.sources():
        rs = [r for r in facts.rows(src) if season is None or r.get("season", r["known"][0]) == season]
        wk = sorted({r["week"] for r in rs if r.get("week") is not None})
        out[src] = {"rows": len(rs), "weeks": (wk[0], wk[-1], len(wk)) if wk else None}
    return out


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="facts layer: load and summarise one season")
    ap.add_argument("cmd", choices=("check",))
    ap.add_argument("season", type=int)
    ap.add_argument("--no-history", action="store_true")
    a = ap.parse_args(argv)
    timings: dict = {}
    t = time.time()
    facts = load([a.season], history=not a.no_history, log=print, timings=timings)
    total = time.time() - t
    print(f"loaded in {total:.1f} s; stamps {facts.stamps}; missing {facts.fs_missing}")
    print(f"{'source':14} {'rows':>9} {'weeks':>14} {'all rows':>9} {'s':>6}")
    one, every = summary(facts, a.season), summary(facts)
    for src in facts.sources():
        w = one[src]["weeks"]
        print(f"{src:14} {one[src]['rows']:9d} {str(w[0]) + '-' + str(w[1]) + ' (' + str(w[2]) + ')' if w else '-':>14}"
              f" {every[src]['rows']:9d} {timings.get(src, 0):6.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
