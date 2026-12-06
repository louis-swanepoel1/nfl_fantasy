"""Shared helpers for the blend audit (offline research; numpy). Read-only on every store.

Reuses the blend-lines harness (scripts/dev/bakeoff/lines/common.py: the matrix, the walk-forward series, the
paired comparison clustered by team-game). This job writes only under .cache/blend/audit/.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
LINES = HERE.parent / "lines"
sys.path.insert(0, str(LINES))
import common as LC  # noqa: E402  (the lines harness; this module is acommon to avoid the name)

ROOT = LC.ROOT
OUT = ROOT / ".cache" / "blend" / "audit"
T = LC.T
TOP = {"WR": 24, "RB": 12, "TE": 12}

load, col, base_mask, top_n, cmp, fmt_c, bias = (LC.load, LC.col, LC.base_mask, LC.top_n, LC.cmp, LC.fmt_c,
                                                  LC.bias)


class Frame:
    """Column access over the blend matrix (store columns) and the champion's legacy values (fills applied).
    get(name): the legacy value when the champion reads `name` (filled), else the store column, else NaNs."""

    def __init__(self, M, V):
        self.M, self.V = M, V

    def has(self, c):
        return c in self.V or c in self.M.ci

    def get(self, c):
        if c in self.V:
            return np.asarray(self.V[c], float)
        if c in self.M.ci:
            return self.M.X[:, self.M.ci[c]].astype(float)
        return np.full(self.M.n, np.nan)

    def store(self, c):
        """The store column only (raw, NaN where missing)."""
        if c in self.M.ci:
            return self.M.X[:, self.M.ci[c]].astype(float)
        return np.full(self.M.n, np.nan)


def starters(M, S, pos, k):
    """Each week's top N by the mean of the ship and the champion (neutral between the two)."""
    return top_n(M, 0.5 * (S["ship"] + S["champ"]), TOP[pos], k)


def ols_cl(X, y, cl):
    """Least squares with SE clustered by `cl` (team-game)."""
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    e = y - X @ b
    _, inv = np.unique(cl, return_inverse=True)
    G = inv.max() + 1
    sc = np.zeros((G, X.shape[1]))
    np.add.at(sc, inv, X * e[:, None])
    B = np.linalg.pinv(X.T @ X)
    Vc = B @ (sc.T @ sc) @ B * G / max(G - 1, 1)
    return b, np.sqrt(np.maximum(np.diag(Vc), 0))


def leftover(M, number, expo, mask):
    """Points the number leaves per unit of exposure: LS of (actual - number) on [1, exposure] over `mask`
    (affected and unaffected rows together), SE clustered by team-game. Returns (coef, z)."""
    m = mask & ~np.isnan(number) & ~np.isnan(expo)
    if m.sum() < 30 or np.nanstd(expo[m]) == 0:
        return float("nan"), float("nan")
    X = np.column_stack([np.ones(m.sum()), expo[m]])
    b, s = ols_cl(X, (M.y - number)[m], M.cluster[m])
    return float(b[1]), float(b[1] / s[1]) if s[1] > 0 else float("nan")


def leftover_given(M, number, expo, mask):
    """Slope of actual on the exposure given the number (number's coefficient free): (coef, z)."""
    m = mask & ~np.isnan(number) & ~np.isnan(expo)
    if m.sum() < 30 or np.nanstd(expo[m]) == 0:
        return float("nan"), float("nan")
    X = np.column_stack([np.ones(m.sum()), number[m], expo[m]])
    b, s = ols_cl(X, M.y[m], M.cluster[m])
    return float(b[2]), float(b[2] / s[2]) if s[2] > 0 else float("nan")


def weeks(M, k):
    return len({(int(s), int(w)) for s, w in zip(M.season[k], M.week[k])})


def above(M, number, mask):
    m = mask & ~np.isnan(number)
    return float(np.mean(M.y[m] > number[m])) if m.any() else float("nan")
