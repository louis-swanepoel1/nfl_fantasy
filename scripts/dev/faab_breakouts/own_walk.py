"""Our own model's rolling-origin value for EVERY RB/WR/TE row (not only graded rows), 2021-26.

    python3 scripts/dev/faab_breakouts/own_walk.py     # -> out/own_walk.json.gz  (numpy, offline)

own_model_eval.walk predicts graded rows only (played, level 3+). A waiver breakout is by definition a
low-level player, so this repeats the same fits (fit_gated on rows strictly before the week) and predicts
every row of the week. Output: {"season|week|sleeper_id": value if he plays}.
"""
from __future__ import annotations
import gzip, json, sys, time
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import calibrate as C  # noqa: E402
import own_model as OM  # noqa: E402
import own_model_eval as E  # noqa: E402

OUT = Path(__file__).resolve().parent / "out"


def main():
    t = time.time()
    rows = E.augmented_rows()
    D = C.Data(rows, C.opponents())
    cols = E.Cols(D)
    print(D.n, "rows", round(time.time() - t), "s", flush=True)
    pred = np.full(D.n, np.nan)
    for s in E.TARGETS:
        for w in sorted(set(D.week[D.season == s].tolist())):
            train = (D.season < s) | ((D.season == s) & (D.week < w))
            for pos in ("RB", "WR", "TE"):
                test = (D.season == s) & (D.week == w) & (D.pos == pos)
                if not test.any():
                    continue
                names = OM.FEATURES[pos]
                pair = E.fit_gated(D, cols, train, pos, s, names, OM.RIDGE.get(pos, 1.0), True, None)
                pred[test] = E.predict_gated(D, cols, pair, test, pos, names)
        print(s, round(time.time() - t), "s", flush=True)
    out = {}
    for i in np.where(~np.isnan(pred))[0]:
        r = D.rows[i]
        out[f"{r['season']}|{r['week']}|{r.get('sleeper_id')}"] = round(float(pred[i]), 3)
    # sanity: on graded rows this must equal own_model_eval.walk
    g = D.graded & ~np.isnan(pred)
    act = np.array([r.get("actual") or 0.0 for r in D.rows])
    print("rows predicted", len(out), "graded MAE", round(float(np.abs(pred[g] - act[g]).mean()), 4))
    OUT.mkdir(exist_ok=True)
    (OUT / "own_walk.json.gz").write_bytes(gzip.compress(json.dumps(out).encode()))


if __name__ == "__main__":
    main()
