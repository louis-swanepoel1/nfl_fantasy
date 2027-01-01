"""Plays-hurt discount: the live table, the registered primary fitted on every frame row (data/plays_hurt.json).
Research only (numpy). Wired OFF (derived_r6 PLAYS_HURT).

    python scripts/dev/playshurt/params.py <out folder>           (frame.json from frame.py)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from frame import ROOT, in_scope  # noqa: E402
from run import CLIP, K, line, wmed  # noqa: E402

if __name__ == "__main__":
    A = json.loads((Path(sys.argv[1]) / "frame.json").read_text())
    T = [r for r in A if r["y"] and r.get("u") is not None and r["vs"] >= 1.0 and not r.get("imp")]
    v = np.array([r["vs"] for r in T]); a = np.array([r["a"] for r in T])
    L = np.array([bool(in_scope(r) and r["listed"]) for r in T])
    ref = wmed(v[~L], a[~L])
    pooled = ref - wmed(v[L], a[L])
    d, n = {}, {}
    for c in ("FULL", "LIMITED", "DNP"):
        k = L & np.array([line(r) == c for r in T])
        n[c] = int(k.sum())
        d[c] = round(float(np.clip((n[c] * (ref - wmed(v[k], a[k])) + K * pooled) / (n[c] + K), 0.0, CLIP)), 4)
    s = max(r["s"] for r in T)
    w = max(r["w"] for r in T if r["s"] == s)
    out = {"version": 1, "d": d, "pooled": round(pooled, 4), "reference": round(ref, 4), "rows": n,
           "fitted": {"season": s, "through_week": w, "listed_rows": int(L.sum()), "from_season": min(r["s"] for r in T)},
           "note": "scripts/dev/playshurt/params.py; reports/plays_hurt.md"}
    (ROOT / "data" / "plays_hurt.json").write_text(json.dumps(out, indent=1) + "\n")
    sys.path.insert(0, str(ROOT / "scripts"))
    import assets
    assets.note_written(ROOT / "data" / "plays_hurt.json")
    print(out)
