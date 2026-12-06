"""Candidates that refit the members (offline; numpy, LightGBM): (d) the lines unpenalised in L2, and (q) the
expected starter's quality as inputs. One schedule for every variant and the base: each season's 4-week blocks
(fit at weeks 2, 6, 10, 14 on graded rows before the block; frozen grid points), so variant and base are paired on
identical rows and fits. Also each variant fitted as of the live week (L2 on rows before it, M1 at its 4-week
refit week, as train_blend) and scored on the live rows saved by live_rows.py.

    .cache/venv/bin/python scripts/dev/bakeoff/lines/cand_refit.py WR base lines_free qb ...

Variants:
  base        F1 as shipped.
  lines_free  L2 with the line columns' penalty at 1/100 of lambda (M1 unchanged: LightGBM refuses monotone
              constraints with the l1 objective, so no tree variant).
  lines_free10  the same at 1/10.
  qb          + qb_good (expected starter's quality index - 1), om_qvol (his team-volume index), om_newqb, and
              qb_good x om_tsh_c, qb_good x om_xtgt_cq (both members).
  qb_l2       the qb columns in L2 only (M1 as base).
  lines_qb    qb's columns in both members and L2's line columns at 1/100 of lambda.
Writes .cache/blend_lines/refit_<pos>_<variant>.npz (L2, M1 per matrix row) and live_<pos>_<variant>.json.
"""
from __future__ import annotations

import json
import pickle
import sys
import time

import numpy as np

import common as C
import data as D
import engines as E
import qbctx
import run as R

LINE_LEGACY = ("implied", "spread", "total", "li", "snap_x_imp", "opp_x_imp", "om_opp_x_imp", "om_xpts_imp_cq")
QB_COLS = ("qb_good", "om_qvol", "om_newqb", "qbq_x_tsh", "qbq_x_xtgt")


def line_mask(M):
    return np.array([(g in ("game", "game_team")) or (c in LINE_LEGACY) for c, g in zip(M.cols, M.groups)])


def qb_extra(M):
    q = qbctx.qb_columns(M)
    g = q["qb_good"]
    return np.column_stack([g, q["om_qvol"], q["om_newqb"], g * C.col(M, "om_tsh_c"), g * C.col(M, "om_xtgt_cq")])


def qb_extra_live(rows):
    """As qb_extra on live rows: the team-level QB columns from the team's live RB rows (as qbctx does)."""
    rb = pickle.loads((C.CACHE / "live_RB.pkl").read_bytes())
    team = {}
    for r in rb:
        for c in ("qb_good", "om_qvol", "om_newqb"):
            if r.get(c) is not None:
                team.setdefault((r["team"], c), []).append(float(r[c]))
    def f(r, c):
        if c in ("qb_good", "om_qvol", "om_newqb"):
            v = team.get((r.get("team"), c))
            return float(np.median(v)) if v else np.nan
        return np.nan if r.get(c) is None else float(r[c])
    return np.array([[f(r, "qb_good"), f(r, "om_qvol"), f(r, "om_newqb"), f(r, "qb_good") * f(r, "om_tsh_c"),
                      f(r, "qb_good") * f(r, "om_xtgt_cq")] for r in rows])


def design(M, variant):
    """(X for L2, X for M1, L2 penalty multiplier per column of the L2 matrix)."""
    X = M.X
    mult = np.ones(X.shape[1])
    if variant.startswith("lines_free"):
        mult[line_mask(M)] = 0.1 if variant == "lines_free10" else 0.01
        return X, X, mult
    if variant in ("qb", "qb_l2", "lines_qb"):
        Xq = np.hstack([X, qb_extra(M).astype(np.float32)])
        mq = np.ones(Xq.shape[1])
        if variant == "lines_qb":
            mq[: X.shape[1]][line_mask(M)] = 0.01
        return Xq, (Xq if variant != "qb_l2" else X), mq
    return X, X, mult


def live_design(M, rows, variant):
    X = np.array([[np.nan if r.get(c) is None else float(r[c]) for c in M.cols] for r in rows], np.float32)
    if variant in ("qb", "qb_l2", "lines_qb"):
        Xq = np.hstack([X, qb_extra_live(rows).astype(np.float32)])
        return Xq, (Xq if variant != "qb_l2" else X)
    return X, X


def fit_pair(M, X2, X1, mult, tr, tr1, s, lam, g):
    import lightgbm as lgb
    wt = E.norm_w(D.ramp_weights(M.season[tr], M.week[tr], s))
    P = E.Prep(X2[tr], wt)
    pen = lam * mult[P.keep]
    pen = lam if np.all(pen == lam) else pen
    st = E.ridge(P.Z, M.y[tr], wt, [4.0 * pen])
    l2 = E.lad(P.Z, M.y[tr], wt, [pen], st)[0]
    w1 = E.norm_w(D.ramp_weights(M.season[tr1], M.week[tr1], s))
    prm = {"objective": "regression_l1", "learning_rate": 0.03, "num_leaves": g["leaves"],
           "min_data_in_leaf": g["min_leaf"], "feature_fraction": 0.5, "max_bin": 63, "verbose": -1,
           "num_threads": 1, "seed": 1}
    b = lgb.train(prm, lgb.Dataset(X1[tr1], label=M.y[tr1], weight=w1), num_boost_round=g["trees"])
    return P, l2, b


