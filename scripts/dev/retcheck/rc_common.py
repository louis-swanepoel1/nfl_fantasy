"""Return lean, independent full check: shared loaders (offline; numpy). reports/return_lean_full_check.md.

Run from a PRIVATE tree (RC_ROOT: a checkout with its own .cache; train_blend writes its rank file under
ROOT/.cache/blend/ranks, so never point this at a checkout whose .cache is the shared one):

    RC_ROOT=<tree> RC_MAT=<folder of mat_WR.npz, rebuilt> RC_WF=<blend-train's wf folder> LEDGER_DIR=<ledger copy>

Nothing here is taken from scripts/dev/returnpts (the build under review): the lean is recomputed in numpy from the
constants written out below and only then compared with the live functions (blend_model.lean_weight_for, lean).
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_k, "1")

import numpy as np  # noqa: E402

ROOT = Path(os.environ["RC_ROOT"]).resolve() if os.environ.get("RC_ROOT") else Path(__file__).resolve().parents[3]
BAKE = ROOT / "scripts" / "dev" / "bakeoff"
for p in (ROOT / "scripts", ROOT / "scripts" / "dev", BAKE, BAKE / "ranks", BAKE / "lines", BAKE / "audit",
          ROOT / "scripts" / "dev" / "blendfix2", ROOT / "scripts" / "dev" / "lpts"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

T = list(range(2021, 2027))
# The lean's constants, written out (not imported), so a drift in blend_model shows up as a mismatch.
LINE = dict(centre=22.0, dead=3.0, span=9.0, top=0.5)
QB_W, QB_DELTA = 0.5, 0.08
RET_W, RET_FULL = 0.5, 40.0 / 15.0
STARTERS = {"WR": 24, "RB": 12, "TE": 12}


def dirs():
    mat, wf = os.environ.get("RC_MAT"), os.environ.get("RC_WF")
    if not mat or not wf:
        raise SystemExit("set RC_MAT and RC_WF")
    if (ROOT / ".cache").is_symlink():
        raise SystemExit(f"{ROOT}/.cache is a symlink: run from a private tree (RC_ROOT)")
    return mat, wf


class Rows:
    """One position's rebuilt matrix with the walk-forward series of the training branch."""

    def __init__(self, pos):
        import train_blend as TB
        mat, wf = dirs()
        self.pos = pos
        self.I = I = TB.Inputs(pos, root=mat, wf_dir=wf)
        self.M = M = I.M
        S = TB.stored_numbers(I)
        self.S = {k: np.asarray(v, float) for k, v in S.items()}
        self.raw = self.S["ship"]                  # the unleaned shipped number (rank recipe where a fresh rank)
        self.champ = self.S["champ"]               # the rebuilt matrix's champion column
        self.later = self.S["later"]               # the rank-free recipe (next week's and later weeks')
        self.has = np.asarray(I.served_rank(), bool) if pos in ("WR", "RB", "TE") else np.zeros(M.n, bool)
        leg = list(M.legacy)
        self.leg = lambda c: M.L[:, leg.index(c)].astype(float) if c in leg else np.full(M.n, np.nan)
        self._rowc = None
        self.col = lambda c: (M.X[:, M.ci[c]].astype(float) if c in M.ci else self.leg(c) if c in leg else self.rowcache(c))
        self.implied = self.leg("implied")
        self.om_ret = self.col("om_ret")           # WR: the matrix's legacy block; RB, TE: the champion's row cache
        self.k = M.graded & np.isin(M.season, T) & ~np.isnan(self.raw) & ~np.isnan(self.champ)

    def rowcache(self, c):
        """A field of the champion's rebuilt rows (ROOT/.cache/own_model_rows.json.gz, written by setup_champ from raw
        data) that the matrix's legacy block does not carry, joined on (season, week, the store's player key: champ.Champion.keyed)."""
        import gzip
        import json
        if self._rowc is None:
            d = json.loads(gzip.decompress((ROOT / ".cache" / "own_model_rows.json.gz").read_bytes()))
            if str(ROOT / "scripts" / "fsg") not in sys.path:
                sys.path.insert(0, str(ROOT / "scripts" / "fsg"))
            import champ as CH
            rows = CH.Champion().keyed([dict(r) for r in d["rows"] if r.get("pos") in ("QB", "RB", "WR", "TE")])   # the store's key rule
            self._rowc = {(int(r["season"]), int(r["week"]), str(r["pid"])): r for r in rows if r.get("pos") == self.pos}
        M = self.M
        out = np.full(M.n, np.nan)
        for i, key in enumerate(zip(M.season.tolist(), M.week.tolist(), M.pid.tolist())):
            r = self._rowc.get((int(key[0]), int(key[1]), str(key[2])))
            v = None if r is None else r.get(c)
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                out[i] = float(v)
        return out

    # ---------------------------------------------------------------- the lean, recomputed
    def w_line(self):
        v = self.implied
        t = (np.abs(v - LINE["centre"]) - LINE["dead"]) / LINE["span"]
        return np.where(np.isnan(v), 0.0, LINE["top"] * np.clip(t, 0.0, 1.0))

    def qb_change(self):
        d = np.nan_to_num(self.col("qb_good_delta"))
        return (np.abs(d) >= QB_DELTA) | (np.nan_to_num(self.col("q_swap")) == 1) | (np.nan_to_num(self.col("om_newqb")) == 1)

    def w_other(self, qb=True):
        w = self.w_line()
        if qb and self.pos in ("WR", "TE"):
            w = np.maximum(w, np.where(self.qb_change(), QB_W, 0.0))
        return w

    def w_ret(self, weight=RET_W, full=RET_FULL):
        v = self.om_ret
        return np.where(np.isnan(v) | (v <= 0), 0.0, weight * np.minimum(np.nan_to_num(v) / full, 1.0))

    @staticmethod
    def lean(raw, champ, w):
        return np.maximum((1.0 - w) * raw + w * champ, 0.0)

    def served(self, on, raw=None, weight=RET_W, full=RET_FULL):
        raw = self.raw if raw is None else raw
        w = self.w_other()
        if on:
            w = np.maximum(w, self.w_ret(weight, full))
        return np.where(w > 0, self.lean(raw, self.champ, w), raw), w

    def live_served(self, on, raw=None):
        """The same number through the live functions (blend_model.lean_weight_for / lean), row by row."""
        import blend_model as BM
        raw = self.raw if raw is None else raw
        keep = BM.RET_LEAN_POS
        BM.RET_LEAN_POS = (self.pos,) if on else ()
        try:
            cols = {c: self.col(c) for c in tuple(BM.QB_LEAN_COLS) + (BM.RET_LEAN_COL,)}
            out, w = raw.copy(), np.zeros(self.M.n)
            for i in range(self.M.n):
                if np.isnan(raw[i]) or np.isnan(self.champ[i]):
                    continue
                r = {c: (None if np.isnan(v[i]) else float(v[i])) for c, v in cols.items()}
                imp = None if np.isnan(self.implied[i]) else float(self.implied[i])
                w[i] = BM.lean_weight_for(imp, self.pos, r)
                out[i] = BM.lean(float(raw[i]), None, float(self.champ[i]), None, w[i])[0]
            return out, w
        finally:
            BM.RET_LEAN_POS = keep

    # ---------------------------------------------------------------- subsets
    def top_n(self, p, n, k=None):
        M, k = self.M, self.k if k is None else k
        out = np.zeros(M.n, bool)
        for s in T:
            for w in np.unique(M.week[k & (M.season == s)]):
                r = np.where(k & (M.season == s) & (M.week == w))[0]
                out[r[np.argsort(-np.nan_to_num(p[r], nan=-1e9))[:n]]] = True
        return out

    def events(self):
        """own_views.events on each row's point-in-time fields (the champion's legacy block, the store's QB delta)."""
        import own_views as OV
        need = ("om_newqb", "om_qchg", "qb_good_delta", "om_mate_out", "om_back", "om_newteam")
        cols = {c: self.col(c) for c in need}
        missing = [c for c in need if np.all(np.isnan(cols[c]))]
        out = {e: np.zeros(self.M.n, bool) for e in OV.EVENTS}
        for i in range(self.M.n):
            ev = OV.events({c: (None if np.isnan(v[i]) else float(v[i])) for c, v in cols.items()})
            for e, b in ev.items():
                out[e][i] = b
        return out, missing


