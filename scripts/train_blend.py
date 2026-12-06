"""The blend's weekly training job (offline: numpy, scipy, scikit-learn, LightGBM from .cache/venv; never imported
by the build). The owner's decisions of 6 Dec 2026 (reports/foundation_wirein.md):

  WR  E4+s: (L2 + M1) / 2, then the walk-forward median shift.
  TE  E6 + the weekly-rank member (R3): (champion + L2 + M1 + R3m) / 4, then the shift; a row with no usable
      weekly scrape takes the rank-free recipe E6+s (its own shift).
  RB  this week: E3 + the rank-only member (R3): three context stacks (lead back, early season, low number), each
      a LAD simplex stack per side over [champion, the season's family picks, R3m], then the shift; a row with no
      usable scrape takes E3+s (the rank-free stacks, their own shift). Later weeks (and the fallback): E6+s.
  Mean (the page's sums): the unshifted number + the champion's mean - median for the row, floored at 0.

    .cache/venv/bin/python scripts/train_blend.py fit POS SEASON WEEK [--out DIR]   # one export
    .cache/venv/bin/python scripts/train_blend.py parity SEASON W0 W1 [POS ...]       # exports + parity table
    .cache/venv/bin/python scripts/train_blend.py current SEASON WEEK                 # data/models/blend_<pos>.json.gz

An export "as of (season, week)" is fitted on graded rows before that week, exactly as the bake-off's walk-forward
fitted the number for that week: each member at its registered refit (L2, the champion, R3m and A4's state weekly;
M1, L3, H1, H5 at the 4-week block's first week), the hyperparameters each season chose on its tuning seasons, the
stack weights on the last 6,000 earlier graded rows of the members' own walk-forward numbers, the shift constant on
every earlier graded row of the recipe's own walk-forward numbers. Those walk-forward numbers are the bake-off's
stored units (.cache/bakeoff, .cache/bakeoff_ranks); `extend` appends a newly graded week scored by the export that
was fitted for it, so a later season carries on without them.

Rows come from the bake-off matrix (`--root`, default .cache/bakeoff: built from the feature store by
scripts/dev/bakeoff/data.py and proven identical to a fresh build in Phase 4). The rank columns come from
scripts/ecr_hist.py through the ranks test's feats (never the store). Deterministic: same inputs, byte-identical
export (sorted keys, gzip mtime 0, single-threaded fits, fixed seeds).
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import sys
import time
from pathlib import Path

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_k, "1")

import numpy as np  # noqa: E402

SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parent
BAKE = SCRIPTS / "dev" / "bakeoff"
for _p in (SCRIPTS, BAKE, BAKE / "ranks"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import blend_model as BM  # noqa: E402
import data as D  # noqa: E402
import engines as E  # noqa: E402
import run as R  # noqa: E402

FORMAT = BM.FORMAT
MODELS = ROOT / "data" / "models"
WORK = ROOT / ".cache" / "blend"
RANKS = ROOT / ".cache" / "bakeoff_ranks"
STACK_ROWS = 6000
STACK_MIN = 300
SHIFT_MIN = 300
TARGETS = D.TARGETS
REFIT_4W = R.REFIT_4W
SPLITS = ("lead", "early", "low")


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def fw_of(w):
    """The 4-week block's refit week for week w."""
    return max(c for c in REFIT_4W if c <= w)


