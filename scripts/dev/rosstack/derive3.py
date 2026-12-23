"""Round 3 of the rest-of-season stack: the same rule on the MEAN scale, the basis the board's sums run on.

Rounds 1 and 2 showed that on the frame's served (median) values most of the ROS-sum gain is level. The board's
rest-of-season sums (model.skill_ros_live, basis "mean") are on the mean, so the deciding test is run there.
Registered AFTER rounds 1 and 2 were seen; every season is still scored at weights chosen on the seasons before.

    python scripts/dev/rosstack/mean_frame.py           # the members on the mean scale
    python scripts/dev/rosstack/derive3.py --register   # before the score
    python scripts/dev/rosstack/derive3.py              # writes reports/derive_ros_stack_mean.json
"""
from __future__ import annotations

import gzip
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import derive as D  # noqa: E402
import protocol as P  # noqa: E402
import importlib.util  # noqa: E402

_spec = importlib.util.spec_from_file_location("rosstack_register", Path(__file__).resolve().parent / "register.py")
_reg = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_reg)
NW = D.NW
OUT = D.ROOT / "reports" / "derive_ros_stack_mean.json"
IDEA = "ros_stack_mean"
MEAN = ("MEAN BASIS (round 3, registered after rounds 1 and 2 were seen): N and neutral are the same origin models' "
        "predictions before the median offsets (own_model's mean fit; scripts/dev/rosstack/mean_frame.py), the scale "
        "of the board's rest-of-season sums; on his bye next week the mean level stands in for N; S and its "
        "stand-in rule are unchanged (under 2 games: the mean level). The control is 0.5 N + 0.5 neutral on the mean "
        "scale and scores 0. Starters as before (by the served level). Pick-right pairs: the mean control's values "
        "within 10%. ")
RERUN = ("RERUN, replaces the first result: that run was void (mean_frame.py returned the served values, a median fit "
         "has no offsets to remove, so it repeated round 1 exactly and showed nothing new). Mean = the ridge fit. ")
SPECS = [
    ("stack3_mean_nested", True,
     _reg.FRAME + _reg.GRID + MEAN + "PRIMARY of this idea. One triple, nested walk-forward plateau value (2021 at the "
     "control). Objective and verdict: ROS-sum MAE, protocol.verdict sound path (pooled, 2026, starters z >= -1). "
     "Proposed live weights = the rule on 2021-26. PRECEDENCE: the board's sums are on the mean, so this result, not "
     "ros_stack/stack3_nested's, decides whether the stack is wired and with which weights."),
    ("mean_control_vs_served", False,
     _reg.FRAME + MEAN + "The mean-scale control scored against the frame's served (median) control: how much of "
     "round 1's level gap the mean basis already closes."),
    ("round1_weights_on_mean", False,
     _reg.FRAME + MEAN + "Round 1's proposed weights (its rule on 2021-26, in sample) on the mean-scale members."),
    ("nonstarters_only_mean", False,
     _reg.FRAME + _reg.GRID + MEAN + "The stack for non-starters only (fitted on their rows), starters at the control."),
    ("live_source_mean", False,
     _reg.FRAME + _reg.GRID + MEAN + "The primary's rule with S from own_model's om_ppg (om_g >= 2, else the mean level)."),
    ("in_sample_mean", False,
     _reg.FRAME + _reg.GRID + MEAN + "The plateau value on 2021-26 scored on 2021-26; in sample, never adoptable."),
]


def register():
    r = P.Registry(D.REG)
    for var, prim, spec in SPECS:
        if r.entry(IDEA, var) is None:
            r.register(IDEA, var, spec, primary=prim)
    print("registered", [v for v, _, _ in SPECS])


