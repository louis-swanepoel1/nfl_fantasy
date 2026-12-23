"""qb_context's priors derived (reports/derive_qb_priors.md; inventory row 12, the qb_context half).

    QBP_OUT=<scratch> python scripts/dev/qbpriors/qctx.py [--record]

qb_context.SHRINK_DB, PRIOR, EPA_PRIOR, FORM_GAMES, FORM_SHRINK_DB, FORM_SHRINK_GAMES and WINDOW feed no model input
(model.py: "display only"): they shape the QB quality index on the page (players[].qb.quality, the trade note) and,
for WINDOW, the "new QB" flag and qb_context.out_starter. So the objective is the quantity each one estimates:
  quality ratio  his passing points per dropback against the league's, in the game he then started
  EPA            his EPA per dropback against the league's, same game
  form           the same rate from his last FORM_GAMES games shrunk to his baseline; and his fantasy points a start
  WINDOW         whether a starter ruled out for m straight team games starts again on his return
Every started game 2021-26 (the QB with the most dropbacks, 10+), each rated only on games before it (the module's
own point-in-time readers). Error is dropback-weighted squared error for the rates (the index is a mean rate; the
weighted absolute error is printed beside it) and absolute error for points a start; paired, clustered by QB-season.
Offline, numpy, cache only (never downloads). Not read by any build."""
from __future__ import annotations

import json
import math
import os
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2]))

import protocol as P  # noqa: E402
import qb_context as Q  # noqa: E402
import qb_context_eval as QE  # noqa: E402
import status as AV  # noqa: E402

OUT = Path(os.environ.get("QBP_OUT", "/tmp/qbpriors"))
REG = QE.ROOT / "reports" / "registry" / "derive_qb_priors.jsonl"
SEASONS, DERIVE = list(range(2021, 2027)), list(range(2021, 2026))
GRID = {
    "SHRINK_DB": [25, 50, 75, 100, 150, 200, 300, 450, 700, 1000, 1500],
    "PRIOR": [0.60, 0.70, 0.75, 0.80, 0.85, 0.90, 0.95, 1.00, 1.05],
    "EPA_PRIOR": [-0.20, -0.16, -0.12, -0.08, -0.04, 0.0, 0.04, 0.08],
    "FORM_GAMES": [1, 2, 3, 4, 5, 6],
    "FORM_SHRINK_DB": [25, 50, 100, 200, 400, 800, 1600, 3200, 1e9],      # 1e9 = his baseline only (form says nothing)
    "FORM_SHRINK_GAMES": [0.5, 1, 2, 3, 5, 8, 12, 20, 1e9],
}
# Round 2 (registered after the first read, before its scores): optima refined at half the step, edges extended
# (PRIOR past 1.05 for veterans, FORM_GAMES past 6), and the split the first read's interaction test called for:
# PRIOR and EPA_PRIOR each with its own value for a new QB (under 8 earlier starts) and for a veteran.
REFINE = {
    "SHRINK_DB": [125, 175, 250], "PRIOR": [0.50, 0.65, 1.10, 1.15, 1.20, 1.30],
    "EPA_PRIOR": [-0.14, -0.10, -0.06, -0.02, 0.02], "FORM_GAMES": [8, 10], "FORM_SHRINK_DB": [300, 600],
    "FORM_SHRINK_GAMES": [4, 6],
}
GRID = {k: sorted(set(v) | set(REFINE.get(k, []))) for k, v in GRID.items()}
GRID.update({
    "WINDOW": [1, 2, 3, 4, 5, 6, 8, 10, 12],
})
TODAY = {"SHRINK_DB": 150, "PRIOR": 0.85, "EPA_PRIOR": -0.08, "FORM_GAMES": 3, "FORM_SHRINK_DB": 100,
         "FORM_SHRINK_GAMES": 3, "WINDOW": 6,
         "PRIOR_NEW": 0.85, "PRIOR_VET": 0.85, "EPA_PRIOR_NEW": -0.08, "EPA_PRIOR_VET": -0.08}
