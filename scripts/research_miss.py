"""Retired 5 Dec 2026: expert ranks removed (owner; reports/remove_expert_ranks.md). The rank inputs this script
measured are no longer in own_model or keepers; kept as the record, it may measure nothing now.

Research 3 Dec 2026: does a player's running miss carry information about his next game?
(owner's Chase Brown report, 2 Dec 2026). Offline; numpy. Writes reports/research_running_miss.json.

    python scripts/research_miss.py [--save DIR] [--example NAME ...]

"Miss" here is actual minus our walk-forward median on a week he played (+ = he beat us). The running
miss at week W is the mean of his last N misses this season from weeks before W, each from the
rolling-origin projection of that earlier week (never an in-sample fit).

PRIMARY (named before any run): a post-fit offset on the median,
    offset = b x n/(n+c) x mean of his last 6 misses this season (n = misses behind the mean),
(b, c) per position, fitted by MAE on earlier seasons' walk-forward rows only (2021: no earlier rows,
offset 0). Secondary variants (each named before running):
    S1 input      the shrunk running miss (n/(n+2) x last-6 mean) as an input inside the fit
    S2 season     the primary on the season-to-date mean instead of the last 6
    S3 asym       the primary with its own (b, c) for over- and under-performers
    S4 gated      the primary only at positions whose slope is over 2 SE on earlier seasons
Leakage checks: L1 the primary without misses from weeks he was Questionable/Doubtful or that came
before an absence or an Out listing; the slope on residuals of the model without expert ranks and
without the median offsets (double counting).

Common harness: own_model walked rolling origin 2021-26, identical graded rows, paired SEs clustered
by team-game, seasons pooled with equal weights; the no-change control must score exactly 0.
"""
from __future__ import annotations

import argparse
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
import own_views as V  # noqa: E402
import protocol as P  # noqa: E402
from sources import ROOT  # noqa: E402

OUT = ROOT / "reports" / "research_running_miss.json"
POS = OM.POSITIONS
WINDOWS = (3, 4, 6, 8, 99)          # 99: season to date
PRIMARY_N = 6
B_GRID = [round(0.05 * i, 2) for i in range(0, 17)]   # 0 .. 0.8
C_GRID = (0.0, 1.0, 2.0, 4.0, 8.0)
INPUT_C = 2.0
# recent-points ("form") inputs already in own_model: what a running miss could duplicate
FORM = ("recent", "om_ppg", "om_shr", "om_l2", "om_b_kal", "om_b_eff", "om_t_form_hot", "om_t_form_hot_x")
SOUND = ("a model that keeps missing one player the same way within a season is missing something about him "
         "(a role, a scheme, a decline) that his own results reveal before the inputs do")
DOUBT = ("Questionable", "Doubtful")
GONE = ("Out", "Doubtful")


def log(*a):
    print(*a, flush=True)


# ---------------------------------------------------------------------------
# The running miss, point-in-time
# ---------------------------------------------------------------------------
def flags(D, key) -> np.ndarray:
    """A played row is flagged when the model had him Questionable/Doubtful that week, or his next
    row (the next week we have for him) is a game missed or an Out/Doubtful/reserve listing: a
    stand-in for "left the game hurt" (rows carry no in-game snaps)."""
    by = defaultdict(list)
    for i, r in enumerate(D.rows):
        by[(key[i], r["pos"], r["season"])].append(i)
    out = np.zeros(D.n, bool)
    for ix in by.values():
        ix.sort(key=lambda i: D.rows[i]["week"])
        for j, i in enumerate(ix):
            r = D.rows[i]
            if not r.get("played"):
                continue
            st = r.get("status") or ""
            bad = st in DOUBT
            if j + 1 < len(ix):
                nx = D.rows[ix[j + 1]]
                ns = nx.get("status") or ""
                bad = bad or (not nx.get("played")) or ns in GONE or ns.startswith("IR")
            out[i] = bad
    return out


