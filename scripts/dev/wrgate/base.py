"""Rank freshness gate, the Base (own_model): both fits on every row, so any gate is a selection (offline; numpy).

    python3 scripts/dev/wrgate/base.py walk      # -> $RANKGATE_OUT/base.npz (default .cache/rankgate/base.npz)

Rolling origin 2021-26, own_model_eval's engine (fit_gated, predict_np): each graded week from rows before it.
own_model fits the model with the rank inputs on every earlier row that has them (fresh or not) and the model
without them on every earlier row, so the freshness gate only chooses which of the two a row is served. This walk
keeps both numbers for every played RB and WR row with a score (the Blend's row universe, as setup_champ.walk;
`graded` marks own_model_eval's graded rows, the ones the matrix projected 3+ points):
    p0   the model without the rank inputs
    p1   the model with them (NaN where a rank input is missing)
    std  what own_model_eval.walk serves today (the gate at own_model.RANK_FRESH_DAYS)
A gate of g days is then p1 where 1 <= scrape age <= g, else p0 (score.py). Reads the cache, writes only the output.
"""
from __future__ import annotations

import os
import sys
import time
from pathlib import Path

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_k, "1")

import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parents[1]
ROOT = SCRIPTS.parent
sys.path.insert(0, str(SCRIPTS))
OUT = Path(os.environ.get("RANKGATE_OUT") or ROOT / ".cache" / "rankgate")
POSITIONS = ("RB", "WR")
FLAGS = ("om_lead", "om_g", "om_back", "om_newteam", "om_mate_out", "om_newqb", "om_qchg", "qb_good_delta",
         "nw_r_inj", "implied")


def walk():
    import calibrate as C
    import own_model as OM
    import own_model_eval as E
    rows = E.augmented_rows(print)
    D = C.Data(rows, C.opponents())
    cols = E.Cols(D)
    ids = E.sleeper_to_gsis()
    p0, p1, std = (np.full(D.n, np.nan) for _ in range(3))
    t = time.time()
    for s in E.TARGETS:
        for w in range(2, C.LAST_WEEK.get(s, 18) + 1):
            test_all = D.trainable & (D.season == s) & (D.week == w)
            if not test_all.any():
                continue
            train = (D.season < s) | ((D.season == s) & (D.week < w))
            for pos in POSITIONS:
                test = test_all & (D.pos == pos)
                if not test.any():
                    continue
                names = OM.FEATURES[pos]
                need = [n for n in names if n in OM.NEEDS]
                pair = E.fit_gated(D, cols, train, pos, s, names, OM.RIDGE.get(pos, 1.0))
                std[test] = E.predict_gated(D, cols, pair, test, pos, names)
                m1, m0 = pair
                if m0 is not None:
                    p0[test] = E.predict_np(D, cols, m0, test, pos)
                t1 = test & cols.present(need)
                if m1 is not None and t1.any():
                    p1[t1] = E.predict_np(D, cols, m1, t1, pos)
        print(s, f"{time.time() - t:.0f}s", flush=True)
    k = D.trainable & np.isin(D.pos, POSITIONS) & np.isin(D.season, E.TARGETS) & ~np.isnan(std)
    rr = [rows[i] for i in np.where(k)[0]]
    f = lambda c: np.array([np.nan if r.get(c) is None else float(r[c]) for r in rr], float)
    OUT.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        OUT / "base.npz", season=D.season[k], week=D.week[k], graded=D.graded[k], pos=D.pos[k], y=D.actual[k],
        team=np.array([r.get("team") or "" for r in rr]),
        pid=np.array([str(r.get("gsis") or ids.get(str(r.get("sleeper_id") or "")) or "") for r in rr]),
        sid=np.array([str(r.get("sleeper_id") or "") for r in rr]),
        age=f(OM.ECR_AGE), p0=p0[k], p1=p1[k], std=std[k], gate=np.array(OM.RANK_FRESH_DAYS),
        **{c: f(c) for c in FLAGS})
    print("saved", OUT / "base.npz", int(k.sum()), "rows")


if __name__ == "__main__":
    walk()
