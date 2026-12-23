"""LADDER_Q with rivals reacting: four rival models, the readings under each, cells and regret (see register.py).

    python3 scripts/dev/ladderreact/score.py <scratchpad>     # reads <scratchpad>/r2/seats.json; writes ladderreact/out.json
"""
from __future__ import annotations

import json
import math
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "dev" / "stage10"))
sys.path.insert(0, str(ROOT / "scripts" / "dev" / "r2"))

import bids as R2  # noqa: E402
import derive as D  # noqa: E402
import protocol  # noqa: E402
import score as S10  # noqa: E402

POINT = 0.39                 # lineup points a FAAB dollar stands for (waivers.FAAB_POINT)
GRID = R2.QGRID
TODAY = 0.75
WINDOW = 14                  # days of league winning bids a team is taken to see
PRIMARY = ("a_fixed", "b_drift", "c_adversarial", "d_runner_up")
pc = R2.pos_class


def day(s):
    return date.fromisoformat(s["run"]).toordinal()


def level(bid, s):
    return math.log((bid + 1.0) / (s["mk"]["0.5"] + 1.0))


def quant(xs, q):
    xs = sorted(xs)
    if not xs:
        return None
    i = q * (len(xs) - 1)
    lo, hi = int(math.floor(i)), int(math.ceil(i))
    return xs[lo] + (xs[hi] - xs[lo]) * (i - lo)


class World:
    def __init__(self, seats):
        self.skill = [s for s in seats if s["pos"] in R2.SKILL]
        self.groups = defaultdict(list)
        for s in self.skill:
            self.groups[(s["season"], s["run"], s["pid"])].append(s)
        self.win = sorted((s for s in self.skill if (s["need"] or s["class"] == "starter now") and s["won"]
                           and s.get("real") is not None), key=lambda s: (s["season"], s["run"], s["pid"]))
        self.winners = sorted(({"day": day(v[0]), "season": k[0], "cls": pc(v[0]), "seat": w,
                                "second": max((x["bid"] for x in v if x is not w), default=None)}
                               for k, v in self.groups.items() for w in v if w["won"]), key=lambda x: x["day"])
        self.by_team = defaultdict(list)
        for s in sorted(self.skill, key=lambda s: (s["run"], s["pid"])):
            self.by_team[s["rid"]].append(s)

    def rivals(self, s):
        return [x for x in self.groups[(s["season"], s["run"], s["pid"])] if x is not s]

    def win_level(self, season, d, skip=None):
        xs = [level(w["seat"]["bid"], w["seat"]) for w in self.winners
              if w["season"] == season and d - WINDOW <= w["day"] < d and w["seat"] is not skip]
        return (sum(xs) / len(xs), len(xs)) if xs else (None, 0)


# ---- model b: the drift fit -------------------------------------------------------------------------------------
def drift_rows(W):
    rows = []
    for (season, rid), ss in _team_seasons(W).items():
        last = {}
        for s in ss:
            c = pc(s)
            if c in last:
                p = last[c]
                g = W.groups[(p["season"], p["run"], p["pid"])]
                price = next(x["bid"] for x in g if x["won"])
                others = [x["bid"] for x in g if x is not p]
                lost = 0.0 if p["won"] else 1.0
                gap = math.log((price + 1.0) / (p["bid"] + 1.0)) if lost else 0.0
                slack = math.log((max(others) + 1.0) / (p["bid"] + 1.0)) if (p["won"] and others) else 0.0
                M, n = W.win_level(season, day(s))
                lp = level(p["bid"], p)
                rows.append({"season": season, "ts": (season, rid), "cls": c, "y": level(s["bid"], s) - lp,
                             "x": [1.0, lost, gap, slack, (M if M is not None else lp), -lp],
                             "contested_win": float(bool(p["won"] and others))})
            last[c] = s
    return rows


def _team_seasons(W):
    out = defaultdict(list)
    for s in sorted(W.skill, key=lambda s: (s["run"], s["pid"])):
        out[(s["season"], s["rid"])].append(s)
    return out


NAMES = ["const", "b_loss", "lam", "lam_w", "kappa", "decay"]     # kappa: pull of the league's winning level; decay: own mean reversion


def fit(rows):
    beta, se = S10.ols([r["x"] for r in rows], [r["y"] for r in rows], [r["ts"] for r in rows])
    return dict(zip(NAMES, beta)), dict(zip(NAMES, se))


