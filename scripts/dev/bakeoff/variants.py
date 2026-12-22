"""Bake-off variants (offline). Each follows its entry in reports/registry/foundation_bakeoff_20261205.json."""
from __future__ import annotations

import json

import numpy as np

import data as D
import engines as E
import run as R

REG = R.REG
_MATS = {}


def mat(pos):
    if pos not in _MATS:
        _MATS[pos] = D.Mat(pos)
    return _MATS[pos]


def grid_of(spec):
    g = spec.get("grid")
    if not isinstance(g, dict):
        return [{}]
    keys = [k for k in g if isinstance(g[k], list)]
    out = [{}]
    for k in keys:
        out = [dict(o, **{k: v}) for o in out for v in g[k]]
    return out


class Variant:
    code = None
    cols = None            # a function (M) -> column indexes; None = F1

    def __init__(self, code=None, name=None, cols=None):
        self.code = code or self.code
        self.spec = REG["variants"][self.code]
        self.name = name or self.code
        self.refit = self.spec.get("refit", "weekly")
        if cols:
            self.cols = cols

    def mat(self, pos):
        return mat(pos)

    def grid(self, pos):
        return grid_of(self.spec)

    def X(self, M):
        if self.cols is None:
            return M.X
        key = ("X", self.name)
        if key not in M.__dict__:
            M.__dict__[key] = M.X[:, self.cols(M)]
        return M.__dict__[key]

    def row_weights(self, M):
        """Extra weight per row on top of the ramp weights, or None (every variant but L2: none)."""
        return None

    def prep(self, M, tr, te, s):
        w = D.ramp_weights(M.season[tr], M.week[tr], s)
        rw = self.row_weights(M)
        if rw is not None:
            w = w * rw[tr]
        w = E.norm_w(w)
        X = self.X(M)
        P = E.Prep(X[tr], w)
        return P, P.Z, P.apply(X[te]), M.y[tr], w


class Ridge(Variant):
    code = "L1"

    def fit_predict(self, M, tr, te, s, fw, grid):
        P, Z, Zt, y, w = self.prep(M, tr, te, s)
        out = []
        for g, m in zip(grid, E.ridge(Z, y, w, [g["lam"] for g in grid])):
            cal = E.shift_fit(E.lin(m, Z), y, M.season[tr], s)
            out.append(E.shift_apply(cal, E.lin(m, Zt)))
        return out


class Lad(Variant):
    code = "L2"
    target = staticmethod(lambda y: y)
    back = staticmethod(lambda v: np.maximum(v, 0.0))

    def row_weights(self, M):
        """blend_model.STARTER_W_POS (off: None): the week's top STARTER_TOP rows by the Base model's walk-forward
        number weigh STARTER_W. L2 only; the walk (`extend`) and the export (train_blend.fit_l2) both fit through
        prep, so they can't differ."""
        import blend_model as BM
        sw = BM.starter_w(M.pos) if self.code == "L2" else None
        if sw is None:
            return None
        key = ("starter_w", tuple(sw))
        if key not in M.__dict__:
            flags = BM.starter_flags(M.season.tolist(), M.week.tolist(), list(M.pid), M.champ.tolist(), sw[0])
            M.__dict__[key] = np.where(np.array(flags, bool), sw[1], 1.0)
        return M.__dict__[key]

    def extra(self, M, P, tr, te):
        return None

    def fit_predict(self, M, tr, te, s, fw, grid):
        P, Z, Zt, y, w = self.prep(M, tr, te, s)
        y = self.target(y)
        lams = [g["lam"] for g in grid]
        starts = E.ridge(Z, y, w, [4.0 * l for l in lams])
        return [self.back(E.lin(m, Zt)) for m in E.lad(Z, y, w, lams, starts)]


class LadLog(Lad):
    code = "A5"
    target = staticmethod(lambda y: np.log1p(np.maximum(y, 0.0)))
    back = staticmethod(lambda v: np.maximum(np.expm1(v), 0.0))


class LadX(Lad):
    """L5: F1 + the registered interactions (from the legacy columns, the champion's fills)."""
    code = "L5"

    def X(self, M):
        if "X5" not in M.__dict__:
            V, _ = E.legacy_values(M, M.legacy)
            if M.pos == "QB":
                names = [n for n in ("recent", "xfp", "implied", "coach", "wind", "short_rest", "li", "spread", "total",
                                     "opp_allowed", "rec_out", "qb_own")]
                a, b = V["qb_start"] >= 0.5, M.week <= 4
            else:
                names = [n for n in REG["volume"] if n in V]
                a, b = V["om_lead"] >= 0.5, V["om_g"] < 4
            ext = [V[n] * f for n in names for f in (a, b)]
            M.__dict__["X5"] = np.hstack([M.X, np.column_stack(ext).astype(np.float32)])
        return M.__dict__["X5"]


def pen_groups(M):
    return np.array([D.PEN_GROUP.get(g, "x") for g in M.groups])