# ----------------------------------------------------------------------------------------------- inputs
class Inputs:
    """Everything one position's fits read: the matrix, the legacy values, the rank columns, the walk-forward series."""

    def __init__(self, pos, root=None):
        self.pos = pos
        self.root = Path(root) if root else D.OUT
        self.M = D.Mat(pos, self.root)
        self._legacy = None
        self._ranks = None
        self._wf = {}

    def legacy(self):
        if self._legacy is None:
            import own_model as OM
            self._legacy = E.legacy_values(self.M, sorted(set(self.M.legacy) | set(OM.FEATURES[self.pos]) | {"qb_own"}))
        return self._legacy

    def ranks(self):
        """(R, cols): the weekly-rank columns of every matrix row (ranks/feats.py; built on first use)."""
        if self._ranks is None:
            import feats as F
            f = RANKS / f"rk_{self.pos}.npz"
            if f.exists():
                z = np.load(f)
                ok = (np.array_equal(z["season"], self.M.season) and np.array_equal(z["week"], self.M.week)
                      and np.array_equal(z["pid"], self.M.pid))
            else:
                ok = False
            self._ranks = F.load(self.pos) if ok else F.build(self.pos)
        return self._ranks

    def split(self, name):
        V, _ = self.legacy()
        if name == "lead":
            return V["om_lead"] >= 0.5
        if name == "early":
            return V["om_g"] < 4
        return np.nan_to_num(self.M.champ, nan=0.0) < 6.0

    # walk-forward series: the bake-off's stored units, plus weeks appended by `extend`
    def wf(self, name):
        if name not in self._wf:
            M = self.M
            if name == "champ":
                out = M.champ.copy()
            elif name in ("R3m", "R3"):
                out = np.full(M.n, np.nan)
                for s in TARGETS:
                    f = RANKS / name / f"{self.pos}_{s}.npz"
                    if f.exists():
                        z = np.load(f)
                        out[z["idx"]] = z["pred"]
            else:
                out = np.full(M.n, np.nan)
                for s in TARGETS:
                    u = R.load_unit(name, self.pos, s, "final")
                    if u is not None:
                        out[u[0]] = next(iter(u[1].values()))
            ext = WORK / "wf" / f"{self.pos}.json.gz"
            if ext.exists():
                key = {(int(s), int(w), str(p)): i for i, (s, w, p) in enumerate(zip(M.season, M.week, M.pid))}
                for k, v in json.loads(gzip.decompress(ext.read_bytes())).get(name, {}).items():
                    s, w, p = k.split("|")
                    i = key.get((int(s), int(w), p))
                    if i is not None and np.isnan(out[i]):
                        out[i] = v
            self._wf[name] = out
        return self._wf[name]

    def r3_filled(self, mem=None):
        """R3m with a gap read as the mean of the row's other members (the ranks test's fill: the champion and the
        members of the row's own season; WR/TE: L2 and M1)."""
        M = self.M
        rm = self.wf("R3m")
        fill = np.full(M.n, np.nan)
        for s in TARGETS:
            k = M.season == s
            fam = picks(self.pos, s) if self.pos == "RB" else ["L2", "M1"]
            fill[k] = np.mean([self.wf("champ")[k]] + [self.wf(n)[k] for n in fam], 0)
        return np.where(np.isnan(rm), fill, rm)


def picks(pos, season):
    """RB E3's family picks for a season (the stored E3 meta; a season without one needs post.members first)."""
    z = np.load(D.OUT / "E3" / f"{pos}_2026_final.npz")
    mem = {int(k): v for k, v in json.loads(str(z["meta"]))["members"].items()}
    if season not in mem:
        raise SystemExit(f"no E3 family picks for {pos} {season}: run the bake-off's member choice for it first")
    return list(mem[season])


def series_names(pos, season):
    """The walk-forward series a position's recipes are built from."""
    if pos == "WR":
        return {"this_week": "E4", "later": "E4"}
    if pos == "TE":
        return {"ranked": "R3", "unranked": "E6", "later": "E6"}
    return {"ranked": "R3", "unranked": "E3", "later": "E6"}


# ----------------------------------------------------------------------------------------------- members
def _prep_cols(cols, P, keep_beta):
    """[[column, fill, mean, sd, coefficient]] for the kept columns."""
    keep = np.where(P.keep)[0]
    return [[str(cols[j]), float(P.fill[j]), float(P.mu[j]), float(P.sd[j]), float(b)] for j, b in zip(keep, keep_beta)]


def _calib(cal):
    if not cal:
        return None
    out = dict(cal)
    if out.get("mode", "step") == "step":
        out["offsets"] = {str(k): float(v) for k, v in (out.get("offsets") or {}).items()}
    if "knots" in out:
        out["knots"] = [[float(x), float(y)] for x, y in out["knots"]]
    return out


def fit_l2(I, s, w):
    M = I.M
    import variants as VS
    lam = json.loads(R.choose("L2", M.pos, s, M))["lam"]
    tr = M.before(s, w)
    P, Z, _, y, wt = VS.VARIANTS["L2"].prep(M, tr, np.zeros(M.n, bool), s)
    b, beta = E.lad(Z, y, wt, [lam], E.ridge(Z, y, wt, [4.0 * lam]))[0]
    return {"kind": "linear", "b": float(b), "clip": E.CLIP, "cols": _prep_cols(M.cols, P, beta), "calib": None,
            "fit": {"rows": int(tr.sum()), "fit_week": w, "params": {"lam": lam}}}


