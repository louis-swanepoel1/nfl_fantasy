"""QB and K chance of playing: served against played, by listing, final practice line and level. Research only
(standard library). Seen before registering; no recalibration is scored here.

    python scripts/dev/qbkcalib/diagnose.py <out folder>
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

IN_DOUBT_P = 0.95


def level(r) -> str:
    if r["pos"] == "QB":
        return "starter" if r["st"] else "active" if r["act"] else "rest"
    return "kicked last game" if r["last"] else "active" if r["act"] else "rest"


def table(rows, key) -> list[dict]:
    c = defaultdict(lambda: [0, 0.0, 0])
    for r in rows:
        k = key(r)
        c[k][0] += 1
        c[k][1] += r["p"]
        c[k][2] += r["y"]
    return [{"cell": k, "n": n, "served": round(100 * p / n, 1), "played": round(100 * y / n, 1)}
            for k, (n, p, y) in sorted(c.items(), key=lambda x: -x[1][0])]


def main():
    outp = Path(sys.argv[1])
    A = json.loads((outp / "frame.json").read_text())
    res = {}
    for pos in ("QB", "K", "DEF"):
        R = [r for r in A if r["pos"] == pos]
        live = [r for r in R if r["p"] > 0]
        d = {"rows": len(R), "ruled_out": sum(r["p"] <= 0 for r in R), "served_100": sum(r["p"] >= 1 for r in R),
             "between": sum(0 < r["p"] < 1 for r in R),
             "by_line_level": table(live, lambda r: f"{r['status'] or 'no status'} | {r['prac'] or 'no practice line'} | {level(r)}"),
             "by_level": table(live, level)}
        fl = [r for r in live if r["p"] < IN_DOUBT_P or r["listed"]]
        un = [r for r in live if r["p"] < IN_DOUBT_P and not r["listed"]]
        d["in_doubt"] = {"rows_not_ruled_out": len(live), "flagged": len(fl), "flagged_unlisted": len(un),
                         "flagged_unlisted_played": sum(r["y"] for r in un)}
        top = [r for r in live if level(r) in ("starter", "kicked last game")]
        tu = [r for r in top if r["p"] < IN_DOUBT_P and not r["listed"]]
        d["in_doubt_top_level"] = {"rows": len(top), "unlisted": sum(not r["listed"] for r in top),
                                   "flagged_unlisted": len(tu), "played": sum(r["y"] for r in tu),
                                   "by_season": {s: [sum(1 for r in tu if r["s"] == s), sum(1 for r in top if r["s"] == s and not r["listed"])]
                                                 for s in range(2021, 2027)}}
        res[pos] = d
        print(f"== {pos}: {d['rows']} rows, ruled out {d['ruled_out']}, served 100% {d['served_100']}, between {d['between']}")
        for x in d["by_level"]:
            print("   ", x)
        for x in d["by_line_level"][:26]:
            if x["n"] >= 8:
                print("     ", x)
        print("   in doubt", d["in_doubt"], "\n   top level", d["in_doubt_top_level"])
    (outp / "diagnose.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
