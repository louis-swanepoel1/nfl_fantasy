"""Q6: shipped recipe vs the champion by QB situation (offline; numpy). Same layout as bands.py.

Subsets (point-in-time): own_views' QB-change event without om_qchg (not in the store): om_newqb == 1 or
|qb_good_delta| >= 0.08; an upgrade / downgrade (qb_good_delta >= +0.08 / <= -0.08); q_swap (the expected QB is not
the last game's passer because the week's report rules that one out); any starter differing from the QBs behind
the recent numbers (qb_good_delta != 0); terciles of the expected starter's quality index (qb_good; cut points
from all rows of the position)."""
from __future__ import annotations

import sys

import numpy as np

import common as C
import qbctx
from bands import TOP, table


def groups(M):
    q = qbctx.qb_columns(M)
    d, g = q["qb_good_delta"], q["qb_good"]
    t1, t2 = np.nanpercentile(g, [100 / 3, 200 / 3])
    return {"QB situation": [
        ("QB-change event", (q["om_newqb"] == 1) | (np.abs(d) >= 0.08)),
        ("new starter (om_newqb)", q["om_newqb"] == 1),
        ("upgrade (delta >= +0.08)", d >= 0.08), ("downgrade (delta <= -0.08)", d <= -0.08),
        ("starter differs from recent QBs (delta != 0)", d != 0), ("same QB (delta == 0)", d == 0),
        ("q_swap (report rules out last passer)", q["q_swap"] == 1)],
        "Expected starter's quality (qb_good terciles)": [
        (f"low (< {t1:+.3f})", g < t1), (f"mid", (g >= t1) & (g < t2)), (f"high (>= {t2:+.3f})", g >= t2),
        ("no value", np.isnan(g))]}


def main(pos, extra=()):
    I, M, S = C.load(pos)
    series = ["ship"] + list(extra)
    k = C.base_mask(M, S, ["champ"] + series)
    st = C.top_n(M, S["champ"], TOP[pos], k)
    print(f"### {pos}: shipped recipe vs champion by QB situation\n")
    for g, gr in groups(M).items():
        print(table(M, S, k, gr, series, f"{pos} {g}, all rows"), "\n")
        print(table(M, S, st, gr, series, f"{pos} {g}, starters (top {TOP[pos]} a week by champion)"), "\n")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