def fit_m1(I, s, w):
    import lightgbm as lgb
    import export as X
    M = I.M
    g = json.loads(R.choose("M1", M.pos, s, M))
    fw = fw_of(w)
    tr = M.before(s, fw)
    wt = E.norm_w(D.ramp_weights(M.season[tr], M.week[tr], s))
    prm = {"objective": "regression_l1", "learning_rate": 0.03, "num_leaves": g["leaves"],
           "min_data_in_leaf": g["min_leaf"], "feature_fraction": 0.5, "max_bin": 63, "verbose": -1,
           "num_threads": 1, "seed": 1}
    b = lgb.train(prm, lgb.Dataset(M.X[tr], label=M.y[tr], weight=wt), num_boost_round=g["trees"])
    trees = []
    for ti in b.dump_model()["tree_info"]:
        rows = []
        X.flat_tree(ti["tree_structure"], rows)
        trees.append(rows)
    used = sorted({n[0] for t in trees for n in t if n[0] >= 0})
    remap = {c: i for i, c in enumerate(used)}
    trees = [[[remap[n[0]], float(n[1]), n[2], n[3], n[4]] if n[0] >= 0 else [-1, float(n[1])] for n in t] for t in trees]
    return {"kind": "trees", "init": 0.0, "cols": [M.cols[i] for i in used], "trees": trees,
            "fit": {"rows": int(tr.sum()), "fit_week": fw, "params": g}}


def fit_l3(I, s, w):
    from sklearn.linear_model import ElasticNet
    import variants as VS
    M = I.M
    g = json.loads(R.choose("L3", M.pos, s, M))
    fw = fw_of(w)
    tr = M.before(s, fw)
    P, Z, _, y, wt = VS.VARIANTS["L3"].prep(M, tr, np.zeros(M.n, bool), s)
    m = ElasticNet(alpha=g["alpha"], l1_ratio=g["l1_ratio"], max_iter=2000, tol=1e-3).fit(Z, y, sample_weight=wt)
    cal = E.shift_fit(m.predict(Z), y, M.season[tr], s)
    return {"kind": "linear", "b": float(m.intercept_), "clip": E.CLIP, "cols": _prep_cols(M.cols, P, m.coef_),
            "calib": _calib(cal), "fit": {"rows": int(tr.sum()), "fit_week": fw, "params": g}}


def fit_h1(I, s, w):
    """H1 (variants.Mixed, not nested): ridge + per-player intercepts and slopes on vol by backfitting, then the
    champion's median calibration. Exported: the ridge, the two per-player tables, the slope column's scaling."""
    import post as PO  # noqa: F401  (variants imports post)
    import variants as VS
    M = I.M
    fw = fw_of(w)
    tr = M.before(s, fw)
    P, Z, _, y, wt = VS.VARIANTS["L2"].prep(M, tr, np.zeros(M.n, bool), s)
    lam = json.loads(R.choose("L1", M.pos, s, M))["lam"]
    vname = "qb_own" if M.pos == "QB" else "vol"
    vcol = M.ci[vname]
    vmu, vsd = float(P.mu[vcol]), float(P.sd[vcol] or 1.0)
    x = np.nan_to_num((M.X[:, vcol] - P.mu[vcol]) / (P.sd[vcol] or 1.0)).astype(float)
    pid = M.pid[tr]
    eff = np.zeros(tr.sum())
    slope = np.zeros(tr.sum())
    tabs = {}
    for _ in range(3):
        m = E.ridge(Z, y - (eff + slope), wt, [lam])[0]
        e = y - E.lin(m, Z)
        ef, u, inv = VS.shrunk_means(e - slope, wt, pid)
        eff, tabs["pid"] = ef[inv], (u, ef)
        sl, u, inv = VS.shrunk_slopes(e - eff, wt, pid, x[tr])
        slope, tabs["slope"] = sl[inv] * x[tr], (u, sl)
    fit_in = E.lin(m, Z) + eff + slope
    cal = E.shift_fit(fit_in, y, M.season[tr], s)
    return {"kind": "linear", "b": float(m[0]), "clip": E.CLIP, "cols": _prep_cols(M.cols, P, m[1]),
            "calib": _calib(cal),
            "player": {"intercept": {str(k): float(v) for k, v in zip(*tabs["pid"]) if v != 0.0},
                       "slope": {str(k): float(v) for k, v in zip(*tabs["slope"]) if v != 0.0},
                       "slope_col": [vname, vmu, vsd]},
            "fit": {"rows": int(tr.sum()), "fit_week": fw, "params": {"lam": lam}}}


