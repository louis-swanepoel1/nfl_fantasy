"""Derive later_weeks.NEXT_WEIGHT from data (reports/derivation_protocol.md; offline, numpy).

    python scripts/research_later_weeks.py          # the frame: .cache/research_later_weeks_rows.json.gz
    python scripts/dev/nextw/register.py            # pre-registration (before any score)
    python scripts/dev/nextw/derive.py              # scores, writes reports/derive_next_weight.json

later week = a x N + (1 - a) x neutral, with N our own model on next week's game (the level on his bye)
and neutral our own model on a neutral game, both as of the origin week. Control a = 0.5 scores exactly 0.
"""
from __future__ import annotations

import gzip
import json
import sys
from collections import defaultdict
from itertools import combinations
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import protocol as P  # noqa: E402
import stats as ST  # noqa: E402
from register import REG  # noqa: E402
from sources import CACHE, ROOT  # noqa: E402

OUT = ROOT / "reports" / "derive_next_weight.json"
GRID = np.round(np.arange(-0.20, 1.2001, 0.05), 2)
CTRL = int(np.where(GRID == 0.5)[0][0])
LEGAL = (0.0, 1.0)
SEASONS = list(P.ADOPT_SEASONS)
STARTERS = {"RB": 24, "WR": 24, "TE": 12}
MIN_CELL = 300
CLOSE = 0.10
BOOT = 400
SOUND = ("next week's value is our model on real posted lines and the neutral game is the player without a game; "
         "how much of next week's game carries into later weeks is a real, measurable quantity")
SIMPLEX = [(a / 20, b / 20, 1 - a / 20 - b / 20) for a in range(21) for b in range(21 - a)]


def load():
    rs = json.loads(gzip.decompress((CACHE / "research_later_weeks_rows.json.gz").read_bytes()))
    # starters: rank by the served level at the origin among every player the frame has at that origin
    lv = {}
    for r in rs:
        lv[(r["s"], r["w0"], r["pos"], r["key"])] = r["L"]
    rank = {}
    by = defaultdict(list)
    for (s, w0, pos, k), v in lv.items():
        by[(s, w0, pos)].append((-v, k))
    for (s, w0, pos), xs in by.items():
        for j, (_, k) in enumerate(sorted(xs)):
            rank[(s, w0, pos, k)] = j + 1
    rs = [r for r in rs if r["h"] in (2, 3, 4, 5) and r["s"] in SEASONS]
    F = {
        "s": np.array([r["s"] for r in rs]), "w0": np.array([r["w0"] for r in rs]),
        "h": np.array([r["h"] for r in rs]), "pos": np.array([r["pos"] for r in rs]),
        "key": np.array([r["key"] for r in rs]),
        "N": np.array([r["N"] if r["N"] is not None else r["L"] for r in rs], float),
        "neu": np.array([r["neutral"] for r in rs], float), "L": np.array([r["L"] for r in rs], float),
        "direct": np.array([r["direct"] for r in rs], float),
        "savg": np.array([r["savg"] if r["savg"] is not None else r["L"] for r in rs], float),
        "y": np.array([r["actual"] for r in rs], float), "cl": np.array([r["cluster"] for r in rs]),
        "team": np.array(teams(rs)),
        "start": np.array([rank[(r["s"], r["w0"], r["pos"], r["key"])] <= STARTERS[r["pos"]] for r in rs]),
    }
    F["week"] = F["w0"] + F["h"]
    F["hc"] = np.where(F["h"] >= 4, 4, F["h"])
    return F


def teams(rs):
    """His team for each row. The frame keeps the game ("2021-03-CAR-HOU"), not his side: it is the team common
    to his games of that origin (graded weeks are same-team), else to his games of the season, else the first."""
    side = lambda r: set(r["cluster"].split("-")[2:])     # noqa: E731
    by_o, by_s = defaultdict(list), defaultdict(list)
    for r in rs:
        by_o[(r["s"], r["w0"], r["key"])].append(side(r))
        by_s[(r["s"], r["key"])].append(side(r))
    out = []
    for r in rs:
        t = set.intersection(*by_o[(r["s"], r["w0"], r["key"])])
        if len(t) != 1:
            cnt = defaultdict(int)
            for x in by_s[(r["s"], r["key"])]:
                for y in x & side(r):
                    cnt[y] += 1
            t = {max(sorted(cnt), key=lambda y: cnt[y])}
        out.append(next(iter(t)))
    return out


