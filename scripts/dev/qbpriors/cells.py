"""QB priors: each constant read on RB+WR+TE and per cell (reports/derivation_protocol.md), from the saved walks.

    QBP_OUT=<scratch> python scripts/dev/qbpriors/cells.py [--record] [--joint]

Per constant: the curve, the three readings on 2021-25 (nested pick, pooled optimum with a team-game bootstrap
interval, plateau centre), the derived value, its protocol.verdict (pooled 2021-26, 2026 held out, QB-change rows),
pick-right, and every cell's own optimum with the interaction test. Writes QBP_OUT/qbp_results.json and prints the
report's tables. The reading code is redo R4's (scripts/dev/r4/cells.py), one value for the three positions.
Offline, numpy; not read by any build."""
from __future__ import annotations

import json
import math
import sys

import numpy as np

import qbrun as QR

S, P, OM = QR.S, QR.P, QR.OM
C, E = S.C, S.E
import pairwise  # noqa: E402

SEASONS = list(E.TARGETS)
DERIVE = [y for y in SEASONS if y < 2026]
MIN_CELL, BOOT = 300, 400
SKILL = ("RB", "WR", "TE")
CELLS = ("qbchg", "newqb", "vet", "wk1_6", "wk7_12", "wk13_17", "starter", "rest", "RB", "WR", "TE")
BOUND = "qbchg"


def stat(d, cl):
    n = len(d)
    if n == 0:
        return 0.0, None
    m = d.mean()
    _, inv = np.unique(cl, return_inverse=True)
    s = np.bincount(inv, d - m)
    g = len(s)
    se = math.sqrt(g / max(g - 1, 1) * float((s ** 2).sum())) / n if g > 1 else None
    return float(m), se


def gain(ctx, L, mask, i, j, seasons=SEASONS):
    """row j of L against row i on mask: % of MAE and z, seasons at equal weight, clustered by team-game."""
    D, cl = ctx["D"], ctx["cl"]
    gs, ses, ma = [], [], []
    for y in seasons:
        k = mask & (D.season == y)
        if not k.any():
            continue
        g, se = stat(L[i, k] - L[j, k], cl[k])
        gs.append(g); ses.append(se or 0.0); ma.append(L[i, k].mean())
    if not gs:
        return None
    w = 1.0 / len(gs)
    g, se = sum(gs) * w, math.sqrt(sum((w * s) ** 2 for s in ses))
    return {"pct": g / (sum(ma) * w), "gain": g, "se": se, "z": (g / se if se else 0.0), "n": int(mask.sum())}


