"""Fix test: a rank-only member at WR, as RB and TE have (offline; numpy).

    .cache/venv/bin/python scripts/dev/bakeoff/audit/fix_rank.py [WR] [--age 3]

R3m (ranks/harness.rank_member's definition, refitted weekly on rows before each week): points on the weekly
expert rank alone (log rank, hinges at ranks 2/4/8/16/32, not-ranked flag), LAD-ridge at lambda 3.
Registered recipes before scoring: WR (L2 + M1 + R3m) / 3 (as RB/TE), and (registered after the first result,
before scoring them) R3m at weight 1/4 and the 1/3 recipe on scrapes at least 3 days old (--age 3); each then takes the walk-forward median shift (champcheck.shift), against the ship (E4+s = (L2 + M1) / 2 + its shift). A row with no weekly scrape takes the mean of L2 and M1 in
R3m's place (the harness's neutral fill). Targeted rows: each week's top 24 (starters).
Writes .cache/blend/audit/fix_rank_<pos>.npz and prints the adoption table.
"""
from __future__ import annotations

import sys

import numpy as np

import acommon as A
import aadopt as AD


def r3m(I, R, cols, lam=3.0):
    import data as D
    import engines as E
    sys.path.insert(0, str(A.LC.BAKE / "ranks"))
    from harness import r3_basis
    M = I.M
    X = r3_basis(R, cols, I.pos)
    has = ~np.isnan(X[:, 0])
    out = np.full(M.n, np.nan)
    for s in A.T:
        for w in sorted(set(M.week[M.graded & (M.season == s)].tolist())):
            te = (M.season == s) & (M.week == w) & has
            if not te.any():
                continue
            tr = M.before(s, w) & has
            wt = E.norm_w(D.ramp_weights(M.season[tr], M.week[tr], s))
            Pp = E.Prep(X[tr], wt)
            m = E.lad(Pp.Z, M.y[tr], wt, [lam], E.ridge(Pp.Z, M.y[tr], wt, [4.0 * lam]))[0]
            out[te] = np.maximum(E.lin(m, Pp.apply(X[te])), 0.0)
    return out


def main(pos="WR", age=1):
    import champcheck as CC
    import rows as RW
    I, M, S = A.load(pos)
    if age == 1:
        R, cols = RW.wr_ranks(I)
    else:
        import feats as Fe
        import data as D
        keep = Fe.OUT, D.OUT
        f = A.OUT / "ranks" / f"rk_{pos}_age{age}.npz"
        if f.exists():
            z = np.load(f)
            R, cols = z["R"], [str(c) for c in z["cols"]]
        else:
            Fe.OUT, D.OUT = A.OUT / "ranks", I.root
            try:
                R, cols = Fe.build(pos, min_age=age)
            finally:
                Fe.OUT, D.OUT = keep
    rm = r3m(I, R, cols)
    k = A.base_mask(M, S, ["ship", "L2", "M1"])
    fill = 0.5 * (S["L2"] + S["M1"])
    r = np.where(np.isnan(rm), fill, rm)
    e3 = (S["L2"] + S["M1"] + r) / 3.0
    cand = CC.shift(M, e3)
    tag = "" if age == 1 else f"_age{age}"
    np.savez_compressed(A.OUT / f"fix_rank_{pos}{tag}.npz", r3m=rm, cand=cand)
    st = A.top_n(M, S["ship"], A.TOP[pos], k)
    print(f"### {pos}: rank-only member (R3m{', scrape at least %d days old' % age if age > 1 else ''})\n")
    print(AD.header(pos))
    print(AD.row("control (ship vs ship)", AD.evaluate(M, pos, S["ship"], S["ship"], k, st), pos))
    print(AD.row("(L2 + M1 + R3m) / 3 + s", AD.evaluate(M, pos, S["ship"], cand, k, st), pos))
    c4 = CC.shift(M, 0.375 * (S["L2"] + S["M1"]) + 0.25 * r)
    print(AD.row("R3m at 1/4: 3/8 L2 + 3/8 M1 + 1/4 R3m + s", AD.evaluate(M, pos, S["ship"], c4, k, st), pos))
    print(AD.row("R3m alone (reference)", AD.evaluate(M, pos, S["ship"], np.where(np.isnan(rm), S["ship"], rm), k, st),
                 pos))
    print(f"\nvs champion: ship {A.fmt_c(A.cmp(M, S['champ'], S['ship'], k))}, candidate "
          f"{A.fmt_c(A.cmp(M, S['champ'], cand, k))}; rows with a weekly scrape {int((k & ~np.isnan(rm)).sum())} of "
          f"{int(k.sum())}")
    left = A.leftover_given(M, cand, np.where(np.isnan(R[:, cols.index('ecr_wk_l')]), np.nan,
                                              R[:, cols.index('ecr_wk_l')]), st)
    print(f"leftover rank signal on starters after the fix: {left[0]:+.2f} (z {left[1]:+.1f})")


if __name__ == "__main__":
    a = sys.argv[1:]
    age = int(a[a.index("--age") + 1]) if "--age" in a else 1
    pos = next((x for x in a if x in ("WR", "RB", "TE")), "WR")
    main(pos, age)
