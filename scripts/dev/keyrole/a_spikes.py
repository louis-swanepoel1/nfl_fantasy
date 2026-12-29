"""Key role, group A: spikes.SNAP_STEP and spikes.SHARE_STEP as display triggers (F2). Research only; numpy.

    python3 scripts/dev/keyrole/a_spikes.py rows      # candidate rows + counts only (no hit rate printed)
    python3 scripts/dev/keyrole/a_spikes.py score [--record]

Rows: every RB/WR/TE row of the Base rows (2020 warm-up, 2021-26 scored). The step is spikes.triggers' own formula on
his games before the week, this season and last, most recent first (every played game counts as healthy: model.py's
healthy-game rule is not replayed). Hit: own_model_breakout.trigger_stats' "beats prior": his mean league points over
his next 4 graded games (this week on, 2+ needed) above his prior level om_shr (reports/own_model.md).
"""
from __future__ import annotations

import gzip
import json
import os
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / "stage11"))
import a_common as A  # noqa: E402

os.environ["STAGE11_OUT"] = str(A.OUT / "s11")
import numpy as np  # noqa: E402
import own_model as OM  # noqa: E402
import run as S  # noqa: E402

PACK = A.OUT / "a_spike_rows.json.gz"
POS3 = ("RB", "WR", "TE")
THIN = 300


def _mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def steps(hist, g, s, w, pos):
    """(snap step, usage step) as spikes.triggers computes them; None where the trigger cannot fire."""
    past = [(k, gm) for k, gm in (hist.before(g, s, w) if g else []) if k[0] >= s - 1][::-1]
    snap = [hist.extra.get((g, k[0], k[1]), {}).get("snap") for k, _ in past]
    sh = [OM._share(hist, k[0], k[1], gm, pos) for k, gm in past]
    a = b = None
    if len(past) >= 2 and snap[0] is not None:
        prior = _mean(snap[1:4])
        a = None if prior is None else snap[0] - prior
    if len(past) >= 3:
        rec, ear = _mean(sh[:2]), _mean(sh[2:6])
        b = None if rec is None or ear is None else rec - ear
    return a, b


def rows():
    R = S.Ctx()
    D = R.D
    hist, ids = S.E.history_from_cache(), S.E.sleeper_to_gsis()
    assert hist.extra, "no snap counts in the history"
    by = defaultdict(list)
    key = [r.get("gsis") or ids.get(r.get("sleeper_id") or "") for r in D.rows]
    for i, r in enumerate(D.rows):
        if r["pos"] in POS3 and key[i]:
            by[(key[i], int(D.season[i]))].append(i)
    out = []
    for (g, s), idx in sorted(by.items()):
        idx.sort(key=lambda i: D.week[i])
        for j, i in enumerate(idx):
            nxt = [k for k in idx[j:j + 4] if D.graded[k]]
            if len(nxt) < 2:
                continue
            r = D.rows[i]
            a, b = steps(hist, g, s, int(D.week[i]), r["pos"])
            if a is None and b is None:
                continue
            out.append({"s": s, "w": int(D.week[i]), "pos": r["pos"], "cl": str(D.cluster[i]), "ts": f"{s}{r.get('team')}",
                        "snap": None if a is None else round(a, 4), "use": None if b is None else round(b, 4),
                        "hit": bool(float(np.mean(D.actual[nxt])) > float(r.get("om_shr") or 0.0)),
                        "low": bool(float(r.get("om_shr") or 0.0) < 6.0)})
    PACK.write_bytes(gzip.compress(json.dumps(out).encode(), 6))
    cnt = defaultdict(lambda: defaultdict(int))
    G = A.GRID
    for r in out:
        if r["snap"] is not None:
            cnt[f"snap {r['pos']} rows"][r["s"]] += 1
            cnt[f"snap {r['pos']} flagged today"][r["s"]] += r["snap"] >= G["spikes.SNAP_STEP"]["today"]
        if r["use"] is not None:
            cnt[f"usage {r['pos']} rows"][r["s"]] += 1
            cnt[f"usage {r['pos']} flagged today"][r["s"]] += r["use"] >= G["spikes.SHARE_STEP"]["today"][r["pos"]]
    A.save("a_spike_counts.json", cnt)
    (HERE.parent / "counts_A_spikes.json").write_text(json.dumps(A.clean(cnt), indent=1, sort_keys=True))
    for k in sorted(cnt):
        print(k, dict(sorted(cnt[k].items())), "2021-26:", sum(v for s, v in cnt[k].items() if s >= 2021))


