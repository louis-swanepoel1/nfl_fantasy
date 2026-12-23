"""Availability cuts: the frames (see reg.py). Research only; reads the shared .cache, writes only to --out."""
from __future__ import annotations

import gzip
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

import sim  # noqa: E402
import sim_fit as SF  # noqa: E402
import status as AV  # noqa: E402

STARTER_N = {"QB": 12, "RB": 24, "WR": 36, "TE": 12, "K": 12}   # among `act` rows, on `recent`
BANDS = (0.0, 1e-9, 0.25, 0.5, 0.75, 0.9, 0.925, 0.94, 0.95, 0.96, 0.98, 1.0)


def band(p: float) -> str:
    if p <= 0:
        return "0"
    if p >= 1:
        return "1"
    for lo, hi in zip(BANDS[1:], BANDS[2:]):
        if p < hi:
            return f"[{max(lo, 0):.3g},{hi:.3g})"
    return "1"


def week_band(w: int) -> str:
    return "1-6" if w <= 6 else "7-12" if w <= 12 else "13-17"


def frame_a(cache: Path) -> list[dict]:
    proj = json.loads((cache / "sim_proj.json").read_text())
    raw = []
    for y in range(2020, 2026):
        raw.extend(json.loads(gzip.decompress((ROOT / "data" / "training" / f"rows_{y}.json.gz").read_bytes())))
    w = 2
    while (cache / f"matrix_rows_2026_{w:02d}.json").exists():
        raw.extend(json.loads((cache / f"matrix_rows_2026_{w:02d}.json").read_text()))
        w += 1
    kicked = {(r["season"], r["week"], r["team"]) for r in raw if r["pos"] == "K" and r.get("played")}
    out = []
    for r in raw:
        vb = proj.get(SF.row_key(r))
        # The if-plays number is the row's `recent` (points a game before this week, point in time). The board
        # projection in sim_proj.json is NOT used: it reads Sleeper's projection as served after the game, which
        # is near 0 for a player who sat (Questionable RBs: 1.2 if they sat, 9.5 if they played), so it leaks
        # the outcome (kept as `vb` only to show that).
        v = r.get("recent")
        if v is None or vb is None or r["pos"] not in sim.POSITIONS or r["pos"] == "DEF" or not r.get("sleeper_id") or r["season"] < 2021:
            continue
        if r["pos"] == "K" and not r.get("played") and (r["season"], r["week"], r["team"]) in kicked:
            continue
        p = r.get("p_play")
        p = 1.0 if p is None else float(p)
        st = r.get("status")
        cat = AV.category(st)
        out.append({"s": r["season"], "w": r["week"], "pos": r["pos"], "team": r["team"], "id": str(r["sleeper_id"]),
                    "name": r.get("name"), "v": float(v), "vb": float(vb), "p": p, "status": st, "prac": AV.practice(r.get("practice")),
                    "listed": cat != AV.HEALTHY, "cat": cat, "y": 1 if r.get("played") else 0,
                    "a": float(r.get("actual") or 0.0) if r.get("played") else 0.0})
    # `act`: he played one of his last two weeks' games (a no-line row of a man long gone from the field is not a
    # 'certain' player: live, Sleeper's status rules him out; the packed history has only the injury report).
    played = {(r["s"], r["w"], r["id"]) for r in out if r["y"]}
    for r in out:
        r["act"] = (r["s"], r["w"] - 1, r["id"]) in played or (r["s"], r["w"] - 2, r["id"]) in played
    by = defaultdict(list)
    for r in out:
        if r["act"]:
            by[(r["s"], r["w"], r["pos"])].append(r)
        else:
            r["st"] = False
    for (_, _, pos), rs in by.items():
        rs.sort(key=lambda r: (-r["v"], r["id"]))
        for i, r in enumerate(rs):
            r["st"] = i < STARTER_N[pos]
    return out


if __name__ == "__main__":
    cache, outp = Path(sys.argv[1]), Path(sys.argv[2])
    A = frame_a(cache)
    outp.mkdir(parents=True, exist_ok=True)
    (outp / "frame_a.json").write_text(json.dumps(A))
    from collections import Counter
    print(len(A), sorted(Counter(r["s"] for r in A).items()))
    print(sorted(Counter((r["listed"], r["cat"], r["prac"]) for r in A if 0 < r["p"] < 1).items(), key=lambda x: -x[1])[:14])
    print(sorted(Counter(band(r["p"]) for r in A).items()))
