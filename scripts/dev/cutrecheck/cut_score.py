"""The possible-keeper cut re-checked with the spread, the projection correction and the games fix all on
(reports/research_keeper_cut_recheck.md; owner, 23 Dec 2026: "Re-check cut, then on").

Research only (numpy, scipy). Reads the keeper-bias replay (kprep.pkl) and stage 8's league bench rows
(league_rows.pkl); the games fix is the wired form (carry_score.fit / project: games as a share of his team's games,
penalty 0 from the Week 11 decision on, 0.25 before), refitted strictly before each origin.

    python scripts/dev/cutrecheck/cut_score.py register
    python scripts/dev/cutrecheck/cut_score.py score <kproj scratch> <stage8 scratch> <out scratch>   # -> <out>/cut.json
"""
from __future__ import annotations

import json
import math
import pickle
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "scripts" / "dev" / "carrygames")]

import keepers as K  # noqa: E402
import protocol  # noqa: E402
import carry_score as CS  # noqa: E402

REG = ROOT / "reports" / "registry" / "keeper_cut_recheck.jsonl"
ORIGINS, LEAGUE_ORIGINS, WEEKS, END = CS.ORIGINS, CS.LEAGUE_ORIGINS, CS.WEEKS, CS.END
POS = CS.POS
CUT_GRID = [0.05, 0.10, 0.15, 0.20, 0.23, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50, 0.60]
REST_B = CS.REST_B
B_ON, SPREAD, CUT_ON, CUT_REF = 12.5, 2.0, 0.35, 0.25
LATE, EARLY = ("team", 0.0, 4, False, False, None), ("team", 0.25, 4, False, False, None)
B = 1000


def register():
    r = protocol.Registry(REG)
    if ("possible_p_carry", "cut_035_games_on") in r._reg:
        print("already registered"); return
    common = ("The keeper-bias replay (kprep.pkl: origins 2022-25, outcomes 2023-26, decision weeks 5, 8, 11, 14 and the season's end, "
              "strict refits) and stage 8's league bench rows (keepable, origins 2023-25, 36 team-seasons). Chance = p_worth on the "
              "corrected projection (keepers.kproj: +12.5 under replacement, capped at replacement) at sd x sqrt(1 + 2 x (1 - season "
              "played)) (DERIVED_R3). Games fix = the wired form (games / his team's games; ridge 0 from the Week 11 decision on, 0.25 "
              "at Weeks 5 and 8; floor 4), carryover rows refitted before each origin with its own residual SD, prospect rows unchanged. ")
    r.register("possible_p_carry", "cut_035_games_on", primary=True, spec=common + (
        "PRIMARY: POSSIBLE_P 0.35 with all three on. Legs, the same as research_keeper_proj_bias.md section 5: (1) bench-row hold "
        "policy, net points a team-season against the reference rule (raw projection, sd_proj, cut 0.25): pooled, the 2025 origin, "
        "and the team-seasons with a changed row, bootstrap over team-seasons; (2) Brier of 'worth keeping' (rounds 2-13) of the "
        "three-on chance against the reference chance: pooled held-out origins 2023-25, bootstrap over player-seasons. 0.35 passes "
        "when every leg's z >= -1. If it passes, DERIVED_CARRY goes on with 0.35; if not, the cut that passes is reported and the "
        "switch stays off."))
    r.register("possible_p_carry", "vs_served", primary=False, spec=common + (
        "The same legs against the rule the branch serves without the games fix (spread + correction, cut 0.35), and the Brier "
        "against that chance (pooled, 2025 origin, rows whose reference chance is 0.10-0.50): what the games fix itself does."))
    r.register("possible_p_carry", "cut_derived", primary=False, spec=common + (
        "The cut re-derived with all three on: cut* = C_spot / C_keeper (R3's method) with bootstrap intervals; nested by origin "
        "(2024 at 2023's cut*, 2025 at 2023-24's), the policy grid " + str(CUT_GRID) + "'s pooled optimum and its plateau (cuts "
        "within 1 paired SE of the best). Reported; only the primary decides."))
    r.register("possible_p_carry", "rest_b_games_on", primary=False, spec=common + (
        "KPROJ_REST_B re-read with the games fix on: pooled Brier optimum over " + str(REST_B) + " at sd_proj and with the spread, "
        "bootstrap 68%, nested by origin; and the policy legs at 0.35 with each origin at its nested level. 12.5 stays unless it is "
        "outside the 68% interval."))
    r.register("possible_p_carry", "contender_p", primary=False, spec=(
        "CONTENDER_P 0.25 (stash_odds' p_in: share of draws in his team's best two) reads the option's draws at sd_proj, not "
        "p_worth or the cut: a code reading that the games fix changes its inputs (projection, SD) but not its meaning; no fit."))
    print("registered", REG)


