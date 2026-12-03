"""Round 2 of "is our model the right type?": full-strength alternatives to the linear final model
(offline research; scikit-learn + lightgbm + numpy in a private venv; nothing here is read at runtime).
Writes reports/research_model_types.json (the report is reports/research_model_types.md).

    python scripts/research_models2.py --only control gbm rf mlp knn mix kal td gbparts lags gp quant ens lc noise where

Protocol (every variant): rows of the last full check (.cache/full_checks_rows.json.gz), rolling origin
2021-26, identical graded rows, MAE of points, paired SEs clustered by team-game, seasons pooled equally
(research_structure.Lab.score). The champion is own_model.FEATURES walked weekly. Heavy models are refitted
every 4 weeks ("4w": at weeks 2, 6, 10, 14 of each target season, on everything before that week) and scored
against the weekly champion on the same rows; "ridge_4w" measures what the 4-week refit alone costs.
Hyperparameters were fixed below before any run (defaults / common practice for ~10k noisy rows) or chosen
on an inner split of the training rows only (gbm_l1_inner). Nothing was tuned on test rows.

Variants, all named before any was run:
 controls
  control        champion against itself: must be exactly 0
  ridge_1w       this script's walker, champion's ridge + median shift, weekly: must reproduce the champion
  ridge_4w       the same refitted every 4 weeks (the handicap every "4w" variant carries)
 1 gradient-boosted trees as the main model (LightGBM, 400 trees, rate 0.03, 15 leaves, leaves of 100+ rows
   (QB/K/DEF 40+), row sample 0.8, column sample 0.7, L2 1; 4w; expert-rank inputs missing = NaN)
  gbm_l1         L1 (median) objective on the champion's inputs, no median shift
  gbm_l2cal      squared-error objective + the champion's median shift
  gbm_l1_inner   gbm_l1 with trees (100/200/400/800) and leaves (7/15) chosen once a season on an inner split
                 (the last training season held out), then refitted
  gbm_l1_raw     gbm_l1 on champion inputs + every other numeric point-in-time field of the row the linear
                 model does not use (RAW_SKILL / RAW_QB below: EW levels, slopes, depth rank, status and
                 practice codes, week ...; never a Sleeper field); QB/RB/WR/TE
  gbm_q          quantile objective at 10/25/75/90 (same settings), pinball loss against (a) the published
                 range table (data/range_params.json, which has seen the test rows) and (b) the same kind of
                 table rebuilt walk-forward (actual / projection by position and projection fifth); 2022-26
 2 forests (scikit-learn, 200 trees, leaves of 20+ rows, 1/3 of inputs a split, 70% row samples; 4w)
  rf_med         random forest, median over the trees + the champion's median shift
  et_med         extra trees, the same
 3 neural net (numpy; 4w)
  mlp_l1         MLP 32-16 ReLU, L1 loss, Adam (3e-3, cosine), 40 epochs, batch 256, weight decay 1e-3,
                 average of 5 seeds; standardised inputs; no median shift
 4 neighbours / kernels (weekly)
  knn50          median of the 50 nearest training rows, standardised inputs
  knn50_w        the same with each input scaled by the size of its ridge weight (a supervised metric)
  gp_res         Gaussian process (RBF + noise) on the ridge's training misses, 8 biggest-weight inputs,
                 1,500 sampled rows, refitted once a season, added to the ridge; then the median shift; QB-TE
 5 mixed effects (numpy EM, weekly, point-in-time; seasons back count 0.5^n)
  mix_int        champion ridge + a player random intercept on its misses (variances by EM); median shift
  mix_slope      the same + a player random slope on usage (expected points, om_xpts_*; QB: qb_own)
 6 state-space role tracking as INPUTS to the champion (weekly champion pipeline, RB/WR/TE)
  kal_add        champion inputs + local-level Kalman levels of target share, carry share and snap share
                 (steady gains 0.2 and 0.4; variance widened between seasons) + expected points re-scaled
                 to the filtered shares
  kal_swap       the same replacing the champion's blended shares, snap4 and the products built on them
 7 part swaps (RB/WR/TE)
  td_part        touchdowns as a separate Poisson part from red-zone inputs (TD_IN) x 6 + a ridge for the
                 non-TD points; then the median shift (weekly)
  td_in          the Poisson TD expectation x 6 as one more input of the champion ridge (weekly)
  gbparts_in     volume (carries, targets) and efficiency (points per opportunity) each by boosted trees
                 (200 trees, cross-fitted by season, refitted once a season), fed to the champion ridge as 4
                 inputs (carries, targets, efficiency, product)
 8 sequence model (torch is not installable here, so the flattened-lags form)
  gbm_lags       gbm_l1 on champion inputs + the last 6 game logs flattened (points, targets, carries,
                 target share, carry share, snap share) + games played; QB/RB/WR/TE; 4w
 9 ensembles (QB/RB/WR/TE)
  avg_pre        simple average of the champion and three members named in advance: gbm_l1, mlp_l1, mix_slope
  stack_pre      the same four, weights on a 0.1 grid chosen each week on all earlier walk-forward rows,
                 equal until 300 rows
  avg_best / stack_best   the same with the 3 best single challengers of this round by the all-four pooled
                 result (chosen on the test rows: flagged as optimistic in the report)
Questions: lc (learning curve: ridge_4w and --best core trained on the last 1..5 seasons + the season to date;
test 2025-26), noise (noise ceiling, three estimates), where (--best against the champion by projection band
and event subset).
"""
from __future__ import annotations

import argparse
import bisect
import itertools
import json
import math
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import calibrate as C  # noqa: E402
import own_model as OM  # noqa: E402
import own_model_eval as E  # noqa: E402
import own_views as OV  # noqa: E402
import protocol as P  # noqa: E402
import research_structure as RS  # noqa: E402
from sources import CACHE, ROOT  # noqa: E402
from stats import cluster_mean  # noqa: E402

OUT = ROOT / "reports" / "research_model_types.json"
PRED = CACHE / "research_models2_preds.npz"
LOGS = CACHE / "research_models2_logs.npz"
SKILL, MAIN, ALL = RS.SKILL, RS.MAIN, RS.ALL
EXTRA: dict[str, np.ndarray] = {}     # columns that are not champion inputs
LGB = dict(n_estimators=400, learning_rate=0.03, num_leaves=15, subsample=0.8, subsample_freq=1,
           colsample_bytree=0.7, reg_lambda=1.0, n_jobs=2, verbose=-1, random_state=0)
