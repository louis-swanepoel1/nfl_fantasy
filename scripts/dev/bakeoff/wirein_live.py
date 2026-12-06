"""Phase 5 job 1, the live replay (standard library; run it with numpy hidden): the exports from
scripts/train_blend.py scored by scripts/blend_model.py on the rows a live build makes (Phase 4's replay rows,
.cache/champcheck/live/), with the rank member read point-in-time at the build's `now`.

    PYTHONPATH=.cache/champcheck/nonumpy python3 scripts/dev/bakeoff/wirein_live.py replay 2026 8 11
        -> .cache/blend/replay_<season>.json

States (as section 5 and 8c of the champion check):
  sun    Sunday morning (first Sunday kickoff - 60 min), the final report where it had ruled
  wed    Wednesday 16:10 UTC, no report
  wedst  the same with synthetic Sleeper statuses (the status-merged path)
Ranks: the latest weekly scrape dated strictly before min(game date, the build's date) (blend_model.add_ranks).
Offline: the stored walk-forward numbers on the same rows (wirein.py offline). Gains are paired per row, clustered
by team-week (the replay's own clustering).
"""
from __future__ import annotations

import gzip
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(HERE / "ranks"))
import blend_model as BM  # noqa: E402

LIVE = ROOT / ".cache" / "champcheck" / "live"
OUT = ROOT / ".cache" / "blend"
STATES = {"sun": "rows", "wed": "mid", "wedst": "midst"}
import os  # noqa: E402
GATE = int(os.environ["RANK_MAX_AGE"]) if os.environ.get("RANK_MAX_AGE") else None   # informational only
TAG = f"_gate{GATE}" if GATE is not None else ""


def _mean(x):
    return sum(x) / len(x) if x else None


def _se_cluster(d, cl):
    n = len(d)
    m = sum(d) / n
    g = {}
    for x, c in zip(d, cl):
        g[c] = g.get(c, 0.0) + x - m
    G = len(g)
    return m, ((G / (G - 1)) * sum(v * v for v in g.values())) ** 0.5 / n if G > 1 else None


def gain(recs, a, b):
    """Gain of b over a in % of a's MAE, z clustered by team-week."""
    rs = [r for r in recs if r.get(a) is not None and r.get(b) is not None]
    if not rs:
        return None
    d = [abs(r[a] - r["y"]) - abs(r[b] - r["y"]) for r in rs]
    m, se = _se_cluster(d, [r["cl"] for r in rs])
    mae = _mean([abs(r[a] - r["y"]) for r in rs])
    return {"n": len(rs), "pct": 100 * m / mae, "z": m / se if se else None, "mae_a": mae,
            "mae_b": _mean([abs(r[b] - r["y"]) for r in rs])}


def top(recs, keys, n):
    """Rows in each week's top n by any of `keys` (union)."""
    out = []
    for w in sorted({r["w"] for r in recs}):
        rs = [r for r in recs if r["w"] == w]
        keep = set()
        for k in keys:
            keep |= {id(r) for r in sorted(rs, key=lambda r: -(r.get(k) or -1.0))[:n]}
        out += [r for r in rs if id(r) in keep]
    return out


