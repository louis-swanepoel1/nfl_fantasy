"""Bake-off scoring (offline; numpy): every variant with complete final units against the champion on identical rows.

    .cache/venv/bin/python scripts/dev/bakeoff/score.py [--md]      # table per position; writes results JSON

Per row d = |champion miss| - |variant miss|. Per season: mean and SE clustered by game (stats.cluster_mean's
formula). Pooled: seasons weighted equally, SE = sqrt(sum se^2) / k (protocol.pooled). Win or tie: z >= -1.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import data as D  # noqa: E402
import run as R  # noqa: E402

RESULTS = HERE.parents[2] / "reports" / "registry" / "foundation_bakeoff_results.json"


def cluster_mean(d, cl):
    n = len(d)
    if n == 0:
        return 0.0, None
    mean = float(d.mean())
    _, inv = np.unique(cl, return_inverse=True)
    sums = np.bincount(inv, weights=d - mean)
    G = len(sums)
    if G < 2:
        return mean, None
    return mean, float(np.sqrt(G / (G - 1) * (sums ** 2).sum()) / n)


def compare(M, a, b, mask=None, seasons=D.TARGETS):
    """Gain of b over a (+ = b better): per season and pooled."""
    k = M.graded & ~np.isnan(a) & ~np.isnan(b)
    if mask is not None:
        k &= mask
    per = {}
    for s in seasons:
        ks = k & (M.season == s)
        if not ks.any():
            continue
        ea, eb = np.abs(a[ks] - M.y[ks]), np.abs(b[ks] - M.y[ks])
        g, se = cluster_mean(ea - eb, M.cluster[ks])
        per[s] = {"n": int(ks.sum()), "gain": g, "se": se, "mae_a": float(ea.mean()), "mae_b": float(eb.mean()),
                  "pct": g / float(ea.mean()), "z": None if not se else g / se}
    if not per:
        return {"n": 0}
    kk = len(per)
    gain = sum(d["gain"] for d in per.values()) / kk
    mae_a = sum(d["mae_a"] for d in per.values()) / kk
    mae_b = sum(d["mae_b"] for d in per.values()) / kk
    ses = [d["se"] for d in per.values()]
    se = None if any(x is None for x in ses) else float(np.sqrt(sum(x * x for x in ses)) / kk)
    return {"n": sum(d["n"] for d in per.values()), "gain": gain, "se": se, "z": (gain / se if se else (0.0 if gain == 0 else None)),
            "pct": gain / mae_a, "mae_a": mae_a, "mae_b": mae_b,
            "won_or_tied": sum(1 for d in per.values() if d["z"] is not None and d["z"] >= -1.0 or d["gain"] == 0),
            "seasons": per}


def variants_on_disk(pos):
    out = []
    for d in sorted(p for p in D.OUT.iterdir() if p.is_dir() and p.name not in ("logs",)):
        if all((d / f"{pos}_{s}_final.npz").exists() for s in D.TARGETS):
            out.append(d.name)
    return out


def preds_of(name, pos, M):
    if name == "champ":
        return M.champ
    if name == "champ_4w":
        return M.champ_4w
    if name == "sleeper":
        return M.sleeper
    if name == "matrix":
        return M.matrix
    return R.final_preds(name, pos, M)


def table(pos, names=None):
    M = D.Mat(pos)
    names = names or (["champ_4w"] + variants_on_disk(pos))
    rows = {}
    for nm in names:
        c = compare(M, M.champ, preds_of(nm, pos, M))
        rows[nm] = c
    for nm in ("sleeper", "matrix"):       # benchmarks: on the rows that have one
        b = preds_of(nm, pos, M)
        rows[nm] = compare(M, M.champ, b, ~np.isnan(b))
    return rows


def fmt(pos, rows):
    out = [f"### {pos}", "",
           "| Variant | MAE | Champion MAE | Gain % | z | Won or tied | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | 2026 z | Rows |",
           "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for nm, c in rows.items():
        if not c.get("n"):
            continue
        se = c["seasons"]
        cells = [f"{100 * se[s]['pct']:+.2f}" if s in se else "" for s in D.TARGETS]
        z26 = se.get(2026, {}).get("z")
        out.append(f"| {nm} | {c['mae_b']:.4f} | {c['mae_a']:.4f} | {100 * c['pct']:+.2f} | "
                   f"{'' if c['z'] is None else format(c['z'], '+.1f')} | {c['won_or_tied']}/{len(se)} | "
                   + " | ".join(cells) + f" | {'' if z26 is None else format(z26, '+.1f')} | {c['n']} |")
    return "\n".join(out)


def pairs(pos, names):
    """Each named variant against each other (gain of the column over the row), for the tie rule."""
    M = D.Mat(pos)
    P = {n: preds_of(n, pos, M) for n in names}
    out = [f"### {pos}: pairwise (gain % of the column over the row, z)", "", "| | " + " | ".join(names) + " |",
           "|---|" + "---|" * len(names)]
    for a in names:
        cells = []
        for b in names:
            c = compare(M, P[a], P[b]) if a != b else None
            cells.append("" if c is None else f"{100 * c['pct']:+.2f} ({c['z']:+.1f})")
        out.append(f"| {a} | " + " | ".join(cells) + " |")
    return "\n".join(out)


def main():
    if len(sys.argv) > 2 and sys.argv[1] == "pairs":
        return print(pairs(sys.argv[2], sys.argv[3:]))
    res = {}
    for pos in D.POS:
        rows = table(pos)
        res[pos] = rows
        print(fmt(pos, rows), "\n")
    RESULTS.write_text(json.dumps(res, indent=0, default=float))


if __name__ == "__main__":
    main()
