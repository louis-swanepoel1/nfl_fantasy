"""blendfix round, part B: parity of a refitted export (standard-library scorer, blend_model) against the training
libraries' own numbers (numpy for L2, LightGBM's Booster.predict for M1), on a week's matrix rows. Offline.

    .cache/venv/bin/python scripts/dev/blendfix/parity_new.py POS MAT_DIR WF_DIR S:W [S:W ...]

For each (s, w): the export as of (s, w) (train_blend.fit, guards skipped) is scored by blend_model on week w's rows
(train_blend.hist_rows); L2 is refitted with numpy as fit_l2 does and predicted with engines.lin, M1 is retrained as
fit_m1 does and predicted with the Booster; the walk-forward file's numbers for the week are compared too. Prints
the largest absolute difference per member and for the recipe (E4 / E6 / R3 against the file).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import numpy as np  # noqa: E402

import train_blend as TB  # noqa: E402


def main(pos, mat, wf, weeks):
    import lightgbm as lgb
    import blend_model as BM
    import data as D
    import engines as E
    import variants as VS
    TB.guards = lambda I, s, w, cols, exp=None: {}
    I = TB.Inputs(pos, root=mat, wf_dir=wf)
    M = I.M
    out = {}
    for s, w in weeks:
        idx = np.where(M.test(s, w))[0]
        exp, _ = TB.fit(pos, s, w, I=I)
        model = BM.load(exp, build=(s, w))
        rows = TB.hist_rows(I, idx)
        sc = model.score(rows)
        got = {n: np.array([sc[r["pid"]]["members"][n] for r in rows], float) for n in ("L2", "M1")}
        # numpy L2, as fit_l2
        lam = json.loads(TB.choose(I, "L2", s))["lam"]
        tr = M.before(s, w)
        P, Z, _, y, wt = VS.VARIANTS["L2"].prep(M, tr, np.zeros(M.n, bool), s)
        pen = TB.l2_penalty(M, P, lam, pos)      # per-column multipliers (blendfix2 round)
        b, beta = E.lad(Z, y, wt, [pen], E.ridge(Z, y, wt, [4.0 * pen]))[0]
        l2 = np.maximum(E.lin((b, beta), P.apply(M.X[idx])), 0.0)
        # LightGBM M1, as fit_m1
        g = json.loads(TB.choose(I, "M1", s))
        tr1 = M.before(s, TB.fw_of(w))
        wt1 = E.norm_w(D.ramp_weights(M.season[tr1], M.week[tr1], s))
        prm = {"objective": "regression_l1", "learning_rate": 0.03, "num_leaves": g["leaves"],
               "min_data_in_leaf": g["min_leaf"], "feature_fraction": 0.5, "max_bin": 63, "verbose": -1,
               "num_threads": 1, "seed": 1}
        keep = TB.m1_columns(I)
        bst = lgb.train(prm, lgb.Dataset(M.X[tr1][:, keep], label=M.y[tr1], weight=wt1), num_boost_round=g["trees"])
        m1 = np.maximum(bst.predict(M.X[idx][:, keep]), 0.0)
        res = {"rows": int(len(idx)), "L2_vs_numpy": float(np.abs(got["L2"] - l2).max()),
               "M1_vs_lightgbm": float(np.abs(got["M1"] - m1).max())}
        for n in ("L2", "M1", "E4", "E6", "R3"):
            st = I.wf(n)[idx]
            if np.isnan(st).all():
                continue
            if n in got:
                mine = got[n]
            else:
                spec = {r["series"]: r for rr in (exp["recipes"]["this_week"], exp["recipes"]["later"])
                        for r in (rr.values() if "kind" not in rr else [rr])}.get(n)
                if spec is None:
                    continue
                mine = np.array([np.nan if (v := BM.apply_spec(spec, sc[r["pid"]]["members"], r)) is None else v
                                 for r in rows], float)
            k = ~np.isnan(st) & ~np.isnan(mine)
            res[f"{n}_vs_file"] = float(np.abs(st[k] - mine[k]).max()) if k.any() else None
        cols = set(exp["columns"])
        res["extra_in_export"] = [c for c in BM.INPUT_EXTRA.get(pos, ()) if c in cols]
        out[f"{s}:{w}"] = res
        print(pos, s, w, json.dumps(res), flush=True)
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    main(a[0], a[1], a[2], [tuple(int(x) for x in t.split(":")) for t in a[3:]])