def run(pos, variant, live_week=(2026, 13)):
    import train_blend as TB
    I, M, S = C.load(pos)
    X2, X1, mult = design(M, variant)
    f = C.CACHE / f"refit_{pos}_{variant}.npz"
    if not f.exists():
        from pd import moved, scen_cols
        ci = scen_cols(M)
        out = {n: np.full(M.n, np.nan) for n in ("L2", "M1", "L2_10", "L2_30", "M1_10", "M1_30")}
        for s in C.T:
            lam = json.loads(TB.choose(I, "L2", s))["lam"]
            g = json.loads(TB.choose(I, "M1", s))
            for fw, tw in R.blocks(M, s, "4w"):
                t0 = time.time()
                tr = M.before(s, fw)
                te = M.graded & (M.season == s) & np.isin(M.week, tw)
                if not te.any():
                    continue
                P, l2, b = fit_pair(M, X2, X1, mult, tr, tr, s, lam, g)
                out["L2"][te] = np.maximum(E.lin(l2, P.apply(X2[te])), 0)
                out["M1"][te] = np.maximum(b.predict(X1[te]), 0)
                for lv in (10.0, 30.0):     # partial dependence ends (pd.py's 'opp' scenario)
                    m2 = moved(X2[te], ci, lv, "opp")[0]
                    m1 = moved(X1[te], ci, lv, "opp")[0]
                    out[f"L2_{lv:g}"][te] = np.maximum(E.lin(l2, P.apply(m2)), 0)
                    out[f"M1_{lv:g}"][te] = np.maximum(b.predict(m1.astype(np.float32)), 0)
                print(pos, variant, s, fw, f"{time.time() - t0:.0f}s", flush=True)
        np.savez_compressed(f, **out)
    # live
    s, w = live_week
    lam = json.loads(TB.choose(I, "L2", s))["lam"]
    g = json.loads(TB.choose(I, "M1", s))
    rows = pickle.loads((C.CACHE / f"live_{pos}.pkl").read_bytes())
    L2x, L1x = live_design(M, rows, variant)
    P, l2, b = fit_pair(M, X2, X1, mult, M.before(s, w), M.before(s, TB.fw_of(w)), s, lam, g)
    pl2 = np.maximum(E.lin(l2, P.apply(L2x)), 0)
    pm1 = np.maximum(b.predict(L1x), 0)
    live = {str(r.get("sleeper_id")): {"L2": float(a), "M1": float(c), "team": r.get("team")} for r, a, c in zip(rows, pl2, pm1)}
    # the L2 line columns' contribution for each live row (Q3)
    lm = np.zeros(X2.shape[1], bool)
    lm[: len(M.cols)] = line_mask(M)
    Z = P.apply(L2x)
    kl = lm[P.keep]
    for i, r in enumerate(rows):
        live[str(r.get("sleeper_id"))]["L2_lines"] = float(Z[i, kl] @ l2[1][kl])
    # Q3: L2 coefficients per SD on the line columns and the largest overall; M1 gain share of the line columns
    names = (list(M.cols) + list(QB_COLS))[: X2.shape[1]]
    kept = [n for n, k in zip(names, P.keep) if k]
    beta = l2[1]
    top = sorted(zip(kept, beta), key=lambda t: -abs(t[1]))[:25]
    lines_b = [(n, float(b_)) for n, b_, k in zip(kept, beta, kl) if k]
    gain = b.feature_importance("gain")
    n1 = (list(M.cols) + list(QB_COLS))[: X1.shape[1]]
    lm1 = np.array([(n in LINE_LEGACY) or (n.startswith(("g_", "t_g_"))) for n in n1])
    live["_q3"] = {"l2_top": [(n, float(v)) for n, v in top], "l2_lines": lines_b,
                   "l2_abs_beta_sum": float(np.abs(beta).sum()), "l2_lines_abs_beta_sum": float(np.abs(beta[kl]).sum()),
                   "m1_gain_share_lines": float(gain[lm1].sum() / gain.sum()),
                   "m1_top": sorted(zip(n1, gain.tolist()), key=lambda t: -t[1])[:25],
                   "m1_lines": sorted([(n, g_) for n, g_, k in zip(n1, gain.tolist(), lm1) if k], key=lambda t: -t[1])}
    (C.CACHE / f"live_{pos}_{variant}.json").write_text(json.dumps(live))
    return live


if __name__ == "__main__":
    for v in sys.argv[2:]:
        lv = run(sys.argv[1], v)
        for sid in ("11635", "13296"):
            print(v, sid, lv.get(sid))
