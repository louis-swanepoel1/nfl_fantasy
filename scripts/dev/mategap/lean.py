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
    import pairwise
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
