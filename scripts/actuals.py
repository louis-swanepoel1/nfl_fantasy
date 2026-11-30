"""Actual fantasy points from Sleeper's own weekly stat lines.

Sleeper scores a week as sum(stat * scoring_settings[stat]), so applying the
league's settings to its stat lines reproduces league scoring exactly,
including bonuses (40+ plays, long TDs, pick-sixes) that weekly nflverse
stats can't see. Used by the backtest to score projections against reality.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone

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
    refetched (LIVE); otherwise the cached file (PAST). Each player's line is the one Sleeper
    served before his kickoff where we hold one (pregame_records): Sleeper edits the file after
    the games (Strange, Week 12 of 2026: hurt in the game, ruled out, his projection stripped)."""
    try:
        recs = _pregame_files(f, season, week, LIVE if live else PAST)
    except Exception:  # noqa: BLE001  (no schedule or fetcher without a cache: the file as served)
        recs = _proj_files(f, season, week, LIVE if live else PAST)
    return {r["player_id"]: r.get("stats") or {} for r in recs if r.get("player_id")}


# Sleeper's projection lines as last served before each player's kickoff, per week
# (.cache/sleeper_proj_pregame_<season>_<WW>.json: {player id: {"stats", "as_of"}}).
PREGAME_FILE = "sleeper_proj_pregame_{season}_{week:02d}.json"


def pregame_records(files: list[tuple[datetime, list[dict]]], kickoffs: dict, store: dict) -> list[dict]:
    """Point-in-time Sleeper projection records. files: [(when Sleeper served it, records)];
    kickoffs: {nflverse team: kickoff (UTC)}; store: {player id: {"stats", "as_of"}}, updated in
    place with every line served before that player's kickoff (the latest wins). A record served
    after his kickoff is replaced by the stored pre-kickoff line; without one it stands as served.
    A player in the store whose record has since gone from the file is kept after kickoff."""
    from sources import nflverse_team
    out, seen = [], set()
    for served, recs in files:
        stamp = served.strftime("%Y-%m-%dT%H:%M:%SZ")
        for r in recs:
            pid = r.get("player_id")
            ko = kickoffs.get(nflverse_team(r.get("team")))
            seen.add(pid)
            if not pid or ko is None:
                out.append(r)
            elif served < ko:
                prev = store.get(pid)
                if not prev or prev.get("as_of", "") <= stamp:
                    store[pid] = {"stats": r.get("stats") or {}, "as_of": stamp, "team": r.get("team")}
                out.append(r)
            elif pid in store:
                out.append({**r, "stats": store[pid]["stats"], "pregame_as_of": store[pid]["as_of"]})
            else:
                out.append(r)
    for pid, e in store.items():
        if pid not in seen:
            out.append({"player_id": pid, "team": e.get("team"), "stats": e["stats"], "pregame_as_of": e["as_of"]})
    return out


def _week_kickoffs(f: Fetcher, season: int, week: int) -> dict:
    from sources import kickoff_utc
    memo = f.__dict__.setdefault("_week_kickoffs", {})
    if (season, week) not in memo:
        out = {}
        for g in f.schedule_all():
            if int(g["season"]) == int(season) and int(g["week"]) == int(week):
                out[g["home_team"]] = out[g["away_team"]] = kickoff_utc(g)
        memo[(season, week)] = out
    return memo[(season, week)]


def _pregame_files(f: Fetcher, season: int, week: int, max_age: float) -> list[dict]:
    """The week's projection files with each player's line as served before his kickoff."""
    files = []
    for pos in PROJ_POS:
        path = f"/projections/nfl/{season}/{week}?season_type=regular&position%5B%5D={pos}"
        recs = f.sleeper_root_cached(path, max_age) or []
        served = datetime.fromtimestamp(f.root_cache_file(path).stat().st_mtime, timezone.utc)
        files.append((served, recs))
    kickoffs = _week_kickoffs(f, season, week)
    if not kickoffs:
        return [r for _, recs in files for r in recs]
    sp = f.cache_dir / PREGAME_FILE.format(season=season, week=week)
    store = json.loads(sp.read_text()) if sp.exists() else {}
    before = json.dumps(store, sort_keys=True)
    out = pregame_records(files, kickoffs, store)
    if json.dumps(store, sort_keys=True) != before:
        sp.write_text(json.dumps(store, separators=(",", ":")))
    return out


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
