"""Key role, group C: the report's tables from .cache/research/keyrole/c_result.json, c_flag_result.json, c_joint_*.json.

    python3 scripts/dev/keyrole/c_report.py > tables.md
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import b_report as B  # noqa: E402

OUT = B.OUT
pct, z, pr = B.pct, B.z, B.pr
NAMES = {"NOISE": "`model.NOISE_WEIGHT`", "BIGPASS": "`model.BIG_PASS_GAME`", "CORESH": "`model.RB_CORE_SHARE` (judged on RB rows)",
         "RANK": "`model.RANK_RATIO`", "JUMP": "`model.RB_INFLATED_JUMP` (judged on RB rows)", "COREG": "`model.CORE_MIN_GAMES`"}


def f1(title, r):
    a = r["ALL"]
    oth = r.get("other positions")
    print(f"\n#### {title}: today {a['today']}\n")
    print(f"Outcome: **{r['outcome']}**. Control difference {r['control_max_abs_diff']}; largest move of a number on the grid "
          f"{r['largest_number_move']:.2f} points." + (f" Other positions' numbers at these picks: {pct(oth.get('pct'))} (z {z(oth.get('z'))}, {oth.get('n', 0):,} rows)." if oth else "") + "\n")
    print(f"Three readings: nested pick for 2027 **{a['value_2027']}** (picks by season {list(a['picks'].values())}); "
          f"pooled optimum {a['pooled_optimum']}, 90% bootstrap interval {a['optimum_interval_90']}; plateau centre {a['plateau_centre']}.\n")
    print("| Cell | Rows | Pick 2027 | Pick-right, close pairs | Pick-right z | Miss size change | z | Rows moved 0.05+ | their z | Verdict | Pooled optimum (90%) | Own value? |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    cells = [c for c, x in r.items() if isinstance(x, dict) and "picks" in x]
    for c in cells:
        x = r[c]
        it = x.get("interaction") or {}
        g = f", guard {x['guard']['season']} (z {x['guard']['z']})" if x.get("guard") else ""
        print(f"| {c} | {x['rows']:,} | {x['value_2027']} | {pr(x.get('pick_right'))} | {z((x.get('pick_right') or {}).get('z'))} | {pct(x['pooled'].get('pct'))} | {z(x['pooled'].get('z'))} "
              f"| {x['targeted'].get('n', 0):,} | {z(x['targeted'].get('z'))} | {x['verdict']} ({x['path']}){g} | {x['pooled_optimum']} ({x['optimum_interval_90'][0]:g}–{x['optimum_interval_90'][1]:g}) "
              f"| {'—' if c == 'ALL' else ('yes' if it.get('own_value') else 'no')}{'' if c == 'ALL' else ' (z ' + z(it.get('z')) + ')'} |")
    print("\nSeason by season (each season scored at the value picked on the seasons before it):\n")
    print("| Season | Value used | Pick-right, close pairs | Miss size change | z |")
    print("|---|---|---|---|---|")
    for Y, d in a["per_season"].items():
        print(f"| {Y} | {a['picks'][Y]} | {pr(a['pick_right']['seasons'].get(Y))} | {pct(d.get('pct'))} | {z(d.get('z'))} |")
    print(f"| 2021–26 | | {pr(a['pick_right'])} (z {z(a['pick_right'].get('z'))}) | {pct(a['pooled'].get('pct'))} | {z(a['pooled'].get('z'))} |")
    print("\nThe curve (each value against today's, whole history at that value; miss size change, + = smaller miss):\n")
    vals = list(a["curve"])
    print("| Value | " + " | ".join(vals) + " |")
    print("|---|" + "---|" * len(vals))
    for c in [c for c in ("ALL", "RB", "WR", "TE") if c in r and "curve" in r[c]]:
        print(f"| {c} | " + " | ".join(f"{pct(r[c]['curve'][v]['pct'])} (z {z(r[c]['curve'][v]['z'])})" for v in vals) + " |")


def f4(title, r):
    print(f"\n#### {title} ({r['family']})\n\nOutcome: **{r['outcome']}**.\n")
    print("| Position | Rows | Added input at today's value against plain Base | z | Nested pick 2027 | Nested path against today's value | z | Largest move between grid values | Pooled optimum (90%) |")
    print("|---|---|---|---|---|---|---|---|---|")
    for p in ("RB", "WR", "TE"):
        if p in r:
            x = r[p]
            b = x["added_input_at_today_vs_base"]
            print(f"| {p} | {x['rows']:,} | {pct(b.get('pct'))} | {z(b.get('z'))} | {x['value_2027']} | {pct(x['pooled'].get('pct'))} | {z(x['pooled'].get('z'))} | {x['largest_move_between_values']:.3f} pts | {x['pooled_optimum']} ({x['optimum_interval_90'][0]:g}–{x['optimum_interval_90'][1]:g}) |")
    for p in ("RB", "WR", "TE"):
        if p in r:
            print(f"\n{p} curve (against today's value): " + ", ".join(f"{v}: {pct(c['pct'])}" for v, c in r[p]["curve"].items()))


def flag(r):
    a = r["ALL"]
    print(f"\n#### `model.BIG_FAVOURITE`, rule 2's depth flag (F2): today 7.0\n\nOutcome: **{r['outcome']}**. {r['note']}\n")
    print("| Cell | Candidate rows | Their hit rate | Pick 2027 | Extra hits a row against today's cut | z | Rows whose flag changes | their z | Verdict | Pooled optimum (90%) |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for c in ("ALL", "WR", "TE"):
        x = r[c]
        print(f"| {c} | {x['rows']:,} | {100 * x['candidate_hit_rate']:.1f}% | {x['value_2027']} | {x['pooled'].get('gain'):+.4f} | {z(x['pooled'].get('z'))} | {x['targeted'].get('n', 0):,} | {z(x['targeted'].get('z'))} | {x['verdict']} ({x['path']}) | {x['pooled_optimum']} ({x['optimum_interval_90'][0]:g}–{x['optimum_interval_90'][1]:g}) |")
    print("\nBy cut (all candidates 2021–26): flagged rows, their hit rate, lift over the candidates' rate, extra hits a row; then flagged (hit rate) by season.\n")
    print("| Cut | Flagged | Hit rate | Lift | Extra hits a row | " + " | ".join(str(s) for s in range(2021, 2027)) + " |")
    print("|---|---|---|---|---|" + "---|" * 6)
    for v, t in a["flag_table"].items():
        print(f"| {v} | {t['flagged']:,} | {100 * t['hit_rate']:.1f}% | {t['hit_rate'] / a['candidate_hit_rate']:.2f} | {t['excess_per_row']:+.4f} | "
              + " | ".join(f"{t['by_season'][str(s)][0]} ({'n/a' if t['by_season'][str(s)][1] is None else format(100 * t['by_season'][str(s)][1], '.0f') + '%'})" for s in range(2021, 2027)) + " |")
    print("\n| Season | Cut used | Extra hits a row against today's | z |\n|---|---|---|---|")
    for Y, d in a["per_season"].items():
        print(f"| {Y} | {a['picks'][Y]} | {d.get('gain'):+.4f} | {z(d.get('z'))} |")


def joint(p):
    j = json.loads(p.read_text())
    print(f"\n#### {p.stem} (groups {', '.join(j['groups'])})\n\nSettings by season: `{json.dumps(j['settings'])}`\n")
    print("| Cell | Pick-right, close pairs | z | Miss size change | z | Rows moved 0.05+ | their z | Verdict | Passes |")
    print("|---|---|---|---|---|---|---|---|---|")
    for c in ("ALL", "RB", "WR", "TE"):
        x = j[c]
        g = f", guard {x['guard']['season']} (z {x['guard']['z']})" if x.get("guard") else ""
        print(f"| {c} | {pr(x['pick_right'])} | {z(x['pick_right'].get('z'))} | {pct(x['pooled'].get('pct'))} | {z(x['pooled'].get('z'))} | {x['targeted'].get('n', 0):,} | {z(x['targeted'].get('z'))} | {x['verdict']} ({x['path']}){g} | {x['passes']} |")
    print("\n| Season | Pick-right | Miss size change | z |\n|---|---|---|---|")
    for Y, d in j["ALL"]["per_season"].items():
        print(f"| {Y} | {pr(j['ALL']['pick_right']['seasons'].get(Y))} | {pct(d.get('pct'))} | {z(d.get('z'))} |")


def main():
    res = json.loads((OUT / "c_result.json").read_text())
    for fam, name in NAMES.items():
        if fam in res:
            f1(name, res[fam])
    for pos in ("RB", "TE"):
        if "UHL" in res:
            f1(f"`own_model.USAGE_HL` {pos}", res["UHL"][pos])
    flag(json.loads((OUT / "c_flag_result.json").read_text()))
    for k, t in (("PPO", "`own_model.LEVEL_PPO_PRIOR`"), ("TOP", "`own_model.LEVEL_TOP`"), ("BRK", "`own_model.BRK_K`")):
        if k in res:
            f4(t, res[k])
    for p in sorted(OUT.glob("c_joint_*.json")):
        joint(p)


if __name__ == "__main__":
    main()