_POOL = {}


def fit_h5(I, s, w):
    """H5: RB, WR and TE pooled (shared coefficients + a deviation per position), the position's coefficients, then
    the median calibration. Reads all three matrices; the grid point is the one pool_run chose for the season."""
    import variants as VS
    fw = fw_of(w)
    key = (s, fw)
    if key not in _POOL:
        Ms = {p: (I.M if p == I.pos else D.Mat(p, I.root)) for p in VS.POOL}
        common = [c for c in Ms["RB"].cols if c in Ms["WR"].ci and c in Ms["TE"].ci]
        cols = {p: [Ms[p].ci[c] for c in common] for p in VS.POOL}
        tot = {}
        for p in VS.POOL:
            for ts in R.tune_seasons(s):
                idx, preds, _ = R.load_unit("H5", p, ts, "tune")
                for kx, v in preds.items():
                    tot[kx] = tot.get(kx, 0.0) + float(np.abs(v - Ms[p].y[idx]).sum())
        g = json.loads(min(tot, key=tot.get))
        tr = {p: Ms[p].before(s, fw) for p in VS.POOL}
        seas = np.concatenate([Ms[p].season[tr[p]] for p in VS.POOL])
        week = np.concatenate([Ms[p].week[tr[p]] for p in VS.POOL])
        w_all = E.norm_w(D.ramp_weights(seas, week, s))
        X_all = np.vstack([Ms[p].X[tr[p]][:, cols[p]] for p in VS.POOL])
        P = E.Prep(X_all, w_all)
        del X_all
        k = P.Z.shape[1]
        G, c, ctr, Zs, ys = {}, {}, {}, {}, {}
        a = 0
        for p in VS.POOL:
            n = int(tr[p].sum())
            Z, wp, y = P.Z[a:a + n], w_all[a:a + n], Ms[p].y[tr[p]]
            a += n
            zm, ym = (wp[:, None] * Z).sum(0) / wp.sum(), float((wp * y).sum() / wp.sum())
            Zc = Z - zm
            G[p], c[p], ctr[p] = Zc.T @ (wp[:, None] * Zc), Zc.T @ (wp * (y - ym)), (zm, ym)
            Zs[p], ys[p] = Z, y
        A = np.zeros((4 * k, 4 * k))
        bvec = np.zeros(4 * k)
        A[:k, :k] = sum(G.values()) + g["lam"] * np.eye(k)
        bvec[:k] = sum(c.values())
        for j, p in enumerate(VS.POOL, 1):
            sl = slice(j * k, (j + 1) * k)
            A[:k, sl] = A[sl, :k] = G[p]
            A[sl, sl] = G[p] + g["lam"] * g["mult"] * np.eye(k)
            bvec[sl] = c[p]
        xs = np.linalg.solve(A, bvec)
        res = {}
        for j, p in enumerate(VS.POOL, 1):
            beta = xs[:k] + xs[j * k:(j + 1) * k]
            m = (ctr[p][1] - float(ctr[p][0] @ beta), beta)
            cal = E.shift_fit(E.lin(m, Zs[p]), ys[p], Ms[p].season[tr[p]], s)
            res[p] = {"kind": "linear", "b": float(m[0]), "clip": E.CLIP, "cols": _prep_cols(common, P, beta),
                      "calib": _calib(cal), "fit": {"rows": int(tr[p].sum()), "fit_week": fw, "params": g,
                                                     "pooled_rows": int(sum(int(t.sum()) for t in tr.values()))}}
        _POOL.clear()
        _POOL[key] = res
    return _POOL[key][I.pos]


def fit_a4(I, s, w, base="L2"):
    """A4 (post.buhlmann on L2's walk-forward residuals): the band constants of the season and each player's
    weighted residual sum and weight before week w (this season 1, last season the carry-over)."""
    import post as PO
    M = I.M
    bl = I.wf(base)
    res = M.y - bl
    band = PO.bands(M)
    ks, carry = PO.buhlmann_params(M, res, band, s)
    k = M.graded & np.isin(M.season, TARGETS) & M.before(s, w) & ~np.isnan(res) & np.isin(M.season, [s - 1, s])
    state = {}
    for i in np.where(k)[0]:
        wt = 1.0 if M.season[i] == s else carry
        if wt == 0.0:
            continue
        sw_sn = state.setdefault(str(M.pid[i]), [0.0, 0.0])
        sw_sn[0] += wt * float(res[i])
        sw_sn[1] += wt
    return {"kind": "credibility", "base": base, "band_col": "om_yrs", "band_fill": 3.0, "band_edges": [1.0, 3.0],
            "k": {str(b): (None if v is None else [float(v[0]), float(v[1])]) for b, v in ks.items()},
            "state": {p: [v[0], v[1]] for p, v in sorted(state.items())},
            "fit": {"rows": int(k.sum()), "fit_week": w, "params": {"carry": float(carry)}}}


