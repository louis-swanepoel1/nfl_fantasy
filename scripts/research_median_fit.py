"""Full check of the direct median fit (offline; numpy). Writes reports/research_median_fit.json
(the report is reports/research_median_fit.md).

    python scripts/research_median_fit.py [--reuse] [--only walk matrix down factors time]

Named before any run (3 Dec 2026; the probe was reports/research_model_structure.md, variant `lad`):
  lad          THE variant, one per position (TE, RB, WR; QB, K, DEF reported once for completeness).
               The number shown = a least-absolute-deviation fit on the champion's inputs with the
               champion's ridge structure (standardised inputs, intercept unpenalised), by iteratively
               reweighted least squares: working weight a = w / max(|miss|, EPS), EPS 0.25 points,
               ITERS 30 passes from the ridge solution. No median shift on top.
               PENALTY RULE (stated before running, not tuned): the ratio of the penalty to the total
               working weight equals the champion's at every pass: lam x sum(a) / sum(w), with
               lam = own_model.RIDGE[pos] x sum(w) / n exactly as own_model.fit.
  lad_interp   diagnostic: lad + the champion's interp median shift on top.
  lad_warm3    diagnostic, the iteration count a build would ship: each week's fit starts from the
               previous week's coefficients (standardised scale) and runs WARM 3 passes; the first
               fit of the walk is the converged one.
Rows are rebuilt from raw data, rolling origin 2021-26, identical graded rows, paired SEs clustered by
team-game, seasons pooled equally. The no-change control must be 0, a second champion walk identical,
and this script's walker with the ridge core must reproduce the champion. Judged by protocol.verdict
with no sound-path reason. The mean (mean_pts) stays today's ridge fit throughout.

After this check TE was wired (own_model.FIT_MODE["TE"] = "median"), so the champion walk now IS the median
fit at TE: a re-run shows TE `lad` at 0 and the ridge replica differing at TE. The numbers in the report
are from the commit before the wiring.
"""
from __future__ import annotations

import argparse
import gzip
import json
import shutil
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import calibrate as C  # noqa: E402
import own_model as OM  # noqa: E402
import own_model_eval as E  # noqa: E402
import protocol as P  # noqa: E402
import research_full_checks as FC  # noqa: E402
from sources import CACHE, ROOT  # noqa: E402

OUT = ROOT / "reports" / "research_median_fit.json"
PRED = CACHE / "research_median_preds.npz"
ALL = OM.POSITIONS
CAND = ("TE", "RB", "WR")
EPS, ITERS, WARM = 0.25, 30, 3
VARIANTS = ("mean", "ridge", "lad", "lad_interp", "lad_warm3")


def log(*a):
    print(*a, flush=True)


def _std(X, w):
    tw = w.sum()
    mu = (w[:, None] * X).sum(0) / tw
    sd = np.sqrt((w[:, None] * (X - mu) ** 2).sum(0) / tw)
    sd[sd == 0] = 1.0
    return mu, sd


def _solve(Z, y, w, lam):
    Pm = np.eye(Z.shape[1]) * lam
    Pm[0, 0] = 0.0
    return np.linalg.solve(Z.T @ (w[:, None] * Z) + Pm, Z.T @ (w * y))


def lad_passes(Z, y, w, lam, beta, iters):
    """IRLS passes of the penalised median fit from beta. Returns (beta, largest coefficient move of
    the last pass)."""
    step = 0.0
    for _ in range(iters):
        a = w / np.maximum(np.abs(y - Z @ beta), EPS)
        new = _solve(Z, y, a, lam * a.sum() / w.sum())
        step = float(np.max(np.abs(new - beta)))
        beta = new
    return beta, step