class Fam:
    def __init__(self, ctx, fam, positions):
        D = ctx["D"]
        self.fam, self.ctx = fam, ctx
        self.grid, self.pred = [], {}
        for v in QR.grid(fam):
            if v == QR.TODAY[fam]:
                pr = ctx["base"]
            else:
                f = S.OUT / f"pred_{S.fname(QR.vname(fam, v)[0])}.npy"
                if not f.exists():
                    continue
                pr = np.load(f)
            self.grid.append(v)
            self.pred[v] = pr
        m = D.graded & np.isin(D.pos, positions) & np.isin(D.season, SEASONS)
        for pr in self.pred.values():
            m &= ~np.isnan(pr)
        self.m = m
        self.L = np.vstack([np.abs(self.pred[v] - D.actual) for v in self.grid])
        self.today = self.grid.index(QR.TODAY[fam])
        self.moves = any(not np.array_equal(self.L[i][m], self.L[self.today][m]) for i in range(len(self.grid)))

    def mae(self, mask, seasons):
        D = self.ctx["D"]
        per = [self.L[:, mask & (D.season == y)].mean(axis=1) for y in seasons if (mask & (D.season == y)).any()]
        return np.mean(per, axis=0) if per else None

    def gain(self, mask, i, j, seasons=SEASONS):
        return gain(self.ctx, self.L, mask, i, j, seasons)

    def best(self, mae):
        t = QR.TODAY[self.fam]
        return min(range(len(self.grid)), key=lambda i: (round(float(mae[i]), 9), abs(self.grid[i] - t)))

    def plateau(self, mask, seasons):
        mae = self.mae(mask, seasons)
        b = self.best(mae)
        inside = []
        for i in range(len(self.grid)):
            g = self.gain(mask, i, b, seasons)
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
        D, cl = self.ctx["D"], self.ctx["cl"]
        tot = {k: [] for k in masks}
        for y in seasons:
            ky = self.m & (D.season == y)
            ids, inv = np.unique(cl[ky], return_inverse=True)
            w = rng.multinomial(len(ids), np.full(len(ids), 1.0 / len(ids)), size=BOOT).astype(float)
            for name, mk in masks.items():
                sub = mk[ky]
                if not sub.any():
                    continue
                sums = np.vstack([np.bincount(inv[sub], self.L[i, ky][sub], minlength=len(ids))
                                  for i in range(len(self.grid))])
                cnt = np.bincount(inv[sub], minlength=len(ids)).astype(float)
                den = w @ cnt
                den[den == 0] = np.nan
                tot[name].append((w @ sums.T) / den[:, None])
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
    known = ~np.isnan(Rc.cols.col("om_qstarts"))
    cells = {"qbchg": col("om_qchg") == 1, "newqb": known & (col("om_qstarts") < 8), "vet": col("om_qstarts") >= 8,
             "wk1_6": D.week <= 6, "wk7_12": (D.week >= 7) & (D.week <= 12), "wk13_17": D.week >= 13,
             "starter": rank <= 24, "rest": rank > 24, "RB": D.pos == "RB", "WR": D.pos == "WR", "TE": D.pos == "TE"}
    return {"D": D, "base": base, "cl": cl, "cells": cells}


def pick_right(D, m, a, b):
    out = []
    for pr in (a, b):
        rows = [((int(D.season[i]), int(D.week[i]), str(D.pos[i])), float(pr[i]), float(D.actual[i]))
                for i in np.where(m)[0]]
        out.append(pairwise.hit_rate(rows))
    return out


def fz(g):
    return "–" if not g else f"{100 * g['pct']:+.2f}% (z {g['z']:+.1f})"


def fpr(pr):
    return "–" if not pr else " → ".join(f"{100 * h['hit']:.2f}% (close {100 * h['close_hit']:.2f}%)" for h in pr)


def verdict(ctx, m, a, b):
    """protocol.verdict on the sound path: per-season comparisons (unrounded: these gains are under 0.001 points,
    below calibrate.compare's four decimals), the targeted rows = QB-change weeks."""
    D = ctx["D"]
    L = np.vstack([np.abs(a - D.actual), np.abs(b - D.actual)])
    per = {}
    for y in SEASONS:
        g = gain(ctx, L, m, 0, 1, [y])
        if g:
            ma = float(L[0, m & (D.season == y)].mean())
            per[y] = {"gain": g["gain"], "se": g["se"], "z": g["z"], "pct": g["pct"], "n": int((m & (D.season == y)).sum()),
                      "mae_a": ma, "mae_b": ma - g["gain"]}
    sub = gain(ctx, L, m & ctx["cells"][BOUND], 0, 1)
    v = P.verdict(per, subset=sub, sound=QR.SOUND)
    return {k: v.get(k) for k in ("adopt", "path", "reasons", "two_se", "small_win", "watch", "expected_realised",
                                  "realised_factor", "pooled", "wins_or_ties", "subset")}