GROUP_ORDER = ["legacy", "player", "role", "avail", "scheme", "team", "opp", "lines", "x"]


class Pcr(Variant):
    code = "L6"

    def fit_predict(self, M, tr, te, s, fw, grid):
        P, Z, Zt, y, w = self.prep(M, tr, te, s)
        g = pen_groups(M)[P.keep]
        out = {}
        for share in sorted({q["share"] for q in grid}):
            S, St = [], []
            for name in GROUP_ORDER:
                k = g == name
                if not k.any():
                    continue
                Zg = Z[:, k]
                e, V = np.linalg.eigh(Zg.T @ (w[:, None] * Zg) / w.sum())
                e, V = np.maximum(e[::-1], 0.0), V[:, ::-1]
                m = int(np.searchsorted(np.cumsum(e) / e.sum(), share) + 1)
                sc = np.sqrt(np.maximum(e[:m], 1e-12))
                S.append(Zg @ V[:, :m] / sc); St.append(Zt[:, k] @ V[:, :m] / sc)
            S, St = np.hstack(S), np.clip(np.hstack(St), -E.CLIP, E.CLIP)
            lams = [q["lam"] for q in grid if q["share"] == share]
            for lam, m in zip(lams, E.lad(S, y, w, lams, E.ridge(S, y, w, [4.0 * l for l in lams]))):
                out[(share, lam)] = np.maximum(E.lin(m, St), 0.0)
        return [out[(q["share"], q["lam"])] for q in grid]


class Enet(Variant):
    code = "L3"

    def fit_predict(self, M, tr, te, s, fw, grid):
        from sklearn.linear_model import ElasticNet
        P, Z, Zt, y, w = self.prep(M, tr, te, s)
        out = []
        for g in grid:
            m = ElasticNet(alpha=g["alpha"], l1_ratio=g["l1_ratio"], max_iter=2000, tol=1e-3).fit(Z, y, sample_weight=w)
            cal = E.shift_fit(m.predict(Z), y, M.season[tr], s)
            out.append(E.shift_apply(cal, m.predict(Zt)))
        return out


VARIANTS = {}


def register(v):
    VARIANTS[v.name] = v
    return v


for _c in (Ridge, Lad, LadX, Pcr, Enet, LadLog):
    register(_c())


# ------------------------------------------------------------------------------------------- controls
def controls(pos, log=print):
    M = mat(pos)
    import own_model as OM
    V, rows = E.legacy_values(M, sorted(set(OM.FEATURES[pos]) | {"qb_own"}))
    for s in D.TARGETS:
        if R.unit_path("champ_fs", pos, s, "final").exists():
            continue
        idx, pr = [], []
        for fw, tw in R.blocks(M, s, "weekly"):
            tr, te = M.before(s, fw), M.test(s, fw)
            m = E.champ_fs_fit(M, V, tr, s)
            if m is None or not te.any():
                continue
            idx.append(np.where(te)[0]); pr.append(E.champ_fs_predict(M, V, rows, m, te))
        R.save_unit("champ_fs", pos, s, "final", np.concatenate(idx), {"{}": np.concatenate(pr)}, {})
    fs = R.final_preds("champ_fs", pos, M)
    k = M.graded & np.isin(M.season, D.TARGETS)
    miss = int((np.isnan(M.champ[k]) | np.isnan(fs[k])).sum())
    d = np.abs(fs[k] - M.champ[k])
    res = {"pos": pos, "rows": int(k.sum()), "without_a_number": miss, "champ_vs_itself": float(np.nansum(np.abs(M.champ[k] - M.champ[k]))),
           "champ_fs_max_abs_diff": float(np.nanmax(d)), "rows_over_1e-9": int((d > 1e-9).sum()),
           "bm_champ_equals_champ": bool(np.allclose(M.champ[k], M.bm_champ[k], equal_nan=True, atol=0, rtol=0))}
    log(json.dumps(res), flush=True)
    (D.OUT / f"controls_{pos}.json").write_text(json.dumps(res))
    return res


POST = {}


# ------------------------------------------------------------------------------------------- trees
def volume_cols(M):
    names = ["recent", "xfp", "implied", "qb_own"] if M.pos == "QB" else REG["volume"]
    return [M.ci[n] for n in names if n in M.ci]


