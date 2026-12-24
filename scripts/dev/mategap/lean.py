#!/usr/bin/env python3
"""Mate-out gap, Stage 2: the registered vacated-usage lean (idea mate_gap_lean, primary nested_w). Research only.
Definitions are scripts/dev/mategap/reg.py's docstring (binding). The pure helpers are standard library
(tests/test_mategap.py); numpy only reads the frames and matrices in `frame`.

    lean.py frame JOIN CUTS_DIR MAT_DIR FRAME   # the scoring frame (every served WR/TE row; V on the open cells' rows)
    lean.py score FRAME [--record]              # key stage2 of reports/research_mate_gap.json (+ registry results)
    lean.py report                              # the Stage 2 section of reports/research_mate_gap.md

T (projected team volume behind own_model's expected targets), point in time: own_model's
`hist.team_recent(team, s, w)["tgt"]` (the team's RB/WR/TE targets a game over its last four played games) x the
expected starter's team-volume index `om_qvol`, recovered per row from the matrix as om_xtgt_cq / om_tsh_c (WR:
expected targets = conditional share x tv["tgt"] x qvol) and om_xtgt_q / om_tsh (TE: share x tv["tgt"] x qvol).
Both are team-level, so a row whose share is 0 reads its team-week's value from another row (WR or TE) of the
same team-week; only a team-week with no such row falls to the registered fallback, the team's mean pass attempts
over its last four games (matrix t_vol_att_g_l4). Counts of each source are in the json.
"""
from __future__ import annotations

import gzip
import json
import math
import os
import random
import sys
from collections import defaultdict
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for p in (ROOT / "scripts", HERE):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

IDEA = "mate_gap_lean"
GRID = (0.1, 0.25, 0.5)
SEASONS = (2021, 2022, 2023, 2024, 2025, 2026)
KNOWN = ("out_row", "no_row", "res_roster", "out_report")      # lib.KNOWN
CLOSE = 3.0
BOOT, SEED = 1000, 20261224
SOUND = "a key teammate's vacated targets are real usage the window has not seen yet"
T_COLS = {"WR": ("om_xtgt_cq", "om_tsh_c"), "TE": ("om_xtgt_q", "om_tsh")}
PPT_COLS = ("p_rec_pts_per_tgt_s_shr", "p_rec_pts_per_tgt_c_shr")
T_FALLBACK = "t_vol_att_g_l4"
EPS = 1e-12
OUT_JSON = ROOT / "reports" / "research_mate_gap.json"
OUT_MD = ROOT / "reports" / "research_mate_gap.md"
import pairwise  # noqa: E402  (standard library)


# ------------------------------------------------------------------------------------------------ pure helpers
def extra_share(known_absent_shares, his_prior, present_priors):
    """His proportional part of the event's known-absent shares: sum(absent) x his prior / sum(present priors).
    Over the group's present players the parts add to the absent shares exactly. 0 when nobody present has a
    prior share."""
    tot = sum(present_priors)
    return 0.0 if tot <= 0 else sum(known_absent_shares) * his_prior / tot


def v_number(prior, extra, team_volume, ppt):
    """V = (prior share + extra) x T x points a target (catch rate is inside ppt)."""
    return (prior + extra) * team_volume * ppt


def lean_num(served, v, w):
    """served' = max((1 - w) x served + w x V, 0); w 0 returns served exactly."""
    return served if not w else max((1.0 - w) * served + w * v, 0.0)


def mae(rows, w):
    """MAE of the lean at w over rows (dicts with served, v, y)."""
    return sum(abs(r["y"] - lean_num(r["served"], r["v"], w)) for r in rows) / len(rows) if rows else None


def nested_picks(rows, seasons=SEASONS, grid=GRID):
    """{season: w} for the leaned rows: each season's w is the grid value with the lowest MAE on the rows of the
    EARLIER scored seasons only (ties: the smaller w); the first season has none earlier -> 0 (served unchanged)."""
    out = {}
    for y in seasons:
        prev = [r for r in rows if r["season"] < y and r["season"] in seasons]
        if not prev:
            out[y] = 0.0
            continue
        out[y] = min(grid, key=lambda w: (mae(prev, w), w))
    return out


