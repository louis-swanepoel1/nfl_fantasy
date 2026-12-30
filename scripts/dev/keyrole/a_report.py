"""Key role, group A: the tables of reports/research_key_role.md section A, from the saved results (no scoring).

    python3 scripts/dev/keyrole/a_report.py     # prints the markdown tables; the report embeds them
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import a_common as A  # noqa: E402

YS = [str(y) for y in A.SEASONS]


def L(name):
    p = A.OUT / name
    return json.loads(p.read_text()) if p.exists() else {}


def pct(x, nd=2):
    return "–" if x is None else f"{100 * x:+.{nd}f}%"


def z(x):
    return "–" if x is None else f"{x:+.2f}"


def f1(title, x, unit="miss size"):
    pr = x.get("pick_right") or {}
    o = [f"**{title}** — today {x['today']}, value for 2027 **{x['value_2027']}**; pooled optimum {x['pooled_optimum']} "
         f"(90% interval {x['optimum_interval_90'][0]:g} to {x['optimum_interval_90'][1]:g}), plateau centre {x['plateau_centre']:g}. "
         f"Verdict: {x['verdict']} ({x.get('path') or 'no path'})" + (f", season guard {x['guard']}" if x.get("guard") else "") + ".", "",
         "| | " + " | ".join(YS) + " | pooled |", "|---|" + "---|" * (len(YS) + 1)]
    if pr:
        o.append("| Pick-right, close pairs: today → nested | " + " | ".join(
            f"{pr['seasons'][y]['control']} → {pr['seasons'][y]['path']}" if pr["seasons"].get(y, {}).get("pairs") else "–" for y in YS)
            + f" | {pr.get('control')} → {pr.get('path')} (z {z(pr.get('z'))}, {pr.get('pairs')} pairs) |")
    ps = x["per_season"]
    o.append(f"| {unit} change, + better (z) | " + " | ".join(f"{pct(ps[y].get('pct'))} ({z(ps[y].get('z'))})" if y in ps else "–" for y in YS)
             + f" | {pct(x['pooled'].get('pct'))} ({z(x['pooled'].get('z'))}) |")
    o.append("| rows | " + " | ".join(str(ps[y].get("n")) if y in ps else "–" for y in YS) + f" | {sum(ps[y].get('n', 0) for y in ps)} |")
    o.append("| value scored (picked on earlier seasons) | " + " | ".join(f"{x['picks'].get(y)}" for y in YS) + " | |")
    t = x.get("targeted") or {}
    o += ["", f"Targeted rows (the number moves 0.05+): {t.get('n', 0)} rows, {pct(t.get('pct'))} (z {z(t.get('z'))}). "
          "Curve, each value against today's, pooled: " + ", ".join(f"{v}: {pct(c['pct'])}" for v, c in sorted(x["curve"].items(), key=lambda kv: float(kv[0]))) + ".", ""]
    return "\n".join(o)


def f2(title, x):
    ps, ts, ds = x["per_season"], x["today_stats"], x["derived_stats"]
    cell = lambda s: "–" if not s or s.get("hit_rate") is None else f"{s['flagged']} · {100 * s['hit_rate']:.0f}% · {s['lift']:.2f}"  # noqa: E731
    o = [f"**{title}** — today {x['today']}, value for 2027 **{x['value_2027']}**; pooled optimum {x['pooled_optimum']} "
         f"(90% interval {x['optimum_interval_90'][0]:g} to {x['optimum_interval_90'][1]:g}), plateau centre {x['plateau_centre']:g}. "
         f"Verdict: {x['verdict']} ({x.get('path') or 'no path'})" + (f", season guard {x['guard']}" if x.get("guard") else "")
         + (" — THIN" if x.get("thin") else "") + ".", "",
         "| | " + " | ".join(YS) + " | 2021–26 |", "|---|" + "---|" * (len(YS) + 1),
         "| Today's cut: flagged · hit rate · lift | " + " | ".join(cell(ts.get(y)) for y in YS) + f" | {cell(ts.get('all'))} |",
         "| 2027 value: flagged · hit rate · lift | " + " | ".join(cell(ds.get(y)) for y in YS) + f" | {cell(ds.get('all'))} |",
         "| Excess hits per candidate row, nested − today (z) | " + " | ".join(f"{ps[y].get('gain'):+.4f} ({z(ps[y].get('z'))})" if y in ps else "–" for y in YS)
         + f" | {x['pooled'].get('gain'):+.4f} ({z(x['pooled'].get('z'))}) |",
         "| cut scored (picked on earlier seasons) | " + " | ".join(f"{x['picks'].get(y)}" for y in YS) + " | |"]
    t = x.get("targeted") or {}
    o += ["", f"Rows whose flag changes: {t.get('n', 0)}, z {z(t.get('z'))}. By cut (flagged · hit rate · lift, 2021–26): "
          + "; ".join(f"{v}: {cell(s)}" for v, s in sorted(x["hit_by_value"].items(), key=lambda kv: float(kv[0]))) + ".", ""]
    return "\n".join(o)


def main():
    sp, rt, jr, wk = L("a_spikes_result.json"), L("a_returns_result.json"), L("a_joint_returns.json"), L("a_walk_result.json")
    out = []
    if sp:
        out.append("#### spikes.SNAP_STEP (F2)\n")
        out += [f2(f"SNAP_STEP, {c}" + (" (the primary: one value)" if c == "ALL" else " (cell)"), sp["SNAP_STEP"][c]) for c in ("ALL", "RB", "WR", "TE")]
        out.append("#### spikes.SHARE_STEP (F2, per position)\n")
        out += [f2(f"SHARE_STEP, {c}", sp["SHARE_STEP"][c]) for c in ("RB", "WR", "TE")]
    if rt:
        for k in ("LEAD", "INFLATED"):
            out.append(f"#### returns.{k} (F1 on the fill-in's later-weeks number, per position)\n")
            out += [f1(f"{k}, {c}", rt[k][c]) for c in ("RB", "WR", "TE")]
        out.append("#### returns.WINDOW (one value, all three positions)\n")
        out.append(f1("WINDOW", rt["WINDOW"]["ALL"]))
    if jr:
        out.append("#### key_role.joint_A, returns block (LEAD and INFLATED together at each season's nested picks)\n")
        out += ["| cell | " + " | ".join(YS) + " | pooled | targeted | pick-right close pairs | verdict |", "|---|" + "---|" * (len(YS) + 4)]
        for c, x in jr["cells"].items():
            pr = x["pick_right"]
            out.append(f"| {c} | " + " | ".join(f"{pct(x['per_season'][y].get('pct'))} ({z(x['per_season'][y].get('z'))})" for y in YS)
                       + f" | {pct(x['pooled'].get('pct'))} ({z(x['pooled'].get('z'))}) | {x['targeted'].get('n')} rows, z {z(x['targeted'].get('z'))} "
                       f"| {pr['control']} → {pr['path']} (z {z(pr['z'])}) | {x['verdict']} ({x['path']}) |")
        out.append("")
    for fam, title in (("KALR", "own_model.KAL_RATIOS, the ratio behind om_b_kal"), ("KALS", "own_model.KAL_SEASON"),
                       ("TPASS", "own_model.TREND.pass_rate"), ("TFORM", "own_model.TREND.form"), ("TU", "own_model.TREND.usage (F4 proxy: Base plus the trigger as two added inputs)")):
        r = wk.get(fam)
        if not r:
            continue
        out.append(f"#### {title}\n")
        if "control_max_abs_diff" in r:
            out.append(f"Control check: today's value walked through the variant path differs from the control walk by at most {r['control_max_abs_diff']:g} points (exactly 0).\n")
        out += [f1(f"{fam}, {p}", r[p], "Base miss size") for p in ("RB", "WR", "TE") if p in r]
    if wk.get("OBSV"):
        out.append("#### own_model.OBS_VAR\n")
        out.append(f"{wk['OBSV'].get('outcome')}. om_* fields moved at each scale (any position): {json.dumps(wk['OBSV'].get('fields_moved'))}.\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
