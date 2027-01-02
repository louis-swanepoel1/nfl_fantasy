"""Derive-input-shapes task 2: the readings, cells, primary verdict and pick-right of every walked idea part.

    python scripts/dev/inshapes/score.py compute [PART...]   # results/<part>.json from the saved walks (scratch)
    python scripts/dev/inshapes/score.py edges               # which parts still read a grid edge (what to extend)
    python scripts/dev/inshapes/score.py record              # Registry.record for every registered variant
    python scripts/dev/inshapes/score.py report              # the report's tables (markdown) from results/*.json

The registry's RULE, word for word (reports/registry/derive_input_shapes_20270102.jsonl): today's value is the control
(exactly 0); rolling origin 2021-26, identical rows, paired SEs clustered by team-game, seasons equal. Readings per
position: the nested pick (each season 2022-26 at the value THE RULE picks on the seasons before it; 2021 at today's),
the pooled optimum with a team-game bootstrap 95% interval, the plateau centre (median of the grid values within 1 SE
of the best). Derived = plateau centre when half the grid or more is inside, else the pooled optimum. PRIMARY = the
nested path against today's value through protocol.verdict (sound path, season_check), and it passes only if the
derived value is not a grid edge and differs from today's. Pick-right: protocol.pick_right, close pairs from the
control's numbers, band 3.0. A proxy part (Blend-only columns) gets the same readings against its own widened control
and can never adopt. Offline, numpy; not read by any build; writes results/*.json and appends registry results."""
from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
import importlib.util  # noqa: E402

_spec = importlib.util.spec_from_file_location("inshapes_run", HERE / "run.py")   # not "run": Stage 11's is `run` too
H = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(H)

OUT, RES = H.OUT, HERE / "results"
SEASONS = [2021, 2022, 2023, 2024, 2025, 2026]
MIN_CELL, BOOT = 300, 400
TOP = {"RB": 24, "WR": 36, "TE": 12, "QB": 12}
SOUND = "a window or cap on a player's own history is a quantity the data can measure where it binds"
# A value below which (or above which) the constant has no meaning: an edge there cannot be extended.
NATURAL = {"L2_WINDOW": (1, None), "TREND_L3_WINDOW": (1, None), "FSG_FORM_WINDOWS:l2": (1, None),
           "FSG_FORM_WINDOWS:hot": (1, None), "FORM_HL": (None, H.INF), "HIST_CAPS:miss": (None, 17), "HIST_CAPS:yrs": (0, None)}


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


def per_season(La, Lb, mask, D, cl, seasons=SEASONS):
    """{season: paired comparison} of loss Lb against La on mask (gain + = b better): protocol's shape."""
    out = {}
    for y in seasons:
        k = mask & (D.season == y)
        if not k.any():
            continue
        g, se = stat(La[k] - Lb[k], cl[k])
        ma, mb = float(La[k].mean()), float(Lb[k].mean())
        same = bool(np.array_equal(La[k], Lb[k]))
        se = 0.0 if same else se
        z = 0.0 if same else (g / se if se else None)
        out[y] = {"gain": g, "se": se, "z": z, "n": int(k.sum()), "mae_a": ma, "mae_b": mb, "pct": g / ma if ma else None}
    return out


def pool(ps, P):
    return P.pooled(ps, P.season_weights(ps, pooling="equal")) if ps else None


