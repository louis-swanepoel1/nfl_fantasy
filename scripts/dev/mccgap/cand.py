"""The registered candidate of reports/registry/mcconkey_gap_20261216.json, scored on the served WR number.

    python3 scripts/dev/mccgap/gap.py test
"""
from __future__ import annotations

import sys

import numpy as np

import gap as G

sys.path[:0] = [str(G.SCRIPTS)]
EDGES = (0.0, 4.0, 7.0, 10.0, 13.0)
BAND_MIN = 200


def table(u, y):
    """[(mean unshifted number, median miss)] per band with BAND_MIN+ rows (blend_model.level_shift_table)."""
    import blend_model as BM
    return BM.level_shift_table(u.tolist(), y.tolist(), EDGES, BAND_MIN)


def walk(A):
    """Per row: today's constant shift and the level shift, each from earlier graded rows of the row's own series."""
    import blend_model as BM
    sw = A["season"] * 100 + A["week"]
    use = A["rank_served"]
    r3 = np.where(np.isnan(A["r3"]), A["e4"], A["r3"])
    u = np.where(use, r3, A["e4"])
    const, lvl = np.zeros(len(sw)), np.zeros(len(sw))
    for q in np.unique(sw):
        te, tr = sw == q, sw < q
        if tr.sum() <= G.SHIFT_MIN:
            continue
        for series, rows in ((A["e4"], te & ~use), (r3, te & use)):
            c = float(np.median((A["y"] - series)[tr]))
            const[rows] = c
            t = table(series[tr], A["y"][tr])
            lvl[rows] = [BM.level_shift(t, float(v), c) for v in u[rows]]
    return u, const, lvl


