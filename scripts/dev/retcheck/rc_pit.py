"""Return lean, independent full check: is om_ret what it says, and point-in-time? (offline; numpy)
reports/return_lean_full_check.md, section 1.

    RC_ROOT=<private tree> RC_MAT=... RC_WF=... python scripts/dev/retcheck/rc_pit.py WR

om_ret is recomputed here from nflverse's weekly player stats alone: return points (model.return_points on the cached
league scoring) of his regular-season games strictly before the row's week this season, plus last season's at half
weight, over the games counted plus one. It is compared with (a) the rebuilt matrix's legacy column and (b) the
champion's rebuilt row cache. A leak of the row's own game would show as a slope of (om_ret - recomputed) on the
row's own return points.
"""
from __future__ import annotations

import csv
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rc_common as RC  # noqa: E402


def main(pos):
    import fs_facts
    from model import return_points
    R = RC.Rows(pos)
    M = R.M
    sc = fs_facts.league_scoring(RC.ROOT / ".cache")
    games = defaultdict(dict)                      # (pid, season) -> {week: return points}
    for s in range(2019, 2027):
        f = RC.ROOT / ".cache" / f"stats_player_week_{s}.csv"
        with f.open(newline="") as fh:
            for r in csv.DictReader(fh):
                if r.get("season_type") != "REG":
                    continue
                games[(r["player_id"], s)][int(r["week"])] = return_points(r, sc)
    mine, own = np.full(M.n, np.nan), np.full(M.n, np.nan)
    for i, (s, w, p) in enumerate(zip(M.season.tolist(), M.week.tolist(), M.pid.tolist())):
        cur = [v for wk, v in games.get((p, s), {}).items() if wk < w]
        prev = list(games.get((p, s - 1), {}).values())
        mine[i] = (sum(cur) + 0.5 * sum(prev)) / (len(cur) + 0.5 * len(prev) + 1.0)
        own[i] = games.get((p, s), {}).get(w, np.nan)
    k = R.k & ~np.isnan(R.om_ret)
    d = R.om_ret[k] - mine[k]
    rc = R.rowcache("om_ret")
    both = k & ~np.isnan(rc)
    print(f"| Check ({pos}, {int(k.sum())} graded rows with om_ret) | Result |\n|---|---|")
    print(f"| om_ret missing on graded target rows | {int((R.k & np.isnan(R.om_ret)).sum())} |")
    print(f"| Matrix column = the champion's rebuilt row cache | {int(both.sum())} rows joined, largest difference {np.max(np.abs(R.om_ret[both] - rc[both])):.1e} |")
    print(f"| Matrix column = recomputed from weekly stats (earlier games only) | within 0.01 on {100 * np.mean(np.abs(d) < 0.01):.1f}% of rows, within 0.1 on {100 * np.mean(np.abs(d) < 0.1):.1f}%; correlation {np.corrcoef(R.om_ret[k], mine[k])[0, 1]:.4f}; mean difference {d.mean():+.4f} |")
    kk = k & ~np.isnan(own)
    dd = (R.om_ret - mine)[kk]
    X = np.column_stack([np.ones(kk.sum()), own[kk]])
    b = np.linalg.lstsq(X, dd, rcond=None)[0]
    e = dd - X @ b
    se = np.sqrt(np.sum(e ** 2) / (len(dd) - 2) / np.sum((own[kk] - own[kk].mean()) ** 2))
    print(f"| Leak test: slope of (om_ret - recomputed) on the row's own return points | {b[1]:+.5f} (SE {se:.5f}), {int(kk.sum())} rows |")
    # what a leak would look like: the same statistic with the row's own game counted
    leak = np.full(M.n, np.nan)
    for i, (s, w, p) in enumerate(zip(M.season.tolist(), M.week.tolist(), M.pid.tolist())):
        cur = [v for wk, v in games.get((p, s), {}).items() if wk <= w]
        prev = list(games.get((p, s - 1), {}).values())
        leak[i] = (sum(cur) + 0.5 * sum(prev)) / (len(cur) + 0.5 * len(prev) + 1.0)
    print(f"| ... rows closer to the version that counts the row's own game than to the earlier-games version | {int(np.sum(np.abs(R.om_ret[kk] - leak[kk]) + 1e-9 < np.abs(R.om_ret[kk] - mine[kk])))} of {int(kk.sum())} |")
    big = np.argsort(-np.abs(np.where(k, R.om_ret - mine, 0)))[:5]
    print("\nLargest differences: " + "; ".join(f"{M.pid[i]} {M.season[i]} W{M.week[i]}: {R.om_ret[i]:.2f} vs {mine[i]:.2f}" for i in big))


if __name__ == "__main__":
    main(sys.argv[1])
