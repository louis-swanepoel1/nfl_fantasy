"""Phase 4 live replay, the model side (offline; numpy, LightGBM): for each position and replay week, the
candidates' members fitted exactly as the walk-forward fitted them, written as plain data for the standard-library
scorer (live_score.py).

    .cache/venv/bin/python scripts/dev/bakeoff/export_live.py 2026 8 11     # .cache/champcheck/export/<pos>_<s>_<w>.json.gz

Per (position, week):
  l2     L2 at the 2026 grid point, fitted on graded rows before the week (L2 refits weekly): fill, mean, sd,
         coefficient per column, the clip.
  m1     M1 at the 2026 grid point, fitted at the 4-week block's refit week (6 or 10): trees as flat lists.
  champ  the champion refitted from the store's legacy columns (champ_fs: own_model's ridge + median fit;
         equal to the champion to 1e-11): names, mean, sd, coefficients.
  shift  each candidate's walk-forward median-shift constant for the week (median residual of every earlier graded
         row of the candidate's own walk-forward numbers).
  hist   the history rows of the week (the store's values, for the history-vs-live column comparison) and the
         offline numbers (members, candidates, champion, actual points).
A self-check refits nothing twice: the numpy number of each export on the history rows must equal the stored
walk-forward unit (to 1e-9; trees exactly).
"""
from __future__ import annotations

import gzip
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import champcheck as C  # noqa: E402
import data as D  # noqa: E402
import engines as E  # noqa: E402
import run as R  # noqa: E402

OUT = C.CC / "export"
POS = ("RB", "WR", "TE")


def fit_l2(M, s, w):
    import variants as VS
    lam = json.loads(R.choose("L2", M.pos, s, M))["lam"]
    tr, te = M.before(s, w), M.test(s, w)
    P, Z, Zt, y, wt = VS.VARIANTS["L2"].prep(M, tr, te, s)
    b, beta = E.lad(Z, y, wt, [lam], E.ridge(Z, y, wt, [4.0 * lam]))[0]
    cols = np.array(M.cols)[P.keep]
    m = {"lam": lam, "b": float(b), "clip": E.CLIP,
         "cols": [[str(c), float(f), float(mu), float(sd), float(be)] for c, f, mu, sd, be in
                  zip(cols, P.fill[P.keep], P.mu[P.keep], P.sd[P.keep], beta)]}
    return m, np.maximum(E.lin((b, beta), Zt), 0.0)


def fit_m1(M, s, w):
    import lightgbm as lgb
    import export as X
    g = json.loads(R.choose("M1", M.pos, s, M))
    fw = max(c for c in R.REFIT_4W if c <= w)
    tr, te = M.before(s, fw), M.test(s, w)
    wt = E.norm_w(D.ramp_weights(M.season[tr], M.week[tr], s))
    prm = {"objective": "regression_l1", "learning_rate": 0.03, "num_leaves": g["leaves"],
           "min_data_in_leaf": g["min_leaf"], "feature_fraction": 0.5, "max_bin": 63, "verbose": -1,
           "num_threads": 1, "seed": 1}
    b = lgb.train(prm, lgb.Dataset(M.X[tr], label=M.y[tr], weight=wt), num_boost_round=g["trees"])
    d = b.dump_model()
    trees = []
    for ti in d["tree_info"]:
        rows = []
        X.flat_tree(ti["tree_structure"], rows)
        trees.append(rows)
    used = sorted({n[0] for t in trees for n in t if n[0] >= 0})
    # the scorer reads only the columns the trees split on: re-index to that list
    remap = {c: i for i, c in enumerate(used)}
    trees = [[[remap[n[0]], n[1], n[2], n[3], n[4]] if n[0] >= 0 else n for n in t] for t in trees]
    m = {"grid": g, "fit_week": fw, "init": 0.0, "cols": [M.cols[i] for i in used], "trees": trees}
    return m, np.maximum(b.predict(M.X[te]), 0.0)


def fit_champ(M, s, w, V, rows):
    import own_model as OM
    tr, te = M.before(s, w), M.test(s, w)
    m = E.champ_fs_fit(M, V, tr, s)
    p = E.champ_fs_predict(M, V, rows, m, te)
    out = {"names": list(m["names"]), "mu": [float(x) for x in m["mu"]], "sd": [float(x) for x in m["sd"]],
           "beta": [float(x) for x in m["beta"]], "calib": m["calib"], "qb_layer": M.pos in OM.QB_LAYER_POS}
    return out, p


def main(season, w0, w1):
    import own_model as OM
    OUT.mkdir(parents=True, exist_ok=True)
    checks = {}
    for pos in POS:
        M = D.Mat(pos)
        V, rows = E.legacy_values(M, sorted(set(OM.FEATURES[pos]) | {"qb_own"}))
        cand = C.candidates(pos, M)            # stored walk-forward numbers, with the shifted twins
        consts = {}
        for c in C.CANDIDATES[pos]:
            _, consts[c] = C.shift(M, cand[c], return_const=True)
        mem = {n: C.unit_preds(n, pos, M, C.STORED) for n in ("L2", "M1")}
        for w in range(w0, w1 + 1):
            te = M.test(season, w)
            idx = np.where(te)[0]
            l2, pl2 = fit_l2(M, season, w)
            m1, pm1 = fit_m1(M, season, w)
            ch, pch = fit_champ(M, season, w, V, rows)
            ck = {"l2_max": float(np.abs(pl2 - mem["L2"][idx]).max()), "m1_max": float(np.abs(pm1 - mem["M1"][idx]).max()),
                  "champ_max": float(np.abs(pch - M.champ[idx]).max())}
            checks[f"{pos}_{w}"] = ck
            print(pos, w, json.dumps(ck), flush=True)
            hist = {"cols": M.cols, "legacy": M.legacy, "rows": {}}
            for i in idx:
                hist["rows"][str(M.pid[i])] = {
                    "x": [None if np.isnan(v) else float(v) for v in M.X[i]],
                    "y": float(M.y[i]), "champ": float(M.champ[i]), "L2": float(mem["L2"][i]), "M1": float(mem["M1"][i]),
                    **{c: float(cand[c][i]) for c in cand}}
            blob = {"pos": pos, "season": season, "week": w, "l2": l2, "m1": m1, "champ": ch,
                    "candidates": list(C.CANDIDATES[pos]),
                    "shift": {c: float(consts[c][idx[0]]) for c in C.CANDIDATES[pos]}, "hist": hist}
            (OUT / f"{pos}_{season}_{w}.json.gz").write_bytes(gzip.compress(json.dumps(blob).encode()))
    (OUT / "selfcheck.json").write_text(json.dumps(checks, indent=1))


if __name__ == "__main__":
    main(int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]))