def score(kscratch: Path, s8: Path, scratch: Path):
    import numpy as np
    from scipy.special import ndtr
    rng = np.random.default_rng(47)
    P = pickle.load(open(kscratch / "kprep.pkl", "rb"))
    LR = pickle.load(open(s8 / "league_rows.pkl", "rb"))
    params = K.load_params()
    pv = np.array([K.pick_value((rd - 1) * 12 + 6.5, params)[0] for rd in range(2, 14)])
    pv_of = {rd: K.pick_value((rd - 1) * 12 + 6.5, params)[0] for rd in range(1, 20)}
    R = [r for r in P["rows"] if r["s"] in ORIGINS and r["y"] is not None]
    ix = {(r["s"], r["W"], r["pid"]): i for i, r in enumerate(R)}
    A = {k: np.array([r[k] for r in R]) for k in ("s", "W", "pos", "model", "proj", "sd", "y", "games")}
    tg = np.array([float(r["tg"] or 17) for r in R])
    A["g"] = np.where(A["W"] == END, 1.0, (A["W"] - 1) / 17.0)
    A["rp"] = np.array([P["repl_pred"][r["s"]][r["pos"]] for r in R])
    A["par"] = np.maximum(A["y"] - np.array([P["repl"][r["s"] + 1][r["pos"]] for r in R]), 0.0)
    rel = np.array([r["games"] >= 1 and K.carry_ppg(r["ppg"], r["games"]) >= K.RELEVANT_PPG[r["pos"]] for r in R])
    carry = A["model"] == "carryover"
    early = np.isin(A["W"], [5, 8])
    N = len(R)
    cl = np.array([f"{r['s']}:{r['pid']}" for r in R])
    ids, inv = np.unique(cl, return_inverse=True)
    C = len(ids)
    Wt = np.stack([np.bincount(rng.integers(0, C, C), minlength=C) for _ in range(B)]).astype(float)
    train = P["train"]

    # the games fix, refitted before each origin
    ppg_, sdg = A["proj"].copy(), A["sd"].copy()
    fits = {(f, s): CS.fit(train, s, f, POS) for f in (LATE, EARLY, CS.CONTROL) for s in ORIGINS + [2026]}
    chk = A["proj"].copy()
    for i in np.where(carry)[0]:
        r = R[i]
        f = EARLY if early[i] else LATE
        m = fits[(f, r["s"])][r["pos"]]
        ppg_[i], sdg[i] = CS.project(m, r["pos"], r["ppg"], r["games"], r["age"], tg[i], f), m["sd"]
        chk[i] = CS.project(fits[(CS.CONTROL, r["s"])][r["pos"]], r["pos"], r["ppg"], r["games"], r["age"], tg[i], CS.CONTROL)
    assert np.abs(chk - A["proj"]).max() < 1e-6, "the control must reproduce the replay"

    def kp(pp, b=B_ON, rows=slice(None)):
        rp = A["rp"][rows]
        return np.where(pp >= rp, pp, np.minimum(pp + b, rp))

    def sdw(sd, spread, rows=slice(None)):
        return sd * np.sqrt(1 + spread * (1 - A["g"][rows]))

    worth_g = (A["par"][:, None] - pv[None, :]) > 0
    S_gen = A["par"][:, None] - pv[None, :]

    def pgen(pp, sd, spread):
        return ndtr(((pp - A["rp"])[:, None] - pv[None, :]) / sdw(sd, spread)[:, None])

    def csum(v, mask):
        return np.bincount(inv[mask], v[mask], minlength=C)

    def stat(la, lb, mask, wts=None):
        """Paired loss la - lb (row x round, or row); z > 0 = la better."""
        mask = mask & rel
        w = np.ones_like(la) if wts is None else wts.astype(float)
        d = csum(((la - lb) * w).sum(1), mask); n = csum(w.sum(1), mask)
        bt, bn = Wt @ d, Wt @ n
        bb = bt[bn > 0] / bn[bn > 0]
        se = float(np.std(bb)); est = float(d.sum() / max(n.sum(), 1))
        return {"n": int(mask.sum()), "a": round(float((csum((la * w).sum(1), mask)).sum() / max(n.sum(), 1)), 5),
                "b": round(float((csum((lb * w).sum(1), mask)).sum() / max(n.sum(), 1)), 5),
                "d": round(est, 5), "se": round(se, 5), "z": round(-est / se, 2) if se > 0 else None}

    p_ref = pgen(A["proj"], A["sd"], 0.0)
    p_srv = pgen(kp(A["proj"]), A["sd"], SPREAD)
    p_new = pgen(kp(ppg_), sdg, SPREAD)
    br = lambda p: (p - worth_g) ** 2
    ho = A["s"] >= 2023
    mid = (p_ref >= 0.10) & (p_ref < 0.50)
    out = {"rows": int(rel.sum()), "player_seasons": C, "carryover_rows": int((rel & carry).sum())}
    out["brier"] = {}
    for nm, pb in (("vs_reference", p_ref), ("vs_served", p_srv)):
        out["brier"][nm] = {"pooled": stat(br(p_new), br(pb), ho), "origin_2025": stat(br(p_new), br(pb), A["s"] == 2025),
                            "targeted_p_0.10_0.50": stat(br(p_new), br(pb), ho, mid), "in_season": stat(br(p_new), br(pb), ho & (A["W"] != END)),
                            "end": stat(br(p_new), br(pb), ho & (A["W"] == END)),
                            "by_origin": {str(s): stat(br(p_new), br(pb), A["s"] == s)["z"] for s in ORIGINS}}
    # calibration slope of worth on the chance, in season
    def slope(p, m):
        x, y = p[m & rel].ravel(), worth_g[m & rel].ravel().astype(float)
        return round(float(np.cov(x, y)[0, 1] / np.var(x, ddof=1)), 3)
    out["slope"] = {nm: {"in_season": slope(p, ho & (A["W"] != END)), "all": slope(p, ho)} for nm, p in (("reference", p_ref), ("served", p_srv), ("games_on", p_new))}

    # ------------------------------------------------------------ the league's bench rows
    L = [dict(r) for r in LR if r["keepable"] and r["s"] in LEAGUE_ORIGINS and (r["s"], r["W"], r["pid"]) in ix]
    lr = np.array([ix[(r["s"], r["W"], r["pid"])] for r in L])
    l_pv = np.array([pv_of[r["round"]] for r in L])
    lkeys = sorted({(r["s"], r["rid"]) for r in L}); lix = {k: i for i, k in enumerate(lkeys)}
    lseas = np.array([k[0] for k in lkeys])
    LW = np.stack([np.bincount(rng.integers(0, len(lkeys), len(lkeys)), minlength=len(lkeys)) for _ in range(B)]).astype(float)
    l_t = np.array([lix[(r["s"], r["rid"])] for r in L])
    l_s = np.array([r["s"] for r in L])
    l_v, l_c, l_S = (np.array([r[k] for r in L]) for k in ("v_pf", "c_first", "S"))
    allr = np.ones(len(L), bool)

    def lsum(v, m):
        return np.bincount(l_t[m], v[m], minlength=len(lkeys))

    def lnet(d, mask=None):
        m = np.ones(len(lkeys), bool) if mask is None else mask
        if not m.any():
            return None
        b = (LW[:, m] @ d[m]) / np.maximum(LW[:, m].sum(1), 1e-9)
        se = float(np.std(b))
        return {"net": round(float(d[m].mean()), 2), "se": round(se, 2), "z": round(float(d[m].mean() / se), 2) if se > 0 else None, "team_seasons": int(m.sum())}

    def lp(pp, sd, spread, b=B_ON):
        ppc = pp[lr] if b is None else kp(pp[lr], b, lr)
        return ndtr((ppc - A["rp"][lr] - l_pv) / sdw(sd[lr], spread, lr))

    pl_ref = lp(A["proj"], A["sd"], 0.0, None)
    assert max(abs(pl_ref[i] - L[i]["p"]) for i in range(len(L))) < 1e-6
    pl_srv = lp(A["proj"], A["sd"], SPREAD)
    pl_new = lp(ppg_, sdg, SPREAD)

    def value(hold):
        return lsum(np.where(hold, l_v, l_c) / len(WEEKS), allr)
    v_ref, v_srv = value(pl_ref >= CUT_REF), value(pl_srv >= CUT_ON)

    def policy(pl, c, base_hold, base_v):
        hold = pl >= c
        v = value(hold)
        ch = hold != base_hold
        cm = np.zeros(len(lkeys), bool); cm[np.unique(l_t[ch])] = True
        return {**lnet(v - base_v), "by_origin": {str(s): round(float((v - base_v)[lseas == s].mean()), 2) for s in LEAGUE_ORIGINS},
                "origin_2025": lnet(v - base_v, lseas == 2025), "changed": lnet(v - base_v, cm),
                "changed_rows": int(ch.sum()), "held_rows": int(hold.sum())}

    def cut_star(pl, pg, sd, rows_l=allr, rows_g=None):
        rows_g = np.ones(N, bool) if rows_g is None else rows_g
        gm = ((A["W"] != END) & rel & rows_g)[:, None] & (pg >= 0.10) & (pg < 0.50) & worth_g
        gs_, gn_ = csum((S_gen * gm).sum(1), rel), csum(gm.sum(1).astype(float), rel)
        midl = (pl >= 0.10) & (pl < 0.50) & rows_l
        w = midl & (l_S > 0)
        ma, md = lsum(l_v, w), lsum(l_S, w)
        ck0 = gs_.sum() / max(gn_.sum(), 1e-9) * ma.sum() / max(md.sum(), 1e-9)
        ca, cn = lsum(l_c, midl), lsum(np.ones(len(L)), midl)
        cs0 = ca.sum() / max(cn.sum(), 1e-9)
        ckb = (Wt @ gs_) / np.maximum(Wt @ gn_, 1e-9) * (LW @ ma) / np.maximum(LW @ md, 1e-9)
        cb = np.clip((LW @ ca) / np.maximum(LW @ cn, 1e-9) / np.maximum(ckb, 1e-9), 0, 1)
        return {"cut": round(float(min(max(cs0 / ck0, 0), 1)), 3) if ck0 > 0 else None, "c_keeper": round(float(ck0), 1), "c_spot": round(float(cs0), 2),
                "mid_rows": int(midl.sum()), "boot": [round(float(np.percentile(cb, q)), 3) for q in (2.5, 16, 50, 84, 97.5)]}

    out["league"] = {"rows": len(L), "team_seasons": len(lkeys), "held_reference": int((pl_ref >= CUT_REF).sum()), "held_served": int((pl_srv >= CUT_ON).sum())}
    out["policy"] = {"served_vs_reference": policy(pl_srv, CUT_ON, pl_ref >= CUT_REF, v_ref),
                     "games_on": {f"{c:g}": {"vs_reference": policy(pl_new, c, pl_ref >= CUT_REF, v_ref), "vs_served": policy(pl_new, c, pl_srv >= CUT_ON, v_srv)} for c in CUT_GRID}}
    # the pooled optimum, its plateau and the nested picks
    V = np.stack([value(pl_new >= c) for c in CUT_GRID])
    mean = V.mean(1); kb = int(np.argmax(mean))
    bm = (V @ LW.T) / LW.sum(1)[None, :]
    se_vs = np.std(bm - bm[kb][None, :], axis=1)
    out["grid"] = {"pooled_optimum": CUT_GRID[kb], "plateau": [CUT_GRID[i] for i in range(len(CUT_GRID)) if mean[kb] - mean[i] <= se_vs[i] + 1e-12],
                   "boot_pick": [float(np.percentile(np.array(CUT_GRID)[np.argmax(bm, axis=0)], q)) for q in (2.5, 16, 50, 84, 97.5)],
                   "nested": {str(s): CUT_GRID[int(np.argmax(V[:, np.isin(lseas, t_)].mean(1)))] for s, t_ in ((2024, [2023]), (2025, [2023, 2024]), (2026, LEAGUE_ORIGINS))},
                   "z_035_vs_best": round(float((mean[CUT_GRID.index(0.35)] - mean[kb]) / se_vs[CUT_GRID.index(0.35)]), 2) if se_vs[CUT_GRID.index(0.35)] > 0 else 0.0}
    out["cut_star"] = {"games_on": cut_star(pl_new, p_new, sdg), "served": cut_star(pl_srv, p_srv, A["sd"]),
                       "nested": {str(s): cut_star(pl_new, p_new, sdg, np.isin(l_s, t_), np.isin(A["s"], t_))["cut"] for s, t_ in ((2024, [2023]), (2025, [2023, 2024]), (2026, LEAGUE_ORIGINS))}}
    hold_n = np.zeros(len(L), bool)
    for s in (2024, 2025):
        c = out["cut_star"]["nested"][str(s)]
        hold_n[l_s == s] = pl_new[l_s == s] >= (c if c is not None else CUT_ON)
    hold_n[l_s == 2023] = (pl_ref >= CUT_REF)[l_s == 2023]
    vn = value(hold_n)
    out["cut_star"]["nested_policy_2024_25"] = {"vs_reference": lnet(vn - v_ref, lseas >= 2024), "origin_2025": lnet(vn - v_ref, lseas == 2025)}

    # ------------------------------------------------------------ KPROJ_REST_B with the games fix on
    def rest_b(pp, sd, spread):
        Lb = np.stack([((ndtr(((kp(pp, b) - A["rp"])[:, None] - pv[None, :]) / sdw(sd, spread)[:, None]) - worth_g) ** 2).mean(1) for b in REST_B])
        mean_ = Lb[:, rel].mean(1); k = int(np.argmin(np.round(mean_, 9)))
        tot = np.stack([csum(Lb[i], rel) for i in range(len(REST_B))]) @ Wt.T
        pk = np.array(REST_B)[np.argmin(tot, axis=0)]
        mb = tot / (Wt @ csum(np.ones(N), rel))[None, :]
        sev = np.std(mb - mb[k][None, :], axis=1)
        return {"optimum": REST_B[k], "boot": [float(np.percentile(pk, q)) for q in (2.5, 16, 50, 84, 97.5)],
                "plateau": [REST_B[i] for i in range(len(REST_B)) if mean_[i] - mean_[k] <= sev[i] + 1e-12],
                "nested": {str(s): REST_B[int(np.argmin(Lb[:, rel & np.isin(A["s"], t_)].mean(1)))] for s, t_ in ((2023, [2022]), (2024, [2022, 2023]), (2025, [2022, 2023, 2024]), (2026, ORIGINS))},
                "brier_12.5_less_optimum": round(float(mean_[REST_B.index(12.5)] - mean_[k]), 5), "se": round(float(sev[REST_B.index(12.5)]), 5)}
    out["rest_b"] = {"games_off_sd_proj": rest_b(A["proj"], A["sd"], 0.0), "games_on_sd_proj": rest_b(ppg_, sdg, 0.0),
                     "games_off_spread": rest_b(A["proj"], A["sd"], SPREAD), "games_on_spread": rest_b(ppg_, sdg, SPREAD)}
    nb = out["rest_b"]["games_on_sd_proj"]["nested"]
    pl_nb = pl_new.copy()
    for s in LEAGUE_ORIGINS:
        m = l_s == s
        pl_nb[m] = ndtr((kp(ppg_[lr[m]], nb[str(s)], lr[m]) - A["rp"][lr[m]] - l_pv[m]) / sdw(sdg[lr[m]], SPREAD, lr[m]))
    out["rest_b"]["policy_035_nested_level"] = {"vs_reference": policy(pl_nb, CUT_ON, pl_ref >= CUT_REF, v_ref), "vs_served": policy(pl_nb, CUT_ON, pl_srv >= CUT_ON, v_srv)}

    # ------------------------------------------------------------ this season's bench rows (no outcome yet)
    now = {}
    P26 = {(r["W"], r["pid"]): r for r in P["rows"] if r["s"] == 2026}
    for r in LR:
        x = P26.get((r["W"], r["pid"]))
        if not (r["keepable"] and r["s"] == 2026 and x):
            continue
        rp_ = P["repl_pred"][2026][x["pos"]]
        g = 1.0 if x["W"] == END else (x["W"] - 1) / 17.0
        pj, sd_ = x["proj"], x["sd"]
        if x["model"] == "carryover":
            f = EARLY if x["W"] in (5, 8) else LATE
            m = fits[(f, 2026)][x["pos"]]
            pj, sd_ = CS.project(m, x["pos"], x["ppg"], x["games"], x["age"], float(x["tg"] or 17), f), m["sd"]
        c0 = lambda p: p if p >= rp_ else min(p + B_ON, rp_)
        sp_ = math.sqrt(1 + SPREAD * (1 - g))
        pa = K.p_worth(x["proj"] - rp_ - pv_of[r["round"]], x["sd"])
        pb = K.p_worth(c0(x["proj"]) - rp_ - pv_of[r["round"]], x["sd"] * sp_)
        pc = K.p_worth(c0(pj) - rp_ - pv_of[r["round"]], sd_ * sp_)
        n_ = now.setdefault(r["W"], [0, 0, 0, 0, 0, 0])
        n_[0] += 1; n_[1] += pa >= 0.25; n_[2] += pb >= 0.35; n_[3] += pc >= 0.35; n_[4] += (pb >= 0.35) and not (pc >= 0.35); n_[5] += (pc >= 0.35) and not (pb >= 0.35)
    out["rows_2026"] = {str(W): dict(zip(("bench_rows", "reference_0.25", "served_0.35", "games_on_0.35", "left", "joined"), map(int, v))) for W, v in sorted(now.items())}

    scratch.mkdir(parents=True, exist_ok=True)
    (scratch / "cut.json").write_text(json.dumps(out, indent=1, default=float))
    reg = protocol.Registry(REG)
    g35 = out["policy"]["games_on"]["0.35"]
    reg.record("possible_p_carry", "cut_035_games_on", {"policy": g35["vs_reference"], "brier": out["brier"]["vs_reference"]})
    reg.record("possible_p_carry", "vs_served", {"policy": g35["vs_served"], "brier": out["brier"]["vs_served"]})
    reg.record("possible_p_carry", "cut_derived", {"cut_star": out["cut_star"], "grid": out["grid"]})
    reg.record("possible_p_carry", "rest_b_games_on", out["rest_b"])
    reg.record("possible_p_carry", "contender_p", {"reading": "stash_odds draws at sd_proj; no p_worth, no cut"})
    print("done")


if __name__ == "__main__":
    if sys.argv[1] == "register":
        register()
    else:
        score(Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4]))
