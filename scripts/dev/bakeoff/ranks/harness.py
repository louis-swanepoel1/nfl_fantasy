"""Ranks test harness (offline; numpy, scipy, LightGBM from .cache/venv). Registry: ranks/registry.json.

    .cache/venv/bin/python scripts/dev/bakeoff/ranks/harness.py control RB TE
    .cache/venv/bin/python scripts/dev/bakeoff/ranks/harness.py members RB TE     # L2r, M1r, R3m (resumable units)
    .cache/venv/bin/python scripts/dev/bakeoff/ranks/harness.py variants RB TE    # R1, R1-0, R2, R3, R4, R4-0 + checks

Reads the bake-off's stored numbers (.cache/bakeoff/, read only); writes only .cache/bakeoff_ranks/. Every number for
week w is fitted on rows before w. A unit already on disk is skipped, so a stopped run restarts where it was.
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_k, "1")

import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import data as D  # noqa: E402
import feats as F  # noqa: E402

OUT = F.OUT
WINNER = {"RB": "E3", "TE": "E6"}
STACK_ROWS = 6000


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


# ------------------------------------------------------------------------------------------- unit files
def unit(name, pos, s):
    return OUT / name / f"{pos}_{s}.npz"


def save_unit(name, pos, s, idx, pred, meta=None):
    p = unit(name, pos, s)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp.npz")
    np.savez_compressed(tmp, idx=idx, pred=pred, meta=json.dumps(meta or {}))
    tmp.rename(p)


def preds(name, pos, M):
    """A variant's numbers on M's rows (NaN outside graded target rows)."""
    out = np.full(M.n, np.nan)
    for s in D.TARGETS:
        z = np.load(unit(name, pos, s))
        out[z["idx"]] = z["pred"]
    return out


def have(name, pos):
    return all(unit(name, pos, s).exists() for s in D.TARGETS)


def save_all(name, pos, M, pred, meta=None):
    for s in D.TARGETS:
        k = M.graded & (M.season == s) & ~np.isnan(pred)
        save_unit(name, pos, s, np.where(k)[0], pred[k], meta)


# ------------------------------------------------------------------------------------------- stacks
def lad_stack_fit(A, y, Fr=None):
    """Weights w >= 0 summing to 1 on the members A, plus free coefficients beta on Fr, minimising sum |y - A w - Fr beta|.
    Without Fr this is the bake-off's own lad_simplex (the same call, so the control is exact)."""
    import post as P
    if Fr is None:
        return P.lad_simplex(A, y), None
    from scipy.optimize import linprog
    n, k = A.shape
    m = Fr.shape[1]
    c = np.concatenate([np.zeros(k + m), np.ones(n)])
    I = np.eye(n)
    B = np.hstack([A, Fr])
    G = np.vstack([np.hstack([B, -I]), np.hstack([-B, -I])])
    h = np.concatenate([y, -y])
    r = linprog(c, A_ub=G, b_ub=h, A_eq=np.concatenate([np.ones(k), np.zeros(m + n)])[None], b_eq=[1.0],
                bounds=[(0, None)] * k + [(None, None)] * m + [(0, None)] * n, method="highs")
    if not r.success:
        return np.full(k, 1.0 / k), np.zeros(m)
    return r.x[:k], r.x[k:k + m]


def stack(M, mem, P, split=None, Fr=None, max_rows=STACK_ROWS):
    """post.stack, with optional free columns Fr (rows x m) in each fit. Without Fr it is post.stack line for line."""
    import post as PO
    out = np.full(M.n, np.nan)
    seen = []
    for (s, w), rows in PO.by_week(M):
        rows = np.array(rows)
        A_now = np.column_stack([M.champ[rows]] + [P[n][rows] for n in mem[s]])
        past = np.array(seen[-max_rows:], int)
        for side in ((None,) if split is None else (True, False)):
            kr = np.ones(len(rows), bool) if side is None else (split[rows] == side)
            kp = np.ones(len(past), bool) if side is None else (split[past] == side)
            if not kr.any():
                continue
            if kp.sum() >= 300:
                A = np.column_stack([M.champ[past[kp]]] + [P[n][past[kp]] for n in mem[s]])
                wt, beta = lad_stack_fit(A, M.y[past[kp]], None if Fr is None else Fr[past[kp]])
            else:
                wt, beta = np.full(A_now.shape[1], 1.0 / A_now.shape[1]), None
            v = A_now[kr] @ wt
            if beta is not None:
                v = np.maximum(v + Fr[rows[kr]] @ beta, 0.0)
            out[rows[kr]] = v
        seen.extend(rows.tolist())
    return out


