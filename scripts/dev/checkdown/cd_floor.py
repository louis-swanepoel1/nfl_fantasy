"""QB check-downs, round 2: the floor (owner, 2 Dec 2026: "Higher floor maybe?"). MEASUREMENT ONLY (offline; numpy).

    python scripts/dev/checkdown/cd_floor.py        # -> reports/qb_checkdowns_floor.json, .cache/checkdown/floor_rows.json.gz

Round 1 answered the median. This asks: do running backs under a new starting QB land under the card's p10 less often
than other backs? For each of round 1's 7,967 graded RB rows the range the card would have shown is rebuilt point in
time (sim.published_range with distributions fitted only on earlier weeks), then the share of results under p10 and
over p90 is compared between the 996 new-QB rows and the 6,971 no-change rows. No correction is fitted or scored here.

Pre-registration: reports/registry/qb_checkdowns_floor.jsonl (idea qb_checkdowns_floor, conditional primary
floor_shift). The registered gate is decided here; if it fails, the registration is closed with {run: False, ...}
(once: a rerun never appends a second result). If it passes nothing is recorded: the next step scores the primary.

Every choice (CHOICES) is written into the output before any rate is computed. Nothing live reads this file.
"""
from __future__ import annotations

import csv
import gzip
import hashlib
import json
import shutil
import sys
from collections import Counter, defaultdict
from pathlib import Path

import cd_common as C  # noqa: E402  (sets the thread limits, sys.path)
import numpy as np  # noqa: E402

import protocol  # noqa: E402
import sim  # noqa: E402
import sim_fit as SF  # noqa: E402

IDEA, PRIMARY = "qb_checkdowns_floor", "floor_shift"
DIAGNOSTICS = ("floor_shift_role", "floor_shift_first_starts")
REGISTRY = protocol.REGISTRY_DIR / "qb_checkdowns_floor.jsonl"
OUT = C.ROOT / "reports" / "qb_checkdowns_floor.json"
FLOOR_ROWS = C.WORK / "floor_rows.json.gz"
PROJ = C.WORK / SF.PREGAME_FILE
# The own model's walk-forward means, as the range research built them (sim_fit.pregame_projections); copied into
# .cache/checkdown when present so a rerun reads the same file, else rebuilt there (one walk, a few minutes).
PROJ_SEEDS = [Path("/tmp/claude-0/s/411218860976/scratchpad") / d / SF.PREGAME_FILE
              for d in ("rangespread", "simtune_pair", "simtune")]
GATE_Z, GATE_N = -2.0, 100
GATE_ORDER = ("all targeted", "role both", "role lead-only", "role pass-only")
TARGET = 0.10
CHECK_WEEKS = 12