class Gbm(Variant):
    code = "M1"
    mono = False
    resid = False

    def grid(self, pos):
        return grid_of(REG["variants"]["M2" if self.resid else "M1"])

    def fit_predict(self, M, tr, te, s, fw, grid):
        import lightgbm as lgb
        w = E.norm_w(D.ramp_weights(M.season[tr], M.week[tr], s))
        Xtr, Xte, y = M.X[tr], M.X[te], M.y[tr]
        init_tr = init_te = None
        if self.resid:
            lam = json.loads(R.choose("L2", M.pos, s, M, default={"lam": 300}))["lam"]
            P = E.Prep(Xtr, w)
            m = E.lad(P.Z, y, w, [lam], E.ridge(P.Z, y, w, [4.0 * lam]))[0]
            init_tr, init_te = E.lin(m, P.Z), E.lin(m, P.apply(Xte))
        out = {}
        for leaves, leaf in sorted({(g["leaves"], g["min_leaf"]) for g in grid}):
            prm = {"objective": "regression_l1", "learning_rate": 0.03, "num_leaves": leaves, "min_data_in_leaf": leaf,
                   "feature_fraction": 0.5, "max_bin": 63, "verbose": -1, "num_threads": 1, "seed": 1}
            if self.mono:
                mc = [0] * M.X.shape[1]
                for i in volume_cols(M):
                    mc[i] = 1
                prm["monotone_constraints"] = mc
            ds = lgb.Dataset(Xtr, label=y, weight=w, init_score=init_tr)
            trees = sorted({g["trees"] for g in grid if (g["leaves"], g["min_leaf"]) == (leaves, leaf)})
            b = lgb.train(prm, ds, num_boost_round=max(trees))
            for t in trees:
                p = b.predict(Xte, num_iteration=t)
                out[(leaves, leaf, t)] = np.maximum(p + (init_te if self.resid else 0.0), 0.0)
        return [out[(g["leaves"], g["min_leaf"], g["trees"])] for g in grid]


class GbmRes(Gbm):
    code = "M2"
    resid = True


class GbmMono(Variant):
    """M3. LightGBM refuses monotone constraints with the l1 objective, so this one uses scikit-learn's
    histogram boosting (absolute error; the same rate, column share, bins and grid as M1)."""
    code = "M3"

    def grid(self, pos):
        return grid_of(REG["variants"]["M1"])

    def fit_predict(self, M, tr, te, s, fw, grid):
        from sklearn.ensemble import HistGradientBoostingRegressor
        w = E.norm_w(D.ramp_weights(M.season[tr], M.week[tr], s))
        mc = np.zeros(M.X.shape[1], int)
        mc[volume_cols(M)] = 1
        ok = ~np.isnan(M.X[tr]).all(0)          # a column with no training value can't be binned
        Xtr, Xte, mc = M.X[tr][:, ok], M.X[te][:, ok], mc[ok]
        out = {}
        for leaves, leaf in sorted({(g["leaves"], g["min_leaf"]) for g in grid}):
            trees = sorted({g["trees"] for g in grid if (g["leaves"], g["min_leaf"]) == (leaves, leaf)})
            m = HistGradientBoostingRegressor(loss="absolute_error", learning_rate=0.03, max_iter=max(trees), max_leaf_nodes=leaves,
                                              min_samples_leaf=leaf, max_features=0.5, max_bins=63, monotonic_cst=mc,
                                              early_stopping=False, random_state=1).fit(Xtr, M.y[tr], sample_weight=w)
            for t, p in enumerate(m.staged_predict(Xte), 1):
                if t in trees:
                    out[(leaves, leaf, t)] = np.maximum(p, 0.0)
        return [out[(g["leaves"], g["min_leaf"], g["trees"])] for g in grid]


class ExtraTrees(Variant):
    code = "M4"

    def fit_predict(self, M, tr, te, s, fw, grid):
        from sklearn.ensemble import ExtraTreesRegressor
        w = E.norm_w(D.ramp_weights(M.season[tr], M.week[tr], s))
        Xtr = M.X[tr]
        fill = np.nan_to_num(np.nanmean(np.where(np.isfinite(Xtr), Xtr, np.nan), 0))
        Xtr, Xte = np.where(np.isnan(Xtr), fill, Xtr), np.where(np.isnan(M.X[te]), fill, M.X[te])
        out = []
        for g in grid:
            m = ExtraTreesRegressor(n_estimators=100 if len(grid) > 1 else 300, min_samples_leaf=g["min_leaf"],
                                    max_features=g["max_features"], n_jobs=1, random_state=1).fit(Xtr, M.y[tr], sample_weight=w)
            out.append(np.maximum(np.median(np.stack([t.predict(Xte) for t in m.estimators_]), 0), 0.0))
        return out