def fit_r3m(I, s, w, lam=3.0):
    """R3m: points on the weekly rank alone (ranks/harness.rank_member), rows with a weekly scrape."""
    import harness as H
    M = I.M
    Rr, cols = I.ranks()
    esh = M.pos == "RB"
    X = H.r3_basis(Rr, cols, M.pos, esh)
    has = ~np.isnan(X[:, 0])
    tr = M.before(s, w) & has
    wt = E.norm_w(D.ramp_weights(M.season[tr], M.week[tr], s))
    P = E.Prep(X[tr], wt)
    b, beta = E.lad(P.Z, M.y[tr], wt, [lam], E.ridge(P.Z, M.y[tr], wt, [4.0 * lam]))[0]
    names = ["ecr_wk_l"] + [f"ecr_wk_l>{k:.17g}" for k in H.KNOTS] + ["ecr_wk_na"] + (["om_rb_esh"] if esh else [])
    return {"kind": "rank", "b": float(b), "clip": E.CLIP, "knots": [float(k) for k in H.KNOTS], "esh": esh,
            "cols": _prep_cols(names, P, beta), "fit": {"rows": int(tr.sum()), "fit_week": w, "params": {"lam": lam}}}


def fit_champ(I, s, w):
    """The champion (own_model's ridge + median fit, from the store's legacy columns; engines.champ_fs_fit): the
    median coefficients and the ridge (mean) coefficients before the median passes."""
    import own_model as OM
    M = I.M
    V, _ = I.legacy()
    pos = M.pos
    tr = M.before(s, w)
    names = OM.FEATURES[pos]
    X = np.column_stack([V[n][tr] for n in names])
    y = M.y[tr]
    wt = D.ramp_weights(M.season[tr], M.week[tr], s)
    n = len(y)
    tw = wt.sum()
    mu = (wt[:, None] * X).sum(0) / tw
    sd = np.sqrt((wt[:, None] * (X - mu) ** 2).sum(0) / tw)
    sd[sd == 0] = 1.0
    Z = np.hstack([np.ones((n, 1)), (X - mu) / sd])
    lam = OM.RIDGE.get(pos, 1.0) * tw / n
    Pm = np.eye(Z.shape[1]) * lam
    Pm[0, 0] = 0.0
    beta = np.linalg.solve(Z.T @ (wt[:, None] * Z) + Pm, Z.T @ (wt * y))
    beta_mean = beta.copy()
    cal = None
    if OM.FIT_MODE.get(pos, "mean_shift") == "median":
        for _ in range(OM.LAD_ITERS):
            a = wt / np.maximum(np.abs(y - Z @ beta), OM.LAD_EPS)
            beta = np.linalg.solve(Z.T @ (a[:, None] * Z) + Pm * (a.sum() / tw), Z.T @ (a * y))
    elif pos in OM.CALIB_POS:
        k = M.season[tr] >= s - 1
        if k.any():
            cal = OM.calib_fit(np.maximum(Z[k] @ beta, 0.0).tolist(), y[k].tolist(), OM.CALIB_MODE)
    return {"kind": "champion", "names": list(names), "mu": [float(x) for x in mu], "sd": [float(x) for x in sd],
            "beta": [float(x) for x in beta], "beta_mean": [float(x) for x in beta_mean], "calib": _calib(cal),
            "qb_layer": pos in OM.QB_LAYER_POS, "fit": {"rows": n, "fit_week": w}}


BLOCK_MEMBERS = ("M1", "L3", "H1", "H5")
_BLOCK = {}
FITTERS = {"L2": fit_l2, "M1": fit_m1, "L3": fit_l3, "H1": fit_h1, "H5": fit_h5, "A4": fit_a4, "R3m": fit_r3m,
           "champ": fit_champ}


