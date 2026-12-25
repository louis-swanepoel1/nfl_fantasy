"""Mate-out gap, Stage 1: the pure helpers (standard library only; tests/test_mategap.py).

Definitions are scripts/dev/mategap/reg.py's docstring (binding). Nothing here reads a file or fits anything.

  since_table   games since the key man went out, per event team-week
  net_stats     bias, net bias (each row less its season's no-sign baseline), MAE, bootstrap SE and z
  gate_cell     the registered Stage 1 gate for one cell; gate() for the 12
"""
from __future__ import annotations

import math
import random
from collections import defaultdict

KNOWN = ("out_row", "no_row", "res_roster", "out_report")     # keyshare/rows.KNOWN2: known out before kickoff
BUCKETS = ("1st", "2nd", "3rd+")
BOOT, SEED = 1000, 20261224
GATE_MIN_N, GATE_NET, GATE_Z, GATE_SEASON_Z = 40, 0.3, 2.0, -2.0
EPS = 1e-9


# ------------------------------------------------------------------------------------------------ games since
def top_absent(absent, known=KNOWN):
    """The event's largest-share known-out teammate (ties: the lower gsis), or None."""
    ks = [a for a in absent if a.get("cls") in known]
    return min(ks, key=lambda a: (-a["share"], a["gsis"])) if ks else None


def bucket(n):
    return None if n is None else BUCKETS[min(int(n), 3) - 1]


def since_table(team_weeks, group, known=KNOWN):
    """{(season, week, team): (gsis of the largest-share known-out teammate, games since he went out)} for every
    team-week of the group with a known-out teammate. since = 1 + the number of immediately preceding games of
    that team in the same season (the pack's team-weeks of the group, in week order) that list him known-out.
    A game that does not list him breaks the run; another season never counts."""
    by = defaultdict(dict)
    for t in team_weeks:
        if t["group"] == group:
            by[(t["season"], t["team"])][t["week"]] = t
    out = {}
    for (season, team), weeks in by.items():
        order = sorted(weeks)
        out_sets = {w: {a["gsis"] for a in weeks[w]["absent"] if a.get("cls") in known} for w in order}
        for i, w in enumerate(order):
            top = top_absent(weeks[w]["absent"], known)
            if top is None:
                continue
            n = 1
            for pw in reversed(order[:i]):
                if top["gsis"] not in out_sets[pw]:
                    break
                n += 1
            out[(season, w, team)] = (top["gsis"], n)
    return out


# ------------------------------------------------------------------------------------------------ bias
def _mean(xs):
    return sum(xs) / len(xs) if xs else None


def baseline(base_rows, val):
    """{(season, bk): mean(actual - val)} of the no-sign rows. bk = the row's baseline key (position, or position
    and seat class when seats are pooled)."""
    acc = defaultdict(lambda: [0.0, 0])
    for r in base_rows:
        a = acc[(r["season"], r["bk"])]
        a[0] += r["actual"] - r[val]
        a[1] += 1
    return {k: a[0] / a[1] for k, a in acc.items()}


def net_rows(rows, b, val):
    """Each row's (actual - val) less its season's baseline; a row whose season has no baseline is dropped."""
    return [r["actual"] - r[val] - b[(r["season"], r["bk"])] for r in rows if (r["season"], r["bk"]) in b]


def _sd(xs):
    n = len(xs)
    if n < 2:
        return None
    m = sum(xs) / n
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1))