def running(D, key, pred, skip: np.ndarray | None = None) -> dict:
    """{N: mean of his last N misses from earlier weeks this season (nan: none), "n{N}": how many
    are behind it}. A miss exists for a played row with a walk-forward projection. `skip`: rows whose
    miss is left out of the running mean (they still get one of their own)."""
    by = defaultdict(list)
    ok = D.trainable & ~np.isnan(pred)
    for i in np.where(ok)[0]:
        by[(key[i], D.pos[i], int(D.season[i]))].append(i)
    out = {N: np.full(D.n, np.nan) for N in WINDOWS}
    cnt = {N: np.zeros(D.n) for N in WINDOWS}
    for ix in by.values():
        ix.sort(key=lambda i: D.week[i])
        past: list[float] = []
        pw = -1
        for i in ix:
            assert D.week[i] > pw, "two rows in one week"       # strictly earlier weeks only
            for N in WINDOWS:
                h = past[-N:]
                if h:
                    out[N][i] = sum(h) / len(h)
                    cnt[N][i] = len(h)
            pw = D.week[i]
            if skip is None or not skip[i]:
                past.append(float(D.actual[i] - pred[i]))
    return {**out, **{f"n{N}": cnt[N] for N in WINDOWS}}


# ---------------------------------------------------------------------------
# 1. Measurement
# ---------------------------------------------------------------------------
def slope(x, y, cl, origin=False) -> dict:
    """OLS slope of y on x (with an intercept unless `origin`), SE clustered by team-game."""
    n = len(x)
    if n < 30:
        return {"n": int(n)}
    xc, yc = (x, y) if origin else (x - x.mean(), y - y.mean())
    sxx = float((xc * xc).sum())
    if sxx <= 0:
        return {"n": int(n)}
    b = float((xc * yc).sum() / sxx)
    u = xc * (yc - b * xc)
    _, inv = np.unique(cl, return_inverse=True)
    s = np.bincount(inv, weights=u)
    se = float(np.sqrt((s * s).sum()) / sxx)
    r = float(np.corrcoef(x, y)[0, 1]) if x.std() > 0 and y.std() > 0 else 0.0
    return {"n": int(n), "slope": round(b, 4), "se": round(se, 4), "z": round(b / se, 2) if se else None,
            "corr": round(r, 4)}


def measure(D, pred, run, base_mask=None) -> dict:
    """Per position: this week's miss on the running miss, for every window; and for the primary
    window by sign, size, projection tercile and games behind it. Each cell has its own intercept
    (points are right-skewed, so the mean miss against a median is positive everywhere and a slope
    through the origin would read that as persistence), plus the two numbers a median is graded
    on: the share who score under our number and the median miss."""
    res = D.actual - pred
    sc = D.graded & np.isin(D.season, E.TARGETS) & ~np.isnan(pred)
    if base_mask is not None:
        sc &= base_mask
    out = {}
    for p in POS:
        o = {}
        for N in WINDOWS:
            m = sc & (D.pos == p) & ~np.isnan(run[N])
            o[f"last{N}" if N < 99 else "season"] = slope(run[N][m], res[m], D.cluster[m])
            mm = m & (run[f"n{N}"] >= min(N, 3))
            o[(f"last{N}" if N < 99 else "season") + "_n3"] = slope(run[N][mm], res[mm], D.cluster[mm])
        x, n = run[PRIMARY_N], run[f"n{PRIMARY_N}"]
        m = sc & (D.pos == p) & ~np.isnan(x)
        cells = {"beat us (running miss > 0)": x > 0, "under us (running miss < 0)": x < 0,
                 "n 1-2": n <= 2, "n 3-5": (n >= 3) & (n <= 5), "n 6": n >= 6}
        if m.sum() >= 90:
            q1, q2 = np.quantile(pred[m], [1 / 3, 2 / 3])
            sd = float(np.std(x[m & (n >= 3)]))
            cells.update({f"3+ games, running miss under -{sd:.1f} (1 SD)": (n >= 3) & (x <= -sd),
                          f"3+ games, running miss over +{sd:.1f} (1 SD)": (n >= 3) & (x >= sd),
                          "5+ games, 1 SD under, top third of projections": (n >= 5) & (x <= -sd) & (pred >= q2),
                          "5+ games, 1 SD over, top third of projections": (n >= 5) & (x >= sd) & (pred >= q2)})
            cells.update({f"projection under {q1:.1f}": pred < q1, f"projection {q1:.1f}-{q2:.1f}": (pred >= q1) & (pred < q2),
                          f"projection {q2:.1f}+": pred >= q2})
        o["cells"] = {}
        for k, cm in cells.items():
            mm = m & cm
            d = slope(x[mm], res[mm], D.cluster[mm])
            if mm.sum() >= 30:
                d["under_share"] = round(float((res[mm] < 0).mean()), 3)
                d["median_miss"] = round(float(np.median(res[mm])), 2)
                d["mean_x"] = round(float(x[mm].mean()), 2)
                d["mean_miss"] = round(float(res[mm].mean()), 2)
            o["cells"][k] = d
        out[p] = o
    return out


