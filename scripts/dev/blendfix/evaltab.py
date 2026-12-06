"""blendfix round: adoption tables for the line lean (part A) and the expected-starter quality inputs (part B)
(offline; numpy). reports/blendfix_round.md.

    .cache/venv/bin/python scripts/dev/blendfix/evaltab.py A [RB WR TE]           # the lean on the stored ship
    .cache/venv/bin/python scripts/dev/blendfix/evaltab.py e2e [RB WR TE]         # the lean through the scorer
    .cache/venv/bin/python scripts/dev/blendfix/evaltab.py B WR [WF_DIR MAT_DIR]  # part B and A+B (WR, TE)

Series:
  ship      the shipped this-week number (train_blend.stored_numbers: the exports reproduce it to 1e-12, parity)
  A         ship with blend_model's own line lean: BM.lean(ship, ., champion, ., BM.lean_weight(implied, pos)),
            the function the live build calls (blend_live.finish -> Blend.from_members)
  B         the refitted members' recipe (train_blend extend on the matrix with the new columns, walk-forward
            file WF_DIR), the shipped recipe otherwise unchanged
  A+B       B with the lean
`e2e` re-scores every 2025-26 week that has an export in .cache/blend/exports through Blend.score(rows,
champ=..., lean=True) (blend_model's scorer, the live build's path) and reports the largest difference from A.

Rows: graded target-season rows (2021-26) where every compared series has a number. Gains are % of the base's MAE,
paired, SE clustered by team-game, seasons weighted equally (bake-off score.compare); a no-change control is
printed first and must be exactly 0. Subsets: extreme-line rows (implied <= 16 or > 27, or |spread| >= 7), each
week's top 12 / top 24 (union of the two series' top N), starters (top 24 WR / 12 RB and TE a week by the
champion) with a low-tercile expected starter (qb_good, cut on all rows of the position)."""
from __future__ import annotations

import gzip
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LINES = ROOT / "scripts" / "dev" / "bakeoff" / "lines"
sys.path.insert(0, str(LINES))

import common as C  # noqa: E402  (also puts scripts/ and the bake-off on the path)
import blend_model as BM  # noqa: E402
from bands import extreme  # noqa: E402

TOPS = (12, 24)
STARTERS = {"WR": 24, "RB": 12, "TE": 12}


def legacy_col(M, c):
    j = list(M.legacy).index(c)
    return M.L[:, j].astype(float)


def lean_series(pos, ship, champ, implied):
    """The lean through blend_model's own functions, row by row (champion mean not needed for the median)."""
    out = ship.copy()
    for i in range(len(ship)):
        if np.isnan(ship[i]) or np.isnan(champ[i]):
            continue
        w = BM.lean_weight(None if np.isnan(implied[i]) else float(implied[i]), pos)
        out[i] = BM.lean(float(ship[i]), None, float(champ[i]), None, w)[0]
    return out


def qb_low_starters(M, S, k, pos):
    import qbctx
    g = qbctx.qb_columns(M)["qb_good"]
    t1 = np.nanpercentile(g[k], 100 / 3)
    st = C.top_n(M, S["champ"], STARTERS[pos], k)
    return st & (g < t1), float(t1)


def evaluate(M, base, cand, k, sets):
    full = C.cmp(M, base, cand, k)
    res = {"pooled": full}
    for name, m in sets.items():
        res[name] = C.cmp(M, base, cand, k & m)
    for n in TOPS:
        u = C.top_n(M, base, n, k) | C.top_n(M, cand, n, k)
        res[f"top{n}"] = C.cmp(M, base, cand, u)
    return res


def sound(res, target):
    f = res["pooled"]
    s26 = f["seasons"].get(2026, {})
    t = res[target]
    return bool(f.get("z") is not None and f["z"] >= -1 and (s26.get("z") or 0) >= -1 and (t.get("z") or 0) >= -1)


def two_se(res):
    f = res["pooled"]
    s26 = f["seasons"].get(2026, {})
    return bool(f.get("z") and f["z"] > 2 and f["pct"] >= 0.005 and f["won_or_tied"] >= 4 and s26.get("gain", -1) >= 0)


def header():
    return ("| Candidate (vs base) | Pooled | Seasons won/tied | 2021 .. 2026 % | 2026 | Extreme-line rows | "
            "Low-QB-tercile starters | Top 12 | Top 24 | 2-SE | Sound (target) |\n"
            "|---|---|---|---|---|---|---|---|---|---|---|")


def row(name, r, target):
    f = r["pooled"]
    s26 = f["seasons"].get(2026, {})
    seas = " ".join(f"{100 * d['pct']:+.2f}" for d in f["seasons"].values())
    return (f"| {name} | {C.fmt_c(f)} | {f['won_or_tied']}/{len(f['seasons'])} | {seas} | "
            f"{100 * s26.get('pct', 0):+.2f}% (z {s26.get('z') or 0:+.1f}) | {C.fmt_c(r['extreme'])} "
            f"(n {r['extreme']['n']}) | {C.fmt_c(r['qb_low'])} (n {r['qb_low'].get('n', 0)}) | {C.fmt_c(r['top12'])} | "
            f"{C.fmt_c(r['top24'])} | {'pass' if two_se(r) else 'fail'} | "
            f"{'pass' if sound(r, target) else 'fail'} ({target}) |")


