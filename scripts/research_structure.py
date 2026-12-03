"""Is the skeleton right? Probes of other model families against the champion (offline; numpy).
Writes reports/research_model_structure.json (the report is reports/research_model_structure.md).

    python scripts/research_structure.py [--only control diag lad hurdle corr tweedie gam two_part eb gbm stack]

Research only: nothing here is read at runtime. Rows are the rebuilt rows of the last full check
(.cache/full_checks_rows.json.gz; scripts/research_full_checks.py), the champion is own_model.FEATURES
walked rolling origin 2021-26 (own_model_eval.walk), and every variant is compared with it on identical
graded rows, paired, SEs clustered by team-game, seasons pooled with equal weights. The no-change
control must be exactly 0, a second champion walk must equal the first, and this script's own walker
running the champion's ridge ("ridge_replica") must reproduce the champion.

Variants, named before any was run (probes of the ceiling of a family, not adoption candidates; no
setting was tuned on the results):
  ridge_replica  this script's walker with the champion's ridge core + the champion's median shift
  lad            direct median (least-absolute-deviation) regression on the same inputs, ridge penalty,
                 by iteratively reweighted least squares; NO median shift after it
  lad_cal        the same, with the champion's median shift after it
  tweedie15      log-link GLM (multiplicative effects), Tweedie variance power 1.5, same inputs, ridge
                 penalty; then the champion's median shift
  poisson        the same with power 1 (quasi-Poisson)
  gam            the champion's ridge + two hinge terms (knots at the training terciles) on each of a
                 fixed list of main inputs: piecewise-linear curves instead of straight lines
  two_part       frequency x severity: carries and targets a game (two ridge fits) x points per carry
                 and per target (two opportunity-weighted ridge fits) + the mean of the rest; then the
                 median shift (RB, WR, TE)
  two_part_in    the champion's inputs + that product as one more input (parts, then a final model)
  eb10, eb30     credibility on the residual: the champion + n/(n+k) x (the player's mean miss so far,
                 this season and last at half weight, less the position's), k = 10 and 30 games
  gbm            least-absolute-deviation boosted trees (depth 2, 40 trees, rate 0.15, leaves of 200+
                 rows; QB 60+) on the champion's training residuals, refitted every 4 weeks, added to
                 the champion
  lad_5it        lad stopped after 5 reweighting passes (what a stdlib fit in CI could afford)
  hurdle         zero-inflated two-part: chance of a result above 0 (ridge logistic) x points when above 0
                 (ridge), then the median shift (RB, WR, TE)
  stack_lad_gbm  final model over three: champion, lad_cal and gbm, weights on a 0.1 grid summing to 1,
                 chosen each week on all earlier walk-forward predictions
  stack_<alt>    final model: champion and one alternative blended, the weight (0, 0.1 .. 1) chosen each
                 week on all earlier walk-forward predictions (0 until 300 rows)
  avg_all        champion and every alternative core averaged with equal weights (no fitted weights)
Diagnostics (report only): the Buhlmann credibility constant the data imply for points a game against
own_model.SHRINK_K, the share of results under the champion, residual skew.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import calibrate as C  # noqa: E402
import own_model as OM  # noqa: E402
import own_model_eval as E  # noqa: E402
import protocol as P  # noqa: E402
from sources import CACHE, ROOT  # noqa: E402

OUT = ROOT / "reports" / "research_model_structure.json"
ROWS = CACHE / "full_checks_rows.json.gz"
PRED = CACHE / "research_structure_preds.npz"
SKILL = OM.SKILL
MAIN = ("QB", "RB", "WR", "TE")
ALL = OM.POSITIONS
GAM_INPUTS = {"QB": ["recent", "xfp", "implied", "qb_own", "total"],
              "skill": ["vol", "recent", "xfp", "om_shr", "om_ppg", "om_xpts_cq", "om_xpts_q", "implied", "snap4",
                        "ecr_wk_l"]}
EB_K = (10.0, 30.0)
GBM = {"trees": 40, "rate": 0.15, "leaf": {"QB": 60}, "leaf_default": 200, "bins": 32, "every": 4}
STACK_MIN = 300


def log(*a):
    print(*a, flush=True)


# ---------------------------------------------------------------------------
# Cores: fit(X, y, w, ctx) -> f(Xnew) = value before the median shift (floored at 0)
# ---------------------------------------------------------------------------
def _std(X, w):
    tw = w.sum()
    mu = (w[:, None] * X).sum(0) / tw
    sd = np.sqrt((w[:, None] * (X - mu) ** 2).sum(0) / tw)
    sd[sd == 0] = 1.0
    return mu, sd


def _ridge_beta(Z, y, w, lam):
    Pm = np.eye(Z.shape[1]) * lam
    Pm[0, 0] = 0.0
    return np.linalg.solve(Z.T @ (w[:, None] * Z) + Pm, Z.T @ (w * y))


def _design(X, mu, sd):
    return np.hstack([np.ones((len(X), 1)), (X - mu) / sd])


def core_ridge(X, y, w, ctx):
    mu, sd = _std(X, w)
    Z = _design(X, mu, sd)
    beta = _ridge_beta(Z, y, w, OM.RIDGE.get(ctx["pos"], 1.0) * w.sum() / len(y))
    return lambda Xn: np.maximum(_design(Xn, mu, sd) @ beta, 0.0)


def core_lad(X, y, w, ctx, iters=30, eps=0.25):
    mu, sd = _std(X, w)
    Z = _design(X, mu, sd)
    lam = OM.RIDGE.get(ctx["pos"], 1.0) * w.sum() / len(y)
    beta = _ridge_beta(Z, y, w, lam)
    for _ in range(iters):
        a = w / np.maximum(np.abs(y - Z @ beta), eps)
        beta = _ridge_beta(Z, y, a, lam * a.sum() / w.sum())
    return lambda Xn: np.maximum(_design(Xn, mu, sd) @ beta, 0.0)


def core_lad5(X, y, w, ctx):
    return core_lad(X, y, w, ctx, iters=5)


def core_hurdle(X, y, w, ctx, iters=12):
    mu, sd = _std(X, w)
    Z = _design(X, mu, sd)
    lam = OM.RIDGE.get(ctx["pos"], 1.0) * w.sum() / len(y)
    hit = (y > 0).astype(float)
    beta = np.zeros(Z.shape[1])
    beta[0] = np.log(np.average(hit, weights=w) / (1 - np.average(hit, weights=w)))
    for _ in range(iters):
        eta = np.clip(Z @ beta, -8, 8)
        p = 1 / (1 + np.exp(-eta))
        W = np.maximum(w * p * (1 - p), 1e-12)
        beta = _ridge_beta(Z, eta + (hit - p) / np.maximum(p * (1 - p), 1e-6), W, lam * W.sum() / w.sum())
    k = y > 0
    f = core_ridge(X[k], y[k], w[k], ctx)
    return lambda Xn: f(Xn) / (1 + np.exp(-np.clip(_design(Xn, mu, sd) @ beta, -8, 8)))


def core_tweedie(power):
    def core(X, y, w, ctx, iters=15):
        mu, sd = _std(X, w)
        Z = _design(X, mu, sd)
        lam = OM.RIDGE.get(ctx["pos"], 1.0) * w.sum() / len(y)
        yc = np.maximum(y, 0.0)
        eta = np.log(np.maximum(Z @ _ridge_beta(Z, y, w, lam), 0.3))
        beta = None
        for _ in range(iters):
            m = np.exp(np.clip(eta, -3.0, 4.2))
            W = w * m ** (2.0 - power)
            beta = _ridge_beta(Z, eta + (yc - m) / m, W, lam * W.sum() / w.sum())
            eta = np.clip(Z @ beta, -3.0, 4.2)
        return lambda Xn: np.exp(np.clip(_design(Xn, mu, sd) @ beta, -3.0, 4.2))
    return core


def core_gam(X, y, w, ctx):
    want = GAM_INPUTS["QB"] if ctx["pos"] == "QB" else GAM_INPUTS["skill"]
    js = [ctx["names"].index(n) for n in want if n in ctx["names"]]
    knots = [(j, q) for j in js for q in np.quantile(X[:, j], (1 / 3, 2 / 3))]

    def grow(A):
        return np.hstack([A] + [np.maximum(A[:, [j]] - q, 0.0) for j, q in knots]) if knots else A
    f = core_ridge(grow(X), y, w, ctx)
    return lambda Xn: f(grow(Xn))


PARTS = {}   # carries, targets, rush_pts, rec_pts aligned to D rows (NaN: no stat line)


def _two_part(X, y, w, ctx):
    idx = ctx["idx"]
    car, tgt, rush, rec = (PARTS[k][idx] for k in ("car", "tgt", "rush", "rec"))
    ok = ~np.isnan(car)
    c = dict(ctx)
    fc = core_ridge(X[ok], car[ok], w[ok], c)
    ft = core_ridge(X[ok], tgt[ok], w[ok], c)
    kc, kt = ok & (car > 0), ok & (tgt > 0)
    fpc = core_ridge(X[kc], rush[kc] / car[kc], w[kc] * car[kc], c) if kc.sum() >= 30 else (lambda Xn: np.zeros(len(Xn)))
    fpt = core_ridge(X[kt], rec[kt] / tgt[kt], w[kt] * tgt[kt], c) if kt.sum() >= 30 else (lambda Xn: np.zeros(len(Xn)))
    other = float(np.average((y - rush - rec)[ok], weights=w[ok]))
    return lambda Xn: np.maximum(fc(Xn) * np.clip(fpc(Xn), 0, 3) + ft(Xn) * np.clip(fpt(Xn), 0, 4) + other, 0.0)


def core_two_part(X, y, w, ctx):
    return _two_part(X, y, w, ctx)


def core_two_part_in(X, y, w, ctx):
    g = _two_part(X, y, w, ctx)
    f = core_ridge(np.column_stack([X, g(X)]), y, w, ctx)
    return lambda Xn: f(np.column_stack([Xn, g(Xn)]))


# ---------------------------------------------------------------------------
# The walker: own_model_eval.walk with a pluggable core (NEEDS fallback, median shift, QB layer, QB backup)
# ---------------------------------------------------------------------------
class Lab:
    def __init__(self):
        t = time.time()
        self.rows = json.loads(gzip.decompress(ROWS.read_bytes()))["rows"]
        self.D = C.Data(self.rows, C.opponents())
        self.cols = E.Cols(self.D)
        self.base = E.walk(self.D, self.cols, lambda p: OM.FEATURES[p])
        log(f"champion walked ({time.time() - t:.0f}s), {self.D.n} rows")

    def _tail(self, v, cal, idx, pos):
        D = self.D
        if cal:
            off = np.array([OM.calib_value(cal, float(x)) for x in v]) - v
            v = np.where(off != 0, np.maximum(v + off, 0.0), v)
        if E.LAYER and pos in OM.QB_LAYER_POS:
            import qb_quality as Q
            prm = OM.layer_params()
            v = v.copy()
            for j, i in enumerate(np.where(idx)[0]):
                v[j] *= Q.qb_upgrade_adj(pos, float(v[j]), D.rows[i], prm)[0]
        if pos == "QB":
            v = np.where(D.qb_backup[idx], D.qb_own_raw[idx], v)
        return v

    def _one(self, core, train, test, pos, s, names, calib):
        D, cols = self.D, self.cols
        idx = train & D.trainable & (D.pos == pos)
        if int(idx.sum()) < 30:
            return None
        X, y, w = cols.X(names, idx), D.actual[idx], E.ramp_weights(D, idx, s)
        f = core(X, y, w, {"pos": pos, "names": list(names), "idx": idx, "season": s})
        cal = None
        if calib and pos in OM.CALIB_POS:
            k = idx & (D.season >= s - 1)
            if k.any():
                cal = OM.calib_fit(f(cols.X(names, k)).tolist(), D.actual[k].tolist(), OM.CALIB_MODE)
        return self._tail(f(cols.X(names, test)), cal, test, pos)

    def walk(self, core, positions, calib=True):
        D, cols = self.D, self.cols
        out = np.full(D.n, np.nan)
        for s in E.TARGETS:
            for w in C.proto_weeks(s):
                test_all = D.graded & (D.season == s) & (D.week == w)
                if not test_all.any():
                    continue
                train = (D.season < s) | ((D.season == s) & (D.week < w))
                for pos in positions:
                    test = test_all & (D.pos == pos)
                    names = OM.FEATURES[pos]
                    if not test.any():
                        continue
                    need = [n for n in names if n in OM.NEEDS]
                    have = cols.present(need) if need else None
                    t_in = test if have is None else test & have
                    if t_in.any():
                        v = self._one(core, train if have is None else train & have, t_in, pos, s, names, calib)
                        if v is not None:
                            out[t_in] = v
                    rest = test & np.isnan(out)
                    if need and rest.any():
                        v = self._one(core, train, rest, pos, s, [n for n in names if n not in OM.NEEDS], calib)
                        if v is not None:
                            out[rest] = v
        return out

    def full(self, pred, positions):
        """The champion with `positions` replaced by pred (so every array covers every row)."""
        out = self.base.copy()
        k = np.isin(self.D.pos, positions) & ~np.isnan(pred) & ~np.isnan(self.base)
        out[k] = pred[k]
        return out

    def score(self, pred, positions):
        tab = E.by_pos_season(self.D, self.base, pred, positions=tuple(positions))
        out = {}
        for p in tuple(positions) + ("ALL",):
            v = P.adopt(tab[p]["seasons"])
            pl = tab[p]["pooled"]
            ss = {int(Y): d.get("pct") for Y, d in tab[p]["seasons"].items()}
            out[p] = {"pct": pl["pct"], "z": pl["z"], "gain": pl["gain"], "se": pl["se"], "mae_champion": pl["mae_a"],
                      "mae_variant": pl["mae_b"], "n": pl["n"], "wins_or_ties": v["wins_or_ties"],
                      "seasons_better": int(sum(1 for x in ss.values() if (x or 0) > 0)), "seasons": ss,
                      "passes_2se": bool(v["adopt"]) and p != "ALL"}
        return out


def line(name, sc):
    return f"{name:14s} " + " | ".join(
        f"{p} {100 * (d['pct'] or 0):+.2f}% z {d['z']} won {d['seasons_better']}/6 26:{100 * (d['seasons'].get(2026) or 0):+.1f}"
        for p, d in sc.items())


# ---------------------------------------------------------------------------
# Add-ons to the champion
# ---------------------------------------------------------------------------
def player_keys(lab):
    ids = E.sleeper_to_gsis()
    return [r.get("gsis") or ids.get(r.get("sleeper_id") or "") or f"s{r.get('sleeper_id')}" for r in lab.D.rows]


def load_parts(lab, keys):
    D = lab.D
    st = {}
    for s in E.SEASONS:
        with (CACHE / f"stats_player_week_{s}.csv").open(newline="") as fh:
            for r in csv.DictReader(fh):
                if r["season_type"] != "REG":
                    continue
                f = lambda k: float(r.get(k) or 0)  # noqa: E731
                st[(r["player_id"], s, int(r["week"]))] = (
                    f("carries"), f("targets"), 0.1 * f("rushing_yards") + 6 * f("rushing_tds"),
                    f("receptions") + 0.1 * f("receiving_yards") + 6 * f("receiving_tds"))
    arr = np.full((D.n, 4), np.nan)
    for i, r in enumerate(D.rows):
        v = st.get((keys[i], r["season"], r["week"]))
        if v and r["pos"] in SKILL:
            arr[i] = v
    for j, k in enumerate(("car", "tgt", "rush", "rec")):
        PARTS[k] = arr[:, j]
    m = D.trainable & np.isin(D.pos, SKILL)
    return float((~np.isnan(arr[m, 0])).mean())


def eb(lab, keys, k):
    D, base = lab.D, lab.base
    out = base.copy()
    for pos in MAIN:
        ii = np.where(D.graded & (D.pos == pos) & ~np.isnan(base))[0]
        ii = ii[np.lexsort((D.week[ii], D.season[ii]))]
        hist = defaultdict(list)        # player -> [(season, week, residual)]
        tot = defaultdict(lambda: [0.0, 0])   # season -> [sum, n] of residuals already seen
        pend, cur = [], None
        for i in ii:
            s, w = int(D.season[i]), int(D.week[i])
            if (s, w) != cur:           # only weeks before this one are known
                for kk, ss, ww, rr in pend:
                    hist[kk].append((ss, ww, rr))
                    tot[ss][0] += rr
                    tot[ss][1] += 1
                pend, cur = [], (s, w)
            pend.append((keys[i], s, w, float(D.actual[i] - base[i])))
            if pos == "QB" and D.qb_backup[i]:
                continue
            sw = sn = 0.0
            for ss, ww, rr in hist[keys[i]]:
                wt = 1.0 if ss == s else (0.5 if ss == s - 1 else 0.0)
                sw += wt * rr
                sn += wt
            if not sn:
                continue
            pn = tot[s][1] + 0.5 * tot[s - 1][1]
            pm = (tot[s][0] + 0.5 * tot[s - 1][0]) / pn if pn else 0.0
            out[i] = max(base[i] + sn / (sn + k) * (sw / sn - pm), 0.0)
    return out


def _wmedian(v, w):
    o = np.argsort(v)
    c = np.cumsum(w[o])
    return float(v[o][min(np.searchsorted(c, 0.5 * c[-1]), len(v) - 1)])


def gbm_fit(X, r, w, leaf, trees, rate, nb):
    n, F = X.shape
    edges = [np.unique(np.quantile(X[:, j], np.linspace(0, 1, nb + 1)[1:-1])) for j in range(F)]
    B = np.column_stack([np.searchsorted(edges[j], X[:, j], side="right") for j in range(F)])
    off = np.arange(F) * nb

    def best(rows, g):
        flat = (B[rows] + off).ravel()
        G = np.bincount(flat, np.repeat(g[rows] * w[rows], F), F * nb).reshape(F, nb).cumsum(1)
        W = np.bincount(flat, np.repeat(w[rows], F), F * nb).reshape(F, nb).cumsum(1)
        N = np.bincount(flat, None, F * nb).reshape(F, nb).cumsum(1)
        ok = (N >= leaf) & (N[:, -1:] - N >= leaf)
        with np.errstate(divide="ignore", invalid="ignore"):
            gain = np.where(ok, G ** 2 / W + (G[:, -1:] - G) ** 2 / (W[:, -1:] - W), -1.0)
        j, b = np.unravel_index(np.argmax(gain), gain.shape)
        return (int(j), int(b)) if gain[j, b] > 0 else None

    model, res = [], r.copy()
    allr = np.arange(n)
    for _ in range(trees):
        g = np.sign(res)
        top = best(allr, g)
        if top is None:
            break
        j, b = top
        node = {"j": j, "b": b, "kids": []}
        for side in (B[:, j] <= b, B[:, j] > b):
            rows = allr[side]
            sp = best(rows, g) if len(rows) >= 2 * leaf else None
            if sp is None:
                val = rate * _wmedian(res[rows], w[rows])
                res[rows] -= val
                node["kids"].append({"v": val})
            else:
                j2, b2 = sp
                lo, hi = rows[B[rows, j2] <= b2], rows[B[rows, j2] > b2]
                vl, vh = rate * _wmedian(res[lo], w[lo]), rate * _wmedian(res[hi], w[hi])
                res[lo] -= vl
                res[hi] -= vh
                node["kids"].append({"j": j2, "b": b2, "v": (vl, vh)})
        model.append(node)
    return {"edges": edges, "trees": model}


def gbm_predict(m, X):
    B = np.column_stack([np.searchsorted(m["edges"][j], X[:, j], side="right") for j in range(X.shape[1])])
    out = np.zeros(len(X))
    for t in m["trees"]:
        left = B[:, t["j"]] <= t["b"]
        for side, kid in zip((left, ~left), t["kids"]):
            if "j" in kid:
                lo = B[:, kid["j"]] <= kid["b"]
                out += np.where(side & lo, kid["v"][0], 0.0) + np.where(side & ~lo, kid["v"][1], 0.0)
            else:
                out += np.where(side, kid["v"], 0.0)
    return out


def gbm(lab):
    D, cols, base = lab.D, lab.cols, lab.base
    out = base.copy()
    used = defaultdict(lambda: defaultdict(int))
    layer, E.LAYER = E.LAYER, False       # the champion's training-row values, without the per-row QB layer loop
    try:
        for pos in MAIN:
            names = OM.FEATURES[pos]
            need = [n for n in names if n in OM.NEEDS]
            have = cols.present(need) if need else None
            for s in E.TARGETS:
                m = None
                for w in C.proto_weeks(s):
                    test = D.graded & (D.season == s) & (D.week == w) & (D.pos == pos) & ~np.isnan(base)
                    if (w - 2) % GBM["every"] == 0:
                        train = (D.season < s) | ((D.season == s) & (D.week < w))
                        idx = train & D.trainable & (D.pos == pos)
                        v = np.full(D.n, np.nan)
                        a = idx if have is None else idx & have
                        m1 = E.fit_np(D, cols, train if have is None else train & have, pos, s, names, OM.RIDGE.get(pos, 1.0))
                        if m1 is not None and a.any():
                            v[a] = E.predict_np(D, cols, m1, a, pos)
                        rest = idx & np.isnan(v)
                        if rest.any():
                            m0 = E.fit_np(D, cols, train, pos, s, [n for n in names if n not in OM.NEEDS], OM.RIDGE.get(pos, 1.0))
                            if m0 is not None:
                                v[rest] = E.predict_np(D, cols, m0, rest, pos)
                        k = idx & ~np.isnan(v) & ~D.qb_backup
                        X = np.column_stack([cols.X(names, k), v[k]])
                        m = gbm_fit(X, D.actual[k] - v[k], E.ramp_weights(D, k, s), GBM["leaf"].get(pos, GBM["leaf_default"]),
                                    GBM["trees"], GBM["rate"], GBM["bins"])
                        for t in m["trees"]:
                            used[pos][(names + ["champion"])[t["j"]]] += 1
                    te = test & ~D.qb_backup
                    if m is not None and te.any():
                        out[te] = np.maximum(base[te] + gbm_predict(m, np.column_stack([cols.X(names, te), base[te]])), 0.0)
    finally:
        E.LAYER = layer
    top = {p: sorted(u.items(), key=lambda kv: -kv[1])[:8] for p, u in used.items()}
    return out, top


def stack(lab, alt):
    """Champion x (1 - a) + alt x a, a chosen each week on every earlier walk-forward row of the position."""
    D, base = lab.D, lab.base
    out = base.copy()
    grid = np.linspace(0, 1, 11)
    path = {}
    for pos in MAIN:
        ii = np.where(D.graded & (D.pos == pos) & ~np.isnan(base) & ~np.isnan(alt) & np.isin(D.season, E.TARGETS))[0]
        ii = ii[np.lexsort((D.week[ii], D.season[ii]))]
        err = np.abs(D.actual[ii][:, None] - ((1 - grid) * base[ii][:, None] + grid * alt[ii][:, None]))
        cum = np.vstack([np.zeros(len(grid)), np.cumsum(err, 0)])
        sw = D.season[ii] * 100 + D.week[ii]
        ws = []
        for v in np.unique(sw):
            first = int(np.searchsorted(sw, v))
            a = float(grid[int(np.argmin(cum[first]))]) if first >= STACK_MIN else 0.0
            k = ii[sw == v]
            out[k] = (1 - a) * base[k] + a * alt[k]
            ws.append(a)
        path[pos] = {"mean_weight": round(float(np.mean(ws)), 3), "last_weight": ws[-1] if ws else None}
    return out, path


def stack3(lab, a1, a2):
    D, base = lab.D, lab.base
    out = base.copy()
    grid = [(i / 10, j / 10) for i in range(11) for j in range(11 - i)]
    path = {}
    for pos in MAIN:
        ii = np.where(D.graded & (D.pos == pos) & ~np.isnan(base) & ~np.isnan(a1) & ~np.isnan(a2) & np.isin(D.season, E.TARGETS))[0]
        ii = ii[np.lexsort((D.week[ii], D.season[ii]))]
        blend = np.column_stack([(1 - a - b) * base[ii] + a * a1[ii] + b * a2[ii] for a, b in grid])
        cum = np.vstack([np.zeros(len(grid)), np.cumsum(np.abs(D.actual[ii][:, None] - blend), 0)])
        sw = D.season[ii] * 100 + D.week[ii]
        ws = []
        for v in np.unique(sw):
            first = int(np.searchsorted(sw, v))
            g = int(np.argmin(cum[first])) if first >= STACK_MIN else 0
            out[ii[sw == v]] = blend[sw == v, g]
            ws.append(grid[g])
        path[pos] = {"mean_weights": [round(float(x), 3) for x in np.mean(ws, 0)], "last_weights": list(ws[-1])}
    return out, path


def teammate_corr(lab):
    """Correlation of the champion's misses between two players in the same team-game (2021-26, graded rows)."""
    D, base = lab.D, lab.base
    m = D.graded & np.isin(D.season, E.TARGETS) & ~np.isnan(base)
    g = defaultdict(list)
    for i in np.where(m)[0]:
        r = D.rows[i]
        g[(r["season"], r["week"], r["team"])].append((r["pos"], float(D.actual[i] - base[i])))
    sd = {p: float(np.std((D.actual - base)[m & (D.pos == p)])) for p in ALL}
    mu = {p: float(np.mean((D.actual - base)[m & (D.pos == p)])) for p in ALL}
    acc = defaultdict(list)
    for v in g.values():
        for a in range(len(v)):
            for b in range(a + 1, len(v)):
                k = "-".join(sorted((v[a][0], v[b][0])))
                acc[k].append((v[a][1] - mu[v[a][0]]) / sd[v[a][0]] * (v[b][1] - mu[v[b][0]]) / sd[v[b][0]])
    return {k: {"pairs": len(x), "corr": round(float(np.mean(x)), 3)} for k, x in sorted(acc.items()) if len(x) >= 300}