# ---------------------------------------------------------------------------
# 2. The offset
# ---------------------------------------------------------------------------
def shrunk(x, n, c):
    return np.where(np.isnan(x), 0.0, np.nan_to_num(x) * n / np.maximum(n + c, 1e-9))


def fit_bc(res, x, n) -> tuple[float, float]:
    """(b, c) minimising the absolute error of res - b x n/(n+c) x x; ties go to the smaller b."""
    best = (float(np.abs(res).sum()), 0.0, 0.0)
    for c in C_GRID:
        z = x * n / (n + c) if c else x
        for b in B_GRID[1:]:
            v = float(np.abs(res - b * z).sum())
            if v < best[0] - 1e-9:
                best = (v, b, c)
    return best[1], best[2]


def offset_pred(D, pred, x, n, asym=False, gate=None, positions=POS):
    """The post-fit offset walked by season: season s uses (b, c) fitted on the scored rows of
    2021..s-1 only. Returns (prediction, {pos: {season: params}})."""
    res = D.actual - pred
    sc = D.graded & np.isin(D.season, E.TARGETS) & ~np.isnan(pred) & ~np.isnan(x)
    out = pred.copy()
    params = {p: {} for p in positions}
    for p in positions:
        for s in E.TARGETS:
            tr = sc & (D.pos == p) & (D.season < s)
            te = (D.pos == p) & (D.season == s) & ~np.isnan(pred) & ~np.isnan(x)
            if tr.sum() < 200 or not te.any():
                params[p][s] = None
                continue
            if gate is not None:
                g = slope(x[tr], res[tr], D.cluster[tr])
                if (g.get("z") or 0) <= gate:
                    params[p][s] = {"gated": g.get("z")}
                    continue
            if asym:
                off = np.zeros(D.n)
                par = {}
                for nm, sg in (("beat", x > 0), ("under", x < 0)):
                    b, c = fit_bc(res[tr & sg], x[tr & sg], n[tr & sg])
                    par[nm] = (b, c)
                    k = te & sg
                    off[k] = b * shrunk(x[k], n[k], c)
                params[p][s] = par
            else:
                b, c = fit_bc(res[tr], x[tr], n[tr])
                params[p][s] = (b, c)
                off = np.zeros(D.n)
                off[te] = b * shrunk(x[te], n[te], c)
            out[te] = np.maximum(pred[te] + off[te], 0.0)
    return out, params


# ---------------------------------------------------------------------------
# 3. Scoring
# ---------------------------------------------------------------------------
def judge(lab, name, pred, target, results, a=None):
    D = lab.D
    a = lab.R.base if a is None else a
    tab = E.by_pos_season(D, a, pred, positions=POS)
    out = {}
    cells = []
    for p in POS + ("ALL",):
        m = D.graded & np.isin(D.season, E.TARGETS) & target & ((D.pos == p) if p != "ALL" else np.isin(D.pos, POS))
        sub = C.compare(D, a, pred, m)
        v = OM.adopt_verdict(tab[p]["seasons"], sub, SOUND)
        pl = tab[p]["pooled"]
        cur = tab[p]["seasons"].get(P.CURRENT) or {}
        out[p] = {"pooled_pct": pl.get("pct"), "z": pl.get("z"), "gain": pl.get("gain"),
                  "seasons": {int(Y): d.get("pct") for Y, d in tab[p]["seasons"].items()},
                  "wins_or_ties": v["wins_or_ties"], "cur_pct": cur.get("pct"), "cur_z": P._z(cur),
                  "target": {k: sub.get(k) for k in ("n", "pct", "z")},
                  "two_se_fails": v["two_se"], "path": v["path"] if p != "ALL" else None,
                  "adopt": bool(v["adopt"]) and p != "ALL", "reasons": v["reasons"]}
        ss = " ".join(f"{100 * (x or 0):+.2f}" for x in out[p]["seasons"].values())
        cells.append(f"  {p:3s} {100 * (pl.get('pct') or 0):+.2f}% z {pl.get('z')} [{ss}] w/t {v['wins_or_ties']} | "
                     f"2026 z {out[p]['cur_z']} | target n {sub.get('n')} {100 * (sub.get('pct') or 0):+.2f}% z {sub.get('z')} | "
                     f"{out[p]['path'] or 'no'}")
    results[name] = out
    log(name)
    for c in cells:
        log(c)
    return out