class Walker:
    def __init__(self, lab):
        self.lab, self.D, self.cols = lab, lab.D, lab.cols
        self.warm = {}
        self.conv = {}

    def _tail(self, v, cal, idx, pos):
        D = self.D
        v = v.copy()
        if cal:
            off = np.array([OM.calib_value(cal, float(x)) for x in v]) - v
            v = np.where(off != 0, np.maximum(v + off, 0.0), v)
        if E.LAYER and pos in OM.QB_LAYER_POS:
            import qb_quality as Q
            prm = OM.layer_params()
            for j, i in enumerate(np.where(idx)[0]):
                v[j] *= Q.qb_upgrade_adj(pos, float(v[j]), D.rows[i], prm)[0]
        if pos == "QB":
            v = np.where(D.qb_backup[idx], D.qb_own_raw[idx], v)
        return v

    def _one(self, train, test, pos, s, names, kind):
        D, cols = self.D, self.cols
        idx = train & D.trainable & (D.pos == pos)
        n = int(idx.sum())
        if n < 30:
            return None
        X, y, w = cols.X(names, idx), D.actual[idx], E.ramp_weights(D, idx, s)
        mu, sd = _std(X, w)
        Z = np.hstack([np.ones((n, 1)), (X - mu) / sd])
        lam = OM.RIDGE.get(pos, 1.0) * w.sum() / n
        b_r = _solve(Z, y, w, lam)
        b_l, step = lad_passes(Z, y, w, lam, b_r, ITERS)
        b0 = self.warm.get((pos, kind))
        b_w = b_l if b0 is None or len(b0) != len(b_l) else lad_passes(Z, y, w, lam, b0, WARM)[0]
        self.warm[(pos, kind)] = b_w
        c = self.conv.setdefault(pos, {"fits": 0, "last_step_max": 0.0, "obj_lad": 0.0, "obj_warm": 0.0, "obj_ridge": 0.0,
                                       "warm_gap_max": 0.0})
        o = lambda b: float((w * np.abs(y - Z @ b)).sum() / w.sum())  # noqa: E731
        c["fits"] += 1
        c["last_step_max"] = max(c["last_step_max"], step)
        c["obj_lad"] += o(b_l); c["obj_warm"] += o(b_w); c["obj_ridge"] += o(b_r)
        c["warm_gap_max"] = max(c["warm_gap_max"], float(np.max(np.abs(b_w - b_l))))
        Zt = np.hstack([np.ones((int(test.sum()), 1)), (cols.X(names, test) - mu) / sd])
        k = idx & (D.season >= s - 1)
        Zk = np.hstack([np.ones((int(k.sum()), 1)), (cols.X(names, k) - mu) / sd])
        f = lambda b, A: np.maximum(A @ b, 0.0)  # noqa: E731
        cal_r = cal_l = None
        if pos in OM.CALIB_POS and k.any():
            cal_r = OM.calib_fit(f(b_r, Zk).tolist(), D.actual[k].tolist(), OM.CALIB_MODE)
            cal_l = OM.calib_fit(f(b_l, Zk).tolist(), D.actual[k].tolist(), OM.CALIB_MODE)
        return {"mean": self._tail(f(b_r, Zt), None, test, pos), "ridge": self._tail(f(b_r, Zt), cal_r, test, pos),
                "lad": self._tail(f(b_l, Zt), None, test, pos), "lad_interp": self._tail(f(b_l, Zt), cal_l, test, pos),
                "lad_warm3": self._tail(f(b_w, Zt), None, test, pos)}

    def walk(self, positions):
        D, cols = self.D, self.cols
        out = {v: np.full(D.n, np.nan) for v in VARIANTS}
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
                        r = self._one(train if have is None else train & have, t_in, pos, s, names, "in")
                        if r is not None:
                            for v in VARIANTS:
                                out[v][t_in] = r[v]
                    rest = test & np.isnan(out["ridge"])
                    if need and rest.any():
                        r = self._one(train, rest, pos, s, [n for n in names if n not in OM.NEEDS], "rest")
                        if r is not None:
                            for v in VARIANTS:
                                out[v][rest] = r[v]
        return out


