"""Data layer: fetch Sleeper and nflverse data, with a small on-disk cache.

Only the standard library is used so the GitHub Action needs no installs.
"""
from __future__ import annotations

import csv
import json
import re
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / ".cache"
SLEEPER = "https://api.sleeper.app/v1"
NFLVERSE = "https://github.com/nflverse/nflverse-data/releases/download"
SCHEDULE_URL = "https://raw.githubusercontent.com/nflverse/nfldata/master/data/games.csv"
# DynastyProcess's public player ID map: Sleeper id -> nflverse gsis id.
ID_MAP_URL = "https://raw.githubusercontent.com/dynastyprocess/data/master/files/db_playerids.csv"
UA = {"User-Agent": "fantasy-coach/1.0"}

ET = ZoneInfo("America/New_York")
SAST = ZoneInfo("Africa/Johannesburg")

# Sleeper and nflverse disagree on a few team codes.
SLEEPER_TO_NFLVERSE_TEAM = {"LAR": "LA", "JAC": "JAX", "WSH": "WAS"}

# Seconds between Sleeper calls; keeps us far below the 1,000/minute limit.
_SLEEPER_GAP = 0.1
_last_sleeper_call = 0.0


def _now() -> datetime:
    return datetime.now(timezone.utc)


def iso(dt: datetime | None) -> str | None:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if dt else None


def _get(url: str, tries: int = 4) -> tuple[bytes, dict]:
    """GET with retries and backoff: a blip at Sleeper or GitHub shouldn't
    fail the build. A 404 is final (the file really isn't there)."""
    req = urllib.request.Request(url, headers=UA)
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                return resp.read(), dict(resp.headers)
        except urllib.error.HTTPError as e:
            if e.code == 404 or attempt == tries - 1:
                raise
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if attempt == tries - 1:
                raise
        time.sleep(2 ** attempt)
    raise RuntimeError("unreachable")


