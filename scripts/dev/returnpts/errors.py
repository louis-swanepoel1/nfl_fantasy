"""Our error on return men: level, spread and range (offline; numpy). reports/research_return_points.md, section 2.

    RP_MAT=... RP_WF=... python3 scripts/dev/returnpts/errors.py POS [--json OUT]

Rows: graded target-season rows (2021-26) of the Blend matrix, the served number as the live build serves it, and
the Base model's number (the champion column). Buckets by return points a game before the row (rp_common.hist).

Each returner bucket is set against non-returners with the same projection ("matched": the mean of the same
statistic over rows with no return history in the same projection bin, 40 equal-count bins), so a difference is the
return role's, not the projection level's. SEs are clustered by team-game.

The mean: the board's mean is the median plus a level offset (blend_live: own_model's mean - median). Its proxy
here is served + the non-returners' mean residual in the bin, so "mean residual, excess" is the bias of mean_pts.
The range: sim.published_range on that mean proxy with the served number shown, a player who plays (no sit).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rp_common as RC  # noqa: E402

BUCKETS = (("none", 0.0, 1e-9), ("under 1 (under 15 yd)", 1e-9, 1.0), ("1 to 2.67 (15-40 yd)", 1.0, 40 / 15),
           ("2.67+ (40+ yd)", 40 / 15, 1e9))
SHARES = (("returners 1+: share under 25%", 0.0, 0.25), ("share 25-50%", 0.25, 0.5), ("share 50%+", 0.5, 9e9))


def matched(sv, ref_mask, stat, nb=40):
    """Per row: the mean of `stat` over reference rows in the same projection bin."""
    edges = np.quantile(sv[ref_mask], np.linspace(0, 1, nb + 1)[1:-1])
    b = np.searchsorted(edges, sv)
    m = np.array([stat[ref_mask & (b == i)].mean() if (ref_mask & (b == i)).any() else np.nan for i in range(nb)])
    return m[b]


def ranges(pos, mean_proxy, sv):
    import sim
    params = sim._no_sit(sim._params(None), pos)
    rp = sim._no_sit(sim.load_range_params(), pos)
    lo, hi = np.full(len(sv), np.nan), np.full(len(sv), np.nan)
    cache = {}
    for i in range(len(sv)):
        if np.isnan(sv[i]):
            continue
        key = (round(float(mean_proxy[i]), 1), round(float(sv[i]), 1))
        if key not in cache:
            r = sim.published_range(pos, key[0], 1.0, params, rp, shown=key[1])
            cache[key] = (r["p10"], r["p90"]) if r else (np.nan, np.nan)
        lo[i], hi[i] = cache[key]
    return lo, hi


def table(M, pos, name, p, k, H, out):
    y = M.y
    res = y - p
    ref = k & (H["s"] <= 0) & (H["ps"] <= 0)
    stats = {"abs": np.abs(res), "res": res, "over": (res > 0).astype(float), "sq": res ** 2,
             "bust": (y < 0.5 * p).astype(float)}
    mt = {n: matched(p, ref, v) for n, v in stats.items()}
    mean_proxy = p + mt["res"]
    lo, hi = ranges(pos, mean_proxy, p)
    stats["below"] = (y < lo).astype(float)
    stats["above"] = (y > hi).astype(float)
    mt["below"], mt["above"] = matched(p, ref, stats["below"]), matched(p, ref, stats["above"])
    print(f"\n### {pos}, {name}: rows {int(k.sum())}\n")
    print("| Return points a game before the row | Rows | Served | Scored (mean) | Share over the median (SE) | "
          "Median miss | Mean miss | Mean miss vs matched (SE) | MAE | MAE vs matched (SE) | Residual SD / matched | "
          "Under half the number, vs matched | Below floor / above ceiling (matched) |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    rows = [(n, k & (H["s"] >= a) & (H["s"] < b)) for n, a, b in BUCKETS]
    rows += [(n, k & (H["s"] >= 1.0) & (H["share"] >= a) & (H["share"] < b)) for n, a, b in SHARES]
    rows += [("returners 1+, no return last game", k & (H["s"] >= 1.0) & (H["l1"] <= 0)),
             ("returners 1+, last 4 above season", k & (H["s"] >= 1.0) & (H["l4"] > H["s"])),
             ("returners 1+, starters (served top 24/12)", k & (H["s"] >= 1.0) & RC.C.top_n(M, p, RC.C.STARTERS[pos], k)),
             ("every row", k)]
    res_out = {}
    for n, m in rows:
        if m.sum() < 20:
            print(f"| {n} | {int(m.sum())} | – |")
            continue
        ov, ov_se = RC.cl_mean(stats["over"], M, m)
        ex, ex_se = RC.cl_mean(stats["res"] - mt["res"], M, m)
        ae, ae_se = RC.cl_mean(stats["abs"] - mt["abs"], M, m)
        sdr = float(np.sqrt(stats["sq"][m].mean() / mt["sq"][m].mean()))
        bu, bu_se = RC.cl_mean(stats["bust"] - mt["bust"], M, m)
        d = {"n": int(m.sum()), "served": float(p[m].mean()), "scored": float(y[m].mean()), "over": ov, "over_se": ov_se,
             "median_miss": float(np.median(res[m])), "mean_miss": float(res[m].mean()), "mean_excess": ex,
             "mean_excess_se": ex_se, "mae": float(stats["abs"][m].mean()), "mae_excess": ae, "mae_excess_se": ae_se,
             "sd_ratio": sdr, "bust": float(stats["bust"][m].mean()), "bust_excess": bu, "bust_excess_se": bu_se,
             "below": float(stats["below"][m].mean()), "above": float(stats["above"][m].mean()),
             "below_m": float(mt["below"][m].mean()), "above_m": float(mt["above"][m].mean())}
        res_out[n] = d
        print(f"| {n} | {d['n']} | {d['served']:.2f} | {d['scored']:.2f} | {100 * ov:.1f}% ({100 * ov_se:.1f}) | "
              f"{d['median_miss']:+.2f} | {d['mean_miss']:+.2f} | {ex:+.2f} ({ex_se:.2f}) | {d['mae']:.2f} | "
              f"{ae:+.2f} ({ae_se:.2f}) | {sdr:.2f} | {100 * d['bust']:.0f}%, {100 * bu:+.1f} ({100 * bu_se:.1f}) | "
              f"{100 * d['below']:.1f}% / {100 * d['above']:.1f}% ({100 * d['below_m']:.1f}% / {100 * d['above_m']:.1f}%) |")
    # the level test: does the miss move with the return history?
    kk = k & ~np.isnan(H["s"])
    b, se = RC.cl_ols(res[kk], [H["s"][kk], (H["l4"] - H["s"])[kk]], M.cluster[kk])
    b2, se2 = RC.cl_ols(np.sign(res[kk]), [H["s"][kk], (H["l4"] - H["s"])[kk]], M.cluster[kk])
    print(f"\nMiss (scored - {name}) on return points a game (season) and last 4 minus season: "
          f"{b[1]:+.3f} (SE {se[1]:.3f}) and {b[2]:+.3f} (SE {se[2]:.3f}) points per return point. "
          f"Sign of the miss (the median's own test): {b2[1]:+.3f} ({se2[1]:.3f}) and {b2[2]:+.3f} ({se2[2]:.3f}).")
    res_out["slope"] = {"mean_s": [float(b[1]), float(se[1])], "mean_l4_minus_s": [float(b[2]), float(se[2])],
                        "sign_s": [float(b2[1]), float(se2[1])], "sign_l4_minus_s": [float(b2[2]), float(se2[2])]}
    out[name] = res_out


def main(pos):
    sc = RC.scoring()
    M, sv, raw, champ, k = RC.load(pos)
    H = RC.hist(M, sc)
    out = {}
    table(M, pos, "the served number (Blend)", sv, k, H, out)
    table(M, pos, "the Base model", champ, k, H, out)
    if "--json" in sys.argv:
        Path(sys.argv[sys.argv.index("--json") + 1]).write_text(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main(sys.argv[1])
