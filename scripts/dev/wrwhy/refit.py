"""wrwhy: L2 block refits of the registered in-model candidates (offline; numpy). reports/research_mcconkey_douglas.md.

    .cache/venv/bin/python scripts/dev/wrwhy/refit.py VARIANT [VARIANT ...]

Base: main's WR design as blendfix2 refitted it (refit2 `combo_WR`: L2 on the PR 64 matrix plus qd_x, qbd_x, qsw_x,
w15_x, qd_x at λ/100; .cache/blend/fix2/refit_WR_combo_WR.npz), on the same schedule (weeks 2, 6, 10, 14 of each
season, graded rows before the block, the season's frozen λ). A variant adds new columns and/or lowers the penalty of
named existing columns (multiplier `free`); M1 is not refitted (no candidate touches it), so a variant moves the
served number by 0.5 x its L2 change. Writes .cache/blend/wrwhy/refit_WR_<variant>.npz (L2).

VARIANTS was written into the report's registry before anything was scored.
"""
from __future__ import annotations

import json
import sys
import time

import numpy as np

import common as W  # noqa: F401  (paths)
import common2 as C

BASE = {"l2": ["qd_x", "qbd_x", "qsw_x", "w15_x"], "free_cols": {"qd_x": 0.01}}   # refit2 combo_WR (main)
QB_COLS = ["qb_good", "qbq_x_tsh", "qbq_x_xtgt", "om_qvol"]
TAL_COLS = ["p_fantasy_points_ppr_ps", "p_fantasy_points_ppr_c", "p_ep_rec_eff_c", "p_ep_tgt_share_c",
            "p_ep_tgt_share_ps", "om_pick"]
FREE = 0.01


def _c(M, n):
    return C.col(M, n)


def _team_tgts(M):
    t = _c(M, "om_tsh_c")
    return np.where(t > 0.01, _c(M, "om_xtgt_cq") / np.where(t > 0.01, t, 1.0), np.nan)


NEW = {
    "qbl_x": lambda M: _c(M, "qb_good") * _c(M, "om_xpts_cq"),
    "shgap_x": lambda M: (_c(M, "p_ep_tgt_share_c") - _c(M, "p_ep_tgt_share_h4")) * _team_tgts(M),
    "effx": lambda M: (_c(M, "p_ep_rec_eff_c") - 1.0) * _c(M, "om_xpts_cq"),
}

VARIANTS = {
    "K0_control": {},           # must reproduce refit_WR_combo_WR.npz exactly (the harness check)
    "K1_qbfree": {"free_existing": QB_COLS},
    "K2_qblev": {"new": ["qbl_x"]},
    "K3_talfree": {"free_existing": TAL_COLS},
    "K4_shgap": {"new": ["shgap_x"]},
    "K5_effx": {"new": ["effx"]},
    "K6_both": {"free_existing": QB_COLS + TAL_COLS, "new": ["effx"]},
}


def run(variant):
    import data as D
    import engines as E
    import run as R
    import train_blend as TB
    v = VARIANTS[variant]
    W.SCRATCH.mkdir(parents=True, exist_ok=True)
    f = W.SCRATCH / f"refit_WR_{variant}.npz"
    if f.exists():
        print("exists", f)
        return
    I, M, S = C.load("WR")
    base_new = C.cand_cols(M, "WR", BASE["l2"])
    new = [np.asarray(NEW[n](M), np.float32) for n in v.get("new", [])]
    X2 = np.hstack([M.X, base_new] + ([np.column_stack(new)] if new else []))
    mult = np.ones(X2.shape[1])
    nb = M.X.shape[1]
    for j, c in enumerate(BASE["l2"]):
        mult[nb + j] = BASE["free_cols"].get(c, 1.0)
    for c in v.get("free_existing", []):
        mult[M.ci[c]] = FREE
    mult[nb + len(BASE["l2"]):] = FREE
    out = np.full(M.n, np.nan)
    for s in C.T:
        lam = json.loads(TB.choose(I, "L2", s))["lam"]
        for fw, tw in R.blocks(M, s, "4w"):
            t0 = time.time()
            tr = M.before(s, fw)
            te = M.graded & (M.season == s) & np.isin(M.week, tw)
            if not te.any():
                continue
            wt = E.norm_w(D.ramp_weights(M.season[tr], M.week[tr], s))
            P = E.Prep(X2[tr], wt)
            pen = lam * mult[P.keep]
            l2 = E.lad(P.Z, M.y[tr], wt, [pen], E.ridge(P.Z, M.y[tr], wt, [4.0 * pen]))[0]
            out[te] = np.maximum(E.lin(l2, P.apply(X2[te])), 0)
            print("WR", variant, s, fw, f"{time.time() - t0:.0f}s", flush=True)
    np.savez_compressed(f, L2=out)


if __name__ == "__main__":
    for vv in sys.argv[1:]:
        run(vv)
