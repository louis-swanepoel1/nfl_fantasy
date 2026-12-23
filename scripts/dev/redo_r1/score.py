#!/usr/bin/env python3
"""Redo R1 (reports/derivation_protocol.md): the Blend's serve-time leans, derived (offline research; numpy).
reports/redo_r1_blend_leans.md; registry reports/registry/redo_r1_blend_leans.jsonl.

    score.py register            # the registrations, before any score
    score.py derive OUT          # per constant: curves by cell, optimum + bootstrap interval, plateau, nested picks
    score.py final OUT [--record]  # the derived set (blend_model.R1_DERIVED): verdicts, pick-right

Frames: scripts/dev/redo_r1/frame.py. Each constant moves alone, the others at today's.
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

REG = C.ROOT / "reports" / "registry" / "redo_r1_blend_leans.jsonl"
COMMON = ("Rolling origin 2021-26, identical graded rows, this week's served number as blend_model.from_members "
          "orders it (frames scripts/dev/redo_r1/frame.py), paired SEs clustered by team-game, seasons at equal "
          "weight; today's value scores exactly 0. Nested: each test season S in 2022-26 is scored at the value with "
          "the lowest summed absolute error on the seasons before S (ties to today's), 2021 at today's. PRIMARY is "
          "one value for the positions the constant serves; a position (or starters, or a side of the line) gets "
          "its own value only where its optimum differs from the rest by more than 2 SE (bootstrap over team-games, "
          "derivation_protocol.md section 2), and then that cell's nested choice is the registered secondary "
          "'per_cell'. Verdict: protocol.verdict, targeted rows = the rows the value moves. Also reported: the "
          "pooled optimum with a 95% bootstrap interval, the plateau (grid values within 1 SE of the best), cells "
          "(position, starters = each week's top 24 by today's number against the rest, implied above against "
          "below the centre, the event), and pick-right. A value that differs from today's and passes the sound "
          "path is wired behind blend_model.DERIVED_R1 = False.")
IDEAS = {
    "r1_base_share": {
        "sound": "the Base model is a member of this week's number: its share is a member weight the data can fix, "
                 "and the betting line is priced by the Base model more fully than by the Blend",
        "spec": "The lean toward the Base model as w = clip(b + m_side x clip((|implied - 22| - 3) / 9, 0, 1), 0, 1): "
                "b a flat Base share on every row (grid 0 to 0.70 step 0.05), m below and above the centre (grid 0 "
                "to 1 step 0.1; today b 0, m 0.5 both sides). Families: flat only; line only (one m); flat + one m; "
                "one-sided (two m, b 0); full (b x m_lo x m_hi on b 0-0.6 step 0.05, m 0-0.6 step 0.15). PRIMARY "
                "nested_flat_line: the nested choice over flat + one m, one pair for RB, WR and TE. The QB-change "
                "lean stays max(w, 0.5); the high-line g is held at today's. Shape (22 / 3 / 9) curves at the "
                "derived values are diagnostics (Stage 3 searched the shape).",
        "variants": ("nested_flat_line", "per_cell", "flat", "line", "one_sided", "full", "shape")},
    "r1_hi_line": {
        "sound": "RB and TE rows of a team implied for many points score above the served number more often than "
                 "not; where the lift starts and whether it grows with the line are quantities the data can fix",
        "spec": "HI_LINE_IMPLIED on 22 to 30 step 0.5 (extended to 20 and 32 if an edge wins) with g re-learned "
                "walk-forward at each threshold on the frame's earlier rows as train_blend.hi_line_g learns it; "
                "forms step (today's), prop (the same g in proportion to implied - T), fit (a walk-forward "
                "least-absolute-error slope x (implied - T)), off. PRIMARY nested_step: the nested threshold of "
                "the step form, one for RB and TE. HI_LINE_CLIP and HI_LINE_MIN_ROWS: whether they ever bind.",
        "variants": ("nested_step", "per_cell", "prop", "fit", "guards")},
    "r1_qb_lean": {
        "sound": "a changed QB moves his receivers; the Base model's QB layer prices it, so how big a quality change "
                 "counts and how far the number leans are quantities the data can fix",
        "spec": "QB_LEAN_DELTA on 0.02 to 0.14 step 0.02 plus 0.18, 0.24 and none (a swap or a first start only) x "
                "QB_LEAN_W on 0 to 1 step 0.1, at WR and TE (the delta also moves triggered recency's qb trigger, "
                "at RB too, as in the code). PRIMARY nested_pair: the nested (delta, weight), one pair for WR and "
                "TE. Cells: WR, TE, starters, and the kind of change (swap or first start; quality change by size "
                "band) each with the weight its rows pick.",
        "variants": ("nested_pair", "per_cell", "bands")},
    "r1_trigger_w": {
        "sound": "a player whose situation changed inside his last 4 games: his season average mixes two roles, his "
                 "last 4 games hold the new one; how much of the number the recent window gets is a member weight",
        "spec": "TRIGGER_RECENT_W on -0.10 to 0.40 step 0.025 (0 = off; negative = away from the window, so 0 is "
                "not a grid edge). PRIMARY nested_w: the nested weight, one for RB, WR and TE. Cells: position, "
                "starters, and each trigger type (return, qb, mate, team, caller, jump) on its own rows.",
        "variants": ("nested_w", "per_cell", "by_type")},
}


def register():
    reg = P.Registry(REG)
    for idea, d in IDEAS.items():
        for i, v in enumerate(d["variants"]):
            if reg.entry(idea, v) is None:
                reg.register(idea, v, (d["spec"] + " " + COMMON) if i == 0 else f"Secondary / diagnostic of {idea}: {v}.",
                             primary=i == 0)
    print(P.registry_table(REG))


def rng(a, b, step):
    return [round(float(x), 4) for x in np.arange(a, b + step / 2, step)]


def one_d(st, cand, val, cells, label, fmtv=lambda v: f"{v:g}", today_val=None):
    """The three readings of a 1-D family by cell; cells: [(name, mask, rest mask or None)]."""
    cand = list(cand)
    print(f"\n| {label} | Rows | Optimum | 95% interval | Plateau (within 1 SE): centre [range] | Nested picks 2022..26 | "
          f"2021-25 pick | Optimum vs today | 2021-25 pick on 2026 | Cell vs rest: diff (z) |\n|---|---|---|---|---|---|---|---|---|---|")
    res = {}
    for name, m, rest in cells:
        n = int(m.sum())
        thin = n < C.MIN_CELL
        mae = st.mae(m, cand)
        b = cand[int(np.argmin(mae))]
        bs = np.array([val(st.grid[cand[i]]) for i in st.boot(m, cand)])
        lo, hi = C.interval(bs)
        _, keep = st.plateau(m, cand)
        pv = sorted(val(st.grid[i]) for i in keep)
        picks = [st.pick(s, m, cand) for s in TEST]
        p25 = st.pick(2026, m, cand)
        cb = st.cmp(st.N[b], m)
        c25 = st.cmp(st.N[p25], m & (st.season == 2026))
        inter = "n/a"
        if rest is not None and rest.sum() >= C.MIN_CELL and not thin:
            d, sd, zz = C.interaction(st, m, rest, cand, val)
            inter = f"{d:+.3g} (z {zz:+.1f})"
        edge = " EDGE" if val(st.grid[b]) in (min(val(st.grid[i]) for i in cand), max(val(st.grid[i]) for i in cand)) else ""
        print(f"| {name}{' (thin)' if thin else ''} | {n} | {fmtv(val(st.grid[b]))}{edge} | {fmtv(lo)} to {fmtv(hi)} | "
              f"{fmtv(float(np.median(pv)))} [{fmtv(pv[0])} to {fmtv(pv[-1])}] | {' '.join(fmtv(val(st.grid[i])) for i in picks)} | "
              f"{fmtv(val(st.grid[p25]))} | {C.cell(cb)} | {C.cell(c25)} | {inter} |")
        res[name] = {"n": n, "opt": val(st.grid[b]), "lo": lo, "hi": hi, "plateau": [pv[0], float(np.median(pv)), pv[-1]],
                     "picks": [val(st.grid[i]) for i in picks], "pick25": val(st.grid[p25]), "gain": C.tosub(cb), "inter": inter}
    return res


def curve(st, cand, val, masks, label, fmtv=lambda v: f"{v:g}"):
    print(f"\n| {label} | " + " | ".join(n for n, _ in masks) + " |\n|---|" + "---|" * len(masks))
    for i in cand:
        print(f"| {fmtv(val(st.grid[i]))} | " + " | ".join(C.cell(st.cmp(st.N[i], m)) for _, m in masks) + " |")


def nested_line(st, name, cand, fmt, sound, mask=None, entry=None):
    picks, num = st.nested(mask, cand)
    c, t, vd = st.verdict(num, sound, entry, mask)
    p25 = st.pick(2026, mask, cand)
    print(f"| {name} | " + " · ".join(f"{s}: {fmt(st.grid[i])}" for s, i in picks.items()) + f" | {C.cell(c)} | {C.seas(c)} | "
          f"{C.y26(c)} | {C.cell(t)} (n {t['n'] if t else 0}) | {vd['wins_or_ties']} | {vd['path'] or 'none'} | "
          f"{fmt(st.grid[st.pick(2027, mask, cand)])} |")
    return {"picks": {s: st.grid[i] for s, i in picks.items()}, "pooled": C.tosub(c), "y26": C.y26(c), "moved": C.tosub(t),
            "path": vd["path"], "pick25": st.grid[p25]}


NH = ("| Rows / family | Value chosen for each test season | Nested vs today | 2021 .. 2026 % | 2026 | Moved rows | "
      "Seasons won or tied | Path | Chosen on 2021-26 |\n|---|---|---|---|---|---|---|---|---|")


def std_cells(st, Fs):
    """Position, starters against the rest, and position x starters."""
    cells = [("All", st.all, None)]
    pos = st.mask(lambda F: np.full(len(F["y"]), F["pos"]))
    stt = st.mask("starter")
    if len(Fs) > 1:
        for p in [F["pos"] for F in Fs]:
            cells.append((p, pos == p, pos != p))
    cells += [("Starters (top 24)", stt, ~stt), ("Rest", ~stt, stt)]
    if len(Fs) > 1:
        for p in [F["pos"] for F in Fs]:
            cells.append((f"{p} starters", (pos == p) & stt, (pos == p) & ~stt))
    return cells, pos, stt


def derive(out):
    Fs = C.load(out)
    allF = [Fs[p] for p in POSS]
    res = {}
    print("## Controls")
    for p, F in Fs.items():
        own = C.served(F)
        print(f"- {p}: {len(F['y'])} rows; vector path with the frame's g against blend_model's own number: exact; with this "
              f"job's g learner: max |g| difference {np.abs(C.hi_g(F) - np.clip(F.get('g_25', 0), -.3, .3))[F['implied'] >= 25].max() if 'g_25' in F else 0:.4f}, "
              f"served MAE {np.abs(F['ref'] - F['y']).mean():.4f} -> {np.abs(own - F['y']).mean():.4f}; starters {int(F['starter'].sum())}, "
              f"QB-change rows {int(C.qbflag(F, .08).sum())}")

    # ------------------------------------------------------------------ 1. the lean: Base share and the line form
    print("\n## 1. Line lean and Base share")
    T = C.L_TODAY
    lp = lambda b, lo, hi: (b, lo, hi) + T[3:]  # noqa: E731
    fam = {"flat": [lp(b, 0, 0) for b in rng(0, 0.7, 0.05)],
           "line": [lp(0, m, m) for m in rng(0, 1, 0.1)],
           "flat_line": [lp(b, m, m) for b in rng(0, 0.6, 0.05) for m in rng(0, 0.6, 0.1)],
           "one_sided": [lp(0, lo, hi) for lo in rng(0, 1, 0.1) for hi in rng(0, 1, 0.1)],
           "full": [lp(b, lo, hi) for b in rng(0, 0.6, 0.05) for lo in rng(0, 0.6, 0.15) for hi in rng(0, 0.6, 0.15)]}
    grid = list(dict.fromkeys(v for f in fam.values() for v in f))
    fn = lambda F, v: C.served(F, lp=v)  # noqa: E731
    views = {"All": Study([(F, fn) for F in allF], grid, T)}
    for p in POSS:
        views[p] = Study([(Fs[p], fn)], grid, T)
    st = views["All"]
    ci = {k: [st.idx(v) for v in f] for k, f in fam.items()}
    cells, pos, stt = std_cells(st, allF)
    side = st.mask(lambda F: F["implied"] >= T[3])
    cells_side = cells + [("Above the centre (22+)", side, ~side), ("Below the centre", ~side, side)]
    for p in POSS:
        cells_side += [(f"{p} above", (pos == p) & side, (pos == p) & ~side), (f"{p} below", (pos == p) & ~side, (pos == p) & side)]
    imp = st.mask("implied")
    bands = [("implied < 17", imp < 17), ("17-19", (imp >= 17) & (imp < 19)), ("19-22", (imp >= 19) & (imp < 22)),
             ("22-25", (imp >= 22) & (imp < 25)), ("25-28", (imp >= 25) & (imp < 28)), ("28+", imp >= 28)]
    print("\n### 1a. Flat Base share b (no line term): the share each cell's rows pick")
    res["flat"] = one_d(st, ci["flat"], lambda v: v[0], cells_side, "Cell")
    print("\n### 1b. The same flat share by implied-total band (if the line form is real, the share rises away from 22)")
    res["flat_bands"] = one_d(st, ci["flat"], lambda v: v[0], [(n, m, ~m) for n, m in bands] +
                              [(f"{p} {n}", m & (pos == p), ~m & (pos == p)) for p in POSS for n, m in
                               (("within 3 of 22", np.abs(imp - 22) < 3), ("3+ from 22", np.abs(imp - 22) >= 3))], "Band")
    print("\n### 1c. Line max m (today's form, b = 0)")
    res["line"] = one_d(st, ci["line"], lambda v: v[1], cells_side, "Cell")
    print("\n### 1d. Nested choice by family (one value set for the rows named)\n\n" + NH)
    f5 = lambda v: f"b {v[0]:g} / below {v[1]:g} / above {v[2]:g}"  # noqa: E731
    reg = P.Registry(REG)
    res["nested"] = {}
    for vn, v in views.items():
        for k in fam:
            e = reg.entry("r1_base_share", "nested_flat_line") if (vn == "All" and k == "flat_line") else None
            res["nested"][f"{vn}|{k}"] = nested_line(v, f"{vn}: {k}", [v.idx(x) for x in fam[k]], f5, IDEAS["r1_base_share"]["sound"], entry=e)
    print("\n### 1e. The pooled nested choice (flat + line) and the flat choice, scored on each position\n")
    for k in ("flat_line", "flat", "full"):
        _, num = st.nested(None, ci[k])
        print(f"- {k}: " + "; ".join(f"{p} {C.cell(st.cmp(num, pos == p))}, 2026 {C.y26(st.cmp(num, pos == p))}" for p in POSS))
    print("\n### 1f. Does the line add to the flat share? m (both sides, and one side at a time) with b at each position's 2021-26 flat optimum")
    for p in POSS:
        v = views[p]
        bo = v.grid[ci["flat"][int(np.argmin(v.mae(None, ci["flat"])))]][0]
        g2 = [lp(bo, m, m) for m in rng(0, 0.6, 0.1)] + [lp(bo, m, 0) for m in rng(0.1, 0.6, 0.1)] + [lp(bo, 0, m) for m in rng(0.1, 0.6, 0.1)]
        s2 = Study([(Fs[p], fn)], g2, lp(bo, 0, 0))
        for nm, sel, val in (("both sides", lambda x: x[1] == x[2], lambda x: x[1]), ("below only", lambda x: x[2] == 0, lambda x: x[1]),
                             ("above only", lambda x: x[1] == 0, lambda x: x[2])):
            cand = [i for i, x in enumerate(s2.grid) if sel(x)]
            b = cand[int(np.argmin(s2.mae(None, cand)))]
            bs = np.array([val(s2.grid[cand[i]]) for i in s2.boot(None, cand)])
            lo, hi = C.interval(bs)
            print(f"- {p} (b {bo:g}), m {nm}: optimum {val(s2.grid[b]):g}, 95% {lo:g} to {hi:g}, share of draws at 0: {100 * (bs == 0).mean():.0f}%, "
                  f"gain over flat alone {C.cell(s2.cmp(s2.N[b]))}")
    print("\n### 1g. Shape curves (centre, dead, span moved alone) at today's maxima, pooled and by position")
    shp = ([T[:3] + (c, T[4], T[5]) for c in rng(18, 26, 1)] + [T[:3] + (T[3], d, T[5]) for d in rng(0, 6, 1)]
           + [T[:3] + (T[3], T[4], s) for s in rng(3, 15, 2)])
    s3 = Study([(F, fn) for F in allF], shp, T)
    p3 = s3.mask(lambda F: np.full(len(F["y"]), F["pos"]))
    for nm, sel, val in (("centre", lambda x: x[4:] == T[4:], lambda x: x[3]), ("dead", lambda x: x[3] == T[3] and x[5] == T[5], lambda x: x[4]),
                         ("span", lambda x: x[3:5] == T[3:5], lambda x: x[5])):
        cand = [i for i, x in enumerate(s3.grid) if sel(x)]
        res[f"shape_{nm}"] = one_d(s3, cand, val, [("All", s3.all, None)] + [(p, p3 == p, p3 != p) for p in POSS], nm)

    # ------------------------------------------------------------------ 2. the high-line lift
    print("\n## 2. High-line lift (RB, TE)")
    hiF = [Fs[p] for p in BM.HI_LINE_POS]
    Ts = rng(20, 32, 0.5)
    hgrid = [(k, t) for k in ("step", "prop", "fit") for t in Ts] + [("off",)]
    fh = lambda F, v: C.served(F, hi=v)  # noqa: E731
    sh = Study([(F, fh) for F in hiF], hgrid, C.H_TODAY)
    cells_h, posh, stth = std_cells(sh, hiF)
    imph = sh.mask("implied")
    for k in ("step", "prop", "fit"):
        cand = [i for i, v in enumerate(sh.grid) if v[0] == k]
        print(f"\n### 2{'abc'['step prop fit'.split().index(k)]}. Threshold, {k} form")
        res[f"hi_{k}"] = one_d(sh, cand, lambda v: v[1], cells_h + [("Rows implied 22+", imph >= 22, None)], "Cell")
    print("\n### 2d. Curve, step form (vs today's 25) and the forms against each other\n")
    cand = [i for i, v in enumerate(sh.grid) if v[0] == "step" and float(v[1]).is_integer()] + [sh.idx(("off",))]
    curve(sh, cand, lambda v: v[1] if len(v) > 1 else "off", [("All", sh.all)] + [(p, posh == p) for p in BM.HI_LINE_POS] +
          [("Starters", stth), ("2026", sh.season == 2026)], "Threshold", fmtv=str)
    print("\n" + NH)
    res["hi_nested"] = {}
    for nm, m in [("RB + TE", None)] + [(p, posh == p) for p in BM.HI_LINE_POS]:
        for k in ("step", "prop", "fit"):
            cand = [i for i, v in enumerate(sh.grid) if v[0] == k]
            e = reg.entry("r1_hi_line", "nested_step") if (m is None and k == "step") else None
            res["hi_nested"][f"{nm}|{k}"] = nested_line(sh, f"{nm}: {k}", cand, lambda v: f"{v[0]} {v[1]:g}" if len(v) > 1 else "off",
                                                        IDEAS["r1_hi_line"]["sound"], mask=m, entry=e)
        allc = list(range(len(sh.grid)))
        res["hi_nested"][f"{nm}|any"] = nested_line(sh, f"{nm}: any form or off", allc, lambda v: f"{v[0]} {v[1]:g}" if len(v) > 1 else "off",
                                                    IDEAS["r1_hi_line"]["sound"], mask=m)
    print("\n### 2e. Guards: HI_LINE_MIN_ROWS and HI_LINE_CLIP at today's threshold\n")
    for p in BM.HI_LINE_POS:
        F = Fs[p]
        base = C.served(F)
        g = C.hi_g(F)
        first = F["order"][g != 0].min() if (g != 0).any() else None
        line = [f"{p}: largest |g| served {np.abs(g).max():.3f} (clip {BM.HI_LINE_CLIP}); first week with a lift {first}"]
        for mr in (25, 50, 100, 200, 400, 800):
            num = C.served(F, hi_kw={"min_rows": mr})
            ch = int((np.abs(num - base) > 1e-12).sum())
            c = L3.compare(F["y"], base, num, F["season"], F["cl"])
            line.append(f"min rows {mr}: {ch} rows move, {C.cell(c)}")
        for cl in (0.05, 0.1, 0.15, 0.2):
            num = C.served(F, hi_kw={"clip": cl})
            c = L3.compare(F["y"], base, num, F["season"], F["cl"])
            line.append(f"clip {cl}: {int((np.abs(num - base) > 1e-12).sum())} rows move, {C.cell(c)}")
        print("- " + "; ".join(line))

    # ------------------------------------------------------------------ 3. the QB-change lean
    print("\n## 3. QB-change lean (WR, TE)")
    INF = float("inf")
    Ds = rng(0.02, 0.14, 0.02) + [0.18, 0.24, INF]
    Ws = rng(0, 1, 0.1)
    qgrid = [(d, w) for d in Ds for w in Ws]
    fq = lambda F, v: C.served(F, qb=v)  # noqa: E731
    qF = [Fs[p] for p in ("WR", "TE")]
    sq = Study([(F, fq) for F in qF], qgrid, C.Q_TODAY)
    cells_q, posq, sttq = std_cells(sq, qF)
    fd = lambda v: "none" if v == INF else f"{v:g}"  # noqa: E731
    wide = sq.mask(lambda F: C.qbflag(F, 0.02))
    today_q = sq.mask(lambda F: C.qbflag(F, 0.08))
    cq = cells_q + [("QB-change rows (today's rule)", today_q, None), ("QB-change starters", today_q & sttq, today_q & ~sttq)]
    print("\n### 3a. Weight (delta at today's 0.08)")
    res["qb_w"] = one_d(sq, [i for i, v in enumerate(sq.grid) if v[0] == 0.08], lambda v: v[1], cq, "Cell")
    print("\n### 3b. Delta (weight at today's 0.5); 'none' = a swap or first start only, shown as 0.3 in intervals")
    dv = lambda v: 0.3 if v[0] == INF else v[0]  # noqa: E731
    res["qb_d"] = one_d(sq, [i for i, v in enumerate(sq.grid) if v[1] == 0.5], dv, cq[:-2] + [("Rows flagged at 0.02", wide, None)], "Cell")
    print("\n### 3c. Joint (delta, weight): optimum, interval, nested\n")
    for nm, m in [("WR + TE", sq.all)] + [(p, posq == p) for p in ("WR", "TE")]:
        allc = list(range(len(sq.grid)))
        b = int(np.argmin(sq.mae(m)))
        bs = sq.boot(m)
        dl, dh = C.interval(np.array([dv(sq.grid[i]) for i in bs]))
        wl, wh = C.interval(np.array([sq.grid[i][1] for i in bs]))
        print(f"- {nm}: optimum delta {fd(sq.grid[b][0])}, weight {sq.grid[b][1]:g}; 95% delta {dl:g} to {dh:g}, weight {wl:g} to {wh:g}; "
              f"in-sample vs today {C.cell(sq.cmp(sq.N[b], m))}")
    print("\n" + NH)
    res["qb_nested"] = {}
    fq2 = lambda v: f"{fd(v[0])} / {v[1]:g}"  # noqa: E731
    for nm, m in [("WR + TE", None)] + [(p, posq == p) for p in ("WR", "TE")]:
        e = reg.entry("r1_qb_lean", "nested_pair") if m is None else None
        res["qb_nested"][nm] = nested_line(sq, f"{nm}: (delta, weight)", range(len(sq.grid)), fq2, IDEAS["r1_qb_lean"]["sound"], mask=m, entry=e)
        res["qb_nested"][nm + "|w"] = nested_line(sq, f"{nm}: weight only (delta 0.08)", [i for i, v in enumerate(sq.grid) if v[0] == 0.08], fq2,
                                                  IDEAS["r1_qb_lean"]["sound"], mask=m)
        res["qb_nested"][nm + "|d"] = nested_line(sq, f"{nm}: delta only (weight 0.5)", [i for i, v in enumerate(sq.grid) if v[1] == 0.5], fq2,
                                                  IDEAS["r1_qb_lean"]["sound"], mask=m)
    print("\n### 3d. The weight each kind of QB change picks (delta at 0.02 so every band can lean; the cell's own rows)")
    s02 = [i for i, v in enumerate(sq.grid) if v[0] == 0.02]
    qd, sw = sq.mask("qd"), sq.mask("swap")
    kinds = [("swap or first start", sw)] + [(f"quality change {a:g}-{b:g}", ~sw & (qd >= a) & (qd < b)) for a, b in
                                             ((0.02, 0.05), (0.05, 0.08), (0.08, 0.11), (0.11, 0.14), (0.14, 9))]
    kc = [(n, m, None) for n, m in kinds] + [(f"{p} {n}", m & (posq == p), None) for p in ("WR", "TE") for n, m in kinds]
    res["qb_bands"] = one_d(sq, s02, lambda v: v[1], kc, "Kind of change")
    print("\n### 3e. RB: the delta only moves triggered recency's qb trigger")
    fqr = lambda F, v: C.served(F, qb=(v, 0.5))  # noqa: E731
    sr = Study([(Fs["RB"], fqr)], Ds, 0.08)
    res["qb_rb"] = one_d(sr, range(len(sr.grid)), lambda v: 0.3 if v == INF else v, [("RB", sr.all, None)], "Cell")

    # ------------------------------------------------------------------ 4. triggered recency
    print("\n## 4. Triggered recency weight")
    tg = rng(-0.10, 0.40, 0.025)
    ft = lambda F, v: C.served(F, tw=v)  # noqa: E731
    stt_ = Study([(F, ft) for F in allF], tg, C.T_TODAY)
    cells_t, post, sttt = std_cells(stt_, allF)
    fired = stt_.mask(lambda F: C.trig_factor(F) != 1.0)
    tm = {t: stt_.mask(f"t_{t}") & fired for t in C.TYPES}
    tm["qb"] = stt_.mask(lambda F: C.qbflag(F, 0.08)) & fired
    ct = cells_t + [("Triggered rows", fired, None)]
    ct += [(f"{p} triggered", fired & (post == p), fired & (post != p)) for p in POSS]
    ct += [(f"type {t}", m, fired & ~m) for t, m in tm.items()]
    ct += [(f"{p} {t}", m & (post == p), fired & ~m & (post == p)) for p in POSS for t, m in tm.items() if (m & (post == p)).any()]
    wk = stt_.mask("week")
    ct += [("weeks 5-8", fired & (wk <= 8), fired & (wk > 8)), ("weeks 9-12", fired & (wk > 8) & (wk <= 12), fired & ((wk <= 8) | (wk > 12))),
           ("weeks 13+", fired & (wk > 12), fired & (wk <= 12))]
    res["trig"] = one_d(stt_, range(len(stt_.grid)), lambda v: v, ct, "Cell")
    print("\n### 4b. Curve\n")
    curve(stt_, [stt_.idx(v) for v in (-0.1, -0.05, 0.0, 0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.4)], lambda v: v,
          [("All", stt_.all)] + [(p, post == p) for p in POSS] + [("Triggered", fired), ("2026", stt_.season == 2026)], "w")
    print("\n" + NH)
    res["trig_nested"] = {}
    for nm, m in [("RB + WR + TE", None)] + [(p, post == p) for p in POSS]:
        e = reg.entry("r1_trigger_w", "nested_w") if m is None else None
        res["trig_nested"][nm] = nested_line(stt_, nm, range(len(stt_.grid)), lambda v: f"{v:g}", IDEAS["r1_trigger_w"]["sound"], mask=m, entry=e)
    (Path(out) / "derive.json").write_text(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "register":
        register()
    elif a[0] == "derive":
        derive(a[1])
    else:
        import final
        final.main(a[1], "--record" in a)
