"""Round 2 redo: STREAM_GAIN, FA_EDGE and the PIVOT_GAIN replay (see register.py).

    python3 scripts/dev/r2/kdef.py <scratchpad>        # reads <scratchpad>/stage5/kdef_rows.json, stage10/seats.json
                                                       # writes <scratchpad>/r2/kdef.json
"""
from __future__ import annotations

import csv
import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "dev" / "stage5"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import bars as K5  # noqa: E402
import bars_score as B5  # noqa: E402
import derive as D  # noqa: E402
import waivers as W  # noqa: E402
from sources import nflverse_team  # noqa: E402

DPP = K5.DOLLARS_PER_POINT
POS = ("K", "DEF")
LEAGUE = [2023, 2024, 2025, 2026]
STREAM_GRID = [round(-1 + 0.125 * i, 3) for i in range(41)]            # -1 to 4
PIVOT_GRID = [round(-0.5 + 0.125 * i, 3) for i in range(37)]           # -0.5 to 4
FA_GRID = [-1.0] + [round(0.25 * i, 2) for i in range(25)] + [99.0]    # never free, 0 to 6, always free
SEEDS = 20
BANDS = {"w1_6": (1, 6), "w7_12": (7, 12), "w13_17": (13, 17)}


def last_week(s):
    return K5.LAST_2026 if s == 2026 else 17


def era(s):
    return "2023_24" if s <= 2024 else "2025_26"


# ------------------------------------------------------------------ costs from this league's claims
def cost_cells(claims):
    out = {}
    for pos in POS:
        for run in ("main", "other", "any"):
            for er in ("all", "2023_24", "2025_26"):
                rows = [c for c in claims if c["pos"] == pos and c.get("winner") is not None
                        and (run == "any" or bool(c["main_run"]) == (run == "main"))
                        and (er == "all" or era(c["season"]) == er)]
                if not rows:
                    continue
                con = [c for c in rows if (c.get("n_bidders") or 0) >= 2]
                unc = [c for c in rows if (c.get("n_bidders") or 0) < 2]
                rate = len(con) / len(rows)
                med = lambda xs: float(statistics.median([c["paid"] or 0 for c in xs])) if xs else None   # noqa: E731
                out[f"{pos}|{run}|{er}"] = {"n": len(rows), "contest": round(rate, 3),
                                            "p_land": round(1 - rate * (1 - W.CONTEST_WIN[pos]), 3),
                                            "paid": med(rows), "paid_unc": med(unc), "paid_con": med(con),
                                            "price": round(med(rows) / DPP, 3)}
    return out


# ------------------------------------------------------------------ stream rows
def pool_of(by, s, w, pos):
    return {e: r for e, r in by.get((s, w, pos), {}).items()
            if r["pred"] is not None and r["played"] and r["actual"] is not None}


def stream_rows(by, ro_of, seasons, pos, cidx):
    out = []
    for s in seasons:
        for w in range(2, last_week(s) + 1):
            ro, pool = ro_of(s, w, pos), pool_of(by, s, w, pos)
            if not ro or not pool:
                continue
            held = set().union(*ro.values())
            free = sorted((e for e in pool if e not in held), key=lambda e: (-pool[e]["pred"], e))
            if not free:
                continue
            c1 = free[0]; c2 = free[1] if len(free) > 1 else None
            nb = cidx.get((s, w, pos, c1), 0)
            for rid, ents in sorted(ro.items()):
                mine = [e for e in ents if e in pool]
                if not mine:
                    continue
                inc = max(mine, key=lambda e: (pool[e]["pred"], e))
                g = lambda c, k: (pool[c][k] - pool[inc][k]) if c else np.nan       # noqa: E731
                out.append((s, w, g(c1, "pred"), g(c1, "actual"), g(c2, "pred"), g(c2, "actual"), nb))
    return np.array(out, float).reshape(-1, 7)


def stream_M(m, grid, p, price):
    return np.where(m[:, [2]] >= np.asarray(grid)[None, :], p * (m[:, [3]] - price), 0.0)


def trim(grid, x, today, lo=2, hi=98):
    """The grid where the policy is still live: between the 2nd and 98th percentile of the sample's edges."""
    a, b = np.percentile(x, lo), np.percentile(x, hi)
    return [g for g in grid if (a <= g <= b) or g == today]


