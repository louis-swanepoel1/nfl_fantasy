"""Calib-season Part A (reports/research_calib_season.md): the Base calibration and shrinkage constants, derived.

    python scripts/dev/calibseason/base_calib.py base      # control walk + the reader inventory (probes)
    python scripts/dev/calibseason/base_calib.py vars      # every grid value still to walk (3 processes)
    python scripts/dev/calibseason/base_calib.py score     # rule R, nested path, verdicts; extends edge picks
    python scripts/dev/calibseason/base_calib.py record    # append the results to the registry (once)

Offline, numpy. Reads .cache, writes only under .cache/calib_season/ and (record) reports/registry/. A variant sets
module attributes or walker options inside this process and restores them; no served module is edited. Registered in
reports/registry/calib_season_20261227.jsonl (idea base_calib, primary nested_rule). Not read by any build."""
from __future__ import annotations

import json
import multiprocessing as mp
import os
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2]))
sys.path.insert(0, str(HERE.parent))

import calibrate as C  # noqa: E402
import history_window as HW  # noqa: E402
import matrix as M  # noqa: E402
import own_model as OM  # noqa: E402
import own_model_eval as E  # noqa: E402
import pairwise as PW  # noqa: E402
import protocol as P  # noqa: E402
import rule as R  # noqa: E402

OUT = E.ROOT / ".cache" / "calib_season"
REG = E.ROOT / "reports" / "registry" / "calib_season_20261227.jsonl"
IDEA = "base_calib"
SOUND = "a calibration or shrinkage constant read from the data instead of chosen"
POSITIONS = OM.POSITIONS
SKILL = ("RB", "WR", "TE")
FIXED = "fixed"          # today's CALIB_EDGES (3,5,7,9,12,15,20): the control of the equal-count family
RGRID = [0.03, 0.1, 0.3, 1, 3, 10, 30, 100, 300]
# constant -> registered grid, today's value, the positions asked (readers are asserted by the probes), shared
CONSTS = {
    "CALIB_EDGES": {"grid": [1, 2, 3, 4, 5, 6, 8, 10, 12, 16], "today": FIXED, "shared": True, "probe": 4},
    "CALIB_MIN": {"grid": [5, 10, 15, 20, 30, 45, 60, 90, 120, 180], "today": 30, "shared": True, "probe": 120},
    "LAD_EPS": {"grid": [0.03, 0.06, 0.125, 0.25, 0.5, 1, 2, 4], "today": 0.25, "shared": True, "probe": 2},
    "RIDGE": {"grid": list(RGRID), "today": 1, "shared": False, "probe": 100},
    "SNAP_DEFAULT": {"grid": [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9], "today": 0.6, "shared": True,
                     "probe": 0.2},
}
SCALES = [0.5, 0.75, 1.5, 2]      # diagnostic edges_scaled
THIN = 300
BOOT, BOOT_NESTED = 500, 200
TOP = {"QB": 12, "K": 12, "DEF": 12, "RB": 24, "WR": 24, "TE": 24}
BANDS = {"weeks 1-6": (1, 6), "weeks 7-12": (7, 12), "weeks 13-17": (13, 17)}


def step(const):
    def f(grid, side):
        lo, hi = grid[0], grid[-1]
        if const == "RIDGE" or const == "matrix.RIDGE":
            def lead3(x):      # the registered ladder alternates 1 and 3 (0.03, 0.1, 0.3, 1, 3, ...)
                return f"{x:e}"[0] == "3"
            if side == "low":
                return float(f"{lo / 3 if not lead3(lo) else lo * 10 / 30:.0e}") if not lead3(lo) else float(
                    f"{lo / 3:.0e}")
            return int(round(hi * 10 / 3)) if lead3(hi) else int(round(hi * 3))
        if const == "LAD_EPS":
            return lo / 2 if side == "low" else hi * 2
        if const == "CALIB_MIN":
            return (3 if lo > 3 else (2 if lo > 2 else None)) if side == "low" else int(round(hi * 4 / 3))
        if const == "CALIB_EDGES":
            return None if side == "low" else hi + (4 if hi < 24 else 8)
        if const == "SNAP_DEFAULT":
            return None if side == "low" or hi >= 1.0 else round(hi + 0.1, 1)
        return None
    return f


def tag(v):
    return str(v).replace(".", "p")


def pfile(const, v, pos):
    return OUT / f"pred_{const}_{tag(v)}_{pos}.npy"


# ---------------------------------------------------------------------------
# Walks
# ---------------------------------------------------------------------------
class attr:
    def __init__(self, obj, **kw):
        self.obj, self.kw = obj, kw

    def __enter__(self):
        self.saved = {k: getattr(self.obj, k) for k in self.kw}
        for k, v in self.kw.items():
            setattr(self.obj, k, v)

    def __exit__(self, *a):
        for k, v in self.saved.items():
            setattr(self.obj, k, v)
        return False


