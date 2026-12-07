"""blendfix2 round: a matrix with the derived inputs appended (dev/bakeoff/data.add_derived, the matrices step's own
function), from an existing matrix file whose store columns are unchanged. Offline (numpy).

    .cache/venv/bin/python scripts/dev/blendfix2/mkmat2.py POS SRC_DIR DEST_DIR
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1]), str(HERE.parents[0] / "bakeoff"), str(HERE.parents[2])]
import data as D  # noqa: E402
import blend_model as BM  # noqa: E402

pos, src, dest = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
z = dict(np.load(src / f"mat_{pos}.npz"))
cols = [str(c) for c in z["cols"]]
X, cols2 = D.add_derived(z["X"], cols, pos)
z["X"], z["cols"] = X, np.array(cols2)
z["groups"] = np.array([str(g) for g in z["groups"]] + ["derived"] * (len(cols2) - len(cols)))
dest.mkdir(parents=True, exist_ok=True)
np.savez_compressed(dest / f"mat_{pos}.npz", **z)
print(pos, X.shape, cols2[len(cols):], {c: round(float(np.isnan(X[:, cols2.index(c)]).mean()), 4) for c in cols2[len(cols):]})
