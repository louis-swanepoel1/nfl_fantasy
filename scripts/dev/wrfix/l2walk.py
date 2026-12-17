#!/usr/bin/env python3
"""l2walk.py MAT_DIR OUT.npz VARIANT...: WR's median-regression member (L2) walked forward 2021-26 under a
registered variant (reports/wr_fix.md, sections 3 and 4). Offline, numpy.

Each variant is refitted at Weeks 2, 6, 10 and 14 of every target season on the graded rows before it (the bake-off's
4-weekly schedule, the same for the control, so the control scores exactly 0 against itself) with the season's
frozen penalty (the walk-forward file's L2 choice), blend_model.L2_PENALTY's multipliers and train_blend's ramp
weights: fit_l2's own recipe. Predictions are written keyed season|week|pid; score.py compares them."""
import gzip
import json
import sys
from pathlib import Path

import numpy as np

SCRIPTS = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(SCRIPTS), str(SCRIPTS / "dev" / "bakeoff")]
import blend_model as BM  # noqa: E402
import data as D  # noqa: E402
import engines as E  # noqa: E402

TARGETS = (2021, 2022, 2023, 2024, 2025, 2026)
REFIT = (2, 6, 10, 14)
TOP = 36     # "starters": a league's WR pool (go_for_it's cut here)


def top_by_base(M, n=TOP):
    """Rows the Base model ranks in the top n WR of their week (the champion's walk-forward number: point-in-time)."""
    out = np.zeros(M.n, bool)
    sw = M.season * 100 + M.week
    c = np.where(np.isnan(M.champ), -1.0, M.champ)
    for k in np.unique(sw):
        m = np.where(sw == k)[0]
        out[m[np.argsort(-c[m], kind="stable")[:n]]] = True
    return out


def x_of(M, name):
    j = M.ci.get(name)
    if j is not None:
        return M.X[:, j].astype(np.float64)
    return M.L[:, M.legacy.index(name)].astype(np.float64)


# name: (extra columns {new name: fn(M) -> values}, penalty multipliers {column: mult}, row-weight fn(M) or None)
def _prod(a, b):
    return lambda M: x_of(M, a) * x_of(M, b)


def _xtgt_l4(M):
    """Expected targets on his last-4 share: nflverse's target share over his last 4 games x the team's expected
    targets behind the Base model's own number (om_xtgt_cq / om_tsh_c: recent team targets x the expected QB's index)."""
    tsh = x_of(M, "om_tsh_c")
    team = np.where(tsh > 0, x_of(M, "om_xtgt_cq") / np.where(tsh > 0, tsh, 1.0), np.nan)
    return x_of(M, "p_target_share_l4") * team


def _vet_x_lvl(M):
    """Six or more seasons in the league x his level (the DERIVED_X form: a flag x blend_model._LV)."""
    y = x_of(M, "om_yrs")
    return np.where(np.isnan(y), np.nan, (y >= 6).astype(float)) * x_of(M, LV)


LV = BM._LV["WR"]
LIGHT = 0.01
VARIANTS = {
    "control": ({}, {}, None),
    # section 3: registered inputs (reports/registry/wr_fix_20261216.json), each alone, at the light penalty
    "xtgt_l4": ({"wf_xtgt_l4": _xtgt_l4}, {"wf_xtgt_l4": LIGHT}, None),
    "vet_x_lvl": ({"wf_vet_x": _vet_x_lvl}, {"wf_vet_x": LIGHT}, None),
    "ez_x_imp": ({"wf_ez_x_imp": lambda M: x_of(M, "p_tgt_ez_tsh_s") * x_of(M, "implied")}, {"wf_ez_x_imp": LIGHT}, None),
    # section 4: registered weights
    "starters_w2": ({}, {}, lambda M: np.where(top_by_base(M), 2.0, 1.0)),
}


def lams(wf):
    W = json.load(gzip.open(wf))
    return {int(s): json.loads(v)["lam"] for s, v in W["params"]["L2"].items()}


def walk(M, lam, extra, mult, wfn):
    X, cols = M.X, list(M.cols)
    if extra:
        X = np.column_stack([X] + [f(M).astype(np.float32) for f in extra.values()])
        cols += list(extra)
    pm = dict(BM.L2_PENALTY.get("WR") or {}, **mult)
    pv = np.array([float(pm.get(c, 1.0)) for c in cols])
    rw = wfn(M) if wfn else None
    out = np.full(M.n, np.nan)
    for s in TARGETS:
        for i, w0 in enumerate(REFIT):
            w1 = REFIT[i + 1] if i + 1 < len(REFIT) else 99
            tr = M.before(s, w0)
            te = (M.season == s) & (M.week >= w0) & (M.week < w1)
            if not te.any() or tr.sum() < 500:
                continue
            w = D.ramp_weights(M.season[tr], M.week[tr], s)
            if rw is not None:
                w = w * rw[tr]
            w = E.norm_w(w)
            P = E.Prep(X[tr], w)
            pen = lam[s] * pv[P.keep]
            m = E.lad(P.Z, M.y[tr], w, [pen], E.ridge(P.Z, M.y[tr], w, [4.0 * pen]))[0]
            out[te] = np.maximum(E.lin(m, P.apply(X[te])), 0.0)
        print(s, "done", flush=True)
    return out


if __name__ == "__main__":
    mat, dest, wf = sys.argv[1], sys.argv[2], sys.argv[3]
    M = D.Mat("WR", root=mat)
    res = {"key": np.array([f"{s}|{w}|{p}" for s, w, p in zip(M.season, M.week, M.pid)]), "top": top_by_base(M)}
    for v in sys.argv[4:]:
        res[v] = walk(M, lams(wf), *VARIANTS[v])
    np.savez(dest, **res)