class Fetcher:
    """Fetches sources and records when each one was last refreshed."""

    def __init__(self, cache_dir: Path = CACHE):
        self.cache_dir = cache_dir
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.refreshed: dict[str, dict] = {}
        # {Sleeper id: {"injury_status", "injury_body_part"}} fresher than /players/nfl (fetched
        # once a day): live builds fill it from this week's projection files
        # (actuals.live_statuses), so team news and inactives reach the next build.
        self.status_overlay: dict[str, dict] = {}

    # ---- Sleeper -------------------------------------------------------
    def sleeper(self, path: str):
        global _last_sleeper_call
        wait = _SLEEPER_GAP - (time.time() - _last_sleeper_call)
        if wait > 0:
            time.sleep(wait)
        body, _ = _get(SLEEPER + path)
        _last_sleeper_call = time.time()
        self.refreshed.setdefault("Sleeper", {"fetched_at": iso(_now())})
        return json.loads(body)

    def sleeper_players(self) -> dict:
        """/players/nfl is ~5 MB: fetch it at most once a day."""
        path = self.cache_dir / "sleeper_players.json"
        if path.exists() and time.time() - path.stat().st_mtime < 24 * 3600:
            fetched = datetime.fromtimestamp(path.stat().st_mtime, timezone.utc)
        else:
            body, _ = _get(SLEEPER + "/players/nfl")
            path.write_bytes(body)
            fetched = _now()
        self.refreshed["Sleeper players"] = {"fetched_at": iso(fetched)}
        players = json.loads(path.read_text())
        for pid, st in self.status_overlay.items():
            if pid in players:
                players[pid].update(st)
        return players

    def root_cache_file(self, path: str) -> Path:
        """Where sleeper_root_cached keeps `path` (its mtime is when Sleeper served it)."""
        return self.cache_dir / ("sleeper_root_" + re.sub(r"[^A-Za-z0-9]", "_", path.strip("/")) + ".json")

    def sleeper_root_cached(self, path: str, max_age: float):
        """Sleeper endpoints outside /v1 (weekly stats and projections)."""
        f = self.root_cache_file(path)
        if f.exists() and time.time() - f.stat().st_mtime < max_age:
            return json.loads(f.read_text())
        body, _ = _get(SLEEPER.rsplit("/v1", 1)[0] + path)
        f.write_bytes(body)
        return json.loads(body)

    def sleeper_cached(self, path: str, max_age: float):
        """For league history that no longer changes (past seasons)."""
        f = self.cache_dir / ("sleeper_" + re.sub(r"[^A-Za-z0-9]", "_", path.strip("/")) + ".json")
        if f.exists() and time.time() - f.stat().st_mtime < max_age:
            return json.loads(f.read_text())
        data = self.sleeper(path)
        f.write_text(json.dumps(data))
        return data

    # ---- nflverse ------------------------------------------------------
    def _csv(self, label: str | None, url: str, max_age: float = 3 * 3600,
             keep: tuple[str, ...] | None = None, where=None) -> list[dict]:
        name = re.sub(r"[^A-Za-z0-9_.]", "_", url.rsplit("/", 1)[-1])
        path = self.cache_dir / name
        meta = self.cache_dir / (name + ".meta.json")
        if not (path.exists() and time.time() - path.stat().st_mtime < max_age):
            body, headers = _get(url)
            path.write_bytes(body)
            lm = headers.get("Last-Modified")
            meta.write_text(json.dumps({"fetched_at": iso(_now()), "last_modified": lm}))
        if label:
            info = json.loads(meta.read_text()) if meta.exists() else {}
            updated = None
            if info.get("last_modified"):
                updated = iso(parsedate_to_datetime(info["last_modified"]))
            self.refreshed[label] = {"fetched_at": info.get("fetched_at"), "source_updated_at": updated}
        out = []
        with path.open(newline="") as fh:
            for row in csv.DictReader(fh):
                if where and not where(row):
                    continue
                out.append({k: row.get(k, "") for k in keep} if keep else row)
        return out

    def _season_csv(self, label: str, kind: str, season: int, current: int, **kw) -> list[dict]:
        # Past seasons are final: re-check them once a week at most.
        age = 3 * 3600 if season >= current else 7 * 24 * 3600
        return self._csv(label if season == current else None,
                         f"{NFLVERSE}/{kind}_{season}.csv", max_age=age, **kw)

    def player_weeks(self, season: int, current: int | None = None) -> list[dict]:
        return self._season_csv("nflverse player stats", "stats_player/stats_player_week", season,
                                current or season, keep=PLAYER_COLS,
                                where=lambda r: r["position"] in PLAYER_POSITIONS)

    def team_weeks(self, season: int, current: int | None = None) -> list[dict]:
        return self._season_csv("nflverse team stats", "stats_team/stats_team_week", season,
                                current or season, keep=TEAM_COLS)

    def snaps(self, season: int, current: int | None = None) -> list[dict]:
        return self._season_csv("nflverse snap counts", "snap_counts/snap_counts", season,
                                current or season, keep=SNAP_COLS,
                                where=lambda r: snap_label_kept(r["position"]))

    def injuries(self, season: int, current: int | None = None) -> list[dict]:
        return self._season_csv("nflverse injury reports", "injuries/injuries", season,
                                current or season, keep=INJURY_COLS,
                                where=lambda r: r["position"] in PLAYER_POSITIONS)

    def weekly_rosters(self, season: int, current: int | None = None) -> list[dict]:
        """nflverse weekly rosters: each week's roster status (ACT, INA, RES; R48 = designated to
        return). scripts/news.py reads only weeks before the one projected."""
        return self._season_csv("nflverse weekly rosters", "weekly_rosters/roster_weekly", season,
                                current or season, keep=ROSTER_COLS,
                                where=lambda r: r["position"] in PLAYER_POSITIONS)

    def schedule_all(self) -> list[dict]:
        rows = self._csv("nflverse schedule and lines", SCHEDULE_URL)
        return [r for r in rows if r["game_type"] == "REG" and int(r["season"]) >= FIRST_SEASON]

    def pfr_map(self) -> dict[str, str]:
        rows = self._csv(None, ID_MAP_URL, max_age=24 * 3600, keep=("pfr_id", "gsis_id"))
        return {r["pfr_id"]: r["gsis_id"] for r in rows
                if r["pfr_id"] not in ("", "NA") and r["gsis_id"] not in ("", "NA")}

    def id_map(self) -> dict[str, str]:
        rows = self._csv("Player ID map (DynastyProcess)", ID_MAP_URL, max_age=24 * 3600,
                         keep=("sleeper_id", "gsis_id"))
        return {r["sleeper_id"]: r["gsis_id"] for r in rows
                if r["sleeper_id"] not in ("", "NA") and r["gsis_id"] not in ("", "NA")}

    def schedule(self, season: int) -> list[dict]:
        return [r for r in self.schedule_all() if r["season"] == str(season)]


