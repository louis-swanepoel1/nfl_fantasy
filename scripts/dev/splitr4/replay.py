#!/usr/bin/env python3
"""replay.py: the latest graded week's served RB, WR and TE numbers before and after (reports/share_split_r4_rebuild.md).
Offline, numpy.

    replay.py A_DIR B_DIR ROWS_JSON SEASON WEEK [TE_DIR]

The walk-forward file's numbers for a week are the export as of that week scoring that week's rows, i.e. what a
build of that week served (train_blend.extend); the served number is rebuilt as score.py does (rainx.frame: recipe,
shift, lean). ROWS_JSON: that week's champion rows (names). Prints, per position, the size of the moves and the
largest ones."""
import json
import sys
from pathlib import Path

import numpy as np

SCRIPTS = Path(__file__).resolve().parents[2]
for p in (SCRIPTS, SCRIPTS / "dev" / "rainx", SCRIPTS / "dev" / "bakeoff"):
    sys.path.insert(0, str(p))
import rainx as R  # noqa: E402

if __name__ == "__main__":
    da, db, rows, s, w = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5])
    names = {str(r.get("gsis")): (r.get("name"), r.get("team")) for r in json.load(open(rows)) if r.get("gsis")}
    for pos in ("RB", "WR", "TE"):
        A, B = R.frame(pos, Path(da) / "mat", Path(da) / "wf"), R.frame(pos, Path(db) / "mat", Path(db) / "wf")
        assert list(A["key"]) == list(B["key"])
        k = A["ok"] & B["ok"] & (A["season"] == s) & (A["M"].week == w)
        d = (B["served"] - A["served"])[k]
        idx = np.where(k)[0]
        top = k & A["top"]
        print(f"\n{pos} {s} Week {w}: {int(k.sum())} graded rows; mean |move| {np.abs(d).mean():.3f}, on the week's top rows "
              f"{np.abs((B['served'] - A['served'])[top]).mean():.3f}; moved 0.3+ {int((np.abs(d) >= 0.3).sum())}, 0.5+ {int((np.abs(d) >= 0.5).sum())}; "
              f"MAE {np.abs(A['served'] - A['y'])[k].mean():.3f} -> {np.abs(B['served'] - A['y'])[k].mean():.3f}")
        for i in idx[np.argsort(-np.abs(d))][:6]:
            nm = names.get(str(A["M"].pid[i]), (str(A["M"].pid[i]), "?"))
            print(f"  {nm[0]} ({nm[1]}): {A['served'][i]:.2f} -> {B['served'][i]:.2f} ({B['served'][i] - A['served'][i]:+.2f}), scored {A['y'][i]:.1f}")
