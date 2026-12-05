"""Bake-off engines (offline; numpy): the fold's preparation, ridge, LAD-ridge (ADMM), the champion's own fit,
the median shift. Every function sees training rows only; the registry
(reports/registry/foundation_bakeoff_20261205.json) says how each is used."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

SCRIPTS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SCRIPTS))

CLIP = 6.0
ADMM_ITERS = 300


class Prep:
    """Training-mean fill, ramp-weighted standardisation, zero-variance columns dropped, clip at +-CLIP."""

    def __init__(self, Xtr, w):
        X = np.asarray(Xtr, np.float64)
        ok = ~np.isnan(X)
        cnt = ok.sum(0)
        self.fill = np.where(cnt > 0, np.where(ok, X, 0.0).sum(0) / np.maximum(cnt, 1), 0.0)
        X = np.where(ok, X, self.fill)
        tw = w.sum()
        self.mu = (w[:, None] * X).sum(0) / tw
        self.sd = np.sqrt((w[:, None] * (X - self.mu) ** 2).sum(0) / tw)
        self.keep = self.sd > 1e-9
        self.Z = self._z(X)

    def _z(self, X):
        Z = (X[:, self.keep] - self.mu[self.keep]) / self.sd[self.keep]
        return np.clip(Z, -CLIP, CLIP, out=Z)

    def apply(self, X):
        X = np.asarray(X, np.float64)
        return self._z(np.where(np.isnan(X), self.fill, X))


def norm_w(w):
    return w * (len(w) / w.sum())


def ridge(Z, y, w, pens):
    """[(b, beta)] for each penalty (a scalar or a per-column vector): weighted squared error, intercept free."""
    tw = w.sum()
    zm = (w[:, None] * Z).sum(0) / tw
    ym = float((w * y).sum() / tw)
    Zc = Z - zm
    G = Zc.T @ (w[:, None] * Zc)
    c = Zc.T @ (w * (y - ym))
    out = []
    scal = [p for p in pens if np.isscalar(p)]
    if len(scal) > 2:
        e, V = np.linalg.eigh(G)
        vc = V.T @ c
    for p in pens:
        if np.isscalar(p) and len(scal) > 2:
            beta = V @ (vc / (np.maximum(e, 0.0) + p))
        else:
            beta = np.linalg.solve(G + np.diag(np.full(Z.shape[1], p) if np.isscalar(p) else p), c)
        out.append((ym - float(zm @ beta), beta))
    return out


def lad(Z, y, w, pens, starts=None, iters=ADMM_ITERS):
    """[(b, beta)] for each penalty: minimise sum w |y - b - Z beta| + (pen/2)|beta|^2 by ADMM (w: mean 1).
    starts: [(b, beta)] to begin from (the ridge solutions); rho = 1 / median |start residual|."""
    from scipy.linalg import cho_factor, cho_solve
    n, p = Z.shape
    A = np.hstack([np.ones((n, 1)), Z])
    G = A.T @ A
    out = []
    for k, pen in enumerate(pens):
        d = np.concatenate([[1e-8], np.full(p, pen) if np.isscalar(pen) else pen])
        if starts is not None:
            x = np.concatenate([[starts[k][0]], starts[k][1]])
        else:
            x = np.zeros(p + 1)
            x[0] = np.median(y)
        r = A @ x - y
        rho = 1.0 / max(float(np.median(np.abs(r))), 1e-3)
        Minv = cho_solve(cho_factor(rho * G + np.diag(d)), np.eye(p + 1))
        thr = w / rho
        z = r.copy()
        u = np.zeros(n)
        for _ in range(iters):
            x = Minv @ (rho * (A.T @ (y + z - u)))
            r = A @ x - y
            v = r + u
            z = np.sign(v) * np.maximum(np.abs(v) - thr, 0.0)
            u = v - z
        out.append((float(x[0]), x[1:].copy()))
    return out


def lin(model, Z):
    return model[0] + Z @ model[1]


def shift_fit(pred, y, season, current):
    """The champion's median shift (own_model.calib_fit, its mode) on in-sample numbers of this season and last."""
    import own_model as OM
    k = season >= current - 1
    if not k.any():
        return None
    return OM.calib_fit(np.maximum(pred[k], 0.0).tolist(), y[k].tolist(), OM.CALIB_MODE)