def plateau(curve, best_key="gain"):
    """Median of the grid values whose gain is within 1 SE of the best (curve: {w: {gain, se}})."""
    best = max(curve, key=lambda w: curve[w][best_key])
    se = curve[best]["se"] or 0.0
    near = sorted(w for w in curve if curve[w][best_key] >= curve[best][best_key] - se)
    k = len(near)
    return near[k // 2] if k % 2 else (near[k // 2 - 1] + near[k // 2]) / 2


def compare(y, a, b, season, clus, mask=None, seasons=SEASONS):
    """+ = b better. stage3/lean.compare's arithmetic in the standard library: per season, paired on identical
    rows, SE clustered (clus); seasons at equal weight. per[s] = {gain, se, z, n, mae_a, mae_b, pct}."""
    per = {}
    for s in seasons:
        ix = [i for i in range(len(y)) if season[i] == s and (mask is None or mask[i])]
        n = len(ix)
        if n < 20:
            continue
        ea = [abs(a[i] - y[i]) for i in ix]
        eb = [abs(b[i] - y[i]) for i in ix]
        d = [p - q for p, q in zip(ea, eb)]
        g = sum(d) / n
        sums = defaultdict(float)
        for i, dd in zip(ix, d):
            sums[clus[i]] += dd - g
        u = len(sums)
        se = math.sqrt(sum(v * v for v in sums.values())) / n * math.sqrt(u / max(u - 1, 1))
        ma = sum(ea) / n
        per[s] = {"gain": g, "se": se, "mae_a": ma, "mae_b": sum(eb) / n, "n": n, "pct": g / ma if ma else None,
                  "z": (g / se) if se > EPS else (0.0 if abs(g) < EPS else None)}
    if not per:
        return None
    ws = 1.0 / len(per)
    gain = sum(ws * v["gain"] for v in per.values())
    se = math.sqrt(sum((ws * v["se"]) ** 2 for v in per.values()))
    ma = sum(ws * v["mae_a"] for v in per.values())
    return {"gain": gain, "se": se, "z": (gain / se) if se > EPS else (0.0 if abs(gain) < EPS else None),
            "pct": gain / ma, "mae_a": ma, "mae_b": sum(ws * v["mae_b"] for v in per.values()), "per": per,
            "n": sum(v["n"] for v in per.values())}


def pooled_subset(y, a, b, clus, mask):
    """The targeted rows pooled over seasons (row-pooled, clustered): {gain, se, z, n}."""
    ix = [i for i in range(len(y)) if mask[i]]
    n = len(ix)
    if not n:
        return None
    d = [abs(a[i] - y[i]) - abs(b[i] - y[i]) for i in ix]
    g = sum(d) / n
    sums = defaultdict(float)
    for i, dd in zip(ix, d):
        sums[clus[i]] += dd - g
    u = len(sums)
    se = math.sqrt(sum(v * v for v in sums.values())) / n * math.sqrt(u / max(u - 1, 1))
    return {"gain": g, "se": se, "z": (g / se) if se > EPS else (0.0 if abs(g) < EPS else None), "n": n}


def _hit(a, b, pa, pb):
    return pairwise.hit(a, b, pa, pb)


def pair_tally(rows, close=CLOSE):
    """Close-pair pick-right, before against after, per week. rows: (group, week_key, before, after, scored, leaned).
    Groups are (season, week, position); pairs within a group. Returns {week_key: counts}, counts =
      own_b / own_a: [close pairs, hits] with close read on that number alone (pairwise.hit_rate's reading);
      same: [close pairs, hits before, hits after] on the pairs close on the BEFORE number that both order;
      *_l: the same restricted to pairs holding a leaned row."""
    groups = defaultdict(list)
    for g, wk, b, a, pts, ln in rows:
        groups[(g, wk)].append((b, a, pts, ln))
    out = defaultdict(lambda: {k: [0, 0.0, 0.0] for k in ("own_b", "own_a", "same", "own_b_l", "own_a_l", "same_l")})
    for (g, wk), rs in groups.items():
        t = out[wk]
        for i in range(len(rs)):
            bi, ai, pi, li = rs[i]
            for j in range(i + 1, len(rs)):
                bj, aj, pj, lj = rs[j]
                ln = li or lj
                hb, ha = _hit(bi, bj, pi, pj), _hit(ai, aj, pi, pj)
                if hb is not None and abs(bi - bj) <= close:
                    for k in ("own_b",) + (("own_b_l",) if ln else ()):
                        t[k][0] += 1
                        t[k][1] += hb
                    if ha is not None:
                        for k in ("same",) + (("same_l",) if ln else ()):
                            t[k][0] += 1
                            t[k][1] += hb
                            t[k][2] += ha
                if ha is not None and abs(ai - aj) <= close:
                    for k in ("own_a",) + (("own_a_l",) if ln else ()):
                        t[k][0] += 1
                        t[k][1] += ha
    return out


def pick_summary(tally, weeks=None, boot=BOOT, seed=SEED):
    """Rates and the after - before difference with a bootstrap of weeks (SE, z), over the weeks given."""
    weeks = sorted(tally if weeks is None else weeks)

    def tot(ws):
        acc = {k: [0, 0.0, 0.0] for k in ("own_b", "own_a", "same", "own_b_l", "own_a_l", "same_l")}
        for w in ws:
            for k, v in tally[w].items():
                for i in range(3):
                    acc[k][i] += v[i]
        return acc

    def diffs(acc):
        own = (acc["own_a"][1] / acc["own_a"][0] - acc["own_b"][1] / acc["own_b"][0]) \
            if acc["own_a"][0] and acc["own_b"][0] else None
        same = (acc["same"][2] - acc["same"][1]) / acc["same"][0] if acc["same"][0] else None
        own_l = (acc["own_a_l"][1] / acc["own_a_l"][0] - acc["own_b_l"][1] / acc["own_b_l"][0]) \
            if acc["own_a_l"][0] and acc["own_b_l"][0] else None
        same_l = (acc["same_l"][2] - acc["same_l"][1]) / acc["same_l"][0] if acc["same_l"][0] else None
        return {"own": own, "same": same, "own_l": own_l, "same_l": same_l}
    acc = tot(weeks)
    d = diffs(acc)
    rng = random.Random(seed)
    draws = defaultdict(list)
    if weeks and boot:
        for _ in range(boot):
            dd = diffs(tot(rng.choices(weeks, k=len(weeks))))
            for k, v in dd.items():
                if v is not None:
                    draws[k].append(v)
    r = lambda x: None if x is None else round(x, 5)       # noqa: E731
    out = {"weeks": len(weeks)}
    for k in ("own_b", "own_a", "own_b_l", "own_a_l"):
        out[k] = {"close_pairs": acc[k][0], "close_hit": r(acc[k][1] / acc[k][0]) if acc[k][0] else None}
    for k in ("same", "same_l"):
        out[k] = {"close_pairs": acc[k][0], "before": r(acc[k][1] / acc[k][0]) if acc[k][0] else None,
                  "after": r(acc[k][2] / acc[k][0]) if acc[k][0] else None}
    for k, v in d.items():
        se = _sd(draws[k]) if len(draws[k]) > 1 else None
        out["diff_" + k] = {"diff": r(v), "se": r(se), "z": None if v is None or not se else round(v / se, 3)}
    return out


def _sd(xs):
    n = len(xs)
    m = sum(xs) / n
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1))


