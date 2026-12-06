"""QB-situation columns for every RB/WR/TE row, from the store (point-in-time, team-level).

The store fills qb_good (the expected starter's quality index - 1), om_newqb (his first start for the team in its
last 6 games) and om_qvol (his team-volume index) on RB rows only; they are team-week facts, so WR/TE rows read
them from the team's RB rows of the same week (the median over the team's RB rows; NaN when the team has none).
qb_good_delta and q_swap are on every position's rows."""
from __future__ import annotations

import numpy as np

import common as C

TEAM_COLS = ("qb_good", "om_newqb", "om_qvol")


def qb_columns(M):
    _, R, _ = C.load("RB")
    out = {}
    keyR = np.array([f"{s}|{w}|{t}" for s, w, t in zip(R.season, R.week, R.team)])
    keyM = np.array([f"{s}|{w}|{t}" for s, w, t in zip(M.season, M.week, M.team)])
    for c in TEAM_COLS:
        v = C.col(R, c)
        d = {}
        for k, x in zip(keyR, v):
            if not np.isnan(x):
                d.setdefault(k, []).append(x)
        d = {k: float(np.median(x)) for k, x in d.items()}
        out[c] = np.array([d.get(k, np.nan) for k in keyM])
    for c in ("qb_good_delta", "q_swap"):
        out[c] = C.col(M, c)
    return out
