"""Redo R3 (reports/derivation_protocol.md): keepers' in-season spread and the possible-keeper cut, derived.

Research only (numpy). Reads Stage 8's replay (<stage8 scratch>/prep.pkl, league_rows.pkl: scripts/dev/stage8).

    python scripts/dev/redo_r3/keepers_r3.py register
    python scripts/dev/redo_r3/keepers_r3.py score <stage8 scratch> <scratch>     # -> <scratch>/keepers.json
"""
from __future__ import annotations

import json
import math
import pickle
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

import keepers as K  # noqa: E402
import protocol  # noqa: E402

REG = ROOT / "reports" / "registry" / "redo_r3_odds_keepers.jsonl"
WEEKS = [5, 8, 11, 14]
END = 99
ORIGINS = [2022, 2023, 2024, 2025]
LEAGUE_ORIGINS = [2023, 2024, 2025]
C_GRID = [0.0, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0, 2.5, 3.0, 4.0, 6.0, 9.0]
K_GRID = [round(0.7 + 0.05 * i, 2) for i in range(47)]          # a free scale per week: 0.70 .. 3.00
CUT_GRID = [0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.50, 0.60]
SLOPE_GRID = [0.005, 0.010, 0.015, 0.020, 0.025, 0.030, 0.035, 0.040, 0.050, 0.060]
B = 1000


def register():
    r = protocol.Registry(REG)
    r.register("keeper_spread", "linear_variance", primary=True, spec=(
        "keepers' in-season spread. sd used for p_worth (and the option) = sd_proj x sqrt(1 + c x (1 - g)), g = the "
        "share of the 17-game season played (replay: (W - 1) / 17 at decision weeks 5, 8, 11, 14; 1 at the season's "
        "end, so nothing moves there). Stage 8's replay (origins 2022-25, every relevant QB/RB/WR/TE at rounds 2-13, "
        "strict refits). Objective: Brier of 'worth keeping' (log loss beside it) on the four in-season weeks. c grid " +
        str(C_GRID) + ". Three readings: nested walk-forward by origin (2023 at 2022's pick, 2024 at 2022-23's, 2025 at "
        "2022-24's), pooled optimum with a bootstrap interval over player-seasons, plateau centre (within 1 paired SE "
        "of the best; if the plateau holds over half the grid the pooled optimum is the value). Cells: decision week "
        "(a free scale per week beside the form), position, model (carryover, prospect), rounds 2-6 v 7-13, and "
        "p_worth under 20% v 20%+; a cell keeps its own c only if its optimum is over 2 bootstrap SE from the pooled "
        "one. Sound path against c = 0 (today): pooled, the 2025 origin (2026 outcomes) and the targeted rows "
        "(p_worth under 20% today) all z >= -1. Calibration before and after: slope of worth on p_worth and the bins."))
    r.register("keeper_spread", "mean_shift", primary=False, spec=(
        "Diagnostic: is the in-season bias in the mean instead? Mean of (next season's points - projection) by "
        "decision week, and the Brier of a per-week shift of the margin (fitted walk-forward) against the spread."))
    r.register("possible_p_r3", "cut_on_calibrated_p", primary=True, spec=(
        "keepers.POSSIBLE_P on the calibrated p_worth (the spread above at its derived c). Stage 8's method and "
        "league bench rows (2023-25, 36 team-seasons): cut* = C_spot / C_keeper, stream reading, perfect foresight, "
        "by decision week and pooled, bootstrap over team-seasons and player-seasons. The derived constant is the "
        "pooled cut* (reported as the value, with its interval). Falling form: cut(W) = s x weeks left (18 - W), s = "
        "(spot points per week left) / C_keeper; kept over the constant only if early weeks (5, 8) and late weeks "
        "(11, 14) differ by over 2 bootstrap SE. Grid on the league rows (net points a team-season against today's "
        "rule, raw p_worth >= 0.25): constants " + str(CUT_GRID) + " and slopes " + str(SLOPE_GRID) + " on the "
        "calibrated p_worth, leave-one-season-out and 2023-24 -> 2025. Sound path for the derived rule: pooled, the "
        "2025 origin and the rows whose hold-or-free choice changes, all z >= -1."))
    print("registered", REG)