def main():
    F = NW.load()
    R = NW.ros_frame(F)
    reg = P.Registry(D.REG)
    g, n, y, s_arr, pos, start = R["g"], R["n"], R["y"], R["s"], R["pos"], R["start"]
    k = len(y)
    rc = NW.codes(R["cl"])
    # i0 for every player-origin
    rs = json.loads(gzip.decompress((D.CACHE / "research_later_weeks_rows.json.gz").read_bytes()))
    i0 = {(r["s"], r["w0"], r["key"]): (r["i0"], r["n_prior"]) for r in rs}
    del rs
    mf = json.loads(gzip.decompress((D.CACHE / "research_ros_stack_mean.json.gz").read_bytes()))
    keys = [i0[(int(a), int(b), str(c))] for a, b, c in zip(R["s"], R["w0"], R["key"])]
    M = [mf[str(i)] for i, _ in keys]
    assert max(abs(m[3] - L) for m, L in zip(M, R["L"])) < 1e-9
    Lm = np.array([m[0] for m in M])
    Nm = np.array([m[1] if m[1] is not None else m[0] for m in M])
    neum = np.array([m[2] for m in M])
    npri = np.array([q for _, q in keys])
    # S: the frame's season average; its stand-in (under 2 games) is now the MEAN level
    S = np.where(npri >= 2, R["savg"], Lm)
    ppg = json.loads(gzip.decompress((D.CACHE / "research_ros_stack_ppg.json.gz").read_bytes()))
    Sl = np.array([(lambda v, L: v[0] if v and v[0] is not None and (v[1] or 0) >= 2 else L)(
        ppg.get(f"{int(a)}|{int(b)}|{c}"), L) for a, b, c, L in zip(R["s"], R["w0"], R["key"], Lm)], float)
    served = 0.5 * R["N"] + 0.5 * R["neu"]
    ctrl = 0.5 * Nm + 0.5 * neum
    X = np.stack([Nm, neum, S], axis=1)
    E = D.loss(X, n, y)
    Xl = np.stack([Nm, neum, Sl], axis=1)
    El = D.loss(Xl, n, y)
    ones = np.ones(k, bool)
    V, params = {}, {}
    V["stack3_mean_nested"], params["stack3_mean_nested"] = D.nested(E, rc, s_arr, X, ctrl)
    full = D.plateau_value(E, rc, ones)
    w_all = full[0]
    params["in_sample_mean"] = {"value": [round(float(x), 3) for x in w_all], "best": [float(x) for x in full[1]],
                                "plateau_points": full[2], "plateau_min": [float(x) for x in full[3]], "plateau_max": [float(x) for x in full[4]]}
    V["in_sample_mean"] = X @ w_all
    w1 = D.plateau_value(D.loss(np.stack([R["N"], R["neu"], R["savg"]], axis=1), n, y), rc, ones)[0]
    V["round1_weights_on_mean"] = X @ w1
    params["round1_weights_on_mean"] = [round(float(x), 3) for x in w1]
    V["nonstarters_only_mean"], params["nonstarters_only_mean"] = D.nested(E, rc, s_arr, X, ctrl, fit=~start, apply=~start)
    V["live_source_mean"], params["live_source_mean"] = D.nested(El, rc, s_arr, Xl, ctrl)
    params["live_source_mean"]["in_sample"] = [round(float(x), 3) for x in D.plateau_value(El, rc, ones)[0]]
    V["mean_control_vs_served"] = ctrl

    # pick-right pairs on the mean control
    og = defaultdict(list)
    for i in range(k):
        og[(int(s_arr[i]), int(R["w0"][i]), str(pos[i]))].append(i)
    pa, pb, pw = [], [], []
    for (s, w0, _), ii in sorted(og.items()):
        ii = np.array(ii)
        cv = ctrl[ii]
        a, b = np.triu_indices(len(ii), 1)
        hi = np.maximum(cv[a], cv[b])
        ok = (hi > 0) & (np.abs(cv[a] - cv[b]) <= 0.10 * hi)
        pa.append(ii[a[ok]]); pb.append(ii[b[ok]]); pw.append(np.full(int(ok.sum()), s * 100 + w0))
    pa, pb, pw = np.concatenate(pa), np.concatenate(pb), NW.codes(np.concatenate(pw))
    sy = np.sign(R["ybar"][pa] - R["ybar"][pb])
    both = start[pa] & start[pb]

    def hits(v):
        sv = np.sign(v[pa] - v[pb])
        return np.where((sv == 0) | (sy == 0), 0.5, (sv == sy).astype(float))

    def pick(v, base, m=None):
        m = np.ones(len(pa), bool) if m is None else m
        dd = (hits(v) - hits(base))[m]
        per = np.bincount(pw[m], weights=dd, minlength=pw.max() + 1)
        nw = int((np.bincount(pw[m], minlength=pw.max() + 1) > 0).sum())
        se = float(np.sqrt((per ** 2).sum() * nw / max(nw - 1, 1)) / m.sum())
        return {"pairs": int(m.sum()), "rate_base": round(float(hits(base)[m].mean()), 4), "rate": round(float(hits(v)[m].mean()), 4),
                "gain_pts": round(100 * float(dd.mean()), 3), "z": None if se == 0 else round(float(dd.mean() / se), 2)}

    cells_r = {"RB": pos == "RB", "WR": pos == "WR", "TE": pos == "TE", "starters": start, "rest": ~start,
               **{f"{p} starters": (pos == p) & start for p in D.POS}, **{f"{p} rest": (pos == p) & ~start for p in D.POS}}
    res = {}
    for nm, v in V.items():
        base = served if nm == "mean_control_vs_served" else ctrl
        e0, e1 = base * n - y, v * n - y
        per = {s: D.cmp_rows(e0, e1, R["cl"], s_arr == s) for s in D.SEASONS}
        sub = D.cmp_rows(e0, e1, R["cl"], ~start if nm == "nonstarters_only_mean" else start)
        ver = P.verdict(per, sub, D.SOUND, registry_entry=reg.entry(IDEA, nm))
        raw = P.verdict(per, sub, D.SOUND)
        e0w, e1w = base[g] - F["y"], v[g] - F["y"]
        perw = {s: D.cmp_rows(e0w, e1w, F["cl"], F["s"] == s) for s in D.SEASONS}
        verw = P.verdict(perw, D.cmp_rows(e0w, e1w, F["cl"], F["start"]), D.SOUND)
        res[nm] = {"ros": NW.summ(ver), "rule_alone": {"adopt": raw["adopt"], "path": raw["path"], "reasons": raw["reasons"]},
                   "weekly": NW.summ(verw), "ros_cells": {cn: D.short(D.cmp_rows(e0, e1, R["cl"], m)) for cn, m in cells_r.items()},
                   "weekly_cells": {cn: D.short(D.cmp_rows(e0w, e1w, F["cl"], m[g])) for cn, m in cells_r.items()},
                   "pick_right": {"all": pick(v, base), "starter_pairs": pick(v, base, both),
                                  **{p: pick(v, base, pos[pa] == p) for p in D.POS}},
                   "bias_ros": {"base": round(float(e0.mean()), 3), "new": round(float(e1.mean()), 3)},
                   "mae_ros": {"base": round(float(np.abs(e0).mean()), 3), "new": round(float(np.abs(e1).mean()), 3)}}
        if reg.entry(IDEA, nm)["result"] is None or "--rerun" in sys.argv:
            a = res[nm]["ros"]
            reg.record(IDEA, nm, {"summary": ("" if "--rerun" not in sys.argv else RERUN) + (
                f"ROS sum {a['pct']:+.3f}% z {a['z']}, {a['wins_or_ties']} of 6, 2026 z {a['seasons'][P.CURRENT][1]}, targeted "
                f"z {a['starters'][1]}; starters {res[nm]['ros_cells']['starters'][0]:+.3f}% z {res[nm]['ros_cells']['starters'][1]}; "
                f"weekly {res[nm]['weekly']['pct']:+.3f}% z {res[nm]['weekly']['z']}; pick-right "
                f"{res[nm]['pick_right']['all']['gain_pts']:+.2f} pts z {res[nm]['pick_right']['all']['z']}; adopt {a['adopt']} "
                f"({a['path'] or a['registry'] or '; '.join(a['reasons'])})")})

    # cells in sample, the interaction on the season average's weight
    masks = {"all": ones, "RB": pos == "RB", "WR": pos == "WR", "TE": pos == "TE", "starters": start, "rest": ~start}
    kk = rc.max() + 1
    WL = D.W[D.LEGAL]
    sums = {}
    for nm, m in masks.items():
        Sx = np.zeros((kk, len(D.W)))
        np.add.at(Sx, rc[m], E[m].astype(np.float64))
        sums[nm] = Sx[:, D.LEGAL]
    rng = np.random.default_rng(20261223)
    draws = {nm: [] for nm in masks}
    for _ in range(D.BOOT):
        wt = np.bincount(rng.integers(0, kk, kk), minlength=kk).astype(float)
        for nm in masks:
            draws[nm].append(WL[int(np.argmin(wt @ sums[nm]))])
    cells = {}
    for nm, m in masks.items():
        pv = D.plateau_value(E, rc, m)
        best = WL[int(np.argmin(sums[nm].sum(axis=0)))]
        best_all = WL[int(np.argmin(sums["all"].sum(axis=0)))]
        dr = np.array(draws[nm])
        se = float((dr[:, 2] - np.array(draws["all"])[:, 2]).std(ddof=1))
        mm, sse = NW.cmean((E[m][:, [D.CTRL]] - E[m][:, [int(np.argmin(pv[5]))]]).astype(np.float64), rc[m])
        cells[nm] = {"n": int(m.sum()), "best_legal": [float(x) for x in best], "value": [round(float(x), 3) for x in pv[0]],
                     "plateau_c": [float(pv[3][2]), float(pv[4][2])], "plateau_a": [float(pv[3][0]), float(pv[4][0])],
                     "c_ci68": [float(np.quantile(dr[:, 2], .16)), float(np.quantile(dr[:, 2], .84))],
                     "c_ci95": [float(np.quantile(dr[:, 2], .025)), float(np.quantile(dr[:, 2], .975))],
                     "gain_best_pct": round(100 * float(mm[0] / E[m][:, D.CTRL].mean()), 3), "z_best": round(float(mm[0] / sse[0]), 2) if sse[0] else None,
                     "c_diff": round(float(best[2] - best_all[2]), 3), "c_diff_se": round(se, 3),
                     "interaction_z": None if nm == "all" or se == 0 else round(float((best[2] - best_all[2]) / se), 2)}
    mae_all = E.mean(axis=0, dtype=np.float64)
    curve = []
    for cval in np.round(np.arange(-0.1, 0.5001, 0.05), 3):
        idx = np.where(np.abs(D.W[:, 2] - cval) < 1e-9)[0]
        j = idx[int(np.argmin(mae_all[idx]))]
        row = {"c": float(cval), "a": float(D.W[j, 0]), "b": float(D.W[j, 1])}
        for cn in ("all", "starters", "rest"):
            mk = masks[cn]
            m2, se2 = NW.cmean((E[mk][:, [D.CTRL]] - E[mk][:, [j]]).astype(np.float64), rc[mk])
            row[cn] = [round(100 * float(m2[0] / E[mk][:, D.CTRL].mean()), 3), round(float(m2[0] / se2[0]), 2) if se2[0] else None]
        curve.append(row)
    # levels per graded week
    lev = {}
    for cn, m in (("starters", start), ("rest", ~start)):
        wts = n[m]
        avg = lambda a: round(float((a[m] * wts).sum() / wts.sum()), 3)   # noqa: E731
        lev[cn] = {"actual": avg(R["ybar"]), "served_control": avg(served), "mean_control": avg(ctrl), "season_avg": avg(S),
                   "stack": avg(V["in_sample_mean"])}
    # what moves on a board
    newv = V["in_sample_mean"]
    mv = {"weights": [round(float(x), 3) for x in w_all]}
    for p in D.POS:
        m = (pos == p) & start
        d = np.abs(newv - ctrl)[m]
        t3 = t12 = no = 0
        for w0 in sorted(set(R["w0"][s_arr == P.CURRENT].tolist())):
            ii = np.where((s_arr == P.CURRENT) & (R["w0"] == w0) & (pos == p))[0]
            o = ii[np.argsort(-ctrl[ii], kind="stable")]
            q = ii[np.argsort(-newv[ii], kind="stable")]
            no += 1
            t3 += int(list(o[:3]) != list(q[:3]))
            t12 += int(list(o[:12]) != list(q[:12]))
        mv[p] = {"mean_abs": round(float(d.mean()), 3), "p95": round(float(np.quantile(d, .95)), 3), "max": round(float(d.max()), 3),
                 "mean_signed": round(float((newv - ctrl)[m].mean()), 3),
                 "rest_mean_abs": round(float(np.abs(newv - ctrl)[(pos == p) & ~start].mean()), 3),
                 "rest_mean_signed": round(float((newv - ctrl)[(pos == p) & ~start].mean()), 3),
                 "origins_2026": no, "top3_changed": t3, "top12_changed": t12}
    out = {"variants": res, "params": params, "cells": cells, "curve_c": curve, "levels": lev, "moves": mv,
           "season_avg_is_level": int((npri < 2).sum())}
    OUT.write_text(json.dumps(out, indent=1, default=float))
    for nm, r in res.items():
        a, w_ = r["ros"], r["weekly"]
        print(f"\n{nm} ROS {a['pct']:+.3f}% z {a['z']} w/t {a['wins_or_ties']} adopt {a['adopt']} path {a['path']} exp {a['expected_realised_pct']} "
              f"reasons {a['reasons']} reg {a['registry']} | rule alone {r['rule_alone']}")
        print("   seasons", {s: [v[0], round(v[1], 2)] for s, v in a["seasons"].items()}, "targeted", a["starters"])
        print("   cells", r["ros_cells"])
        print(f"   weekly {w_['pct']:+.3f}% z {w_['z']} starters {w_['starters']} seasons", {s: [v[0], round(v[1], 2)] for s, v in w_["seasons"].items()})
        print("   weekly cells", r["weekly_cells"])
        print("   pick", {q: [x["pairs"], x["rate_base"], x["gain_pts"], x["z"]] for q, x in r["pick_right"].items()}, "bias", r["bias_ros"], "mae", r["mae_ros"])
        print("   params", json.dumps(params.get(nm)))
    for nm, c in cells.items():
        print("CELL", nm, json.dumps(c))
    for c in curve:
        print("CURVE", json.dumps(c))
    print("LEVELS", json.dumps(lev))
    print("MOVES", json.dumps(mv))


if __name__ == "__main__":
    register() if "--register" in sys.argv else main()
