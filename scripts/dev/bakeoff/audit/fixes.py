"""Fix tests on the stored walk-forward series for the audit's top gaps (offline; numpy, scikit-learn).

    .cache/venv/bin/python scripts/dev/bakeoff/audit/fixes.py WR listed_q qb_change ...

Forms (registered before scoring; one is chosen per gap by its cause, both are reported):
  lean   p = (1 - w) ship + w champion on the effect's rows, w = 0.5 (c_imp's weight at its extreme), else the ship.
  corr   a walk-forward median correction on the effect's rows: at each 4-week block's first week, an exact median
         regression (QuantileRegressor, highs) of (actual - ship) on [1, flag, flag x ship] over every earlier graded
         target-season row (300+); the block's rows get ship + b flag + c flag x ship (the intercept is not applied:
         the ship is already shifted), floored at 0.
Adoption table (aadopt.py) against the ship; targeted rows are the effect's rows. The no-change control is 0.
Writes .cache/blend/audit/fix_<pos>_<effect>.npz.
"""
from __future__ import annotations

import sys

import numpy as np

import acommon as A
import aadopt as AD
import effects as EF


def lean(S, aff, w=0.5):
    return np.where(aff, (1 - w) * S["ship"] + w * S["champ"], S["ship"])


def corr(M, S, aff, k):
    from sklearn.linear_model import QuantileRegressor
    import run as R
    p = S["ship"]
    f = aff.astype(float)
    out = p.copy()
    coefs = {}
    for s in A.T:
        for fw, tw in R.blocks(M, s, "4w"):
            past = k & ((M.season < s) | ((M.season == s) & (M.week < fw)))
            rows = (M.season == s) & np.isin(M.week, tw) & ~np.isnan(p)
            if past.sum() < 300 or f[past].sum() < 20 or not rows.any():
                continue
            X = np.column_stack([f[past], f[past] * p[past]])
            q = QuantileRegressor(quantile=0.5, alpha=0.0, solver="highs").fit(X, (M.y - p)[past])
            b, c = q.coef_
            out[rows] = np.maximum(p[rows] + b * f[rows] + c * f[rows] * p[rows], 0.0)
            coefs[f"{s}|{fw}"] = (float(b), float(c))
    return out, coefs


def main(pos, names):
    I, M, S = A.load(pos)
    V, _ = I.legacy()
    F = A.Frame(M, V)
    k = A.base_mask(M, S, ["champ", "ship"])
    print(f"### {pos}: fixes on the stored series\n")
    print(AD.header(pos))
    print(AD.row("control (ship vs ship)", AD.evaluate(M, pos, S["ship"], S["ship"], k, k), pos))
    for nm in names:
        aff = EF.BY[nm]["aff"](F) & ~np.isnan(S["champ"])
        ln = lean(S, aff)
        cr, coefs = corr(M, S, aff & k, k)
        np.savez_compressed(A.OUT / f"fix_{pos}_{nm}.npz", lean=ln, corr=cr)
        print(AD.row(f"{nm}: lean 0.5 to champion", AD.evaluate(M, pos, S["ship"], ln, k, aff), pos))
        print(AD.row(f"{nm}: median correction", AD.evaluate(M, pos, S["ship"], cr, k, aff), pos))
        last = list(coefs.items())[-1] if coefs else None
        print(f"<!-- {nm} last correction (block: b, c) {last} -->")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
