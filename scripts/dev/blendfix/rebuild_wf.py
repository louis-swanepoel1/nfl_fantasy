"""blendfix round, part B: rebuild one position's keyed walk-forward file from scratch on a matrix with new input
columns, through train_blend's own `extend` (the export as of each week, scored by blend_model), in week order.
Offline (numpy, LightGBM). reports/blendfix_round.md.

    .cache/venv/bin/python scripts/dev/blendfix/rebuild_wf.py POS MAT_DIR NEW_WF_DIR OLD_WF_FILE [UNTIL_S UNTIL_W]

The new file starts with the old file's frozen grid choices (params) and no series; every graded target-season
week (2021 on) up to UNTIL (default: the matrix's last graded week) is then extended in order, so each week's
export reads only the walk-forward numbers before it, exactly as the weekly job does. Restartable (extend skips a
week already in the file). Two departures from a weekly run, neither touching a number:
  - the drift guards (input profile, output band, influence scan) are not computed for history weeks;
  - the completeness check's "no graded rows for the week before" rule is not applied (a season's first graded
    week has none by construction); the series-gap rule still is.
"""
from __future__ import annotations

import gzip
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import train_blend as TB  # noqa: E402


def _coverage_no_matrix_rule(I, s, w):
    gaps = TB.coverage(I, s, w)
    gaps.pop("matrix", None)
    if gaps:
        raise TB.WalkForwardGap(f"{I.pos} {s} W{w}: {json.dumps(gaps)[:400]}")


def main(pos, mat, new_wf, old_file, until=None):
    import numpy as np
    new_wf = Path(new_wf)
    f = new_wf / f"{pos}.json.gz"
    if not f.exists():
        old = json.loads(gzip.decompress(Path(old_file).read_bytes()))
        st = {"format": TB.WF_FORMAT, "pos": pos, "series": {}, "weeks": {}, "params": old["params"],
              "inputs": {"extra": list(TB.BM.INPUT_EXTRA.get(pos, ()))}}
        new_wf.mkdir(parents=True, exist_ok=True)
        f.write_bytes(TB._dump_store(st))
    TB.check_coverage = _coverage_no_matrix_rule
    TB.guards = lambda I, s, w, cols, exp=None: {}
    I = TB.Inputs(pos, root=mat, wf_dir=new_wf)
    M = I.M
    weeks = sorted({(int(a), int(b)) for a, b, g in zip(M.season, M.week, M.graded) if g and a in TB.TARGETS})
    if until:
        weeks = [x for x in weeks if x <= tuple(until)]
    t0 = time.time()
    for s, w in weeks:
        t = time.time()
        TB.extend(pos, s, w, root=mat, wf_dir=new_wf, I=I)
        TB.log(pos, s, w, f"{time.time() - t:.1f}s", f"total {time.time() - t0:.0f}s")
    del np


if __name__ == "__main__":
    a = sys.argv[1:]
    main(a[0], a[1], a[2], a[3], (int(a[4]), int(a[5])) if len(a) > 5 else None)