def joint_report(ctx, name="DERIVED_QB joint", title="The switch walked (own_model.DERIVED_QB, every wired value on)"):
    D = ctx["D"]
    f = S.OUT / f"pred_{S.fname(name)}.npy"
    if not f.exists():
        return None
    j, base = np.load(f), ctx["base"]
    out = {}
    print(f"\n## {title}\n")
    print("| Rows | n | Pooled 21–26 | 2026 | QB-change rows | New QB rows | By season | Pick-right today → derived | "
          "QB-change rows pick-right | protocol.verdict | Expected realised |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for name, pos in (("RB+WR+TE", SKILL), ("RB", ("RB",)), ("WR", ("WR",)), ("TE", ("TE",)), ("QB", ("QB",)),
                      ("DEF", ("DEF",))):
        m = D.graded & np.isin(D.pos, pos) & np.isin(D.season, SEASONS) & ~np.isnan(j) & ~np.isnan(base)
        L = np.vstack([np.abs(base - D.actual), np.abs(j - D.actual)])
        if np.array_equal(L[0][m], L[1][m]):
            print(f"| {name} | {int(m.sum())} | not moved | | | | | | | | |")
            out[name] = {"moves": False}
            continue
        g = {c: gain(ctx, L, m & k, 0, 1) for c, k in (("all", m), ("qbchg", ctx["cells"]["qbchg"]),
                                                       ("newqb", ctx["cells"]["newqb"]))}
        g26 = gain(ctx, L, m, 0, 1, [2026])
        ys = " ".join(f"{y}:{100 * gain(ctx, L, m, 0, 1, [y])['pct']:+.2f}" for y in SEASONS)
        v = verdict(ctx, m, base, j)
        pr, prq = pick_right(D, m, base, j), pick_right(D, m & ctx["cells"]["qbchg"], base, j)
        er = v.get("expected_realised")
        print(f"| {name} | {int(m.sum())} | {fz(g['all'])} | {fz(g26)} | {fz(g['qbchg'])} | {fz(g['newqb'])} | {ys} | "
              f"{fpr(pr)} | {fpr(prq)} | {'adopt, ' + str(v['path']) if v['adopt'] else 'no: ' + '; '.join(v['reasons'] or [])} | "
              f"{er} |")
        out[name] = {"moves": True, "pooled": g["all"], "y2026": g26, "qbchg": g["qbchg"], "newqb": g["newqb"],
                     "verdict": v, "pick_right": pr, "pick_right_qbchg": prq,
                     "mean_abs_move": float(np.abs(j[m] - base[m]).mean()),
                     "mean_abs_move_qbchg": float(np.abs(j - base)[m & ctx["cells"]["qbchg"]].mean()),
                     "share_moved_0.5": float((np.abs(j - base)[m] >= 0.5).mean()),
                     "share_moved_0.5_qbchg": float((np.abs(j - base)[m & ctx["cells"]["qbchg"]] >= 0.5).mean())}
        print(f"  - {name} moves: mean |change| {out[name]['mean_abs_move']:.3f} pts (QB-change rows "
              f"{out[name]['mean_abs_move_qbchg']:.3f}); rows moved 0.5+ {100 * out[name]['share_moved_0.5']:.1f}% "
              f"(QB-change rows {100 * out[name]['share_moved_0.5_qbchg']:.1f}%)")
    return out


