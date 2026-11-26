"""Two more views on every own-model evaluation (stdlib; the owner's direction, 27 Nov 2026).

Tests stay week by week and row by row (rolling origin, identical rows, paired and clustered
by team-game). Each evaluation also reports:

1. Event subsets: rows where a change should have an immediate, large effect.
     qb_change     the expected starter is new: his first start for the team (no 10+ attempt
                   game in its last 6), not among the starters of the team's recent games, or
                   0.08+ apart on the QB index from the QBs behind his recent numbers
     teammate_out  a WR1, WR2, TE1 or RB1 teammate (by usual targets / carries) expected out
     returner      back from an absence (games missed in a row before this week)
     new_team      a trade or signing: under 3 of his last 16 games for this team, some for another
   All flags are point-in-time fields of the row (own_model.add_fields).

2. Player-season view: for player-seasons whose season-long residual (actual - projection,
   mean over his graded games) is in the top or bottom decile, how fast the projection caught up.
   Selection is symmetric (the mean of the two compared projections' residuals), so neither side
   gains from regression to the mean. Per model:
     - bias by game number (1-4, 5-8, 9-12, 13+) and the cumulative bias after each game;
     - games until the residual halves: the first game k >= 4 at which his trailing 3-game
       residual is at most half his first-3-games residual (same sign); seasons that never get
       there count as censored;
     - the late-season residual (second half of his games), compared paired between models.
"""
from __future__ import annotations

import math
import statistics
from collections import defaultdict

EVENTS = ("qb_change", "teammate_out", "returner", "new_team")
MIN_GAMES = 8         # player-seasons with this many graded games
DECILE = 0.10
BUCKETS = ((1, 4), (5, 8), (9, 12), (13, 99))
QB_DELTA = 0.08       # a QB-quality change he hasn't absorbed (qb_quality's threshold)


def _f(r: dict, k: str) -> float:
    try:
        return float(r.get(k) or 0.0)
    except (TypeError, ValueError):
        return 0.0


def events(r: dict) -> dict:
    """{event: bool} for one row (point-in-time fields only)."""
    return {"qb_change": _f(r, "om_newqb") == 1.0 or _f(r, "om_qchg") == 1.0 or abs(_f(r, "qb_good_delta")) >= QB_DELTA,
            "teammate_out": _f(r, "om_mate_out") == 1.0,
            "returner": _f(r, "om_back") == 1.0,
            "new_team": _f(r, "om_newteam") == 1.0}


def subset_compare(rows: list[dict], a: list, b: list, keep, clusters: list | None = None) -> dict:
    """Paired comparison of projections a and b (gain + = b better, absolute error) on the rows
    where keep(row) is true and both projections and the actual exist; clustered by team-game."""
    from stats import paired_diff
    ea, eb, cl = [], [], []
    for i, r in enumerate(rows):
        if a[i] is None or b[i] is None or r.get("actual") is None or not keep(r):
            continue
        if isinstance(a[i], float) and math.isnan(a[i]) or isinstance(b[i], float) and math.isnan(b[i]):
            continue
        ea.append(a[i] - r["actual"])
        eb.append(b[i] - r["actual"])
        cl.append(clusters[i] if clusters else f"{r['season']}|{r['week']}|{r.get('team')}")
    if not ea:
        return {"n": 0}
    d = paired_diff(ea, eb, cl)
    return {"n": d["n"], "mae_a": round(d["loss_a"], 4), "mae_b": round(d["loss_b"], 4),
            "gain": round(d["mean"], 4), "se": None if d["se"] is None else round(d["se"], 4),
            "z": None if d["z"] is None else round(d["z"], 2),
            "pct": round(d["mean"] / d["loss_a"], 4) if d["loss_a"] else None}


# ---------------------------------------------------------------------------
# Player-season catch-up
# ---------------------------------------------------------------------------
def seasons_of(items: list[dict], models: list[str], min_games: int = MIN_GAMES) -> dict:
    """items: [{"key": player id, "season", "week", "actual", <model>: projection, ...}] (graded rows).
    Returns {(key, season): [items sorted by week]} with min_games+ rows where every model has a value."""
    by = defaultdict(list)
    for it in items:
        if it.get("actual") is None or any(it.get(m) is None for m in models):
            continue
        by[(it["key"], it["season"])].append(it)
    return {k: sorted(v, key=lambda x: x["week"]) for k, v in by.items() if len(v) >= min_games}


