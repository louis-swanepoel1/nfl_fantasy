"""blendrb round: RB with its derived inputs against PR 66's RB blend, on the rebuilt walk-forward history (offline;
numpy). New: rebuild_rb.py's file (.cache/blend/rb/wf3) on the matrix with RB's derived inputs (.cache/blend/rb/mat3),
served as the live build serves it (the line lean). Base: PR 66's served RB number (the store's history, line lean).
Identical rows, paired, SE by team-game. Writes .cache/blend/rb/final_RB.npy."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "blendfix2"))

import numpy as np  # noqa: E402

import common2 as C  # noqa: E402
from final_eval import served  # noqa: E402

RB = C.ROOT / ".cache" / "blend" / "rb"


def main():
    import train_blend as TB
    pos = "RB"
    I0, M0, S0 = C.load(pos)
    I = TB.Inputs(pos, root=RB / "mat3", wf_dir=RB / "wf3")
    M = I.M
    assert np.array_equal(M.pid, M0.pid) and np.array_equal(M.week, M0.week) and np.array_equal(M.season, M0.season)
    S = TB.stored_numbers(I)
    raw = np.asarray(S["ship"], float)
    new = served(pos, raw, S0["champ"], M, I)
    np.save(RB / "final_RB.npy", new)
    k = C.base_mask(M0, S0) & ~np.isnan(new)
    print(f"### RB: derived inputs vs PR 66's RB blend (rebuilt walk-forward, served), rows {int(k.sum())}\n")
    print(C.HEADER)
    print(C.row("control (PR 66 vs PR 66)", C.evaluate(M0, pos, S0["shipL"], S0["shipL"], k, k)))
    for g in ("any_gap", "listed_q", "qb_change", "wind"):
        print(C.row(f"adopted vs PR 66, {g} rows", C.evaluate(M0, pos, S0["shipL"], new, k, C.affected(M0, g))))
    print(C.row("unleaned new vs unleaned PR 66", C.evaluate(M0, pos, S0["ship"], raw, k, C.affected(M0, "any_gap"))))
    print(C.row("adopted vs the champion", C.evaluate(M0, pos, S0["champ"], new, k, C.affected(M0, "any_gap"))))
    print(C.row("PR 66 vs the champion", C.evaluate(M0, pos, S0["champ"], S0["shipL"], k, C.affected(M0, "any_gap"))))
    d = new - S0["shipL"]
    print(f"\nServed move: mean {np.nanmean(d[k]):+.4f}, SD {np.nanstd(d[k]):.4f}, largest {np.nanmax(np.abs(d[k])):.3f}; "
          f"rows moved > 0.1: {int((np.abs(d[k]) > 0.1).sum())}")
    for n in ("L2", "L3", "A4", "H1"):
        a, b = S[n], I0.wf(n)
        m = k & ~np.isnan(a) & ~np.isnan(b)
        print(f"- {n}: mean |change| {np.mean(np.abs(a[m] - b[m])):.4f}, largest {np.max(np.abs(a[m] - b[m])):.3f}")
    for n in ("M1", "H5", "R3m", "champ"):
        a, b = S[n] if n in S else I.wf(n), I0.wf(n)
        m = ~np.isnan(a) & ~np.isnan(b)
        print(f"- {n}: largest change {np.max(np.abs(a[m] - b[m])) if m.any() else 0:.3g} (kept)")
    for gname in ("listed_q", "qb_change", "wind", "home"):
        a = C.affected(M0, gname).astype(float)
        st2 = C.top_n(M0, new, C.STARTERS[pos], k)
        l0 = C.leftover_given(M0, S0["shipL"], a, k & st2)
        l1 = C.leftover_given(M0, new, a, k & st2)
        print(f"- leftover on starters, {gname}: PR 66 {l0[0]:+.2f} (z {l0[1]:+.1f}) -> adopted {l1[0]:+.2f} (z {l1[1]:+.1f})")


if __name__ == "__main__":
    main()
