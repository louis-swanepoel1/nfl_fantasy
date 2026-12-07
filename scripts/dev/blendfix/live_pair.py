#!/usr/bin/env python3
"""blendfix round: the live Week-N check of the line lean and the WR inputs (a dev tool; reports/blendfix_round.md).

    python3 scripts/dev/blendfix/live_pair.py OUT.json --models DIR --cache DIR [--no-lean] [--fast] [--alt-models DIR]

Builds the owner's board as scripts/dev/blend_check.py does (build_board.gather + model.build_board, every blend
position on in process), with the blend's exports read from --models (blend_model.MODELS) and the blend step's
private copies (blend_live_<s>_<w>.json, blend_facts_<s>_<w>.pkl) written to and read from --cache instead of the
shared cache, so a check never replaces the copies a real fast build reads. --no-lean sets LEAN_MAX to 0 (the
numbers before the lean). Writes every RB/WR/TE player's this-week and next-week healthy number and mean, the
recipe, the line lean's weight and implied total, and the blend step's summary (seconds, peak memory). Restore
data/trade_values_history.json afterwards if the build rewrote it (git checkout). Standard library only.

--next-null-off: next week's column guard skips the null shares (see the option's help); the rest of the guards run.

--alt-models DIR: the same rows (one build: same statuses, lines and own_model numbers) are also scored with the
exports in DIR, and every RB/WR/TE player's this-week and next-week median is written four ways from the same
champion: "alt" and "main" exports, each without and with the lean ("four" in OUT.json; blend_live.finish, the
build's own function). Live data moving between two builds can't then pass for a model change.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("out", type=Path)
    ap.add_argument("--models", type=Path, required=True)
    ap.add_argument("--cache", type=Path, required=True)
    ap.add_argument("--no-lean", action="store_true")
    ap.add_argument("--fast", action="store_true")
    ap.add_argument("--alt-models", type=Path)
    ap.add_argument("--next-null-off", action="store_true",
                    help="next week's column guard skips every null share (a check run after Sunday's games, before "
                         "their stats are published: last-game columns are null for players who have played)")
    a = ap.parse_args(argv)
    os.environ["FAST_BUILD"] = "1" if a.fast else "0"
    import blend_live as BL
    import blend_model as BM
    import build_board as BB
    import model
    BM.MODELS = a.models
    if a.no_lean:
        BM.LEAN_MAX = 0.0
    a.cache.mkdir(parents=True, exist_ok=True)
    real = BL.apply
    BL.apply = lambda *x, **k: real(*x, **dict(k, cache_dir=a.cache))
    BL.load_switch = lambda path=None: {p: True for p in BL.POSITIONS}
    if a.next_null_off:
        BL.status_dependent_cols = lambda: None
    cap = {}
    if a.alt_models:
        real_score = BL._score

        def spy(rows, models, ecr, champs, now, kinds, rep, week, positions=BL.POSITIONS):
            out = real_score(rows, models, ecr, champs, now, kinds, rep, week, positions)
            if "this" in kinds and "next" in kinds and "main" not in cap:
                alt = {p: BM.load(BM.model_path(p, a.alt_models), build=None) for p in models}
                cap.update(main=(out, dict(models)), alt=(real_score(rows, alt, ecr, champs, now, kinds, BL.Report(),
                                                                     week, positions), alt), champs=champs)
            return out
        BL._score = spy
    t0 = time.time()
    inputs = BB.gather()
    ctx = model.Ctx(inputs)
    board = model.build_board(inputs, ctx)
    sp = inputs.sleeper_players
    out = {}
    for sid, e in ctx.matrix_values.items():
        pos = (sp.get(sid) or {}).get("position")
        if pos not in BL.POSITIONS or not isinstance(e, dict):
            continue
        n = (ctx.next_values or {}).get(sid) or {}
        out[sid] = {"name": (sp.get(sid) or {}).get("full_name"), "pos": pos, "team": (sp.get(sid) or {}).get("team"),
                    "healthy": e.get("healthy"), "mean": e.get("mean"), "own": e.get("own"), "recipe": e.get("recipe"),
                    "neutral": e.get("neutral"), "next": n.get("healthy"), "next_mean": n.get("mean"),
                    "next_own": n.get("own"), "next_recipe": n.get("recipe")}
    # the lean's inputs per player, from the private copy (this week's and next week's rows' implied totals)
    try:
        kept = json.loads((a.cache / f"blend_live_{inputs.season}_{board['week']:02d}.json").read_text())
        for kind in ("this", "next"):
            for sid, k in kept.get(kind, {}).items():
                if sid in out:
                    imp = (k.get("x") or {}).get(BM.LEAN_COL)
                    out[sid][f"{kind}_implied"] = imp
                    qrow = k.get("x") if kind in BL.QB_LEAN_KINDS else None     # the QB-change lean (blendfix2)
                    out[sid][f"{kind}_w"] = BM.lean_weight_for(imp, k.get("pos"), qrow) if not a.no_lean else 0.0
                    out[sid][f"{kind}_qb_change"] = BM.qb_change(k.get("x"))
    except Exception as e:  # noqa: BLE001
        print("no copy:", e)
    four = {}
    if cap:
        for kind in ("this", "next"):
            for sid in out:
                c = cap["champs"][kind].get(sid)
                if c is None:
                    continue
                cell = {}
                for tag in ("alt", "main"):
                    scored, models = cap[tag]
                    k = scored[kind].get(sid)
                    if not k or k["pos"] not in models:
                        continue
                    mem = dict(k["m"], champ=c[0])
                    # the alt exports are served as before this round: the line lean only (no QB-change lean)
                    drop = (BM.LEAN_COL,) + (tuple(BM.QB_LEAN_COLS) if tag == "alt" else ())
                    x0 = {kk: v for kk, v in k["x"].items() if kk not in drop}
                    x1 = {kk: v for kk, v in k["x"].items() if kk not in drop[1:]}
                    for lean, x in (("raw", x0), ("lean", x1)):
                        f = BL.finish(models[k["pos"]], dict(mem), c[1], x, kind)
                        if f:
                            cell[f"{tag}_{lean}"] = round(f["median"], 3)
                            cell[f"{tag}_{lean}_mean"] = round(f["mean"], 3)
                cell["own"] = round(c[0], 3)
                four.setdefault(kind, {})[sid] = cell
    res = {"week": board["week"], "lean": not a.no_lean, "four": four, "models": str(a.models), "fast": a.fast,
           "total_s": round(time.time() - t0, 1), "summary": getattr(ctx, "blend_summary", None),
           "warnings": board.get("warnings"), "players": out}
    a.out.write_text(json.dumps(res, indent=1, default=str))
    s = res["summary"] or {}
    print(json.dumps({k: s.get(k) for k in ("seconds", "peak_gb", "rows_s", "score_s", "fast_s", "counts")},
                     default=str), res["warnings"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
