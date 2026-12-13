"""Return points research: shared loaders (offline; numpy). reports/research_return_points.md.

The Blend's served number, as scripts/dev/lpts/blend_check.series builds it (the walk-forward file's shipped series,
leaned as the live build leans it), on a matrix and a walk-forward folder given by RP_MAT and RP_WF (read only: this
research never rebuilds or writes a store). The league's scoring is the cached Sleeper league file
(fs_facts.league_scoring), never hard-coded.

Return history of a row = return points a game this season before the row (the store's point-in-time window
columns, scripts/dev/lpts/lpts_common.blend_return_cols); a row with no game this season yet reads last season's.
"""
from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for p in (ROOT / "scripts", ROOT / "scripts" / "dev", ROOT / "scripts" / "dev" / "blendfix2", ROOT / "scripts" / "dev" / "lpts"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import common2 as C  # noqa: E402
import lpts_common as L  # noqa: E402
import score as SC  # noqa: E402

T = C.T


def _dirs():
    mat, wf = os.environ.get("RP_MAT"), os.environ.get("RP_WF")
    if not mat or not wf:
        raise SystemExit("set RP_MAT (folder of mat_<POS>.npz) and RP_WF (folder of <POS>.json.gz)")
    return mat, wf


def scoring():
    import fs_facts
    return fs_facts.league_scoring(ROOT / ".cache")


def load(pos):
    """(M, served, unleaned, champion, k): k = graded target-season rows with a served number."""
    sp = importlib.util.spec_from_file_location("lpts_blend_check", ROOT / "scripts" / "dev" / "lpts" / "blend_check.py")
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    mat, wf = _dirs()
    M, raw, champ, sv = m.series(pos, mat, wf)
    k = M.graded & np.isin(M.season, T) & ~np.isnan(sv) & ~np.isnan(champ)
    return M, sv, raw, champ, k


def hist(M, sc):
    """{name: array}: return points a game before the row. s (this season, last season's where no game yet), l4,
    l1, ps, c (career), and lg_s (league points a game this season, the same fallback), share = s / lg_s."""
    R = L.blend_return_cols(M, sc)
    G = L.blend_league_cols(M, sc)
    s = np.where(np.isnan(R["s"]), np.nan_to_num(R["ps"]), R["s"])
    lg = np.where(np.isnan(G["s"]), G["ps"], G["s"])
    out = {"s": s, "l4": np.where(np.isnan(R["l4"]), s, R["l4"]), "l1": np.where(np.isnan(R["l1"]), s, R["l1"]),
           "ps": np.nan_to_num(R["ps"]), "c": np.nan_to_num(R["c"]), "lg_s": lg, "has_s": ~np.isnan(R["s"])}
    with np.errstate(divide="ignore", invalid="ignore"):
        out["share"] = np.where(np.nan_to_num(lg) > 0, s / lg, 0.0)
    return out


def cl_mean(d, M, mask):
    """(mean, SE clustered by team-game) of d over mask."""
    if not mask.any():
        return float("nan"), float("nan")
    g, se = SC.cluster_mean(d[mask], M.cluster[mask])
    return float(g), float(se or 0.0)


def cl_ols(y, X, groups):
    """OLS with cluster-robust SEs. X without the constant. -> (coef incl. constant, se)."""
    X = np.column_stack([np.ones(len(y))] + list(X))
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    e = y - X @ b
    bread = np.linalg.inv(X.T @ X)
    _, gi = np.unique(groups, return_inverse=True)
    S = np.zeros((gi.max() + 1, X.shape[1]))
    np.add.at(S, gi, X * e[:, None])
    V = bread @ (S.T @ S) @ bread
    return b, np.sqrt(np.diag(V))