LEAF = {"QB": 40, "K": 40, "DEF": 40}
FOREST = dict(n_estimators=200, min_samples_leaf=20, max_features=1 / 3, max_samples=0.7, bootstrap=True, n_jobs=2,
              random_state=0)
RAW_COMMON = ["cov_edge", "depth_rank", "form_ratio", "form_x_opp", "om_b_form", "om_b_pr_shift", "om_car", "om_cond_dx",
              "om_cond_n", "om_dev2", "om_odev2", "om_hiue", "om_hot", "om_mate_out", "om_newteam", "om_o16",
              "om_opp_x_imp", "om_pl", "om_pl_rel", "om_ppo", "om_qcar", "om_qchg", "om_qstarts", "om_rel", "om_top",
              "om_xcar", "om_xcar_c", "om_xpts", "om_xpts_c", "om_xpts_imp", "om_xpts_imp_c", "om_xtgt", "om_xtgt_c",
              "playoff_prob", "elim_late", "late_cold", "rookie_late", "qb_good_pts", "qb_up_pts", "qb_vol_pts",
              "rz_slope", "snap_slope", "tgt_slope", "p_play", "opp_implied", "dome", "week", "x_status", "x_practice"] + \
             [f"om_ew{k}{j}" for k in "ptc" for j in "1234"]
RAW_QB = ["qb_av", "qb_ps", "qb_pfield", "playoff_prob", "opp_implied", "dome", "cold", "week", "p_play", "x_status",
          "x_practice", "om_ppg", "om_g", "om_ppg_prev", "om_l2", "om_ntd", "om_td", "om_miss", "om_back", "om_rookie",
          "om_pick", "om_yrs", "om_dev2", "om_hot", "om_pl", "om_car"] + [f"om_ewp{j}" for j in "1234"]
TD_IN = ["rz", "gl", "om_td", "implied", "total", "spread", "opp_allowed", "snap4", "vol", "depth1", "ecr_wk_l",
         "om_xpts_cq", "om_xcar_cq", "om_xtgt_cq", "om_xpts_q", "om_xcar_q", "om_xtgt_q"]
KAL_GAINS = (0.2, 0.4)
LAGS = 6
STACK_MIN = 300
PRE = ("gbm_l1", "mlp_l1", "mix_slope")
CHAMP = set(sum(OM.FEATURES.values(), []))   # champion inputs always come from own_model.value (its fills)


def log(*a):
    print(*a, flush=True)


# ---------------------------------------------------------------------------
# Walker: research_structure.Lab.walk with a refit interval, extra columns, NaN for missing expert ranks
# ---------------------------------------------------------------------------
def XM(lab, names, idx, nan_needs=False):
    cs = []
    for n in names:
        c = EXTRA[n][idx] if n in EXTRA and n not in CHAMP else lab.cols.col(n)[idx]
        if nan_needs and n in OM.NEEDS:
            c = np.where(lab.cols.present([n])[idx], c, np.nan)
        cs.append(c)
    return np.column_stack(cs)


def plain(core):
    """A research_structure core (predict(X)) as a core of this walker (predict(X, row mask))."""
    def c(X, y, w, ctx):
        f = core(X, y, w, ctx)
        return lambda Xn, m: f(Xn)
    return c


def bwalk(lab, core, positions, every=4, calib=False, names_fn=None, nan_needs=False, since=None, seasons=None, raw=False):
    D, cols = lab.D, lab.cols
    out = np.full(D.n, np.nan)
    for pos in positions:
        names = list((names_fn or (lambda p: OM.FEATURES[p]))(pos))
        need = [n for n in names if n in OM.NEEDS]
        if need and not nan_needs:
            variants = [(names, cols.present(need)), ([n for n in names if n not in OM.NEEDS], None)]
        else:
            variants = [(names, None)]
        for s in seasons or E.TARGETS:
            fits = None
            for bi, w in enumerate(C.proto_weeks(s)):
                test = D.graded & (D.season == s) & (D.week == w) & (D.pos == pos)
                if fits is None or bi % every == 0:
                    train = (D.season < s) | ((D.season == s) & (D.week < w))
                    if since:
                        train &= D.season >= s - since
                    fits = []
                    for nm, hv in variants:
                        idx = train & D.trainable & (D.pos == pos)
                        if hv is not None:
                            idx &= hv
                        if int(idx.sum()) < 30:
                            fits.append(None)
                            continue
                        f = core(XM(lab, nm, idx, nan_needs), D.actual[idx], E.ramp_weights(D, idx, s),
                                 {"pos": pos, "names": nm, "idx": idx, "season": s, "week": w})
                        cal = None
                        if calib and pos in OM.CALIB_POS:
                            k = idx & (D.season >= s - 1)
                            if k.any():
                                cal = OM.calib_fit(f(XM(lab, nm, k, nan_needs), k).tolist(), D.actual[k].tolist(), OM.CALIB_MODE)
                        fits.append((f, cal))
                if not test.any():
                    continue
                left = test.copy()
                for (nm, hv), ft in zip(variants, fits):
                    t = left if hv is None else left & hv
                    if ft is None or not t.any():
                        continue
                    v = ft[0](XM(lab, nm, t, nan_needs), t)
                    out[t] = v if raw else lab._tail(v, ft[1], t, pos)
                    left = left & ~t
    return out


# ---------------------------------------------------------------------------
# Cores
# ---------------------------------------------------------------------------
def gbm_core(objective="l1", alpha=None, params=None):
    def core(X, y, w, ctx):
        import lightgbm as lgb
        kw = dict(LGB, min_child_samples=LEAF.get(ctx["pos"], 100), objective=objective)
        if alpha is not None:
            kw["alpha"] = alpha
        kw.update((params or {}).get((ctx["pos"], ctx["season"]), {}) if isinstance(params, dict) else {})
        m = lgb.LGBMRegressor(**kw).fit(X, y, sample_weight=w * len(w) / w.sum())
        lo = -1e9 if alpha is not None else 0.0
        return lambda Xn, msk: np.maximum(m.predict(Xn), lo)
    return core


