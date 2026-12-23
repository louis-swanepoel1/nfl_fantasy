"""Redo R4, part 2: the WR starter weight (blend_model.STARTER_W) derived by cell, from Stage 2's served frames
(one full rebuild of WR's walk-forward file per weight; scripts/dev/wrtests/stage2.py frame).

    python scripts/dev/r4/wrcells.py FRAME_DIR [--register] [--record]

Cells: the control's served rank in the week (1-12, 13-24, 25-36, 37+) x week band (1-6, 7-12, 13-17). Objectives:
served MAE and pick-right (pairwise.hit; pairs inside the cell's pool). Offline, numpy; not read by any build."""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2]))
import protocol as P  # noqa: E402

REG = HERE.parents[3] / "reports" / "registry" / "redo_r4_base_priors.jsonl"
IDEA = "wr_starter_weight_cells"
SEASONS = (2021, 2022, 2023, 2024, 2025, 2026)
DERIVE = SEASONS[:-1]
BOOT, MIN_CELL = 400, 300
SPEC = (
    "WR starter weight 1 + a (Stage 2's rebuilt frames; grid extended past a = 3 until the curve falls). Cells: served "
    "rank 1-12, 13-24, 25-36, 37+ and week bands 1-6, 7-12, 13-17, and their products where 300+ rows. Readings on "
    "2021-25 (2026 held out; Stage 2 already showed 2026 liking every weight, so 2026 is a confirmation that was "
    "seen): nested pick, pooled optimum with a team-game bootstrap interval, plateau centre. PROPOSED a (one value: "
    "the fit takes one weight): among the a whose all-WR error on 2021-25 is not worse than a = 0 by more than 1 SE "
    "(the owner's guard), the plateau of top-36 MAE (within 1 SE of the best); inside the plateau the a with the "
    "highest top-36 pick-right on 2021-25 (the co-objective), ties to the plateau centre. Sound path against a = 0: "
    "all WRs pooled 2021-26, 2026, and the top 36 (targeted) z all >= -1, and top-36 pick-right z >= -1. A rank band "
    "would get its own weight only if its optimum differs from the top-36 optimum by more than 2 SE of the "
    "difference (joint bootstrap); a = 0 is the control and scores 0.")


def stat(d, cl):
    n, m = len(d), d.mean()
    _, inv = np.unique(cl, return_inverse=True)
    s = np.bincount(inv, d - m)
    g = len(s)
    return float(m), (math.sqrt(g / max(g - 1, 1) * float((s ** 2).sum())) / n if g > 1 else 0.0)


