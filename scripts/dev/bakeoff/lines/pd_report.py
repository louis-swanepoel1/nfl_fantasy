"""Q2 summary of pd.py's output: mean number at each implied level, slope per point of implied, against the stored
series (block-refit check), and the empirical residual slope (least squares, actual - number on implied, given the
number), all rows and starters."""
from __future__ import annotations

import sys

import numpy as np

import common as C
from bands import TOP
from pd import LEVELS
from resid import ols_cl


def main(pos, scenario="opp"):
    I, M, S = C.load(pos)
    z = dict(np.load(C.CACHE / f"pd_{pos}_{scenario}.npz"))
    for lv in ["base"] + [f"{l:g}" for l in LEVELS]:
        z[f"E4_{lv}"] = (z[f"L2_{lv}"] + z[f"M1_{lv}"]) / 2
        z[f"E6_{lv}"] = (z[f"L2_{lv}"] + z[f"M1_{lv}"] + z[f"champ_{lv}"]) / 3
    k = C.base_mask(M, S, ["champ", "ship", "E6+s"]) & ~np.isnan(z["L2_base"])
    st = C.top_n(M, S["champ"], TOP[pos], k)
    print(f"### {pos}: partial dependence on the team implied total (scenario '{scenario}')\n")
    print("Block refits against the stored walk-forward series (graded rows):\n")
    print("| Member | stored series | MAE block refit | MAE stored | mean abs diff |")
    print("|---|---|---|---|---|")
    for m, s in (("L2", "L2"), ("M1", "M1"), ("champ", "champ"), ("E4", "E4")):
        a, b = z[f"{m}_base"][k], S[s][k]
        print(f"| {m} | {s} | {np.mean(np.abs(a - M.y[k])):.4f} | {np.mean(np.abs(b - M.y[k])):.4f} | {np.mean(np.abs(a - b)):.4f} |")
    imp = C.col(M, "t_g_implied")
    for lab, m in (("all rows", k), (f"starters (top {TOP[pos]} a week by champion)", st)):
        print(f"\n#### {lab}, n {int(m.sum())}\n")
        print("| Model | " + " | ".join(f"implied {l:g}" for l in LEVELS) + " | slope / point (10 to 30) | slope 14 to 22 | slope 22 to 30 |")
        print("|---|" + "---|" * (len(LEVELS) + 3))
        for mod in ("L2", "M1", "E4", "champ", "E6"):
            v = [float(np.mean(z[f"{mod}_{l:g}"][m])) for l in LEVELS]
            print(f"| {mod} | " + " | ".join(f"{x:.2f}" for x in v) + f" | {(v[-1] - v[0]) / 20:+.3f} | "
                  f"{(v[3] - v[1]) / 8:+.3f} | {(v[5] - v[3]) / 8:+.3f} |")
        # relative slope: % of the row's own number per point
        print("\nSlope as a share of the row's base number (mean of (p30 - p10) / 20 / p22), %/point: " + ", ".join(
            f"{mod} {100 * np.mean(((z[f'{mod}_30'] - z[f'{mod}_10']) / 20 / np.maximum(z[f'{mod}_22'], 0.5))[m]):.2f}"
            for mod in ("L2", "M1", "E4", "champ", "E6")))
        print("\nEmpirical: least squares actual = a + b x number + c x implied (clustered by team-game); c is the line "
              "signal the number leaves; b x (number's own slope) + c is what the data says the slope should be:\n")
        print("| Number | b | c (z) |")
        print("|---|---|---|")
        for nm in ("champ", "ship", "E6+s", "L2", "M1"):
            X = np.column_stack([np.ones(m.sum()), S[nm][m], imp[m] - 22])
            b, se = ols_cl(X, M.y[m], M.cluster[m])
            print(f"| {nm} | {b[1]:.3f} | {b[2]:+.3f} ({b[2] / se[2]:+.1f}) |")


if __name__ == "__main__":
    main(sys.argv[1], *(sys.argv[2:3] or ["opp"]))
