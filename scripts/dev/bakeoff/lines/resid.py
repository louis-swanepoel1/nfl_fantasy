"""Q2b: residual line signal (offline; numpy).

Graded on MAE, the target is the median, so the diagnostic is calibration of the median by line band: the share of
results above the number (50% = calibrated) and the median residual (actual - number). A median regression of the
residual on the implied total is degenerate here (1.7-2% of residuals are exactly 0 and sit at the median; the exact
LP solution, sklearn QuantileRegressor/highs, gives slope 0.000 for the champion, the ship and L2), so bands are
reported instead, plus least-squares slopes (the mean residual) with team-game clustered SE for reference.
"""
from __future__ import annotations

import sys

import numpy as np

import common as C
from bands import TOP, bands


def ols_cl(X, y, cl):
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    e = y - X @ b
    _, inv = np.unique(cl, return_inverse=True)
    G = inv.max() + 1
    sc = np.zeros((G, X.shape[1]))
    np.add.at(sc, inv, X * e[:, None])
    B = np.linalg.inv(X.T @ X)
    V = B @ (sc.T @ sc) @ B * G / (G - 1)
    return b, np.sqrt(np.diag(V))


def main(pos, names=("champ", "ship", "E6+s", "L2", "M1")):
    I, M, S = C.load(pos)
    names = [n for n in names if n in S]
    k = C.base_mask(M, S, ["champ"] + names)
    st = C.top_n(M, S["champ"], TOP[pos], k)
    imp, sp = C.col(M, "t_g_implied") - 22.0, C.col(M, "t_g_spread")
    B = bands(M)
    print(f"### {pos}: is there line signal left in the residual?\n")
    for lab, m in (("all rows", k), (f"starters (top {TOP[pos]} by champion)", st)):
        print(f"#### {lab}, n {int(m.sum())}\n")
        print("Least-squares slope of (actual - number) on implied total (centred) and spread, points per point (z):\n")
        print("| Series | implied | spread | implied alone |")
        print("|---|---|---|---|")
        for n in names:
            r = (M.y - S[n])[m]
            b2, s2 = ols_cl(np.column_stack([np.ones(m.sum()), imp[m], sp[m]]), r, M.cluster[m])
            b1, s1 = ols_cl(np.column_stack([np.ones(m.sum()), imp[m]]), r, M.cluster[m])
            print(f"| {n} | {b2[1]:+.3f} ({b2[1] / s2[1]:+.1f}) | {b2[2]:+.3f} ({b2[2] / s2[2]:+.1f}) | "
                  f"{b1[1]:+.3f} ({b1[1] / s1[1]:+.1f}) |")
        for g in ("Team implied total", "Spread (team's side; + = favourite)"):
            print(f"\n{g}: share of results above the number, % (median residual)\n")
            print("| Band | n | " + " | ".join(names) + " |")
            print("|---|---|" + "---|" * len(names))
            for bl, bm in B[g]:
                mm = m & bm
                if not mm.any():
                    continue
                cells = []
                for n in names:
                    r = (M.y - S[n])[mm]
                    cells.append(f"{100 * np.mean(r > 0):.1f} ({np.median(r):+.2f})")
                print(f"| {bl} | {int(mm.sum())}{' (small)' if mm.sum() < 150 else ''} | " + " | ".join(cells) + " |")
        print()


if __name__ == "__main__":
    main(sys.argv[1])