CHOICES = {
    "rows": "round 1's .cache/checkdown/rows.json.gz, unchanged (7,967 graded RB rows 2021-26, 996 targeted). Every "
            "row is a back who played with a known score (the Blend's graded matrix): nobody who sat is in it, so the "
            "zero the card's range mixes in for a chance of sitting is never the result here and the under-p10 rate of "
            "ALL rows is expected below 10% for that reason alone. The comparison is new-QB against no-change rows.",
    "projection": "our own (Base) model's walk-forward MEAN (sim_fit.pregame_projections, source 'own': "
                  "own_model_eval.walk, no median shift, fitted on earlier weeks only). The live card hands the range "
                  "mean_pts, which at RB is the Blend's mean while the Blend is on; no walk-forward Blend MEAN is "
                  "stored per row (the walk-forward file holds the Blend's median = `served`), so the own model's "
                  "mean stands in. It is also the projection data/range_params.json is fitted on.",
    "shown": "round 1's `served` (the walk-forward Blend number through the lean; own-model champion where the Blend "
             "has none): p50 = served clipped to [p25, p75] when the chance of playing is 0.9+.",
    "p_play": "sim_fit.attach: the packed row's point-in-time chance of playing; 0 on a reserve list that week "
              "(sim_fit.reserve_status). The play-chance recalibration layer (PR 128, sim_tune.recalibrate) is NOT "
              "applied.",
    "params": "sim.fit on sim_fit.attach rows (own from 2021, 'recent' for 2020) of weeks before (season, week), RB "
              "rows only (a position's distribution reads only its own rows: checked against the all-position fit).",
    "range_params": "{'marginals': sim.fit on the own-source rows of weeks before (season, week)} as "
                    "research_ranges.write_params builds data/range_params.json, cut off before the week; spread 1.0 "
                    "(the table as fitted). THIS is the registered range and the gate's.",
    "range_spread": "data/range_spread_switch.json is on today, so the live card lays data/range_spread.json's RB "
                    "spread over the table. That spread was derived on all seasons (not point in time), so it is a "
                    "labelled sensitivity (`spread_today`), never the gate.",
    "has_range": "a row has a point-in-time range when (a) it matches a sim_fit.attach row by (season, week, sleeper "
                 "id; gsis -> sleeper from nflverse weekly rosters), (b) its chance of playing is above 0 (as "
                 "card_range_tune.rows_step), and (c) the own-rows fit before its week has an RB distribution. 2021 "
                 "Week 2 has no earlier own rows; later 2021 weeks are fitted on 2021's earlier weeks alone (thin), so "
                 "2021 is shown as its own season and a 2022-26 pooled table is given beside the registered one.",
    "no_pre_kickoff_row": "the own model's walk-forward rows (calibrate.load_rows, what sim_fit.own_means and "
                          "data/range_params.json read) hold Weeks 2-17 and 2026 through Week 12. Round 1's rows also "
                          "hold every Week 18 and 2026 Weeks 13-15: those have no own walk-forward mean, so no "
                          "point-in-time range, and are counted under `no_range` and left out (not a sample choice: "
                          "the served range table itself is fitted through 2026 Week 12).",
    "under_over": "under = actual < p10, over = actual > p90, on the card's rounded numbers (one decimal, "
                  "sim.published_range); ties are inside. A row in doubt (chance under 0.9) is read on the card's "
                  "mixed keys (the zero included), not range.plays.",
    "se": "cd_common.cl_stats on the 0/1 indicator, clustered on round 1's `cluster`; difference by "
          "cd_common.diff_stats (the registered measure and the gate's). Round 1's cluster is the GAME (both teams), "
          "so some clusters hold targeted and no-change rows; `joint` is the same difference with one clustered SE "
          "over both groups (a check, not the gate).",
    "role_cells": "the no-change side of a role cell is the no-change rows of the same role.",
    "seasons": "each season 2021-26 alone and pooled over rows; 2026 is one season among them.",
}


# ----------------------------------------------------------------------------------------------- rows
def load_round1():
    with gzip.open(C.ROWS, "rt") as fh:
        d = json.load(fh)
    f = d["fields"]
    return [dict(zip(f, x)) for x in d["rows"]]


def id_map():
    """gsis id -> sleeper id from the nflverse weekly rosters (read-only cache); a conflict keeps the commonest."""
    seen = defaultdict(Counter)
    for y in range(2020, C.LAST + 1):
        p = C.CACHE / f"roster_weekly_{y}.csv"
        if not p.exists():
            continue
        with p.open(newline="") as fh:
            for x in csv.DictReader(fh):
                if x.get("gsis_id") and x.get("sleeper_id"):
                    seen[x["gsis_id"]][str(x["sleeper_id"])] += 1
    return {g: sorted(c.items(), key=lambda kv: (-kv[1], kv[0]))[0][0] for g, c in seen.items()}


def projections(raw):
    if not PROJ.exists():
        seed = next((p for p in PROJ_SEEDS if p.exists()), None)
        if seed:
            shutil.copyfile(seed, PROJ)
    doc = SF.pregame_projections(raw, C.WORK)
    md5 = hashlib.md5(json.dumps(doc["proj"], sort_keys=True).encode()).hexdigest()
    return doc, md5


def fits(rb, own, s, w):
    p = sim.fit(rb, s, w)
    r = sim.fit(own, s, w)
    return p, {"version": 1, "season": s, "week": w, "marginals": r["marginals"]}