def inner_params(lab):
    """Trees and leaves per (position, season), chosen on the last training season held out."""
    import lightgbm as lgb
    D = lab.D
    out, tab = {}, {}
    for pos in ALL:
        names = OM.FEATURES[pos]
        for s in E.TARGETS:
            tr = D.trainable & (D.pos == pos) & (D.season < s)
            if s - 1 > P.FIRST_SEASON:
                a, b = tr & (D.season < s - 1), tr & (D.season == s - 1)
            else:
                a, b = tr & (D.week <= 10), tr & (D.week > 10)
            best = None
            for leaves in (7, 15):
                m = lgb.LGBMRegressor(**dict(LGB, n_estimators=800, num_leaves=leaves, objective="l1",
                                             min_child_samples=LEAF.get(pos, 100)))
                w = E.ramp_weights(D, a, s - 1)
                m.fit(XM(lab, names, a, True), D.actual[a], sample_weight=w * len(w) / w.sum())
                Xb = XM(lab, names, b, True)
                for n in (100, 200, 400, 800):
                    e = float(np.abs(D.actual[b] - np.maximum(m.predict(Xb, num_iteration=n), 0)).mean())
                    if best is None or e < best[0]:
                        best = (e, n, leaves)
            out[(pos, s)] = {"n_estimators": best[1], "num_leaves": best[2]}
            tab[f"{pos}|{s}"] = [best[1], best[2]]
    return out, tab


def forest_core(kind):
    def core(X, y, w, ctx):
        from sklearn.ensemble import ExtraTreesRegressor, RandomForestRegressor
        cls = RandomForestRegressor if kind == "rf" else ExtraTreesRegressor
        m = cls(**FOREST).fit(X, y, sample_weight=w * len(w) / w.sum())
        return lambda Xn, msk: np.maximum(np.median([t.predict(Xn) for t in m.estimators_], axis=0), 0.0)
    return core


def mlp_core(X, y, w, ctx, seeds=5, hidden=(32, 16), epochs=40, bs=256, lr=3e-3, wd=1e-3):
    mu, sd = RS._std(X, w)
    Z = np.clip((X - mu) / sd, -6, 6)
    c = float(np.median(y))
    sc = float(np.mean(np.abs(y - c))) or 1.0
    t, p, n = (y - c) / sc, w / w.mean(), len(y)
    dims = [Z.shape[1], *hidden, 1]
    nets = []
    for seed in range(seeds):
        rng = np.random.default_rng(seed)
        W = [rng.normal(0, math.sqrt(2 / dims[i]), (dims[i], dims[i + 1])) for i in range(3)]
        B = [np.zeros(dims[i + 1]) for i in range(3)]
        mom = [np.zeros_like(a) for a in W + B]
        var = [np.zeros_like(a) for a in W + B]
        steps, k = epochs * math.ceil(n / bs), 0
        for _ in range(epochs):
            perm = rng.permutation(n)
            for a in range(0, n, bs):
                b = perm[a:a + bs]
                h1 = np.maximum(Z[b] @ W[0] + B[0], 0)
                h2 = np.maximum(h1 @ W[1] + B[1], 0)
                o = (h2 @ W[2] + B[2])[:, 0]
                g = (np.sign(o - t[b]) * p[b] / len(b))[:, None]
                g2 = (g @ W[2].T) * (h2 > 0)
                g1 = (g2 @ W[1].T) * (h1 > 0)
                grads = [Z[b].T @ g1 + wd * W[0], h1.T @ g2 + wd * W[1], h2.T @ g + wd * W[2], g1.sum(0), g2.sum(0), g.sum(0)]
                k += 1
                step = lr * 0.5 * (1 + math.cos(math.pi * k / steps))
                for j, (prm, gr) in enumerate(zip(W + B, grads)):
                    mom[j] = 0.9 * mom[j] + 0.1 * gr
                    var[j] = 0.999 * var[j] + 0.001 * gr * gr
                    prm -= step * (mom[j] / (1 - 0.9 ** k)) / (np.sqrt(var[j] / (1 - 0.999 ** k)) + 1e-8)
        nets.append(([a.copy() for a in W], [a.copy() for a in B]))

    def f(Xn, msk):
        Zn = np.clip((Xn - mu) / sd, -6, 6)
        o = np.mean([(np.maximum(np.maximum(Zn @ W[0] + B[0], 0) @ W[1] + B[1], 0) @ W[2] + B[2])[:, 0] for W, B in nets], 0)
        return np.maximum(o * sc + c, 0.0)
    return f


def _lin(X, y, w, pos):
    mu, sd = RS._std(X, w)
    Z = RS._design(X, mu, sd)
    beta = RS._ridge_beta(Z, y, w, OM.RIDGE.get(pos, 1.0) * w.sum() / len(y))
    return mu, sd, beta


def knn_core(weighted, k=50):
    def core(X, y, w, ctx):
        from sklearn.neighbors import NearestNeighbors
        mu, sd, beta = _lin(X, y, w, ctx["pos"])
        sc = np.abs(beta[1:]) if weighted else np.ones(X.shape[1])
        nn = NearestNeighbors(n_neighbors=min(k, len(y))).fit((X - mu) / sd * sc)
        return lambda Xn, msk: np.maximum(np.median(y[nn.kneighbors((Xn - mu) / sd * sc)[1]], axis=1), 0.0)
    return core


def gp_core(X, y, w, ctx, top=8, sub=1500):
    from sklearn.gaussian_process import GaussianProcessRegressor
    from sklearn.gaussian_process.kernels import RBF, ConstantKernel, WhiteKernel
    mu, sd, beta = _lin(X, y, w, ctx["pos"])
    js = np.argsort(-np.abs(beta[1:]))[:top]
    Z = RS._design(X, mu, sd)
    r = y - Z @ beta
    pick = np.random.default_rng(0).choice(len(y), min(sub, len(y)), replace=False, p=w / w.sum())
    g = GaussianProcessRegressor(ConstantKernel(1.0) * RBF(3.0) + WhiteKernel(30.0), n_restarts_optimizer=0)
    g.fit(Z[pick][:, 1 + js], r[pick])

    def f(Xn, msk):
        Zn = RS._design(Xn, mu, sd)
        return np.maximum(Zn @ beta + g.predict(Zn[:, 1 + js]), 0.0)
    return f


KEYS = None   # player key of every row (np array of str)
MIX_LOG = defaultdict(list)