def main():
    ctx = context()
    D, rng, res = ctx["D"], np.random.default_rng(12), {}
    reg = P.Registry(QR.REG)
    summary, cellrows = [], []
    print("Cell sizes (graded RB/WR/TE rows 2021-26): " + ", ".join(
        f"{c} {int((D.graded & np.isin(D.pos, SKILL) & np.isin(D.season, SEASONS) & ctx['cells'][c]).sum())}" for c in CELLS))
    for fam in QR.GRIDS:
        for other in ("QB", "K", "DEF"):
            Fo = Fam(ctx, fam, (other,))
            res[f"{fam}|{other}"] = {"moves": bool(Fo.moves)}
            if Fo.moves:
                cv = {str(v): Fo.gain(Fo.m, Fo.today, i) for i, v in enumerate(Fo.grid)}
                res[f"{fam}|{other}"]["curve"] = cv
                print(f"- {fam} moves {other} rows: " + "; ".join(f"{v}: {fz(c)}" for v, c in cv.items()))
        F = Fam(ctx, fam, SKILL)
        if not F.moves:
            res[fam] = {"moves": False}
            continue
        g, m, t = F.grid, F.m, F.today
        md = m & np.isin(D.season, DERIVE)
        curve = {v: F.gain(m, t, i) for i, v in enumerate(g)}
        curve_q = {v: F.gain(m & ctx["cells"]["qbchg"], t, i) for i, v in enumerate(g)}
        b25, inside, mid = F.plateau(md, DERIVE)
        picks = F.nested(m)
        flat = len(inside) * 2 >= len(g)
        inert = len(inside) == len(g)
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
        v_all, v_26, v_b = F.gain(m, t, prop), F.gain(m, t, prop, [2026]), F.gain(m & ctx["cells"][BOUND], t, prop)
        v_new = F.gain(m & ctx["cells"]["newqb"], t, prop)
        Ln = F.L[t].copy()
        for y, i in picks.items():
            k = D.season == y
            Ln[k] = F.L[i][k]
        nest = gain(ctx, np.vstack([F.L[t], Ln]), m & (D.season > SEASONS[0]), 0, 1, SEASONS[1:])
        zs = [v_all["z"], v_26["z"] if v_26 else None, v_b["z"] if v_b else 0.0]
        moved = g[prop] != g[t]
        passes = moved and all(z is not None and z >= -1 for z in zs) and not edge
        pv = verdict(ctx, m, F.pred[g[t]], F.pred[g[prop]]) if moved else None
        pr = pick_right(D, m, F.pred[g[t]], F.pred[g[prop]]) if moved else None
        prq = pick_right(D, m & ctx["cells"]["qbchg"], F.pred[g[t]], F.pred[g[prop]]) if moved else None
        rec = {"moves": True, "grid": g, "n": int(m.sum()), "curve": {str(v): curve[v] for v in g},
               "curve_qbchg": {str(v): curve_q[v] for v in g},
               "nested_picks": {str(y): g[i] for y, i in picks.items()}, "nested_path": nest,
               "opt_2021_25": g[b25], "interval": [g[lo], g[hi]], "plateau": [g[i] for i in inside],
               "plateau_centre": g[mid], "flat": flat, "inert": inert, "proposed": g[prop], "edge": edge,
               "verdict": {"pooled": v_all, "y2026": v_26, "bound": v_b, "newqb": v_new, "passes": passes,
                           "protocol": pv}, "pick_right": pr, "pick_right_qbchg": prq, "cells": {}}
        summary.append((fam, rec))
        for c in CELLS:
            mc_all = m & ctx["cells"][c]
            if c not in masks:
                rec["cells"][c] = {"n": int((md & ctx["cells"][c]).sum()), "thin": True}
                continue
            bc, ins_c, _ = F.plateau(masks[c], DERIVE)
            d = lg[bt[c]] - lg[bt["pos"]]
            sd = float(d.std())
            diff = float(lg[bc] - lg[b25])
            clo, chi = np.percentile(bt[c], [2.5, 97.5]).astype(int)
            own = abs(diff) > 2 * sd and bc != b25
            rec["cells"][c] = {"n": int(masks[c].sum()), "opt": g[bc], "interval": [g[clo], g[chi]],
                               "plateau": [g[i] for i in ins_c], "diff_log2": diff, "se_diff": sd, "own_value": own,
                               "vs_pos_2021_25": F.gain(masks[c], b25, bc, DERIVE),
                               "vs_pos_2026": F.gain(mc_all, b25, bc, [2026]), "today_to_prop": F.gain(mc_all, t, prop)}
            cellrows.append((fam, c, rec["cells"][c], g[b25]))
        res[fam] = rec
        if "--record" in sys.argv:
            reg.record(fam, f"{fam}: derived, by cell", {
                "derived": g[prop], "today": g[t], "passes": passes, "flat": flat, "inert": inert, "edge": edge,
                "pooled": v_all, "y2026": v_26, "qbchg": v_b, "protocol": pv})
            for v in g:
                if v != g[t]:
                    reg.record(fam, QR.vname(fam, v)[0], {"pooled": curve[v], "qbchg": curve_q[v]})

    print("\n## Per constant (today → derived), RB+WR+TE Base MAE\n")
    print("| Constant | Rows | Today | Nested picks 2022→26 | Optimum 21–25 [95% interval] | Plateau (within 1 SE) | Flat | "
          "Derived | Pooled 21–26 | 2026 (held out) | QB-change rows | New-QB rows | Nested path 22–26 | Pick-right today → "
          "derived | QB-change rows pick-right | Passes | protocol.verdict | Expected realised |")
    print("|" + "---|" * 18)
    for fam, r in summary:
        v = r["verdict"]
        pk = ", ".join(f"{x:g}" for x in r["nested_picks"].values())
        pv = v["protocol"]
        pvs = "–" if not pv else ("adopt, " + str(pv["path"]) if pv["adopt"] else "no: " + "; ".join(pv["reasons"] or []))
        print(f"| {fam} | {r['n']} | {QR.TODAY[fam]:g} | {pk} | {r['opt_2021_25']:g} [{r['interval'][0]:g}, "
              f"{r['interval'][1]:g}] | {min(r['plateau']):g}–{max(r['plateau']):g} ({len(r['plateau'])}/{len(r['grid'])}) | "
              f"{'inert' if r['inert'] else 'yes' if r['flat'] else 'no'} | **{r['proposed']:g}**{' (edge)' if r['edge'] else ''} | "
              f"{fz(v['pooled'])} | {fz(v['y2026'])} | {fz(v['bound'])} | {fz(v['newqb'])} | {fz(r['nested_path'])} | "
              f"{fpr(r['pick_right'])} | {fpr(r['pick_right_qbchg'])} | {'yes' if v['passes'] else 'no'} | {pvs} | "
              f"{(pv or {}).get('expected_realised')} |")
    print("\n## Curves (2021-26, % of MAE against today's value, + = better): all rows, then QB-change rows\n")
    for fam, r in summary:
        print(f"- {fam}: " + "; ".join(f"{v}: {100 * c['pct']:+.2f}% (z {c['z']:+.1f})" for v, c in r["curve"].items()))
        print(f"  - QB-change rows: " + "; ".join(f"{v}: {100 * c['pct']:+.2f}% (z {c['z']:+.1f})"
                                                  for v, c in r["curve_qbchg"].items() if c))
    print("\n## Cells (2021-25; own value only if |difference| > 2 SE)\n")
    print("| Constant | Cell | Rows | Pooled optimum | Cell optimum [95%] | Plateau | log2 difference | SE | Own value | "
          "Cell value v pooled, cell rows 21–25 | 2026 (held out) | Today → derived on the cell 21–26 |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for fam, c, r, b in cellrows:
        print(f"| {fam} | {c} | {r['n']} | {b:g} | {r['opt']:g} [{r['interval'][0]:g}, {r['interval'][1]:g}] | "
              f"{min(r['plateau']):g}–{max(r['plateau']):g} | {r['diff_log2']:+.2f} | {r['se_diff']:.2f} | "
              f"{'YES' if r['own_value'] else 'no'} | {fz(r['vs_pos_2021_25'])} | {fz(r['vs_pos_2026'])} | {fz(r['today_to_prop'])} |")
    thin = sorted({(c, r["cells"][c]["n"]) for _, r in summary for c in r["cells"] if r["cells"][c].get("thin")})
    print("\nThin cells (under 300 rows, borrow the pooled value): " + (", ".join(f"{c} ({n})" for c, n in thin) or "none"))
    if "--joint" in sys.argv:
        res["joint"] = joint_report(ctx)
        res["movers"] = joint_report(ctx, QR.MOVERS, f"Diagnostic: the three that move, together {QR.MOVERS_AT}")
        if "--record" in sys.argv and res["joint"]:
            reg.record("DERIVED_QB", "DERIVED_QB joint", res["joint"])
            if res["movers"]:
                reg.record("DERIVED_QB", QR.MOVERS, res["movers"])
    (S.OUT / "qbp_results.json").write_text(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    main()
