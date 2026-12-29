"""Acceptance for the reader edits (task 3): with derived_qbstat off, qb_own re-made through walk.Remaker equals
the file made before the edits (own_<window>_today.json); with it on (in this process only), it equals the
harness's file for the 2027 values (every reader routes the value the research set as a module attribute).

    python scripts/dev/qbstat/wirecheck.py six|wide     # prints JSON; QBSTAT_OUT/wirecheck_<window>.json"""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import walk as W  # noqa: E402

FIX = {"qb_proj.K_GAMES": 3, "qb_proj.CAL_SEASONS": 8, "qb_proj.K_DEF": 12800, "qb_proj.SEASON_WEIGHT": 3}


def main(window):
    import derived_qbstat as DQ
    R = W.Remaker(window)
    R.classify()
    before = json.loads(W.own_path(window, {}).read_text())
    off = R.make({})
    keys = sorted(before)
    samp = random.Random(W.SEED).sample(keys, 200)
    out = {"window": window, "rows": len(keys),
           "off_sample200_identical": all(off.get(k) == before[k] for k in samp),
           "off_all_identical": all(off.get(k) == before[k] for k in keys)}
    DQ.ON = True
    try:
        on = R.make({})
    finally:
        DQ.ON = False
    ref = json.loads(W.own_path(window, FIX).read_text())
    out["on_equals_harness_2027"] = all(on.get(k) == ref.get(k) for k in keys)
    out["on_max_abs_diff_vs_harness"] = max(abs((on.get(k) or 0) - (ref.get(k) or 0)) for k in keys)
    out["on_rows_moved_vs_today"] = sum(1 for k in keys if on.get(k) != before[k])
    (W.OUT / f"wirecheck_{window}.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out))


if __name__ == "__main__":
    main(sys.argv[1])
