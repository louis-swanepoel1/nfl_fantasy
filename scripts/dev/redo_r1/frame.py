#!/usr/bin/env python3
"""Redo R1 (reports/derivation_protocol.md): the frame for the Blend's serve-time leans (offline research; numpy).
reports/redo_r1_blend_leans.md; scorer scripts/dev/redo_r1/score.py.

    frame.py POS MAT_DIR WF_DIR CUTS_DIR OUT    # OUT/r1_POS.npz

Stage 6's frame (scripts/dev/stage6/cuts.py frame -> CUTS_DIR/cuts_POS.npz; built here when missing) holds, per
graded row, the unshifted recipe number, its walk-forward shift, the Base number, the implied total and the three
QB-change columns. This adds what triggered recency reads, so every serve-time constant can move as a vector:
the row's triggers other than "qb" (which follows QB_LEAN_DELTA) and its last-4 / season ratio.
"""
from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_k, "1")
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parents[1]
BAKE = SCRIPTS / "dev" / "bakeoff"
for p in (SCRIPTS, SCRIPTS / "dev", SCRIPTS / "dev" / "stage3", SCRIPTS / "dev" / "stage6", BAKE, BAKE / "ranks",
          BAKE / "lines", BAKE / "audit", SCRIPTS / "dev" / "blendfix2"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import blend_model as BM  # noqa: E402

TYPES = ("return", "mate", "team", "caller", "jump")      # "qb" is rebuilt from the q_ columns at any delta


def main(pos, mat, wf, cuts, out):
    import train_blend as TB
    import cuts as S6
    f = Path(cuts) / f"cuts_{pos}.npz"
    if not f.exists():
        S6.frame(pos, mat, wf, cuts)
    C = dict(np.load(f, allow_pickle=False))
    sp = importlib.util.spec_from_file_location("trigrec_score", SCRIPTS / "dev" / "trigrec" / "score.py")
    TR = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(TR)
    I = TB.Inputs(pos, Path(mat), Path(wf))
    M = I.M
    alt = {"WR": "E4", "TE": "E6", "RB": "E3"}[pos]
    later = {"WR": "E4", "TE": "E6", "RB": "E6"}[pos]
    ok = (M.graded & np.isin(M.season, TB.TARGETS) & ~np.isnan(I.wf(alt)) & ~np.isnan(I.wf("champ"))
          & ~np.isnan(I.wf(later)))
    ix = np.where(ok)[0]
    assert len(ix) == len(C["y"]) and (M.pid[ix] == C["pid"]).all() and (M.week[ix] == C["week"]).all() \
        and (M.season[ix] == C["season"]).all(), "Stage 6's frame is not this matrix's rows"
    rows = TR.row_dicts(M)
    ratio = np.full(len(ix), np.nan)
    types = {t: np.zeros(len(ix), bool) for t in TYPES}
    old = BM.QB_LEAN_DELTA
    BM.QB_LEAN_DELTA = float("inf")           # the qb trigger then fires on a swap or a first start only
    try:
        for j, i in enumerate(ix):
            r = BM.recent_ratio(rows[i])
            if r is not None:
                ratio[j] = r
            for t in BM.recent_triggers(rows[i], pos):
                if t in types:
                    types[t][j] = True
    finally:
        BM.QB_LEAN_DELTA = old
    keep = ("y", "season", "week", "team", "pid", "u", "const", "champ", "implied", "ranked", "ref",
            "q_qb_good_delta", "q_q_swap", "q_om_newqb", "g_25", "shift_today")
    arr = {k: C[k] for k in keep if k in C}
    arr["shift"] = C["shift_today"] if pos == "WR" else C["const"]
    arr["ratio"] = ratio
    arr.update({f"t_{t}": v for t, v in types.items()})
    Path(out).mkdir(parents=True, exist_ok=True)
    np.savez(Path(out) / f"r1_{pos}.npz", **arr)
    print(pos, "rows", len(ix), "ratio", int((~np.isnan(ratio)).sum()), {t: int(v.sum()) for t, v in types.items()})


if __name__ == "__main__":
    main(*sys.argv[1:6])
