"""The carryover's games handling re-derived (reports/research_carry_games.md).

Research only (numpy, scipy). Reads the keeper-bias replay (scripts/dev/kproj/kproj_prep.py -> kprep.pkl): the same
rows, strict refits and outcomes. Every form refits the carryover on the pairs before each origin and projects the
carryover rows again; prospect rows keep their projection.

    python scripts/dev/carrygames/carry_score.py register
    python scripts/dev/carrygames/carry_score.py score <kproj scratch> <out scratch>     # -> <out>/carry.json
    python scripts/dev/carrygames/carry_score.py params <kproj scratch> 0 0.25             # -> data/keepers_carry_params.json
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

REG = ROOT / "reports" / "registry" / "keeper_carry_games.jsonl"
OUT_PARAMS = ROOT / "data" / "keepers_carry_params.json"
ORIGINS, LEAGUE_ORIGINS, WEEKS, END = [2022, 2023, 2024, 2025], [2023, 2024, 2025], [5, 8, 11, 14], 99
POS = ("QB", "RB", "WR", "TE")
LAM = [0.0, 0.004, 0.008, 0.015, 0.03, 0.06, 0.125, 0.25, 0.5, 1.0, 2.0, 4.0, 16.0, 1e6]   # ridge on the games term (x sum of weights); today 0.5
FLOOR = list(range(1, 13))                                                    # carry_ppg's floor in games; today 4
FSHARE = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]              # the floor as a share of his team's games
REST_B = [1.25 * i for i in range(25)]                                        # the correction's level under replacement: 0 .. 30
KPROJ_B = 12.5
B = 1000
FULL_SEASON = 17
CONTROL = ("raw", 0.5, 4, False, False, None)     # (share kind, lam, floor, shared games term, ppg x share term, floor share)


def register():
    r = protocol.Registry(REG)
    common = ("The keeper-bias replay (kprep.pkl: origins 2022-25, outcomes 2023-26, decision weeks 5, 8, 11, 14 and the season's "
              "end, strict refits; QB/RB/WR/TE at or above RELEVANT_PPG on today's carry_ppg with a game; the same rows for every "
              "form). Each form refits keepers_fit.fit_carryover's ridge regression on the pairs before the origin and projects the "
              "carryover rows again with its own residual SD; prospect rows unchanged. The value is picked on next-season points MAE "
              "(a model input: protocol section 4); beside it the Brier of 'worth keeping' (rounds 2-13) and the league's best-two "
              "choice (36 team-seasons), each with the projection correction (keepers.kproj at 12.5 under replacement) off and on. "
              "Three readings: nested by origin (2023 at 2022's pick, 2024 at 2022-23's, 2025 at 2022-24's; 2022-25's pick is the "
              "one proposed), pooled optimum with a bootstrap over player-seasons, plateau centre. Sound path: MAE z pooled "
              "(origins 2023-25, held out), on the 2025 origin (2026 outcomes) and on the targeted rows (played under 80% of his "
              "team's games) all >= -1, and the Brier pooled >= -1, with the correction off and on. Control: today's form scores 0. ")
    for v, spec, prim in (
        ("b_team_share", "The games term reads games / his team's games (so far in season; the season's length in the fit: 16 in "
         "2020, 17 after) in place of min(games, 17) / 17, and its ridge penalty is a grid " + str(LAM) + " x the weights' sum "
         "(today 0.5; 1e6 = no games term). PRIMARY.", True),
        ("b_raw_count", "Today's min(games, 17) / 17 with the same penalty grid: separates the share from the penalty.", False),
        ("c_floor", "carry_ppg's floor as a grid " + str(FLOOR) + " games (today 4), today's fit; the fit reads the same floored points a game.", False),
        ("c_floor_share", "The floor as a share of his team's games so far, grid " + str(FSHARE) + ": points / max(games, f x team games).", False),
        ("bc_joint", "b_team_share's penalty grid x c_floor's floor grid, jointly.", False),
        ("d_shared", "One games coefficient shared by QB/RB/WR/TE (position intercept, points a game and age their own), penalty "
         "grid as b; against b's per-position term. A position keeps its own coefficient only if it is over 2 SE (bootstrap of "
         "the pairs) from the shared one.", False),
        ("bx_product", "b_team_share plus points a game x share (penalty lam / 100): missed games cost in proportion to his level.", False)):
        if ("carry_games", v) not in r._reg:
            r.register("carry_games", v, spec=common + spec, primary=prim)
    for v, spec in (("b_missed", "REGISTERED AFTER THE FIRST SCORES, from the cell test: b_team_share's penalty optimum differs by decision "
                     "week (before Week 5: no games term, z +3.0 from pooled; Week 14 and the season's end: no penalty, z -2.3 / -2.4), "
                     "because 3 of 4 team games reads like 13 of 17. Form: share = 1 - (his team's games so far - his games) / 17, the "
                     "full-season share if he plays the rest; the same as b at the season's end and in the fit (2020: / 16). Penalty grid as b. "
                     "Not the first registration, so not the primary: it replaces b only if it beats it paired (pooled MAE z >= 1) and "
                     "the decision-week cells no longer differ by 2 SE."),
                    ("bm_joint", "b_missed's penalty grid x the floor grid, jointly (as bc_joint)."),
                    ("b_split", "REGISTERED AFTER THE SECOND SCORES: b_missed did not remove the decision-week difference, so the cell rule's "
                     "own test: b_team_share with one penalty for the early weeks (decisions before Weeks 5 and 8) and one for the rest "
                     "(Weeks 11, 14, the season's end), each picked walk-forward. Kept only if it beats the single penalty paired "
                     "(pooled MAE z >= 1); else one value.")):
        if ("carry_games", v) not in r._reg:
            r.register("carry_games", v, spec=common + spec, primary=False)
    if ("carry_games_kproj", "rest_b_after") not in r._reg:
        r.register("carry_games_kproj", "rest_b_after", primary=True, spec="The correction's level under replacement re-derived on "
                   "the derived carryover form: pooled Brier optimum over " + str(REST_B) + ", bootstrap over player-seasons, against "
                   "today's 12.5. Overlap: does the level shrink once the games term is right?")
    print("registered")


def season_len(train):
    sl = defaultdict(int)
    for r in train:
        sl[r["season"]] = max(sl[r["season"]], min(r["games"], 17))
    return dict(sl)


def ppg_c(ppg, games, tgames, form):
    """Points a game the carryover reads under a form: season points / max(games, floor)."""
    _, _, floor, _, _, fshare = form
    fl = fshare * tgames if fshare is not None else floor
    return ppg * games / fl if 0 < games < fl else ppg


def share_of(games, tgames, form):
    if form[0] == "raw":
        return min(games, 17) / 17
    if form[0] == "missed":            # 1 - games missed so far / a full season: the full-season share if he plays the rest
        full = max(FULL_SEASON, tgames)
        return min(1.0, max(0.0, 1.0 - (min(tgames, full) - games) / full)) if tgames > 0 else 1.0
    return min(1.0, games / max(tgames, 1.0))


def fit(train, target_before, form, positions=K.POSITIONS, weights=None):
    """keepers_fit.fit_carryover under a form. Returns {pos: {alpha, beta, gamma_age, delta_games, (eta), sd, n}}."""
    import numpy as np
    kind, lam, floor, shared, prod, fshare = form
    sl = season_len(train)
    blocks = {}
    for pos in positions:
        idx = [i for i, r in enumerate(train) if r["pos"] == pos and r["target"] < target_before]
        if len(idx) < 20:
            continue
        rs = [train[i] for i in idx]
        latest = max(r["target"] for r in rs)
        cnt = defaultdict(int)
        for r in rs:
            cnt[r["target"]] += 1
        w = np.array([K.season_share(r["target"], latest + 1) / cnt[r["target"]] for r in rs])
        if weights is not None:
            w = w * weights[idx]
        X = np.array([[1.0, ppg_c(r["ppg"], r["games"], sl[r["season"]], form), (r["age"] or 27.0) - 27.0,
                       share_of(r["games"], sl[r["season"]], form)] for r in rs])
        if pos in ("K", "DEF"):
            X[:, 2] = 0.0
        if prod:
            X = np.column_stack([X, X[:, 1] * X[:, 3]])
        blocks[pos] = (X, np.array([r["y"] for r in rs]), w)
    out = {}
    sh = [p for p in POS if p in blocks] if shared else []
    if sh:
        n = sum(len(blocks[p][1]) for p in sh)
        Xj = np.zeros((n, 3 * len(sh) + 1)); yj = np.zeros(n); wj = np.zeros(n); pen = np.zeros(3 * len(sh) + 1); o = 0
        for j, p in enumerate(sh):
            X, y, w = blocks[p]
            Xj[o:o + len(y), 3 * j:3 * j + 3] = X[:, :3]; Xj[o:o + len(y), -1] = X[:, 3]
            yj[o:o + len(y)], wj[o:o + len(y)] = y, w
            pen[3 * j + 2] = 0.5 * w.sum(); o += len(y)
        pen[-1] = lam * wj.sum()
        beta = np.linalg.solve(Xj.T @ (Xj * wj[:, None]) + np.diag(pen), Xj.T @ (wj * yj))
        for j, p in enumerate(sh):
            X, y, w = blocks[p]
            bb = np.array([*beta[3 * j:3 * j + 3], beta[-1]])
            res = y - X[:, :4] @ bb
            out[p] = {"alpha": round(float(bb[0]), 3), "beta": round(float(bb[1]), 4), "gamma_age": round(float(bb[2]), 4),
                      "delta_games": round(float(bb[3]), 3), "sd": round(float(np.sqrt(np.sum(w * res ** 2) / w.sum())), 2), "n": len(y)}
    for pos, (X, y, w) in blocks.items():
        if pos in out:
            continue
        pen = [0.0, 0.0, 0.5, lam] + ([lam / 100.0] if prod else [])
        beta = np.linalg.solve(X.T @ (X * w[:, None]) + np.diag(pen) * w.sum(), X.T @ (w * y))
        res = y - X @ beta
        out[pos] = {"alpha": round(float(beta[0]), 3), "beta": round(float(beta[1]), 4), "gamma_age": round(float(beta[2]), 4),
                    "delta_games": round(float(beta[3]), 3), "sd": round(float(np.sqrt(np.sum(w * res ** 2) / w.sum())), 2), "n": len(y)}
        if prod:
            out[pos]["eta"] = round(float(beta[4]), 4)
    return out


def project(m, pos, ppg, games, age, tgames, form):
    x = ppg_c(ppg, games, tgames, form)
    a = 0.0 if age is None else age - 27.0
    sh = share_of(games, tgames, form)
    return max(m["alpha"] + m["beta"] * x + m["gamma_age"] * a + m["delta_games"] * sh + m.get("eta", 0.0) * x * sh, 0.0)


def score(kscratch: Path, scratch: Path):
    import numpy as np
    from scipy.special import ndtr
    rng = np.random.default_rng(43)
    P = pickle.load(open(kscratch / "kprep.pkl", "rb"))
    params = K.load_params()
    pv = np.array([K.pick_value((rd - 1) * 12 + 6.5, params)[0] for rd in range(2, 14)])
    pv_of = {rd: K.pick_value((rd - 1) * 12 + 6.5, params)[0] for rd in range(1, 20)}
    R = [r for r in P["rows"] if r["s"] in ORIGINS and r["y"] is not None]
    ix = {(r["s"], r["W"], r["pid"]): i for i, r in enumerate(R)}
    A = {k: np.array([r[k] for r in R]) for k in ("s", "W", "pos", "model", "proj", "sd", "y", "games")}
    tg = np.array([float(r["tg"] or 17) for r in R])
    A["gs"] = np.minimum(1.0, A["games"] / np.maximum(tg, 1.0))
    A["rp"] = np.array([P["repl_pred"][r["s"]][r["pos"]] for r in R])
    A["par"] = np.maximum(A["y"] - np.array([P["repl"][r["s"] + 1][r["pos"]] for r in R]), 0.0)
    rel = np.array([r["games"] >= 1 and K.carry_ppg(r["ppg"], r["games"]) >= K.RELEVANT_PPG[r["pos"]] for r in R])
    carry = A["model"] == "carryover"
    N = len(R)
    cl = np.array([f"{r['s']}:{r['pid']}" for r in R])
    ids, inv = np.unique(cl, return_inverse=True)
    C = len(ids)
    Wt = np.stack([np.bincount(rng.integers(0, C, C), minlength=C) for _ in range(B)]).astype(float)
    train = P["train"]
    print("season lengths", season_len(train), "rows", N, "rel", int(rel.sum()), "carryover rel", int((rel & carry).sum()), flush=True)

    fits = {}

    def proj_of(form):
        """(projection, sd) for every row of R under a form; prospect rows as they were."""
        pp, sd = A["proj"].copy(), A["sd"].copy()
        for s in ORIGINS:
            m = fits.setdefault((form, s), fit(train, s, form, POS))
            for i in np.where(carry & (A["s"] == s))[0]:
                r = R[i]
                pp[i] = project(m[r["pos"]], r["pos"], r["ppg"], r["games"], r["age"], tg[i], form)
                sd[i] = m[r["pos"]]["sd"]
        return pp, sd

    def kp(pp, b=KPROJ_B):
        return np.where(pp >= A["rp"], pp, np.minimum(pp + b, A["rp"]))

    def losses(pp, sd):
        m = (pp - A["rp"])[:, None] - pv[None, :]
        S = A["par"][:, None] - pv[None, :]
        return {"mae": np.abs(A["y"] - pp), "se": (A["y"] - pp) ** 2, "brier": ((ndtr(m / sd[:, None]) - (S > 0)) ** 2).mean(1)}

    def csum(v, mask):
        return np.bincount(inv[mask], v[mask], minlength=C)

    def stat(la, lb, mask):
        mask = mask & rel
        d, n = csum(la - lb, mask), csum(np.ones(N), mask)
        bt, bn = Wt @ d, Wt @ n
        bb = bt[bn > 0] / bn[bn > 0]
        se = float(np.std(bb)); est = float(d.sum() / max(n.sum(), 1))
        return {"n": int(mask.sum()), "d": round(est, 5), "se": round(se, 5), "z": round(-est / se, 2) if se > 0 else None}

    pp0, sd0 = proj_of(CONTROL)
    assert np.abs(pp0 - A["proj"]).max() < 1e-6 and np.abs(sd0 - A["sd"]).max() < 1e-6, "the control must reproduce the replay"
    fam = {"b_team_share": [("team", l, 4, False, False, None) for l in LAM],
           "b_raw_count": [("raw", l, 4, False, False, None) for l in LAM],
           "c_floor": [("raw", 0.5, f, False, False, None) for f in FLOOR],
           "c_floor_share": [("raw", 0.5, 4, False, False, f) for f in FSHARE],
           "bc_joint": [("team", l, f, False, False, None) for l in LAM for f in FLOOR],
           "b_missed": [("missed", l, 4, False, False, None) for l in LAM],
           "bm_joint": [("missed", l, f, False, False, None) for l in LAM for f in FLOOR],
           "d_shared": [("team", l, 4, True, False, None) for l in LAM],
           "bx_product": [("team", l, 4, False, True, None) for l in LAM]}
    combos = [CONTROL] + sorted({c for v in fam.values() for c in v if c != CONTROL}, key=str)
    ci = {c: k for k, c in enumerate(combos)}
    PP = np.zeros((len(combos), N)); SD = np.zeros((len(combos), N))
    Ls = {(ob, on): np.zeros((len(combos), N)) for ob in ("mae", "se", "brier") for on in (False, True)}
    for k, c in enumerate(combos):
        PP[k], SD[k] = proj_of(c)
        for on in (False, True):
            l = losses(kp(PP[k]) if on else PP[k], SD[k])
            for ob in l:
                Ls[(ob, on)][k] = l[ob]
    print("combos", len(combos), flush=True)
    ones = np.ones(N, bool)
    ho = A["s"] >= 2023
    targ = A["gs"] < 0.8
    endm = A["W"] == END
    cells = {"all": ones, "end": endm, "in_season": ~endm, **{p: A["pos"] == p for p in POS},
             "share_under_0.5": A["gs"] < 0.5, "share_0.5_0.8": (A["gs"] >= 0.5) & (A["gs"] < 0.8), "share_0.8_plus": A["gs"] >= 0.8,
             "end_share_under_0.5": endm & (A["gs"] < 0.5), "end_share_0.5_0.8": endm & (A["gs"] >= 0.5) & (A["gs"] < 0.8),
             "end_share_0.8_plus": endm & (A["gs"] >= 0.8),
             "starter": A["proj"] >= A["rp"], "rest": A["proj"] < A["rp"], "carryover": carry,
             **{f"W{W}": A["W"] == W for W in WEEKS}, **{f"origin_{s}": A["s"] == s for s in ORIGINS}}

    def readings(ks, mask, key=("mae", False)):
        ks = np.array(ks); mask = mask & rel
        L = Ls[key][ks]
        mean = L[:, mask].mean(1)
        kb = int(np.argmin(np.round(mean, 9)))
        Acl = np.stack([csum(L[i], mask) for i in range(len(ks))])
        tot = Acl @ Wt.T
        picks = ks[np.argmin(tot, axis=0)]
        mb = tot / (Wt @ csum(np.ones(N), mask))[None, :]
        se_vs = np.std(mb - mb[kb][None, :], axis=1)
        plateau = [int(ks[i]) for i in range(len(ks)) if mean[i] - mean[kb] <= se_vs[i] + 1e-12]
        return {"kb": int(ks[kb]), "picks": picks, "plateau": plateau}

    def desc(k):
        c = combos[k]
        return {"share": c[0], "lam": c[1], "floor": c[2], "shared": c[3], "product": c[4], "floor_share": c[5]}

    def nested(ks, key=("mae", False)):
        return {s: readings(ks, np.isin(A["s"], tr), key)["kb"] for s, tr in ((2023, [2022]), (2024, [2022, 2023]), (2025, [2022, 2023, 2024]), (2026, ORIGINS))}

    def wf(picks, arr):
        o = arr[0].copy()
        for s in (2023, 2024, 2025):
            o[A["s"] == s] = arr[picks[s]][A["s"] == s]
        return o

    # the league rows for the best two
    T = [t for t in P["teams"] if (t["s"], t["W"], t["pid"]) in ix]
    ti = np.array([ix[(t["s"], t["W"], t["pid"])] for t in T])
    tkeys = sorted({(t["s"], t["rid"]) for t in T}); tix = {k: i for i, k in enumerate(tkeys)}
    tseas = np.array([k[0] for k in tkeys])
    TW = np.stack([np.bincount(rng.integers(0, len(tkeys), len(tkeys)), minlength=len(tkeys)) for _ in range(B)]).astype(float)
    t_pv = np.array([pv_of[t["round"]] for t in T])
    t_S = A["par"][ti] - t_pv
    groups = defaultdict(list)
    for i, t in enumerate(T):
        groups[(t["s"], t["W"], t["rid"])].append(i)
    assert abs(K.expected_par(10.0, 50.0) - (10 * ndtr(0.2) + 50 * math.exp(-0.02) / math.sqrt(2 * math.pi))) < 1e-6

    def best_two(pp, sd, weeks):
        m = pp[ti] - A["rp"][ti]; s_ = sd[ti]
        val = m * ndtr(m / s_) + s_ * np.exp(-(m / s_) ** 2 / 2) / math.sqrt(2 * math.pi) - t_pv
        v = np.zeros(len(tkeys)); picks = {}
        for (s, W, rid), g in groups.items():
            if W not in weeks:
                continue
            top = [i for i in sorted(g, key=lambda i: (-val[i], T[i]["pid"]))[:2] if val[i] > 0]
            picks[(s, W, rid)] = tuple(sorted(T[i]["pid"] for i in top))
            v[tix[(s, rid)]] += sum(t_S[i] for i in top) / len(weeks)
        return v, picks

    def tnet(d, mask=None):
        m = np.ones(len(tkeys), bool) if mask is None else mask
        b = (TW[:, m] @ d[m]) / np.maximum(TW[:, m].sum(1), 1e-9)
        se = float(np.std(b))
        return {"net": round(float(d[m].mean()), 2), "se": round(se, 2), "z": round(float(d[m].mean() / se), 2) if se > 0 else None}

    def b2(pp, sd, on):
        o = {}
        base = kp(A["proj"]) if on else A["proj"]
        new = kp(pp) if on else pp
        for label, weeks in (("all_weeks", WEEKS + [END]), ("end", [END])):
            v0, pk0 = best_two(base, A["sd"], weeks)
            v1, pk1 = best_two(new, sd, weeks)
            o[label] = {**tnet(v1 - v0), "today": round(float(v0.mean()), 1), "origin_2025": tnet(v1 - v0, tseas == 2025),
                        "by_origin": {str(s): round(float((v1 - v0)[tseas == s].mean()), 2) for s in LEAGUE_ORIGINS},
                        "choices_changed": sum(pk0[k] != pk1[k] for k in pk0), "choices": len(pk0)}
        return o

    def held(lossarr_new, key):
        base = Ls[key][0]
        return {"pooled": stat(lossarr_new, base, ho), "origin_2025": stat(lossarr_new, base, A["s"] == 2025),
                "targeted": stat(lossarr_new, base, ho & targ), "end": stat(lossarr_new, base, ho & endm), "in_season": stat(lossarr_new, base, ho & ~endm),
                "by_origin": {str(s): stat(lossarr_new, base, A["s"] == s) for s in (2023, 2024, 2025)}}

    out = {"n_rows": int(rel.sum()), "player_seasons": int(len(np.unique(inv[rel]))), "carryover_rows": int((rel & carry).sum()),
           "targeted_rows": int((rel & ho & targ).sum()), "families": {}}
    NP = {}
    for name, forms in fam.items():
        ks = [ci[c] for c in forms]
        rd = readings(ks, ones)
        np_ = nested(ks)
        NP[name] = np_
        pc = [desc(k) for k in rd["picks"]]
        o = {"pooled_optimum": desc(rd["kb"]),
             "boot": {nm: [float(np.percentile([p[nm] for p in pc], q)) for q in (2.5, 16, 50, 84, 97.5)] for nm in ("lam", "floor", "floor_share") if pc[0][nm] is not None},
             "plateau_n": len(rd["plateau"]), "grid_n": len(ks),
             "plateau_centre": {nm: float(np.median([desc(k)[nm] for k in rd["plateau"]])) for nm in ("lam", "floor", "floor_share") if pc[0][nm] is not None},
             "plateau": [[desc(k)[nm] for nm in ("lam", "floor", "floor_share")] for k in rd["plateau"]][:40],
             "nested_picks": {str(s): desc(k) for s, k in np_.items()},
             "optimum_by_objective": {f"{ob}{'_kproj' if on else ''}": desc(readings(ks, ones, (ob, on))["kb"]) for ob in ("mae", "se", "brier") for on in (False, True)},
             "curve": {str([desc(k)[nm] for nm in ("lam", "floor", "floor_share")]): {f"{ob}{'_kproj' if on else ''}": stat(Ls[(ob, on)][k], Ls[(ob, on)][0], ones) for ob in ("mae", "brier") for on in (False, True)}
                       for k in ks} if len(ks) <= 20 else None,
             "held_out": {f"{ob}{'_kproj' if on else ''}": held(wf(np_, Ls[(ob, on)]), (ob, on)) for ob in ("mae", "se", "brier") for on in (False, True)},
             "fixed_at_optimum": {f"{ob}{'_kproj' if on else ''}": {"pooled": stat(Ls[(ob, on)][rd["kb"]], Ls[(ob, on)][0], ones), "origin_2025": stat(Ls[(ob, on)][rd["kb"]], Ls[(ob, on)][0], A["s"] == 2025),
                                  "targeted": stat(Ls[(ob, on)][rd["kb"]], Ls[(ob, on)][0], targ)} for ob in ("mae", "brier") for on in (False, True)}}
        ppn, sdn = wf(np_, PP), wf(np_, SD)
        o["best_two"] = {"kproj_off": b2(ppn, sdn, False), "kproj_on": b2(ppn, sdn, True)}
        o["best_two_fixed"] = {"kproj_off": b2(PP[rd["kb"]], SD[rd["kb"]], False), "kproj_on": b2(PP[rd["kb"]], SD[rd["kb"]], True)}
        o["bias_after"] = {c: [round(float((A["y"] - A["proj"])[m & rel & ho].mean()), 1), round(float((A["y"] - ppn)[m & rel & ho].mean()), 1), int((m & rel & ho).sum())]
                           for c, m in cells.items() if (m & rel & ho).sum() >= 20}
        o["cells_mae"] = {c: stat(wf(np_, Ls[("mae", False)]), Ls[("mae", False)][0], m & ho) for c, m in cells.items() if (m & rel & ho).sum() >= 20}
        o["cells_brier"] = {c: stat(wf(np_, Ls[("brier", False)]), Ls[("brier", False)][0], m & ho) for c, m in cells.items() if (m & rel & ho).sum() >= 20}
        o["lam_by_cell"] = None
        if name in ("bc_joint", "bm_joint"):       # the floor's curve at the family's penalty optimum, against floor 4 there
            l_, kind = desc(rd["kb"])["lam"], forms[0][0]
            k4 = ci[(kind, l_, 4, False, False, None)]
            o["floor_curve_at_optimum_lam"] = {str(f): {f"{ob}{'_kproj' if on else ''}": stat(Ls[(ob, on)][ci[(kind, l_, f, False, False, None)]], Ls[(ob, on)][k4], ones)
                                                        for ob in ("mae", "brier") for on in (False, True)} for f in FLOOR}
        if name in ("b_team_share", "b_missed"):
            pooled = readings(ks, ones)
            lc = {}
            for c in ("QB", "RB", "WR", "TE", "end", "in_season", "W5", "W8", "W11", "W14", "share_under_0.5", "share_0.5_0.8", "share_0.8_plus", "starter", "rest"):
                cr = readings(ks, cells[c])
                dl = np.array([math.log10(max(desc(k)["lam"], 1e-3)) for k in cr["picks"]]) - np.array([math.log10(max(desc(k)["lam"], 1e-3)) for k in pooled["picks"]])
                sdd = float(np.std(dl))
                d0 = math.log10(max(desc(cr["kb"])["lam"], 1e-3)) - math.log10(max(desc(pooled["kb"])["lam"], 1e-3))
                lc[c] = {"rows": int((cells[c] & rel).sum()), "optimum_lam": desc(cr["kb"])["lam"], "vs_pooled_z_log10": round(d0 / sdd, 2) if sdd else 0.0}
            o["lam_by_cell"] = lc
        out["families"][name] = o
        print(name, o["pooled_optimum"], o["held_out"]["mae"]["pooled"], flush=True)

    # paired, held out, family against family
    out["paired"] = {}
    for x, y_ in (("b_team_share", "b_raw_count"), ("bc_joint", "b_team_share"), ("d_shared", "b_team_share"), ("bx_product", "b_team_share"), ("c_floor", "b_team_share"), ("b_missed", "b_team_share"), ("b_missed", "b_raw_count"), ("c_floor_share", "b_team_share")):
        out["paired"][f"{x}_vs_{y_}"] = {f"{ob}{'_kproj' if on else ''}": {"pooled": stat(wf(NP[x], Ls[(ob, on)]), wf(NP[y_], Ls[(ob, on)]), ho),
                                                                          "origin_2025": stat(wf(NP[x], Ls[(ob, on)]), wf(NP[y_], Ls[(ob, on)]), A["s"] == 2025),
                                                                          "targeted": stat(wf(NP[x], Ls[(ob, on)]), wf(NP[y_], Ls[(ob, on)]), ho & targ)}
                                         for ob in ("mae", "brier") for on in (False, True)}

    # the decision-week split of b's penalty (the cell rule's test)
    ksb = [ci[c] for c in fam["b_team_share"]]
    early = np.isin(A["W"], [5, 8])
    split = {part: {s: readings(ksb, pm & np.isin(A["s"], t_))["kb"] for s, t_ in ((2023, [2022]), (2024, [2022, 2023]), (2025, [2022, 2023, 2024]), (2026, ORIGINS))}
             for part, pm in (("early", early), ("late", ~early))}
    out["b_split"] = {"picks": {part: {str(s): desc(k)["lam"] for s, k in d.items()} for part, d in split.items()}, "vs_today": {}, "vs_single": {}}
    for ob in ("mae", "brier"):
        for on in (False, True):
            w_ = Ls[(ob, on)][0].copy()
            for part, pm in (("early", early), ("late", ~early)):
                for s in (2023, 2024, 2025):
                    m_ = pm & (A["s"] == s)
                    w_[m_] = Ls[(ob, on)][split[part][s]][m_]
            single = wf(NP["b_team_share"], Ls[(ob, on)])
            key = f"{ob}{'_kproj' if on else ''}"
            out["b_split"]["vs_today"][key] = {"pooled": stat(w_, Ls[(ob, on)][0], ho), "origin_2025": stat(w_, Ls[(ob, on)][0], A["s"] == 2025), "targeted": stat(w_, Ls[(ob, on)][0], ho & targ)}
            out["b_split"]["vs_single"][key] = {"pooled": stat(w_, single, ho), "origin_2025": stat(w_, single, A["s"] == 2025), "early": stat(w_, single, ho & early)}

    def split_arr(arr, fixed=False):
        o = arr[0].copy()
        for part, pm in (("early", early), ("late", ~early)):
            for s in ORIGINS if fixed else (2023, 2024, 2025):
                m_ = pm & (A["s"] == s)
                o[m_] = arr[split[part][2026 if fixed else s]][m_]
        return o
    pps, sds = split_arr(PP), split_arr(SD)
    out["b_split"]["best_two"] = {"kproj_off": b2(pps, sds, False), "kproj_on": b2(pps, sds, True)}
    out["b_split"]["best_two_fixed"] = {"kproj_off": b2(split_arr(PP, True), split_arr(SD, True), False), "kproj_on": b2(split_arr(PP, True), split_arr(SD, True), True)}
    out["b_split"]["bias_after"] = {c: [round(float((A["y"] - A["proj"])[m & rel & ho].mean()), 1), round(float((A["y"] - pps)[m & rel & ho].mean()), 1), int((m & rel & ho).sum())]
                                    for c, m in cells.items() if (m & rel & ho).sum() >= 20}
    for ob in ("mae", "brier"):
        for on in (False, True):
            key = f"{ob}{'_kproj' if on else ''}"
            w_ = split_arr(Ls[(ob, on)])
            out["b_split"].setdefault("cells", {})[key] = {c: stat(w_, Ls[(ob, on)][0], m & ho)["z"] for c, m in cells.items() if (m & rel & ho).sum() >= 20}
            out["b_split"].setdefault("by_origin", {})[key] = {str(s): stat(w_, Ls[(ob, on)][0], A["s"] == s)["z"] for s in (2023, 2024, 2025)}
            out["b_split"].setdefault("fixed_in_sample", {})[key] = stat(split_arr(Ls[(ob, on)], True), Ls[(ob, on)][0], ones)
    # the early penalty's own readings (rows before Weeks 5 and 8) and the late one's
    for part, pm in (("early", early), ("late", ~early)):
        rd_ = readings(ksb, pm)
        lam_b = [desc(k)["lam"] for k in rd_["picks"]]
        out["b_split"].setdefault("readings", {})[part] = {"rows": int((pm & rel).sum()), "optimum": desc(rd_["kb"])["lam"], "boot": [float(np.percentile(lam_b, q)) for q in (2.5, 16, 50, 84, 97.5)],
                                                           "plateau": [desc(k)["lam"] for k in rd_["plateau"]],
                                                           "curve": {str(desc(k)["lam"]): stat(Ls[("mae", False)][k], Ls[("mae", False)][0], pm) for k in ksb}}

    # (d) the games coefficient by position against the shared one: bootstrap of the pairs, unpenalised and at the derived penalty
    lam_star = desc(NP["b_team_share"][2026])["lam"]
    tr = [r for r in train if r["pos"] in POS and r["target"] < 2026]
    out["games_coef"] = {}
    for lam in sorted({0.0, lam_star}):
        f_own, f_sh = ("team", lam, 4, False, False, None), ("team", lam, 4, True, False, None)
        own, shd = fit(tr, 2026, f_own, POS), fit(tr, 2026, f_sh, POS)
        bo = {p: [] for p in POS}; bs = []
        for _ in range(300):
            wts = np.bincount(rng.integers(0, len(tr), len(tr)), minlength=len(tr)).astype(float)
            a_, s_ = fit(tr, 2026, f_own, POS, wts), fit(tr, 2026, f_sh, POS, wts)
            for p in POS:
                bo[p].append(a_[p]["delta_games"])
            bs.append(s_["QB"]["delta_games"])
        out["games_coef"][str(lam)] = {"shared": shd["QB"]["delta_games"], "shared_se": round(float(np.std(bs)), 1),
                                       **{p: {"own": own[p]["delta_games"], "se": round(float(np.std(bo[p])), 1), "n": own[p]["n"],
                                              "vs_shared_z": round((own[p]["delta_games"] - shd["QB"]["delta_games"]) / float(np.std(np.array(bo[p]) - np.array(bs))), 2)} for p in POS}}
    out["today_coef"] = {str(s): {p: fits[(CONTROL, s)][p]["delta_games"] for p in POS} for s in ORIGINS}
    out["derived_coef"] = {str(s): {p: fit(train, s, combos[NP["b_team_share"][2026]], POS)[p] for p in POS} for s in ORIGINS + [2026]}

    # the correction's level on each form
    def rest_b(pp, sd):
        Lb = np.stack([losses(kp(pp, b), sd)["brier"] for b in REST_B])
        mean = Lb[:, rel].mean(1)
        kb = int(np.argmin(np.round(mean, 9)))
        tot = np.stack([csum(Lb[i], rel) for i in range(len(REST_B))]) @ Wt.T
        pk = np.array(REST_B)[np.argmin(tot, axis=0)]
        Lm = np.stack([losses(kp(pp, b), sd)["mae"] for b in REST_B])
        under = (pp < A["rp"]) & rel
        return {"optimum": REST_B[kb], "boot": [float(np.percentile(pk, q)) for q in (2.5, 16, 50, 84, 97.5)],
                "mae_optimum": REST_B[int(np.argmin(Lm[:, rel].mean(1)))], "nested": {str(s): REST_B[int(np.argmin(Lb[:, rel & np.isin(A["s"], t_)].mean(1)))] for s, t_ in ((2023, [2022]), (2024, [2022, 2023]), (2025, [2022, 2023, 2024]), (2026, ORIGINS))},
                "bias_under_repl": round(float((A["y"] - pp)[under].mean()), 1), "bias_starters": round(float((A["y"] - pp)[(pp >= A["rp"]) & rel].mean()), 1), "bias_all": round(float((A["y"] - pp)[rel].mean()), 1),
                "rows_under": int(under.sum()), "_pk": pk}
    r0 = rest_b(A["proj"], A["sd"])
    out["rest_b"] = {"today": {k: v for k, v in r0.items() if k != "_pk"}}
    r1 = rest_b(split_arr(PP, True), split_arr(SD, True))
    out["rest_b"]["b_split"] = {**{k_: v for k_, v in r1.items() if k_ != "_pk"}, "less_today": r1["optimum"] - r0["optimum"], "less_today_se": round(float(np.std(r1["_pk"] - r0["_pk"])), 2)}
    for name in fam:
        k = NP[name][2026]
        r1 = rest_b(PP[k], SD[k])
        dd = r1["_pk"] - r0["_pk"]
        out["rest_b"][name] = {**{k_: v for k_, v in r1.items() if k_ != "_pk"}, "form": desc(k), "less_today": r1["optimum"] - r0["optimum"],
                               "less_today_se": round(float(np.std(dd)), 2)}
    (scratch / "carry.json").write_text(json.dumps(out, indent=1, default=float))
    reg = protocol.Registry(REG)
    for name in fam:
        f = out["families"][name]
        reg.record("carry_games", name, {"pooled_optimum": f["pooled_optimum"], "boot": f["boot"], "plateau_centre": f["plateau_centre"], "nested_picks": f["nested_picks"],
                                         "held_out": {k: {c: v[c] for c in ("pooled", "origin_2025", "targeted")} for k, v in f["held_out"].items()},
                                         "best_two": {k: {"all": {c: v["all_weeks"][c] for c in ("net", "se", "z")}, "o2025": v["all_weeks"]["origin_2025"]} for k, v in f["best_two"].items()}})
    reg.record("carry_games", "b_split", out["b_split"])
    reg.record("carry_games_kproj", "rest_b_after", out["rest_b"])
    print("done")


def write_params(kscratch: Path, lam_late: float, lam_early: float):
    """The derived form fitted as today's params were (pairs with a target before 2026): QB/RB/WR/TE only."""
    P = pickle.load(open(kscratch / "kprep.pkl", "rb"))
    late = fit(P["train"], 2026, ("team", lam_late, 4, False, False, None), POS)
    early = fit(P["train"], 2026, ("team", lam_early, 4, False, False, None), POS)
    today = fit(P["train"], 2026, CONTROL, POS)
    live = K.load_params()["carryover"]
    for p in POS:
        print(p, "today refit", today[p], "\n   live", live[p], "\n   late", late[p], "\n   early", early[p])
    OUT_PARAMS.write_text(json.dumps({"carryover": late, "carryover_early": early,
                                      "form": {"games": "share of his team's games", "ridge_games": lam_late, "ridge_games_early": lam_early, "floor": 4},
                                      "fitted": {"targets_before": 2026, "pairs": sum(x["n"] for x in late.values()),
                                                 "by": "scripts/dev/carrygames/carry_score.py params"}}, separators=(",", ":")))
    import assets
    assets.note_written(OUT_PARAMS)


if __name__ == "__main__":
    if sys.argv[1] == "register":
        register()
    elif sys.argv[1] == "params":
        write_params(Path(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]))
    else:
        score(Path(sys.argv[2]), Path(sys.argv[3]))
