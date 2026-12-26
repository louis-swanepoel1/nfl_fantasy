#!/usr/bin/env python3
"""gap.py: the returner gap on the frame of frame.py, before any variant is scored (reports/rb_return_points.md,
section 1). Offline, numpy. Reads frame_RB.npz; prints the tables as markdown and writes gap.json beside the frame.
Scores no variant and records nothing in the registry.

    python scripts/dev/rbret/gap.py [FRAME.npz]

Per cell: rows, the share scoring above the number (SE and z against 50%, team-games as units), the median and mean
miss (points scored - the number), MAE, and the slope of the miss on om_ret (least squares with an intercept, SE
clustered by team-game). Pooled first (all rows of 2021-26), then each season. Series: the number served today (the
control), the Base model (own_model), the rank member R3m alone, the rank-free recipe E3 and the ranked recipe R3
(each with its walk-forward shift, before the lean)."""
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np  # noqa: E402

FRAME = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/claude-0/s/411218860976/scratchpad/rbret/frame_RB.npz")
T = (2021, 2022, 2023, 2024, 2025, 2026)
BANDS = (("0", None, 0.0), ("0-0.5", 1e-12, 0.5), ("0.5-1.33", 0.5, 20.0 / 15.0), ("1.33-2.67", 20.0 / 15.0, 40.0 / 15.0),
         ("2.67+", 40.0 / 15.0, 1e9))
RETURNER = 0.5


def cl_mean(d, cl):
    """Mean of d and its SE with team-games as the units."""
    n = len(d)
    if n == 0:
        return None, None
    m = float(d.mean())
    u, inv = np.unique(cl, return_inverse=True)
    if len(u) < 2:
        return m, None
    s = np.zeros(len(u))
    np.add.at(s, inv, d - m)
    return m, float(np.sqrt(len(u) / (len(u) - 1.0) * np.sum(s ** 2)) / n)


def slope(x, e, cl):
    """Least-squares slope of e on x (with an intercept) and its cluster-robust SE."""
    if len(x) < 30 or float(np.var(x)) < 1e-12:
        return None, None
    xc = x - x.mean()
    sxx = float(np.sum(xc ** 2))
    b = float(np.sum(xc * e) / sxx)
    r = e - e.mean() - b * xc
    u, inv = np.unique(cl, return_inverse=True)
    g = np.zeros(len(u))
    np.add.at(g, inv, xc * r)
    return b, float(np.sqrt(len(u) / (len(u) - 1.0) * np.sum(g ** 2)) / sxx)


def cell(F, p, m, with_slope=True):
    k = m & ~np.isnan(p)
    n = int(k.sum())
    if n == 0:
        return {"n": 0}
    y, cl, r = F["y"][k], F["cluster"][k], np.nan_to_num(F["om_ret"][k])
    miss = y - p[k]
    sh, se = cl_mean((miss > 0).astype(float), cl)
    mm, mse = cl_mean(miss, cl)
    b, bse = slope(r, miss, cl) if with_slope else (None, None)     # inside one band the slope says nothing
    z = lambda v, s, c=0.0: None if v is None or not s else (v - c) / s  # noqa: E731
    return {"n": n, "share_above": sh, "share_se": se, "share_z": z(sh, se, 0.5), "median_miss": float(np.median(miss)),
            "mean_miss": mm, "mean_miss_z": z(mm, mse), "mae": float(np.abs(miss).mean()), "slope": b, "slope_se": bse,
            "slope_z": z(b, bse)}


def f(v, spec="+.2f"):
    return "-" if v is None else format(v, spec)


def line(label, c):
    if not c.get("n"):
        return f"| {label} | 0 | - | - | - | - | - | - |"
    sl = "-" if c["slope"] is None else f"{c['slope']:+.2f} ({f(c['slope_se'], '.2f')})"
    return (f"| {label} | {c['n']} | {100 * c['share_above']:.1f}% ({f(None if c['share_se'] is None else 100 * c['share_se'], '.1f')}) | "
            f"{f(c['share_z'], '+.1f')} | {c['median_miss']:+.2f} | {c['mean_miss']:+.2f} (z {f(c['mean_miss_z'], '+.1f')}) | "
            f"{c['mae']:.2f} | {sl} |")


HEAD = ("| {} | Rows | Above the number (SE) | z v 50% | Median miss | Mean miss | MAE | Slope of the miss on om_ret (SE) |\n"
        "|---|---|---|---|---|---|---|---|")


def main():
    F = dict(np.load(FRAME, allow_pickle=False))
    r = np.nan_to_num(F["om_ret"])
    allr = np.ones(len(r), bool)
    ret = r >= RETURNER
    series = {"served today (control)": F["control"], "Base model": F["champ"], "rank member R3m alone": F["r3m"],
              "rank-free recipe E3 + shift": F["e3s"], "ranked recipe R3 + shift": F["r3s"],
              "served, rank on every ranked row (the earlier frames' convention)": F["published"]}
    cells = [("All RB rows", allr)]
    cells += [(f"om_ret {lab}", (r <= 0) if lo is None else (r >= lo) & (r < hi)) for lab, lo, hi in BANDS]
    cells += [("Returners (om_ret >= 0.5)", ret), ("Returners, lead back", ret & F["lead"]),
              ("Returners, backup", ret & ~F["lead"]), ("Non-returners, lead back", ~ret & F["lead"]),
              ("Non-returners, backup", ~ret & ~F["lead"]), ("Top 24", F["top24"]), ("Top 24, returners", F["top24"] & ret),
              ("Outside the top 24, returners", ~F["top24"] & ret), ("Fresh rank, returners", F["fresh"] & ret),
              ("No fresh rank, returners", ~F["fresh"] & ret)]
    seasons = [("pooled", allr)] + [(str(s), F["season"] == s) for s in T]
    out = {}
    print(f"frame {FRAME}: {len(r)} rows; with a return history {int((r > 0).sum())}; returners {int(ret.sum())}\n")
    for name, p in series.items():
        out[name] = {}
        print(f"### {name}\n")
        print(HEAD.format("Rows"))
        for lab, m in cells:
            out[name][lab] = {sn: cell(F, p, m & sm, not lab.startswith("om_ret ")) for sn, sm in seasons}
            print(line(lab, out[name][lab]["pooled"]))
        print()
        for lab in ("Returners (om_ret >= 0.5)", "Returners, lead back", "Returners, backup", "om_ret 0", "om_ret 0-0.5",
                    "om_ret 0.5-1.33", "om_ret 1.33-2.67", "om_ret 2.67+", "Top 24", "Top 24, returners", "All RB rows"):
            print(f"#### {name}: {lab}, season by season\n")
            print(HEAD.format("Season"))
            for sn, _ in seasons:
                print(line(sn, out[name][lab][sn]))
            print()
    # who the returners are: the level of the number and the return points they went on to score
    k = ret
    out["_returners"] = {"n": int(k.sum()), "mean_control": float(F["control"][k].mean()), "mean_scored": float(F["y"][k].mean()),
                         "mean_om_ret": float(r[k].mean()), "share_of_abs_error": float(np.abs(F["y"] - F["control"])[k].sum()
                                                                                     / np.abs(F["y"] - F["control"]).sum()),
                         "lead": int((k & F["lead"]).sum()), "top24": int((k & F["top24"]).sum()), "fresh": int((k & F["fresh"]).sum())}
    print(json.dumps(out["_returners"]))
    dest = FRAME.parent / "gap.json"
    dest.write_text(json.dumps(out, indent=1) + "\n")
    print("wrote", dest)


if __name__ == "__main__":
    main()