def drift_fit(W):
    rows = drift_rows(W)
    out = {"n": len(rows), "after_loss": int(sum(r["x"][1] for r in rows)), "team_seasons": len({r["ts"] for r in rows})}
    out["pooled"], out["pooled_se"] = fit(rows)
    out["by_season_left_out"] = {}
    for S in sorted({r["season"] for r in rows}):
        b, se = fit([r for r in rows if r["season"] != S])
        out["by_season_left_out"][S] = {"beta": b, "se": se}
    out["by_class"] = {}
    for c in ("RB", "WR_TE", "QB"):
        rc = [r for r in rows if r["cls"] == c]
        if len(rc) >= 40:
            b, se = fit(rc)
            out["by_class"][c] = {"n": len(rc), "after_loss": int(sum(r["x"][1] for r in rc)), "beta": b, "se": se}
    # plain reading: the change in level after a loss against after a win, and the next bid in dollars
    al = [r["y"] for r in rows if r["x"][1]]; aw = [r["y"] for r in rows if not r["x"][1]]
    out["mean_change_after_loss"] = round(float(np.mean(al)), 3); out["mean_change_after_win"] = round(float(np.mean(aw)), 3)
    # per team-season after-loss rise, shrunk to the pooled one
    raw = {}
    for ts in sorted({r["ts"] for r in rows}):
        a = [r["y"] for r in rows if r["ts"] == ts and r["x"][1]]; b = [r["y"] for r in rows if r["ts"] == ts and not r["x"][1]]
        if a and b:
            raw[ts] = (float(np.mean(a) - np.mean(b)), len(a), len(b))
    sd = float(np.std([r["y"] for r in rows]))
    pooled = float(np.mean(al) - np.mean(aw))
    v = {ts: sd * sd * (1.0 / na + 1.0 / nb) for ts, (_, na, nb) in raw.items()}
    tau2 = max(0.0, float(np.var([d for d, _, _ in raw.values()])) - float(np.mean(list(v.values()))))
    shr = {ts: pooled + (tau2 / (tau2 + v[ts])) * (d - pooled) if tau2 + v[ts] > 0 else pooled for ts, (d, _, _) in raw.items()}
    xs = sorted(shr.values())
    out["team_season_rise"] = {"n": len(raw), "pooled": round(pooled, 3), "between_var": round(tau2, 4),
                               "raw_p10_p50_p90": [round(quant([d for d, _, _ in raw.values()], q), 2) for q in (0.1, 0.5, 0.9)],
                               "shrunk_p10_p50_p90": [round(quant(xs, q), 3) for q in (0.1, 0.5, 0.9)]}
    return out


def toward_higher(fitd, k=2.0):
    """Coefficients k SE toward higher rival bids when we bid low: b_loss lower (a rival we no longer beat keeps
    more of his level), lam lower (losing by a smaller gap discourages him less), lam_w lower (a rival who wins
    with slack lowers less), kappa lower (cheap winning prices pull him down less), decay lower (it lasts)."""
    b, se = fitd["beta"], fitd["se"]
    return {"const": b["const"], "b_loss": b["b_loss"] - k * se["b_loss"], "lam": b["lam"] - k * se["lam"],
            "lam_w": b["lam_w"] - k * se["lam_w"], "kappa": max(0.0, b["kappa"] - k * se["kappa"]),
            "decay": min(1.0, max(0.0, b["decay"] - k * se["decay"]))}


# ---- the rival bid each model gives ---------------------------------------------------------------------------
def own_p90(W, x, d):
    c = pc(x)
    mine = [y["bid"] for y in W.by_team[x["rid"]] if pc(y) == c and day(y) < d]
    if len(mine) >= 4:
        return quant(mine, 0.9)
    lg = [y["bid"] for y in W.skill if pc(y) == c and day(y) < d]
    return quant(lg if lg else [y["bid"] for y in W.skill if pc(y) == c], 0.9)


def cap(b, x):
    return max(0, min(int(round(b)), int(math.floor(max(0.0, x["left"])))))


def gap_x(W, s, q):
    c = pc(s)
    gs = [w["seat"]["bid"] - w["second"] for w in W.winners if w["cls"] == c and w["second"] is not None and w["season"] < s["season"]]
    if len(gs) < 8:
        gs = [w["seat"]["bid"] - w["second"] for w in W.winners if w["cls"] == c and w["second"] is not None]
    return max(0.0, quant(gs, q))


