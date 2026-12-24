"""Keeper projection bias (reports/research_keeper_proj_bias.md): locate it, derive the correction, re-derive the cut.

Research only (numpy, scipy). Reads <scratch>/kprep.pkl (kproj_prep.py) and Stage 8's league_rows.pkl.

    python scripts/dev/kproj/kproj_score.py register
    python scripts/dev/kproj/kproj_score.py score <scratch> <stage8 scratch>      # -> <scratch>/kproj.json
"""
from __future__ import annotations

import json
import math
import pickle
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

import keepers as K  # noqa: E402
import protocol  # noqa: E402

REG = ROOT / "reports" / "registry" / "keeper_proj_bias.jsonl"
ORIGINS, LEAGUE_ORIGINS, WEEKS, END = [2022, 2023, 2024, 2025], [2023, 2024, 2025], [5, 8, 11, 14], 99
POS = ("QB", "RB", "WR", "TE")
B_GRID = [-15 + 2.5 * i for i in range(23)]                 # level, points: -15 .. 40
D_GRID = [10.0 * i for i in range(13)]                      # games term, points per unit of played share: 0 .. 120
S_GRID = [round(0.05 * i, 2) for i in range(15)]            # in-season shrink at the season's start: 0 .. 0.70
CUT_GRID = [0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.50, 0.60]
FINE_B = [1.25 * i for i in range(15)]                      # the level refined: 0 .. 17.5
REST_B = [1.25 * i for i in range(21)]                      # the level under replacement only: 0 .. 25
REST = -1.0                                                 # marks that form in a combo's d
SPREAD_C = 2.0
B = 1000


def _once(r, idea, variant, spec, primary=True):
    if (idea, variant) not in r._reg:           # a later registration (the refinement) leaves the earlier ones as they were
        r.register(idea, variant, spec=spec, primary=primary)


def register():
    r = protocol.Registry(REG)
    common = ("Stage 8 / R3's replay (origins 2022-25, outcomes 2023-26; decision weeks 5, 8, 11, 14 and the season's end; strict "
              "refits; every QB/RB/WR/TE at or above RELEVANT_PPG on carry_ppg with a game). proj' = max(0, c + (1 - s x (1 - g)) x "
              "(proj - c) + b + d x (gs - 1)): b a level in points, d a games term (gs = games / his team's games so far, at most 1), "
              "s an in-season shrink toward his position's mean relevant projection c (g = share of the 17-game season played, 1 at "
              "the end). Grids b " + str(B_GRID) + ", d " + str(D_GRID) + ", s " + str(S_GRID) + ". Objective the value is picked on: "
              "Brier of 'worth keeping' (p_worth on rounds 2-13 at sd_proj, today's SD); beside it next-season points MAE and squared "
              "error, the option's squared error against realised max(0, surplus), and the league's best-two choice (realised surplus "
              "of the two keepers the mean verdict picks, 36 team-seasons). Three readings: nested by origin (2023 at 2022's pick, 2024 "
              "at 2022-23's, 2025 at 2022-24's; 2022-25's pick is the one proposed), pooled optimum with a bootstrap over player-seasons, "
              "plateau centre (within 1 paired SE of the best; over half the grid = the pooled optimum). Cells: position, model "
              "(carryover, prospect), decision week, played share (under 0.5, 0.5-0.8, 0.8+), age next season (under 25, 25-28, 29+), "
              "projected starter (proj at or over replacement) v the rest; a cell keeps its own value only if its optimum is over 2 "
              "bootstrap SE from the pooled one. Sound path, held out (each origin at its nested pick) against today: Brier pooled, "
              "the 2025 origin, and the targeted rows (p_worth 0.10-0.50 today) all z >= -1, and MAE pooled z >= -1. ")
    _once(r, "kproj", "level", primary=True, spec=common + "PRIMARY: the level b alone (d = 0, s = 0).")
    _once(r, "kproj", "level_games", primary=False, spec=common + "b and d together; d is kept only if its bootstrap 95% interval excludes 0 "
               "and the pair beats the level alone held out.")
    _once(r, "kproj", "level_shrink", primary=False, spec=common + "b and s together; s kept on the same rule. Compared with R3's spread "
               "(SD x sqrt(1 + 2 x (1 - g)), chance only) on the same rows.")
    _once(r, "kproj", "level_games_shrink", primary=False, spec=common + "All three, the joint grid.")
    _once(r, "kproj", "fresh_fit", primary=False, spec="Diagnostic, the season's end only: the carryover refitted with the pair that has "
               "just completed (targets <= s instead of < s). Is the level the fit's one-season lag?")
    _once(r, "possible_p_kproj", "cut_on_corrected_p", primary=True, spec=(
        "keepers.POSSIBLE_P re-derived on the corrected projection (each origin at its nested correction; R3's method and league bench "
        "rows 2023-25): cut* = C_spot / C_keeper pooled with bootstrap intervals, on p_worth at sd_proj and with R3's spread (c = 2). "
        "Policy grid " + str(CUT_GRID) + ": net points a team-season against today's rule (uncorrected raw p_worth >= 0.25). Sound "
        "path for the derived cut: pooled, the 2025 origin and the changed rows' team-seasons all z >= -1."))
    _once(r, "kproj", "level_fine", primary=False, spec="The protocol's refinement of the primary, registered after the coarse run "
               "(pooled optimum 10, plateau 5 to 12.5): the level on a 1.25 step from 0 to 17.5. Its readings give the derived b.")
    _once(r, "kproj", "level_split", primary=False, spec="The interaction test's cells, registered after the coarse run showed the "
               "in-season weeks and the projected starters over 2 SE from the pooled level: (1) one level in season and one at the "
               "season's end, nested, against the single level; (2) the level by cell within in-season and end rows, and with the "
               "in-season shrink at 0.5 (does the shrink remove the starter and week cells?); (3) held-out paired comparisons between "
               "the families (shrink v level, games v level, all three v shrink).")
    _once(r, "kproj", "level_rest", primary=False, spec="The cell the interaction test keeps, registered after the second run (projected "
          "starters, proj at or over replacement: optimum 0, 2.5 SE from the pooled level; the rest 12.5): the level only for a player "
          "projected under replacement, capped at replacement so nobody passes a projected starter: proj' = proj if proj >= repl else "
          "min(proj + b, repl). b from 0 to 25 on a 1.25 step. Same readings, sound path, best-two and cut as the primary; paired, "
          "held out, against the flat level and the level with the shrink.")
    print("registered", REG)