def splits(M):
    import engines as E
    V, _ = E.legacy_values(M, M.legacy)
    lead = V["om_lead"] >= 0.5
    early = V["om_g"] < 4
    low = np.nan_to_num(M.champ, nan=0.0) < 6.0
    return lead, early, low


def e3(M, mem, P, Fr=None):
    return np.mean([stack(M, mem, P, sp, Fr) for sp in splits(M)], 0)


def e3_members(pos, M):
    z = np.load(D.OUT / "E3" / f"{pos}_2021_final.npz")
    mem = {int(k): v for k, v in json.loads(str(z["meta"]))["members"].items()}
    import run as R
    names = sorted({n for v in mem.values() for n in v})
    return mem, {n: R.final_preds(n, pos, M) for n in names}


def free_cols(M, R, cols, groups=("wk", "ros", "pre", "esh"), intercept=True):
    """Stack/residual columns: intercept + the chosen rank groups, null -> 0 (the _none flags carry the gap)."""
    use = [c for g in groups for c in F.GROUPS[g] if c in cols]
    parts = [np.ones((M.n, 1))] if intercept else []
    if use:
        parts.append(np.nan_to_num(R[:, [cols.index(c) for c in use]], nan=0.0))
    return np.hstack(parts) if parts else None


# ------------------------------------------------------------------------------------------- control
def control(pos):
    import run as R
    import score as S
    M = D.Mat(pos)
    stored = R.final_preds(WINNER[pos], pos, M)
    if pos == "RB":
        mem, P = e3_members(pos, M)
        re = e3(M, mem, P)
    else:
        re = (M.champ + R.final_preds("L2", pos, M) + R.final_preds("M1", pos, M)) / 3.0
    k = M.graded & np.isin(M.season, D.TARGETS)
    diff = float(np.max(np.abs(re[k] - stored[k])))
    c = S.compare(M, M.champ, stored)
    res_file = json.loads((HERE.parents[3] / "reports" / "registry" / "foundation_bakeoff_results.json").read_text())
    ref = res_file[pos][WINNER[pos]]
    out = {"pos": pos, "winner": WINNER[pos], "rows": int(k.sum()), "rebuild_max_abs_diff": diff,
           "rows_differing": int((re[k] != stored[k]).sum()),
           "score_gain_pct": c["pct"], "stored_results_gain_pct": float(ref["pct"]),
           "score_diff": abs(c["pct"] - float(ref["pct"])), "self_vs_self": compare(M, stored, stored)["gain"]}
    out["pass"] = out["rebuild_max_abs_diff"] == 0.0 and out["score_diff"] == 0.0 and out["self_vs_self"] == 0.0
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"control_{pos}.json").write_text(json.dumps(out, indent=1))
    log(json.dumps(out))
    return out


# ------------------------------------------------------------------------------------------- members
class RMat:
    """The bake-off's Mat with the rank columns appended to X (F1 + ranks)."""

    def __init__(self, M, R, cols):
        self.__dict__.update({k: v for k, v in M.__dict__.items() if not isinstance(k, tuple)})
        self.X = np.hstack([M.X, R.astype(np.float32)])
        self.cols = list(M.cols) + cols
        self.ci = {c: i for i, c in enumerate(self.cols)}

    def before(self, s, w):
        return self.graded & ((self.season < s) | ((self.season == s) & (self.week < w)))


