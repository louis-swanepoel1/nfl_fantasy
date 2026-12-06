"""Live Week-13 rows: extracts this week's RB/WR/TE rows (every store column + the champion's legacy columns) from
the full build's saved state (.cache/blend_facts_<season>_<week>.pkl, read only) into .cache/blend_lines/live_<pos>.pkl.

    .cache/venv/bin/python scripts/dev/bakeoff/lines/live_rows.py 2026 13
"""
from __future__ import annotations

import pickle
import sys

import common as C


def main(season, wk):
    import fs_live as L
    with open(C.ROOT / ".cache" / f"blend_facts_{season}_{wk}.pkl", "rb") as fh:   # our own cache file
        st = pickle.load(fh)
    res = st["prev"]
    print(list(res)[:20])
    for p in ("RB", "WR", "TE"):
        rows = L.join(res, p)
        (C.CACHE / f"live_{p}.pkl").write_bytes(pickle.dumps(rows))
        print(p, len(rows), sorted(rows[0])[:10] if rows else None)


if __name__ == "__main__":
    main(int(sys.argv[1]), int(sys.argv[2]))