def boot_optimum(rows, grid=GRID, boot=BOOT, seed=SEED, include_zero=True):
    """Pooled optimum over the grid (0 included as the control) by MAE on the rows, and its distribution under a
    bootstrap of team-seasons (season, team): {w: share of resamples it wins}, plus the 5th/95th percentiles."""
    ws = ((0.0,) if include_zero else ()) + tuple(grid)
    cl = defaultdict(lambda: [0.0] * len(ws))
    for r in rows:
        e = cl[(r["season"], r["team"])]
        for i, w in enumerate(ws):
            e[i] += abs(r["y"] - lean_num(r["served"], r["v"], w))
    keys = sorted(cl)
    vec = [cl[k] for k in keys]
    rng = random.Random(seed)
    wins, picks = defaultdict(int), []
    for _ in range(boot):
        acc = [0.0] * len(ws)
        for v in rng.choices(vec, k=len(vec)):
            for i in range(len(ws)):
                acc[i] += v[i]
        b = min(range(len(ws)), key=lambda i: (acc[i], ws[i]))
        wins[ws[b]] += 1
        picks.append(ws[b])
    picks.sort()
    tot = [sum(v[i] for v in vec) for i in range(len(ws))]
    best = ws[min(range(len(ws)), key=lambda i: (tot[i], ws[i]))]
    return {"optimum": best, "wins": {str(w): wins[w] / boot for w in ws},
            "p05": picks[int(0.05 * boot)], "p95": picks[min(int(0.95 * boot), boot - 1)], "team_seasons": len(keys)}


