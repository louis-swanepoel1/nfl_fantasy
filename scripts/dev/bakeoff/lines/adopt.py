"""Adoption table for a candidate series against a base (offline; numpy): CLAUDE.md "How a change is adopted".

pooled gain % and z (seasons weighted equally, SE clustered by team-game), seasons won or tied (z >= -1),
2026 gain and z, the targeted rows (extreme lines: implied <= 16 or > 27, or |spread| >= 7), each week's
top N (union of the top N by base and by candidate, as foundation_champion_check), and the paths."""
from __future__ import annotations

import numpy as np

import common as C
from bands import extreme

TOPS = {"WR": (12, 24), "RB": (12, 24), "TE": (6, 12)}


def evaluate(M, pos, base, cand, k):
    full = C.cmp(M, base, cand, k)
    ex = C.cmp(M, base, cand, k & extreme(M))
    res = {"pooled": full, "extreme": ex}
    for n in TOPS[pos]:
        u = C.top_n(M, base, n, k) | C.top_n(M, cand, n, k)
        res[f"top{n}"] = C.cmp(M, base, cand, u)
        res[f"top{n}_extreme"] = C.cmp(M, base, cand, u & extreme(M))
    s26 = full["seasons"].get(2026, {})
    seasons = full["seasons"]
    res["two_se"] = bool(full["z"] and full["z"] > 2 and full["pct"] >= 0.005 and full["won_or_tied"] >= 4
                         and s26.get("gain", -1) >= 0)
    res["sound"] = bool(full["z"] is not None and full["z"] >= -1 and (s26.get("z") or 0) >= -1
                        and (ex["z"] or 0) >= -1)
    res["season_pct"] = {s: seasons[s]["pct"] for s in seasons}
    return res


def row(name, r, pos):
    f = r["pooled"]
    s26 = f["seasons"].get(2026, {})
    seas = " ".join(f"{100 * v:+.2f}" for v in r["season_pct"].values())
    tops = " | ".join(f"{C.fmt_c(r[f'top{n}'])}" for n in TOPS[pos])
    return (f"| {name} | {C.fmt_c(f)} | {f['won_or_tied']}/{len(f['seasons'])} | {seas} | "
            f"{100 * s26.get('pct', 0):+.2f}% (z {s26.get('z') or 0:+.1f}) | {C.fmt_c(r['extreme'])} | {tops} | "
            f"{'pass' if r['two_se'] else 'fail'} | {'pass' if r['sound'] else 'fail'} |")


def header(pos):
    t = " | ".join(f"Top {n} a week" for n in TOPS[pos])
    return (f"| Candidate | Pooled | Seasons | 2021..2026 % | 2026 | Extreme-line rows | {t} | 2-SE | Sound |\n"
            "|---|---|---|---|---|---|" + "---|" * len(TOPS[pos]) + "---|---|")
