"""blendfix2 round: the audit's fallback leans re-scored on PR 64's served number, for reference only (offline).
lean: on the gap's rows, 0.5 x served + 0.5 x champion (the audit's form), else the served number."""
import sys
import numpy as np
import common2 as C

for pos, gaps in (("WR", ("listed_q", "qb_change")), ("TE", ("qb_change", "listed_q"))):
    I, M, S = C.load(pos)
    k = C.base_mask(M, S)
    print(f"\n### {pos}: fallback leans on PR 64's served number (reference)\n")
    print(C.HEADER)
    for g in gaps:
        a = C.affected(M, g)
        c = np.where(a, 0.5 * S["shipL"] + 0.5 * S["champ"], S["shipL"])
        print(C.row(f"lean on {g} rows", C.evaluate(M, pos, S["shipL"], c, k, a)))
