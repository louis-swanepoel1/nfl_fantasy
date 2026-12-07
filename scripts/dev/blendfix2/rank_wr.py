"""blendfix2 round, gap 3: a weekly-rank member at WR at a quarter weight, with a freshness rule (offline; numpy).

    .cache/venv/bin/python scripts/dev/blendfix2/rank_wr.py

R3m is the RB/TE rank member's definition (ranks/harness r3_basis: log weekly rank, hinges, not-on-the-page;
LAD-ridge at lambda 3), refitted each week on earlier rows with a weekly scrape (audit/fix_rank.r3m). The ranks are
the history's point-in-time reading (ranks/feats: the latest weekly scrape dated strictly before the game's date,
each counting from its first sighting; blend_model.add_ranks / rank_at read the same live). A row's scrape age is
the game's date minus that scrape's date (age.npy, from ecr_hist).

Registered before scoring (reports/blendfix2_round.md):
  r_all   3/8 L2 + 3/8 M1 + 1/4 R3m + the walk-forward shift, every row with a scrape (the audit's form)
  r_age3  the same where the scrape is at most 3 days old (the same week's scrape: Saturday, Sunday and Monday games
          after a Friday scrape); older or none -> the rank-free number (L2 + M1) / 2 + shift. PRIMARY.
  r_age2  the same at most 2 days old
  r_age3t r_age3 with R3m also fitted only on rows whose scrape was at most 3 days old
Against PR 64's ship (L2 with the QB inputs), both leaned (the served number). Targeted rows: rows served the rank
member; targeted starters: those among each week's top 24.
"""
from __future__ import annotations

import sys

import numpy as np

import common2 as C


def r3m(I, R, cols, train_ok=None, lam=3.0):
    import data as D
    import engines as E
    from harness import r3_basis
    M = I.M
    X = r3_basis(R, cols, I.pos)
    has = ~np.isnan(X[:, 0])
    ok = has if train_ok is None else has & train_ok
    out = np.full(M.n, np.nan)
    for s in C.T:
        for w in sorted(set(M.week[M.graded & (M.season == s)].tolist())):
            te = (M.season == s) & (M.week == w) & has
            if not te.any():
                continue
            tr = M.before(s, w) & ok
            wt = E.norm_w(D.ramp_weights(M.season[tr], M.week[tr], s))
            Pp = E.Prep(X[tr], wt)
            m = E.lad(Pp.Z, M.y[tr], wt, [lam], E.ridge(Pp.Z, M.y[tr], wt, [4.0 * lam]))[0]
            out[te] = np.maximum(E.lin(m, Pp.apply(X[te])), 0.0)
    return out


def ages(I):
    import datetime as dt
    import feats as Fe
    f = C.OUT / "age_WR_all.npy"
    if f.exists():
        return np.load(f)
    M = I.M
    src, gd = Fe.source(), Fe.gamedays()
    cache, out = {}, np.full(M.n, np.nan)
    for i in range(M.n):
        g = gd.get(str(M.game[i]))
        if g is None:
            continue
        if g not in cache:
            d = src.scrape("wk", I.pos, g)
            cache[g] = None if d is None else (dt.date.fromisoformat(g) - dt.date.fromisoformat(d)).days
        if cache[g] is not None:
            out[i] = cache[g]
    np.save(f, out)
    return out


def main():
    import champcheck as CC
    import rows as RW
    pos = "WR"
    I, M, S = C.load(pos)
    R, cols = RW.wr_ranks(I)
    age = ages(I)
    f = C.OUT / "rank_WR.npz"
    if f.exists():
        z = np.load(f)
        rm, rm_t = z["rm"], z["rm_t"]
    else:
        rm = r3m(I, R, cols)
        rm_t = r3m(I, R, cols, train_ok=age <= 3)
        np.savez_compressed(f, rm=rm, rm_t=rm_t)
    e2 = 0.5 * (S["L2"] + S["M1"])
    k = C.base_mask(M, S, ("ship", "champ", "L2", "M1"))
    out = {}

    def cand(member, use):
        r = np.where(use & ~np.isnan(member), member, np.nan)
        num = np.where(np.isnan(r), e2, 0.75 * e2 + 0.25 * r)
        return C.lean_series(pos, CC.shift(M, num), S["champ"], S["implied"]), ~np.isnan(r)

    forms = {"r_all": (rm, np.ones(M.n, bool)), "r_age3": (rm, age <= 3), "r_age2": (rm, age <= 2),
             "r_age3t": (rm_t, age <= 3)}
    print(f"### WR: rank member at 1/4 against PR 64's served number (leaned), rows {int(k.sum())}\n")
    print(C.HEADER)
    print(C.row("control (ship vs ship)", C.evaluate(M, pos, S["shipL"], S["shipL"], k, k)))
    for name, (mem, use) in forms.items():
        c, served = cand(mem, use)
        res = C.evaluate(M, pos, S["shipL"], c, k, served)
        out[name] = res
        print(C.row(f"{name} (served rows {int((k & served).sum())})", res))
        np.save(C.OUT / f"cand_WR_{name}.npy", c)
    # the leftover rank signal on starters, before and after
    lr = R[:, cols.index("ecr_wk_l")]
    st = C.top_n(M, S["shipL"], 24, k)
    for name in ("ship",) + tuple(forms):
        p = S["shipL"] if name == "ship" else np.load(C.OUT / f"cand_WR_{name}.npy")
        a = C.leftover_given(M, p, lr, k)
        b = C.leftover_given(M, p, lr, k & st)
        print(f"- leftover a log-rank, {name}: all rows {a[0]:+.2f} (z {a[1]:+.1f}), starters {b[0]:+.2f} (z {b[1]:+.1f})")
    return out


if __name__ == "__main__":
    main()
