"""Shared loaders for the blend-lines research (offline; numpy). Read-only on every store.

load(pos) -> (I, M, S): train_blend.Inputs on the blend matrix (.cache/blend/mat, keyed walk-forward file
.cache/blend/wf), and S = {series: array over matrix rows}: champ, the shipped recipe ('ship'), its unshifted
twin, members L2/M1, E4/E6 (and RB E3) with their +s twins. Caches the result in the scratch cache dir.
"""
from __future__ import annotations

import os
import pickle
import sys
from pathlib import Path

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_k, "1")

import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
BAKE = HERE.parent
ROOT = HERE.parents[3]
for p in (ROOT / "scripts", BAKE, BAKE / "ranks"):
    sys.path.insert(0, str(p))

import data as D  # noqa: E402
import score as SC  # noqa: E402

MAT = ROOT / ".cache" / "blend" / "mat"
CACHE = ROOT / ".cache" / "blend_lines"          # this job's own writes
T = D.TARGETS


def load(pos):
    import train_blend as TB
    import champcheck as C
    I = TB.Inputs(pos, root=MAT)
    M = I.M
    f = CACHE / f"series_{pos}.pkl"
    if f.exists():
        S = pickle.loads(f.read_bytes())
    else:
        S = TB.stored_numbers(I)
        for n in ("E4", "E6", "E3"):
            if n not in S:
                S[n] = I.wf(n)
                S[n + "+s"] = C.shift(M, S[n])
        S["champ"] = I.wf("champ")
        S = {k: np.asarray(v, float) for k, v in S.items()}
        CACHE.mkdir(parents=True, exist_ok=True)
        f.write_bytes(pickle.dumps(S))
    return I, M, S


def col(M, c):
    return M.X[:, M.ci[c]].astype(float)


def base_mask(M, S, names):
    k = M.graded & np.isin(M.season, T)
    for n in names:
        k &= ~np.isnan(S[n])
    return k


def top_n(M, p, n, k):
    """Each week's top n rows by p among rows k."""
    out = np.zeros(M.n, bool)
    for s in T:
        for w in np.unique(M.week[k & (M.season == s)]):
            r = np.where(k & (M.season == s) & (M.week == w))[0]
            out[r[np.argsort(-p[r])[:n]]] = True
    return out


def cmp(M, a, b, mask):
    """Gain of b over a (+ = b better) as score.compare: per season, pooled, SE clustered by team-game."""
    return SC.compare(M, a, b, mask)


def fmt_c(c):
    if not c.get("n"):
        return "n 0"
    z = c["z"]
    return f"{100 * c['pct']:+.2f}% (z {z:+.1f})" if z is not None else f"{100 * c['pct']:+.2f}%"


def bias(M, p, mask):
    k = mask & ~np.isnan(p)
    return float(np.mean(p[k] - M.y[k])) if k.any() else float("nan")
