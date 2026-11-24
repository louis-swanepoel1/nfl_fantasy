"""Man vs zone coverage: each receiver's points per target against man and
against zone, and each defense's man rate (stdlib only).

Source: nflverse pbp participation (`defense_man_zone_type`, 2023 on), joined
to play-by-play for the targeted receiver. Participation is published after
the season, so the current season usually has none: point-in-time features
then fall back to earlier seasons (a defense's man rate from last season, a
receiver's man/zone split from every season before). Seasons without any data
(2020-2022) give a neutral 0.

Cached per season in <cache>/stats_coverage_<season>.json.
"""
from __future__ import annotations

import csv
import io
import json
import time
from collections import defaultdict

from sources import _get

RELEASES = "https://github.com/nflverse/nflverse-data/releases/download"
FIRST = 2023
SHRINK_TARGETS = 15.0   # targets of league-average evidence on each side
MIN_DEF_PLAYS = 60      # labelled dropbacks before a defense's own rate is trusted


def _f(x: str) -> float:
    try:
        return float(x)
    except ValueError:
        return 0.0


def aggregates(f, season: int, current: int) -> dict:
    """{"available", "player": {"gsis|week": [tgt_man, pts_man, tgt_zone, pts_zone]},
    "defense": {"team|week": [man, zone]}}"""
    if season < FIRST:
        return {"available": False}
    cache = f.cache_dir / f"stats_coverage_{season}.json"
    max_age = 365 * 86400 if season < current else 86400
    if cache.exists() and time.time() - cache.stat().st_mtime < max_age:
        return json.loads(cache.read_text())
    try:
        body, _ = _get(f"{RELEASES}/pbp_participation/pbp_participation_{season}.csv", tries=1)
    except Exception:  # noqa: BLE001  (not published yet: the usual case for the current season)
        out = {"available": False}
        cache.write_text(json.dumps(out))
        return out
    label = {}
    rd = csv.DictReader(io.StringIO(body.decode("utf-8")))
    for r in rd:
        mz = (r.get("defense_man_zone_type") or "").upper()
        if mz.startswith("MAN") or mz.startswith("ZONE"):
            label[(r["nflverse_game_id"], r["play_id"])] = "man" if mz.startswith("MAN") else "zone"
    del body
    pbp, _ = _get(f"https://github.com/nflverse/nflverse-data/releases/download/pbp/play_by_play_{season}.csv")
    reader = csv.reader(io.StringIO(pbp.decode("utf-8")))
    head = next(reader)
    ix = {k: head.index(k) for k in ("game_id", "play_id", "season_type", "week", "posteam", "defteam",
                                     "pass_attempt", "receiver_player_id", "complete_pass", "yards_gained",
                                     "pass_touchdown")}
    player = defaultdict(lambda: [0, 0.0, 0, 0.0])
    defense = defaultdict(lambda: [0, 0])
    for row in reader:
        if row[ix["season_type"]] != "REG" or row[ix["pass_attempt"]] != "1":
            continue
        mz = label.get((row[ix["game_id"]], row[ix["play_id"]].split(".")[0]))
        if not mz:
            continue
        wk = int(row[ix["week"]])
        defense[f"{row[ix['defteam']]}|{wk}"][0 if mz == "man" else 1] += 1
        rec = row[ix["receiver_player_id"]]
        if rec and rec != "NA":
            done = _f(row[ix["complete_pass"]])
            pts = done + 0.1 * _f(row[ix["yards_gained"]]) * done + 6 * _f(row[ix["pass_touchdown"]])
            p = player[f"{rec}|{wk}"]
            if mz == "man":
                p[0] += 1; p[1] += pts
            else:
                p[2] += 1; p[3] += pts
    out = {"available": bool(defense), "player": dict(player), "defense": dict(defense)}
    cache.write_text(json.dumps(out))
    return out


class Coverage:
    """Point-in-time man/zone features from per-season aggregates."""

    def __init__(self, by_season: dict):
        self.by_season = by_season  # season -> aggregates()
        self._avg = {}
        self.idx = {}  # season -> gsis -> [(week, [tgt_man, pts_man, tgt_zone, pts_zone])]
        for s, a in by_season.items():
            per = defaultdict(list)
            for key, v in (a or {}).get("player", {}).items():
                g, wk = key.rsplit("|", 1)
                per[g].append((int(wk), v))
            self.idx[s] = per

    def _league(self, season: int) -> tuple[float, float] | None:
        """(man rate, points per target) for a season with data."""
        if season in self._avg:
            return self._avg[season]
        a = self.by_season.get(season) or {}
        if not a.get("available"):
            self._avg[season] = None
            return None
        man = sum(v[0] for v in a["defense"].values())
        tot = man + sum(v[1] for v in a["defense"].values())
        tg = sum(v[0] + v[2] for v in a["player"].values())
        pts = sum(v[1] + v[3] for v in a["player"].values())
        self._avg[season] = (man / tot if tot else 0.3, pts / tg if tg else 1.8)
        return self._avg[season]

    def man_rate(self, team: str, season: int, week: int) -> float | None:
        """Defense's man rate before (season, week), minus that season's league rate:
        this season's games when there are enough, else last season's."""
        for s, last in ((season, week), (season - 1, 99)):
            a = self.by_season.get(s) or {}
            lg = self._league(s)
            if not a.get("available") or lg is None:
                continue
            man = zone = 0
            for wk in range(last - 1, 0, -1):
                v = a["defense"].get(f"{team}|{wk}")
                if v:
                    man += v[0]; zone += v[1]
            if man + zone >= MIN_DEF_PLAYS:
                return man / (man + zone) - lg[0]
        return None

    def split(self, gsis: str, season: int, week: int) -> float | None:
        """Receiver's points per target vs man minus vs zone, every labelled target
        before (season, week), each side shrunk to the league average."""
        tm = pm = tz = pz = 0.0
        ppt = []
        for s in self.by_season:
            if s > season or self._league(s) is None:
                continue
            ppt.append(self._league(s)[1])
            for wk, v in self.idx[s].get(gsis, ()):
                if s < season or wk < week:
                    tm += v[0]; pm += v[1]; tz += v[2]; pz += v[3]
        if not ppt or tm + tz == 0:
            return None
        avg = sum(ppt) / len(ppt)
        k = SHRINK_TARGETS
        return (pm + k * avg) / (tm + k) - (pz + k * avg) / (tz + k)

    def edge(self, gsis: str | None, team_opp: str, season: int, week: int, exp_targets: float) -> float:
        """Expected extra points from the matchup: split x (opponent man rate - league) x targets."""
        if not gsis:
            return 0.0
        sp = self.split(gsis, season, week)
        mr = self.man_rate(team_opp, season, week)
        if sp is None or mr is None:
            return 0.0
        return sp * mr * (exp_targets or 0.0)
