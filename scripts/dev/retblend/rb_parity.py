"""The wired training path against the measurement (offline; numpy). reports/research_return_blend.md.

    RC_MAT=<mat folder> RC_WF=<wf folder> LEDGER_DIR=<ledger copy> python3 scripts/dev/retblend/rb_parity.py SCRATCH

Copies WR's walk-forward file to SCRATCH/off and SCRATCH/on and runs scripts/dev/wrrank/backfill.py --replace on each:
  off  blend_model.RANK_RET_POS = () (shipped on at WR since 16 Dec 2026): the rewritten file must be byte-identical
       to an original fitted off (run it on a file from before the switch);
  on   RANK_RET_POS = ("WR",), as shipped: its R3m and R3 series must equal rb_measure's primary
       (r3m_walk with om_ret, rank_weights, the ranked recipe), and the file must pass wf_input_problem only when on.
Nothing but SCRATCH is written.
"""
from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parent), str(HERE.parents[1] / "wrrank")]

import rb_measure as RM  # noqa: E402
import numpy as np  # noqa: E402


def main(scratch):
    import backfill as BF
    import blend_model as BM
    import train_blend as TB
    RC = RM.RC
    mat, wf = RC.dirs()
    src = Path(wf) / "WR.json.gz"
    out = {}
    for mode in ("off", "on"):
        d = Path(scratch) / mode
        d.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, d / "WR.json.gz")
        keep = BM.RANK_RET_POS
        BM.RANK_RET_POS = ("WR",) if mode == "on" else ()
        try:
            BF.backfill("WR", mat, d, replace=True)
            I = TB.Inputs("WR", root=mat, wf_dir=d)
            out[mode] = (I.wf("R3m").copy(), I.wf("R3").copy(), BM.wf_input_problem(I.store(), "WR"), I)
        finally:
            BM.RANK_RET_POS = keep
        BM.RANK_RET_POS = ()                                    # the file's input check with the switch off
        try:
            out[mode] += (BM.wf_input_problem(TB.Inputs("WR", root=mat, wf_dir=d).store(), "WR"),)
        finally:
            BM.RANK_RET_POS = keep
    same = (Path(scratch) / "off" / "WR.json.gz").read_bytes() == src.read_bytes()
    print(f"switch off, --replace: file byte-identical to the original: {same}")
    r3m, r3, prob_on, I, prob_off = out["on"]
    print(f"switch on: the rewritten file's input check with the switch on: {prob_on}; with it off: {prob_off}")
    R = RC.Rows("WR")
    fresh = R.I.fresh()
    m1, _ = RM.r3m_walk(R.I, extra=R.om_ret)
    w1, _ = RM.rank_weights(R.I, np.where(fresh, m1, np.nan))
    e4 = R.I.wf("E4")
    ok = fresh & ~np.isnan(m1)
    p1 = np.where(ok, (1.0 - w1) * e4 + w1 * np.nan_to_num(m1), e4)
    k = R.k & ok
    print(f"R3m: backfill (blend_model.score_rank on train_blend.fit_r3m) vs the measurement: {int(k.sum())} rows, "
          f"max |difference| {float(np.nanmax(np.abs(r3m - m1)[k])):.2e}; rows without a number {int((k & np.isnan(r3m)).sum())}; "
          f"numbers on rows with no fresh rank {int((R.k & ~ok & ~np.isnan(r3m)).sum())}")
    kk = R.k & ~np.isnan(p1)
    print(f"R3: backfill vs the measurement: {int(kk.sum())} rows, max |difference| {float(np.nanmax(np.abs(r3 - p1)[kk])):.2e}; "
          f"rows without a number {int((kk & np.isnan(r3)).sum())}")
    return 0 if same and prob_on is None and prob_off else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