def refit_member(code, pos, M, RM):
    """L2r / M1r: the rank-free member's per-season hyperparameters, its refit schedule, on F1 + ranks."""
    import run as R
    import variants as VS
    V = VS.VARIANTS[code]
    name = code + "r"
    for s in D.TARGETS:
        if unit(name, pos, s).exists():
            continue
        t = time.time()
        z = np.load(D.OUT / code / f"{pos}_{s}_final.npz")
        params = json.loads(str(z["meta"]))["params"]
        idx, pr = [], []
        for fw, tw in R.blocks(M, s, V.refit):
            tr, te = RM.before(s, fw), RM.graded & (RM.season == s) & np.isin(RM.week, tw)
            if not te.any():
                continue
            p = V.fit_predict(RM, tr, te, s, fw, [params])[0]
            idx.append(np.where(te)[0]); pr.append(p)
        save_unit(name, pos, s, np.concatenate(idx), np.concatenate(pr), {"params": params, "refit": V.refit})
        log(name, pos, s, params, f"{time.time() - t:.0f}s")


KNOTS = np.log([2.0, 4.0, 8.0, 16.0, 32.0])


def r3_basis(R, cols, pos, esh=True):
    l = R[:, cols.index("ecr_wk_l")]
    B = [l] + [np.maximum(l - k, 0.0) for k in KNOTS] + [R[:, cols.index("ecr_wk_na")]]
    if pos == "RB" and esh:
        B.append(R[:, cols.index("om_rb_esh")])
    return np.column_stack(B)


def rank_member(pos, M, R, cols, lam=3.0, name="R3m", esh=True):
    """R3m: points on the weekly rank alone (null where there is no weekly scrape)."""
    import engines as E
    X = r3_basis(R, cols, pos, esh)
    has = ~np.isnan(X[:, 0])
    for s in D.TARGETS:
        if unit(name, pos, s).exists():
            continue
        idx, pr = [], []
        for w in sorted(set(M.week[M.graded & (M.season == s)].tolist())):
            te = M.test(s, w) & has
            if not te.any():
                continue
            tr = M.before(s, w) & has
            wt = E.norm_w(D.ramp_weights(M.season[tr], M.week[tr], s))
            Pp = E.Prep(X[tr], wt)
            m = E.lad(Pp.Z, M.y[tr], wt, [lam], E.ridge(Pp.Z, M.y[tr], wt, [4.0 * lam]))[0]
            idx.append(np.where(te)[0]); pr.append(np.maximum(E.lin(m, Pp.apply(X[te])), 0.0))
        save_unit(name, pos, s, np.concatenate(idx), np.concatenate(pr), {"lam": lam})
        log(name, pos, s)


def members(pos):
    M = D.Mat(pos)
    R, cols = F.load(pos)
    rank_member(pos, M, R, cols)
    RM = RMat(M, R, cols)
    for code in ("M1", "L2"):
        refit_member(code, pos, M, RM)


# ------------------------------------------------------------------------------------------- residual correction
def resid_walk(season, week, y, base, Xr, graded, min_rows=300, lam=10.0):
    """base + a walk-forward LAD fit of (y - base) on Xr (None = intercept only), refitted each week on rows before it."""
    import engines as E
    out = base.copy()
    ok = graded & ~np.isnan(base) & ~np.isnan(y)
    for s in sorted(set(season[ok].tolist())):
        for w in sorted(set(week[ok & (season == s)].tolist())):
            te = (season == s) & (week == w) & ~np.isnan(base)
            tr = ok & ((season < s) | ((season == s) & (week < w)))
            if tr.sum() < min_rows:
                continue
            wt = E.norm_w(D.ramp_weights(season[tr], week[tr], s))
            r = y[tr] - base[tr]
            if Xr is None:
                o = np.argsort(r)
                cw = np.cumsum(wt[o])
                corr = np.full(te.sum(), float(r[o][np.searchsorted(cw, cw[-1] / 2.0)]))
            else:
                Pp = E.Prep(Xr[tr], wt)
                m = E.lad(Pp.Z, r, wt, [lam], E.ridge(Pp.Z, r, wt, [4.0 * lam]))[0]
                corr = E.lin(m, Pp.apply(Xr[te]))
            out[te] = np.maximum(base[te] + corr, 0.0)
    return out


