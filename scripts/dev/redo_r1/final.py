#!/usr/bin/env python3
"""Redo R1, second pass (after `derive`): the cells that earned their own value, the high-line lift on the quantity
it was built for (the share scoring above the number), its clip, and the set that is wired (blend_model.R1_DERIVED).

    score.py final OUT [--record]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import core as C  # noqa: E402
from core import BM, L3, POSS, SEASONS, TEST, Study  # noqa: E402
import protocol as P  # noqa: E402
import score as S  # noqa: E402

EXTRA = {
    ("r1_base_share", "band_hole"): "Registered after the first derive run (its band table showed rows implied 22-25 picking no Base "
                                    "share, z -3.4 against the rest, six bands tested): a flat share b outside implied [22, 25) and "
                                    "b_in inside, RB + WR. Diagnostic; never adopted from this entry.",
    ("r1_base_share", "rb_wr"): "Registered after the first derive run (TE's flat-share optimum differs from the rest by 3.1 SE, so TE "
                                "is its own cell by derivation_protocol.md section 2): the primary's nested choice over flat + one m "
                                "on RB + WR rows, TE at today's. This is the primary's per-cell form.",
    ("r1_hi_line", "calibration"): "Registered after the first derive run (MAE cannot place the threshold: its interval is the grid): "
                                   "the threshold on the quantity the lift was built for, the share of rows scoring above the served "
                                   "number by implied band; loss = the rows-weighted squared gap to 50% over 2-point bands from 21. "
                                   "Diagnostic.",
    ("r1_hi_line", "clip"): "Registered after the first derive run (a tighter clip scored better in the guards check): HI_LINE_CLIP "
                            "on 0 to 0.30 step 0.025 at today's threshold, nested, RB + TE and each.",
    ("r1_trigger_w", "typed"): "Registered after the first derive run (RB rows with a key teammate out, z +3.1, and WR rows with a QB "
                               "change, z +3.8, pick a larger weight than the rest; about 35 cells tested, so only cells over 3 SE "
                               "are taken): those two cells' own nested weight (RB mate 0 to 0.5 step 0.025; WR qb 0 to 1 step "
                               "0.05), every other row at today's 0.10.",
}


def register_extra():
    reg = P.Registry(S.REG)
    for (idea, v), spec in EXTRA.items():
        if reg.entry(idea, v) is None:
            reg.register(idea, v, spec, primary=False)
    return reg


def over(y, num, m):
    n = int(m.sum())
    return (float(((y[m] > num[m]) + 0.5 * (y[m] == num[m])).mean()) if n else float("nan")), n


def pr(Fs, pos, before, after, season=None):
    F = Fs[pos]
    out = []
    for pool, close in ((24, None), (36, None), (36, 3.0)):
        n, hb, ha, z = L3.pick_right(F, before, after, pool, close, season)
        out.append(f"{100 * hb:.2f}% -> {100 * ha:.2f}% (z {z:+.1f}, {n} pairs)")
    return " | ".join(out)


def main(out, record):
    reg = register_extra()
    Fs = C.load(out)
    res = {}
    T = C.L_TODAY
    lp = lambda b, lo, hi: (b, lo, hi) + T[3:]  # noqa: E731
    fn = lambda F, v: C.served(F, lp=v)  # noqa: E731
    f5 = lambda v: f"b {v[0]:g} / m {v[1]:g}" if v[1] == v[2] else f"b {v[0]:g} / below {v[1]:g} / above {v[2]:g}"  # noqa: E731
    sound = S.IDEAS["r1_base_share"]["sound"]

    # ------------------------------------------------------------ 1. Base share on RB + WR (TE is its own cell)
    print("## F1. Base share and line term, RB + WR (TE its own cell)")
    flat = [lp(b, 0, 0) for b in S.rng(0, 0.7, 0.05)]
    fl = [lp(b, m, m) for b in S.rng(0, 0.6, 0.05) for m in S.rng(0, 0.6, 0.1)]
    st = Study([(Fs[p], fn) for p in ("RB", "WR")], list(dict.fromkeys(flat + fl)), T)
    pos = st.mask(lambda F: np.full(len(F["y"]), F["pos"]))
    stt = st.mask("starter")
    ci_flat, ci_fl = [st.idx(v) for v in flat], [st.idx(v) for v in fl]
    cells = [("RB + WR", st.all, None), ("RB", pos == "RB", pos == "WR"), ("WR", pos == "WR", pos == "RB"),
             ("Starters", stt, ~stt), ("Rest", ~stt, stt)]
    res["flat_rbwr"] = S.one_d(st, ci_flat, lambda v: v[0], cells, "Flat share b")
    for b0 in (0.25, 0.3, 0.35):
        cand = [st.idx(lp(b0, m, m)) for m in S.rng(0, 0.6, 0.1)]
        res[f"m_at_{b0}"] = S.one_d(st, cand, lambda v: v[1], cells[:3], f"Line m with b = {b0:g}")
    print("\n" + S.NH)
    res["nested_rbwr"] = {}
    for nm, m in (("RB + WR", None), ("RB", pos == "RB"), ("WR", pos == "WR")):
        for k, cand in (("flat", ci_flat), ("flat + line", ci_fl)):
            e = reg.entry("r1_base_share", "rb_wr") if (m is None and k == "flat + line") else None
            res["nested_rbwr"][f"{nm}|{k}"] = S.nested_line(st, f"{nm}: {k}", cand, f5, sound, mask=m, entry=None)
    picks, num = st.nested(None, ci_fl)
    print("\nThe RB + WR nested flat + line choice on each position: " +
          "; ".join(f"{p} {C.cell(st.cmp(num, pos == p))}, 2026 {C.y26(st.cmp(num, pos == p))}, moved "
                    f"{C.cell(st.cmp(num, (pos == p) & (np.abs(num - st.N[0]) > 1e-12)))}" for p in ("RB", "WR")))
    p25 = st.grid[st.pick(2026, None, ci_fl)]
    p26 = st.grid[st.pick(2027, None, ci_fl)]
    pf25 = st.grid[st.pick(2026, None, ci_flat)]
    print(f"\n2021-25 pick (proposed for 2026): flat + line {f5(p25)}; flat {f5(pf25)}; on 2021-26: {f5(p26)}")
    bs = st.boot(None, ci_fl)
    bl, bh = C.interval(np.array([st.grid[ci_fl[i]][0] for i in bs]))
    ml, mh = C.interval(np.array([st.grid[ci_fl[i]][1] for i in bs]))
    bo = st.grid[ci_fl[int(np.argmin(st.mae(None, ci_fl)))]]
    print(f"Pooled optimum (flat + line): {f5(bo)}; 95% b {bl:g} to {bh:g}, m {ml:g} to {mh:g}; share of draws with m = 0: "
          f"{100 * np.mean([st.grid[ci_fl[i]][1] == 0 for i in bs]):.0f}%, with b = 0: {100 * np.mean([st.grid[ci_fl[i]][0] == 0 for i in bs]):.0f}%")
    res["lean_pick"] = {"p25": p25, "p26": p26, "flat25": pf25, "opt": bo, "b": [bl, bh], "m": [ml, mh]}
    # the band hole (diagnostic)
    def hole(F, v):
        w_out, w_in = v
        a, b = C.served(F, lp=lp(w_out, 0, 0)), C.served(F, lp=lp(w_in, 0, 0))
        return np.where((F["implied"] >= 22) & (F["implied"] < 25), b, a)
    hg = [(a, b) for a in S.rng(0.2, 0.6, 0.05) for b in S.rng(0, 0.4, 0.1)]
    sh_ = Study([(Fs[p], lambda F, v: C.served(F) if v == "today" else hole(F, v)) for p in ("RB", "WR")], hg, "today")
    cand = list(range(1, len(sh_.grid)))
    ph = sh_.mask(lambda F: np.full(len(F["y"]), F["pos"]))
    print("\nBand hole (diagnostic): share outside 22-25 / inside\n\n" + S.NH)
    for nm, m in (("RB + WR", None), ("RB", ph == "RB"), ("WR", ph == "WR")):
        res[f"hole|{nm}"] = S.nested_line(sh_, f"{nm}: hole", cand, lambda v: v if v == "today" else f"out {v[0]:g} / in {v[1]:g}", sound, mask=m)
    _, nh = sh_.nested(None, cand)
    print(f"\nHole against the flat nested choice on the same rows: {C.cell(sh_.cmp(nh, None, base=st.nested(None, ci_flat)[1]))}")

    # ------------------------------------------------------------ 2. high-line: calibration and the clip
    print("\n## F2. High-line lift: the share scoring above the number, and the clip")
    hiF = [Fs[p] for p in BM.HI_LINE_POS]
    y = np.concatenate([F["y"] for F in hiF])
    imp = np.concatenate([F["implied"] for F in hiF])
    hp = np.concatenate([np.full(len(F["y"]), F["pos"]) for F in hiF])
    cl = np.concatenate([F["cl"] for F in hiF])
    season = np.concatenate([F["season"] for F in hiF])
    off = np.concatenate([C.served(F, hi=("off",)) for F in hiF])
    tod = np.concatenate([C.served(F) for F in hiF])
    edges = [(0, 17), (17, 19), (19, 21), (21, 22), (22, 23), (23, 24), (24, 25), (25, 26), (26, 27), (27, 28), (28, 30), (30, 99)]
    s1 = off >= 1.0                 # the rows the lift is learned on (served 1+), as train_blend.hi_line_g
    stq = np.concatenate([F["starter"] for F in hiF])
    for nm, mm in (("served 1+", s1), ("starters", stq), ("served 1+, not starters", s1 & ~stq)):
        h = imp >= 25
        print(f"- Rows at 25+, {nm}: above the number {100 * over(y, off, mm & h)[0]:.1f}% without the lift, {100 * over(y, tod, mm & h)[0]:.1f}% with "
              f"today's ({over(y, off, mm & h)[1]} rows); RB {100 * over(y, off, mm & h & (hp == 'RB'))[0]:.1f}% -> {100 * over(y, tod, mm & h & (hp == 'RB'))[0]:.1f}%, "
              f"TE {100 * over(y, off, mm & h & (hp == 'TE'))[0]:.1f}% -> {100 * over(y, tod, mm & h & (hp == 'TE'))[0]:.1f}%; under 25: {100 * over(y, off, mm & ~h)[0]:.1f}%")
    print("\nBy band, rows served 1+:\n\n| Implied | Rows | Above the number, no lift (RB + TE) | SE | RB | TE | With today's lift |\n|---|---|---|---|---|---|---|")
    for a, b in edges:
        m = (imp >= a) & (imp < b) & s1
        o, n = over(y, off, m)
        print(f"| {a}-{b} | {n} | {100 * o:.1f}% | {100 * (0.25 / max(n, 1)) ** 0.5:.1f} | {100 * over(y, off, m & (hp == 'RB'))[0]:.1f}% | "
              f"{100 * over(y, off, m & (hp == 'TE'))[0]:.1f}% | {100 * over(y, tod, m)[0]:.1f}% |")
    Ts = S.rng(20, 32, 0.5)
    bands = [(21, 23), (23, 25), (25, 27), (27, 29), (29, 99)]
    nums = {t: np.concatenate([C.served(F, hi=("step", t)) for F in hiF]) for t in Ts}
    ab = {t: (y > nums[t]) + 0.5 * (y == nums[t]) - 0.5 for t in Ts}

    def loss(t, wts):
        tot, n = 0.0, 0.0
        for a, b in bands:
            m = (imp >= a) & (imp < b)
            nb = wts[m].sum()
            if nb > 0:
                tot += nb * (float((ab[t][m] * wts[m]).sum()) / nb) ** 2
                n += nb
        return tot / n

    for nm, m0 in (("RB + TE, served 1+", s1), ("RB, served 1+", s1 & (hp == "RB")), ("TE, served 1+", s1 & (hp == "TE")),
                   ("RB + TE starters", stq), ("RB starters", stq & (hp == "RB")), ("TE starters", stq & (hp == "TE"))):
        w0 = m0.astype(float)
        ls = {t: loss(t, w0) for t in Ts}
        best = min(ls, key=ls.get)
        u, inv = np.unique(cl, return_inverse=True)
        rng_ = np.random.default_rng(11)
        bt = []
        for _ in range(200):
            cnt = np.bincount(rng_.integers(0, len(u), len(u)), minlength=len(u))[inv] * w0
            l2 = {t: loss(t, cnt) for t in Ts}
            bt.append(min(l2, key=l2.get))
        lo, hi = C.interval(np.array(bt))
        nest = []
        for s in TEST + (2027,):
            ws = w0 * (season < s)
            l2 = {t: loss(t, ws) for t in Ts}
            nest.append(min(l2, key=l2.get))
        print(f"- {nm}: calibration optimum threshold {best:g} (RMS gap {100 * ls[best] ** 0.5:.2f} points; today's 25: {100 * ls[25.0] ** 0.5:.2f}; "
              f"no lift {100 * loss(32.0, w0) ** 0.5:.2f}); 95% {lo:g} to {hi:g}; nested picks 2022..26 {' '.join(f'{t:g}' for t in nest[:-1])}; on 2021-26 {nest[-1]:g}")
        res[f"calib|{nm}"] = {"opt": best, "lo": lo, "hi": hi, "nested": nest}
    cg = S.rng(0, 0.3, 0.025)
    sc = Study([(F, lambda F, v: C.served(F, hi_kw={"clip": v})) for F in hiF], cg, BM.HI_LINE_CLIP)
    pc = sc.mask(lambda F: np.full(len(F["y"]), F["pos"]))
    sst = sc.mask("starter")
    res["clip"] = S.one_d(sc, range(len(sc.grid)), lambda v: v, [("RB + TE", sc.all, None), ("RB", pc == "RB", pc == "TE"), ("TE", pc == "TE", pc == "RB"),
                                                                 ("Starters", sst, ~sst), ("Rows implied 25+", sc.mask(lambda F: F["implied"] >= 25), None)], "HI_LINE_CLIP")
    print("\n" + S.NH)
    for nm, m in (("RB + TE", None), ("RB", pc == "RB"), ("TE", pc == "TE")):
        res[f"clip_nested|{nm}"] = S.nested_line(sc, f"{nm}: clip", range(len(sc.grid)), lambda v: f"{v:g}", S.IDEAS["r1_hi_line"]["sound"], mask=m)
    for v, sel in ((0.05, None), (0.1, None), (0.05, "starter"), (0.1, "starter")):
        num = sc.N[sc.idx(v)]
        m25 = sc.mask(lambda F: F["implied"] >= 25) & (sc.mask(sel) if sel else s1)
        print("  starters:" if sel else "  served 1+:", end=" ")
        print(f"- clip {v:g}: rows at 25+ above the number {100 * over(sc.y, sc.N[0], m25)[0]:.1f}% -> {100 * over(sc.y, num, m25)[0]:.1f}% "
              f"(no lift {100 * over(sc.y, sc.N[sc.idx(0.0)], m25)[0]:.1f}%)")

    # ------------------------------------------------------------ 3. trigger weight by type cell
    print("\n## F3. Triggered recency: the two cells over 3 SE")
    res["typed"] = {}
    typed_num = {}
    for p, key, grid in (("RB", "t_mate", S.rng(0, 0.5, 0.025)), ("WR", None, S.rng(0, 1.0, 0.05))):
        F = Fs[p]
        cm = F[key] if key else C.qbflag(F, BM.QB_LEAN_DELTA)
        fnt = lambda F, v, cm=cm: C.served(F, tw=np.where(cm, v, C.T_TODAY))  # noqa: E731
        s3 = Study([(F, fnt)], grid, C.T_TODAY)
        fired = (C.trig_factor(F) != 1.0) & cm
        nm = f"{p} {'mate' if key else 'qb'} rows"
        res["typed"][nm] = S.one_d(s3, range(len(s3.grid)), lambda v: v, [(nm, fired, None), (f"{nm}, starters", fired & F["starter"], fired & ~F["starter"])], "Weight")
        print("\n" + S.NH)
        res["typed"][nm + "|nested"] = S.nested_line(s3, nm, range(len(s3.grid)), lambda v: f"{v:g}", S.IDEAS["r1_trigger_w"]["sound"])
        typed_num[p] = (s3, s3.nested()[1], s3.grid[s3.pick(2026)], s3.grid[s3.pick(2027)])
        print(f"\n{nm}: 2021-25 pick {typed_num[p][2]:g}; on 2021-26 {typed_num[p][3]:g}")

    # ------------------------------------------------------------ 4. the wired set
    print("\n## F4. The wired set (blend_model.R1_DERIVED), switch on against off")
    D = BM.R1_DERIVED
    print(f"\nR1_DERIVED = {json.dumps(D)}\n")
    print("| Position | Fixed set, 2021-26 (in-sample to 2025) | 2021 .. 2026 % | 2026 (out of sample) | Moved rows | Top 24 | Coin rate before -> after |\n|---|---|---|---|---|---|---|")
    old = BM.DERIVED_R1
    for p in POSS:
        F = Fs[p]
        base = C.served(F)
        ln = D.get("lean", {}).get(p)
        lpv = lp(ln["base"], ln["max"], ln["max"]) if ln else T
        tw = np.full(len(F["y"]), C.T_TODAY)
        for typ, wv in (D.get("trigger_w", {}).get(p) or {}).items():
            tw = np.where(F[f"t_{typ}"] if typ != "qb" else C.qbflag(F, BM.QB_LEAN_DELTA), wv, tw)
        clipv = D.get("hi_line_clip", {}).get(p)
        num = C.served(F, lp=lpv, tw=tw, hi_kw=({"clip": clipv} if clipv is not None else None))
        # the vector path against blend_model's own functions with the switch on
        BM.DERIVED_R1 = True
        rows = [{"qb_good_delta": None if np.isnan(d) else float(d), "q_swap": float(a_), "om_newqb": float(b_)}
                for d, a_, b_ in zip(F["q_qb_good_delta"], np.nan_to_num(F["q_q_swap"]), np.nan_to_num(F["q_om_newqb"]))]
        wb = np.array([BM.lean_weight_for(float(i), p, r, ret=False) for i, r in zip(F["implied"], rows)])
        par = float(np.abs(wb - C.lean_w(F, lpv)).max())
        BM.DERIVED_R1 = False
        print(f"| {p} lean weight, blend_model's own (switch on) against the vector path: max difference {par:.1e} | | | | | | |")
        c = L3.compare(F["y"], base, num, F["season"], F["cl"])
        mv = np.abs(num - base) > 1e-12
        t = L3.compare(F["y"], base, num, F["season"], F["cl"], mv) if mv.any() else None
        s = L3.compare(F["y"], base, num, F["season"], F["cl"], F["starter"])
        ob, oa = over(F["y"], base, np.ones(len(base), bool))[0], over(F["y"], num, np.ones(len(base), bool))[0]
        print(f"| {p} | {C.cell(c)} | {C.seas(c)} | {C.y26(c)} | {C.cell(t)} (n {t['n'] if t else 0}) | {C.cell(s)} | {100 * ob:.1f}% -> {100 * oa:.1f}% |")
        print(f"| {p} pick-right: top-24 pairs / top-36 pairs / top-36 within 3 | {pr(Fs, p, base, num)} | | 2026: {pr(Fs, p, base, num, 2026)} | | | |")
        res[f"wired|{p}"] = {"pooled": C.tosub(c), "y26": C.y26(c), "moved": C.tosub(t), "top24": C.tosub(s)}
    BM.DERIVED_R1 = old
    (Path(out) / "final.json").write_text(json.dumps(res, indent=1, default=str))
    if record:
        for (idea, v) in list(EXTRA) + [(i, d["variants"][0]) for i, d in S.IDEAS.items()]:
            try:
                reg.record(idea, v, {"report": "reports/redo_r1_blend_leans.md"})
            except Exception as e:  # noqa: BLE001
                print("record", idea, v, e, file=sys.stderr)
