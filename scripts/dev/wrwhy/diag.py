"""wrwhy: the owner's two reasons measured on every WR row, rolling origin 2021–26 (offline; numpy).

    .cache/venv/bin/python scripts/dev/wrwhy/diag.py

Numbers: main's served WR number (blendfix2's rebuilt walk-forward, served with the lean: .cache/blend/fix2/final_WR.npy),
own_model (the champion's walk-forward), actual points. Rows: graded 2021–26 rows with both numbers. Starters: each
week's top 24 by the served number. Disagreement rows: |served - champion| >= 1.5. Regressions are OLS with SEs
clustered by team-game (blendfix2 common2.ols_cl). Diagnostics only: nothing here is a candidate's score.
"""
from __future__ import annotations

import numpy as np

import common as W  # noqa: F401
import common2 as C


def load():
    I, M, S = C.load("WR")
    served = np.load(C.OUT / "final_WR.npy")
    k = C.base_mask(M, S) & ~np.isnan(served)
    return M, S, served, k


def fit(M, y, cols, mask):
    X = np.column_stack([np.ones(mask.sum())] + [c[mask] for c in cols])
    b, s = C.ols_cl(X, y[mask], M.cluster[mask])
    return b, s


def nanfree(mask, *arrs):
    m = mask.copy()
    for a in arrs:
        m &= ~np.isnan(a)
    return m


