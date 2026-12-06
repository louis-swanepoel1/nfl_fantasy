"""Scores cand_refit.py's variants: E4 rebuilt from each variant's refitted members, + the walk-forward median shift
(champcheck.shift), against the base refit (same schedule; the paired comparison) and against the champion; the
partial-dependence slope (implied 10 -> 30) of each; and the live Week-13 pair.

    .cache/venv/bin/python scripts/dev/bakeoff/lines/cand_eval.py WR base lines_free qb ...
"""
from __future__ import annotations

import json
import sys

import numpy as np

import adopt as A
import common as C
from bands import TOP

LIVE_SHIFT = {"WR": -0.125}     # ship - E4 on the saved live numbers (McConkey 7.55 vs 7.68, Douglas 9.10 vs 9.22)
PAIR = {"11635": "McConkey", "13296": "Douglas"}


def main(pos, variants):
    import champcheck as CC
    I, M, S = C.load(pos)
    R = {v: dict(np.load(C.CACHE / f"refit_{pos}_{v}.npz")) for v in variants}
    E = {}
    for v, z in R.items():
        e4 = (z["L2"] + z["M1"]) / 2
        E[v] = CC.shift(M, e4)
        E[v + "_unshifted"] = e4
    k = C.base_mask(M, S, ["champ", "ship"])
    for v in variants:
        k &= ~np.isnan(E[v])
    print(f"### Refit candidates at {pos} (4-week block refits, rows {int(k.sum())})\n")
    print("Base refit (4-week L2) against the shipped E4+s (weekly L2): "
          f"{C.fmt_c(C.cmp(M, S['ship'], E['base'], k))}\n")
    print("Each variant's E4+s against the base refit's E4+s (paired, identical fits schedule):\n")
    print(A.header(pos))
    for v in variants:
        print(A.row(v, A.evaluate(M, pos, E["base"], E[v], k), pos))
    print("\nAgainst the champion:\n")
    print(A.header(pos))
    for v in variants:
        print(A.row(v, A.evaluate(M, pos, S["champ"], E[v], k), pos))
    st = C.top_n(M, S["champ"], TOP[pos], k)
    print("\nPartial dependence, implied 10 -> 30, points per point (all rows / starters):\n")
    print("| Variant | L2 | M1 | E4 |")
    print("|---|---|---|---|")
    for v, z in R.items():
        if "L2_10" not in z:
            continue
        sl = lambda a, b, m: float(np.mean((a - b)[m])) / 20
        e30, e10 = (z["L2_30"] + z["M1_30"]) / 2, (z["L2_10"] + z["M1_10"]) / 2
        print(f"| {v} | {sl(z['L2_30'], z['L2_10'], k):+.3f} / {sl(z['L2_30'], z['L2_10'], st):+.3f} | "
              f"{sl(z['M1_30'], z['M1_10'], k):+.3f} / {sl(z['M1_30'], z['M1_10'], st):+.3f} | "
              f"{sl(e30, e10, k):+.3f} / {sl(e30, e10, st):+.3f} |")
    print("\nLive Week 13 (fitted as of 2026 Week 13; E4 + the live shift):\n")
    print("| Variant | " + " | ".join(f"{n} L2 / M1 / E4+s (L2 line part)" for n in PAIR.values()) + " | gap (McConkey - Douglas) |")
    print("|---|" + "---|" * (len(PAIR) + 1))
    for v in variants:
        lv = json.loads((C.CACHE / f"live_{pos}_{v}.json").read_text())
        cells, vals = [], []
        for sid in PAIR:
            d = lv[sid]
            e = max((d["L2"] + d["M1"]) / 2 + LIVE_SHIFT[pos], 0)
            vals.append(e)
            cells.append(f"{d['L2']:.2f} / {d['M1']:.2f} / {e:.2f} ({d['L2_lines']:+.2f})")
        print(f"| {v} | " + " | ".join(cells) + f" | {vals[0] - vals[1]:+.2f} |")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
