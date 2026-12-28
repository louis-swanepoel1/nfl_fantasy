"""Calib-season task 3: the verdict table and 'What the owner decides' at the top of
reports/research_calib_season.md, and the 'verdicts' key of reports/research_calib_season.json.
Reads Parts A and B as scored (no new score).

    python scripts/dev/calibseason/report_c.py
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
MD = ROOT / "reports" / "research_calib_season.md"
JS = ROOT / "reports" / "research_calib_season.json"
START, END = "<!-- verdicts:start -->", "<!-- verdicts:end -->"
POS_ORDER = ["QB", "RB", "WR", "TE", "K", "DEF", "POOL"]
NOT_READ = {"CALIB_EDGES": "RB, WR, TE, K", "CALIB_MIN": "RB, WR, TE, K", "LAD_EPS": "QB, K, DEF",
            "SNAP_DEFAULT": "QB, K, DEF"}
NAME = {"RIDGE": "own_model.RIDGE", "CALIB_EDGES": "own_model.CALIB_EDGES", "CALIB_MIN": "own_model.CALIB_MIN",
        "LAD_EPS": "own_model.LAD_EPS", "SNAP_DEFAULT": "matrix.SNAP_DEFAULT + own_model.DEFAULTS['snap4']",
        "matrix.RIDGE": "matrix.RIDGE"}


def fmt_v(v):
    if v == "fixed":
        return "today's edges (3,5,7,9,12,15,20)"
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return f"{v:g}"
    return str(v)


def z(x):
    return "n/a" if x is None else f"{x:+.2f}"


def a_row(key, c, matrix=False):
    const, pos = c["const"], c["pos"]
    f = c["fixed"]["pooled"]
    pr = c["fixed"]["pick_right"]["pooled"]
    nv = c["nested"]
    tz = (nv.get("targeted") or {}).get("z")
    pooled_only = set(c.get("pooled_only") or [])
    below = [f"{s} z {v['z']:+.2f}" + (" (pooled only)" if int(s) in pooled_only else "")
             for s, v in sorted(c["fixed"]["seasons"].items()) if v.get("z") is not None and v["z"] < -2]
    if c["passes"]:
        decision = "PASSES (wired OFF in derived_calib)"
    elif c.get("thin"):
        decision = "thin (pooled value borrowed; stands)"
    else:
        decision = "MEASURED-stands"
    derived = fmt_v(c["derived"]) + (" bin" if const == "CALIB_EDGES" and c["derived"] == 1 else
                                     " bins" if const == "CALIB_EDGES" else "")
    gain = (f"MAE {f['mae_a']:.4f} → {f['mae_b']:.4f} ({100 * f['pct']:+.2f}%); close-pair pick-right "
            f"{100 * pr['today']:.2f}% → {100 * pr['new']:.2f}% (z {z(pr['z'])}); n {f['n']:,} ({c['window']})")
    path = (f"{nv.get('path') or '-'}: nested {100 * (nv['pooled'].get('pct') or 0):+.2f}% (z {z(nv['pooled'].get('z'))})"
            f", targeted z {z(tz)}; verdict {nv.get('verdict')}")
    why = "; ".join(c.get("why_stands") or [])
    seasons = []
    for s, v in sorted(c["fixed"]["seasons"].items()):
        p = c["fixed"]["pick_right"]["seasons"].get(s, {})
        tag = " (pooled only)" if int(s) in pooled_only else ""
        pr_s = f", pick-right {100 * p['today']:.1f}% → {100 * p['new']:.1f}%" if p.get("today") is not None else ""
        seasons.append(f"{s}{tag}: n {v['n']}, MAE {v['mae_a']:.3f} → {v['mae_b']:.3f} (z {z(v.get('z'))}){pr_s}")
    return {"constant": NAME.get(const, const) if not matrix else "matrix.RIDGE", "pos": pos,
            "today": fmt_v(c["today"]), "derived": derived, "mae_today": f["mae_a"], "mae_derived": f["mae_b"],
            "pooled_gain_pct": round(100 * f["pct"], 3), "z": f["z"], "nested_z": nv["pooled"].get("z"),
            "targeted_z": tz, "pick_right_today": pr["today"], "pick_right_derived": pr["new"],
            "pick_right_z": pr["z"], "n": f["n"], "window": c["window"], "seasons_below_2": below,
            "path": path, "decision": decision.split(" (")[0], "decision_text": decision, "why": why,
            "gain_text": gain, "season_text": "; ".join(seasons)}


def b_sim(s):
    dv = s["derived"]
    f = dv["fixed"]
    nv = s["nested"]
    below = [f"{y} z {v:+.2f}" for y, v in sorted(dv["fixed_season_z"].items()) if v < -2]
    seasons = "; ".join(f"{y}: n {v['n']}, pinball {s['today']['seasons'][y]:.4f} (nested gain z {z(v['z'])}, "
                        f"fixed z {dv['fixed_season_z'][y]:+.2f})" for y, v in sorted(nv["seasons"].items()))
    return {"constant": "sim.SEASON_SHARE (sim.fit: spread and marginals)", "pos": "all",
            "today": "[0.50, 0.20, 0.12, 0.08, 0.05, 0.03, 0.02]", "derived": "d = 0.9 (w = 0.9^b)",
            "mae_today": None, "mae_derived": None, "pooled_gain_pct": round(100 * f["pct"], 3), "z": round(f["z"], 2),
            "nested_z": round(nv["pooled"]["z"], 2), "targeted_z": round(nv["subset"]["z"], 2),
            "pick_right_today": None, "pick_right_derived": None, "pick_right_z": None, "n": f["n"],
            "window": "2021-2026", "seasons_below_2": below,
            "path": (f"sound: nested {100 * nv['pooled']['pct']:+.2f}% (z {nv['pooled']['z']:+.2f}), top-projected "
                     f"rows z {nv['subset']['z']:+.2f}; verdict {s['verdict']['verdict']}"),
            "decision": "PASSES", "decision_text": "PASSES (wired OFF in derived_calib)", "why": "",
            "gain_text": (f"mean pinball p10-p90 {f['mae_a']:.4f} → {f['mae_b']:.4f} ({100 * f['pct']:+.2f}%); a range "
                          f"fit has no MAE or pick-right; p10-p90 coverage {s['coverage']['today']['cover']:.4f} → {s['coverage']['d0.9']['cover']:.4f} (target 0.80)"
                          f"; n {f['n']:,} (2021-2026)"),
            "season_text": seasons}


B_OTHER = [
    {"constant": "keepers.SEASON_SHARE (keepers_fit carryover and prospect)", "pos": "all",
     "today": "[0.50, 0.20, 0.12, 0.08, 0.05, 0.03, 0.02]", "derived": "not derivable from this run",
     "gain_text": ("registered rows not buildable offline (Sleeper week-1 stat lines 2020-25 and league drafts: API "
                   "403). Diagnostic (Weeks 2-14 rows, n 2,361, targets 2022-26, player SE): MAE 36.58, d 1.0 "
                   "+0.27% (z +1.84), derived 1.0 = grid edge; close-pair pick-right 62.86% → 62.97%"),
     "z": None, "seasons_below_2": [], "path": "not scored as registered", "decision": "thin",
     "decision_text": "thin (registered rows not scoreable offline)",
     "why": "needs the Sleeper week-1 stat lines of 2020-25 and the league's drafts to build the registered rows",
     "season_text": "see Part B, B2 (diagnostic only)", "n": 2361},
    {"constant": "def_absences.DATA_POLICY (fit_effects, fit_effects_fe)", "pos": "DEF",
     "today": "[0.50, 0.20, 0.12, 0.08, 0.05, 0.03, 0.02]", "derived": "not read",
     "gain_text": ("the registered loss (DEF MAE on def_components_eval) does not read DATA_POLICY (static probe, "
                   "asserted). Diagnostic on points allowed (n 2,982, game SE): fit_effects_fe d 1.0 +0.15% (z +3.58), "
                   "nested z +3.11, derived 1.0 = grid edge"),
     "z": None, "seasons_below_2": [], "path": "not read by the registered loss", "decision": "not read",
     "decision_text": "not read", "why": "", "season_text": "see Part B, B3 (diagnostic only)", "n": 2982},
]


def main():
    d = json.loads(JS.read_text())
    rows = []
    cells = d["part_a"]["cells"]
    by_const = {}
    for k, c in cells.items():
        by_const.setdefault(c["const"], []).append(c)
    for const in ("CALIB_EDGES", "CALIB_MIN", "LAD_EPS", "RIDGE", "SNAP_DEFAULT"):
        for c in sorted(by_const[const], key=lambda c: POS_ORDER.index(c["pos"])):
            if c["pos"] == "POOL" and const == "RIDGE":
                continue
            rows.append(a_row(f"{const}|{c['pos']}", c))
        if const in NOT_READ:
            rows.append({"constant": NAME[const], "pos": NOT_READ[const], "today": "-", "derived": "-",
                         "gain_text": "the probe moves no prediction (asserted)", "z": None, "seasons_below_2": [],
                         "path": "-", "decision": "not read", "decision_text": "not read", "why": "",
                         "season_text": "", "n": 0})
    for pos in POS_ORDER[:-1]:
        rows.append(a_row(f"matrix.RIDGE|{pos}", d["part_a"]["matrix_ridge"]["cells"][pos], matrix=True))
    rows.append(b_sim(d["part_b"]["cells"]["sim"]))
    rows.extend(B_OTHER)

    lines = [START, "## What the owner decides", "",
             "Nothing is live. One switch, `scripts/derived_calib.py` `ON = False`, holds every value that passed; "
             "off, every number is byte-identical to main (tests/test_derived_calib.py). Turning it on is one "
             "decision with three parts the owner may take or leave (a part left out is removed from the table "
             "before the switch goes on):", "",
             "1. **Switch on own_model.RIDGE at QB (1 → 1000) and DEF (1 → 100).** Base QB and DEF numbers move "
             "(QB +0.24% fixed, z +1.58, nested z +0.03, pick-right z -0.95; DEF +0.09%, z +1.46, nested z +0.99). "
             "No FIELDS_VERSION bump or blend-train rebuild (not Blend positions); the cached median fits and "
             "residual packs re-key themselves (the fingerprints follow the switch). No season guard needed: no "
             "scored season from 2021 is below z -2 (DEF 2017 z -2.26 is pooled only).",
             "2. **Switch on own_model.RIDGE at WR (1 → 3)** (+0.01%, z +0.22, nested z +0.28; pick-right z +2.58): "
             "**needs a FIELDS_VERSION bump and a blend-train rebuild** (the Blend's Base member is fitted by "
             "train_blend.py with own_model.RIDGE and blend_model.py records it in each export's spec; both keep "
             "today's value until then), and the owner's OK for the push. The gain is inside the noise.",
             "3. **Switch on sim.fit's season weights (d = 0.9)** (mean pinball +0.19%, z +4.72; nested +0.16%, "
             "z +6.74; top-projected rows z +5.66; p10-p90 coverage 0.83 → 0.84 as fitted): **needs a data refit** "
             "(`sim_fit.py params` for data/sim_params.json, then `research_ranges.py prep` and `params` for "
             "data/range_params.json, and the spread re-tuned); nothing live reads sim.fit until then. corr_fit "
             "keeps today's table (unscored; it would need the win-odds Brier).",
             "", "matrix.RIDGE (QB 1000, K 10, DEF 3) rides on the same switch but moves only the benchmark matrix "
             "number: no served number reads matrix.fit. No other decision is needed: every other cell stands.", "",
             "## Verdict table", "",
             "MAE against fantasy points actually scored and close-pair pick-right first (pooled, seasons at equal "
             "weight; the derived value held fixed); z is the fixed pooled MAE z; the path column gives the "
             "registered nested path the verdict read. Seasons before 2021 at QB, K and DEF count in the pool only "
             "and can never block alone.", "",
             "| constant | today | derived | pooled gain | z | seasons below -2 | path | decision |",
             "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        name = r["constant"] + (f" {r['pos']}" if r["pos"] not in ("all",) else "")
        lines.append(f"| {name} | {r['today']} | {r['derived']} | {r['gain_text']} | {z(r['z']) if r['z'] is not None else '-'} | "
                     f"{', '.join(r['seasons_below_2']) or 'none'} | {r['path']} | {r['decision_text']}"
                     f"{': ' + r['why'] if r['why'] and r['decision'] != 'PASSES' else ''} |")
    lines += ["", "### Every season, per row (derived value fixed; 2026 is one season among them)", ""]
    for r in rows:
        if r["season_text"]:
            name = r["constant"] + (f" {r['pos']}" if r["pos"] not in ("all",) else "")
            lines.append(f"- **{name}**: {r['season_text']}.")
    lines += ["", "Not finished: keepers on the registered rows (needs Sleeper access); corr_fit's Brier; the half-step "
              "refinement; the passing values re-scored through the Blend. The other readers of model.season_share "
              "(listed in Part B) are not done.", END, ""]
    block = "\n".join(lines)
    md = MD.read_text()
    if START in md:
        md = re.sub(re.escape(START) + ".*?" + re.escape(END) + "\n", block, md, flags=re.S)
    else:
        head, rest = md.split("\n", 1)
        md = head + "\n\n" + block + rest
    MD.write_text(md)
    d["verdicts"] = [{k: v for k, v in r.items() if k not in ("season_text",)} for r in rows]
    JS.write_text(json.dumps(d, indent=1, sort_keys=True, default=str) + "\n")
    print(len(rows), "rows")


if __name__ == "__main__":
    main()
