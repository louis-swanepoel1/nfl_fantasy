"""Rank freshness gate on the served WR number (the Blend with the rank member, leaned to the Base). Offline; numpy.

    python3 scripts/dev/wrgate/score_blend.py --store DIR --walk WALK.npz --base BASE.npz [--rows ROWS.pkl]

Reads, never writes, a private copy of the training stores: DIR/mat/mat_WR.npz (the training job's matrix),
DIR/wf/WR.json.gz (the keyed walk-forward file with R3m and R3) and DIR/ranks/rk_WR.npz (the rank columns aligned
with that matrix). WALK.npz is scripts/dev/wrrank/measure.py walk's file: the rank member's walk-forward number on
every row with a weekly scrape, whatever its age (the walk-forward file keeps it on gate-open rows only). BASE.npz
is base.py's (both Base fits on every row). Writes blend_WR.json and blend_WR.md to $RANKGATE_OUT.

One freshness rule drives two things, so a gate of g days changes both:
  the member   a row with a scrape 1..g days old serves (1 - w) x (L2 + M1)/2 + w x R3m + that series' shift, with
               w and the shift refitted each week exactly as train_blend does (rank_weight, shift_const) on the
               rows open under g; every other row serves (L2 + M1)/2 + its shift;
  the Base     the number the served line leans to: own_model's model with the ranks on open rows, without elsewhere.
Today's number is g = 3 with both; the script checks it against the walk-forward file's own R3 series.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import numpy as np

import lib as L

OUT = Path(os.environ.get("RANKGATE_OUT") or L.SCRIPTS.parent / ".cache" / "rankgate")
POS = "WR"


def member_walk(I, TB, r3m, opened):
    """(mixed series, weight, shift) under one gate: measure.walk's loop with train_blend's own functions."""
    M = I.M
    e4 = I.wf("E4")
    mixed, wts, shift = np.full(M.n, np.nan), np.full(M.n, np.nan), np.zeros(M.n)
    keep = I.fresh, dict(I._wf)
    I.fresh = lambda: opened
    I._wf["R3m"] = r3m
    recs = []
    try:
        k = M.graded & np.isin(M.season, TB.TARGETS)
        for s, w in sorted(set(zip(M.season[k].tolist(), M.week[k].tolist()))):
            te = M.test(s, w)
            wt = TB.rank_weight(I, s, w)
            I._wf["_mix"] = mixed
            shift[te] = TB.shift_const(I, "_mix", s, w)[0]
            use = te & opened & ~np.isnan(r3m)
            mixed[te] = e4[te]
            mixed[use] = (1 - wt["w"]) * e4[use] + wt["w"] * r3m[use]
            wts[te] = wt["w"]
            recs.append((s, w, wt["w"]))
    finally:
        I.fresh = keep[0]
        I._wf.clear()
        I._wf.update(keep[1])
    return mixed, wts, shift, recs


def run(store, walk_file, base_file, rows_pkl):
    import measure as ME
    import train_blend as TB
    store = Path(store)
    TB.WORK, TB.RANKS = store, store / "_none"
    z = np.load(store / "ranks" / f"rk_{POS}.npz")
    F = ME.Frame(store / "mat", store / "wf", rows_pkl)
    I, M, k = F.I, F.M, F.k
    assert np.array_equal(z["pid"], M.pid) and np.array_equal(z["week"], M.week), "the rank file is not this matrix's"
    W = dict(np.load(walk_file))
    assert np.array_equal(W["pid"], M.pid), "the walk file is not this matrix's"
    r3m, age, has = W["r3m"], I.rank_age(), I.ranked()
    # the Base's two fits on the matrix rows
    B = dict(np.load(base_file))
    bk = {f"{s}|{w}|{p}": i for i, (s, w, p, q) in enumerate(zip(B["season"], B["week"], B["pid"], B["pos"])) if q == POS}
    ix = np.array([bk.get(q, -1) for q in F.keys])
    assert (ix >= 0).all(), f"{int((ix < 0).sum())} blend rows have no Base row"
    p0, p1, bage = B["p0"][ix], B["p1"][ix], B["age"][ix]
    bhas = ~np.isnan(p1)
    base3 = np.where(L.open_at(bage, bhas, L.TODAY), p1, p0)
    base_gap = float(np.nanmax(np.abs(base3 - F.champ)))
    age_k, has_k = age[k], has[k]
    agree = float(np.mean((np.nan_to_num(age_k, nan=-1) == np.nan_to_num(bage, nan=-1))[has_k & bhas]))
    y, se, wk, cl = F.y, F.season, F.week, F.clus

    def base_at(g):       # the stored Base moved by the two fits' difference, so the 3-day gate is the stored one
        return F.champ + (np.where(L.open_at(bage, bhas, g), p1, p0) - base3)
    G = {}
    for g in L.GATES:
        opened = L.open_at(age, has, g)
        mixed, wts, shift, recs = member_walk(I, TB, r3m, opened)
        G[g] = {"mix": mixed[k], "shift": shift[k], "use": (opened & ~np.isnan(r3m))[k], "w": wts[k], "recs": recs}
    serve = lambda gm, gb: F.served(G[gm]["mix"], G[gm]["shift"], G[gm]["use"], base_at(gb))
    P = {g: serve(g, g) for g in L.GATES}
    today = P[L.TODAY]
    r3 = I.wf("R3")[k]
    wired = float(np.nanmax(np.abs(G[L.TODAY]["mix"] - r3)))
    cmp_ = lambda b, m=None, a=None: L.compare(y, today if a is None else a, b, se, cl, m)
    res = {"rows": int(k.sum()), "today's member series vs the walk-forward file's R3, max abs": wired,
           "3-day Base selection vs the stored Base, max abs": base_gap, "scrape age agrees with the Base rows": agree}
    out = [f"## WR: the served number ({int(k.sum())} graded rows; Blend with the rank member, leaned to the Base)", "",
           f"Checks: today's member series against the walk-forward file's R3, max abs {wired:.1e}; the Base's 3-day "
           f"selection against the stored Base, max abs {base_gap:.3f}; scrape ages agree on {100 * agree:.1f}% of rows.", ""]
    # what the ranks add in the served number on the rows of each age (member + ranked Base vs neither)
    free = P[0]
    out += ["### What the ranks add to the served number on the rows of each scrape age (member and ranked Base, against neither)", "",
            L.HEAD.replace("Variant", "Scrape age")]
    res["by age"] = {}
    full = serve(99, 99)
    for name, m, g in [("1 day (Saturday games)", age_k == 1, 3), ("2 days (Sunday)", age_k == 2, 3),
                       ("3 days (Monday)", age_k == 3, 3), ("6 days (Thursday)", age_k == 6, 6), ("7+ days", age_k >= 7, 99)]:
        c = cmp_(P[g], m & has_k, free)
        res["by age"][name] = c
        out.append(L.row(name + ("" if g == 3 else f", served under a {L.gate_name(g)} rule"), c))
    out += ["", "The same Monday rows, one part at a time (against neither):", "", L.HEAD.replace("Variant", "Monday rows")]
    mon = (age_k == 3) & has_k
    for name, p in [("member only (Base rank-free)", serve(3, 2)), ("ranked Base only (no member)", serve(2, 3)),
                    ("both (today)", today)]:
        c = cmp_(p, mon, serve(2, 2))
        res["by age"]["Monday: " + name] = c
        out.append(L.row(name, c))
    # gates
    out += ["", "### Gates against today's 3-day gate (one rule: the member and the Base move together)", "",
            L.HEAD.split("\n")[0] + " Rows that change | On those rows (pooled) | On those rows, 2026 |\n"
            + L.HEAD.split("\n")[1] + "---|---|---|"]
    res["gates"] = {}
    for g in L.GATES:
        ch = np.abs(P[g] - today) > 1e-12
        tg = (L.open_at(age_k, has_k, g) != L.open_at(age_k, has_k, L.TODAY))
        c, t = cmp_(P[g]), (cmp_(P[g], tg) if tg.any() else None)
        res["gates"][g] = {"all": c, "targeted": t, "rows whose gate changes": int(tg.sum()), "rows whose number moves": int(ch.sum())}
        out.append(L.row(("control: " if g == L.TODAY else "") + L.gate_name(g), c, t)
                   + f" {int(tg.sum())} | {L.cell(t)} | {L.cell(t, 2026)} |")
    out += ["", "A gate change also moves the other rows a little (the member's weight and shift are refitted on the "
            "rows open under it). Rows whose number moves: " + ", ".join(f"{L.gate_name(g)} {res['gates'][g]['rows whose number moves']}" for g in L.GATES if g != L.TODAY) + ".",
            "", "### The 2-day gate, one part at a time", "", L.HEAD]
    res["parts"] = {}
    for name, p in [("2-day gate on the member only (Base stays at 3)", serve(2, 3)),
                    ("2-day gate on the Base only (member stays at 3)", serve(3, 2)), ("2-day gate on both", P[2]),
                    ("6-day gate on the member only", serve(6, 3)), ("6-day gate on the Base only", serve(3, 6)),
                    ("6-day gate on both", P[6])]:
        c = cmp_(p)
        g = 2 if name.startswith("2") else 6
        t = cmp_(p, L.open_at(age_k, has_k, g) != L.open_at(age_k, has_k, L.TODAY))
        res["parts"][name] = {"all": c, "targeted": t}
        out.append(L.row(name, c, t))
    # weights the member learned under each gate
    out += ["", "### The member's learned weight under each gate (season mean)", "",
            "| Gate | " + " | ".join(str(s) for s in L.TARGETS) + " | last week |", "|---|" + "---|" * 7]
    res["weights"] = {}
    for g in (1, 2, 3, 6, 99):
        sm = {s: float(np.mean([v for a, _, v in G[g]["recs"] if a == s])) for s in L.TARGETS}
        res["weights"][g] = {"season means": sm, "last": G[g]["recs"][-1][2]}
        out.append(f"| {L.gate_name(g)} | " + " | ".join(f"{sm[s]:.2f}" for s in L.TARGETS) + f" | {G[g]['recs'][-1][2]:.3f} |")
    # rolling rule
    cand = {g: P[g] for g in (0, 1, 2, 3, 6, 99)}
    rp, picks = L.rolling_gate(y, se, wk, cand)
    c = cmp_(rp)
    res["rolling gate"] = {"score": c, "picks": picks}
    by = {}
    for s, w, g in picks:
        by.setdefault(s, []).append(g)
    out += ["", "### The rolling-origin rule (each week served the gate that was best on every earlier week)", "", L.HEAD,
            L.row("rolling choice among never, 1, 2, 3, 6 days, no gate", c), "",
            "Gate chosen, weeks by season: " + "; ".join(
                f"{s}: " + ", ".join(f"{L.gate_name(g).replace(' (today)', '')} x{v.count(g)}" for g in sorted(set(v))) for s, v in by.items())]
    # continuous: a weight by age on the served number. p1: every row with a scrape served the rank at today's
    # weight and shift (so 1 at 1-3 days and 0 older is today's number exactly); p0: the rank-free number
    w3, s3 = G[L.TODAY]["w"], G[L.TODAY]["shift"]
    use_all = has_k & ~np.isnan(r3m[k])
    mix_all = np.where(use_all, (1 - w3) * F.e4 + w3 * np.nan_to_num(r3m[k]), F.e4)
    f1 = F.served(mix_all, s3, use_all, F.champ + (np.where(bhas, p1, p0) - base3))
    f0 = F.served(mix_all, s3, np.zeros(len(y), bool), F.champ + (p0 - base3))
    chk = np.where(L.open_at(age_k, has_k, L.TODAY), f1, f0)
    res["weight-by-age default vs today, max abs"] = float(np.max(np.abs(chk - today)))
    lp, tr = L.learned_weights(y, se, wk, f0, f1, age_k, use_all)
    dp, tt = L.decay_weights(y, se, wk, f0, f1, age_k, use_all)
    c1, c2 = cmp_(lp), cmp_(dp)
    wks = L.weeks_of(se, wk)
    sm = {n: {s: float(np.mean([v[i] for i, (a, _) in enumerate(wks) if a == s])) for s in L.TARGETS} for n, v in tr.items()}
    res["weights by age"] = {"score": c1, "season means": sm, "last": {n: v[-1] for n, v in tr.items()}}
    res["decay"] = {"score": c2, "tau": tt}
    out += ["", "### A weight by scrape age instead of a gate (fitted each week on earlier walk-forward rows)", "",
            f"The served number is the rank-free number + lam(age) x (the ranked number - the rank-free number); lam 1 at "
            f"1-3 days and 0 older is today's number (max abs difference {res['weight-by-age default vs today, max abs']:.1e}).", "", L.HEAD,
            L.row("free weight per age bucket (1-2, 3, 4-5, 6+ days)", c1, cmp_(lp, np.abs(lp - today) > 1e-12)),
            L.row("one parameter: exp(-(age - 2) / tau)", c2, cmp_(dp, np.abs(dp - today) > 1e-12)), "",
            "| Learned weight | " + " | ".join(str(s) for s in L.TARGETS) + " | last week |", "|---|" + "---|" * 7]
    for n, v in tr.items():
        out.append(f"| {n} days | " + " | ".join(f"{sm[n][s]:.2f}" for s in L.TARGETS) + f" | {v[-1]:.1f} |")
    tb = {}
    for s, w, t in tt:
        tb.setdefault(s, []).append(t)
    out.append("| tau (days) | " + " | ".join("/".join(sorted({('inf' if t > 1e6 else f'{t:g}') for t in tb[s]})) for s in L.TARGETS)
               + f" | {'inf' if tt[-1][2] > 1e6 else tt[-1][2]} |")
    # subsets
    S = F.subsets()
    S["Monday rows (scrape 3 days old)"] = mon
    S["Thursday rows (scrape 6 days old)"] = has_k & (age_k == 6)
    S["Sunday rows (scrape 2 days old)"] = has_k & (age_k == 2)
    show = {"2 days": P[2], "6 days": P[6], "no gate": P[99], "weight per age": lp}
    out += ["", "### Subsets: pooled, then 2026 (against today's 3-day gate)", "",
            "| Rows | n | " + " | ".join(f"{n} | {n}, 2026" for n in show) + " |", "|---|---|" + "---|---|" * len(show)]
    res["subsets"] = {}
    for sn, m in S.items():
        cs = {n: cmp_(p, m) for n, p in show.items()}
        res["subsets"][sn] = cs
        out.append(f"| {sn} | {int(m.sum())} | " + " | ".join(f"{L.cell(c)} | {L.cell(c, 2026)}" for c in cs.values()) + " |")
    out += ["", "### Player-season view (top and bottom 10% of season residuals, 8+ games)", "", L.PS_HEAD]
    res["player seasons"] = {}
    pid = M.pid[k]
    for n, p in show.items():
        v = L.player_seasons(pid, se, wk, y, today, p)
        res["player seasons"][n] = v
        out.append(L.ps_line(n, v))
    return res, out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--store", required=True)
    ap.add_argument("--walk", required=True)
    ap.add_argument("--base", default=str(OUT / "base.npz"))
    ap.add_argument("--rows", default=str(L.SCRIPTS.parent / ".cache" / "ranksback" / "rows.pkl"))
    x = ap.parse_args()
    res, lines = run(x.store, x.walk, x.base, x.rows)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "blend_WR.json").write_text(json.dumps(res, indent=1, default=float))
    (OUT / "blend_WR.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