def mix_core(slope, iters=20):
    def core(X, y, w, ctx):
        pos, idx, s = ctx["pos"], ctx["idx"], ctx["season"]
        mu, sd, beta = _lin(X, y, w, pos)
        r = y - np.maximum(RS._design(X, mu, sd) @ beta, 0.0)
        un = next((n for n in ("om_xpts_cq", "om_xpts_q", "qb_own", "model") if n in ctx["names"]), None)
        j = ctx["names"].index(un)
        u = (X[:, j] - mu[j]) / sd[j]
        a = 0.5 ** (s - lab_season[idx])
        codes, inv = np.unique(KEYS[idx], return_inverse=True)
        q = 2 if slope else 1
        Zc = np.column_stack([np.ones(len(u)), u])[:, :q]
        Pn = len(codes)
        M = np.zeros((Pn, q, q))
        R = np.zeros((Pn, q))
        for i1 in range(q):
            R[:, i1] = np.bincount(inv, a * Zc[:, i1] * r, Pn)
            for i2 in range(q):
                M[:, i1, i2] = np.bincount(inv, a * Zc[:, i1] * Zc[:, i2], Pn)
        G, s2 = np.diag([0.5, 0.25][:q]), float(np.average(r ** 2, weights=a))
        b = np.zeros((Pn, q))
        for _ in range(iters):
            V = np.linalg.inv(M / s2 + np.linalg.inv(G + 1e-9 * np.eye(q)))
            b = np.einsum("pij,pj->pi", V, R) / s2
            G = (np.einsum("pi,pj->ij", b, b) + V.sum(0)) / Pn
            res = r - np.einsum("ni,ni->n", Zc, b[inv])
            s2 = float(((a * res ** 2).sum() + np.einsum("pij,pji->", M, V)) / a.sum())
        MIX_LOG[(pos, slope)].append([float(np.sqrt(G[0, 0])), float(np.sqrt(G[-1, -1])), float(np.sqrt(s2))])
        look = {c: b[i] for i, c in enumerate(codes)}
        zero = np.zeros(q)

        def f(Xn, msk):
            bb = np.array([look.get(k, zero) for k in KEYS[msk]]).reshape(-1, q)
            Zn = np.column_stack([np.ones(len(Xn)), (Xn[:, j] - mu[j]) / sd[j]])[:, :q]
            return np.maximum(np.maximum(RS._design(Xn, mu, sd) @ beta, 0.0) + np.einsum("ni,ni->n", Zn, bb), 0.0)
        return f
    return core


lab_season = None
ACT = {}   # actual carries, targets, TDs, snap share of the row's own game (targets of the part models only)


def td_core(as_input):
    def core(X, y, w, ctx):
        td = ACT["tds"][ctx["idx"]]
        ok = ~np.isnan(td)
        js = [ctx["names"].index(n) for n in TD_IN if n in ctx["names"]]
        ftd = RS.core_tweedie(1.0)(X[ok][:, js], td[ok], w[ok], ctx)
        if as_input:
            f = RS.core_ridge(np.column_stack([X, 6 * ftd(X[:, js])]), y, w, ctx)
            return lambda Xn, msk: f(np.column_stack([Xn, 6 * ftd(Xn[:, js])]))
        f = RS.core_ridge(X[ok], (y - 6 * td)[ok], w[ok], ctx)
        return lambda Xn, msk: f(Xn) + 6 * ftd(Xn[:, js])
    return core


# ---------------------------------------------------------------------------
# Game logs: lags, Kalman levels of the shares, the row's own stat line (hist is point-in-time by key)
# ---------------------------------------------------------------------------
def build_logs(lab, keys):
    if LOGS.exists():
        return dict(np.load(LOGS))
    t0 = time.time()
    hist = E.history_from_cache()
    D, n = lab.D, lab.D.n
    lag = np.full((n, LAGS, 6), np.nan)
    act = np.full((n, 4), np.nan)
    kal = np.zeros((n, 6))
    ng = np.zeros(n)
    by = defaultdict(list)
    for i, k in enumerate(keys):
        if D.pos[i] in MAIN:
            by[k].append(i)
    Q = [g * g / (1 - g) for g in KAL_GAINS]
    for k, ii in by.items():
        games = hist.games.get(k)
        if not games:
            continue
        kk, feats, states, own = [], [], [], []
        lvl, Pv, last = np.zeros(6), np.ones(6), None
        for (s, w), g in games:
            tw = hist.team_week[(g["team"], s, w)]
            tsh = g["tgt"] / tw["tgt"] if tw["tgt"] > 0 else 0.0
            csh = min(g["car"] / tw["rb_car"], 1.0) if tw["rb_car"] > 0 else 0.0
            sn = (hist.extra.get((k, s, w)) or {}).get("snap")
            sn = np.nan if sn is None else float(sn)
            for a, x in enumerate((tsh, csh, sn)):
                if np.isnan(x):
                    continue
                for b in range(2):
                    c = 2 * a + b
                    pp = Pv[c] + Q[b] * (5.0 if last is not None and last != s else 1.0)
                    K = pp / (pp + 1.0)
                    lvl[c] += K * (x - lvl[c])
                    Pv[c] = (1 - K) * pp
            last = s
            kk.append((s, w))
            feats.append((g["pts"], g["tgt"], g["car"], tsh, csh, sn))
            states.append(lvl.copy())
            own.append((g["car"], g["tgt"], g["tds"], sn))
        for i in ii:
            key = (int(D.season[i]), int(D.week[i]))
            j = bisect.bisect_left(kk, key)
            ng[i] = j
            if j:
                kal[i] = states[j - 1]
                m = min(LAGS, j)
                lag[i, :m] = feats[j - m:j][::-1]
            if j < len(kk) and kk[j] == key:
                act[i] = own[j]
    out = {"lag": lag, "act": act, "kal": kal, "ng": ng}
    np.savez_compressed(LOGS, **out)
    log(f"game logs built ({time.time() - t0:.0f}s); stat line found for {np.mean(~np.isnan(act[D.trainable & np.isin(D.pos, MAIN), 0])):.3f}")
    return out


def code_cols(lab):
    st = {"questionable": 1.0, "doubtful": 2.0, "out": 3.0}
    pr = {"full": 0.0, "limited": 1.0, "did not": 2.0}
    rows = lab.cols.clean
    EXTRA["x_status"] = np.array([st.get(str(r.get("status") or "").lower(), 0.0) for r in rows])
    EXTRA["x_practice"] = np.array([next((v for k, v in pr.items() if k in str(r.get("practice") or "").lower()), np.nan)
                                    for r in rows])
    for n in set(RAW_COMMON + RAW_QB) | {"week"}:
        if n not in EXTRA:
            EXTRA[n] = np.array([OM._num(r.get(n), np.nan) for r in rows], float)


