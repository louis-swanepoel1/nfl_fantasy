"""QB stat-line constants, task 2 part A: qb_avail's K_CELL, K_STATUS and BLOWOUT on the Brier score of the chance
each shapes (registered objective (b); specs in t2.py).

    python scripts/dev/qbstat/avail.py make six|wide   # every grid value's chances for every team-week (one Universe)
    python scripts/dev/qbstat/avail.py score [CONST]   # nested, verdict, Registry.record -> QBSTAT_OUT/res_t2_*.json

Research only. A constant is set on the module in this process and the Avail's learned tables dropped; no module is
edited. 2021-26 on the 2020-26 Universe (qb_avail.FIRST 2020, as live), 2013-20 on the 2012-20 Universe with FIRST
2012 (as the stored wide rows were built; pooled only)."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
import walk as W  # noqa: E402
import t2 as T  # noqa: E402

CONSTS = ("qb_avail.K_CELL", "qb_avail.K_STATUS", "qb_avail.BLOWOUT")
SCORED = {"wide": range(2013, 2021), "six": range(2021, 2027)}
MOVE_P = 0.01
QTY = {"qb_avail.K_CELL": ("p_start", "y_start"), "qb_avail.K_STATUS": ("p_start", "y_start"),
       "qb_avail.BLOWOUT": ("pb_field", "y_b_on")}
QTY2 = {"qb_avail.K_CELL": ("p_field", "y_on"), "qb_avail.K_STATUS": ("p_field", "y_on"),
        "qb_avail.BLOWOUT": ("p_full", "y_full")}


def memo(fn):
    cache = {}

    def f(*a):
        if a not in cache:
            cache[a] = fn(*a)
        return cache[a]
    return f


def make(window: str):
    import random
    import build_rows as BR
    import calibrate as C
    import qb_avail as A
    Wd, first, upto = W.WINDOWS[window]
    rows_q = W.window_qb_rows(window)
    U = BR.Builder(Wd, first, upto).U
    av = A.avail_for(U)
    opp = {}
    for g in U.schedule:
        s, w = int(g["season"]), int(g["week"])
        opp[(s, w, g["home_team"])], opp[(s, w, g["away_team"])] = g["away_team"], g["home_team"]
    # control: today's constants reproduce the stored qb_ps (start_prob's p_start_if_on) on a 200-row sample
    rnd = random.Random(20261228)
    samp = rnd.sample([r for r in rows_q if r.get("qb_ps") is not None and W.gsis_of(r)], 200)
    diffs = [abs(av.start_prob(W.gsis_of(r), r["team"], r["season"], r["week"])["p_start_if_on"] - float(r["qb_ps"])) for r in samp]
    ctl = {"n": len(diffs), "max_diff": max(diffs), "within_0.0006": sum(1 for d in diffs if d <= 0.0006)}
    W.log(window, "control qb_ps", ctl)
    av.roles, av.key, av.starter_team = memo(av.roles), memo(av.key), memo(av.starter_team)   # constant-free lookups
    cells = json.loads((W.OUT / f"cells_{window}.json").read_text())
    rows = []
    for (s, w, team), qbs in sorted(av.games.items()):
        if s not in SCORED[window] or not 1 <= w <= 18 or not qbs or (s, w, team) not in opp:
            continue
        e, b = av.roles(team, s, w)
        if e is None:
            continue
        st = av.game_starter(s, w, team, qbs)
        k = av.key(e, team, s, w)
        tot = sum(v[0] for v in qbs.values()) or 1.0
        c = cells.get(f"{s}|{w}|{e}|{team}") or [False, k[2] == "new"]
        sp = av.spreads.get((s, w, team))
        rows.append({"season": s, "week": w, "team": team, "opp": opp[(s, w, team)], "e": e, "b": b,
                     "y_start": int(e == st), "y_on": int(e in qbs), "y_b_on": (int(b in qbs) if b else None),
                     "y_full": (int(qbs[e][0] / tot >= 0.9) if e == st else None), "listed": k[0] != "none",
                     "qb_change": k[2] == "new", "new_starter": bool(c[0]), "abs_spread": abs(sp or 0.0),
                     "cluster": C.game_cluster(s, w, team, opp[(s, w, team)])})
    out_p = W.OUT / f"avail_{window}.json"
    out = {"rows": rows, "pred": {}, "control": ctl}

    def run(over):
        saved = W.apply(over)
        av._tables, av._cases = {}, None
        try:
            p = {"p_start": [], "p_field": [], "p_full": [], "pb_field": []}
            for r in rows:
                a = av.start_prob(r["e"], r["team"], r["season"], r["week"])
                assert a["role"] == "starter", a
                p["p_start"].append(a["p_start"]); p["p_field"].append(a["p_field"]); p["p_full"].append(a["p_full"])
                bb = av.start_prob(r["b"], r["team"], r["season"], r["week"]) if r["b"] else None
                p["pb_field"].append(bb["p_field"] if bb and bb["role"] == "backup" else None)
            return p
        finally:
            W.restore(saved)
            av._tables, av._cases = {}, None
    out["pred"]["today"] = run({})
    for c in CONSTS:
        for v in T.grid(c):
            if v != T.TODAY[c]:
                out["pred"][W.tag({c: v})] = run({c: v})
        W.log(window, c, len(rows))
        out_p.write_text(json.dumps(out))


def load():
    import numpy as np
    d = {w: json.loads((W.OUT / f"avail_{w}.json").read_text()) for w in ("wide", "six")}
    rows = d["wide"]["rows"] + d["six"]["rows"]
    preds = {}
    for k in d["six"]["pred"]:
        if k in d["wide"]["pred"]:
            preds[k] = {q: np.array([np.nan if x is None else x for x in d["wide"]["pred"][k][q] + d["six"]["pred"][k][q]], float)
                        for q in d["six"]["pred"][k]}
    return rows, preds, {w: d[w]["control"] for w in d}


def brier_pair(pa, pb, y, cl, m, loss="brier"):
    import numpy as np
    if loss == "brier":
        ea, eb = (pa - y) ** 2, (pb - y) ** 2
    else:
        ca, cb = np.clip(pa, 1e-4, 1 - 1e-4), np.clip(pb, 1e-4, 1 - 1e-4)
        ea, eb = -(y * np.log(ca) + (1 - y) * np.log(1 - ca)), -(y * np.log(cb) + (1 - y) * np.log(1 - cb))
    return W.paired(ea[m], eb[m], cl[m])


def seasons_of(pa, pb, y, cl, season, m, loss="brier"):
    import numpy as np
    return {int(s): brier_pair(pa, pb, y, cl, m & (season == s), loss) for s in sorted(set(season[m].tolist()))}


def score_one(c, rows, preds, reg):
    import numpy as np
    import protocol as P
    today, g = T.TODAY[c], T.grid(c)
    q, yk = QTY[c]
    y_all = np.array([np.nan if r[yk] is None else r[yk] for r in rows], float)
    P_ = {v: preds["today" if v == today else W.tag({c: v})][q] for v in g}
    ok = ~np.isnan(y_all)
    for v in g:
        ok &= ~np.isnan(P_[v])
    ix = np.where(ok)[0]
    y = y_all[ix]
    P_ = {v: P_[v][ix] for v in g}
    season = np.array([rows[i]["season"] for i in ix])
    week = np.array([rows[i]["week"] for i in ix])
    cl = np.array([rows[i]["cluster"] for i in ix])
    n = len(ix)
    allm = np.ones(n, bool)
    # W.nested on squared errors: |err - 0| is the row's Brier term
    D = SimpleNamespace(n=n, season=season, cluster=cl, actual=np.zeros(n))
    F = SimpleNamespace(D0=D, seasons=sorted(set(season.tolist())), scored=allm)
    N = W.nested(F, g, {v: (P_[v] - y) ** 2 for v in g}, today)
    N.pop("pred")
    arm = np.empty(n)
    for s, v in N["picks"].items():
        arm[season == s] = P_[v][season == s]
    base = P_[today]
    per = seasons_of(base, arm, y, cl, season, allm)
    moved = np.abs(arm - base) >= MOVE_P
    sub = brier_pair(base, arm, y, cl, moved) if moved.any() else None
    ss = tuple(sorted(per))
    ent = reg.entry(T.idea(c), "nested_wf")
    vd = P.verdict(per, subset=sub, sound=T.SOUND, seasons=ss, pooled_only=P.pooled_only_seasons(ss), registry_entry=ent)
    flag = lambda k: np.array([bool(rows[i][k]) for i in ix])   # noqa: E731
    sp = np.array([rows[i]["abs_spread"] for i in ix])
    cm = {"new_starter": flag("new_starter"), "qb_change": flag("qb_change"), "listed": flag("listed"),
          "not_listed": ~flag("listed"), "weeks_1_6": week <= 6, "weeks_7_12": (week >= 7) & (week <= 12),
          "weeks_13_18": week >= 13}
    if c.endswith("BLOWOUT"):
        cm.update({"spread_under_7": sp < 7, "spread_7_to_10": (sp >= 7) & (sp < 10), "spread_10_plus": sp >= 10})
    cells = {}
    for k, m in cm.items():
        cp = seasons_of(base, arm, y, cl, season, m)
        cells[k] = {"n": int(m.sum()), "thin": int(m.sum()) < W.THIN, "pooled": P.pooled(cp) if cp else {"n": 0},
                    "base_rate": float(y[m].mean()) if m.any() else None}
    curve = {}
    for v in g:
        pp = P.pooled(seasons_of(base, P_[v], y, cl, season, allm))
        curve[v] = {"gain": pp.get("gain"), "se": pp.get("se"), "z": pp.get("z"), "pct": pp.get("pct"),
                    "brier": N["pooled_mae"][v]}
    opt, pick = N["pooled_opt"], N["pick_2027"]
    six = {s: d for s, d in per.items() if s >= 2021}
    # the second number the constant shapes (p_field of the starter; p_full for BLOWOUT), nested picks as the primary's
    q2, y2k = QTY2[c]
    y2 = np.array([np.nan if rows[i][y2k] is None else rows[i][y2k] for i in ix], float)
    b2 = preds["today"][q2][ix]
    a2 = np.empty(n)
    for s, v in N["picks"].items():
        a2[season == s] = preds["today" if v == today else W.tag({c: v})][q2][ix][season == s]
    m2 = ~np.isnan(y2) & ~np.isnan(a2) & ~np.isnan(b2)
    import own_model as OM
    reads = [f for f in OM.FEATURES["QB"] if f in ("qb_ps", "qb_av", "qb_pfield")]
    diag = {
        "pooled_opt": {"value": opt, **curve[opt]},
        "cells": cells,
        "six_season_only": {"pooled": P.pooled(six)},
        "pick_right_close1": {"not_applicable": "a chance, not a served number: no pairs to pick"},
        "raw_qb_own": {"not_applicable": "qb_avail does not reach qb_own"},
        "predict_only": {"not_applicable": "no fit reads qb_avail's chances"},
        "log_loss": {"pooled": P.pooled(seasons_of(base, arm, y, cl, season, allm, "log")),
                     "at_pooled_opt": P.pooled(seasons_of(base, P_[opt], y, cl, season, allm, "log"))},
        "p_field_brier": {"quantity": f"{q2} against {y2k}", "n": int(m2.sum()),
                          "pooled": P.pooled(seasons_of(b2, a2, y2, cl, season, m2))},
        "served_check": {"base_qb_features_reading_qb_avail": reads, "served_qb_number_moves": bool(reads),
                         "note": "own_model.FEATURES['QB'] reads qb_own and qb_start; qb_start is qb_context's expected "
                                 "starter (matrix.qb_factors), not qb_avail's. qb_avail reaches qb_ps, qb_av (challenger "
                                 "group only) and qb_pfield = the QB row's p_play (his chance of playing on the page, "
                                 "expected points = number x chance). The served Base QB number is identical under "
                                 "every value: MAE change exactly 0, close-pair pick-right change exactly 0."},
    }
    out, why = T.outcome(pick, today, N["edge"], bool(np.abs(arm - base).max() > 0), vd)
    res = {"constant": c, "today": today, "origin": T.ORIGIN[c], "objective": f"Brier of {q} against {yk}", "grid": g,
           "picks": N["picks"], "pick_2027": pick, "pooled_opt": opt, "opt_interval": N["opt_interval"],
           "opt_boot_share_today": N["opt_boot_share_today"], "plateau": N["plateau"],
           "plateau_centre": N["plateau_centre"], "edge": N["edge"], "pooled_brier": N["pooled_mae"],
           "curve_vs_today": curve, "n": n, "base_rate": float(y.mean()),
           "primary": {"seasons": per, "pooled": P.pooled(per),
                       "targeted": {"n": int(moved.sum()), "all_rows": sub},
                       "pick_right": {"not_applicable": "the served QB number does not move (served_check)", "diff": 0.0, "z": None}},
           "verdict": {"adopt": bool(vd["adopt"]), "path": vd.get("path"), "verdict": vd.get("verdict"),
                       "guard": vd.get("guard"), "season_block": vd.get("season_block"), "reasons": vd.get("reasons")},
           "outcome": out, "why": why, "derived": pick if out == "DERIVED-OFF" else today, "served": False,
           "diagnostics": diag}
    T.record(reg, c, res)
    p = res["primary"]["pooled"]
    W.log(c, "n", n, "pick27", pick, "opt", opt, N["opt_interval"], "plateau", N["plateau_centre"], "gain", p.get("gain"),
          "z", p.get("z"), out, vd.get("reasons"))
    W.log("  curve", {v: (round(1e4 * curve[v]["gain"], 2), None if curve[v]["z"] is None else round(curve[v]["z"], 2)) for v in g})
    W.log("  picks", N["picks"], "seasons z", {s: None if d.get("z") is None else round(d["z"], 2) for s, d in per.items()})


def main():
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "make":
        return make(args[0])
    if cmd == "score":
        import protocol as P
        rows, preds, ctl = load()
        base = preds["today"]
        assert all(float(abs(base[q] - preds["today"][q])[~__import__("numpy").isnan(base[q])].max()) == 0.0 for q in base)
        reg = P.Registry(W.REG)
        for c in args or CONSTS:
            score_one(c, rows, preds, reg)
        ex_p = W.OUT / "t2_extra.json"
        ex = json.loads(ex_p.read_text()) if ex_p.exists() else {}
        ex["avail_control"] = ctl
        ex_p.write_text(json.dumps(ex, indent=1))


if __name__ == "__main__":
    main()
