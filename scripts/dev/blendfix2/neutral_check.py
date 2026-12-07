#!/usr/bin/env python3
"""neutral_check.py: this week's and the neutral game's served numbers on one week's saved state (blendfix2 review
fixes, S2), a dev tool. Standard library.

    python3 scripts/dev/blendfix2/neutral_check.py --out FILE [--season 2026 --week 13] [--now ...]
                                                   [--variant none|flat_status|flat_weather] [--fast]

Reads the last full build's saved state and member copy as scripts/dev/rankdrift_check.py does, builds the rows
with THIS checkout's code (fs_live.neutral included), and runs blend_live.apply on them in a scratch cache (the real
copies are never touched). --fast also runs a fast build from the full build's copy and records both. Writes
{sid: {"pos", "healthy", "neutral", "recipe"}} per path. Variants (measurement only, never served): flat_status
nulls the store's status-dependent columns on the neutral rows (as next week's rows carry them); flat_weather sets
the neutral rows' wind to the default 8 mph and cold to 0.
"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))


def _t(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def entry(h):
    return {"healthy": h, "p_play": 1.0, "value": h, "mean": h, "own": h, "neutral": h, "fit": "median",
            "base": h, "factors": [], "intercept": 0.0, "design": "own", "status": None}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--season", type=int, default=2026)
    ap.add_argument("--week", type=int, default=13)
    ap.add_argument("--now", default="2026-12-06T21:19:27Z")
    ap.add_argument("--fast-now", default="2026-12-06T21:50:00Z")
    ap.add_argument("--variant", default="none", choices=("none", "flat_status", "flat_weather"))
    ap.add_argument("--fast", action="store_true")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    import blend_live as BL
    import fs_live as L
    from sources import CACHE
    copy = json.loads((CACHE / f"blend_live_{a.season}_{a.week:02d}.json").read_text())
    st = BL.load_fast_state(BL.fast_state_path(CACHE, a.season, a.week), a.season, a.week, copy["saved_at"])
    rows = BL._kinds_from(st["prev"], L.registry())
    del st
    if a.variant == "flat_status":
        sdep = BL.status_dependent_cols()
        for p in rows["neutral"]:
            for r in rows["neutral"][p]:
                for c in sdep & set(r):
                    r[c] = None
    elif a.variant == "flat_weather":
        for p in rows["neutral"]:
            for r in rows["neutral"][p]:
                r["wind"], r["cold"] = 8.0, 0.0
    positions, mv, kick, team = {}, {}, {}, {}
    for p in BL.POSITIONS:
        for r in rows["this"][p]:
            sid = r.get("sleeper_id")
            k = copy["this"].get(str(sid)) if sid else None
            if not k or k["m"].get("champ") is None:
                continue
            sid = str(sid)
            positions[sid], mv[sid] = p, entry(float(k["m"]["champ"]))
            kick[sid], team[sid] = r.get("kickoff_utc"), r.get("team")
    sw = {p: True for p in BL.POSITIONS}
    now = _t(a.now)
    locked = {team[s] for s, k in kick.items() if k and _t(k) <= now}

    def run(t, fast, cache):
        pv = {s: dict(e) for s, e in mv.items() if team[s] in locked}
        t0 = time.time()
        out = BL.apply(None, a.season, a.week, t, locked, mv, pv, {}, live=True, fast=fast, cache_dir=cache,
                       switch=sw, rows_fn=lambda: {"this": rows["this"], "neutral": rows["neutral"], "next": {}},
                       fast_fn=lambda: {"this": rows["this"], "neutral": rows["neutral"]}, positions=positions)
        return out, round(time.time() - t0, 1)

    res = {"variant": a.variant, "locked": sorted(locked), "paths": {}}
    with tempfile.TemporaryDirectory() as d:
        paths = [("full", now, False)] + ([("fast", _t(a.fast_now), True)] if a.fast else [])
        for name, t, fast in paths:
            (omv, opv, _, warn, summ), sec = run(t, fast, d)
            res["paths"][name] = {"seconds": sec, "warnings": warn,
                                  "rows": {s: {"pos": positions[s], "healthy": e.get("healthy"),
                                               "neutral": e.get("neutral"), "recipe": e.get("recipe"),
                                               "pre_healthy": (opv.get(s) or {}).get("healthy")}
                                           for s, e in omv.items() if s in positions}}
    a.out.write_text(json.dumps(res, indent=1, default=str))
    print(a.variant, {k: (v["seconds"], len(v["rows"]), v["warnings"]) for k, v in res["paths"].items()})


if __name__ == "__main__":
    main()
