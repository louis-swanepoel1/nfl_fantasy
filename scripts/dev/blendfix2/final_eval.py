"""blendfix2 round: everything adopted against PR 64's blend, on the rebuilt walk-forward history (offline; numpy).

    .cache/venv/bin/python scripts/dev/blendfix2/final_eval.py WR|TE

New: the walk-forward file rebuilt from scratch on the matrix with the derived inputs (rebuild_wf.py, every week's
export scored by blend_model, weekly L2 refits, M1 at its 4-week refit weeks: the shipped schedule), served as the
live build serves it (blend_model.lean_weight_for: the line lean, and TE's QB-change lean on this week's rows).
Base: PR 64's served number (the bt store's history, line lean). Identical rows, paired, SE by team-game.
"""
from __future__ import annotations

import sys

import numpy as np

import common2 as C

WF2 = C.OUT / "wf2"


def served(pos, p, champ, M, I):
    import blend_model as BM
    import train_blend as TB  # noqa: F401
    out = p.copy()
    rows = {c: C.col(M, c) for c in BM.QB_LEAN_COLS if c in M.ci}
    imp = M.L[:, list(M.legacy).index("implied")]
    for i in range(len(p)):
        if np.isnan(p[i]) or np.isnan(champ[i]):
            continue
        r = {c: (None if np.isnan(v[i]) else float(v[i])) for c, v in rows.items()}
        w = BM.lean_weight_for(None if np.isnan(imp[i]) else float(imp[i]), pos, r)
        out[i] = BM.lean(float(p[i]), None, float(champ[i]), None, w)[0]
    return out


def main(pos):
    import train_blend as TB
    I0, M0, S0 = C.load(pos)
    I = TB.Inputs(pos, root=C.OUT / f"mat2_{pos}", wf_dir=WF2)
    M = I.M
    assert np.array_equal(M.pid, M0.pid) and np.array_equal(M.week, M0.week) and np.array_equal(M.season, M0.season)
    S = TB.stored_numbers(I)
    new = served(pos, np.asarray(S["ship"], float), S0["champ"], M, I)
    raw = np.asarray(S["ship"], float)
    np.save(C.OUT / f"final_{pos}.npy", new)
    k = C.base_mask(M0, S0) & ~np.isnan(new)
    print(f"### {pos}: everything adopted vs PR 64's blend (rebuilt walk-forward, served), rows {int(k.sum())}\n")
    print(C.HEADER)
    print(C.row("control (PR 64 vs PR 64)", C.evaluate(M0, pos, S0["shipL"], S0["shipL"], k, k)))
    for g in ("any_gap", "listed_q", "qb_change", "wind"):
        print(C.row(f"adopted vs PR 64, {g} rows", C.evaluate(M0, pos, S0["shipL"], new, k, C.affected(M0, g))))
    print(C.row("unleaned new vs unleaned PR 64 (the members' change alone)",
                C.evaluate(M0, pos, S0["ship"], raw, k, C.affected(M0, "any_gap"))))
    print(C.row("adopted vs the champion", C.evaluate(M0, pos, S0["champ"], new, k, C.affected(M0, "any_gap"))))
    print(C.row("PR 64 vs the champion", C.evaluate(M0, pos, S0["champ"], S0["shipL"], k, C.affected(M0, "any_gap"))))
    g = C.col(M0, "qb_good")
    t1 = np.nanpercentile(g[k], 100 / 3)
    st = C.top_n(M0, S0["champ"], C.STARTERS[pos], k)
    m = k & st & (g < t1)
    print(f"\nLow-QB-tercile starters (n {int(m.sum())}): adopted vs PR 64 {C.fmt(C.cmp(M0, S0['shipL'], new, m))}; "
          f"adopted vs champion {C.fmt(C.cmp(M0, S0['champ'], new, m))}; PR 64 vs champion "
          f"{C.fmt(C.cmp(M0, S0['champ'], S0['shipL'], m))}")
    for gname in ("listed_q", "qb_change", "wind", "home"):
        a = C.affected(M0, gname).astype(float)
        st2 = C.top_n(M0, new, C.STARTERS[pos], k)
        l0 = C.leftover_given(M0, S0["shipL"], a, k & st2)
        l1 = C.leftover_given(M0, new, a, k & st2)
        print(f"- leftover on starters, {gname}: PR 64 {l0[0]:+.2f} (z {l0[1]:+.1f}) -> adopted {l1[0]:+.2f} (z {l1[1]:+.1f})")


if __name__ == "__main__":
    main(sys.argv[1])
