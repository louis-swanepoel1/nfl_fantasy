"""Compare a re-run's scores with the recorded ones, leaf by leaf. Standard library; research only.

    python3 scripts/dev/qbdoubt/compare.py [<new scores.json>] [<recorded json>]

Defaults: .cache/research/qbdoubt/scores.json against reports/registry/qb_in_doubt_cut.json. The new scores are put
through run.py's strip() first (lists over 200 values become "[n values]", as the recorded file was written).
Every leaf of the recorded file is compared. Allowed to differ: strings that are paths (they hold a '/', end in
.json or .gz, or are '.cache'), only. Anything else that differs is listed (numbers, booleans, other strings, missing leaves); fields only in
the new file are listed apart (additions, not differences). Exit status 1 on any difference.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def strip(d):
    if isinstance(d, dict):
        return {str(k): strip(v) for k, v in d.items()}
    if isinstance(d, (list, tuple)):
        return f"[{len(d)} values]" if len(d) > 200 else [strip(x) for x in d]
    return d


def leaves(d, at=()):
    if isinstance(d, dict):
        for k, v in d.items():
            yield from leaves(v, at + (str(k),))
    elif isinstance(d, list):
        for i, v in enumerate(d):
            yield from leaves(v, at + (str(i),))
    else:
        yield at, d


def is_path(v) -> bool:
    return isinstance(v, str) and ("/" in v or v.endswith((".json", ".gz")) or v in (".cache", "."))


def main():
    a = sys.argv[1:]
    new = strip(json.loads(Path(a[0] if a else ROOT / ".cache" / "research" / "qbdoubt" / "scores.json").read_text()))
    old = json.loads(Path(a[1] if len(a) > 1 else ROOT / "reports" / "registry" / "qb_in_doubt_cut.json").read_text())
    n_new = dict(leaves(new))
    counts = {"leaves": 0, "numeric": 0, "boolean": 0, "null": 0, "string": 0, "path_strings": 0}
    diff, paths = [], []
    for at, v in leaves(old):
        counts["leaves"] += 1
        kind = ("boolean" if isinstance(v, bool) else "numeric" if isinstance(v, (int, float)) else
                "null" if v is None else "string")
        counts[kind] += 1
        if at not in n_new:
            diff.append((at, v, "<missing>"))
            continue
        w = n_new[at]
        if type(v) is type(w) and v == w:
            continue
        if is_path(v) and is_path(w):
            counts["path_strings"] += 1
            paths.append((at, v, w))
            continue
        diff.append((at, v, w))
    added = [at for at in n_new if at not in dict(leaves(old))]
    print("compared:", counts)
    print("path strings that differ (allowed):", len(paths))
    for at, v, w in paths:
        print("   ", "/".join(at), ":", v, "->", w)
    print("differences:", len(diff))
    for at, v, w in diff:
        print("   ", "/".join(at), ":", v, "->", w)
    tops = sorted({at[0] for at in added})
    print(f"only in the new scores (additions): {len(added)} leaves under {tops}")
    sys.exit(1 if diff else 0)


if __name__ == "__main__":
    main()
