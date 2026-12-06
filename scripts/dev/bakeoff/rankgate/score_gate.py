"""Rank gate test: every variant in every build state, scored against the rank-free base and the champion.
Called by gate_run.py (`score`, `tables`). Writes .cache/rankgate/results.json and tables.md."""
from __future__ import annotations

import json

import numpy as np

import gate_run as RN

VARIANTS = ("G0", "G1", "G2", "G3", "G4")
VIEW_STATES = ("final", "midweek", "thursday", "missed")
GRID = np.round(np.arange(0.0, 1.0001, 0.05), 2)


def shift_const(M, p, min_rows=300):
    """champcheck.shift's constant per row, by week, from p's earlier graded target-season residuals."""
    T = RN.T
    k = M.graded & np.isin(M.season, T) & ~np.isnan(p)
    res = M.y - p
    const = np.zeros(M.n)
    for s, w in sorted(set(zip(M.season[k].tolist(), M.week[k].tolist()))):
        past = k & ((M.season < s) | ((M.season == s) & (M.week < w)))
        if past.sum() > min_rows:
            const[(M.season == s) & (M.week == w)] = float(np.median(res[past]))
    return const


def shifted(p, const):
    return np.where(np.isnan(p), np.nan, np.where(const != 0, np.maximum(p + const, 0.0), p))


def te_g4_weights(M, e6, r3, bins):
    """a_bin per week: (1 - a) * E6 + a * R3m, grid-chosen on the bin's last 6,000 earlier graded rows."""
    import post as PO
    T = RN.T
    k = M.graded & np.isin(M.season, T) & ~np.isnan(r3) & ~np.isnan(e6)
    a = np.full(M.n, np.nan)
    trace = {}
    for (s, w), _ in PO.by_week(M):
        rows = (M.season == s) & (M.week == w)
        past = PO.order(M, k & M.before(s, w))
        got = []
        for b in (True, False):
            pb = past[bins[past] == b][-RN.STACK_ROWS:]
            if len(pb) >= 300:
                err = [np.abs(M.y[pb] - ((1 - g) * e6[pb] + g * r3[pb])).sum() for g in GRID]
                ab = float(GRID[int(np.argmin(err))])
            else:
                ab = 0.25
            a[rows & (bins == b)] = ab
            got.append(ab)
        trace[f"{s}|{w}"] = got
    return a, trace


def series(pos, M, I, gt):
    """{variant: {state: ranked series (unshifted)}} and the base; plus the G4 weights' trace."""
    import champcheck as C
    import train_blend as TB
    import wirein as W
    fam, Ii = RN.fam_cols(pos, M)
    fill = RN.fill_of(M, fam)
    r3m = RN.member(pos, M, I, "R3m", None)
    r3f = RN.member(pos, M, I, "R3m_f", None)
    base = C.unit_preds(RN.BASE[pos], pos, M, C.STORED)
    out = {v: {} for v in VARIANTS}
    trace = {}
    if pos == "TE":
        e6 = np.mean([fam[2021][0], fam[2021][1], fam[2021][2]], 0)
        for st in RN.STATES:
            f0 = np.where(np.isnan(r3m[st]), fill, r3m[st])
            f3 = np.where(np.isnan(r3f[st]), fill, r3f[st])
            out["G0"][st] = (e6 * 3 + f0) / 4.0
            out["G3"][st] = (e6 * 3 + f3) / 4.0
        a, tr = te_g4_weights(M, e6, r3m["final"], gt["final"]["age3"])
        trace["G4 a (fresh, stale) by week"] = tr
        for st in RN.STATES:
            # the week's weights by bin, applied to the bin the state's scrape puts the row in
            a_st = np.full(M.n, np.nan)
            for key, (af, as_) in tr.items():
                s, w = map(int, key.split("|"))
                rows = (M.season == s) & (M.week == w)
                a_st[rows] = np.where(gt[st]["age3"][rows], af, as_)
            f0 = np.where(np.isnan(r3m[st]), fill, r3m[st])
            out["G4"][st] = (1 - a_st) * e6 + a_st * f0
    else:
        sp = [Ii.split(n) for n in TB.SPLITS]
        for v, src, wname in (("G0", r3m, "G0"), ("G3", r3f, "G3"), ("G4", r3m, "G4")):
            for st in RN.STATES:
                p = np.full(M.n, np.nan)
                for s in RN.T:
                    k = M.season == s
                    cols = RN.rb_cols(wname, M, fam, s, src[st], fill, gt[st]["age3"])
                    p[k] = W.apply_stack(M, RN.load_weights(wname, s), cols, sp)[k]
                out[v][st] = p
        tr = {}
        for s in RN.T:
            Wt = RN.load_weights("G4", s)
            tr[s] = np.mean([[pair[0][-2:], pair[1][-2:]] for pairs in Wt.values() for pair in pairs], 0).tolist()
        trace["G4 mean stack weight on [R3m_fresh, R3m_stale] (split side True, False)"] = tr
    for v in ("G1", "G2"):
        out[v] = out["G0"]
    return out, base, trace


