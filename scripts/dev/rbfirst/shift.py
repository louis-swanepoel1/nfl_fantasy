"""RB first game: the registered shift, pure helpers (standard library only; tests/test_rbfirst.py).
Definitions: scripts/dev/rbfirst/reg.py's docstring (binding). Nothing here reads a file.

    estimate      n/(n+K) x [centre(actual - served on T) - centre(actual - served on B)] from the rows given
    by_season     {Y: d_Y} from the seasons before Y only (the first season: 0), plus the value for the next season
    by_week       {(season, week): d} from every earlier (season, week), same season's earlier weeks included
    apply         max(served + d, 0)
    after         the after number for every frame row: T rows shifted, every other row exactly as served
"""
from __future__ import annotations

import statistics

K = 20


def resid(rows):
    return [r["actual"] - r["served"] for r in rows]


def _centre(xs, how):
    return statistics.median(xs) if how == "median" else statistics.fmean(xs)


def estimate(t_prev, b_prev, k=K, how="median", net=True):
    """The shift from the rows given (the caller passes earlier rows only). No T row: 0. Net of the baseline's
    centre when net (no baseline row: 0, nothing to net against). Not clipped."""
    n = len(t_prev)
    if not n or (net and not b_prev):
        return 0.0
    raw = _centre(resid(t_prev), how) - (_centre(resid(b_prev), how) if net else 0.0)
    return n / (n + k) * raw


def by_season(T, B, seasons, k=K, how="median", net=True):
    """{Y: d_Y} for each scored season, from rows of seasons < Y only; "next": the value all the seasons give."""
    out = {y: estimate([r for r in T if r["season"] < y], [r for r in B if r["season"] < y], k, how, net)
           for y in seasons}
    nxt = max(seasons) + 1
    out["next"] = estimate([r for r in T if r["season"] < nxt], [r for r in B if r["season"] < nxt], k, how, net)
    return out


def by_week(T, B, k=K, how="median", net=True):
    """{(season, week): d} for every T team-week, from rows of every earlier (season, week)."""
    out = {}
    for key in sorted({(r["season"], r["week"]) for r in T}):
        out[key] = estimate([r for r in T if (r["season"], r["week"]) < key],
                            [r for r in B if (r["season"], r["week"]) < key], k, how, net)
    return out


def apply(served, d):
    """served' = max(served + d, 0); d 0 returns served exactly."""
    return served if not d else max(served + d, 0.0)


def key_of(r):
    return (r["season"], r["week"], r.get("gsis") or r.get("pid"))


def after(frame, tkeys, d_of):
    """The after number per frame row (dicts: season, week, pid, served). tkeys: the T rows' (season, week, gsis);
    d_of(row) -> that row's shift. A row outside T is returned exactly as served."""
    return [apply(r["served"], d_of(r)) if key_of(r) in tkeys else r["served"] for r in frame]
