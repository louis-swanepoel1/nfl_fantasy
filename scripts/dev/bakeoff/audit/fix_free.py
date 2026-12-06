"""Fix test (cause check): the effect's own columns unpenalised in L2 (offline; numpy).

    .cache/venv/bin/python scripts/dev/bakeoff/audit/fix_free.py WR rep_free qb_free

As lines/cand_refit.py's lines_free: L2 refitted on each season's 4-week blocks with the named columns' penalty at
1/100 of lambda; M1 is the lines job's base block refit (unchanged). Compared on identical rows and fits with the base
block refit (.cache/blend_lines/refit_<pos>_base.npz): E4 = (L2 + M1) / 2 + the walk-forward shift, and carried onto
the ship (ship + variant - base). Targeted rows: the effect's rows.
  rep_free  the report columns (effects.REP: listed status, practice, body part, a_nw_r_q / a_nw_r_lim)
  qb_free   the QB-change columns (qb_good_delta, q_swap; RB also qb_up, om_qbdown, om_newqb)
Writes .cache/blend/audit/free_<pos>_<variant>.npz.
"""
from __future__ import annotations

import json
import sys
import time

import numpy as np

import acommon as A
import aadopt as AD
import effects as EF

COLS = {"rep_free": tuple(EF.REP), "qb_free": ("qb_good_delta", "q_swap", "qb_up", "om_qbdown", "om_newqb")}
TARGET = {"rep_free": ("listed_q", "limited"), "qb_free": ("qb_change",)}


def run(pos, variant):
    import train_blend as TB
    import data as D
    import engines as E
    import run as R
    import champcheck as CC
    I, M, S = A.load(pos)
    f = A.OUT / f"free_{pos}_{variant}.npz"
    if not f.exists():
        mult = np.array([0.01 if c in COLS[variant] else 1.0 for c in M.cols])
        out = np.full(M.n, np.nan)
        for s in A.T:
            lam = json.loads(TB.choose(I, "L2", s))["lam"]
            for fw, tw in R.blocks(M, s, "4w"):
                t0 = time.time()
                tr = M.before(s, fw)
                te = M.graded & (M.season == s) & np.isin(M.week, tw)
                if not te.any():
                    continue
                wt = E.norm_w(D.ramp_weights(M.season[tr], M.week[tr], s))
                P = E.Prep(M.X[tr], wt)
                pen = lam * mult[P.keep]
                l2 = E.lad(P.Z, M.y[tr], wt, [pen], E.ridge(P.Z, M.y[tr], wt, [4.0 * pen]))[0]
                out[te] = np.maximum(E.lin(l2, P.apply(M.X[te].astype(np.float64))), 0)
                print(pos, variant, s, fw, f"{time.time() - t0:.0f}s", flush=True)
        np.savez_compressed(f, L2=out)
    L2v = np.load(f)["L2"]
    b = np.load(A.LC.CACHE / f"refit_{pos}_base.npz")
    base = CC.shift(M, 0.5 * (b["L2"] + b["M1"]))
    cand = CC.shift(M, 0.5 * (L2v + b["M1"]))
    V, _ = I.legacy()
    F = A.Frame(M, V)
    k = A.base_mask(M, S, ["ship"]) & ~np.isnan(base) & ~np.isnan(cand)
    tg = np.zeros(M.n, bool)
    for nm in TARGET[variant]:
        tg |= EF.BY[nm]["aff"](F)
    carried = np.maximum(S["ship"] + (cand - base), 0)
    print(f"\n### {pos}: {variant} (L2 with {', '.join(c for c in COLS[variant] if c in M.ci)} at lambda/100)\n")
    print(AD.header(pos))
    print(AD.row("control (base refit vs itself)", AD.evaluate(M, pos, base, base, k, tg), pos))
    print(AD.row(f"{variant} vs base refit", AD.evaluate(M, pos, base, cand, k, tg), pos))
    print(AD.row(f"ship + ({variant} - base) vs ship", AD.evaluate(M, pos, S["ship"], carried, k, tg), pos))
    for nm in TARGET[variant]:
        aff = EF.BY[nm]["aff"](F) & k
        d_b = float(np.mean((0.5 * (L2v + b["M1"]) - 0.5 * (b["L2"] + b["M1"]))[aff]))
        print(f"- {nm}: mean move of E4 on its rows {d_b:+.3f} points")


if __name__ == "__main__":
    for v in sys.argv[2:]:
        run(sys.argv[1], v)
