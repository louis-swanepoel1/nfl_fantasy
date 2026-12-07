"""blendrb round, addendum: L3 (the elastic net on every matrix column) block refits for the registered RB in-model
forms, as the wiring would fit them (reports/blendrb_round.md). Same schedule as refit2 (fit weeks 2, 6, 10, 14 on
graded rows before the block, the season's grid point), paired with a base L3 refit; variants.Enet's fit and
shift calibration. Writes .cache/blend/fix2/refitL3_RB_<variant>.npz (L3).
    .cache/venv/bin/python scripts/dev/blendrb/refit_l3.py base VARIANT [...]"""
import json
import sys
import time

import numpy as np

import reg
import common2 as C
import refit2 as R2


def run(variant):
    from sklearn.linear_model import ElasticNet
    import data as D
    import engines as E
    import run as R
    import train_blend as TB
    f = C.OUT / f"refitL3_RB_{variant}.npz"
    if f.exists():
        print("exists", f)
        return
    I, M, S = C.load("RB")
    l2c = R2.VARIANTS[variant].get("l2", []) if variant != "base" else []
    X = M.X if not l2c else np.hstack([M.X, C.cand_cols(M, "RB", l2c)])
    out = np.full(M.n, np.nan)
    for s in C.T:
        g = json.loads(TB.choose(I, "L3", s))
        for fw, tw in R.blocks(M, s, "4w"):
            t0 = time.time()
            tr = M.before(s, fw)
            te = M.graded & (M.season == s) & np.isin(M.week, tw)
            if not te.any():
                continue
            wt = E.norm_w(D.ramp_weights(M.season[tr], M.week[tr], s))
            P = E.Prep(X[tr], wt)
            m = ElasticNet(alpha=g["alpha"], l1_ratio=g["l1_ratio"], max_iter=2000, tol=1e-3).fit(P.Z, M.y[tr],
                                                                                                 sample_weight=wt)
            cal = E.shift_fit(m.predict(P.Z), M.y[tr], M.season[tr], s)
            out[te] = E.shift_apply(cal, m.predict(P.apply(X[te])))
            used = [j for j in np.where(P.keep)[0][m.coef_ != 0] if j >= M.X.shape[1]]
            print("RB L3", variant, s, fw, f"{time.time() - t0:.0f}s", "derived used:", len(used), flush=True)
    np.savez_compressed(f, L3=out)


if __name__ == "__main__":
    for v in sys.argv[1:]:
        run(v)
