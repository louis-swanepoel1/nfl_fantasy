#!/usr/bin/env python3
"""l2w.py MAT_DIR OUT.npz WF.json.gz: WR's median-regression member walked forward 2021-26 with starters' rows
weighted (reports/research_wr_fit_tests.md; registry research_wr_fit_tests.jsonl). Offline, numpy.
The walk is scripts/dev/wrfix/l2walk.py's (4-weekly refits, the control the same way); a starter is a row the Base
model's walk-forward number ranks in the top 24 WRs of his week."""
import sys

import numpy as np

import common as C  # noqa: F401  (sets the path)
import data as D  # noqa: E402
import l2walk as LW  # noqa: E402

for name, w in C.WEIGHTS.items():
    LW.VARIANTS["l2_" + name] = ({}, {}, lambda M, w=w: np.where(LW.top_by_base(M, C.TOP), w, 1.0))

if __name__ == "__main__":
    mat, dest, wf = sys.argv[1:4]
    M = D.Mat("WR", root=mat)
    top = LW.top_by_base(M, C.TOP)
    print("rows", M.n, "starters", int(top.sum()), "without a Base number", int(np.isnan(M.champ).sum()),
          "by season", {int(s): int(np.isnan(M.champ[M.season == s]).sum()) for s in np.unique(M.season)}, flush=True)
    res = {"key": np.array([f"{s}|{w}|{p}" for s, w, p in zip(M.season, M.week, M.pid)]), "top": top}
    for v in ["control"] + ["l2_" + n for n in C.WEIGHTS]:
        res[v] = LW.walk(M, LW.lams(wf), *LW.VARIANTS[v])
        print(v, "walked", flush=True)
        np.savez(dest, **res)