# ------------------------------------------------------------------------------------------- small networks
def mlp_train(X, y, w, width, dropout, seed, emb=None, epochs=40, batch=256, lr=1e-3, wd=1e-3):
    """L1 loss, Adam, decoupled weight decay. emb: [(index array, table size)] learned 4-number embeddings
    (index -1 = unseen: zeros). Returns a predict(X, emb indexes) function."""
    rng = np.random.default_rng(seed)
    n, p = X.shape
    emb = emb or []
    tabs = [rng.normal(0, 0.05, (size, 4)) for _, size in emb]
    dims = [p + 4 * len(emb)] + list(width) + [1]
    Ws = [rng.normal(0, np.sqrt(2.0 / dims[i]), (dims[i], dims[i + 1])) for i in range(len(dims) - 1)]
    bs = [np.zeros(d) for d in dims[1:]]
    bs[-1][0] = np.median(y)
    prm = Ws + bs + tabs
    mom = [np.zeros_like(a) for a in prm]
    vel = [np.zeros_like(a) for a in prm]
    step = 0

    def inp(Xb, idxs):
        parts = [Xb] + [np.where((ix >= 0)[:, None], t[np.maximum(ix, 0)], 0.0) for ix, t in zip(idxs, tabs)]
        return np.hstack(parts) if tabs else Xb

    for _ in range(epochs):
        order = rng.permutation(n)
        for a in range(0, n, batch):
            k = order[a:a + batch]
            idxs = [ix[k] for ix, _ in emb]
            h = [inp(X[k], idxs)]
            masks = []
            for i in range(len(Ws) - 1):
                z = np.maximum(h[-1] @ Ws[i] + bs[i], 0.0)
                if dropout:
                    mk = (rng.random(z.shape) >= dropout) / (1.0 - dropout)
                    z = z * mk
                    masks.append(mk)
                h.append(z)
            out = (h[-1] @ Ws[-1] + bs[-1])[:, 0]
            g = (np.sign(out - y[k]) * w[k] / len(k))[:, None]
            gW, gb = [None] * len(Ws), [None] * len(Ws)
            for i in range(len(Ws) - 1, -1, -1):
                gW[i], gb[i] = h[i].T @ g, g.sum(0)
                if i:
                    g = g @ Ws[i].T
                    g = g * (h[i] > 0)
                    if dropout:
                        g = g * masks[i - 1]
                else:
                    g0 = g @ Ws[0].T
            gt = []
            for j, (ix, t) in enumerate(zip(idxs, tabs)):
                gg = np.zeros_like(t)
                sl = g0[:, p + 4 * j:p + 4 * j + 4]
                ok = ix >= 0
                np.add.at(gg, ix[ok], sl[ok])
                gt.append(gg)
            step += 1
            for j, (a_, g_) in enumerate(zip(prm, gW + gb + gt)):
                mom[j] = 0.9 * mom[j] + 0.1 * g_
                vel[j] = 0.999 * vel[j] + 0.001 * g_ * g_
                upd = lr * (mom[j] / (1 - 0.9 ** step)) / (np.sqrt(vel[j] / (1 - 0.999 ** step)) + 1e-8)
                if j < len(Ws):
                    a_ *= 1.0 - lr * wd
                a_ -= upd

    def predict(Xt, idxs=()):
        h = inp(Xt, list(idxs))
        for i in range(len(Ws) - 1):
            h = np.maximum(h @ Ws[i] + bs[i], 0.0)
        return (h @ Ws[-1] + bs[-1])[:, 0]
    return predict


class Mlp(Variant):
    code = "M5"
    embed = False

    def grid(self, pos):
        return grid_of(REG["variants"]["M5"])

    def fit_predict(self, M, tr, te, s, fw, grid):
        P, Z, Zt, y, w = self.prep(M, tr, te, s)
        gaps = np.isnan(M.X[tr])
        cand = np.where(gaps.mean(0) >= 0.05)[0]
        _, first = np.unique(gaps[:, cand], axis=1, return_index=True)
        fl = cand[np.sort(first)]
        A = np.hstack([Z, gaps[:, fl].astype(float)])
        At = np.hstack([Zt, np.isnan(M.X[te][:, fl]).astype(float)])
        emb, embt = [], []
        if self.embed:
            for keys in (M.pid, np.char.add(M.team, M.season.astype(str)), np.char.add(M.opp, M.season.astype(str))):
                u, inv = np.unique(keys[tr], return_inverse=True)
                emb.append((inv, len(u)))
                pos_ = np.searchsorted(u, keys[te])
                pos_ = np.where((pos_ < len(u)) & (u[np.minimum(pos_, len(u) - 1)] == keys[te]), pos_, -1)
                embt.append(pos_)
        out = []
        for g in grid:
            ps = [mlp_train(A, y, w, g["width"], g["dropout"], seed, emb)(At, embt) for seed in (1, 2, 3)]
            out.append(np.maximum(np.mean(ps, 0), 0.0))
        return out


class MlpEmbed(Mlp):
    code = "M6"
    embed = True


# ------------------------------------------------------------------------------------------- actuarial
def opps(M):
    o = np.nan_to_num(M.part("y_tgt")) + np.nan_to_num(M.part("y_car"))
    return o + np.nan_to_num(M.part("y_pass_att")) if M.pos == "QB" else o


def tds(M):
    return sum(np.nan_to_num(M.part(k)) for k in ("y_rec_td", "y_rush_td", "y_pass_td"))


