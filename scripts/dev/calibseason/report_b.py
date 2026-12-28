"""Calib-season Part B: score the side-fit runs as registered and write part_b (side_fits.py score).

Reads .cache/calib_season/sideb/ (sim_*.json, keepers.json, defabs.json), writes the 'part_b' key of
reports/research_calib_season.json and the 'Part B' section of reports/research_calib_season.md (the lead text
is scripts/dev/calibseason/part_b_lead.md). --record appends the results to the registry. Not read by any build."""
from __future__ import annotations

import json
from collections import defaultdict

import side_fits as S

JS = S.ROOT / "reports" / "research_calib_season.json"
MD = S.ROOT / "reports" / "research_calib_season.md"
LEAD = S.HERE / "part_b_lead.md"
MARK = "## Part B: season weights in the sim, keeper and DEF-absence side fits"


def _grid(have):
    return sorted(float(k[1:]) for k in have if k.startswith("d"))


def _sub(meta, loss, keep):
    ix = [i for i, k in enumerate(keep) if k]
    return ({k: [v[i] for i in ix] for k, v in meta.items() if isinstance(v, list)},
            {sc: [v[i] for i in ix] for sc, v in loss.items()})


def _ramp(meta, la, lr, targets):
    per = S.per_season(la, lr, meta["season"], meta["cluster"])
    p = S.pool_equal(per, targets)
    return {"pooled": {k: (None if p.get(k) is None else round(p[k], 5)) for k in ("gain", "se", "z", "pct", "n")},
            "season_z": {s: (None if d["z"] is None else round(d["z"], 2)) for s, d in per.items()}}


def sim_cells():
    meta = json.loads((S.OUT / "sim_meta.json").read_text())
    runs = {p.stem[4:]: json.loads(p.read_text()) for p in S.OUT.glob("sim_*.json") if p.stem != "sim_meta"}
    grid = _grid(runs)
    out = {}
    for key, tag in (("sim", ""), ("sim_served_spread", "_sp")):
        loss = {sc: r["pin" + tag] for sc, r in runs.items()}
        cov = {}
        by = defaultdict(list)
        for i, s in enumerate(meta["season"]):
            by[s].append(i)
        for sc, r in runs.items():
            c = {s: sum(r["cover" + tag][i] for i in ix) / len(ix) for s, ix in by.items()}
            pooled = sum(c.values()) / len(c)
            cov[sc] = {"cover": round(pooled, 4), "err": round(abs(pooled - 0.80), 4),
                       "seasons": {s: round(v, 4) for s, v in sorted(c.items())}}
        cell = S.score_cell(key, meta, loss, grid, S.TARGETS, extra={"coverage": cov})
        cell["ramp"] = _ramp(meta, loss["today"], loss["ramp"], S.TARGETS)
        cell["by_pos"] = {}
        for pos in ("QB", "RB", "WR", "TE", "K", "DEF"):
            m, l = _sub(meta, loss, [p == pos for p in meta["pos"]])
            cell["by_pos"][pos] = {"n": len(m["season"]), "today": round(sum(l["today"]) / len(l["today"]), 4), **{
                sc: [round(x, 5) if x is not None else None for x in (lambda p: (p["gain"], p["z"]))(
                    S.pool_equal(S.per_season(l["today"], l[sc], m["season"], m["cluster"]), S.TARGETS))]
                for sc in sorted(l) if sc != "today"}}
        cell["loss_name"] = "mean pinball loss at p10, p25, p50, p75, p90 (points)"
        cell["cluster"] = "team-game"
        cell["subset_name"] = "projected top 24 at RB, WR, TE and top 12 at QB, K, DEF in the position-week"
        out[key] = cell
    return out