def bands(D, pred, pos, seasons=None):
    """Share of results under our number, by projection band (the number's own bands)."""
    m = D.graded & np.isin(D.season, seasons or E.TARGETS) & (D.pos == pos) & ~np.isnan(pred)
    edges = np.array(OM.CALIB_EDGES, float)
    b = np.searchsorted(edges, pred, side="right")
    lab = ["<3", "3-5", "5-7", "7-9", "9-12", "12-15", "15-20", "20+"]
    out = {}
    for i, name in enumerate(lab):
        k = m & (b == i)
        if k.sum() >= 50:
            out[name] = {"n": int(k.sum()), "under": round(float((D.actual[k] < pred[k]).mean()), 3),
                         "bias": round(float((D.actual[k] - pred[k]).mean()), 2)}
    out["all"] = {"n": int(m.sum()), "under": round(float((D.actual[m] < pred[m]).mean()), 3),
                  "bias": round(float((D.actual[m] - pred[m]).mean()), 2)}
    return out


def range_check(D, mean, preds, pos):
    """The published range is drawn around the mean (sim.published_range's proj) and its p50 is the
    shown number clipped into [p25, p75]. How often each shown number is clipped, and the range's
    coverage of results (which a new shown number cannot change)."""
    import sim as S
    params, rp = S._params(None), S.load_range_params()
    m = np.where(D.graded & np.isin(D.season, E.TARGETS) & (D.pos == pos) & ~np.isnan(mean))[0]
    q = np.array([S._five(pos, float(mean[i]), 1.0, params, rp) or [np.nan] * 5 for i in m])
    ok = ~np.isnan(q[:, 0])
    a = D.actual[m]
    out = {"n": int(ok.sum()), "inside_p25_p75": round(float(((a >= q[:, 1]) & (a <= q[:, 3]))[ok].mean()), 3),
           "inside_p10_p90": round(float(((a >= q[:, 0]) & (a <= q[:, 4]))[ok].mean()), 3),
           "under_p25": round(float((a < q[:, 1])[ok].mean()), 3), "over_p75": round(float((a > q[:, 3])[ok].mean()), 3)}
    for name, p in preds.items():
        v = p[m]
        out[name] = {"clipped": round(float(((v < q[:, 1]) | (v > q[:, 3]))[ok].mean()), 4),
                     "mean_gap_to_sim_p50": round(float(np.nanmean((v - q[:, 2])[ok])), 3),
                     "under_shown": round(float((a < v)[ok].mean()), 3)}
    return out


def factor_table(lab, pos):
    """Today's fit (every trainable row with the NEEDS inputs, the 2026 ramp): the ridge and the median
    fit's points per standard deviation of each input."""
    D, cols = lab.D, lab.cols
    names = OM.FEATURES[pos]
    need = [n for n in names if n in OM.NEEDS]
    idx = D.trainable & (D.pos == pos)
    if need:
        idx &= cols.present(need)
    X, y, w = cols.X(names, idx), D.actual[idx], E.ramp_weights(D, idx, P.CURRENT)
    mu, sd = _std(X, w)
    Z = np.hstack([np.ones((len(y), 1)), (X - mu) / sd])
    lam = OM.RIDGE.get(pos, 1.0) * w.sum() / len(y)
    b_r = _solve(Z, y, w, lam)
    b_l, step = lad_passes(Z, y, w, lam, b_r, ITERS)
    b_60, _ = lad_passes(Z, y, w, lam, b_l, 30)
    rows = [{"input": n, "label": OM.LABELS.get(n, n), "ridge": round(float(b_r[i + 1]), 3), "lad": round(float(b_l[i + 1]), 3),
             "move": round(float(b_l[i + 1] - b_r[i + 1]), 3)} for i, n in enumerate(names)]
    flips = [r for r in rows if r["ridge"] * r["lad"] < 0 and min(abs(r["ridge"]), abs(r["lad"])) >= 0.05]
    corr = float(np.corrcoef(b_r[1:], b_l[1:])[0, 1]) if len(names) > 2 else None
    fr, fl = np.maximum(Z @ b_r, 0), np.maximum(Z @ b_l, 0)
    return {"n": int(len(y)), "inputs": len(names), "intercept": {"ridge": round(float(b_r[0]), 3), "lad": round(float(b_l[0]), 3)},
            "corr_of_coefficients": None if corr is None else round(corr, 3),
            "sum_abs": {"ridge": round(float(np.abs(b_r[1:]).sum()), 2), "lad": round(float(np.abs(b_l[1:]).sum()), 2)},
            "sign_flips": flips, "biggest_moves": sorted(rows, key=lambda r: -abs(r["move"]))[:5],
            "last_pass_step": round(step, 5), "coef_move_30_to_60_passes": round(float(np.max(np.abs(b_60 - b_l))), 5),
            "fitted_gap": {"mean_lad_minus_ridge": round(float(np.average(fl - fr, weights=w)), 3),
                           "p95_abs": round(float(np.quantile(np.abs(fl - fr), 0.95)), 3)},
            "all": rows}