def use_mask(v, g):
    return {"G0": g["has"], "G4": g["has"], "G1": g["own_week"], "G3": g["own_week"], "G2": g["age3"]}[v]


def _cmp(M, a, b, mask=None):
    import wirein as W
    return W._cmp(M, a, b, mask)


def score(pos):
    import champcheck as C
    import harness as H
    import wirein as W
    M = RN.mat(pos)
    I = RN.load_inputs(pos)
    gt = RN.gates(pos, I)
    ser, base, trace = series(pos, M, I, gt)
    base_s = C.shift(M, base)
    wd = W.weekday(M)
    thu = wd == 3
    lead = H.splits(M)[0]
    k = M.graded & np.isin(M.season, RN.T)
    preds = {}
    consts = {}
    for v in VARIANTS:
        if v in ("G1", "G2"):
            consts[v] = consts["G0"]
        else:
            consts[v] = shift_const(M, ser[v]["final"])
        preds[v] = {}
        for st in RN.STATES:
            ranked = shifted(ser[v][st], consts[v])
            preds[v][st] = np.where(use_mask(v, gt[st]), ranked, base_s)
    # controls
    ship, _ = W.shipped(pos, M)
    ctrl = {"shift_const_eq_champcheck": float(np.nanmax(np.abs(shifted(ser["G0"]["final"], consts["G0"])[k]
                                                                 - C.shift(M, ser["G0"]["final"])[k]))),
            "G0_final_vs_wirein_ship_max_abs": float(np.nanmax(np.abs(preds["G0"]["final"][k] - ship["ship"][k]))),
            "G0_final_ranked_vs_stored_R3_max_abs": float(np.nanmax(np.abs(ser["G0"]["final"][k] - RN.stored("R3", pos, M)[k]))),
            "base_s_vs_wirein_max_abs": float(np.nanmax(np.abs(base_s[k] - ship[RN.BASE[pos] + "+s"][k]))),
            "self_vs_self": _cmp(M, preds["G0"]["final"], preds["G0"]["final"])["pct"]}
    rec = json.loads((RN.BLEND / "recipes.json").read_text())[pos]
    mid = json.loads((RN.BLEND / "midweek.json").read_text())[pos]
    free = RN.BASE[pos] + "+s"
    g0f = _cmp(M, base_s, preds["G0"]["final"])
    g0m = _cmp(M, base_s, preds["G0"]["midweek"])
    ctrl["G0_final_vs_base"] = [g0f["pct"], g0f["z"]]
    ctrl["wirein_ship_vs_base"] = [rec[f"ship vs {free}"]["pct"], rec[f"ship vs {free}"]["z"]]
    ctrl["G0_midweek_vs_base"] = [g0m["pct"], g0m["z"]]
    ctrl["wirein_midweek_vs_base"] = [mid[f"Wednesday ship vs {free}"]["pct"], mid[f"Wednesday ship vs {free}"]["z"]]
    ctrl["ranks_test_R3_vs_winner"] = [_cmp(M, base, RN.stored("R3", pos, M))["pct"]]
    print(pos, "controls", json.dumps(ctrl), flush=True)

    res = {"controls": ctrl, "trace": trace, "variants": {}}
    for v in VARIANTS:
        rv = {}
        for vs in VIEW_STATES:
            st = "final" if vs == "thursday" else vs
            mask = thu if vs == "thursday" else None
            p = preds[v][st]
            r = {"ranked_share": float(use_mask(v, gt[st])[k & (mask if mask is not None else True)].mean()),
                 "vs_base": _cmp(M, base_s, p, mask), "vs_champion": _cmp(M, M.champ, p, mask),
                 "vs_G1": _cmp(M, preds["G1"][st], p, mask)}
            for n in (12, 24):
                m = C.decision_rows(M, [base_s, p], {pos: n})
                r[f"top{n}_vs_base"] = _cmp(M, base_s, p, m if mask is None else (m & mask))
            r["backups_vs_base"] = _cmp(M, base_s, p, ~lead if mask is None else (~lead & mask))
            rv[vs] = r
        ops = [(vs, rv[vs]["vs_base"]["pct"], rv[vs]["vs_base"]["z"]) for vs in ("final", "midweek", "thursday")]
        rv["worst_state"] = min(ops, key=lambda x: x[1])
        res["variants"][v] = rv
        print(pos, v, json.dumps({vs: (round(rv[vs]["vs_base"]["pct"], 3), round(rv[vs]["vs_base"]["z"] or 0, 2))
                                  for vs in VIEW_STATES}), flush=True)
    f = RN.OUT / "results.json"
    allr = json.loads(f.read_text()) if f.exists() else {}
    allr[pos] = res
    f.write_text(json.dumps(allr, indent=1))
    return res


