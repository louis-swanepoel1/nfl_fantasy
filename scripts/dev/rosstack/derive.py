"""The rest-of-season stack: later week = a x next week + b x neutral game + c x his season average
(reports/derive_ros_stack.md; reports/derivation_protocol.md). Offline, numpy.

    python scripts/dev/rosstack/register.py        # pre-registration (before any score)
    python scripts/dev/rosstack/live_source.py     # the live season average for every origin
    python scripts/dev/rosstack/derive.py          # scores; writes reports/derive_ros_stack.json
"""
from __future__ import annotations

import gzip
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import importlib.util  # noqa: E402

import protocol as P  # noqa: E402
import stats as ST  # noqa: E402

REG = P.REGISTRY_DIR / "derive_ros_stack.jsonl"      # as scripts/dev/rosstack/register.py
# scripts/dev/nextw/derive.py: the frame loader and the clustered means (loaded by path: both files are derive.py)
_nw = Path(__file__).resolve().parents[1] / "nextw"
sys.path.insert(0, str(_nw))
_spec = importlib.util.spec_from_file_location("nextw_derive", _nw / "derive.py")
NW = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(NW)
from sources import CACHE, ROOT  # noqa: E402

OUT = ROOT / "reports" / "derive_ros_stack.json"
SEASONS = list(P.ADOPT_SEASONS)
POS = ("RB", "WR", "TE")
STEP = 0.025
AX = np.round(np.arange(-0.20, 1.2001, STEP), 3)
W = np.array([(a, round(1 - a - c, 3), c) for a in AX for c in AX if -0.2001 <= 1 - a - c <= 1.2001])
LEGAL = (W >= -1e-9).all(axis=1)
CTRL = int(np.where((np.abs(W[:, 0] - 0.5) < 1e-9) & (np.abs(W[:, 2]) < 1e-9))[0][0])
KGRID = np.round(np.arange(0.80, 1.3001, 0.01), 2)
MIN_CELL = 300
BOOT = 400
SOUND = ("his season average is what he has actually scored this season on league scoring: real, dated information "
         "about the player that the model's next-week and neutral-game values need not fully carry into later weeks")


def loss(X, n, y, w=W):
    """|n x (X @ w) - y| for every grid point, float32 (rows x grid)."""
    return np.abs((X @ w.T) * n[:, None] - y[:, None]).astype(np.float32)


def plateau_value(E, c, mask):
    """The registered rule on the rows in mask: (triple, best point, plateau size, plateau min/max per weight)."""
    e = E[mask]
    mae = e.mean(axis=0, dtype=np.float64)
    b = int(np.argmin(mae))
    m, se = NW.cmean((e - e[:, [b]]).astype(np.float64), c[mask])
    inside = (m <= se) | (np.arange(len(W)) == b)
    v = np.clip(W[inside].mean(axis=0), 0, None)
    v = v / v.sum()
    return v, W[b], int(inside.sum()), W[inside].min(axis=0), W[inside].max(axis=0), mae


def argmin_value(E, c, mask):
    mae = E[mask].mean(axis=0, dtype=np.float64)
    mae = np.where(LEGAL, mae, np.inf)
    return W[int(np.argmin(mae))]


def nested(E, c, s_arr, X, ctrl, rule=plateau_value, fit=None, cell=None, apply=None):
    """Each row's value under the rule fitted on the seasons before its own (2021 at the control).
    fit: rows the rule may learn from; cell: one fit per value of this array; apply: rows that take it."""
    v = ctrl.copy()
    picks = {}
    fit = np.ones(len(s_arr), bool) if fit is None else fit
    apply = np.ones(len(s_arr), bool) if apply is None else apply
    cells = [None] if cell is None else sorted(set(cell.tolist()))
    for s in SEASONS[1:]:
        before = (s_arr < s) & fit
        pooled = rule(E, c, before)[0] if rule is plateau_value else rule(E, c, before)
        for ce in cells:
            m = before if ce is None else before & (cell == ce)
            if ce is None or m.sum() < MIN_CELL:
                w = pooled
            else:
                w = rule(E, c, m)[0] if rule is plateau_value else rule(E, c, m)
            now = (s_arr == s) & apply & (True if ce is None else cell == ce)
            v[now] = X[now] @ w
            picks[str(s) if ce is None else f"{s}|{ce}"] = [round(float(x), 3) for x in w]
    return v, picks