# -------------------------------------------------------------------- scoring
def cluster_se(d, cl):
    """Mean and its SE with whole team-games resampled as units (written here, not imported)."""
    n = len(d)
    if n == 0:
        return 0.0, None
    m = float(np.mean(d))
    u, inv = np.unique(cl, return_inverse=True)
    if len(u) < 2:
        return m, None
    s = np.zeros(len(u))
    np.add.at(s, inv, d - m)
    return m, float(np.sqrt(len(u) / (len(u) - 1.0) * np.sum(s ** 2)) / n)


def paired(err_a, err_b, season, cl):
    """Gain of b over a (+ = b better) from absolute errors: per season, and pooled with seasons at equal weight."""
    per = {}
    for s in sorted(set(int(x) for x in season)):
        k = season == s
        g, se = cluster_se(err_a[k] - err_b[k], cl[k])
        ma = float(err_a[k].mean())
        per[s] = {"n": int(k.sum()), "gain": g, "se": se, "mae_a": ma, "mae_b": float(err_b[k].mean()),
                  "pct": g / ma if ma else 0.0, "z": (g / se if se else (0.0 if g == 0 else None))}
    if not per:
        return {"n": 0}
    kk = len(per)
    gain = sum(v["gain"] for v in per.values()) / kk
    ma = sum(v["mae_a"] for v in per.values()) / kk
    mb = sum(v["mae_b"] for v in per.values()) / kk
    ses = [v["se"] for v in per.values()]
    se = None if any(x is None for x in ses) else float(np.sqrt(sum(x * x for x in ses)) / kk)
    return {"n": sum(v["n"] for v in per.values()), "gain": gain, "se": se,
            "z": (gain / se if se else (0.0 if gain == 0 else None)), "pct": gain / ma if ma else 0.0,
            "mae_a": ma, "mae_b": mb,
            "won_or_tied": sum(1 for v in per.values() if v["gain"] == 0 or (v["z"] is not None and v["z"] >= -1.0)),
            "seasons": per}


