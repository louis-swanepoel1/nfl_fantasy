"""Honest uncertainty for model comparisons and the season scorecard (stdlib only).

Player-weeks from the same game are not independent: a shootout lifts every
pass catcher in it, a washout sinks them together. So every standard error here
is cluster-robust by team-game (season, week and the two teams in that game):

    mean  = (1/n) sum_i d_i
    var   = G/(G-1) * sum_g (sum_{i in g} (d_i - mean))^2 / n^2      (CR1)
    se    = sqrt(var)

With every row its own cluster this is exactly the textbook stdev/sqrt(n).
With fewer than MIN_CLUSTERS clusters there is no trustworthy SE, so `se` and
`z` are None (except when every difference is exactly zero: then SE is 0).

    paired_diff(errors_a, errors_b, clusters)   # is B more accurate than A?
    scorecard(rows)                              # season calibration report
"""
from __future__ import annotations

import math
from collections import defaultdict

MIN_CLUSTERS = 5     # below this, a cluster-robust SE is too noisy to quote
WARN_SE = 2.0        # a gap is worth a warning at 2+ standard errors ...
WARN_MIN_WEEKS = 3   # ... once at least this many weeks are graded
NOMINAL_TAIL = 0.10  # p10 / p90: 10% of results should fall below / above each


def game_cluster(season, week, team, opp=None) -> str:
    """Cluster key for a team-game: season, week and the sorted pair of teams."""
    pair = sorted(t for t in (team, opp) if t) or ["?"]
    return f"{season}-{int(week):02d}-{'-'.join(pair)}"


def cluster_mean(values: list[float], clusters: list | None = None) -> dict:
    """Mean of `values` with a cluster-robust SE. Without clusters, each row is its own."""
    n = len(values)
    if clusters is None:
        clusters = list(range(n))
    if len(clusters) != n:
        raise ValueError("values and clusters must be the same length")
    if n == 0:
        return {"mean": 0.0, "se": None, "z": None, "n": 0, "n_clusters": 0}
    mean = math.fsum(values) / n
    sums = defaultdict(float)
    for v, g in zip(values, clusters):
        sums[g] += v - mean
    G = len(sums)
    if all(v == values[0] for v in values) and mean == 0.0:
        se = 0.0
    elif G < MIN_CLUSTERS:
        se = None
    else:
        se = math.sqrt(G / (G - 1) * math.fsum(s * s for s in sums.values())) / n
    return {"mean": mean, "se": se, "z": _z(mean, se), "n": n, "n_clusters": G}


def _z(mean: float, se: float | None) -> float | None:
    if se is None:
        return None
    if se == 0.0:
        return 0.0 if mean == 0.0 else None  # no spread at all: undefined, never "significant"
    return mean / se


def paired_diff(errors_a: list[float], errors_b: list[float], clusters: list | None = None,
                squared: bool = False) -> dict:
    """Is model B more accurate than model A on the same rows?

    errors_* are signed residuals (prediction - actual), row-aligned. Per row
    d = loss(A) - loss(B), with loss = |e| (or e^2 with squared=True), so a
    positive mean means B has the lower error. `z` = mean / se; clusters are
    team-game keys (see game_cluster). Identical inputs give mean 0, se 0, z 0.
    """
    if len(errors_a) != len(errors_b):
        raise ValueError("paired errors must be row-aligned")
    loss = (lambda e: e * e) if squared else abs
    d = [loss(a) - loss(b) for a, b in zip(errors_a, errors_b)]
    out = cluster_mean(d, clusters)
    out["loss_a"] = math.fsum(loss(a) for a in errors_a) / len(d) if d else 0.0
    out["loss_b"] = math.fsum(loss(b) for b in errors_b) / len(d) if d else 0.0
    return out


