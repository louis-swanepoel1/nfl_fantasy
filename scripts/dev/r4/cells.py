"""Redo R4: each Base prior read per position and per cell (reports/derivation_protocol.md), from the saved walks.

    R4_OUT=<scratch>/s11 python scripts/dev/r4/cells.py [--record]

Per family x position: the curve, the three readings on 2021-25 (nested pick, pooled optimum with a team-game
bootstrap interval, plateau centre), the proposed value, its sound-path verdict (pooled 2021-26, 2026 held out, the
bound cell), pick-right, and every cell's own optimum with the interaction test. Writes R4_OUT/r4_results.json and
prints the report's tables. Offline, numpy; not read by any build."""
from __future__ import annotations

import json
import math
import sys

import numpy as np

import r4run as R4

S, P, OM = R4.S, R4.P, R4.OM
C, E = S.C, S.E
import pairwise  # noqa: E402

SEASONS = list(E.TARGETS)
DERIVE = [y for y in SEASONS if y < 2026]
MIN_CELL, BOOT = 300, 400
SOUND = "a prior's strength is a quantity the data can measure where it binds (thin histories)"
CELLS = ("early", "rookie", "new_team", "back2", "lowvol", "starter", "rest", "wk1_6", "wk7_12", "wk13_17",
         "mate_out")


def stat(d, cl):
    """mean and clustered SE of paired differences d (clusters cl, ints)."""
    n = len(d)
    if n == 0:
        return 0.0, None
    m = d.mean()
    _, inv = np.unique(cl, return_inverse=True)
    s = np.bincount(inv, d - m)
    g = len(s)
    se = math.sqrt(g / max(g - 1, 1) * float((s ** 2).sum())) / n if g > 1 else None
    return float(m), se