def keeper_cells():
    import pairwise
    d = json.loads((S.OUT / "keepers.json").read_text())
    meta, loss = d["meta"], d["loss"]
    grid = _grid(loss)
    targets = sorted(set(meta["season"]))
    cell = S.score_cell("keepers_offline_rows", meta, loss, grid, targets)
    cell["ramp"] = {"same_as": "d0.7 (the fits have no current-season rows)", **{
        k: cell["curve"]["d0.7"][k] for k in ("gain", "z", "pct")}}
    cell["parts"] = {}
    for part in ("carryover", "prospect"):
        m, l = _sub(meta, loss, [p == part for p in meta["part"]])
        c = S.score_cell(part, m, l, grid, sorted(set(m["season"])))
        cell["parts"][part] = {k: c[k] for k in ("n", "n_by_season", "today", "curve", "derived", "nested", "verdict",
                                                 "passes", "why_stands", "thin")}
    dv = cell["derived"]["d"]
    cmp_sc = S.scheme_name(dv) if dv != S.TABLE else S.scheme_name(cell["derived"]["best"])
    pr = {}
    for sc in ("today", cmp_sc):
        rows = [(f"{t}-{p}-{pt}", x, y) for t, p, pt, x, y in zip(meta["season"], meta["pos"], meta["part"], d["pred"][sc], meta["y"])]
        h = pairwise.hit_rate(rows, close=S.KEEP_CLOSE)
        pr[sc] = {k: (round(v, 4) if isinstance(v, float) else v) for k, v in h.items()}
    cell["pick_right"] = pr
    cell["loss_name"] = "MAE of next-season points (Weeks 2-14, offline rows)"
    cell["cluster"] = "player"
    cell["subset_name"] = d["window"]["subset"]
    cell["window"] = d["window"]
    return {"keepers_offline_rows": cell}


def defabs_cells():
    d = json.loads((S.OUT / "defabs.json").read_text())
    meta = d["meta"]
    out = {"readers": d["readers"]}
    served_readers = set(d["readers"])
    assert "def_components_eval.py" not in served_readers and "def_components.py" not in served_readers, \
        "the DEF evaluator reads def_absences' effects after all: score the registered loss"
    for fit in ("fe", "window"):
        runs = {k.split("|")[1]: v for k, v in d["loss"].items() if k.startswith(fit + "|")}
        grid = _grid(runs)
        keep = [x is not None for x in runs["today"]["pts"]]
        m, l = _sub(meta, {sc: r["pts"] for sc, r in runs.items()}, keep)
        cell = S.score_cell(f"defabs_outcome_loss[{fit}]", m, l, grid, S.TARGETS)
        none = [x for x, k in zip(d["none"]["pts"], keep) if k]
        p = S.pool_equal(S.per_season(none, l["today"], m["season"], m["cluster"]), S.TARGETS)
        cell["today_vs_no_effects"] = {k: round(p[k], 5) for k in ("gain", "se", "z", "pct")}
        cell["outcomes"] = {}
        for n in runs["today"]:
            kp = [x is not None for x in runs["today"][n]]
            mm, ll = _sub(meta, {sc: r[n] for sc, r in runs.items()}, kp)
            cell["outcomes"][n] = {"n": len(mm["season"]), "today": round(sum(ll["today"]) / len(ll["today"]), 4), **{
                sc: [round(x, 5) if x is not None else None for x in (lambda q: (q["gain"], q["z"]))(
                    S.pool_equal(S.per_season(ll["today"], ll[sc], mm["season"], mm["cluster"]), S.TARGETS))]
                for sc in sorted(ll) if sc != "today"}}
        cell["ramp"] = {"same_as": "d0.7 (the fits have no current-season rows)", **{
            k: cell["curve"]["d0.7"][k] for k in ("gain", "z", "pct")}}
        cell["loss_name"] = "MAE of points allowed against the implied total x the fitted multiplier"
        cell["cluster"] = "game"
        cell["subset_name"] = "games with a key defender out (d_rush >= 0.10 or d_cov >= 0.15)"
        cell["moved_rows"] = sum(x for x, k in zip(meta["moved"], keep) if k)
        out[f"defabs_outcome_loss[{fit}]"] = cell
    return out


def common_d(cells):
    ds = sorted(set.intersection(*[set(c["curve"]) for c in cells.values()]))
    tab = {d: {k: c["curve"][d]["z"] for k, c in cells.items()} for d in ds}
    for d in ds:
        tab[d]["sum_z"] = round(sum(v or 0.0 for v in tab[d].values()), 2)
    best = max(ds, key=lambda d: tab[d]["sum_z"])
    return {"table": tab, "best": best,
            "own": {k: (S.scheme_name(c["derived"]["d"]) if c["derived"]["d"] != S.TABLE else "table") for k, c in cells.items()}}