def season_top(A, raw, floor=10.0, k0=100.0):
    """The registered diagnostic: this season's own median miss of rows at `floor`+, shrunk by k0 rows."""
    sw = A["season"] * 100 + A["week"]
    out = np.zeros(len(sw))
    hi = raw >= floor
    for q in np.unique(sw):
        te = (sw == q) & hi
        tr = (sw < q) & (A["season"] == q // 100) & hi
        k = int(tr.sum())
        if k and te.any():
            out[te] = k / (k + k0) * float(np.median((A["y"] - raw)[tr]))
    return out


def persistence(A):
    """Bias by his own recent misses: the mean of (scored - served) over his last 4 graded rows this season."""
    last = {}
    prev4 = np.full(len(A["y"]), np.nan)
    beat = np.full(len(A["y"]), np.nan)
    order = np.lexsort((A["week"], A["season"]))
    for i in order:
        pid = (int(A["season"][i]), A["key"][i].split("|")[2])
        h = last.setdefault(pid, [])
        if len(h) >= 4:
            prev4[i] = float(np.mean(h[-4:]))
            beat[i] = sum(1 for v in h[-4:] if v > 0)
        h.append(float(A["y"][i] - A["served"][i]))
    ok = ~np.isnan(prev4)
    st = A["served"] >= 7
    print("\n### L. his own last 4 misses this season (scored - served), rows served 7+\n")
    G.table(A, [("4 earlier graded rows this season, served 7+", ok & st),
                ("mean miss -4 or lower", ok & st & (prev4 <= -4)), ("-4 to -1", ok & st & (prev4 > -4) & (prev4 <= -1)),
                ("-1 to +1", ok & st & (prev4 > -1) & (prev4 < 1)), ("+1 to +4", ok & st & (prev4 >= 1) & (prev4 < 4)),
                ("+4 to +7", ok & st & (prev4 >= 4) & (prev4 < 7)), ("+7 or more", ok & st & (prev4 >= 7)),
                ("beat the number in all 4", ok & st & (beat == 4)), ("beat it in 3 of 4, mean +4 or more", ok & st & (beat >= 3) & (prev4 >= 4)),
                ("any level: mean +4 or more", ok & (prev4 >= 4)), ("any level: mean +7 or more", ok & (prev4 >= 7))])


def lean(A, raw):
    return np.where(np.isnan(A["champ"]), raw, np.maximum((1 - A["lw"]) * raw + A["lw"] * A["champ"], 0.0))


def fmt(c):
    if c is None:
        return "n/a"
    return f"{100 * c['pct']:+.2f}% (z {c['z']:+.1f})" if c["z"] is not None else f"{100 * c['pct']:+.2f}%"


def main(argv):
    import research_ranks_back as RB
    A = G.load()
    u, const, lvl = walk(A)
    today_raw = np.maximum(u + const, 0.0)
    today = lean(A, today_raw)
    assert np.max(np.abs(today - A["served"])) < 1e-9, "today's number is not the frame's"
    V = {"control": today,
         "level_shift (primary)": lean(A, np.maximum(u + lvl, 0.0)),
         "level_shift_top": lean(A, np.maximum(u + np.maximum(lvl, const), 0.0)),
         "base_up_lean": lean(A, today_raw + 0.25 * np.maximum(np.nan_to_num(A["champ"] - today_raw), 0.0))}
    V["season_top_shift"] = lean(A, today_raw + season_top(A, today_raw))
    cl = G.clus(A)
    top24, top12 = G.top_mask(A, 24), G.top_mask(A, 12)
    ok4 = A["l4_n"] >= 4
    subs = {"all graded rows": None, "targeted: top 24 by served": top24, "top 12": top12,
            "served under 4": A["served"] < 4, "last-4 share 25%+": ok4 & (A["l4_share"] >= .25),
            "last-4 share 25%+ and top 24": ok4 & (A["l4_share"] >= .25) & top24,
            "share input 6+ behind his last 4": ok4 & (A["l4_share"] - A["om_tsh"] >= .06),
            "QB-change or return lean applied": np.array([w > l + 1e-9 for w, l in zip(A["lw"], A["lw_line"])]),
            "rank served": A["rank_served"], "rank not served": ~A["rank_served"], "weeks 2-4": A["week"] <= 4}
    print("| Variant | Pooled | Won/tied | 2021 .. 2026 (%) | 2026 | Targeted (top 24) | Targeted 2026 | Sound path |")
    print("|---|---|---|---|---|---|---|---|")
    for n, p in V.items():
        c = RB.compare(A["y"], today, p, A["season"], cl)
        t = RB.compare(A["y"], today, p, A["season"], cl, top24)
        seas = " ".join(f"{100 * v[0]:+.2f}" for _, v in sorted(c["seasons"].items()))
        s26, t26 = c["seasons"][2026], t["seasons"][2026]
        f26 = lambda v: f"{100 * v[0]:+.2f}% (z {v[1]:+.1f})" if v[1] is not None else f"{100 * v[0]:+.2f}%"
        sound = all((z or 0) >= -1 for z in (c["z"], s26[1], t["z"]))
        print(f"| {n} | {fmt(c)} | {c['won']}/{c['of']} | {seas} | {f26(s26)} | {fmt(t)} | {f26(t26)} | "
              f"{'pass' if sound else 'fail'} |")
    print("\n| Rows | n | level_shift (primary) | 2026 | base_up_lean | 2026 |\n|---|---|---|---|---|---|")
    for sn, m in subs.items():
        a = RB.compare(A["y"], today, V["level_shift (primary)"], A["season"], cl, m)
        b = RB.compare(A["y"], today, V["base_up_lean"], A["season"], cl, m)
        s = lambda c: "n/a" if c is None or 2026 not in c["seasons"] else f"{100 * c['seasons'][2026][0]:+.2f}% (z {c['seasons'][2026][1]:+.1f})"
        print(f"| {sn} | {a['n'] if a else 0} | {fmt(a)} | {s(a)} | {fmt(b)} | {s(b)} |")
    # calibration after the primary, and the size of the move
    B = dict(A)
    B["served"] = V["level_shift (primary)"]
    print("\nShare scored above the number, today -> primary:")
    for name, m in (("all", np.ones(len(u), bool)), ("served under 4", A["served"] < 4), ("top 24", top24),
                    ("top 12", top12), ("top 24, 2026", top24 & (A["season"] == 2026))):
        a, b = G.bias_row(A, m), G.bias_row(B, m)
        print(f"| {name} | {a['n']} | {100 * a['above']:.1f}% (z {a['z_above']:+.1f}) | {100 * b['above']:.1f}% (z {b['z_above']:+.1f}) | "
              f"median miss {a['median']:+.2f} -> {b['median']:+.2f} |")
    persistence(A)
    d = V["level_shift (primary)"] - today
    print("move: mean |d|", round(float(np.abs(d).mean()), 3), "top24 mean d", round(float(d[top24].mean()), 3),
          "under-4 mean d", round(float(d[A["served"] < 4].mean()), 3), "max", round(float(d.max()), 2), "min", round(float(d.min()), 2))
    last = A["season"] * 100 + A["week"] == (A["season"] * 100 + A["week"]).max()
    tr = np.ones(len(u), bool)
    print("table on every graded row (E4):", [(round(a, 2), round(b, 2)) for a, b in table(A["e4"], A["y"])],
          "constant", round(float(np.median(A["y"] - A["e4"])), 3))
