"""blendrb round: the registered RB fallback leans (reports/blendrb_round.md), on PR 66's served RB number.
  w_lean_st  wind 15+ rows with om_xpts_cq >= 10: the line lean's full weight (0.5) toward own_model
  c_lean     QB-change rows (common2.affected('qb_change'), TE's QB_LEAN rule): the same
Optional base: a candidate series (.npy of an in-model form) to lean on top of. Offline; numpy."""
import sys

import numpy as np

import reg
import common2 as C
import blend_model as BM

LEAN_ROWS = {"w_lean_st": lambda M: C.affected(M, "wind") & (C.col(M, "om_xpts_cq") >= reg.FLOOR),
             "c_lean": lambda M: C.affected(M, "qb_change")}
GAP = {"w_lean_st": "wind", "c_lean": "qb_change"}


def lean_on(M, S, raw, rows):
    """raw: the unleaned number; the line lean everywhere, max(line lean, 0.5) on rows."""
    out = C.lean_series("RB", raw, S["champ"], S["implied"])
    for i in np.where(rows & ~np.isnan(S["champ"]) & ~np.isnan(raw))[0]:
        w = max(BM.lean_weight(float(S["implied"][i]), "RB"), BM.LEAN_MAX)
        out[i] = BM.lean(float(raw[i]), None, float(S["champ"][i]), None, w)[0]
    return out


def series(name, raw=None):
    I, M, S = C.load("RB")
    return lean_on(M, S, S["ship"] if raw is None else raw, LEAN_ROWS[name](M))


if __name__ == "__main__":
    I, M, S = C.load("RB")
    k = C.base_mask(M, S)
    for name in sys.argv[1:]:
        aff = C.affected(M, GAP[name])
        c = series(name)
        print(f"\n### RB {name} (gap rows {GAP[name]}: {int((k & aff).sum())})\n")
        print(C.HEADER)
        print(C.row("control", C.evaluate(M, "RB", S["shipL"], S["shipL"], k, aff)))
        print(C.row(name, C.evaluate(M, "RB", S["shipL"], c, k, aff)))
        np.save(C.OUT / f"cand_RB_{name}.npy", c)
