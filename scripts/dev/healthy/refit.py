"""Healthy segments: L2 block refits of the registered candidates (offline; numpy). reports/research_healthy_segments.md.

    .cache/venv/bin/python scripts/dev/healthy/refit.py POS VARIANT [VARIANT ...]

Base per position = main's Blend design as blendfix2 refitted it (refit2.py, its 4-week schedule, the season's frozen
lambda): WR `combo_WR` (qd_x, qbd_x, qsw_x, w15_x; qd_x at lambda/100), TE `combo_TE2` (qd_x, w15_x at lambda/100),
RB `base` (no derived inputs). A variant adds the segment columns (.cache/healthy/cands_<POS>.json.gz, built by
scripts/research_healthy.py cands) to L2; M1 is not refitted, so a variant moves the served number by the recipe's
L2 weight x its L2 change (eval.py). VARIANTS were written into the report's registry before any was scored.
Writes .cache/healthy/refit_<POS>_<variant>.npz (L2).
"""
from __future__ import annotations

import gzip
import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for p in (ROOT / "scripts" / "dev" / "blendfix2",):
    sys.path.insert(0, str(p))

import common2 as C  # noqa: E402  (paths for bakeoff, train_blend)

SCRATCH = ROOT / ".cache" / "healthy"
BASE = {"WR": ("combo_WR", ["qd_x", "qbd_x", "qsw_x", "w15_x"], {"qd_x": 0.01}),
        "TE": ("combo_TE2", ["qd_x", "w15_x"], {"qd_x": 0.01, "w15_x": 0.01}),
        "RB": ("base", [], {})}
FREE = 0.01

# name -> (label mode, function of the candidate dict and the level)
NEW = {
    "hs_x": ("pit", lambda c, lv: c["lh"] * c["gap_h"] * lv),
    "hu_x": ("pit", lambda c, lv: (1 - c["lh"]) * c["gap_u"] * lv),
    "hs4_x": ("pit", lambda c, lv: c["lh"] * c["gap_h4"] * lv),
    "hsc_x": ("pit_carry", lambda c, lv: c["lh"] * c["gap_h"] * lv),
    "fl_x": ("pit", lambda c, lv: c["lh"] * c["gap_full"] * lv),
    "gap_h": ("pit", lambda c, lv: c["gap_h"]),
    "gap_u": ("pit", lambda c, lv: c["gap_u"]),
    "lh": ("pit", lambda c, lv: c["lh"]),
    "n_hurt8": ("pit", lambda c, lv: c["n_hurt8"]),
}

VARIANTS = {
    "H0_control": {},                                       # must reproduce blendfix2's base refit on the rows run
    "H1_hs": {"new": ["hs_x"]},                             # healthy-segment share gap x likely healthy x level
    "H2_hs_hu": {"new": ["hs_x", "hu_x"]},                  # + hurt-segment gap x listed hurt now x level
    "H3_raw": {"new": ["gap_h", "gap_u", "lh", "n_hurt8"]},  # the segment columns themselves, no product
    "H4_carry": {"new": ["hsc_x"]},                         # H1 on the "listing still active" label
    "H5_hs_free": {"new": ["hs_x"], "free": True},          # H1 at lambda/100
    "H6_hs4": {"new": ["hs4_x"]},                           # last 4 healthy games instead of the season's
    # registered 7 Dec before scoring, after the McConkey labels showed his best game was a listed one: the segment by
    # snap load (past games at 70%+ snaps; each known before the row's kickoff), BACKLOG's "next idea"
    "H7_full": {"new": ["fl_x"]},
}


def cand_matrix(M, pos, names):
    d = json.loads(gzip.decompress((SCRATCH / f"cands_{pos}.json.gz").read_bytes()))
    rows = [tuple(r) for r in d["rows"]]
    mine = list(zip(M.season.tolist(), M.week.tolist(), [str(p) for p in M.pid]))
    assert rows == mine, "candidate rows differ from the matrix"
    lv = C.col(M, C.LEVEL[pos])
    cols = []
    for n in names:
        mode, fn = NEW[n]
        cd = d["cands"][mode]
        keys = list(cd)
        cols.append(np.array([fn({k: cd[k][i] for k in keys}, lv[i]) for i in range(M.n)], float))
    return np.column_stack(cols).astype(np.float32)


def run(pos, variant, seasons=None):
    import data as D
    import engines as E
    import run as R
    import train_blend as TB
    v = VARIANTS[variant]
    SCRATCH.mkdir(parents=True, exist_ok=True)
    tag = "" if not seasons else "_" + "_".join(map(str, seasons))
    f = SCRATCH / f"refit_{pos}_{variant}{tag}.npz"
    if f.exists():
        print("exists", f)
        return
    I, M, S = C.load(pos)
    bname, bcols, bfree = BASE[pos]
    parts = [M.X]
    if bcols:
        parts.append(C.cand_cols(M, pos, bcols))
    if v.get("new"):
        parts.append(cand_matrix(M, pos, v["new"]))
    X2 = np.hstack(parts) if len(parts) > 1 else M.X
    mult = np.ones(X2.shape[1])
    nb = M.X.shape[1]
    for j, c in enumerate(bcols):
        mult[nb + j] = bfree.get(c, 1.0)
    if v.get("free"):
        mult[nb + len(bcols):] = FREE
    out = np.full(M.n, np.nan)
    for s in (seasons or C.T):
        lam = json.loads(TB.choose(I, "L2", s))["lam"]
        for fw, tw in R.blocks(M, s, "4w"):
            t0 = time.time()
            tr = M.before(s, fw)
            te = M.graded & (M.season == s) & np.isin(M.week, tw)
            if not te.any():
                continue
            wt = E.norm_w(D.ramp_weights(M.season[tr], M.week[tr], s))
            P = E.Prep(X2[tr], wt)
            pen = lam * mult[P.keep]
            pen = lam if np.all(pen == lam) else pen
            l2 = E.lad(P.Z, M.y[tr], wt, [pen], E.ridge(P.Z, M.y[tr], wt, [4.0 * pen]))[0]
            out[te] = np.maximum(E.lin(l2, P.apply(X2[te])), 0)
            print(pos, variant, s, fw, f"{time.time() - t0:.0f}s", flush=True)
    np.savez_compressed(f, L2=out)


if __name__ == "__main__":
    pos = sys.argv[1]
    seas = None
    names = []
    for a in sys.argv[2:]:
        if a.startswith("--seasons="):
            seas = [int(x) for x in a.split("=", 1)[1].split(",")]
        else:
            names.append(a)
    for vv in names:
        run(pos, vv, seas)
