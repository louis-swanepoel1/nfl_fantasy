"""Phase 4 live replay, the scorer: standard library only (the build has no numpy). Scores the exported members
(export_live.py) on the live rows (live_replay.py) and compares them with the offline walk-forward numbers.

    python3 scripts/dev/bakeoff/live_score.py 2026 8 11       # .cache/champcheck/live/score_<season>.json
    python3 scripts/dev/bakeoff/live_score.py next 2026 8 10  # next week and later weeks from each build
    python3 scripts/dev/bakeoff/live_score.py midweek 2026 8 11  # Wednesday states against the Sunday build

score_linear(m, row)  L2: max(b + sum beta * clip((x or fill - mu) / sd, +-clip), 0)
score_trees(m, row)   M1: the flat trees; a gap follows the split's missing direction
score_champ(m, row)   the champion (own_model's ridge + median fit) on own_model.value of the legacy columns, then
                      the QB-upgrade layer where own_model applies it
blend(...)            E4 = (L2 + M1) / 2, E6 = (champion + L2 + M1) / 3, + the week's median shift (clipped at 0)
"""
from __future__ import annotations

import gzip
import json
import math
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parents[1]
sys.path.insert(0, str(SCRIPTS))
ROOT = SCRIPTS.parent
CC = ROOT / ".cache" / "champcheck"


def _num(v):
    """A usable number, else None: a gap, NaN or +-Infinity reads as missing (LightGBM treats NaN as missing; the
    linear member then takes its fill)."""
    if v is None:
        return None
    try:
        return v if math.isfinite(v) else None
    except TypeError:
        return None


def score_linear(m, row):
    v = m["b"]
    clip = m["clip"]
    for c, fill, mu, sd, beta in m["cols"]:
        xv = _num(row.get(c))
        z = ((fill if xv is None else xv) - mu) / sd
        v += beta * (clip if z > clip else -clip if z < -clip else z)
    return v if v > 0.0 else 0.0


def score_trees(m, row):
    x = [_num(row.get(c)) for c in m["cols"]]
    v = m["init"]
    for t in m["trees"]:
        n = t[0]
        while n[0] >= 0:
            xv = x[n[0]]
            if xv is None:
                left = n[2] if n[2] is not None else 0.0 <= n[1]
            else:
                left = xv <= n[1]
            n = t[n[3] if left else n[4]]
        v += n[1]
    return v if v > 0.0 else 0.0


def score_champ(m, row, pos):
    import own_model as OM
    r = dict(row, pos=pos)
    v = m["beta"][0]
    for n, mu, sd, b in zip(m["names"], m["mu"], m["sd"], m["beta"][1:]):
        v += b * (OM.value(r, n) - mu) / sd
    v = max(v, 0.0)
    if m.get("calib"):
        off = OM.calib_value(m["calib"], v) - v
        if off != 0:
            v = max(v + off, 0.0)
    if m.get("qb_layer"):
        import qb_quality as Q
        v *= Q.qb_upgrade_adj(pos, v, r, OM.layer_params())[0]
    return v


def blend(name, parts, shift=0.0):
    if name == "E4":
        v = (parts["L2"] + parts["M1"]) / 2.0
    elif name == "E6":
        v = (parts["champ"] + parts["L2"] + parts["M1"]) / 3.0
    else:
        return None
    return v, max(v + shift, 0.0)


def score_week(exp, rows):
    """{pid: {member: number, candidate: number, candidate+s: number}} for the live rows of one position-week."""
    pos = exp["pos"]
    out = {}
    for r in rows:
        p = {"L2": score_linear(exp["l2"], r), "M1": score_trees(exp["m1"], r), "champ": score_champ(exp["champ"], r, pos)}
        for c in exp["candidates"]:
            b = blend(c, p, exp["shift"][c])
            if b:
                p[c], p[c + "+s"] = b
        out[r["pid"]] = p
    return out


def _mean(xs):
    return sum(xs) / len(xs) if xs else None


def column_diffs(exp, rows):
    """History against live, column by column, on the rows both have: rows that differ (beyond 1e-6) per column."""
    H = exp["hist"]
    cols = H["cols"]
    diff = {}
    for r in rows:
        h = H["rows"].get(r["pid"])
        if h is None:
            continue
        for c, hv in zip(cols, h["x"]):
            lv = r.get(c)
            if hv is None and lv is None:
                continue
            if hv is None or lv is None or abs(hv - lv) > 1e-6 * max(1.0, abs(hv)):
                d = diff.setdefault(c, [0, 0.0])
                d[0] += 1
                if hv is not None and lv is not None:
                    d[1] = max(d[1], abs(hv - lv))
    return diff