class Parts(Variant):
    code = "A1"

    def fit_predict(self, M, tr, te, s, fw, grid):
        from sklearn.linear_model import GammaRegressor, PoissonRegressor
        P, Z, Zt, y, w = self.prep(M, tr, te, s)
        O, T = opps(M)[tr], tds(M)[tr]
        sev = np.maximum((y - 6.0 * T) / np.maximum(O, 1.0), 0.01)
        has = O > 0
        out = []
        for g in grid:
            a = g["alpha"]
            mo = PoissonRegressor(alpha=a, max_iter=100).fit(Z, O, sample_weight=w)
            mt = PoissonRegressor(alpha=a, max_iter=100).fit(Z, T, sample_weight=w)
            ms = GammaRegressor(alpha=a, max_iter=100).fit(Z[has], sev[has], sample_weight=(w * O)[has])

            def mean(Zx):
                return mo.predict(Zx) * ms.predict(Zx) + 6.0 * mt.predict(Zx)
            cal = E.shift_fit(mean(Z), y, M.season[tr], s)
            out.append(E.shift_apply(cal, mean(Zt)))
        return out


class Tweedie(Variant):
    code = "A2"

    def fit_predict(self, M, tr, te, s, fw, grid):
        from sklearn.linear_model import TweedieRegressor
        P, Z, Zt, y, w = self.prep(M, tr, te, s)
        out = []
        for g in grid:
            m = TweedieRegressor(power=g["power"], alpha=g["alpha"], link="log", max_iter=100).fit(Z, np.maximum(y, 0.0), sample_weight=w)
            cal = E.shift_fit(m.predict(Z), y, M.season[tr], s)
            out.append(E.shift_apply(cal, m.predict(Zt)))
        return out


class Hurdle(Variant):
    code = "A6"

    def score(self, M):
        role = opps(M) >= 3
        return lambda idx, p: -(np.where(role[idx], np.log(np.clip(p, 1e-6, 1)), np.log(np.clip(1 - p, 1e-6, 1))))

    def fit_predict(self, M, tr, te, s, fw, grid):
        from sklearn.linear_model import LogisticRegression
        P, Z, Zt, y, w = self.prep(M, tr, te, s)
        role = opps(M)[tr] >= 3
        tune = len(grid) > 1
        if not tune:
            lam = json.loads(R.choose("L2", M.pos, s, M))["lam"]
            l2 = np.maximum(E.lin(E.lad(Z, y, w, [lam], E.ridge(Z, y, w, [4.0 * lam]))[0], Zt), 0.0)
            wr = E.norm_w(w[role])
            cond = np.maximum(E.lin(E.lad(Z[role], y[role], wr, [lam], E.ridge(Z[role], y[role], wr, [4.0 * lam]))[0], Zt), 0.0)
        out = []
        for g in grid:
            pr = LogisticRegression(C=g["C"], max_iter=200).fit(Z, role, sample_weight=w).predict_proba(Zt)[:, 1]
            out.append(pr if tune else np.where(l2 < 6.0, pr * cond, l2))
        return out


# ------------------------------------------------------------------------------------------- mixed models (backfitting)
def shrunk_means(e, w, g):
    """Random intercepts by moments: (effect per group id, group ids)."""
    u, inv = np.unique(g, return_inverse=True)
    n = np.bincount(inv, weights=w)
    m = np.bincount(inv, weights=w * e) / n
    within = float((w * (e - m[inv]) ** 2).sum() / max(w.sum() - len(u), 1.0))
    tau = float(np.average((m - np.average(m, weights=n)) ** 2, weights=n) - within * len(u) / n.sum())
    if tau <= 1e-9:
        return np.zeros(len(u)), u, inv
    return n / (n + within / tau) * m, u, inv


def shrunk_slopes(e, w, g, x):
    u, inv = np.unique(g, return_inverse=True)
    sxx = np.bincount(inv, weights=w * x * x)
    sxe = np.bincount(inv, weights=w * x * e)
    ok = sxx > 1e-6
    raw = np.where(ok, sxe / np.maximum(sxx, 1e-6), 0.0)
    sig = float((w * e * e).sum() / w.sum())
    tau = float(np.var(raw[ok]) - sig * np.mean(1.0 / sxx[ok])) if ok.any() else 0.0
    if tau <= 1e-9:
        return np.zeros(len(u)), u, inv
    return sxe / (sxx + sig / tau), u, inv


def lookup(u, eff, keys):
    pos_ = np.searchsorted(u, keys)
    hit = (pos_ < len(u)) & (u[np.minimum(pos_, len(u) - 1)] == keys)
    return np.where(hit, eff[np.minimum(pos_, len(u) - 1)], 0.0)


