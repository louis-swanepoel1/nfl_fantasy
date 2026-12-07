"""League points history in the Blend model: L2 and M1 block refits (offline; numpy, LightGBM).
reports/research_league_points.md.

    .cache/venv/bin/python scripts/dev/lpts/refit.py POS VARIANT [VARIANT ...] [--seasons=2026] [--seeds=1]

Base per position = main's Blend design as blendfix2 refitted it (refit2.py's schedule: fit at weeks 2, 6, 10, 14 on
graded rows before the block, the season's frozen lambda / tree grid): WR L2 `combo_WR`, TE L2 `combo_TE2`, RB L2
`base`; M1 `base` (seeds 1-3) at every position. A variant changes the matrix both members read; M1 is refitted at
the three seeds. Variants (registered here before any was scored, 7 Dec 2026):
  LC_control  nothing changed (run on 2026 only: must equal blendfix2's base refit)
  LA_swap     p_fantasy_points_ppr_<w> (7 windows) replaced by league points a game (lpts_common.blend_league_cols)
  LB_add      p_ret_pts_<w> (7 windows: kick/punt return yards and return TDs on league scoring) added beside
  K3_*        WR only, the same on main's current L2 penalties (gap-wr K3), L2 only
Writes .cache/lpts/refit_<POS>_<variant>[_<seasons>].npz (L2, M1_s1..s3).
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "dev" / "blendfix2"))
sys.path.insert(0, str(HERE))

import common2 as C  # noqa: E402
import lpts_common as L  # noqa: E402

SCRATCH = ROOT / ".cache" / "lpts"
BASE = {"WR": ("combo_WR", ["qd_x", "qbd_x", "qsw_x", "w15_x"], {"qd_x": 0.01}),
        "TE": ("combo_TE2", ["qd_x", "w15_x"], {"qd_x": 0.01, "w15_x": 0.01}),
        "RB": ("base", [], {})}
SEEDS = (1, 2, 3)
VARIANTS = {"LC_control": {}, "LA_swap": {"swap": True}, "LB_add": {"add": True},
            # WR on main's current L2 penalties (gap-wr K3: the long-view columns, two of them PPR a game, at
            # lambda/100; base L2 = .cache/blend/wrwhy/refit_WR_K3_talfree.npz). L2 only: M1 is unaffected by L2's
            # penalties, so the M1 change of LA_swap / LB_add carries over. K3_control must equal that file.
            "K3_control": {"k3": True}, "K3_LA_swap": {"k3": True, "swap": True},
            "K3_LB_add": {"k3": True, "add": True},
            # registered 7 Dec after LA/LB (RB) were scored, before these ran: the Base model's own fields (om_*,
            # matrix columns both members read) rebuilt on league points (base_exp LA_league via dump_om.py), the
            # change a production rebuild makes to them; LF adds the p_ swap; LF_ret adds om_ret beside (both members)
            "LO_om": {"om": True}, "LF_all": {"om": True, "swap": True},
            "LF_ret": {"om": True, "swap": True, "om_ret": True},
            "K3_LF_all": {"k3": True, "om": True, "swap": True},
            "K3_LF_ret": {"k3": True, "om": True, "swap": True, "om_ret": True}}
K3_COLS = ("p_fantasy_points_ppr_ps", "p_fantasy_points_ppr_c", "p_ep_rec_eff_c", "p_ep_tgt_share_c",
           "p_ep_tgt_share_ps", "om_pick")


def matrices(M, pos, v):
    """(X for L2 without the base candidate columns, extra columns for both members or None)."""
    sc = L.scoring()
    X = M.X
    extra = None
    if v.get("swap"):
        X = M.X.copy()
        for w, col in L.blend_league_cols(M, sc).items():
            X[:, M.ci[f"p_fantasy_points_ppr_{w}"]] = col.astype(np.float32)
    if v.get("om"):
        X = X.copy() if X is M.X else X
        for c, d in om_deltas(M).items():
            j = M.ci[c]
            X[:, j] = (X[:, j].astype(float) + d).astype(np.float32)
    cols = []
    if v.get("add"):
        cols += list(L.blend_return_cols(M, sc).values())
    if v.get("om_ret"):
        cols.append(om_field(M, "league__om_ret"))
    if cols:
        extra = np.column_stack(cols).astype(np.float32)
    return X, extra


_OM = {}


def _om():
    if not _OM:
        z = np.load(SCRATCH / "om_league.npz", allow_pickle=False)
        _OM["idx"] = {k: i for i, k in enumerate(z["keys"].tolist())}
        _OM["z"] = {k: z[k] for k in z.files if k != "keys"}
    return _OM


def om_field(M, name):
    o = _om()
    col = o["z"][name]
    out = np.full(M.n, np.nan)
    for i in range(M.n):
        j = o["idx"].get(f"{int(M.season[i])}|{int(M.week[i])}|{M.pid[i]}")
        if j is not None:
            out[i] = col[j]
    return out


def om_deltas(M):
    """{matrix om_* column: league - PPR value of that field on the matched row (0 where unmatched or equal)}."""
    o = _om()
    out = {}
    for name in o["z"]:
        if not name.startswith("ppr__"):
            continue
        f = name[5:]
        if f not in M.ci or f == "om_ret":
            continue
        d = np.nan_to_num(om_field(M, "league__" + f) - om_field(M, name))
        if np.any(d != 0):
            out[f] = d
    return out


def run(pos, variant, seasons=None, seeds=SEEDS):
    import lightgbm as lgb
    import data as D
    import engines as E
    import run as R
    import train_blend as TB
    v = VARIANTS[variant]
    SCRATCH.mkdir(parents=True, exist_ok=True)
    tag = "" if not seasons else "_" + "_".join(map(str, seasons))
    f = SCRATCH / f"refit_{pos}_{variant}{tag}.npz"
    if f.exists():
        print("exists", f)
        return
    I, M, S = C.load(pos)
    X, extra = matrices(M, pos, v)
    bname, bcols, bfree = BASE[pos]
    parts = [X]
    if bcols:
        parts.append(C.cand_cols(M, pos, bcols))
    if extra is not None:
        parts.append(extra)
    X2 = np.hstack(parts) if len(parts) > 1 else X
    mult = np.ones(X2.shape[1])
    nb = X.shape[1]
    for j, c in enumerate(bcols):
        mult[nb + j] = bfree.get(c, 1.0)
    if v.get("k3"):
        for c in K3_COLS:
            mult[M.ci[c]] = 0.01
        seeds = ()
    X1 = X[:, TB.m1_columns(I)]
    if extra is not None:
        X1 = np.hstack([X1, extra])
    out = {"L2": np.full(M.n, np.nan)}
    for sd in seeds:
        out[f"M1_s{sd}"] = np.full(M.n, np.nan)
    for s in (seasons or C.T):
        lam = json.loads(TB.choose(I, "L2", s))["lam"]
        g = json.loads(TB.choose(I, "M1", s))
        for fw, tw in R.blocks(M, s, "4w"):
            t0 = time.time()
            tr = M.before(s, fw)
            te = M.graded & (M.season == s) & np.isin(M.week, tw)
            if not te.any():
                continue
            wt = E.norm_w(D.ramp_weights(M.season[tr], M.week[tr], s))
            P = E.Prep(X2[tr], wt)
            pen = lam * mult[P.keep]
            pen = lam if np.all(pen == lam) else pen
            l2 = E.lad(P.Z, M.y[tr], wt, [pen], E.ridge(P.Z, M.y[tr], wt, [4.0 * pen]))[0]
            out["L2"][te] = np.maximum(E.lin(l2, P.apply(X2[te])), 0)
            for sd in seeds:
                prm = {"objective": "regression_l1", "learning_rate": 0.03, "num_leaves": g["leaves"],
                       "min_data_in_leaf": g["min_leaf"], "feature_fraction": 0.5, "max_bin": 63, "verbose": -1,
                       "num_threads": 1, "seed": sd}
                b = lgb.train(prm, lgb.Dataset(X1[tr], label=M.y[tr], weight=wt), num_boost_round=g["trees"])
                out[f"M1_s{sd}"][te] = np.maximum(b.predict(X1[te]), 0)
            print(pos, variant, s, fw, f"{time.time() - t0:.0f}s", flush=True)
    np.savez_compressed(f, **out)


if __name__ == "__main__":
    pos = sys.argv[1]
    seas, seeds, names = None, SEEDS, []
    for a in sys.argv[2:]:
        if a.startswith("--seasons="):
            seas = [int(x) for x in a.split("=", 1)[1].split(",")]
        elif a.startswith("--seeds="):
            seeds = tuple(int(x) for x in a.split("=", 1)[1].split(","))
        else:
            names.append(a)
    for vv in names:
        run(pos, vv, seas, seeds)