def cell(rs, field, today, grid, idea_sound):
    """One cell: rs = candidate rows (all seasons incl. 2020); base hit rate per (season, pos) from earlier seasons."""
    season = np.array([r["s"] for r in rs])
    pos = np.array([r["pos"] for r in rs])
    hit = np.array([r["hit"] for r in rs], float)
    x = np.array([r[field] for r in rs], float)
    cl = np.array([r["cl"] for r in rs])
    have = sorted(set(season.tolist()))
    base = np.zeros(len(rs))
    for Y in have:
        sel = A.P.selection_seasons(Y, have)
        for p in set(pos.tolist()):
            m = np.isin(season, sel) & (pos == p)
            base[(season == Y) & (pos == p)] = hit[m].mean() if m.any() else np.nan
    ok = ~np.isnan(base)
    season, pos, hit, x, cl, base = season[ok], pos[ok], hit[ok], x[ok], cl[ok], base[ok]
    cut = (lambda v: np.array([v[p] for p in pos])) if isinstance(today, dict) else (lambda v: v)
    tv = today if not isinstance(today, dict) else None
    flags = {v: x >= v for v in grid}
    loss = {v: -(flags[v] * (hit - base)) for v in grid}
    t = tv
    mv = {v: flags[v] != flags[t] for v in grid}
    r = A.nested(loss, season, cl, t, moved=mv, sound=idea_sound)
    sc = season >= 2021
    r["flagged_today_2021_26"] = int(flags[t][sc].sum())
    r["thin"] = r["flagged_today_2021_26"] < THIN
    v27 = r["value_2027"]

    def stat(f):
        o = {}
        for Y in [y for y in have if y >= 2021] + ["all"]:
            m = sc if Y == "all" else season == Y
            n = int(f[m].sum())
            hr = float(hit[m & f].mean()) if n else None
            b = float(hit[m].mean())
            o[Y] = {"flagged": n, "hit_rate": None if hr is None else round(hr, 3), "all_rows_rate": round(b, 3),
                    "lift": None if hr is None else round(hr / b, 3)}
        return o
    r["today_stats"], r["derived_stats"] = stat(flags[t]), stat(flags[v27])
    r["hit_by_value"] = {str(v): stat(flags[v])["all"] for v in grid}
    r["passes"] = bool(r["adopt"] and not r["thin"] and v27 != t)
    return r


def score(record=False):
    rs = json.loads(gzip.decompress(PACK.read_bytes()))
    G = A.GRID
    res = {"SNAP_STEP": {}, "SHARE_STEP": {}}
    sn = [r for r in rs if r["snap"] is not None]
    res["SNAP_STEP"]["ALL"] = cell(sn, "snap", G["spikes.SNAP_STEP"]["today"], G["spikes.SNAP_STEP"]["grid"], "the measured cut of a shown sign")
    for p in POS3:
        res["SNAP_STEP"][p] = cell([r for r in sn if r["pos"] == p], "snap", G["spikes.SNAP_STEP"]["today"], G["spikes.SNAP_STEP"]["grid"], "cell")
        us = [r for r in rs if r["use"] is not None and r["pos"] == p]
        res["SHARE_STEP"][p] = cell(us, "use", G["spikes.SHARE_STEP"]["today"][p], G["spikes.SHARE_STEP"]["grid"][p], "the measured cut of a shown sign")
    A.save("a_spikes_result.json", res)
    slim = lambda d: {c: {k: v for k, v in x.items() if k != "curve_seasons"} for c, x in d.items()}  # noqa: E731
    if record:
        A.record("key_role.spikes.SNAP_STEP", "nested_pick", slim(res["SNAP_STEP"]))
        A.record("key_role.spikes.SHARE_STEP", "nested_pick", slim(res["SHARE_STEP"]))
    for k, d in res.items():
        for c, x in d.items():
            print(f"{k} {c}: today {x['today']} picks {x['picks']} 2027 {x['value_2027']} | excess/row pooled gain {x['pooled'].get('gain')} z {x['pooled'].get('z')} "
                  f"| targeted n {x['targeted'].get('n')} z {x['targeted'].get('z')} | {x['verdict']} ({x['path']}) thin {x['thin']} | opt {x['pooled_optimum']} {x['optimum_interval_90']} plateau {x['plateau_centre']}")
            print("   by value:", {v: (s["flagged"], s["hit_rate"], s["lift"]) for v, s in x["hit_by_value"].items()})
            print("   seasons z:", {Y: d2.get("z") for Y, d2 in x["per_season"].items()}, "today:", {Y: (s["flagged"], s["hit_rate"], s["lift"]) for Y, s in x["today_stats"].items()})


if __name__ == "__main__":
    rows() if sys.argv[1] == "rows" else score("--record" in sys.argv)
