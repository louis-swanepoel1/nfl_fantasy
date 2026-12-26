"""Diagnostic `ramp_renorm` (idea longer_history): one Base walk 2021-26 with data/fit_seasons.json's ramp_renorm on
against off (today), and one with ramp_cut off (diagnostic `ramp_no_cut`: must equal today's walk to the bit), research only; offline, numpy. Nothing is edited: model.ramp_share reads model.fit_seasons()
(cached), so this process sets the cached switches; own_model_eval.walk is called as is.

    python scripts/dev/longhist/renorm_walk.py      # -> .cache/longhist/renorm_{off,on}.npy, prints the table (JSON)
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

import calibrate as C  # noqa: E402
import model as MODEL  # noqa: E402
import own_model as OM  # noqa: E402
import own_model_eval as E  # noqa: E402

OUT = ROOT / ".cache" / "longhist"


def walk(D, cols, renorm: bool, cut: bool = True):
    MODEL._FIT_SEASONS = dict(MODEL.FIT_SEASONS_DEFAULT, ramp_cut=cut, ramp_renorm=renorm, warning=None)
    try:
        return E.walk(D, cols, lambda p: OM.FEATURES[p])
    finally:
        MODEL._FIT_SEASONS = None


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    t = time.time()
    D = C.Data(E.augmented_rows(print), C.opponents())
    cols = E.Cols(D)
    preds = {}
    for key, on, cut in (("off", False, True), ("on", True, True), ("nocut", False, False)):
        p = OUT / f"renorm_{key}.npy"
        if not p.exists():
            np.save(p, walk(D, cols, on, cut))
        preds[key] = np.load(p)
    nc = preds["nocut"]
    nocut_identical = bool(np.array_equal(np.isnan(nc), np.isnan(preds["off"]))
                           and np.array_equal(nc[~np.isnan(nc)], preds["off"][~np.isnan(nc)]))
    a, b = preds["off"], preds["on"]
    ref = ROOT / ".cache" / "seasonwt" / "pred_exp.npy"
    same_as_control = None
    if ref.exists():
        r = np.load(ref)
        same_as_control = bool(r.shape == a.shape and np.array_equal(np.isnan(r), np.isnan(a))
                               and np.array_equal(r[~np.isnan(r)], a[~np.isnan(a)]))
    m = D.graded & np.isin(D.season, E.TARGETS) & ~np.isnan(a) & ~np.isnan(b)
    changed = int((np.abs(a[m] - b[m]) > 1e-12).sum())
    tab = E.by_pos_season(D, a, b)
    mae = {}
    for pos in E.POSITIONS:
        k = m & (D.pos == pos)
        mae[pos] = {"off": round(float(np.abs(a[k] - D.actual[k]).mean()), 4),
                    "on": round(float(np.abs(b[k] - D.actual[k]).mean()), 4), "n": int(k.sum())}
    by_season = {int(Y): int((np.abs(a[m & (D.season == Y)] - b[m & (D.season == Y)]) > 1e-12).sum())
                 for Y in E.TARGETS}
    sys.path.insert(0, str(ROOT / "scripts" / "dev" / "seasonwt"))
    import base_test as BT     # the season-weighting job's close-pair pick-right (team-game bootstrap)
    ok = ~np.isnan(a) & ~np.isnan(b)
    pick = {pos: BT.Pairs(D, pos, ok).compare(a, {"on": b})["on"] for pos in E.POSITIONS}
    out = {"ramp_cut_off_walk_identical_2021_26": nocut_identical, "rows_changed_by_season": by_season,
           "pick_right_on_over_off": pick,
           "walked_predictions": int((~np.isnan(nc)).sum()), "rows_graded": int(m.sum()), "rows_changed": changed, "off_equals_seasonwt_control": same_as_control,
           "mae": mae, "gain_on_over_off": E._clean(tab), "sec": round(time.time() - t)}
    (OUT / "renorm.json").write_text(json.dumps(out, indent=1))
    print(E.fmt(tab, "ramp_renorm on over off"))
    print(json.dumps({k: v for k, v in out.items() if k != "gain_on_over_off"}, indent=1))


if __name__ == "__main__":
    main()