# ---------------------------------------------------------------------------
def f(x, n=4, sign=False):
    if x is None:
        return "-"
    return f"{x:+.{n}f}" if sign else f"{x:.{n}f}"


def pct(x):
    return "-" if x is None else f"{100 * x:+.2f}%"


def cell_md(c, lead):
    L = [f"### {lead}\n"]
    ts = c["targets"]
    L.append(f"- Loss: {c['loss_name']}; SE clustered by {c['cluster']}; n {c['n']:,} "
             f"({', '.join(f'{s}: {c['n_by_season'][s]:,}' for s in ts if s in c['n_by_season'])}). "
             f"Today's table: {f(c['today']['pooled'])} pooled ({', '.join(f'{s} {f(v)}' for s, v in c['today']['seasons'].items())}).")
    L.append(f"- Targeted rows: {c['subset_name']}.\n")
    L.append("| scheme | loss | gain vs today | % | z | " + " | ".join(f"z {s}" for s in ts) + " |")
    L.append("|---|---|---|---|---|" + "---|" * len(ts))
    L.append(f"| today's table (control) | {f(c['today']['pooled'])} | 0 | 0 | 0 | " + " | ".join("0" for _ in ts) + " |")
    for sc, x in c["curve"].items():
        L.append(f"| d = {sc[1:]} | {f(x['loss'])} | {f(x['gain'], 4, True)} | {pct(x['pct'])} | {f(x['z'], 2, True)} | "
                 + " | ".join(f(x["season_z"].get(s), 2, True) for s in ts) + " |")
    r = c.get("ramp") or {}
    if "pooled" in r:
        L.append(f"| ramp (diagnostic) | - | {f(r['pooled']['gain'], 4, True)} | {pct(r['pooled']['pct'])} | {f(r['pooled']['z'], 2, True)} | "
                 + " | ".join(f(r["season_z"].get(s), 2, True) for s in ts) + " |")
    elif r:
        L.append(f"| ramp (diagnostic) | = d 0.7: {r['same_as']} | {f(r['gain'], 4, True)} | {pct(r['pct'])} | {f(r['z'], 2, True)} |" + " |" * len(ts))
    n, dv = c["nested"], c["derived"]
    L.append("")
    L.append("- Nested picks: " + ", ".join(f"{s} {n['picks'][s]}" for s in ts) + ".")
    L.append(f"- Nested path against today's: {f(n['pooled']['gain'], 4, True)} ({pct(n['pooled']['pct'])}), z {f(n['pooled']['z'], 2, True)}; "
             "by season z " + ", ".join(f"{s} {f(n['seasons'][s]['z'], 2, True)}" for s in ts if s in n["seasons"])
             + f"; targeted rows z {f(n['subset']['z'], 2, True)} (n {n['subset']['n']:,}). "
             f"Seasons below z -2: {[b['season'] for b in (c['verdict']['season_block'] or [])] or 'none'}. "
             f"protocol.verdict: {c['verdict']['verdict']}" + (f" ({'; '.join(c['verdict']['reasons'])})" if c['verdict'].get('reasons') and not c['verdict']['adopt'] else "") + ".")
    if dv["d"] == S.TABLE:
        L.append(f"- Derived, R(all target seasons): **today's table stands** ({dv['kind']}; lowest loss at d = {dv['best']}, "
                 f"within 1 SE: {dv['plateau']}).")
    else:
        L.append(f"- Derived, R(all target seasons): **d = {dv['d']}** ({dv['kind']}; lowest at {dv['best']}, within 1 SE: {dv['plateau']}"
                 f"{'; a grid edge' if dv['edge'] else ''}); seven-season table {dv['table']}; held for every season "
                 f"{f(dv['fixed']['gain'], 4, True)} ({pct(dv['fixed']['pct'])}), z {f(dv['fixed']['z'], 2, True)}.")
    L.append(f"- **{'PASSES' if c['passes'] else 'MEASURED-stands'}**" + ("" if c["passes"] else ": " + "; ".join(c["why_stands"])) + ".\n")
    return L


