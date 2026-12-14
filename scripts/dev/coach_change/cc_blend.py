"""Play-caller change on the Blend's served number (RB, WR, TE): bias and rolling-origin corrections (offline; numpy).
reports/research_coach_change.md.   python scripts/dev/coach_change/cc_blend.py

Base: the served this-week number of origin/blend-train's walk-forward files (7a8133d) on the matrices they were
fitted on (FIELDS_VERSION 15), through blend_model.lean_weight_for / lean (line, QB-change and return leans).
The Blend already reads the caller's tenure: t_opc_games, t_opc_new, t_opc_moved are store columns (fsg/scheme.py),
so its trees can split on "few games under this caller". What it can't do is re-weight a player's history by regime.

Registered before scoring (14 Dec 2026). A walk-forward correction on change rows (cc_base.cc_cols, point-in-time):
  PRIMARY  resid_share: served + b x cc_dxtgt (+ c x cc_dxcar at RB), b and c by least absolute deviations of (actual - served)
           on those inputs over the change rows of earlier weeks (0 until 150 such rows exist), floored at 0.
  refs     resid_pts (cc_dpts instead); lean50 (a change row leans 0.5 to the champion); resid_on (a constant).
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

import cc_common as CC  # noqa: E402
import cc_base as CB  # noqa: E402
import common2 as C2  # noqa: E402
import own_model_eval as E  # noqa: E402

MAT, WF = ROOT / ".cache" / "blend" / "mat", ROOT / ".cache" / "blend" / "wf"
MIN_ROWS = 150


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


def bias(M, pred, m):
    m = m & M.graded & np.isin(M.season, C2.T) & ~np.isnan(pred)
    if not m.any():
        return {"n": 0}
    res = M.y[m] - pred[m]
    mu, cl = res.mean(), {}
    for c, x in zip(M.cluster[m], res):
        cl[c] = cl.get(c, 0.0) + x - mu
    s = np.array(list(cl.values()))
    se = float(np.sqrt(len(s) / max(len(s) - 1, 1) * np.sum(s ** 2)) / m.sum())
    return {"n": int(m.sum()), "bias": float(mu), "se": se, "z": float(mu / se) if se else None, "mae": float(np.abs(res).mean())}


def lad(X, y, iters=30, eps=0.25):
    """Least absolute deviations by reweighted least squares (the served number is a median, graded on MAE)."""
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    for _ in range(iters):
        w = 1.0 / np.maximum(np.abs(y - X @ b), eps)
        b = np.linalg.lstsq(X * np.sqrt(w)[:, None], y * np.sqrt(w), rcond=None)[0]
    return b


def walk_resid(M, base, cols, k, on):
    """served + sum b_j x col_j on change rows, b fitted on change rows of strictly earlier weeks."""
    out = base.copy()
    Xall = np.column_stack(cols)
    resid = M.y - base
    order = sorted({(int(s), int(w)) for s, w in zip(M.season[k & on], M.week[k & on])})
    for s, w in order:
        tr = k & on & ((M.season < s) | ((M.season == s) & (M.week < w))) & (np.abs(Xall).sum(1) > 0)
        te = k & on & (M.season == s) & (M.week == w)
        if tr.sum() < MIN_ROWS:
            continue
        b = lad(Xall[tr], resid[tr])
        out[te] = np.maximum(base[te] + Xall[te] @ b, 0.0)
    return out


def main():
    import train_blend as TB
    hist = E.history_from_cache()
    R = CC.Regimes()
    res = {}
    for pos in ("RB", "WR", "TE"):
        I = TB.Inputs(pos, root=MAT, wf_dir=WF)
        M = I.M
        S = TB.stored_numbers(I)
        raw, champ = np.asarray(S["ship"], float), np.asarray(S["champ"], float)
        base = served(pos, M, raw, champ)
        k = M.graded & np.isin(M.season, C2.T) & ~np.isnan(base) & ~np.isnan(champ)
        rows = [{"pos": pos, "team": str(t), "season": int(s), "week": int(w), "gsis": str(p)}
                for t, s, w, p in zip(M.team, M.season, M.week, M.pid)]
        known = sum(1 for r in rows[:5000] if r["gsis"] in hist.games)
        c = CB.cc_cols(rows, hist, {}, R, "opc", 2.0)
        on, first = c["cc_on"] == 1, c["cc_first"] == 1
        print(f"\n### {pos}: rows {int(k.sum())}, change rows {int((k & on).sum())}, with a share delta "
              f"{int((k & on & (c['cc_dxtgt'] != 0)).sum())}; pid matched to nflverse ids in {known}/5000")
        st = C2.top_n(M, base, C2.STARTERS[pos] * 2 if pos != "TE" else 12, k)
        groups = {"rest": ~on & ~first, "first game after (not point-in-time)": first, "game 2": on & (c["cc_n"] == 1),
                  "games 3-4": on & (c["cc_n"] >= 2) & (c["cc_n"] <= 3), "game 5+": on & (c["cc_n"] >= 4), "change on, all": on}
        res[pos] = {"bias": {}, "variants": {}}
        for nm, num in (("Blend", base), ("Base (champion)", champ)):
            for g, m in groups.items():
                for tag, mm in (("", m), (" starters", m & st)):
                    d = bias(M, num, k & mm)
                    res[pos]["bias"][f"{nm}|{g}{tag}"] = d
                    if d.get("n"):
                        print(f"  bias {nm:16s} {g + tag:46s} n {d['n']:5d} {d['bias']:+.2f} +- {d['se']:.2f} MAE {d['mae']:.2f}")
        if "t_opc_games" in M.ci:
            tg = C2.col(M, "t_opc_games")
            print("  t_opc_games on change rows: median", np.nanmedian(tg[k & on]), "| rest:", np.nanmedian(tg[k & ~on]))
        share_cols = [c["cc_dxtgt"]] + ([c["cc_dxcar"]] if pos == "RB" else [])
        cands = {"control": base, "resid_share (PRIMARY)": walk_resid(M, base, share_cols, k, on),
                 "resid_pts": walk_resid(M, base, [c["cc_dpts"]], k, on),
                 "resid_on": walk_resid(M, base, [np.ones(M.n)], k, on),
                 "lean50": np.where(on, 0.5 * base + 0.5 * champ, base)}
        print(C2.HEADER)
        for nm, cand in cands.items():
            r = C2.evaluate(M, pos, base, cand, k, on)
            if nm == "control":
                assert r["pooled"]["gain"] == 0.0
            print(C2.row(nm, r))
            f = r["pooled"]
            res[pos]["variants"][nm] = {"pct": f["pct"], "z": f.get("z"), "won_or_tied": f["won_or_tied"],
                                        "seasons": {int(s): (d["pct"], d.get("z")) for s, d in f["seasons"].items()},
                                        "targeted": {x: r["targeted"].get(x) for x in ("n", "pct", "z")},
                                        "targeted_st": {x: r["targeted_st"].get(x) for x in ("n", "pct", "z")},
                                        "two_se": r["two_se"], "sound": r["sound"]}
        np.save(CC.WORK / f"blend_served_{pos}.npy", base)
    (CC.WORK / "blend.json").write_text(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    main()