def phantom(W, s):
    c, d = pc(s), day(s)
    xs = [w["second"] for w in W.winners if w["cls"] == c and w["second"] is not None and w["day"] < d]
    if len(xs) < 4:
        xs = [w["second"] for w in W.winners if w["cls"] == c and w["second"] is not None]
    return quant(xs, 0.5)


def static_top(W, model):
    """The best rival bid per winner's seat under a model that does not depend on our bid."""
    out = []
    for s in W.win:
        rv = W.rivals(s)
        if model == "a_fixed":
            t = s["top_rival"]
        elif model in ("c_adversarial", "e_phantom"):
            t = max((max(x["bid"], cap(own_p90(W, x, day(s)), x)) for x in rv), default=None)
            if t is None and model == "e_phantom":
                t = int(round(phantom(W, s)))
        elif model in ("d_runner_up", "d_p75"):
            t = None
            if rv:
                top = max(rv, key=lambda x: (x["bid"], -x["rid"]))
                rest = max((x["bid"] for x in rv if x is not top), default=-1)
                t = max(rest, max(top["bid"], cap(top["bid"] + gap_x(W, s, 0.5 if model == "d_runner_up" else 0.75), top)))
        out.append(t)
    return out


def drift_tops(W, coefs, q):
    """Sequential replay: per team-season in the winner's seat, each rival carries a log-level deviation."""
    tops = {}
    seq = defaultdict(list)
    for i, s in enumerate(W.win):
        seq[(s["season"], s["rid"])].append((i, s))
    for (season, _), items in seq.items():
        c = coefs[season]
        dev = defaultdict(float)
        for i, s in items:
            rv = W.rivals(s)
            b = R2.ladder(s, q=q)
            rb = {x["rid"]: cap((x["bid"] + 1.0) * math.exp(dev[x["rid"]]) - 1.0, x) for x in rv}
            top = max(rb.values(), default=None)
            tops[i] = top
            P = s["bid"]
            we_win = b >= 1 and (top is None or b > top)
            price = b if we_win else (top if top is not None else P)
            for x in rv:
                real = c["b_loss"] + c["lam"] * math.log((P + 1.0) / (x["bid"] + 1.0))       # he lost to P
                if we_win or rb[x["rid"]] < top or sum(1 for v in rb.values() if v == top) > 1 and x["rid"] != min(k for k, v in rb.items() if v == top):
                    cf = c["b_loss"] + c["lam"] * math.log((price + 1.0) / (rb[x["rid"]] + 1.0))
                else:                                                                         # he wins the claim instead
                    second = max([b] + [v for k, v in rb.items() if k != x["rid"]])
                    cf = c["lam_w"] * math.log((second + 1.0) / (rb[x["rid"]] + 1.0))
                dev[x["rid"]] = (1.0 - min(1.0, max(0.0, c["decay"]))) * dev[x["rid"]] + (cf - real)
            _, n = W.win_level(season, day(s) + WINDOW)          # winning bids that share a window with this one
            shift = c["kappa"] * math.log((price + 1.0) / (P + 1.0)) / max(1, n)
            for rid in range(1, 13):
                if rid != s["rid"]:
                    dev[rid] += shift
    return [tops[i] for i in range(len(W.win))]


def real_points(s):
    """S10.real_dollars before its dollars: lineup points over his bench, weighted as the rule weights weeks."""
    w = S10.bv.week_weights(s["week"], 0.5)
    return sum(w.get(x, 0.0) * par for x, st, par in s.get("real") or [])


# ---- scoring ----------------------------------------------------------------------------------------------------
def matrices(W, tops_by_q):
    n, m = len(W.win), len(GRID)
    B = np.array([[R2.ladder(s, q=q) for q in GRID] for s in W.win], float)
    T = np.array([[(-1 if tops_by_q[j][i] is None else tops_by_q[j][i]) for j in range(m)] for i in range(n)], float)
    won = (B >= 1) & (B > T)
    pts = np.array([real_points(s) for s in W.win])[:, None]
    dol = np.array([S10.real_dollars(s) for s in W.win])[:, None]
    return {"B": B, "won": won, "pts": np.where(won, pts - POINT * B, 0.0), "dol": np.where(won, dol - B, 0.0)}