def rank_X(R, cols, groups=("wk", "ros", "pre", "esh")):
    use = [c for g in groups for c in F.GROUPS[g] if c in cols]
    return R[:, [cols.index(c) for c in use]] if use else None


# ------------------------------------------------------------------------------------------- variants
def winner_parts(pos, M):
    import run as R
    if pos == "RB":
        mem, P = e3_members(pos, M)
    else:
        mem = {s: ["L2", "M1"] for s in D.TARGETS}
        P = {n: R.final_preds(n, pos, M) for n in ("L2", "M1")}
    return mem, P


def blend(pos, M, mem, P, Fr=None, stacked=False):
    """The winner's recipe on members P: RB E3's context stacks; TE E6's plain average (stacked: one LAD stack)."""
    if pos == "RB":
        return e3(M, mem, P, Fr)
    if stacked:
        return stack(M, mem, P, None, Fr)
    out = np.full(M.n, np.nan)
    for s in D.TARGETS:
        k = M.season == s
        out[k] = np.mean([M.champ[k]] + [P[n][k] for n in mem[s]], 0)
    return out


def run_variant(name, pos, fn):
    if have(name, pos):
        return
    t = time.time()
    M = D.Mat(pos)
    save_all(name, pos, M, fn(M))
    log(name, pos, f"{time.time() - t:.0f}s")


def variants(pos, only=None):
    import post as PO
    import run as R
    M0 = D.Mat(pos)
    R_, cols = F.load(pos)
    Ra, _ = F.load(pos, 3)
    base_pred = R.final_preds(WINNER[pos], pos, M0)
    mem, P = winner_parts(pos, M0)
    jobs = {}

    # R4 family first (cheap)
    jobs["R4-0"] = lambda M: resid_walk(M.season, M.week, M.y, base_pred, None, M.graded)
    jobs["R4"] = lambda M: resid_walk(M.season, M.week, M.y, base_pred, rank_X(R_, cols), M.graded)
    for g in ("wk", "ros", "pre") + (("esh",) if pos == "RB" else ()):
        jobs[f"R4.{g}"] = (lambda g: lambda M: resid_walk(M.season, M.week, M.y, base_pred, rank_X(R_, cols, (g,)), M.graded))(g)
    jobs["R4.age3"] = lambda M: resid_walk(M.season, M.week, M.y, base_pred, rank_X(Ra, cols), M.graded)

    # R2: members refitted with the ranks
    def r2(M):
        P2 = dict(P)
        l2r = preds("L2r", pos, M)
        P2["L2"] = l2r
        P2["M1"] = preds("M1r", pos, M)
        if pos == "RB":
            used = {n for v in mem.values() for n in v}
            if "A3" in used:
                P2["A3"] = PO.pe30(M, l2r)
            if "A4" in used:
                P2["A4"] = PO.buhlmann(M, l2r)[0]
            if "H3" in used:
                P2["H3"] = PO.kalman(M, l2r)[0]
        return blend(pos, M, mem, P2)
    jobs["R2"] = r2

    # R3: the rank-only member as one more member
    def r3(M, member="R3m"):
        rm = preds(member, pos, M)
        P3 = dict(P)
        mem3 = {s: list(v) + ["R3m"] for s, v in mem.items()}
        fill = np.full(M.n, np.nan)          # no weekly scrape: the mean of the row's other members (neutral)
        for s in D.TARGETS:
            k = M.season == s
            fill[k] = np.mean([M.champ[k]] + [P[n][k] for n in mem[s]], 0)
        P3["R3m"] = np.where(np.isnan(rm), fill, rm)
        return blend(pos, M, mem3, P3)
    jobs["R3"] = r3

    # second wave (R3 is the variant that gains): its freshness check and, at RB, without the backfield share
    def r3x(M, member, Rx, esh):
        rank_member(pos, M, Rx, cols, name=member, esh=esh)
        return r3(M, member)
    jobs["R3.age3"] = lambda M: r3x(M, "R3m.age3", Ra, True)
    if pos == "RB":
        jobs["R3.noesh"] = lambda M: r3x(M, "R3m.noesh", R_, False)

    # second wave (after seeing TE's first numbers): R2 and R3 with the same walk-forward median shift as R4-0, so
    # their rank part is measured against R4-0 apart from the blends' known calibration (they sit above the median)
    for nm in ("R2", "R3"):
        jobs[nm + "s"] = (lambda nm: lambda M: resid_walk(M.season, M.week, M.y, preds(nm, pos, M), None, M.graded))(nm)

    # R1: rank columns in the stack layer (the slow ones last)
    jobs["R1-0"] = lambda M: blend(pos, M, mem, P, free_cols(M, R_, cols, ()), stacked=True)
    jobs["R1"] = lambda M: blend(pos, M, mem, P, free_cols(M, R_, cols), stacked=True)
    jobs["R1.wk"] = lambda M: blend(pos, M, mem, P, free_cols(M, R_, cols, ("wk",)), stacked=True)
    jobs["R1.age3"] = lambda M: blend(pos, M, mem, P, free_cols(M, Ra, cols), stacked=True)
    for name, fn in jobs.items():
        if only and name not in only:
            continue
        if name == "R2" and not (have("L2r", pos) and have("M1r", pos)):
            log("R2", pos, "waits for members")
            continue
        if name.startswith("R3") and not name.startswith("R3s") and not have("R3m", pos):
            log("R3", pos, "waits for the member")
            continue
        if name in ("R2s", "R3s") and not have(name[:2], pos):
            continue
        run_variant(name, pos, fn)