class Ctx:
    def __init__(self):
        self.W = HW.Window("wide")
        self.D, self.cols, self.rows = E.window_data(self.W, log=lambda *a: None)
        D = self.D
        raw = np.array([np.nan if r.get("snap4") is None else float(r["snap4"]) for r in self.rows])
        slope = np.array([np.nan if r.get("snap_slope") is None else float(r["snap_slope"]) for r in self.rows])
        # matrix.SNAP_DEFAULT fired: the stored share is exactly today's default and no snap slope could be drawn
        self.fired = (raw == M.SNAP_DEFAULT) & (slope == 0)
        self.snap_none = np.isnan(raw)          # own_model.DEFAULTS["snap4"] fires here (the field is absent)
        self.scored = E.scored_rows(D, self.W)

    def seasons(self, pos):
        return list(P.seasons_for(pos, wide=True))

    def snap_cols(self, v):
        c, today = self.cols, M.SNAP_DEFAULT
        s4, sx = c.col("snap4").copy(), c.col("snap_x_imp").copy()
        hit = self.fired | self.snap_none
        s4[hit] = v
        sx[hit] = sx[hit] * (v / today)
        new = E.Cols.__new__(E.Cols)
        new.D, new.clean, new.cache = c.D, c.clean, dict(c.cache)
        new.cache.update(snap4=s4, snap_x_imp=sx)
        return new


_K: Ctx | None = None


def walk(pos, ridge=None, opts=None, cols=None):
    return E.walk_window(_K.D, cols or _K.cols, lambda p: OM.FEATURES[p], window=_K.W, positions=(pos,),
                         ridge=ridge, opts=opts)


def settings_walk(pos, st):
    """One position walked under {constant: value} (a single constant, or the combined set)."""
    ridge = {pos: float(st["RIDGE"])} if "RIDGE" in st else None
    opts = {"calib_bins": int(st["CALIB_EDGES"])} if st.get("CALIB_EDGES", FIXED) != FIXED else None
    om = {}
    if "CALIB_MIN" in st:
        om["CALIB_MIN"] = st["CALIB_MIN"]
    if "LAD_EPS" in st:
        om["LAD_EPS"] = st["LAD_EPS"]
    if "EDGES_SCALED" in st:
        om["CALIB_EDGES"] = tuple(e * st["EDGES_SCALED"] for e in OM.CALIB_EDGES)
    cols = None
    if "SNAP_DEFAULT" in st:
        cols = _K.snap_cols(st["SNAP_DEFAULT"])
        om["DEFAULTS"] = dict(OM.DEFAULTS, snap4=st["SNAP_DEFAULT"])
    with attr(OM, **om), attr(M, SNAP_DEFAULT=st.get("SNAP_DEFAULT", M.SNAP_DEFAULT)):
        return walk(pos, ridge, opts, cols)


def run_one(task):
    const, v, pos = task
    t = time.time()
    f = pfile(const, v, pos)
    if not f.exists():
        st = json.loads(v) if const == "COMBINED" else {const: v}
        np.save(f, settings_walk(pos, st))
    return f"{const}={v} {pos} ({time.time() - t:.0f}s)"


def run_tasks(tasks):
    tasks = [t for t in tasks if not pfile(*t).exists()]
    if not tasks:
        return
    print(f"{len(tasks)} walks", flush=True)
    with mp.get_context("fork").Pool(int(os.environ.get("CALIB_PROCS", "3"))) as pool:
        for msg in pool.imap_unordered(run_one, tasks):
            print(msg, flush=True)


def load_grids():
    p = OUT / "grids.json"
    if p.exists():
        return json.loads(p.read_text())
    return {c: {q: list(s["grid"]) for q in POSITIONS} for c, s in CONSTS.items()}


def readers(const):
    inv = json.loads((OUT / "inventory.json").read_text())
    return tuple(p for p in POSITIONS if inv["moves"][const][p])


