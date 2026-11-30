"""Actual fantasy points from Sleeper's own weekly stat lines.

Sleeper scores a week as sum(stat * scoring_settings[stat]), so applying the
league's settings to its stat lines reproduces league scoring exactly,
including bonuses (40+ plays, long TDs, pick-sixes) that weekly nflverse
stats can't see. Used by the backtest to score projections against reality.
"""
from __future__ import annotations

from sources import Fetcher

PAST = 30 * 86400


def week_stats(f: Fetcher, season: int, week: int, final: bool = True) -> dict[str, dict]:
    path = f"/stats/nfl/{season}/{week}?season_type=regular"
    rows = f.sleeper_root_cached(path, PAST if final else 3600)
    return {r["player_id"]: r.get("stats") or {} for r in rows if r.get("player_id")}


PROJ_POS = ("QB", "RB", "WR", "TE", "K", "DEF")
# The coming week's files are refetched by every live build: Sleeper's projection moves with
# the news (a QB ruled out lowers his receivers), and the player objects inside carry
# Sleeper's current injury statuses, which /players/nfl (fetched once a day) can't.
LIVE = 15 * 60


def _proj_files(f: Fetcher, season: int, week: int, max_age: float) -> list[dict]:
    out = []
    for pos in PROJ_POS:
        path = f"/projections/nfl/{season}/{week}?season_type=regular&position%5B%5D={pos}"
        out += f.sleeper_root_cached(path, max_age) or []
    return out


def week_projections(f: Fetcher, season: int, week: int, live: bool = False) -> dict[str, dict]:
    """Sleeper's own pre-week projections: a free benchmark to beat. live: the coming week,
    refetched (LIVE); otherwise the cached file (PAST)."""
    return {r["player_id"]: r.get("stats") or {} for r in _proj_files(f, season, week, LIVE if live else PAST)
            if r.get("player_id")}


STATUS_FIELDS = ("injury_status", "injury_body_part")


def live_statuses(f: Fetcher, season: int, week: int) -> dict[str, dict]:
    """{Sleeper id: {"injury_status", "injury_body_part"}} as Sleeper has them now, from the
    player objects in this week's projection files (refetched, LIVE). Every projected player
    is listed, healthy ones with None, so a cleared status clears."""
    out = {}
    for r in _proj_files(f, season, week, LIVE):
        p = r.get("player")
        if r.get("player_id") and isinstance(p, dict) and "injury_status" in p:
            out[r["player_id"]] = {k: p.get(k) for k in STATUS_FIELDS}
    return out


def live_players(f: Fetcher, season: int, week: int) -> dict[str, dict]:
    """{Sleeper id: player object} from this week's projection files (the copies live_statuses
    just fetched: cached for LIVE seconds), for the ledger's news record (features.live_news)."""
    return {r["player_id"]: r["player"] for r in _proj_files(f, season, week, LIVE)
            if r.get("player_id") and isinstance(r.get("player"), dict)}


def score(stats: dict, scoring: dict) -> float:
    return round(sum(v * scoring[k] for k, v in stats.items() if k in scoring and isinstance(v, (int, float))), 2)


def played(stats: dict) -> bool:
    """Took the field: games played or offensive snaps. ("gms_active" alone
    also counts healthy scratches who never played a snap.)"""
    return bool(stats.get("gp") or stats.get("off_snp"))