def kal_cols(lab, logs):
    """Kalman share levels + the champion's expected volume re-scaled to them, as champion input columns."""
    c, kal = lab.cols, logs["kal"]
    for j, n in enumerate(("k_ts2", "k_ts4", "k_cs2", "k_cs4", "k_sn2", "k_sn4")):
        c.cache[n] = kal[:, j]
    te = lab.D.pos == "TE"
    g = lambda a, b: np.where(te, c.col(b), c.col(a))  # noqa: E731
    tsh, csh = g("om_tsh_c", "om_tsh"), g("om_csh_c", "om_csh")
    xt, xc = g("om_xtgt_cq", "om_xtgt_q"), g("om_xcar_cq", "om_xcar_q")
    xp, xpi = g("om_xpts_cq", "om_xpts_q"), g("om_xpts_imp_cq", "om_xpts_imp_q")
    rt = np.where(tsh > 0.005, np.clip(kal[:, 0:2].mean(1) / np.maximum(tsh, 1e-9), 1 / 3, 3), 1.0)
    rc = np.where(csh > 0.005, np.clip(kal[:, 2:4].mean(1) / np.maximum(csh, 1e-9), 1 / 3, 3), 1.0)
    den = 1.6 * xt + 0.6 * xc
    rp = np.where(den > 0, (1.6 * xt * rt + 0.6 * xc * rc) / np.maximum(den, 1e-9), 1.0)
    c.cache.update({"kx_tgt": xt * rt, "kx_car": xc * rc, "kx_pts": xp * rp, "kx_pts_imp": xpi * rp,
                    "kx_snap_imp": kal[:, 4:6].mean(1) * c.col("implied")})
    filt = ["k_ts2", "k_ts4", "k_cs2", "k_cs4", "k_sn2", "k_sn4"]
    gone = {"om_tsh_c", "om_tsh", "om_csh_c", "om_csh", "om_xtgt_cq", "om_xtgt_q", "om_xcar_cq", "om_xcar_q", "om_xpts_cq",
            "om_xpts_q", "om_xpts_imp_cq", "om_xpts_imp_q", "snap4", "snap_x_imp"}
    add = lambda p: OM.FEATURES[p] + filt + ["kx_pts"]  # noqa: E731
    swap = lambda p: [n for n in OM.FEATURES[p] if n not in gone] + filt + ["kx_tgt", "kx_car", "kx_pts", "kx_pts_imp", "kx_snap_imp"]  # noqa: E731
    return add, swap


def gbparts(lab, logs):
    import lightgbm as lgb
    D, cols = lab.D, lab.cols
    car, tgt = logs["act"][:, 0], logs["act"][:, 1]
    opp = car + tgt
    out = np.full(D.n, np.nan)
    new = ["gb_car", "gb_tgt", "gb_eff", "gb_prod"]
    kw = dict(LGB, n_estimators=200, objective="regression")
    for s in E.TARGETS:
        F = np.zeros((D.n, 3))
        for pos in SKILL:
            names = OM.FEATURES[pos]
            ok = D.trainable & (D.pos == pos) & ~np.isnan(car) & (D.season < s)
            allp = D.pos == pos

            def fp(tr, te):
                if not te.any() or tr.sum() < 200:
                    return
                Xa, Xb = XM(lab, names, tr, True), XM(lab, names, te, True)
                w = E.ramp_weights(D, tr, s)
                w = w * len(w) / w.sum()
                for j, yv in enumerate((car, tgt)):
                    F[te, j] = np.maximum(lgb.LGBMRegressor(**dict(kw, min_child_samples=100)).fit(Xa, yv[tr], sample_weight=w).predict(Xb), 0)
                k = opp[tr] > 0
                m = lgb.LGBMRegressor(**dict(kw, min_child_samples=100)).fit(Xa[k], (D.actual[tr] / np.maximum(opp[tr], 1))[k],
                                                                              sample_weight=(w * opp[tr])[k])
                F[te, 2] = m.predict(Xb)
            fp(ok, allp & (D.season >= s))
            prior = sorted(set(D.season[ok].tolist()))
            if len(prior) >= 2:
                for q in prior:
                    fp(ok & (D.season != q), allp & (D.season == q))
            else:
                for par in (0, 1):
                    fp(ok & (D.week % 2 != par), allp & (D.season < s) & (D.week % 2 == par))
        for j, n in enumerate(new[:3]):
            cols.cache[n] = F[:, j]
        cols.cache["gb_prod"] = (F[:, 0] + F[:, 1]) * F[:, 2]
        p = E.walk(D, cols, lambda q: OM.FEATURES[q] + new, seasons=[s], positions=SKILL)
        k = D.season == s
        out[k] = p[k]
    return out


# ---------------------------------------------------------------------------
# Ensembles
# ---------------------------------------------------------------------------
def stack_many(lab, members):
    """Weights (0.1 grid, sum 1) over [champion] + members, chosen each week on all earlier walk-forward rows;
    the grid point nearest equal weights until STACK_MIN rows."""
    D, base = lab.D, lab.base
    arrs = [base] + list(members)
    M = len(arrs)
    grid = np.array([g for g in itertools.product(range(11), repeat=M) if sum(g) == 10]) / 10.0
    g0 = int(np.argmin(((grid - 1.0 / M) ** 2).sum(1) - 1e-6 * grid[:, 0]))
    out, path = base.copy(), {}
    for pos in MAIN:
        ok = D.graded & (D.pos == pos) & np.isin(D.season, E.TARGETS)
        for a in arrs:
            ok &= ~np.isnan(a)
        ii = np.where(ok)[0]
        ii = ii[np.lexsort((D.week[ii], D.season[ii]))]
        blend = np.column_stack([a[ii] for a in arrs]) @ grid.T
        cum = np.vstack([np.zeros(len(grid)), np.cumsum(np.abs(D.actual[ii][:, None] - blend), 0)])
        sw = D.season[ii] * 100 + D.week[ii]
        ws = []
        for v in np.unique(sw):
            first = int(np.searchsorted(sw, v))
            g = int(np.argmin(cum[first])) if first >= STACK_MIN else g0
            out[ii[sw == v]] = blend[sw == v, g]
            ws.append(grid[g])
        path[pos] = {"mean_weights": [round(float(x), 2) for x in np.mean(ws, 0)], "last_weights": [float(x) for x in ws[-1]]}
    return out, path


