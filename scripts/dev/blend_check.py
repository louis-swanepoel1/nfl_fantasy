#!/usr/bin/env python3
"""blend_check.py: Phase 5 job 2's live check of the model blend (scripts/blend_live.py), a dev tool.

    python3 scripts/dev/blend_check.py --switch on [--fast] [--out DIR] [--sample 30] [--force-out ID,ID]

Builds the owner's board live (build_board.gather + model.build_board, as scripts/build_board.py does, without the
other teams' boards), with data/blend_switch.json overridden in process (`--switch on|off`; the file is not
touched). Writes DIR/board.json (public, for tests/test_page.py) and DIR/check.json: wall time and peak memory per
step, the build's warnings, the blend's summary, and per player own_model's healthy number (today's) against the
board's (the blend's where switched on), with the recipe, for the owner's roster and a sample of `--sample`
players per position (the highest own_model numbers first, then every k-th). --fast sets FAST_BUILD=1 (the
team-news path: it rebuilds this week's rows from the last full build's saved state). --force-out rules those
Sleeper ids Out in the build's player table before anything is valued (a forced team-news check: run a full build
without it, then --fast with it, then a full build with it, and compare their teammates, listed in check.json's
"forced"). Standard library only.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import resource
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))


def peak_gb():
    return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024 / 1024, 2)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--switch", choices=["on", "off"], default="on")
    ap.add_argument("--fast", action="store_true")
    ap.add_argument("--out", type=Path, default=ROOT / ".cache" / "blend" / "check")
    ap.add_argument("--sample", type=int, default=30)
    ap.add_argument("--force-out", default="")
    a = ap.parse_args(argv)
    os.environ["FAST_BUILD"] = "1" if a.fast else "0"
    import blend_live as BL
    import build_board as BB
    import model
    from display import public_board
    sw = {p: a.switch == "on" for p in BL.POSITIONS}
    BL.load_switch = lambda path=None: dict(sw)
    tim = {}
    t0 = time.time()
    inputs = BB.gather()
    forced = [x for x in a.force_out.split(",") if x]
    for sid in forced:
        sp_ = inputs.sleeper_players.setdefault(sid, {})
        sp_.update(injury_status="Out", injury_body_part="Ankle")
    tim["gather_s"] = round(time.time() - t0, 1)
    tim["gather_peak_gb"] = peak_gb()
    t = time.time()
    ctx = model.Ctx(inputs)
    board = model.build_board(inputs, ctx)
    tim["board_s"] = round(time.time() - t, 1)
    tim["total_s"] = round(time.time() - t0, 1)
    tim["peak_gb"] = peak_gb()
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "board.json").write_text(json.dumps(public_board(board), indent=1))
    wk = board["week"]
    raw = ctx._shared.get(("live", wk), ({}, {}))[0]
    raw_next = ctx._shared.get(("next", wk), ({}, []))[0]
    mv, nv = ctx.matrix_values, ctx.next_values
    sp = inputs.sleeper_players
    roster = set(inputs.roster_players)
    by_pos = {}
    for sid, e in raw.items():
        pos = (sp.get(sid) or {}).get("position")
        if pos in BL.POSITIONS:
            by_pos.setdefault(pos, []).append(sid)
    pick = set(roster)
    for pos, ids in by_pos.items():
        ids.sort(key=lambda s: -(raw[s].get("healthy") or 0))
        k = max(1, len(ids) // max(1, a.sample - 12))
        pick |= set(ids[:12]) | set(ids[12::k][:a.sample - 12])
    mates = {}
    for sid in forced:
        team = (sp.get(sid) or {}).get("team")
        mates[sid] = sorted(s for s, x in sp.items() if team and x.get("team") == team and s != sid
                            and x.get("position") in BL.POSITIONS and s in raw)
        pick |= set(mates[sid]) | {sid}
    rows = []
    for sid in sorted(pick, key=lambda s: ((sp.get(s) or {}).get("position") or "", -(raw.get(s, {}).get("healthy") or 0))):
        e0, e1 = raw.get(sid), mv.get(sid)
        if not e0 or not e1:
            continue
        n0, n1 = raw_next.get(sid) or {}, nv.get(sid) or {}
        rows.append({"id": sid, "name": (sp.get(sid) or {}).get("full_name"), "pos": (sp.get(sid) or {}).get("position"),
                     "team": (sp.get(sid) or {}).get("team"), "mine": sid in roster,
                     "own": e0.get("healthy"), "new": e1.get("healthy"), "own_mean": e0.get("mean"), "new_mean": e1.get("mean"),
                     "p_play": e1.get("p_play"), "value": e1.get("value"), "recipe": e1.get("recipe"),
                     "own_neutral": e0.get("neutral"), "new_neutral": e1.get("neutral"),
                     "own_next": n0.get("healthy"), "new_next": n1.get("healthy"), "next_recipe": n1.get("recipe")})
    bad = [r for r in rows for k in ("new", "new_mean", "value", "new_neutral", "new_next")
           if r.get(k) is not None and (not math.isfinite(r[k]) or r[k] < 0)]
    allbad = [(s, k) for vals in (mv, nv, ctx.pregame_values) for s, e in vals.items()
              for k in ("healthy", "mean", "value", "neutral") if isinstance(e.get(k), float) and
              (not math.isfinite(e[k]) or e[k] < 0)]
    out = {"switch": a.switch, "fast": a.fast, "week": wk, "timings": tim, "warnings": board.get("warnings"),
           "summary": getattr(ctx, "blend_summary", None), "bad_rows": bad, "bad_values": allbad[:20],
           "forced": mates, "rows": rows, "future": bool(board.get("future")), "waivers": bool((board.get("waivers") or {}).get("targets")),
           "lineup": [(x.get("slot"), x.get("name")) for x in (board.get("lineup") or {}).get("starters", [])]
           if isinstance(board.get("lineup"), dict) else None}
    (a.out / "check.json").write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps({k: out[k] for k in ("timings", "summary", "warnings")}, indent=1, default=str))
    print(f"rows {len(rows)}; bad {len(bad)}; bad values {len(allbad)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
