"""blendfix2 round: the exports as of (s, w) from the rebuilt walk-forward files (offline; numpy, LightGBM).

    .cache/venv/bin/python scripts/dev/blendfix2/export2.py POS S W [OUT_DIR]

train_blend.fit with full guards on the matrix with the derived inputs (.cache/blend/fix2/mat2_<pos>) and the
rebuilt walk-forward file (.cache/blend/fix2/wf2), written by train_blend.write to OUT_DIR/blend_<pos>/ (default
data/models). Prints the export's extra inputs, the column guard's influential extras and the fit seconds.
"""
from __future__ import annotations

import json
import sys

import common2 as C


def main(pos, s, w, out=None):
    import blend_model as BM
    import train_blend as TB
    I = TB.Inputs(pos, root=C.OUT / f"mat2_{pos}", wf_dir=C.OUT / "wf2")
    exp, tm = TB.fit(pos, s, w, I=I)
    p = TB.write(exp, BM.model_path(pos, out or TB.MODELS))
    cols = set(exp["columns"])
    g = json.dumps(((exp.get("guards") or {}).get("inputs") or {}).get("cols", {}))  # not `events`: column names only
    print(json.dumps({"pos": pos, "path": str(p), "fit_s": tm,
                      "extra_in_export": [c for c in BM.INPUT_EXTRA.get(pos, ()) if c in cols],
                      "extra_missing": [c for c in BM.INPUT_EXTRA.get(pos, ()) if c not in cols],
                      "extra_in_guards": [c for c in BM.INPUT_EXTRA.get(pos, ()) if f'"{c}"' in g]}))


if __name__ == "__main__":
    a = sys.argv[1:]
    main(a[0], int(a[1]), int(a[2]), a[3] if len(a) > 3 else None)