class Fam:
    def __init__(self, ctx, fam, pos):
        D = ctx["D"]
        self.fam, self.pos, self.ctx = fam, pos, ctx
        self.grid, self.pred = [], {}
        for v in R4.grid(fam):
            if v == R4.TODAY[fam] and fam not in R4.PROXY:
                pr = ctx["base"]
            else:
                f = S.OUT / f"pred_{S.fname(R4.vname(fam, v)[0])}.npy"
                if not f.exists():
                    continue
                pr = np.load(f)
            self.grid.append(v)
            self.pred[v] = pr
        m = D.graded & (D.pos == pos) & np.isin(D.season, SEASONS)
        for pr in self.pred.values():
            m &= ~np.isnan(pr)
        self.m = m
        self.L = np.vstack([np.abs(self.pred[v] - D.actual) for v in self.grid])     # value x row
        self.today = self.grid.index(R4.TODAY[fam])
        self.moves = any(not np.array_equal(self.L[i][m], self.L[self.today][m]) for i in range(len(self.grid)))

    def mae(self, mask, seasons):
        """equal-season-weight MAE per grid value on mask."""
        D = self.ctx["D"]
        per = [self.L[:, mask & (D.season == y)].mean(axis=1) for y in seasons if (mask & (D.season == y)).any()]
        return np.mean(per, axis=0) if per else None

    def gain(self, mask, i, j, seasons=SEASONS):
        """value j against value i on mask: (% of MAE, z), seasons at equal weight, clustered by team-game."""
        D, cl = self.ctx["D"], self.ctx["cl"]
        gs, ses, ma = [], [], []
        for y in seasons:
            k = mask & (D.season == y)
            if not k.any():
                continue
            g, se = stat(self.L[i, k] - self.L[j, k], cl[k])
            gs.append(g); ses.append(se or 0.0); ma.append(self.L[i, k].mean())
        if not gs:
            return None
        w = 1.0 / len(gs)
        g, se = sum(gs) * w, math.sqrt(sum((w * s) ** 2 for s in ses))
        return {"pct": g / (sum(ma) * w), "gain": g, "se": se, "z": (g / se if se else 0.0), "n": int(mask.sum())}

    def best(self, mae):
        t = R4.TODAY[self.fam]
        return min(range(len(self.grid)), key=lambda i: (round(float(mae[i]), 9), abs(self.grid[i] - t)))

    def plateau(self, mask, seasons):
        mae = self.mae(mask, seasons)
        b = self.best(mae)
        inside = []
        for i in range(len(self.grid)):
            g = self.gain(mask, i, b, seasons)           # how much the best beats value i
            if i == b or g["gain"] <= (g["se"] or 0.0):
                inside.append(i)
        mid = inside[(len(inside) - 1) // 2] if len(inside) % 2 else min(
            inside[len(inside) // 2 - 1: len(inside) // 2 + 1], key=lambda i: abs(i - b))
        return b, inside, mid

    def nested(self, mask):
        picks = {}
        for y in SEASONS[1:]:
            mae = self.mae(mask, [s for s in SEASONS if s < y])
            if mae is not None:
                picks[y] = self.best(mae)
        return picks

    def boot(self, masks, seasons, rng):
        """argmin index per bootstrap draw for each mask (the same team-game draw for all)."""
        D, cl = self.ctx["D"], self.ctx["cl"]
        tot = {k: [] for k in masks}
        for y in seasons:
            ky = self.m & (D.season == y)
            ids, inv = np.unique(cl[ky], return_inverse=True)
            w = rng.multinomial(len(ids), np.full(len(ids), 1.0 / len(ids)), size=BOOT).astype(float)   # draw x cluster
            for name, mk in masks.items():
                sub = mk[ky]
                if not sub.any():
                    continue
                sums = np.vstack([np.bincount(inv[sub], self.L[i, ky][sub], minlength=len(ids))
                                  for i in range(len(self.grid))])               # value x cluster
                cnt = np.bincount(inv[sub], minlength=len(ids)).astype(float)
                den = w @ cnt
                den[den == 0] = np.nan
                tot[name].append((w @ sums.T) / den[:, None])                    # draw x value
        return {k: np.nanmean(np.array(v), axis=0).argmin(axis=1) for k, v in tot.items() if v}


def context():
    Rc = S.Ctx()
    D, base = Rc.D, np.load(S.OUT / "base.npy")
    _, cl = np.unique(D.cluster, return_inverse=True)
    col = lambda n: np.nan_to_num(Rc.cols.col(n), nan=0.0)  # noqa: E731
    rank = np.full(D.n, 999.0)
    key = D.season * 100 + D.week
    for p in OM.POSITIONS:
        for k in np.unique(key[D.pos == p]):
            ix = np.where((key == k) & (D.pos == p) & ~np.isnan(base))[0]
            rank[ix[np.argsort(-base[ix], kind="stable")]] = np.arange(1, len(ix) + 1)
    hasg = ~np.isnan(Rc.cols.col("om_g"))
    cells = {"early": hasg & (col("om_g") < 4), "rookie": col("om_rookie") == 1, "new_team": col("om_newteam") == 1,
             "back2": (col("om_back") == 1) & (col("om_miss") >= 2), "lowvol": base < 6, "starter": rank <= 24,
             "rest": rank > 24, "wk1_6": D.week <= 6, "wk7_12": (D.week >= 7) & (D.week <= 12), "wk13_17": D.week >= 13,
             "mate_out": col("om_mate_out") == 1}
    return {"D": D, "base": base, "cl": cl, "cells": cells}


def pick_right(D, m, a, b):
    out = []
    for pr in (a, b):
        rows = [((int(D.season[i]), int(D.week[i])), float(pr[i]), float(D.actual[i])) for i in np.where(m)[0]]
        out.append(pairwise.hit_rate(rows))
    return out


def fz(g):
    return "–" if not g else f"{100 * g['pct']:+.2f}% (z {g['z']:+.1f})"


def main():
    ctx = context()
    D, rng, res = ctx["D"], np.random.default_rng(4), {}
    reg = P.Registry(R4.REG)
    summary, cellrows = [], []
    fams = list(R4.PROXY) if "--proxy" in sys.argv else list(R4.GRIDS)
    for fam in fams:
        for pos in ("QB", "RB", "WR", "TE", "K", "DEF"):
            F = Fam(ctx, fam, pos)
            if not F.moves:
                res[f"{fam}|{pos}"] = {"moves": False}
                continue
            g, m, t = F.grid, F.m, F.today
            md = m & np.isin(D.season, DERIVE)
            curve = {v: F.gain(m, t, i) for i, v in enumerate(g)}
            b25, inside, mid = F.plateau(md, DERIVE)
            b26 = F.best(F.mae(m, SEASONS))
            picks = F.nested(m)
            flat = len(inside) * 2 >= len(g)
            prop = mid if flat else picks[2026]
            edge = prop in (0, len(g) - 1) or b25 in (0, len(g) - 1)
            masks = {"pos": md}
            for c in CELLS:
                mc = md & ctx["cells"][c]
                if mc.sum() >= MIN_CELL:
                    masks[c] = mc
            bt = F.boot(masks, DERIVE, rng)
            lg = np.log2(np.array(g, float))
            lo, hi = np.percentile(bt["pos"], [2.5, 97.5]).astype(int)
            bound = ctx["cells"][R4.BOUND[fam]]
            v_all, v_26, v_b = F.gain(m, t, prop), F.gain(m, t, prop, [2026]), F.gain(m & bound, t, prop)
            # nested path, out of sample (each season at the value its earlier seasons chose)
            Ln = F.L[t].copy()
            for y, i in picks.items():
                k = D.season == y
                Ln[k] = F.L[i][k]
            nest = Fam.gain(type("X", (), {"L": np.vstack([F.L[t], Ln]), "ctx": ctx})(), m & (D.season > SEASONS[0]), 0, 1,
                            SEASONS[1:])
            zs = [v_all["z"], v_26["z"] if v_26 else None, v_b["z"] if v_b else 0.0]
            passes = g[prop] != g[t] and all(z is not None and z >= -1 for z in zs) and not edge
            pr = pick_right(D, m, F.pred[g[t]], F.pred[g[prop]]) if g[prop] != g[t] else None
            rec = {"moves": True, "grid": g, "n": int(m.sum()), "curve": {str(v): curve[v] for v in g},
                   "nested_picks": {str(y): g[i] for y, i in picks.items()}, "nested_path": nest,
                   "opt_2021_25": g[b25], "opt_2021_26": g[b26], "interval": [g[lo], g[hi]],
                   "plateau": [g[i] for i in inside], "plateau_centre": g[mid], "flat": flat, "proposed": g[prop],
                   "edge": edge, "verdict": {"pooled": v_all, "y2026": v_26, "bound": v_b, "bound_cell": R4.BOUND[fam],
                                             "passes": passes}, "pick_right": pr, "cells": {}}
            summary.append((fam, pos, rec))
            for c in CELLS:
                mc_all = m & ctx["cells"][c]
                if c not in masks:
                    rec["cells"][c] = {"n": int((md & ctx["cells"][c]).sum()), "thin": True}
                    continue
                bc, ins_c, mid_c = F.plateau(masks[c], DERIVE)
                d = lg[bt[c]] - lg[bt["pos"]]
                sd = float(d.std())
                diff = float(lg[bc] - lg[b25])
                clo, chi = np.percentile(bt[c], [2.5, 97.5]).astype(int)
                own = abs(diff) > 2 * sd and bc != b25
                # the cell's own optimum against the position's, on the cell: 2021-25 (where it was read) and 2026 (held out)
                g_in = F.gain(masks[c], b25, bc, DERIVE)
                g_26 = F.gain(mc_all, b25, bc, [2026])
                rec["cells"][c] = {"n": int(masks[c].sum()), "opt": g[bc], "interval": [g[clo], g[chi]],
                                   "plateau": [g[i] for i in ins_c], "diff_log2": diff, "se_diff": sd, "own_value": own,
                                   "vs_pos_2021_25": g_in, "vs_pos_2026": g_26,
                                   "today_to_prop": F.gain(mc_all, t, prop)}
                cellrows.append((fam, pos, c, rec["cells"][c], g[b25]))
            res[f"{fam}|{pos}"] = rec
    (S.OUT / ("r4_proxy_results.json" if "--proxy" in sys.argv else "r4_results.json")).write_text(json.dumps(res, indent=1, default=float))

    print("## Per position (today -> derived)\n")
    print("| Constant | Pos | Rows | Today | Nested picks 2022→26 | Optimum 21–25 [95% interval] | Plateau (within 1 SE) | "
          "Flat | Derived | Pooled 21–26 | 2026 (held out) | Bound cell | Nested path 22–26 | Pick-right today → derived | Passes |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for fam, pos, r in summary:
        v = r["verdict"]
        pk = ", ".join(f"{x:g}" for x in r["nested_picks"].values())
        pr = "–" if not r["pick_right"] else " → ".join(
            f"{100 * h['hit']:.2f}% (close {100 * h['close_hit']:.2f}%)" for h in r["pick_right"])
        print(f"| {fam} | {pos} | {r['n']} | {R4.TODAY[fam]:g} | {pk} | {r['opt_2021_25']:g} [{r['interval'][0]:g}, "
              f"{r['interval'][1]:g}] | {min(r['plateau']):g}–{max(r['plateau']):g} ({len(r['plateau'])}/{len(r['grid'])}) | "
              f"{'yes' if r['flat'] else 'no'} | **{r['proposed']:g}**{' (edge)' if r['edge'] else ''} | {fz(v['pooled'])} | "
              f"{fz(v['y2026'])} | {v['bound_cell']}: {fz(v['bound'])} | {fz(r['nested_path'])} | {pr} | "
              f"{'yes' if v['passes'] else 'no'} |")
    print("\n## Curves (pooled 2021-26, % of MAE against today's value, + = better)\n")
    for fam, pos, r in summary:
        print(f"- {fam} {pos}: " + "; ".join(f"{v}: {100 * c['pct']:+.2f}% (z {c['z']:+.1f})" for v, c in r["curve"].items()))
    print("\n## Cells (2021-25; own value only if |difference| > 2 SE)\n")
    print("| Constant | Pos | Cell | Rows | Position optimum | Cell optimum [95%] | Plateau | log2 difference | SE | Own value | "
          "Cell value v position's, cell rows 21–25 | 2026 (held out) | Today → derived on the cell 21–26 |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for fam, pos, c, r, b in cellrows:
        print(f"| {fam} | {pos} | {c} | {r['n']} | {b:g} | {r['opt']:g} [{r['interval'][0]:g}, {r['interval'][1]:g}] | "
              f"{min(r['plateau']):g}–{max(r['plateau']):g} | {r['diff_log2']:+.2f} | {r['se_diff']:.2f} | "
              f"{'YES' if r['own_value'] else 'no'} | {fz(r['vs_pos_2021_25'])} | {fz(r['vs_pos_2026'])} | {fz(r['today_to_prop'])} |")
    thin = sorted({(pos, c, r["cells"][c]["n"]) for fam, pos, r in summary for c in r["cells"] if r["cells"][c].get("thin")})
    print("\nThin cells (under 300 rows, borrow the position's value): " + ", ".join(f"{p} {c} ({n})" for p, c, n in thin))


if __name__ == "__main__":
    main()
