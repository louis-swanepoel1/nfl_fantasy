"""Recency research: shared helpers (offline; numpy). reports/research_recency_weight.md.

Role primitives come from dump_roles.py (.cache/recency/roles.json.gz): per skill row the served role window, this
season's healthy games and the volume model's multipliers, so a share under any season-vs-recent weight, and the
volume model's points with it, are exact recomputations (dump_roles.py --check: 0.000000 points off the model).

  recent   the served window: the last 4 healthy games weighted 4-3-2-1 (a noisy game x 0.5; last season's games
           fill a thin window x 0.5)
  season   this season's healthy games, equal weights (a noisy game x 0.5)
  served   WR/TE target share = 0.25 recent + 0.75 season (model.SEASON_SHARE_BLEND); every carry share and an RB's
           target share = recent alone
"""
from __future__ import annotations

import gzip
import json
import os
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for p in (ROOT / "scripts",):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

WORK = Path(os.environ.get("RECENCY_OUT") or ROOT / ".cache" / "recency")   # a scratch folder when .cache is shared
SKILL = ("RB", "WR", "TE")
LIVE_BLEND = {"WR": 0.75, "TE": 0.75, "RB": 0.0}     # season weight in the target share as served
BLENDS = (0.0, 0.25, 0.4, 0.5, 0.6, 0.75, 1.0)        # season weight grid
HLS = (1, 2, 3, 4, 6, 8)
MIN_SEASON = 4                                        # a half-life or window variant needs this many season games


def load_roles():
    d = json.loads(gzip.decompress((WORK / "roles.json.gz").read_bytes()))
    return {int(k): v for k, v in d.items()}


def wmean(vals, wts):
    tw = sum(wts)
    return sum(v * w for v, w in zip(vals, wts)) / tw if tw else None


def parts(e):
    """(recent target share, recent carry share, season target share, season carry share, season games)."""
    win, sea = e["win"], e["sea"]
    wt = [g[2] for g in win]
    R, Rc = wmean([g[0] for g in win], wt), wmean([g[1] for g in win], wt)
    if sea:
        nw = [g[2] for g in sea]
        S, Sc = wmean([g[0] for g in sea], nw), wmean([g[1] for g in sea], nw)
    else:
        S = Sc = None
    return R, Rc, S, Sc, len(sea)


def ew(e, hl, k):
    """This season's healthy games, weight noise x 0.5 ** (games back / hl); k 0 targets, 1 carries."""
    sea = e["sea"]
    return wmean([g[k] for g in sea], [g[2] * 0.5 ** (i / hl) for i, g in enumerate(sea)])


def lastn(e, n, k):
    """The last n healthy games of this season, equal weights (noise weights kept)."""
    sea = e["sea"][:n]
    return wmean([g[k] for g in sea], [g[2] for g in sea])


def served(e, pos):
    """The served (target share, carry share), recomputed: must equal the dump's to rounding."""
    R, Rc, S, Sc, n = parts(e)
    b = LIVE_BLEND.get(e.get("rpos"), 0.0)       # model.role blends by nflverse's position, not the row's
    return ((1 - b) * R + b * S if (n and b > 0) else R), Rc


def shares(e, pos, spec):
    """(target share, carry share) under a variant. spec:
      ("blend", b)            target share (1-b) recent + b season; carries as served
      ("blend_tc", b)         targets and carries both
      ("hl", h) / ("hl_tc", h)   EW half-life h over the season's games (MIN_SEASON games, else served)
      ("last", n) / ("last_tc", n)  the last n season games
      ("gate", b, m) / ("gate_tc", b, m)   the window alone until m healthy season games, then (1-b) recent + b season
      ("mix", b, kind, x)     (1-b) x [recent defined by kind/x: "hl" or "last"] + b x season, targets
      ("mix_tc", b, kind, x)  ... targets and carries
      ("wn", w, N) / ("wn_tc", w, N)   w x [the role window at N healthy games, weights N..1] + (1-w) x season
                              (reports/research_share_split.md; served: WR/TE targets w 0.25, N 4; RB w 1, N 4)
    """
    R, Rc, S, Sc, n = parts(e)
    ts, cs = served(e, pos)
    kind = spec[0]
    tc = kind.endswith("_tc")
    kind = kind[:-3] if tc else kind
    if kind == "wn":                    # share-split research: w x (window of N games, weights N..1) + (1-w) x season
        w, N = spec[1], spec[2]
        win = e["win"] if N == 4 else e[f"win{N}"]
        wt = [g[2] for g in win]
        RN, RcN = wmean([g[0] for g in win], wt), wmean([g[1] for g in win], wt)
        if RN is None:
            return ts, cs
        ts = w * RN + (1 - w) * S if n else RN
        if tc:
            cs = w * RcN + (1 - w) * Sc if n else RcN
        return ts, cs
    if kind == "blend":
        b = spec[1]
        if n:
            ts = (1 - b) * R + b * S
            if tc:
                cs = (1 - b) * Rc + b * Sc
        return ts, cs
    if kind == "gate":                  # the season weight only from spec[2] healthy season games; before: the window
        b, m = spec[1], spec[2]
        ts = (1 - b) * R + b * S if n >= m else R
        if tc:
            cs = (1 - b) * Rc + b * Sc if n >= m else Rc
        return ts, cs
    if n < MIN_SEASON:
        return ts, cs
    f = {"hl": ew, "last": lastn}
    if kind in f:
        ts = f[kind](e, spec[1], 0)
        if tc:
            cs = f[kind](e, spec[1], 1)
        return ts, cs
    if kind == "mix":
        b, k2, x = spec[1], spec[2], spec[3]
        ts = (1 - b) * f[k2](e, x, 0) + b * S
        if tc:
            cs = (1 - b) * f[k2](e, x, 1) + b * Sc
        return ts, cs
    raise ValueError(spec)


def dvol(e, pos, ts, cs):
    """Change in the volume model's points for shares (ts, cs) against the served ones."""
    t0, c0 = served(e, pos)
    return (ts - t0) * e["T"] * e["mf"] * e["ppt"] + (cs - c0) * e["C"] * e["ppc"]


def vol_column(rows, roles, base_vol, spec_of):
    """The `vol` column under spec_of(pos) -> spec or None (None: as served)."""
    out = base_vol.copy()
    for i, e in roles.items():
        pos = rows[i]["pos"]
        spec = spec_of(pos)
        if spec is None or np.isnan(out[i]):
            continue
        ts, cs = shares(e, pos, spec)
        out[i] = out[i] + dvol(e, pos, ts, cs)
    return out