def codes(a):
    return np.unique(a, return_inverse=True)[1]


def cmean(d, c):
    """Mean and cluster-robust SE of d (rows or rows x grid) with integer cluster codes c."""
    n = len(d)
    if n == 0:
        return None, None
    m = d.mean(axis=0)
    cc = codes(c)
    k = cc.max() + 1
    S = np.zeros((k,) + d.shape[1:])
    np.add.at(S, cc, d - m)
    se = np.sqrt((S ** 2).sum(axis=0) * (k / max(k - 1, 1))) / n
    return m, se


def plateau(E, c, mask):
    """(centre, best, lo, hi, mae per grid) on the rows in mask: the median of grid values within 1 SE of the best."""
    e = E[mask]
    mae = e.mean(axis=0)
    b = int(np.argmin(mae))
    m, se = cmean(e - e[:, [b]], c[mask])
    inside = GRID[(m <= se) | (np.arange(len(GRID)) == b)]
    centre = float(np.clip(np.median(inside), *LEGAL))
    return centre, float(GRID[b]), float(inside.min()), float(inside.max()), mae


def nested(E, c, F, cell_of=None):
    """Each row's weight: the plateau centre of the seasons before it, in its cell (pooled if the cell is thin)."""
    a = np.full(len(F["y"]), 0.5)
    picks = {}
    cells = [None] if cell_of is None else sorted(set(cell_of.tolist()))
    for s in SEASONS[1:]:
        before = F["s"] < s
        pooled_c = plateau(E, c, before)[0]
        for cell in cells:
            m = before if cell is None else before & (cell_of == cell)
            v = plateau(E, c, m)[0] if m.sum() >= MIN_CELL else pooled_c
            now = (F["s"] == s) if cell is None else (F["s"] == s) & (cell_of == cell)
            a[now] = v
            picks[f"{s}" if cell is None else f"{s}|{cell}"] = round(v, 3)
    return a, picks


def per_season(F, ctrl, new, mask=None):
    per = {}
    for s in SEASONS:
        m = (F["s"] == s) if mask is None else (F["s"] == s) & mask
        if not m.any():
            continue
        d = ST.paired_diff((ctrl[m] - F["y"][m]).tolist(), (new[m] - F["y"][m]).tolist(), F["cl"][m].tolist())
        per[s] = {"gain": d["mean"], "se": d["se"], "z": d["z"], "n": d["n"], "mae_a": d["loss_a"], "mae_b": d["loss_b"],
                  "pct": d["mean"] / d["loss_a"] if d["loss_a"] else None}
    return per


def pooled_cmp(F, ctrl, new, mask):
    d = ST.paired_diff((ctrl[mask] - F["y"][mask]).tolist(), (new[mask] - F["y"][mask]).tolist(), F["cl"][mask].tolist())
    return {"gain": d["mean"], "se": d["se"], "z": d["z"], "n": d["n"], "mae_a": d["loss_a"], "mae_b": d["loss_b"],
            "pct": d["mean"] / d["loss_a"] if d["loss_a"] else None}


def summ(v):
    p = v["pooled"]
    return {"adopt": v["adopt"], "path": v["path"], "pct": None if p.get("pct") is None else round(100 * p["pct"], 3),
            "z": p.get("z"), "n": p.get("n"), "wins_or_ties": v["wins_or_ties"],
            "seasons": {s: [None if d["pct"] is None else round(100 * d["pct"], 2), d["z"]] for s, d in v["seasons"].items()},
            "starters": None if not v["subset"] else [round(100 * (v["subset"]["pct"] or 0), 3), v["subset"]["z"], v["subset"]["n"]],
            "expected_realised_pct": None if v["expected_realised"] is None else round(100 * v["expected_realised"], 4),
            "reasons": v["reasons"], "registry": v["registry"], "watch": v["watch"]}


def ros_frame(F):
    """One row per player-origin: the sum of his graded weeks h2-5, and how many."""
    g = codes(np.char.add(np.char.add(F["s"].astype(str), "|"), np.char.add(np.char.add(F["w0"].astype(str), "|"), F["key"])))
    k = g.max() + 1
    first = np.zeros(k, int)
    first[g[::-1]] = np.arange(len(g))[::-1]
    n = np.bincount(g, minlength=k).astype(float)
    y = np.bincount(g, weights=F["y"], minlength=k)
    R = {x: F[x][first] for x in ("s", "w0", "pos", "key", "N", "neu", "L", "savg", "start")}
    team = F["team"][first]
    R.update(n=n, y=y, ybar=y / n, cl=np.char.add(np.char.add(R["s"].astype(str), "|"), team), g=g)
    return R


