#!/usr/bin/env python3
"""Redo R1: the serve-time path as vectors, and the derivation engine (offline research; numpy).
reports/redo_r1_blend_leans.md, reports/derivation_protocol.md. Used by scripts/dev/redo_r1/score.py.

This week's served number as blend_model.Blend.from_members orders it: the recipe's unshifted number + its
walk-forward shift -> the lean toward the Base model (line lean, QB-change lean) -> triggered recency -> the
high-line lift (RB, TE). Every constant here is applied after the members are fitted, so nothing is refitted.
"""
from __future__ import annotations

import math
import os
import sys
from pathlib import Path

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_k, "1")
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parents[1]
ROOT = SCRIPTS.parent
BAKE = SCRIPTS / "dev" / "bakeoff"
for p in (SCRIPTS, SCRIPTS / "dev", SCRIPTS / "dev" / "stage3", BAKE, BAKE / "ranks", BAKE / "lines", BAKE / "audit",
          SCRIPTS / "dev" / "blendfix2"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import blend_model as BM  # noqa: E402
import lean as L3  # noqa: E402  (Stage 3's compare / pick_right)

POSS = ("RB", "WR", "TE")
SEASONS = L3.SEASONS
TEST = SEASONS[1:]
TYPES = ("return", "mate", "team", "caller", "jump")
# lean params: (base share b, max below the centre, max above the centre, centre, dead, span)
L_TODAY = (0.0, BM.LEAN_MAX, BM.LEAN_MAX, BM.LEAN_CENTRE, BM.LEAN_DEAD, BM.LEAN_SPAN)
Q_TODAY = (BM.QB_LEAN_DELTA, BM.QB_LEAN_W)
T_TODAY = 0.10
H_TODAY = ("step", BM.HI_LINE_IMPLIED)
MIN_CELL = 300
NBOOT = 400


def load(out):
    Fs = {}
    for pos in POSS:
        F = dict(np.load(Path(out) / f"r1_{pos}.npz", allow_pickle=False))
        F["pos"] = pos
        F["order"] = F["season"] * 100 + F["week"]
        F["cl"] = np.array([f"{s}-{w}-{t}" for s, w, t in zip(F["season"], F["week"], F["team"])])
        d = F["q_qb_good_delta"]
        F["qd"] = np.where(np.isnan(d), 0.0, np.abs(d))
        F["swap"] = (F["q_q_swap"] == 1.0) | (F["q_om_newqb"] == 1.0)
        F["tother"] = np.any([F[f"t_{t}"] for t in TYPES], axis=0)
        st = np.zeros(len(F["y"]), bool)
        for o in np.unique(F["order"]):
            ix = np.where(F["order"] == o)[0]
            st[ix[np.lexsort((F["pid"][ix], -F["ref"][ix]))][:24]] = True
        F["starter"] = st
        F["_g"] = {}
        Fs[pos] = F
    return Fs


def qbflag(F, delta):
    return F["swap"] | (F["qd"] >= delta)


def lean_w(F, lp=L_TODAY, qb=Q_TODAY):
    b, mlo, mhi, c, d, sp = lp
    imp = F["implied"]
    t = np.clip((np.abs(imp - c) - d) / sp, 0.0, 1.0)
    w = np.where(np.isnan(imp), b, np.clip(b + np.where(imp >= c, mhi, mlo) * t, 0.0, 1.0))
    if F["pos"] in BM.QB_LEAN_POS:
        w = np.where(qbflag(F, qb[0]), np.maximum(w, qb[1]), w)
    return w


def leaned(F, lp=L_TODAY, qb=Q_TODAY):
    raw = np.maximum(F["u"] + F["shift"], 0.0)
    w = lean_w(F, lp, qb)
    return np.where(w > 0, np.maximum((1.0 - w) * raw + w * F["champ"], 0.0), raw)


def trig_factor(F, tw=T_TODAY, delta=Q_TODAY[0]):
    """blend_model.trigger_recent's factor (1.0: nothing changes). tw: one weight, or a per-row vector."""
    r = F["ratio"]
    fire = (F["tother"] | qbflag(F, delta)) & ~np.isnan(r) & (r != 1.0)
    tw = np.broadcast_to(np.asarray(tw, float), r.shape)
    return np.where(fire & (tw != 0), 1.0 + tw * (np.nan_to_num(r, nan=1.0) - 1.0), 1.0)


def _wmedian(x, wt):
    o = np.argsort(x, kind="stable")
    c = np.cumsum(wt[o])
    return float(x[o][np.searchsorted(c, 0.5 * c[-1])])


SLOPES = np.arange(0.0, 0.0601, 0.0025)


def hi_g(F, hi=H_TODAY, min_rows=None, clip=None):
    """Per row, the walk-forward lift (a fraction) under `hi`, learned on the frame's earlier rows as
    train_blend.hi_line_g learns it (today's leaned number, rows served 1+, 100+ rows a side, +-0.3):
      ("step", T)  g on rows implied T+ (today's form);
      ("prop", T)  the same g spread in proportion to implied - T (served-weighted mean lift = g);
      ("fit", T)   slope s x (implied - T), s the walk-forward least-absolute-error slope on earlier T+ rows;
      ("off",)     no lift."""
    min_rows = BM.HI_LINE_MIN_ROWS if min_rows is None else min_rows
    clip = BM.HI_LINE_CLIP if clip is None else clip
    key = (hi, min_rows, clip)
    if key in F["_g"]:
        return F["_g"][key]
    n = len(F["y"])
    out = np.zeros(n)
    if hi[0] == "off" or F["pos"] not in BM.HI_LINE_POS:
        F["_g"][key] = out
        return out
    kind, T = hi
    pre = leaned(F)
    imp = F["implied"]
    ok = (pre >= 1.0) & ~np.isnan(imp)
    ratio = F["y"] / np.maximum(pre, 1.0) - 1.0
    ev = imp >= T
    exc = np.where(ev, imp - T, 0.0)
    for o in np.unique(F["order"]):
        past = ok & (F["order"] < o)
        pe, po = past & ev, past & ~ev
        if pe.sum() < min_rows or po.sum() < min_rows:
            continue
        cur = (F["order"] == o) & ev & ~np.isnan(imp)
        if kind == "fit":
            e = np.abs(F["y"][pe][None, :] - pre[pe][None, :] * (1.0 + np.clip(SLOPES[:, None] * exc[pe][None, :], 0, clip)))
            s = float(SLOPES[int(np.argmin(e.sum(axis=1)))])
            out[cur] = np.clip(s * exc[cur], -clip, clip)
            continue
        g = float(np.clip(round(_wmedian(ratio[pe], pre[pe]) - _wmedian(ratio[po], pre[po]), 6), -clip, clip))
        if kind == "step":
            out[cur] = g
        else:
            mean_exc = float((exc[pe] * pre[pe]).sum() / pre[pe].sum())
            out[cur] = np.clip(g * exc[cur] / mean_exc, -clip, clip) if mean_exc > 0 else 0.0
    F["_g"][key] = out
    return out


def served(F, lp=L_TODAY, qb=Q_TODAY, tw=T_TODAY, hi=H_TODAY, hi_kw=None):
    m = leaned(F, lp, qb)
    f = trig_factor(F, tw, qb[0])
    m = np.where(f != 1.0, np.maximum(m * f, 0.0), m)
    if F["pos"] in BM.HI_LINE_POS:
        g = hi_g(F, hi, **(hi_kw or {}))
        m = np.where(g != 0, np.maximum(m * (1.0 + g), 0.0), m)
    return m


def tosub(c):
    return None if c is None else {"gain": c["gain"], "se": c["se"], "z": c["z"], "n": c["n"], "pct": c["pct"]}


class Study:
    """One constant on one set of rows. parts: [(F, fn)] with fn(F, value) -> served vector; grid[0] is today's."""

    def __init__(self, parts, grid, today):
        self.grid = [today] + [v for v in grid if v != today]
        self.today = today
        self.Fs = [F for F, _ in parts]
        cat = lambda k: np.concatenate([F[k] for F in self.Fs])  # noqa: E731
        self.y, self.season, self.cl = cat("y"), cat("season"), cat("cl")
        self.N = np.array([np.concatenate([fn(F, v) for F, fn in parts]) for v in self.grid])
        self.E = np.abs(self.N - self.y[None, :])
        self.n = len(self.y)
        self.all = np.ones(self.n, bool)

    def mask(self, key):
        return np.concatenate([F[key] if isinstance(key, str) else key(F) for F in self.Fs])

    def idx(self, v):
        return self.grid.index(v)

    def cmp(self, num, mask=None, base=None):
        return L3.compare(self.y, self.N[0] if base is None else base, num, self.season, self.cl, mask)

    def _wt(self, mask):
        wt = np.zeros(self.n)
        ss = [s for s in SEASONS if (mask & (self.season == s)).any()]
        for s in ss:
            k = mask & (self.season == s)
            wt[k] = 1.0 / (k.sum() * len(ss))
        return wt

    def mae(self, mask=None, cand=None):
        """Season-equal MAE of every candidate grid value on the masked rows."""
        mask = self.all if mask is None else mask
        cand = range(len(self.grid)) if cand is None else cand
        wt = self._wt(mask)
        return np.array([(self.E[i] * wt).sum() for i in cand])

    def pick(self, before, mask=None, cand=None):
        """The candidate with the lowest summed absolute error on the masked rows of seasons before `before`
        (a tie goes to today's, then grid order)."""
        mask = self.all if mask is None else mask
        cand = list(range(len(self.grid))) if cand is None else list(cand)
        k = mask & (self.season < before)
        tot = self.E[cand][:, k].sum(axis=1)
        if 0 in cand and tot[cand.index(0)] <= tot.min() + 1e-9:
            return 0
        return cand[int(np.argmin(tot))]

    def nested(self, mask=None, cand=None):
        picks = {s: self.pick(s, mask, cand) for s in TEST}
        num = self.N[0].copy()
        for s, i in picks.items():
            k = self.season == s
            num[k] = self.N[i][k]
        return picks, num

    def boot(self, mask=None, cand=None, seed=7):
        """Bootstrap of the optimum over team-games: the index (into cand) of the best value in each draw."""
        mask = self.all if mask is None else mask
        cand = list(range(len(self.grid))) if cand is None else list(cand)
        wt = self._wt(mask)
        u, inv = np.unique(self.cl, return_inverse=True)
        S = np.array([np.bincount(inv, weights=self.E[i] * wt, minlength=len(u)) for i in cand])
        rng = np.random.default_rng(seed)
        draws = rng.integers(0, len(u), size=(NBOOT, len(u)))
        cnt = np.array([np.bincount(d, minlength=len(u)) for d in draws]).astype(float)
        return np.argmin(cnt @ S.T, axis=1)

    def plateau(self, mask=None, cand=None):
        """Candidates within 1 SE (paired, clustered) of the best pooled value on the masked rows."""
        mask = self.all if mask is None else mask
        cand = list(range(len(self.grid))) if cand is None else list(cand)
        m = self.mae(mask, cand)
        b = cand[int(np.argmin(m))]
        keep = []
        for i in cand:
            c = L3.compare(self.y, self.N[i], self.N[b], self.season, self.cl, mask)
            if i == b or c is None or c["gain"] <= c["se"]:
                keep.append(i)
        return b, keep

    def verdict(self, num, sound, entry=None, mask=None):
        import protocol as P
        moved = np.abs(num - self.N[0]) > 1e-12
        if mask is not None:
            moved &= mask
        c = self.cmp(num, mask)
        t = self.cmp(num, moved) if moved.any() else None
        kw = {} if entry is None else {"registry_entry": entry}
        vd = P.verdict(c["per"], subset=tosub(t), sound=sound, **kw)
        return c, t, vd


def z(c):
    return 0.0 if c is None or c["z"] is None else c["z"]


def cell(c):
    return "n/a" if c is None else f"{100 * c['pct']:+.3f}% (z {z(c):+.1f})"


def y26(c):
    d = (c or {}).get("per", {}).get(2026)
    return "n/a" if not d else f"{100 * d['pct']:+.3f}% (z {(d['z'] or 0):+.1f})"


def seas(c):
    return " ".join(f"{100 * c['per'][s]['pct']:+.2f}" if s in c["per"] else "n/a" for s in SEASONS)


def interval(vals):
    lo, hi = np.percentile(vals, [2.5, 97.5])
    return float(lo), float(hi)


def interaction(st, ma, mb, cand, val):
    """Cell A's optimum minus cell B's, over the same team-game draws: (difference, sd, z)."""
    cand = list(cand)
    a, b = st.boot(ma, cand), st.boot(mb, cand)
    va = np.array([val(st.grid[cand[i]]) for i in a])
    vb = np.array([val(st.grid[cand[i]]) for i in b])
    oa = val(st.grid[cand[int(np.argmin(st.mae(ma, cand)))]])
    ob = val(st.grid[cand[int(np.argmin(st.mae(mb, cand)))]])
    sd = float(np.std(va - vb))
    return oa - ob, sd, ((oa - ob) / sd if sd else 0.0)