def one_model(W, name, tops_by_q, out):
    X = matrices(W, tops_by_q)
    f = lambda k: np.array([k(s) for s in W.win])           # noqa: E731
    cl, season = f(lambda s: s["season"] * 100 + s["week"]), f(lambda s: s["season"])
    r = D.readings(X["pts"], cl, season, GRID, TODAY)
    r["table"] = [{"q": q, "won": int(X["won"][:, j].sum()), "faab": float((X["B"][:, j] * X["won"][:, j]).sum()),
                   "pts": round(float(X["pts"][:, j].sum()), 1), "dol": round(float(X["dol"][:, j].sum()), 1)} for j, q in enumerate(GRID)]
    r["dollar_reading"] = {k: v for k, v in D.readings(X["dol"], cl, season, GRID, TODAY).items()
                           if k in ("plateau_centre", "plateau", "pooled_opt", "nested_picks", "proposed", "pooled", "latest")}
    cells = {"RB": f(pc) == "RB", "WR_TE": f(pc) == "WR_TE", "QB": f(pc) == "QB",
             "contested": f(lambda s: bool(s["contested"])), "uncontested": ~f(lambda s: bool(s["contested"])),
             "RB_contested": (f(pc) == "RB") & f(lambda s: bool(s["contested"])),
             "WR_TE_contested": (f(pc) == "WR_TE") & f(lambda s: bool(s["contested"]))}
    r["cells"] = {}
    for cname, k in cells.items():
        if k.sum() < 10:
            continue
        c = D.interaction(X["pts"], cl, k, GRID)
        ti = GRID.index(TODAY)
        c["won_today"], c["curve"] = int(X["won"][k, ti].sum()), []
        for j, q in enumerate(GRID):
            t, se, z = D.tot_se((X["pts"][:, j] - X["pts"][:, ti])[k], cl[k])
            c["curve"].append({"q": q, "won": int(X["won"][k, j].sum()), "faab": float((X["B"][k, j] * X["won"][k, j]).sum()),
                               "d": round(t, 1), "z": None if z is None else round(z, 2)})
        k26 = k & (season == 2026)
        c["z_2026_at_centre"] = D.tot_se((X["pts"][:, GRID.index(c["cell_centre"])] - X["pts"][:, ti])[k26], cl[k26])[2]
        r["cells"][cname] = c
    out[name] = r
    print(name, D.brief(r))
    for cname, c in r["cells"].items():
        print("   cell", cname, {k: v for k, v in c.items() if k != "curve"})
    return X, cells, cl, season


def regret(Xs, mask=None):
    tot = {m: (X["pts"] if mask is None else X["pts"][mask]).sum(0) for m, X in Xs.items()}
    reg = {m: tot[m].max() - tot[m] for m in tot}
    prim = np.max([reg[m] for m in PRIMARY], 0)
    allm = np.max([reg[m] for m in reg], 0)
    return {"by_model": {m: [round(float(x), 1) for x in reg[m]] for m in reg},
            "best_by_model": {m: GRID[int(np.argmax(tot[m]))] for m in tot},
            "max_primary": [round(float(x), 1) for x in prim], "minimax_primary": GRID[int(np.argmin(prim))],
            "max_all": [round(float(x), 1) for x in allm], "minimax_all": GRID[int(np.argmin(allm))]}