class Part:
    """One idea part at one position: grid, per-row losses, the three readings."""

    def __init__(self, ctx, part, pos):
        D = ctx["D"]
        spec = H.IDEAS[part]
        self.part, self.pos, self.ctx, self.spec = part, pos, ctx, spec
        vals = {}
        pat = re.compile(re.escape("pred_" + H.fname(part) + "=") + r"(.+)\.npy$")
        for f in OUT.glob("pred_" + H.fname(part) + "=*.npy"):
            s = pat.match(f.name).group(1)
            vals[H.INF if s == "nodecay" else float(s)] = np.load(f)
        if spec["kind"] == "base":
            vals[float(spec["today"])] = ctx["base"]
        assert float(spec["today"]) in vals, f"{part}: no walk at today's value (the proxy's own control)"
        self.grid = sorted(vals)
        m = D.graded & (D.pos == pos) & np.isin(D.season, SEASONS)
        for pr in vals.values():
            m &= ~np.isnan(pr)
        self.m, self.pred = m, vals
        self.L = np.vstack([np.abs(vals[v] - D.actual) for v in self.grid])
        self.t = self.grid.index(float(spec["today"]))
        self.moves = any(not np.array_equal(self.L[i][m], self.L[self.t][m]) for i in range(len(self.grid)))

    def mae(self, mask, seasons):
        D = self.ctx["D"]
        per = [self.L[:, mask & (D.season == y)].mean(axis=1) for y in seasons if (mask & (D.season == y)).any()]
        return np.mean(per, axis=0) if per else None

    def gain(self, mask, i, j, seasons=SEASONS):
        """value j against value i on mask, seasons at equal weight, clustered by team-game."""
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
        t = self.grid[self.t]
        return min(range(len(self.grid)), key=lambda i: (round(float(mae[i]), 9), abs(self.grid[i] - t)))

    def rule(self, mask, seasons):
        """The derived-value rule on (mask, seasons): (best, inside-1-SE, centre, flat, derived index)."""
        mae = self.mae(mask, seasons)
        b = self.best(mae)
        inside = []
        for i in range(len(self.grid)):
            g = self.gain(mask, i, b, seasons)
            if i == b or g["gain"] <= (g["se"] or 0.0):
                inside.append(i)
        mid = inside[(len(inside) - 1) // 2] if len(inside) % 2 else min(
            inside[len(inside) // 2 - 1: len(inside) // 2 + 1], key=lambda i: abs(i - b))
        flat = len(inside) * 2 >= len(self.grid)
        return b, inside, mid, flat, (mid if flat else b)

    def nested(self, mask):
        return {y: self.rule(mask, [s for s in SEASONS if s < y])[4] for y in SEASONS[1:]}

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
    S = H.modules()
    R = H.Ctl(S)
    D, base = R.D, np.load(OUT / "base_src.npy")
    _, cl = np.unique(D.cluster, return_inverse=True)
    col = lambda n: np.nan_to_num(R.cols.col(n), nan=0.0)  # noqa: E731
    return {"S": S, "P": S.P, "D": D, "base": base, "cl": cl, "col": col, "R": R}


def cells_for(ctx, part, control):
    """The registered cells, all from the CONTROL's numbers and fields."""
    D, col, R = ctx["D"], ctx["col"], ctx["R"]
    rank = np.full(D.n, 999.0)
    key = D.season * 100 + D.week
    for p in TOP:
        for k in np.unique(key[D.pos == p]):
            ix = np.where((key == k) & (D.pos == p) & ~np.isnan(control))[0]
            rank[ix[np.argsort(-control[ix], kind="stable")]] = np.arange(1, len(ix) + 1)
    top = np.array([TOP.get(p, 12) for p in D.pos])
    hasg = ~np.isnan(R.cols.col("om_g"))
    early = hasg & (col("om_g") < 4)
    td = col("om_td")
    td_top = np.zeros(D.n, bool)
    for p in ("RB", "WR", "TE"):
        k = D.graded & (D.pos == p)
        td_top |= k & (td >= np.quantile(td[k], 0.8))
    bounds = {"om_l2 3+ points from om_shr": np.abs(col("om_l2") - col("om_shr")) >= 3,
              "games this season 1-4": early, "om_td top fifth of position": td_top,
              "teammate out (vacated > 0)": col("vacated") > 0, "om_b_snap_step non-zero": col("om_b_snap_step") != 0,
              "om_miss >= 2": col("om_miss") >= 2, "om_yrs >= 5": col("om_yrs") >= 5, "om_yrs >= 3": col("om_yrs") >= 3,
              "|om_hot| equal to the window": np.abs(col("om_hot")) == 3, "outdoor wind 15+": col("wind") >= 15}
    return {"games_1_4": early, "games_5plus": hasg & ~early, "wk1_6": D.week <= 6,
            "wk7_12": (D.week >= 7) & (D.week <= 12), "wk13_17": D.week >= 13, "starter": rank <= top,
            "rest": rank > top, "BOUND": bounds[H.IDEAS[part]["bound"]]}


def lg(v):
    return math.log2(16.0 * 4 if v == H.INF else max(float(v), 1e-9))


def is_edge(part, grid, i):
    """(edge?, natural?) of grid index i: natural = the constant cannot go past this value."""
    if i not in (0, len(grid) - 1):
        return False, False
    lo, hi = NATURAL.get(part, (None, None))
    return True, (i == 0 and lo is not None and grid[0] == lo) or (i == len(grid) - 1 and hi is not None and grid[-1] == hi)


def show(v):
    return "no decay" if v == H.INF else f"{v:g}"


def compute(ctx, part, reg):
    P, D, cl = ctx["P"], ctx["D"], ctx["cl"]
    spec = H.IDEAS[part]
    idea = part.split(":")[0]
    proxy = spec["kind"] == "proxy"
    variant = next(v for (i, v) in reg._reg if i == idea and (("proxy" in v) == proxy))
    entry = reg.entry(idea, variant)
    out = {"part": part, "idea": idea, "kind": spec["kind"], "variant": variant, "today": spec["today"],
           "bound": spec["bound"], "positions": {}}
    rng = np.random.default_rng(20270102)
    for pos in (spec.get("pos") or ("QB", "RB", "WR", "TE", "K", "DEF")) if not proxy else spec.get("pos", H.PROXY_POS):
        F = Part(ctx, part, pos)
        if not F.moves:
            continue
        g, m, t = F.grid, F.m, F.t
        control = F.pred[g[t]]
        cells = cells_for(ctx, part, control)
        curve = {show(v): F.gain(m, t, i) for i, v in enumerate(g)}
        assert curve[show(g[t])]["gain"] == 0.0, "the control must score exactly 0"
        b, inside, mid, flat, der = F.rule(m, SEASONS)
        picks = F.nested(m)
        masks = {"pos": m}
        for c, mk in cells.items():
            if (m & mk).sum() >= MIN_CELL:
                masks[c] = m & mk
        bt = F.boot(masks, SEASONS, rng)
        lgs = np.array([lg(v) for v in g])
        lo, hi = np.percentile(bt["pos"], [2.5, 97.5]).astype(int)
        # the PRIMARY: the nested path (2021 at today's) against today's value
        Ln = F.L[t].copy()
        for y, i in picks.items():
            Ln[D.season == y] = F.L[i][D.season == y]
        ps = per_season(F.L[t], Ln, m, D, cl)
        bm = m & cells["BOUND"]
        bps = per_season(F.L[t], Ln, bm, D, cl)
        subset = pool(bps, P) if bps else {"gain": 0.0, "se": None, "z": None, "n": 0}
        if subset.get("n") and subset.get("z") is None and subset.get("gain") == 0:
            subset["z"] = 0.0
        v = P.verdict(ps, subset=subset, sound=SOUND, registry_entry=entry)
        edge, natural = is_edge(part, g, der)
        bedge = is_edge(part, g, b)[0]
        differs = g[der] != g[t]
        passes = bool(v["adopt"] and differs and not edge and not proxy)
        state = ("proxy (never adopts)" if proxy else "passes" if passes else "derived: today's value" if not differs
                 else "does not pass (grid edge)" if edge else "does not pass")
        # in-sample diagnostic: today -> derived, fixed value, 2021-26
        fixed = per_season(F.L[t], F.L[der], m, D, cl)
        # pick-right: close pairs from the control, every arm on the same pairs
        pr = None
        npath = np.where(np.isin(D.season, list(picks)), 0.0, control)
        for y, i in picks.items():
            npath = np.where(D.season == y, F.pred[g[i]], npath)
        if differs or any(i != t for i in picks.values()):
            ix = np.where(m)[0]
            rows = [{"season": int(D.season[i]), "week": int(D.week[i]), "pos": pos, "pts": float(D.actual[i]),
                     "k": str(D.cluster[i]), "c": float(control[i]), "nested": float(npath[i]),
                     "derived": float(F.pred[g[der]][i])} for i in ix]
            got = P.pick_right(rows, "c", ["nested", "derived"], cluster=lambda r: r["k"])
            pr = {"pairs": got["pairs"], "control_hit": got["control_hit"], "close": got["close"],
                  "arms": {a: {"pooled": d["pooled"], "seasons": d["seasons"]} for a, d in got["arms"].items()}}
        rec = {"n": int(m.sum()), "rows": {str(y): int((m & (D.season == y)).sum()) for y in SEASONS},
               "grid": [show(x) for x in g], "curve": curve, "control_mae": float(F.mae(m, SEASONS)[t]),
               "nested_picks": {str(y): show(g[i]) for y, i in picks.items()},
               "optimum": show(g[b]), "interval": [show(g[lo]), show(g[hi])],
               "plateau": [show(g[i]) for i in inside], "plateau_centre": show(g[mid]), "flat": flat,
               "derived": show(g[der]), "derived_edge": edge, "edge_natural": natural, "optimum_edge": bedge,
               "primary": {"per_season": ps, "pooled": v["pooled"], "bound": subset, "bound_seasons": bps,
                           "verdict": v["verdict"], "adopt": v["adopt"], "path": v["path"], "reasons": v["reasons"],
                           "registry": v["registry"], "season_block": v["season_block"], "guard": v["guard"],
                           "season_guard": v["season_guard"]},
               "state": state, "passes": passes, "fixed_today_to_derived": {"per_season": fixed, "pooled": pool(fixed, P)},
               "pick_right": pr, "cells": {}}
        for c, mk in cells.items():
            mc = m & mk
            if c not in masks:
                rec["cells"][c] = {"n": int(mc.sum()), "thin": True}
                continue
            bc, ins_c, mid_c, flat_c, der_c = F.rule(mc, SEASONS)
            d = lgs[bt[c]] - lgs[bt["pos"]]
            sd = float(d.std())
            diff = float(lgs[bc] - lgs[b])
            clo, chi = np.percentile(bt[c], [2.5, 97.5]).astype(int)
            rec["cells"][c] = {"n": int(mc.sum()), "optimum": show(g[bc]), "interval": [show(g[clo]), show(g[chi])],
                               "plateau": [show(g[i]) for i in ins_c], "derived": show(g[der_c]),
                               "diff_log2": diff, "se_diff": sd, "own_value": bool(abs(diff) > 2 * sd and bc != b),
                               "cell_opt_vs_pos_opt": F.gain(mc, b, bc), "today_to_derived": F.gain(mc, t, der),
                               "nested_path": pool(per_season(F.L[t], Ln, mc, D, cl), P)}
        out["positions"][pos] = rec
        print(f"{part} {pos}: grid {rec['grid']} opt {rec['optimum']} {rec['interval']} plateau {rec['plateau']} "
              f"flat {flat} derived {rec['derived']}{' EDGE' if edge else ''}{' (opt edge)' if bedge else ''} "
              f"picks {list(rec['nested_picks'].values())} "
              f"nested z {v['pooled']['z']} bound z {subset.get('z')} -> {state}", flush=True)
    RES.mkdir(exist_ok=True)
    (RES / f"{H.fname(part)}.json").write_text(json.dumps(out, indent=1, default=float))
    return out


def load():
    return {f.stem: json.loads(f.read_text()) for f in sorted(RES.glob("*.json")) if not f.stem.startswith("_")}


def pct(d, key="pct"):
    return "–" if not d or d.get(key) is None else f"{100 * d[key]:+.2f}%"


def zf(d):
    return "–" if not d or d.get("z") is None else f"{d['z']:+.1f}"


def report():
    res = load()
    order = [p for p in H.IDEAS if H.fname(p) in res]
    for kind, title in (("base", "Base ideas (the primary: Base MAE, nested path)"),
                        ("proxy", "Proxy diagnostics (Base + the columns; never adopts)")):
        print(f"\n### {title}\n")
        print("| Idea | Pos | Rows | Today | Nested picks 22→26 | Optimum [95%] | Plateau (within 1 SE) | Flat | Derived | "
              "Control MAE (seasons equal) | Nested path: MAE gain pooled (z) | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | BOUND cell (z, rows) | "
              "Pick-right close pairs: today → nested / derived (gain z) | Verdict (path) |")
        print("|" + "---|" * 20)
        for part in order:
            r = res[H.fname(part)]
            if r["kind"] != kind:
                continue
            for pos, x in r["positions"].items():
                pm = x["primary"]
                ss = [f"{pct(pm['per_season'].get(str(y)) or pm['per_season'].get(y))} ({zf(pm['per_season'].get(str(y)) or pm['per_season'].get(y))})"
                      for y in SEASONS]
                pr = x["pick_right"]
                if pr:
                    a, d = pr["arms"]["nested"]["pooled"], pr["arms"]["derived"]["pooled"]
                    prs = (f"{100 * pr['control_hit']:.2f}% → {100 * (pr['control_hit'] + a['gain']):.2f}% (z {a['z']}) / "
                           f"{100 * (pr['control_hit'] + d['gain']):.2f}% (z {d['z']}); {pr['pairs']:,} pairs")
                else:
                    prs = "same numbers"
                pl = x["plateau"]
                print(f"| {part} | {pos} | {x['n']:,} | {r['today']} | {', '.join(x['nested_picks'].values())} | "
                      f"{x['optimum']} [{x['interval'][0]}, {x['interval'][1]}] | {pl[0]}–{pl[-1]} ({len(pl)}/{len(x['grid'])}) | "
                      f"{'yes' if x['flat'] else 'no'} | **{x['derived']}**{' (edge)' if x['derived_edge'] else ''} | "
                      f"{x['control_mae']:.3f} | {pct(pm['pooled'])} ({zf(pm['pooled'])}) | {' | '.join(ss)} | "
                      f"{zf(pm['bound'])}, {pm['bound'].get('n', 0):,} | {prs} | {x['state']}"
                      f"{' (' + pm['path'] + ')' if pm['path'] and x['passes'] else ''}"
                      f"{'; guard ' + str(pm['guard']['season']) if pm.get('guard') and x['passes'] else ''} |")
    print("\n### Curves (every grid value run; pooled 2021-26 against today's value, + = better; today's is exactly 0)\n")
    for part in order:
        for pos, x in res[H.fname(part)]["positions"].items():
            print(f"- `{part}` {pos}: " + "; ".join(f"{v}: {100 * c['pct']:+.2f}% (z {c['z']:+.1f})" for v, c in x["curve"].items()))
    print("\n### Pick-right by season (close pairs from the control, band 3.0; hit rate today → nested path, gain z)\n")
    print("| Idea | Pos | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |")
    print("|---|---|---|---|---|---|---|---|")
    for part in order:
        for pos, x in res[H.fname(part)]["positions"].items():
            pr = x["pick_right"]
            if not pr:
                continue
            se = pr["arms"]["nested"]["seasons"]
            cells = []
            for y in SEASONS:
                d = se.get(str(y)) or se.get(y)
                cells.append("–" if not d else f"{100 * d['hit_a']:.2f}% → {100 * d['hit_b']:.2f}% (z {d['z'] if d['z'] is None else round(d['z'], 1)})")
            print(f"| {part} | {pos} | " + " | ".join(cells) + " |")
    print("\n### Cells (2021-26; own value only if the cell's optimum is over 2 SE of the difference from the position's, joint team-game bootstrap, log2 scale)\n")
    print("| Idea | Pos | Cell | Rows | Position optimum | Cell optimum [95%] | Cell plateau | log2 difference | SE | Own value | "
          "Cell optimum v position's, on the cell | Nested path on the cell |")
    print("|" + "---|" * 12)
    thin = []
    for part in order:
        for pos, x in res[H.fname(part)]["positions"].items():
            for c, d in x["cells"].items():
                if d.get("thin"):
                    thin.append(f"{part} {pos} {c} ({d['n']})")
                    continue
                if not (d["own_value"] or c == "BOUND"):
                    continue
                g = d["cell_opt_vs_pos_opt"]
                print(f"| {part} | {pos} | {c} | {d['n']:,} | {x['optimum']} | {d['optimum']} [{d['interval'][0]}, {d['interval'][1]}] | "
                      f"{d['plateau'][0]}–{d['plateau'][-1]} | {d['diff_log2']:+.2f} | {d['se_diff']:.2f} | "
                      f"{'YES' if d['own_value'] else 'no'} | {100 * g['pct']:+.2f}% (z {g['z']:+.1f}) | "
                      f"{pct(d['nested_path'])} (z {zf(d['nested_path'])}) |")
    print("\nThin cells (under 300 rows, borrow the position's value): " + (", ".join(thin) or "none"))


def lists():
    """The plain list: passes / derived: today's value / does not pass (proxies apart)."""
    res, groups = load(), {}
    for part in H.IDEAS:
        r = res.get(H.fname(part))
        for pos, x in (r or {}).get("positions", {}).items():
            pm = x["primary"]
            why = ""
            if x["state"].startswith("does not pass"):
                why = "; ".join(pm["reasons"]) or ("a grid edge" + (" at the constant's natural bound" if x["edge_natural"] else ""))
            g = f" (season guard {pm['guard']['season']}, z {pm['guard']['z']:.2f})" if pm.get("guard") and x["passes"] else ""
            line = (f"`{part}`, {pos}, {r['today']} → {x['derived']}: nested path {pct(pm['pooled'])} (z {zf(pm['pooled'])}), "
                    f"BOUND z {zf(pm['bound'])}{g}" + (f". Why: {why}" if why else ""))
            groups.setdefault(x["state"].split(" (")[0] if r["kind"] == "base" else "proxy", []).append(line)
    for k in ("passes", "derived: today's value", "does not pass", "proxy"):
        print(f"\n**{k if k != 'proxy' else 'proxy diagnostics (direction only; today → the proxy reading)'}**\n")
        for line in groups.get(k, []):
            print("- " + line)


def edges():
    for name, r in load().items():
        for pos, x in r["positions"].items():
            if x["derived_edge"] or x["optimum_edge"]:
                print(f"{r['part']} {pos}: derived {x['derived']} optimum {x['optimum']} grid {x['grid']}"
                      f"{' (natural bound)' if x['edge_natural'] else ''}")

# Registered variants this task could not score, each with its reason (never "stands", never "no change needed").
BLEND_WHY = ("NOT RUN: the served Blend number needs a scratch rebuild per grid value (feature store, labels, champion "
             "walk, matrices, then 3 positions x 3 seeds); reports/derive_input_shapes.md section 5 puts one value at "
             "about 2.5 to 3 CPU-hours and the grids at about 300 CPU-hours (figures from earlier reports, not measured "
             "here). Seeds registered 3 (protocol.DEFAULT_SEEDS), run 0. Only the registered proxy was read.")
STORE_WHY = ("NOT RUN: the proxy's columns live only in the feature store (or the rain archive); the harness has no "
             "store-group rebuild step (scripts/dev/inshapes/run.py NOT_HERE), estimated 6 to 9 hours, not built.")
MATRIX_WHY = ("NOT RUN: a Base idea whose inputs (vacated, committee) are saved in the training rows, so each grid value "
              "needs every week's rows rebuilt from raw with matrix.week_rows under a patched matrix.py; that step is "
              "not built in the harness and was out of this task's budget. Not scored; not 'stands'.")


def brief(r):
    """One part's result, small enough for a registry line (the full numbers are in results/<part>.json)."""
    out = {}
    for pos, x in r["positions"].items():
        pm = x["primary"]
        pr = x["pick_right"]
        out[pos] = {"rows": x["n"], "today": r["today"], "grid": x["grid"],
                    "curve_pct": {v: round(100 * c["pct"], 3) for v, c in x["curve"].items()},
                    "nested_picks": x["nested_picks"], "optimum": x["optimum"], "interval": x["interval"],
                    "plateau": x["plateau"], "flat": x["flat"], "derived": x["derived"], "derived_edge": x["derived_edge"],
                    "nested_path": {"pct": pm["pooled"]["pct"], "z": pm["pooled"]["z"],
                                    "season_z": {y: (None if d["z"] is None else round(d["z"], 2))
                                                 for y, d in pm["per_season"].items()}},
                    "bound_z": pm["bound"].get("z"), "bound_rows": pm["bound"].get("n"),
                    "verdict": pm["verdict"], "path": pm["path"], "guard": pm["guard"], "registry": pm["registry"],
                    "pick_right": None if not pr else {"pairs": pr["pairs"], "control_hit": round(pr["control_hit"], 5),
                                                       "nested": pr["arms"]["nested"]["pooled"],
                                                       "derived": pr["arms"]["derived"]["pooled"]},
                    "state": x["state"]}
    return out


def record():
    sys.path.insert(0, str(H.WT / "scripts"))
    import protocol as P
    reg, res = P.Registry(H.REG), load()
    done = []
    for (idea, variant), e in list(reg._reg.items()):
        if reg.entry(idea, variant)["result"] is not None:
            continue
        proxy = "proxy" in variant
        parts = {r["part"]: brief(r) for r in res.values() if r["idea"] == idea and (r["kind"] == "proxy") == proxy}
        if parts:
            result = {"status": "SCORED" if not proxy else "DIAGNOSTIC (never adopts)", "parts": parts,
                      "files": [f"scripts/dev/inshapes/results/{H.fname(p)}.json" for p in parts]}
            if idea == "BLEND_WEATHER_CUTS":
                result["not_run"] = {"BLEND_WEATHER_CUTS:rain": STORE_WHY}
        elif idea == "MATRIX_TEAM4":
            result = {"status": "NOT RUN", "scored": False, "reason": MATRIX_WHY}
        elif not proxy and e.get("seeds"):
            result = {"status": "NOT RUN", "scored": False, "seeds_registered": e["seeds"], "seeds_run": 0,
                      "reason": BLEND_WHY}
        else:
            result = {"status": "NOT RUN", "scored": False, "reason": STORE_WHY}
        reg.record(idea, variant, result)
        done.append(f"{idea} / {variant}: {result['status']}")
    print("\n".join(done))
    assert all(x["result"] is not None for x in reg.entries())
    print(f"{len(reg.entries())} registered variants, none without a result")


def main():
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "report":
        return report()
    if cmd == "edges":
        return edges()
    if cmd == "lists":
        return lists()
    if cmd == "record":
        return record()
    sys.path.insert(0, str(H.WT / "scripts"))
    if cmd == "compute":
        ctx = context()
        reg = ctx["P"].Registry(H.REG)
        for part in (args or list(H.IDEAS)):
            if part == "HOT_WINDOW" or not (OUT / f"pred_{H.fname(part)}={H.vtag(H.IDEAS[part]['grid'][0])}.npy").exists() \
                    and not list(OUT.glob(f"pred_{H.fname(part)}=*.npy")):
                continue
            compute(ctx, part, reg)
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
