#!/usr/bin/env python3
"""rankdrift_check.py: the blend's full path against its fast path on one week's saved state, a dev tool.

    python3 scripts/dev/rankdrift_check.py [--season 2026 --week 13] [--full 2026-12-06T21:19:27Z]
                                            [--fast 2026-12-06T21:50:00Z] [--out FILE]

Reads the last full build's saved state (.cache/blend_facts_<season>_<week>.pkl) and its member copy
(.cache/blend_live_<season>_<week>.json), and runs blend_live.apply three times on the SAME rows (the full build's
own this-week rows) and the same own_model numbers (the champion member from the copy), in a scratch cache so the
real copies are never touched, with the real expert-rank provider (the history, the ledger if LEDGER_DIR is set,
and the live file in .cache):
  pre   for each kickoff time among the games locked at --full, a build 5 minutes before it (nothing locked; run
        as a replay, live off, since the live rank file in the cache was fetched later than that)
  full  a full build at --full (games kicked off by then locked)
  fast  a fast build at --fast from the full build's copy (the same locks)
Prints and writes (--out) per position: rows whose this-week number differs by more than 0.01 between full and
fast, recipes on each path, and kicked-off players whose pre-kickoff number differs from the pre build's.
Standard library only."""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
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
    ap.add_argument("--full", default="2026-12-06T21:19:27Z")
    ap.add_argument("--fast", default="2026-12-06T21:50:00Z")
    ap.add_argument("--out", type=Path, default=None)
    a = ap.parse_args(argv)
    import blend_live as BL
    import fs_live as L
    from sources import CACHE
    st_path = BL.fast_state_path(CACHE, a.season, a.week)
    copy = json.loads((CACHE / f"blend_live_{a.season}_{a.week:02d}.json").read_text())
    t = time.time()
    st = BL.load_fast_state(st_path, a.season, a.week, copy["saved_at"])
    reg = L.registry()
    rows = BL._kinds_from(st["prev"], reg)
    del st
    load_s = round(time.time() - t, 1)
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

    def run(now, fast, cache, locked, live=True):
        pv = {s: dict(e) for s, e in mv.items() if team[s] in locked}
        t0 = time.time()
        out = BL.apply(None, a.season, a.week, now, locked, mv, pv, {}, live=live, fast=fast, cache_dir=cache,
                       switch=sw, rows_fn=lambda: {"this": rows["this"], "neutral": rows["neutral"], "next": {}},
                       fast_fn=lambda: {"this": rows["this"], "neutral": rows["neutral"]}, positions=positions)
        return out, round(time.time() - t0, 1)

    def locked_at(now):
        return {team[s] for s, k in kick.items() if k and _t(k) <= now}

    res = {"rows_load_s": load_s, "players": len(mv)}
    with tempfile.TemporaryDirectory() as d:
        pre_dir, run_dir = Path(d) / "pre", Path(d) / "run"
        pre_dir.mkdir(), run_dir.mkdir()
        t_full, t_fast = _t(a.full), _t(a.fast)
        lk = locked_at(t_full)
        pmv, pwarn, pre_s = {}, [], 0.0
        for ko in sorted({kick[s] for s in kick if kick[s] and team[s] in lk}):
            (o, _, _, w, _), sec = run(_t(ko) - timedelta(minutes=5), False, pre_dir, set(), live=False)
            pmv.update({s: o[s] for s in o if kick.get(s) == ko})
            pwarn += w
            pre_s += sec
        (fmv, fpv, _, fwarn, fsum), full_s = run(t_full, False, run_dir, lk)
        (smv, spv, _, swarn, ssum), fast_s = run(t_fast, True, run_dir, lk)
    res.update(seconds={"pre": pre_s, "full": full_s, "fast": fast_s}, locked_teams=sorted(lk),
               warnings={"pre": pwarn, "full": fwarn, "fast": swarn}, fast_rows=ssum.get("fast_rows"))
    by = {}
    for sid, p in positions.items():
        b = by.setdefault(p, {"rows": 0, "differ": 0, "max_diff": 0.0, "recipes_full": {}, "recipes_fast": {},
                              "kicked_off": 0, "kicked_off_moved": 0, "examples": []})
        b["rows"] += 1
        f, s = fmv[sid], smv[sid]
        for k, e in (("recipes_full", f), ("recipes_fast", s)):
            b[k][e.get("recipe")] = b[k].get(e.get("recipe"), 0) + 1
        d = abs(f["healthy"] - s["healthy"])
        if d > 0.01 or f.get("recipe") != s.get("recipe"):
            b["differ"] += 1
            if len(b["examples"]) < 5:
                b["examples"].append([sid, f.get("recipe"), f["healthy"], s.get("recipe"), s["healthy"]])
        b["max_diff"] = max(b["max_diff"], round(d, 3))
        if team[sid] in lk:
            b["kicked_off"] += 1
            pre = pmv[sid]
            moved = [abs(x[sid]["healthy"] - pre["healthy"]) > 0.01 or x[sid].get("recipe") != pre.get("recipe")
                     for x in (fpv, spv)]
            b["kicked_off_moved"] += any(moved)
            if any(moved) and len(b["examples"]) < 8:
                b["examples"].append(["kicked off", sid, pre.get("recipe"), pre["healthy"], fpv[sid].get("recipe"),
                                      fpv[sid]["healthy"], spv[sid]["healthy"]])
    res["by_pos"] = by
    print(json.dumps(res, indent=1, default=str))
    if a.out:
        a.out.write_text(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