def entry(W, Xs, tops, cl, season):
    """f_entry: does a cheap market draw rivals in, and how much entry the low rung survives."""
    rows = []
    for (S, run, pid), v in W.groups.items():
        w = next(x for x in v if x["won"])
        M, n = W.win_level(S, day(w))
        if M is None:
            continue
        c = pc(w)
        rows.append({"y": 1.0 if len(v) > 1 else 0.0, "x": [1.0, M, math.log(1.0 + w["mk"]["0.5"]), float(bool(w["main_run"])),
                                                           float(c == "RB"), float(c == "QB")], "g": S * 100 + w["week"]})
    beta, se = S10.ols([r["x"] for r in rows], [r["y"] for r in rows], [r["g"] for r in rows])
    names = ["const", "M_prev", "log_market", "main_run", "RB", "QB"]
    res = {"n": len(rows), "contest_rate": round(float(np.mean([r["y"] for r in rows])), 3), "beta": dict(zip(names, beta)),
           "se": dict(zip(names, se))}
    unc = np.array([s["top_rival"] is None for s in W.win])
    ti = GRID.index(TODAY)
    A, Ph, B = Xs["a_fixed"]["pts"], None, Xs["a_fixed"]["B"]
    ph_top = np.array([phantom(W, s) for s in W.win]).round()[:, None]
    pts = np.array([real_points(s) for s in W.win])[:, None]
    Ph = np.where((B >= 1) & (B > ph_top), pts - POINT * B, 0.0)
    # our share of a 14-day window's winning bids, and the fall in our winning level from 0.75 to q
    share = float(np.mean([1.0 / max(1, W.win_level(s["season"], day(s) + WINDOW)[1]) for s in W.win]))
    res["our_share_of_window"] = round(share, 3)
    res["implied"] = {}
    for q in (0.05, 0.1, 0.25, 0.4, 0.5):
        j = GRID.index(q)
        fall = float(np.mean(np.log((B[:, j] + 1.0) / (B[:, ti] + 1.0))))
        res["implied"][str(q)] = {"fall_in_our_level": round(fall, 2),
                                  "extra_entry": round(beta[1] * share * fall, 4),
                                  "extra_entry_2se": round((beta[1] - 2 * se[1]) * share * fall, 4)}
    def mix(pi):
        return np.where(unc[:, None], (1 - pi) * A + pi * Ph, A)
    res["by_pi"] = []
    for pi in [0, 0.02, 0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.4, 0.5, 0.75, 1.0]:
        Mx = mix(pi)
        tot = Mx.sum(0)
        r = D.readings(Mx, cl, season, GRID, TODAY)
        k26 = season == 2026
        row = {"pi": pi, "best": GRID[int(np.argmax(tot))], "centre": r["plateau_centre"], "plateau": r["plateau"], "proposed": r["proposed"],
               "regret": {str(q): round(float(tot.max() - tot[GRID.index(q)]), 1) for q in (0.1, 0.25, 0.35, 0.4, 0.5, 0.75)}}
        for q in (0.1, 0.25, 0.35, 0.4):
            d = Mx[:, GRID.index(q)] - Mx[:, ti]
            row["z_%s_v_today" % q] = [round(D.tot_se(d, cl)[2], 2), round(D.tot_se(d[k26], cl[k26])[2], 2)]
        res["by_pi"].append(row)
        print("entry pi", row)
    d10 = lambda pi: float((mix(pi)[:, GRID.index(0.1)] - mix(pi)[:, ti]).sum())          # noqa: E731
    lo, hi = 0.0, 1.0
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if d10(mid) > 0 else (lo, mid)
    res["pi_where_0.10_equals_0.75"] = round(lo, 3)
    res["pi_where_best_leaves_0.15"] = next((pi / 200 for pi in range(201) if GRID[int(np.argmax(mix(pi / 200).sum(0)))] > 0.15), None)
    # the minimax-regret value over pi in [0, x]: for the owner's range of belief
    res["minimax_over_pi"] = {}
    for top in (0.1, 0.2, 0.3, 0.5, 1.0):
        pis = [top * i / 20 for i in range(21)]
        reg = np.max([mix(p).sum(0).max() - mix(p).sum(0) for p in pis], 0)
        res["minimax_over_pi"][str(top)] = {"q": GRID[int(np.argmin(reg))], "max_regret": round(float(reg.min()), 1),
                                            "max_regret_0.10": round(float(reg[GRID.index(0.1)]), 1), "max_regret_0.75": round(float(reg[ti]), 1)}
    print("entry fit", {k: res[k] for k in ("n", "contest_rate", "beta", "se", "our_share_of_window", "implied")})
    print("entry break-even", res["pi_where_0.10_equals_0.75"], res["pi_where_best_leaves_0.15"], res["minimax_over_pi"])
    return res