def stream(by, rosters, syn, claims, cells, out):
    cidx = defaultdict(int)
    for c in claims:
        if c["pos"] in POS and c.get("claimed"):
            ent = nflverse_team(c["pid"]) if c["pos"] == "DEF" else c["pid"]
            cidx[(c["season"], c["week"], c["pos"], ent)] = max(cidx[(c["season"], c["week"], c["pos"], ent)], c.get("n_bidders") or 0)
    res, rows = {}, {}
    for pos in POS:
        rows[pos] = stream_rows(by, lambda s, w, p: rosters.get((s, w)), LEAGUE, pos, cidx)
    # both positions on one grid, each at its own cost (any run): the pooled value and the position cells
    both = np.vstack([np.c_[rows[p], np.full(len(rows[p]), i)] for i, p in enumerate(POS)])
    G = trim(STREAM_GRID, both[:, 2], 1.5)
    Mb = np.vstack([stream_M(rows[p], G, cells[f"{p}|any|all"]["p_land"], cells[f"{p}|any|all"]["price"]) for p in POS])
    clb = both[:, 0] * 100 + both[:, 1]
    res["pooled"] = D.readings(Mb, clb, both[:, 0], G, 1.5)
    res["pooled"]["cells"] = {p: D.interaction(Mb, clb, both[:, 7] == i, G) for i, p in enumerate(POS)}
    print("STREAM pooled K+DEF", D.brief(res["pooled"]))
    for k_, v in res["pooled"]["cells"].items():
        print("   cell", k_, v)
    for pos in POS:
        m = rows[pos]
        cl = m[:, 0] * 100 + m[:, 1]
        G = trim(STREAM_GRID, m[:, 2], 1.5)
        r = {"grid": [G[0], G[-1]], "moves_at_1.5": round(float((m[:, 2] >= 1.5).mean()), 3)}
        for run in ("any", "main", "other"):
            c = cells[f"{pos}|{run}|all"]
            r[run] = D.readings(stream_M(m, G, c["p_land"], c["price"]), cl, m[:, 0], G, 1.5)
            r[run]["cost"] = c
            print("STREAM", pos, run, "p", c["p_land"], "price", c["price"], "grid", r["grid"], "\n  ", D.brief(r[run]))
        sd = lambda q: max((q["ci68"][1] - q["ci68"][0]) / 2, 0.0625)                                      # noqa: E731
        r["run_cells_z"] = round((r["main"]["plateau_centre"] - r["other"]["plateau_centre"]) / (sd(r["main"]) ** 2 + sd(r["other"]) ** 2) ** 0.5, 2)
        c = cells[f"{pos}|any|all"]
        M = stream_M(m, G, c["p_land"], c["price"])
        r["cells"] = {}
        for name, (lo, hi) in BANDS.items():
            r["cells"][name] = D.interaction(M, cl, (m[:, 1] >= lo) & (m[:, 1] <= hi), G)
        for name, k in (("era_2023_24", m[:, 0] <= 2024), ("era_2025_26", m[:, 0] >= 2025),
                        ("cand_contested", m[:, 6] >= 2), ("cand_not_contested", m[:, 6] < 2)):
            r["cells"][name] = D.interaction(M, cl, k, G)
        print("   run cells z", r["run_cells_z"])
        for k_, v in r["cells"].items():
            print("   cell", k_, v)
        k = m[:, 6] >= 2
        pc = (cells[f"{pos}|any|all"]["paid_con"] or W.CONTEST_PAID[pos]) / DPP
        if k.sum() >= 30:
            r["contested_own_cost"] = D.readings(stream_M(m[k], G, W.CONTEST_WIN[pos], pc), cl[k], m[k, 0], G, 1.5)
            print("   contested own cost", D.brief(r["contested_own_cost"]))
        t = stream_rows(by, lambda s, w, p: syn.get((s, w, p)), K5.SEASONS, pos, cidx)
        Gt = trim(STREAM_GRID, t[:, 2], 1.5)
        r["top12"] = D.readings(stream_M(t, Gt, c["p_land"], c["price"]), t[:, 0] * 100 + t[:, 1], t[:, 0], Gt, 1.5)
        print("   top12", D.brief(r["top12"]))
        cr = []
        for c_ in claims:
            if c_["pos"] != pos or c_.get("winner") is None:
                continue
            s, w = c_["season"], c_["week"]
            pool = pool_of(by, s, w, pos)
            ent = nflverse_team(c_["pid"]) if pos == "DEF" else c_["pid"]
            mine = [e for e in (rosters.get((s, w)) or {}).get(c_["winner"], ()) if e in pool and e != ent]
            if ent not in pool or not mine:
                continue
            inc = max(mine, key=lambda e: (pool[e]["pred"], e))
            cr.append((s, w, pool[ent]["pred"] - pool[inc]["pred"], pool[ent]["actual"] - pool[inc]["actual"],
                       (c_["paid"] or 0) / DPP, float(bool(c_["main_run"])), float((c_.get("n_bidders") or 0) >= 2)))
        cr = np.array(cr, float).reshape(-1, 7)
        Gc = trim(STREAM_GRID, cr[:, 2], 1.5)
        Mc = np.where(cr[:, [2]] >= np.asarray(Gc)[None, :], (cr[:, [3]] - cr[:, [4]]), 0.0)
        ccl = cr[:, 0] * 100 + cr[:, 1]
        r["claims"] = D.readings(Mc, ccl, cr[:, 0], Gc, 1.5)
        r["claims"]["mean_edge"] = round(float(cr[:, 2].mean()), 2)
        r["claims"]["mean_net"] = round(float((cr[:, 3] - cr[:, 4]).mean()), 2)
        r["claims_cells"] = {n: D.interaction(Mc, ccl, k, Gc) for n, k in
                             (("main_run", cr[:, 5] == 1), ("other_runs", cr[:, 5] == 0),
                              ("contested", cr[:, 6] == 1), ("uncontested", cr[:, 6] == 0))}
        print("   claims", D.brief(r["claims"]), r["claims"]["mean_edge"], r["claims"]["mean_net"])
        for k_, v in r["claims_cells"].items():
            print("   claims cell", k_, v)
        res[pos] = r
    out["stream"] = res
    return rows


