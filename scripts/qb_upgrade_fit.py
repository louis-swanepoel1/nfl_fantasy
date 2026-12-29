"""Fit and test the QB-upgrade layer against OUR board projection (offline; numpy).

    python scripts/qb_upgrade_fit.py      # writes data/qb_upgrade_params.json, reports/qb_upgrade.json

The baseline is the board's value: matrix.Models.predict with the live designs in
reports/design_selection.json (calibrate.py's walk-forward harness, which matches it
exactly), times the game-script layer where that applies (TE), walked forward every week
of 2020-2026. qb_good_delta in the rows is the expected starter's QB index minus the
index of the QBs behind the player's recent numbers (scripts/qb_quality.py, point-in-time).

Layer (qb_quality.qb_upgrade_adj): mult = 1 + b_up x delta when delta >= threshold, or
1 + b_down x delta when delta <= -threshold, per position, capped. b is the least-squares
multiplier on the projection (actual = projection x (1 + b x delta)), with a cluster-robust
SE (team-game), shrunk toward 0 by its evidence: b_shrunk = b x b^2 / (b^2 + se^2), the
empirical-Bayes posterior mean under a normal prior of variance b^2 (few rows, big SE,
small effect; an estimate at 1 SE keeps half, at 3 SE 90%).

Rolling origin: for each season Y (2021-2026) the threshold and the b's are fitted on the
seasons before Y (2020 counts) and applied to Y; the live params use every graded week.
"""
from __future__ import annotations

import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import calibrate as C  # noqa: E402
import matrix as M  # noqa: E402
import protocol as P  # noqa: E402
import script_adj  # noqa: E402
from sources import ROOT  # noqa: E402

PARAMS = ROOT / "data" / "qb_upgrade_params.json"
OUT = ROOT / "reports" / "qb_upgrade.json"
POS = ("RB", "WR", "TE")
SEASONS = tuple(range(2020, C.CURRENT + 1))
EVAL = tuple(range(2021, C.CURRENT + 1))
THRESHOLDS = (0.03, 0.05, 0.08)
REPORT_T = 0.03                 # "upgrade rows" for reporting: delta >= 0.03
CAP = (0.85, 1.30)
BINS = ((-1, -0.08), (-0.08, -0.05), (-0.05, -0.03), (-0.03, 0.03), (0.03, 0.05), (0.05, 0.08), (0.08, 1))


def baseline(D) -> np.ndarray:
    choice, helped = M.load_selection()
    v = C.walk_seasons(D, {"live": C.chosen_fn(choice, helped)}, SEASONS)["live"]
    out = v.copy()
    for i in np.where(~np.isnan(v))[0]:
        r = D.rows[i]
        m, _ = script_adj.adjust(r["pos"], v[i], r.get("li"), r.get("spread"), r.get("total"), r.get("opp_allowed"))
        out[i] = v[i] * m
    return out


def slope(pred, act, d, cl, k=1.0):
    """Least-squares b in act = k x pred x (1 + b d), with a CR1 SE by cluster. k is the
    position's actual / projected on unchanged rows (|delta| < threshold) in the same training
    seasons, so b is the QB effect relative to rows without a QB change, not the board's
    general level (MAE-optimal projections sit below the mean everywhere)."""
    x = k * pred * d
    sxx = float((x * x).sum())
    if sxx <= 0 or len(x) < 10:
        return None
    e0 = act - k * pred
    b = float((x * e0).sum()) / sxx
    e = e0 - b * x
    sc = defaultdict(float)
    for g, v in zip(cl, x * e):
        sc[g] += v
    G = len(sc)
    se = math.sqrt(G / max(G - 1, 1) * sum(v * v for v in sc.values())) / sxx
    return {"b_raw": round(b, 4), "se": round(se, 4), "z": round(b / se, 2) if se else None,
            "b": round(b * b * b / (b * b + se * se), 4) if se else round(b, 4), "n": int(len(x))}


def fit(D, pred, delta, mask, threshold) -> dict:
    out = {}
    for pos in POS:
        m = mask & (D.pos == pos) & ~np.isnan(pred)
        u = m & (np.abs(delta) < threshold)
        k = float(D.actual[u].sum() / pred[u].sum()) if u.any() else 1.0
        res = {"level": round(k, 4)}
        for side, sel in (("up", delta >= threshold), ("down", delta <= -threshold)):
            s = m & sel
            res[side] = slope(pred[s], D.actual[s], delta[s], D.cluster[s], k) if s.sum() >= 10 else None
        out[pos] = res
    return {"threshold": threshold, "cap": list(CAP), "positions": out}