def shift_apply(cal, pred):
    import own_model as OM
    v = np.maximum(pred, 0.0)
    if not cal:
        return v
    off = np.array([OM.calib_value(cal, float(x)) for x in v]) - v
    return np.where(off != 0, np.maximum(v + off, 0.0), v)


# ------------------------------------------------------------------------------------------- the champion, from the store
def legacy_values(M, names):
    """own_model.value() on the store's legacy columns: {name: array} with the champion's fill chains."""
    import own_model as OM
    rows = [{c: (None if np.isnan(v) else float(v)) for c, v in zip(M.legacy, r)} for r in M.L]
    for r in rows:
        r["pos"] = M.pos
    return {n: np.array([OM.value(r, n) for r in rows], float) for n in names}, rows


def champ_fs_fit(M, V, tr, s):
    """own_model.fit (+ fit_median at RB/WR/TE) from the store's columns."""
    import own_model as OM
    pos = M.pos
    names = OM.FEATURES[pos]
    X = np.column_stack([V[n][tr] for n in names])
    y = M.y[tr]
    from data import ramp_weights
    w = ramp_weights(M.season[tr], M.week[tr], s)
    n = len(y)
    if n < 30:
        return None
    tw = w.sum()
    mu = (w[:, None] * X).sum(0) / tw
    sd = np.sqrt((w[:, None] * (X - mu) ** 2).sum(0) / tw)
    sd[sd == 0] = 1.0
    Z = np.hstack([np.ones((n, 1)), (X - mu) / sd])
    lam = OM.RIDGE.get(pos, 1.0) * tw / n
    Pm = np.eye(Z.shape[1]) * lam
    Pm[0, 0] = 0.0
    beta = np.linalg.solve(Z.T @ (w[:, None] * Z) + Pm, Z.T @ (w * y))
    m = {"names": names, "mu": mu, "sd": sd, "beta": beta, "calib": None}
    if OM.FIT_MODE.get(pos, "mean_shift") == "median":
        for _ in range(OM.LAD_ITERS):
            a = w / np.maximum(np.abs(y - Z @ beta), OM.LAD_EPS)
            beta = np.linalg.solve(Z.T @ (a[:, None] * Z) + Pm * (a.sum() / tw), Z.T @ (a * y))
        m["beta"] = beta
    elif pos in OM.CALIB_POS:
        k = M.season[tr] >= s - 1
        if k.any():
            v = np.maximum(Z[k] @ beta, 0.0)
            m["calib"] = OM.calib_fit(v.tolist(), y[k].tolist(), OM.CALIB_MODE)
    return m


def champ_fs_predict(M, V, rows, m, te):
    import own_model as OM
    import qb_quality as Q
    pos = M.pos
    X = np.column_stack([V[n][te] for n in m["names"]])
    v = np.maximum(m["beta"][0] + ((X - m["mu"]) / m["sd"]) @ m["beta"][1:], 0.0)
    if m["calib"]:
        off = np.array([OM.calib_value(m["calib"], float(x)) for x in v]) - v
        v = np.where(off != 0, np.maximum(v + off, 0.0), v)
    idx = np.where(te)[0]
    if pos in OM.QB_LAYER_POS:
        prm = OM.layer_params()
        for j, i in enumerate(idx):
            v[j] *= Q.qb_upgrade_adj(pos, float(v[j]), rows[i], prm)[0]
    if pos == "QB":
        for j, i in enumerate(idx):
            r = rows[i]
            if r.get("qb_start", 1.0) == 0.0 and r.get("qb_own") is not None:
                v[j] = max(float(r["qb_own"]), 0.0)
    return v