def avg_many(lab, members):
    out = lab.base.copy()
    st = np.vstack([lab.base] + list(members))
    k = np.isin(lab.D.pos, MAIN) & ~np.isnan(st).any(0)
    out[k] = st[:, k].mean(0)
    return out


# ---------------------------------------------------------------------------
# Ranges: quantile trees against the published kind of range
# ---------------------------------------------------------------------------
def quant(lab):
    import sim
    D, base = lab.D, lab.base
    taus = (0.10, 0.25, 0.75, 0.90)
    Qg = np.column_stack([bwalk(lab, gbm_core("quantile", alpha=t), MAIN, every=4, nan_needs=True, raw=True) for t in taus])
    Qg = np.sort(Qg, axis=1)
    m = D.graded & np.isin(D.pos, MAIN) & ~np.isnan(base) & (D.season >= 2022) & ~np.isnan(Qg).any(1)
    Qp = np.full((D.n, 4), np.nan)
    params, rp = sim._params(None), sim.load_range_params()
    for i in np.where(m)[0]:
        r = sim.published_range(str(D.pos[i]), float(base[i]), 1.0, params, rp, shown=float(base[i]))
        if r:
            Qp[i] = [r["p10"], r["p25"], r["p75"], r["p90"]]
    Qw = np.full((D.n, 4), np.nan)
    for pos in MAIN:
        for s in range(2022, P.CURRENT + 1):
            for bi, w in enumerate(C.proto_weeks(s)):
                if bi % 4 == 0:
                    tr = D.graded & (D.pos == pos) & ~np.isnan(base) & ((D.season < s) | ((D.season == s) & (D.week < w))) & (base > 0)
                    edges = np.quantile(base[tr], (0.2, 0.4, 0.6, 0.8))
                    cell = np.searchsorted(edges, base[tr])
                    tab = np.array([np.quantile((D.actual[tr] / base[tr])[cell == c], taus) for c in range(5)])
                te = m & (D.pos == pos) & (D.season == s) & (D.week == w)
                if te.any():
                    Qw[te] = tab[np.searchsorted(edges, base[te])] * base[te][:, None]
    m &= ~np.isnan(Qp).any(1) & ~np.isnan(Qw).any(1)
    res = {}
    pin = lambda Qx: sum(np.where(D.actual - Qx[:, j] >= 0, t * (D.actual - Qx[:, j]), (t - 1) * (D.actual - Qx[:, j]))  # noqa: E731
                         for j, t in enumerate(taus)) / len(taus)
    lg, lp, lw = pin(Qg), pin(Qp), pin(Qw)
    for pos in MAIN + ("ALL",):
        k = m & ((D.pos == pos) if pos != "ALL" else True)
        d = {"n": int(k.sum()), "pinball_gbm_q": round(float(lg[k].mean()), 4), "pinball_published": round(float(lp[k].mean()), 4),
             "pinball_walkforward_table": round(float(lw[k].mean()), 4)}
        for nm, ref in (("vs_published", lp), ("vs_walkforward_table", lw)):
            c = cluster_mean((ref[k] - lg[k]).tolist(), D.cluster[k].tolist())
            d[nm] = {"pct": round(c["mean"] / float(ref[k].mean()), 4), "z": None if c["z"] is None else round(c["z"], 2)}
        d["share_under_10_25_75_90"] = {nm: [round(float((D.actual[k] < Qx[k, j]).mean()), 3) for j in range(4)]
                                        for nm, Qx in (("gbm_q", Qg), ("published", Qp), ("walkforward_table", Qw))}
        res[pos] = d
    return res


# ---------------------------------------------------------------------------
# Questions
# ---------------------------------------------------------------------------
def pooled_mask(lab, a, b, m, seasons=None):
    per = C.by_season(lab.D, a, b, m, seasons or E.TARGETS)
    pl = P.pooled({Y: d for Y, d in per.items() if d.get("n")})
    return {"n": pl["n"], "pct": pl["pct"], "z": pl["z"], "mae_champion": pl["mae_a"], "mae_variant": pl["mae_b"]}


def learning_curve(lab, core, kw):
    D = lab.D
    seasons = [2025, 2026]
    preds = {}
    for k in (1, 2, 3, 4, 5):
        preds[("ridge", k)] = bwalk(lab, plain(RS.core_ridge), MAIN, every=4, calib=True, since=k, seasons=seasons)
        preds[("best", k)] = bwalk(lab, core, MAIN, since=k, seasons=seasons, **kw)
        log(f"learning curve: {k} seasons done")
    ok = D.graded & np.isin(D.season, seasons) & ~np.isnan(lab.base)
    for v in preds.values():
        ok &= ~np.isnan(v) | ~np.isin(D.pos, MAIN)
    out = {}
    for pos in MAIN + ("ALL4",):
        m = ok & ((D.pos == pos) if pos != "ALL4" else np.isin(D.pos, MAIN))
        row = {"n": int(m.sum())}
        for who in ("ridge", "best"):
            row[who] = {str(k): round(float(np.mean([np.abs(D.actual - preds[(who, k)])[m & (D.season == s)].mean() for s in seasons])), 4)
                        for k in (1, 2, 3, 4, 5)}
            row[who + "_5_vs_3"] = pooled_mask(lab, preds[(who, 3)], preds[(who, 5)], m, seasons)
            row[who + "_5_vs_4"] = pooled_mask(lab, preds[(who, 4)], preds[(who, 5)], m, seasons)
        for k in (1, 3, 5):
            row[f"best_vs_ridge_at_{k}"] = pooled_mask(lab, preds[("ridge", k)], preds[("best", k)], m, seasons)
        out[pos] = row
    return out


