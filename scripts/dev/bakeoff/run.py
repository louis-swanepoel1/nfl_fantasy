"""Bake-off runner (offline; numpy, scikit-learn, LightGBM from .cache/venv).

    .cache/venv/bin/python scripts/dev/bakeoff/run.py L2 [--pos QB RB WR TE] [--weekly]
    .cache/venv/bin/python scripts/dev/bakeoff/run.py controls

One unit = (variant, position, season, kind), kind "tune" (every grid point, refitted at season start) or "final"
(the chosen grid point, the variant's refit schedule). A unit's numbers go to
.cache/bakeoff/<variant>/<pos>_<season>_<kind>.npz (temporary name, then renamed); a unit on disk is skipped.
Registry: reports/registry/foundation_bakeoff_20261205.json.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_k, "1")

import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import data as D  # noqa: E402

REG = json.loads((HERE.parents[2] / "reports" / "registry" / "foundation_bakeoff_20261205.json").read_text())
REFIT_4W = (2, 6, 10, 14)
OUT = D.OUT


def last_week(M, s):
    return int(M.week[M.season == s].max())


def blocks(M, s, schedule):
    """[(fit week, [test weeks])]: a model fitted on rows before `fit week` predicts the test weeks."""
    weeks = list(range(2, last_week(M, s) + 1))
    if schedule == "weekly":
        return [(w, [w]) for w in weeks]
    if schedule == "4w":
        cuts = [w for w in REFIT_4W if w <= weeks[-1]]
        return [(c, [w for w in weeks if w >= c and (i + 1 == len(cuts) or w < cuts[i + 1])]) for i, c in enumerate(cuts)]
    if schedule == "season":
        return [(10, list(range(10, weeks[-1] + 1)))] if s == 2020 else [(2, weeks)]
    raise ValueError(schedule)


def gkey(params):
    return json.dumps(params, sort_keys=True)


def unit_path(name, pos, s, kind):
    return OUT / name / f"{pos}_{s}_{kind}.npz"


def save_unit(name, pos, s, kind, idx, preds: dict, meta: dict):
    p = unit_path(name, pos, s, kind)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp.npz")
    np.savez_compressed(tmp, idx=idx, keys=np.array(list(preds)), preds=np.array([preds[k] for k in preds]),
                        meta=json.dumps(meta))
    tmp.rename(p)


def load_unit(name, pos, s, kind):
    p = unit_path(name, pos, s, kind)
    if not p.exists():
        return None
    z = np.load(p)
    return z["idx"], {str(k): v for k, v in zip(z["keys"], z["preds"])}, json.loads(str(z["meta"]))


def tune_seasons(Y):
    return [s for s in (Y - 2, Y - 1) if s >= 2020]


def choose(name, pos, Y, M, score=None, default=None):
    """The grid key with the lowest MAE (or `score(key, idx, pred)`) on the tuning runs of Y-2 and Y-1."""
    tot, cnt = {}, {}
    for s in tune_seasons(Y):
        u = load_unit(name, pos, s, "tune")
        if u is None:
            raise FileNotFoundError(f"{name} {pos} {s} tune")
        idx, preds, _ = u
        for k, p in preds.items():
            e = np.abs(p - M.y[idx]) if score is None else score(idx, p)
            tot[k] = tot.get(k, 0.0) + float(e.sum())
            cnt[k] = cnt.get(k, 0) + len(idx)
    if not tot and default is not None:      # no tuning season before Y (a tuning run of 2020): the named default
        return gkey(default)
    return min(tot, key=lambda k: tot[k] / cnt[k])   # dict order = grid order: ties go to the first


def final_preds(name, pos, M, seasons=D.TARGETS, kind="final"):
    out = np.full(M.n, np.nan)
    for s in seasons:
        u = load_unit(name, pos, s, kind)
        if u is None:
            raise FileNotFoundError(f"{name} {pos} {s} {kind}")
        idx, preds, _ = u
        out[idx] = next(iter(preds.values()))
    return out


def run_variant(V, pos, weekly=False, log=print):
    """V: a variants.Variant. Tuning units, then final units."""
    M = V.mat(pos)
    name = V.name + ("_wk" if weekly and V.refit != "weekly" else "")
    grid = V.grid(pos)
    if len(grid) > 1:
        for s in range(2020, 2026):
            if unit_path(V.name, pos, s, "tune").exists():
                continue
            t = time.time()
            (fw, tw), = blocks(M, s, "season")
            tr, te = M.before(s, fw), M.graded & (M.season == s) & np.isin(M.week, tw)
            preds = V.fit_predict(M, tr, te, s, fw, grid)
            save_unit(V.name, pos, s, "tune", np.where(te)[0], {gkey(g): preds[i] for i, g in enumerate(grid)},
                      {"seconds": round(time.time() - t, 1)})
            log(f"{V.name} {pos} {s} tune {time.time() - t:.0f}s", flush=True)
    for s in D.TARGETS:
        if unit_path(name, pos, s, "final").exists():
            continue
        t = time.time()
        params = json.loads(choose(V.name, pos, s, M, V.score(M) if hasattr(V, "score") else None)) if len(grid) > 1 else grid[0]
        idx, pr = [], []
        for fw, tw in blocks(M, s, "weekly" if weekly else V.refit):
            tr, te = M.before(s, fw), M.graded & (M.season == s) & np.isin(M.week, tw)
            if not te.any():
                continue
            p = V.fit_predict(M, tr, te, s, fw, [params])[0]
            idx.append(np.where(te)[0]); pr.append(p)
        save_unit(name, pos, s, "final", np.concatenate(idx), {gkey(params): np.concatenate(pr)},
                  {"params": params, "seconds": round(time.time() - t, 1), "refit": "weekly" if weekly else V.refit})
        log(f"{name} {pos} {s} final {params} {time.time() - t:.0f}s", flush=True)


def main():
    import variants as VS
    ap = argparse.ArgumentParser()
    ap.add_argument("variant")
    ap.add_argument("--pos", nargs="*", default=list(D.POS))
    ap.add_argument("--weekly", action="store_true")
    a = ap.parse_args()
    for pos in a.pos:
        if a.variant == "controls":
            VS.controls(pos)
        elif a.variant in VS.POST:
            VS.POST[a.variant](pos)
        else:
            run_variant(VS.VARIANTS[a.variant], pos, a.weekly)


if __name__ == "__main__":
    main()