# ------------------------------------------------------------------ free add v claim
def fa_edge(rows, cells, stream_bar, out):
    res = {}
    grid = np.asarray(FA_GRID)
    for pos in POS:
        m = rows[pos]
        both = (m[:, 2] >= stream_bar[pos]) & (m[:, 4] >= stream_bar[pos])
        m = m[both]
        cl = m[:, 0] * 100 + m[:, 1]
        d = m[:, 2] - m[:, 4]
        r = {"both_clear": int(both.sum()), "mean_d": round(float(d.mean()), 2) if len(d) else None,
             "mean_real_best": round(float(m[:, 3].mean()), 2) if len(d) else None,
             "mean_real_second": round(float(m[:, 5].mean()), 2) if len(d) else None, "by_p": {}, "cells": {}}
        if both.sum() < 30:
            res[pos] = r
            print("FA_EDGE", pos, "thin", r)
            continue

        def M_of(p, price):
            free = d[:, None] <= grid[None, :]
            return np.where(free, m[:, [5]], p * (m[:, [3]] - price))
        base_price = cells[f"{pos}|main|all"]["price"]
        for p in (0.14, 0.3, 0.44, 0.56, 0.7, 0.85, 1.0):
            x = D.readings(M_of(p, base_price), cl, m[:, 0], FA_GRID, 0.5)
            r["by_p"][str(p)] = x
            print("FA_EDGE", pos, "p", p, D.brief(x))
        for key, c in cells.items():
            if not key.startswith(pos + "|") or key.split("|")[1] == "any":
                continue
            x = D.readings(M_of(c["p_land"], c["price"]), cl, m[:, 0], FA_GRID, 0.5)
            # the registered functional form: free add when g2 >= p x (g1 - price)
            free_f = m[:, 4] >= c["p_land"] * (m[:, 2] - c["price"])
            f_net = np.where(free_f, m[:, 5], c["p_land"] * (m[:, 3] - c["price"]))
            t_net = np.where(d <= 0.5, m[:, 5], c["p_land"] * (m[:, 3] - c["price"]))
            t, se, z = D.tot_se(f_net - t_net, cl)
            k26 = m[:, 0] == 2026
            t26, se26, z26 = D.tot_se((f_net - t_net)[k26], cl[k26])
            x["formula"] = {"d": round(t, 2), "se": se and round(se, 2), "z": z and round(z, 2), "free_share": round(float(free_f.mean()), 3),
                            "z_2026": z26 and round(z26, 2)}
            x["cost"] = c
            r["cells"][key] = x
            print("FA_EDGE cell", key, c["p_land"], c["price"], D.brief(x), "formula", x["formula"])
        res[pos] = r
    out["fa_edge"] = res