def noise(lab, logs, keys):
    """Three estimates of the error nobody can remove (graded rows 2021-26):
    stable: player-seasons with 10+ graded games and a snap share that moved little (SD <= 0.10): MAE around the
            season's own median with this game left out (a forecaster who already knew his level for the year).
    floor:  the same with the game left in (no constant per player-season can do better).
    oracle: a median regression given the champion's inputs AND the game's real carries, targets and snap share
            (cross-fitted by season): the error left when the workload is known in advance."""
    D, base = lab.D, lab.base
    snap = logs["act"][:, 3]
    out = {}
    for pos in MAIN:
        m = D.graded & np.isin(D.season, E.TARGETS) & (D.pos == pos) & ~np.isnan(base)
        g = defaultdict(list)
        for i in np.where(m)[0]:
            g[(keys[i], int(D.season[i]))].append(i)
        ii, loo, ins = [], [], []
        for v in g.values():
            sn = snap[v]
            if len(v) < 10 or np.isnan(sn).sum() > 2 or np.nanstd(sn) > 0.10 or (pos == "QB" and D.qb_backup[v].any()):
                continue
            y = D.actual[v]
            for a, i in enumerate(v):
                ii.append(i)
                loo.append(abs(y[a] - np.median(np.delete(y, a))))
                ins.append(abs(y[a] - np.median(y)))
        ii = np.array(ii)
        d = {"rows": int(m.sum()), "mae_champion_all": round(float(np.abs(D.actual - base)[m].mean()), 3),
             "sd_points_all": round(float(D.actual[m].std()), 2)}
        if len(ii):
            d["stable"] = {"rows": len(ii), "player_seasons": len(ii) and len({(keys[i], D.season[i]) for i in ii}),
                           "mae_champion": round(float(np.abs(D.actual - base)[ii].mean()), 3),
                           "mae_knows_season_level": round(float(np.mean(loo)), 3),
                           "mae_floor_in_sample": round(float(np.mean(ins)), 3)}
        if pos in SKILL:
            names = OM.FEATURES[pos]
            act = logs["act"]
            have = ~np.isnan(act[:, 0])
            Xo = np.column_stack([XM(lab, names, np.ones(D.n, bool)), np.nan_to_num(act[:, 0]), np.nan_to_num(act[:, 1]),
                                  np.where(np.isnan(act[:, 3]), lab.cols.col("snap4"), act[:, 3])])
            pr = np.full(D.n, np.nan)
            pc = np.full(D.n, np.nan)
            for s in E.TARGETS:
                tr = D.trainable & (D.pos == pos) & have & (D.season != s)
                te = m & have & (D.season == s)
                w = np.ones(int(tr.sum()))
                pr[te] = RS.core_lad(Xo[tr], D.actual[tr], w, {"pos": pos})(Xo[te])
                pc[te] = RS.core_lad(Xo[tr][:, :len(names)], D.actual[tr], w, {"pos": pos})(Xo[te][:, :len(names)])
            k = m & ~np.isnan(pr)
            d["oracle_workload"] = {"rows": int(k.sum()), "mae_champion": round(float(np.abs(D.actual - base)[k].mean()), 3),
                                    "mae_same_fit_without_workload": round(float(np.abs(D.actual - pc)[k].mean()), 3),
                                    "mae_knows_workload": round(float(np.abs(D.actual - pr)[k].mean()), 3)}
        out[pos] = d
    return out


def where(lab, pred):
    D, base = lab.D, lab.base
    ev = [OV.events(r) for r in D.rows]
    masks = {"projected under 6": base < 6, "projected 6-12": (base >= 6) & (base < 12), "projected 12-18": (base >= 12) & (base < 18),
             "projected 18+": base >= 18, "Weeks 2-4": D.week <= 4, "Weeks 5+": D.week > 4}
    for e in OV.EVENTS:
        masks[e] = np.array([x[e] for x in ev])
    masks["no event"] = ~np.any([masks[e] for e in OV.EVENTS], axis=0)
    out = {}
    for pos in MAIN:
        for name, k in masks.items():
            m = D.graded & np.isin(D.season, E.TARGETS) & (D.pos == pos) & ~np.isnan(base) & ~np.isnan(pred) & k
            if m.sum() >= 100:
                out[f"{pos}|{name}"] = pooled_mask(lab, base, pred, m)
    return out