def cmp_rows(ea, eb, cl, mask=None):
    if mask is not None:
        ea, eb, cl = ea[mask], eb[mask], cl[mask]
    d = ST.paired_diff(ea.tolist(), eb.tolist(), cl.tolist())
    return {"gain": d["mean"], "se": d["se"], "z": d["z"], "n": d["n"], "mae_a": d["loss_a"], "mae_b": d["loss_b"],
            "pct": d["mean"] / d["loss_a"] if d["loss_a"] else None}


def short(d):
    return [None if d["pct"] is None else round(100 * d["pct"], 3), None if d["z"] is None else round(d["z"], 2), d["n"]]


def main():
    F = NW.load()
    R = NW.ros_frame(F)
    reg = P.Registry(REG)
    g, n, y = R["g"], R["n"], R["y"]
    k = len(y)
    rc = NW.codes(R["cl"])
    wc = NW.codes(F["cl"])
    X = np.stack([R["N"], R["neu"], R["savg"]], axis=1)
    ctrl = 0.5 * R["N"] + 0.5 * R["neu"]
    start, pos, s_arr = R["start"], R["pos"], R["s"]
    E = loss(X, n, y)
    out = {"frame": {"player_origins": int(k), "weekly_rows": int(len(F["y"])), "grid_points": int(len(W)),
                     "legal_points": int(LEGAL.sum()), "starters": int(start.sum()),
                     "by_pos": {p: int((pos == p).sum()) for p in POS},
                     "by_season": {int(s): int((s_arr == s).sum()) for s in SEASONS},
                     "team_seasons": int(rc.max() + 1)}}
    # how the season average was filled
    rs = json.loads(gzip.decompress((CACHE / "research_later_weeks_rows.json.gz").read_bytes()))
    npri = {(r["s"], r["w0"], r["key"]): r["n_prior"] for r in rs}
    del rs
    n_prior = np.array([npri[(int(a), int(b), str(c_))] for a, b, c_ in zip(R["s"], R["w0"], R["key"])])
    out["frame"]["season_avg_is_level"] = int((n_prior < 2).sum())
    out["frame"]["n_prior_mean"] = round(float(n_prior.mean()), 2)

    # ---- variants: a per-week value for every player-origin ----------------------------------------
    V, params = {}, {}
    V["stack3_nested"], params["stack3_nested"] = nested(E, rc, s_arr, X, ctrl)
    V["argmin_nested"], params["argmin_nested"] = nested(E, rc, s_arr, X, ctrl, rule=argmin_value)
    # weekly objective: the loss per graded week, clustered by team-game
    Ew = np.abs(X[g] @ W.T - F["y"][:, None]).astype(np.float32)
    vw, pk = ctrl.copy(), {}
    for s in SEASONS[1:]:
        w = plateau_value(Ew, wc, F["s"] < s)[0]
        vw[s_arr == s] = X[s_arr == s] @ w
        pk[str(s)] = [round(float(x), 3) for x in w]
    V["weekly_objective"], params["weekly_objective"] = vw, pk
    wk_all = plateau_value(Ew, wc, np.ones(len(F["y"]), bool))
    params["weekly_objective"]["in_sample"] = [round(float(x), 3) for x in wk_all[0]]
    params["weekly_objective"]["best"] = [float(x) for x in wk_all[1]]
    del Ew
    V["by_position"], params["by_position"] = nested(E, rc, s_arr, X, ctrl, cell=pos)
    V["by_starter"], params["by_starter"] = nested(E, rc, s_arr, X, ctrl, cell=start.astype(int))
    # why-test 1: a pure shrink (the position's mean level at the origin in place of his season average)
    grp = NW.codes(np.char.add(np.char.add(s_arr.astype(str), "|"), np.char.add(np.char.add(R["w0"].astype(str), "|"), pos)))
    pm = (np.bincount(grp, weights=R["L"]) / np.bincount(grp))[grp]
    Xs = np.stack([R["N"], R["neu"], pm], axis=1)
    Es = loss(Xs, n, y)
    V["shrink_pos_mean"], params["shrink_pos_mean"] = nested(Es, rc, s_arr, Xs, ctrl)
    params["shrink_pos_mean"]["in_sample"] = [round(float(x), 3) for x in plateau_value(Es, rc, np.ones(k, bool))[0]]
    del Es
    # why-test 2: a level correction
    Ek = np.abs(KGRID[None, :] * (ctrl * n)[:, None] - y[:, None])
    vk, pk = ctrl.copy(), {}

    def kcentre(mask):
        e = Ek[mask]
        mae = e.mean(axis=0)
        b = int(np.argmin(mae))
        m, se = NW.cmean(e - e[:, [b]], rc[mask])
        return float(np.median(KGRID[(m <= se) | (np.arange(len(KGRID)) == b)])), float(KGRID[b])
    for s in SEASONS[1:]:
        kk = kcentre(s_arr < s)[0]
        vk[s_arr == s] = kk * ctrl[s_arr == s]
        pk[str(s)] = kk
    pk["in_sample"] = kcentre(np.ones(k, bool))
    pk["starters_in_sample"], pk["rest_in_sample"] = kcentre(start), kcentre(~start)
    V["scaled_control"], params["scaled_control"] = vk, pk
    # the live source
    ppg = json.loads(gzip.decompress((CACHE / "research_ros_stack_ppg.json.gz").read_bytes()))
    sl = np.array([(lambda v, L: v[0] if v and v[0] is not None and (v[1] or 0) >= 2 else L)(
        ppg.get(f"{int(a)}|{int(b)}|{c_}"), L) for a, b, c_, L in zip(R["s"], R["w0"], R["key"], R["L"])], float)
    Xl = np.stack([R["N"], R["neu"], sl], axis=1)
    El = loss(Xl, n, y)
    V["live_source"], params["live_source"] = nested(El, rc, s_arr, Xl, ctrl)
    live_all = plateau_value(El, rc, np.ones(k, bool))
    params["live_source"]["in_sample"] = [round(float(x), 3) for x in live_all[0]]
    has = n_prior >= 2
    params["live_source"]["vs_frame"] = {
        "corr": round(float(np.corrcoef(sl[has], R["savg"][has])[0, 1]), 4),
        "mean_abs_diff": round(float(np.abs(sl - R["savg"])[has].mean()), 3),
        "mean_abs_diff_by_pos": {p: round(float(np.abs(sl - R["savg"])[has & (pos == p)].mean()), 3) for p in POS},
        "live_is_level": int((sl == R["L"]).sum())}
    # in sample
    full = plateau_value(E, rc, np.ones(k, bool))
    w_all = full[0]
    V["in_sample_2021_26"] = X @ w_all
    params["in_sample_2021_26"] = {"value": [round(float(x), 3) for x in w_all], "best": [float(x) for x in full[1]],
                                   "plateau_points": full[2], "plateau_min": [float(x) for x in full[3]],
                                   "plateau_max": [float(x) for x in full[4]]}
    # the cell rules
    V["nonstarters_only"], params["nonstarters_only"] = nested(E, rc, s_arr, X, ctrl, fit=~start, apply=~start)
    rbte = pos != "WR"
    V["rb_te_only"], params["rb_te_only"] = nested(E, rc, s_arr, X, ctrl, fit=rbte, apply=rbte)
    w_ns = plateau_value(E, rc, ~start)[0]
    params["nonstarters_only"]["in_sample"] = [round(float(x), 3) for x in w_ns]

    # ---- pick-right pairs (fixed by the control's values) -------------------------------------------
    pa, pb, pw = [], [], []
    og = defaultdict(list)
    for i in range(k):
        og[(int(s_arr[i]), int(R["w0"][i]), str(pos[i]))].append(i)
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
    h0 = hits(ctrl)

    def pick(v, m=None):
        m = np.ones(len(pa), bool) if m is None else m
        d = (hits(v) - h0)[m]
        per = np.bincount(pw[m], weights=d, minlength=pw.max() + 1)
        nw = int((np.bincount(pw[m], minlength=pw.max() + 1) > 0).sum())
        tot = int(m.sum())
        se = float(np.sqrt((per ** 2).sum() * nw / max(nw - 1, 1)) / tot)
        return {"pairs": tot, "rate_ctrl": round(float(h0[m].mean()), 4), "rate": round(float(hits(v)[m].mean()), 4),
                "gain_pts": round(100 * float(d.sum() / tot), 3), "z": None if se == 0 else round(float(d.sum() / tot / se), 2)}

    # ---- score every variant -------------------------------------------------------------------------
    cells_r = {"RB": pos == "RB", "WR": pos == "WR", "TE": pos == "TE", "starters": start, "rest": ~start,
               **{f"{p} starters": (pos == p) & start for p in POS}, **{f"{p} rest": (pos == p) & ~start for p in POS}}
    e0 = ctrl * n - y
    e0w = ctrl[g] - F["y"]
    res = {}
    for nm, v in V.items():
        idea = "ros_stack_cells" if nm in ("nonstarters_only", "rb_te_only") else "ros_stack"
        e1, e1w = v * n - y, v[g] - F["y"]
        per = {s: cmp_rows(e0, e1, R["cl"], s_arr == s) for s in SEASONS}
        target = ~start if nm == "nonstarters_only" else start
        sub = cmp_rows(e0, e1, R["cl"], target)
        ver = P.verdict(per, sub, SOUND, registry_entry=reg.entry(idea, nm))
        raw = P.verdict(per, sub, SOUND)                      # the rule without the registry gate (diagnostics)
        perw = {s: cmp_rows(e0w, e1w, F["cl"], F["s"] == s) for s in SEASONS}
        subw = cmp_rows(e0w, e1w, F["cl"], F["start"])
        verw = P.verdict(perw, subw, SOUND)
        r = {"idea": idea, "ros": NW.summ(ver), "ros_rule_alone": {"adopt": raw["adopt"], "path": raw["path"], "reasons": raw["reasons"]},
             "weekly": NW.summ(verw),
             "ros_cells": {cn: short(cmp_rows(e0, e1, R["cl"], m)) for cn, m in cells_r.items()},
             "weekly_cells": {cn: short(cmp_rows(e0w, e1w, F["cl"], m[g])) for cn, m in cells_r.items()},
             "pick_right": {"all": pick(v), "starter_pairs": pick(v, both),
                            **{p: pick(v, pos[pa] == p) for p in POS}},
             "bias_ros": {"control": round(float(e0.mean()), 3), "new": round(float(e1.mean()), 3)}}
        res[nm] = r
        if reg.entry(idea, nm)["result"] is None:
            a, w_ = r["ros"], r["weekly"]
            reg.record(idea, nm, {"summary": (
                f"ROS sum {a['pct']:+.3f}% z {a['z']}, {a['wins_or_ties']} of 6, 2026 z {a['seasons'][P.CURRENT][1]}, "
                f"targeted z {a['starters'][1]}; starters {r['ros_cells']['starters'][0]:+.3f}% z {r['ros_cells']['starters'][1]}; "
                f"weekly {w_['pct']:+.3f}% z {w_['z']}; pick-right {r['pick_right']['all']['gain_pts']:+.2f} pts z "
                f"{r['pick_right']['all']['z']}; adopt {a['adopt']} ({a['path'] or a['registry'] or '; '.join(a['reasons'])})")})
    out["variants"], out["params"] = res, params
    # the cell rule against the primary, paired
    e_p, e_c = V["stack3_nested"] * n - y, V["nonstarters_only"] * n - y
    out["cell_rule_vs_primary"] = short(cmp_rows(e_p, e_c, R["cl"]))

    # ---- cells in sample: the season average's weight, and the interaction test ----------------------
    ts = rc
    kk = ts.max() + 1
    masks = {"all": np.ones(k, bool), **{p: pos == p for p in POS}, "starters": start, "rest": ~start,
             **{f"{p} starters": (pos == p) & start for p in POS}}
    sums = {}
    for nm, m in masks.items():
        S = np.zeros((kk, len(W)))
        np.add.at(S, ts[m], E[m].astype(np.float64))
        sums[nm] = S[:, LEGAL]
    WL = W[LEGAL]
    rng = np.random.default_rng(20261223)
    draws = {nm: [] for nm in masks}
    for _ in range(BOOT):
        wt = np.bincount(rng.integers(0, kk, kk), minlength=kk).astype(float)
        for nm in masks:
            draws[nm].append(WL[int(np.argmin(wt @ sums[nm]))])
    cells = []
    for nm, m in masks.items():
        pv = plateau_value(E, rc, m)
        d = np.array(draws[nm])
        dd = d - np.array(draws["all"])
        best = WL[int(np.argmin(sums[nm].sum(axis=0)))]
        best_all = WL[int(np.argmin(sums["all"].sum(axis=0)))]
        mae = pv[5]
        mm, se = NW.cmean((E[m][:, [CTRL]] - E[m]).astype(np.float64)[:, [int(np.argmin(mae))]], rc[m])
        se_c = float(dd[:, 2].std(ddof=1))
        cells.append({"cell": nm, "n": int(m.sum()), "best_legal": [float(x) for x in best],
                      "value": [round(float(x), 3) for x in pv[0]], "plateau_points": pv[2],
                      "plateau_c": [float(pv[3][2]), float(pv[4][2])], "plateau_a": [float(pv[3][0]), float(pv[4][0])],
                      "c_ci68": [float(np.quantile(d[:, 2], .16)), float(np.quantile(d[:, 2], .84))],
                      "c_ci95": [float(np.quantile(d[:, 2], .025)), float(np.quantile(d[:, 2], .975))],
                      "gain_best_pct": round(100 * float(mm[0] / mae[CTRL]), 3), "z_best": round(float(mm[0] / se[0]), 2) if se[0] else None,
                      "c_diff_vs_pooled": round(float(best[2] - best_all[2]), 3), "c_diff_se": round(se_c, 3),
                      "interaction_z": None if se_c == 0 or nm == "all" else round(float((best[2] - best_all[2]) / se_c), 2),
                      "mae_ctrl": round(float(mae[CTRL]), 3)})
    out["cells"] = cells
    # the curve along the season average's weight (a : b kept at the in-sample best's ratio is not needed: best b per c)
    curve = []
    mae_all = E.mean(axis=0, dtype=np.float64)
    for cval in np.round(np.arange(-0.1, 0.6001, 0.05), 3):
        idx = np.where(np.abs(W[:, 2] - cval) < 1e-9)[0]
        j = idx[int(np.argmin(mae_all[idx]))]
        m_, se_ = NW.cmean((E[:, [CTRL]] - E[:, [j]]).astype(np.float64), rc)
        row = {"c": float(cval), "a": float(W[j, 0]), "b": float(W[j, 1]), "pct": round(100 * float(m_[0] / mae_all[CTRL]), 3),
               "z": round(float(m_[0] / se_[0]), 2) if se_[0] else None}
        for cn in ("starters", "rest"):
            mk = masks[cn]
            m2, se2 = NW.cmean((E[mk][:, [CTRL]] - E[mk][:, [j]]).astype(np.float64), rc[mk])
            row[cn] = [round(100 * float(m2[0] / E[mk][:, CTRL].mean()), 3), round(float(m2[0] / se2[0]), 2) if se2[0] else None]
        curve.append(row)
    out["curve_c"] = curve

    # ---- why starters don't gain: levels per graded week ----------------------------------------------
    why = {}
    for cn, m in (("starters", start), ("rest", ~start), *[(f"{p} starters", (pos == p) & start) for p in POS],
                  *[(f"{p} rest", (pos == p) & ~start) for p in POS]):
        wts = n[m]
        avg = lambda a: round(float((a[m] * wts).sum() / wts.sum()), 3)   # noqa: E731
        mae1 = lambda a: round(float(np.abs(a[m] * n[m] - y[m]).mean()), 3)   # noqa: E731
        why[cn] = {"n": int(m.sum()), "actual": avg(R["ybar"]), "control": avg(ctrl), "next": avg(R["N"]), "neutral": avg(R["neu"]),
                   "season_avg": avg(R["savg"]), "stack": avg(V["in_sample_2021_26"]),
                   "ros_mae": {"control": mae1(ctrl), "season_avg_alone": mae1(R["savg"]), "stack": mae1(V["in_sample_2021_26"])},
                   "corr_resid_gap": round(float(np.corrcoef((R["ybar"] - ctrl)[m], (R["savg"] - ctrl)[m])[0, 1]), 3),
                   "slope_resid_on_gap": round(float(np.polyfit((R["savg"] - ctrl)[m], (R["ybar"] - ctrl)[m], 1)[0]), 3),
                   "slope_resid_on_gap_within": None}
        # the same slope with the level removed: is the gap information about him, or only where he sits?
        gap, resid = (R["savg"] - ctrl)[m], (R["ybar"] - ctrl)[m]
        A = np.stack([gap, ctrl[m], np.ones(int(m.sum()))], axis=1)
        why[cn]["slope_resid_on_gap_within"] = round(float(np.linalg.lstsq(A, resid, rcond=None)[0][0]), 3)
    out["why"] = why

    # ---- what moves on a board (the in-sample value against the control) --------------------------------
    newv, oldv = X @ w_all, ctrl
    mv = {"weights": [round(float(x), 3) for x in w_all]}
    for p in POS:
        m = (pos == p) & start
        d = np.abs(newv - oldv)[m]
        t3 = t12 = no = 0
        for w0 in sorted(set(R["w0"][(s_arr == P.CURRENT)].tolist())):
            ii = np.where((s_arr == P.CURRENT) & (R["w0"] == w0) & (pos == p))[0]
            o = ii[np.argsort(-oldv[ii], kind="stable")]
            q = ii[np.argsort(-newv[ii], kind="stable")]
            no += 1
            t3 += int(list(o[:3]) != list(q[:3]))
            t12 += int(list(o[:12]) != list(q[:12]))
        mv[p] = {"mean_abs": round(float(d.mean()), 3), "p95": round(float(np.quantile(d, .95)), 3), "max": round(float(d.max()), 3),
                 "mean_signed": round(float((newv - oldv)[m].mean()), 3),
                 "rest_mean_abs": round(float(np.abs(newv - oldv)[(pos == p) & ~start].mean()), 3),
                 "rest_mean_signed": round(float((newv - oldv)[(pos == p) & ~start].mean()), 3),
                 "origins_2026": no, "top3_changed": t3, "top12_changed": t12}
    out["moves"] = mv
    OUT.write_text(json.dumps(out, indent=1, default=float))

    print(json.dumps(out["frame"]))
    for nm, r in res.items():
        a, w_ = r["ros"], r["weekly"]
        print(f"\n{nm} [{r['idea']}] ROS {a['pct']:+.3f}% z {a['z']} w/t {a['wins_or_ties']} adopt {a['adopt']} path {a['path']} "
              f"exp {a['expected_realised_pct']} reg {a['registry']} reasons {a['reasons']} | rule alone {r['ros_rule_alone']}")
        print("   ROS seasons", a["seasons"], "targeted", a["starters"])
        print("   ROS cells", r["ros_cells"])
        print(f"   weekly {w_['pct']:+.3f}% z {w_['z']} seasons {w_['seasons']} starters {w_['starters']}")
        print("   weekly cells", r["weekly_cells"])
        print("   pick", r["pick_right"], "bias", r["bias_ros"])
        print("   params", json.dumps(params.get(nm)))
    print("\ncell rule vs primary", out["cell_rule_vs_primary"])
    for c_ in cells:
        print("CELL", json.dumps(c_))
    for c_ in curve:
        print("CURVE", json.dumps(c_))
    for cn, v in why.items():
        print("WHY", cn, json.dumps(v))
    print("MOVES", json.dumps(mv))


if __name__ == "__main__":
    main()