def diagnostics(lab, keys):
    D, base = lab.D, lab.base
    out = {}
    for pos in ALL:
        m = D.graded & np.isin(D.season, E.TARGETS) & (D.pos == pos) & ~np.isnan(base)
        res = D.actual[m] - base[m]
        d = {"n": int(m.sum()), "mae": round(float(np.abs(res).mean()), 3), "share_under": round(float((res < 0).mean()), 3),
             "mean_miss": round(float(res.mean()), 2), "skew": round(float(((res - res.mean()) ** 3).mean() / res.std() ** 3), 2),
             "p10_p90_of_miss": [round(float(x), 1) for x in np.quantile(res, (0.1, 0.9))],
             "share_zero_or_less": round(float((D.actual[m] <= 0).mean()), 3)}
        if pos in MAIN:   # Buhlmann: k = within-player-season variance / variance between true levels
            g = defaultdict(list)
            for i in np.where(D.trainable & (D.pos == pos) & np.isin(D.season, E.TARGETS))[0]:
                g[(keys[i], int(D.season[i]))].append(float(D.actual[i]))
            g = [np.array(v) for v in g.values() if len(v) >= 4]
            within = float(np.sum([((v - v.mean()) ** 2).sum() for v in g]) / np.sum([len(v) - 1 for v in g]))
            means = np.array([v.mean() for v in g])
            between = float(means.var() - within * np.mean([1 / len(v) for v in g]))
            d["buhlmann"] = {"player_seasons": len(g), "within_var": round(within, 1), "between_var": round(between, 1),
                             "k_games": round(within / between, 2) if between > 0 else None, "own_model_SHRINK_K": OM.SHRINK_K}
            r = defaultdict(list)
            for i in np.where(m)[0]:
                r[(keys[i], int(D.season[i]))].append(float(D.actual[i] - base[i]))
            r = [np.array(v) for v in r.values() if len(v) >= 4]
            w2 = float(np.sum([((v - v.mean()) ** 2).sum() for v in r]) / np.sum([len(v) - 1 for v in r]))
            b2 = float(np.array([v.mean() for v in r]).var() - w2 * np.mean([1 / len(v) for v in r]))
            d["residual_player_effect"] = {"within_var": round(w2, 1), "between_var": round(b2, 2),
                                           "sd_points": round(max(b2, 0) ** 0.5, 2),
                                           "k_games": round(w2 / b2, 1) if b2 > 0 else None}
        out[pos] = d
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", default=None)
    a = ap.parse_args()
    want = lambda k: not a.only or k in a.only  # noqa: E731
    t0 = time.time()
    lab = Lab()
    D, base = lab.D, lab.base
    keys = player_keys(lab)
    res = json.loads(OUT.read_text()) if OUT.exists() else {}
    preds = dict(np.load(PRED)) if PRED.exists() else {}
    res["protocol"] = ("rows of the last full check (rebuilt from raw data); rolling origin 2021-26, each week from fits on "
                       "earlier weeks only; identical graded rows; paired SEs clustered by team-game; seasons pooled with "
                       "equal weights; + = the variant beats the champion (own_model.FEATURES, median shift as live)")
    res.setdefault("variants", {})

    def keep(name, pred, positions, extra=None):
        preds[name] = pred
        sc = lab.score(pred, positions)
        res["variants"][name] = {"positions": sc, **(extra or {})}
        log(line(name, sc), f"({time.time() - t0:.0f}s)")
        OUT.write_text(json.dumps(E._clean(res), indent=1, default=str))
        np.savez_compressed(PRED, **preds)

    if want("control"):
        tab = E.by_pos_season(D, base, base.copy(), positions=ALL)
        again = E.walk(D, lab.cols, lambda p: OM.FEATURES[p])
        rep = lab.full(lab.walk(core_ridge, ALL), ALL)
        diff = np.abs(np.nan_to_num(rep) - np.nan_to_num(base))
        res["control"] = {
            "zero": all(not (tab[p]["pooled"].get("gain") or 0) and not (tab[p]["pooled"].get("z") or 0) for p in ALL + ("ALL",)),
            "second_walk_identical": bool(np.array_equal(np.nan_to_num(again, nan=-9e9), np.nan_to_num(base, nan=-9e9))),
            "ridge_replica_max_abs_diff": float(diff.max()),
            "ridge_replica_nan_match": bool(np.array_equal(np.isnan(lab.walk(core_ridge, ("K",))[D.pos == "K"]),
                                                            np.isnan(base[D.pos == "K"]))),
            "champion_mae": {p: tab[p]["pooled"]["mae_a"] for p in ALL}, "rows": {p: tab[p]["pooled"]["n"] for p in ALL},
            "calib_mode": OM.CALIB_MODE, "fields_version": OM.FIELDS_VERSION}
        log("control:", json.dumps(res["control"]))
        keep("ridge_replica", rep, ALL)
    if want("diag"):
        res["diagnostics"] = diagnostics(lab, keys)
        log(json.dumps(res["diagnostics"]))
    if want("lad"):
        keep("lad", lab.full(lab.walk(core_lad, ALL, calib=False), ALL), ALL)
        keep("lad_cal", lab.full(lab.walk(core_lad, ALL), ALL), ALL)
        keep("lad_5it", lab.full(lab.walk(core_lad5, ALL, calib=False), ALL), ALL)
    if want("hurdle"):
        keep("hurdle", lab.full(lab.walk(core_hurdle, SKILL), SKILL), SKILL)
    if want("corr"):
        res["teammate_corr"] = teammate_corr(lab)
        t = time.time()
        m = OM.fit(lab.rows, "WR", P.CURRENT)
        res["stdlib_fit_seconds_WR"] = round(time.time() - t, 1)
        log(json.dumps(res["teammate_corr"]), "stdlib WR fit s:", res["stdlib_fit_seconds_WR"], len(m.get("names", [])))
    if want("tweedie"):
        keep("tweedie15", lab.full(lab.walk(core_tweedie(1.5), MAIN), MAIN), MAIN)
        keep("poisson", lab.full(lab.walk(core_tweedie(1.0), MAIN), MAIN), MAIN)
    if want("gam"):
        keep("gam", lab.full(lab.walk(core_gam, MAIN), MAIN), MAIN, {"inputs": GAM_INPUTS})
    if want("two_part"):
        cover = load_parts(lab, keys)
        keep("two_part", lab.full(lab.walk(core_two_part, SKILL), SKILL), SKILL, {"stat_line_coverage": round(cover, 3)})
        keep("two_part_in", lab.full(lab.walk(core_two_part_in, SKILL), SKILL), SKILL)
    if want("eb"):
        for k in EB_K:
            keep(f"eb{int(k)}", eb(lab, keys, k), MAIN)
    if want("gbm"):
        pred, top = gbm(lab)
        keep("gbm", pred, MAIN, {"settings": GBM, "most_used_splits": top})
    if want("stack"):
        alts = [n for n in ("lad_cal", "tweedie15", "gam", "two_part_in", "gbm") if n in preds]
        for n in alts:
            pred, path = stack(lab, preds[n])
            keep(f"stack_{n}", pred, MAIN, {"weights": path})
        if "lad_cal" in preds and "gbm" in preds:
            pred, path = stack3(lab, preds["lad_cal"], preds["gbm"])
            keep("stack_lad_gbm", pred, MAIN, {"weights": path})
        if alts:
            keep("avg_all", np.mean([base] + [preds[n] for n in alts], 0), MAIN, {"members": ["champion"] + alts})
    log(f"wrote {OUT} ({time.time() - t0:.0f}s)")


if __name__ == "__main__":
    main()
