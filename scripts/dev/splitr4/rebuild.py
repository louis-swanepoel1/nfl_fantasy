#!/usr/bin/env python3
"""rebuild.py: one position's keyed walk-forward file rebuilt from scratch on a new matrix
(reports/share_split_r4_rebuild.md). Offline, numpy and LightGBM.

    SPLITR4_SEED=1 rebuild.py POS MAT_DIR NEW_WF_DIR OLD_WF_FILE [UNTIL_S UNTIL_W]

WR, TE: dev/blendfix/rebuild_wf.py (train_blend.extend from an empty file with the old file's frozen grid choices).
RB: dev/blendrb/rebuild_rb.py (L2, L3, H1, A4, M1 and H5 refitted week by week; its 2021-24 families hold members
with no exporter). SPLITR4_SEED other than 1 sets the tree member's LightGBM seed (train_blend.fit_m1 fixes 1), for
the seed check; nothing else changes."""
import os
import sys
from pathlib import Path

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_k, "1")
DEV = Path(__file__).resolve().parents[1]
for p in (DEV.parent, DEV / "bakeoff", DEV / "blendfix", DEV / "blendrb"):
    sys.path.insert(0, str(p))

SEED = int(os.environ.get("SPLITR4_SEED", "1"))


def seed_patch(seed):
    import lightgbm as lgb
    real = lgb.train

    def train(params, *a, **k):
        if "seed" in params:
            params = dict(params, seed=seed)
        return real(params, *a, **k)
    lgb.train = train


if __name__ == "__main__":
    a = sys.argv[1:]
    pos, until = a[0], ((int(a[4]), int(a[5])) if len(a) > 5 else None)
    if SEED != 1:
        seed_patch(SEED)
    if pos == "RB":
        import rebuild_rb as RB
        RB.TAG = "splitr4 rebuild" + ("" if SEED == 1 else f" seed {SEED}")
        if os.environ.get("SPLITR4_REFIT"):       # the seed check: only the tree member (and L2, A4 its scorer needs)
            RB.REFIT = tuple(os.environ["SPLITR4_REFIT"].split(","))      # is refitted; the rest is the seed-1 file's
        RB.main(a[1], a[2], a[3], until)
    else:
        import rebuild_wf as RW
        RW.main(pos, a[1], a[2], a[3], until)