def bootstrap(rows, base_rows, vals, n_boot=BOOT, seed=SEED):
    """Team-game bootstrap, both sides resampled: team-games (season, week, team) are drawn with replacement
    within their season; in each resample the baseline is re-read and the net bias recomputed. Returns
    {val: {"pooled": [net ...], season: [net ...]}}; a resample (or a season of one) in which an event row's
    baseline cell is empty, or no event row is drawn, is dropped from that list."""
    nv = len(vals)
    keys = sorted({r["bk"] for r in rows} | {r["bk"] for r in base_rows}, key=str)
    ki = {k: i for i, k in enumerate(keys)}
    nk = len(keys)
    w = 2 + 2 * nv                                  # per key: e_n, b_n, e_sum[v]..., b_sum[v]...
    cl = defaultdict(lambda: defaultdict(lambda: [0.0] * (nk * w)))
    for side, rs in ((0, rows), (1, base_rows)):
        for r in rs:
            v = cl[r["season"]][(r["week"], r["team"])]
            o = ki[r["bk"]] * w
            v[o + side] += 1
            for j, name in enumerate(vals):
                v[o + 2 + side * nv + j] += r["actual"] - r[name]
    seasons = sorted(cl)
    strata = {s: [tuple(cl[s][k]) for k in sorted(cl[s])] for s in seasons}
    rng = random.Random(seed)
    out = {name: defaultdict(list) for name in vals}
    L = nk * w
    for _ in range(n_boot):
        tot_n, tot = 0.0, [0.0] * nv
        ok_pooled = True
        for s in seasons:
            cs = strata[s]
            acc = [0.0] * L
            for c in rng.choices(cs, k=len(cs)):
                for i in range(L):
                    acc[i] += c[i]
            sn, ss, ok = 0.0, [0.0] * nv, True
            for k in range(nk):
                o = k * w
                en, bn = acc[o], acc[o + 1]
                if not en:
                    continue
                if not bn:
                    ok = False
                    break
                sn += en
                for j in range(nv):
                    ss[j] += acc[o + 2 + j] - en * acc[o + 2 + nv + j] / bn
            if not ok:
                ok_pooled = False
                continue
            if sn:
                for j, name in enumerate(vals):
                    out[name][s].append(ss[j] / sn)
                    tot[j] += ss[j]
                tot_n += sn
        if ok_pooled and tot_n:
            for j, name in enumerate(vals):
                out[name]["pooled"].append(tot[j] / tot_n)
    return out


def _side(rows, base_rows, val, draws):
    b = baseline(base_rows, val)
    nets = net_rows(rows, b, val)
    net = _mean(nets)
    se = _sd(draws) if draws is not None else None
    r = lambda x: None if x is None else round(x, 4)      # noqa: E731
    return {"bias": r(_mean([x["actual"] - x[val] for x in rows])), "net": r(net), "se": r(se),
            "z": None if net is None or not se else round(net / se, 3),
            "mae": r(_mean([abs(x["actual"] - x[val]) for x in rows])),
            "base_bias": r(_mean([x["actual"] - x[val] for x in base_rows])),
            "base_mae": r(_mean([abs(x["actual"] - x[val]) for x in base_rows])),
            "n_net": len(nets), "boot_used": None if draws is None else len(draws)}


def net_stats(rows, base_rows, vals=("served", "our"), seasons=(), n_boot=BOOT, seed=SEED):
    """One cell: pooled and per season, for each number in vals. Rows: dicts with season, week, team, bk, actual
    and the numbers. Net bias = mean over the cell's rows of (actual - number - that season's baseline for bk)."""
    bs = bootstrap(rows, base_rows, vals, n_boot, seed) if rows and n_boot else {v: {} for v in vals}
    out = {"n": len(rows), "base_n": len(base_rows), "seasons": {}}
    for v in vals:
        out[v] = _side(rows, base_rows, v, bs[v].get("pooled") if rows and n_boot else None)
    for s in seasons:
        rs = [r for r in rows if r["season"] == s]
        br = [r for r in base_rows if r["season"] == s]
        d = {"n": len(rs), "base_n": len(br)}
        for v in vals:
            d[v] = _side(rs, br, v, bs[v].get(s) if rs and n_boot else None)
        out["seasons"][s] = d
    return out


# ------------------------------------------------------------------------------------------------ gate
def gate_cell(cell, val="served"):
    """The registered gate for one cell: 40+ rows, pooled net bias > +0.3 a row, pooled z >= 2, and no season
    with net-bias z < -2 (a season with no z, too few rows to have one, cannot block). -> (open, [reasons])."""
    c = cell[val]
    why = []
    if cell["n"] < GATE_MIN_N:
        why.append(f"n {cell['n']} < {GATE_MIN_N}")
    if c["net"] is None or not c["net"] > GATE_NET:
        why.append(f"net {c['net']} not > {GATE_NET}")
    if c["z"] is None or c["z"] < GATE_Z:
        why.append(f"z {c['z']} < {GATE_Z}")
    bad = [s for s, d in sorted(cell.get("seasons", {}).items(), key=lambda kv: str(kv[0]))
           if d[val]["z"] is not None and d[val]["z"] < GATE_SEASON_Z]
    if bad:
        why.append("season z < -2: " + ", ".join(str(s) for s in bad))
    return (not why), why


def gate(cells, val="served"):
    """{open, cells: [names of open cells], why: {name: reasons}} over the gate cells given ({name: cell})."""
    res = {k: gate_cell(c, val) for k, c in cells.items()}
    opened = [k for k in cells if res[k][0]]
    return {"open": bool(opened), "cells": opened, "why": {k: res[k][1] for k in cells if not res[k][0]}}
