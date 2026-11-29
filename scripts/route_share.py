"""Route share from nflverse participation: the share of his team's dropbacks a player is on the
field for, a free stand-in for route participation (stdlib only). DORMANT: nflverse has not
published 2026 participation (pbp_participation_2026.csv is a 404 as of 28 Nov 2026), so this
can't run live; research_2026_11_29.md has its measured effect on 2021-25.

Source: nflverse-data release `pbp_participation`, pbp_participation_{season}.csv (2016-2025):
offense_players (gsis ids on the field) per play, joined to play-by-play on (game, play) for
qb_dropback = 1 (no aborted plays, no two-point tries).

Features for a row use only earlier games (`RouteShare.features`):
  rs_l4    mean route share over his last 4 games (this season; last season's fill at half weight)
  rs_s     this season's route share (routes / team dropbacks over his games), shrunk 2 games
           toward last season's (or 0.5)
  rs_tprr  targets per route over his last 16 games, shrunk with 60 routes of the position mean

    python scripts/route_share.py pack <participation dir>   # writes .cache/route_share.json.gz
    python scripts/route_share.py available                  # is the current season published?
"""
from __future__ import annotations

import csv
import gzip
import json
import sys
import urllib.request
from bisect import bisect_left
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / ".cache"
PACKED = CACHE / "route_share.json.gz"
URL = "https://github.com/nflverse/nflverse-data/releases/download/pbp_participation/pbp_participation_{season}.csv"
TPRR_PRIOR = {"RB": 0.17, "WR": 0.20, "TE": 0.17}
TPRR_K = 60.0
FIELDS = ("rs_l4", "rs_s", "rs_tprr")


def season_games(part_csv: Path, pbp_gz: Path) -> dict:
    """{gsis: {week: [team, routes, team dropbacks]}} for one season."""
    drop = {}
    with gzip.open(pbp_gz, "rt", newline="") as fh:
        for r in csv.DictReader(fh):
            if r.get("qb_dropback") in ("1", "1.0") and r.get("aborted_play") not in ("1", "1.0") \
                    and r.get("two_point_attempt") not in ("1", "1.0") and r.get("season_type", "REG") == "REG":
                drop[(r["game_id"], r["play_id"].split(".")[0])] = (r["posteam"], int(r["week"]))
    team_db, on = {}, {}
    with Path(part_csv).open(newline="") as fh:
        for r in csv.DictReader(fh):
            k = (r["nflverse_game_id"], r["play_id"].split(".")[0])
            if k not in drop:
                continue
            team, wk = drop[k]
            team_db[(team, wk)] = team_db.get((team, wk), 0) + 1
            for g in (r.get("offense_players") or "").split(";"):
                if g:
                    key = (g, wk)
                    if key not in on:
                        on[key] = [team, 0]
                    on[key][1] += 1
    out = {}
    for (g, wk), (team, n) in on.items():
        out.setdefault(g, {})[wk] = [team, n, team_db.get((team, wk), 0)]
    return out


def pack(part_dir: Path, seasons=range(2020, 2026), pbp_dir: Path | None = None, dest: Path = PACKED) -> dict:
    pbp_dir = pbp_dir or CACHE / "pbp_raw"
    packed = {}
    for s in seasons:
        p = Path(part_dir) / f"pbp_participation_{s}.csv"
        if p.exists():
            packed[str(s)] = season_games(p, Path(pbp_dir) / f"play_by_play_{s}.csv.gz")
    dest.write_bytes(gzip.compress(json.dumps(packed, separators=(",", ":")).encode(), 9))
    return packed


def load(path: Path = PACKED) -> dict | None:
    return json.loads(gzip.decompress(Path(path).read_bytes())) if Path(path).exists() else None


def available(season: int) -> bool:
    """True once nflverse publishes the season's participation file (the check that wakes this up)."""
    req = urllib.request.Request(URL.format(season=season), method="HEAD")
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.status == 200
    except Exception:  # noqa: BLE001
        return False


class RouteShare:
    def __init__(self, packed: dict, targets: dict | None = None):
        """targets: {(gsis, season, week): targets} for targets per route (nflverse weekly stats)."""
        self.games = {}
        for s, by in packed.items():
            for g, wks in by.items():
                for w, (team, n, db) in wks.items():
                    if db:
                        self.games.setdefault(g, []).append((int(s), int(w), n, db))
        for g in self.games:
            self.games[g].sort()
        self.keys = {g: [(e[0], e[1]) for e in v] for g, v in self.games.items()}
        self.targets = targets or {}
        self.seasons = {int(s) for s in packed}

    def covers(self, season: int) -> bool:
        return season in self.seasons

    def features(self, gsis: str | None, season: int, week: int, pos: str) -> dict:
        if not self.covers(season):
            return dict.fromkeys(FIELDS)
        v = self.games.get(gsis or "") or []
        i = bisect_left(self.keys.get(gsis or "") or [], (season, week))
        past = v[:i]
        cur = [e for e in past if e[0] == season]
        prev = [e for e in past if e[0] == season - 1]
        prev_rs = sum(e[2] for e in prev) / sum(e[3] for e in prev) if prev else 0.5
        l4 = cur[-4:]
        if len(l4) < 4:
            fill = prev[-(4 - len(l4)):]
            num = sum(e[2] / e[3] for e in l4) + 0.5 * sum(e[2] / e[3] for e in fill)
            den = len(l4) + 0.5 * len(fill)
            rs_l4 = num / den if den else prev_rs
        else:
            rs_l4 = sum(e[2] / e[3] for e in l4) / 4
        rs_s = (sum(e[2] for e in cur) / max(sum(e[3] for e in cur), 1) * len(cur) + 2 * prev_rs) / (len(cur) + 2) \
            if cur else prev_rs
        l16 = past[-16:]
        routes = sum(e[2] for e in l16)
        tg = sum(self.targets.get((gsis, e[0], e[1]), 0.0) for e in l16)
        pr = TPRR_PRIOR.get(pos, 0.18)
        return {"rs_l4": rs_l4, "rs_s": rs_s, "rs_tprr": (tg + TPRR_K * pr) / (routes + TPRR_K)}


def main():
    if len(sys.argv) >= 3 and sys.argv[1] == "pack":
        p = pack(Path(sys.argv[2]))
        print({s: len(v) for s, v in p.items()}, f"wrote {PACKED} ({PACKED.stat().st_size / 1e6:.1f} MB)")
    elif len(sys.argv) >= 2 and sys.argv[1] == "available":
        import protocol as P
        print(f"{P.CURRENT} participation published: {available(P.CURRENT)}")
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