def compare_week(exp, rows, scored):
    H = exp["hist"]["rows"]
    both = [pid for pid in scored if pid in H]
    keys = ["champ", "L2", "M1"] + [k for c in exp["candidates"] if c in ("E4", "E6") for k in (c, c + "+s")]
    res = {"live_rows": len(rows), "graded_hist_rows": len(H), "matched": len(both),
           "hist_only": sorted(set(H) - set(scored))[:10], "n_hist_only": len(set(H) - set(scored))}
    for k in keys:
        d = [abs(scored[p][k] - H[p][k]) for p in both]
        res[k] = {"mean_abs_live_minus_offline": _mean(d), "max": max(d) if d else None,
                  "share_over_0.5": _mean([x > 0.5 for x in d]),
                  "mae_live": _mean([abs(scored[p][k] - H[p]["y"]) for p in both]),
                  "mae_offline": _mean([abs(H[p][k] - H[p]["y"]) for p in both])}
    return res


def main(season, w0, w1):
    out = {}
    for w in range(w0, w1 + 1):
        lf = CC / "live" / f"rows_{season}_{w}.json.gz"
        if not lf.exists():
            continue
        L = json.loads(gzip.decompress(lf.read_bytes()))
        for pos in ("RB", "WR", "TE"):
            ef = CC / "export" / f"{pos}_{season}_{w}.json.gz"
            if not ef.exists():
                continue
            t = time.time()
            exp = json.loads(gzip.decompress(ef.read_bytes()))
            t_load = time.time() - t
            rows = L["rows"][pos]
            t = time.time()
            sc = score_week(exp, rows)
            t_score = time.time() - t
            res = compare_week(exp, rows, sc)
            cd = column_diffs(exp, rows)
            res.update(load_s=round(t_load, 3), score_s=round(t_score, 3), export_kb=round(ef.stat().st_size / 1024, 1),
                       columns_differ=len(cd),
                       top_columns=sorted(([c, n, round(m, 4)] for c, (n, m) in cd.items()), key=lambda t: -t[1])[:25])
            out[f"{pos}_{w}"] = res
            print(pos, w, json.dumps({k: res[k] for k in ("matched", "n_hist_only", "columns_differ", "score_s")}),
                  {k: round(v["mean_abs_live_minus_offline"], 3) for k, v in res.items()
                   if isinstance(v, dict) and v.get("mean_abs_live_minus_offline") is not None}, flush=True)
    (CC / "live" / f"score_{season}.json").write_text(json.dumps(out, indent=1))
    return out


def load_export(pos, season, w):
    f = CC / "export" / f"{pos}_{season}_{w}.json.gz"
    return json.loads(gzip.decompress(f.read_bytes())) if f.exists() else None


def next_weeks(season, w0, w1):
    """From each build week w: next week (w + 1) and the later-week value ((next + neutral) / 2, held for w + 2),
    for the champion and each replayable candidate, scored on the points actually scored where they are graded."""
    out = {}
    for w in range(w0, w1 + 1):
        f = CC / "live" / f"next_{season}_{w}.json.gz"
        if not f.exists():
            continue
        N = json.loads(gzip.decompress(f.read_bytes()))
        for pos in ("RB", "WR", "TE"):
            exp = load_export(pos, season, w)
            if exp is None:
                continue
            nxt = score_week(exp, N["rows"][pos])
            neu = score_week(exp, N["neutral"][pos])
            keys = ["champ"] + [k for c in exp["candidates"] if c in ("E4", "E6") for k in (c, c + "+s")]
            res = {"rows": len(nxt)}
            for tgt, label in ((w + 1, "next"), (w + 2, "later")):
                h = load_export(pos, season, tgt)
                H = h["hist"]["rows"] if h else {}
                for k in keys:
                    val = {pid: (nxt[pid][k] if label == "next" else (nxt[pid][k] + neu.get(pid, nxt[pid])[k]) / 2.0)
                           for pid in nxt}
                    both = [pid for pid in val if pid in H]
                    res[f"{label}_{k}"] = {"mean": _mean(list(val.values())), "graded": len(both),
                                           "mae": _mean([abs(val[p] - H[p]["y"]) for p in both]),
                                           "bias": _mean([val[p] - H[p]["y"] for p in both])}
            for k in keys:
                d = [neu[p][k] - nxt[p][k] for p in nxt if p in neu]
                res[f"neutral_minus_next_{k}"] = {"mean": _mean(d), "max_abs": max(map(abs, d)) if d else None}
            res["corr_next_champ_vs_cands"] = {k: _corr([nxt[p]["champ"] for p in nxt], [nxt[p][k] for p in nxt])
                                               for k in keys if k != "champ"}
            out[f"{pos}_{w}"] = res
            print(pos, w, json.dumps({k: (round(v["mae"], 3) if isinstance(v, dict) and v.get("mae") is not None else None)
                                      for k, v in res.items() if k.startswith(("next_", "later_"))}), flush=True)
    (CC / "live" / f"next_score_{season}.json").write_text(json.dumps(out, indent=1))
    return out


