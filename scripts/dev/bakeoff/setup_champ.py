"""Bake-off step 1 (offline; numpy): the champion's rows rebuilt at the current FIELDS_VERSION, its walk-forward
numbers (weekly refit, and refitted every 4 weeks), and the benchmark files.

    python3 scripts/dev/bakeoff/setup_champ.py            # writes .cache/bakeoff/champ.json.gz and bm_{s}.jsonl.gz

champ      own_model_eval.fit_np / predict_np (own_model.fit vectorised) on calibrate.load_rows + add_fields, each week
           from rows before it, every played row with a score (not only calibrate's "projected 3+" rows), Weeks 2-18.
champ_4w   the same, refitted at Weeks 2, 6, 10, 14 only (the handicap of a heavy variant).
bm_matrix  the matrix's live design per season (own_model_eval.baselines "live"), where it has a number.
"""
from __future__ import annotations

import gzip
import json
import sys
from pathlib import Path

import numpy as np

SCRIPTS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(SCRIPTS / "fsg"))

import calibrate as C  # noqa: E402
import own_model as OM  # noqa: E402
import own_model_eval as E  # noqa: E402

OUT = SCRIPTS.parent / ".cache" / "bakeoff"
POS = ("QB", "RB", "WR", "TE")
REFIT_4W = (2, 6, 10, 14)


def weeks(s):
    return list(range(2, C.LAST_WEEK.get(s, 18) + 1))


def walk(D, cols, seasons, refit=None):
    out = np.full(D.n, np.nan)
    for s in seasons:
        models = {}
        for w in weeks(s):
            test_all = D.trainable & (D.season == s) & (D.week == w)
            train = (D.season < s) | ((D.season == s) & (D.week < w))
            for pos in POS:
                test = test_all & (D.pos == pos)
                if refit is None or w in refit or pos not in models:
                    # own_model.OwnModels: the rank model on rows with fresh ranks, the rank-free one elsewhere
                    models[pos] = E.fit_gated(D, cols, train, pos, s, OM.FEATURES[pos], OM.RIDGE.get(pos, 1.0))
                if test.any():
                    out[test] = E.predict_gated(D, cols, models[pos], test, pos, OM.FEATURES[pos])
    return out


def main():
    import champ as CH
    OUT.mkdir(parents=True, exist_ok=True)
    rows = E.augmented_rows()
    assert all("om_shr" in r for r in rows if r["pos"] in POS)
    CH.Champion().keyed(rows)
    D = C.Data(rows, C.opponents())
    cols = E.Cols(D)
    seasons = list(range(2020, 2027))
    a = walk(D, cols, seasons)
    b = walk(D, cols, seasons, REFIT_4W)
    try:
        live = E.baselines(D)["preds"]["live"]
    except Exception as e:  # noqa: BLE001
        print("matrix benchmark not built:", repr(e))
        live = np.full(D.n, np.nan)
    keys = [(r["season"], r["week"], r["pid"]) for r in rows]
    sel = np.isin(D.pos, POS)
    champ = {"|".join(map(str, k)): [None if np.isnan(x) else float(x) for x in (a[i], b[i])]
             for i, k in enumerate(keys) if sel[i] and not (np.isnan(a[i]) and np.isnan(b[i]))}
    (OUT / "champ.json.gz").write_bytes(gzip.compress(json.dumps(
        {"fields_version": OM.FIELDS_VERSION, "cols": ["champ", "champ_4w"], "preds": champ}).encode(), 6))
    import fs_facts as F
    extra = {"bm_champ": {k: float(a[i]) for i, k in enumerate(keys) if sel[i] and not np.isnan(a[i])},
             "bm_matrix": {k: float(live[i]) for i, k in enumerate(keys) if sel[i] and not np.isnan(live[i])}}
    F.write_benchmarks(seasons, extra=extra)
    for pos in POS:
        m = D.trainable & (D.pos == pos) & (D.season >= 2021) & ~np.isnan(a)
        print(pos, int(m.sum()), "champ MAE", round(float(np.abs(a - D.actual)[m].mean()), 4),
              "4w", round(float(np.abs(b - D.actual)[m].mean()), 4), "matrix rows", int((~np.isnan(live) & m).sum()))


if __name__ == "__main__":
    main()
