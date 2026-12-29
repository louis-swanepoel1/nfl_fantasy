"""K/DEF priors, task 2: the scorer for constants no served K/DEF number reads (def_absences, def_components,
def_rates). Each is scored on its own module's outcome, named in its registered spec, with the registered rule:
a nested walk by season, paired differences with SEs clustered by game, seasons at equal weight, protocol.verdict
on the sound path with the season check. Research only (numpy); no build loads this.

A harness hands in, per grid value, one loss per scored row (an absolute error, or a mean of scaled absolute
errors), plus each row's season, week and cluster. Today's value is the control: its loss against itself is 0.
Pick-right on close pairs does not apply (these numbers rank no players); it is recorded as not applicable.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
import kd_walk as KD  # noqa: E402
from stats import paired_diff  # noqa: E402

P = KD.P
REG = KD.ROOT / "reports" / "registry" / "kdef_priors_20261228.jsonl"
RES = KD.ROOT / "reports" / "research_kdef_priors.json"
REFINE = HERE.parent / "mod_refine.json"
DIAG = ("cells", "six_season_only", "pick_right_close1", "predict_only")
BANDS = {"weeks 1-6": lambda w: w <= 6, "weeks 7-12": lambda w: (w >= 7) & (w <= 12), "weeks 13+": lambda w: w >= 13}


def lab_of(v) -> str:
    return v if isinstance(v, str) else f"{v:g}"


def extra(idea) -> list:
    return (json.loads(REFINE.read_text()) if REFINE.exists() else {}).get(idea, [])


def full_grid(idea, grid1) -> list:
    return sorted(set(grid1) | set(extra(idea)))


def register(idea, spec, grid, today):
    reg = P.Registry(REG)
    if reg.primary(idea) is None:
        reg.register(idea, "nested_wf", spec, primary=True)
        for d in DIAG:
            reg.register(idea, d, f"Diagnostic of {idea}: {d} (as the primary's spec defines it; 'not applicable' "
                         "is recorded where the module has no such reading).", primary=False)
    for v in grid:
        n = f"fixed {lab_of(v)}"
        if reg.entry(idea, n) is None:
            reg.register(idea, n, f"Diagnostic (fixed_grid): {lab_of(v)} held for every season."
                         + (" Today's value: the control." if v == today else ""), primary=False)
    return reg


def round2(idea, grid, best, kind="lin", lo=None, hi=None) -> list:
    """The half step either side of the optimum and one more step past an edge (unless the stated bound)."""
    g = sorted(grid)
    i, new = g.index(best), []
    for j in (i - 1, i + 1):
        if 0 <= j < len(g):
            new.append(math.sqrt(best * g[j]) if kind == "geo" and best > 0 and g[j] > 0 else (best + g[j]) / 2)
    if i == 0 and (lo is None or best > lo):
        x = best / 2 if kind == "geo" else best - (g[1] - g[0])
        new.append(x if lo is None else max(lo, x))
    if i == len(g) - 1 and (hi is None or best < hi):
        x = best * 2 if kind == "geo" else best + (g[-1] - g[-2])
        new.append(x if hi is None else min(hi, x))
    new = [int(round(x)) if kind == "int" else float(f"{x:.4g}") for x in new]
    add = json.loads(REFINE.read_text()) if REFINE.exists() else {}
    add[idea] = sorted(set(add.get(idea, [])) | {v for v in new if v not in g})
    REFINE.write_text(json.dumps(add, indent=1, sort_keys=True) + "\n")
    return add[idea]


def _cmp(la, lb, cl, m) -> dict:
    if not m.any():
        return {"n": 0}
    d = paired_diff(la[m].tolist(), lb[m].tolist(), cl[m].tolist())
    se = d["se"]
    z = None if se is None else (d["mean"] / se if se else (0.0 if d["mean"] == 0 else None))
    return {"n": d["n"], "mae_a": d["loss_a"], "mae_b": d["loss_b"], "gain": d["mean"], "se": se, "z": z,
            "pct": d["mean"] / d["loss_a"] if d["loss_a"] else None}


def _season_mae(L, season, seasons, m):
    return {v: {s: float(x[m & (season == s)].mean()) for s in seasons if (m & (season == s)).any()} for v, x in L.items()}


def best(L, season, seasons, today, m):
    return KD.best_value(_season_mae(L, season, seasons, m), [s for s in seasons if (m & (season == s)).any()], today)


def nested(L, season, seasons, today, m):
    mae = _season_mae(L, season, seasons, m)
    have = [s for s in seasons if s in mae[today]]
    out, picks = np.full(len(season), np.nan), {}
    for j, s in enumerate(have):
        picks[s] = today if j == 0 else KD.best_value(mae, have[:j], today)
        k = season == s
        out[k] = L[picks[s]][k]
    return out, picks, KD.best_value(mae, have, today)


def compare(la, lb, season, cl, seasons, m, target, sound) -> dict:
    per = {}
    for s in seasons:
        c = _cmp(la, lb, cl, m & (season == s))
        if c.get("n"):
            per[s] = c
    tg = _cmp(la, lb, cl, m & target) if (m & target).any() else {"n": 0}
    sub = {k: tg[k] for k in ("gain", "se", "z", "n", "pct")} if tg.get("n") else None
    v = P.verdict(per, subset=sub, sound=sound, seasons=tuple(sorted(per)), pooled_only=P.pooled_only_seasons(tuple(per)))
    return {"seasons": per, "pooled": KD.pool(per), "targeted": tg,
            "verdict": {k: v.get(k) for k in ("adopt", "verdict", "path", "reasons", "season_block", "guard")},
            "passes": bool(v.get("adopt"))}


def readings(L, season, cl, seasons, today, m, frame=None, boot=KD.BOOT, seed=KD.SEED) -> dict:
    vals = sorted(L)
    frame = m if frame is None else frame
    seas = [s for s in seasons if (m & (season == s)).any()]
    if not seas:
        return {"n": 0}
    mae = _season_mae(L, season, seas, m)
    opt = KD.best_value(mae, seas, today)
    plateau = []
    for v in vals:
        g = KD.pool({s: _cmp(L[v], L[opt], cl, m & (season == s)) for s in seas})
        if v == opt or not g["se"] or g["gain"] <= g["se"]:
            plateau.append(v)
    rng = np.random.default_rng(seed)
    tot, cnt = np.zeros((boot, len(vals))), np.zeros(boot)
    for s in [x for x in seasons if (frame & (season == x)).any()]:
        kf = frame & (season == s)
        cls = np.unique(cl[kf])
        idx = rng.integers(0, len(cls), size=(boot, len(cls)))
        k = np.where(m & (season == s))[0]
        if not len(k):
            continue
        inv = np.searchsorted(cls, cl[k])
        loss = np.stack([L[v][k] for v in vals], 1)
        cs, cn = np.zeros((len(cls), len(vals))), np.bincount(inv, minlength=len(cls)).astype(float)
        np.add.at(cs, inv, loss)
        n = cn[idx].sum(1)
        ok = n > 0
        tot[ok] += cs[idx].sum(1)[ok] / n[ok][:, None]
        cnt += ok
    draws = (tot / np.maximum(cnt, 1)[:, None]).argmin(1)
    lo, hi = np.percentile(draws, [2.5, 97.5])
    return {"n": int(m.sum()), "optimum": opt, "interval95": [vals[int(math.floor(lo))], vals[int(math.ceil(hi))]],
            "plateau": plateau, "plateau_centre": plateau[(len(plateau) - 1) // 2], "draws": draws.astype(float),
            "pooled_mae": {lab_of(v): sum(mae[v].values()) / len(seas) for v in vals},
            "share_at_today": float((draws == vals.index(today)).mean())}


def derive(idea, L, today, season, week, cl, target, sound, cells=None, record=True, notes=None, extra_diag=None) -> dict:
    """The registered scoring of one constant. L: {grid value: loss per row} (NaN = not scored)."""
    reg = P.Registry(REG)
    ok = np.ones(len(season), bool)
    for x in L.values():
        ok &= ~np.isnan(x)
    seasons = sorted(int(s) for s in np.unique(season[ok]))
    npred, picks, nxt = nested(L, season, seasons, today, ok)
    tdict = target if isinstance(target, dict) else {v: target for v in L}     # {value: its targeted rows}
    target = np.zeros(len(season), bool)
    for s, v in picks.items():
        target |= tdict[v] & (season == s)
    prim = compare(L[today], npred, season, cl, seasons, ok, target, sound)
    rd = readings(L, season, cl, seasons, today, ok)
    fixed = {lab_of(v): compare(L[today], L[v], season, cl, seasons, ok, tdict[v], sound) for v in sorted(L)}
    cl_out = {}
    masks = {n: f(week) for n, f in BANDS.items()}
    masks.update(cells or {})
    for n, mk in masks.items():
        t = KD.cell_test(rd, readings(L, season, cl, seasons, today, ok & mk, frame=ok))
        t["nested_in_cell"] = KD.pool({s: _cmp(L[today], npred, cl, ok & mk & (season == s)) for s in seasons})
        cl_out[n] = t
    six = [s for s in seasons if s >= P.POOLED_ONLY_BEFORE]
    if six == seasons:
        six_res = {"same_as_primary": True, "why": "every scored season is 2021 or later: no pooled-only season"}
    else:
        m6 = ok & np.isin(season, six)
        n6, p6, x6 = nested(L, season, six, today, m6)
        six_res = {"pick_2027": lab_of(x6), "picks": {s: lab_of(v) for s, v in p6.items()},
                   **compare(L[today], n6, season, cl, six, m6, target, sound)}
    passes = prim["passes"]
    outcome = "DERIVED-OFF" if passes and nxt != today else "MEASURED-STANDS"
    why = ("the nested walk passes and picks a value other than today's" if outcome == "DERIVED-OFF" else
           "the nested pick for 2027 is today's value" if nxt == today else
           "the primary fails: " + "; ".join(prim["verdict"].get("reasons") or []))
    res = KD.clean({"today": today, "grid": [lab_of(v) for v in sorted(L)], "rows": int(ok.sum()), "seasons_scored": seasons,
                    "pooled_only": list(P.pooled_only_seasons(tuple(seasons))), "targeted_rows": int((ok & target).sum()),
                    "nested_pick_2027": lab_of(nxt), "picks_by_season": {s: lab_of(v) for s, v in picks.items()},
                    "primary": prim, "readings": rd, "fixed_grid": fixed, "cells": cl_out, "six_season_only": six_res,
                    "pick_right_close1": {"not_applicable": "the module's outcome ranks no players"},
                    "pick_right": {"not_applicable": "the module's outcome ranks no players"},
                    "predict_only": (extra_diag or {}).get("predict_only", {"not_applicable": "see the spec"}),
                    "outcome": outcome, "why": why, "notes": notes or {}})
    p = res["primary"]["pooled"]
    KD.log(idea, outcome, "pick", lab_of(nxt), "pooled %", p["pct"], "z", p["z"], "targeted z", res["primary"]["targeted"].get("z"),
           "opt", lab_of(rd["optimum"]), [lab_of(x) for x in rd["interval95"]], "plateau", lab_of(rd["plateau_centre"]),
           "seasons z", {s: (round(d["z"], 2) if d.get("z") is not None else None) for s, d in res["primary"]["seasons"].items()})
    if record:
        reg.record(idea, "nested_wf", {x: res[x] for x in ("today", "nested_pick_2027", "picks_by_season", "primary",
                                                           "readings", "outcome", "why", "rows", "targeted_rows", "notes")})
        for v in sorted(L):
            f = res["fixed_grid"][lab_of(v)]
            reg.record(idea, f"fixed {lab_of(v)}", {"pooled": f["pooled"], "targeted": f["targeted"],
                                                    "season_z": {y: d["z"] for y, d in f["seasons"].items()},
                                                    "verdict": f["verdict"]["verdict"]})
        for d in DIAG:
            reg.record(idea, d, res[d])
    return res


def save(key, results: dict):
    allres = json.loads(RES.read_text()) if RES.exists() else {}
    allres.setdefault("def", {}).setdefault(key, {}).update(results)
    RES.write_text(json.dumps(allres, indent=1, sort_keys=True) + "\n")