def _se_cluster(d, cl):
    n = len(d)
    m = sum(d) / n
    g = {}
    for x, c in zip(d, cl):
        g[c] = g.get(c, 0.0) + x - m
    G = len(g)
    return m, ((G / (G - 1)) * sum(v * v for v in g.values())) ** 0.5 / n if G > 1 else None


def midweek(season, w0, w1):
    """Midweek states against the Sunday-morning build: `mid` (Wednesday 16:10 UTC, no report) and `midst` (the
    same with synthetic Sleeper statuses through fast_rows). Per position: how far each number moves from Sunday
    (mean and max absolute), MAE on the graded rows in each state, and the candidate's extra loss over the
    champion's from Sunday to the state (paired per row, clustered by team-week)."""
    out = {}
    for pos in ("RB", "WR", "TE"):
        acc = {}
        for w in range(w0, w1 + 1):
            exp = load_export(pos, season, w)
            if exp is None:
                continue
            H = exp["hist"]["rows"]
            st = {}
            for name in ("rows", "mid", "midst"):
                f = CC / "live" / f"{name}_{season}_{w}.json.gz"
                if f.exists():
                    st[name] = score_week(exp, json.loads(gzip.decompress(f.read_bytes()))["rows"][pos])
            if len(st) < 3:
                continue
            team = {r["pid"]: r.get("team") for r in
                    json.loads(gzip.decompress((CC / "live" / f"rows_{season}_{w}.json.gz").read_bytes()))["rows"][pos]}
            c = next(x for x in exp["candidates"] if x in ("E4", "E6"))    # the replayable candidate
            keys = ["champ", "L2", "M1", c, c + "+s"]
            both = [p for p in H if all(p in v for v in st.values())]
            for p in both:
                a = acc.setdefault("rows", [])
                a.append({"w": w, "cl": f"{w}-{team.get(p)}", "y": H[p]["y"],
                          **{f"{k}|{n}": st[n][p][k] for k in keys for n in st}})
            acc["keys"] = keys
        rows = acc.get("rows", [])
        if not rows:
            continue
        keys = acc["keys"]
        res = {"rows": len(rows)}
        for k in keys:
            r = {}
            for n in ("rows", "mid", "midst"):
                r[f"mae_{n}"] = _mean([abs(x[f"{k}|{n}"] - x["y"]) for x in rows])
            for n in ("mid", "midst"):
                d = [abs(x[f"{k}|{n}"] - x[f"{k}|rows"]) for x in rows]
                r[f"move_{n}"] = {"mean_abs": _mean(d), "max": max(d), "share_over_0.5": _mean([v > 0.5 for v in d])}
            res[k] = r
        for k in keys[1:]:
            for n in ("mid", "midst"):
                d = [(abs(x[f"{k}|{n}"] - x["y"]) - abs(x[f"{k}|rows"] - x["y"]))
                     - (abs(x[f"champ|{n}"] - x["y"]) - abs(x[f"champ|rows"] - x["y"])) for x in rows]
                m, se = _se_cluster(d, [x["cl"] for x in rows])
                res[k][f"extra_loss_vs_champ_{n}"] = {"mean": m, "se": se, "z": m / se if se else None}
                d2 = [abs(x[f"champ|{n}"] - x["y"]) - abs(x[f"{k}|{n}"] - x["y"]) for x in rows]
                m2, se2 = _se_cluster(d2, [x["cl"] for x in rows])
                res[k][f"gain_vs_champ_{n}"] = {"pct": 100 * m2 / res["champ"][f"mae_{n}"], "z": m2 / se2 if se2 else None}
            d2 = [abs(x["champ|rows"] - x["y"]) - abs(x[f"{k}|rows"] - x["y"]) for x in rows]
            m2, se2 = _se_cluster(d2, [x["cl"] for x in rows])
            res[k]["gain_vs_champ_rows"] = {"pct": 100 * m2 / res["champ"]["mae_rows"], "z": m2 / se2 if se2 else None}
        out[pos] = res
        print(pos, json.dumps({k: ({kk: (round(vv, 3) if isinstance(vv, float) else vv) for kk, vv in v.items()
                                    if kk.startswith("mae")} if isinstance(v, dict) else v) for k, v in res.items()}),
              flush=True)
    (CC / "live" / f"midweek_score_{season}.json").write_text(json.dumps(out, indent=1))
    return out


def _corr(a, b):
    n = len(a)
    if n < 3:
        return None
    ma, mb = sum(a) / n, sum(b) / n
    sa = sum((x - ma) ** 2 for x in a) ** 0.5
    sb = sum((x - mb) ** 2 for x in b) ** 0.5
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (sa * sb) if sa and sb else None


if __name__ == "__main__":
    if sys.argv[1] == "next":
        next_weeks(int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]))
    elif sys.argv[1] == "midweek":
        midweek(int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]))
    else:
        main(int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]))
