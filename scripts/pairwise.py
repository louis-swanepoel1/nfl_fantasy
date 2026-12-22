"""Pairwise hit rate: when our numbers put player A over player B, how often A outscores B (standard library).
Owner, 19 Dec 2026: "We want to be correct as frequently as possible." reports/research_accuracy_hunt.md.

A pair is two rows of the same group (a week and position, or a week's FLEX pool). The pair counts when the two
numbers differ; it is a hit when the higher-numbered row scored more, half a hit when the two scored the same.
50% is a coin. "Close" pairs (numbers within `close` points) are the start/sit calls that are hard.
Rows are sorted on a stable key first, so the answer never depends on input order. Not read by any build.
"""
from __future__ import annotations

from collections import defaultdict

CLOSE = 3.0


def hit(a_num: float, b_num: float, a_pts: float, b_pts: float) -> float | None:
    """1.0 the higher number scored more, 0.5 the scores tied, 0.0 it scored less; None when the numbers are equal."""
    if a_num == b_num:
        return None
    if a_pts == b_pts:
        return 0.5
    return 1.0 if (a_num > b_num) == (a_pts > b_pts) else 0.0


def hit_rate(rows, close: float = CLOSE, other: bool = False) -> dict:
    """rows: (group, number, scored) or, with other=True, (group, number, scored, other number): a benchmark's
    number on the same row. Returns {"pairs", "hit", "close_pairs", "close_hit"} and, with other, "other_hit",
    "close_other_hit" on the pairs both numbers order. A rate is None with no pairs."""
    groups = defaultdict(list)
    for r in rows:
        if r[1] is None or r[2] is None or (other and r[3] is None):
            continue
        groups[r[0]].append(tuple(float(x) for x in r[1:]))
    tot = {"all": [0, 0.0, 0.0], "close": [0, 0.0, 0.0]}
    for g in sorted(groups, key=str):
        rs = sorted(groups[g])
        for i in range(len(rs)):
            for j in range(i + 1, len(rs)):
                a, b = rs[i], rs[j]
                h = hit(a[0], b[0], a[1], b[1])
                if h is None:
                    continue
                ho = hit(a[2], b[2], a[1], b[1]) if other else 0.0
                if other and ho is None:
                    continue
                for k in ("all", "close") if abs(a[0] - b[0]) <= close else ("all",):
                    tot[k][0] += 1
                    tot[k][1] += h
                    tot[k][2] += ho
    rate = lambda t, c: (t[c] / t[0]) if t[0] else None      # noqa: E731
    out = {"pairs": tot["all"][0], "hit": rate(tot["all"], 1),
           "close_pairs": tot["close"][0], "close_hit": rate(tot["close"], 1)}
    if other:
        out.update(other_hit=rate(tot["all"], 2), close_other_hit=rate(tot["close"], 2))
    return out
