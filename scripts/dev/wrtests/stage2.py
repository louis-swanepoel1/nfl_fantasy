#!/usr/bin/env python3
"""stage2.py: Stage 2 of reports/constants_inventory.md, the WR starter weight fitted, not chosen
(reports/stage2_wr_starter_weight.md; registry research_wr_fit_tests.jsonl, idea wr_starter_weight_fit). Offline, numpy.

    stage2.py register                       # before any score
    stage2.py frame MAT_DIR WF_DIR A OUT     # OUT/frame_a<A>.npz: the served number of one rebuilt file (fullcheck.served)
    stage2.py score OUT [--record] [--svg FILE]

Weight of a starter's row in WR's median-regression fit = 1 + a (blend_model.STARTER_W = 1 + a); one rebuild of the
walk-forward file per a (fullcheck.py rebuild MAT WF OUT/w<1+a> <1+a>)."""
import math
import sys
from pathlib import Path

import numpy as np

import common as C

IDEA = "wr_starter_weight_fit"
GRID = (0.0, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0)
TEST = (2022, 2023, 2024, 2025, 2026)
POOL = 36
SOUND = "lineup decisions are made on starters, whose rows score above our number"
SPEC = (
    "Stage 2 of reports/constants_inventory.md (owner, 22 Dec 2026: 'Why only compare 1.5 and 2? Should we not "
    "discover our own integer for this'; objective by his option card: 'Starters, pooled as guard'). Form: each WR "
    "row's weight in the median-regression member's fit (train_blend.fit_l2, on top of the ramp weights) is 1 + a for "
    "a starter, 1 otherwise; a starter is a row the Base model's walk-forward number (point-in-time, the champion "
    "series; blend_model.starter_flags, STARTER_TOP 24) ranks in the top 24 WRs of his week, as in the full check "
    "(the training matrix holds that number for every fitted season; the served number exists only from 2021). "
    "Grid: a in {0, 0.25, 0.5, 0.75, 1, 1.5, 2, 3}. One rebuild of the version 18 walk-forward file per a "
    "(fullcheck.py rebuild: weekly refits, E4, the rank member and its learned weight), served as today "
    "(fullcheck.served: constant and level-table shifts, rank recipe, line and QB-change leans, triggered recency). "
    "a = 0 is the control and must be byte-identical to the source file. Rows: graded WR rows 2021-26, identical "
    "across a; top 36 = the rows the control's served number ranks in the top 36 of the week. "
    "NESTED CHOICE (the primary, the only adoptable variant): for each test season S in 2022-26, on the seasons "
    "before S, the candidates are every a whose pooled error over all WR rows is not worse than a = 0 by more than 1 "
    "SE (paired, clustered by team-game, seasons weighted equally; a = 0 always a candidate); a*(S) = the candidate "
    "with the lowest top-36 MAE (seasons weighted equally); a tie to 4 decimals of a point falls to the higher top-36 "
    "pick-right (every pair), then to the smaller a. S is then scored at a*(S); 2021 has no earlier season and is "
    "served at a = 0. Verdict: protocol.verdict on the nested series, read twice: (1) the owner's objective, "
    "per-season gains on the top-36 rows with all WR rows as the targeted guard; (2) pooled, per-season gains on all "
    "WR rows with the top 36 as the targeted rows. A switch-on recommendation needs (1) to adopt, (2) pooled and "
    "2026 z >= -1, and top-36 pick-right not worse (z >= -1). Confirmation: the a chosen on 2021-25 scored on 2026 "
    "alone. Reported for every a: pooled and top-36 MAE % against a = 0 with z, 2026, pick-right on top-24 pairs, "
    "top-36 pairs and top-36 close calls (within 3 points), and the curve as a chart. If the choice is a = 0 in "
    "every season the derived value is 1 (no weighting) and the line closes. Already seen before this registration: "
    "a = 0.5 and a = 1 (the full check: both level on served error). The inventory's continuous form "
    "(1 + a x clip(number / 12, 0, 1)) is not run in this stage.")


def tag(a):
    return f"a{a:g}"


def register():
    import protocol as P
    reg = P.Registry(C.REG)
    if reg.entry(IDEA, "nested") is None:
        reg.register(IDEA, "nested", SPEC, primary=True)
    for a in GRID[1:]:
        if reg.entry(IDEA, tag(a)) is None:
            reg.register(IDEA, tag(a), f"Curve point: the same rebuild at a fixed a = {a:g} (weight {1 + a:g}x) in "
                         "every season. A diagnostic, never adopted.", primary=False)
    print(P.registry_table(C.REG))