class Mixed(Variant):
    code = "H1"
    nested = False

    def fit_predict(self, M, tr, te, s, fw, grid):
        P, Z, Zt, y, w = self.prep(M, tr, te, s)
        lam = json.loads(R.choose("L1", M.pos, s, M))["lam"]
        ts = np.char.add(M.team, M.season.astype(str))
        os_ = np.char.add(M.opp, M.season.astype(str))
        factors = [("pid", M.pid)] + ([("ts", ts), ("os", os_)] if self.nested else [])
        vcol = M.ci["qb_own" if M.pos == "QB" else "vol"]
        x = np.nan_to_num((M.X[:, vcol] - P.mu[vcol]) / (P.sd[vcol] or 1.0)).astype(float)
        eff = {k: np.zeros(tr.sum()) for k, _ in factors}
        slope = np.zeros(tr.sum())
        tabs = {}
        for _ in range(3):
            tot = sum(eff.values()) + slope
            m = E.ridge(Z, y - tot, w, [lam])[0]
            e = y - E.lin(m, Z)
            for k, keys in factors:
                others = sum(v for kk, v in eff.items() if kk != k) + slope
                ef, u, inv = shrunk_means(e - others, w, keys[tr])
                eff[k], tabs[k] = ef[inv], (u, ef)
            if not self.nested:
                sl, u, inv = shrunk_slopes(e - sum(eff.values()), w, M.pid[tr], x[tr])
                slope, tabs["slope"] = sl[inv] * x[tr], (u, sl)
        fit_in = E.lin(m, Z) + sum(eff.values()) + slope
        pred = E.lin(m, Zt) + sum(lookup(*tabs[k], keys[te]) for k, keys in factors)
        if not self.nested:
            pred = pred + lookup(*tabs["slope"], M.pid[te]) * x[te]
        return [E.shift_apply(E.shift_fit(fit_in, y, M.season[tr], s), pred)]


class MixedNested(Mixed):
    code = "H2"
    nested = True


for _c in (Gbm, GbmRes, GbmMono, ExtraTrees, Mlp, MlpEmbed, Parts, Tweedie, Hurdle, Mixed, MixedNested):
    register(_c())

class Wave2(object):
    """A second-wave copy of a variant: the grid from the registry's second_wave entry, its own name on disk."""

    def __new__(cls, base, code):
        spec = next(e for e in REG["second_wave"] if e["code"] == code)
        v = base()
        v.name = code
        v.grid = lambda pos, g=grid_of(spec): g
        return v


class LadEnet(Variant):
    """L7 (second wave): LAD with an elastic-net penalty, by reweighted elastic-net fits."""
    code = "L3"            # the registered refit class of the elastic net (4w); the spec is the second-wave entry

    def fit_predict(self, M, tr, te, s, fw, grid):
        from sklearn.linear_model import ElasticNet
        P, Z, Zt, y, w = self.prep(M, tr, te, s)
        n = len(y)
        out = []
        for g in grid:
            m = ElasticNet(alpha=g["alpha"], l1_ratio=g["l1_ratio"], max_iter=1000, tol=1e-3, warm_start=True)
            r = y - np.median(y)
            for _ in range(10):
                a = w / np.maximum(np.abs(r), 0.25)
                m.set_params(alpha=g["alpha"] * n / a.sum())
                m.fit(Z, y, sample_weight=a)
                r = y - m.predict(Z)
            out.append(np.maximum(m.predict(Zt), 0.0))
        return out


register(Wave2(LadEnet, "L7"))
register(Wave2(Enet, "L3b"))
register(Wave2(LadLog, "A5b"))
register(Wave2(Ridge, "L1b"))
register(Wave2(Lad, "L2b"))
register(Wave2(Tweedie, "A2b"))

# ------------------------------------------------------------------------------------------- ablations
def _is_scheme(M):
    return np.array([g in D.SCHEME_GROUPS or (c.startswith("x_") and c != "x_a_r_inj_shr") for c, g in zip(M.cols, M.groups)])


ABLATIONS = {"-scheme": lambda M: np.where(~_is_scheme(M))[0],
             "F0+scheme": lambda M: np.where(_is_scheme(M) | (M.groups == "legacy"))[0],
             "-new": lambda M: np.where(M.groups == "legacy")[0]}


# history-vs-live sensitivity (store report 9 and 12): each drops the columns that are better informed in history
# than a live build would be. An upper bound on what that advantage is worth to the variant.
LINE_COLS = {"implied", "spread", "total", "li", "opp_implied", "snap_x_imp", "opp_x_imp", "om_opp_x_imp", "om_xpts_imp_q",
             "om_xpts_imp_cq", "g_home_wp", "g_shootout", "g_spread_abs", "g_spread_home", "g_total", "t_g_dog7", "t_g_fav7",
             "t_g_implied", "t_g_li", "t_g_opp_implied", "t_g_spread", "t_g_wp"}
WEATHER_COLS = {"wind", "cold", "dome"}
_MAN = {}


def _meta(c):
    if not _MAN:
        import sys
        sys.path.insert(0, str(D.SCRIPTS))
        import features_store as FS
        _MAN.update(FS.load_manifest()["features"])
    return _MAN.get(c) or _MAN.get("d_" + c[2:]) or {}