def mult_of(params, pos, d, sides=("up", "down"), honor_apply=False) -> np.ndarray:
    """Vectorised twin of qb_quality.qb_upgrade_adj's multiplier."""
    p = params["positions"].get(pos) or {}
    t = params["threshold"]
    m = np.ones_like(d)
    for side, sel in (("up", d >= t), ("down", d <= -t)):
        q = p.get(side)
        if q and side in sides and (not honor_apply or q.get("apply")):
            m = np.where(sel, 1 + q["b"] * d, m)
    return np.clip(m, *params["cap"])


def apply(D, pred, delta, params, idx, sides=("up", "down")) -> np.ndarray:
    out = pred.copy()
    for pos in POS:
        s = idx & (D.pos == pos)
        out[s] = pred[s] * mult_of(params, pos, delta[s], sides)
    return out


def bias(D, pred, mask) -> dict:
    m = mask & ~np.isnan(pred)
    from stats import cluster_mean
    c = cluster_mean((D.actual[m] - pred[m]).tolist(), D.cluster[m].tolist())
    return {"n": int(m.sum()), "bias": round(c["mean"], 3), "se": None if c["se"] is None else round(c["se"], 3),
            "ratio": round(float(D.actual[m].sum() / pred[m].sum()), 3) if m.any() else None}


def excess(D, pred, base, aff, unch) -> dict:
    """Bias on affected rows beyond the board's normal level: mean(actual - k x projection),
    k = actual / projection (base) on unchanged rows of the same position and season.
    Clustered SE; ratio = (actual / projection on affected rows) / k."""
    from stats import cluster_mean
    vals, cl, num, den = [], [], 0.0, 0.0
    for pos in POS:
        for Y in EVAL:
            a = aff & (D.pos == pos) & (D.season == Y) & ~np.isnan(pred)
            u = unch & (D.pos == pos) & (D.season == Y) & ~np.isnan(base)
            if not a.any() or not u.any():
                continue
            k = D.actual[u].sum() / base[u].sum()
            vals += list(D.actual[a] - k * pred[a]); cl += list(D.cluster[a])
            num += D.actual[a].sum(); den += k * pred[a].sum()
    if not vals:
        return {"n": 0}
    c = cluster_mean(vals, cl)
    return {"n": len(vals), "excess": round(c["mean"], 3), "se": None if c["se"] is None else round(c["se"], 3),
            "rel_ratio": round(num / den, 3)}


def best_fit(D, pred, delta, train):
    """Threshold with the lowest squared error on the training rows (the layer targets bias)."""
    best = None
    for t in THRESHOLDS:
        p = fit(D, pred, delta, train, t)
        a = apply(D, pred, delta, p, train)
        sse = float(((a[train] - D.actual[train]) ** 2).mean())
        if best is None or sse < best[0]:
            best = (sse, p)
    return best[1]


