"""Play-chance recalibration: the scores (registered in reg.py before this ran). Research only (numpy).

    python scripts/dev/pcalib/run.py <out folder> [--record]       (frame.json from frame.py)
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import status as AV  # noqa: E402

SKILL = ("RB", "WR", "TE")
RNG = np.random.default_rng(20261223)
NB = 1000
MIN_ROWS = 300
K_SHRINK = 20.0
BANDS = ((0, .25), (.25, .5), (.5, .65), (.65, .8), (.8, .9), (.9, .95), (.95, .98), (.98, 1.0001))


def logit(p):
    p = np.clip(p, 0.01, 0.99)
    return np.log(p / (1 - p))


def irls(X, y, iters=50):
    b = np.zeros(X.shape[1])
    for _ in range(iters):
        q = 1 / (1 + np.exp(-(X @ b)))
        w = np.clip(q * (1 - q), 1e-9, None)
        H = X.T @ (X * w[:, None]) + 1e-8 * np.eye(X.shape[1])
        step = np.linalg.solve(H, X.T @ (y - q))
        b += step
        if np.abs(step).max() < 1e-9:
            break
    return b


def in_scope(r):
    return r["pos"] in SKILL and 0 < r["p"] < 1 and r["status"] != "IR (off report)"


def feats(r, variant):
    x = [1.0, float(logit(r["p"]))]
    if variant != "platt_only":
        x += [1.0 if r["act"] else 0.0, 1.0 if r.get("st") else 0.0]
    x += [0.0 if r["listed"] else 1.0]
    if variant == "platt_level_snap":
        x += [float(r["snap4"] or 0.0)]
    return x


def lvl(r):
    return "starter" if r.get("st") else "active" if r["act"] else "rest"


def cell(r):
    return f"{AV.category(r['status'])}|{r['prac']}"


def walk(rows, variant):
    """q for every in-scope row, fitted on the rows of earlier (season, week); p where under MIN_ROWS."""
    weeks = sorted({(r["s"], r["w"]) for r in rows})
    by = defaultdict(list)
    for i, r in enumerate(rows):
        by[(r["s"], r["w"])].append(i)
    q = np.array([r["p"] for r in rows], float)
    y = np.array([r["y"] for r in rows], float)
    coefs = {}
    if variant == "cells_level":
        tal = defaultdict(lambda: [0.0, 0])
        n_before = 0
        for wk in weeks:
            if n_before >= MIN_ROWS:
                for i in by[wk]:
                    r = rows[i]
                    c = cell(r)
                    a, n = tal[c]
                    if n < 20:
                        continue
                    base = a / n
                    a2, n2 = tal[(c, lvl(r))]
                    q[i] = (a2 + K_SHRINK * base) / (n2 + K_SHRINK)
            for i in by[wk]:
                r = rows[i]
                for k in (cell(r), (cell(r), lvl(r))):
                    tal[k][0] += r["y"]
                    tal[k][1] += 1
                n_before += 1
        return q, coefs
    X = np.array([feats(r, variant) for r in rows])
    done = []
    for wk in weeks:
        if len(done) >= MIN_ROWS:
            b = irls(X[done], y[done])
            coefs[wk] = b
            idx = by[wk]
            q[idx] = 1 / (1 + np.exp(-(X[idx] @ b)))
        done.extend(by[wk])
    return q, coefs


def boot_z(d, cl):
    """Mean of d, z by bootstrap over clusters."""
    ids = {}
    ix = np.array([ids.setdefault(c, len(ids)) for c in cl], dtype=int)
    if len(ids) < 5:
        return {"n": int(len(d)), "mean": float(d.mean()) if len(d) else 0.0, "z": None}
    s = np.bincount(ix, weights=d, minlength=len(ids))
    n = np.bincount(ix, minlength=len(ids)).astype(float)
    if len(ids) < 5:
        return {"n": int(len(d)), "mean": float(d.mean()) if len(d) else 0.0, "z": None}
    draws = RNG.integers(0, len(ids), (NB, len(ids)))
    m = s[draws].sum(1) / n[draws].sum(1)
    sd = m.std()
    return {"n": int(len(d)), "mean": float(d.mean()), "se": float(sd), "z": float(d.mean() / sd) if sd > 0 else 0.0}


def slope(p, y):
    b = irls(np.column_stack([np.ones(len(p)), logit(p)]), y)
    return {"intercept": round(float(b[0]), 3), "slope": round(float(b[1]), 3)}


def reliability(rows, p, y, mask):
    out = []
    for lo, hi in BANDS:
        m = mask & (p >= lo) & (p < hi)
        if m.sum():
            out.append({"band": f"{lo:.2f}-{min(hi, 1):.2f}", "n": int(m.sum()), "served": round(float(100 * p[m].mean()), 1),
                        "played": round(float(100 * y[m].mean()), 1)})
    return out


def legs(rows, d, extra=None):
    cl = [(r["s"], r["w"], r["team"]) for r in rows]
    S = np.array([r["s"] for r in rows])
    st = np.array([bool(r.get("st")) for r in rows])
    li = np.array([r["listed"] for r in rows])
    out = {"pooled": boot_z(d, cl)}
    for s in sorted(set(S.tolist())):
        m = S == s
        out[str(s)] = boot_z(d[m], [c for c, k in zip(cl, m) if k])
    for name, m in (("starter", st), ("rest", ~st), ("listed", li), ("unlisted", ~li), ("starter_listed", st & li),
                    ("starter_2026", st & (S == 2026)), *((extra or {}).items())):
        out[name] = boot_z(d[m], [c for c, k in zip(cl, m) if k])
    return out


def main():
    outp = Path(sys.argv[1])
    A = json.loads((outp / "frame.json").read_text())
    rows = sorted([r for r in A if in_scope(r)], key=lambda r: (r["s"], r["w"], r["team"], r["id"]))
    p = np.array([r["p"] for r in rows])
    y = np.array([r["y"] for r in rows], float)
    v = np.array([r["v"] for r in rows])
    a = np.array([r["a"] for r in rows])
    st = np.array([bool(r.get("st")) for r in rows])
    pos = np.array([r["pos"] for r in rows])
    res = {"n_in_scope": len(rows)}
    qs = {}
    for variant in ("platt_level", "platt_only", "cells_level", "platt_level_snap"):
        q, coefs = walk(rows, variant)
        qs[variant] = q
        served = q != p
        dB = (p - y) ** 2 - (q - y) ** 2              # + = the recalibrated chance is better
        dM = np.abs(p * v - a) - np.abs(q * v - a)
        r = {"rows_changed": int(served.sum()),
             "brier_before": float(((p - y) ** 2).mean()), "brier_after": float(((q - y) ** 2).mean()),
             "brier_gain": legs(rows, dB),
             "mae_before": float(np.abs(p * v - a).mean()), "mae_after": float(np.abs(q * v - a).mean()),
             "mae_gain": legs(rows, dM, {k: pos == k for k in SKILL}),
             "slope_before": slope(p, y), "slope_after": slope(q, y),
             "slope_before_starter": slope(p[st], y[st]), "slope_after_starter": slope(q[st], y[st]),
             "reliability_before_starter": reliability(rows, p, y, st), "reliability_after_starter": reliability(rows, q, y, st),
             "reliability_before_rest": reliability(rows, p, y, ~st), "reliability_after_rest": reliability(rows, q, y, ~st)}
        if coefs:
            last = sorted(coefs)[-1]
            r["coef_latest"] = [round(float(x), 4) for x in coefs[last]]
            r["coef_by_season_end"] = {str(s): [round(float(x), 3) for x in coefs[max(k for k in coefs if k[0] == s)]]
                                       for s in sorted({k[0] for k in coefs})}
        cells = defaultdict(list)
        for i, rr in enumerate(rows):
            cells[(cell(rr), "starter" if rr.get("st") else "rest")].append(i)
        r["cells"] = {f"{c}|{l}": {"n": len(ix), "served": round(float(100 * p[ix].mean()), 1),
                                   "recal": round(float(100 * q[ix].mean()), 1), "played": round(float(100 * y[ix].mean()), 1)}
                      for (c, l), ix in sorted(cells.items()) if len(ix) >= 20}
        res[variant] = r
    # history-only diagnostic: the no-line rows at their level's earlier realised rate
    nl = sorted([r for r in A if r["pos"] in SKILL and r["p"] >= 1 and not r["status"]], key=lambda r: (r["s"], r["w"]))
    tal = defaultdict(lambda: [0.0, 0])
    dq, dm, keep = [], [], []
    cur, pend = None, []
    for r in nl:
        if (r["s"], r["w"]) != cur:
            for x in pend:
                tal[lvl(x)][0] += x["y"]
                tal[lvl(x)][1] += 1
            cur, pend = (r["s"], r["w"]), []
        pend.append(r)
        a0, n0 = tal[lvl(r)]
        q0 = a0 / n0 if n0 >= MIN_ROWS else 1.0
        dq.append((1 - r["y"]) ** 2 - (q0 - r["y"]) ** 2)
        dm.append(abs(r["v"] - r["a"]) - abs(q0 * r["v"] - r["a"]))
        keep.append(r)
    res["platt_level_noline"] = {"n": len(keep), "brier_gain": legs(keep, np.array(dq)),
                                 "mae_gain": legs(keep, np.array(dm), {k: np.array([r["pos"] == k for r in keep]) for k in SKILL}),
                                 "rate_by_level": {k: round(a0 / n0, 4) for k, (a0, n0) in tal.items()}}
    (outp / "scores.json").write_text(json.dumps(res, indent=1))
    key = {(r["s"], r["w"], r["pos"], r["team"], r["id"]): float(x) for r, x in zip(rows, qs["platt_level"])}
    for r in A:
        r["q"] = key.get((r["s"], r["w"], r["pos"], r["team"], r["id"]), r["p"])
    (outp / "frame_q.json").write_text(json.dumps(A))
    for vname in ("platt_level", "platt_only", "cells_level", "platt_level_snap"):
        r = res[vname]
        print(f"== {vname}: changed {r['rows_changed']} of {len(rows)}; Brier {r['brier_before']:.4f} -> {r['brier_after']:.4f}; "
              f"MAE {r['mae_before']:.3f} -> {r['mae_after']:.3f}; slope {r['slope_before']} -> {r['slope_after']}; "
              f"starter {r['slope_before_starter']} -> {r['slope_after_starter']}")
        for what in ("brier_gain", "mae_gain"):
            print("  " + what + ": " + "  ".join(f"{k} {x['mean']:+.4f} (z {x['z']:+.1f}, n {x['n']})" if x["z"] is not None else f"{k} thin"
                                                 for k, x in r[what].items()))
        if "coef_latest" in r:
            print("  coef", r["coef_latest"], r["coef_by_season_end"])
    r = res["platt_level"]
    for k in ("reliability_before_starter", "reliability_after_starter", "reliability_before_rest", "reliability_after_rest"):
        print(k, [(x["band"], x["n"], x["served"], x["played"]) for x in r[k]])
    for k, x in r["cells"].items():
        print("  ", k, x)
    x = res["platt_level_noline"]
    print("noline", x["rate_by_level"], {k: (round(z["mean"], 4), round(z["z"], 1)) for k, z in x["brier_gain"].items() if z["z"] is not None},
          "MAE", {k: (round(z["mean"], 4), round(z["z"], 1)) for k, z in x["mae_gain"].items() if z["z"] is not None})
    if "--record" in sys.argv:
        import protocol
        from reg import REG
        R = protocol.Registry(REG)
        for vname in ("platt_level", "platt_only", "cells_level", "platt_level_snap", "platt_level_noline"):
            slim = {k: x for k, x in res[vname].items() if not k.startswith("reliability") and k != "cells"}
            R.record("play_calib", vname, slim)
        print("recorded")


if __name__ == "__main__":
    main()