# ---------------------------------------------------------------------------
# Season scorecard
# ---------------------------------------------------------------------------
REVISIT = {
    "QB": "the QB design (Sleeper's projection as is, or recalibrated)",
    "RB": "the RB factors and committee/role inputs",
    "WR": "the RB/WR/TE model's target-share and pass-volume inputs",
    "TE": "the TE design and its target-share inputs",
    "K": "the kicker model (implied points, dome, distance residual)",
    "DEF": "the defense model (opponent implied points, sacks and takeaways)",
    "ALL": "the season weighting and intercepts of every design",
}


def _r(x, k=2):
    return None if x is None else round(x, k)


def _summary(rows: list[dict], clusters: list) -> dict:
    bias = cluster_mean([r["actual"] - r["projection"] for r in rows], clusters)
    out = {"n": len(rows), "n_clusters": bias["n_clusters"],
           "bias": _r(bias["mean"]), "bias_se": _r(bias["se"]), "bias_z": _r(bias["z"]),
           "mae": _r(math.fsum(abs(r["actual"] - r["projection"]) for r in rows) / len(rows)) if rows else None,
           "discounted": sum(1 for r in rows if (r.get("p_play") if r.get("p_play") is not None else 1.0) < 1.0)}
    # Median projections (matrix.CALIBRATE_POS): the level check is the share of players
    # who played and scored under the projection, which should be about half.
    played = [(r, g) for r, g in zip(rows, clusters) if r.get("played", True)]
    if played:
        u = cluster_mean([1.0 if r["actual"] < r["projection"] else 0.0 for r, _ in played], [g for _, g in played])
        n_u = len(played)
        se = max(u["se"] or 0.0, math.sqrt(0.25 / n_u)) if u["n_clusters"] >= MIN_CLUSTERS else None
        out["under"] = {"share": _r(u["mean"], 3), "expected": 0.5, "se": _r(se, 3),
                        "z": _r(None if se is None else (u["mean"] - 0.5) / se)}
    ranged = [(r, g) for r, g in zip(rows, clusters) if r.get("p10") is not None and r.get("p90") is not None]
    if ranged:
        n = len(ranged)
        null_se = math.sqrt(NOMINAL_TAIL * (1 - NOMINAL_TAIL) / n)
        for side, hit in (("below_p10", lambda r: r["actual"] < r["p10"]), ("above_p90", lambda r: r["actual"] > r["p90"])):
            c = cluster_mean([1.0 if hit(r) else 0.0 for r, _ in ranged], [g for _, g in ranged])
            se = max(c["se"] or 0.0, null_se) if c["n_clusters"] >= MIN_CLUSTERS else None
            gap = c["mean"] - NOMINAL_TAIL
            out[side] = {"share": _r(c["mean"], 3), "expected": NOMINAL_TAIL, "se": _r(se, 3),
                         "z": _r(None if se is None else gap / se)}
        out["ranged_n"] = n
    pp = [(r, g) for r, g in zip(rows, clusters) if r.get("p_play") is not None]
    if pp:
        y = [1.0 if r.get("played") else 0.0 for r, _ in pp]
        model_err = [r["p_play"] - yi for (r, _), yi in zip(pp, y)]
        everyone = [1.0 - yi for yi in y]
        d = paired_diff(everyone, model_err, [g for _, g in pp], squared=True)  # + = ours beats "everyone plays"
        out["brier"] = {"model": _r(d["loss_b"], 4), "everyone_plays": _r(d["loss_a"], 4),
                        "gain": _r(d["mean"], 4), "se": _r(d["se"], 4), "z": _r(d["z"])}
    return out