# ------------------------------------------------------------------ the switch replay
def read_games():
    g = defaultdict(dict)                       # (s, w) -> {team: (opp, home, implied closing or None)}
    with open(ROOT / ".cache" / "games.csv") as fh:
        for r in csv.DictReader(fh):
            if r["game_type"] != "REG" or int(r["season"]) < 2020:
                continue
            s, w = int(r["season"]), int(r["week"])
            h, a = nflverse_team(r["home_team"]), nflverse_team(r["away_team"])
            try:
                tl, sl = float(r["total_line"]), float(r["spread_line"])
                ih, ia = tl / 2 + sl / 2, tl / 2 - sl / 2
            except (TypeError, ValueError):
                ih = ia = None
            g[(s, w)][h] = (a, 1, ih)
            g[(s, w)][a] = (h, 0, ia)
    return g


def ratings(games, s, w, prior_w=0.35, ridge=2.0):
    """Team offence / defence ratings from closing lines of games before (s, w): implied = mu + off + def_opp + hfa."""
    teams = sorted({t for (ss, ww), d in games.items() if ss in (s, s - 1) for t in d})
    ix = {t: i for i, t in enumerate(teams)}
    n = len(teams)
    X, y, wt = [], [], []
    for (ss, ww), d in games.items():
        if not ((ss == s and ww < w) or ss == s - 1):
            continue
        for t, (o, home, imp) in d.items():
            if imp is None or t not in ix or o not in ix:
                continue
            row = np.zeros(2 * n + 2)
            row[ix[t]] = 1; row[n + ix[o]] = 1; row[2 * n] = 1; row[2 * n + 1] = home - 0.5
            X.append(row); y.append(imp); wt.append(1.0 if ss == s else prior_w)
    X, y, wt = np.array(X), np.array(y), np.sqrt(np.array(wt))
    R = np.sqrt(ridge) * np.eye(2 * n + 2); R[2 * n:, :] = 0
    beta = np.linalg.lstsq(np.vstack([X * wt[:, None], R]), np.concatenate([y * wt, np.zeros(2 * n + 2)]), rcond=None)[0]

    def implied(t, o, home):
        if t not in ix or o not in ix:
            return None
        return float(beta[ix[t]] + beta[n + ix[o]] + beta[2 * n] + beta[2 * n + 1] * (home - 0.5))
    return implied


def x_of(games, s, v, team, pos, implied=None):
    """The line input a K (his team's implied total) or DEF (the opponent's) reads; closing, or rated when given."""
    g = games.get((s, v), {}).get(team)
    if not g:
        return None
    opp, home, imp = g
    if pos == "K":
        return implied(team, opp, home) if implied else imp
    og = games[(s, v)][opp]
    return implied(opp, team, og[1]) if implied else og[2]


def betas(by, games):
    """Slope of our own K/DEF number on its line input, fitted on the seasons before each season."""
    pts = defaultdict(list)
    for (s, w, pos), d in by.items():
        for e, r in d.items():
            x = x_of(games, s, w, r["team"], pos)
            if r["pred"] is not None and x is not None:
                pts[(pos, s)].append((x, r["pred"]))
    out = {}
    for pos in POS:
        for s in K5.SEASONS:
            xy = np.array([p for ss in K5.SEASONS if ss < s for p in pts[(pos, ss)]] or pts[(pos, s)])
            out[(pos, s)] = float(np.polyfit(xy[:, 0], xy[:, 1], 1)[0])
    return out