def main():
    out = Path(sys.argv[1])
    reg = P.Registry(REG)
    if "--register" in sys.argv:
        if reg.entry(IDEA, "derived") is None:
            reg.register(IDEA, "derived", SPEC, primary=True)
        return
    F = {}
    for f in sorted(out.glob("frame_a*.npz")):
        F[float(f.stem[7:])] = dict(np.load(f, allow_pickle=True))
    grid = sorted(F)
    A = F[0.0]
    for a in grid:
        assert list(F[a]["key"]) == list(A["key"]) and np.array_equal(F[a]["y"], A["y"]), a
    y, sea, wk = A["y"], A["season"], A["week"]
    _, cl = np.unique(np.array([f"{s}-{w}-{t}" for s, w, t in zip(sea, wk, A["team"])]), return_inverse=True)
    base = A["served"]
    sw = sea * 100 + wk
    rk = np.zeros(len(y), int)
    for k in np.unique(sw):
        m = np.where(sw == k)[0]
        m = m[np.argsort(A["key"][m], kind="stable")]
        rk[m[np.argsort(-base[m], kind="stable")]] = np.arange(1, len(m) + 1)
    L = np.vstack([np.abs(F[a]["served"] - y) for a in grid])
    Sv = np.vstack([F[a]["served"] for a in grid])
    bands = {"1-12": rk <= 12, "13-24": (rk > 12) & (rk <= 24), "25-36": (rk > 24) & (rk <= 36), "37+": rk > 36,
             "top 24": rk <= 24, "top 36": rk <= 36, "all": rk > 0}
    weeks = {"wk 1-6": wk <= 6, "wk 7-12": (wk >= 7) & (wk <= 12), "wk 13-17": wk >= 13}
    cells = dict(bands)
    cells.update(weeks)
    for b in ("1-12", "13-24", "25-36", "top 36"):
        for w in weeks:
            cells[f"{b} x {w}"] = bands[b] & weeks[w]
    ev = {"teammate out": A["ev_teammate_out"], "QB change": A["ev_qb_change"], "new team": A["ev_new_team"],
          "returner": A["ev_returner"]}
    for n, m in ev.items():
        cells[f"top 36 x {n}"] = bands["top 36"] & m.astype(bool)

    def mae(mask, seasons):
        per = [L[:, mask & (sea == s)].mean(axis=1) for s in seasons if (mask & (sea == s)).any()]
        return np.mean(per, axis=0)

    def gain(mask, i, j, seasons=SEASONS):
        gs, ses, ma = [], [], []
        for s in seasons:
            k = mask & (sea == s)
            if k.sum() < 2:
                continue
            g, se = stat(L[i, k] - L[j, k], cl[k])
            gs.append(g); ses.append(se); ma.append(L[i, k].mean())
        w = 1.0 / len(gs)
        g, se = sum(gs) * w, math.sqrt(sum((w * s) ** 2 for s in ses))
        return {"pct": g / (sum(ma) * w), "gain": g, "se": se, "z": g / se if se else 0.0}

    def best(m):
        return min(range(len(grid)), key=lambda i: (round(float(m[i]), 9), grid[i]))

    def plateau(mask, seasons, cand=None):
        cand = list(range(len(grid))) if cand is None else cand
        m = mae(mask, seasons)
        b = min(cand, key=lambda i: (round(float(m[i]), 9), grid[i]))
        ins = [i for i in cand if i == b or (lambda g: g["gain"] <= g["se"])(gain(mask, i, b, seasons))]
        return b, ins

    def boot(masks, seasons, rng):
        tot = {k: [] for k in masks}
        for s in seasons:
            ky = sea == s
            ids, inv = np.unique(cl[ky], return_inverse=True)
            w = rng.multinomial(len(ids), np.full(len(ids), 1.0 / len(ids)), size=BOOT).astype(float)
            for name, mk in masks.items():
                sub = mk[ky]
                if not sub.any():
                    continue
                sums = np.vstack([np.bincount(inv[sub], L[i, ky][sub], minlength=len(ids)) for i in range(len(grid))])
                den = w @ np.bincount(inv[sub], minlength=len(ids)).astype(float)
                den[den == 0] = np.nan
                tot[name].append((w @ sums.T) / den[:, None])
        return {k: np.nanmean(np.array(v), axis=0).argmin(axis=1) for k, v in tot.items() if v}

    def pick(mask, seasons=SEASONS, close=None):
        """pick-right per grid value on the pairs inside mask (same week): rates, and z of each against a = 0
        (clustered by week). Pairs: both rows in mask; counted on the control's ordering pool, hit by each a's number."""
        tot, n = np.zeros(len(grid)), 0.0
        dif = []
        for k in np.unique(sw[mask & np.isin(sea, seasons)]):
            ix = np.where(mask & (sw == k))[0]
            if len(ix) < 2:
                continue
            i, j = np.triu_indices(len(ix), 1)
            a, b = ix[i], ix[j]
            if close is not None:
                kk = np.abs(base[a] - base[b]) <= close
                a, b = a[kk], b[kk]
            dy = np.sign(y[a] - y[b])
            dp = np.sign(Sv[:, a] - Sv[:, b])                    # value x pair
            h = np.where(dp == 0, 0.5, np.where(dy[None, :] == 0, 0.5, (dp == dy[None, :]).astype(float)))
            hs = h.sum(axis=1)
            tot += hs; n += len(a)
            dif.append(hs - hs[0])
        dif = np.array(dif)
        se = np.sqrt((dif ** 2).sum(axis=0))
        return {"pairs": int(n), "rate": tot / max(n, 1), "z": np.where(se > 0, dif.sum(axis=0) / np.where(se > 0, se, 1), 0.0)}

    rng = np.random.default_rng(4)
    dm = np.isin(sea, DERIVE)
    res = {"grid": grid, "cells": {}}
    masks = {n: m & dm for n, m in cells.items() if (m & dm).sum() >= MIN_CELL}
    bt = boot(masks, DERIVE, rng)
    g1 = np.array(grid) + 1.0
    lg = np.log2(g1)
    b36, _ = plateau(masks["top 36"], DERIVE)
    print(f"rows {len(y)}; grid a = {grid}; control exactly 0: {gain(cells['all'], 0, 0)['gain'] == 0}\n")
    print("## Cells (2021-25 readings; MAE % and pick-right against a = 0 on 2021-26)\n")
    print("| Cell | Rows 21–25 | MAE optimum a [95%] | Plateau a | Nested picks 22→26 | Pick-right optimum a (rate v a = 0) | "
          "log2 weight difference v top 36 | SE | Own value | " + " | ".join(f"a {a:g}" for a in grid[1:]) + " |")
    print("|---|---|---|---|---|---|---|---|---|" + "---|" * (len(grid) - 1))
    for n, m in cells.items():
        if n not in masks:
            res["cells"][n] = {"n": int((m & dm).sum()), "thin": True}
            continue
        b, ins = plateau(masks[n], DERIVE)
        lo, hi = np.percentile(bt[n], [2.5, 97.5]).astype(int)
        d = lg[bt[n]] - lg[bt["top 36"]]
        sd, diff = float(d.std()), float(lg[b] - lg[b36])
        own = abs(diff) > 2 * sd and b != b36
        picks = [grid[best(mae(m, [s for s in SEASONS if s < S]))] for S in SEASONS[1:]]
        pk = pick(m, DERIVE)
        pb = int(np.argmax(pk["rate"]))
        cur = [gain(m, 0, i) for i in range(1, len(grid))]
        pk6 = pick(m)
        res["cells"][n] = {"n": int(masks[n].sum()), "opt": grid[b], "interval": [grid[lo], grid[hi]],
                           "plateau": [grid[i] for i in ins], "nested": picks, "pick_opt": grid[pb],
                           "pick_rate": pk["rate"].tolist(), "pick_z_2021_26": pk6["z"].tolist(), "diff": diff, "se": sd,
                           "own": bool(own), "curve": cur}
        print(f"| {n} | {int(masks[n].sum())} | {grid[b]:g} [{grid[lo]:g}, {grid[hi]:g}] | {grid[ins[0]]:g}–{grid[ins[-1]]:g} "
              f"({len(ins)}/{len(grid)}) | {', '.join(f'{p:g}' for p in picks)} | {grid[pb]:g} ({100 * pk['rate'][pb]:.2f}% v "
              f"{100 * pk['rate'][0]:.2f}%) | {diff:+.2f} | {sd:.2f} | {'YES' if own else 'no'} | "
              + " | ".join(f"{100 * c['pct']:+.2f}% (z {c['z']:+.1f}); pick z {z:+.1f}" for c, z in zip(cur, pk6["z"][1:])) + " |")
    thin = [f"{n} ({c['n']})" for n, c in res["cells"].items() if c.get("thin")]
    print("\nThin cells (under 300 rows 2021-25): " + (", ".join(thin) or "none"))

    # ---- the proposed value (registered rule)
    allm, t36 = cells["all"] & dm, cells["top 36"] & dm
    cand = [i for i in range(len(grid)) if i == 0 or (lambda g: g["gain"] >= -g["se"])(gain(allm, 0, i, DERIVE))]
    b, ins = plateau(t36, DERIVE, cand)
    pk = pick(cells["top 36"], DERIVE)
    centre = ins[(len(ins) - 1) // 2]
    prop = max(ins, key=lambda i: (round(float(pk["rate"][i]), 6), -abs(i - centre)))
    print(f"\n## Proposed a\n\nGuard candidates (all WRs 2021-25 not worse than a = 0 by over 1 SE): "
          f"{[grid[i] for i in cand]}; top-36 MAE optimum {grid[b]:g}, plateau {[grid[i] for i in ins]} (centre "
          f"{grid[centre]:g}); top-36 pick-right 2021-25 by a: " + ", ".join(f"{grid[i]:g}: {100 * pk['rate'][i]:.2f}%" for i in ins)
          + f" -> **a = {grid[prop]:g} (weight {grid[prop] + 1:g}x)**")
    v = {"all": gain(cells["all"], 0, prop), "all_2026": gain(cells["all"], 0, prop, [2026]),
         "top36": gain(cells["top 36"], 0, prop), "top36_2026": gain(cells["top 36"], 0, prop, [2026]),
         "top36_2021_25": gain(cells["top 36"], 0, prop, DERIVE)}
    p6, p26, pc = pick(cells["top 36"]), pick(cells["top 36"], [2026]), pick(cells["top 36"], SEASONS, 3.0)
    fz = lambda g: f"{100 * g['pct']:+.2f}% (z {g['z']:+.1f})"  # noqa: E731
    pz = lambda p: f"{100 * p['rate'][0]:.2f}% → {100 * p['rate'][prop]:.2f}% (z {p['z'][prop]:+.1f})"  # noqa: E731
    passes = grid[prop] != 0 and min(v["all"]["z"], v["all_2026"]["z"], v["top36"]["z"], p6["z"][prop]) >= -1
    print(f"- All WRs 2021-26 {fz(v['all'])}; 2026 {fz(v['all_2026'])}\n- Top 36 2021-26 {fz(v['top36'])}; 2021-25 "
          f"{fz(v['top36_2021_25'])}; 2026 {fz(v['top36_2026'])}\n- Top-36 pick-right 2021-26 {pz(p6)}; 2026 {pz(p26)}; "
          f"close calls {pz(pc)}\n- Sound path (all, 2026, top 36 and pick-right z >= -1, a != 0): "
          f"{'PASSES' if passes else 'does not pass'}")
    res["proposed"] = {"a": grid[prop], "cand": [grid[i] for i in cand], "plateau": [grid[i] for i in ins],
                       "verdict": v, "pick36": [float(p6["rate"][0]), float(p6["rate"][prop]), float(p6["z"][prop])],
                       "pick36_2026": [float(p26["rate"][0]), float(p26["rate"][prop]), float(p26["z"][prop])],
                       "passes": bool(passes)}
    (out / "r4_wr_results.json").write_text(json.dumps(res, indent=1, default=float))
    if "--record" in sys.argv:
        reg.record(IDEA, "derived", {"a": grid[prop], "passes": bool(passes), "all": v["all"], "top36": v["top36"],
                                     "all_2026": v["all_2026"], "summary": f"a {grid[prop]:g}: all {fz(v['all'])}, top 36 "
                                     f"{fz(v['top36'])}, pick-right {pz(p6)}"})


if __name__ == "__main__":
    main()