def select(ps: dict, models: list[str], decile: float = DECILE) -> dict:
    """{"over": [keys], "under": [keys]}: top / bottom decile of the season-long residual,
    averaged over `models` (symmetric selection)."""
    res = {k: statistics.mean(statistics.mean(g["actual"] - g[m] for m in models) for g in v) for k, v in ps.items()}
    ks = sorted(res, key=lambda k: res[k])
    n = max(1, int(round(decile * len(ks)))) if ks else 0
    return {"over": ks[::-1][:n], "under": ks[:n], "res": res}


def halving(resid: list[float]) -> int | None:
    """Games until the residual halves: the first game k (1-based, k >= 4) whose trailing
    3-game mean residual is at most half the first three games' mean (same sign). None = never."""
    if len(resid) < 4:
        return None
    r0 = statistics.mean(resid[:3])
    if r0 == 0:
        return 3
    for k in range(4, len(resid) + 1):
        tr = statistics.mean(resid[k - 3:k])
        if (r0 > 0 and tr <= r0 / 2) or (r0 < 0 and tr >= r0 / 2):
            return k
    return None


def catch_up(ps: dict, keys: list, model: str) -> dict:
    """The catch-up summary of one model over the selected player-seasons."""
    by_bucket = defaultdict(list)
    cum = defaultdict(list)
    halves, never, late = [], 0, []
    for k in keys:
        rs = [g["actual"] - g[model] for g in ps[k]]
        for i, e in enumerate(rs, 1):
            for lo, hi in BUCKETS:
                if lo <= i <= hi:
                    by_bucket[f"{lo}-{hi if hi < 99 else '+'}"].append(e)
            cum[i].append(statistics.mean(rs[:i]))
        h = halving(rs)
        if h is None:
            never += 1
        else:
            halves.append(h)
        late.append(statistics.mean(rs[len(rs) // 2:]))
    return {"n": len(keys),
            "bias_by_game": {b: round(statistics.mean(v), 2) for b, v in by_bucket.items()},
            "cum_bias": {i: round(statistics.mean(v), 2) for i, v in sorted(cum.items()) if len(v) >= max(3, len(keys) // 3)},
            "halves_median": statistics.median(halves) if halves else None, "never_halves": never,
            "late_resid": round(statistics.mean(late), 3) if late else None,
            "late_abs": round(statistics.mean(abs(x) for x in late), 3) if late else None}


def player_season_view(items: list[dict], a: str, b: str, min_games: int = MIN_GAMES) -> dict:
    """Model a against model b on the decile player-seasons: each one's catch-up, and the paired
    difference in late-season absolute residual (+ = b closer)."""
    ps = seasons_of(items, [a, b], min_games)
    sel = select(ps, [a, b])
    out = {"player_seasons": len(ps)}
    for side in ("over", "under"):
        keys = sel[side]
        ca, cb = catch_up(ps, keys, a), catch_up(ps, keys, b)
        diffs = []
        for k in keys:
            rs_a = [g["actual"] - g[a] for g in ps[k]]
            rs_b = [g["actual"] - g[b] for g in ps[k]]
            h = len(rs_a) // 2
            diffs.append(abs(statistics.mean(rs_a[h:])) - abs(statistics.mean(rs_b[h:])))
        gain = statistics.mean(diffs) if diffs else 0.0
        se = statistics.stdev(diffs) / math.sqrt(len(diffs)) if len(diffs) > 1 else None
        out[side] = {a: ca, b: cb, "late_gain": round(gain, 3), "late_se": None if se is None else round(se, 3),
                     "late_z": round(gain / se, 2) if se else None,
                     "examples": [f"{k[0]} {k[1]} ({sel['res'][k]:+.1f})" for k in keys[:5]]}
    return out


def player_track(items: list[dict], key, season: int, models: list[str]) -> list[dict]:
    """One player-season week by week: actual, each model's projection and the cumulative bias."""
    rows = sorted((it for it in items if it["key"] == key and it["season"] == season), key=lambda x: x["week"])
    out, acc = [], defaultdict(list)
    for it in rows:
        d = {"week": it["week"], "actual": it["actual"]}
        for m in models:
            if it.get(m) is not None:
                d[m] = round(it[m], 1)
                if it.get("actual") is not None:
                    acc[m].append(it["actual"] - it[m])
                    d[f"cum_{m}"] = round(statistics.mean(acc[m]), 1)
        out.append(d)
    return out
