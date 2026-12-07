"""blendfix2 round: member refits on each season's 4-week blocks (offline; numpy, LightGBM).

    .cache/venv/bin/python scripts/dev/blendfix2/refit2.py POS VARIANT [VARIANT ...]

One schedule for every variant and the base (fit at weeks 2, 6, 10, 14 on graded rows before the block, the
season's frozen grid point), so a variant and the base are paired on identical rows and fits (as
lines/cand_refit.py and audit/fix_free.py). The base is PR 64's design: L2 on every matrix column (WR/TE: with the
expected starter's quality inputs), M1 on train_blend.m1_columns (without them). M1 is refitted at seeds 1, 2 and
3 (reports/blendfix_review.md N2: a tree-member change is judged on several seeds).

Variants are registered in VARIANTS before they are scored (reports/blendfix2_round.md):
  l2    candidate columns added to L2 (M1 = base)
  m1    candidate columns added to M1 (each seed)
  free  the candidate columns' L2 penalty multiplier (1 = the one penalty)
  m1all M1 reads every matrix column (the WR low-QB-tercile test: the starter-quality inputs in the tree member)
Writes .cache/blend/fix2/refit_<pos>_<variant>.npz: L2 (when it changes), M1_s1..M1_s3 (when it changes).
"""
from __future__ import annotations

import json
import sys
import time

import numpy as np

import common2 as C

SEEDS = (1, 2, 3)
VARIANTS = {
    "base": {},
    # gap 1: listed Questionable/Doubtful
    "q_l2": {"l2": ["qd_x"]},
    "q_l2f": {"l2": ["qd_x"], "free": 0.01},
    "q_l2x": {"l2": ["qd_x", "qdlim_x"]},
    "q_both": {"l2": ["qd_x"], "m1": ["qd_x"]},
    # gap 2: QB change
    "c_l2": {"l2": ["qbd_x", "qsw_x"]},
    "c_l2f": {"l2": ["qbd_x", "qsw_x"], "free": 0.01},
    "c_both": {"l2": ["qbd_x", "qsw_x"], "m1": ["qbd_x", "qsw_x"]},
    # gap 4: wind 15+
    "w_l2": {"l2": ["w15_x"]},
    "w_l2f": {"l2": ["w15_x"], "free": 0.01},
    "w_both": {"l2": ["w15_x"], "m1": ["w15_x"]},
    # the combined forms (registered after the per-gap choices, before scoring): each gap's chosen L2 form at once
    "combo_WR": {"l2": ["qd_x", "qbd_x", "qsw_x", "w15_x"], "free_cols": {"qd_x": 0.01}},
    "combo_TE": {"l2": ["qd_x", "qbd_x", "qsw_x", "w15_x"], "free_cols": {"qd_x": 0.01, "w15_x": 0.01}},
    # registered after combo_TE failed the sound check on the QB-change starters (z -1.2), before scoring: TE
    # without the QB-change columns
    "combo_TE2": {"l2": ["qd_x", "w15_x"], "free_cols": {"qd_x": 0.01, "w15_x": 0.01}},
    # the WR low-QB-tercile starters: the starter-quality inputs in the tree member
    "qbm1": {"m1all": True},
}


def run(pos, variant):
    import lightgbm as lgb
    import data as D
    import engines as E
    import run as R
    import train_blend as TB
    v = VARIANTS[variant]
    f = C.OUT / f"refit_{pos}_{variant}.npz"
    if f.exists():
        print("exists", f)
        return
    I, M, S = C.load(pos)
    l2c, m1c = v.get("l2", []), v.get("m1", [])
    do_l2 = variant == "base" or bool(l2c)
    do_m1 = variant == "base" or bool(m1c) or v.get("m1all")
    X2 = M.X if not l2c else np.hstack([M.X, C.cand_cols(M, pos, l2c)])
    mult = np.ones(X2.shape[1])
    if l2c:
        mult[M.X.shape[1]:] = v.get("free", 1.0)
        for j, c in enumerate(l2c):                 # per-column multipliers (the combined forms)
            if c in v.get("free_cols", {}):
                mult[M.X.shape[1] + j] = v["free_cols"][c]
    keep = list(range(M.X.shape[1])) if v.get("m1all") else TB.m1_columns(I)
    X1 = M.X[:, keep]
    if m1c:
        X1 = np.hstack([X1, C.cand_cols(M, pos, m1c)])
    out = {}
    if do_l2:
        out["L2"] = np.full(M.n, np.nan)
    if do_m1:
        for sd in SEEDS:
            out[f"M1_s{sd}"] = np.full(M.n, np.nan)
    for s in C.T:
        lam = json.loads(TB.choose(I, "L2", s))["lam"]
        g = json.loads(TB.choose(I, "M1", s))
        for fw, tw in R.blocks(M, s, "4w"):
            t0 = time.time()
            tr = M.before(s, fw)
            te = M.graded & (M.season == s) & np.isin(M.week, tw)
            if not te.any():
                continue
            wt = E.norm_w(D.ramp_weights(M.season[tr], M.week[tr], s))
            if do_l2:
                P = E.Prep(X2[tr], wt)
                pen = lam * mult[P.keep]
                pen = lam if np.all(pen == lam) else pen
                l2 = E.lad(P.Z, M.y[tr], wt, [pen], E.ridge(P.Z, M.y[tr], wt, [4.0 * pen]))[0]
                out["L2"][te] = np.maximum(E.lin(l2, P.apply(X2[te])), 0)
            if do_m1:
                for sd in SEEDS:
                    prm = {"objective": "regression_l1", "learning_rate": 0.03, "num_leaves": g["leaves"],
                           "min_data_in_leaf": g["min_leaf"], "feature_fraction": 0.5, "max_bin": 63, "verbose": -1,
                           "num_threads": 1, "seed": sd}
                    b = lgb.train(prm, lgb.Dataset(X1[tr], label=M.y[tr], weight=wt), num_boost_round=g["trees"])
                    out[f"M1_s{sd}"][te] = np.maximum(b.predict(X1[te]), 0)
            print(pos, variant, s, fw, f"{time.time() - t0:.0f}s", flush=True)
    np.savez_compressed(f, **out)


if __name__ == "__main__":
    for vv in sys.argv[2:]:
        run(sys.argv[1], vv)
