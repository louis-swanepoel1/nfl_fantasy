"""blendfix2 round: adoption tables for the refit candidates (offline; numpy). reports/blendfix2_round.md.

    .cache/venv/bin/python scripts/dev/blendfix2/eval2.py POS GAP VARIANT [VARIANT ...]
    .cache/venv/bin/python scripts/dev/blendfix2/eval2.py POS remeasure        # gaps on PR 64's served number

A candidate's change to the members on the 4-week block refits (variant - base, refit2.py, identical rows and
fits) is carried onto PR 64's shipped number through the recipe's own member weights, then both are leaned as served
(blend_model.lean on the row's implied total):
  WR  (L2 + M1) / 2;  TE  (champ + L2 + M1 + R3m) / 4 on rows with a weekly scrape, else (champ + L2 + M1) / 3;
  RB  the context stack's weights of the week (train_blend.recipes): A4 is L2 plus the per-player credibility
      state, so a change to L2 moves A4 by the same amount; M1 by its own weight.
M1 changes are averaged over the three seeds (each seed paired with the base at that seed); per-seed rows follow.
Affected rows: the gap's rows (common2.affected); affected starters: those among each week's top N (24 WR, 12 RB/TE)
by the base or the candidate.
"""
from __future__ import annotations

import json
import sys

import numpy as np

import common2 as C
from refit2 import SEEDS, VARIANTS

GAP_ROWS = {"q": "listed_q", "c": "qb_change", "w": "wind", "qbm1": "all", "u": "any_gap"}


def rb_weights(I):
    """Per-row weights of L2 (through A4, or L2 itself) and M1 in RB's this-week stack, by the week's recipe."""
    import train_blend as TB
    f = C.OUT / "rb_weights.npz"
    if f.exists():
        z = np.load(f)
        return z["wl2"], z["wm1"]
    M = I.M
    ranked = I.ranked()
    sp = {n: I.split(n) for n in TB.SPLITS}
    wl2, wm1 = np.zeros(M.n), np.zeros(M.n)
    for s in C.T:
        for w in sorted(set(M.week[M.graded & (M.season == s)].tolist())):
            rec = TB.recipes(I, s, w)["this_week"]
            rows = np.where((M.season == s) & (M.week == w))[0]
            for side, spec in (("ranked", rec["ranked"]), ("unranked", rec["unranked"])):
                mem = spec["members"]
                rr = rows[ranked[rows]] if side == "ranked" else rows[~ranked[rows]]
                for i in rr:
                    a = np.zeros(len(mem))
                    for rule, (wt, wf) in zip(spec["splits"], spec["weights"]):
                        a += np.array(wt if sp[rule][i] else wf)
                    a /= len(spec["splits"])
                    wl2[i] = sum(x for n, x in zip(mem, a) if n in ("L2", "A4"))
                    wm1[i] = sum(x for n, x in zip(mem, a) if n == "M1")
    np.savez_compressed(f, wl2=wl2, wm1=wm1)
    return wl2, wm1


def weights(I, pos):
    M = I.M
    if pos == "WR":
        return np.full(M.n, 0.5), np.full(M.n, 0.5)
    if pos == "TE":
        w = np.where(I.ranked(), 0.25, 1.0 / 3.0)
        return w, w
    return rb_weights(I)


def deltas(pos, variant):
    b = np.load(C.OUT / f"refit_{pos}_base.npz")
    v = np.load(C.OUT / f"refit_{pos}_{variant}.npz")
    dl2 = v["L2"] - b["L2"] if "L2" in v.files else 0.0
    dm1 = {sd: (v[f"M1_s{sd}"] - b[f"M1_s{sd}"]) if f"M1_s{sd}" in v.files else 0.0 for sd in SEEDS}
    return dl2, dm1


def cand_series(I, S, pos, dl2, dm1):
    wl2, wm1 = weights(I, pos)
    d = wl2 * np.nan_to_num(dl2) + wm1 * np.nan_to_num(dm1)
    return C.lean_series(pos, np.maximum(S["ship"] + d, 0.0), S["champ"], S["implied"])