def base():
    """Control walk (asserted equal to the walk made before own_model_eval gained calib_bins) and the probes."""
    global _K
    _K = Ctx()
    D = _K.D
    inv = {"moves": {}, "probe": {}, "largest_move": {}}
    for pos in POSITIONS:
        f = pfile("control", "today", pos)
        if not f.exists():
            np.save(f, walk(pos))
        old = OUT / f"control_{pos}.npy"       # walked by the code before the calib_bins option existed
        if old.exists():
            assert np.array_equal(np.load(old), np.load(f), equal_nan=True), f"default predictions moved at {pos}"
    inv["default_unchanged"] = "control walk equals the pre-edit walk to the bit at every position"
    run_tasks([(c, s["probe"], p) for c, s in CONSTS.items() for p in POSITIONS])
    for c, s in CONSTS.items():
        inv["moves"][c], inv["largest_move"][c], inv["probe"][c] = {}, {}, s["probe"]
        for p in POSITIONS:
            a, b = np.load(pfile("control", "today", p)), np.load(pfile(c, s["probe"], p))
            m = ~np.isnan(a)
            d = float(np.abs(a[m] - b[m]).max())
            inv["moves"][c][p], inv["largest_move"][c][p] = bool(d > 0), round(d, 4)
    # one constant's full walk through module attributes equals the option path (CALIB_EDGES: today's edges passed
    # as fixed edges must be the control)
    with attr(OM, CALIB_EDGES=tuple(OM.CALIB_EDGES)):
        again = walk("QB")
    assert np.array_equal(again, np.load(pfile("control", "today", "QB")), equal_nan=True)
    # SNAP_DEFAULT rows
    snap = {"identified": "stored snap4 exactly matrix.SNAP_DEFAULT (0.6) with snap_slope 0 (no snap in the window); "
                          "own_model.DEFAULTS['snap4'] fires only where the field is absent",
            "fired": {}, "field_absent": {}, "train_fired": {}}
    for p in POSITIONS:
        g = D.graded & _K.scored & (D.pos == p) & np.isin(D.season, _K.seasons(p)) & ~np.isnan(
            np.load(pfile("control", "today", p)))
        snap["fired"][p] = {int(s): int((g & _K.fired & (D.season == s)).sum()) for s in _K.seasons(p)
                            if (g & _K.fired & (D.season == s)).any()}
        snap["field_absent"][p] = int((g & _K.snap_none).sum())
        snap["train_fired"][p] = int((D.trainable & ~D.is_wide & (D.pos == p) & _K.fired).sum())
    inv["snap_default"] = snap
    inv["features_read_snap"] = {p: [n for n in ("snap4", "snap_x_imp") if n in OM.FEATURES[p]] for p in POSITIONS}
    inv["calib_pos"], inv["fit_mode"] = list(OM.CALIB_POS), dict(OM.FIT_MODE)
    (OUT / "inventory.json").write_text(json.dumps(inv, indent=1))
    for c in CONSTS:
        print(c, "moves", [p for p in POSITIONS if inv["moves"][c][p]], inv["largest_move"][c])
    print("snap fired", snap["fired"], "absent", snap["field_absent"])


def grid_tasks(grids):
    out = []
    for c, s in CONSTS.items():
        for p in readers(c):
            out += [(c, v, p) for v in grids[c][p] if v != s["today"]]
    out += [("EDGES_SCALED", k, p) for k in SCALES for p in readers("CALIB_EDGES")]
    return out


def vars_():
    global _K
    _K = _K or Ctx()
    run_tasks(grid_tasks(load_grids()))


