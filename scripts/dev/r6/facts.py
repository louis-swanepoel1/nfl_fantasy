"""Redo R6, the fact derivations: GAME_LENGTH, the stash INHERIT ratio, the no-history claim risk (see reg_r6.py).
Standard library; research only.

    python scripts/dev/r6/facts.py --cache <.cache> --pad <scratchpad> --out <scratch dir> [--record]
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import math
import random
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

import protocol  # noqa: E402
from sources import kickoff_utc  # noqa: E402

RND = random.Random(6)


def wilson(k, n, z=1.96):
    if not n:
        return [None, None]
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(c - h, 3), round(c + h, 3)]


def game_length(cache: Path, pad: Path) -> dict:
    csv.field_size_limit(10 ** 9)
    sched = {}
    with open(cache / "games.csv") as f:
        for g in csv.DictReader(f):
            sched[g["game_id"]] = g
    lens = []                                     # (hours, overtime, season)
    for y in (2024, 2025):
        last, ot = {}, set()
        with gzip.open(pad / "pbp" / f"play_by_play_{y}.csv.gz", "rt") as f:
            for r in csv.DictReader(f):
                t = r.get("time_of_day")
                if not t or t == "NA":
                    continue
                try:
                    tt = datetime.fromisoformat(t.replace("Z", "+00:00"))
                except ValueError:
                    continue
                if tt.tzinfo is None:
                    tt = tt.replace(tzinfo=timezone.utc)
                gid = r["game_id"]
                if gid not in last or tt > last[gid]:
                    last[gid] = tt
                if r.get("qtr") == "5":
                    ot.add(gid)
        for gid, tt in last.items():
            g = sched.get(gid)
            if not g:
                continue
            h = (tt - kickoff_utc(g)).total_seconds() / 3600
            if 1.5 < h < 8:
                lens.append((h, gid in ot, y))
    grid = [3.0 + 0.25 * i for i in range(0, 11)]                    # 3.0 .. 5.5 h

    def over_by(rows):
        return {str(c): round(sum(1 for h, _, _ in rows if h <= c) / len(rows), 4) for c in grid}

    def pick(rows, share=0.995):
        return next((c for c in grid if sum(1 for h, _, _ in rows if h <= c) / len(rows) >= share), grid[-1])

    hs = sorted(h for h, _, _ in lens)
    boots = sorted(pick([RND.choice(lens) for _ in lens]) for _ in range(1000))
    out = {"games": len(lens), "median": round(hs[len(hs) // 2], 2), "p99": round(hs[int(0.99 * len(hs))], 2),
           "max": round(hs[-1], 2), "over_by": over_by(lens), "derived_99.5": pick(lens),
           "interval95": [boots[25], boots[974]], "derived_99": pick(lens, 0.99), "derived_100": pick(lens, 1.0),
           "still_on_at_today_4h": sum(1 for h, _, _ in lens if h > 4.0),
           "walk_forward": {"pick_2024": pick([x for x in lens if x[2] == 2024]),
                            "on_2025_over_by_pick": None},
           "cells": {}}
    p24 = out["walk_forward"]["pick_2024"]
    l25 = [x for x in lens if x[2] == 2025]
    out["walk_forward"]["on_2025_over_by_pick"] = round(sum(1 for h, _, _ in l25 if h <= p24) / len(l25), 4)
    out["walk_forward"]["on_2025_over_by_4h"] = round(sum(1 for h, _, _ in l25 if h <= 4.0) / len(l25), 4)
    for name, rows in (("overtime", [x for x in lens if x[1]]), ("regulation", [x for x in lens if not x[1]]),
                       ("2024", [x for x in lens if x[2] == 2024]), ("2025", l25)):
        if rows:
            r = sorted(h for h, _, _ in rows)
            out["cells"][name] = {"n": len(rows), "median": round(r[len(r) // 2], 2), "max": round(r[-1], 2),
                                  "derived_99.5": pick(rows), "over_by_3.5": over_by(rows)["3.5"],
                                  "over_by_3.75": over_by(rows)["3.75"], "over_by_4": over_by(rows)["4.0"]}
    return out


def claim_risk(pad: Path) -> dict:
    """<pad>/r2/seats.json keeps only the claimed rows (1,436, every one claimed), so the rate can't be read from
    it. The measured rate is research_rival_demand.md's candidate table (the top 5 free agents at each position
    at each week's biggest run plus anyone claimed, 2023-26): 605 of 2,341 claimed."""
    claims = json.loads((pad / "r2" / "seats.json").read_text())["claims"]
    k, n = 605, 2341
    by_help = {"0": (850, 0.36), "1": (549, 0.24), "2": (362, 0.17), "3-4": (349, 0.14), "5+": (231, 0.23)}
    return {"seats_rows": len(claims), "seats_claimed": sum(1 for c in claims if c["claimed"]),
            "source": "reports/research_rival_demand.md, candidates table", "claimed": k, "candidates": n,
            "rate": round(k / n, 3), "interval95": wilson(k, n), "today": 0.25,
            "by_teams_helped": {h: {"n": m, "rate": r, "interval95": wilson(round(m * r), m)} for h, (m, r) in by_help.items()},
            "by_rank": "24%, 23%, 27%, 28% (ranks 1, 2, 3, 4+): flat",
            "bias": "upper bound: the candidate list adds every claimed player outside the top 5",
            "hot_branch_0.6": "not derivable: trending adds are logged only since the ledger (Dec 2026)"}


def stash_inherit() -> dict:
    d = json.loads((ROOT / "reports" / "research_stash_if_sits.json").read_text())
    w = d["walk_coefs"]["ratio"]
    out = {"today": 0.7, "events": d["info"], "walk_forward_ratio": {p: {k.split("_")[1]: v[0] for k, v in w.items() if k.startswith(p)} for p in ("RB", "WR", "TE")},
           "fit_through_2026": d["final_ratio"], "against_0.7": {}}
    for g, x in d["variants"]["ratio"].items():
        out["against_0.7"][g] = {"n": x["pooled"]["n"], "mae_0.7": x["pooled"]["mae_a"], "mae_ratio": x["pooled"]["mae_b"],
                                 "z": x["pooled"]["z"], "z_2026": (x["per_season"].get("2026") or {}).get("z"),
                                 "n_2026": (x["per_season"].get("2026") or {}).get("n"), "z_targeted": x["subset"]["z"]}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", type=Path, required=True)
    ap.add_argument("--pad", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--record", action="store_true")
    a = ap.parse_args()
    out = {"game_length": game_length(a.cache, a.pad), "claim_risk": claim_risk(a.pad), "stash_inherit": stash_inherit()}
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "facts.json").write_text(json.dumps(out, indent=1))
    if a.record:
        reg = protocol.Registry(ROOT / "reports" / "registry" / "redo_r6.jsonl")
        for k, v in out.items():
            reg.record(k, "derive", v)
    print(json.dumps(out, indent=None)[:6000])


if __name__ == "__main__":
    main()