# ------------------------------------------------------------------------------------------------ frame
def frame(join_path, cuts, mat, out):
    """Every served WR/TE row (cuts frame) with the lean's inputs on the open cells' rows. No scoring here."""
    import numpy as np
    sys.path.insert(0, str(ROOT / "scripts" / "dev" / "keyshare"))
    import score as S  # keyshare/score.py
    import lib as L
    J = json.loads(gzip.decompress(Path(join_path).read_bytes()))
    gate = json.loads((ROOT / "reports" / "research_mate_gap.json").read_text())["gate"]
    cells = set(gate["cells"]) if gate["open"] else set()
    tws = {(t["season"], t["week"], t["team"]): t for t in S.load2()[0]["team_weeks"] if t["group"] == "REC"}
    lean_keys = {}
    for r in J["rows"]:
        if r["group"] != "REC" or r["cls"] != "event" or r["served"] is None:
            continue
        c = f"{r['seat']}|{r['pos']}|{r['bucket']}"
        if c in cells:
            k = (r["pos"], r["season"], r["week"], r["gsis"])
            assert k not in lean_keys, k
            lean_keys[k] = (c, r)
    # matrix columns and team-week T
    Ms, Tteam = {}, defaultdict(list)
    for pos in ("WR", "TE"):
        M = np.load(Path(mat) / f"mat_{pos}.npz", allow_pickle=True)
        cols = M["cols"].tolist()
        col = lambda c: M["X"][:, cols.index(c)].astype(float)      # noqa: E731
        xt, ts = col(T_COLS[pos][0]), col(T_COLS[pos][1])
        T = np.where((ts > 0) & ~np.isnan(xt), xt / np.where(ts > 0, ts, 1.0), np.nan)
        d = {"key": {(int(s), int(w), str(g)): i for i, (s, w, g) in enumerate(zip(M["season"], M["week"], M["pid"]))},
             "T": T, "ppt_s": col(PPT_COLS[0]), "ppt_c": col(PPT_COLS[1]), "att": col(T_FALLBACK),
             "season": M["season"].astype(int), "week": M["week"].astype(int)}
        for i, (s, w, tm) in enumerate(zip(M["season"], M["week"], M["team"])):
            if not np.isnan(T[i]):
                Tteam[(int(s), int(w), str(tm))].append(float(T[i]))
        # walk-forward position mean of ppt (earlier weeks only)
        sw = d["season"] * 100 + d["week"]
        ok = ~np.isnan(d["ppt_s"])
        order = sorted(set(sw.tolist()))
        wf, cs, cn = {}, 0.0, 0
        for k in order:
            wf[k] = cs / cn if cn else None
            m = (sw == k) & ok
            cs += float(d["ppt_s"][m].sum())
            cn += int(m.sum())
        d["wf_ppt"] = wf
        Ms[pos] = d
    spread = max((max(v) - min(v)) for v in Tteam.values())
    src_T, src_ppt = defaultdict(int), defaultdict(int)
    rows = []
    for pos in ("WR", "TE"):
        F = np.load(Path(cuts) / f"cuts_{pos}.npz", allow_pickle=True)
        d = Ms[pos]
        for s, w, g, tm, y, ref in zip(F["season"], F["week"], F["pid"], F["team"], F["y"], F["ref"]):
            s, w, g, tm = int(s), int(w), str(g), str(tm)
            row = {"pos": pos, "season": s, "week": w, "pid": g, "team": tm, "y": float(y), "served": float(ref),
                   "cell": None, "v": None}
            lk = lean_keys.pop((pos, s, w, g), None)
            if lk is not None:
                c, jr = lk
                t = tws[(s, w, jr["team"])]
                known = [a for a in t["absent"] if a.get("cls") in KNOWN]
                gone = {a["gsis"] for a in known}
                me = next(p for p in t["players"] if p["gsis"] == g)
                present = [p["prior_share"] or 0.0 for p in t["players"] if p["gsis"] not in gone]
                prior = me["prior_share"] or 0.0
                extra = extra_share([a["share"] for a in known], prior, present)
                j = d["key"][(s, w, g)]
                if not np.isnan(d["T"][j]):
                    T, ts_ = float(d["T"][j]), "row"
                elif Tteam.get((s, w, tm)):
                    T, ts_ = sum(Tteam[(s, w, tm)]) / len(Tteam[(s, w, tm)]), "team_week"
                else:
                    T, ts_ = float(d["att"][j]), "fallback_att_l4"
                if not np.isnan(d["ppt_s"][j]):
                    ppt, ps_ = float(d["ppt_s"][j]), "s_shr"
                elif not np.isnan(d["ppt_c"][j]):
                    ppt, ps_ = float(d["ppt_c"][j]), "c_shr"
                else:
                    ppt, ps_ = d["wf_ppt"][s * 100 + w], "wf_mean"
                src_T[ts_] += 1
                src_ppt[ps_] += 1
                row.update(cell=c, v=v_number(prior, extra, T, ppt), prior=prior, extra=extra, absent=sum(
                    a["share"] for a in known), T=T, T_src=ts_, ppt=ppt, ppt_src=ps_, seat=jr["seat"],
                    bucket=jr["bucket"])
            rows.append(row)
    assert not lean_keys, f"{len(lean_keys)} leaned rows without a frame row"
    meta = {"open_cells": sorted(cells), "rows": len(rows), "leaned": sum(r["v"] is not None for r in rows),
            "T_source": dict(src_T), "ppt_source": dict(src_ppt), "T_team_week_spread_max": round(spread, 6),
            "T_definition": "own_model hist.team_recent(team, s, w)['tgt'] x om_qvol = om_xtgt_cq / om_tsh_c (WR), "
                            "om_xtgt_q / om_tsh (TE); team-week value from another row when the share is 0; "
                            "fallback t_vol_att_g_l4"}
    Path(out).write_bytes(gzip.compress(json.dumps({"meta": meta, "rows": rows}).encode()))
    print(json.dumps(meta, indent=1))


# ------------------------------------------------------------------------------------------------ score
def _r(x, nd=5):
    return None if x is None else round(x, nd)


def _cmp_out(c):
    if c is None:
        return None
    return {"gain": _r(c["gain"]), "se": _r(c["se"]), "z": _r(c["z"], 3), "pct": _r(c["pct"], 6),
            "mae_a": _r(c["mae_a"]), "mae_b": _r(c["mae_b"]), "n": c["n"],
            "per": {s: {k: (_r(v, 6) if isinstance(v, float) else v) for k, v in d.items()} for s, d in c["per"].items()}}


def _variant(rows, ws_by_season, y, a, season, clus, label):
    """Score one variant: the after number, MAE (all rows, by position, the moved rows), pick-right."""
    b = [lean_num(r["served"], r["v"], ws_by_season.get(r["season"], 0.0)) if r["v"] is not None else r["served"]
         for r in rows]
    moved = [abs(p - q) > EPS for p, q in zip(a, b)]
    leaned = [r["v"] is not None for r in rows]
    c = compare(y, a, b, season, clus)
    by_pos = {pos: _cmp_out(compare(y, a, b, season, clus, [r["pos"] == pos for r in rows])) for pos in ("WR", "TE")}
    sub = pooled_subset(y, a, b, clus, moved)
    sub_all = pooled_subset(y, a, b, clus, leaned)
    cells = {}
    for cell in sorted({r["cell"] for r in rows if r["cell"]}):
        m = [r["cell"] == cell for r in rows]
        lr = [(r, bb) for r, bb, mm in zip(rows, b, m) if mm]
        cells[cell] = {"subset": pooled_subset(y, a, b, clus, m),
                       "bias_before": _r(sum(r["y"] - r["served"] for r, _ in lr) / len(lr)),
                       "bias_after": _r(sum(r["y"] - bb for r, bb in lr) / len(lr)), "n": len(lr)}
    tally = pair_tally([(r["pos"], (r["season"], r["week"]), p, q, r["y"], l)
                        for r, p, q, l in zip(rows, a, b, moved)])
    pick = {"pooled": pick_summary(tally),
            "seasons": {s: pick_summary(tally, [w for w in tally if w[0] == s]) for s in SEASONS}}
    print(label, "gain", _r(c["gain"]), "z", _r(c["z"], 2), "moved", sum(moved), "pick same diff",
          pick["pooled"]["diff_same"])
    return {"w": {str(k): v for k, v in ws_by_season.items()}, "cmp": _cmp_out(c), "by_pos": by_pos,
            "subset_moved": sub, "subset_all_leaned": sub_all, "cells": cells, "moved": sum(moved),
            "pick": pick}, c, sub