def _drop(pred):
    return lambda M: np.where(~np.array([bool(pred(c)) for c in M.cols]))[0]


ABLATIONS.update({
    "-lines": _drop(lambda c: c in LINE_COLS),
    "-weather": _drop(lambda c: c in WEATHER_COLS),
    "-pfr": _drop(lambda c: c in ("yac", "broken", "drops") or (bool(_meta(c).get("sources")) and all(x.startswith("pfr_") for x in _meta(c)["sources"]))),
    "-pfr_any": _drop(lambda c: c in ("yac", "broken", "drops") or any(x.startswith("pfr_") for x in _meta(c).get("sources") or ())),
    "-report": _drop(lambda c: _meta(c).get("status_dependent") or "injuries" in (_meta(c).get("sources") or ()))})


def ablation(base_name, tag):
    """A copy of a registered variant on a column subset, named <base><tag>; the penalty groups follow the subset."""
    src = VARIANTS[base_name]
    v = type(src)()
    v.name, v.spec, v.refit = base_name + tag, src.spec, src.refit
    v.grid = src.grid
    v.cols = ABLATIONS[tag]
    return register(v)


for _b in ("L2", "L7", "L3b", "M1"):
    for _t in ABLATIONS:
        if type(VARIANTS[_b]) is not Gbm:
            ablation(_b, _t)

import post as _post  # noqa: E402

POST = {c: (lambda pos, c=c: _post.run_post(c, pos)) for c in ("A3", "A4", "H3", "H3c", "E", "E56", "NESTED")}


# ------------------------------------------------------------------------------------------- H5: RB, WR and TE together
POOL = ("RB", "WR", "TE")


def pool_fit_predict(Ms, cols, s, fw, tw, grid):
    """Shared coefficients + a deviation per position (penalty lam x mult), from the positions' Gram blocks.
    Returns {pos: (test index, [numbers per grid point])}."""
    tr = {p: Ms[p].before(s, fw) for p in POOL}
    te = {p: Ms[p].graded & (Ms[p].season == s) & np.isin(Ms[p].week, tw) for p in POOL}
    # the ramp over the pooled rows; one preparation for all three
    seas = np.concatenate([Ms[p].season[tr[p]] for p in POOL])
    week = np.concatenate([Ms[p].week[tr[p]] for p in POOL])
    w_all = E.norm_w(D.ramp_weights(seas, week, s))
    X_all = np.vstack([Ms[p].X[tr[p]][:, cols[p]] for p in POOL])
    P = E.Prep(X_all, w_all)
    k = P.Z.shape[1]
    G, c, ctr, Zs, ys, ws = {}, {}, {}, {}, {}, {}
    a = 0
    for p in POOL:
        n = int(tr[p].sum())
        Z, w, y = P.Z[a:a + n], w_all[a:a + n], Ms[p].y[tr[p]]
        a += n
        zm, ym = (w[:, None] * Z).sum(0) / w.sum(), float((w * y).sum() / w.sum())
        Zc = Z - zm
        G[p], c[p], ctr[p] = Zc.T @ (w[:, None] * Zc), Zc.T @ (w * (y - ym)), (zm, ym)
        Zs[p], ys[p], ws[p] = Z, y, w
    out = {p: [] for p in POOL}
    for g in grid:
        A = np.zeros((4 * k, 4 * k))
        b = np.zeros(4 * k)
        A[:k, :k] = sum(G.values()) + g["lam"] * np.eye(k)
        b[:k] = sum(c.values())
        for j, p in enumerate(POOL, 1):
            sl = slice(j * k, (j + 1) * k)
            A[:k, sl] = A[sl, :k] = G[p]
            A[sl, sl] = G[p] + g["lam"] * g["mult"] * np.eye(k)
            b[sl] = c[p]
        x = np.linalg.solve(A, b)
        for j, p in enumerate(POOL, 1):
            beta = x[:k] + x[j * k:(j + 1) * k]
            m = (ctr[p][1] - float(ctr[p][0] @ beta), beta)
            cal = E.shift_fit(E.lin(m, Zs[p]), ys[p], Ms[p].season[tr[p]], s)
            out[p].append(E.shift_apply(cal, E.lin(m, P.apply(Ms[p].X[te[p]][:, cols[p]]))))
    return {p: (np.where(te[p])[0], out[p]) for p in POOL}


