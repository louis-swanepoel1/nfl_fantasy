"""I2: the route-share jump column (standard library; offline research, read by score.py).
reports/research_est_routes_i2.md; registry reports/registry/est_routes.jsonl (idea route_share_jump).

om_b_rte_jump = estimated route share in his last game minus the mean of the (up to) three games before it,
this season and last: the twin of own_model.trend's b_snap_jump. Same games (History.before: games with
published stats strictly before the row's week, season >= s - 1, the last four), same missing-value rule (a
game without a value is skipped among the three before; no value in the last game, or none before it, gives
no jump), 0 when it cannot be computed and 0 on a return row (om_back == 1), as own_model.trend_fields does.

A pack is {season: {gsis: {week: [team, routes, team dropbacks]}}} (est.load() for the estimate,
route_share.pack() for real participation). A game the pack does not hold has no value (unpublished).
"""
from __future__ import annotations

import csv
import statistics
from collections import defaultdict
from pathlib import Path

FIELD = "om_b_rte_jump"
TARGET = 0.10            # the registered targeted rows: |jump| >= 0.10


def shares(pack: dict) -> dict:
    """{(gsis, season, week): route share} from a pack; games without team dropbacks are left out."""
    out = {}
    for s, by in (pack or {}).items():
        for g, wks in by.items():
            for w, (_team, routes, db) in wks.items():
                if db:
                    out[(g, int(s), int(w))] = routes / db
    return out


def jump_of(values: list) -> float | None:
    """own_model.trend's b_snap_jump on the values of his last (up to) four games, oldest first."""
    if not values:
        return None
    pri = [x for x in values[:-1] if x is not None]
    if values[-1] is None or not pri:
        return None
    return values[-1] - statistics.mean(pri)


def last_keys(hist, g, s: int, w: int) -> list:
    """The (season, week) keys trend() reads for the jump: his last four games before (s, w), this season and last."""
    past = hist.before(g, s, w) if g else []
    return [k for k, _ in past if k[0] >= s - 1][-4:]


def raw_jump(hist, sh: dict, g, s: int, w: int) -> float | None:
    return jump_of([sh.get((g, k[0], k[1])) for k in last_keys(hist, g, s, w)])


def field(hist, sh: dict, g, r: dict) -> float:
    """The om_* value of one row: missing = 0; a returner's last game is before his absence, no jump."""
    if r.get("om_back") == 1.0:
        return 0.0
    return raw_jump(hist, sh, g, r["season"], r["week"]) or 0.0


def snap_shares(hist) -> dict:
    """The snap shares trend() reads (History.extra), in the same shape as shares(): the mirror check."""
    return {k: v["snap"] for k, v in hist.extra.items() if v.get("snap") is not None}


# ---------------------------------------------------------------------------
# Depth-chart change at his position on his team since his last game (a slice only)
# ---------------------------------------------------------------------------
TEAM_FIX = {"LAR": "LA", "WSH": "WAS", "OAK": "LV", "SD": "LAC", "STL": "LA"}
DEPTH_TOP = 2     # the first two rungs of the chart at the position


def _t(t: str) -> str:
    return TEAM_FIX.get(t, t)


def depth_charts(cache: Path, seasons, kickoff_day: dict) -> dict:
    """{(season, team, week, pos): frozenset((gsis, rung))} for RB/WR/TE, rungs 1..DEPTH_TOP.
    2019-25: nflverse's weekly chart of that week (Offense, REG). 2026 (dated ESPN snapshots): the latest
    snapshot dated before the day of the team's week-w game (kickoff_day {(season, team, week): 'YYYY-MM-DD'})."""
    out = defaultdict(set)
    for s in seasons:
        p = Path(cache) / f"depth_charts_{s}.csv"
        if not p.exists():
            continue
        with p.open(newline="") as fh:
            rd = csv.DictReader(fh)
            if "club_code" in rd.fieldnames:
                for r in rd:
                    if r["game_type"] != "REG" or r["formation"] != "Offense" or r["position"] not in ("RB", "WR", "TE"):
                        continue
                    try:
                        rung, wk = int(r["depth_team"]), int(r["week"])
                    except ValueError:
                        continue
                    if rung <= DEPTH_TOP and r["gsis_id"]:
                        out[(s, _t(r["club_code"]), wk, r["position"])].add((r["gsis_id"], rung))
            else:
                snaps = defaultdict(lambda: defaultdict(set))      # team -> day -> {(pos, gsis, rung)}
                for r in rd:
                    if r["pos_abb"] not in ("RB", "WR", "TE") or not r["gsis_id"]:
                        continue
                    try:
                        rung = int(r["pos_rank"])
                    except ValueError:
                        continue
                    if rung <= DEPTH_TOP:
                        snaps[_t(r["team"])][r["dt"][:10]].add((r["pos_abb"], r["gsis_id"], rung))
                for (ss, team, wk), day in kickoff_day.items():
                    if ss != s:
                        continue
                    days = [d for d in snaps.get(team, {}) if d < day]
                    if days:
                        for pos, g, rung in snaps[team][max(days)]:
                            out[(s, team, wk, pos)].add((g, rung))
    return {k: frozenset(v) for k, v in out.items()}


def depth_changed(charts: dict, hist, g, r: dict) -> bool:
    """True when the top of the chart at his position on his team this week differs from the week of his last
    game (same season, same team). No last game this season, or a chart missing: False."""
    s, w, team, pos = r["season"], r["week"], _t(r.get("team") or ""), r["pos"]
    past = hist.before(g, s, w) if g else []
    if not past:
        return False
    (ls, lw), gm = past[-1]
    if ls != s or _t(gm.get("team") or "") != team:
        return False
    a, b = charts.get((s, team, lw, pos)), charts.get((s, team, w, pos))
    return a is not None and b is not None and a != b
