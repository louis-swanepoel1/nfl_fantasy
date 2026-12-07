"""blendfix2 round: shared research helpers (offline; numpy). reports/blendfix2_round.md.

The base is PR 64's blend (claude/blend-lines): WR/TE L2 with the expected starter's quality inputs (the matrices
built for that round, copied to .cache/blend/fix2/mat_<pos>), M1 without them, the line lean on the served number;
its walk-forward history is the `bt` store at blend-train 77de5da (wf/), read from that commit (base_wf), never from
the mutable bt worktree (which now holds the round's new store). RB is unchanged by PR 64 (.cache/blend/mat).

load(pos) -> (I, M, S): train_blend.Inputs on that matrix and walk-forward file; S as train_blend.stored_numbers
(the shipped this-week number 'ship', unleaned, the champion 'champ', members), plus 'implied' and the leaned ship
'shipL' (blend_model.lean_weight / lean, the live build's functions).

Candidate columns (CANDS) are built from the matrix's own store columns, so the research reads exactly what a
refit would: a flag times the player's level (LEVEL: the champion's expected points with the QB adjustment, the
form the audit found the effects take).
"""
from __future__ import annotations

import os
import pickle
import subprocess
import sys
from pathlib import Path

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_k, "1")

import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BAKE = ROOT / "scripts" / "dev" / "bakeoff"
for p in (ROOT / "scripts", ROOT / "scripts" / "dev", BAKE, BAKE / "ranks", BAKE / "lines", BAKE / "audit"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import score as SC  # noqa: E402

OUT = ROOT / ".cache" / "blend" / "fix2"
MAT = {"WR": OUT / "mat_WR", "TE": OUT / "mat_TE", "RB": ROOT / ".cache" / "blend" / "mat"}
BASE_COMMIT = "77de5da"     # blend-train: PR 64's walk-forward files (the base); FIX2_WF overrides with a folder
WF = Path(os.environ["FIX2_WF"]) if os.environ.get("FIX2_WF") else OUT / f"wf_base_{BASE_COMMIT}"
T = list(range(2021, 2027))
LEVEL = {"WR": "om_xpts_cq", "RB": "om_xpts_cq", "TE": "om_xpts_q"}
TOPS = (12, 24)


def base_wf(pos, wf=None, commit=BASE_COMMIT):
    """The base walk-forward folder holding <pos>.json.gz: FIX2_WF if set, else the file extracted once from the
    store commit (git show <commit>:wf/<pos>.json.gz, the same object store as this checkout)."""
    wf = Path(wf or WF)
    f = wf / f"{pos}.json.gz"
    if os.environ.get("FIX2_WF") or f.exists():
        return wf
    wf.mkdir(parents=True, exist_ok=True)
    blob = subprocess.run(["git", "-C", str(ROOT), "show", f"{commit}:wf/{pos}.json.gz"], check=True,
                          capture_output=True).stdout
    tmp = f.with_suffix(".tmp")
    tmp.write_bytes(blob)
    tmp.rename(f)
    return wf


def load(pos):
    import train_blend as TB
    import blend_model as BM
    I = TB.Inputs(pos, root=MAT[pos], wf_dir=base_wf(pos))
    M = I.M
    f = OUT / f"series_{pos}.pkl"
    if f.exists():
        S = pickle.loads(f.read_bytes())
    else:
        S = {k: np.asarray(v, float) for k, v in TB.stored_numbers(I).items()}
        S["implied"] = M.L[:, list(M.legacy).index("implied")].astype(float)
        S["shipL"] = lean_series(pos, S["ship"], S["champ"], S["implied"])
        OUT.mkdir(parents=True, exist_ok=True)
        f.write_bytes(pickle.dumps(S))
    return I, M, S


def lean_series(pos, p, champ, implied):
    import blend_model as BM
    out = p.copy()
    for i in range(len(p)):
        if np.isnan(p[i]) or np.isnan(champ[i]):
            continue
        w = BM.lean_weight(None if np.isnan(implied[i]) else float(implied[i]), pos)
        out[i] = BM.lean(float(p[i]), None, float(champ[i]), None, w)[0]
    return out


def col(M, c):
    return M.X[:, M.ci[c]].astype(float)


# ------------------------------------------------------------------------------------------------ columns
def _flag_qd(M):
    return col(M, "a_rep_qd")


def _wind15(M):
    w = col(M, "wind")
    return np.where(np.isnan(w), np.nan, (w >= 15).astype(float))


CANDS = {
    # gap 1: listed Questionable/Doubtful (and expected to play: graded rows played)
    "qd_x": lambda M, lv: _flag_qd(M) * lv,
    "qdlim_x": lambda M, lv: _flag_qd(M) * col(M, "a_rep_lim") * lv,
    # gap 2: QB change
    "qbd_x": lambda M, lv: col(M, "qb_good_delta") * lv,
    "qsw_x": lambda M, lv: col(M, "q_swap") * lv,
    # gap 4: wind 15+ mph
    "w15_x": lambda M, lv: _wind15(M) * lv,
}


def cand_cols(M, pos, names):
    lv = col(M, LEVEL[pos])
    return np.column_stack([CANDS[n](M, lv) for n in names]).astype(np.float32) if names else None


# ------------------------------------------------------------------------------------------------ affected rows
def affected(M, name):
    if name == "listed_q":
        return np.nan_to_num(col(M, "a_rep_qd")) == 1
    if name == "qb_change":
        d = np.nan_to_num(col(M, "qb_good_delta"))
        a = (np.abs(d) >= 0.08) | (np.nan_to_num(col(M, "q_swap")) == 1)
        if "om_newqb" in M.ci:
            a |= np.nan_to_num(col(M, "om_newqb")) == 1
        return a
    if name == "wind":
        return np.nan_to_num(col(M, "wind")) >= 15
    if name == "home":
        return np.nan_to_num(col(M, "t_g_home")) == 1
    if name == "away":
        return np.nan_to_num(col(M, "t_g_home")) == 0
    if name == "any_gap":
        return affected(M, "listed_q") | affected(M, "qb_change") | affected(M, "wind")
    if name == "all":
        return np.ones(M.n, bool)
    raise KeyError(name)


# ------------------------------------------------------------------------------------------------ comparison
def base_mask(M, S, names=("ship", "champ")):
    k = M.graded & np.isin(M.season, T)
    for n in names:
        k &= ~np.isnan(S[n])
    return k


def top_n(M, p, n, k):
    out = np.zeros(M.n, bool)
    for s in T:
        for w in np.unique(M.week[k & (M.season == s)]):
            r = np.where(k & (M.season == s) & (M.week == w))[0]
            out[r[np.argsort(-np.nan_to_num(p[r], nan=-1e9))[:n]]] = True
    return out


def cmp(M, a, b, mask):
    return SC.compare(M, a, b, mask)


STARTERS = {"WR": 24, "RB": 12, "TE": 12}


def evaluate(M, pos, base, cand, k, targeted):
    full = cmp(M, base, cand, k)
    st = top_n(M, base, STARTERS[pos], k) | top_n(M, cand, STARTERS[pos], k)
    res = {"pooled": full, "targeted": cmp(M, base, cand, k & targeted),
           "targeted_st": cmp(M, base, cand, k & targeted & st)}
    for n in TOPS:
        u = top_n(M, base, n, k) | top_n(M, cand, n, k)
        res[f"top{n}"] = cmp(M, base, cand, u)
    s26 = full["seasons"].get(2026, {})
    z = lambda c: (c.get("z") or 0.0) if c.get("n") else 0.0  # noqa: E731
    res["two_se"] = bool(full.get("z") and full["z"] > 2 and full["pct"] >= 0.005 and full["won_or_tied"] >= 4
                         and s26.get("gain", -1) >= 0)
    res["sound"] = bool(full.get("z") is not None and full["z"] >= -1 and (s26.get("z") or 0) >= -1
                        and z(res["targeted"]) >= -1 and z(res["targeted_st"]) >= -1)
    return res


def fmt(c):
    if not c.get("n"):
        return "n 0"
    z = c.get("z")
    return f"{100 * c['pct']:+.2f}% (z {z:+.1f})" if z is not None else f"{100 * c['pct']:+.2f}%"


HEADER = ("| Candidate (vs base) | Pooled | Seasons won/tied | 2021 .. 2026 % | 2026 | Affected rows | "
          "Affected starters | Top 12 | Top 24 | 2-SE | Sound |\n|---|---|---|---|---|---|---|---|---|---|---|")


def row(name, r):
    f = r["pooled"]
    s26 = f["seasons"].get(2026, {})
    seas = " ".join(f"{100 * d['pct']:+.2f}" for d in f["seasons"].values())
    return (f"| {name} | {fmt(f)} | {f['won_or_tied']}/{len(f['seasons'])} | {seas} | "
            f"{100 * s26.get('pct', 0):+.2f}% (z {s26.get('z') or 0:+.1f}) | {fmt(r['targeted'])} "
            f"(n {r['targeted'].get('n', 0)}) | {fmt(r['targeted_st'])} (n {r['targeted_st'].get('n', 0)}) | "
            f"{fmt(r['top12'])} | {fmt(r['top24'])} | {'pass' if r['two_se'] else 'fail'} | "
            f"{'pass' if r['sound'] else 'fail'} |")


def ols_cl(X, y, cl):
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    e = y - X @ b
    _, inv = np.unique(cl, return_inverse=True)
    G = inv.max() + 1
    sc = np.zeros((G, X.shape[1]))
    np.add.at(sc, inv, X * e[:, None])
    B = np.linalg.pinv(X.T @ X)
    Vc = B @ (sc.T @ sc) @ B * G / max(G - 1, 1)
    return b, np.sqrt(np.maximum(np.diag(Vc), 0))


def leftover_given(M, number, expo, mask):
    """Slope of actual on the exposure given the number: (coef, z)."""
    m = mask & ~np.isnan(number) & ~np.isnan(expo)
    if m.sum() < 30 or np.nanstd(expo[m]) == 0:
        return float("nan"), float("nan")
    X = np.column_stack([np.ones(m.sum()), number[m], expo[m]])
    b, s = ols_cl(X, M.y[m], M.cluster[m])
    return float(b[2]), float(b[2] / s[2]) if s[2] > 0 else float("nan")