def pick_right(R):
    """Pairs a manager would compare: same origin and position, control values within 10%. Hit when the higher
    value at weight a had the higher points per graded week (0.5 on a tie of either). Per origin-week sums."""
    grp = defaultdict(list)
    for i in range(len(R["y"])):
        grp[(int(R["s"][i]), int(R["w0"][i]), str(R["pos"][i]))].append(i)
    val = GRID[None, :] * R["N"][:, None] + (1 - GRID[None, :]) * R["neu"][:, None]
    rows = []
    for (s, w0, pos), ii in sorted(grp.items()):
        ii = np.array(ii)
        c = val[ii, CTRL]
        a, b = np.triu_indices(len(ii), 1)
        hi = np.maximum(c[a], c[b])
        ok = (hi > 0) & (np.abs(c[a] - c[b]) <= CLOSE * hi)
        a, b = ii[a[ok]], ii[b[ok]]
        if not len(a):
            continue
        sv = np.sign(val[a] - val[b])
        sy = np.sign(R["ybar"][a] - R["ybar"][b])[:, None]
        hit = np.where((sv == 0) | (sy == 0), 0.5, (sv == sy).astype(float))
        both = R["start"][a] & R["start"][b]
        rows.append((s, w0, pos, len(a), hit.sum(axis=0), int(both.sum()), hit[both].sum(axis=0)))
    return rows


def pr_table(rows, sel=lambda r: True, starters=False):
    rr = [r for r in rows if sel(r)]
    wk = sorted({(r[0], r[1]) for r in rr})
    ix = {w: i for i, w in enumerate(wk)}
    n = np.zeros(len(wk))
    h = np.zeros((len(wk), len(GRID)))
    for r in rr:
        n[ix[(r[0], r[1])]] += r[5] if starters else r[3]
        h[ix[(r[0], r[1])]] += r[6] if starters else r[4]
    tot = n.sum()
    rate = h.sum(axis=0) / tot
    d = h - h[:, [CTRL]]                      # per origin-week, hits gained over the control
    se = np.sqrt((d ** 2).sum(axis=0) * len(wk) / max(len(wk) - 1, 1)) / tot
    gain = d.sum(axis=0) / tot
    return {"pairs": int(tot), "rate": rate, "gain": gain, "se": se}


