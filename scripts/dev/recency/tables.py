"""Recency research: the report's tables from the result files in .cache/recency (stdlib).
    python3 scripts/dev/recency/tables.py [champ|refit]        reports/research_recency_weight.md"""
from __future__ import annotations

import json
import sys
from pathlib import Path

WORK = Path(__file__).resolve().parents[3] / ".cache" / "recency"
SUB = ("games 1-3", "games 4-7", "games 8+", "big gap", "teammate out", "QB change", "returner", "new team")


def pc(x):
    return "n/a" if x is None else f"{100 * x:+.2f}%"


def champ():
    for fam in ("blend", "hl", "rb", "gate", "adapt", "qb", "form"):
        f = WORK / f"champ_{fam}.json"
        if not f.exists():
            continue
        d = json.loads(f.read_text())
        print(f"\n#### {fam}\n")
        print("| Variant | Pos | Pooled (z) | Seasons won/tied | 2021 .. 2026 % | 2026 (z) | " + " | ".join(SUB) + " |")
        print("|---|---|---|---|---|---|" + "---|" * len(SUB))
        for name, by in d.items():
            for pos, r in by.items():
                seas = " ".join(f"{100 * (v or 0):+.2f}" for v in r["seasons"].values())
                subs = " | ".join(f"{pc(r['subsets'][s]['pct'])} (z {r['subsets'][s]['z']})" if r["subsets"].get(s, {}).get("n")
                                  else "n 0" for s in SUB)
                print(f"| {name} | {pos} | {pc(r['pct'])} (z {r['z']}) | {r['won']}/6 | {seas} | {pc(r['s26'])} (z {r['z26']}) | {subs} |")


def refit():
    for pos in ("WR", "TE", "RB"):
        f = WORK / f"refit_{pos}.json"
        if not f.exists():
            continue
        d = json.loads(f.read_text())
        print(f"\n#### {pos}\n")
        print("| Variant | Number | Pooled (z) | Seasons won/tied | 2021 .. 2026 % | Most-moved fifth | ... starters | Top 12 | Top 24 | 2-SE | Sound |")
        print("|---|---|---|---|---|---|---|---|---|---|---|")
        cell = lambda c: "n 0" if not c.get("n") else f"{pc(c['pct'])} (z {c['z']:+.1f}, n {c['n']})"  # noqa: E731
        for name, by in d.items():
            for lab, r in by.items():
                if lab == "control":
                    continue
                seas = " ".join(f"{100 * v[0]:+.2f}" for v in r["seasons"].values())
                print(f"| {name} | {lab} | {pc(r['pct'])} (z {r['z']:+.1f}) | {r['won_or_tied']}/6 | {seas} | {cell(r['moved'])} | "
                      f"{cell(r['moved_st'])} | {cell(r['top12'])} | {cell(r['top24'])} | {'pass' if r['two_se'] else 'fail'} | "
                      f"{'pass' if r['sound'] else 'fail'} |")


if __name__ == "__main__":
    for a in sys.argv[1:] or ["champ", "refit"]:
        {"champ": champ, "refit": refit}[a]()