def main(record=False):
    sim, keep, dab = sim_cells(), keeper_cells(), defabs_cells()
    readers = dab.pop("readers")
    cells = {**sim, **keep, **dab}
    for k, c in cells.items():
        nx = S.needs_extension(c)
        print(k, "n", c["n"], "derived", c["derived"]["d"], c["derived"]["kind"], "nested z", c["nested"]["pooled"]["z"],
              "passes", c["passes"], "| extend to" if nx else "", nx or "")
        print("   ", {sc: (x["pct"], x["z"]) for sc, x in c["curve"].items()})
    cd = common_d({"sim": sim["sim"], "keepers": keep["keepers_offline_rows"], "defabs": dab["defabs_outcome_loss[fe]"]})
    print("common d", cd["best"], cd["table"][cd["best"]])
    part = {
        "idea": S.IDEA, "primary": "nested_decay", "today": S.TODAY, "grid": S.GRID,
        "cells": cells, "common_d": cd, "defabs_readers": readers,
        "registered_cells": {
            "sim": {"status": "scored as registered", "passes": sim["sim"]["passes"]},
            "keepers": {"status": "not scoreable offline as registered (week-1 stat lines of 2020-25 and the league "
                                  "drafts are not in the cache; Sleeper answers 403 here); the diagnostic "
                                  "keepers_offline_rows is scored instead and never adopts", "passes": False},
            "def_absences": {"status": "not read by the registered loss: DEF MAE on def_components_eval does not read "
                                       "def_absences.DATA_POLICY (static probe, asserted); the diagnostic "
                                       "defabs_outcome_loss is scored instead and never adopts", "passes": False}},
        "decay_tables": {S.scheme_name(d): S.normalised(S.decay_table(d)) for d in [0.2, 0.3] + S.GRID},
    }
    doc = json.loads(JS.read_text())
    doc["part_b"] = part
    JS.write_text(json.dumps(doc, indent=1, sort_keys=True, default=str) + "\n")
    lead = LEAD.read_text() if LEAD.exists() else ""
    L = [MARK + "\n", lead]
    L += cell_md(sim["sim"], "B1. sim.fit (sim.SEASON_SHARE), the registered loss: the range as fitted")
    cov = sim["sim"]["coverage"]
    L.append("p10-p90 coverage (target 0.80), seasons equal:\n")
    L.append("| scheme | cover | error | " + " | ".join(str(s) for s in S.TARGETS) + " |")
    L.append("|---|---|---|" + "---|" * len(S.TARGETS))
    for sc in ["today"] + [k for k in sorted(cov) if k != "today"]:
        L.append(f"| {sc} | {cov[sc]['cover']:.4f} | {cov[sc]['err']:.4f} | " + " | ".join(f"{cov[sc]['seasons'][str(s)] if str(s) in cov[sc]['seasons'] else cov[sc]['seasons'][s]:.3f}" for s in S.TARGETS) + " |")
    L.append("\nBy position (pooled gain in pinball points and z against today's table):\n")
    bp = sim["sim"]["by_pos"]
    scs = [k for k in bp["QB"] if k not in ("n", "today")]
    L.append("| position | n | today | " + " | ".join(scs) + " |")
    L.append("|---|---|---|" + "---|" * len(scs))
    for pos, x in bp.items():
        L.append(f"| {pos} | {x['n']:,} | {x['today']:.4f} | " + " | ".join(f"{f(x[sc][0], 4, True)} (z {f(x[sc][1], 1, True)})" for sc in scs) + " |")
    L.append("")
    L += cell_md(sim["sim_served_spread"], "B1b. Diagnostic sim_served_spread: the same refits under the served spread")
    c2 = sim["sim_served_spread"]["coverage"]
    L.append("Coverage under the served spread: " + ", ".join(f"{sc} {c2[sc]['cover']:.4f}" for sc in ["today"] + [k for k in sorted(c2) if k != "today"]) + ".\n")
    k = keep["keepers_offline_rows"]
    L += cell_md(k, "B2. Keepers (keepers.SEASON_SHARE), diagnostic keepers_offline_rows (the registered rows are not scoreable offline)")
    pr = k["pick_right"]
    a, b = list(pr)
    L.append(f"Pick-right within position and target season: {a} {100 * pr[a]['hit']:.2f}% of {pr[a]['pairs']:,} pairs, close pairs "
             f"(within 42 points) {100 * pr[a]['close_hit']:.2f}% of {pr[a]['close_pairs']:,}; {b} {100 * pr[b]['hit']:.2f}%, close "
             f"{100 * pr[b]['close_hit']:.2f}% of {pr[b]['close_pairs']:,}.\n")
    for part_name, x in k["parts"].items():
        L.append(f"- {part_name}: n {x['n']:,}, today's {f(x['today']['pooled'], 2)}; "
                 + ", ".join(f"d {sc[1:]} {pct(v['pct'])} (z {f(v['z'], 1, True)})" for sc, v in x["curve"].items())
                 + f"; R picks {x['derived']['d']} ({x['derived']['kind']}); nested z {f(x['nested']['pooled']['z'], 2, True)}.")
    L.append("")
    for fit, title in (("fe", "fit_effects_fe, the fit load_effects serves"), ("window", "fit_effects, the window fit (report only)")):
        c = dab[f"defabs_outcome_loss[{fit}]"]
        L += cell_md(c, f"B3. def_absences (DATA_POLICY), diagnostic defabs_outcome_loss: {title}")
        t = c["today_vs_no_effects"]
        L.append(f"Today's effects against no effects at all on these rows: {f(t['gain'], 4, True)} ({pct(t['pct'])}), z {f(t['z'], 2, True)}; "
                 f"{c['moved_rows']:,} of {c['n']:,} games have any absence share. Other outcomes (pooled gain, z against today's):\n")
        scs = [s for s in c["outcomes"]["pts"] if s not in ("n", "today")]
        L.append("| outcome | n | today MAE | " + " | ".join(scs) + " |")
        L.append("|---|---|---|" + "---|" * len(scs))
        for n, x in c["outcomes"].items():
            L.append(f"| {n} | {x['n']:,} | {x['today']:.4f} | " + " | ".join(f"{f(x[sc][0], 4, True)} (z {f(x[sc][1], 1, True)})" for sc in scs) + " |")
        L.append("")
    L.append("### Diagnostic common_d: one d for all three\n")
    L.append("| d | " + " | ".join(k for k in next(iter(cd["table"].values()))) + " |")
    L.append("|---|" + "---|" * len(next(iter(cd["table"].values()))))
    for d, x in cd["table"].items():
        L.append(f"| {d[1:]} | " + " | ".join(f(v, 2, True) for v in x.values()) + " |")
    L.append(f"\nHighest summed z: d = {cd['best'][1:]}; each fit's own derived value: {cd['own']}.\n")
    tail = (S.HERE / "part_b_tail.md")
    if tail.exists():
        L.append(tail.read_text())
    text = MD.read_text()
    if MARK in text:
        text = text[:text.index(MARK)].rstrip() + "\n"
    MD.write_text(text.rstrip() + "\n\n" + "\n".join(L).rstrip() + "\n")
    if record:
        import protocol as P
        reg = P.Registry(S.REG)
        short = lambda c: {"n": c["n"], "derived": c["derived"]["d"], "kind": c["derived"]["kind"],   # noqa: E731
                           "nested_picks": c["nested"]["picks"], "nested": c["nested"]["pooled"],
                           "subset": c["nested"]["subset"], "verdict": c["verdict"]["verdict"],
                           "fixed": c["derived"]["fixed"], "passes": c["passes"], "why_stands": c["why_stands"]}
        reg.record(S.IDEA, "nested_decay", {"cells": {
            "sim": short(sim["sim"]), "keepers": part["registered_cells"]["keepers"],
            "def_absences": part["registered_cells"]["def_absences"]}})
        reg.record(S.IDEA, "fixed_d", {"cells": {k: {sc: [x["pct"], x["z"]] for sc, x in c["curve"].items()} for k, c in cells.items()}})
        reg.record(S.IDEA, "ramp07", {"sim": sim["sim"]["ramp"], "sim_served_spread": sim["sim_served_spread"]["ramp"],
                                      "keepers_offline_rows": k["ramp"], "defabs_fe": dab["defabs_outcome_loss[fe]"]["ramp"]})
        reg.record(S.IDEA, "common_d", cd)
        reg.record(S.IDEA, "sim_served_spread", short(sim["sim_served_spread"]))
        reg.record(S.IDEA, "keepers_offline_rows", {**short(k), "pick_right": pr})
        reg.record(S.IDEA, "defabs_outcome_loss", {kk: short(c) for kk, c in dab.items()})
        print("recorded")