def frame(mat, wf, a, out):
    import fullcheck as F
    A = F.served(mat, wf, (1 + a) if a else 0)
    np.savez(Path(out) / f"frame_{tag(a)}.npz", **A)
    F.log(tag(a), "rows", len(A["y"]), "MAE served", round(float(np.abs(A["served"] - A["y"]).mean()), 4))


def svg(rows, path):
    """Top-36 and pooled MAE % against a = 0, one axis, with +-1 SE whiskers. rows: (a, pct36, se36, pct, se)."""
    W, H, L, R, T, B = 640, 340, 56, 150, 44, 44
    xs = [r[0] for r in rows]
    lo = min(min(r[1] - r[2], r[3] - r[4]) for r in rows)
    hi = max(max(r[1] + r[2], r[3] + r[4]) for r in rows)
    pad = 0.08 * (hi - lo or 1)
    lo, hi = min(lo - pad, 0), max(hi + pad, 0)
    X = lambda a: L + (W - L - R) * a / max(xs)  # noqa: E731
    Y = lambda v: T + (H - T - B) * (hi - v) / (hi - lo)  # noqa: E731
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="system-ui,sans-serif" font-size="12">',
         f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
         f'<text x="{L}" y="20" font-size="14" fill="#191919">WR starter weight 1 + a: served error against a = 0</text>',
         f'<text x="{L}" y="36" fill="#666666">% of MAE, + = better; whiskers ±1 SE; rolling origin 2021-26</text>']
    step = 0.05 if hi - lo < 0.5 else 0.1 if hi - lo < 1 else 0.25
    v = math.ceil(lo / step) * step
    while v <= hi + 1e-9:
        zero = abs(v) < 1e-9
        o.append(f'<line x1="{L}" x2="{W - R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="{"#666666" if zero else "#e6e6e6"}" stroke-width="1"/>')
        o.append(f'<text x="{L - 6}" y="{Y(v) + 4:.1f}" text-anchor="end" fill="#666666">{v:+.2f}%</text>')
        v += step
    for a in xs:
        o.append(f'<text x="{X(a):.1f}" y="{H - B + 16}" text-anchor="middle" fill="#666666">{a:g}</text>')
    o.append(f'<text x="{(L + W - R) / 2:.0f}" y="{H - 8}" text-anchor="middle" fill="#666666">a (0 = no weighting, today)</text>')
    for col, name, i, dx in (("#257de0", "Top 36 (objective)", 1, -2), ("#f47230", "All WRs (guard)", 3, 2)):
        pts = " ".join(f"{X(r[0]) + dx:.1f},{Y(r[i]):.1f}" for r in rows)
        for r in rows:
            o.append(f'<line x1="{X(r[0]) + dx:.1f}" x2="{X(r[0]) + dx:.1f}" y1="{Y(r[i] - r[i + 1]):.1f}" y2="{Y(r[i] + r[i + 1]):.1f}" stroke="{col}" stroke-width="1" opacity="0.5"/>')
        o.append(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2"/>')
        for r in rows:
            o.append(f'<circle cx="{X(r[0]) + dx:.1f}" cy="{Y(r[i]):.1f}" r="4" fill="{col}" stroke="#ffffff" stroke-width="2"/>')
        o.append(f'<line x1="{W - R + 12}" x2="{W - R + 30}" y1="{T + 8 + 9 * i}" y2="{T + 8 + 9 * i}" stroke="{col}" stroke-width="2"/>')
        o.append(f'<text x="{W - R + 36}" y="{T + 12 + 9 * i}" fill="#191919">{name}</text>')
    o.append("</svg>")
    Path(path).write_text("\n".join(o) + "\n")


def score(out, record, svg_path):
    import protocol as P
    import wscore as W
    WS, G = W.WS, W.G
    F = {a: dict(np.load(Path(out) / f"frame_{tag(a)}.npz", allow_pickle=True)) for a in GRID}
    A = F[0.0]
    for a in GRID:
        assert list(F[a]["key"]) == list(A["key"]) and np.array_equal(F[a]["y"], A["y"]), a
    y, sea = A["y"], A["season"]
    cl = np.array([f"{s}-{w}-{t}" for s, w, t in zip(sea, A["week"], A["team"])])
    base = A["served"]
    rk = G.rank_in_week(A, base)
    top36, top24 = rk <= POOL, rk <= 24
    c0 = WS.compare(y, base, base.copy(), sea, cl)
    print(f"rows {len(y)}; top 36 rows {int(top36.sum())}; control against itself {c0['pct']:.1e} (MAE {c0['mae_a']:.4f}; "
          f"top 36 {WS.compare(y, base, base.copy(), sea, cl, top36)['mae_a']:.4f})")
    sub = lambda m, k: {n: v[k] for n, v in m.items()}  # noqa: E731

    def picks(b, k=None):
        k = np.ones(len(y), bool) if k is None else k
        Ak = sub(A, k)
        return [W.pick(Ak, base[k], b[k], pool, close) for pool, close in ((24, None), (36, None), (36, 3.0))]

    pc = lambda p: f"{100 * p[1]:.2f}% -> {100 * p[2]:.2f}% (z {p[3]:+.1f})"  # noqa: E731
    s26 = lambda c: f"{100 * c['seasons'][2026][0]:+.2f}% (z {c['seasons'][2026][1]:+.1f})"  # noqa: E731
    reg = P.Registry(C.REG)
    print("\n### The curve (served number against a = 0; + = better)\n\n"
          "| a | Weight | Top 36 MAE | Top 36, 2026 | All WRs MAE | All WRs, 2026 | Seasons won/tied (all) | Top 24 MAE | Pick-right: top-24 pairs | top-36 pairs | top-36 within 3 | 2026 top-36 pairs |\n"
          "|---|---|---|---|---|---|---|---|---|---|---|---|")
    curve = []
    for a in GRID:
        b = F[a]["served"]
        c, t, t24 = WS.compare(y, base, b, sea, cl), WS.compare(y, base, b, sea, cl, top36), WS.compare(y, base, b, sea, cl, top24)
        p, p26 = picks(b), picks(b, sea == 2026)
        se = lambda x: (abs(x["pct"] / x["z"]) if x["z"] else 0.0)  # noqa: E731
        curve.append((a, 100 * t["pct"], 100 * se(t), 100 * c["pct"], 100 * se(c)))
        print(f"| {a:g} | {1 + a:g}x | {WS.cell(t)} | {s26(t)} | {WS.cell(c)} | {s26(c)} | {c['won']}/{c['of']} | {WS.cell(t24)} | "
              f"{pc(p[0])} | {pc(p[1])} | {pc(p[2])} | {pc(p26[1])} |", flush=True)
        if record and a:
            reg.record(IDEA, tag(a), {"top36": {"pct": t["pct"], "z": t["z"]}, "pooled": {"pct": c["pct"], "z": c["z"]},
                                      "pick36": list(p[1]), "summary": f"a {a:g}: top 36 {WS.cell(t)}, all {WS.cell(c)}, top-36 pairs {pc(p[1])}"})
    if svg_path:
        svg(curve, svg_path)

    print("\n### By season (top 36 MAE % / all WRs MAE %)\n\n| a | " + " | ".join(str(s) for s in WS.SEASONS) + " |\n|---|" + "---|" * len(WS.SEASONS))
    for a in GRID[1:]:
        c, t = WS.compare(y, base, F[a]["served"], sea, cl), WS.compare(y, base, F[a]["served"], sea, cl, top36)
        print(f"| {a:g} | " + " | ".join(f"{100 * t['seasons'][s][0]:+.2f} / {100 * c['seasons'][s][0]:+.2f}" for s in WS.SEASONS) + " |")

    print("\n### Nested choice\n\n| Test season | Chosen on | Candidates (pooled z >= -1) | a* | Top-36 MAE there at a* (vs a = 0) | Best three |\n|---|---|---|---|---|---|")
    star = {}
    for S in TEST:
        k = sea < S
        cand = []
        for a in GRID:
            b = F[a]["served"]
            c, t = WS.compare(y, base, b, sea, cl, k), WS.compare(y, base, b, sea, cl, k & top36)
            if a == 0 or (c["z"] is not None and c["z"] >= -1):
                cand.append((round(t["mae_b"], 4), a, t))
        best = min(x[0] for x in cand)
        tied = [x for x in cand if x[0] == best]
        if len(tied) > 1:
            tied.sort(key=lambda x: (-picks(F[x[1]]["served"], k)[1][2], x[1]))
        star[S] = tied[0][1]
        ru = sorted(cand, key=lambda x: x[:2])[:3]
        print(f"| {S} | {min(sea)}-{S - 1} | {', '.join(f'{x[1]:g}' for x in sorted(cand, key=lambda x: x[1]))} | **{star[S]:g}** | "
              f"{tied[0][0]:.4f} ({WS.cell(tied[0][2])}) | {'; '.join(f'a {x[1]:g}: {x[0]:.4f}' for x in ru)} |")
    nested = base.copy()
    for S, a in star.items():
        nested[sea == S] = F[a]["served"][sea == S]
    c, t = WS.compare(y, base, nested, sea, cl), WS.compare(y, base, nested, sea, cl, top36)
    p = picks(nested)
    tosub = lambda x: {"gain": x["pct"] * x["mae_a"], "se": None, "z": x["z"], "n": x["n"]}  # noqa: E731
    v1 = P.verdict(t["per"], subset=tosub(c), sound=SOUND, registry_entry=reg.entry(IDEA, "nested"))
    v2 = P.verdict(c["per"], subset=tosub(t), sound=SOUND, registry_entry=reg.entry(IDEA, "nested"))
    path = lambda v: v["path"] or ("none: " + "; ".join(v["reasons"] or v["small_win"] or [str(v.get("registry"))]))  # noqa: E731
    print(f"\n### Nested result (each season at the a its earlier seasons chose; 2021 at a = 0)\n\n"
          f"- Top 36 (the objective): {WS.cell(t)}, seasons " + " ".join(f"{100 * t['seasons'][s][0]:+.2f}" for s in WS.SEASONS) +
          f", 2026 {s26(t)}; MAE {t['mae_a']:.4f} -> {t['mae_b']:.4f}\n"
          f"- All WRs (the guard): {WS.cell(c)}, seasons " + " ".join(f"{100 * c['seasons'][s][0]:+.2f}" for s in WS.SEASONS) +
          f", 2026 {s26(c)}, won/tied {c['won']}/{c['of']}; MAE {c['mae_a']:.4f} -> {c['mae_b']:.4f}\n"
          f"- Pick-right: top-24 pairs {pc(p[0])}; top-36 pairs {pc(p[1])}; top-36 within 3 {pc(p[2])}\n"
          f"- protocol.verdict, objective reading (top 36, all WRs as guard): adopt {v1['adopt']}, path {path(v1)}, expected realised {100 * (v1.get('expected_realised') or 0):+.3f}%\n"
          f"- protocol.verdict, pooled reading (all WRs, top 36 targeted): adopt {v2['adopt']}, path {path(v2)}, expected realised {100 * (v2.get('expected_realised') or 0):+.3f}%")
    a26 = star[2026]
    b = F[a26]["served"]
    c6, t6, p6 = WS.compare(y, base, b, sea, cl), WS.compare(y, base, b, sea, cl, top36), picks(b, sea == 2026)
    print(f"- 2026 confirmation (a chosen on 2021-25 = {a26:g}): top 36 {s26(t6)}, all WRs {s26(c6)}, top-36 pairs {pc(p6[1])}, top-36 within 3 {pc(p6[2])}")
    if record:
        reg.record(IDEA, "nested", {"a_star": {str(k): x for k, x in star.items()}, "top36": {"pct": t["pct"], "z": t["z"]},
                                    "pooled": {"pct": c["pct"], "z": c["z"]}, "path_objective": v1["path"], "path_pooled": v2["path"],
                                    "summary": f"nested a* {star}: top 36 {WS.cell(t)}, all {WS.cell(c)}, top-36 pairs {pc(p[1])}"})


if __name__ == "__main__":
    a = [x for i, x in enumerate(sys.argv[1:], 1) if not x.startswith("--") and sys.argv[i - 1] != "--svg"]
    if a[0] == "register":
        register()
    elif a[0] == "frame":
        frame(a[1], a[2], float(a[3]), a[4])
    elif a[0] == "score":
        score(a[1], "--record" in sys.argv, sys.argv[sys.argv.index("--svg") + 1] if "--svg" in sys.argv else None)
