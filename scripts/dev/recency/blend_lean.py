"""Recency research, the Blend's served number (RB, WR, TE): does a lean to recent form, on top of what the members
already learned, cut the error? (offline; numpy). reports/research_recency_weight.md.

    python3 scripts/dev/recency/blend_lean.py            # .cache/recency/blend_lean.json and the tables

Base: the served this-week number of origin/blend-train's walk-forward files on the matrices they were fitted on
(FIELDS_VERSION 15), through blend_model.lean_weight_for / lean (the line, QB-change and return leans), as
dev/coach_change/cc_blend.served. The Blend has no fixed season-vs-recent weight: its members read each stat at
the last game (l1), the last 4 (l4), half-lives of 2 and 4 games (h2, h4), the season (s), last season (ps) and the
career (c), and learn the mix. So the test is on the residual: gap = recent - season of a stat; if the Blend leans
too little on recent form, actual - served rises with the gap (b > 0); too much, b < 0.

Registered before scoring (14 Dec 2026). Walk-forward corrections, coefficients by least absolute deviations of
(actual - served) on rows of strictly earlier weeks (none until 300 rows), floored at 0:
  fixed     served + b x gap, one gap at a time: points, expected points (ffopportunity) and usage (target share at
            WR/TE, carries at RB, snap share), each at l1, h2 and l4 against the season
  PRIMARY   "xfp_h2": the expected-points gap at a 2-game half-life (usage persists, half-life about 2 games)
  adaptive  the PRIMARY gap with its own coefficient by state: early (4 or fewer season games) / later; a big gap
            (|gap| over the 80th percentile of earlier rows) / a small one; a teammate out; a QB change; a returner
  all3      the l1, h2 and l4 expected-points gaps together
Diagnostics (ex post, labelled): the error curve of served + lam x gap on a fixed grid of lam.
Identical graded rows 2021-26, paired, clustered by team-game, seasons pooled equally (bakeoff score.compare).
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_k, "1")
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BAKE = ROOT / "scripts" / "dev" / "bakeoff"
for p in (ROOT / "scripts", ROOT / "scripts" / "dev", BAKE, BAKE / "ranks", BAKE / "lines", BAKE / "audit",
          ROOT / "scripts" / "dev" / "blendfix2", HERE):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import common2 as C2  # noqa: E402

MAT, WF = ROOT / ".cache" / "blend" / "mat", ROOT / ".cache" / "blend" / "wf"
WORK = ROOT / ".cache" / "recency"
MIN_ROWS = 300
LAMS = (-0.3, -0.2, -0.1, -0.05, 0.0, 0.05, 0.1, 0.2, 0.3)
STATS = {"pts": "p_fantasy_points_ppr", "xfp": "p_ep_total_fantasy_points_exp", "snap": "p_snap_offense_pct",
         "tsh": "p_target_share", "car": "p_carries"}
USAGE = {"WR": "tsh", "TE": "tsh", "RB": "car"}
WINDOWS = ("l1", "h2", "l4")
PRIMARY = "xfp_h2"


def served(pos, M, raw, champ):
    import blend_model as BM
    leg = list(M.legacy)
    names = tuple(BM.QB_LEAN_COLS) + (BM.RET_LEAN_COL,)
    cols = {c: (C2.col(M, c) if c in M.ci else M.L[:, leg.index(c)].astype(float) if c in leg else None) for c in names}
    imp = M.L[:, leg.index("implied")]
    out = raw.copy()
    for i in range(M.n):
        if np.isnan(raw[i]) or np.isnan(champ[i]):
            continue
        r = {c: (None if np.isnan(v[i]) else float(v[i])) for c, v in cols.items() if v is not None}
        w = BM.lean_weight_for(None if np.isnan(imp[i]) else float(imp[i]), pos, r)
        out[i] = BM.lean(float(raw[i]), None, float(champ[i]), None, w)[0]
    return out


def gaps(M, pos):
    """{name: recent - season} (0 where either is unknown or he has no season game yet)."""
    out = {}
    for st in ("pts", "xfp", USAGE[pos], "snap"):
        s = C2.col(M, STATS[st] + "_s")
        for w in WINDOWS:
            g = C2.col(M, f"{STATS[st]}_{w}") - s
            out[f"{st}_{w}"] = np.where(np.isnan(g), 0.0, g)
    return out


def lad(X, y, iters=30, eps=0.25):
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    for _ in range(iters):
        w = 1.0 / np.maximum(np.abs(y - X @ b), eps)
        b = np.linalg.lstsq(X * np.sqrt(w)[:, None], y * np.sqrt(w), rcond=None)[0]
    return b


def walk(M, base, cols_fn, k):
    """served + X b; X = cols_fn(train mask) -> matrix over all rows (so a threshold reads earlier rows only)."""
    out = base.copy()
    resid = M.y - base
    last_b = None
    for s, w in sorted({(int(s), int(w)) for s, w in zip(M.season[k], M.week[k])}):
        tr = k & ((M.season < s) | ((M.season == s) & (M.week < w)))
        te = k & (M.season == s) & (M.week == w)
        if tr.sum() < MIN_ROWS:
            continue
        X = cols_fn(tr)
        use = tr & (np.abs(X).sum(1) > 0)
        if use.sum() < MIN_ROWS:
            continue
        last_b = lad(X[use], resid[use])
        out[te] = np.maximum(base[te] + X[te] @ last_b, 0.0)
    return out, last_b


def states(M, pos, g):
    """{state: mask} for the adaptive forms (point-in-time store columns)."""
    z = lambda c: np.nan_to_num(C2.col(M, c)) if c in M.ci else np.zeros(M.n)  # noqa: E731
    n = z("p_games_s_n")
    return {"early": n <= 4, "mate_out": z("a_mate_key_out") > 0,
            "qb_change": (np.abs(z("qb_good_delta")) >= 0.08) | (z("q_swap") == 1) | (z("om_newqb") == 1),
            "returner": z("a_back") > 0}


def main():
    import train_blend as TB
    WORK.mkdir(parents=True, exist_ok=True)
    res = {}
    for pos in ("RB", "WR", "TE"):
        I = TB.Inputs(pos, root=MAT, wf_dir=WF)
        M = I.M
        S = TB.stored_numbers(I)
        raw, champ = np.asarray(S["ship"], float), np.asarray(S["champ"], float)
        base = served(pos, M, raw, champ)
        np.save(WORK / f"blend_served_{pos}.npy", base)
        k = M.graded & np.isin(M.season, C2.T) & ~np.isnan(base) & ~np.isnan(champ)
        G = gaps(M, pos)
        g0 = G[PRIMARY]
        st = states(M, pos, g0)
        big_all = np.abs(g0) > np.quantile(np.abs(g0[k]), 0.8)       # reporting only (ex post threshold)
        print(f"\n### {pos}: {int(k.sum())} graded rows; served MAE {np.abs(M.y[k] - base[k]).mean():.3f}")
        res[pos] = {"n": int(k.sum()), "variants": {}, "curve": {}, "coef": {}}
        cands = {"control": (base, None)}
        for nm, g in G.items():
            cands[f"fixed {nm}" + (" (PRIMARY)" if nm == PRIMARY else "")] = walk(M, base, lambda tr, g=g: g[:, None], k)
        cands["all3 xfp l1+h2+l4"] = walk(M, base, lambda tr: np.column_stack([G["xfp_l1"], G["xfp_h2"], G["xfp_l4"]]), k)
        for name, m in st.items():
            cands[f"adaptive {name} / rest"] = walk(M, base, lambda tr, m=m: np.column_stack([g0 * m, g0 * ~m]), k)

        def big_cols(tr):
            thr = np.quantile(np.abs(g0[tr]), 0.8)
            b = np.abs(g0) > thr
            return np.column_stack([g0 * b, g0 * ~b])
        cands["adaptive big gap / small"] = walk(M, base, big_cols, k)
        cands["adaptive early x big (4 cells)"] = walk(M, base, lambda tr: np.column_stack(
            [g0 * (st["early"] & (np.abs(g0) > np.quantile(np.abs(g0[tr]), 0.8))),
             g0 * (st["early"] & ~(np.abs(g0) > np.quantile(np.abs(g0[tr]), 0.8))),
             g0 * (~st["early"] & (np.abs(g0) > np.quantile(np.abs(g0[tr]), 0.8))),
             g0 * (~st["early"] & ~(np.abs(g0) > np.quantile(np.abs(g0[tr]), 0.8)))]), k)
        print(C2.HEADER.replace("Affected rows", "Big-gap rows").replace("Affected starters", "Big-gap starters"))
        for nm, (cand, b) in cands.items():
            r = C2.evaluate(M, pos, base, cand, k, big_all)
            if nm == "control":
                assert r["pooled"]["gain"] == 0.0
            print(C2.row(nm, r) + (f" b {np.round(b, 3).tolist()}" if b is not None else ""))
            f = r["pooled"]
            sub = {x: C2.cmp(M, base, cand, k & m) for x, m in st.items()}
            sub["late"] = C2.cmp(M, base, cand, k & ~st["early"])
            res[pos]["variants"][nm] = {
                "pct": f["pct"], "z": f.get("z"), "won_or_tied": f["won_or_tied"],
                "seasons": {int(s): (d["pct"], d.get("z")) for s, d in f["seasons"].items()},
                "big": {x: r["targeted"].get(x) for x in ("n", "pct", "z")},
                "big_st": {x: r["targeted_st"].get(x) for x in ("n", "pct", "z")},
                "top12": {x: r["top12"].get(x) for x in ("n", "pct", "z")},
                "top24": {x: r["top24"].get(x) for x in ("n", "pct", "z")},
                "subsets": {x: {y: d.get(y) for y in ("n", "pct", "z")} for x, d in sub.items()},
                "two_se": r["two_se"], "sound": r["sound"], "b_last": None if b is None else np.round(b, 4).tolist()}
        # the split in plain terms (ex post, descriptive): number = a + c x [season + k x (recent - season)], fitted
        # once for the actual points and once for the served number on the same rows (4+ season games). k is the
        # share of the weight on the recent window: the served k against the k the actual points ask for.
        print("recent share k (season + k x (recent - season)): actual points vs the served number, 4+ season games")
        ng = np.nan_to_num(C2.col(M, "p_games_s_n"))
        for stn in ("pts", "xfp"):
            sv = C2.col(M, STATS[stn] + "_s")
            for w in ("l1", "h2", "l4"):
                rv = C2.col(M, f"{STATS[stn]}_{w}")
                for sn, mm in (("4+ games", ng >= 4), ("4-7", (ng >= 4) & (ng <= 7)), ("8+", ng >= 8)):
                    kk = k & mm & ~np.isnan(sv) & ~np.isnan(rv)
                    X = np.column_stack([np.ones(kk.sum()), sv[kk], rv[kk] - sv[kk]])
                    out = {}
                    for tag, tgt in (("actual", M.y), ("served", base)):
                        b, se = C2.ols_cl(X, tgt[kk], M.cluster[kk])
                        out[tag] = (float(b[2] / b[1]), float(b[1]), float(b[2]), float(se[2]))
                    d, sed = C2.ols_cl(X, (M.y - base)[kk], M.cluster[kk])
                    res[pos].setdefault("split", {})[f"{stn}_{w}|{sn}"] = {
                        "n": int(kk.sum()), "k_actual": out["actual"][0], "k_served": out["served"][0],
                        "resid_slope": float(d[2]), "resid_se": float(sed[2])}
                    print(f"  {stn}_{w:2s} {sn:8s} n {int(kk.sum()):5d}  k actual {out['actual'][0]:+.2f}  k served "
                          f"{out['served'][0]:+.2f}  leftover slope on (recent - season) {d[2]:+.3f} +- {sed[2]:.3f}")
        # ex post: the error curve on a fixed grid, all rows and by state (a diagnostic, never a verdict)
        print("ex post curve, % of MAE gained by served + lam x gap (xfp_h2 | pts_h2 | usage_h2):")
        for gn in (PRIMARY, "pts_h2", f"{USAGE[pos]}_h2", "xfp_l1", "xfp_l4"):
            g = G[gn]
            scale = 1.0 if gn.split("_")[0] in ("pts", "xfp") else (np.std(M.y[k]) / max(np.std(g[k]), 1e-9))
            for sn, m in [("all", np.ones(M.n, bool)), ("early", st["early"]), ("late", ~st["early"]), ("big", big_all),
                          ("mate_out", st["mate_out"]), ("qb_change", st["qb_change"]), ("returner", st["returner"])]:
                row = {}
                for lam in LAMS:
                    c = C2.cmp(M, base, np.maximum(base + lam * scale * g, 0.0), k & m)
                    row[lam] = (c.get("pct"), c.get("z"))
                res[pos]["curve"][f"{gn}|{sn}"] = {"scale": float(scale), "n": int((k & m).sum()), "lam": row}
                if sn in ("all", "big", "early", "late"):
                    print(f"  {gn:9s} {sn:9s} n {int((k & m).sum()):5d} " + " ".join(
                        f"{lam:+.2f}:{100 * (v[0] or 0):+.2f}" for lam, v in row.items()))
    (WORK / "blend_lean.json").write_text(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    main()