def members_of(pos, season):
    if pos == "WR":
        return ["champ", "L2", "M1"]
    if pos == "TE":
        return ["champ", "L2", "M1", "R3m"]
    fam = picks(pos, season)
    bad = [n for n in fam if n not in FITTERS]
    if bad:
        raise SystemExit(f"RB {season} picks {bad}: no exporter (supported: {sorted(FITTERS)})")
    out = ["champ", "L2", "M1"] + [n for n in fam if n not in ("L2", "M1")] + ["R3m"]
    return out


# ----------------------------------------------------------------------------------------------- recipe layer
def shift_const(I, series, s, w):
    """The walk-forward median shift for week w: median(y - number) over every earlier graded target-season row
    with a number; 0 until more than SHIFT_MIN rows (champcheck.shift)."""
    M = I.M
    p = I.wf(series)
    k = M.graded & np.isin(M.season, TARGETS) & ~np.isnan(p) & M.before(s, w)
    if k.sum() <= SHIFT_MIN:
        return 0.0, int(k.sum())
    return float(np.median((M.y - p)[k])), int(k.sum())


def stack_weights(I, mem, s, w, r3=False):
    """post.stack's weights for week w: per context split and side, the LAD simplex weights on the last 6,000
    earlier graded target-season rows ([champion] + members; equal weights under 300 rows on a side)."""
    import post as PO
    M = I.M
    k = M.graded & np.isin(M.season, TARGETS) & M.before(s, w)
    past = PO.order(M, k)[-STACK_ROWS:]
    cols = [I.wf("champ")] + [I.wf(n) for n in mem]
    if r3:
        cols.append(I.r3_filled(mem))
    A = np.column_stack([c[past] for c in cols])
    out = []
    for sp in SPLITS:
        side = I.split(sp)[past]
        ws = []
        for val in (True, False):
            kp = side == val
            if kp.sum() >= STACK_MIN:
                ws.append([float(x) for x in PO.lad_simplex(A[kp], M.y[past[kp]])])
            else:
                ws.append([1.0 / A.shape[1]] * A.shape[1])
        out.append(ws)
    return out


def recipes(I, s, w):
    pos = I.pos
    if pos == "WR":
        c, n = shift_const(I, "E4", s, w)
        r = {"kind": "mean", "members": ["L2", "M1"], "shift": c, "shift_rows": n, "series": "E4"}
        return {"this_week": r, "later": r}
    c6, n6 = shift_const(I, "E6", s, w)
    e6 = {"kind": "mean", "members": ["champ", "L2", "M1"], "shift": c6, "shift_rows": n6, "series": "E6"}
    cr, nr = shift_const(I, "R3", s, w)
    if pos == "TE":
        ranked = {"kind": "mean", "members": ["champ", "L2", "M1", "R3m"], "shift": cr, "shift_rows": nr, "series": "R3"}
        return {"this_week": {"ranked": ranked, "unranked": e6}, "later": e6}
    fam = picks(pos, s)
    c3, n3 = shift_const(I, "E3", s, w)
    unranked = {"kind": "stack", "members": ["champ"] + fam, "splits": list(SPLITS),
                "weights": stack_weights(I, fam, s, w), "shift": c3, "shift_rows": n3, "series": "E3"}
    ranked = {"kind": "stack", "members": ["champ"] + fam + ["R3m"], "splits": list(SPLITS),
              "weights": stack_weights(I, fam, s, w, r3=True), "shift": cr, "shift_rows": nr, "series": "R3"}
    return {"this_week": {"ranked": ranked, "unranked": unranked}, "later": e6}


# ----------------------------------------------------------------------------------------------- versions
def store_manifest_hash():
    f = ROOT / ".cache" / "fstore" / "manifest.json"
    return hashlib.sha256(f.read_bytes()).hexdigest()[:16] if f.exists() else None


_REG = {}


def registry_hash():
    if "h" not in _REG:
        try:
            import fs_live
            _REG["h"] = fs_live.registry_hash()
        except Exception as e:  # noqa: BLE001
            _REG["h"] = f"unavailable: {type(e).__name__}"
    return _REG["h"]


def bakeoff_registry_hash():
    f = ROOT / "reports" / "registry" / "foundation_bakeoff_20261205.json"
    g = BAKE / "ranks" / "registry.json"
    return hashlib.sha256(f.read_bytes() + g.read_bytes()).hexdigest()[:16]


