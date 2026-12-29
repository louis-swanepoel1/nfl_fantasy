"""Task 2 of the K/DEF priors job: writes the section "DEF priors and absences" of reports/research_kdef_priors.md
from reports/research_kdef_priors.json (key "def") and the notes below. Research only.

    python scripts/dev/kdefpriors/def_report.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RES = ROOT / "reports" / "research_kdef_priors.json"
MD = ROOT / "reports" / "research_kdef_priors.md"
NOTES = Path(__file__).resolve().parent / "def_notes.json"
HEAD = "## DEF priors and absences"


def pct(x, z=None):
    if x is None:
        return "none"
    return f"{x * 100:+.3f}%" + (f" (z {z:+.2f})" if z is not None else "")


def zf(z):
    return "none" if z is None else f"{z:+.2f}"


def mod_rows(group, mod, notes):
    out = []
    for c, x in sorted(group.items()):
        p, o = x["primary"], notes["status"].get(f"{mod}.{c}", {})
        status = o.get("status", x["outcome"])
        derived = o.get("derived", x["nested_pick_2027"] if status == "DERIVED-OFF" else
                        f"{x['today']} stands" + ("" if x["nested_pick_2027"] == f"{x['today']:g}" else f" (walk picked {x['nested_pick_2027']})"))
        out.append(f"| `{mod}.{c}` | {x['today']} | {derived} | {pct(p['pooled']['pct'], p['pooled']['z'])} on its own outcome | "
                   f"does not apply (no ranked number) | {status}: {o.get('why', x['why'])} |")
    return out


def curve(x):
    return ", ".join(f"{v}: {f['pooled']['pct'] * 100:+.3f}%" for v, f in sorted(x["fixed_grid"].items(), key=lambda kv: float(kv[0])))


def detail(mod, group):
    out = ["| Constant | Grid, each value held for every season (change in the miss, + = better) | Nested pick 2027 | Pooled optimum (95% interval) | Plateau centre | Picks by season | Targeted rows (n, z) |", "|---|---|---|---|---|---|---|"]
    for c, x in sorted(group.items()):
        r, p = x["readings"], x["primary"]
        out.append(f"| `{mod}.{c}` | {curve(x)} | {x['nested_pick_2027']} | {r['optimum']:g} ({r['interval95'][0]:g} to {r['interval95'][1]:g}) | "
                   f"{r['plateau_centre']:g} | {', '.join(f'{s}: {v}' for s, v in x['picks_by_season'].items())} | "
                   f"{p['targeted'].get('n', 0)}, {zf(p['targeted'].get('z'))} |")
    return out


def seasons(mod, group):
    ss = sorted({s for x in group.values() for s in x["primary"]["seasons"]})
    out = ["| Constant | " + " | ".join(ss) + " | Pooled |", "|---|" + "---|" * (len(ss) + 1)]
    for c, x in sorted(group.items()):
        p = x["primary"]
        out.append(f"| `{mod}.{c}` | " + " | ".join(
            (f"{p['seasons'][s]['pct'] * 100:+.3f}% (z {zf(p['seasons'][s]['z'])})" if s in p["seasons"] else "none") for s in ss)
            + f" | {pct(p['pooled']['pct'], p['pooled']['z'])} |")
    return out


def cells(mod, group):
    out = ["| Constant | Cell | Rows | Cell optimum (95% interval) | Thin | Own value |", "|---|---|---|---|---|---|"]
    for c, x in sorted(group.items()):
        for n, t in x["cells"].items():
            if t.get("n"):
                out.append(f"| `{mod}.{c}` | {n} | {t['n']} | {t['optimum']} ({t['interval95'][0]} to {t['interval95'][1]}) | "
                           f"{'thin' if t['thin'] else 'no'} | {'yes' if t['own_value'] else 'no: borrows the pooled value'} |")
    return out


def main():
    d = json.loads(RES.read_text())["def"]
    notes = json.loads(NOTES.read_text())
    nq = d["served"]["NQ_VET_STARTS"]
    p, r = nq["primary"], nq["readings"]
    L = [HEAD, "", notes["intro"], "",
         "| Constant | Today | Derived (2027 pick) | Miss size change | Pick-right change | Verdict |", "|---|---|---|---|---|---|",
         f"| `own_model.NQ_VET_STARTS` | 16 | {nq['nested_pick_2027']} | {pct(p['pooled']['pct'], p['pooled']['z'])} on the served DEF number | "
         f"{p['pick_right']['diff'] * 100:+.3f} pp (z {zf(p['pick_right']['z'])}) | {nq['outcome']}: {nq['why']} |"]
    for mod in ("def_absences", "def_components", "def_rates"):
        L += mod_rows(d.get(mod, {}), mod, notes)
    for row in notes.get("extra_rows", []):
        L.append(row)
    L += ["", notes["what_this_says"], "", "### Reader map", "", notes["readers"], "", "### Provenance", "", notes["provenance"], "",
          "### The served DEF number: own_model.NQ_VET_STARTS", "", notes["nq"], "",
          "| Value | Miss size change, 2013-26 | 2021-26 alone | Pick-right change | Rows whose def_nq_late flips (z on them) | With DEF ridge 100 |", "|---|---|---|---|---|---|"]
    for v, f in sorted(nq["fixed_grid"].items(), key=lambda kv: (kv[0] == "none-vet", float(kv[0]) if kv[0] != "none-vet" else 0)):
        fl = nq["field_flips"].get(v, {})
        L.append(f"| {v}{' (today)' if v == '16' else ''} | {pct(f['pooled']['pct'], f['pooled']['z'])} | {pct(f['pooled_2021_26']['pct'], f['pooled_2021_26']['z'])} | "
                 f"{f['pick_right']['diff'] * 100:+.3f} pp (z {zf(f['pick_right'].get('z'))}) | {fl.get('rows', 0)} ({zf(fl.get('z'))}) | "
                 f"{nq['def_ridge_100']['fixed'][v]['pct'] * 100:+.3f}% |")
    six, po, r100 = nq["six_season_only"], nq["predict_only"], nq["def_ridge_100"]
    L += ["", f"- **Three readings.** Nested pick for 2027: {nq['nested_pick_2027']}. Pooled optimum: {r['optimum']} (95% interval {r['interval95'][0]} to {r['interval95'][1]}; "
          f"today's 16 is the optimum in {r['share_at_today'] * 100:.1f}% of the bootstrap draws). Plateau centre: {r['plateau_centre']} (the values within 1 SE of the best: {r['plateau']}).",
          f"- **Picks by season:** {', '.join(f'{s}: {v}' for s, v in nq['picks_by_season'].items())}.",
          f"- **Primary (nested against today's):** {pct(p['pooled']['pct'], p['pooled']['z'])} over {p['pooled']['n']} DEF rows, 2021-26 alone {pct(p['pooled_2021_26']['pct'], p['pooled_2021_26']['z'])}; "
          f"targeted rows (served number moves 0.05+) {p['targeted']['n']}, z {zf(p['targeted']['z'])}; pick-right on close pairs {p['pick_right']['diff'] * 100:+.3f} pp (z {zf(p['pick_right']['z'])}); "
          f"verdict {p['verdict']['verdict']} on the {p['verdict']['path']} path, no season below z -2.",
          "- **Per season (z):** " + ", ".join(f"{s} {zf(x['z'])}" for s, x in p["seasons"].items()) + ".",
          f"- **six_season_only:** pick {six['pick_2027']}, {pct(six['pooled']['pct'], six['pooled']['z'])}, pick-right z {zf(six['pick_right'].get('z'))}, {six['verdict']['verdict']}.",
          f"- **predict_only:** pick {po['pick_2027']}, {pct(po['pooled']['pct'], po['pooled']['z'])}, {po['verdict']['verdict']}.",
          f"- **pick_right_close1:** {nq['pick_right_close1']['diff'] * 100:+.3f} pp (z {zf(nq['pick_right_close1'].get('z'))}).",
          f"- **def_ridge_100** (the calib PR's DEF ridge, both arms): pick {r100['pick_2027']}, {pct(r100['pooled']['pct'], r100['pooled']['z'])}, pick-right z {zf(r100['pick_right'].get('z'))}, "
          f"{r100['verdict']['verdict']}; optimum {r100['readings']['optimum']} (95% interval {r100['readings']['interval95'][0]} to {r100['readings']['interval95'][1]}).",
          "- **Cells:** " + "; ".join(f"{n}: {t['n']} rows, optimum {t['optimum']} ({t['interval95'][0]} to {t['interval95'][1]})" + (", thin" if t["thin"] else "")
                                       + (", own value" if t["own_value"] else "") for n, t in nq["cells"].items()) + ". No cell keeps its own value.", ""]
    for mod, title in (("def_absences", "def_absences"), ("def_components", "def_components"), ("def_rates", "def_rates")):
        g = d.get(mod, {})
        if not g:
            continue
        L += [f"### {title}: grids, readings, seasons, cells", "", notes[mod], ""] + detail(mod, g) + [""] + seasons(mod, g) + [""] + cells(mod, g) + [""]
    L += ["### The switch (task 2's entries)", "", notes["switch"], "", "### Not done, limits", "", notes["limits"], "", "### Reproduce (task 2)", "", notes["reproduce"], ""]
    text = MD.read_text()
    if HEAD in text:
        text = text[:text.index(HEAD)]
    MD.write_text(text.rstrip("\n") + "\n\n" + "\n".join(L))
    print("written", len(L), "lines")


if __name__ == "__main__":
    sys.exit(main())
