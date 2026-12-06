"""Combinations: a refit variant's change carried onto the shipped number (ship + (variant E4+s - base E4+s), both
from cand_refit.py's identical block refits), alone and with candidate (c)'s champion lean (c_imp, c_sp).
Adoption table against the ship; the live pair from the live refits (+ the live shift) and the saved champion."""
from __future__ import annotations

import json
import sys

import numpy as np

import adopt as A
import common as C
from cand_bc import PAIR, wts
from cand_eval import LIVE_SHIFT


def main(pos, variants):
    import champcheck as CC
    I, M, S = C.load(pos)
    imp, sp = C.col(M, "t_g_implied"), C.col(M, "t_g_spread")
    E = {}
    for v in ["base"] + variants:
        z = np.load(C.CACHE / f"refit_{pos}_{v}.npz")
        E[v] = CC.shift(M, (z["L2"] + z["M1"]) / 2)
    k = C.base_mask(M, S, ["champ", "ship"]) & ~np.isnan(E["base"])
    cands = {}
    live = {v: json.loads((C.CACHE / f"live_{pos}_{v}.json").read_text()) for v in ["base"] + variants}
    lv = {}
    for v in ["ship"] + variants:
        p = S["ship"] if v == "ship" else np.maximum(S["ship"] + E[v] - E["base"], 0)
        name = "ship" if v == "ship" else f"ship+{v}"
        if v != "ship":
            cands[name] = p
        for c in ("c_imp", "c_sp"):
            w = wts(c, imp, sp)
            cands[f"{name} + {c}"] = (1 - w) * p + w * S["champ"]
        for sid, d in PAIR.items():
            src = live["base"] if v == "ship" else live[v]
            e = max((src[sid]["L2"] + src[sid]["M1"]) / 2 + LIVE_SHIFT[pos], 0)
            lv[(name, sid)] = e
            for c in ("c_imp", "c_sp"):
                w = wts(c, np.array([d["imp"]]), np.array([d["sp"]]))[0]
                lv[(f"{name} + {c}", sid)] = (1 - w) * e + w * d["champ"]
    print(f"### Combinations at {pos} against the shipped recipe (rows {int(k.sum())})\n")
    print(A.header(pos).replace("| 2-SE |", "| Live McConkey / Douglas | 2-SE |").replace("|---|---|\n", "|---|---|---|\n", 1)
          if False else A.header(pos))
    for n, p in cands.items():
        print(A.row(n, A.evaluate(M, pos, S["ship"], p, k), pos))
    print("\nLive Week 13 pair:\n")
    print("| Candidate | McConkey | Douglas | gap |")
    print("|---|---|---|---|")
    names = sorted({n for n, _ in lv}, key=lambda n: (n != "ship", n))
    for n in names:
        a, b = lv[(n, "11635")], lv[(n, "13296")]
        print(f"| {n} | {a:.2f} | {b:.2f} | {a - b:+.2f} |")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