def ros_tables(by, games, beta):
    """Rbar[(s, w, pos)][e] = mean point-in-time number over the weeks left; team_of[(s, w, pos)][e]."""
    Rbar, team_of, chk = {}, {}, []
    for s in K5.SEASONS:
        for w in range(2, last_week(s) + 1):
            imp = ratings(games, s, w)
            for pos in POS:
                rb, tm = {}, {}
                ents = {e for u in range(max(1, w - 3), w + 1) for e in by.get((s, u, pos), {})}
                for e in ents:
                    anc = next(((u, by[(s, u, pos)][e]) for u in range(w, max(0, w - 4), -1)
                                if e in by.get((s, u, pos), {}) and by[(s, u, pos)][e]["pred"] is not None), None)
                    if not anc:
                        continue
                    u, r = anc
                    xa = x_of(games, s, u, r["team"], pos)
                    if xa is None:
                        continue
                    vals = []
                    for v in range(w, last_week(s) + 1):
                        if v == u:
                            vals.append(r["pred"]); continue
                        xv = x_of(games, s, v, r["team"], pos, imp)
                        if xv is None:
                            continue                      # bye
                        vals.append(r["pred"] + beta[(pos, s)] * (xv - xa))
                        xc = x_of(games, s, v, r["team"], pos)
                        if xc is not None and v - w <= 6:
                            chk.append((v - w, xv, xc))
                    if vals:
                        rb[e] = float(np.mean(vals)); tm[e] = r["team"]
                Rbar[(s, w, pos)], team_of[(s, w, pos)] = rb, tm
    chk = np.array(chk)
    val = {}
    for h in (1, 2, 4, 6):
        k = chk[:, 0] == h
        val[h] = {"n": int(k.sum()), "rmse": round(float(np.sqrt(((chk[k, 1] - chk[k, 2]) ** 2).mean())), 2),
                  "corr": round(float(np.corrcoef(chk[k, 1], chk[k, 2])[0, 1]), 3), "sd_closing": round(float(chk[k, 2].std()), 2)}
    return Rbar, team_of, val


def replay(by, games, Rbar, team_of, others_of, start_of, units, pos, grid, p, price, seeds, band=None, outside=None):
    """Policy replay. units: [(s, uid)]; returns M (units x grid) of season points net of claims, and switch counts."""
    rng = np.random.default_rng(5)
    M = np.zeros((len(units), len(grid))); SW = np.zeros((len(units), len(grid)))
    for ui, (s, uid) in enumerate(units):
        U = rng.random((seeds, 19))
        order = {w: sorted(Rbar.get((s, w, pos), {}), key=lambda e: (-Rbar[(s, w, pos)][e], e)) for w in range(2, last_week(s) + 1)}
        for gi, bar in enumerate(grid):
            tot = sw = 0.0
            for sd in range(seeds):
                h, team = None, None
                for w in range(2, last_week(s) + 1):
                    rb = Rbar.get((s, w, pos), {})
                    oth = others_of(s, w, uid)
                    if h is None:
                        mine = [e for e in start_of(s, w, uid) if e in rb]
                        if not mine:
                            continue
                        h = max(mine, key=lambda e: (rb[e], e))
                    cand = next((e for e in order[w] if e not in oth and e != h), None)
                    b = bar if (band is None or band[0] <= w <= band[1]) else outside
                    if h not in rb:
                        if cand is not None:
                            h = cand; tot -= price                  # lost the job: a forced switch at any bar
                    elif cand is not None and rb[cand] - rb[h] >= b and U[sd, w] < p:
                        h = cand; tot -= price; sw += 1
                    team = team_of[(s, w, pos)].get(h, team)
                    r = by.get((s, w, pos), {}).get(h)
                    if r and r["played"] and r["actual"] is not None:
                        tot += r["actual"]
                    elif team is not None and team not in games.get((s, w), {}):
                        # his bye: a one-week stream of the best free one on this week's number, at the claim's price
                        f = next((e for e in sorted(pool_of(by, s, w, pos), key=lambda e: (-by[(s, w, pos)][e]["pred"], e))
                                  if e not in oth and e != h), None)
                        if f is not None:
                            tot += by[(s, w, pos)][f]["actual"] - price
            M[ui, gi] = tot / seeds; SW[ui, gi] = sw / seeds
    return M, SW


