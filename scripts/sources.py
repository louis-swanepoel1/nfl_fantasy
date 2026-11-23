"""Data layer: fetch Sleeper and nflverse data, with a small on-disk cache.

Only the standard library is used so the GitHub Action needs no installs.
"""
from __future__ import annotations

import csv
import io
import json
import re
import time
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


def _get(url: str) -> tuple[bytes, dict]:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read(), dict(resp.headers)


class Fetcher:
    """Fetches sources and records when each one was last refreshed."""

    def __init__(self, cache_dir: Path = CACHE):
        self.cache_dir = cache_dir
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.refreshed: dict[str, dict] = {}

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
        return json.loads(path.read_text())

    # ---- nflverse ------------------------------------------------------
    def _csv(self, label: str, url: str, max_age: float = 3 * 3600) -> list[dict]:
        name = re.sub(r"[^A-Za-z0-9_.]", "_", url.rsplit("/", 1)[-1])
        path = self.cache_dir / name
        meta = self.cache_dir / (name + ".meta.json")
        if not (path.exists() and time.time() - path.stat().st_mtime < max_age):
            body, headers = _get(url)
            path.write_bytes(body)
            lm = headers.get("Last-Modified")
            meta.write_text(json.dumps({"fetched_at": iso(_now()), "last_modified": lm}))
        info = json.loads(meta.read_text()) if meta.exists() else {}
        updated = None
        if info.get("last_modified"):
            updated = iso(parsedate_to_datetime(info["last_modified"]))
        self.refreshed[label] = {"fetched_at": info.get("fetched_at"), "source_updated_at": updated}
        return list(csv.DictReader(io.StringIO(path.read_text())))

    def player_weeks(self, season: int) -> list[dict]:
        return self._csv("nflverse player stats",
                         f"{NFLVERSE}/stats_player/stats_player_week_{season}.csv")

    def team_weeks(self, season: int) -> list[dict]:
        return self._csv("nflverse team stats",
                         f"{NFLVERSE}/stats_team/stats_team_week_{season}.csv")

    def snaps(self, season: int) -> list[dict]:
        return self._csv("nflverse snap counts", f"{NFLVERSE}/snap_counts/snap_counts_{season}.csv")

    def injuries(self, season: int) -> list[dict]:
        return self._csv("nflverse injury reports", f"{NFLVERSE}/injuries/injuries_{season}.csv")

    def schedule(self, season: int) -> list[dict]:
        rows = self._csv("nflverse schedule and lines", SCHEDULE_URL)
        return [r for r in rows if r["season"] == str(season) and r["game_type"] == "REG"]


# ---- helpers shared by the model -----------------------------------------

_SUFFIX = re.compile(r"\b(jr|sr|ii|iii|iv|v)\b")


def norm_name(name: str) -> str:
    s = re.sub(r"[^a-z ]", "", (name or "").lower().replace("-", " "))
    s = _SUFFIX.sub("", s)
    return re.sub(r"\s+", "", s)


def nflverse_team(team: str | None) -> str | None:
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
