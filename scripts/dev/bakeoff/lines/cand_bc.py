"""Candidates (b) and (c) on the stored walk-forward series (offline; numpy, scikit-learn).

(b) A walk-forward line correction added to the shipped number: at each 4-week block's refit week, a median
    regression (sklearn QuantileRegressor, exact LP) of the ship's residual (actual - ship) on every earlier graded
    target-season row (300+), applied to the block's rows, floored at 0. Forms (registered before scoring):
      b_add   a (implied - 22) + b max(16 - implied, 0) + c max(implied - 27, 0) + d spread
      b_mult  ship x (a (implied - 22) + d spread)           (the correction scales with the number)
(c) Lean to the champion as the line gets extreme: p = (1 - w) ship + w champion, with
      c_imp   w = 0.5 x clip((|implied - 22| - 3) / 9, 0, 1)
      c_sp    w = 0.5 x clip((|spread| - 3) / 11, 0, 1)
      c_both  w = max of the two
      c_third w = 1/3 everywhere (reference: a constant champion weight on the shifted ship)
Live pair (Week 13): the saved ship/champion numbers and lines of the two players, with (b)'s coefficients as fitted
before 2026 Week 13.
"""
from __future__ import annotations

import json
import sys

import numpy as np

import adopt as A
import common as C
import run as R

PAIR = {"11635": {"name": "McConkey", "ship": 7.55, "champ": 9.44, "imp": 17.75, "sp": -6.0},
        "13296": {"name": "Douglas", "ship": 9.10, "champ": 6.49, "imp": 10.0, "sp": -16.5}}


def basis(form, p, imp, sp):
    if form == "b_add":
        return np.column_stack([imp - 22, np.maximum(16 - imp, 0), np.maximum(imp - 27, 0), sp])
    return np.column_stack([p * (imp - 22), p * sp])


def fit_q(X, r):
    from sklearn.linear_model import QuantileRegressor
    q = QuantileRegressor(quantile=0.5, alpha=0.0, solver="highs").fit(X, r)
    return q.intercept_, q.coef_


def corr_b(M, p, imp, sp, form, k):
    out = p.copy()
    coefs = {}
    for s in C.T:
        for fw, tw in R.blocks(M, s, "4w"):
            past = k & ((M.season < s) | ((M.season == s) & (M.week < fw)))
            rows = (M.season == s) & np.isin(M.week, tw) & ~np.isnan(p)
            if past.sum() < 300 or not rows.any():
                continue
            a, b = fit_q(basis(form, p[past], imp[past], sp[past]), (M.y - p)[past])
            out[rows] = np.maximum(p[rows] + a + basis(form, p[rows], imp[rows], sp[rows]) @ b, 0.0)
            coefs[(s, fw)] = (float(a), b.tolist())
    return out, coefs


def wts(form, imp, sp):
    wi = 0.5 * np.clip((np.abs(imp - 22) - 3) / 9, 0, 1)
    ws = 0.5 * np.clip((np.abs(sp) - 3) / 11, 0, 1)
    return {"c_imp": wi, "c_sp": ws, "c_both": np.maximum(wi, ws), "c_third": np.full_like(imp, 1 / 3)}[form]


def main(pos="WR"):
    I, M, S = C.load(pos)
    k = C.base_mask(M, S, ["champ", "ship"])
    imp, sp = C.col(M, "t_g_implied"), C.col(M, "t_g_spread")
    cands = {}
    for form in ("b_add", "b_mult"):
        cands[form], co = corr_b(M, S["ship"], imp, sp, form, k)
        # live: fitted on every graded target-season row before 2026 W13
        past = k & ((M.season < 2026) | ((M.season == 2026) & (M.week < 13)))
        a, b = fit_q(basis(form, S["ship"][past], imp[past], sp[past]), (M.y - S["ship"])[past])
        print(f"{form}: live coefficients a {a:+.3f}, b {np.round(b, 4).tolist()}; last block {list(co.items())[-1]}")
        for sid, d in PAIR.items():
            v = max(d["ship"] + a + basis(form, np.array([d["ship"]]), np.array([d["imp"]]), np.array([d["sp"]]))[0] @ b, 0)
            print(f"   {d['name']}: ship {d['ship']:.2f} -> {v:.2f}")
    for form in ("c_imp", "c_sp", "c_both", "c_third"):
        w = wts(form, imp, sp)
        cands[form] = (1 - w) * S["ship"] + w * S["champ"]
        for sid, d in PAIR.items():
            ww = wts(form, np.array([d["imp"]]), np.array([d["sp"]]))[0]
            print(f"   {form} {d['name']}: w {ww:.2f} -> {(1 - ww) * d['ship'] + ww * d['champ']:.2f}")
    print(f"\n### Candidates (b) and (c) at {pos} against the shipped recipe (rows {int(k.sum())})\n")
    print(A.header(pos))
    print(A.row("control", A.evaluate(M, pos, S["ship"], S["ship"], k), pos))
    for n, p in cands.items():
        print(A.row(n, A.evaluate(M, pos, S["ship"], p, k), pos))
    print("\nAgainst the champion:\n")
    print(A.header(pos))
    for n, p in cands.items():
        print(A.row(n, A.evaluate(M, pos, S["champ"], p, k), pos))
    np.savez_compressed(C.CACHE / f"cand_bc_{pos}.npz", **cands)


if __name__ == "__main__":
    main(*(sys.argv[1:2] or ["WR"]))