def scorecard(rows: list[dict], median_pos: tuple = ()) -> dict:
    """Calibration of graded player-weeks.

    Each row: projection, actual, played, pos, week, optional p_play, p10, p90
    and cluster (team-game key; without it each row is its own cluster).
    Returns weeks graded, per position and overall n, bias (actual - projected)
    +- SE, MAE, tail coverage when ranges exist, P(active) Brier against
    "everyone plays", and plain-English warnings for gaps of 2+ SE once 3+
    weeks are graded.
    """
    rows = [r for r in rows if r.get("projection") is not None and r.get("actual") is not None]
    weeks = sorted({(r.get("season"), r["week"]) for r in rows if r.get("week") is not None})
    clusters = [r.get("cluster", ("row", i)) for i, r in enumerate(rows)]
    by_pos = defaultdict(list)
    for r, g in zip(rows, clusters):
        by_pos[r.get("pos") or "?"].append((r, g))
    order = ["QB", "RB", "WR", "TE", "K", "DEF"]
    positions = {}
    for pos in sorted(by_pos, key=lambda p: (order.index(p) if p in order else 99, p)):
        rs = by_pos[pos]
        positions[pos] = _summary([r for r, _ in rs], [g for _, g in rs])
    overall = _summary(rows, clusters) if rows else {"n": 0}
    out = {"weeks_graded": len(weeks), "weeks": [w for _, w in weeks], "n": len(rows),
           "overall": overall, "positions": positions, "warnings": []}
    if len(weeks) >= WARN_MIN_WEEKS:
        out["warnings"] = _warnings({**positions, "ALL": overall}, len(weeks), set(median_pos))
    out["median_pos"] = list(median_pos)
    return out


def _warnings(groups: dict, n_weeks: int, median_pos: set | None = None) -> list[dict]:
    out = []
    median_pos = median_pos or set()
    for pos, s in groups.items():
        label = "All positions" if pos == "ALL" else pos
        if pos in median_pos or (pos == "ALL" and median_pos):
            # A median projection sits below the average by design: check that about
            # half of those who played scored under it instead of the mean bias.
            u = s.get("under") or {}
            if u.get("z") is not None and abs(u["z"]) >= WARN_SE:
                low = u["share"] < 0.5
                out.append({"pos": pos, "kind": "median", "z": u["z"],
                            "message": f"{label}: {u['share']:.0%} of players who played scored under their projection "
                                       f"(expected 50% ± {u['se']:.0%} for a median) over {n_weeks} graded weeks: "
                                       f"projections run {'low' if low else 'high'}.",
                            "revisit": f"Revisit {REVISIT.get(pos, 'this position’s model')} and its median offsets."})
            z = None
        else:
            z = s.get("bias_z")
        if z is not None and abs(z) >= WARN_SE:
            low = s["bias"] > 0
            out.append({"pos": pos, "kind": "bias", "z": z,
                        "message": f"{label}: players scored {abs(s['bias']):.1f} ± {s['bias_se']:.1f} points a game "
                                   f"{'more' if low else 'less'} than projected over {n_weeks} graded weeks "
                                   f"(n {s['n']}): projections run {'low' if low else 'high'}.",
                        "revisit": f"Revisit {REVISIT.get(pos, 'this position’s model')}"
                                   + (f", and whether the chance-of-playing discount is {'too harsh' if low else 'too soft'}."
                                      if s.get("discounted") else ".")})
        for side, word in (("below_p10", "floor"), ("above_p90", "ceiling")):
            c = s.get(side)
            if c and c.get("z") is not None and abs(c["z"]) >= WARN_SE:
                wide = c["share"] < c["expected"]
                out.append({"pos": pos, "kind": side, "z": c["z"],
                            "message": f"{label}: {c['share']:.0%} of results fell {'below the floor' if side == 'below_p10' else 'above the ceiling'} "
                                       f"(expected {c['expected']:.0%} ± {c['se']:.0%}).",
                            "revisit": f"The {word} is {'too cautious: ranges are too wide' if wide else 'too tight: ranges are too narrow'}; "
                                       f"revisit how the range is built for {label}."})
        b = s.get("brier")
        if b and b.get("z") is not None and b["z"] <= -WARN_SE:
            out.append({"pos": pos, "kind": "brier", "z": b["z"],
                        "message": f"{label}: chance of playing scored worse than assuming everyone plays "
                                   f"(Brier {b['model']:.3f} vs {b['everyone_plays']:.3f}).",
                        "revisit": "Revisit the injury-report chance table (status × final practice)."})
    out.sort(key=lambda w: -abs(w["z"]))
    return out