SPEC2 = (f"round 2, registered after round 1's read: grids refined and extended by {json.dumps(REFINE)}; and the split "
         "round 1's interaction test called for (PRIOR and EPA_PRIOR differ between new QBs and veterans by more than "
         "2 SE): SHRINK_DB x PRIOR_NEW x PRIOR_VET and SHRINK_DB x EPA_PRIOR_NEW x EPA_PRIOR_VET on the same grids, "
         "new = under 8 earlier starts with 10+ dropbacks; same readings, proposal rule and bars. Diagnostic only: "
         "the same split at cuts of 4, 12, 16 and 24 starts.")
SOUND = "how far a QB's own record is trusted over the league's is a rate the data can measure on his next start"
SPEC = (f"qb_context priors, grids {json.dumps(GRID)} (today {json.dumps(TODAY)}). Rows: every started game 2021-26 "
        "(most dropbacks for his team, 10+), rated on earlier games only. Objectives: SHRINK_DB x PRIOR jointly, "
        "dropback-weighted squared error of the quality ratio against his passing points per dropback over the "
        "league's in that game; EPA_PRIOR (with SHRINK_DB) the same for EPA per dropback; FORM_GAMES x "
        "FORM_SHRINK_DB the same for the recent rate; FORM_SHRINK_GAMES absolute error of his fantasy points that "
        "start; WINDOW: the share of starters who start their first game back, by straight team games ruled out "
        "(derived = the longest absence at which half or more start again, bands of 30+ returns). Readings on "
        "2021-25 (2026 held out): nested walk-forward pick, optimum with a QB-season bootstrap interval, plateau "
        "centre (median grid value within 1 SE of the best, the other constant at its optimum). DERIVED = plateau "
        "centre when half the grid or more is inside (flat), else the 2021-25 nested pick. Cells: new QB (under 8 "
        "earlier starts) v veteran, QB-change weeks (he did not start the team's previous game), weeks 1-6/7-12/"
        "13-17; a cell under 300 starts borrows the pooled value; own value only beyond 2 SE of the difference. "
        "Primary = derived against today's through protocol.verdict, sound path (pooled, 2026, QB-change rows "
        "z >= -1), not a grid edge. No model number reads these, so no player-points MAE exists to score.")


def context():
    Q.pbp_qb_games = lambda f, season, current: json.loads((f.cache_dir / f"qbctx_pbp_{season}.json").read_text())
    f = QE.readonly_fetcher()
    cfg = json.loads((QE.ROOT / "config.json").read_text())
    league = json.loads((f.cache_dir / f"sleeper_league_{cfg['league_id']}.json").read_text())
    return QE.build_context(f, league)


def observations(ctx):
    obs = []
    for (s, w, team), qbs in sorted(ctx.games.items()):
        if s not in SEASONS or not qbs:
            continue
        g = ctx.game_starter(s, w, team)
        v = qbs[g]
        lp, le = ctx.league_rate(s, w)
        if v["db"] < Q.MIN_DROPBACKS or not lp:
            continue
        games = ctx._own_games(g, s, w)
        hp = he = hd = 0.0
        for gs, _, _, d, e, p, _ in games[:Q.QUALITY_GAMES]:
            k = 1.0 if gs == s else Q.PREV_SEASON_WEIGHT
            hp += k * p; he += k * e; hd += k * d
        prev = ctx.team_history(team, s, w, 1)
        chg = bool(prev) and ctx.game_starter(prev[0][0], prev[0][1], team) != g
        nst = sum(1 for x in ctx.qb_games.get(g, []) if (x[0] < s or x[0] == s and x[1] < w) and x[3] >= Q.MIN_DROPBACKS)
        obs.append({"s": s, "w": w, "g": g, "lp": lp, "le": le, "db": v["db"], "pts": v["pts"], "epa": v["epa"],
                    "fpts": v.get("fpts", 0.0), "hp": hp, "he": he, "hd": hd, "chg": chg, "nst": nst,
                    "hist": [(x[5], x[3], x[6]) for x in games[:20]]})
    return obs


