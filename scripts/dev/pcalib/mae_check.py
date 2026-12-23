"""Play-chance recalibration: the points leg on our model's own if-plays number. Research only (numpy).

Registered AFTER the registered points leg (v = `recent`) failed (z -14): diagnostics, never adoptable. `recent`
is a mean of past points; as a point forecast under absolute error it sits above the median, so any cut of the
chance 'gains' (the no-line rows served their level's 93-96% 'gain' z +38 on it). Here v is
  blend   INVALID, kept to show it: the Blend's walk-forward members, (L2 + M1) / 2 (.cache/blend/wf/<pos>.json.gz),
          exist only for rows that PLAYED (every in-scope row with a number played), so any rise in the chance wins;
  blend_imp  the same where he played; for a row that sat, b x `recent`, b = the median of blend / recent on the
          in-scope rows that played, same position, earlier seasons (all seasons for 2021): every row has a number;
  scaled  c x `recent`, c the factor that minimises absolute error on rows that played, same position, earlier
          (season, week)s, 500+ rows (a row before that is left out).

    python scripts/dev/pcalib/mae_check.py <.cache> <out folder> <blend wf folder> [--record]      (frame_q.json from run.py)
"""
from __future__ import annotations

import csv
import gzip
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run import SKILL, in_scope, legs  # noqa: E402


def main():
    cache, outp = Path(sys.argv[1]), Path(sys.argv[2])
    A = [r for r in json.loads((outp / "frame_q.json").read_text()) if r["pos"] in SKILL]
    g = {r["sleeper_id"]: r["gsis_id"] for r in csv.DictReader((cache / "db_playerids.csv").open()) if r["sleeper_id"] and r["gsis_id"]}
    wf = {}
    for pos in SKILL:
        d = json.load(gzip.open(Path(sys.argv[3]) / f"{pos}.json.gz"))["series"]
        for k, x in d["L2"].items():
            m = d["M1"].get(k)
            if m is not None and x is not None:
                wf[(pos, k)] = (x + m) / 2
    for r in A:
        r["vm"] = wf.get((r["pos"], f"{r['s']}|{r['w']}|{g.get(r['id'])}"))
    # scaled recent: per position, the factor minimising |c v - a| on rows that played in earlier seasons
    grid = np.arange(0.5, 1.21, 0.01)
    cs, bs = {}, {}
    for pos in SKILL:
        for s in range(2021, 2027):
            for w in range(1, 19):
                tr = [(r["v"], r["a"]) for r in A if r["pos"] == pos and (r["s"], r["w"]) < (s, w) and r["y"]]
                if len(tr) < 500:
                    continue
                v, a = np.array(tr).T
                cs[(pos, s, w)] = float(grid[np.argmin([np.abs(c * v - a).mean() for c in grid])])
            x = [r["vm"] / r["v"] for r in A if r["pos"] == pos and in_scope(r) and r["vm"] is not None and r["v"] > 0
                 and (r["s"] < s or s == 2021)]
            bs[(pos, s)] = float(np.median(x))
    print("scale (week 10)", {f"{k[0]}{k[1]}": round(c, 2) for k, c in cs.items() if k[2] == 10})
    print("blend / recent", {f"{k[0]}{k[1]}": round(c, 2) for k, c in bs.items()})
    for r in A:
        r["vi"] = r["vm"] if r["vm"] is not None else (bs[(r["pos"], r["s"])] * r["v"] if not r["y"] else None)
        c = cs.get((r["pos"], r["s"], r["w"]))
        r["vs"] = None if c is None else c * r["v"]
    L = [r for r in A if in_scope(r) and r["listed"] and r["y"] and r["vm"] is not None]
    for nm, rs in (("listed, played", L), ("listed starter-level, played", [r for r in L if r.get("st")]),
                   ("unlisted line, played", [r for r in A if in_scope(r) and not r["listed"] and r["y"] and r["vm"] is not None])):
        print(f"blend's number on rows {nm}: n {len(rs)}, scored above it {100 * sum(r['a'] > r['vm'] for r in rs) / len(rs):.1f}%, "
              f"median scored - number {float(np.median([r['a'] - r['vm'] for r in rs])):+.2f}")
    res = {}
    for name, rows in (("in_scope", [r for r in A if in_scope(r)]),
                       ("no_line", [r for r in A if r["p"] >= 1 and not r["status"]])):
        for vn in ("blend", "blend_imp", "scaled", "recent"):
            fld = {"blend": "vm", "blend_imp": "vi", "scaled": "vs", "recent": "v"}[vn]
            rs = [r for r in rows if r[fld] is not None]
            v = np.array([r[fld] for r in rs])
            a = np.array([r["a"] for r in rs])
            p = np.array([r["p"] for r in rs])
            if name == "in_scope":
                q = np.array([r["q"] for r in rs])
            else:   # the history-only diagnostic: the level's pooled rate (in-sample; an upper bound on its gain)
                rate = {}
                for lv in ("starter", "active", "rest"):
                    xs = [r["y"] for r in rs if (("starter" if r.get("st") else "active" if r["act"] else "rest") == lv)]
                    rate[lv] = sum(xs) / max(len(xs), 1)
                q = np.array([rate["starter" if r.get("st") else "active" if r["act"] else "rest"] for r in rs])
            d = np.abs(p * v - a) - np.abs(q * v - a)
            pos = np.array([r["pos"] for r in rs])
            L = legs(rs, d, {k: pos == k for k in SKILL})
            res[f"{name}|{vn}"] = {"n": len(rs), "mae_before": float(np.abs(p * v - a).mean()), "mae_after": float(np.abs(q * v - a).mean()),
                                   "bias_before": float((a - p * v).mean()), "bias_after": float((a - q * v).mean()),
                                   "share_above_before": float((a > p * v).mean()), "share_above_after": float((a > q * v).mean()), "legs": L}
            x = res[f"{name}|{vn}"]
            print(f"== {name} v={vn}: n {x['n']}  MAE {x['mae_before']:.3f} -> {x['mae_after']:.3f}  bias (scored - number) "
                  f"{x['bias_before']:+.2f} -> {x['bias_after']:+.2f}  scored above the number {100 * x['share_above_before']:.1f}% -> {100 * x['share_above_after']:.1f}%")
            print("   " + "  ".join(f"{k} {z['mean']:+.4f} (z {z['z']:+.1f})" for k, z in L.items() if z["z"] is not None))
    (outp / "mae_check.json").write_text(json.dumps(res, indent=1))
    if "--record" in sys.argv:
        import protocol
        from reg import REG
        R = protocol.Registry(REG)
        for k, x in res.items():
            R.record("play_calib", "mae_" + k.replace("|", "_"), x)


if __name__ == "__main__":
    main()
