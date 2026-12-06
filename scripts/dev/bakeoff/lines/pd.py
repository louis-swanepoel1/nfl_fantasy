"""Q2: partial dependence of each member, the recipe and the champion on the team's implied total (offline).

    .cache/venv/bin/python scripts/dev/bakeoff/lines/pd.py WR [--scenario opp|total]

Refits (point-in-time) on each season's 4-week blocks (weeks 2, 6, 10, 14; M1's own schedule; L2 and the
champion are weekly in the bake-off, so their block fits are an approximation, reported against the stored series):
L2 (LAD-ridge, frozen lambda), M1 (LightGBM, frozen grid point), the champion (champ_fs_fit on the legacy columns).
Each block's graded rows are then re-scored with the implied total set to 10/14/18/22/26/30.

Scenario 'opp' (default): the opponent's implied total is held, so the game total and the spread move with it.
Scenario 'total': the game total is held, the spread moves (opponent implied = total - implied).
Moved consistently: t_g_implied, implied, t_g_opp_implied, g_total, total (= total - 44), t_g_spread, spread,
g_spread_home, g_spread_abs, t_g_dog7, t_g_fav7, g_shootout (total >= 50 and |spread| <= 3.5), t_g_wp and
g_home_wp (logit shifted by 0.138 a point of spread, the data's own slope), li and t_g_li (+ log ratio),
snap_x_imp (snap4 x implied), opp_x_imp, om_opp_x_imp, om_xpts_imp_cq (x new/old implied).
Held fixed: every usage/volume column, including om_xtgt_cq, om_xpts_cq (own_model's team volume comes from team
history, not the lines; later_weeks.neutral_row keeps them too), team pace/plays history, t_g_li's week average.
Writes .cache/blend_lines/pd_<pos>_<scenario>.npz.
"""
from __future__ import annotations

import json
import sys
import time

import numpy as np

import common as C
import data as D
import engines as E
import run as R

LEVELS = [10.0, 14.0, 18.0, 22.0, 26.0, 30.0]
WP_SLOPE = 0.138


def scen_cols(M):
    return {c: M.ci[c] for c in ("t_g_implied", "implied", "t_g_opp_implied", "g_total", "total", "t_g_spread", "spread",
                                 "g_spread_home", "g_spread_abs", "t_g_dog7", "t_g_fav7", "g_shootout", "t_g_wp",
                                 "g_home_wp", "li", "t_g_li", "snap_x_imp", "opp_x_imp", "om_opp_x_imp",
                                 "om_xpts_imp_cq", "t_g_home", "snap4") if c in M.ci}


def moved(X, ci, level, scenario):
    """X rows (a copy) with the implied total set to `level`."""
    X = X.astype(np.float64).copy()
    g = lambda c: X[:, ci[c]]
    imp0, opp0, tot0, sp0 = g("t_g_implied").copy(), g("t_g_opp_implied").copy(), g("g_total").copy(), g("t_g_spread").copy()
    imp = np.full(len(X), level)
    opp = opp0 if scenario == "opp" else np.maximum(tot0 - imp, 3.0)
    tot, sp = imp + opp, imp - opp
    home = g("t_g_home") == 1
    def put(c, v):
        if c in ci:
            X[:, ci[c]] = v
    put("t_g_implied", imp); put("implied", imp); put("t_g_opp_implied", opp); put("g_total", tot)
    put("total", tot - 44.0); put("t_g_spread", sp); put("spread", sp)
    put("g_spread_home", np.where(home, sp, -sp)); put("g_spread_abs", np.abs(sp))
    put("t_g_dog7", (sp <= -7).astype(float)); put("t_g_fav7", (sp >= 7).astype(float))
    put("g_shootout", ((tot >= 50) & (np.abs(sp) <= 3.5)).astype(float))
    wp0 = np.clip(g("t_g_wp"), 1e-4, 1 - 1e-4)
    wp = 1.0 / (1.0 + np.exp(-(np.log(wp0 / (1 - wp0)) + WP_SLOPE * (sp - sp0))))
    put("t_g_wp", wp); put("g_home_wp", np.where(home, wp, 1 - wp))
    ratio = imp / np.maximum(imp0, 1.0)
    for c in ("li", "t_g_li"):
        if c in ci:
            X[:, ci[c]] = X[:, ci[c]] + np.log(ratio)
    for c in ("opp_x_imp", "om_opp_x_imp", "om_xpts_imp_cq"):
        if c in ci:
            X[:, ci[c]] = X[:, ci[c]] * ratio
    put("snap_x_imp", g("snap4") * imp)
    return X, {"imp": imp, "sp": sp, "tot": tot, "ratio": ratio}


def legacy_moved(V, idx, mv):
    """The champion's input arrays (own_model.value, fills applied) for rows idx with the moved game."""
    out = {}
    out["implied"] = mv["imp"]
    out["spread"] = mv["sp"]
    out["total"] = mv["tot"] - 44.0
    if "li" in V:
        out["li"] = V["li"][idx] + np.log(mv["ratio"])
    if "snap4" in V:
        out["snap_x_imp"] = V["snap4"][idx] * mv["imp"]
    for n in ("opp_x_imp", "om_xpts_imp_cq"):
        if n in V:
            out[n] = V[n][idx] * mv["ratio"]
    return {n: v for n, v in out.items() if n in V}


def run(pos, scenario="opp"):
    import lightgbm as lgb
    import train_blend as TB
    I, M, S = C.load(pos)
    V, rows = I.legacy()
    ci = scen_cols(M)
    import variants as VS
    out = {f"{m}_{lv:g}": np.full(M.n, np.nan) for m in ("L2", "M1", "champ") for lv in LEVELS}
    out.update({f"{m}_base": np.full(M.n, np.nan) for m in ("L2", "M1", "champ")})
    for s in C.T:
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
            out["L2_base"][idx] = np.maximum(E.lin(l2, P.apply(Xb)), 0)
            out["M1_base"][idx] = np.maximum(b.predict(M.X[idx]), 0)
            Vt = {n: v for n, v in V.items()}
            out["champ_base"][idx] = E.champ_fs_predict(M, Vt, rows, ch, te)
            for lv in LEVELS:
                Xm, mv = moved(Xb, ci, lv, scenario)
                out[f"L2_{lv:g}"][idx] = np.maximum(E.lin(l2, P.apply(Xm)), 0)
                out[f"M1_{lv:g}"][idx] = np.maximum(b.predict(Xm.astype(np.float32)), 0)
                Lm = legacy_moved(V, idx, mv)
                Vfull = {n: v.copy() for n, v in V.items()}
                for n in Lm:
                    Vfull[n][idx] = Lm[n]
                out[f"champ_{lv:g}"][idx] = E.champ_fs_predict(M, Vfull, rows, ch, te)
            print(pos, s, fw, len(idx), f"{time.time() - t0:.0f}s", flush=True)
    # the L2 coefficients on the line columns at the last fit (for Q3)
    f = C.CACHE / f"pd_{pos}_{scenario}.npz"
    np.savez_compressed(f, **out)
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    sc = "total" if "--scenario" in a and a[a.index("--scenario") + 1] == "total" else "opp"
    run(a[0], sc)