def main():
    D = C.Data(C.load_rows(), C.opponents())
    delta = np.nan_to_num(np.array(D.col("qb_good_delta"), float))
    pred = baseline(D)
    graded = D.graded & np.isin(D.pos, POS) & ~np.isnan(pred) & (D.week <= C.PROTO_LAST)
    rep = {"baseline": "our board projection: live designs (design_selection.json) walk-forward x game-script "
                       "layer; graded against actual league-scored points (Sleeper is not the target)"}
    # 1. actual / our projection by QB change size, and relative to unchanged rows
    tab = {}
    for pos in POS:
        unch = graded & (D.pos == pos) & (np.abs(delta) < REPORT_T) & (D.season >= 2021)
        k = D.actual[unch].sum() / pred[unch].sum()
        for lo, hi in BINS:
            s = graded & (D.pos == pos) & (delta >= lo) & (delta < hi) & (D.season >= 2021)
            b = bias(D, pred, s)
            b["vs_unchanged"] = round(b["ratio"] / k, 3)
            # Sleeper on the same rows, as a benchmark only
            sl = s & ~np.isnan(D.sleeper)
            b["sleeper_ratio"] = round(float(D.actual[sl].sum() / D.sleeper[sl].sum()), 3)
            tab[f"{pos} [{lo},{hi})"] = b
    rep["ratio_by_delta"] = tab
    # 2. rolling origin: params for Y fitted on seasons before Y
    adj = {k: pred.copy() for k in ("both", "up", "down")}
    chosen = {}
    for Y in EVAL:
        p = best_fit(D, pred, delta, graded & (D.season < Y))
        chosen[Y] = p
        te = graded & (D.season == Y)
        for k, sides in (("both", ("up", "down")), ("up", ("up",)), ("down", ("down",))):
            adj[k][te] = apply(D, pred, delta, p, te, sides)[te]
    rep["rolling_params"] = {str(Y): p for Y, p in chosen.items()}
    ev = {}
    for pos in POS + ("all",):
        pm = graded & (np.isin(D.pos, POS) if pos == "all" else D.pos == pos) & np.isin(D.season, EVAL)
        unch = pm & (np.abs(delta) < REPORT_T)
        e = {}
        for side, aff in (("up", pm & (delta >= REPORT_T)), ("down", pm & (delta <= -REPORT_T))):
            a = adj[side]
            e[side] = {
                "all rows MAE": P.adopt(C.by_season(D, pred, a, pm, EVAL)),
                "affected rows MAE": P.adopt(C.by_season(D, pred, a, aff, EVAL)),
                "bias": {"before": bias(D, pred, aff), "after": bias(D, a, aff)},
                "excess bias": {"before": excess(D, pred, pred, aff, unch), "after": excess(D, a, pred, aff, unch),
                                "by_season": {str(Y): {"before": excess(D, pred, pred, aff & (D.season == Y), unch),
                                                       "after": excess(D, a, pred, aff & (D.season == Y), unch)}
                                              for Y in EVAL}},
                "all rows bias": {"before": bias(D, pred, pm), "after": bias(D, a, pm)}}
        ev[pos] = e
    rep["evaluation"] = ev
    # 3. live params: every graded week 2020-2026; apply per position and side where the rolling
    # test cut the excess bias on the affected rows without making all-rows MAE worse (z > -1)
    live = best_fit(D, pred, delta, graded)
    for pos in POS:
        for side in ("up", "down"):
            q = live["positions"][pos].get(side)
            if not q:
                continue
            e = ev[pos][side]
            eb = e["excess bias"]
            z = e["all rows MAE"]["pooled"]["z"]
            ok = (abs(eb["after"]["excess"]) < abs(eb["before"]["excess"]) and (z is None or z > -1.0)
                  and q["b"] * (1 if side == "up" else 1) > 0)
            q["apply"] = bool(ok)
            q["why"] = (f"excess bias {eb['before']['excess']:+.2f} -> {eb['after']['excess']:+.2f} pts "
                        f"(n {eb['before']['n']}), all-rows MAE {100 * (e['all rows MAE']['pooled']['pct'] or 0):+.3f}% (z {z})")
    live["fitted_on"] = "2020-2026 graded weeks (2026 through Week 11); baseline = our board projection; target = actual points"
    live["shrinkage"] = ("b = b_raw x b_raw^2 / (b_raw^2 + se^2): empirical-Bayes posterior mean under a normal prior "
                         "of variance b_raw^2; an estimate at 1 SE keeps half, at 2 SE 80%, at 3 SE 90%")
    live["form"] = "mult = 1 + b x delta when |delta| >= threshold (b_up for upgrades, b_down for downgrades), capped"
    PARAMS.write_text(json.dumps(live, indent=1))
    import assets
    assets.note_written(PARAMS)
    rep["live_params"] = live
    OUT.write_text(json.dumps(rep, indent=1))
    for k, v in tab.items():
        print(k, v)
    for Y, p in chosen.items():
        print(Y, p["threshold"], {pos: {s: (q["b"], q["b_raw"], q["se"], q["n"]) if isinstance(q, dict) else q
                                        for s, q in x.items()} for pos, x in p["positions"].items()})
    for pos, e in ev.items():
        for side, x in e.items():
            a, f = x["all rows MAE"], x["affected rows MAE"]
            print(pos, side, "allMAE", a["pooled"]["pct"], a["pooled"]["z"], "| affMAE", f["pooled"]["pct"], f["pooled"]["z"],
                  "| excess", x["excess bias"]["before"], "->", x["excess bias"]["after"],
                  "| bias", x["bias"]["before"]["bias"], "->", x["bias"]["after"]["bias"])
            print("     by season", {Y: (v["before"].get("excess"), v["after"].get("excess"))
                                     for Y, v in x["excess bias"]["by_season"].items()})
    print(json.dumps(live, indent=0)[:2500])


if __name__ == "__main__":
    main()