def season_view(lab, a, b) -> dict:
    out = {}
    for p in POS:
        v = V.player_season_view(lab.items({"control": a, "variant": b}, pos=(p,)), "control", "variant")
        out[p] = {"player_seasons": v["player_seasons"]}
        for side in ("over", "under"):
            d = v[side]
            out[p][side] = {"n": d["control"]["n"], "late_resid_control": d["control"]["late_resid"],
                            "late_resid_variant": d["variant"]["late_resid"], "late_abs_control": d["control"]["late_abs"],
                            "late_abs_variant": d["variant"]["late_abs"], "late_gain": d["late_gain"], "late_z": d["late_z"],
                            "bias_by_game_control": d["control"]["bias_by_game"],
                            "bias_by_game_variant": d["variant"]["bias_by_game"]}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--save", default=None, help="keep the walked predictions here (npz)")
    ap.add_argument("--example", nargs="*", default=[], help="print these players' current-season rows (a check only)")
    a = ap.parse_args()
    t0 = time.time()
    import own_model_exp2 as X2
    lab = X2.Lab(lambda *x: None)
    D, a0, key = lab.D, lab.R.base, lab.key
    log(f"control walked ({time.time() - t0:.0f}s), {D.n} rows")
    res = {"protocol": ("rolling origin 2021-26; each week from a model fitted on earlier weeks only; identical graded "
                        "rows; paired SEs clustered by team-game; seasons pooled with equal weights"),
           "miss": "actual minus our walk-forward median, played weeks; running miss = mean of the last N before this week",
           "primary": f"offset = b x n/(n+c) x last-{PRIMARY_N} mean, (b, c) per position by MAE on earlier seasons"}
    ctl = E.by_pos_season(D, a0, a0.copy(), positions=POS)
    res["control_zero"] = all(not (ctl[p]["pooled"].get("pct") or 0) and not (ctl[p]["pooled"].get("z") or 0)
                              for p in POS + ("ALL",))
    log("control scores exactly 0:", res["control_zero"])
    run = running(D, key, a0)
    fl = flags(D, key)
    res["flagged_share"] = {p: round(float(fl[D.trainable & (D.pos == p)].mean()), 3) for p in POS}

    # --- 1. measurement: after the model (all that is left), and for models without some inputs
    walks = {"model as is": a0}
    drop = lambda names: (lambda p: [n for n in OM.FEATURES[p] if n not in names])  # noqa: E731
    walks["without the form inputs"] = E.walk(D, lab.cols, drop(FORM))
    log(f"no-form walked ({time.time() - t0:.0f}s)")
    walks["without expert ranks"] = E.walk(D, lab.cols, drop(tuple(OM._ECR) + ("om_rb_esh",)))
    log(f"no-ranks walked ({time.time() - t0:.0f}s)")
    walks["without the median offsets"] = E.walk(D, lab.cols, lambda p: OM.FEATURES[p], calib=False)
    log(f"no-offsets walked ({time.time() - t0:.0f}s)")
    res["measure"] = {}
    for k, pr in walks.items():
        r_k = run if pr is a0 else running(D, key, pr)
        res["measure"][k] = measure(D, pr, r_k)
        log(f"-- slope of this week's miss on the running miss: {k}")
        for p in POS:
            o = res["measure"][k][p]
            log(f"  {p:3s} " + " | ".join(f"{w} {o[w].get('slope')} z {o[w].get('z')} r {o[w].get('corr')}"
                                        for w in ("last3", "last4", "last6", "last8", "season")) + f" | n {o['last6'].get('n')}")
    res["measure"]["model as is, flagged misses left out"] = measure(D, a0, running(D, key, a0, fl))
    res["measure"]["model as is, rows with expert ranks"] = measure(D, a0, run, lab.cols.present(OM._ECR_WK))
    for k in ("model as is, flagged misses left out", "model as is, rows with expert ranks"):
        log(f"-- {k}: " + " | ".join(f"{p} {res['measure'][k][p]['last6'].get('slope')} z {res['measure'][k][p]['last6'].get('z')}"
                                     for p in POS))
    log("-- cells (last 6, own intercept), model as is")
    for p in POS:
        for k, d in res["measure"]["model as is"][p]["cells"].items():
            log(f"  {p:3s} {k:48s} n {d.get('n')} slope {d.get('slope')} z {d.get('z')} under {d.get('under_share')} "
                f"median miss {d.get('median_miss')} mean miss {d.get('mean_miss')} running {d.get('mean_x')}")

    # --- targeted rows: a running miss (last 6, 3+ games) beyond 1 SD for the position
    x6, n6 = run[PRIMARY_N], run[f"n{PRIMARY_N}"]
    sc = D.graded & np.isin(D.season, E.TARGETS) & ~np.isnan(a0)
    target = np.zeros(D.n, bool)
    res["target_sd"] = {}
    for p in POS:
        m = sc & (D.pos == p) & (n6 >= 3)
        sd = float(np.nanstd(x6[m]))
        res["target_sd"][p] = round(sd, 2)
        target |= m & (np.abs(x6) >= sd)

    # --- 2/3. variants (primary first)
    R = res["variants"] = {}
    preds = {}
    preds["primary"], par = offset_pred(D, a0, x6, n6)
    res["primary_params"] = {p: {s: v for s, v in d.items()} for p, d in par.items()}
    log("primary (b, c) by season: " + " | ".join(f"{p} {[par[p][s] for s in E.TARGETS]}" for p in POS))
    judge(lab, "PRIMARY offset last 6", preds["primary"], target, R)
    xs, ns = run[99], run["n99"]
    preds["S2"], par2 = offset_pred(D, a0, xs, ns)
    res["S2_params"] = par2
    judge(lab, "S2 offset season to date", preds["S2"], target, R)
    preds["S3"], par3 = offset_pred(D, a0, x6, n6, asym=True)
    res["S3_params"] = par3
    log("S3 (beat, under) 2026: " + " | ".join(f"{p} {par3[p].get(P.CURRENT)}" for p in POS))
    judge(lab, "S3 offset asymmetric", preds["S3"], target, R)
    preds["S4"], par4 = offset_pred(D, a0, x6, n6, gate=2.0)
    res["S4_params"] = par4
    judge(lab, "S4 offset gated on slope z > 2", preds["S4"], target, R)
    col = shrunk(x6, n6, INPUT_C)
    cols = E.Cols.__new__(E.Cols)
    cols.D, cols.clean, cols.cache = lab.cols.D, lab.cols.clean, dict(lab.cols.cache)
    cols.cache["rm_miss6"] = col
    preds["S1"] = E.walk(D, cols, lambda p: OM.FEATURES[p] + ["rm_miss6"])
    log(f"input walked ({time.time() - t0:.0f}s)")
    judge(lab, "S1 input inside the fit", preds["S1"], target, R)
    runf = running(D, key, a0, fl)
    preds["L1"], _ = offset_pred(D, a0, runf[PRIMARY_N], runf[f"n{PRIMARY_N}"])
    judge(lab, "L1 primary, flagged misses left out", preds["L1"], target, R)
    # the primary on a model without expert ranks: is the offset a stand-in for them?
    nr = walks["without expert ranks"]
    rn = running(D, key, nr)
    pn, _ = offset_pred(D, nr, rn[PRIMARY_N], rn[f"n{PRIMARY_N}"])
    judge(lab, "L2 primary on the model without expert ranks (vs that model)", pn, target, R, a=nr)

    res["player_season"] = {"primary": season_view(lab, a0, preds["primary"]), "S1": season_view(lab, a0, preds["S1"])}
    for k, sv in res["player_season"].items():
        for p in ("QB", "RB", "WR", "TE"):
            log(f"player-season {k} {p}: " + " | ".join(
                f"{side} n {sv[p][side]['n']} late {sv[p][side]['late_resid_control']} -> {sv[p][side]['late_resid_variant']} "
                f"(abs {sv[p][side]['late_abs_control']} -> {sv[p][side]['late_abs_variant']}, z {sv[p][side]['late_z']})"
                for side in ("over", "under")))

    for nm in a.example:
        log(f"-- {nm} {P.CURRENT}: week, actual, median, running miss (n), primary, S1")
        for i in np.where((D.season == P.CURRENT) & np.array([nm.lower() in (r.get("name") or "").lower() for r in D.rows]))[0]:
            if not np.isnan(a0[i]):
                log(f"  wk {int(D.week[i]):2d} actual {D.actual[i]:5.1f} median {a0[i]:5.1f} running {x6[i]:+5.1f} (n {int(n6[i])}) "
                    f"primary {preds['primary'][i]:5.1f} S1 {preds['S1'][i]:5.1f}")
    if a.save:
        np.savez_compressed(Path(a.save) / "miss_preds.npz", base=a0, x6=x6, n6=n6, target=target,
                            **{k: v for k, v in preds.items()}, **{"w_" + k.replace(" ", "_"): v for k, v in walks.items()})
    OUT.write_text(json.dumps(E._clean(res), indent=1, default=str))
    log(f"wrote {OUT} ({time.time() - t0:.0f}s)")


if __name__ == "__main__":
    main()
