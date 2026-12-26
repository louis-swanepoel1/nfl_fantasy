#!/usr/bin/env python3
"""guard_pairs.py: the season guard's rows for the later-week line estimate's volume reader (data/season_guard.json,
id line_estimate_volume; reports/line_estimate_live.md, "Switched on (26 Dec 2026)"). Standard library only.

    python3 scripts/dev/lineest/guard_pairs.py pairs [SEASON ...]   # frame_SKILL_<s>.json -> pairs_<s>.json.gz
    python3 scripts/dev/lineest/guard_pairs.py eval [SEASON ...]    # each season's guard walk from its pairs file

Reads the frame scripts/dev/lineest/frame.py writes (.cache/lineest/frame_SKILL_<season>.json, rebuilt from raw:
lines.py run, frame.py rows, frame.py run <season>) and writes, per season, the pairs file in the guard's one format
(reports/season_guard_arm.md, "The pairs file"):

    .cache/guard/line_estimate_volume/pairs_<season>.json.gz   (gzip, mtime 0)
    {"version": 1, "id", "pos": "RB,WR,TE", "season", "through_week", "arms": {"off": "e0", "on": "pick"},
     "rows": [[week, team_game, off, on, actual], ...], "keys": [gsis id, ...]}

rows come from season_guard.frame_pairs (off = today's estimate, on = the nested pick; the served RB/WR/TE later-week
number on the rows that read the estimated line; week = the target week). `eval` runs season_guard.update, the one
evaluator, on each season's rows and prints its state: descriptive, it decides and switches nothing.
"""
from __future__ import annotations

import gzip
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import season_guard as SG  # noqa: E402

GUARD_ID = "line_estimate_volume"
FRAME = ROOT / ".cache" / "lineest"
OUT = ROOT / ".cache" / "guard" / GUARD_ID
SEASONS = (2021, 2022, 2023, 2024, 2025, 2026)
VERSION = 1


def entry(path=SG.DEFAULT) -> dict:
    doc, warns = SG.load(path)
    if warns:
        raise SystemExit(f"{path}: {warns[0]}")
    e = next((x for x in doc["changes"] if x.get("id") == GUARD_ID), None)
    if e is None:
        raise SystemExit(f"no entry {GUARD_ID} in {path}")
    return e


def pairs_doc(e: dict, season: int, frame_rows) -> dict:
    rows = SG.frame_pairs(e, frame_rows)
    if not rows:
        raise SystemExit(f"{season}: no graded line-reading RB/WR/TE row")
    if all(r["off"] == r["on"] for r in rows):
        raise SystemExit(f"{season}: off equals on on all {len(rows)} rows: the frame's control arm was built with "
                         "the line-estimate reader on (frame.py must run with control.force_off); no pairs written")
    return {"version": VERSION, "id": GUARD_ID, "pos": e["pos"], "season": int(season),
            "through_week": max(r["week"] for r in rows), "arms": dict(zip(("off", "on"), SG.FRAME_ARMS)),
            "rows": [[r["week"], r["cluster"], r["off"], r["on"], r["actual"]] for r in rows],
            "keys": [r["key"] for r in rows]}


def write(doc: dict, out: Path = OUT) -> Path:
    out.mkdir(parents=True, exist_ok=True)
    f = out / f"pairs_{doc['season']}.json.gz"
    raw = json.dumps(doc, separators=(",", ":")).encode()
    f.write_bytes(gzip.compress(raw, mtime=0))
    return f


def read(season: int, out: Path = OUT) -> dict:
    return json.loads(gzip.decompress((out / f"pairs_{season}.json.gz").read_bytes()))


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if not argv or argv[0] not in ("pairs", "eval"):
        print(__doc__)
        return 2
    seasons = [int(x) for x in argv[1:]] or list(SEASONS)
    e = entry()
    for s in seasons:
        if argv[0] == "pairs":
            fr = json.loads((FRAME / f"frame_SKILL_{s}.json").read_text())["rows"]
            doc = pairs_doc(e, s, fr)
            f = write(doc)
            changed = sum(1 for r in doc["rows"] if r[2] != r[3])
            print(f"{s}: {len(doc['rows'])} rows ({changed} changed), weeks to {doc['through_week']} -> {f} "
                  f"({f.stat().st_size} bytes)")
        else:
            doc = read(s)
            st = SG.update(e, s, doc["rows"])["seasons"][str(s)]
            last = st["path"][-1]
            print(f"{s}: {st['state']} flag_after_week {st['flag_after_week']} weeks {st['weeks_graded']} "
                  f"rows {last['rows']} points {last['points']:+.1f} z {last['z']} | path z "
                  + " ".join(f"{r['week']}:{r['z']}" for r in st["path"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
