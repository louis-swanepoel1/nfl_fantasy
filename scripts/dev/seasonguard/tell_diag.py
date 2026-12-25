#!/usr/bin/env python3
"""Registered diagnostic 'tell_changes_no_number' (idea season_guard_build): a state with no fire against a
forced fire, run through the tell path on deep copies of saved full boards; every board number must be
identical, only the owner's warnings line and the Wrap notes differ; another team's board identical.

    python3 scripts/dev/seasonguard/tell_diag.py OWNER_BOARD OTHER_BOARD [--owner 11 --other 3] [--record]
"""
from __future__ import annotations

import argparse
import copy
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

import protocol  # noqa: E402
import season_guard as SG  # noqa: E402
import wrap as W  # noqa: E402

REG = ROOT / "reports" / "registry" / "season_guard_build_20261225.jsonl"


def leaves(x, pre=""):
    if isinstance(x, dict):
        for k, v in x.items():
            yield from leaves(v, f"{pre}.{k}")
    elif isinstance(x, list):
        for i, v in enumerate(x):
            yield from leaves(v, f"{pre}[{i}]")
        if not x:
            yield pre, x
    else:
        yield pre, x


def diff(a, b):
    la, lb = dict(leaves(a)), dict(leaves(b))
    keys = sorted(set(la) | set(lb))
    d = [k for k in keys if la.get(k, "<absent>") != lb.get(k, "<absent>")]
    num = [k for k in d if any(isinstance(m.get(k), (int, float)) and not isinstance(m.get(k), bool) for m in (la, lb))]
    return d, num


def state(season, last_week, fire_week=None):
    path = [{"week": w, "rows": 70 * w, "points": -0.3 * w, "z": -0.9} for w in range(1, last_week + 1)]
    if fire_week:
        path[fire_week - 1]["z"] = -2.3
    doc = json.loads(SG.DEFAULT.read_text())
    doc["changes"][0]["seasons"] = {str(season): {
        "state": "flag" if fire_week else "watch", "flag_after_week": fire_week, "weeks_graded": last_week,
        "path": path, "told": {"page": None, "wrap": None, "scorecard": None}, "owner": None}}
    return doc


def tell(board, state_file, season, owner: bool, roster_id: int, owner_id: int):
    b = copy.deepcopy(board)
    if owner:      # build_board.py: after the snapshot, the owner's board only
        b["warnings"] = list(b.get("warnings") or []) + SG.owner_warnings(season, state_file)
    w = b.get("wrap")
    if isinstance(w, dict):
        doc, _ = SG.load_merged(state_file)
        if not owner:   # a saved board's wrap is already one team's: give for_roster that team's part back
            w = dict(w, by_roster={str(roster_id): {k: w.get(k) for k in ("lineup", "players", "scenarios")}})
        league = W.with_guard(w, w.get("season", season), w.get("week"), doc)
        b["wrap"] = W.for_roster(league, roster_id, owner_id) if not owner else league
    return b


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("owner_board")
    ap.add_argument("other_board")
    ap.add_argument("--owner", type=int, default=11)
    ap.add_argument("--other", type=int, default=3)
    ap.add_argument("--record", action="store_true")
    a = ap.parse_args(argv)
    ob, xb = json.loads(Path(a.owner_board).read_text()), json.loads(Path(a.other_board).read_text())
    season = int((ob.get("wrap") or {}).get("season") or ob.get("season") or 2026)
    last = int((ob.get("wrap") or {}).get("week") or ob.get("week") or 15)
    out = {"boards": {"owner": a.owner_board, "other": a.other_board}, "season": season, "last_week": last}
    with tempfile.TemporaryDirectory() as t:
        calm, fire = Path(t) / "calm.json", Path(t) / "fire.json"
        calm.write_text(json.dumps(state(season, last)))
        fire.write_text(json.dumps(state(season, last, fire_week=8)))
        for name, board, is_owner, rid in (("owner", ob, True, a.owner), ("other", xb, False, a.other)):
            A = tell(board, calm, season, is_owner, rid, a.owner)
            B = tell(board, fire, season, is_owner, rid, a.owner)
            d, num = diff(A, B)
            base, _ = diff(board, A)
            out[name] = {"differing_leaves": len(d), "differing_numbers": len(num), "paths": d,
                         "leaves_added_vs_saved_board_no_fire": len(base),
                         "warnings_no_fire": len(A.get("warnings") or []),
                         "warnings_fire": len(B.get("warnings") or []),
                         "wrap_notes_fire": [n for n in ((B.get("wrap") or {}).get("scorecard") or {}).get("warnings", [])
                                             if isinstance(n, dict) and n.get("guard")]}
    o, x = out["owner"], out["other"]
    out["pass"] = (o["differing_numbers"] == 0 and x["differing_leaves"] == 0 and x["differing_numbers"] == 0
                   and o["warnings_fire"] - o["warnings_no_fire"] == 1
                   and all(p.startswith(".warnings[") or p.startswith(".wrap.scorecard.warnings[") for p in o["paths"]))
    print(json.dumps(out, indent=1))
    if a.record:
        protocol.Registry(REG).record("season_guard_build", "tell_changes_no_number", out)
    return 0 if out["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