def pivot(by, rosters, syn, cells, out):
    games = read_games()
    beta = betas(by, games)
    Rbar, team_of, val = ros_tables(by, games, beta)
    res = {"line_check": val, "beta": {f"{p}|{s}": round(b, 3) for (p, s), b in beta.items()}}
    print("PIVOT line check (rated v closing, by weeks ahead)", val, "\n beta", res["beta"])
    for pos in POS:
        c = cells[f"{pos}|main|all"]
        rids = sorted({rid for (s, w), ro in rosters.items() for rid in ro})
        units = [(s, rid) for s in LEAGUE for rid in rids]
        oth = lambda s, w, rid: set().union(*[v for r, v in (rosters.get((s, w)) or {}).items() if r != rid] or [set()])   # noqa: E731
        st = lambda s, w, rid: (rosters.get((s, w)) or {}).get(rid, ())                                                # noqa: E731
        memo = {}
        oth_m = lambda s, w, rid: memo.setdefault((s, w, rid), oth(s, w, rid))                                         # noqa: E731
        season = np.array([u[0] for u in units]); cl = np.arange(len(units))
        r = {}
        for tag, p, seeds in (("p_main", c["p_land"], SEEDS), ("p_1", 1.0, 1)):
            M, SW = replay(by, games, Rbar, team_of, oth_m, st, units, pos, PIVOT_GRID, p, c["price"], seeds)
            live = [i for i, g in enumerate(PIVOT_GRID) if SW[:, i].mean() >= 0.1 or g == 0.75]
            live = live + ([live[-1] + 1] if live[-1] + 1 < len(PIVOT_GRID) else [])
            tr = D.readings(M[:, live], cl, season, [PIVOT_GRID[i] for i in live], 0.75)
            x = D.readings(M, cl, season, PIVOT_GRID, 0.75)
            x["trimmed"] = tr
            print("PIVOT", pos, tag, "trimmed grid", PIVOT_GRID[live[0]], PIVOT_GRID[live[-1]], "(last = never)\n  ", D.brief(tr))
            x["switches_a_team_season"] = {str(g): round(float(SW[:, i].mean()), 2) for i, g in enumerate(PIVOT_GRID) if g in (0, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0)}
            x["points_a_team_season"] = {str(g): round(float(M[:, i].mean()), 1) for i, g in enumerate(PIVOT_GRID) if g in (-0.5, 0, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 4.0)}
            r[tag] = x
            print("PIVOT", pos, tag, c, "\n  ", D.brief(x), "\n   switches", x["switches_a_team_season"], "\n   points", x["points_a_team_season"])
            if tag == "p_main":
                r["cells"] = {n: D.interaction(M, cl, k, PIVOT_GRID) for n, k in
                              (("era_2023_24", season <= 2024), ("era_2025_26", season >= 2025))}
                prop = x["proposed"]
                for name, bd in BANDS.items():
                    Mb, _ = replay(by, games, Rbar, team_of, oth_m, st, units, pos, PIVOT_GRID, p, c["price"], 6, band=bd, outside=prop)
                    y = D.readings(Mb, cl, season, PIVOT_GRID, 0.75)
                    sd = lambda q: max((q["ci68"][1] - q["ci68"][0]) / 2, 0.0625)                                      # noqa: E731
                    r["cells"][name] = {"cell_centre": y["plateau_centre"], "cell_plateau": y["plateau"], "ci68": y["ci68"],
                                        "pooled_centre": x["plateau_centre"],
                                        "z": round((y["plateau_centre"] - x["plateau_centre"]) / (sd(y) ** 2 + sd(x) ** 2) ** 0.5, 2)}
                for k_, v in r["cells"].items():
                    print("   cell", k_, v)
        # top 12, 2022-26: 12 synthetic teams a season
        units2 = [(s, i) for s in K5.SEASONS[1:] for i in range(1, 13)]
        memo2 = {}

        def oth2(s, w, i):
            return memo2.setdefault((s, w), set().union(*(syn.get((s, w, pos)) or {0: set()}).values()))
        st2 = lambda s, w, i: (syn.get((s, w, pos)) or {}).get(i, ())                                                  # noqa: E731
        M2, _ = replay(by, games, Rbar, team_of, oth2, st2, units2, pos, PIVOT_GRID, c["p_land"], c["price"], 6)
        r["top12"] = D.readings(M2, np.arange(len(units2)), np.array([u[0] for u in units2]), PIVOT_GRID, 0.75)
        print("   top12", D.brief(r["top12"]))
        res[pos] = r
    out["pivot"] = res


def main(pad: Path):
    by = B5.load(pad / "stage5")
    rosters, _ = B5.league_rosters()
    syn = B5.synthetic_rosters(by)
    claims = json.loads((pad / "stage10" / "seats.json").read_text())["claims"]
    cells = cost_cells(claims)
    out = {"cost_cells": cells}
    for k, v in cells.items():
        print("COST", k, v)
    part = sys.argv[2] if len(sys.argv) > 2 else "all"
    f = pad / "r2" / "kdef.json"
    if part != "all" and f.exists():
        out = {**json.loads(f.read_text()), **out}
    if part in ("all", "stream"):
        rows = stream(by, rosters, syn, claims, cells, out)
        fa_edge(rows, cells, {"K": 1.5, "DEF": 1.5}, out)
    if part in ("all", "pivot"):
        pivot(by, rosters, syn, cells, out)
    f.write_text(json.dumps(out, indent=1, default=float))
    print("wrote", pad / "r2" / "kdef.json")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
