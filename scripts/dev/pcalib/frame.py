"""Play-chance recalibration: the frame. Research only; reads the shared .cache, writes only to the out folder.

Frame A of scripts/dev/availcuts/frame.py (every QB/RB/WR/TE/K matrix row 2021-26 with a Sleeper id), with the
fields the recalibration reads kept beside it: the practice line, the roles chance, the last-4 snap share, the
depth rank, Sleeper's stored projection (`sl`, read after the game: the leak) and the walk-forward matrix
projection (`vb`, which reads `sl`).

    python scripts/dev/pcalib/frame.py <.cache> <out folder>
"""
from __future__ import annotations

import csv
import gzip
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "dev" / "availcuts"))

import frame as AF  # noqa: E402  (availcuts' frame: the same rows, the same starter-level rule)
import sim_fit as SF  # noqa: E402

EXTRA = ("p_play_roles", "snap4", "depth_rank", "sleeper", "practice_midweek", "model")


def reserve_fix(A, cache: Path) -> dict:
    """AMENDMENT (registered after the first scores; the auto-sub job's finding, reports/autosub_any.md, the same
    rule as scripts/dev/autosubs/run.py reserve_fix): a player on a reserve list has no line on the injury report,
    so the packed history serves him 100% (or a report line's chance) after his last game. nflverse's weekly roster
    status for that week other than ACT or INA (RES, RET, CUT, DEV: not on the 53) marks him ruled out (p = 0), as
    Sleeper's status does on a live board. `p0` keeps the packed chance."""
    st = {}
    for y in range(2021, 2027):
        f = cache / f"roster_weekly_{y}.csv"
        if not f.exists():
            continue
        with f.open() as fh:
            for r in csv.DictReader(fh):
                if r.get("sleeper_id") and r.get("game_type") == "REG":
                    st[(y, int(r["week"]), r["sleeper_id"])] = r["status"]
    n = hit = sat = 0
    for r in A:
        r["p0"] = r["p"]
        x = st.get((r["s"], r["w"], r["id"]))
        if x is not None and x not in ("ACT", "INA") and r["p"] > 0:
            hit += 1
            sat += 1 - r["y"]
            r["p"], r["res"] = 0.0, x
        n += x is not None
    return {"rows": len(A), "rows_with_a_roster_status": n, "set_to_ruled_out": hit, "of_which_did_not_play": sat}


def build(cache: Path) -> list[dict]:
    A = AF.frame_a(cache)
    print("reserve fix", reserve_fix(A, cache))
    raw = {}
    for y in range(2021, 2026):
        for r in json.loads(gzip.decompress((ROOT / "data" / "training" / f"rows_{y}.json.gz").read_bytes())):
            raw[SF.row_key(r)] = r
    w = 2
    while (cache / f"matrix_rows_2026_{w:02d}.json").exists():
        for r in json.loads((cache / f"matrix_rows_2026_{w:02d}.json").read_text()):
            raw[SF.row_key(r)] = r
        w += 1
    for a in A:
        r = raw.get(f"{a['s']}|{a['w']}|{a['pos']}|{a['team']}|{a['id']}") or {}
        for k in EXTRA:
            a[k] = r.get(k)
        a["praw"] = r.get("practice")
    return A


if __name__ == "__main__":
    cache, outp = Path(sys.argv[1]), Path(sys.argv[2])
    A = build(cache)
    outp.mkdir(parents=True, exist_ok=True)
    (outp / "frame.json").write_text(json.dumps(A))
    from collections import Counter
    print(len(A), sorted(Counter(r["s"] for r in A).items()))
    print(Counter((r["status"], r["prac"]) for r in A if 0 < r["p"] < 1).most_common(30))
    print(Counter(r["pos"] for r in A))