def main(pad: Path):
    W = World(json.loads((pad / "r2" / "seats.json").read_text())["seats"])
    out = {"seats": len(W.win), "contested": sum(bool(s["contested"]) for s in W.win), "grid": GRID}
    dfit = drift_fit(W)
    out["drift_fit"] = dfit
    print("drift fit n", dfit["n"], "after loss", dfit["after_loss"], "\n  pooled", dfit["pooled"], "\n  se    ", dfit["pooled_se"],
          "\n  change after loss", dfit["mean_change_after_loss"], "after win", dfit["mean_change_after_win"],
          "\n  team-season rise", dfit["team_season_rise"], "\n  by class", dfit["by_class"])
    coefs = {S: v["beta"] for S, v in dfit["by_season_left_out"].items()}
    coefs_x = {S: toward_higher(v) for S, v in dfit["by_season_left_out"].items()}
    out["gap_x"] = {c: {str(q): quant([w["seat"]["bid"] - w["second"] for w in W.winners if w["cls"] == c and w["second"] is not None], q)
                        for q in (0.25, 0.5, 0.75)} for c in ("RB", "WR_TE", "QB")}
    print("gaps (win - second, pooled)", out["gap_x"])
    tops = {m: [static_top(W, m)] * len(GRID) for m in ("a_fixed", "c_adversarial", "d_runner_up", "d_p75", "e_phantom")}
    tops["b_drift"] = [drift_tops(W, coefs, q) for q in GRID]
    tops["b_drift_x"] = [drift_tops(W, coefs_x, q) for q in GRID]
    ti = GRID.index(TODAY)
    out["rival_bids"] = {m: {"mean_top_contested_at_0.10": round(float(np.mean([t for t in tops[m][GRID.index(0.1)] if t is not None])), 1),
                             "mean_top_contested_at_0.75": round(float(np.mean([t for t in tops[m][ti] if t is not None])), 1),
                             "seats_with_rival": sum(t is not None for t in tops[m][ti])} for m in tops}
    print("rival bids", out["rival_bids"])
    Xs, models = {}, {}
    for m in ("a_fixed", "b_drift", "b_drift_x", "c_adversarial", "d_runner_up", "d_p75", "e_phantom"):
        Xs[m], cells, cl, season = one_model(W, m, tops[m], models)
    out["models"] = models
    a = models["a_fixed"]["table"]
    out["control"] = {"at_0.75": next(x for x in a if x["q"] == 0.75), "at_0.10": next(x for x in a if x["q"] == 0.1),
                      "r2": {"0.75": [217, 2670], "0.10": [198, 277]}}
    print("control", out["control"])
    out["regret"] = {"all": regret(Xs)} | {c: regret(Xs, k) for c, k in cells.items() if k.sum() >= 10}
    for c, r in out["regret"].items():
        print("regret", c, "best", r["best_by_model"], "minimax primary", r["minimax_primary"], "all", r["minimax_all"])
        print("    max primary", dict(zip(GRID, r["max_primary"])))
    # every grid value under every model against today's: pooled and 2026 z (the single-choice table)
    single = {}
    for m, X in Xs.items():
        single[m] = {}
        for q in (0.05, 0.1, 0.15, 0.25, 0.35, 0.4, 0.45, 0.5, 0.6):
            j = GRID.index(q)
            d = X["pts"][:, j] - X["pts"][:, ti]
            t, se, z = D.tot_se(d, cl)
            k = season == 2026
            t26, _, z26 = D.tot_se(d[k], cl[k])
            ch = np.abs(d) > 1e-12
            _, _, zc = D.tot_se(d[ch], cl[ch])
            single[m][str(q)] = {"won": int(X["won"][:, j].sum()), "faab": float((X["B"][:, j] * X["won"][:, j]).sum()),
                                 "d": round(t, 1), "z": z and round(z, 2), "d_2026": round(t26, 1), "z_2026": z26 and round(z26, 2),
                                 "z_changed": zc and round(zc, 2)}
        single[m]["0.75"] = {"won": int(X["won"][:, ti].sum()), "faab": float((X["B"][:, ti] * X["won"][:, ti]).sum()), "d": 0.0}
        print("single", m, json.dumps(single[m]))
    out["single"] = single
    out["entry"] = entry(W, Xs, tops, cl, season)
    (pad / "ladderreact").mkdir(exist_ok=True)
    (pad / "ladderreact" / "out.json").write_text(json.dumps(out, indent=1, default=float))
    if "--record" in sys.argv:
        reg = protocol.Registry(ROOT / "reports" / "registry" / "ladder_react.jsonl")
        for m in models:
            r = models[m]
            reg.record("ladder_react", m, {k: r[k] for k in ("n", "plateau_centre", "plateau", "pooled_opt", "ci68", "ci95", "nested_picks",
                                                             "nested", "proposed", "pooled", "latest", "targeted", "sound")}
                       | {"cells": {c: {k: v for k, v in x.items() if k != "curve"} for c, x in r["cells"].items()},
                          "table": r["table"], "regret": out["regret"]["all"]["by_model"][m]})
        reg.record("ladder_react", "f_entry", out["entry"])
        (ROOT / "reports" / "registry" / "ladder_react.json").write_text(json.dumps(out, indent=1, default=float))
    print("wrote")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
