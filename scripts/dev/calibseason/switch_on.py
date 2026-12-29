"""Calib-season round 2 (switch-on), step 1: own_model.RIDGE QB 1000 and DEF 100 on, scored as registered.

    python scripts/dev/calibseason/switch_on.py step1     # walks (both arms), primary + matrix benchmark, record
    python scripts/dev/calibseason/switch_on.py rekey     # cache keys move at QB/DEF only (stdlib; record with --record)

Offline, numpy (step1). Reuses round 1's harness (base_calib.Ctx, Frame, matrix_frame): the served Base walk through
own_model_eval.walk_window, paired on identical rows, SE clustered by team-game, seasons at equal weight, seasons
before 2021 pooled only. Registered in reports/registry/calib_season_on_20261227.jsonl (idea ridge_qb_def_on,
primary served_qb_def_both_on). Writes only under .cache/calib_season/on/ and (record) the registry."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2]))
sys.path.insert(0, str(HERE.parent))

import derived_calib as DC  # noqa: E402
import own_model as OM  # noqa: E402
import protocol as P  # noqa: E402

ROOT = HERE.parents[3]
REG = ROOT / "reports" / "registry" / "calib_season_on_20261227.jsonl"
IDEA1, PRIMARY1 = "ridge_qb_def_on", "served_qb_def_both_on"
SOUND = ("shrinkage read from the data (round 1 Part A): a heavier ridge on the QB and DEF Base fits, "
         "owner's word 27 Dec 2026")
OFF = {"own_model.RIDGE": False, "matrix.RIDGE": False, "sim.RANGE_SEASON_SHARE": False}


def _short(per):
    return {s: {k: d.get(k) for k in ("n", "mae_a", "mae_b", "gain", "se", "z", "pct")} for s, d in per.items()}


def step1(record=True):
    import multiprocessing as mp

    import numpy as np
    import base_calib as B

    out = B.OUT / "on"
    out.mkdir(parents=True, exist_ok=True)
    B._K = B.Ctx()
    K = B._K
    assert DC.on_for("own_model.RIDGE", "QB") and DC.on_for("own_model.RIDGE", "DEF"), "step 1 is not on"
    files = {}
    for pos in ("QB", "DEF"):
        files[(pos, "off")] = out / f"step1_off_{pos}.npy"
        files[(pos, "on")] = out / f"step1_on_{pos}.npy"
    todo = [k for k, f in files.items() if not f.exists()]
    if todo:
        with mp.get_context("fork").Pool(min(len(todo), 2)) as pool:
            for k, arr in zip(todo, pool.map(_walk1, todo)):
                np.save(files[k], arr)
                print("walked", k, flush=True)
    arms = {k: np.load(f) for k, f in files.items()}
    base = None
    for p in B.POSITIONS:   # the other positions: round 1's control (never scored here)
        got = np.load(B.OUT / f"control_{p}.npy")
        base = got.copy() if base is None else np.where(np.isnan(base), got, base)

    def loader(const, v, poss):
        arr = base.copy()
        for pos in ("QB", "DEF"):
            k = np.isin(K.D.pos, [pos])
            arr[k] = arms[(pos, "on" if const == "ON" else "off")][k]
        return arr

    F = B.Frame(K.D, K.seasons, K.scored, loader, K.fired)
    ck = ("control", "today", B.POSITIONS)
    res = {"values": {"QB": OM.ridge("QB"), "DEF": OM.ridge("DEF")}, "positions": {}}
    reg = P.Registry(REG)
    for pos in ("QB", "DEF"):
        seasons = [s for s in K.seasons(pos) if F.mask((pos,))[K.D.season == s].any()]
        po = P.pooled_only_seasons(seasons)
        zero = P.pooled(F.per_season(ck, ("OFF", "x", (pos,)), ((pos,), None), seasons))
        assert zero["gain"] == 0 and zero["z"] == 0.0, zero          # the off arm against itself scores exactly 0
        r1 = np.load(B.pfile("RIDGE", {"QB": 1000, "DEF": 100}[pos], pos))
        m = F.mask((pos,))
        same_r1 = float(np.nanmax(np.abs(r1[m] - F.pred("ON", "on", (pos,))[m])))
        onk = ("ON", "on", (pos,))
        per = F.per_season(ck, onk, ((pos,), None), seasons)
        sub = P.pooled({s: d for s, d in F.per_season(ck, onk, ((pos,), "starters"), seasons).items()
                        if d.get("se") is not None})
        pooled = P.pooled(per)
        pr = F.pick_right(ck, onk, (pos,), seasons)
        prz = (pr["pooled"] or {}).get("z")
        cell = {"n": int(m.sum()), "seasons": seasons, "pooled_only": list(po), "pooled": pooled,
                "by_season": _short(per), "targeted_starters": sub, "pick_right": pr,
                "max_abs_vs_round1_walk": round(same_r1, 9)}
        res["positions"][pos] = cell
        print(pos, "pooled", pooled, "targeted", sub.get("z"), "pick-right", pr["pooled"], flush=True)
    if record:
        # verdict after the result is recorded, so the registry entry carries it (registration time precedes it)
        pre = reg.entry(IDEA1, PRIMARY1)
        assert pre and pre["primary"] and pre["result"] is None, "primary already scored or not registered"
    for pos, cell in res["positions"].items():
        per = {int(s): d for s, d in cell["by_season"].items()}
        ent = reg.entry(IDEA1, PRIMARY1)
        v = P.verdict(per, subset=cell["targeted_starters"], sound=SOUND, seasons=tuple(cell["seasons"]),
                      pooled_only=cell["pooled_only"], registry_entry=ent)
        blocks = P.season_check(per, pooled_only=cell["pooled_only"])
        prz = (cell["pick_right"]["pooled"] or {}).get("z")
        ship = ("on" if v["adopt"] and not blocks else
                "on with guard" if v["adopt"] and len(blocks) == 1 else "off")
        if prz is not None and prz < -2:
            ship = "off"
        cell.update(verdict=v["verdict"], path=v["path"], reasons=v.get("reasons"), season_block=blocks,
                    guard=v.get("guard"), ship=ship, expected_realised=v.get("expected_realised"))
        print(pos, "->", v["verdict"], v["path"], "blocks", blocks, "ship:", ship, flush=True)
    # matrix.RIDGE on the matrix model's own MAE (benchmark only), round 1's walk at each value
    mg = json.loads((B.OUT / "matrix_grid.json").read_text())
    MF = B.matrix_frame(mg)
    mres = {}
    for pos, val in DC.DERIVED["matrix.RIDGE"].items():
        val = int(val) if float(val).is_integer() else val
        seasons = list(P.ADOPT_SEASONS)
        per = MF.per_season(("matrix.RIDGE", 1, (pos,)), ("matrix.RIDGE", val, (pos,)), ((pos,), None), seasons)
        mres[pos] = {"value": val, "pooled": P.pooled(per), "by_season": _short(per)}
        print("matrix", pos, val, mres[pos]["pooled"], flush=True)
    (out / "step1.json").write_text(json.dumps({"primary": res, "matrix": mres}, indent=1, default=str))
    if record:
        reg.record(IDEA1, PRIMARY1, {"summary": {p: {k: c[k] for k in ("verdict", "path", "ship")}
                                                 for p, c in res["positions"].items()}, **res})
        v_ok = {p: P.verdict({int(s): d for s, d in c["by_season"].items()}, subset=c["targeted_starters"],
                             sound=SOUND, seasons=tuple(c["seasons"]), pooled_only=c["pooled_only"],
                             registry_entry=reg.entry(IDEA1, PRIMARY1))["verdict"] for p, c in res["positions"].items()}
        assert all(v_ok[p] == res["positions"][p]["verdict"] for p in v_ok), v_ok
        reg.record(IDEA1, "matrix_ridge_benchmark", {"summary": {p: {"pct": c["pooled"]["pct"], "z": c["pooled"]["z"]}
                                                                for p, c in mres.items()}, "cells": mres})
    return res, mres


def _walk1(key):
    import base_calib as B
    pos, arm = key
    if arm == "off":
        with mock.patch.object(DC, "ON", OFF):
            assert OM.ridge(pos) == 1.0
            return B.walk(pos)
    assert OM.ridge(pos) == DC.DERIVED["own_model.RIDGE"][pos]
    return B.walk(pos)


def rekey(record=False):
    """With the switch on, QB and DEF cache keys (median fit, residual packs) are new; RB/WR/TE/K keys are today's."""
    m = {"names": ["a"], "n": 10, "beta": [0.1, 0.2]}
    on = {p: (OM.median_cfg(p), OM.pe_cfg(p), OM.median_key(m, p)) for p in OM.RIDGE}
    with mock.patch.object(DC, "ON", OFF):
        off = {p: (OM.median_cfg(p), OM.pe_cfg(p), OM.median_key(m, p)) for p in OM.RIDGE}
    moved = sorted(p for p in OM.RIDGE if on[p] != off[p])
    res = {"moved": moved, "unchanged": sorted(set(OM.RIDGE) - set(moved)),
           "ridge_on": {p: OM.ridge(p) for p in OM.RIDGE}, "export_spec_ridge_WR": OM.RIDGE.get("WR", 1.0)}
    assert moved == ["DEF", "QB"], res
    print(json.dumps(res))
    if record:
        P.Registry(REG).record(IDEA1, "refit_caches_rekey", res)
    return res


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "step1"
    if cmd == "step1":
        step1(record="--no-record" not in sys.argv)
    elif cmd == "rekey":
        rekey(record="--record" in sys.argv)