# ---------------------------------------------------------------------------
def main():
    global KEYS, lab_season
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", default=None)
    ap.add_argument("--best", default="gbm_l1")
    ap.add_argument("--tag", default="")
    a = ap.parse_args()
    want = lambda k: not a.only or k in a.only  # noqa: E731
    t0 = time.time()
    lab = RS.Lab()
    D, base = lab.D, lab.base
    keys = RS.player_keys(lab)
    KEYS, lab_season = np.array([str(k) for k in keys]), D.season
    code_cols(lab)
    part = OUT.with_suffix(f".{a.tag}.json") if a.tag else OUT
    predf = PRED.with_name(f"research_models2_preds{a.tag}.npz")
    res = json.loads(part.read_text()) if part.exists() else {"variants": {}}
    preds = dict(np.load(predf)) if predf.exists() else {}

    def save():
        part.write_text(json.dumps(E._clean(res), indent=1, default=str))

    def keep(name, pred, positions, extra=None, secs=None):
        pred = lab.full(pred, positions)
        preds[name] = pred
        sc = lab.score(pred, positions)
        res["variants"][name] = {"positions": sc, **(extra or {}), "seconds": None if secs is None else round(secs)}
        log(RS.line(name, sc), f"({time.time() - t0:.0f}s)")
        save()
        np.savez_compressed(predf, **preds)

    def run(name, positions, fn, extra=None):
        t = time.time()
        keep(name, fn(), positions, extra, time.time() - t)

    logs = build_logs(lab, keys) if any(want(k) for k in ("kal", "td", "gbparts", "lags", "noise")) else None
    if logs is not None:
        ACT["tds"] = logs["act"][:, 2]
        for j in range(LAGS):
            for f, n in enumerate(("pts", "tgt", "car", "tsh", "csh", "snap")):
                EXTRA[f"lag{j + 1}_{n}"] = logs["lag"][:, j, f]
        EXTRA["lag_n"] = logs["ng"]
    if want("control"):
        tab = E.by_pos_season(D, base, base.copy(), positions=ALL)
        r1 = lab.full(bwalk(lab, plain(RS.core_ridge), ALL, every=1, calib=True), ALL)
        res["control"] = {"zero": all(not (tab[p]["pooled"].get("gain") or 0) and not (tab[p]["pooled"].get("z") or 0) for p in ALL + ("ALL",)),
                          "ridge_1w_max_abs_diff": float(np.nanmax(np.abs(r1 - base))),
                          "champion_mae": {p: tab[p]["pooled"]["mae_a"] for p in ALL}, "rows": {p: tab[p]["pooled"]["n"] for p in ALL}}
        log("control:", json.dumps(res["control"]))
        run("ridge_4w", ALL, lambda: bwalk(lab, plain(RS.core_ridge), ALL, every=4, calib=True))
    if want("gbm"):
        run("gbm_l1", ALL, lambda: bwalk(lab, gbm_core("l1"), ALL, nan_needs=True))
        run("gbm_l2cal", ALL, lambda: bwalk(lab, gbm_core("regression"), ALL, calib=True, nan_needs=True))
        prm, tab = inner_params(lab)
        run("gbm_l1_inner", ALL, lambda: bwalk(lab, gbm_core("l1", params=prm), ALL, nan_needs=True), {"chosen_trees_leaves": tab})
        raw = lambda p: OM.FEATURES[p] + [n for n in (RAW_QB if p == "QB" else RAW_COMMON + sorted(  # noqa: E731
            set(sum((OM.FEATURES[q] for q in SKILL), [])))) if n not in OM.FEATURES[p]]
        run("gbm_l1_raw", MAIN, lambda: bwalk(lab, gbm_core("l1"), MAIN, nan_needs=True, names_fn=raw),
            {"inputs": {p: len(raw(p)) for p in MAIN}})
    if want("rf"):
        run("rf_med", ALL, lambda: bwalk(lab, forest_core("rf"), ALL, calib=True))
        run("et_med", ALL, lambda: bwalk(lab, forest_core("et"), ALL, calib=True))
    if want("mlp"):
        run("mlp_l1", ALL, lambda: bwalk(lab, mlp_core, ALL))
    if want("knn"):
        run("knn50", ALL, lambda: bwalk(lab, knn_core(False), ALL, every=1))
        run("knn50_w", ALL, lambda: bwalk(lab, knn_core(True), ALL, every=1))
    if want("mix"):
        for nm, sl in (("mix_int", False), ("mix_slope", True)):
            run(nm, MAIN, lambda sl=sl: bwalk(lab, mix_core(sl), MAIN, every=1, calib=True))
            res["variants"][nm]["sd_intercept_slope_noise_last_fit"] = {p: [round(x, 2) for x in MIX_LOG[(p, sl)][-1]] for p in MAIN}
            save()
    if want("kal"):
        add, swap = kal_cols(lab, logs)
        run("kal_add", SKILL, lambda: E.walk(D, lab.cols, add, positions=SKILL))
        run("kal_swap", SKILL, lambda: E.walk(D, lab.cols, swap, positions=SKILL))
    if want("td"):
        run("td_part", SKILL, lambda: bwalk(lab, td_core(False), SKILL, every=1, calib=True))
        run("td_in", SKILL, lambda: bwalk(lab, td_core(True), SKILL, every=1, calib=True))
    if want("gbparts"):
        run("gbparts_in", SKILL, lambda: gbparts(lab, logs))
    if want("lags"):
        lg = [f"lag{j + 1}_{n}" for j in range(LAGS) for n in ("pts", "tgt", "car", "tsh", "csh", "snap")] + ["lag_n"]
        run("gbm_lags", MAIN, lambda: bwalk(lab, gbm_core("l1"), MAIN, nan_needs=True, names_fn=lambda p: OM.FEATURES[p] + lg))
    if want("gp"):
        run("gp_res", MAIN, lambda: bwalk(lab, gp_core, MAIN, every=99, calib=True))
    if want("quant"):
        res["quantile_ranges"] = quant(lab)
        log(json.dumps(res["quantile_ranges"]))
        save()
    cores = {"gbm_l1": (gbm_core("l1"), {"nan_needs": True}), "gbm_l2cal": (gbm_core("regression"), {"nan_needs": True, "calib": True}),
             "mlp_l1": (mlp_core, {}), "rf_med": (forest_core("rf"), {"calib": True}),
             "mix_slope": (mix_core(True), {"every": 1, "calib": True}), "mix_int": (mix_core(False), {"every": 1, "calib": True})}
    if want("ens"):
        allp = {}
        for f in sorted(CACHE.glob("research_models2_preds*.npz")):
            allp.update(dict(np.load(f)))
        allv = {}
        for f in sorted(OUT.parent.glob("research_model_types*.json")):
            allv.update(json.loads(f.read_text()).get("variants", {}))
        if all(n in allp for n in PRE):
            mem = [allp[n] for n in PRE]
            run("avg_pre", MAIN, lambda: avg_many(lab, mem), {"members": ["champion", *PRE]})
            p, path = stack_many(lab, mem)
            keep("stack_pre", p, MAIN, {"members": ["champion", *PRE], "weights": path})
        single = [n for n in allp if not n.startswith(("avg_", "stack_", "ridge_"))]
        tot = {}
        for n in single:
            sc = lab.score(lab.full(allp[n], MAIN), MAIN)
            tot[n] = sc["ALL"]["pct"]
        top = sorted(tot, key=lambda n: -tot[n])[:3]
        res["all_four_pooled_pct"] = {n: tot[n] for n in sorted(tot, key=lambda n: -tot[n])}
        mem = [lab.full(allp[n], MAIN) for n in top]
        run("avg_best", MAIN, lambda: avg_many(lab, mem), {"members": ["champion", *top], "selected_on_test_rows": True})
        p, path = stack_many(lab, mem)
        keep("stack_best", p, MAIN, {"members": ["champion", *top], "weights": path, "selected_on_test_rows": True})
    if want("lc"):
        core, kw = cores[a.best]
        res["learning_curve"] = {"best": a.best, "test_seasons": [2025, 2026], "table": learning_curve(lab, core, kw)}
        log(json.dumps(res["learning_curve"]))
        save()
    if want("noise"):
        res["noise_ceiling"] = noise(lab, logs, keys)
        log(json.dumps(res["noise_ceiling"]))
        save()
    if want("where"):
        allp = {}
        for f in sorted(CACHE.glob("research_models2_preds*.npz")):
            allp.update(dict(np.load(f)))
        res["where"] = {n: where(lab, allp[n]) for n in a.best.split(",") if n in allp}
        log(json.dumps(res["where"]))
        save()
    log(f"wrote {part} ({time.time() - t0:.0f}s)")


if __name__ == "__main__":
    main()