def score(scratch: Path, s8: Path):
    import numpy as np
    from scipy.special import ndtr
    from scipy import sparse
    rng = np.random.default_rng(41)
    P = pickle.load(open(scratch / "kprep.pkl", "rb"))
    LR = pickle.load(open(s8 / "league_rows.pkl", "rb"))
    params = K.load_params()
    pv = np.array([K.pick_value((rd - 1) * 12 + 6.5, params)[0] for rd in range(2, 14)])
    pv_of = {rd: K.pick_value((rd - 1) * 12 + 6.5, params)[0] for rd in range(1, 20)}
    R = [r for r in P["rows"] if r["s"] in ORIGINS and r["y"] is not None]
    ix = {(r["s"], r["W"], r["pid"]): i for i, r in enumerate(R)}
    A = {k: np.array([r[k] for r in R]) for k in ("s", "W", "pos", "model", "proj", "sd", "y", "games")}
    A["age"] = np.array([r["age"] if r["age"] is not None else np.nan for r in R])
    tg = np.array([float(r["tg"] or 17) for r in R])
    A["gs"] = np.minimum(1.0, A["games"] / np.maximum(tg, 1.0))
    A["g"] = np.where(A["W"] == END, 1.0, (A["W"] - 1) / 17.0)
    A["rp"] = np.array([P["repl_pred"][r["s"]][r["pos"]] for r in R])
    A["par"] = np.maximum(A["y"] - np.array([P["repl"][r["s"] + 1][r["pos"]] for r in R]), 0.0)
    rel = np.array([r["games"] >= 1 and K.carry_ppg(r["ppg"], r["games"]) >= K.RELEVANT_PPG[r["pos"]] for r in R])
    cen = {p: float(A["proj"][rel & (A["pos"] == p)].mean()) for p in POS}
    A["c"] = np.array([cen[p] for p in A["pos"]])
    N = len(R)
    cl = np.array([f"{r['s']}:{r['pid']}" for r in R])
    ids, inv = np.unique(cl[rel], return_inverse=True)
    C = len(ids)
    ri = np.where(rel)[0]
    M = sparse.csr_matrix((np.ones(len(ri)), (np.arange(len(ri)), inv)), shape=(len(ri), C))    # rel rows -> clusters
    Wt = np.stack([np.bincount(rng.integers(0, C, C), minlength=C) for _ in range(B)]).astype(float)
    out = {"n_rows": int(rel.sum()), "player_seasons": C, "centres": {p: round(v, 1) for p, v in cen.items()}}

    def corr(b=0.0, d=0.0, s=0.0, idx=slice(None)):
        if d == REST:
            return np.maximum(0.0, np.where(A["proj"][idx] >= A["rp"][idx], A["proj"][idx], np.minimum(A["proj"][idx] + b, A["rp"][idx])))
        return np.maximum(0.0, A["c"][idx] + (1 - s * (1 - A["g"][idx])) * (A["proj"][idx] - A["c"][idx]) + b + d * (A["gs"][idx] - 1))

    def losses(pp, idx, spread=0.0):
        """Per-row losses for projections pp on rows idx: mae, se, brier and option squared error (mean over rounds 2-13)."""
        sd = A["sd"][idx][:, None]
        sdp = sd * np.sqrt(1 + spread * (1 - A["g"][idx]))[:, None]
        m = (pp - A["rp"][idx])[:, None] - pv[None, :]
        S = A["par"][idx][:, None] - pv[None, :]
        z = m / sd
        opt = m * ndtr(z) + sd * np.exp(-z * z / 2) / math.sqrt(2 * math.pi)
        return {"mae": np.abs(A["y"][idx] - pp), "se": (A["y"][idx] - pp) ** 2,
                "brier": ((ndtr(m / sdp) - (S > 0)) ** 2).mean(1), "optse": ((opt - np.maximum(S, 0)) ** 2).mean(1)}

    def csum(v, mask):                 # v, mask over rel rows -> per-cluster sums
        return np.asarray(M.T @ (v * mask)).ravel()

    def stat(la, lb, mask):
        d, n = csum(la - lb, mask), csum(np.ones(len(ri)), mask)
        bt, bn = Wt @ d, Wt @ n
        bb = bt[bn > 0] / bn[bn > 0]
        se = float(np.std(bb))
        est = float(d.sum() / max(n.sum(), 1))
        return {"n": int(mask.sum()), "d": round(est, 5), "se": round(se, 5), "z": round(-est / se, 2) if se > 0 else None}

    a = {k: v[ri] for k, v in A.items()}                       # rel-row views
    ones = np.ones(len(ri), bool)
    L0 = losses(corr(idx=ri), ri)
    p0 = ndtr(((a["proj"] - a["rp"])[:, None] - pv[None, :]) / a["sd"][:, None])
    targ = ((p0 >= 0.10) & (p0 < 0.50)).any(1)

    # ---------------------------------------------------------------- 1. where the bias is
    res = a["y"] - a["proj"]

    def cell_masks():
        age = a["age"]
        starter = a["proj"] >= a["rp"]
        m = {"all": ones, **{f"W{W}": a["W"] == W for W in WEEKS + [END]}, **{p: a["pos"] == p for p in POS},
             "carryover": a["model"] == "carryover", "prospect": a["model"] == "prospect",
             **{f"{p}_{md}": (a["pos"] == p) & (a["model"] == md) for p in ("RB", "WR", "TE") for md in ("carryover", "prospect")},
             "share_under_0.5": a["gs"] < 0.5, "share_0.5_0.8": (a["gs"] >= 0.5) & (a["gs"] < 0.8), "share_0.8_plus": a["gs"] >= 0.8,
             "age_under_25": age < 25, "age_25_28": (age >= 25) & (age < 29), "age_29_plus": age >= 29,
             "starter": starter, "rest": ~starter, **{f"origin_{s}": a["s"] == s for s in ORIGINS},
             "in_season": a["W"] != END, "end_starter": (a["W"] == END) & starter, "end_rest": (a["W"] == END) & ~starter,
             "in_starter": (a["W"] != END) & starter, "in_rest": (a["W"] != END) & ~starter, "end_share_under_0.5": (a["W"] == END) & (a["gs"] < 0.5),
             "end_share_0.8_plus": (a["W"] == END) & (a["gs"] >= 0.8)}
        return m
    CM = cell_masks()

    def locate(mask):
        n = csum(np.ones(len(ri)), mask); sy = csum(res, mask)
        x, y = a["proj"], a["y"]
        sx, sY, sxx, sxy = (csum(v, mask) for v in (x, y, x * x, x * y))
        bn = Wt @ n
        ok = bn > 0
        bias_b = (Wt @ sy)[ok] / bn[ok]
        mx, my = (Wt @ sx)[ok] / bn[ok], (Wt @ sY)[ok] / bn[ok]
        k_b = ((Wt @ sxy)[ok] / bn[ok] - mx * my) / np.maximum((Wt @ sxx)[ok] / bn[ok] - mx * mx, 1e-9)
        k = float(np.cov(x[mask], y[mask])[0, 1] / np.var(x[mask], ddof=1)) if mask.sum() > 2 else float("nan")
        return {"rows": int(mask.sum()), "player_seasons": int((n > 0).sum()), "proj": round(float(x[mask].mean()), 1),
                "scored": round(float(y[mask].mean()), 1), "bias": round(float(res[mask].mean()), 1), "bias_se": round(float(np.std(bias_b)), 1),
                "median_res": round(float(np.median(res[mask])), 1), "slope": round(k, 2), "slope_se": round(float(np.std(k_b)), 2),
                "mae": round(float(np.abs(res[mask]).mean()), 1)}
    out["locate"] = {k: locate(m) for k, m in CM.items() if m.sum() >= 20}
    out["repl"] = {str(s): {p: {"pred": round(P["repl_pred"][s][p], 1), "actual_next": round(P["repl"][s + 1][p], 1)} for p in POS} for s in ORIGINS}
    # the fit's one-season lag, at the season's end
    import keepers_fit as KF
    endc = (a["W"] == END) & (a["model"] == "carryover")
    fresh = a["proj"].copy()
    for s in ORIGINS:
        cm = KF.fit_carryover(P["train"], s + 1)
        for j in np.where(endc & (a["s"] == s))[0]:
            r = R[ri[j]]
            fresh[j] = K.project(r["pos"], r["ppg"], r["games"], r["age"], {"carryover": cm})[0]
    out["fresh_fit"] = {"bias_strict": round(float(res[endc].mean()), 2), "bias_fresh": round(float((a["y"] - fresh)[endc].mean()), 2),
                        "by_origin": {str(s): [round(float(res[endc & (a["s"] == s)].mean()), 1), round(float((a["y"] - fresh)[endc & (a["s"] == s)].mean()), 1)] for s in ORIGINS},
                        "mae": stat(np.abs(a["y"] - fresh), L0["mae"], endc), "brier": stat(losses(fresh, ri)["brier"], L0["brier"], endc)}

    # ---------------------------------------------------------------- 2. the joint grid
    combos = [(b, d, s) for b in B_GRID for d in D_GRID for s in S_GRID]
    combos += [(b, 0.0, 0.0) for b in FINE_B if b not in B_GRID]
    combos += [(b, REST, 0.0) for b in REST_B]
    Kn = len(combos)
    LB, LM, LS, LO = (np.zeros((Kn, len(ri)), np.float32) for _ in range(4))
    for k, (b, d, s) in enumerate(combos):
        l = losses(corr(b, d, s, ri), ri)
        LB[k], LM[k], LS[k], LO[k] = l["brier"], l["mae"], l["se"], l["optse"]
    Ls = {"brier": LB, "mae": LM, "se": LS, "optse": LO}
    fam = {"level": [k for k, c in enumerate(combos) if c[1] == 0 and c[2] == 0 and c[0] in B_GRID],
           "level_rest": [k for k, c in enumerate(combos) if c[1] == REST],
           "level_fine": [k for k, c in enumerate(combos) if c[1] == 0 and c[2] == 0 and c[0] in FINE_B],
           "level_games": [k for k, c in enumerate(combos) if c[2] == 0 and c[0] in B_GRID and c[1] >= 0],
           "level_shrink": [k for k, c in enumerate(combos) if c[1] == 0 and c[0] in B_GRID],
           "level_games_shrink": [k for k, c in enumerate(combos) if c[0] in B_GRID and c[1] >= 0]}
    k0 = combos.index((0.0, 0.0, 0.0))

    def readings(ks, mask, obj="brier"):
        ks = np.array(ks)
        T = Ls[obj][ks][:, mask]
        mean = T.mean(1)
        kb = int(np.argmin(np.round(mean, 9)))
        Acl = np.stack([csum(Ls[obj][k], mask) for k in ks]) if len(ks) <= 400 else np.asarray((M.T @ (Ls[obj][ks] * mask).T).T)
        tot = Acl @ Wt.T
        picks = ks[np.argmin(tot, axis=0)]
        pc = np.array([combos[k] for k in picks])
        ncl = csum(np.ones(len(ri)), mask)
        mb = tot / (Wt @ ncl)[None, :]
        se_vs = np.std(mb - mb[kb][None, :], axis=1)
        plateau = [combos[ks[i]] for i in range(len(ks)) if mean[i] - mean[kb] <= se_vs[i] + 1e-12]
        return {"optimum": combos[ks[kb]], "boot": {nm: [float(np.percentile(pc[:, j], q)) for q in (2.5, 16, 50, 84, 97.5)] for j, nm in enumerate("bds")},
                "plateau_n": len(plateau), "grid_n": len(ks), "plateau_b_range": [min(c[0] for c in plateau), max(c[0] for c in plateau)],
                "plateau_centre": [float(np.median([c[j] for c in plateau])) for j in range(3)], "_picks": pc, "_kb": int(ks[kb])}

    def nested(ks, obj="brier"):
        picks = {}
        for s, train in ((2023, [2022]), (2024, [2022, 2023]), (2025, [2022, 2023, 2024]), (2026, ORIGINS)):
            picks[s] = readings(ks, np.isin(a["s"], train), obj)["_kb"]
        return picks

    def held_out(picks, obj, mask=ones, spread=None):
        wf = np.zeros(len(ri)); m = mask & (a["s"] >= 2023)
        for s in (2023, 2024, 2025):
            wf[a["s"] == s] = Ls[obj][picks[s]][a["s"] == s]
        return stat(wf, Ls[obj][k0], m)

    out["families"] = {}
    NP = {}
    for name, ks in fam.items():
        rd = readings(ks, ones)
        np_ = nested(ks)
        NP[name] = np_
        o = {"pooled_optimum": rd["optimum"], "boot": rd["boot"], "plateau_n": rd["plateau_n"], "grid_n": rd["grid_n"], "plateau_b_range": rd["plateau_b_range"], "plateau_centre": rd["plateau_centre"],
             "nested_picks": {str(s): combos[k] for s, k in np_.items()},
             "optimum_by_objective": {ob: readings(ks, ones, ob)["optimum"] for ob in ("mae", "se", "optse")},
             "in_sample_at_optimum": {ob: stat(Ls[ob][rd["_kb"]], Ls[ob][k0], ones) for ob in Ls},
             "held_out": {ob: {"pooled": held_out(np_, ob), "origin_2025": held_out(np_, ob, a["s"] == 2025), "targeted": held_out(np_, ob, targ),
                               "end_of_season": held_out(np_, ob, a["W"] == END), "in_season": held_out(np_, ob, a["W"] != END),
                               "by_origin": {str(s): held_out(np_, ob, a["s"] == s) for s in (2023, 2024, 2025)}} for ob in Ls}}
        out["families"][name] = o
    # the level's curve and its cells
    lv = fam["level"]
    out["level_curve"] = {str(combos[k][0]): {ob: stat(Ls[ob][k], Ls[ob][k0], ones) for ob in ("brier", "mae", "optse")} for k in lv}
    pooled_lv = readings(lv, ones)
    cells = {}
    for name, m in CM.items():
        if name == "all" or m.sum() < 60:
            continue
        cr = readings(lv, m)
        dd = cr["_picks"][:, 0] - pooled_lv["_picks"][:, 0]
        sdd = float(np.std(dd))
        cells[name] = {"rows": int(m.sum()), "player_seasons": int((csum(np.ones(len(ri)), m) > 0).sum()), "optimum_b": cr["optimum"][0],
                       "boot": cr["boot"]["b"], "mae_optimum_b": readings(lv, m, "mae")["optimum"][0],
                       "vs_pooled_z": round((cr["optimum"][0] - pooled_lv["optimum"][0]) / sdd, 2) if sdd else None,
                       "pooled_value_vs_today": {ob: stat(Ls[ob][pooled_lv["_kb"]], Ls[ob][k0], m) for ob in ("brier", "mae")}}
    out["level_cells"] = cells
    # the level by cell once the in-season shrink is at 0.5
    k05 = [k for k, c in enumerate(combos) if c[1] == 0 and c[2] == 0.5]
    p05 = readings(k05, ones)
    out["level_cells_at_shrink_0.5"] = {"pooled_b": p05["optimum"][0]}
    for name in ("W5", "W8", "W11", "W14", "W99", "in_season", "starter", "rest", "in_starter", "in_rest", "end_starter", "end_rest", "QB", "RB", "WR", "TE"):
        cr = readings(k05, CM[name])
        sdd = float(np.std(cr["_picks"][:, 0] - p05["_picks"][:, 0]))
        out["level_cells_at_shrink_0.5"][name] = {"optimum_b": cr["optimum"][0], "boot": cr["boot"]["b"],
                                                  "vs_pooled_z": round((cr["optimum"][0] - p05["optimum"][0]) / sdd, 2) if sdd else None}
    # games term cells (level + games, s = 0): the d optimum by cell with b free
    lg = fam["level_games"]
    pooled_lg = readings(lg, ones)
    out["games_cells"] = {}
    for name in ("carryover", "prospect", "in_season", "W99", "QB", "RB", "WR", "TE"):
        cr = readings(lg, CM[name])
        sdd = float(np.std(cr["_picks"][:, 1] - pooled_lg["_picks"][:, 1]))
        out["games_cells"][name] = {"optimum": cr["optimum"], "boot_d": cr["boot"]["d"], "vs_pooled_z": round((cr["optimum"][1] - pooled_lg["optimum"][1]) / sdd, 2) if sdd else None}
    # shrink against R3's spread, in-season rows
    ins = a["W"] != END
    sp = losses(a["proj"], ri, spread=SPREAD_C)
    ksh = readings(fam["level_shrink"], ones)["_kb"]
    out["shrink_vs_spread"] = {"spread_vs_today": stat(sp["brier"], L0["brier"], ins), "shrink_vs_today": stat(LB[ksh], L0["brier"], ins),
                               "shrink_vs_spread": stat(LB[ksh], sp["brier"], ins)}

    # paired, held out: family against family; and one level in season, one at the end
    def wf_loss(picks, obj):
        wf = Ls[obj][k0].copy()
        for s in (2023, 2024, 2025):
            wf[a["s"] == s] = Ls[obj][picks[s]][a["s"] == s]
        return wf
    ho_ = a["s"] >= 2023
    out["paired"] = {}
    for x, y_ in (("level_shrink", "level"), ("level_games", "level"), ("level_games_shrink", "level_shrink"), ("level_games_shrink", "level"), ("level_fine", "level"), ("level_rest", "level_fine"), ("level_rest", "level_shrink")):
        out["paired"][f"{x}_vs_{y_}"] = {ob: {"pooled": stat(wf_loss(NP[x], ob), wf_loss(NP[y_], ob), ho_), "origin_2025": stat(wf_loss(NP[x], ob), wf_loss(NP[y_], ob), a["s"] == 2025),
                                              "end": stat(wf_loss(NP[x], ob), wf_loss(NP[y_], ob), ho_ & (a["W"] == END))} for ob in ("brier", "mae", "optse")}
    lf = fam["level_fine"]
    split = {}
    for part, pm in (("in_season", a["W"] != END), ("end", a["W"] == END)):
        split[part] = {s: readings(lf, pm & np.isin(a["s"], tr))["_kb"] for s, tr in ((2023, [2022]), (2024, [2022, 2023]), (2025, [2022, 2023, 2024]), (2026, ORIGINS))}
    sp_loss = {}
    for ob in ("brier", "mae"):
        w_ = Ls[ob][k0].copy()
        for part, pm in (("in_season", a["W"] != END), ("end", a["W"] == END)):
            for s in (2023, 2024, 2025):
                m_ = pm & (a["s"] == s)
                w_[m_] = Ls[ob][split[part][s]][m_]
        sp_loss[ob] = w_
    out["level_split"] = {"picks": {part: {str(s): combos[k][0] for s, k in d.items()} for part, d in split.items()},
                          "vs_today": {ob: {"pooled": stat(sp_loss[ob], Ls[ob][k0], ho_), "origin_2025": stat(sp_loss[ob], Ls[ob][k0], a["s"] == 2025)} for ob in sp_loss},
                          "vs_single_level": {ob: {"pooled": stat(sp_loss[ob], wf_loss(NP["level_fine"], ob), ho_), "origin_2025": stat(sp_loss[ob], wf_loss(NP["level_fine"], ob), a["s"] == 2025)} for ob in sp_loss}}
    out["level_rest_curve"] = {str(combos[k][0]): {ob: stat(Ls[ob][k], Ls[ob][k0], ones) for ob in ("brier", "mae", "se", "optse")} for k in fam["level_rest"]}
    out["level_fine_curve"] = {str(combos[k][0]): {ob: stat(Ls[ob][k], Ls[ob][k0], ones) for ob in ("brier", "mae", "se", "optse")} for k in lf}

    # ---------------------------------------------------------------- 3. the derived correction, held out, every objective
    def theta_for(name):
        return {s: combos[k] for s, k in NP[name].items()}

    def proj_nested(name, idx_rows):
        """Corrected projections for arbitrary rows of R (indices), each origin at its nested pick (2022: today's)."""
        th = theta_for(name)
        o = A["proj"][idx_rows].copy()
        for s in (2023, 2024, 2025):
            m = A["s"][idx_rows] == s
            o[m] = corr(*th[s], idx=idx_rows[m])
        return o

    def extra(name):
        pp = proj_nested(name, ri)
        ho = a["s"] >= 2023
        l1, lsp1 = losses(pp, ri), losses(pp, ri, spread=SPREAD_C)
        z = lambda la, lb, m: stat(la, lb, m & ho)          # noqa: E731
        m1 = (pp - a["rp"])[:, None] - pv[None, :]
        o1 = m1 * ndtr(m1 / a["sd"][:, None]) + a["sd"][:, None] * np.exp(-(m1 / a["sd"][:, None]) ** 2 / 2) / math.sqrt(2 * math.pi)
        m0 = (a["proj"] - a["rp"])[:, None] - pv[None, :]
        o0 = m0 * ndtr(m0 / a["sd"][:, None]) + a["sd"][:, None] * np.exp(-(m0 / a["sd"][:, None]) ** 2 / 2) / math.sqrt(2 * math.pi)
        real = np.maximum(a["par"][:, None] - pv[None, :], 0)
        p1 = ndtr(m1 / a["sd"][:, None])
        w = (a["par"][:, None] - pv[None, :]) > 0

        def slope(p, m):
            return round(float(np.cov(p[m].ravel(), w[m].ravel())[0, 1] / np.var(p[m].ravel(), ddof=1)), 3)
        return {"with_spread_on": {"pooled": z(lsp1["brier"], sp["brier"], ones), "origin_2025": z(lsp1["brier"], sp["brier"], a["s"] == 2025),
                                   "targeted": z(lsp1["brier"], sp["brier"], targ)},
                "bias_after": {k: round(float((a["y"] - pp)[CM[k] & ho].mean()), 1) for k in ("all", "W5", "W8", "W11", "W14", "W99", "QB", "RB", "WR", "TE", "carryover", "prospect", "share_under_0.5", "share_0.8_plus")},
                "bias_before": {k: round(float(res[CM[k] & ho].mean()), 1) for k in ("all", "W5", "W8", "W11", "W14", "W99", "QB", "RB", "WR", "TE", "carryover", "prospect", "share_under_0.5", "share_0.8_plus")},
                "option_mean": {"before": round(float(o0[ho].mean()), 2), "after": round(float(o1[ho].mean()), 2), "realised": round(float(real[ho].mean()), 2)},
                "p_worth_mean": {"before": round(float(p0[ho].mean()), 3), "after": round(float(p1[ho].mean()), 3), "worth": round(float(w[ho].mean()), 3)},
                "calibration_slope": {"before": slope(p0, ho), "after": slope(p1, ho), "before_end": slope(p0, ho & (a["W"] == END)), "after_end": slope(p1, ho & (a["W"] == END))},
                "cells_brier": {k: z(l1["brier"], L0["brier"], CM[k]) for k in ("QB", "RB", "WR", "TE", "carryover", "prospect", "share_under_0.5", "share_0.5_0.8", "share_0.8_plus", "starter", "rest", "age_under_25", "age_29_plus")},
                "cells_mae": {k: z(l1["mae"], L0["mae"], CM[k]) for k in ("QB", "RB", "WR", "TE", "carryover", "prospect", "share_under_0.5", "share_0.5_0.8", "share_0.8_plus", "starter", "rest", "age_under_25", "age_29_plus")}}
    out["derived_checks"] = {name: extra(name) for name in fam}

    # ---------------------------------------------------------------- 4. the league: best two, and the cut
    T = [t for t in P["teams"] if (t["s"], t["W"], t["pid"]) in ix]
    ti_rows = np.array([ix[(t["s"], t["W"], t["pid"])] for t in T])
    tkeys = sorted({(t["s"], t["rid"]) for t in T}); tix = {k: i for i, k in enumerate(tkeys)}
    tseas = np.array([k[0] for k in tkeys])
    TW = np.stack([np.bincount(rng.integers(0, len(tkeys), len(tkeys)), minlength=len(tkeys)) for _ in range(B)]).astype(float)
    t_pv = np.array([pv_of[t["round"]] for t in T])
    t_S = A["par"][ti_rows] - t_pv

    def tnet(d, mask=None):
        m = np.ones(len(tkeys), bool) if mask is None else mask
        b = (TW[:, m] @ d[m]) / np.maximum(TW[:, m].sum(1), 1e-9)
        se = float(np.std(b))
        return {"net": round(float(d[m].mean()), 2), "se": round(se, 2), "z": round(float(d[m].mean() / se), 2) if se > 0 else None, "team_seasons": int(m.sum())}

    def best_two(pp, weeks):
        val = np.array([K.expected_par(pp[i] - A["rp"][ti_rows[i]], A["sd"][ti_rows[i]]) for i in range(len(T))]) - t_pv
        groups = defaultdict(list)
        for i, t in enumerate(T):
            if t["W"] in weeks:
                groups[(t["s"], t["W"], t["rid"])].append(i)
        v = np.zeros(len(tkeys)); orc = np.zeros(len(tkeys)); chg = 0
        picks = {}
        for (s, W, rid), g in groups.items():
            top = [i for i in sorted(g, key=lambda i: (-val[i], T[i]["pid"]))[:2] if val[i] > 0]
            picks[(s, W, rid)] = tuple(sorted(T[i]["pid"] for i in top))
            v[tix[(s, rid)]] += sum(t_S[i] for i in top) / len(weeks)
            orc[tix[(s, rid)]] += sum(sorted([max(t_S[i], 0) for i in g])[-2:]) / len(weeks)
        return v, orc, picks
    out["best_two"] = {}
    for name in fam:
        ppn = proj_nested(name, ti_rows)
        o = {}
        for label, weeks in (("all_weeks", WEEKS + [END]), ("end_of_season", [END]), ("in_season", WEEKS)):
            v0, orc, pk0 = best_two(A["proj"][ti_rows], weeks)
            v1, _, pk1 = best_two(ppn, weeks)
            o[label] = {**tnet(v1 - v0), "today": round(float(v0.mean()), 1), "oracle": round(float(orc.mean()), 1),
                        "origin_2025": tnet(v1 - v0, tseas == 2025), "by_origin": {str(s): round(float((v1 - v0)[tseas == s].mean()), 2) for s in LEAGUE_ORIGINS},
                        "choices_changed": sum(pk0[k] != pk1[k] for k in pk0), "choices": len(pk0)}
        out["best_two"][name] = o

    # the cut (R3's method) on corrected p
    L = [dict(r) for r in LR if r["keepable"] and r["s"] in LEAGUE_ORIGINS and (r["s"], r["W"], r["pid"]) in ix]
    l_rows = np.array([ix[(r["s"], r["W"], r["pid"])] for r in L])
    l_pv = np.array([pv_of[r["round"]] for r in L])
    l_g = A["g"][l_rows]
    lkeys = sorted({(r["s"], r["rid"]) for r in L}); lix = {k: i for i, k in enumerate(lkeys)}
    lseas = np.array([k[0] for k in lkeys])
    LW = np.stack([np.bincount(rng.integers(0, len(lkeys), len(lkeys)), minlength=len(lkeys)) for _ in range(B)]).astype(float)
    l_t = np.array([lix[(r["s"], r["rid"])] for r in L])
    l_v, l_c, l_S = (np.array([r[k] for r in L]) for k in ("v_pf", "c_first", "S"))

    def lsum(v, m):
        return np.bincount(l_t[m], v[m], minlength=len(lkeys))

    def lnet(d, mask=None):
        m = np.ones(len(lkeys), bool) if mask is None else mask
        b = (LW[:, m] @ d[m]) / np.maximum(LW[:, m].sum(1), 1e-9)
        se = float(np.std(b))
        return {"net": round(float(d[m].mean()), 2), "se": round(se, 2), "z": round(float(d[m].mean() / se), 2) if se > 0 else None}

    def lp(pp, spread):
        return ndtr((pp - A["rp"][l_rows] - l_pv) / (A["sd"][l_rows] * np.sqrt(1 + spread * (1 - l_g))))
    p_today = lp(A["proj"][l_rows], 0.0)
    assert max(abs(p_today[i] - L[i]["p"]) for i in range(len(L))) < 1e-6
    hold_today = p_today >= 0.25
    v_today = lsum(np.where(hold_today, l_v, l_c) / len(WEEKS), np.ones(len(L), bool))
    insr = a["W"] != END
    w_gen = (a["par"][:, None] - pv[None, :]) > 0
    S_gen = a["par"][:, None] - pv[None, :]

    def cut_block(pp_l, pp_g, spread):
        pl = lp(pp_l, spread)
        pg = ndtr(((pp_g - a["rp"])[:, None] - pv[None, :]) / (a["sd"] * np.sqrt(1 + spread * (1 - a["g"])))[:, None])
        gm = insr[:, None] & (pg >= 0.10) & (pg < 0.50) & w_gen
        gs_, gn_ = csum((S_gen * gm).sum(1), ones), csum(gm.sum(1).astype(float), ones)
        mid = (pl >= 0.10) & (pl < 0.50)
        worth = mid & (l_S > 0)
        ma, md = lsum(l_v, worth), lsum(l_S, worth)
        ck0 = gs_.sum() / gn_.sum() * ma.sum() / md.sum()
        ckb = (Wt @ gs_) / (Wt @ gn_) * (LW @ ma) / np.maximum(LW @ md, 1e-9)
        ca, cn = lsum(l_c, mid), lsum(np.ones(len(L)), mid)
        cs0 = ca.sum() / cn.sum()
        cb = np.clip((LW @ ca) / np.maximum(LW @ cn, 1e-9) / ckb, 0, 1)
        cut = float(min(max(cs0 / ck0, 0), 1))
        grid = {}
        for c in CUT_GRID + [round(cut, 3)]:
            hold = pl >= c
            v = lsum(np.where(hold, l_v, l_c) / len(WEEKS), np.ones(len(L), bool))
            ch = hold != hold_today
            cm_ = np.zeros(len(lkeys), bool); cm_[np.unique(l_t[ch])] = True
            grid[f"{c:g}"] = {**lnet(v - v_today), **{str(s): round(float((v - v_today)[lseas == s].mean()), 2) for s in LEAGUE_ORIGINS},
                              "origin_2025": lnet(v - v_today, lseas == 2025), "targeted": lnet(v - v_today, cm_) if cm_.any() else None,
                              "changed_rows": int(ch.sum()), "held_rows": int(hold.sum())}
        return {"mid_rows": int(mid.sum()), "c_keeper": round(float(ck0), 1), "c_spot": round(float(cs0), 2), "cut": round(cut, 3),
                "boot": [round(float(np.percentile(cb, q)), 3) for q in (2.5, 16, 50, 84, 97.5)], "grid": grid}
    out["cut"] = {"held_today": int(hold_today.sum()), "rows": len(L)}
    for name in ("today_projection", "level", "level_fine", "level_rest", "level_games", "level_shrink", "level_games_shrink"):
        pl_, pg_ = (A["proj"][l_rows], a["proj"]) if name == "today_projection" else (proj_nested(name, l_rows), proj_nested(name, ri))
        out["cut"][name] = {"sd_proj": cut_block(pl_, pg_, 0.0), "spread_on": cut_block(pl_, pg_, SPREAD_C)}

    # this season's bench rows (no outcome yet): possible keepers today and with the derived correction
    now = defaultdict(lambda: [0, 0, 0, 0])
    P26 = {(r["W"], r["pid"]): r for r in P["rows"] if r["s"] == 2026}
    for r in LR:
        x = P26.get((r["W"], r["pid"]))
        if not (r["keepable"] and r["s"] == 2026 and x):
            continue
        rp_ = P["repl_pred"][2026][x["pos"]]
        pj = x["proj"] if x["proj"] >= rp_ else min(x["proj"] + combos[NP["level_rest"][2026]][0], rp_)
        p_a, p_b = K.p_worth(x["proj"] - rp_ - pv_of[r["round"]], x["sd"]), K.p_worth(pj - rp_ - pv_of[r["round"]], x["sd"])
        n_ = now[r["W"]]
        n_[0] += 1; n_[1] += p_a >= 0.25; n_[2] += p_b >= 0.25; n_[3] += p_b >= 0.30
    out["rows_2026"] = {str(W): dict(zip(("bench_rows", "possible_today", "corrected_cut_0.25", "corrected_cut_0.30"), map(int, v))) for W, v in sorted(now.items())}
    (scratch / "kproj.json").write_text(json.dumps(out, indent=1, default=float))
    reg = protocol.Registry(REG)
    for name in fam:
        f = out["families"][name]
        reg.record("kproj", name, {k: f[k] for k in ("pooled_optimum", "boot", "plateau_centre", "nested_picks")} | {"held_out": f["held_out"]["brier"], "held_out_mae": f["held_out"]["mae"]["pooled"], "best_two": out["best_two"][name]["all_weeks"]})
    reg.record("kproj", "fresh_fit", out["fresh_fit"])
    reg.record("kproj", "level_split", {"split": out["level_split"], "paired": {k: v["brier"] for k, v in out["paired"].items()}, "at_shrink_0.5": out["level_cells_at_shrink_0.5"]})
    reg.record("possible_p_kproj", "cut_on_corrected_p", {n: {k: {x: v[k][x] for x in ("cut", "boot", "c_keeper", "c_spot")} | {"policy": v[k]["grid"][f"{v[k]['cut']:g}"]} for k in ("sd_proj", "spread_on")} for n, v in out["cut"].items() if isinstance(v, dict)})
    print("done")


if __name__ == "__main__":
    if sys.argv[1] == "register":
        register()
    else:
        score(Path(sys.argv[2]), Path(sys.argv[3]))
