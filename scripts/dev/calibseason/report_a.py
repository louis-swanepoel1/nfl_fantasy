"""Calib-season Part A: write the 'part_a' key of reports/research_calib_season.json and the Part A section of
reports/research_calib_season.md from .cache/calib_season/part_a.json (base_calib.py score). Standard library."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / ".cache" / "calib_season" / "part_a.json"
JS, MD = ROOT / "reports" / "research_calib_season.json", ROOT / "reports" / "research_calib_season.md"
START, END = "<!-- part-a:start -->", "<!-- part-a:end -->"
TODAY_TXT = {"CALIB_EDGES": "(3,5,7,9,12,15,20)", "fixed": "(3,5,7,9,12,15,20)"}
BLEND = {
    "CALIB_EDGES": "moves QB and DEF only; no RB, WR or TE Base number moves. The Blend's export spec still records "
                   "CALIB_EDGES (blend_model.py, `spec[\"calib\"]`), so a changed module value would change that "
                   "fingerprint: a per-position value would be needed. Nothing passes, so nothing to do.",
    "CALIB_MIN": "as CALIB_EDGES: QB and DEF only; recorded in the Blend's export spec. Nothing passes.",
    "LAD_EPS": "read by the Blend's Base member (train_blend.py fits it with own_model.LAD_EPS): a change needs a "
               "FIELDS_VERSION bump and a blend-train rebuild, a separate owner decision. Nothing passes.",
    "RIDGE": "RB, WR and TE values are read by the Blend's Base member (train_blend.py, own_model.RIDGE): a change "
             "there needs a FIELDS_VERSION bump and a blend-train rebuild, a separate owner decision. QB and DEF are "
             "not Blend positions.",
    "SNAP_DEFAULT": "snap4 and snap_x_imp are Base inputs at RB, WR and TE and store fields: a change needs a "
                    "FIELDS_VERSION bump and a blend-train rebuild, a separate owner decision. Nothing passes.",
    "matrix.RIDGE": "not read by the Blend or by Base.",
}


def pct(x, d=2):
    return "n/a" if x is None else f"{100 * x:+.{d}f}%"


def zf(z):
    return "n/a" if z is None else f"{z:+.2f}"


def val(v):
    return TODAY_TXT.get(v, str(v)) if isinstance(v, str) else f"{v:g}"


def bins(const, v):
    if const == "CALIB_EDGES":
        return "today's edges" if v == "fixed" else f"{v} bin{'s' if v != 1 else ''}"
    return val(v)


def runs(const, picks):
    out, items = [], sorted(picks.items(), key=lambda kv: int(kv[0]))
    i = 0
    while i < len(items):
        j = i
        while j + 1 < len(items) and items[j + 1][1]["value"] == items[i][1]["value"]:
            j += 1
        y = items[i][0] if i == j else f"{items[i][0]}-{str(items[j][0])[2:]}"
        out.append(f"{bins(const, items[i][1]['value'])} ({y})")
        i = j + 1
    return ", ".join(out)


def result(c):
    if c["passes"]:
        g = c["nested"].get("guard")
        return "**PASSES**" + (f" (season guard {g})" if g else "")
    return "MEASURED-stands: " + "; ".join(c["why_stands"])


def row(c):
    f, n, pr = c["fixed"], c["nested"], (c["fixed"]["pick_right"]["pooled"] or {})
    o = c["optimum"]
    thin = " (thin: pooled value)" if c["thin"] else ""
    blocks = ", ".join(f"{b['season']} (z {zf(b['z'])})" for b in (n["season_block"] or [])) or "none"
    return (f"| {c['const']} | {c['pos']} | {c['n']:,} ({c['window']}){thin} | {bins(c['const'], c['today'])} | "
            f"{runs(c['const'], c['nested_picks'])} | {bins(c['const'], o['best'])} [{bins(c['const'], o['lo'])}, "
            f"{bins(c['const'], o['hi'])}] | {', '.join(bins(c['const'], v) for v in c['own_rule']['plateau'])} | "
            f"**{bins(c['const'], c['derived'])}** ({c['rule']['kind']}, {c['derived_from']}) | "
            f"{f['pooled']['mae_a']:.4f} → {f['pooled']['mae_b']:.4f} ({pct(f['pooled']['pct'])}, z {zf(f['pooled']['z'])}) | "
            f"{100 * pr.get('today', 0):.2f}% → {100 * pr.get('new', 0):.2f}% (z {zf(pr.get('z'))}) | "
            f"{pct(n['pooled']['pct'])} (z {zf(n['pooled']['z'])}) | {zf(n['targeted']['z'])} (n {n['targeted']['n']:,}) | "
            f"{blocks} | {result(c)} |")


def seasons_line(c):
    f, n, pr = c["fixed"]["seasons"], c["nested"]["seasons"], c["fixed"]["pick_right"]["seasons"]
    parts = []
    for s in sorted(f, key=int):
        d, p = f[s], pr.get(s) or {}
        po = " (pooled only)" if int(s) in c["pooled_only"] else ""
        parts.append(f"{s}{po}: n {d['n']}, MAE {d['mae_a']:.3f} → {d['mae_b']:.3f} (z {zf(d['z'])}; nested z "
                     f"{zf((n.get(s) or {}).get('z'))}), pick-right {100 * p.get('today', 0):.1f}% → "
                     f"{100 * p.get('new', 0):.1f}%")
    return f"- **{c['const']} {c['pos']}** (today {bins(c['const'], c['today'])} → {bins(c['const'], c['derived'])}): " \
        + "; ".join(parts) + "."


def views_row(c):
    v = c["fixed"]["views"]
    cells = [f"{pct(v[k]['pct'])} (z {zf(v[k]['z'])}, n {v[k]['n']:,})" for k in
             ("weeks 1-6", "weeks 7-12", "weeks 13-17", "starters", "rest")]
    fired = f"{pct(v['fired']['pct'])} (z {zf(v['fired']['z'])}, n {v['fired']['n']:,})" if "fired" in v else ""
    return f"| {c['const']} | {c['pos']} | {bins(c['const'], c['derived'])} | " + " | ".join(cells) + f" | {fired} |"


def curve_line(c):
    cur = ", ".join(f"{bins(c['const'], json.loads(g) if g.replace('.', '').isdigit() else g)}: {m:.4f}"
                    for g, m in c["curve"].items())
    return f"- {c['const']} {c['pos']} (today {c['curve_today']:.4f}): {cur}."


def section(r):
    cells = list(r["cells"].values())
    mcells = list(r["matrix_ridge"]["cells"].values())
    inv = r["inventory"]
    L = [START, "## Part A: the Base calibration and shrinkage constants", ""]
    passed = [c for c in cells + mcells if c["passes"]]
    L += [f"Registered in `reports/registry/calib_season_20261227.jsonl` (idea `base_calib`, primary `nested_rule`) "
          "before any score. Base only (own_model through `own_model_eval.walk_window`), rolling origin, paired on "
          "identical graded rows, SE clustered by team-game, seasons at equal weight. Window: QB, K, DEF 2013-26 "
          "(2013-20 pooled only), RB, WR, TE 2021-26. Today's value is the control and scores exactly 0 (asserted). "
          "Nothing live changed: no switch, no file under `data/`.", "",
          "### Result", "",
          f"{len(passed)} of {len(cells) + len(mcells)} cells pass the registered rule: "
          + "; ".join(f"{c['const']} {c['pos']} {bins(c['const'], c['today'])} → {bins(c['const'], c['derived'])} "
                      f"(MAE {c['fixed']['pooled']['mae_a']:.4f} → {c['fixed']['pooled']['mae_b']:.4f}, "
                      f"{pct(c['fixed']['pooled']['pct'])}, z {zf(c['fixed']['pooled']['z'])}; nested "
                      f"z {zf(c['nested']['pooled']['z'])}; pick-right z "
                      f"{zf((c['fixed']['pick_right']['pooled'] or {}).get('z'))})" for c in passed) + ". "
          "Every other cell is MEASURED-stands. No switch was wired or changed by this task.", ""]
    L += ["### Reader inventory (before any score)", "",
          "| Constant | Moves the walk at | Not read at | Largest move of the probe (points) |", "|---|---|---|---|"]
    for c, mv in inv["moves"].items():
        L.append(f"| {c} (probe {inv['probe'][c]}) | {', '.join(p for p, m in mv.items() if m)} | "
                 f"{', '.join(p for p, m in mv.items() if not m) or 'none'} | "
                 + ", ".join(f"{p} {inv['largest_move'][c][p]:.2f}" for p, m in mv.items() if m) + " |")
    sn = inv["snap_default"]
    L += ["",
          "- CALIB_EDGES and CALIB_MIN are read only where the fit is mean + shift and the position is in "
          f"`CALIB_POS` ({', '.join(inv['calib_pos'])}): QB and DEF. RB, WR and TE fit the median directly (no shift) "
          "and K has no shift, so the constants are not read there (asserted: the probe moves no prediction).",
          "- LAD_EPS is read only by the median fit: RB, WR, TE.",
          "- SNAP_DEFAULT: `snap4` and `snap_x_imp` are inputs at RB, WR and TE only. Rows where it fired: "
          f"{sn['identified']}. Graded rows where it fired, by season: "
          + "; ".join(f"{p} {sum(d.values())} ({', '.join(f'{s}: {n}' for s, n in d.items())})"
                      for p, d in sn["fired"].items() if d)
          + f". Training rows where it fired (today's rows): "
          + ", ".join(f"{p} {n}" for p, n in sn["train_fired"].items() if p in ("RB", "WR", "TE"))
          + ". The twin `own_model.DEFAULTS['snap4']` fires only where the field is absent, which is no RB, WR or TE "
          "graded row (the row builder always writes the field); it was moved together with the matrix value.",
          "- matrix.RIDGE is read only by `matrix.fit`. Callers of `matrix.Models`: `matrix.py` (the live board's "
          "matrix number, a benchmark while every `data/own_switch.json` position is on, and the row cache), "
          "`wrap.py` (benchmark and checks), `challengers.py` (bench), `sim_fit.py` (the projection its spread is "
          "fitted around when its cache is rebuilt). No page number reads `matrix.fit` today. Whether "
          "`data/sim_params.json` as served was fitted around a `matrix.Models` projection was not traced and is "
          "not scored here.",
          "- Blend: `train_blend.py` fits the Base member with `own_model.RIDGE` and `own_model.LAD_EPS`; "
          "`blend_model.py` records ridge, LAD settings, CALIB_MODE, CALIB_EDGES and CALIB_MIN in each export's "
          "spec. Per constant, below.", ""]
    hdr = ("| Constant | Pos | n (window) | Today | Nested picks (season scored) | Optimum [95% bootstrap] | Plateau "
           "(within 1 SE) | Derived | MAE today → derived (fixed) | Close-pair pick-right today → derived | Nested "
           "gain (z) | Targeted z | Seasons below z -2 | Result |")
    L += ["### One row per constant x position", "",
          "MAE is against fantasy points actually scored; pick-right is `pairwise.hit_rate` on close pairs (numbers "
          "within 3 points, same position-week). \"Fixed\" holds the derived value for every season (in-sample); "
          "the nested gain scores each season at the value picked on the seasons before it and is what the verdict "
          "reads. Targeted rows: starters (top 12 at QB, K, DEF; top 24 at RB, WR, TE on today's number), and for "
          "SNAP_DEFAULT the rows where the default fired. POOL = the reader positions together.", "", hdr,
          "|" + "---|" * 14]
    L += [row(c) for c in cells]
    L += ["", "Position rule: one value across positions unless the position's optimum differs from the pooled "
          "optimum by more than 2 SE of the difference (joint team-game bootstrap, in grid steps). Own values kept: "
          + ("; ".join(f"{c['const']} {c['pos']} (gap {c['interaction']['index_gap']} steps, SE "
                       f"{c['interaction']['se']})" for c in cells
                       if c.get("interaction") and c["derived_from"] == "own" and c["pos"] != "POOL") or "none")
          + ". Thin cells (under 300 graded rows on the curve, pooled value borrowed): "
          + (", ".join(f"{c['const']} {c['pos']} ({c['n_curve']})" for c in cells if c["thin"]) or "none") + ".", ""]
    L += ["### Season by season (derived value held fixed; 2026 is one season among them)", ""]
    moved = [c for c in cells if c["derived"] != c["today"]]
    L += [seasons_line(c) for c in moved]
    L += ["", "Cells whose derived value is today's (" + ", ".join(f"{c['const']} {c['pos']}" for c in cells
                                                                   if c["derived"] == c["today"])
          + ") score 0 in every season.", ""]
    L += ["### Views (derived value fixed against today's)", "",
          "| Constant | Pos | Derived | Weeks 1-6 | Weeks 7-12 | Weeks 13-17 | Starters | Rest | Default fired |",
          "|---|---|---|---|---|---|---|---|---|"]
    L += [views_row(c) for c in moved]
    L += ["", "### The curves (pooled MAE at each grid value, seasons at equal weight)", ""]
    L += [curve_line(c) for c in cells if c["pos"] != "POOL" or c["const"] == "SNAP_DEFAULT"]
    L += ["", "SNAP_DEFAULT curves are on the rows where the default fired (as registered); its MAE columns in the "
          "table are on every row of the position, because the default also moves the fit.", ""]
    L += ["### Diagnostic: combined set (fixed values, in-sample)", ""]
    for p, d in r["combined"].items():
        if not d["rounds"]:
            L.append(f"- {p}: no passing cell, nothing to combine.")
            continue
        for x in d["rounds"]:
            pr = x["pick_right"]["pooled"] or {}
            L.append(f"- {p}: {x['set']} against today's: MAE {x['pooled']['mae_a']:.4f} → {x['pooled']['mae_b']:.4f} "
                     f"({pct(x['pooled']['pct'])}, z {zf(x['pooled']['z'])}), seasons below z -2: "
                     f"{[b['season'] for b in x['season_block']] or 'none'}, pick-right z {zf(pr.get('z'))}: "
                     f"{'kept' if x['ok'] else 'dropped the lowest nested z and re-scored'}.")
    L += ["", "Each position has at most one passing cell, so the combined set is that cell alone.", "",
          "### Diagnostic: today's CALIB_EDGES scaled (fixed edges, every season)", "",
          "| Pos | Scale | n | MAE today → scaled | Gain (z) | Seasons below z -2 |", "|---|---|---|---|---|---|"]
    for k, d in r["edges_scaled"].items():
        p, sc = k.split("|")
        low = [s for s, z in d["season_z"].items() if z is not None and z < -2]
        L.append(f"| {p} | {sc} | {d['n']:,} | {d['mae_a']:.4f} → {d['mae_b']:.4f} | {pct(d['pct'])} (z {zf(d['z'])}) | "
                 f"{', '.join(low) or 'none'} |")
    L += ["", "### matrix.RIDGE (the matrix model's own MAE; design \"own\", 2021-26, today's rows)", "",
          "Not a served number: the matrix model is a benchmark. Scored through `calibrate.walk_seasons` "
          "(`calibrate.fit_np`, with the matrix's own median offsets).", "", hdr, "|" + "---|" * 14]
    L += [row(c) for c in mcells]
    L += [""] + [seasons_line(c) for c in mcells if c["derived"] != c["today"]]
    L += ["", "### Would a passing value change Blend inputs?", ""]
    L += [f"- **{c}**: {t}" for c, t in BLEND.items()]
    L += ["", END]
    return "\n".join(L)


def main():
    r = json.loads(SRC.read_text())
    js = json.loads(JS.read_text()) if JS.exists() else {}
    js["part_a"] = r
    JS.write_text(json.dumps(js, indent=1, sort_keys=True) + "\n")
    sec = section(r)
    notes = (ROOT / "scripts" / "dev" / "calibseason" / "part_a_notes.md")
    if notes.exists():
        sec = sec.replace(END, notes.read_text().rstrip() + "\n\n" + END)
    old = MD.read_text() if MD.exists() else "# Calib-season: calibration constants and side-fit season weights\n\n"
    if START in old and END in old:
        new = old[:old.index(START)] + sec + old[old.index(END) + len(END):]
    else:
        new = old.rstrip() + "\n\n" + sec + "\n"
    MD.write_text(new)
    print("written", JS, MD, len(sec))


if __name__ == "__main__":
    sys.exit(main())