def score(frame_path, record=False):
    sys.path.insert(0, str(ROOT / "scripts"))
    import protocol as P
    F = json.loads(gzip.decompress(Path(frame_path).read_bytes()))
    rows, meta = F["rows"], F["meta"]
    y = [r["y"] for r in rows]
    a = [r["served"] for r in rows]
    season = [r["season"] for r in rows]
    clus = [f"{r['season']}|{r['week']}|{r['team']}" for r in rows]
    leaned = [r for r in rows if r["v"] is not None]
    reg = P.Registry(P.REGISTRY_DIR / "mate_gap.jsonl")
    out, verdicts = {}, {}
    picks = nested_picks(leaned)
    specs = [("control", {s: 0.0 for s in SEASONS})] + [(f"w_{w:g}", {s: w for s in SEASONS}) for w in GRID] + \
        [("nested_w", picks)]
    scored = {}
    for variant, ws in specs:
        res, c, sub = _variant(rows, ws, y, a, season, clus, variant)
        out[variant] = res
        scored[variant] = (c, sub)
    assert abs(out["control"]["cmp"]["gain"]) < EPS and out["control"]["moved"] == 0, "control must score exactly 0"
    assert all(abs(d["gain"]) < EPS for d in out["control"]["cmp"]["per"].values())
    for variant, _ in specs:                          # every result recorded, then the verdicts read the registry
        c, sub = scored[variant]
        res = out[variant]
        summ = (f"MAE gain {c['gain']:+.5f} a row (z {c['z']:+.2f}, {100 * c['pct']:+.3f}%), all served WR+TE rows "
                f"n {c['n']}; moved rows n {res['moved']}" + ("" if sub is None else
                f" gain {sub['gain']:+.4f} (z {sub['z']:+.2f})") + f"; close-pair pick-right after - before "
                f"{res['pick']['pooled']['diff_same']['diff']} (z {res['pick']['pooled']['diff_same']['z']})")
        if record:
            reg.record(IDEA, variant, {"summary": summ, "gain": res["cmp"]["gain"], "z": res["cmp"]["z"],
                                       "per": {str(s): (d["gain"], d["z"]) for s, d in res["cmp"]["per"].items()},
                                       "w": res["w"], "subset_moved": sub,
                                       "pick_same": res["pick"]["pooled"]["diff_same"]})
    for variant, _ in specs:
        c, sub = scored[variant]
        v = P.verdict(c["per"], subset=None if sub is None else {k: sub[k] for k in ("gain", "se", "z", "n")},
                      sound=SOUND, registry_entry=reg.entry(IDEA, variant))
        verdicts[variant] = {k: v.get(k) for k in ("adopt", "path", "two_se", "small_win", "reasons", "watch",
                                                   "expected_realised", "wins_or_ties", "season_block",
                                                   "seasons_needed", "registry", "pooled")}
    # the three readings (derivation_protocol.md section 1) on the leaned rows
    curve = {}
    for w in GRID:
        m = [r["v"] is not None for r in rows]
        b = [lean_num(r["served"], r["v"], w) if r["v"] is not None else r["served"] for r in rows]
        curve[w] = pooled_subset(y, a, b, clus, m)
    readings = {"nested_picks": {str(s): w for s, w in picks.items()}, "proposed_2026": picks[2026],
                "pooled_optimum": boot_optimum(leaned), "curve": {str(w): curve[w] for w in GRID},
                "plateau_centre": plateau(curve),
                "by_cell_optimum": {c: boot_optimum([r for r in leaned if r["cell"] == c], boot=BOOT)
                                    for c in meta["open_cells"]}}
    edge = readings["pooled_optimum"]["optimum"] in (GRID[0], GRID[-1])
    readings["on_grid_edge"] = edge
    st = {"meta": meta, "variants": out, "verdicts": verdicts, "readings": readings, "primary": "nested_w",
          "sound": SOUND, "close": CLOSE,
          "leaned_n": {"all": len(leaned), **{str(s): sum(r["season"] == s for r in leaned) for s in SEASONS},
                       **{c: sum(r["cell"] == c for r in leaned) for c in meta["open_cells"]}},
          "v_vs_served": {"mean_v": _r(sum(r["v"] for r in leaned) / len(leaned)),
                          "mean_served": _r(sum(r["served"] for r in leaned) / len(leaned)),
                          "mean_actual": _r(sum(r["y"] for r in leaned) / len(leaned)),
                          "mae_v": _r(sum(abs(r["y"] - r["v"]) for r in leaned) / len(leaned)),
                          "mae_served": _r(sum(abs(r["y"] - r["served"]) for r in leaned) / len(leaned)),
                          "mean_prior": _r(sum(r["prior"] for r in leaned) / len(leaned)),
                          "mean_extra": _r(sum(r["extra"] for r in leaned) / len(leaned)),
                          "mean_T": _r(sum(r["T"] for r in leaned) / len(leaned)),
                          "mean_ppt": _r(sum(r["ppt"] for r in leaned) / len(leaned))}}
    J = json.loads(OUT_JSON.read_text())
    J["stage2"] = st
    OUT_JSON.write_text(json.dumps(J, indent=1, default=str) + "\n")
    print(json.dumps({"verdict": verdicts["nested_w"], "readings": readings}, indent=1, default=str)[:4000])


