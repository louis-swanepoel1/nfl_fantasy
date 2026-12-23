"""Recency research, the second reading of "recent form": this season's results against everything older (last
season, the career, draft capital, the experts). Does the Blend's served number sit too far from what the player
has scored this season? (offline; numpy). reports/research_recency_weight.md.

    python3 scripts/dev/recency/blend_level.py       # .cache/recency/blend_level.json

gap = his points a game (PPR, the store's column) over a window minus the served number, on rows with 4+ season
games (0 elsewhere). Registered before scoring (14 Dec 2026): walk-forward served + b x gap, b by least absolute
deviations on earlier weeks (blend_lean.walk), for the season (PRIMARY "to season"), the last 4 games, a 2-game
half-life and the last game; and "to season, by games" (4-7 / 8+ season games, own b). Ex post: the error curve
on a fixed grid of the lean. Identical graded rows, paired, clustered by team-game, seasons pooled equally.
"""
from __future__ import annotations

import json

import numpy as np

import blend_lean as BL
import rec_common as RC

C2 = BL.C2
LAMS = (-0.2, -0.1, -0.05, 0.0, 0.05, 0.1, 0.2, 0.3, 0.5)


def main():
    import train_blend as TB
    res = {}
    for pos in ("RB", "WR", "TE"):
        I = TB.Inputs(pos, root=BL.MAT, wf_dir=BL.WF)
        M = I.M
        base = np.load(RC.WORK / f"blend_served_{pos}.npy")
        champ = np.asarray(I.wf("champ"), float)
        k = M.graded & np.isin(M.season, C2.T) & ~np.isnan(base) & ~np.isnan(champ)
        n = np.nan_to_num(C2.col(M, "p_games_s_n"))
        G = {}
        for w, lab in (("s", "season"), ("l4", "last 4"), ("h2", "half-life 2"), ("l1", "last game")):
            g = C2.col(M, f"p_fantasy_points_ppr_{w}") - base
            G[lab] = np.where(np.isnan(g) | (n < 4), 0.0, g)
        top = C2.top_n(M, base, C2.STARTERS[pos], k)
        hot = k & (G["season"] > np.quantile(G["season"][k & (n >= 4)], 0.9))     # reporting: scoring well over our number
        print(f"\n### {pos}: {int(k.sum())} graded rows, {int((k & (n >= 4)).sum())} with 4+ season games")
        print(C2.HEADER.replace("Affected rows", "Top tenth of (season - served)").replace("Affected starters", "... starters"))
        res[pos] = {"variants": {}, "curve": {}}
        cands = {"control": (base, None)}
        for lab, g in G.items():
            cands[f"to {lab}" + (" (PRIMARY)" if lab == "season" else "")] = BL.walk(M, base, lambda tr, g=g: g[:, None], k)
        gs = G["season"]
        cands["to season, by games 4-7 / 8+"] = BL.walk(M, base, lambda tr: np.column_stack([gs * (n <= 7), gs * (n >= 8)]), k)
        cands["to season, starters / rest"] = BL.walk(M, base, lambda tr: np.column_stack([gs * top, gs * ~top]), k)
        for nm, (cand, b) in cands.items():
            r = C2.evaluate(M, pos, base, cand, k, hot)
            print(C2.row(nm, r) + (f" b {np.round(b, 3).tolist()}" if b is not None else ""))
            f = r["pooled"]
            res[pos]["variants"][nm] = {"pct": f["pct"], "z": f.get("z"), "won_or_tied": f["won_or_tied"],
                                        "seasons": {int(s): (d["pct"], d.get("z")) for s, d in f["seasons"].items()},
                                        "hot": {x: r["targeted"].get(x) for x in ("n", "pct", "z")},
                                        "top12": {x: r["top12"].get(x) for x in ("n", "pct", "z")},
                                        "top24": {x: r["top24"].get(x) for x in ("n", "pct", "z")},
                                        "two_se": r["two_se"], "sound": r["sound"],
                                        "b_last": None if b is None else np.round(b, 4).tolist()}
        print("ex post curve, % of MAE gained by served + lam x (window - served):")
        for lab, g in G.items():
            for sn, m in (("all", np.ones(M.n, bool)), ("hot tenth", hot), ("starters", top)):
                row = {lam: C2.cmp(M, base, np.maximum(base + lam * g, 0.0), k & m) for lam in LAMS}
                res[pos]["curve"][f"{lab}|{sn}"] = {str(l): (c.get("pct"), c.get("z")) for l, c in row.items()}
                print(f"  {lab:12s} {sn:9s} " + " ".join(f"{l:+.2f}:{100 * (c.get('pct') or 0):+.2f}" for l, c in row.items()))
        e = (M.y - base)
        print(f"  hot tenth: n {int(hot.sum())}, mean (season - served) {gs[hot].mean():+.2f}, mean (actual - served) {e[hot].mean():+.2f}, "
              f"median {np.median(e[hot]):+.2f}")
        res[pos]["hot"] = {"n": int(hot.sum()), "gap": float(gs[hot].mean()), "bias": float(e[hot].mean()), "median": float(np.median(e[hot]))}
    (RC.WORK / "blend_level.json").write_text(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    main()
