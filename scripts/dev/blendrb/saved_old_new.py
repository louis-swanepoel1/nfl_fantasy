#!/usr/bin/env python3
"""blendrb round: PR 66's RB export against this round's on one week's saved state (standard library; a dev tool).

    python3 scripts/dev/blendrb/saved_old_new.py OLD_MODELS_DIR [--season 2026 --week 13 --now 2026-12-04T12:00:00Z]

Reads the last full build's saved rows (.cache/blend_facts_<s>_<w>.pkl and its member copy, as rankdrift_check.py),
and runs blend_live.apply as a replay before any kickoff (nothing locked) twice on the same rows and own_model
numbers: once with the exports in OLD_MODELS_DIR, once with data/models; scratch caches. Prints per position and kind
(this week, the neutral game): rows, served, recipes, rows moved > 0.25 / > 0.5 / > 1 and the largest movers, plus
RB rows with a non-zero derived input."""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "scripts" / "dev")]

from rankdrift_check import entry  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("old", type=Path)
    ap.add_argument("--season", type=int, default=2026)
    ap.add_argument("--week", type=int, default=13)
    ap.add_argument("--now", default="2026-12-04T12:00:00Z")
    a = ap.parse_args(argv)
    import blend_live as BL
    import blend_model as BM
    import fs_live as L
    from sources import CACHE
    copy = json.loads((CACHE / f"blend_live_{a.season}_{a.week:02d}.json").read_text())
    st = BL.load_fast_state(BL.fast_state_path(CACHE, a.season, a.week), a.season, a.week, copy["saved_at"])
    rows = BL._kinds_from(st["prev"], L.registry())
    del st
    positions, mv, name = {}, {}, {}
    for p in BL.POSITIONS:
        for r in rows["this"][p]:
            sid = r.get("sleeper_id")
            k = copy["this"].get(str(sid)) if sid else None
            if not k or k["m"].get("champ") is None:
                continue
            positions[str(sid)], mv[str(sid)] = p, entry(float(k["m"]["champ"]))
            name[str(sid)] = r.get("name") or r.get("player_name") or str(sid)
    rb = [dict(r) for r in rows["this"]["RB"]]
    BM.derive(rb, "RB")
    nz = {n: sum(1 for r in rb if r.get(n) not in (None, 0.0)) for n in BM.DERIVED_X["RB"]}
    nn = {n: sum(1 for r in rb if r.get(n) is None) for n in BM.DERIVED_X["RB"]}
    now = datetime.fromisoformat(a.now.replace("Z", "+00:00"))
    sw = {p: True for p in BL.POSITIONS}
    out = {}
    for tag, models in (("old", a.old), ("new", BM.MODELS)):
        keep = BM.MODELS
        BM.MODELS = Path(models)
        try:
            with tempfile.TemporaryDirectory() as d:
                o = BL.apply(None, a.season, a.week, now, set(), mv, {}, {}, live=False, fast=False, cache_dir=Path(d),
                             switch=sw, rows_fn=lambda: {"this": rows["this"], "neutral": rows["neutral"], "next": {}},
                             fast_fn=lambda: {"this": rows["this"], "neutral": rows["neutral"]}, positions=positions)
        finally:
            BM.MODELS = keep
        out[tag] = o
    res = {"rb_rows_nonzero": nz, "rb_rows_missing": nn, "warnings": {t: out[t][3] for t in out}}
    for p in BL.POSITIONS:
        for kind, key in (("this", "healthy"), ("neutral", "neutral")):
            d = []
            for sid, q in positions.items():
                if q != p:
                    continue
                x, y = out["old"][0][sid], out["new"][0][sid]
                if x.get(key) is None or y.get(key) is None:
                    continue
                d.append((round(y[key] - x[key], 3), name[sid], x[key], y[key], y.get("recipe")))
            d.sort(key=lambda t: -abs(t[0]))
            rec = {}
            for sid, q in positions.items():
                if q == p:
                    r = out["new"][0][sid].get("recipe")
                    rec[r] = rec.get(r, 0) + 1
            res[f"{p} {kind}"] = {"rows": len(d), "recipes_new": rec,
                                 "moved>0.25": sum(abs(t[0]) > 0.25 for t in d), "moved>0.5": sum(abs(t[0]) > 0.5 for t in d),
                                 "moved>1": sum(abs(t[0]) > 1 for t in d), "largest": d[:6]}
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