def table(pos, gap, variants):
    I, M, S = C.load(pos)
    k = C.base_mask(M, S)
    aff = C.affected(M, GAP_ROWS[gap])
    print(f"\n### {pos}: gap {gap} ({GAP_ROWS[gap]}), rows {int(k.sum())}, affected {int((k & aff).sum())}\n")
    print(C.HEADER)
    print(C.row("control (served vs served)", C.evaluate(M, pos, S["shipL"], S["shipL"], k, aff)))
    out = {}
    for var in variants:
        dl2, dm1 = deltas(pos, var)
        has_m1 = any(not np.isscalar(x) for x in dm1.values())
        mean_m1 = np.mean([np.nan_to_num(x) * np.ones(M.n) for x in dm1.values()], 0) if has_m1 else 0.0
        c = cand_series(I, S, pos, dl2, mean_m1)
        res = C.evaluate(M, pos, S["shipL"], c, k, aff)
        out[var] = res
        v = VARIANTS[var]
        desc = f"{var}: L2 {v.get('l2', [])}{' free' if v.get('free') else ''}, M1 {v.get('m1', []) or ('all columns' if v.get('m1all') else '-')}"
        print(C.row(desc + (" (3-seed mean)" if has_m1 else ""), res))
        np.save(C.OUT / f"cand_{pos}_{var}.npy", c)
        if has_m1:
            for sd in SEEDS:
                cs = cand_series(I, S, pos, dl2, dm1[sd])
                print(C.row(f"  {var}, seed {sd} only", C.evaluate(M, pos, S["shipL"], cs, k, aff)))
        if not np.isscalar(dl2):
            m = k & aff
            print(f"<!-- {var}: mean move on affected rows: L2 {np.nanmean(dl2[m]):+.3f}, recipe "
                  f"{np.nanmean((c - S['shipL'])[m]):+.3f}; starters "
                  f"{np.nanmean((c - S['shipL'])[m & C.top_n(M, S['shipL'], C.STARTERS[pos], k)]):+.3f} -->")
    return out


def remeasure(pos):
    """Each gap on PR 64's served number: served vs champion on the affected rows and starters, and the leftover
    (slope of actual on the flag given the number)."""
    I, M, S = C.load(pos)
    k = C.base_mask(M, S)
    st = C.top_n(M, S["shipL"], C.STARTERS[pos], k)
    print(f"\n### {pos}: the gaps on PR 64's served number (leaned)\n")
    print("| Gap | Affected rows (starters) | Served vs champion, rows | starters | Leftover given the number, rows | "
          "starters | Bias served / champion, starters |\n|---|---|---|---|---|---|---|")
    for g in ("listed_q", "qb_change", "wind", "home", "away"):
        a = C.affected(M, g)
        e = a.astype(float)
        r1 = C.cmp(M, S["champ"], S["shipL"], k & a)
        r2 = C.cmp(M, S["champ"], S["shipL"], k & a & st)
        l1 = C.leftover_given(M, S["shipL"], e, k)
        l2 = C.leftover_given(M, S["shipL"], e, k & st)
        m = k & a & st
        bs = float(np.mean(S["shipL"][m] - M.y[m]))
        bc = float(np.mean(S["champ"][m] - M.y[m]))
        print(f"| {g} | {int((k & a).sum())} ({int(m.sum())}) | {C.fmt(r1)} | {C.fmt(r2)} | {l1[0]:+.2f} (z {l1[1]:+.1f}) | "
              f"{l2[0]:+.2f} (z {l2[1]:+.1f}) | {bs:+.2f} / {bc:+.2f} |")
    if pos == "WR":
        import qbctx  # noqa: F401
        g = C.col(M, "qb_good")
        t1 = np.nanpercentile(g[k], 100 / 3)
        stc = C.top_n(M, S["champ"], 24, k)
        m = k & stc & (g < t1)
        print(f"\nWR low-QB-tercile starters (top 24 by the champion, qb_good < {t1:+.3f}, n {int(m.sum())}): served vs "
              f"champion {C.fmt(C.cmp(M, S['champ'], S['shipL'], m))}")


if __name__ == "__main__":
    pos, gap = sys.argv[1], sys.argv[2]
    if gap == "remeasure":
        remeasure(pos)
    else:
        table(pos, gap, sys.argv[3:])
