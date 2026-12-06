"""Sensitivity of each member and the champion to every audited effect (offline; numpy, LightGBM).

    .cache/venv/bin/python scripts/dev/bakeoff/audit/sens.py WR

Refits point-in-time on each season's 4-week blocks exactly as lines/pd.py (L2 at its frozen lambda, M1 at its
frozen grid point, the champion by champ_fs_fit), then re-scores each block's graded rows with each effect turned
off (effects.py). Writes .cache/blend/audit/sens_<pos>.npz: <model>_base and <model>_<effect> (the number with the
effect off, affected rows only; opp: every row neutral; game effects: <model>_<effect>_p / _m).
"""
from __future__ import annotations

import json
import sys
import time

import numpy as np

import acommon as A
import effects as EF


def run(pos):
    import lightgbm as lgb
    import train_blend as TB
    import data as D
    import engines as E
    import run as R
    I, M, S = A.load(pos)
    V, rows = I.legacy()
    F = A.Frame(M, V)
    ci = M.ci
    aff = {e["name"]: e["aff"](F) for e in EF.EFFECTS}
    ocols = EF.opp_cols(M)
    oidx = [ci[c] for c in ocols]
    models = ("L2", "M1", "champ")
    out = {f"{m}_base": np.full(M.n, np.nan) for m in models}
    for e in EF.EFFECTS:
        keys = [e["name"] + "_p", e["name"] + "_m"] if e["kind"] == "game" else [e["name"]]
        for k in keys:
            for m in models:
                out[f"{m}_{k}"] = np.full(M.n, np.nan)
    for s in A.T:
        lam = json.loads(TB.choose(I, "L2", s))["lam"]
        g = json.loads(TB.choose(I, "M1", s))
        for fw, tw in R.blocks(M, s, "4w"):
            t0 = time.time()
            tr = M.before(s, fw)
            te = M.graded & (M.season == s) & np.isin(M.week, tw)
            if not te.any():
                continue
            idx = np.where(te)[0]
            wt = E.norm_w(D.ramp_weights(M.season[tr], M.week[tr], s))
            P = E.Prep(M.X[tr], wt)
            l2 = E.lad(P.Z, M.y[tr], wt, [lam], E.ridge(P.Z, M.y[tr], wt, [4.0 * lam]))[0]
            prm = {"objective": "regression_l1", "learning_rate": 0.03, "num_leaves": g["leaves"],
                   "min_data_in_leaf": g["min_leaf"], "feature_fraction": 0.5, "max_bin": 63, "verbose": -1,
                   "num_threads": 1, "seed": 1}
            b = lgb.train(prm, lgb.Dataset(M.X[tr], label=M.y[tr], weight=wt), num_boost_round=g["trees"])
            ch = E.champ_fs_fit(M, V, tr, s)
            Xb = M.X[idx].astype(np.float64)

            def score(Xm, gidx, Vm=None, rws=None):
                """L2, M1, champion numbers for global rows gidx (Xm: their blend rows)."""
                mask = np.zeros(M.n, bool)
                mask[gidx] = True
                return (np.maximum(E.lin(l2, P.apply(Xm)), 0), np.maximum(b.predict(Xm.astype(np.float32)), 0),
                        E.champ_fs_predict(M, Vm if Vm is not None else V, rws if rws is not None else rows, ch, mask))

            for m, v in zip(models, score(Xb, idx)):
                out[f"{m}_base"][idx] = v
            for e in EF.EFFECTS:
                nm = e["name"]
                if e["kind"] == "flag":
                    loc = np.where(aff[nm][idx])[0]
                    if not len(loc):
                        continue
                    gi = idx[loc]
                    vals = e["move"](F, gi)
                    Xm = EF.apply_X(Xb[loc].copy(), ci, slice(None), vals)
                    Vm = dict(V)
                    for c, v in vals.items():
                        if c in V:
                            Vm[c] = V[c].copy()
                            Vm[c][gi] = v
                    rws = None
                    if e.get("rows_off"):
                        rws = list(rows)
                        for i in gi:
                            rws[i] = {**rows[i], **e["rows_off"]}
                    for m, v in zip(models, score(Xm, gi, Vm, rws)):
                        out[f"{m}_{nm}"][gi] = v
                elif e["kind"] == "opp":
                    mu = np.nanmean(M.X[tr][:, oidx].astype(np.float64), axis=0)
                    Xm = Xb.copy()
                    Xm[:, oidx] = mu
                    Vm = dict(V)
                    if "opp_allowed" in ci:
                        Xm[:, ci["opp_allowed"]] = 1.0
                    Vm["opp_allowed"] = V["opp_allowed"].copy()
                    Vm["opp_allowed"][idx] = 1.0
                    for m, v in zip(models, score(Xm, idx, Vm)):
                        out[f"{m}_{nm}"][idx] = v
                else:
                    for sign, suf in ((1.0, "_p"), (-1.0, "_m")):
                        di, do = e["d"]
                        Xm, mv = EF.game_moved(Xb.copy(), ci, sign * di, sign * do)
                        Lm = EF.legacy_game(V, idx, mv)
                        Vm = dict(V)
                        for c, v in Lm.items():
                            Vm[c] = V[c].copy()
                            Vm[c][idx] = v
                        for m, v in zip(models, score(Xm, idx, Vm)):
                            out[f"{m}_{nm}{suf}"][idx] = v
            print(pos, s, fw, len(idx), f"{time.time() - t0:.0f}s", flush=True)
    A.OUT.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(A.OUT / f"sens_{pos}.npz", **out)
    return out


if __name__ == "__main__":
    run(sys.argv[1])