def main():
    F = load()
    reg = P.Registry(REG)
    y = F["y"]
    pred = GRID[None, :] * F["N"][:, None] + (1 - GRID[None, :]) * F["neu"][:, None]
    E = np.abs(pred - y[:, None])
    c = codes(F["cl"])
    ctrl = pred[:, CTRL]
    allm = np.ones(len(y), bool)
    out = {"frame": {"rows": int(len(y)), "player_origins": None, "players": len(set(zip(F["s"].tolist(), F["key"].tolist()))),
                     "by_season": {int(s): int((F["s"] == s).sum()) for s in SEASONS},
                     "by_pos": {p: int((F["pos"] == p).sum()) for p in STARTERS},
                     "by_h": {int(h): int((F["h"] == h).sum()) for h in (2, 3, 4, 5)},
                     "starters": int(F["start"].sum()), "next_is_level": None},
           "grid": GRID.tolist()}

    # ---- cells -----------------------------------------------------------------------------------
    def cell(mask, name):
        centre, best, lo, hi, mae = plateau(E, c, mask)
        m, se = cmean(E[mask][:, [CTRL]] - E[mask], c[mask])
        return {"cell": name, "n": int(mask.sum()), "thin": bool(mask.sum() < MIN_CELL), "best": best, "plateau": [lo, hi],
                "centre": round(centre, 3), "mae_ctrl": round(float(mae[CTRL]), 4),
                "gain_best_pct": round(100 * float(m[int(np.argmin(mae))] / mae[CTRL]), 3),
                "z_best": None if se[int(np.argmin(mae))] == 0 else round(float(m[int(np.argmin(mae))] / se[int(np.argmin(mae))]), 2),
                "curve_pct": [round(100 * float(x / mae[CTRL]), 3) for x in m],
                "curve_z": [None if b == 0 else round(float(a / b), 2) for a, b in zip(m, se)]}
    cells = [cell(allm, "all")]
    for p in STARTERS:
        cells.append(cell(F["pos"] == p, p))
    for h, nm in ((2, "w+2"), (3, "w+3"), (4, "w+4,5")):
        cells.append(cell(F["hc"] == h, nm))
    cells.append(cell(F["start"], "starters"))
    cells.append(cell(~F["start"], "rest"))
    for s in SEASONS:
        cells.append(cell(F["s"] == s, str(s)))
    for nm, m in (("weeks 1-6", F["week"] <= 6), ("weeks 7-12", (F["week"] >= 7) & (F["week"] <= 12)), ("weeks 13-17", F["week"] >= 13)):
        cells.append(cell(m, nm))
    for p in STARTERS:
        for h, nm in ((2, "w+2"), (3, "w+3"), (4, "w+4,5")):
            for st, sn in ((True, "starters"), (False, "rest")):
                cells.append(cell((F["pos"] == p) & (F["hc"] == h) & (F["start"] == st), f"{p} {nm} {sn}"))
    out["cells"] = cells

    # ---- bootstrap (team-seasons): pooled optimum, plateau centre, and cell optimum minus pooled ---
    ts = codes(np.char.add(np.char.add(F["s"].astype(str), "|"), F["team"]))
    k = ts.max() + 1
    rng = np.random.default_rng(20261223)
    masks = {"all": allm, **{p: F["pos"] == p for p in STARTERS}, "w+2": F["hc"] == 2, "w+3": F["hc"] == 3,
             "w+4,5": F["hc"] == 4, "starters": F["start"], "rest": ~F["start"]}
    sums = {}
    for nm, m in masks.items():
        S = np.zeros((k, len(GRID)))
        np.add.at(S, ts[m], E[m])
        sums[nm] = S
    legal = (GRID >= LEGAL[0]) & (GRID <= LEGAL[1])
    opt = {nm: [] for nm in masks}
    for _ in range(BOOT):
        w = np.bincount(rng.integers(0, k, k), minlength=k).astype(float)
        for nm in masks:
            tot = w @ sums[nm]
            opt[nm].append(float(GRID[legal][int(np.argmin(tot[legal]))]))
    boot = {}
    for nm in masks:
        o = np.array(opt[nm])
        d = o - np.array(opt["all"])
        boot[nm] = {"opt_median": float(np.median(o)), "ci68": [float(np.quantile(o, .16)), float(np.quantile(o, .84))],
                    "ci95": [float(np.quantile(o, .025)), float(np.quantile(o, .975))],
                    "diff_vs_pooled": round(float(GRID[legal][int(np.argmin(sums[nm].sum(axis=0)[legal]))]
                                                  - GRID[legal][int(np.argmin(sums['all'].sum(axis=0)[legal]))]), 2),
                    "diff_se": round(float(d.std(ddof=1)), 3)}
        boot[nm]["interaction_z"] = None if boot[nm]["diff_se"] == 0 else round(boot[nm]["diff_vs_pooled"] / boot[nm]["diff_se"], 2)
    out["bootstrap"] = boot
    out["team_seasons"] = int(k)

    # ---- the three readings -----------------------------------------------------------------------
    centre_all = plateau(E, c, allm)
    centre_2125 = plateau(E, c, F["s"] < P.CURRENT)
    a_nested, picks = nested(E, c, F)
    out["readings"] = {"nested_picks": picks, "pick_for_2026_from_2021_25": round(centre_2125[0], 3),
                       "pooled_optimum": centre_all[1], "pooled_ci68": boot["all"]["ci68"], "pooled_ci95": boot["all"]["ci95"],
                       "plateau": [centre_all[2], centre_all[3]], "plateau_centre_2021_26": round(centre_all[0], 3),
                       "control": 0.5}

    # ---- variants ----------------------------------------------------------------------------------
    def value(a):
        return a * F["N"] + (1 - a) * F["neu"]
    variants = {"one_weight_nested": value(a_nested)}
    extra = {}
    for nm, cell_of in (("decay_by_horizon", F["hc"]), ("by_position", F["pos"]), ("by_starter", F["start"].astype(int))):
        a, pk = nested(E, c, F, cell_of)
        variants[nm] = value(a)
        extra[nm] = pk
    X = np.stack([F["N"], F["neu"], F["savg"]], axis=1)
    W = np.array(SIMPLEX)
    st = ctrl.copy()
    stack_w = {}
    for s in SEASONS[1:]:
        tr = F["s"] < s
        err = np.array([np.abs(X[tr] @ w - y[tr]).mean() for w in W])
        w = W[int(np.argmin(err))]
        st[F["s"] == s] = X[F["s"] == s] @ w
        stack_w[s] = [round(float(x), 2) for x in w]
    err_all = np.array([np.abs(X @ w - y).mean() for w in W])
    stack_w["in_sample_2021_26"] = [round(float(x), 2) for x in W[int(np.argmin(err_all))]]
    variants["stack_season_avg"] = st
    extra["stack_season_avg"] = stack_w
    variants["tri_direct"] = (F["N"] + F["direct"] + F["neu"]) / 3
    variants["pooled_optimum_in_sample"] = value(centre_all[1])
    extra["fixed_centre_in_sample"] = round(centre_all[0], 3)
    out["variant_params"] = extra

    R = ros_frame(F)
    out["frame"]["player_origins"] = int(len(R["y"]))

    def ros_cmp(new_rows):
        """ROS-sum MAE: per player-origin, sum of the graded weeks vs the sum of the values."""
        k2 = len(R["y"])
        pc = np.bincount(R["g"], weights=ctrl, minlength=k2)
        pn = np.bincount(R["g"], weights=new_rows, minlength=k2)
        per = {}
        for s in SEASONS:
            m = R["s"] == s
            d = ST.paired_diff((pc[m] - R["y"][m]).tolist(), (pn[m] - R["y"][m]).tolist(), R["cl"][m].tolist())
            per[s] = {"gain": d["mean"], "se": d["se"], "z": d["z"], "n": d["n"], "mae_a": d["loss_a"], "mae_b": d["loss_b"], "pct": d["mean"] / d["loss_a"]}
        m = R["start"]
        d = ST.paired_diff((pc[m] - R["y"][m]).tolist(), (pn[m] - R["y"][m]).tolist(), R["cl"][m].tolist())
        return per, {"gain": d["mean"], "se": d["se"], "z": d["z"], "n": d["n"], "mae_a": d["loss_a"], "mae_b": d["loss_b"], "pct": d["mean"] / d["loss_a"]}

    res = {}
    for nm, v in variants.items():
        per = per_season(F, ctrl, v)
        sub = pooled_cmp(F, ctrl, v, F["start"])
        ver = P.verdict(per, sub, SOUND, registry_entry=reg.entry("next_weight", nm))
        rper, rsub = ros_cmp(v)
        rver = P.verdict(rper, rsub, SOUND)
        cellz = {}
        for cn, m in list(masks.items())[1:]:
            pc_ = pooled_cmp(F, ctrl, v, m)
            cellz[cn] = [round(100 * (pc_["pct"] or 0), 3), pc_["z"], pc_["n"]]
        res[nm] = {"weekly": summ(ver), "ros_sum": summ(rver), "cells": cellz}
        if reg.entry("next_weight", nm)["result"] is None:
            w, r = res[nm]["weekly"], res[nm]["ros_sum"]
            reg.record("next_weight", nm, {"summary": f"weekly {w['pct']:+.3f}% z {w['z']}, 2026 z {w['seasons'][P.CURRENT][1]}, "
                                                      f"starters z {w['starters'][1]}; ROS sum {r['pct']:+.3f}% z {r['z']}; "
                                                      f"adopt {w['adopt']} ({w['path'] or w['registry'] or '; '.join(w['reasons'])})"})
    out["variants"] = res

    # ---- ROS-sum curve and pick-right curve over the grid --------------------------------------------
    k2 = len(R["y"])
    cnt = R["n"]
    rp = GRID[None, :] * (R["N"] * cnt)[:, None] + (1 - GRID[None, :]) * (R["neu"] * cnt)[:, None]
    RE = np.abs(rp - R["y"][:, None])
    rc = codes(R["cl"])

    def ros_cell(mask, name):
        e = RE[mask]
        mae = e.mean(axis=0)
        b = int(np.argmin(mae))
        m, se = cmean(e - e[:, [b]], rc[mask])
        inside = GRID[(m <= se) | (np.arange(len(GRID)) == b)]
        m2, se2 = cmean(e[:, [CTRL]] - e, rc[mask])
        return {"cell": name, "n": int(mask.sum()), "best": float(GRID[b]), "plateau": [float(inside.min()), float(inside.max())],
                "centre": round(float(np.clip(np.median(inside), *LEGAL)), 3), "mae_ctrl": round(float(mae[CTRL]), 3),
                "curve_pct": [round(100 * float(x / mae[CTRL]), 3) for x in m2],
                "curve_z": [None if q == 0 else round(float(p_ / q), 2) for p_, q in zip(m2, se2)]}
    out["ros_cells"] = [ros_cell(np.ones(k2, bool), "all")] + [ros_cell(R["pos"] == p, p) for p in STARTERS] + \
                       [ros_cell(R["start"], "starters"), ros_cell(~R["start"], "rest")]

    rows = pick_right(R)
    prs = {"all": pr_table(rows), "starter pairs": pr_table(rows, starters=True)}
    for p in STARTERS:
        prs[p] = pr_table(rows, lambda r, p=p: r[2] == p)
    out["pick_right"] = {nm: {"pairs": t["pairs"], "rate_ctrl": round(float(t["rate"][CTRL]), 4),
                              "best": float(GRID[int(np.argmax(t["rate"]))]),
                              "rate": [round(float(x), 4) for x in t["rate"]],
                              "gain_pts": [round(100 * float(x), 3) for x in t["gain"]],
                              "z": [None if s_ == 0 else round(float(g_ / s_), 2) for g_, s_ in zip(t["gain"], t["se"])]}
                         for nm, t in prs.items()}

    # ---- what moves: the derived fixed value against the control, on later-week values -------------
    d_val = centre_all[0]
    newv = d_val * R["N"] + (1 - d_val) * R["neu"]
    oldv = 0.5 * R["N"] + 0.5 * R["neu"]
    mv = {"derived": round(d_val, 3), "mean_abs_move_all": round(float(np.abs(newv - oldv).mean()), 3),
          "mean_abs_move_starters": round(float(np.abs(newv - oldv)[R["start"]].mean()), 3),
          "p95_abs_move_starters": round(float(np.quantile(np.abs(newv - oldv)[R["start"]], .95)), 3),
          "max_abs_move_starters": round(float(np.abs(newv - oldv)[R["start"]].max()), 3)}
    grp = defaultdict(list)
    for i in range(k2):
        if R["s"][i] == P.CURRENT:
            grp[(int(R["w0"][i]), str(R["pos"][i]))].append(i)
    t3 = t12 = n = 0
    for _, ii in grp.items():
        ii = np.array(ii)
        o = ii[np.argsort(-oldv[ii], kind="stable")]
        nw = ii[np.argsort(-newv[ii], kind="stable")]
        n += 1
        t3 += int(list(o[:3]) != list(nw[:3]))
        t12 += int(list(o[:12]) != list(nw[:12]))
    mv.update(origin_positions_2026=n, top3_order_changed=t3, top12_order_changed=t12)
    out["moves"] = mv

    OUT.write_text(json.dumps(out, indent=1, default=float))
    r = out["readings"]
    print(json.dumps(out["frame"]))
    print("readings", json.dumps(r))
    for cc in cells:
        print(f"{cc['cell']:22s} n {cc['n']:6d} best {cc['best']:+.2f} plateau {cc['plateau']} centre {cc['centre']} "
              f"gain@best {cc['gain_best_pct']:+.3f}% z {cc['z_best']}")
    print("boot", json.dumps(boot))
    for nm, v in res.items():
        print(nm, json.dumps(v["weekly"]), "\n   ROS", json.dumps(v["ros_sum"]), "\n   cells", json.dumps(v["cells"]))
    print("params", json.dumps(extra))
    for cc in out["ros_cells"]:
        print("ROS", cc["cell"], cc["n"], "best", cc["best"], "plateau", cc["plateau"], "centre", cc["centre"])
    for nm, t in out["pick_right"].items():
        print("PR", nm, t["pairs"], "ctrl", t["rate_ctrl"], "best", t["best"], "max z", max(z for z in t["z"] if z is not None))
    print("moves", json.dumps(mv))
    print("grid", GRID.tolist())
    print("all curve%", cells[0]["curve_pct"])
    print("all curve z", cells[0]["curve_z"])
    print("ros curve%", out["ros_cells"][0]["curve_pct"])
    print("ros curve z", out["ros_cells"][0]["curve_z"])
    print("pr gain", out["pick_right"]["all"]["gain_pts"])
    print("pr z", out["pick_right"]["all"]["z"])


if __name__ == "__main__":
    main()
