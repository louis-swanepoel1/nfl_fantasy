"""Key role, group B: the report's tables from .cache/research/keyrole/b_result.json (and b_joint_*.json).

    python3 scripts/dev/keyrole/b_report.py > /tmp/tables.md
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / ".cache" / "research" / "keyrole"
POS3 = ("RB", "WR", "TE")
CELLS = ["ALL", "RB", "WR", "TE", "weeks 1-6", "weeks 7-12", "weeks 13-18", "top 24/36/12", "the rest"]
NAMES = {"LEN": "`model.SHARE_WEIGHTS` length (`SHARE_WINDOW`)", "SHAPE": "`model.SHARE_WEIGHTS` shape (geometric r)",
         "FLOOR": "`model.HEALTHY_FLOOR`", "REL": "`model.HEALTHY_REL`", "PREV": "`model.PREV_SEASON_FACTOR`",
         "TEAMW": "`model.TEAM_WINDOW`", "ALLW": "`matrix.ALLOWED_WINDOW`", "ALLK": "`matrix.ALLOWED_K`",
         "CAP": "rule 1's matchup cap (`model.Matchups.factor`)"}


def pct(x, d=3):
    return "n/a" if x is None else f"{100 * x:+.{d}f}%"


def z(x):
    return "n/a" if x is None else f"{x:.2f}"


def pr(p):
    if not p or p.get("control") is None:
        return "n/a"
    return f"{100 * p['control']:.1f}% → {100 * p['path']:.1f}%"


def main():
    res = json.loads((OUT / "b_result.json").read_text())
    for fam, r in res.items():
        a = r["ALL"]
        print(f"\n#### {NAMES[fam]}: today {a['today']}\n")
        print(f"Outcome: **{r['outcome']}**. Control difference {r['control_max_abs_diff']}; largest move of a number on the grid "
              f"{r['largest_number_move']:.2f} points; Base inputs moved: {', '.join(sorted({n for m in r['moved_inputs'].values() for p in POS3 for n in m[p]})) or 'none'}.\n")
        print(f"Three readings (all rows): nested pick for 2027 **{a['value_2027']}** (picks by season {list(a['picks'].values())}); "
              f"pooled optimum {a['pooled_optimum']}, 90% bootstrap interval {a['optimum_interval_90']}; plateau centre {a['plateau_centre']}.\n")
        print("| Cell | Rows | Pick 2027 | Pick-right, close pairs | Pick-right z | Miss size change | z | Rows moved 0.05+ | their z | Verdict | Pooled optimum (90%) | Own value? |")
        print("|---|---|---|---|---|---|---|---|---|---|---|---|")
        for c in CELLS:
            x = r[c]
            it = x.get("interaction") or {}
            g = f", guard {x['guard']['season']} (z {x['guard']['z']})" if x.get("guard") else ""
            print(f"| {c} | {x['rows']:,} | {x['value_2027']} | {pr(x.get('pick_right'))} | {z((x.get('pick_right') or {}).get('z'))} | {pct(x['pooled'].get('pct'))} | {z(x['pooled'].get('z'))} "
                  f"| {x['targeted'].get('n', 0):,} | {z(x['targeted'].get('z'))} | {x['verdict']} ({x['path']}){g} | {x['pooled_optimum']} ({x['optimum_interval_90'][0]:g}–{x['optimum_interval_90'][1]:g}) "
                  f"| {'—' if c == 'ALL' else ('yes' if it.get('own_value') else 'no')}{'' if c == 'ALL' else ' (z ' + z(it.get('z')) + ')'} |")
        print("\nSeason by season (all rows; each season scored at the value picked on the seasons before it):\n")
        print("| Season | Value used | Pick-right, close pairs | Miss size change | z |")
        print("|---|---|---|---|---|")
        for Y, d in a["per_season"].items():
            print(f"| {Y} | {a['picks'][Y]} | {pr(a['pick_right']['seasons'].get(Y))} | {pct(d.get('pct'))} | {z(d.get('z'))} |")
        print(f"| 2021–26 | | {pr(a['pick_right'])} (z {z(a['pick_right'].get('z'))}) | {pct(a['pooled'].get('pct'))} | {z(a['pooled'].get('z'))} |")
        print("\nThe curve (each value against today's, whole history at that value; miss size change, + = smaller miss):\n")
        vals = list(a["curve"])
        print("| Value | " + " | ".join(vals) + " |")
        print("|---|" + "---|" * len(vals))
        for c in ("ALL",) + POS3:
            print(f"| {c} | " + " | ".join(f"{pct(r[c]['curve'][v]['pct'])} (z {z(r[c]['curve'][v]['z'])})" for v in vals) + " |")
    for p in sorted(OUT.glob("b_joint_*.json")):
        j = json.loads(p.read_text())
        print(f"\n#### key_role.joint_B ({p.name})\n\nSettings by season: `{json.dumps(j['settings'])}`\n")
        print("| Cell | Pick-right, close pairs | z | Miss size change | z | Rows moved 0.05+ | their z | Verdict | Passes |")
        print("|---|---|---|---|---|---|---|---|---|")
        for c in ("ALL",) + POS3:
            x = j[c]
            print(f"| {c} | {pr(x['pick_right'])} | {z(x['pick_right'].get('z'))} | {pct(x['pooled'].get('pct'))} | {z(x['pooled'].get('z'))} | {x['targeted'].get('n', 0):,} | {z(x['targeted'].get('z'))} | {x['verdict']} ({x['path']}) | {x['passes']} |")
        print("\n| Season | Pick-right | Miss size change | z |\n|---|---|---|---|")
        for Y, d in j["ALL"]["per_season"].items():
            print(f"| {Y} | {pr(j['ALL']['pick_right']['seasons'].get(Y))} | {pct(d.get('pct'))} | {z(d.get('z'))} |")


if __name__ == "__main__":
    main()