def pick_val(rd, params):
    return K.pick_value((rd - 1) * 12 + 6.5, params)[0]


def phi(x):
    import numpy as np
    from math import erfc, sqrt
    return 0.5 * np.vectorize(erfc)(-x / sqrt(2))


def score(src: Path, scratch: Path):
    import numpy as np
    rng = np.random.default_rng(31)
    P = pickle.load(open(src / "prep.pkl", "rb"))
    LR = pickle.load(open(src / "league_rows.pkl", "rb"))
    params = K.load_params()
    pv = {rd: pick_val(rd, params) for rd in range(1, 20)}
    out = {}
    # ---------------- general rows
    cols = {k: [] for k in ("m", "sd", "w", "S", "cl", "s", "W", "rd", "model", "pos", "res")}
    for (s, W), d in P["proj"].items():
        if s not in P["y"] or s not in ORIGINS:
            continue
        for pid, (pos, proj, sd, model, ppg, games) in d.items():
            if games < 1 or K.carry_ppg(ppg, games) < K.RELEVANT_PPG[pos]:
                continue
            yv = P["y"][s].get(pid, 0.0)
            par = max(yv - P["repl"][s + 1][pos], 0.0)
            for rd in range(2, 14):
                cols["m"].append(proj - P["repl_pred"][s][pos] - pv[rd]); cols["sd"].append(sd)
                cols["w"].append(float(par - pv[rd] > 0)); cols["S"].append(par - pv[rd]); cols["cl"].append(f"{s}:{pid}")
                cols["s"].append(s); cols["W"].append(W); cols["rd"].append(rd); cols["model"].append(model)
                cols["pos"].append(pos); cols["res"].append(yv - proj)
    G = {k: np.array(v) for k, v in cols.items()}
    g = np.where(G["W"] == END, 1.0, (G["W"] - 1) / 17.0)
    ins = G["W"] != END
    ids, inv = np.unique(G["cl"], return_inverse=True)
    Wt = np.stack([np.bincount(rng.integers(0, len(ids), len(ids)), minlength=len(ids)) for _ in range(B)]).astype(float)  # [B, C]

    def p_of(c=0.0, k=None, m=None):
        sc = np.sqrt(1 + c * (1 - g)) if k is None else k
        return phi((G["m"] if m is None else m) / (G["sd"] * sc))

    def csum(v, mask):
        return np.bincount(inv[mask], v[mask], minlength=len(ids))

    def stat(va, vb, mask):
        """mean(va) - mean(vb) on mask with a cluster-bootstrap SE; negative = a better (losses)."""
        d, n = csum(va - vb, mask), csum(np.ones(len(va)), mask)
        b = (Wt @ d) / np.maximum(Wt @ n, 1e-9)
        se = float(np.std(b[(Wt @ n) > 0]))
        return {"n": int(mask.sum()), "clusters": int((n > 0).sum()), "a": round(float(va[mask].mean()), 5),
                "b": round(float(vb[mask].mean()), 5), "d": round(float(d.sum() / n.sum()), 5), "se": round(se, 5),
                "z": round(float(-(d.sum() / n.sum()) / se), 2) if se else None}

    def brier(p):
        return (p - G["w"]) ** 2

    def ll(p):
        q = np.clip(p, 1e-4, 1 - 1e-4)
        return -(G["w"] * np.log(q) + (1 - G["w"]) * np.log(1 - q))

    BR = {c: brier(p_of(c)) for c in C_GRID}
    LL = {c: ll(p_of(c)) for c in C_GRID}

    def best_c(mask, T=BR, w=None):
        if w is None:
            return min(C_GRID, key=lambda c: (round(float(T[c][mask].mean()), 7), c))
        return None

    # per-cluster sums for bootstrap picks
    def boot_pick(mask, T=BR):
        A = np.stack([csum(T[c], mask) for c in C_GRID])       # [K, C]
        tot = A @ Wt.T                                          # [K, B]
        return np.array(C_GRID)[np.argmin(tot, axis=0)]

    pooled_c = best_c(ins)
    bp = boot_pick(ins)
    A = np.stack([csum(BR[c], ins) for c in C_GRID]); n_ins = csum(np.ones(len(g)), ins)
    mean_b = (A @ Wt.T) / (n_ins @ Wt.T)
    ib = C_GRID.index(pooled_c)
    se_vs_best = np.std(mean_b - mean_b[ib][None, :], axis=1)
    pt = np.array([BR[c][ins].mean() for c in C_GRID])
    plateau = [c for i, c in enumerate(C_GRID) if pt[i] - pt[ib] <= se_vs_best[i] + 1e-12]
    nested = {}
    for s, train in ((2023, [2022]), (2024, [2022, 2023]), (2025, [2022, 2023, 2024])):
        c = best_c(ins & np.isin(G["s"], train))
        nested[str(s)] = {"pick": c, **stat(BR[c], BR[0.0], ins & (G["s"] == s))}
    wf = np.zeros(len(g)); wfm = ins & (G["s"] >= 2023)
    for s in (2023, 2024, 2025):
        wf[G["s"] == s] = BR[nested[str(s)]["pick"]][G["s"] == s]
    derived_c = pooled_c if (len(plateau) > len(C_GRID) / 2 or len({v["pick"] for v in nested.values()} | {pooled_c}) == 1) \
        else float(np.median(plateau))
    out["spread"] = {
        "curve": {str(c): {**stat(BR[c], BR[0.0], ins), "ll": stat(LL[c], LL[0.0], ins)["d"], "ll_z": stat(LL[c], LL[0.0], ins)["z"]}
                  for c in C_GRID},
        "pooled_optimum": pooled_c, "pooled_optimum_logloss": best_c(ins, LL),
        "boot": [float(np.percentile(bp, q)) for q in (2.5, 16, 50, 84, 97.5)],
        "plateau": plateau, "plateau_centre": float(np.median(plateau)), "nested": nested,
        "nested_pooled": stat(wf, BR[0.0], wfm), "derived": derived_c}
    dc = derived_c
    p0, p1 = p_of(0.0), p_of(dc)
    low = ins & (p0 < 0.20)
    out["spread"]["sound_path"] = {"pooled": stat(BR[dc], BR[0.0], ins), "origin_2025": stat(BR[dc], BR[0.0], ins & (G["s"] == 2025)),
                                   "targeted_p_under_20": stat(BR[dc], BR[0.0], low),
                                   "pooled_logloss": stat(LL[dc], LL[0.0], ins),
                                   "by_origin": {str(s): stat(BR[dc], BR[0.0], ins & (G["s"] == s)) for s in ORIGINS}}
    # cells
    cells = {}
    cellmasks = {**{f"W{W}": ins & (G["W"] == W) for W in WEEKS},
                 **{pos: ins & (G["pos"] == pos) for pos in ("QB", "RB", "WR", "TE")},
                 "carryover": ins & (G["model"] == "carryover"), "prospect": ins & (G["model"] == "prospect"),
                 "rounds_2_6": ins & (G["rd"] <= 6), "rounds_7_13": ins & (G["rd"] >= 7),
                 "p_under_20": low, "p_20_plus": ins & (p0 >= 0.20)}
    for name, m in cellmasks.items():
        c = best_c(m); cb = boot_pick(m)
        sd_diff = float(np.std(cb - bp))
        cells[name] = {"rows": int(m.sum()), "player_seasons": int(len(set(G["cl"][m]))), "optimum": c,
                       "boot": [float(np.percentile(cb, q)) for q in (2.5, 16, 50, 84, 97.5)],
                       "vs_pooled_z": round((c - pooled_c) / sd_diff, 2) if sd_diff else None,
                       "derived_vs_today": stat(BR[dc], BR[0.0], m), "own_vs_derived": stat(BR[c], BR[dc], m)}
    out["spread"]["cells"] = cells
    # a free scale per week, and at the end of the season
    free = {}
    for W in WEEKS + [END]:
        m = G["W"] == W
        sc = {k: float(brier(p_of(k=k))[m].mean()) for k in K_GRID}
        kb = min(sc, key=lambda k: (round(sc[k], 7), k))
        Ak = np.stack([csum(brier(p_of(k=k)), m) for k in K_GRID])
        kbs = np.array(K_GRID)[np.argmin(Ak @ Wt.T, axis=0)]
        gw = 1.0 if W == END else (W - 1) / 17.0
        free[str(W)] = {"k": kb, "boot": [float(np.percentile(kbs, q)) for q in (2.5, 16, 50, 84, 97.5)],
                        "form_k": round(math.sqrt(1 + dc * (1 - gw)), 3), "rmse_over_sd": None}
    # the spread read directly: RMSE of (points - projection) over sd_proj, one row per player-season-week
    one = G["rd"] == 2
    for W in WEEKS + [END]:
        m = one & (G["W"] == W)
        free[str(W)]["rmse_over_sd"] = round(float(np.sqrt((G["res"][m] ** 2).mean()) / np.sqrt((G["sd"][m] ** 2).mean())), 3)
        free[str(W)]["mean_residual"] = round(float(G["res"][m].mean()), 2)
        free[str(W)]["sd_residual_over_sd"] = round(float(G["res"][m].std() / np.sqrt((G["sd"][m] ** 2).mean())), 3)
        free[str(W)]["n"] = int(m.sum())
    out["spread"]["free_scale_by_week"] = free
    # diagnostic: a per-week mean shift fitted walk-forward
    sh = np.zeros(len(g))
    for s in (2023, 2024, 2025):
        for W in WEEKS:
            tr = one & (G["W"] == W) & (G["s"] < s)
            sh[(G["W"] == W) & (G["s"] == s)] = G["res"][tr].mean()
    out["spread"]["mean_shift"] = {"shift_vs_today": stat(brier(p_of(0.0, m=G["m"] + sh)), BR[0.0], wfm),
                                   "spread_vs_today_same_rows": stat(BR[dc], BR[0.0], wfm),
                                   "both_vs_spread": stat(brier(p_of(dc, m=G["m"] + sh)), BR[dc], wfm)}

    # calibration before / after
    def calib(p, mask):
        bins = [(0, .05), (.05, .10), (.10, .15), (.15, .20), (.20, .25), (.25, .30), (.30, .40), (.40, .50), (.50, .60), (.60, .80), (.80, 1.01)]
        rows = []
        for lo, hi in bins:
            mm = mask & (p >= lo) & (p < hi)
            if mm.sum():
                d, n = csum(G["w"], mm), csum(np.ones(len(g)), mm)
                b = (Wt @ d) / np.maximum(Wt @ n, 1e-9)
                rows.append({"bin": f"{int(lo*100)}-{min(int(hi*100),100)}%", "n": int(mm.sum()), "said": round(float(p[mm].mean()), 3),
                             "worth": round(float(G["w"][mm].mean()), 3), "se": round(float(np.std(b[(Wt @ n) > 0])), 3)})
        sl = float(np.cov(p[mask], G["w"][mask])[0, 1] / np.var(p[mask], ddof=1))
        sx, sy, sxx, sxy, nn = (csum(v, mask) for v in (p, G["w"], p * p, p * G["w"], np.ones(len(g))))
        N_ = Wt @ nn
        bs = ((Wt @ sxy) / N_ - (Wt @ sx) / N_ * (Wt @ sy) / N_) / ((Wt @ sxx) / N_ - ((Wt @ sx) / N_) ** 2)
        return {"slope": round(sl, 3), "slope_se": round(float(np.std(bs)), 3), "bins": rows,
                "mean_said": round(float(p[mask].mean()), 3), "mean_worth": round(float(G["w"][mask].mean()), 3)}
    out["calibration"] = {"before": calib(p0, ins), "after": calib(p1, ins),
                          **{f"before_W{W}": {k: v for k, v in calib(p0, ins & (G["W"] == W)).items() if k != "bins"} for W in WEEKS},
                          **{f"after_W{W}": {k: v for k, v in calib(p1, ins & (G["W"] == W)).items() if k != "bins"} for W in WEEKS},
                          "end_of_season": {k: v for k, v in calib(p0, G["W"] == END).items() if k != "bins"}}

    # the option (E[max(0, V)]) against the realised max(0, surplus), before and after
    def opt(c):
        sdv = G["sd"] * np.sqrt(1 + c * (1 - g))
        zz = G["m"] / sdv
        return G["m"] * phi(zz) + sdv * np.exp(-zz * zz / 2) / math.sqrt(2 * math.pi)
    real = np.maximum(G["S"], 0.0)
    o0, o1 = opt(0.0), opt(dc)
    out["option"] = {"sq_error": stat((o1 - real) ** 2, (o0 - real) ** 2, ins),
                     "sq_error_2025": stat((o1 - real) ** 2, (o0 - real) ** 2, ins & (G["s"] == 2025)),
                     "mean_before": round(float(o0[ins].mean()), 2), "mean_after": round(float(o1[ins].mean()), 2),
                     "mean_realised": round(float(real[ins].mean()), 2),
                     "by_week": {str(W): {"before": round(float(o0[G["W"] == W].mean()), 2), "after": round(float(o1[G["W"] == W].mean()), 2),
                                          "realised": round(float(real[G["W"] == W].mean()), 2)} for W in WEEKS + [END]}}
    # this season's bench rows (no outcome yet): who is a possible keeper under each rule
    now = []
    for r in LR:
        if r["keepable"] and r["s"] == 2026:
            pos, proj, sd = P["proj"][(r["s"], r["W"])][r["pid"]][:3]
            mg = proj - P["repl_pred"][r["s"]][pos] - pv[r["round"]]
            now.append((r["W"], K.p_worth(mg, sd), K.p_worth(mg, sd * math.sqrt(1 + dc * (1 - (r["W"] - 1) / 17.0)))))
    out["rows_2026"] = {str(W): {"bench_rows": sum(1 for x in now if x[0] == W),
                                 "possible_today": sum(1 for x in now if x[0] == W and x[1] >= 0.25),
                                 "spread_cut_0.25": sum(1 for x in now if x[0] == W and x[2] >= 0.25),
                                 "spread_cut_0.23": sum(1 for x in now if x[0] == W and x[2] >= 0.23),
                                 "raw_cut_0.23": sum(1 for x in now if x[0] == W and x[1] >= 0.23)} for W in WEEKS}

    # ---------------- the cut on calibrated p
    L = [dict(r) for r in LR if r["keepable"] and r["s"] in LEAGUE_ORIGINS]
    for r in L:
        pos, proj, sd = P["proj"][(r["s"], r["W"])][r["pid"]][:3]
        mg = proj - P["repl_pred"][r["s"]][pos] - pv[r["round"]]
        r["p_raw"] = K.p_worth(mg, sd)
        assert abs(r["p_raw"] - r["p"]) < 1e-9
        r["pc"] = K.p_worth(mg, sd * math.sqrt(1 + dc * (1 - (r["W"] - 1) / 17.0)))
        r["wl"] = 18 - r["W"]
    tids = sorted({(r["s"], r["rid"]) for r in L}); ti = {k: i for i, k in enumerate(tids)}
    tseas = np.array([k[0] for k in tids])
    TW = np.stack([np.bincount(rng.integers(0, len(tids), len(tids)), minlength=len(tids)) for _ in range(B)]).astype(float)

    def tsum(rs, f):
        a = np.zeros(len(tids))
        for r in rs:
            a[ti[(r["s"], r["rid"])]] += f(r)
        return a

    def cut_block(pkey):
        Lm = [r for r in L if 0.10 <= r[pkey] < 0.50]
        pg = p0 if pkey == "p_raw" else p1
        gm_ = ins & (pg >= 0.10) & (pg < 0.50) & (G["w"] > 0)
        gs, gn = csum(G["S"], gm_), csum(np.ones(len(g)), gm_)
        worth = [r for r in Lm if r["S"] > 0]
        ma, md = tsum(worth, lambda r: r["v_pf"]), tsum(worth, lambda r: r["S"])
        ck0 = gs.sum() / gn.sum() * ma.sum() / md.sum()
        ckb = (Wt @ gs) / (Wt @ gn) * (TW @ ma) / np.maximum(TW @ md, 1e-9)
        res = {"mid_rows": len(Lm), "mid_player_seasons": len({(r["s"], r["pid"]) for r in Lm}),
               "surplus_when_worth": round(float(gs.sum() / gn.sum()), 1), "marginal_share": round(float(ma.sum() / md.sum()), 3),
               "c_keeper": round(float(ck0), 1), "by_week": {}}
        cb = {}
        for name, rs in [("pooled", Lm)] + [(f"W{W}", [r for r in Lm if r["W"] == W]) for W in WEEKS] + \
                [("early_5_8", [r for r in Lm if r["W"] <= 8]), ("late_11_14", [r for r in Lm if r["W"] >= 11])]:
            ca, cn = tsum(rs, lambda r: r["c_first"]), tsum(rs, lambda r: 1.0)
            cs0 = ca.sum() / max(cn.sum(), 1)
            csb = (TW @ ca) / np.maximum(TW @ cn, 1e-9)
            cut0 = min(max(cs0 / ck0, 0.0), 1.0)
            cb[name] = np.clip(csb / ckb, 0.0, 1.0)
            res["by_week"][name] = {"rows": len(rs), "c_spot": round(float(cs0), 2), "c_spot_se": round(float(np.std(csb)), 2),
                                    "cut": round(float(cut0), 3), "se": round(float(np.std(cb[name])), 3),
                                    "lo68": round(float(np.percentile(cb[name], 16)), 3), "hi68": round(float(np.percentile(cb[name], 84)), 3),
                                    "lo95": round(float(np.percentile(cb[name], 2.5)), 3), "hi95": round(float(np.percentile(cb[name], 97.5)), 3)}
        d = res["by_week"]["early_5_8"]["cut"] - res["by_week"]["late_11_14"]["cut"]
        se = float(np.std(cb["early_5_8"] - cb["late_11_14"]))
        res["early_less_late"] = {"d": round(d, 3), "se": round(se, 3), "z": round(d / se, 2) if se else None}
        d = res["by_week"]["W5"]["cut"] - res["by_week"]["W14"]["cut"]
        se = float(np.std(cb["W5"] - cb["W14"]))
        res["W5_less_W14"] = {"d": round(d, 3), "se": round(se, 3), "z": round(d / se, 2) if se else None}
        # the falling form: spot points per week left / C_keeper
        ca, wl = tsum(Lm, lambda r: r["c_first"]), tsum(Lm, lambda r: r["wl"])
        s0 = ca.sum() / wl.sum() / ck0
        sb = (TW @ ca) / (TW @ wl) / ckb
        res["slope"] = {"spot_points_per_week_left": round(float(ca.sum() / wl.sum()), 3), "s": round(float(s0), 4),
                        "lo68": round(float(np.percentile(sb, 16)), 4), "hi68": round(float(np.percentile(sb, 84)), 4),
                        "lo95": round(float(np.percentile(sb, 2.5)), 4), "hi95": round(float(np.percentile(sb, 97.5)), 4),
                        "cut_by_week": {str(W): round(float(s0 * (18 - W)), 3) for W in WEEKS}}
        return res
    out["cut"] = {"raw_p": cut_block("p_raw"), "calibrated_p": cut_block("pc")}
    cc = out["cut"]["calibrated_p"]
    d_const, d_slope = cc["by_week"]["pooled"]["cut"], cc["slope"]["s"]
    falls = abs(cc["early_less_late"]["z"] or 0) > 2
    out["cut"]["derived"] = {"constant": d_const, "slope": d_slope, "falling_kept": bool(falls)}

    # policy grid: net points a team-season against today's rule
    nW = len(WEEKS)

    def value(hold, vkey="v_pf"):
        v = np.zeros(len(tids))
        for r in L:
            v[ti[(r["s"], r["rid"])]] += (r[vkey] if hold(r) else r["c_first"]) / nW
        return v
    pol = {"today": lambda r: r["p_raw"] >= 0.25}
    for c in CUT_GRID:
        pol[f"const_{c:g}"] = (lambda r, c=c: r["pc"] >= c)
        pol[f"raw_const_{c:g}"] = (lambda r, c=c: r["p_raw"] >= c)
    for s_ in SLOPE_GRID:
        pol[f"slope_{s_:g}"] = (lambda r, s_=s_: r["pc"] >= s_ * r["wl"])
    pol["derived_const"] = lambda r: r["pc"] >= d_const
    pol["derived_slope"] = lambda r: r["pc"] >= d_slope * r["wl"]
    pol["derived_const_raw_p"] = lambda r: r["p_raw"] >= out["cut"]["raw_p"]["by_week"]["pooled"]["cut"]
    pol["today_cut_calibrated_p"] = lambda r: r["pc"] >= 0.25
    V = {k: value(f) for k, f in pol.items()}
    VA = {k: value(f, "v_act") for k, f in pol.items()}

    def net(k, V_=V, mask=None):
        d = V_[k] - V_["today"]
        m = np.ones(len(tids), bool) if mask is None else mask
        b = (TW[:, m] @ d[m]) / np.maximum(TW[:, m].sum(1), 1e-9)
        se = float(np.std(b))
        return {"net": round(float(d[m].mean()), 2), "se": round(se, 2), "z": round(float(d[m].mean() / se), 2) if se > 0 else None}
    grid = {}
    for k in pol:
        if k == "today":
            continue
        changed = [r for r in L if pol[k](r) != pol["today"](r)]
        # targeted: team-seasons with a changed row; per changed row, the gain
        cm = np.zeros(len(tids), bool)
        for r in changed:
            cm[ti[(r["s"], r["rid"])]] = True
        grid[k] = {**net(k), **{str(s): round(float((V[k] - V["today"])[tseas == s].mean()), 2) for s in LEAGUE_ORIGINS},
                   "origin_2025": net(k, mask=tseas == 2025), "league_keepers_bound": net(k, VA),
                   "changed_rows": len(changed), "changed_team_seasons": int(cm.sum()),
                   "targeted": net(k, mask=cm) if cm.any() else None,
                   "held_rows": int(sum(pol[k](r) for r in L))}
    out["cut"]["grid"] = grid
    out["cut"]["held_today"] = int(sum(pol["today"](r) for r in L))
    out["cut"]["rows"] = len(L)
    fam = {"const": [f"const_{c:g}" for c in CUT_GRID], "slope": [f"slope_{s_:g}" for s_ in SLOPE_GRID]}
    nest = {}
    for name, ks in fam.items():
        loo = np.zeros(len(tids)); picks = {}
        for s in LEAGUE_ORIGINS:
            k = max(ks, key=lambda k: V[k][tseas != s].sum())
            picks[str(s)] = k
            loo[tseas == s] = (V[k] - V["today"])[tseas == s]
        b = (TW @ loo) / len(tids)
        kwf = max(ks, key=lambda k: V[k][tseas < 2025].sum())
        nest[name] = {"pick_all": max(ks, key=lambda k: V[k].sum()), "loso_picks": picks, "loso_net": round(float(loo.mean()), 2),
                      "loso_se": round(float(np.std(b)), 2), "walk_forward_pick": kwf, "walk_forward_2025": net(kwf, mask=tseas == 2025)}
    out["cut"]["nested"] = nest
    (scratch / "keepers.json").write_text(json.dumps(out, indent=1, default=float))
    reg = protocol.Registry(REG)
    reg.record("keeper_spread", "linear_variance", {k: out["spread"][k] for k in ("pooled_optimum", "boot", "plateau_centre", "nested", "derived", "sound_path")})
    reg.record("keeper_spread", "mean_shift", out["spread"]["mean_shift"])
    reg.record("possible_p_r3", "cut_on_calibrated_p", {"derived": out["cut"]["derived"], "calibrated": {k: cc[k] for k in ("by_week", "slope", "early_less_late", "W5_less_W14")},
                                                        "grid": {k: grid[k] for k in ("derived_const", "derived_slope")}, "nested": nest})
    print(json.dumps(out["spread"], indent=1, default=float)[:200])


if __name__ == "__main__":
    if sys.argv[1] == "register":
        register()
    else:
        score(Path(sys.argv[2]), Path(sys.argv[3]))
