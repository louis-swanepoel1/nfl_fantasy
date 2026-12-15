#!/usr/bin/env python3
"""rz_repack.py: data/training/rows_<season>.json.gz with rz and gl replaced by the zero-filled reading
(matrix.RZ_ZERO_FILL_POS, reports/research_rz_window.md). Every other value in the packs is kept as committed.

    python scripts/matrix.py build 2020-2025 --rebuild      # the rows rebuilt from raw, into .cache
    python scripts/dev/rz_repack.py

A packed RB/WR/TE row takes the rebuilt row's rz and gl (joined on week and Sleeper id, else name, team and
position). Counting an empty game as 0 can only lower a window mean, so a rebuilt value above the packed one (a
different window: the raw files moved) keeps the packed value; so does a row with no match. Counts are printed."""
import collections
import gzip
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from sources import CACHE  # noqa: E402

tot = collections.Counter()
for y in range(2020, 2026):
    p = ROOT / "data" / "training" / f"rows_{y}.json.gz"
    rows = json.loads(gzip.decompress(p.read_bytes()))
    by_sid, by_name = {}, {}
    for w in range(2, 19):
        for r in json.loads((CACHE / f"matrix_rows_{y}_{w:02d}.json").read_text()):
            if r.get("sleeper_id"):
                by_sid[(w, r["sleeper_id"])] = r
            by_name[(w, r["name"], r["team"], r["pos"])] = r
    for r in rows:
        if r["pos"] not in ("RB", "WR", "TE"):
            continue
        tot["rows"] += 1
        n = by_sid.get((r["week"], r.get("sleeper_id"))) or by_name.get((r["week"], r["name"], r["team"], r["pos"]))
        if n is None:
            tot["no match (kept)"] += 1
            continue
        a, b = round(n["rz"], 3), round(n["gl"], 3)
        if a > r.get("rz", 0) + 1e-9 or b > r.get("gl", 0) + 1e-9:
            tot["rebuilt above packed (kept)"] += 1
            continue
        tot["changed"] += a != r.get("rz") or b != r.get("gl")
        r["rz"], r["gl"] = a, b
    p.write_bytes(gzip.compress(json.dumps(rows, separators=(",", ":")).encode(), 9))
print(dict(tot))