def main():
    M, S, sv, k = load()
    ch = S["champ"]
    y = M.y
    st = C.top_n(M, sv, 24, k)
    col = lambda n: C.col(M, n)  # noqa: E731
    qg, xp, tsh, imp = col("qb_good"), col("om_xpts_cq"), col("om_tsh_c"), C.col(M, "implied") if "implied" in M.ci else S["implied"]
    imp = S["implied"]
    print(f"rows {int(k.sum())}, starters {int((k & st).sum())}\n")

    # ---------------------------------------------------------------- A. QB quality
    print("## A. QB quality\n")
    print("**How each number moves with the expected starter's quality** (OLS on qb_good with the usage core "
          "om_xpts_cq, conditional share om_tsh_c and the team implied total held; coefficient per +0.1 of qb_good, "
          "about 1.5 SD)\n")
    print("| Rows | n | actual | served | own_model | served leftover (actual - served) | own_model leftover |\n|---|---|---|---|---|---|---|")
    for name, m0 in (("all", k), ("starters", k & st)):
        m = nanfree(m0, qg, xp, tsh, imp, sv, ch)
        res = []
        for tgt in (y, sv, ch, y - sv, y - ch):
            b, s = fit(M, tgt, [qg, xp, tsh, imp], m)
            res.append(f"{0.1 * b[1]:+.2f} (z {b[1] / s[1]:+.1f})")
        print(f"| {name} | {int(m.sum())} | " + " | ".join(res) + " |")
    t1, t2 = np.nanpercentile(qg[k], [100 / 3, 200 / 3])
    print(f"\n**By QB tercile** (qb_good cut at {t1:+.3f} / {t2:+.3f}); bias = number - actual; gain = served vs "
          "own_model, % of MAE (+ = served better)\n")
    print("| Tercile | rows | served bias | own bias | served vs own | starters | served bias | own bias | served vs own |\n|---|---|---|---|---|---|---|---|---|")
    for lab, tm in (("low", qg < t1), ("mid", (qg >= t1) & (qg < t2)), ("high", qg >= t2)):
        a = k & tm
        b = a & st
        f = lambda m: (np.mean(sv[m] - y[m]), np.mean(ch[m] - y[m]), C.fmt(C.cmp(M, ch, sv, m)))  # noqa: E731
        ra, rb = f(a), f(b)
        print(f"| {lab} | {int(a.sum())} | {ra[0]:+.2f} | {ra[1]:+.2f} | {ra[2]} | {int(b.sum())} | {rb[0]:+.2f} | "
              f"{rb[1]:+.2f} | {rb[2]} |")
    print("\n**Median calibration** (share of actual points above the number; 50% is calibrated), starters:\n")
    print("| Group | n | above served | above own_model |\n|---|---|---|---|")
    for lab, tm in (("QB low", qg < t1), ("QB mid", (qg >= t1) & (qg < t2)), ("QB high", qg >= t2)):
        b = k & st & tm
        print(f"| {lab} | {int(b.sum())} | {100 * np.mean(y[b] > sv[b]):.1f}% | {100 * np.mean(y[b] > ch[b]):.1f}% |")
    cp = col("p_fantasy_points_ppr_c") - col("om_ppg")
    for lab, tm in (("career PPR a game above this season's by 2+", cp >= 2), ("within 2", np.abs(cp) < 2),
                    ("career below this season's by 2+", cp <= -2)):
        b = k & st & tm
        print(f"| {lab} | {int(b.sum())} | {100 * np.mean(y[b] > sv[b]):.1f}% | {100 * np.mean(y[b] > ch[b]):.1f}% |")
    lo = C.leftover_given(M, sv, qg, k)
    ls = C.leftover_given(M, sv, qg, k & st)
    lc = C.leftover_given(M, ch, qg, k & st)
    print(f"\nLeftover of qb_good given the number (per +0.1): served all {0.1 * lo[0]:+.2f} (z {lo[1]:+.1f}), "
          f"starters {0.1 * ls[0]:+.2f} (z {ls[1]:+.1f}); own_model starters {0.1 * lc[0]:+.2f} (z {lc[1]:+.1f})")

    # ---------------------------------------------------------------- B. talent beyond the recent share
    print("\n## B. Player quality beyond the recent share\n")
    d = ch - sv
    D = k & (np.abs(d) >= 1.5)
    right = np.abs(y - ch) < np.abs(y - sv)
    print(f"Disagreement rows (|served - own| >= 1.5): {int(D.sum())} ({100 * D.sum() / k.sum():.1f}% of rows), "
          f"starters {int((D & st).sum())}. own_model closer on {100 * right[D].mean():.1f}%; served vs own on them "
          f"{C.fmt(C.cmp(M, ch, sv, D))}; own above served on {100 * (d[D] > 0).mean():.0f}%.\n")
    for lab, mm in (("own above served", D & (d > 0)), ("own below served", D & (d < 0))):
        print(f"- {lab}: {int(mm.sum())} rows; mean actual - served {np.mean(y[mm] - sv[mm]):+.2f}, actual - own "
              f"{np.mean(y[mm] - ch[mm]):+.2f}; own closer {100 * right[mm].mean():.0f}%; served vs own "
              f"{C.fmt(C.cmp(M, ch, sv, mm))}")
    lp = np.log(np.maximum(col("p_draft_pick"), 1)) if "p_draft_pick" in M.ci else col("om_pick")
    inputs = {
        "prior-season PPR a game (p_fantasy_points_ppr_ps)": col("p_fantasy_points_ppr_ps"),
        "career PPR a game (p_fantasy_points_ppr_c)": col("p_fantasy_points_ppr_c"),
        "last season's points a game (om_ppg_prev)": col("om_ppg_prev"),
        "career rec. points over expected (p_ep_rec_eff_c)": col("p_ep_rec_eff_c"),
        "prior-season rec. points over expected (p_ep_rec_eff_ps)": col("p_ep_rec_eff_ps"),
        "career catch rate (p_catch_rate_c)": col("p_catch_rate_c"),
        "draft capital, log pick (om_pick)": col("om_pick"),
        "career target share (p_ep_tgt_share_c)": col("p_ep_tgt_share_c"),
        "prior-season target share (p_ep_tgt_share_ps)": col("p_ep_tgt_share_ps"),
        "career - healthy last-4 share": col("p_ep_tgt_share_c") - col("p_ep_tgt_share_h4"),
        "season - healthy last-4 share": col("p_ep_tgt_share_s") - col("p_ep_tgt_share_h4"),
        "rookie (om_rookie)": col("om_rookie"),
        "age (p_age)": col("p_age"),
        "expected QB quality (qb_good)": qg,
    }
    print("\n**Which inputs tell who was right.** Leftover = coefficient of the input (per SD over all rows) in "
          "actual ~ served + input; a positive leftover means the served number under-uses it. On disagreement rows "
          "the regression is actual ~ served + own_model + input. 'sides' = on disagreement rows, share where the "
          "input's direction (above/below its mean) agrees with own_model's side of the served number, and own_model's "
          "hit rate on those rows.\n")
    print("| Input | n all | leftover, all | starters | n disagree | leftover given both, disagree | own closer when input agrees with own / disagrees |\n|---|---|---|---|---|---|---|")
    for name, x in inputs.items():
        sd = np.nanstd(x[k])
        if not sd:
            continue
        xs = (x - np.nanmean(x[k])) / sd
        m1 = nanfree(k, xs)
        b, s = fit(M, y, [sv, xs], m1)
        m2 = nanfree(k & st, xs)
        b2, s2 = fit(M, y, [sv, xs], m2)
        m3 = nanfree(D, xs)
        b3, s3 = fit(M, y, [sv, ch, xs], m3)
        agree = m3 & (np.sign(xs) == np.sign(d))
        dis = m3 & (np.sign(xs) != np.sign(d))
        print(f"| {name} | {int(m1.sum())} | {b[2]:+.2f} (z {b[2] / s[2]:+.1f}) | {b2[2]:+.2f} (z {b2[2] / s2[2]:+.1f}) | "
              f"{int(m3.sum())} | {b3[3]:+.2f} (z {b3[3] / s3[3]:+.1f}) | {100 * right[agree].mean():.0f}% (n {int(agree.sum())}) / "
              f"{100 * right[dis].mean():.0f}% (n {int(dis.sum())}) |")
    # optimal mix on disagreement rows: actual ~ served + own
    m = nanfree(D, sv, ch)
    b, s = fit(M, y, [sv, ch], m)
    print(f"\nOn disagreement rows, actual ~ served + own_model: served {b[1]:+.2f} (z {b[1] / s[1]:+.1f}), own_model "
          f"{b[2]:+.2f} (z {b[2] / s[2]:+.1f}), intercept {b[0]:+.2f}.")
    m = nanfree(k, sv, ch)
    b, s = fit(M, y, [sv, ch], m)
    print(f"All rows: served {b[1]:+.2f} (z {b[1] / s[1]:+.1f}), own_model {b[2]:+.2f} (z {b[2] / s[2]:+.1f}).")
    for s_ in C.T:
        mm = D & (M.season == s_)
        print(f"- {s_}: disagreement rows {int(mm.sum())}, own closer {100 * right[mm].mean():.0f}%, served vs own "
              f"{C.fmt(C.cmp(M, ch, sv, mm))}")


if __name__ == "__main__":
    main()