# ----------------------------------------------------------------------------------------------- export
def fit(pos, s, w, root=None, I=None):
    """The export as of (s, w): every member and the recipes fitted on graded rows before week w."""
    I = I or Inputs(pos, root)
    t0 = time.time()
    mem = {}
    timings = {}
    for n in members_of(pos, s):
        t = time.time()
        if n in BLOCK_MEMBERS:          # refitted at the 4-week block's first week: one fit serves the block
            key = (pos, n, s, fw_of(w))
            if key not in _BLOCK:
                _BLOCK[key] = FITTERS[n](I, s, w)
            mem[n] = _BLOCK[key]
        else:
            mem[n] = FITTERS[n](I, s, w)
        timings[n] = round(time.time() - t, 2)
    t = time.time()
    rec = recipes(I, s, w)
    timings["recipes"] = round(time.time() - t, 2)
    cols = set()
    for m in mem.values():
        if m["kind"] in ("linear", "trees"):
            cols |= {c[0] if isinstance(c, list) else c for c in m["cols"]}
        elif m["kind"] == "champion":
            cols |= set(m["names"])
        elif m["kind"] == "credibility":
            cols.add(m["band_col"])
        if m.get("player"):
            cols.add(m["player"]["slope_col"][0])
    for r in (rec["this_week"], rec["later"]):
        for spec in (r.values() if "kind" not in r else [r]):
            if spec["kind"] == "stack":
                cols |= {"om_lead", "om_g"}
    import own_model as OM
    exp = {"format": FORMAT, "pos": pos, "season": int(s), "week": int(w),
           "as_of": f"fitted on graded rows before {s} week {w}",
           "columns": sorted(cols), "rank_columns": BM.RANK_COLS[pos] if "R3m" in mem else [],
           "registry_hash": registry_hash(), "store_manifest": store_manifest_hash(),
           "bakeoff_registry": bakeoff_registry_hash(),
           "champion_version": BM.champion_version(pos, OM), "members": mem, "recipes": rec,
           "mean_rule": "max(unshifted number + champion mean - champion median, 0)"}
    log(pos, s, w, "fitted", f"{time.time() - t0:.1f}s", json.dumps(timings))
    return exp, timings


def dump(exp):
    """Deterministic bytes: sorted keys, compact, gzip with no timestamp."""
    return gzip.compress(json.dumps(exp, sort_keys=True, separators=(",", ":")).encode(), mtime=0)