def replay(pos, season, w0, w1):
    import feats as F
    src = F.source()
    off = json.loads((OUT / f"offline_{pos}_{season}.json").read_text())
    recs = []
    info = {}
    for w in range(w0, w1 + 1):
        ef = OUT / "exports" / f"blend_{pos}_{season}_{w}.json.gz"
        if not ef.exists():
            print("missing export", ef, flush=True)
            continue
        t = time.time()
        model = BM.load(ef, build=(season, w))
        t_load = time.time() - t
        O = off[str(w)]
        per = {}
        for st, stem in STATES.items():
            f = LIVE / f"{stem}_{season}_{w}.json.gz"
            if not f.exists():
                continue
            L = json.loads(gzip.decompress(f.read_bytes()))
            rows = L["rows"][pos]
            now = L["meta"]["now"]
            if BM.RANK_COLS[pos]:
                BM.add_ranks(rows, src, pos, now=now, max_age_days=GATE)
            t = time.time()
            sc = model.score(rows)
            info[f"{w}_{st}"] = {"rows": len(rows), "score_s": round(time.time() - t, 3), "load_s": round(t_load, 3),
                                 "ranked": sum(1 for r in rows if r.get("ecr_wk_l") is not None), "now": now}
            per[st] = sc
        for pid, o in O.items():
            if not all(pid in per[s] for s in per):
                continue
            r = {"w": w, "pid": pid, "y": o["y"], "cl": f"{w}-{o['team']}",
                 "off_champ": o["champ"], "off_ship": o["ship"], "off_free": o.get({"RB": "E3+s", "TE": "E6+s", "WR": "E4+s"}[pos]),
                 "off_E6s": o.get("E6+s")}
            for st, sc in per.items():
                x = sc[pid]
                r[f"{st}_champ"] = x["members"]["champ"]
                r[f"{st}_ship"] = x["median"]
                r[f"{st}_recipe"] = x["recipe"]
                ser = x["series"]
                free = {"RB": "E3+s", "TE": "E6+s", "WR": "E4+s"}[pos]
                r[f"{st}_free"] = ser.get(free)
                r[f"{st}_E6s"] = x["later"]["median"]
                r[f"{st}_mean"] = x["mean"]
            recs.append(r)
    res = {"rows": len(recs), "info": info}
    for st in STATES:
        if not any(f"{st}_ship" in r for r in recs):
            continue
        s = {}
        for k in ("champ", "ship", "free", "E6s"):
            lv = [abs(r[f"{st}_{k}"] - r["y"]) for r in recs if r.get(f"{st}_{k}") is not None
                  and r.get(f"off_{k}") is not None]
            s[f"mae_{k}"] = _mean(lv)
        if st == "sun":
            for k in ("champ", "ship", "free", "E6s"):
                ov = [abs(r[f"off_{k}"] - r["y"]) for r in recs if r.get(f"off_{k}") is not None
                      and r.get(f"sun_{k}") is not None]
                s[f"mae_offline_{k}"] = _mean(ov)
                d = [abs(r[f"sun_{k}"] - r[f"off_{k}"]) for r in recs if r.get(f"off_{k}") is not None]
                s[f"move_{k}"] = {"mean": _mean(d), "max": max(d) if d else None}
            s["ship vs champion, offline"] = gain(recs, "off_champ", "off_ship")
        s["ship vs champion"] = gain(recs, f"{st}_champ", f"{st}_ship")
        s["rank-free vs champion"] = gain(recs, f"{st}_champ", f"{st}_free")
        s["ship vs rank-free"] = gain(recs, f"{st}_free", f"{st}_ship")
        s["E6+s vs champion"] = gain(recs, f"{st}_champ", f"{st}_E6s")
        s["ship vs E6+s"] = gain(recs, f"{st}_E6s", f"{st}_ship")
        for n in (12, 24):
            t = top(recs, [f"{st}_champ", f"{st}_ship"], n)
            s[f"top{n}: ship vs champion"] = gain(t, f"{st}_champ", f"{st}_ship")
            t2 = top(recs, [f"{st}_E6s", f"{st}_ship"], n)
            s[f"top{n}: ship vs E6+s"] = gain(t2, f"{st}_E6s", f"{st}_ship")
        s["recipes"] = {k: sum(1 for r in recs if r.get(f"{st}_recipe") == k) for k in ("ranked", "unranked", "plain")}
        res[st] = s
        print(pos, st, json.dumps({k: (round(v["pct"], 2), None if v["z"] is None else round(v["z"], 2))
                                   if isinstance(v, dict) and "pct" in v else v for k, v in s.items()
                                   if not isinstance(v, dict) or "pct" in v}), flush=True)
    if any("wed_ship" in r for r in recs):
        for st in ("wed", "wedst"):
            for k in ("champ", "ship", "E6s"):
                d = [(abs(r[f"{st}_{k}"] - r["y"]) - abs(r[f"sun_{k}"] - r["y"])) -
                     (abs(r[f"{st}_champ"] - r["y"]) - abs(r["sun_champ"] - r["y"])) for r in recs]
                m, se = _se_cluster(d, [r["cl"] for r in recs])
                res[st][f"extra loss over the champion's, {k}"] = {"mean": m, "z": m / se if se else None}
    (OUT / f"replay_{pos}_{season}{TAG}.json").write_text(json.dumps(res, indent=1))
    (OUT / f"replay_recs_{pos}_{season}{TAG}.json").write_text(json.dumps(recs))
    return res


if __name__ == "__main__":
    if sys.argv[1] == "replay":
        for p in (sys.argv[5:] or ["RB"]):
            replay(p, int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]))