def stdlib_time(rows, positions):
    """One stdlib pass of the weighted ridge solve per position (own_model.fit is one pass + the shift),
    and the same normal equations accumulated over the upper triangle only."""
    import math
    out = {}
    clean = [OM.clean_row(r) for r in rows]
    for pos in positions:
        t = time.time()
        m = OM.fit(clean, pos, P.CURRENT)
        t_fit = time.time() - t
        names = m["names"]
        data = [r for r in clean if r.get("pos") == pos and r.get("played") and r.get("actual") is not None
                and all(r.get(n) is not None for n in names if n in OM.NEEDS)]
        X = [[1.0] + [(x - a) / b for x, a, b in zip(OM.vector(r, names), m["mu"], m["sd"])] for r in data]
        y = [float(r["actual"]) for r in data]
        w = OM._shares(data, P.CURRENT)
        t = time.time()
        n = len(X[0])
        A = [[0.0] * n for _ in range(n)]
        b = [0.0] * n
        for r, yy, ww in zip(X, y, w):
            for i in range(n):
                wi = ww * r[i]
                if wi:
                    Ai = A[i]
                    b[i] += wi * yy
                    for j in range(i, n):
                        Ai[j] += wi * r[j]
        t_tri = time.time() - t
        out[pos] = {"rows": len(data), "inputs": len(names), "own_model_fit_s": round(t_fit, 1),
                    "one_pass_upper_triangle_s": round(t_tri, 1)}
        log("time", pos, out[pos])
        _ = math
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reuse", action="store_true")
    ap.add_argument("--only", nargs="*", default=None)
    a = ap.parse_args()
    want = lambda k: not a.only or k in a.only  # noqa: E731
    t0 = time.time()
    res = json.loads(OUT.read_text()) if OUT.exists() else {}
    if not a.reuse and FC.ROWS.exists():
        shutil.copy(FC.ROWS, CACHE / "full_checks_rows_prev.json.gz")
    rows = FC.rebuilt_rows(a.reuse)
    if not a.reuse and (CACHE / "full_checks_rows_prev.json.gz").exists():
        old = json.loads(gzip.decompress((CACHE / "full_checks_rows_prev.json.gz").read_bytes()))["rows"]
        diff = 0
        if len(old) == len(rows):
            for x, y in zip(old, rows):
                diff += any(x.get(k) != y.get(k) for k in OM.NEW_FIELDS)
        res["rows"] = {"rebuilt": len(rows), "previous_full_check": len(old), "rows_differing_from_previous": diff}
        log("rows:", res["rows"])
        del old
    if a.only == ["time"]:
        res["stdlib_time"] = stdlib_time(rows, CAND)
        OUT.write_text(json.dumps(E._clean(res), indent=1, default=str))
        return
    E.augmented_rows = lambda log=print: rows
    import own_model_exp2 as X2
    lab = X2.Lab(lambda *x: None)
    D, base = lab.D, lab.R.base
    log(f"champion walked ({time.time() - t0:.0f}s), {D.n} rows; CALIB_MODE {OM.CALIB_MODE}; FIELDS_VERSION {OM.FIELDS_VERSION}")
    res["protocol"] = __doc__
    if want("walk"):
        tab = E.by_pos_season(D, base, base.copy(), positions=ALL)
        again = E.walk(D, lab.cols, lambda p: OM.FEATURES[p])
        W = Walker(lab)
        pr = W.walk(ALL)
        np.savez_compressed(PRED, base=base, **pr)
        same = lambda x, y: bool(np.array_equal(np.nan_to_num(x, nan=-9e9), np.nan_to_num(y, nan=-9e9)))  # noqa: E731
        res["control"] = {
            "zero": all(not (tab[p]["pooled"].get("gain") or 0) and not (tab[p]["pooled"].get("z") or 0) for p in ALL + ("ALL",)),
            "second_walk_identical": same(again, base),
            "ridge_replica_max_abs_diff": float(np.nanmax(np.abs(pr["ridge"] - base))),
            "replica_same_rows": bool(np.array_equal(np.isnan(pr["ridge"]), np.isnan(base))),
            "champion_mae": {p: tab[p]["pooled"]["mae_a"] for p in ALL}, "rows": {p: tab[p]["pooled"]["n"] for p in ALL},
            "calib_mode": OM.CALIB_MODE, "eps": EPS, "iters": ITERS, "warm_passes": WARM}
        log("control:", json.dumps(res["control"]))
        res["convergence"] = {p: {"fits": c["fits"], "largest_last_pass_coefficient_move": round(c["last_step_max"], 5),
                                  "train_abs_error": {k: round(c["obj_" + k] / c["fits"], 4) for k in ("ridge", "lad", "warm")},
                                  "largest_warm3_coefficient_gap": round(c["warm_gap_max"], 4)} for p, c in W.conv.items()}
        out = {}
        for v in ("lad", "lad_interp", "lad_warm3"):
            out[v] = {}
            for pos in ALL:
                out[v][pos] = FC.score(lab, base, pr[v], pos)
                log(FC.line(v, out[v][pos]))
        res["variants"] = out
        res["calibration"] = {pos: {"champion": bands(D, base, pos), "lad": bands(D, pr["lad"], pos),
                                    "champion_2026": bands(D, base, pos, [P.CURRENT]), "lad_2026": bands(D, pr["lad"], pos, [P.CURRENT])}
                              for pos in ALL}
        res["under_share"] = {"champion": E.under_share(D, base), "lad": E.under_share(D, pr["lad"])}
        OUT.write_text(json.dumps(E._clean(res), indent=1, default=str))
    else:
        z = np.load(PRED)
        pr = {k: z[k] for k in VARIANTS}
    if want("factors"):
        res["factors"] = {pos: factor_table(lab, pos) for pos in ALL}
        OUT.write_text(json.dumps(E._clean(res), indent=1, default=str))
    if want("down"):
        res["ranges"] = {}
        for pos in CAND:
            try:
                res["ranges"][pos] = range_check(D, pr["mean"], {"champion": base, "lad": pr["lad"]}, pos)
            except Exception as e:  # noqa: BLE001
                res["ranges"][pos] = {"error": repr(e)}
            log("ranges", pos, json.dumps(res["ranges"][pos]))
        OUT.write_text(json.dumps(E._clean(res), indent=1, default=str))
    if want("matrix"):
        bl = E.baselines(D, log)
        live = bl["preds"]["live"]
        out = {}
        for name, p in (("champion", base), ("lad", pr["lad"])):
            tab = E.by_pos_season(D, live, p, positions=ALL)
            out[name] = {}
            for pos in ALL:
                v = OM.switch_verdict(tab[pos]["seasons"])
                out[name][pos] = {"pct": tab[pos]["pooled"]["pct"], "z": tab[pos]["pooled"]["z"], "switch": v["switch"],
                                  "reasons": v["reasons"], "wins_or_ties": v["wins_or_ties"],
                                  "seasons": {int(Y): d.get("pct") for Y, d in tab[pos]["seasons"].items()}}
                log("vs matrix", name, pos, out[name][pos]["pct"], out[name][pos]["z"], v["switch"], v["reasons"])
        res["vs_matrix"] = out
        OUT.write_text(json.dumps(E._clean(res), indent=1, default=str))
    if want("time"):
        res["stdlib_time"] = stdlib_time(rows, CAND)
        OUT.write_text(json.dumps(E._clean(res), indent=1, default=str))
    log(f"wrote {OUT} ({time.time() - t0:.0f}s)")


if __name__ == "__main__":
    main()
