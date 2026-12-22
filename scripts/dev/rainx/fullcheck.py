#!/usr/bin/env python3
"""fullcheck.py: the rain switch-on's full check (reports/rain_switch_build.md). Offline, numpy.

    fullcheck.py score MAT_OFF WF_OFF MAT_ON WF_ON     # WR and TE: the walk-forward files rebuilt off and on
    fullcheck.py same  MAT_OFF MAT_ON WF_ON BRANCH_WF  # RB: the matrix and the file against the off rebuild / v17

score: both stores are rebuilt from the same raw files by the training job's own code (weekly refits), the switch
off and on; the served number of each is rebuilt as the research did (rainx.frame) and compared row by row
(rainx.paired: SEs clustered by team-game), with every view the research reported and protocol.verdict against the
registered primary."""
import gzip
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import rainx as R  # noqa: E402

P, D = R.P, R.D


def score(mat0, wf0, mat1, wf1):
    reg = P.Registry(R.REG)
    out = {}
    for pos in ("WR", "TE"):
        A, B = R.frame(pos, mat0, wf0), R.frame(pos, mat1, wf1)
        assert list(A["key"]) == list(B["key"]), f"{pos}: the two matrices hold different rows"
        assert np.allclose(A["y"], B["y"], equal_nan=True)
        ok = A["ok"] & B["ok"]
        y, a, b = A["y"], A["served"], B["served"]
        F = dict(A, ok=ok)
        wet = ok & (A["k"] >= 1.0)
        any_rain = ok & (A["k"] >= 0.1)
        dry_same = float(np.nanmax(np.abs((b - a)[ok & (A["indoor"] == 1.0)]))) if (ok & (A["indoor"] == 1.0)).any() else 0.0
        c = R.paired(y, a, b, A["season"], A["cl"], ok)
        t = R.paired(y, a, b, A["season"], A["cl"], wet)
        tp = R.paired(y, a, b, A["season"], A["cl"], ok & A["top"])
        tw = R.paired(y, a, b, A["season"], A["cl"], wet & A["top"])
        ar = R.paired(y, a, b, A["season"], A["cl"], any_rain)
        l2 = R.paired(y, A["l2"], B["l2"], A["season"], A["cl"], ok)
        sub = None if t is None else {"gain": t["gain"], "se": t["se"], "z": t["z"], "n": t["n"]}
        vd = P.verdict(c["per"], subset=sub, sound=R.SOUND, registry_entry=reg.entry(R.IDEA, "rain1_xtgt_lvl"))
        p0, n0 = R.pick_right(F, a)
        p1, _ = R.pick_right(F, b)
        q0, m0 = R.pick_right(F, a, wet)
        q1, _ = R.pick_right(F, b, wet)
        s26 = c["per"].get(2026, {"pct": 0.0, "z": 0.0})
        seas = " ".join(f"{100 * c['per'][s]['pct']:+.2f}" for s in R.TARGETS if s in c["per"])
        print(f"\n### {pos}: rows {int(ok.sum())}, 1+ mm rows {int(wet.sum())}, top rows in 1+ mm {int((wet & A['top']).sum())}")
        print(f"miss, all rows: {c['mae_a']:.4f} -> {c['mae_b']:.4f}, {100 * c['pct']:+.3f}% (z {c['z']:+.2f}); won/tied {c['won']}/{len(c['per'])}; seasons {seas}; "
              f"2026 {100 * s26['pct']:+.2f}% (z {s26['z']:+.1f})")
        print(f"1+ mm rows: {R.cell(t)}; any rain 0.1+: {R.cell(ar)}; top rows: {R.cell(tp)}; top rows in 1+ mm: {R.cell(tw)}")
        print(f"the member alone (L2, weekly refits): {R.cell(l2)}")
        print(f"close calls picked right: {p0:.2f}% -> {p1:.2f}% ({n0} pairs); one player in 1+ mm: {q0:.2f}% -> {q1:.2f}% ({m0} pairs)")
        d = (b - a)
        print(f"moves on 1+ mm rows: mean {np.nanmean(d[wet]):+.3f}, top rows {np.nanmean(d[wet & A['top']]):+.3f}; share of 1+ mm rows above the number "
              f"{100 * (y > a)[wet].mean():.1f}% -> {100 * (y > b)[wet].mean():.1f}%; largest move on an indoor row {dry_same:.3f}; "
              f"mean |move| off rain rows {np.nanmean(np.abs(d[ok & ~wet])):.4f}")
        why = vd["path"] or ("no path: " + ("; ".join(vd["reasons"]) or str(vd.get("registry"))))
        harmful = c["z"] < -2 or (t is not None and t["z"] < -2)
        print(f"protocol.verdict: {why}; clearly harmful (pooled or 1+ mm rows z < -2): {harmful}")
        out[pos] = {"pooled": [c["pct"], c["z"], c["n"]], "mae": [c["mae_a"], c["mae_b"]], "won": c["won"],
                    "seasons": {str(s): [x["pct"], x["z"], x["n"]] for s, x in c["per"].items()},
                    "wet": None if t is None else [t["pct"], t["z"], t["n"]],
                    "top": None if tp is None else [tp["pct"], tp["z"], tp["n"]],
                    "top_wet": None if tw is None else [tw["pct"], tw["z"], tw["n"]],
                    "member": [l2["pct"], l2["z"]], "pick_right": [p0, p1, n0], "pick_right_wet": [q0, q1, m0],
                    "path": vd["path"], "harmful": bool(harmful)}
    print("\n" + json.dumps(out))


def same(mat0, mat1, wf1, branch_wf):
    a, b = np.load(Path(mat0) / "mat_RB.npz", allow_pickle=True), np.load(Path(mat1) / "mat_RB.npz", allow_pickle=True)
    diff = [n for n in sorted(set(a.files) | set(b.files))
            if n not in a.files or n not in b.files or a[n].shape != b[n].shape
            or not (np.array_equal(a[n], b[n], equal_nan=True) if a[n].dtype.kind == "f" else np.array_equal(a[n], b[n]))]
    print(f"RB matrix, off against on: {len(a.files)} arrays, differing: {diff or 'none'}")
    for pos in ("WR", "TE"):
        x, z = np.load(Path(mat0) / f"mat_{pos}.npz", allow_pickle=True), np.load(Path(mat1) / f"mat_{pos}.npz", allow_pickle=True)
        key = "cols" if "cols" in x.files else next(n for n in x.files if "col" in n)
        c0, c1 = [str(c) for c in x[key]], [str(c) for c in z[key]]
        print(f"{pos} matrix columns: off {len(c0)}, on {len(c1)}; only on: {[c for c in c1 if c not in c0]}; only off: {[c for c in c0 if c not in c1]}; "
              f"rain_mm a column: {'rain_mm' in c1}")
    new = json.load(gzip.open(Path(wf1) / "RB.json.gz"))
    old = json.load(gzip.open(Path(branch_wf) / "RB.json.gz"))
    worst, n, miss = 0.0, 0, 0
    for name, ser in old["series"].items():
        for k, v in ser.items():
            w = new["series"].get(name, {}).get(k)
            if w is None or v is None:
                miss += (w is None) != (v is None)
                continue
            worst, n = max(worst, abs(w - v)), n + 1
    print(f"RB walk-forward file, on rebuild against the published v17 file: {n} numbers compared, largest difference {worst:.2e}, "
          f"present in one only {miss}; series {sorted(new['series']) == sorted(old['series'])}; tags {old.get('inputs')} -> {new.get('inputs')}")


if __name__ == "__main__":
    {"score": score, "same": same}[sys.argv[1]](*sys.argv[2:])
