"""What exporting a linear winner takes (offline): fit on every graded row, write the model as data, score one week
with the standard library only, compare with the numpy number, report size and time.

    .cache/venv/bin/python scripts/dev/bakeoff/export.py WR L2
The export goes to .cache/bakeoff/export_<pos>_<variant>.json (not data/: Phase 5 wires a winner in).
"""
from __future__ import annotations

import gzip
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import data as D  # noqa: E402
import engines as E  # noqa: E402
import run as R  # noqa: E402
import variants as VS  # noqa: E402


def score_row(m, x):
    """Standard library: x is {column: value or None}. max(b + sum beta * clip((x or fill - mu) / sd), 0)."""
    v = m["b"]
    clip = m["clip"]
    for c, fill, mu, sd, beta in m["cols"]:
        xv = x.get(c)
        z = ((fill if xv is None else xv) - mu) / sd
        v += beta * (clip if z > clip else -clip if z < -clip else z)
    return v if v > 0.0 else 0.0


def main(pos, name):
    M = VS.mat(pos)
    V = VS.VARIANTS[name]
    s = 2026
    lam = json.loads(R.choose(name, pos, s, M))["lam"]
    last = int(M.week[M.season == s].max())
    tr = M.graded & ~((M.season == s) & (M.week == last))
    te = M.graded & (M.season == s) & (M.week == last)
    t = time.time()
    P, Z, Zt, y, w = V.prep(M, tr, te, s)
    b, beta = E.lad(Z, y, w, [lam], E.ridge(Z, y, w, [4.0 * lam]))[0]
    fit_s = time.time() - t
    cols = np.array(M.cols)[P.keep]
    m = {"pos": pos, "variant": name, "lam": lam, "b": b, "clip": E.CLIP,
         "cols": [[c, float(f), float(mu), float(sd), float(be)] for c, f, mu, sd, be in
                  zip(cols, P.fill[P.keep], P.mu[P.keep], P.sd[P.keep], beta)]}
    blob = json.dumps(m).encode()
    out = D.OUT / f"export_{pos}_{name}.json"
    out.write_bytes(blob)
    rows = [{c: (None if np.isnan(v) else float(v)) for c, v in zip(M.cols, r)} for r in M.X[te]]
    rows600 = (rows * (600 // len(rows) + 1))[:600]
    m2 = json.loads(blob)
    t = time.time()
    got = [score_row(m2, x) for x in rows600]
    py_s = time.time() - t
    ref = np.maximum(E.lin((b, beta), Zt), 0.0)
    diff = float(np.abs(np.array(got[:len(rows)]) - ref).max())
    print(json.dumps({"pos": pos, "variant": name, "columns": len(cols), "export_kb": round(len(blob) / 1024, 1),
                      "export_gz_kb": round(len(gzip.compress(blob, 6)) / 1024, 1), "fit_seconds": round(fit_s, 1),
                      "rows_scored": 600, "pure_python_seconds": round(py_s, 2), "max_abs_diff_vs_numpy": diff}))


def flat_tree(node, out):
    """One tree as rows [column index, threshold, missing goes left, left, right] or [-1, leaf value]."""
    i = len(out)
    if "leaf_value" in node:
        out.append([-1, node["leaf_value"]])
        return i
    if node.get("decision_type", "<=") != "<=":         # a categorical split ("==") has no <= threshold to export
        raise ValueError(f"tree split with decision_type {node.get('decision_type')!r}: only numeric '<=' is exported")
    out.append(None)
    le = flat_tree(node["left_child"], out)
    ri = flat_tree(node["right_child"], out)
    nan_left = node["default_left"] if node["missing_type"] == "NaN" else None    # None: a gap reads as 0
    out[i] = [node["split_feature"], node["threshold"], nan_left, le, ri]
    return i


def score_trees(m, x):
    """Standard library: x is the row as a list in the export's column order, None for a gap."""
    v = m["init"]
    for t in m["trees"]:
        n = t[0]
        while n[0] >= 0:
            xv = x[n[0]]
            if xv is None:
                left = n[2] if n[2] is not None else 0.0 <= n[1]
            else:
                left = xv <= n[1]
            n = t[n[3] if left else n[4]]
        v += n[1]
    return v if v > 0.0 else 0.0


def trees(pos, name="M1"):
    """The same check for the boosted trees (M1): size as data and pure-python scoring time."""
    import lightgbm as lgb
    M = VS.mat(pos)
    s = 2026
    g = json.loads(R.choose(name, pos, s, M))
    last = int(M.week[M.season == s].max())
    tr = M.graded & ~((M.season == s) & (M.week == last))
    te = M.graded & (M.season == s) & (M.week == last)
    w = E.norm_w(D.ramp_weights(M.season[tr], M.week[tr], s))
    prm = {"objective": "regression_l1", "learning_rate": 0.03, "num_leaves": g["leaves"],
           "min_data_in_leaf": g["min_leaf"], "feature_fraction": 0.5, "max_bin": 63, "verbose": -1,
           "num_threads": 1, "seed": 1}
    t = time.time()
    b = lgb.train(prm, lgb.Dataset(M.X[tr], label=M.y[tr], weight=w), num_boost_round=g["trees"])
    fit_s = time.time() - t
    d = b.dump_model()
    m = {"pos": pos, "variant": name, "grid": g, "init": 0.0, "cols": list(M.cols), "trees": []}
    for tinfo in d["tree_info"]:
        rows = []
        flat_tree(tinfo["tree_structure"], rows)
        m["trees"].append(rows)
    used = sorted({n[0] for t_ in m["trees"] for n in t_ if n[0] >= 0})
    blob = json.dumps(m).encode()
    (D.OUT / f"export_{pos}_{name}.json").write_bytes(blob)
    rows = [[None if np.isnan(v) else float(v) for v in r] for r in M.X[te]]
    rows600 = (rows * (600 // len(rows) + 1))[:600]
    m2 = json.loads(blob)
    t = time.time()
    got = [score_trees(m2, x) for x in rows600]
    py_s = time.time() - t
    ref = np.maximum(b.predict(M.X[te]), 0.0)
    diff = float(np.abs(np.array(got[:len(rows)]) - ref).max())
    print(json.dumps({"pos": pos, "variant": name, "grid": g, "trees": len(m["trees"]), "columns_used": len(used),
                      "export_kb": round(len(blob) / 1024, 1),
                      "export_gz_kb": round(len(gzip.compress(blob, 6)) / 1024, 1), "fit_seconds": round(fit_s, 1),
                      "rows_scored": 600, "pure_python_seconds": round(py_s, 2), "max_abs_diff_vs_lightgbm": diff}))


if __name__ == "__main__":
    if sys.argv[2] in ("M1",):
        trees(sys.argv[1], sys.argv[2])
    else:
        main(sys.argv[1], sys.argv[2])