def part_a(positions):
    out = {}
    for pos in positions:
        I, M, S = C.load(pos)
        imp = legacy_col(M, "implied")
        k = C.base_mask(M, S, ["champ", "ship"])
        A = lean_series(pos, S["ship"], S["champ"], imp)
        ql, t1 = qb_low_starters(M, S, k, pos)
        sets = {"extreme": extreme(M), "qb_low": ql}
        w = np.array([BM.lean_weight(v, pos) for v in imp])
        print(f"\n### {pos}: part A (line lean) against the shipped number, rows {int(k.sum())}\n")
        print(f"Rows with w > 0: {int((k & (w > 0)).sum())} ({100 * (k & (w > 0)).sum() / k.sum():.1f}%), w = 0.5: "
              f"{int((k & (w >= 0.5)).sum())}; low-QB tercile cut qb_good < {t1:+.3f}\n")
        print(header())
        rc = evaluate(M, S["ship"], S["ship"], k, sets)
        print(row("control (ship vs ship)", rc, "extreme"))
        ra = evaluate(M, S["ship"], A, k, sets)
        print(row("A: ship + lean", ra, "extreme"))
        rch = evaluate(M, S["champ"], A, k, sets)
        print(row("A against the champion", rch, "extreme"))
        rs = evaluate(M, S["champ"], S["ship"], k, sets)
        print(row("ship against the champion", rs, "extreme"))
        out[pos] = {"control": rc["pooled"]["gain"], "A": ra}
        np.save(C.CACHE.parent / "blendfix" / f"A_{pos}.npy", A) if (C.CACHE.parent / "blendfix").exists() else None
    return out


def e2e(positions):
    """The 2025-26 weeks with an export on disk, through Blend.score(..., lean=True)."""
    import train_blend as TB
    exports = ROOT / ".cache" / "blend" / "exports"
    for pos in positions:
        I, M, S = C.load(pos)
        TBI = TB.Inputs(pos, root=C.MAT)
        imp = legacy_col(M, "implied")
        A = lean_series(pos, S["ship"], S["champ"], imp)
        cm = S.get("champ_mean")
        worst, n, nl = 0.0, 0, 0
        for f in sorted(exports.glob(f"blend_{pos}_*.json.gz")):
            s, w = (int(x) for x in f.name[:-8].split("_")[2:4])
            idx = np.where(M.test(s, w))[0]
            if not len(idx):
                continue
            exp = json.loads(gzip.decompress(f.read_bytes()))
            model = BM.load(exp, build=(s, w))
            rows = TB.hist_rows(TBI, idx)
            champ = {r["pid"]: (float(S["champ"][i]), float(cm[i]) if cm is not None else float(S["champ"][i]))
                     for r, i in zip(rows, idx) if not np.isnan(S["champ"][i])}
            sc = model.score(rows, champ=champ, lean=True)
            for r, i in zip(rows, idx):
                v = sc[r["pid"]]["median"]
                if v is None or np.isnan(A[i]):
                    continue
                n += 1
                nl += sc[r["pid"]]["lean"] > 0
                worst = max(worst, abs(v - A[i]))
        print(f"{pos}: {n} rows re-scored through Blend.score(lean=True) ({nl} leaned); largest |scorer - A| = "
              f"{worst:.2e}")


def part_b(pos, wf_dir, mat_dir):
    """B and A+B against the ship and against A, on rows where both walk-forward files have a number."""
    import champcheck as CC
    import train_blend as TB
    I, M, S = C.load(pos)
    J = TB.Inputs(pos, root=mat_dir, wf_dir=wf_dir)
    N = J.M
    key_old = {(a, b, c): i for i, (a, b, c) in enumerate(zip(M.season, M.week, M.pid))}
    idx = np.array([key_old.get((a, b, c), -1) for a, b, c in zip(N.season, N.week, N.pid)])
    assert (idx >= 0).all() and len(set(idx.tolist())) == M.n == N.n, "matrices' rows differ"
    assert (idx == np.arange(M.n)).all(), "matrices' row order differs"
    ser = {"WR": "E4"}.get(pos)
    if pos == "WR":
        B = CC.shift(N, J.wf("E4"))
    else:
        rk = J.ranks()
        has = ~np.isnan(rk[0][:, rk[1].index("ecr_wk_l")])
        B = np.where(has, CC.shift(N, J.wf("R3")), CC.shift(N, J.wf("E6")))
    imp = legacy_col(M, "implied")
    A = lean_series(pos, S["ship"], S["champ"], imp)
    AB = lean_series(pos, B, S["champ"], imp)
    k = C.base_mask(M, S, ["champ", "ship"]) & ~np.isnan(B)
    ql, t1 = qb_low_starters(M, S, k, pos)
    sets = {"extreme": extreme(M), "qb_low": ql}
    print(f"\n### {pos}: part B (expected-starter quality inputs) and A+B, rows {int(k.sum())}\n")
    print(header())
    print(row("control (ship vs ship)", evaluate(M, S["ship"], S["ship"], k, sets), "qb_low"))
    rb = evaluate(M, S["ship"], B, k, sets)
    print(row("B: refit with the QB inputs", rb, "qb_low"))
    rab = evaluate(M, S["ship"], AB, k, sets)
    print(row("A+B against the ship", rab, "extreme"))
    rab2 = evaluate(M, A, AB, k, sets)
    print(row("A+B against A (B's increment)", rab2, "qb_low"))
    print(row("B against the champion", evaluate(M, S["champ"], B, k, sets), "qb_low"))
    print(row("A+B against the champion", evaluate(M, S["champ"], AB, k, sets), "qb_low"))
    return {"B": rb, "AB": rab, "AB_vs_A": rab2}


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "A":
        part_a(sys.argv[2:] or ["WR", "RB", "TE"])
    elif cmd == "e2e":
        e2e(sys.argv[2:] or ["WR", "RB", "TE"])
    elif cmd == "B":
        part_b(sys.argv[2], sys.argv[3], sys.argv[4])
