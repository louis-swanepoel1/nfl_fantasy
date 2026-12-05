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


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
