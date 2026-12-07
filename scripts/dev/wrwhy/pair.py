"""wrwhy: the Week 13 pair under an in-model candidate (offline; numpy).

    .cache/venv/bin/python scripts/dev/wrwhy/pair.py VARIANT [VARIANT ...]

Fits L2 as of 2026 Week 13 (every graded row before it, ramp weights, the season's frozen λ: the export's schedule)
twice on the refit tool's matrix, main's design (K0) and the variant, and scores both players' pregame rows
(case.pregame_rows). The variant's change moves main's served number by 0.5 x its L2 change before the lean, and the
lean weight is the row's (Douglas 0.50, McConkey 0.07), so the served move is (1 - w) x 0.5 x dL2.
"""
from __future__ import annotations

import json
import pickle
import sys

import numpy as np

import common as W
import common2 as C
import refit as RF

SERVED = {"McConkey": (7.69, 0.07), "Douglas": (7.77, 0.50)}   # main's served number and lean weight (case.py)


def rows():
    import blend_live as BL
    import fs_live as L
    from case import SIDS, pregame_rows
    st = pickle.load(open(W.ROOT / ".cache" / "blend_facts_2026_13.pkl", "rb"))
    later_all = BL._kinds_from(st["prev"], L.registry(), kinds=("this",))["this"]["WR"]
    later = {n: next(r for r in later_all if str(r.get("sleeper_id")) == s) for n, s in SIDS.items()}
    return pregame_rows(W.ROOT / ".cache" / "blend_lines" / "live_WR.pkl", later)


def fit_predict(I, M, X2, mult, xs):
    import data as D
    import engines as E
    import train_blend as TB
    s, w = 2026, 13
    lam = json.loads(TB.choose(I, "L2", s))["lam"]
    tr = M.before(s, w)
    wt = E.norm_w(D.ramp_weights(M.season[tr], M.week[tr], s))
    P = E.Prep(X2[tr], wt)
    pen = lam * mult[P.keep]
    l2 = E.lad(P.Z, M.y[tr], wt, [pen], E.ridge(P.Z, M.y[tr], wt, [4.0 * pen]))[0]
    return np.maximum(E.lin(l2, P.apply(xs)), 0)


def design(M, variant):
    v = RF.VARIANTS[variant]
    base_new = C.cand_cols(M, "WR", RF.BASE["l2"])
    new = [np.asarray(RF.NEW[n](M), np.float32) for n in v.get("new", [])]
    X2 = np.hstack([M.X, base_new] + ([np.column_stack(new)] if new else []))
    mult = np.ones(X2.shape[1])
    nb = M.X.shape[1]
    for j, c in enumerate(RF.BASE["l2"]):
        mult[nb + j] = RF.BASE["free_cols"].get(c, 1.0)
    for c in v.get("free_existing", []):
        mult[M.ci[c]] = RF.FREE
    mult[nb + len(RF.BASE["l2"]):] = RF.FREE
    return X2, mult, v.get("new", [])


def row_vec(M, r, new):
    import blend_model as BM

    class One:                       # a one-row stand-in for the matrix so the same column functions apply
        pass
    o = One()
    o.X = np.array([[np.nan if r.get(c) is None else float(r[c]) for c in M.cols]], np.float32)
    o.ci = M.ci
    o.n = 1
    der = [BM.derived_value(r, "WR", c) for c in RF.BASE["l2"]]
    extra = [np.asarray(RF.NEW[n](o), np.float32)[0] for n in new]
    return np.hstack([o.X[0], np.array([np.nan if d is None else d for d in der], np.float32),
                      np.array(extra, np.float32)])[None, :]


def main(variants):
    I, M, S = C.load("WR")
    R = rows()
    X0, m0, _ = design(M, "K0_control")
    base = {n: fit_predict(I, M, X0, m0, row_vec(M, r, []))[0] for n, r in R.items()}
    print(f"<!-- K0 L2 as of W13 on the pregame rows: McConkey {base['McConkey']:.2f}, Douglas {base['Douglas']:.2f} (export: 8.43, 9.27) -->\n")
    print("| Form | McConkey L2 move | Douglas L2 move | McConkey served | Douglas served | gap (M - D) |\n|---|---|---|---|---|---|")
    print(f"| main | | | {SERVED['McConkey'][0]:.2f} | {SERVED['Douglas'][0]:.2f} | "
          f"{SERVED['McConkey'][0] - SERVED['Douglas'][0]:+.2f} |")
    for v in variants:
        X2, mult, new = design(M, v)
        cand = {n: fit_predict(I, M, X2, mult, row_vec(M, r, new))[0] for n, r in R.items()}
        sv = {n: SERVED[n][0] + (1 - SERVED[n][1]) * 0.5 * (cand[n] - base[n]) for n in R}
        print(f"| {v} | {cand['McConkey'] - base['McConkey']:+.2f} | {cand['Douglas'] - base['Douglas']:+.2f} | "
              f"{sv['McConkey']:.2f} | {sv['Douglas']:.2f} | {sv['McConkey'] - sv['Douglas']:+.2f} |", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
