"""Longer history, build step 1: the pre-2021 rows of the wide adoption window, rebuilt by one command (research
only; nothing live reads this; offline, numpy for the row code's matrix).

Every row comes from scripts/dev/seasonwt/build_rows.py's row code (Builder: matrix.week_rows, the pack format,
own_model.add_fields on a History reaching back to the first season built), one process per season, its Universe
ending at that season (as `build_rows.py build` does). Nothing is hand-copied. Raw files are fetched only when
missing (build_rows.fetch never refetches a file that exists).

    python scripts/dev/longhist/rows.py all            # 2012-2020, first 2012 (2020 not a warm-up) + manifest
    python scripts/dev/longhist/rows.py rebuilt        # 2020-2025, first 2020 (diagnostic rows_rebuilt_2020_25)
    python scripts/dev/longhist/rows.py compare        # 2012-2019 here against .cache/seasonwt/rows_<Y>.json.gz
    python scripts/dev/longhist/rows.py one 2019 --first 2012 --out .cache/longhist   # one season (used by all)

Output: .cache/longhist/rows_<Y>.json.gz (wide), .cache/longhist/rebuilt/rows_<Y>.json.gz (2020-25 on today's
code), .cache/longhist/manifest.json and a committed copy reports/longer_history_rows.json (per season: rows,
labelled share by position, sha256 of the file, the row-code signature, build seconds).
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "dev" / "seasonwt"))

OUT = ROOT / ".cache" / "longhist"
REBUILT = OUT / "rebuilt"
MANIFEST = OUT / "manifest.json"
COMMITTED = ROOT / "reports" / "longer_history_rows.json"
WIDE_FIRST = 2012
WIDE = list(range(2012, 2021))          # 2012-2019 and 2020 with history from 2012
REBUILT_SEASONS = list(range(2020, 2026))
POSITIONS = ("QB", "RB", "WR", "TE", "K", "DEF")


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def sha256(p: Path) -> str:
    """sha256 of the rows JSON (decompressed: a gzip header carries a time, the rows do not)."""
    return hashlib.sha256(gzip.decompress(Path(p).read_bytes())).hexdigest()


def files_signature() -> str:
    """sha256 over every scripts/*.py and the row builder at manifest time (the row code a rebuild would run)."""
    h = hashlib.sha256()
    for f in sorted((ROOT / "scripts").glob("*.py")) + [ROOT / "scripts/dev/seasonwt/build_rows.py"]:
        h.update(f.name.encode() + b"\0" + f.read_bytes())
    return h.hexdigest()[:16]


def code_signature() -> str:
    """sha256 over every module from scripts/ loaded in this process (the row code as it ran), by name. Seasons
    from 2018 load one module more (the PFR inputs' path), so their signature differs from earlier seasons'."""
    h = hashlib.sha256()
    for name, mod in sorted(sys.modules.items()):
        f = getattr(mod, "__file__", None) or ""
        if f.endswith(".py") and str(ROOT / "scripts") in f:
            h.update(name.encode() + b"\0" + Path(f).read_bytes())
    return h.hexdigest()[:16]


def build_one(season: int, first: int, out_dir: Path) -> dict:
    import build_rows as BR
    t = time.time()
    b = BR.Builder(BR.workdir(f"F{first}", range(first, season + 1)), first, season)
    rows = b.season(season)
    out_dir.mkdir(parents=True, exist_ok=True)
    p = out_dir / f"rows_{season}.json.gz"
    p.write_bytes(gzip.compress(json.dumps(rows, separators=(",", ":")).encode(), 6, mtime=0))
    info = summary(season, rows, p)
    info.update(first=first, build_seconds=round(time.time() - t, 1), code_signature=code_signature())
    (out_dir / f"rows_{season}.meta.json").write_text(json.dumps(info, indent=1))
    log(f"wrote {p} ({len(rows)} rows, {info['build_seconds']}s)")
    return info


def summary(season, rows, p) -> dict:
    n, lab = Counter(), Counter()
    for r in rows:
        n[r["pos"]] += 1
        lab[r["pos"]] += r.get("actual") is not None
    return {"season": season, "rows": len(rows), "file": str(Path(p).relative_to(ROOT)), "sha256": sha256(p),
            "by_position": {q: {"rows": n[q], "labelled_share": round(lab[q] / n[q], 3) if n[q] else None}
                            for q in POSITIONS}}


def run_many(seasons, first, out_dir) -> list[dict]:
    got = []
    for s in seasons:
        subprocess.run([sys.executable, __file__, "one", str(s), "--first", str(first), "--out", str(out_dir)],
                       check=True)
        got.append(json.loads((out_dir / f"rows_{s}.meta.json").read_text()))
    return got


def write_manifest(key: str, infos: list[dict]) -> None:
    man = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}
    for i in infos:                      # the rows' own hash, whatever wrote the file
        i["sha256"] = sha256(ROOT / i["file"])
    man[key] = {"built_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "seasons": infos,
                "command": f"python scripts/dev/longhist/rows.py {key}", "row_code_files_sha": files_signature(),
                "total_rows": sum(i["rows"] for i in infos),
                "build_seconds": round(sum(i["build_seconds"] for i in infos), 1)}
    OUT.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(man, indent=1))
    COMMITTED.write_text(json.dumps(man, indent=1) + "\n")


def compare_seasonwt() -> dict:
    """The rows built here against the season-weighting job's hand-run builds, field by field."""
    import build_rows as BR
    res = {}
    for s in range(2012, 2020):
        mine, ref = OUT / f"rows_{s}.json.gz", ROOT / ".cache" / "seasonwt" / f"rows_{s}.json.gz"
        if not (mine.exists() and ref.exists()):
            res[str(s)] = "missing"
            continue
        a, b = BR.load(mine), BR.load(ref)
        c = BR.compare(a, b)
        exact = sum(x == y for x, y in zip(a, b)) if len(a) == len(b) else None
        res[str(s)] = {"identical_files": sha256(mine) == sha256(ref), "rows_identical_in_order": exact,
                       **{k: v for k, v in c.items() if k != "differs"},
                       "differs": {f: {k: v for k, v in d.items() if k != "by_pos"} for f, d in c["differs"].items()}}
        log(s, res[str(s)]["identical_files"], c["share_equal"], list(c["differs"])[:8])
    (OUT / "compare_seasonwt.json").write_text(json.dumps(res, indent=1))
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["all", "rebuilt", "compare", "one", "manifest"])
    ap.add_argument("season", nargs="?", type=int)
    ap.add_argument("--first", type=int, default=WIDE_FIRST)
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args()
    if a.cmd == "one":
        build_one(a.season, a.first, Path(a.out))
    elif a.cmd == "all":
        write_manifest("all", run_many(WIDE, WIDE_FIRST, OUT))
    elif a.cmd == "rebuilt":
        write_manifest("rebuilt", run_many(REBUILT_SEASONS, 2020, REBUILT))
    elif a.cmd == "manifest":            # rewrite the manifest from the per-season meta files (no rebuild)
        for key, seasons, d in (("all", WIDE, OUT), ("rebuilt", REBUILT_SEASONS, REBUILT)):
            write_manifest(key, [json.loads((d / f"rows_{s}.meta.json").read_text()) for s in seasons])
    else:
        compare_seasonwt()


if __name__ == "__main__":
    main()
