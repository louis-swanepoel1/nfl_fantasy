"""Side question: return yards in the Blend model's target and inputs (offline; numpy). Nothing is fixed here.

    .cache/venv/bin/python scripts/dev/healthy/returns_gap.py

Target: the matrix's y against nflverse PPR for the same game, and its slope on return yards / 15 (league: 1 point per 15
return yards). Inputs: which columns carry return yards. Bias: main's served number on rows by his return yards a game
this season before the row (the store's p_kickoff_return_yards_s + p_punt_return_yards_s, point-in-time).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "dev" / "blendfix2"))
sys.path.insert(0, str(HERE.parents[1]))

import common2 as C  # noqa: E402
import research_healthy as H  # noqa: E402


def main():
    games = {(g["season"], g["week"], g["pid"]): g for g in H.read_games()}
    names = {g["pid"]: g["name"] for g in games.values()}
    print("| Pos | Graded rows | Share of target points from returns | y − nflverse PPR per return point (slope) | "
          "Return columns in the matrix | Points-history columns with returns |\n|---|---|---|---|---|---|")
    bias = []
    for pos in ("WR", "RB", "TE"):
        I, M, S = C.load(pos)
        k = C.base_mask(M, S)
        look = [games.get((int(M.season[i]), int(M.week[i]), str(M.pid[i])), {}) for i in range(M.n)]
        ppr = np.array([g.get("ppr", np.nan) for g in look])
        ret = np.array([g.get("ret", np.nan) for g in look]) / 15
        ok = k & ~np.isnan(ppr)
        slope = np.linalg.lstsq(np.column_stack([np.ones(ok.sum()), ret[ok]]), (M.y - ppr)[ok], rcond=None)[0][1]
        rc = [c for c in M.cols if "return" in c]
        print(f"| {pos} | {int(ok.sum())} | {100 * np.nansum(ret[ok]) / M.y[ok].sum():.1f}% | {slope:.2f} | {len(rc)} "
              f"(kickoff/punt return yards and counts, every window) | none (`p_fantasy_points_ppr_*` is nflverse PPR) |")
        r = sum(np.nan_to_num(C.col(M, c)) for c in ("p_kickoff_return_yards_s", "p_punt_return_yards_s") if c in M.ci)
        sv = np.load(C.OUT / f"final_{pos}.npy") if pos != "RB" else S["shipL"]   # main's served number
        k = k & ~np.isnan(sv)
        for lo, hi, lab in ((0, 0.01, "none"), (0.01, 20, "under 20"), (20, 40, "20–40"), (40, 1e9, "40+")):
            m = k & (r >= lo) & (r < hi)
            bias.append(f"| {pos} | {lab} | {int(m.sum())} | {np.nanmean(ret[m]):.2f} | {np.median(M.y[m] - sv[m]):+.2f} | "
                        f"{100 * np.mean(M.y[m] > sv[m]):.0f}% | {sv[m].mean():.2f} | {M.y[m].mean():.2f} |")
        if pos == "WR":
            sh = [i for i in np.where(k & (M.season == 2026))[0] if "Shaheed" in names.get(str(M.pid[i]), "")]
            case = (f"Rashid Shaheed 2026 ({len(sh)} graded rows): actual {M.y[sh].mean():.1f} a game, of which returns "
                    f"{np.nanmean(ret[sh]):.1f}; main's served number {sv[sh].mean():.1f} a game; nflverse PPR {np.nanmean(ppr[sh]):.1f}.")
    print("\n| Pos | Return yards a game this season (before the row) | Rows | Return points that game | "
          "Median actual − served | Actual above served | Served mean | Actual mean |\n|---|---|---|---|---|---|---|---|")
    print("\n".join(bias))
    print("\n" + case)


if __name__ == "__main__":
    main()
