"""Plays-hurt discount (owner, 23 Dec 2026, option card: "Add plays-hurt discount, then both"): the frame.
Research only (numpy); reads the shared .cache, the play-chance frame (scripts/dev/pcalib: frame_q.json, reserve-list
rows ruled out, p the served chance, q the recalibrated one) and the Blend's walk-forward files.

The number if he plays, point in time and leak-free:
  u   the Blend's rank-free this-week series (WR E4, RB E3, TE E6: the members the recipe serves, each fitted on
      earlier weeks, the listing terms of blend_model.DERIVED_X in them);
  vs  u + the walk-forward median shift (median of scored - u over the position's earlier rows, 300+ rows:
      train_blend.shift_const's rule). No lean, lift or rank member: a stand-in for the served number, close to it.
  A row that sat has no Blend number (the files hold played rows): vs = b x `recent`, b the median of vs / recent on
  in-scope rows that played, same position, earlier seasons (all seasons for 2021), as pcalib/mae_check.py did.
Body part: nflverse's injury report (report_primary_injury, else practice_primary_injury) through returns.body_group.

    python scripts/dev/playshurt/frame.py <.cache> <pcalib out folder> <blend wf folder> <out folder>
"""
from __future__ import annotations

import csv
import gzip
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import returns as RT  # noqa: E402

SKILL = ("RB", "WR", "TE")
SERIES = {"WR": "E4", "RB": "E3", "TE": "E6"}
SHIFT_MIN = 300


def in_scope(r):
    return r["pos"] in SKILL and 0 < r["p"] < 1 and r["status"] != "IR (off report)"


def build(cache: Path, pc: Path, wfdir: Path) -> list[dict]:
    A = [r for r in json.loads((pc / "frame_q.json").read_text()) if r["pos"] in SKILL]
    g = {r["sleeper_id"]: r["gsis_id"] for r in csv.DictReader((cache / "db_playerids.csv").open())
         if r["sleeper_id"] and r["gsis_id"]}
    body = {}
    for y in range(2021, 2027):
        f = cache / f"injuries_{y}.csv"
        if not f.exists():
            continue
        with f.open() as fh:
            for r in csv.DictReader(fh):
                if r.get("game_type") == "REG":
                    body[(y, int(r["week"]), r["gsis_id"])] = r.get("report_primary_injury") or r.get("practice_primary_injury")
    for pos in SKILL:
        d = json.load(gzip.open(wfdir / f"{pos}.json.gz"))["series"]
        u, l2, ch = d[SERIES[pos]], d["L2"], d.get("champ", {})
        rows = [r for r in A if r["pos"] == pos]
        for r in rows:
            k = f"{r['s']}|{r['w']}|{g.get(r['id'])}"
            r["u"], r["l2"], r["champ"] = u.get(k), l2.get(k), ch.get(k)
            r["body"] = RT.body_group(body.get((r["s"], r["w"], g.get(r["id"])))) if (r["listed"] or r["prac"] != "none") else None
        by = defaultdict(list)
        for r in rows:
            by[(r["s"], r["w"])].append(r)
        past = []
        for wk in sorted(by):
            sh = float(np.median(past)) if len(past) > SHIFT_MIN else 0.0
            for r in by[wk]:
                r["vs"] = None if r["u"] is None else r["u"] + sh
            past.extend(r["a"] - r["u"] for r in by[wk] if r["u"] is not None and r["y"])
        for s in range(2021, 2027):
            x = [r["vs"] / r["v"] for r in rows if in_scope(r) and r["vs"] is not None and r["v"] > 0 and (r["s"] < s or s == 2021)]
            b = float(np.median(x))
            for r in rows:
                if r["s"] == s and r["vs"] is None and not r["y"]:
                    r["vs"], r["imp"] = b * r["v"], True
    return A


if __name__ == "__main__":
    out = Path(sys.argv[4])
    out.mkdir(parents=True, exist_ok=True)
    A = build(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))
    (out / "frame.json").write_text(json.dumps(A))
    S = [r for r in A if in_scope(r)]
    print("rows", len(A), "in scope", len(S), "with a number", sum(r["vs"] is not None for r in S),
          "played with a Blend number", sum(r["u"] is not None for r in S), "played without", sum(r["u"] is None and r["y"] for r in S))
