#!/usr/bin/env python3
"""base.py OUT.npz: the Base WR model walked forward 2021-26 (own_model_eval.walk, weekly refits) as it is, with
starters' rows weighted and without its red-zone inputs (reports/research_wr_fit_tests.md). Offline, numpy.
RZW_OUT must hold research_rz_weight's pw.json (the heavy red-zone users' column)."""
import sys

import numpy as np

import common as C
import calibrate as CAL  # noqa: E402
import own_model as OM  # noqa: E402
import own_model_eval as E  # noqa: E402
import research_rz_weight as R  # noqa: E402

POS = "WR"


def top_of_week(D, num, n=C.TOP):
    m = np.zeros(D.n, bool)
    ok = (D.pos == POS) & ~np.isnan(num)
    sw = D.season * 100 + D.week
    for k in np.unique(sw[ok]):
        ix = np.where(ok & (sw == k))[0]
        m[ix[np.argsort(-num[ix], kind="stable")[:n]]] = True
    return m


if __name__ == "__main__":
    rows, st = R.load_rows()
    D = CAL.Data(rows, CAL.opponents())
    cols = E.Cols(D)
    feats = list(OM.FEATURES[POS])
    walk = lambda names: E.walk(D, cols, lambda p: names if p == POS else None, positions=(POS,))  # noqa: E731
    res = {"control": walk(feats)}
    res["control2"] = walk(list(feats))
    print("control walked twice: max |difference|", float(np.nanmax(np.abs(res["control"] - res["control2"]))), flush=True)
    for name, drops in (("drop_rz_gl", ("rz", "gl")), ("drop_rz", ("rz",)), ("drop_gl", ("gl",))):
        res[name] = walk([n for n in feats if n not in drops])
        print(name, "walked", flush=True)
    top = top_of_week(D, res["control"])
    orig = E.ramp_weights
    for name, w in C.WEIGHTS.items():
        rw = np.where(top, w, 1.0)
        E.ramp_weights = lambda D_, idx, cur, rw=rw: orig(D_, idx, cur) * rw[idx]
        res["base_" + name] = walk(feats)
        print("base_" + name, "walked", flush=True)
    E.ramp_weights = orig
    k = D.graded & (D.pos == POS) & ~np.isnan(res["control"])
    out = {n: v[k] for n, v in res.items()}
    out.update(key=np.array([f"{r['season']}|{r['week']}|{r.get('gsis')}" for r, kk in zip(rows, k) if kk]),
               y=D.actual[k], season=D.season[k], week=D.week[k], cluster=np.array(D.cluster)[k],
               heavy=np.array([float(r.get("rzw_sh10") or 0) for r in rows])[k] >= R.HEAVY[POS], base_top=top[k])
    np.savez(sys.argv[1], **out)
    print("rows", int(k.sum()), "heavy", int(out["heavy"].sum()))