FIRST_SEASON = 2020
PLAYER_POSITIONS = {"QB", "RB", "WR", "TE", "FB", "K"}
# Snap counts carry PFR's position labels, not the stats files': some teams' backs are listed "HB"
# (2025 on). Left out, a back has no snap share at all: the default snap4, no snap step or jump, and
# no snaps behind "healthy game" or "played" (owner's report, 2 Dec 2026; reports/research_backfield_split.md).
SNAP_POSITIONS = PLAYER_POSITIONS | {"HB"}


def snap_label_kept(label: str | None) -> bool:
    """Is this snap-count row a QB/RB/WR/TE/FB/K's? The one rule for the board (Fetcher.snaps) and the
    offline tests (own_model_eval.history_from_cache). It stays a whitelist on purpose: snaps join on
    name, team and week, and with every label kept a defender of the same name on the same team (a
    back and a cornerback, 2021) takes the back's row. Dual labels ("WR/R", "RB/W": 2020 only) are
    not kept: tested, not adopted (reports/research_backfield_split.md, section 6)."""
    return label in SNAP_POSITIONS


PLAYER_COLS = (
    "player_id", "player_display_name", "position", "season", "week", "season_type", "game_id",
    "team", "opponent_team", "attempts", "completions", "passing_yards", "passing_tds",
    "passing_interceptions", "passing_2pt_conversions", "carries", "rushing_yards", "rushing_tds",
    "rushing_2pt_conversions", "receptions", "targets", "receiving_yards", "receiving_tds",
    "receiving_2pt_conversions", "target_share", "fumbles_lost_total", "punt_return_yards",
    "passing_40", "rushing_40", "receiving_40", "sacks_suffered",
    "kickoff_return_yards", "special_teams_tds", "fantasy_points_ppr",
    "fg_att", "fg_made_0_19", "fg_made_20_29", "fg_made_30_39", "fg_made_40_49", "fg_made_50_59",
    "fg_made_60_", "fg_missed", "pat_made", "pat_missed",
    "fg_made_list", "fg_missed_list", "fg_blocked_list",   # tries by distance (own_model.KickIndex)
)
TEAM_COLS = (
    "season", "week", "team", "season_type", "opponent_team", "attempts", "targets", "carries",
    "passing_yards", "rushing_yards", "sacks_suffered", "def_sacks", "def_interceptions",
    "fumble_recovery_opp", "def_fumbles_forced", "def_tds", "special_teams_tds", "def_safeties",
    "def_punt_blocks", "def_fg_blocks", "def_pat_blocks", "fg_made", "fg_att",
)
SNAP_COLS = ("game_type", "week", "player", "team", "position", "offense_pct")
INJURY_COLS = ("season", "week", "team", "gsis_id", "full_name", "position",
               "report_primary_injury", "report_status", "practice_primary_injury", "practice_status")
ROSTER_COLS = ("week", "game_type", "gsis_id", "position", "status", "status_description_abbr")


# ---- helpers shared by the model -----------------------------------------

_SUFFIX = re.compile(r"\b(jr|sr|ii|iii|iv|v)\b")


def norm_name(name: str) -> str:
    s = re.sub(r"[^a-z ]", "", (name or "").lower().replace("-", " "))
    s = _SUFFIX.sub("", s)
    return re.sub(r"\s+", "", s)


def nflverse_team(team: str | None) -> str | None:
    """One team code for every comparison: nflverse's. Sleeper's and the page's codes ("LAR", "WSH", "JAC") read
    as nflverse's ("LA", "WAS", "JAX"); anything else unchanged (display.PAGE_TEAM maps the other way)."""
    return SLEEPER_TO_NFLVERSE_TEAM.get(team, team) if team else team


def kickoff_utc(game: dict) -> datetime:
    """nflverse gives kickoff as ET wall-clock time; zoneinfo handles DST."""
    local = datetime.strptime(f"{game['gameday']} {game['gametime']}", "%Y-%m-%d %H:%M")
    return local.replace(tzinfo=ET).astimezone(timezone.utc)


def sast(dt: datetime) -> str:
    return dt.astimezone(SAST).strftime("%a %d %b %H:%M")


def num(x, default: float = 0.0) -> float:
    try:
        return float(x) if x not in (None, "", "NA") else default
    except ValueError:
        return default
