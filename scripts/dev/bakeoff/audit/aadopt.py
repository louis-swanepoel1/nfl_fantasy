"""Adoption table for a candidate against a base on given targeted rows (offline; numpy). CLAUDE.md "How a change
is adopted": 2-SE path (pooled z > 2, gain >= 0.5%, 4 of 6 seasons won or tied at z >= -1, 2026 not worse) and the
sound-and-not-harmful path (pooled, 2026 and targeted-rows z all >= -1). Top N a week: the union of each week's top N
by the base and by the candidate. The no-change control (base against itself) must score exactly 0."""
from __future__ import annotations

import acommon as A

TOPS = {"WR": (12, 24), "RB": (12, 24), "TE": (6, 12)}


def evaluate(M, pos, base, cand, k, targeted):
    full = A.cmp(M, base, cand, k)
    tg = A.cmp(M, base, cand, k & targeted)
    res = {"pooled": full, "targeted": tg}
    for n in TOPS[pos]:
        u = A.top_n(M, base, n, k) | A.top_n(M, cand, n, k)
        res[f"top{n}"] = A.cmp(M, base, cand, u)
        res[f"top{n}_targeted"] = A.cmp(M, base, cand, u & targeted)
    s26 = full["seasons"].get(2026, {})
    res["two_se"] = bool(full["z"] and full["z"] > 2 and full["pct"] >= 0.005 and full["won_or_tied"] >= 4
                         and s26.get("gain", -1) >= 0)
    res["sound"] = bool(full["z"] is not None and full["z"] >= -1 and (s26.get("z") or 0) >= -1
                        and (tg.get("z") or 0) >= -1)
    res["season_pct"] = {s: full["seasons"][s]["pct"] for s in full["seasons"]}
    return res


def header(pos):
    t = " | ".join(f"Top {n} a week" for n in TOPS[pos])
    return (f"| Candidate vs base | Pooled | Seasons | 2021..2026 % | 2026 | Targeted rows | {t} | Targeted starters | "
            "2-SE | Sound |\n|---|---|---|---|---|---|" + "---|" * len(TOPS[pos]) + "---|---|---|")


def row(name, r, pos):
    f = r["pooled"]
    if not f.get("n"):
        return f"| {name} | n 0 |"
    s26 = f["seasons"].get(2026, {})
    seas = " ".join(f"{100 * v:+.2f}" for v in r["season_pct"].values())
    tops = " | ".join(A.fmt_c(r[f"top{n}"]) for n in TOPS[pos])
    big = TOPS[pos][1]
    return (f"| {name} | {A.fmt_c(f)} | {f['won_or_tied']}/{len(f['seasons'])} | {seas} | "
            f"{100 * s26.get('pct', 0):+.2f}% (z {s26.get('z') or 0:+.1f}) | {A.fmt_c(r['targeted'])} | {tops} | "
            f"{A.fmt_c(r[f'top{big}_targeted'])} | {'pass' if r['two_se'] else 'fail'} | "
            f"{'pass' if r['sound'] else 'fail'} |")