# ---------------------------------------------------------------------------
# Scoring
# ---------------------------------------------------------------------------
class Frame:
    """Predictions by (constant, value) on one Data, with the paired comparisons the rule and the verdict read."""

    def __init__(self, D, seasons_of, scored, loader, fired=None):
        self.D, self.seasons_of, self.scored, self.loader, self.fired = D, seasons_of, scored, loader, fired
        self._pred, self._cmp, self._mask, self._pr = {}, {}, {}, {}

    def pred(self, const, v, poss):
        """Full-length array: the control with `poss` replaced by the variant (today's value: the control)."""
        key = (const, v, tuple(poss))
        if key not in self._pred:
            out = self.loader("control", "today", POSITIONS).copy() if const != "control" else None
            if const == "control":
                out = self.loader(const, v, POSITIONS)
            elif v != self.today(const):
                got = self.loader(const, v, tuple(poss))
                k = ~np.isnan(got) & np.isin(self.D.pos, poss)
                out[k] = got[k]
            self._pred[key] = out
        return self._pred[key]

    def today(self, const):
        return CONSTS[const]["today"] if const in CONSTS else 1

    @property
    def control(self):
        return self.pred("control", "today", POSITIONS)

    def mask(self, poss, extra=None):
        key = (tuple(poss), extra)
        if key not in self._mask:
            D, m = self.D, np.zeros(self.D.n, bool)
            for p in poss:
                m |= (D.pos == p) & np.isin(D.season, self.seasons_of(p))
            m &= D.graded & self.scored & ~np.isnan(self.control)
            if extra == "fired":
                m &= self.fired
            elif extra == "starters":
                m &= self.starters()
            elif extra == "rest":
                m &= ~self.starters()
            elif extra in BANDS:
                m &= (D.week >= BANDS[extra][0]) & (D.week <= BANDS[extra][1])
            self._mask[key] = m
        return self._mask[key]

    def starters(self):
        if "st" not in self._mask:
            D, c = self.D, self.control
            st = np.zeros(D.n, bool)
            ok = D.graded & self.scored & ~np.isnan(c)
            key = D.season * 100 + D.week
            for p in POSITIONS:
                for k in np.unique(key[ok & (D.pos == p)]):
                    idx = np.where(ok & (D.pos == p) & (key == k))[0]
                    st[idx[np.argsort(-c[idx], kind="stable")[:TOP[p]]]] = True
            self._mask["st"] = st
        return self._mask["st"]

    def cmp(self, a, b, mask_key, season):
        """C.compare of two (const, value, poss) predictions on a mask's rows of one season, cached."""
        key = (a, b, mask_key, season)
        if key not in self._cmp:
            m = self.mask(*mask_key) & (self.D.season == season)
            self._cmp[key] = C.compare(self.D, self.pred(*a), self.pred(*b), m)
        return self._cmp[key]

    def per_season(self, a, b, mask_key, seasons):
        return {s: d for s in seasons for d in [self.cmp(a, b, mask_key, s)] if d.get("n")}

    # -- pick-right on close pairs (pairwise.hit_rate, vectorised; asserted equal in score()) --
    def pr_groups(self, pkey, poss):
        key = (pkey, tuple(poss))
        if key not in self._pr:
            D, num, out = self.D, self.pred(*pkey), {}
            for p in poss:
                m = self.mask((p,))
                gk = D.season[m] * 100 + D.week[m]
                a, y = num[m], D.actual[m]
                for g in np.unique(gk):
                    s = gk == g
                    i, j = np.triu_indices(int(s.sum()), 1)
                    dn, dp = a[s][i] - a[s][j], y[s][i] - y[s][j]
                    cl = (dn != 0) & (np.abs(dn) <= PW.CLOSE)
                    h = np.where(dp == 0, 0.5, ((dn > 0) == (dp > 0)).astype(float))
                    out[(p, int(g))] = (float(h[cl].sum()), int(cl.sum()))
            self._pr[key] = out
        return self._pr[key]

    def pick_right(self, akey, bkey, poss, seasons):
        """Close-pair pick-right of b against a: per season and pooled (seasons at equal weight); z from the
        position-week groups (ratio linearised)."""
        A, B = self.pr_groups(akey, poss), self.pr_groups(bkey, poss)
        per = {}
        for s in seasons:
            gs = [g for g in A if g[1] // 100 == s]
            ha, na = np.array([A[g][0] for g in gs]), np.array([A[g][1] for g in gs])
            hb, nb = np.array([B[g][0] for g in gs]), np.array([B[g][1] for g in gs])
            if not len(gs) or na.sum() == 0 or nb.sum() == 0:
                continue
            ra, rb = ha.sum() / na.sum(), hb.sum() / nb.sum()
            lin = (hb - rb * nb) / nb.sum() - (ha - ra * na) / na.sum()
            se = float(np.sqrt(len(gs) / max(len(gs) - 1, 1) * (lin ** 2).sum()))
            per[s] = {"today": round(float(ra), 4), "new": round(float(rb), 4), "diff": float(rb - ra), "se": se,
                      "pairs": int(na.sum())}
        if not per:
            return {"pooled": None, "seasons": {}}
        k = len(per)
        diff = sum(d["diff"] for d in per.values()) / k
        se = float(np.sqrt(sum(d["se"] ** 2 for d in per.values())) / k)
        pooled = {"today": round(sum(d["today"] for d in per.values()) / k, 4),
                  "new": round(sum(d["new"] for d in per.values()) / k, 4), "diff": round(diff, 5),
                  "z": None if se == 0 else round(diff / se, 2), "pairs": sum(d["pairs"] for d in per.values())}
        if se == 0:
            pooled["z"] = 0.0 if diff == 0 else None
        for d in per.values():
            d["z"] = (0.0 if d["diff"] == 0 else None) if d["se"] == 0 else round(d["diff"] / d["se"], 2)
            d["diff"], d["se"] = round(d["diff"], 5), round(d["se"], 5)
        return {"pooled": pooled, "seasons": per}


class Cell:
    """One constant on one set of positions' rows: the curve, R, the bootstrap."""

    def __init__(self, F: Frame, const, poss, grid, extra=None):
        self.F, self.const, self.poss, self.grid, self.extra = F, const, tuple(poss), list(grid), extra
        self.today = F.today(const)
        self.mk = (self.poss, extra)
        self.seasons = sorted(set(s for p in poss for s in F.seasons_of(p)) & set(
            int(s) for s in np.unique(F.D.season[F.mask(*self.mk)])))
        self.n = int(F.mask(*self.mk).sum())
        self.loss = {}
        m = F.mask(*self.mk)
        for s in self.seasons:
            k = m & (F.D.season == s)
            self.loss[s] = {v: float(np.abs(self.p(v)[k] - F.D.actual[k]).mean()) for v in self.values()}

    def values(self):
        return self.grid if self.today in self.grid else self.grid + [self.today]

    def key(self, v):
        return (self.const, v, self.poss)

    def p(self, v):
        return self.F.pred(*self.key(v))

    def se_for(self, S):
        S = tuple(S)

        def se(best, v):
            return P.pooled(self.F.per_season(self.key(best), self.key(v), self.mk, S))["se"]
        return se

    def curve(self, S):
        c = R.pooled_curve(self.loss, S)
        return {v: c[v] for v in self.grid}

    def pick(self, S):
        return R.pick(self.grid, self.curve(S), self.se_for(S), self.today)

    def sums(self, S, universe=None):
        """Per season: (cluster index over `universe`'s clusters, |error| sums per grid value, row counts)."""
        F, m = self.F, self.F.mask(*self.mk)
        um = universe if universe is not None else m
        out = {}
        for s in S:
            k, ku = m & (F.D.season == s), um & (F.D.season == s)
            cl, inv = np.unique(F.D.cluster[ku], return_inverse=True)
            pos_in = np.searchsorted(cl, F.D.cluster[k])
            err = np.column_stack([np.abs(self.p(v)[k] - F.D.actual[k]) for v in self.grid])
            sm = np.zeros((len(cl), len(self.grid)))
            np.add.at(sm, pos_in, err)
            out[s] = (sm, np.bincount(pos_in, minlength=len(cl)).astype(float))
        return out

    def boot(self, S, n=BOOT, other: "Cell | None" = None, seed=7):
        """Team-game bootstrap of the argmin grid index (seasons at equal weight). With `other` (a cell on a
        subset of these rows, same grid): the joint draw, returns (idx self, idx other)."""
        rng = np.random.default_rng(seed)
        um = self.F.mask(*self.mk)
        mine, oth = self.sums(S), (other.sums(S, um) if other is not None else None)
        a, b = np.zeros(n, int), np.zeros(n, int)
        for i in range(n):
            ca, cb = np.zeros(len(self.grid)), np.zeros(len(self.grid))
            for s in S:
                sm, cnt = mine[s]
                idx = rng.integers(0, len(cnt), len(cnt))
                ca += sm[idx].sum(0) / max(cnt[idx].sum(), 1.0)
                if oth is not None:
                    so, co = oth[s]
                    cb += so[idx].sum(0) / max(co[idx].sum(), 1.0)
            a[i], b[i] = int(np.argmin(ca)), int(np.argmin(cb))
        return (a, b) if other is not None else a


def cell_value(pool: Cell, own: Cell, S, n=BOOT_NESTED):
    """The registered position rule on the seasons S: the pooled pick unless the position's optimum differs from the
    pooled optimum by more than 2 SE of the difference (joint team-game bootstrap, grid-index units); thin: pooled."""
    rp = pool.pick(S)
    out = {"value": rp["pick"], "from": "pooled", "pooled": rp}
    if own.n < THIN:
        out["thin"] = True
        return out
    ro = own.pick(S)
    out["own"] = ro
    di = own.grid.index(ro["best"]) - pool.grid.index(rp["best"])
    if di == 0:
        return out
    a, b = pool.boot(S, n, own)
    sd = float(np.std(b - a))
    out["interaction"] = {"index_gap": di, "se": round(sd, 3), "own_best": ro["best"], "pooled_best": rp["best"]}
    if abs(di) > 2 * sd:
        out.update(value=ro["pick"])
        out["from"] = "own"
    return out


def score_cell(F: Frame, const, pos, grid, pool: Cell | None, curve_extra=None, subset_extra="starters",
               cells=None):
    """Everything the registration asks for one constant x position (pos "POOL": the readers together)."""
    poss = pool.poss if pos == "POOL" else (pos,)
    own = pool if pos == "POOL" else Cell(F, const, poss, grid, curve_extra)
    seasons = sorted(set(s for p in poss for s in F.seasons_of(p)))
    seasons = [s for s in seasons if F.mask(poss)[F.D.season == s].any()]
    today, ck = F.today(const), ("control", "today", POSITIONS)

    def value(S):
        if pool is None or pos == "POOL":
            r = own.pick(S)
            return {"value": r["pick"], "from": "own", "own": r}
        return cell_value(pool, own, S)

    src0 = pool if (pool is not None and own.n < THIN) else own     # a thin cell reads the pooled cell's seasons
    nest, path = {}, F.control.copy()
    for i, y in enumerate(seasons):
        S = [s for s in seasons[:i] if s in src0.seasons] if curve_extra else seasons[:i]
        if not S:
            nest[y] = {"value": today, "from": "first scored season: today's"}
            continue
        got = value(S)
        nest[y] = {"value": got["value"], "from": got["from"]}
        k = (F.D.season == y) & np.isin(F.D.pos, poss)
        path[k] = F.pred(const, got["value"], poss)[k]
    nk = ("nested:" + const + ":" + pos, 0, poss)
    F._pred[nk] = path
    allm = (poss, None)
    per = F.per_season(ck, nk, allm, seasons)
    # a targeted season too small for a standard error (one team-game) is left out of the targeted pool
    sub = P.pooled({s: d for s, d in F.per_season(ck, nk, (poss, subset_extra), seasons).items()
                    if d.get("se") is not None})
    po = P.pooled_only_seasons(seasons)
    v = P.verdict(per, subset=sub, sound=SOUND, seasons=tuple(seasons), pooled_only=po)
    full = value([s for s in seasons if s in src0.seasons] if curve_extra else seasons)
    derived = full["value"]
    rsel = full.get("own") if full["from"] == "own" else full.get("pooled")
    src = own if full["from"] == "own" else pool
    edge = (not rsel["inert"]) and R.is_edge(src.grid, derived)
    dk = (const, derived, poss)
    fixed = F.per_season(ck, dk, allm, seasons)
    fp = P.pooled(fixed)
    pr = F.pick_right(ck, dk, poss, seasons)
    prn = F.pick_right(ck, nk, poss, seasons)
    bo = own.boot(own.seasons)
    gi = sorted(bo)
    views = {name: P.pooled(F.per_season(ck, dk, (poss, name), seasons))
             for name in list(BANDS) + ["starters", "rest"] + (["fired"] if subset_extra == "fired" else [])}
    ok, why = R.passes(adopt=bool(v["adopt"]), derived=derived, today=today, edge=edge, inert=rsel["inert"],
                       fixed_gain=fp["gain"], pick_right_z=(pr["pooled"] or {}).get("z"),
                       guards=len(v.get("season_block") or []))
    ro = own.pick(own.seasons)
    cur = own.curve(own.seasons)
    return {
        "const": const, "pos": pos, "n": int(F.mask(*allm).sum()), "n_curve": own.n, "seasons": seasons,
        "window": f"{seasons[0]}-{seasons[-1]}", "pooled_only": list(po), "thin": own.n < THIN, "grid": own.grid,
        "today": today, "nested_picks": nest, "derived": derived, "derived_from": full["from"],
        "interaction": full.get("interaction"), "rule": {"kind": rsel["kind"], "best": rsel["best"],
                                                         "plateau": rsel["plateau"], "flat": rsel["flat"],
                                                         "inert": rsel["inert"]},
        "own_rule": {"kind": ro["kind"], "pick": ro["pick"], "best": ro["best"], "plateau": ro["plateau"],
                     "inert": ro["inert"]},
        "edge": edge,
        "optimum": {"best": ro["best"], "lo": own.grid[gi[int(0.025 * len(gi))]],
                    "hi": own.grid[gi[int(0.975 * len(gi)) - 1]], "boot": BOOT},
        "curve": {str(g): round(cur[g], 5) for g in own.grid},
        "curve_today": round(R.pooled_curve(own.loss, own.seasons)[today], 5),
        "fixed_grid": {str(g): _short(F.per_season(ck, (const, g, poss), allm, seasons)) for g in own.grid
                       if g != today},
        "nested": {"pooled": v["pooled"], "seasons": {s: _d(d) for s, d in per.items()}, "targeted": sub,
                   "adopt": bool(v["adopt"]), "verdict": v["verdict"], "path": v["path"], "reasons": v.get("reasons"),
                   "season_block": v.get("season_block"), "guard": v.get("guard"),
                   "pick_right": prn},
        "fixed": {"pooled": fp, "seasons": {s: _d(d) for s, d in fixed.items()}, "pick_right": pr, "views": views},
        "passes": ok, "why_stands": why,
    }


def _d(d):
    return {k: d.get(k) for k in ("n", "mae_a", "mae_b", "gain", "se", "z", "pct")}


def _short(per):
    p = P.pooled(per)
    return {"pct": p["pct"], "z": p["z"], "gain": p["gain"], "season_z": {s: d.get("z") for s, d in per.items()}}


def base_loader(const, v, poss):
    out = None
    for p in poss:
        f = pfile(const, v, p)
        got = np.load(f)
        out = got.copy() if out is None else np.where(np.isnan(out), got, out)
    return out


def score_base(F, grids):
    res, edges = {}, []
    for const, s in CONSTS.items():
        rd = readers(const)
        extra = "fired" if const == "SNAP_DEFAULT" else None
        sub = "fired" if const == "SNAP_DEFAULT" else "starters"
        pool = Cell(F, const, rd, grids[const][rd[0]], extra) if s["shared"] else None
        for pos in rd + (("POOL",) if pool is not None else ()):
            g = grids[const][pos if pos != "POOL" else rd[0]]
            c = score_cell(F, const, pos, g, pool, extra, sub)
            res[f"{const}|{pos}"] = c
            if c["edge"] or c["own_rule"]["best"] in (c["grid"][0], c["grid"][-1]) and not c["own_rule"]["inert"]:
                edges.append((const, pos, c["derived"] if c["edge"] else c["own_rule"]["best"]))
            print(f"{const} {pos}: n {c['n']} derived {c['derived']} ({c['rule']['kind']}, {c['derived_from']}) nested "
                  f"z {c['nested']['pooled']['z']} targeted {c['nested']['targeted']['z']} fixed "
                  f"{c['fixed']['pooled']['pct']} z {c['fixed']['pooled']['z']} -> "
                  f"{'PASSES' if c['passes'] else 'stands'}", flush=True)
    return res, edges


def matrix_frame(grid):
    """The matrix model's own walk (design "own": matrix.fit through calibrate.fit_np with its median offsets) at
    each ridge, 2021-26 on today's rows; every position."""
    f = OUT / "matrix_preds.npz"
    D, _, _ = E.window_data(None, log=lambda *a: None)
    have = dict(np.load(f)) if f.exists() else {}
    need = [v for v in grid if tag(v) not in have]
    if need:
        fn = C.design_fn("own")
        models = {tag(v): (lambda pos, v=v: (lambda sp: sp if sp[0] == "raw" else (sp[0], sp[1], float(v)) + sp[3:])(
            fn(pos))) for v in need}
        have.update(C.walk_seasons(D, models, E.TARGETS))
        np.savez(f, **have)

    def loader(const, v, poss):
        return have[tag(1 if const == "control" else v)]
    return Frame(D, lambda p: list(P.ADOPT_SEASONS), np.ones(D.n, bool), loader)


def score():
    global _K
    _K = _K or Ctx()
    grids = load_grids()
    for rnd in range(R.MAX_EXTEND + 1):
        run_tasks(grid_tasks(grids))
        F = Frame(_K.D, _K.seasons, _K.scored, base_loader, _K.fired)
        if rnd == 0:     # the vectorised pick-right is pairwise.hit_rate
            m = F.mask(("QB",))
            ref = PW.hit_rate([((int(s), int(w)), float(a), float(y)) for s, w, a, y in zip(
                _K.D.season[m], _K.D.week[m], F.control[m], _K.D.actual[m])])
            got = F.pr_groups(("control", "today", POSITIONS), ("QB",))
            assert sum(g[1] for g in got.values()) == ref["close_pairs"]
            assert abs(sum(g[0] for g in got.values()) / ref["close_pairs"] - ref["close_hit"]) < 1e-12
            for p in POSITIONS:   # the control scores exactly 0
                d = P.pooled(F.per_season(("control", "today", POSITIONS), ("RIDGE", 1, (p,)), ((p,), None),
                                          _K.seasons(p)))
                assert d["gain"] == 0 and d["z"] == 0.0, d
        res, edges = score_base(F, grids)
        grew = False
        if rnd < R.MAX_EXTEND and not os.environ.get("CALIB_NO_EXTEND"):   # a resumed run must not extend again
            for const, pos, val in edges:
                for p in (readers(const) if CONSTS[const]["shared"] else (pos,)):
                    g2 = R.extend(grids[const][p], val, step(const))
                    if g2 and g2 != grids[const][p]:
                        grids[const][p], grew = g2, True
        (OUT / "grids.json").write_text(json.dumps(grids))
        if not grew:
            break
        print("extending:", sorted(set((c, p) for c, p, _ in edges)), flush=True)
    out = {"cells": res, "grids": grids, "extension_rounds": rnd}
    # diagnostic edges_scaled
    rd = readers("CALIB_EDGES")
    ck = ("control", "today", POSITIONS)
    out["edges_scaled"] = {}
    for p in rd:
        for k in SCALES:
            F._pred[("EDGES_SCALED", k, (p,))] = np.where(np.isnan(np.load(pfile("EDGES_SCALED", k, p))), F.control,
                                                          np.load(pfile("EDGES_SCALED", k, p)))
            per = F.per_season(ck, ("EDGES_SCALED", k, (p,)), ((p,), None), _K.seasons(p))
            out["edges_scaled"][f"{p}|x{k}"] = dict(_short(per), n=P.pooled(per)["n"], mae_a=P.pooled(per)["mae_a"],
                                                    mae_b=P.pooled(per)["mae_b"])
    # combined set per position (fixed values, in-sample)
    out["combined"] = {}
    for p in POSITIONS:
        cells = [c for c in res.values() if c["pos"] == p and c["passes"]]
        hist = []
        while cells:
            st = {c["const"]: c["derived"] for c in cells}
            key = json.dumps(st, sort_keys=True)
            run_tasks([("COMBINED", key, p)])
            F._pred[("COMBINED", key, (p,))] = np.where(np.isnan(np.load(pfile("COMBINED", key, p))), F.control,
                                                        np.load(pfile("COMBINED", key, p)))
            per = F.per_season(ck, ("COMBINED", key, (p,)), ((p,), None), _K.seasons(p))
            pl = P.pooled(per)
            blocks = P.season_check(per, pooled_only=P.pooled_only_seasons(_K.seasons(p)))
            ok = (pl["z"] is not None and pl["z"] >= -1) and len(blocks) <= 1
            hist.append({"set": st, "pooled": pl, "seasons": {s: _d(d) for s, d in per.items()},
                         "season_block": blocks, "ok": ok,
                         "pick_right": F.pick_right(ck, ("COMBINED", key, (p,)), (p,), _K.seasons(p))})
            if ok:
                break
            worst = min(cells, key=lambda c: c["nested"]["pooled"]["z"] or 0)
            cells = [c for c in cells if c is not worst]
        out["combined"][p] = {"passing_cells": [c["const"] for c in res.values() if c["pos"] == p and c["passes"]],
                              "rounds": hist, "kept": hist[-1]["set"] if hist and hist[-1]["ok"] else {}}
    # matrix.RIDGE on the matrix model's own MAE
    mg = json.loads((OUT / "matrix_grid.json").read_text()) if (OUT / "matrix_grid.json").exists() else list(RGRID)
    mres = {}
    for rnd in range(R.MAX_EXTEND + 1):
        MF = matrix_frame(mg)
        grew = False
        nxt = list(mg)
        for p in POSITIONS:
            c = score_cell(MF, "matrix.RIDGE", p, mg, None)
            mres[p] = c
            b = c["derived"] if c["edge"] else (c["own_rule"]["best"] if not c["own_rule"]["inert"] else None)
            g2 = R.extend(nxt, b, step("matrix.RIDGE")) if b is not None and rnd < R.MAX_EXTEND and not \
                os.environ.get("CALIB_NO_EXTEND") else None
            if g2:
                nxt, grew = g2, True
        if not grew:
            break
        mg = sorted(nxt)
    for p, c in mres.items():
        print(f"matrix.RIDGE {p}: derived {c['derived']} ({c['rule']['kind']}) nested z {c['nested']['pooled']['z']} "
              f"-> {'PASSES' if c['passes'] else 'stands'}", flush=True)
    (OUT / "matrix_grid.json").write_text(json.dumps(mg))
    out["matrix_ridge"] = {"cells": mres, "grid": mg, "design": "own", "window": "2021-2026, today's rows"}
    out["inventory"] = json.loads((OUT / "inventory.json").read_text())
    (OUT / "part_a.json").write_text(json.dumps(out, indent=1, default=str))
    print("written", OUT / "part_a.json")


def record():
    res = json.loads((OUT / "part_a.json").read_text())
    reg = P.Registry(REG)
    cells = dict(res["cells"], **{f"matrix.RIDGE|{p}": c for p, c in res["matrix_ridge"]["cells"].items()})
    if reg.entry(IDEA, "nested_rule")["result"] is None:
        reg.record(IDEA, "nested_rule", {
            "summary": f"{sum(1 for c in cells.values() if c['passes'])} of {len(cells)} cells pass",
            "cells": {k: {"n": c["n"], "today": c["today"], "derived": c["derived"], "rule": c["rule"]["kind"],
                          "nested_picks": {y: d["value"] for y, d in c["nested_picks"].items()},
                          "nested_pooled": c["nested"]["pooled"], "targeted_z": c["nested"]["targeted"]["z"],
                          "verdict": c["nested"]["verdict"], "season_block": c["nested"]["season_block"],
                          "fixed_pct": c["fixed"]["pooled"]["pct"], "fixed_z": c["fixed"]["pooled"]["z"],
                          "pick_right_z": (c["fixed"]["pick_right"]["pooled"] or {}).get("z"),
                          "passes": c["passes"], "why_stands": c["why_stands"]} for k, c in cells.items()}})
    if reg.entry(IDEA, "fixed_grid")["result"] is None:
        reg.record(IDEA, "fixed_grid", {"summary": "pooled gain (share of MAE) and z of each grid value held for "
                                                   "every season, against today's",
                                        "cells": {k: {g: [d["pct"], d["z"]] for g, d in c["fixed_grid"].items()}
                                                  for k, c in cells.items()}})
    if reg.entry(IDEA, "combined_set")["result"] is None:
        reg.record(IDEA, "combined_set", {"summary": "passing derived values on together per position (in-sample)",
                                          "positions": {p: {"passing_cells": d["passing_cells"], "kept": d["kept"],
                                                            "rounds": [{"set": r["set"], "pct": r["pooled"]["pct"],
                                                                        "z": r["pooled"]["z"], "ok": r["ok"]}
                                                                       for r in d["rounds"]]}
                                                        for p, d in res["combined"].items()}})
    if reg.entry(IDEA, "edges_scaled")["result"] is None:
        reg.record(IDEA, "edges_scaled", {"summary": "today's CALIB_EDGES x k, fixed edges, every season",
                                          "cells": res["edges_scaled"]})
    print(P.registry_table(REG))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    {"base": base, "vars": vars_, "score": score, "record": record}[sys.argv[1]]()
