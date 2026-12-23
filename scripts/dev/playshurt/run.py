"""Plays-hurt discount: the scores (registered in reg.py before this ran). Research only (numpy).

    python scripts/dev/playshurt/run.py <out folder> [--record]        (frame.json from frame.py)
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from frame import SKILL, in_scope  # noqa: E402

RNG = np.random.default_rng(20261223)
K = 300.0
MIN_LISTED = 100
CLIP = 0.30
VARIANTS = ("line_cells", "pooled", "line_level", "by_pos", "body", "dnp_only")


def wmed(v, a):
    """The factor c minimising sum |c v - a|: the v-weighted median of a / v."""
    x = a / v
    o = np.argsort(x, kind="stable")
    c = np.cumsum(v[o])
    return float(x[o][np.searchsorted(c, 0.5 * c[-1])])


def line(r):
    return {"full": "FULL", "dnp": "DNP"}.get(r["prac"], "LIMITED")


def key(r, variant):
    if variant in ("line_cells", "dnp_only"):
        return line(r)
    if variant == "line_level":
        return (line(r), bool(r.get("st")))
    if variant == "by_pos":
        return r["pos"]
    if variant == "body":
        return r["body"]
    return "all"


def walk(A, variant):
    """d for every row (0 unless listed and in scope), fitted on rows of earlier (season, week)s."""
    by = defaultdict(list)
    for i, r in enumerate(A):
        by[(r["s"], r["w"])].append(i)
    d = np.zeros(len(A))
    tv, ta, tl, tk = [], [], [], []          # played rows with a Blend number of 1+: number, scored, listed, cell key
    tables = {}
    for wk in sorted(by):
        if sum(tl) >= MIN_LISTED:
            v, a, L = np.array(tv), np.array(ta), np.array(tl, bool)
            ref = wmed(v[~L], a[~L])
            pooled = ref - wmed(v[L], a[L])
            tab = {}
            cells = defaultdict(list)
            for j in np.where(L)[0]:
                cells[tk[j]].append(j)
                if variant == "line_level":
                    cells[tk[j][0]].append(j)
            base = {}
            if variant == "line_level":      # the line cell first (shrunk to pooled), then its level split shrunk to it
                for c, js in cells.items():
                    if not isinstance(c, tuple):
                        base[c] = (len(js) * (ref - wmed(v[js], a[js])) + K * pooled) / (len(js) + K)
            for c, js in cells.items():
                if variant == "line_level" and not isinstance(c, tuple):
                    continue
                to = base.get(c[0], pooled) if variant == "line_level" else pooled
                raw = pooled if variant == "pooled" else ref - wmed(v[js], a[js])
                tab[c] = float(np.clip((len(js) * raw + K * to) / (len(js) + K), 0.0, CLIP))
            if variant == "dnp_only":
                tab = {c: (x if c == "DNP" else 0.0) for c, x in tab.items()}
            tables[wk] = {"ref": ref, "pooled": pooled, "d": {str(c): round(x, 4) for c, x in tab.items()},
                          "n": {str(c): len(js) for c, js in cells.items()}}
            fallback = float(np.clip(pooled, 0.0, CLIP)) if variant not in ("dnp_only",) else 0.0
            for i in by[wk]:
                r = A[i]
                if in_scope(r) and r["listed"]:
                    d[i] = tab.get(key(r, variant), fallback)
        for i in by[wk]:
            r = A[i]
            if r["y"] and r.get("u") is not None and r["vs"] >= 1.0 and not r.get("imp"):
                tv.append(r["vs"]); ta.append(r["a"]); tl.append(bool(in_scope(r) and r["listed"])); tk.append(key(r, variant))
    return d, tables


def boot(dv, cl):
    ids = {}
    ix = np.array([ids.setdefault(c, len(ids)) for c in cl], dtype=int)
    if len(dv) < 20 or len(ids) < 10:
        return {"n": int(len(dv)), "mean": float(dv.mean()) if len(dv) else 0.0, "z": None}
    s = np.bincount(ix, weights=dv, minlength=len(ids))
    n = np.bincount(ix, minlength=len(ids)).astype(float)
    dr = RNG.integers(0, len(ids), (1000, len(ids)))
    sd = float((s[dr].sum(1) / n[dr].sum(1)).std())
    return {"n": int(len(dv)), "mean": float(dv.mean()), "z": float(dv.mean() / sd) if sd > 0 else 0.0}


def legs(rs, gain):
    cl = [(r["s"], r["w"], r["team"]) for r in rs]
    m = {"pooled": np.ones(len(rs), bool)}
    for s in range(2021, 2027):
        m[str(s)] = np.array([r["s"] == s for r in rs])
    m["listed"] = np.array([bool(r["listed"]) for r in rs])
    m["unlisted"] = ~m["listed"]
    m["starter"] = np.array([bool(r.get("st")) for r in rs])
    m["starter_listed"] = m["starter"] & m["listed"]
    m["listed_2026"] = m["listed"] & m["2026"]
    for p in SKILL:
        m[p] = np.array([r["pos"] == p for r in rs])
    return {k: boot(gain[x], [c for c, t in zip(cl, x) if t]) for k, x in m.items()}


def main():
    outp = Path(sys.argv[1])
    A = json.loads((outp / "frame.json").read_text())
    S = [i for i, r in enumerate(A) if in_scope(r)]
    rs = [A[i] for i in S]
    p = np.array([r["p"] for r in rs]); q = np.array([r["q"] for r in rs])
    v = np.array([r["vs"] for r in rs]); a = np.array([r["a"] for r in rs])
    listed = np.array([bool(r["listed"]) for r in rs])
    played = np.array([bool(r["y"]) and r.get("u") is not None for r in rs])
    e0 = np.abs(p * v - a)
    res = {}
    for variant in VARIANTS:
        d_all, tables = walk(A, variant)
        d = d_all[S]
        vd = v * (1 - d)
        arms = {"recal": np.abs(q * v - a), "discount": np.abs(p * vd - a), "pair": np.abs(q * vd - a)}
        last = tables[max(tables)]
        out = {"rows": len(rs), "mae_today": float(e0.mean()), "last_table": last,
               "d_mean_listed": float(d[listed].mean()), "rows_discounted": int((d > 0).sum())}
        print(f"\n== {variant}: latest d {last['d']} (pooled {last['pooled']:+.3f}, ref {last['ref']:.3f}, n {last['n']}); mean d on listed {out['d_mean_listed']:.3f}")
        for nm, e in arms.items():
            L = legs(rs, e0 - e)
            out[nm] = {"mae": float(e.mean()), "pct": float(100 * (e0 - e).mean() / e0.mean()), "legs": L}
            print(f"  {nm:9s} MAE {e0.mean():.4f} -> {e.mean():.4f} ({out[nm]['pct']:+.2f}%)  " +
                  "  ".join(f"{k} {x['mean']:+.4f} (z {x['z']:+.1f})" for k, x in L.items() if x["z"] is not None))
        # the pair against the recalibration alone (what the discount adds on top), and the discount's own leg
        L = legs(rs, arms["recal"] - arms["pair"])
        out["pair_vs_recal"] = L
        print("  pair vs recal  " + "  ".join(f"{k} {x['mean']:+.4f} (z {x['z']:+.1f})" for k, x in L.items() if x["z"] is not None))
        k = listed & played
        own = [r for r, t in zip(rs, k) if t]
        g = (np.abs(v - a) - np.abs(vd - a))[k]
        L = legs(own, g)
        ab0, ab1 = float((a[k] > v[k]).mean()), float((a[k] > vd[k]).mean())
        ks = k & np.array([bool(r.get("st")) for r in rs])
        out["own_leg"] = {"legs": L, "above_before": ab0, "above_after": ab1,
                          "starter_above_before": float((a[ks] > v[ks]).mean()), "starter_above_after": float((a[ks] > vd[ks]).mean())}
        print(f"  own leg (listed, played; |v - a| - |v(1-d) - a|): scored above the number {100 * ab0:.1f}% -> {100 * ab1:.1f}% "
              f"(starter-level {100 * out['own_leg']['starter_above_before']:.1f}% -> {100 * out['own_leg']['starter_above_after']:.1f}%)  " +
              "  ".join(f"{k2} {x['mean']:+.4f} (z {x['z']:+.1f})" for k2, x in L.items() if x["z"] is not None and k2 not in ("listed", "unlisted", "starter_listed")))
        res[variant] = out
        if variant == "line_cells":
            (outp / "tables.json").write_text(json.dumps({f"{k[0]}|{k[1]}": t for k, t in tables.items()}))
    (outp / "scores.json").write_text(json.dumps(res, indent=1))
    if "--record" in sys.argv:
        import protocol
        from reg import REG
        R = protocol.Registry(REG)
        for variant, x in res.items():
            R.record("plays_hurt", variant, x)


if __name__ == "__main__":
    main()
