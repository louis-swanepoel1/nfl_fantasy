"""Season re-score gaps: shared helpers (offline; numpy). reports/season_rescore_gaps_t1.md.

Every re-score in reports/registry/season_rescore_gaps.jsonl saves the same things, so a recorded pass is never
"not re-checkable" again: the paired comparison of A and B per season ({gain, se, z, n}, gain + = B better, SE
clustered by team-game), the pooled reading (protocol.pooled, seasons equal), pick-right on close pairs
(scripts/pairwise.py, A and B on the same pairs) and protocol.verdict's output. Not read by any build.

    per_season(M, a, b, mask)             {season: {gain, se, z, n, pct, mae_a, mae_b}}
    pooled(per)                           protocol.pooled plus the unrounded gain and se
    close_pairs(rows, a, b, close=1.0)    pick-right of A and of B on A's close pairs, and the pairs B re-orders
    result(...)                           the dict a registry result line holds
    record(reg, idea, variant, result)    Registry.record with numpy values made plain
"""
from __future__ import annotations

import math
import os
import sys
from collections import defaultdict
from pathlib import Path

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_k, "1")
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import pairwise as PW  # noqa: E402
import protocol as P  # noqa: E402

REG = ROOT / "reports" / "registry" / "season_rescore_gaps.jsonl"
SEASONS = tuple(P.ADOPT_SEASONS)
CLOSE = 1.0     # the registered close-pair width (pairwise.CLOSE is 3.0)


def cluster_mean(d, cl):
    """(mean, SE of the mean with rows clustered by `cl`); SE None under two clusters."""
    n = len(d)
    if n == 0:
        return 0.0, None
    mean = float(d.mean())
    _, inv = np.unique(cl, return_inverse=True)
    sums = np.bincount(inv, weights=d - mean)
    G = len(sums)
    if G < 2:
        return mean, None
    return mean, float(np.sqrt(G / (G - 1) * (sums ** 2).sum()) / n)


def per_season(M, a, b, mask=None, seasons=SEASONS):
    """Paired comparison of two numbers on identical graded rows, one per season. M: anything with .graded,
    .season, .y (the points scored) and .cluster (the team-game of each row). gain = mean(|a - y| - |b - y|)."""
    k = np.asarray(M.graded, bool) & ~np.isnan(a) & ~np.isnan(b)
    if mask is not None:
        k = k & mask
    out = {}
    for s in seasons:
        ks = k & (M.season == s)
        if not ks.any():
            continue
        ea, eb = np.abs(a[ks] - M.y[ks]), np.abs(b[ks] - M.y[ks])
        g, se = cluster_mean(ea - eb, M.cluster[ks])
        if se is None:
            z = None
        elif se == 0:
            z = 0.0 if g == 0 else None
        else:
            z = g / se
        out[int(s)] = {"gain": g, "se": se, "z": z, "n": int(ks.sum()), "pct": g / float(ea.mean()),
                       "mae_a": float(ea.mean()), "mae_b": float(eb.mean())}
    return out


def pooled(per):
    """protocol.pooled (seasons equal, protocol.POOLING), plus the gain and SE before its rounding."""
    p = dict(P.pooled(per))
    rows = {s: d for s, d in per.items() if d and d.get("n")}
    if rows:
        k = len(rows)
        p["gain_exact"] = sum(d["gain"] for d in rows.values()) / k
        ses = [d.get("se") for d in rows.values()]
        p["se_exact"] = None if any(x is None for x in ses) else math.sqrt(sum(x * x for x in ses)) / k
        p["z_exact"] = (p["gain_exact"] / p["se_exact"]) if p["se_exact"] else p["z"]
        p["pct_exact"] = p["gain_exact"] / (sum(d["mae_a"] for d in rows.values()) / k)
    return p


def close_pairs(rows, a, b, close=CLOSE):
    """Pick-right on close pairs. rows: one (group, scored) per row (group: the position and week); a, b: the two
    numbers of each row. A pair is two rows of a group whose A numbers differ by at most `close`.
    Returns {"close", "pairs" (A orders them and B orders them), "a_hit", "b_hit" (pairwise.hit_rate on those
    same pairs), "flipped" (pairs B orders the other way), "flipped_a_right", "flipped_b_right" (score ties count
    half to each), "flipped_score_ties", "all_pairs", "all_a_hit", "all_b_hit"}."""
    quad = [(g, None if x is None or x != x else float(x), None if y is None or y != y else float(y),
             None if z is None or z != z else float(z)) for (g, y), x, z in zip(rows, a, b)]
    h = PW.hit_rate(quad, close=close, other=True)
    groups = defaultdict(list)
    for g, x, y, z in quad:
        if x is None or y is None or z is None:
            continue
        groups[g].append((x, y, z))
    flipped = ties = 0
    a_right = b_right = 0.0
    for g in sorted(groups, key=str):
        rs = sorted(groups[g])
        for i in range(len(rs)):
            xi, yi, zi = rs[i]
            for j in range(i + 1, len(rs)):
                xj, yj, zj = rs[j]
                if xj - xi > close:
                    break                       # sorted on A's number: no later row is close either
                if xi == xj or zi == zj or (xi > xj) == (zi > zj):
                    continue
                flipped += 1
                ha, hb = PW.hit(xi, xj, yi, yj), PW.hit(zi, zj, yi, yj)
                a_right += ha
                b_right += hb
                ties += yi == yj
    return {"close": close, "pairs": h["close_pairs"], "a_hit": h["close_hit"], "b_hit": h["close_other_hit"],
            "flipped": flipped, "flipped_a_right": a_right, "flipped_b_right": b_right, "flipped_score_ties": ties,
            "all_pairs": h["pairs"], "all_a_hit": h["hit"], "all_b_hit": h["other_hit"]}


def _season_rows(per):
    return {int(s): {x: d.get(x) for x in ("gain", "se", "z", "n", "pct")} for s, d in sorted(per.items())}


def result(per, targeted, verdict, picks, base_mae, source, extra=None):
    """What a result line holds: per season {gain, se, z, n, pct}, pooled, the targeted rows, the season check,
    pick-right, the base MAE, the verdict's adopt/path/reasons, the data source and the rule tag."""
    v = verdict
    out = {"seasons": _season_rows(per), "pooled": pooled(per), "targeted": targeted,
           "wins_or_ties": v["wins_or_ties"], "seasons_needed": v["seasons_needed"],
           "season_check": P.season_check(per), "season_block": v["season_block"],
           "any_season_below_z_minus_2": bool(P.season_check(per)),
           "pick_right": picks, "base_mae": base_mae,
           "verdict": {x: v.get(x) for x in ("adopt", "path", "two_se", "small_win", "reasons", "registry", "watch",
                                             "season_count_ok", "expected_realised")},
           "rule": v["rule"], "source": source}
    out.update(extra or {})
    return out


def plain(x):
    if isinstance(x, dict):
        return {str(k): plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [plain(v) for v in x]
    if isinstance(x, np.generic):
        return x.item()
    return x


def record(reg, idea, variant, res):
    """Registry.record on the gaps file, values made plain JSON."""
    return reg.record(idea, variant, plain(res))
