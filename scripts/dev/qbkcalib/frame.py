"""QB and K chance of playing: the frame. Research only; reads the shared .cache, writes only to the out folder.

The play-chance frame of scripts/dev/pcalib/frame.py for QB and K (and DEF, to show it has no chance to calibrate),
with three differences, each stated in the registration:

  * no .cache/sim_proj.json filter (the file is gone from the shared cache and was only a row filter there; it
    stopped at 2026 Week 11): every QB/K/DEF matrix row 2021-26 with a Sleeper id, 2026 through the last week
    whose rows carry results;
  * a kicker who did not kick while a teammate did is KEPT (availcuts' frame drops him, which selects on the
    outcome: a replaced kicker is exactly the miss the chance must price);
  * `gone`: the roster file for his season covers the week and has no row for him at all (cut, not on any team):
    live, Sleeper lists him as a free agent, which rules a kicker out (kdef.gone_from) and leaves a QB off every
    roster. Set to ruled out (p = 0) beside pcalib's reserve_fix (a roster status other than ACT or INA).

    python scripts/dev/qbkcalib/frame.py <.cache> <out folder>
"""
from __future__ import annotations

import csv
import gzip
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

import status as AV  # noqa: E402

POS = ("QB", "K", "DEF")
STARTER_N = {"QB": 12}          # availcuts' frame: active and top 12 on points a game before the week
KEEP = ("qb_ps", "qb_start", "qb_pfield", "model", "p_play_roles", "practice_midweek", "depth_rank")


def raw_rows(cache: Path) -> list[dict]:
    raw = []
    for y in range(2021, 2026):
        raw.extend(json.loads(gzip.decompress((ROOT / "data" / "training" / f"rows_{y}.json.gz").read_bytes())))
    w = 2
    while (cache / f"matrix_rows_2026_{w:02d}.json").exists():
        rs = json.loads((cache / f"matrix_rows_2026_{w:02d}.json").read_text())
        if any(r.get("played") for r in rs):          # a week with results
            raw.extend(rs)
        w += 1
    return raw


def roster(cache: Path) -> tuple[dict, dict]:
    st, weeks = {}, defaultdict(set)
    for y in range(2021, 2027):
        f = cache / f"roster_weekly_{y}.csv"
        if not f.exists():
            continue
        with f.open() as fh:
            for r in csv.DictReader(fh):
                if r.get("game_type") == "REG":
                    weeks[y].add(int(r["week"]))
                    if r.get("sleeper_id"):
                        st[(y, int(r["week"]), r["sleeper_id"])] = r["status"]
    return st, weeks


def build(cache: Path) -> list[dict]:
    st, weeks = roster(cache)
    out = []
    for r in raw_rows(cache):
        if r["pos"] not in POS or not r.get("sleeper_id") or r["season"] < 2021:
            continue
        p = r.get("p_play")
        p = 1.0 if p is None else float(p)
        cat = AV.category(r.get("status"))
        a = {"s": r["season"], "w": r["week"], "pos": r["pos"], "team": r["team"], "id": str(r["sleeper_id"]),
             "name": r.get("name"), "v": r.get("recent"), "p": p, "p0": p, "status": r.get("status"),
             "prac": AV.practice(r.get("practice")), "praw": r.get("practice"), "listed": cat != AV.HEALTHY, "cat": cat,
             "y": 1 if r.get("played") else 0, "a": float(r.get("actual") or 0.0) if r.get("played") else 0.0}
        for k in KEEP:
            a[k] = r.get(k)
        if r["pos"] != "DEF":
            x = st.get((a["s"], a["w"], a["id"]))
            if x is not None and x not in ("ACT", "INA") and p > 0:
                a["p"], a["res"] = 0.0, x
            elif x is None and a["w"] in weeks.get(a["s"], ()) and p > 0:
                a["p"], a["res"] = 0.0, "GONE"
        out.append(a)
    played = {(r["s"], r["w"], r["id"]) for r in out if r["y"]}
    for r in out:
        r["act"] = (r["s"], r["w"] - 1, r["id"]) in played or (r["s"], r["w"] - 2, r["id"]) in played
        r["last"] = (r["s"], r["w"] - 1, r["id"]) in played
        r["st"] = False
    by = defaultdict(list)
    for r in out:
        if r["pos"] == "QB" and r["act"] and r["v"] is not None:
            by[(r["s"], r["w"])].append(r)
    for rs in by.values():
        rs.sort(key=lambda r: (-r["v"], r["id"]))
        for r in rs[:STARTER_N["QB"]]:
            r["st"] = True
    return out


if __name__ == "__main__":
    cache, outp = Path(sys.argv[1]), Path(sys.argv[2])
    A = build(cache)
    outp.mkdir(parents=True, exist_ok=True)
    (outp / "frame.json").write_text(json.dumps(A))
    print(len(A), sorted(Counter((r["s"], r["pos"]) for r in A).items()))
    print("ruled out by the roster file", Counter((r["pos"], r.get("res")) for r in A if r.get("res")),
          "of which played", sum(r["y"] for r in A if r.get("res")))
    print("2026 weeks", sorted({r["w"] for r in A if r["s"] == 2026}))