def stat(d, cl):
    n = len(d)
    if n == 0:
        return 0.0, None
    m = d.mean()
    _, inv = np.unique(cl, return_inverse=True)
    s = np.bincount(inv, d - m)
    g = len(s)
    return float(m), (math.sqrt(g / max(g - 1, 1) * float((s ** 2).sum())) / n if g > 1 else None)


class Read:
    """L: grid cell x obs losses (already weighted); axes: the grid lists; today: index tuple."""

    def __init__(self, L, axes, today, A):
        self.L, self.axes, self.today, self.A = L, axes, today, A
        self.shape = tuple(len(a) for a in axes)

    def flat(self, idx):
        return int(np.ravel_multi_index(idx, self.shape))

    def mae(self, mask, seasons):
        per = [self.L[:, mask & (self.A["s"] == y)].mean(axis=1) for y in seasons if (mask & (self.A["s"] == y)).any()]
        return np.mean(per, axis=0)

    def gain(self, mask, i, j, seasons=SEASONS):
        gs, ses, ma, per = [], [], [], {}
        for y in seasons:
            k = mask & (self.A["s"] == y)
            if not k.any():
                continue
            g, se = stat(self.L[i, k] - self.L[j, k], self.A["cl"][k])
            gs.append(g); ses.append(se or 0.0); ma.append(self.L[i, k].mean())
            per[y] = {"gain": g, "se": se, "z": (g / se if se else 0.0), "pct": g / ma[-1] if ma[-1] else None, "n": int(k.sum()),
                      "mae_a": ma[-1], "mae_b": ma[-1] - g}
        if not gs:
            return None
        w = 1.0 / len(gs)
        g, se = sum(gs) * w, math.sqrt(sum((w * s) ** 2 for s in ses))
        return {"pct": g / (sum(ma) * w), "gain": g, "se": se, "z": (g / se if se else 0.0), "n": int(mask.sum()), "per": per}

    def best(self, mask, seasons):
        return int(np.argmin(np.round(self.mae(mask, seasons), 12)))

    def plateau(self, mask, seasons, axis):
        """grid indices of `axis` within 1 SE of the best, the other axes at the optimum; and the centre."""
        b = np.unravel_index(self.best(mask, seasons), self.shape)
        inside = []
        for i in range(self.shape[axis]):
            idx = list(b); idx[axis] = i
            g = self.gain(mask, self.flat(tuple(idx)), self.flat(b), seasons)
            if i == b[axis] or g["gain"] <= (g["se"] or 0.0):
                inside.append(i)
        mid = inside[(len(inside) - 1) // 2] if len(inside) % 2 else min(
            inside[len(inside) // 2 - 1: len(inside) // 2 + 1], key=lambda i: abs(i - b[axis]))
        return b, inside, mid

    def boot(self, masks, rng, n=400):
        """argmin (flat) per draw per mask, QB-season clusters resampled (the same draw for every mask)."""
        k0 = np.isin(self.A["s"], DERIVE)
        ids, inv = np.unique(self.A["cl"][k0], return_inverse=True)
        w = rng.multinomial(len(ids), np.full(len(ids), 1.0 / len(ids)), size=n).astype(float)
        out = {}
        for name, mk in masks.items():
            tot = []
            for y in DERIVE:
                sub = (mk & (self.A["s"] == y))[k0]
                if not sub.any():
                    continue
                sums = np.vstack([np.bincount(inv[sub], self.L[i, k0][sub], minlength=len(ids)) for i in range(self.L.shape[0])])
                cnt = np.bincount(inv[sub], minlength=len(ids)).astype(float)
                den = w @ cnt
                den[den == 0] = np.nan
                tot.append((w @ sums.T) / den[:, None])
            out[name] = np.nanmean(np.array(tot), axis=0).argmin(axis=1)
        return out


def fz(g):
    return "–" if not g else f"{100 * g['pct']:+.2f}% (z {g['z']:+.1f})"


def derive(name, R, cells, rng, names, res, reg, record):
    """Readings, proposal, verdict and the cell table for one (possibly joint) grid."""
    A = R.A
    allm = np.ones(len(A["s"]), bool)
    md = np.isin(A["s"], DERIVE)
    b25 = np.unravel_index(R.best(md, DERIVE), R.shape)
    picks = {y: np.unravel_index(R.best(allm, [s for s in SEASONS if s < y]), R.shape) for y in SEASONS[1:]}
    masks = {"all": md, **{c: md & k for c, k in cells.items() if (md & k).sum() >= 300}}
    bt = R.boot(masks, rng)
    prop, rows = [], []
    for ax, cname in enumerate(names):
        g = R.axes[ax]
        _, inside, mid = R.plateau(md, DERIVE, ax)
        flat = len(inside) * 2 >= len(g)
        p = mid if flat else picks[2026][ax]
        prop.append(p)
        bi = np.unravel_index(bt["all"], R.shape)[ax]
        lo, hi = np.percentile(bi, [2.5, 97.5]).astype(int)
        rows.append({"constant": cname, "today": TODAY[cname], "grid": g, "opt_2021_25": g[b25[ax]],
                     "interval": [g[lo], g[hi]], "plateau": [g[i] for i in inside], "flat": flat,
                     "inert": len(inside) == len(g), "nested_picks": {y: g[pk[ax]] for y, pk in picks.items()},
                     "derived": g[p], "edge": p in (0, len(g) - 1) or b25[ax] in (0, len(g) - 1)})
    prop = tuple(prop)
    t, pj = R.flat(R.today), R.flat(prop)
    v_all, v_26 = R.gain(allm, t, pj), R.gain(allm, t, pj, [2026])
    v_c = {c: R.gain(k, t, pj) for c, k in cells.items()}
    Ln = R.L[t].copy()
    for y, pk in picks.items():
        Ln[A["s"] == y] = R.L[R.flat(pk)][A["s"] == y]
    nest = Read(np.vstack([R.L[t], Ln]), [[0, 1]], (0,), A).gain(A["s"] > SEASONS[0], 0, 1, SEASONS[1:])
    moved = pj != t
    pv = None
    if moved:
        sub = v_c["qbchg"]
        pv = P.verdict(v_all["per"], subset={k: sub[k] for k in ("gain", "se", "z", "n")}, sound=SOUND)
        pv = {k: pv.get(k) for k in ("adopt", "path", "reasons", "expected_realised", "wins_or_ties")}
    zs = [v_all["z"], v_26["z"], v_c["qbchg"]["z"]]
    passes = moved and all(z >= -1 for z in zs) and not any(r["edge"] for r in rows if r["derived"] != r["today"])
    crow = []
    for c in cells:
        if c not in masks:
            crow.append({"cell": c, "n": int((md & cells[c]).sum()), "thin": True})
            continue
        bc = np.unravel_index(R.best(masks[c], DERIVE), R.shape)
        e = {"cell": c, "n": int(masks[c].sum()), "today_to_derived": v_c[c]}
        for ax, cname in enumerate(names):
            lg = np.log2(np.maximum(np.array(R.axes[ax], float) - min(0.0, min(R.axes[ax])) + (0.25 if min(R.axes[ax]) <= 0 else 0), 1e-9))
            d = lg[np.unravel_index(bt[c], R.shape)[ax]] - lg[np.unravel_index(bt["all"], R.shape)[ax]]
            diff, sd = float(lg[bc[ax]] - lg[b25[ax]]), float(d.std())
            e[cname] = {"opt": R.axes[ax][bc[ax]], "diff_log2": diff, "se": sd, "own_value": abs(diff) > 2 * sd and bc[ax] != b25[ax]}
        e["vs_pooled_2021_25"] = R.gain(masks[c], R.flat(b25), R.flat(bc), DERIVE)
        e["vs_pooled_2026"] = R.gain(cells[c], R.flat(b25), R.flat(bc), [2026])
        crow.append(e)
    out = {"n": int(allm.sum()), "rows": rows, "pooled": v_all, "y2026": v_26, "cells_today_to_derived": v_c,
           "nested_path": nest, "passes": passes, "protocol": pv, "cells": crow}
    res[name] = out
    print(f"\n### {name} ({out['n']} starts)\n")
    print("| Constant | Today | Nested picks 2022→26 | Optimum 21–25 [95%] | Plateau (within 1 SE) | Flat | Derived |")
    print("|---|---|---|---|---|---|---|")
    for r in rows:
        print(f"| {r['constant']} | {r['today']:g} | {', '.join(f'{x:g}' for x in r['nested_picks'].values())} | "
              f"{r['opt_2021_25']:g} [{r['interval'][0]:g}, {r['interval'][1]:g}] | {min(r['plateau']):g}–{max(r['plateau']):g} "
              f"({len(r['plateau'])}/{len(r['grid'])}) | {'inert' if r['inert'] else 'yes' if r['flat'] else 'no'} | "
              f"**{r['derived']:g}**{' (edge)' if r['edge'] else ''} |")
    pvs = "–" if not pv else ("adopt, " + str(pv["path"]) if pv["adopt"] else "no: " + "; ".join(pv["reasons"] or []))
    print(f"\n- Derived against today's: pooled {fz(v_all)}; 2026 {fz(v_26)}; " + "; ".join(f"{c} {fz(g)}" for c, g in v_c.items())
          + f"; nested path 22–26 {fz(nest)}. Passes: {'yes' if passes else 'no'}; protocol.verdict: {pvs}; expected "
          f"realised {(pv or {}).get('expected_realised')}.")
    print("- By season: " + " ".join(f"{y}:{100 * d['pct']:+.2f}" for y, d in v_all["per"].items()))
    for ax, cname in enumerate(names):
        cur = []
        for i, v in enumerate(R.axes[ax]):
            idx = list(R.today); idx[ax] = i
            cur.append(f"{v:g}: {fz(R.gain(allm, t, R.flat(tuple(idx))))}")
        print(f"- Curve {cname} (the others at today's): " + "; ".join(cur))
    print("\n| Cell | Starts 21–25 | " + " | ".join(f"{n} optimum (log2 difference, SE, own value)" for n in names)
          + " | Cell optimum v pooled, 21–25 | 2026 | Today → derived on the cell |")
    print("|---|---|" + "---|" * (len(names) + 3))
    for e in crow:
        if e.get("thin"):
            print(f"| {e['cell']} | {e['n']} (thin: borrows the pooled value) |" + " |" * (len(names) + 3))
            continue
        print(f"| {e['cell']} | {e['n']} | " + " | ".join(
            f"{e[n]['opt']:g} ({e[n]['diff_log2']:+.2f}, {e[n]['se']:.2f}, {'YES' if e[n]['own_value'] else 'no'})" for n in names)
            + f" | {fz(e['vs_pooled_2021_25'])} | {fz(e['vs_pooled_2026'])} | {fz(e['today_to_derived'])} |")
    if record:
        reg.record("qb_context", name, {"derived": {r["constant"]: r["derived"] for r in rows}, "passes": passes,
                                        "pooled": {k: v_all[k] for k in ("pct", "z", "n")}, "y2026": {k: v_26[k] for k in ("pct", "z")},
                                        "qbchg": {k: v_c["qbchg"][k] for k in ("pct", "z", "n")}, "protocol": pv})
    return out


def window(ctx):
    """A starter ruled out for m straight team games: does he start his first game back (same team, same season)?"""
    rows = []
    for team, tg in ctx.team_games.items():
        for s in SEASONS:
            wks = [w for (gs, w) in tg if gs == s]
            for i, w in enumerate(wks):
                if i == 0:
                    continue
                g, src = ctx.expected_starter(team, s, wks[i - 1])
                if not g or src == "injury report" or AV.expected_out(ctx.status.get((s, wks[i - 1], g))):
                    continue
                if not AV.expected_out(ctx.status.get((s, w, g))):
                    continue
                m, j = 0, i                      # the spell: straight team games he is ruled out for
                while j < len(wks) and AV.expected_out(ctx.status.get((s, wks[j], g))):
                    m += 1; j += 1
                back = j < len(wks)
                rows.append({"s": s, "team": team, "g": g, "m": m, "back": back,
                             "starts": bool(back and ctx.game_starter(s, wks[j], team) == g)})
    return rows


def main():
    record = "--record" in sys.argv
    OUT.mkdir(parents=True, exist_ok=True)
    reg = P.Registry(REG)
    names = ["quality: SHRINK_DB x PRIOR", "EPA: SHRINK_DB x EPA_PRIOR", "form: FORM_GAMES x FORM_SHRINK_DB",
             "form points: FORM_SHRINK_GAMES", "WINDOW: return curve"]
    if reg.primary("qb_context") is None:
        reg.register("qb_context", names[0], SPEC, primary=True)
    names2 = ["quality split: SHRINK_DB x PRIOR_NEW x PRIOR_VET", "EPA split: SHRINK_DB x EPA_PRIOR_NEW x EPA_PRIOR_VET",
              "split cut diagnostic"]
    for n in names[1:] + names2:
        if reg.entry("qb_context", n) is None:
            reg.register("qb_context", n, SPEC2 if n in names2 else "see the primary's spec", primary=False)
    if "--register" in sys.argv:
        return
    ctx = context()
    obs = observations(ctx)
    n = len(obs)
    arr = lambda k: np.array([o[k] for o in obs], float)  # noqa: E731
    s, w, db, lp, le = arr("s").astype(int), arr("w").astype(int), arr("db"), arr("lp"), arr("le")
    _, cl = np.unique(np.array([f"{o['g']}|{o['s']}" for o in obs]), return_inverse=True)
    A = {"s": s, "cl": cl}
    wt = db / db.mean()
    cells = {"qbchg": arr("chg") == 1, "newqb": arr("nst") < 8, "vet": arr("nst") >= 8, "wk1_6": w <= 6,
             "wk7_12": (w >= 7) & (w <= 12), "wk13_17": w >= 13}
    print(f"Started games 2021-26: {n}; cells: " + ", ".join(f"{c} {int(k.sum())}" for c, k in cells.items()))
    rng, res = np.random.default_rng(12), {}
    a_ratio, a_epa = arr("pts") / db / lp, arr("epa") / db - le
    hp, he, hd = arr("hp"), arr("he"), arr("hd")

    def run(name, preds, axes, today, actual, cnames, absolute=False, weight=wt, keep=None):
        E = np.vstack(preds) - actual
        L = (np.abs(E) if absolute else E ** 2) * weight
        R = Read(L if keep is None else L[:, keep], axes, today,
                 A if keep is None else {"s": s[keep], "cl": cl[keep]})
        cc = cells if keep is None else {c: k[keep] for c, k in cells.items()}
        out = derive(name, R, cc, rng, cnames, res, reg, record)
        La = np.abs(E) * weight
        Ra = Read(La if keep is None else La[:, keep], axes, today, R.A)
        prop = tuple(axes[i].index(r["derived"]) for i, r in enumerate(out["rows"]))
        ga = Ra.gain(np.ones(Ra.L.shape[1], bool), Ra.flat(today), Ra.flat(prop))
        ba = np.unravel_index(Ra.best(np.isin(Ra.A["s"], DERIVE), DERIVE), Ra.shape)
        out["abs_error_view"] = {"today_to_derived": ga, "optimum": [axes[i][b] for i, b in enumerate(ba)]}
        print(f"- Absolute-error view (weighted): today → derived {fz(ga)}; its own 2021–25 optimum "
              + ", ".join(f"{cnames[i]} {axes[i][b]:g}" for i, b in enumerate(ba)))
        return out

    K, PR = GRID["SHRINK_DB"], GRID["PRIOR"]
    q = run(names[0], [(hp + k * p * lp) / (hd + k) / lp for k in K for p in PR], [K, PR],
            (K.index(150), PR.index(0.85)), a_ratio, ["SHRINK_DB", "PRIOR"])
    new = cells["newqb"]

    def split3(preds, n2):
        """(k, p) predictions -> (k, p for a new QB, p for a veteran): each start reads its own cell's value."""
        M = np.vstack(preds).reshape(len(K), n2, n)
        return [np.where(new, M[i, a], M[i, b]) for i in range(len(K)) for a in range(n2) for b in range(n2)]

    qp = [(hp + k * p * lp) / (hd + k) / lp for k in K for p in PR]
    run(names2[0], split3(qp, len(PR)), [K, PR, PR], (K.index(150), PR.index(0.85), PR.index(0.85)), a_ratio,
        ["SHRINK_DB", "PRIOR_NEW", "PRIOR_VET"])
    print("\n### Split cut diagnostic (quality: each cut's own 2021-25 optimum against today's)\n")
    M = (np.vstack(qp).reshape(len(K), len(PR), n) - a_ratio) ** 2 * wt
    for cut in (4, 8, 12, 16, 24):
        nw = arr("nst") < cut
        best = None
        for i in range(len(K)):
            ln = np.array([np.mean([M[i, a][nw & (s == y)].mean() * (nw & (s == y)).mean() for y in DERIVE]) for a in range(len(PR))])
            lv = np.array([np.mean([M[i, b][~nw & (s == y)].mean() * (~nw & (s == y)).mean() for y in DERIVE]) for b in range(len(PR))])
            c = (ln.min() + lv.min(), i, int(ln.argmin()), int(lv.argmin()))
            best = c if best is None or c < best else best
        _, i, a, b = best
        Rc = Read(np.vstack([M[K.index(150), PR.index(0.85)], np.where(nw, M[i, a], M[i, b])]), [[0, 1]], (0,), A)
        g = Rc.gain(np.ones(n, bool), 0, 1)
        g26 = Rc.gain(np.ones(n, bool), 0, 1, [2026])
        res.setdefault("cut", {})[cut] = {"n_new": int(nw.sum()), "K": K[i], "new": PR[a], "vet": PR[b], "pooled": g, "y2026": g26}
        print(f"- under {cut} starts ({int(nw.sum())} starts): SHRINK_DB {K[i]:g}, new {PR[a]:g}, veteran {PR[b]:g}: pooled {fz(g)}, 2026 {fz(g26)}")
    # what moves: the quality index today against the wired values (qb_context.DERIVED_VALUES), 2026 starts
    dv = Q.DERIVED_VALUES
    q_now = (hp + 150 * 0.85 * lp) / (hd + 150) / lp
    q_new = (hp + dv["SHRINK_DB"] * np.where(new, dv["PRIOR"]["new"], dv["PRIOR"]["vet"]) * lp) / (hd + dv["SHRINK_DB"]) / lp
    print("\n### What moves (quality index, today → wired values)\n")
    for nm, k in (("new QB, 2026", new & (s == 2026)), ("veteran, 2026", ~new & (s == 2026)), ("all starts 2021-26", np.ones(n, bool)),
                  ("QB-change weeks 2021-26", cells["qbchg"])):
        res.setdefault("moves", {})[nm] = {"n": int(k.sum()), "today": float(q_now[k].mean()), "derived": float(q_new[k].mean()),
                                           "actual": float((a_ratio[k] * db[k]).sum() / db[k].sum()),
                                           "mean_abs_change": float(np.abs(q_new - q_now)[k].mean())}
        m_ = res["moves"][nm]
        print(f"- {nm} ({m_['n']} starts): mean index {m_['today']:.3f} → {m_['derived']:.3f}; what they then did "
              f"{m_['actual']:.3f}; mean change {m_['mean_abs_change']:.3f}")
    EP = GRID["EPA_PRIOR"]
    ep = [(he + k * (le + e)) / (hd + k) - le for k in K for e in EP]
    run(names2[1], split3(ep, len(EP)), [K, EP, EP], (K.index(150), EP.index(-0.08), EP.index(-0.08)), a_epa,
        ["SHRINK_DB", "EPA_PRIOR_NEW", "EPA_PRIOR_VET"])
    run(names[1], [(he + k * (le + e)) / (hd + k) - le for k in K for e in EP], [K, EP],
        (K.index(150), EP.index(-0.08)), a_epa, ["SHRINK_DB", "EPA_PRIOR"])
    # form: his last fg games against the 10 before them (unweighted, as QBContext.form), baseline at today's priors
    FG, FK = GRID["FORM_GAMES"], GRID["FORM_SHRINK_DB"]
    has = np.array([len(o["hist"]) >= 1 for o in obs])
    preds = []
    for fg in FG:
        rp = np.array([sum(x[0] for x in o["hist"][:fg]) for o in obs]); rd = np.array([sum(x[1] for x in o["hist"][:fg]) for o in obs])
        bp = np.array([sum(x[0] for x in o["hist"][fg:fg + Q.FORM_BASE]) for o in obs])
        bd = np.array([sum(x[1] for x in o["hist"][fg:fg + Q.FORM_BASE]) for o in obs])
        b = (bp + Q.SHRINK_DB * Q.PRIOR * lp) / (bd + Q.SHRINK_DB)
        preds += [(rp + k * b) / (rd + k) / lp for k in FK]
    run(names[2], preds, [FG, FK], (FG.index(3), FK.index(100)), a_ratio, ["FORM_GAMES", "FORM_SHRINK_DB"], keep=has)
    # points per start: recent 3 shrunk to his baseline's mean by G starts (needs a baseline, as the module)
    G = GRID["FORM_SHRINK_GAMES"]
    fb = [[x[2] for x in o["hist"][Q.FORM_GAMES:Q.FORM_GAMES + Q.FORM_BASE]] for o in obs]
    hasb = np.array([bool(x) and sum(x) > 0 for x in fb])
    bf = np.array([sum(x) / len(x) if x else 1.0 for x in fb])
    rs = np.array([sum(x[2] for x in o["hist"][:Q.FORM_GAMES]) for o in obs]); rn = np.array([len(o["hist"][:Q.FORM_GAMES]) for o in obs])
    run(names[3], [(rs + g * bf) / (rn + g) for g in G], [G], (G.index(3),), arr("fpts"), ["FORM_SHRINK_GAMES"],
        absolute=True, weight=np.ones(n), keep=hasb)
    # WINDOW
    wr = window(ctx)
    print(f"\n### {names[4]}\n\nStarters ruled out (not fill-ins), spells 2021-26: {len(wr)}; back the same season "
          f"with the same team: {sum(r['back'] for r in wr)}\n")
    print("| Straight team games out | Spells | Back that season | Started his first game back | Share of those back | Share of all spells |")
    print("|---|---|---|---|---|---|")
    wres = []
    for lo, hi in ((1, 1), (2, 2), (3, 3), (4, 5), (6, 8), (9, 99), (1, 5), (6, 99)):
        k = [r for r in wr if lo <= r["m"] <= hi]
        nb, ns = sum(r["back"] for r in k), sum(r["starts"] for r in k)
        wres.append({"lo": lo, "hi": hi, "spells": len(k), "back": nb, "started": ns})
        print(f"| {lo}{'' if lo == hi else '–' + (str(hi) if hi < 99 else '+')} | {len(k)} | {nb} | {ns} | "
              f"{(f'{100 * ns / nb:.0f}%' if nb else '–')} | {(f'{100 * ns / len(k):.0f}%' if k else '–')} |")
    res["window"] = wres
    if record:
        reg.record("qb_context", names[4], wres)
    (OUT / "qctx_results.json").write_text(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    main()