def cmp(R, a, b, mask=None):
    M = R.M
    k = M.graded & ~np.isnan(a) & ~np.isnan(b) & np.isin(M.season, T)
    if mask is not None:
        k = k & mask
    if not k.any():
        return {"n": 0}
    return paired(np.abs(a[k] - M.y[k]), np.abs(b[k] - M.y[k]), M.season[k], M.cluster[k])


def fmt(c, n=False):
    if not c.get("n"):
        return "n 0"
    z = c.get("z")
    s = f"{100 * c['pct']:+.2f}%" + (f" (z {z:+.1f})" if z is not None else "")
    return s + (f", n {c['n']}" if n else "")


def seasons(c):
    return " ".join(f"{100 * c['seasons'][s]['pct']:+.2f}" if s in c.get("seasons", {}) else "." for s in T)


def verdicts(full, targeted, extra=()):
    """(2-SE path, sound path) as CLAUDE.md writes them."""
    s26 = full["seasons"].get(2026, {})
    z = lambda c: (c.get("z") or 0.0) if c.get("n") else 0.0  # noqa: E731
    two = bool(full.get("z") is not None and full["z"] > 2 and full["pct"] >= 0.005 and full["won_or_tied"] >= 4
               and s26.get("gain", -1) >= 0)
    sound = bool(full.get("z") is not None and full["z"] >= -1 and (s26.get("z") or 0) >= -1 and z(targeted) >= -1
                 and all(z(e) >= -1 for e in extra))
    return two, sound
