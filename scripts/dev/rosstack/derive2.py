"""Round 2 of the rest-of-season stack: how much of the gain is level, how much is the player?

Round 1 showed the frame's control sits well under the graded sum (the frame serves own_model's MEDIAN; a sum of
weeks is graded nearer the mean, and the board's sums run on the mean), and that k x control alone took most of the
ROS-sum gain. Registered AFTER round 1 was seen: diagnostics only, nothing here can adopt.

    python scripts/dev/rosstack/derive2.py --register     # before the score
    python scripts/dev/rosstack/derive2.py                # writes reports/derive_ros_stack_level.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import derive as D  # noqa: E402
import protocol as P  # noqa: E402
import importlib.util  # noqa: E402

_spec = importlib.util.spec_from_file_location("rosstack_register", Path(__file__).resolve().parent / "register.py")
_reg = importlib.util.module_from_spec(_spec)       # by path: scripts/dev/nextw has a register.py too
_spec.loader.exec_module(_reg)
FRAME, GRID = _reg.FRAME, _reg.GRID

NW = D.NW
OUT = D.ROOT / "reports" / "derive_ros_stack_level.json"
IDEA = "ros_stack_level"
EDGES = (2.0, 4.0, 6.0, 9.0, 12.0, 16.0)
DGRID = np.round(np.arange(-1.0, 4.0001, 0.05), 2)
LEVEL = ("LEVEL STAND-IN for the board's mean basis: control + d, d a per-week shift for his position x control-value "
         "bin (edges 2, 4, 6, 9, 12, 16 points), each d the nested plateau centre (median of the grid -1.00..4.00 "
         "step 0.05 within 1 SE of the best) on the ROS-sum loss of the seasons before (2021: d = 0; a bin under 300 "
         "player-origins borrows its position's d). ")
SPECS = [
    ("level_only", FRAME + LEVEL + "ROUND 2, registered after round 1 was seen; diagnostic. control + d against the "
     "control: the share of the gain that is level alone (no information about the player beyond his value bin)."),
    ("stack_on_level", FRAME + GRID + LEVEL + "ROUND 2, diagnostic. The primary's rule on level-corrected members "
     "(N + d, neutral + d, S unchanged), scored AGAINST control + d: what the season average adds once the level is "
     "right. Same objective, cells and pick-right (hits against control + d's order) as ros_stack/stack3_nested."),
    ("fixed_weights_on_level", FRAME + LEVEL + "ROUND 2, diagnostic. Round 1's proposed weights (the primary's rule "
     "on 2021-26, in sample) applied to the level-corrected members, against control + d: what the wired stack would "
     "add on a mean-like basis."),
]


def register():
    r = P.Registry(D.REG)
    for var, spec in SPECS:
        if r.entry(IDEA, var) is None:
            r.register(IDEA, var, spec, primary=False)
    print("registered", [v for v, _ in SPECS])


def main():
    F = NW.load()
    R = NW.ros_frame(F)
    reg = P.Registry(D.REG)
    g, n, y, s_arr, pos, start = R["g"], R["n"], R["y"], R["s"], R["pos"], R["start"]
    k = len(y)
    rc = NW.codes(R["cl"])
    ctrl = 0.5 * R["N"] + 0.5 * R["neu"]
    vb = np.searchsorted(np.array(EDGES), ctrl, side="right")
    # ---- the nested level shift --------------------------------------------------------------------
    Ed = np.abs((ctrl[:, None] + DGRID[None, :]) * n[:, None] - y[:, None])

    def centre(mask):
        e = Ed[mask]
        mae = e.mean(axis=0)
        b = int(np.argmin(mae))
        m, se = NW.cmean(e - e[:, [b]], rc[mask])
        return float(np.median(DGRID[(m <= se) | (np.arange(len(DGRID)) == b)]))
    d = np.zeros(k)
    picks = {}
    for s in D.SEASONS[1:] + ["all"]:
        before = np.ones(k, bool) if s == "all" else s_arr < s
        for p in D.POS:
            dp = centre(before & (pos == p))
            for b in range(len(EDGES) + 1):
                m = before & (pos == p) & (vb == b)
                v = centre(m) if m.sum() >= D.MIN_CELL else dp
                picks[f"{s}|{p}|{b}"] = v
                if s != "all":
                    d[(s_arr == s) & (pos == p) & (vb == b)] = v
    lvl = ctrl + d
    X1 = np.stack([R["N"], R["neu"], R["savg"]], axis=1)
    X2 = np.stack([R["N"] + d, R["neu"] + d, R["savg"]], axis=1)
    E2 = D.loss(X2, n, y)
    v_stack, pk = D.nested(E2, rc, s_arr, X2, lvl)
    v_stack[s_arr == D.SEASONS[0]] = lvl[s_arr == D.SEASONS[0]]
    w1 = D.plateau_value(D.loss(X1, n, y), rc, np.ones(k, bool))[0]          # round 1's proposed weights
    v_fixed = X2 @ w1
    # in sample on the level-corrected members (the in-sample d): the triple by cell, and the interaction on c
    d_all = np.array([picks[f"all|{p}|{b}"] for p, b in zip(pos, vb)])
    X3 = np.stack([R["N"] + d_all, R["neu"] + d_all, R["savg"]], axis=1)
    E3 = D.loss(X3, n, y)
    cells = {}
    masks = {"all": np.ones(k, bool), "RB": pos == "RB", "WR": pos == "WR", "TE": pos == "TE", "starters": start, "rest": ~start}
    kk = rc.max() + 1
    WL = D.W[D.LEGAL]
    sums = {}
    for nm, m in masks.items():
        S = np.zeros((kk, len(D.W)))
        np.add.at(S, rc[m], E3[m].astype(np.float64))
        sums[nm] = S[:, D.LEGAL]
    rng = np.random.default_rng(20261223)
    draws = {nm: [] for nm in masks}
    for _ in range(D.BOOT):
        wt = np.bincount(rng.integers(0, kk, kk), minlength=kk).astype(float)
        for nm in masks:
            draws[nm].append(WL[int(np.argmin(wt @ sums[nm]))][2])
    for nm, m in masks.items():
        pv = D.plateau_value(E3, rc, m)
        best = WL[int(np.argmin(sums[nm].sum(axis=0)))]
        best_all = WL[int(np.argmin(sums["all"].sum(axis=0)))]
        se = float((np.array(draws[nm]) - np.array(draws["all"])).std(ddof=1))
        lv0 = int(np.where((np.abs(D.W[:, 0] - 0.5) < 1e-9) & (np.abs(D.W[:, 2]) < 1e-9))[0][0])
        mm, sse = NW.cmean((E3[m][:, [lv0]] - E3[m][:, [int(np.argmin(pv[5]))]]).astype(np.float64), rc[m])
        cells[nm] = {"n": int(m.sum()), "best_legal": [float(x) for x in best], "value": [round(float(x), 3) for x in pv[0]],
                     "plateau_c": [float(pv[3][2]), float(pv[4][2])],
                     "gain_best_pct": round(100 * float(mm[0] / E3[m][:, lv0].mean()), 3), "z_best": round(float(mm[0] / sse[0]), 2) if sse[0] else None,
                     "c_diff": round(float(best[2] - best_all[2]), 3), "c_diff_se": round(se, 3),
                     "interaction_z": None if nm == "all" or se == 0 else round(float((best[2] - best_all[2]) / se), 2)}

    # ---- pick-right (pairs fixed by the control within 10%, hits against the given baseline's order) ----
    from collections import defaultdict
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
               **{f"{p} starters": (pos == p) & start for p in D.POS}}
    res = {}
    for nm, v, base in (("level_only", lvl, ctrl), ("stack_on_level", v_stack, lvl), ("fixed_weights_on_level", v_fixed, lvl)):
        e0, e1 = base * n - y, v * n - y
        per = {s: D.cmp_rows(e0, e1, R["cl"], s_arr == s) for s in D.SEASONS}
        sub = D.cmp_rows(e0, e1, R["cl"], start)
        ver = P.verdict(per, sub, D.SOUND, registry_entry=reg.entry(IDEA, nm))
        raw = P.verdict(per, sub, D.SOUND)
        e0w, e1w = base[g] - F["y"], v[g] - F["y"]
        perw = {s: D.cmp_rows(e0w, e1w, F["cl"], F["s"] == s) for s in D.SEASONS}
        verw = P.verdict(perw, D.cmp_rows(e0w, e1w, F["cl"], F["start"]), D.SOUND)
        res[nm] = {"ros": NW.summ(ver), "rule_alone": {"adopt": raw["adopt"], "path": raw["path"], "reasons": raw["reasons"]},
                   "weekly": NW.summ(verw), "ros_cells": {cn: D.short(D.cmp_rows(e0, e1, R["cl"], m)) for cn, m in cells_r.items()},
                   "pick_right": {"all": pick(v, base), "starter_pairs": pick(v, base, both)},
                   "bias_ros": {"base": round(float(e0.mean()), 3), "new": round(float(e1.mean()), 3)}}
        if reg.entry(IDEA, nm)["result"] is None:
            a = res[nm]["ros"]
            reg.record(IDEA, nm, {"summary": (
                f"ROS sum {a['pct']:+.3f}% z {a['z']}, {a['wins_or_ties']} of 6, 2026 z {a['seasons'][P.CURRENT][1]}, starters "
                f"{a['starters'][0]:+.3f}% z {a['starters'][1]}; weekly {res[nm]['weekly']['pct']:+.3f}% z {res[nm]['weekly']['z']}; "
                f"pick-right {res[nm]['pick_right']['all']['gain_pts']:+.2f} pts z {res[nm]['pick_right']['all']['z']}; diagnostic, "
                f"rule alone: {raw['path'] or '; '.join(raw['reasons'] + raw['small_win'])}")})
    out = {"shift_in_sample": {kx.split("|", 1)[1]: v for kx, v in picks.items() if kx.startswith("all|")},
           "shift_for_2026": {kx.split("|", 1)[1]: v for kx, v in picks.items() if kx.startswith("2026|")},
           "stack_weights_nested": pk, "round1_weights": [round(float(x), 3) for x in w1], "variants": res, "cells_on_level": cells}
    OUT.write_text(json.dumps(out, indent=1, default=float))
    print("shift in sample", json.dumps(out["shift_in_sample"]))
    print("weights nested", json.dumps(pk))
    for nm, r in res.items():
        a, w_ = r["ros"], r["weekly"]
        print(f"\n{nm} ROS {a['pct']:+.3f}% z {a['z']} w/t {a['wins_or_ties']} rule alone {r['rule_alone']}")
        print("   seasons", a["seasons"], "starters", a["starters"])
        print("   cells", r["ros_cells"])
        print(f"   weekly {w_['pct']:+.3f}% z {w_['z']} starters {w_['starters']} seasons {w_['seasons']}")
        print("   pick", r["pick_right"], "bias", r["bias_ros"])
    for nm, c in cells.items():
        print("CELL", nm, json.dumps(c))


if __name__ == "__main__":
    register() if "--register" in sys.argv else main()
