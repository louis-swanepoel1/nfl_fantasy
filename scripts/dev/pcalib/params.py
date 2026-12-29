"""Play-chance recalibration: write data/play_calib.json (the layer fitted on every in-scope row of the frame).
Research only (numpy). The file is read only when derived_r6's PLAY_CALIB switch is on.

    python scripts/dev/pcalib/params.py <out folder>      (frame.json from frame.py)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run import ROOT, feats, in_scope, irls  # noqa: E402

if __name__ == "__main__":
    rows = [r for r in json.loads((Path(sys.argv[1]) / "frame.json").read_text()) if in_scope(r)]
    X = np.array([feats(r, "platt_level") for r in rows])
    y = np.array([r["y"] for r in rows], float)
    b = irls(X, y)
    s = max(r["s"] for r in rows)
    w = max(r["w"] for r in rows if r["s"] == s)
    out = {"version": 1, "coef": dict(zip(("b0", "b1", "active", "starter", "unlisted"), (round(float(x), 4) for x in b))),
           "fitted": {"season": s, "through_week": w, "rows": len(rows), "from_season": min(r["s"] for r in rows)},
           "note": "scripts/dev/pcalib/params.py; reports/play_chance_calib.md"}
    (ROOT / "data" / "play_calib.json").write_text(json.dumps(out, indent=1) + "\n")
    sys.path.insert(0, str(ROOT / "scripts"))
    import assets
    assets.note_written(ROOT / "data" / "play_calib.json")
    print(out)
