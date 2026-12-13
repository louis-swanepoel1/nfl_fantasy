"""Return lean, independent full check: is the gain about return men, or would any lean toward the champion gain?
(offline; numpy). reports/return_lean_full_check.md, section 1.

    RC_ROOT=<private tree> RC_MAT=... RC_WF=... python scripts/dev/retcheck/rc_placebo.py WR

1. The champion against the served number, on every row and by return history.
2. The same extra lean given to rows by something other than return history: a flat extra weight on every row, on
   non-returners only, and the return weights shuffled between the players of the same season and week (500 draws):
   the wired lean's pooled gain must sit outside that placebo distribution.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rc_common as RC  # noqa: E402

cmp, fmt = RC.cmp, RC.fmt


def main(pos):
    R = RC.Rows(pos)
    M, k = R.M, R.k
    if "--rank-free" in sys.argv:           # the same tests on the rank-free recipe served on every row
        R.raw = R.later
        k = R.k = k & ~np.isnan(R.raw)
        print("Rank-free recipe on every row:\n")
    if "--from" in sys.argv:                # only the seasons from this one on (the rank member's lighter weight: 2025)
        s0 = int(sys.argv[sys.argv.index("--from") + 1])
        k = R.k = k & (M.season >= s0)
        print(f"Seasons {s0} on:\n")
    off, w0 = R.served(False)
    on, w1 = R.served(True)
    wr = R.w_ret()
    ret, non = k & (R.om_ret >= 1.0), k & ~(R.om_ret > 0)
    print("| Comparison | Every row | om_ret 0 | om_ret 1+ | 2026 |\n|---|---|---|---|---|")
    for name, a, b in (("the champion against the served number (off)", off, R.champ),
                       ("the champion against the unleaned number", R.raw, R.champ),
                       ("the champion against the served number with the return lean (on)", on, R.champ)):
        print(f"| {name} | {fmt(cmp(R, a, b, k))} | {fmt(cmp(R, a, b, non))} | {fmt(cmp(R, a, b, ret))} | {fmt(cmp(R, a, b, k & (M.season == 2026)))} |")
    print()
    real = cmp(R, off, on, k)
    print("| Extra lean toward the champion | Pooled | W/T | 2026 | om_ret 0 rows | om_ret 1+ rows |\n|---|---|---|---|---|---|")

    def line(name, w):
        cand = np.where(w > 0, RC.Rows.lean(R.raw, R.champ, w), R.raw)
        c = cmp(R, off, cand, k)
        s26 = c["seasons"][2026]
        print(f"| {name} | {fmt(c)} | {c['won_or_tied']}/{len(c['seasons'])} | {100 * s26['pct']:+.2f}% (z {s26['z'] or 0:+.1f}) | {fmt(cmp(R, off, cand, non))} | {fmt(cmp(R, off, cand, ret))} |")
        return c
    line("the return lean as wired", w1)
    mw = float(wr[k].mean())
    line(f"a flat weight on every row equal to the return lean's mean weight ({mw:.3f})", np.maximum(w0, mw))
    for c in (0.1, 0.25, 0.5):
        line(f"a flat weight of {c} on every row", np.maximum(w0, c))
    for c in (0.25, 0.5):
        line(f"a flat weight of {c} on non-returners only (om_ret 0)", np.where(R.om_ret > 0, w0, np.maximum(w0, c)))
    line("the return lean on returners and 0.5 on everyone else", np.maximum(w1, np.where(R.om_ret > 0, 0.0, 0.5)))
    rng = np.random.default_rng(20261213)
    groups = {}
    for i in np.where(k)[0]:
        groups.setdefault((int(M.season[i]), int(M.week[i])), []).append(i)
    groups = [np.array(v) for v in groups.values()]
    gains = []
    for _ in range(500):
        w = np.zeros(M.n)
        for g in groups:
            w[g] = wr[rng.permutation(g)]
        w = np.maximum(w0, w)
        cand = np.where(w > 0, RC.Rows.lean(R.raw, R.champ, w), R.raw)
        gains.append(cmp(R, off, cand, k)["pct"])
    gains = np.array(gains)
    print(f"\nShuffled return weights (same season and week, 500 draws): pooled gain mean {100 * gains.mean():+.3f}%, "
          f"SD {100 * gains.std():.3f}, largest {100 * gains.max():+.3f}%; the wired lean {100 * real['pct']:+.3f}% "
          f"({(real['pct'] - gains.mean()) / gains.std():.1f} SD above; draws at or above it: {int((gains >= real['pct']).sum())} of 500).")


if __name__ == "__main__":
    main(sys.argv[1])
