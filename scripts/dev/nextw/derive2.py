"""Round 2 of the NEXT_WEIGHT derivation: the protocol's cell rule (derivation_protocol.md section 2), walk-forward.

Registered AFTER round 1 showed the TE cell's optimum far from the pooled one (interaction z -4.5), so the idea is
data-suggested; what protects it is that every season is scored at values chosen on the seasons before it,
the split decision included.

    python scripts/dev/nextw/derive2.py        # writes reports/derive_next_weight_cells.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import derive as D  # noqa: E402
import protocol as P  # noqa: E402
from register import FRAME, REG  # noqa: E402

OUT = D.ROOT / "reports" / "derive_next_weight_cells.json"
IDEA = "next_weight_cells"
SPECS = [
    ("cell_rule_nested", True,
     FRAME + "ROUND 2, registered after round 1's cells were seen. PRIMARY. The protocol's cell rule applied "
     "walk-forward: for each season, on the seasons before it, a position (n >= 300) takes its own weight only if "
     "its MAE optimum on the 0..1 grid differs from the pooled optimum by more than 2 SE of the difference "
     "(400 team-season bootstrap draws, seed 20261223); its weight is then its cell's plateau centre and the "
     "other positions share the plateau centre of the rows left. No split: one pooled plateau centre. 2021 at the "
     "control. Verdict: protocol.verdict, sound path, weekly MAE h2-5 vs the control (0.5 everywhere), targeted "
     "rows = starters. Proposed live values: the rule applied to 2021-26."),
    ("split_only_rest_at_control", False,
     FRAME + "The same split decision; a split position takes its plateau centre, every other position stays 0.5."),
]
LEGAL = (D.GRID >= 0) & (D.GRID <= 1)
POS = ("RB", "WR", "TE")


def rule(E, c, F, ts, before, rng):
    """{pos: weight}, and the detail, from the rows in `before`."""
    k = ts.max() + 1
    sums = {}
    for nm, m in [("all", before)] + [(p, before & (F["pos"] == p)) for p in POS]:
        S = np.zeros((k, len(D.GRID)))
        np.add.at(S, ts[m], E[m])
        sums[nm] = S[:, LEGAL]
    g = D.GRID[LEGAL]
    draws = {nm: [] for nm in sums}
    for _ in range(D.BOOT):
        w = np.bincount(rng.integers(0, k, k), minlength=k).astype(float)
        for nm in sums:
            draws[nm].append(g[int(np.argmin(w @ sums[nm]))])
    split, detail = [], {}
    for p in POS:
        diff = float(g[int(np.argmin(sums[p].sum(axis=0)))] - g[int(np.argmin(sums["all"].sum(axis=0)))])
        se = float((np.array(draws[p]) - np.array(draws["all"])).std(ddof=1))
        z = None if se == 0 else diff / se
        n = int((before & (F["pos"] == p)).sum())
        detail[p] = {"n": n, "diff": round(diff, 2), "se": round(se, 3), "z": None if z is None else round(z, 2)}
        if n >= D.MIN_CELL and z is not None and abs(z) > 2:
            split.append(p)
    rest = before & ~np.isin(F["pos"], split)
    rest_v = D.plateau(E, c, rest)[0]
    w = {p: (D.plateau(E, c, before & (F["pos"] == p))[0] if p in split else rest_v) for p in POS}
    return w, {"split": split, "tests": detail, "weights": {p: round(v, 3) for p, v in w.items()}}


def main():
    reg = P.Registry(REG)
    for var, prim, spec in SPECS:
        if reg.entry(IDEA, var) is None:
            reg.register(IDEA, var, spec, primary=prim)
    F = D.load()
    y = F["y"]
    pred = D.GRID[None, :] * F["N"][:, None] + (1 - D.GRID[None, :]) * F["neu"][:, None]
    E = np.abs(pred - y[:, None])
    c = D.codes(F["cl"])
    ts = D.codes(np.char.add(np.char.add(F["s"].astype(str), "|"), F["team"]))
    ctrl = pred[:, D.CTRL]
    rng = np.random.default_rng(20261223)
    a1 = np.full(len(y), 0.5)
    a2 = np.full(len(y), 0.5)
    picks = {}
    for s in D.SEASONS[1:]:
        w, det = rule(E, c, F, ts, F["s"] < s, rng)
        picks[s] = det
        for p in POS:
            m = (F["s"] == s) & (F["pos"] == p)
            a1[m] = w[p]
            a2[m] = w[p] if p in det["split"] else 0.5
    w_all, det_all = rule(E, c, F, ts, np.ones(len(y), bool), rng)
    out = {"nested": picks, "proposed_2021_26": det_all, "variants": {}}
    masks = {"RB": F["pos"] == "RB", "WR": F["pos"] == "WR", "TE": F["pos"] == "TE", "w+2": F["hc"] == 2, "w+3": F["hc"] == 3,
             "w+4,5": F["hc"] == 4, "starters": F["start"], "rest": ~F["start"],
             "TE starters": (F["pos"] == "TE") & F["start"]}
    R = D.ros_frame(F)
    for nm, a in (("cell_rule_nested", a1), ("split_only_rest_at_control", a2)):
        v = a * F["N"] + (1 - a) * F["neu"]
        per = D.per_season(F, ctrl, v)
        sub = D.pooled_cmp(F, ctrl, v, F["start"])
        ver = P.verdict(per, sub, D.SOUND, registry_entry=reg.entry(IDEA, nm))
        # ROS sum
        k2 = len(R["y"])
        pc = np.bincount(R["g"], weights=ctrl, minlength=k2)
        pn = np.bincount(R["g"], weights=v, minlength=k2)
        rper = {}
        for s in D.SEASONS:
            m = R["s"] == s
            d = D.ST.paired_diff((pc[m] - R["y"][m]).tolist(), (pn[m] - R["y"][m]).tolist(), R["cl"][m].tolist())
            rper[s] = {"gain": d["mean"], "se": d["se"], "z": d["z"], "n": d["n"], "mae_a": d["loss_a"],
                       "mae_b": d["loss_b"], "pct": d["mean"] / d["loss_a"]}
        m = R["start"]
        d = D.ST.paired_diff((pc[m] - R["y"][m]).tolist(), (pn[m] - R["y"][m]).tolist(), R["cl"][m].tolist())
        rver = P.verdict(rper, {"gain": d["mean"], "se": d["se"], "z": d["z"], "n": d["n"], "pct": d["mean"] / d["loss_a"]}, D.SOUND)
        mt = R["pos"] == "TE"
        d = D.ST.paired_diff((pc[mt] - R["y"][mt]).tolist(), (pn[mt] - R["y"][mt]).tolist(), R["cl"][mt].tolist())
        cells = {}
        for cn, m in masks.items():
            x = D.pooled_cmp(F, ctrl, v, m)
            cells[cn] = [round(100 * (x["pct"] or 0), 3), x["z"], x["n"]]
        out["variants"][nm] = {"weekly": D.summ(ver), "ros_sum": D.summ(rver), "cells": cells,
                               "ros_sum_te": [round(100 * d["mean"] / d["loss_a"], 3), d["z"], d["n"]]}
        if reg.entry(IDEA, nm)["result"] is None:
            wk, r = out["variants"][nm]["weekly"], out["variants"][nm]["ros_sum"]
            reg.record(IDEA, nm, {"summary": f"weekly {wk['pct']:+.3f}% z {wk['z']}, 2026 z {wk['seasons'][P.CURRENT][1]}, "
                                             f"starters z {wk['starters'][1]}; TE rows {cells['TE'][0]:+.3f}% z {cells['TE'][1]}; "
                                             f"ROS sum {r['pct']:+.3f}% z {r['z']}; adopt {wk['adopt']} "
                                             f"({wk['path'] or wk['registry'] or '; '.join(wk['reasons'])})"})
    # what moves with the proposed values (2026 origins): later-week value per player-origin
    newv = np.array([w_all[p] for p in R["pos"]]) * R["N"] + (1 - np.array([w_all[p] for p in R["pos"]])) * R["neu"]
    oldv = 0.5 * R["N"] + 0.5 * R["neu"]
    mv = {}
    for p in POS:
        m = (R["pos"] == p)
        ms = m & R["start"]
        chg3 = chg12 = n = 0
        ex = None
        for w0 in sorted(set(R["w0"][m & (R["s"] == P.CURRENT)].tolist())):
            ii = np.where(m & (R["s"] == P.CURRENT) & (R["w0"] == w0))[0]
            o = ii[np.argsort(-oldv[ii], kind="stable")]
            nw = ii[np.argsort(-newv[ii], kind="stable")]
            n += 1
            chg3 += int(list(o[:3]) != list(nw[:3]))
            chg12 += int(list(o[:12]) != list(nw[:12]))
        d = np.abs(newv - oldv)
        mv[p] = {"weight": round(w_all[p], 3), "mean_abs_move_starters": round(float(d[ms].mean()), 3),
                 "p95_abs_move_starters": round(float(np.quantile(d[ms], .95)), 3), "max_abs_move_starters": round(float(d[ms].max()), 3),
                 "origins_2026": n, "top3_order_changed": chg3, "top12_order_changed": chg12}
    out["moves"] = mv
    OUT.write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps(out, default=float))


if __name__ == "__main__":
    main()