# ----------------------------------------------------------------------------------------------- tables
def c(x):
    if not x or not x.get("n"):
        return "n 0"
    z = x.get("z")
    return f"{x['pct']:+.2f}% (z {z:+.1f})" if z is not None else f"{x['pct']:+.2f}%"


def tables():
    R = json.loads((RN.OUT / "results.json").read_text())
    L = []
    for pos, res in R.items():
        base = RN.BASE[pos] + "+s"
        L.append(f"## {pos} (base {base})\n")
        L.append("Controls: " + json.dumps(res["controls"]) + "\n")
        L.append(f"| Variant | Final vs {base} | Midweek | Thursday rows | Worst state | Missed scrape (check) |")
        L.append("|---|---|---|---|---|---|")
        for v, rv in res["variants"].items():
            w = rv["worst_state"]
            L.append(f"| {v} | {c(rv['final']['vs_base'])} | {c(rv['midweek']['vs_base'])} | {c(rv['thursday']['vs_base'])}"
                     f" | {w[0]} {w[1]:+.2f}% | {c(rv['missed']['vs_base'])} |")
        L.append("\nVs the champion:\n")
        L.append("| Variant | Final | Midweek | Thursday rows | Missed |")
        L.append("|---|---|---|---|---|")
        for v, rv in res["variants"].items():
            L.append(f"| {v} | " + " | ".join(c(rv[s]["vs_champion"]) for s in VIEW_STATES) + " |")
        for view in ("top12_vs_base", "top24_vs_base", "backups_vs_base", "vs_G1"):
            L.append(f"\n{view}:\n")
            L.append("| Variant | Final | Midweek | Thursday rows | Missed |")
            L.append("|---|---|---|---|---|")
            for v, rv in res["variants"].items():
                L.append(f"| {v} | " + " | ".join(c(rv[s][view]) for s in VIEW_STATES) + " |")
        L.append("\nPer season vs base (pct, z), won or tied:\n")
        L.append("| Variant | State | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Won/tied |")
        L.append("|---|---|---|---|---|---|---|---|---|")
        for v, rv in res["variants"].items():
            for s in ("final", "midweek", "thursday"):
                x = rv[s]["vs_base"]
                cells = [f"{x['seasons'][str(y)][0]:+.2f} ({(x['seasons'][str(y)][1] or 0):+.1f})"
                         if str(y) in x.get("seasons", {}) else "" for y in RN.T]
                L.append(f"| {v} | {s} | " + " | ".join(cells) + f" | {x.get('won_or_tied')}/6 |")
        L.append("\nRanked share: " + json.dumps({v: {s: round(rv[s]["ranked_share"], 3) for s in VIEW_STATES}
                                                   for v, rv in res["variants"].items()}) + "\n")
    (RN.OUT / "tables.md").write_text("\n".join(L))
    print("\n".join(L))
