"""blendrb round: the wired candidates' numbers at full precision (pct to 0.001%, z to 0.01), for the selection."""
import sys

import numpy as np

import reg
import common2 as C
import eval2

I, M, S = C.load("RB")
k = C.base_mask(M, S)
for spec in sys.argv[1:]:
    gap, v = spec.split(":")
    aff = C.affected(M, eval2.GAP_ROWS[gap])
    c = np.load(C.OUT / f"cand_RB_{v}.npy")
    r = C.evaluate(M, "RB", S["shipL"], c, k, aff)
    f = lambda d: f"{100 * d.get('pct', 0):+.3f}% z {d.get('z') or 0:+.2f}"  # noqa: E731
    print(f"{v:14s} pooled {f(r['pooled'])} | 2026 {f(r['pooled']['seasons'][2026])} | rows {f(r['targeted'])} | "
          f"starters {f(r['targeted_st'])} | sound {r['sound']}")
