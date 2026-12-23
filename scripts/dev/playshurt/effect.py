"""Plays-hurt discount: the effect table (descriptive, before the registration). Research only (numpy).
Rows that PLAYED, with the Blend's walk-forward number vs (frame.py). For each cell: n, the share scoring above the
number (z against the no-line rows of the same position and level band by a team-game cluster bootstrap), the median
of scored - number, and the multiplicative gap m = the factor c minimising |c x vs - scored| minus 1.

    python scripts/dev/playshurt/effect.py <out folder>
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from frame import SKILL, in_scope  # noqa: E402

RNG = np.random.default_rng(20261223)
GRID = np.arange(0.5, 1.31, 0.01)


def best_c(v, a):
    return float(GRID[np.argmin([np.abs(c * v - a).mean() for c in GRID])])


def cell(r):
    if r["p"] >= 1 and not r["status"]:
        return "no line"
    if not in_scope(r):
        return None
    if not r["listed"]:
        return "unlisted, practice line"
    c = r["cat"]
    return f"{'Questionable' if c == 'questionable' else c.capitalize()}, {r['prac']}"


def stat(rs, ref=None):
    v = np.array([r["vs"] for r in rs])
    a = np.array([r["a"] for r in rs])
    above = (a > v).astype(float)
    out = {"n": len(rs), "above": round(100 * float(above.mean()), 1), "med": round(float(np.median(a - v)), 2),
           "mean": round(float((a - v).mean()), 2), "c": round(best_c(v, a) - 1, 2) if len(rs) >= 50 else None,
           "number": round(float(np.median(v)), 1)}
    cl = {}
    ix = np.array([cl.setdefault((r["s"], r["w"], r["team"]), len(cl)) for r in rs])
    s = np.bincount(ix, weights=above)
    n = np.bincount(ix).astype(float)
    if len(cl) >= 20:
        dr = RNG.integers(0, len(cl), (1000, len(cl)))
        sd = float((s[dr].sum(1) / n[dr].sum(1)).std())
        out["z50"] = round((above.mean() - (ref if ref is not None else 0.5)) / sd, 1)
    return out


def main():
    outp = Path(sys.argv[1])
    A = [r for r in json.loads((outp / "frame.json").read_text()) if r["y"] and r.get("u") is not None and not r.get("res")]
    res = {}

    def show(title, groups):
        print(f"\n## {title}")
        for nm, rs in groups:
            if len(rs) < 30:
                continue
            x = stat(rs)
            res[f"{title}|{nm}"] = x
            print(f"{nm:46s} n {x['n']:5d}  number {x['number']:5.1f}  above {x['above']:5.1f}% (z vs 50 {x.get('z50')})  "
                  f"median {x['med']:+.2f}  mean {x['mean']:+.2f}  factor {x['c']}")

    L = [r for r in A if in_scope(r) and r["listed"]]
    U = [r for r in A if in_scope(r) and not r["listed"]]
    N = [r for r in A if r["p"] >= 1 and not r["status"]]
    cells = sorted({cell(r) for r in A if cell(r)})
    show("by line, all", [(c, [r for r in A if cell(r) == c]) for c in cells])
    show("by line, starter-level", [(c, [r for r in A if cell(r) == c and r.get("st")]) for c in cells])
    show("by line, number 8+", [(c, [r for r in A if cell(r) == c and r["vs"] >= 8]) for c in cells])
    for pos in SKILL:
        show(f"{pos}", [(f"{g} {lv}", [r for r in rs if r["pos"] == pos and (lv == "all" or (r.get("st") if lv == "starter" else not r.get("st")))])
                        for g, rs in (("listed", L), ("unlisted line", U), ("no line", N)) for lv in ("all", "starter", "rest")])
    show("listed by body part", [(b, [r for r in L if r["body"] == b]) for b in sorted({r["body"] for r in L})])
    show("listed starter-level by body part", [(b, [r for r in L if r["body"] == b and r.get("st")]) for b in sorted({r["body"] for r in L})])
    show("listed by season", [(str(s), [r for r in L if r["s"] == s]) for s in range(2021, 2027)])
    show("listed by number band", [(f"{lo}-{hi}", [r for r in L if lo <= r["vs"] < hi]) for lo, hi in ((0, 4), (4, 7), (7, 10), (10, 13), (13, 99))])
    show("no line by number band", [(f"{lo}-{hi}", [r for r in N if lo <= r["vs"] < hi]) for lo, hi in ((0, 4), (4, 7), (7, 10), (10, 13), (13, 99))])
    # already priced? the Base model's number (champ) and the median-regression member (L2, which holds the listing terms)
    print("\n## already priced: listed rows, share above each number (no shift), and the same on no-line rows")
    for nm, rs in (("listed", L), ("listed starter", [r for r in L if r.get("st")]), ("no line", N), ("no line starter", [r for r in N if r.get("st")])):
        o = {}
        for k in ("champ", "l2", "u", "vs"):
            x = [(r[k], r["a"]) for r in rs if r.get(k) is not None]
            v, a = np.array(x).T
            o[k] = [round(100 * float((a > v).mean()), 1), round(float(np.median(a - v)), 2), len(x)]
        res[f"priced|{nm}"] = o
        print(f"{nm:18s}", "  ".join(f"{k} {v[0]}% / {v[1]:+.2f} (n {v[2]})" for k, v in o.items()))
    (outp / "effect.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
