"""Leak sanity for a linear variant (offline): its largest standardised coefficients at the last season's start, by
column and summed by store group, and each top column's own rank correlation with the points scored.

    .cache/venv/bin/python scripts/dev/bakeoff/trace.py WR L2 [season]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import data as D  # noqa: E402
import engines as E  # noqa: E402
import run as R  # noqa: E402
import variants as VS  # noqa: E402


def main(pos, name, s=2026):
    M = VS.mat(pos)
    V = VS.VARIANTS[name]
    lam = json.loads(R.choose(name, pos, s, M))["lam"]
    tr = M.before(s, 2)
    P, Z, _, y, w = V.prep(M, tr, tr, s)
    b, beta = E.lad(Z, y, w, [lam], E.ridge(Z, y, w, [4.0 * lam]))[0]
    cols = np.array(M.cols)[P.keep] if V.cols is None else np.array(M.cols)[V.cols(M)][P.keep]
    grp = M.groups[P.keep] if V.cols is None else M.groups[V.cols(M)][P.keep]
    order = np.argsort(-np.abs(beta))
    print(f"{pos} {name} lam {lam}: {len(beta)} columns, intercept {b:.2f}, sum |beta| {np.abs(beta).sum():.2f}")
    print("| Column | Group | Points per sd | Rank corr with points (training rows) |\n|---|---|---|---|")
    ry = np.argsort(np.argsort(y))
    for i in order[:25]:
        rc = np.corrcoef(np.argsort(np.argsort(Z[:, i])), ry)[0, 1]
        print(f"| {cols[i]} | {grp[i]} | {beta[i]:+.3f} | {rc:+.2f} |")
    print("\n| Group | Columns | Sum of abs coefficients | Share |\n|---|---|---|---|")
    tot = np.abs(beta).sum()
    for g in sorted(set(grp), key=lambda g: -np.abs(beta[grp == g]).sum()):
        k = grp == g
        print(f"| {g} | {int(k.sum())} | {np.abs(beta[k]).sum():.2f} | {100 * np.abs(beta[k]).sum() / tot:.0f}% |")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 2026)