def pool_run(pos=None, log=print):
    """H5, the three positions in one process (tuning units, then finals at the 4-week schedule)."""
    import time
    Ms = {p: mat(p) for p in POOL}
    common = [c for c in Ms["RB"].cols if c in Ms["WR"].ci and c in Ms["TE"].ci]
    cols = {p: [Ms[p].ci[c] for c in common] for p in POOL}
    grid = grid_of(REG["variants"]["H5"])
    for s in range(2020, 2026):
        if all(R.unit_path("H5", p, s, "tune").exists() for p in POOL):
            continue
        t = time.time()
        (fw, tw), = R.blocks(Ms["RB"], s, "season")
        res = pool_fit_predict(Ms, cols, s, fw, tw, grid)
        for p in POOL:
            R.save_unit("H5", p, s, "tune", res[p][0], {R.gkey(g): res[p][1][i] for i, g in enumerate(grid)}, {})
        log(f"H5 {s} tune {time.time() - t:.0f}s", flush=True)
    for s in D.TARGETS:
        if all(R.unit_path("H5", p, s, "final").exists() for p in POOL):
            continue
        t = time.time()
        # one grid point for the three positions: the lowest summed absolute error on the tuning seasons
        tot = {}
        for p in POOL:
            for ts in R.tune_seasons(s):
                idx, preds, _ = R.load_unit("H5", p, ts, "tune")
                for kx, v in preds.items():
                    tot[kx] = tot.get(kx, 0.0) + float(np.abs(v - Ms[p].y[idx]).sum())
        params = json.loads(min(tot, key=tot.get))
        acc = {p: ([], []) for p in POOL}
        for fw, tw in R.blocks(Ms["RB"], s, "4w"):
            res = pool_fit_predict(Ms, cols, s, fw, tw, [params])
            for p in POOL:
                acc[p][0].append(res[p][0]); acc[p][1].append(res[p][1][0])
        for p in POOL:
            R.save_unit("H5", p, s, "final", np.concatenate(acc[p][0]), {R.gkey(params): np.concatenate(acc[p][1])},
                        {"params": params, "refit": "4w", "columns": len(common)})
        log(f"H5 {s} final {params} {time.time() - t:.0f}s", flush=True)


POST["H5"] = lambda pos: pool_run() if pos == "RB" else None


# ------------------------------------------------------------------------------------------- L4: a penalty per group
def l4_run(pos, log=print):
    import time
    M = mat(pos)
    base = VARIANTS["L2"]
    for Y in D.TARGETS:
        if R.unit_path("L4", pos, Y, "final").exists():
            continue
        t = time.time()
        lam_r = json.loads(R.choose("L1", pos, Y, M))["lam"]
        lam_l = json.loads(R.choose("L2", pos, Y, M))["lam"]
        folds = []
        for ts in R.tune_seasons(Y):
            (fw, tw), = R.blocks(M, ts, "season")
            tr, te = M.before(ts, fw), M.graded & (M.season == ts) & np.isin(M.week, tw)
            P, Z, Zt, y, w = base.prep(M, tr, te, ts)
            zm, ym = (w[:, None] * Z).sum(0) / w.sum(), float((w * y).sum() / w.sum())
            Zc = Z - zm
            folds.append({"G": Zc.T @ (w[:, None] * Zc), "c": Zc.T @ (w * (y - ym)), "zm": zm, "ym": ym, "Z": Z, "Zt": Zt,
                          "y": y, "yt": M.y[te], "seas": M.season[tr], "s": ts, "g": pen_groups(M)[P.keep]})

        def loss(mult):
            tot = n = 0
            for f in folds:
                pen = lam_r * np.array([mult[g] for g in f["g"]])
                beta = np.linalg.solve(f["G"] + np.diag(pen), f["c"])
                m = (f["ym"] - float(f["zm"] @ beta), beta)
                cal = E.shift_fit(E.lin(m, f["Z"]), f["y"], f["seas"], f["s"])
                tot += float(np.abs(E.shift_apply(cal, E.lin(m, f["Zt"])) - f["yt"]).sum()); n += len(f["yt"])
            return tot / n
        mult = {g: 1.0 for g in GROUP_ORDER}
        best = loss(mult)
        for _ in range(3):
            for g in GROUP_ORDER:
                for f in (0.1, 10.0):
                    trial = dict(mult, **{g: mult[g] * f})
                    if not 0.009 < trial[g] < 101:
                        continue
                    v = loss(trial)
                    if v < best:
                        best, mult = v, trial
        del folds
        idx, pr = [], []
        for fw, tw in R.blocks(M, Y, "4w"):
            tr, te = M.before(Y, fw), M.graded & (M.season == Y) & np.isin(M.week, tw)
            P, Z, Zt, y, w = base.prep(M, tr, te, Y)
            mv = np.array([mult[g] for g in pen_groups(M)[P.keep]])
            m = E.lad(Z, y, w, [lam_l * mv], E.ridge(Z, y, w, [4.0 * lam_l * mv]))[0]
            idx.append(np.where(te)[0]); pr.append(np.maximum(E.lin(m, Zt), 0.0))
        R.save_unit("L4", pos, Y, "final", np.concatenate(idx), {R.gkey(mult): np.concatenate(pr)},
                    {"multipliers": mult, "lam": lam_l, "refit": "4w", "seconds": round(time.time() - t, 1)})
        log(f"L4 {pos} {Y} final {mult} {time.time() - t:.0f}s", flush=True)


POST["L4"] = l4_run
