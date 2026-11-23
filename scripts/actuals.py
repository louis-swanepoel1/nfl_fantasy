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


def week_projections(f: Fetcher, season: int, week: int) -> dict[str, dict]:
    """Sleeper's own pre-week projections: a free benchmark to beat."""
    out = {}
    for pos in ("QB", "RB", "WR", "TE", "K", "DEF"):
        path = f"/projections/nfl/{season}/{week}?season_type=regular&position%5B%5D={pos}"
        for r in f.sleeper_root_cached(path, PAST):
            if r.get("player_id"):
                out[r["player_id"]] = r.get("stats") or {}
    return out


def score(stats: dict, scoring: dict) -> float:
    return round(sum(v * scoring[k] for k, v in stats.items() if k in scoring and isinstance(v, (int, float))), 2)


def played(stats: dict) -> bool:
    """Took the field: games played or offensive snaps. ("gms_active" alone
    also counts healthy scratches who never played a snap.)"""
    return bool(stats.get("gp") or stats.get("off_snp"))
