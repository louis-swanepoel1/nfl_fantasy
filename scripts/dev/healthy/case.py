"""Healthy segments: McConkey and similar 2026 cases, as a check only (offline; numpy). Run evaluate.py first.

    .cache/venv/bin/python scripts/dev/healthy/case.py POS VARIANT [VARIANT ...]

Similar cases: 2026 graded rows likely healthy this week with 2+ hurt games in the last 8 and the largest healthy-share
gap, whatever the outcome (chosen by the input, never by the result).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "dev" / "blendfix2"))
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1]))

import common2 as C  # noqa: E402
import research_healthy as H  # noqa: E402
from evaluate import cands  # noqa: E402
from refit import SCRATCH  # noqa: E402

CASE = "00-0039915"   # Ladd McConkey (the owner's case: a check, not a criterion)


def main(pos, names):
    I, M, S = C.load(pos)
    c = cands(pos)
    gap, lh, n8 = (np.array(c[k], float) for k in ("gap_h", "lh", "n_hurt8"))
    full = np.array(__import__("json").loads(__import__("gzip").decompress(
        (SCRATCH / f"cands_{pos}.json.gz").read_bytes()))["cands"]["pit"]["gap_full"], float)
    sv = np.load(SCRATCH / f"cand_{pos}_control.npy")
    alt = {n: np.load(SCRATCH / f"cand_{pos}_{n}.npy") for n in names if (SCRATCH / f"cand_{pos}_{n}.npy").exists()}
    nm = {g["pid"]: g["name"] for g in H.read_games()}
    k = M.graded & (M.season == 2026) & ~np.isnan(sv)
    rows = list(np.where(k & (M.pid == CASE))[0])
    sim = np.where(k & (lh == 1) & (n8 >= 2) & (M.pid != CASE))[0]
    rows += list(sim[np.argsort(-np.abs(gap[sim]))][:6])
    print("| Player | Week | likely healthy | hurt in last 8 | healthy-share gap | snap-load gap | main served | "
          + " | ".join(alt) + " | actual |\n|---|---|---|---|---|---|---|" + "---|" * len(alt) + "---|")
    for i in rows:
        print(f"| {nm.get(str(M.pid[i]), M.pid[i])} | {M.week[i]} | {lh[i]:.0f} | {n8[i]:.0f} | {gap[i]:+.2f} | {full[i]:+.2f} | "
              f"{sv[i]:.2f} | " + " | ".join(f"{a[i]:.2f}" for a in alt.values()) + f" | {M.y[i]:.1f} |")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