# ------------------------------------------------------------------------------------------------ report
MARK = "\n## Stage 2: the vacated-usage lean"


def _f(x, nd=4, sign=True):
    return "n/a" if x is None else (f"{x:+.{nd}f}" if sign else f"{x:.{nd}f}")


def _pp(x, nd=2):
    return "n/a" if x is None else f"{100 * x:+.{nd}f}"


def report():
    J = json.loads(OUT_JSON.read_text())
    st = J["stage2"]
    V, vd, rd, m = st["variants"], st["verdicts"], st["readings"], st["meta"]
    nw = V["nested_w"]
    c = nw["cmp"]
    pk = nw["pick"]
    o = [MARK.lstrip("\n") + " (primary `mate_gap_lean / nested_w`)\n"]
    o.append("Research only: nothing live changed; the switch module is OFF. Code: `scripts/dev/mategap/lean.py` "
             "(`frame`, `score`, `report`); tests `tests/test_mategap.py` (Stage 2 helpers) and "
             "`tests/test_derived_mategap.py`. Numbers: `reports/research_mate_gap.json` key `stage2`. Order kept: "
             "frame code committed (3767d4b1), scoring code committed, then one scoring run that recorded all five "
             "variants, then the verdicts.\n")
    v = vd["nested_w"]
    o.append("### Verdict\n")
    o.append(f"**Adopted on the {v['path']} path, by the letter of the rule, with a nil effect.** Wired OFF only "
             "(`scripts/derived_mategap.py`, `ON = frozenset()`, W 0.1, the two open cells).\n")
    o.append(f"- **Miss size (MAE, all served WR+TE rows, n {c['n']}):** gain {_f(c['gain'], 5)} a row (SE "
             f"{_f(c['se'], 5, False)}, z {_f(c['z'], 2)}; {_pp(c['pct'], 3)}% of the error). On the {nw['moved']} "
             f"rows it moved: {_f(nw['subset_moved']['gain'])} a row (z {_f(nw['subset_moved']['z'], 2)}).")
    sp = pk["pooled"]
    o.append(f"- **Pick-right on close pairs (served numbers within {st['close']:g}, groups season x week x "
             f"position):** {100 * sp['same']['before']:.3f}% before, {100 * sp['same']['after']:.3f}% after on the "
             f"same {sp['same']['close_pairs']:,} pairs: {_pp(sp['diff_same']['diff'], 3)} points (z "
             f"{_f(sp['diff_same']['z'], 2)}, weeks bootstrap). On the {sp['same_l']['close_pairs']:,} close pairs "
             f"that hold a leaned row: {100 * sp['same_l']['before']:.2f}% against {100 * sp['same_l']['after']:.2f}% "
             f"({_pp(sp['diff_same_l']['diff'])} points, z {_f(sp['diff_same_l']['z'], 2)}).")
    o.append(f"- Paths: 2-SE fails ({'; '.join(v['two_se'])}); small win fails ({'; '.join(v['small_win'])}); "
             f"sound passes (pooled z {_f(v['pooled']['z'], 2)} and moved-row z {_f(nw['subset_moved']['z'], 2)} "
             f"both >= -1; no season below z -2; wins or ties in {v['wins_or_ties']} of 6). Expected realised gain: "
             f"{v['expected_realised']}%.")
    po = rd["pooled_optimum"]
    o.append(f"- **The derived w is 0.1 and it sits on the grid's lower edge.** The control (w 0) wins "
             f"{100 * po['wins']['0.0']:.0f}% of team-season resamples against 0.1's {100 * po['wins']['0.1']:.0f}%, "
             "and the WR cell's own optimum is 0. A grid below 0.1 (0.05, 0.025) would be a new registration for a "
             "later job; on these numbers it could not show a gain worth having either.")
    o.append(f"- Why it does so little: V is a noisy number. On the {st['leaned_n']['all']} leaned rows V averages "
             f"{st['v_vs_served']['mean_v']:.2f} against the served {st['v_vs_served']['mean_served']:.2f} and actual "
             f"{st['v_vs_served']['mean_actual']:.2f}, so it points the right way, but its own MAE is "
             f"{st['v_vs_served']['mae_v']:.2f} against the served number's {st['v_vs_served']['mae_served']:.2f}. "
             "Leaning closes part of the level miss (Stage 1's net under-shoot) and gives it back in spread: at w 0.5 "
             "the bias on the WR cell falls from "
             f"{V['w_0.5']['cells']['standin|WR|1st']['bias_before']:+.2f} to "
             f"{V['w_0.5']['cells']['standin|WR|1st']['bias_after']:+.2f} and MAE gets worse. Stage 1 warned of "
             "this: the event rows' MAE was already the same as with no teammate out.\n")
    o.append("**Recommendation to the chief of staff:** keep it OFF. It passes only because the sound path admits a "
             "change that does no harm; it does no good either.\n")
    o.append("### MAE gain by season (served = A, leaned = B; + = the lean better; paired, SE clustered by team-game)\n")
    o.append("| Variant | w by season | pooled gain | z | " + " | ".join(f"{s} gain (z)" for s in SEASONS) +
             " | moved n | moved-row gain (z) |\n|---|---|---|---|" + "---|" * len(SEASONS) + "---|---|")
    for name in ("nested_w", "w_0.1", "w_0.25", "w_0.5", "control"):
        d = V[name]
        cc = d["cmp"]
        ws = ", ".join(f"{d['w'][str(s)]:g}" for s in SEASONS)
        sub = d["subset_moved"]
        o.append(f"| {name}{' (primary)' if name == 'nested_w' else ''} | {ws} | {_f(cc['gain'], 5)} | "
                 f"{_f(cc['z'], 2)} | " + " | ".join(
                     f"{_f(cc['per'][str(s)]['gain'] if str(s) in cc['per'] else cc['per'][s]['gain'], 5)} "
                     f"({_f((cc['per'].get(str(s)) or cc['per'].get(s))['z'], 2)})" for s in SEASONS) +
                 f" | {d['moved']} | " + ("n/a" if sub is None else f"{_f(sub['gain'])} ({_f(sub['z'], 2)})") + " |")
    o.append("")
    o.append("MAE before is the served number's, per season: " + ", ".join(
        f"{s} {(c['per'].get(str(s)) or c['per'].get(s))['mae_a']:.4f}" for s in SEASONS) + ". The control moves no "
        "row and scores exactly 0 in every season (asserted in the run).\n")
    o.append("### Pick-right on close pairs, before against after (close read on the served number; same pairs)\n")
    o.append("| Variant | Season | close pairs | before | after | after - before (points) | z | pairs with a leaned "
             "row | before | after | difference | z |\n|---|---|---|---|---|---|---|---|---|---|---|---|")
    for name in ("nested_w", "w_0.1", "w_0.25", "w_0.5"):
        P_ = V[name]["pick"]
        for lab, d in [("2021-26", P_["pooled"])] + [(str(s), P_["seasons"][str(s)] if str(s) in P_["seasons"]
                                                      else P_["seasons"][s]) for s in SEASONS]:
            sm, sl = d["same"], d["same_l"]
            o.append(f"| {name} | {lab} | {sm['close_pairs']:,} | {_pp(sm['before'], 2)[1:]}% | "
                     f"{_pp(sm['after'], 2)[1:]}% | {_pp(d['diff_same']['diff'], 3)} | {_f(d['diff_same']['z'], 2)} | "
                     f"{sl['close_pairs']:,} | " + ("n/a | n/a | n/a | n/a |" if not sl["close_pairs"] else
                     f"{_pp(sl['before'])[1:]}% | {_pp(sl['after'])[1:]}% | {_pp(d['diff_same_l']['diff'])} | "
                     f"{_f(d['diff_same_l']['z'], 2)} |"))
    o.append("")
    o.append(f"Read on each number's own close set (`pairwise.hit_rate` run on before and on after separately), "
             f"nested_w: {100 * sp['own_b']['close_hit']:.3f}% of {sp['own_b']['close_pairs']:,} against "
             f"{100 * sp['own_a']['close_hit']:.3f}% of {sp['own_a']['close_pairs']:,} ({_pp(sp['diff_own']['diff'], 3)} "
             f"points, z {_f(sp['diff_own']['z'], 2)}). w 0.5 is the only variant that moves pick-right measurably, "
             f"and it moves it down ({_pp(V['w_0.5']['pick']['pooled']['diff_same']['diff'], 3)} points, z "
             f"{_f(V['w_0.5']['pick']['pooled']['diff_same']['z'], 2)}).\n")
    o.append("### The three readings (derivation_protocol.md section 1), on the leaned rows\n")
    o.append(f"- **Nested walk-forward pick:** {', '.join(f'{s} {w:g}' for s, w in rd['nested_picks'].items())}. "
             f"The value 2021-25 picks for 2026: **{rd['proposed_2026']:g}**.")
    o.append(f"- **Pooled optimum:** {po['optimum']:g}; team-season bootstrap ({po['team_seasons']} team-seasons, "
             f"1,000 resamples, 0 included as the control) 5th-95th percentile {po['p05']:g} to {po['p95']:g}; share of "
             "resamples won: " + ", ".join(f"{k} {100 * x:.1f}%" for k, x in po["wins"].items()) + ".")
    o.append("- **Plateau centre** (median of grid values within 1 SE of the best): "
             f"{rd['plateau_centre']:g}. Curve, gain a leaned row (z): " + ", ".join(
                 f"w {k} {_f(x['gain'])} ({_f(x['z'], 2)})" for k, x in rd["curve"].items()) + ".")
    o.append("- **On the grid's edge:** yes, 0.1 is the lowest registered value, and 0 (the control) is inside the "
             "interval. Per section 3 an edge is never the answer; extending the grid is a new registration.")
    o.append("- **By cell** (section 2; both cells are under ~300 rows or near it, so they borrow the pooled value): "
             + "; ".join(f"{k.replace('|', ' ')} n {st['leaned_n'][k]}, optimum {x['optimum']:g} (control wins "
                         f"{100 * x['wins']['0.0']:.0f}%)" for k, x in rd["by_cell_optimum"].items()) +
             ". WR's optimum is 0, TE's 0.1; the difference is far inside 2 SE, so one pooled value.\n")
    o.append("### Rows and inputs\n")
    ln = st["leaned_n"]
    o.append(f"- Leaned rows: {ln['all']} (stand-in WR 1st {ln['standin|WR|1st']}, stand-in TE 1st "
             f"{ln['standin|TE|1st']}); by season " + ", ".join(f"{s} {ln[str(s)]}" for s in SEASONS) +
             f". Under nested_w the 2021 rows are served unchanged, so {nw['moved']} rows moved; at a fixed w "
             f"{V['w_0.1']['moved']} move (14 rows have served 0 and V 0: no prior share).")
    o.append(f"- **T (projected team volume):** own_model's `History.team_recent(team, season, week)['tgt']` (the "
             "team's RB/WR/TE targets a game over its last four played games, point in time) x the expected "
             "starter's volume index `om_qvol`: the quantity own_model multiplies by the share for expected targets. "
             "Recovered per row as `om_xtgt_cq / om_tsh_c` (WR) and `om_xtgt_q / om_tsh` (TE) from the Blend "
             f"matrices. Sources: {m['T_source']}; a row with share 0 takes its team-week's value from another row "
             f"(the value is team-level: largest spread within a team-week {m['T_team_week_spread_max']}). The "
             "registered fallback (`t_vol_att_g_l4`) was never needed. It is targets, not pass attempts: the number "
             "own_model's expected targets use.")
    o.append(f"- **ppt:** `p_rec_pts_per_tgt_s_shr` on every leaned row ({m['ppt_source']}); the `_c_shr` and "
             "walk-forward-mean fallbacks were never needed.")
    o.append(f"- V's parts on the leaned rows (means): prior share {st['v_vs_served']['mean_prior']:.4f}, extra "
             f"{st['v_vs_served']['mean_extra']:.4f}, T {st['v_vs_served']['mean_T']:.2f}, ppt "
             f"{st['v_vs_served']['mean_ppt']:.3f}.")
    o.append("- Present players (for the extra share's denominator) = the pack's REC players not in the event's "
             "known-out list; a surprise inactive (dnp_row) counts as present, as Stage 1 counted him.\n")
    o.append("### Every variant run\n")
    o.append("One scoring run, all five registered variants (registered at 94fecad3, results recorded after): "
             "nested_w (primary), w_0.1, w_0.25, w_0.5, control. No other variant was run. The diagnostics are "
             "refused by the registry check (not the primary), as registered.\n")
    o.append("### What switching on would need\n")
    o.append("- As built it is a post-model lean on the served number for two cells: no FIELDS_VERSION bump, no "
             "blend-train rebuild. The live path would need the games-since counter, the event's known-out shares "
             "and the stand-in seat at build time, then `derived_mategap.lean`; none is wired.")
    o.append("- As a Blend input instead (V, or prior share + extra and the games-since bucket, beside the "
             "`a_mate_*` columns) it changes Blend inputs: the owner's approval, a FIELDS_VERSION bump and a "
             "training rebuild.")
    o.append("- `tests/test_derived_mategap.py` belongs in `OFFLINE_TESTS` (`.github/workflows/board.yml`); this job "
             "may not touch `.github`, so the chief of staff adds it.\n")
    o.append("### Limits\n")
    o.append("- Close pairs that hold a leaned row are about 6% of close pairs; a pick-right effect on the whole "
             "board could not be larger than a few hundredths of a point.")
    o.append("- TE 1st only just opened the gate (z 2.05 on the registered seed).")
    o.append("- The lean's weight grid was registered as 0.1, 0.25, 0.5; the optimum on its lower edge is reported, "
             "not extended.")
    o.append("- Rows are the pack's seats joined to the walk-forward served frame; the live recipe could differ in "
             "detail (the constants of the day are cuts.py's).")
    md = OUT_MD.read_text()
    if MARK in md:
        md = md[:md.index(MARK)]
    OUT_MD.write_text(md.rstrip("\n") + "\n" + MARK + "\n".join(o)[len(MARK.lstrip("\n")):] + "\n")
    print("wrote", OUT_MD)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "frame":
        frame(*a[1:5])
    elif a and a[0] == "score":
        score(a[1], record="--record" in a)
    elif a and a[0] == "report":
        report()
    else:
        print(__doc__)
