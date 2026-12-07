"""blendrb round, addendum: the wired candidates (the derived columns in L2 AND L3), scored as eval2 scores L2 forms:
the change of each member (variant refit minus base refit, identical blocks) carried onto PR 66's shipped RB number
through the week's stack weights (L2 via L2/A4, L3 via L3), then leaned as served.
    eval_wired.py GAP VARIANT [...]"""
import sys

import numpy as np

import reg
import common2 as C
import eval2

W3 = C.ROOT / ".cache" / "blend" / "rb" / "rb_weights3.npz"


def l3_weights(I):
    import train_blend as TB
    if W3.exists():
        return np.load(W3)["wl3"]
    M = I.M
    ranked = I.ranked()
    sp = {n: I.split(n) for n in TB.SPLITS}
    wl3 = np.zeros(M.n)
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
                    wl3[i] = sum(x for n, x in zip(mem, a) if n == "L3")
    W3.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(W3, wl3=wl3)
    return wl3


def dl3(variant):
    b = np.load(C.OUT / "refitL3_RB_base.npz")["L3"]
    v = np.load(C.OUT / f"refitL3_RB_{variant}.npz")["L3"]
    return v - b


def wired_series(I, S, variant):
    wl2, _ = eval2.weights(I, "RB")
    wl3 = l3_weights(I)
    d2, _ = eval2.deltas("RB", variant)
    d = wl2 * np.nan_to_num(d2) + wl3 * np.nan_to_num(dl3(variant))
    return np.maximum(S["ship"] + d, 0.0)


if __name__ == "__main__":
    gap, names = sys.argv[1], sys.argv[2:]
    I, M, S = C.load("RB")
    k = C.base_mask(M, S)
    aff = C.affected(M, eval2.GAP_ROWS[gap])
    wl3 = l3_weights(I)
    print(f"\n### RB wired (L2 + L3): gap {gap}, rows {int(k.sum())}, affected {int((k & aff).sum())}; "
          f"mean L3 weight {wl3[k].mean():.3f}\n")
    print(C.HEADER)
    print(C.row("control", C.evaluate(M, "RB", S["shipL"], S["shipL"], k, aff)))
    for v in names:
        raw = wired_series(I, S, v)
        c = C.lean_series("RB", raw, S["champ"], S["implied"])
        print(C.row(f"{v} + L3", C.evaluate(M, "RB", S["shipL"], c, k, aff)))
        m = k & aff
        print(f"<!-- {v}: mean L3 move on affected rows {np.nanmean(dl3(v)[m]):+.3f}, served {np.nanmean((c - S['shipL'])[m]):+.3f}; "
              f"starters {np.nanmean((c - S['shipL'])[m & C.top_n(M, S['shipL'], 12, k)]):+.3f} -->")
        np.save(C.OUT / f"cand_RB_{v}_wired.npy", c)
