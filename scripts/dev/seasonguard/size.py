#!/usr/bin/env python3
"""size.py: how far RB's served number moves with the split on (reports/season_guard.md, section 4). Offline, numpy,
read-only: the cached paired rows of frames.py (the walk-forward files' own numbers, what a build of that week served
as the value if he plays).

    size.py [SEASON WEEK]     # default 2026 15
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frames as F  # noqa: E402

PAIRS = (("F", "G", "split, seed 1"), ("Fs2", "Gs2", "split, seed 2"), ("Fs3", "Gs3", "split, seed 3"),
         ("F", "Fs2", "no change, a reseed only"))


def line(C, a, b, m):
    x, y_, y = C["served_" + a][m], C["served_" + b][m], C["y"][m]
    d = np.abs(y_ - x)
    return (f"{int(m.sum())} rows; mean |move| {d.mean():.3f}, 90th pct {np.percentile(d, 90):.3f}, largest {d.max():.2f}; "
            f"moved 0.3+ {int((d >= 0.3).sum())}, 0.5+ {int((d >= 0.5).sum())}, 1.0+ {int((d >= 1.0).sum())}; "
            f"MAE {np.abs(x - y).mean():.3f} -> {np.abs(y_ - y).mean():.3f}")


if __name__ == "__main__":
    s, w = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (2026, 15)
    C = F.load()
    wk = (C["season"] == s) & (C["week"] == w)
    for a, b, what in PAIRS:
        print(f"{a} -> {b} ({what})")
        for name, m in (("2021-26", C["season"] > 0), (str(s), C["season"] == s), (f"{s} Week {w}", wk),
                        (f"{s} Week {w}, top 24", wk & (C["top"] > 0))):
            print(f"  {name}: {line(C, a, b, m)}")