def self_check(rb, own, attach_all, weeks):
    """Point in time: a week's distributions are identical when every row at or after the week is removed, and when
    those rows are poisoned; an RB-only fit equals the all-position fit's RB distribution."""
    step = max(1, len(weeks) // CHECK_WEEKS)
    sample = weeks[::step][:CHECK_WEEKS] + [weeks[-1]]
    for (s, w) in sample:
        before = lambda rs: [r for r in rs if (r["season"], r["week"]) < (s, w)]   # noqa: E731
        poison = lambda rs: [r if (r["season"], r["week"]) < (s, w) else   # noqa: E731
                             dict(r, proj=99.0, actual=999.0, played=True, p_play=1.0) for r in rs]
        a = fits(rb, own, s, w)
        assert json.dumps(a) == json.dumps(fits(before(rb), before(own), s, w)), f"fit before {s} W{w} reads later rows"
        assert json.dumps(a) == json.dumps(fits(poison(rb), poison(own), s, w)), f"fit before {s} W{w} reads later rows"
    s, w = sample[len(sample) // 2]
    full = sim.fit(attach_all, s, w)
    assert json.dumps(full["marginals"].get("RB")) == json.dumps(sim.fit(rb, s, w)["marginals"].get("RB")), \
        "an RB-only fit differs from the all-position fit"
    return {"weeks_checked": [f"{s} W{w}" for s, w in sample], "passed": True,
            "what": "fits identical with rows at or after the week removed and with them poisoned; RB-only fit equals "
                    "the all-position fit's RB distribution; each row's projection has source 'own' (walk-forward) "
                    "and its chance of playing comes from sim_fit.attach's pre-kickoff view"}


def build():
    R = load_round1()
    assert len(R) == 7967 and sum(1 for r in R if r["targeted"]) == 996, "round 1's rows changed"
    raw = SF.load_rows()
    doc, md5 = projections(raw)
    reserve = SF.reserve_status()
    att = SF.attach(raw, doc["proj"], reserve)
    SF.require_pregame(att)
    rb = [r for r in att if r["pos"] == "RB"]
    own = [r for r in rb if r["src"] == "own"]
    by_key = {}
    for r in rb:
        by_key.setdefault((r["season"], r["week"], str(r["sleeper_id"])), r)
    g2s = id_map()
    weeks = sorted({(r["season"], r["week"]) for r in R})
    check = self_check(rb, own, att, weeks)
    try:
        spread_today = json.loads(sim.RANGE_SPREAD_PATH.read_text())
        sp_rb = spread_today["spread"]["RB"]
    except (OSError, ValueError, KeyError):
        spread_today, sp_rb = None, None
    by_week = defaultdict(list)
    for r in R:
        by_week[(r["season"], r["week"])].append(r)
    out, why = [], Counter()
    for (s, w) in weeks:
        params, rp = fits(rb, own, s, w)
        has_rp = bool((rp["marginals"].get("RB") or {}).get("buckets"))
        rp2 = dict(rp, spread={"RB": [float(sp_rb["lo"]), float(sp_rb["hi"])]}) if (sp_rb and has_rp) else None
        for r in by_week[(s, w)]:
            sid = g2s.get(r["pid"])
            a = by_key.get((s, w, sid)) if sid else None
            o = {"i": r["i"], "season": s, "week": w, "cluster": r["cluster"], "y": r["y"], "targeted": r["targeted"],
                 "role": r["role"], "vet": r["vet"], "served": r["served"], "proj": None, "p_play": None,
                 "p10": None, "p25": None, "p50": None, "p75": None, "p90": None, "s10": None, "s90": None,
                 "has_range": False, "why": None}
            if a is None:
                o["why"] = "no sleeper id" if not sid else "no pre-kickoff row"
            else:
                assert a["src"] == "own", a
                o["proj"], o["p_play"] = a["proj"], a["p_play"]
                if a["p_play"] <= 0:
                    o["why"] = "chance of playing 0 (reserve list that week)"
                elif not has_rp:
                    o["why"] = "no earlier own rows"
                else:
                    q = sim.published_range("RB", a["proj"], a["p_play"], params, rp, shown=r["served"])
                    if q is None:
                        o["why"] = "no distribution"
                    else:
                        o.update({k: q[k] for k in ("p10", "p25", "p50", "p75", "p90")}, has_range=True)
                        q2 = sim.published_range("RB", a["proj"], a["p_play"], params, rp2, shown=r["served"])
                        o["s10"], o["s90"] = q2["p10"], q2["p90"]
            if o["why"]:
                why[f"{s}: {o['why']}"] += 1
            out.append(o)
    out.sort(key=lambda o: o["i"])
    counts = {"rows": len(out), "targeted": sum(1 for o in out if o["targeted"]),
              "with_range": sum(1 for o in out if o["has_range"]),
              "with_range_targeted": sum(1 for o in out if o["has_range"] and o["targeted"]),
              "no_range": dict(sorted(why.items())),
              "in_doubt_with_range": sum(1 for o in out if o["has_range"] and o["p_play"] < sim.EXPECTED_P),
              "attach_rb_rows": len(rb), "own_rb_rows": len(own)}
    assert counts["rows"] == 7967 and counts["targeted"] == 996
    return out, counts, check, {"md5": md5, "sources": doc["sources"], "built": doc.get("built")}, sp_rb, (rb, own)


def as_served(out, fit_rows):
    """Sanity: at data/range_params.json's own cut-off, the rebuilt table against the served file, on the latest
    week's rows (same projection, chance and shown number)."""
    rb, own = fit_rows
    served = json.loads(sim.RANGE_PATH.read_text())
    s, w = served["season"], served["week"]
    _, rp = fits(rb, own, s, w)
    sp = json.loads(sim.PARAMS_PATH.read_text()) if hasattr(sim, "PARAMS_PATH") else sim.load_params()
    plain = {"version": 1, "marginals": served["marginals"]}
    last = max((o["season"], o["week"]) for o in out if o["has_range"])
    rows = [o for o in out if (o["season"], o["week"]) == last and o["has_range"]]
    d10, d90 = [], []
    for o in rows:
        a = sim.published_range("RB", o["proj"], o["p_play"], sp, rp, shown=o["served"])
        b = sim.published_range("RB", o["proj"], o["p_play"], sp, plain, shown=o["served"])
        d10.append(abs(a["p10"] - b["p10"])); d90.append(abs(a["p90"] - b["p90"]))
    same = json.dumps(rp["marginals"].get("RB"), sort_keys=True) == json.dumps(served["marginals"].get("RB"), sort_keys=True)
    return {"served_file_cutoff": f"{s} W{w}", "served_rows": served.get("fitted", {}).get("rows"),
            "rebuilt_rb_table_identical": bool(same), "rows_compared": len(rows), "week_compared": f"{last[0]} W{last[1]}",
            "max_abs_p10_diff": round(max(d10), 3) if d10 else None, "max_abs_p90_diff": round(max(d90), 3) if d90 else None,
            "mean_abs_p10_diff": round(float(np.mean(d10)), 4) if d10 else None,
            "mean_abs_p90_diff": round(float(np.mean(d90)), 4) if d90 else None,
            "note": "rebuilt = sim.fit on own-source RB rows before the served file's cut-off; served = "
                    "data/range_params.json as fitted (spread 1.0); both with data/sim_params.json for the median and "
                    "the chance of sitting"}


# ----------------------------------------------------------------------------------------------- statistics
def _r(x, k=4):
    return None if x is None else round(float(x), k)


def rate(u, cl, m):
    st = C.cl_stats(u[m].astype(float), cl[m])
    if not st.get("n"):
        return {"n": 0}
    se = st.get("se")
    return {"n": st["n"], "clusters": st["clusters"], "rate": st["mean"], "se": se,
            "z_vs_10pct": ((st["mean"] - TARGET) / se if se else None)}


def joint(u, cl, mt, mc):
    """Targeted minus no-change with one clustered SE over both groups (a game can hold rows of both)."""
    nt, nc = int(mt.sum()), int(mc.sum())
    if not nt or not nc:
        return {}
    x = u.astype(float)
    inf = np.where(mt, (x - x[mt].mean()) / nt, 0.0) - np.where(mc, (x - x[mc].mean()) / nc, 0.0)
    acc = defaultdict(float)
    for c, v in zip(cl[mt | mc], inf[mt | mc]):
        acc[c] += v
    s = np.array(list(acc.values()))
    G = len(s)
    se = float(np.sqrt(G / (G - 1) * np.sum(s ** 2))) if G > 1 else None
    d = float(x[mt].mean() - x[mc].mean())
    return {"diff": d, "se": se, "z": d / se if se else None}


def compare(u, cl, mt, mc):
    a, b = rate(u, cl, mt), rate(u, cl, mc)
    sa = {"n": a.get("n", 0), "mean": a.get("rate"), "se": a.get("se")}
    sb = {"n": b.get("n", 0), "mean": b.get("rate"), "se": b.get("se")}
    d = C.diff_stats(sa, sb)
    return {"new_qb": a, "no_change": b, "diff": d.get("diff"), "se": d.get("se"), "z": d.get("z"),
            "joint": joint(u, cl, mt, mc)}


def rnd(o):
    if isinstance(o, dict):
        return {k: rnd(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [rnd(v) for v in o]
    if isinstance(o, (float, np.floating)):
        return round(float(o), 5)
    if isinstance(o, np.integer):
        return int(o)
    if isinstance(o, np.bool_):
        return bool(o)
    return o


def tables(out, p10k="p10", p90k="p90", seasons=C.T):
    ok = np.array([o["has_range"] and o["season"] in seasons for o in out])
    A = [o for o, k in zip(out, ok) if k]
    arr = lambda k, t=float: np.array([o[k] for o in A], t)   # noqa: E731
    y, p10, p90, proj, pp = arr("y"), arr(p10k), arr(p90k), arr("proj"), arr("p_play")
    targ, season = arr("targeted", bool), arr("season", int)
    role = np.array([o["role"] for o in A], dtype=object)
    cl = np.array([o["cluster"] for o in A], dtype=object)
    under, over = y < p10, y > p90
    all_ = np.ones(len(A), bool)
    cells = [("all targeted", all_)] + [(f"role {c}", role == c) for c in C.ROLE_CELLS]

    def block(m):
        return {"under_p10": compare(under, cl, targ & m, ~targ & m), "over_p90": compare(over, cl, targ & m, ~targ & m)}

    res = {"n_rows": int(len(A)), "all_rb": {"under_p10": rate(under, cl, all_), "over_p90": rate(over, cl, all_)},
           "pooled": block(all_),
           "by_role": {name: block(m) for name, m in cells[1:]},
           "by_season": {str(s): block(season == s) for s in seasons}}

    def level(m):
        if not m.any():
            return {"n": 0}
        w = p90[m] - p10[m]
        g = C.cl_stats(y[m] - p10[m], cl[m])
        return {"n": int(m.sum()), "proj": proj[m].mean(), "served": arr("served")[m].mean(), "actual": y[m].mean(),
                "p_play": pp[m].mean(), "in_doubt_share": (pp[m] < sim.EXPECTED_P).mean(),
                "p10": p10[m].mean(), "p90": p90[m].mean(), "width": w.mean(),
                "width_over_proj": w.sum() / proj[m].sum(), "p10_over_proj": p10[m].sum() / proj[m].sum(),
                "actual_minus_p10": g["mean"], "actual_minus_p10_se": g["se"],
                "actual_minus_p10_q10": float(np.quantile(y[m] - p10[m], 0.1))}

    res["levels"] = {"new_qb": level(targ), "no_change": level(~targ)}
    g = C.diff_stats(C.cl_stats((y - p10)[targ], cl[targ]), C.cl_stats((y - p10)[~targ], cl[~targ]))
    res["levels"]["actual_minus_p10_diff"] = g
    edges = [float(x) for x in np.quantile(proj, [1 / 3, 2 / 3])]
    third = np.digitize(proj, edges)
    res["by_projection_third"] = {
        "edges": edges, "note": "thirds of the projection over all rows with a range: the two groups at a similar "
                                "projection",
        "thirds": [{"third": ("low", "middle", "high")[t], **block(third == t),
                    "levels": {"new_qb": level(targ & (third == t)), "no_change": level(~targ & (third == t))}}
                   for t in range(3)]}
    gate_cells = []
    for name, m in cells:
        if name not in GATE_ORDER:
            continue
        c = compare(under, cl, targ & m, ~targ & m)
        n = c["new_qb"].get("n", 0)
        gate_cells.append({"cell": name, "n": n, "n_no_change": c["no_change"].get("n", 0),
                           "rate_new_qb": c["new_qb"].get("rate"), "rate_no_change": c["no_change"].get("rate"),
                           "under_new_qb": int((under & targ & m).sum()), "under_no_change": int((under & ~targ & m).sum()),
                           "diff": c["diff"], "se": c["se"], "z": c["z"], "joint_z": c["joint"].get("z"),
                           "passes": bool(n >= GATE_N and c["z"] is not None and c["z"] <= GATE_Z)})
    gate_cells.sort(key=lambda g_: GATE_ORDER.index(g_["cell"]))
    return res, gate_cells


def record(Reg, variant, result):
    """Append a result once: a rerun rewrites the JSON but never adds a second result line to the registry."""
    if Reg.entry(IDEA, variant)["result"] is None:
        Reg.record(IDEA, variant, result)
    else:
        print(f"  registry: {variant} already has a result; not appended again")


def main():
    Reg = protocol.Registry(REGISTRY)
    assert Reg.primary(IDEA) == PRIMARY, "the pre-registration is missing"
    out, counts, check, proj_info, sp_rb, fit_rows = build()
    doc = {"idea": IDEA, "step": "floor-1-measure (measurement only: no correction fitted or scored)",
           "registry": str(REGISTRY.relative_to(C.ROOT)), "choices": CHOICES, "counts": counts,
           "projection_file": proj_info, "point_in_time_check": check, "as_served_check": as_served(out, fit_rows),
           "range_spread_today_rb": sp_rb}
    # ---- every choice above is fixed before any rate below is computed ----
    res, gate_cells = tables(out)
    first = next((g for g in gate_cells if g["passes"]), None)
    gate = {"rule": f"under-p10 rate, new-QB minus no-change, z <= {GATE_Z} (cd_common.diff_stats) with n >= {GATE_N} "
                    f"targeted rows; first passing cell in the order {list(GATE_ORDER)}",
            "passed": first is not None, "cell": first["cell"] if first else None, "cells": gate_cells,
            "cells_looked_at": len(gate_cells),
            "caution": "four cells are looked at, so a pass at z -2 is weak; the passing cell's count of results "
                       "under p10 (`under_new_qb`) says how few events carry it"}
    doc["registered"] = dict(res, gate=gate)
    doc["gate"] = gate
    r2, g2 = tables(out, seasons=tuple(s for s in C.T if s >= 2022))
    doc["sensitivity_2022_26"] = dict(r2, gate_cells_not_the_gate=g2,
                                      note="2021 left out (its ranges are fitted on 2021's earlier weeks alone)")
    if sp_rb:
        r3, g3 = tables(out, "s10", "s90")
        doc["sensitivity_spread_today"] = dict(
            {k: r3[k] for k in ("n_rows", "all_rb", "pooled", "by_role", "levels")}, gate_cells_not_the_gate=g3,
            note="today's card spread for RB (data/range_spread.json, derived on all seasons: not point in time) laid "
                 "over each week's table")
    doc = rnd(doc)
    OUT.write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n")
    fields = ["i", "season", "week", "cluster", "y", "targeted", "role", "vet", "served", "proj", "p_play",
              "p10", "p25", "p50", "p75", "p90", "has_range", "why", "s10", "s90"]
    payload = json.dumps({"fields": fields, "rows": [[o[k] for k in fields] for o in out]}, separators=(",", ":"))
    with open(FLOOR_ROWS, "wb") as fh:
        with gzip.GzipFile(fileobj=fh, mode="wb", mtime=0, filename="") as gz:
            gz.write(payload.encode())
    if not gate["passed"]:
        slim = [{k: g[k] for k in ("cell", "n", "diff", "se", "z", "passes")} for g in rnd(gate_cells)]
        record(Reg, PRIMARY, {"run": False, "gate": {"passed": False, "cell": None, "cells": slim}})
        for v in DIAGNOSTICS:
            record(Reg, v, {"run": False, "reason": "gate not passed"})

    def line(name, b):
        u, o = b["under_p10"], b["over_p90"]
        f = lambda x: "   n/a" if x is None else f"{100 * x:6.2f}"   # noqa: E731
        z = lambda x: "  n/a" if x is None else f"{x:+5.2f}"   # noqa: E731
        print(f"  {name:<16} n {u['new_qb'].get('n', 0):>4}/{u['no_change'].get('n', 0):>5}  under {f(u['new_qb'].get('rate'))} "
              f"vs {f(u['no_change'].get('rate'))}  d {f(u['diff'])} se {f(u['se'])} z {z(u['z'])} (joint {z(u['joint'].get('z'))})"
              f"   over {f(o['new_qb'].get('rate'))} vs {f(o['no_change'].get('rate'))}  d {f(o['diff'])} se {f(o['se'])} z {z(o['z'])}")

    R_ = doc["registered"]
    print("counts:", json.dumps(doc["counts"]))
    print("as served:", json.dumps(doc["as_served_check"]))
    print("all RB:", json.dumps(R_["all_rb"]))
    line("pooled", R_["pooled"])
    for k, b in R_["by_role"].items():
        line(k, b)
    for k, b in R_["by_season"].items():
        line(k, b)
    for t in R_["by_projection_third"]["thirds"]:
        line("proj " + t["third"], t)
    print("levels:", json.dumps(R_["levels"]))
    line("2022-26 pooled", doc["sensitivity_2022_26"]["pooled"])
    if sp_rb:
        line("spread today", doc["sensitivity_spread_today"]["pooled"])
        print("  spread-today all RB:", json.dumps(doc["sensitivity_spread_today"]["all_rb"]))
    print("gate:", json.dumps(doc["gate"]))
    print("wrote", OUT, "and", FLOOR_ROWS)


if __name__ == "__main__":
    main()