def write(exp, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(dump(exp))
    tmp.rename(path)
    return path


def export_path(pos, s, w, out=None):
    return Path(out or WORK / "exports") / f"blend_{pos}_{s}_{w}.json.gz"


# ----------------------------------------------------------------------------------------------- history rows
def hist_rows(I, idx):
    """Matrix rows as the scorer's dicts: store columns (float32 values), legacy columns at full precision, the rank
    columns, ids."""
    M = I.M
    want = list(BM.RANK_COLS[I.pos])
    Rr, rcols = I.ranks() if want else (None, [])
    rj = [rcols.index(c) for c in want]
    li = {c: j for j, c in enumerate(M.legacy)}
    out = []
    for i in idx:
        d = {c: (None if np.isnan(v) else float(v)) for c, v in zip(M.cols, M.X[i])}
        d.update({c: (None if np.isnan(M.L[i, j]) else float(M.L[i, j])) for c, j in li.items()})
        d.update({c: (None if np.isnan(Rr[i, j]) else float(Rr[i, j])) for c, j in zip(want, rj)})
        d.update(pid=str(M.pid[i]), pos=I.pos, season=int(M.season[i]), week=int(M.week[i]), team=str(M.team[i]))
        out.append(d)
    return out


def stored_numbers(I):
    """The bake-off / ranks-test numbers the exports must reproduce (rows of the target seasons)."""
    import champcheck as C
    pos, M = I.pos, I.M
    out = {"champ": I.wf("champ"), "L2": I.wf("L2"), "M1": I.wf("M1")}
    cm = C.CC / f"champ_mean_{pos}.npy"
    if cm.exists():
        out["champ_mean"] = np.load(cm)
    for n in ("L3", "H1", "H5", "A4"):
        if pos == "RB":
            out[n] = I.wf(n)
    if pos in ("RB", "TE"):
        out["R3m"] = I.wf("R3m")
    ser = {"WR": ["E4"], "TE": ["E6", "R3"], "RB": ["E3", "R3", "E6"]}[pos]
    for n in ser:
        p = I.wf(n)
        out[n] = p
        out[n + "+s"] = C.shift(M, p)
    if pos == "WR":
        out["ship"] = out["E4+s"]
        out["ship_unshifted"] = out["E4"]
    else:
        rk = I.ranks()
        has = ~np.isnan(rk[0][:, rk[1].index("ecr_wk_l")])
        alt = "E6" if pos == "TE" else "E3"
        out["ship"] = np.where(has, out["R3+s"], out[alt + "+s"])
        out["ship_unshifted"] = np.where(has, out["R3"], out[alt])
        out["later"] = out["E6+s"]
    return out


def parity(seasons_weeks, positions, out=None, root=None):
    """Exports as of each week, scored by the standard-library scorer on that week's history rows, against the
    stored walk-forward numbers. Restartable: exports on disk are re-used."""
    res_file = WORK / "parity.json"
    res = json.loads(res_file.read_text()) if res_file.exists() else {}
    for pos in positions:
        I = Inputs(pos, root)
        ref = stored_numbers(I)
        M = I.M
        for s, w in seasons_weeks:
            key = f"{pos}_{s}_{w}"
            if key in res:
                continue
            idx = np.where(M.test(s, w))[0]
            if not len(idx):
                continue
            f = export_path(pos, s, w, out)
            if f.exists():
                t = time.time()
                exp = json.loads(gzip.decompress(f.read_bytes()))
                tfit = None
            else:
                exp, tfit = fit(pos, s, w, I=I)
                write(exp, f)
            model = BM.load(exp, build=(s, w))
            rows = hist_rows(I, idx)
            t = time.time()
            sc = model.score(rows)
            t_score = time.time() - t
            r = {"rows": len(idx), "export_kb": round(f.stat().st_size / 1024, 1), "score_s": round(t_score, 3),
                 "fit_s": tfit}
            for name, arr in ref.items():
                got = []
                for j, i in enumerate(idx):
                    o = sc[rows[j]["pid"]]
                    v = _pick(o, name)
                    if v is None or np.isnan(arr[i]):
                        continue
                    got.append(abs(v - float(arr[i])))
                if got:
                    r[name] = {"max_abs": max(got), "n": len(got)}
            res[key] = r
            res_file.parent.mkdir(parents=True, exist_ok=True)
            res_file.write_text(json.dumps(res, indent=1, sort_keys=True))
            log(key, json.dumps({k: (v["max_abs"] if isinstance(v, dict) and "max_abs" in v else v) for k, v in r.items()}))
    return res


def _pick(o, name):
    """The scorer's number that matches a stored series name."""
    m = o["members"]
    if name in m:
        return m[name]
    if name == "champ_mean":
        return o.get("champ_mean")
    if name == "ship":
        return o["median"]
    if name == "ship_unshifted":
        return o["unshifted"]
    if name == "later":
        return o["later"]["median"]
    return o.get("series", {}).get(name)


def current(s, w, positions=("RB", "WR", "TE"), out=MODELS, root=None):
    """The exports the live build would read this week: data/models/blend_<pos>.json.gz."""
    sizes = {}
    for pos in positions:
        exp, tm = fit(pos, s, w, root)
        p = write(exp, Path(out) / f"blend_{pos}.json.gz")
        sizes[pos] = {"kb": round(p.stat().st_size / 1024, 1), "fit_s": tm}
    return sizes


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("fit")
    a.add_argument("pos")
    a.add_argument("season", type=int)
    a.add_argument("week", type=int)
    a.add_argument("--out")
    a.add_argument("--root")
    b = sub.add_parser("parity")
    b.add_argument("season", type=int)
    b.add_argument("w0", type=int)
    b.add_argument("w1", type=int)
    b.add_argument("pos", nargs="*", default=["WR", "TE", "RB"])
    c = sub.add_parser("current")
    c.add_argument("season", type=int)
    c.add_argument("week", type=int)
    c.add_argument("pos", nargs="*", default=["RB", "WR", "TE"])
    x = ap.parse_args(argv)
    if x.cmd == "fit":
        exp, _ = fit(x.pos, x.season, x.week, x.root)
        print(write(exp, export_path(x.pos, x.season, x.week, x.out)))
    elif x.cmd == "parity":
        parity([(x.season, w) for w in range(x.w0, x.w1 + 1)], x.pos)
    elif x.cmd == "current":
        print(json.dumps(current(x.season, x.week, x.pos), indent=1))


if __name__ == "__main__":
    main()
