"""Recency research: the player-season view on the Blend's served number (offline; numpy).
reports/research_recency_weight.md.     python3 scripts/dev/recency/views.py   # .cache/recency/views.json

For the player-seasons whose season-long residual is in the top or bottom tenth (own_views.player_season_view:
8+ graded games, selection symmetric between the two numbers compared): how fast the served number catches up,
and whether a lean to recent form catches up faster. Compared with the served number:
  wf lean     served + b x (expected points at a 2-game half-life - the season's), b walk-forward (blend_lean)
  lean +0.2   the same gap at a fixed +0.2 (ex post, a heavy lean: a diagnostic of what a stronger lean would buy)
  lean +0.5   ... at +0.5
"""
from __future__ import annotations

import json
import sys

import numpy as np

import blend_lean as BL
import rec_common as RC

sys.path.insert(0, str(RC.ROOT / "scripts"))
import own_views as OV  # noqa: E402


def main():
    import train_blend as TB
    C2 = BL.C2
    res = {}
    for pos in ("RB", "WR", "TE"):
        I = TB.Inputs(pos, root=BL.MAT, wf_dir=BL.WF)
        M = I.M
        base = np.load(RC.WORK / f"blend_served_{pos}.npy")
        champ = np.asarray(I.wf("champ"), float)
        k = M.graded & np.isin(M.season, C2.T) & ~np.isnan(base) & ~np.isnan(champ)
        g = BL.gaps(M, pos)[BL.PRIMARY]
        wf, _ = BL.walk(M, base, lambda tr: g[:, None], k)
        nums = {"served": base, "wf lean": wf, "lean +0.2": np.maximum(base + 0.2 * g, 0), "lean +0.5": np.maximum(base + 0.5 * g, 0)}
        items = [dict({"key": str(M.pid[i]), "season": int(M.season[i]), "week": int(M.week[i]), "actual": float(M.y[i])},
                      **{n: float(v[i]) for n, v in nums.items()}) for i in np.where(k)[0]]
        res[pos] = {}
        print(f"\n### {pos}")
        print("| Against served | Side | Player-seasons | Served: bias games 1-4 / 5-8 / 9-12 / 13+ | Variant: same | "
              "Games to halve (served / variant) | Never halves (served / variant) | Late |residual| gain (z) |")
        print("|---|---|---|---|---|---|---|---|")
        for n in ("wf lean", "lean +0.2", "lean +0.5"):
            v = OV.player_season_view(items, "served", n)
            res[pos][n] = v
            for side in ("over", "under"):
                a, b = v[side]["served"], v[side][n]
                bb = lambda c: " / ".join(f"{c['bias_by_game'].get(x, 0):+.1f}" for x in ("1-4", "5-8", "9-12", "13-+"))  # noqa: E731
                print(f"| {n} | {side}-performers | {a['n']} | {bb(a)} | {bb(b)} | {a['halves_median']} / {b['halves_median']} | "
                      f"{a['never_halves']} / {b['never_halves']} | {v[side]['late_gain']:+.3f} (z {v[side]['late_z']}) |")
    (RC.WORK / "views.json").write_text(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    main()
