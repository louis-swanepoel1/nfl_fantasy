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

    def prep(self, M, tr, te, s):
        w = E.norm_w(D.ramp_weights(M.season[tr], M.week[tr], s))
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