# ------------------------------------------------------------------------------------------- scoring
def cluster_se(d, cl):
    import score as S
    return S.cluster_mean(d, cl)


def compare(M, a, b, mask=None, by="team"):
    """Gain of b over a (+ = b better), per season and pooled (seasons weighted equally); SE clustered by team-game
    (by='team') or by game (by='game', the bake-off's own clustering)."""
    cl = M.cluster if by == "game" else np.array([f"{s}-{w}-{t}" for s, w, t in zip(M.season, M.week, M.team)])
    k = M.graded & ~np.isnan(a) & ~np.isnan(b)
    if mask is not None:
        k &= mask
    per = {}
    for s in D.TARGETS:
        ks = k & (M.season == s)
        if not ks.any():
            continue
        ea, eb = np.abs(a[ks] - M.y[ks]), np.abs(b[ks] - M.y[ks])
        g, se = cluster_se(ea - eb, cl[ks])
        per[s] = {"n": int(ks.sum()), "gain": g, "se": se, "mae_a": float(ea.mean()), "pct": g / float(ea.mean()),
                  "z": (g / se) if se else (0.0 if g == 0 else None)}
    if not per:
        return {"n": 0}
    kk = len(per)
    gain = sum(d["gain"] for d in per.values()) / kk
    mae_a = sum(d["mae_a"] for d in per.values()) / kk
    ses = [d["se"] for d in per.values()]
    se = None if any(x is None for x in ses) else float(np.sqrt(sum(x * x for x in ses)) / kk)
    return {"n": sum(d["n"] for d in per.values()), "gain": gain, "se": se,
            "z": (gain / se) if se else (0.0 if gain == 0 else None), "pct": gain / mae_a if mae_a else 0.0,
            "won_or_tied": sum(1 for d in per.values() if (d["z"] is not None and d["z"] >= -1.0) or d["gain"] == 0),
            "seasons": per}


def main():
    cmd, pos = sys.argv[1], sys.argv[2:] or ["RB", "TE"]
    only = None
    if "--only" in pos:
        i = pos.index("--only")
        only, pos = pos[i + 1:], pos[:i]
    for p in pos:
        if cmd == "control":
            control(p)
        elif cmd == "members":
            members(p)
        elif cmd == "variants":
            variants(p, only)


if __name__ == "__main__":
    main()
