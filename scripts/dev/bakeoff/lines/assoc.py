"""Q3: raw association of each number with the implied total (least-squares slope of the number on implied, and on
implied given the champion's usage core om_xpts_cq), against the PD slope (pd.py). If the raw slope is similar while
the PD slope is small, the blend reaches line information through columns correlated with the lines (team scoring
history, usage), which a single game's lines then cannot move."""
from __future__ import annotations

import sys

import numpy as np

import common as C
from bands import TOP


def main(pos):
    I, M, S = C.load(pos)
    k = C.base_mask(M, S, ["champ", "ship", "E6+s"])
    st = C.top_n(M, S["champ"], TOP[pos], k)
    imp = C.col(M, "t_g_implied")
    xp = C.col(M, "om_xpts_cq")
    tp = C.col(M, "t_pace_pts_both_g_s") if "t_pace_pts_both_g_s" in M.ci else None
    print(f"### {pos}: raw association with the implied total (points of number per point of implied)\n")
    print("| Rows | Series | raw slope | given om_xpts_cq | given om_xpts_cq and team scoring (season) | actual: same |")
    print("|---|---|---|---|---|---|")
    for lab, m in (("all", k), ("starters", st)):
        for n in ("champ", "ship", "L2", "M1"):
            def sl(y, extra):
                X = np.column_stack([np.ones(m.sum()), imp[m]] + [e[m] for e in extra])
                ok = ~np.isnan(X).any(1)
                return np.linalg.lstsq(X[ok], y[m][ok], rcond=None)[0][1]
            ex2 = [xp] + ([np.nan_to_num(tp, nan=np.nanmean(tp))] if tp is not None else [])
            print(f"| {lab} | {n} | {sl(S[n], []):+.3f} | {sl(S[n], [xp]):+.3f} | {sl(S[n], ex2):+.3f} | "
                  f"{sl(M.y, ex2):+.3f} |")
    print("\nCorrelation of t_g_implied with selected columns (all graded rows):\n")
    for c in ("om_xpts_cq", "om_xtgt_cq", "t_pace_pts_both_g_s", "t_pace_pts_both_g_l4", "t_vol_plays_g_s",
              "t_qbr_s", "t_qbr_l4", "o_qbr_s", "om_xpts_imp_cq", "snap_x_imp"):
        if c in M.ci:
            v = C.col(M, c)
            ok = k & ~np.isnan(v) & ~np.isnan(imp)
            print(f"- {c}: {np.corrcoef(v[ok], imp[ok])[0, 1]:+.2f}")


if __name__ == "__main__":
    main(sys.argv[1])
