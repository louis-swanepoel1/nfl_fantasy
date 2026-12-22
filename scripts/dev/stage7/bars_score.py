"""Stage 7 scorer (see bars.py): realised points against projected gain for each decision bar."""
from __future__ import annotations

import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

import pairwise  # noqa: E402
import research_rival_demand as R  # noqa: E402
from sources import nflverse_team  # noqa: E402

import bars as K  # noqa: E402

RNG = np.random.default_rng(7)
BOOT = 2000
GBINS = [(0, 0.25), (0.25, 0.5), (0.5, 0.75), (0.75, 1.0), (1.0, 1.5), (1.5, 2.0), (2.0, 3.0), (3.0, 99)]
CLAIM = {"skill": 1.0 / K.DOLLARS_PER_POINT, "K": 1.0 / K.DOLLARS_PER_POINT, "DEF": 2.0 / K.DOLLARS_PER_POINT}
P_LAND = {"K": 0.85, "DEF": 0.56}
STREAM_GAIN = 1.5
Q_MISS = (0.20, 381)            # reports/q_backup.md: a Questionable starter missed 20% (381 events)


def last_week(s):
    return K.LAST_2026 if s == 2026 else 17


# ------------------------------------------------------------------ data
def load(scratch: Path):
    pad = scratch.parent
    g2s = {}
    with open(ROOT / ".cache" / "db_playerids.csv") as fh:
        for r in csv.DictReader(fh):
            if r["sleeper_id"] not in ("", "NA") and r["gsis_id"] not in ("", "NA"):
                g2s[r["gsis_id"]] = r["sleeper_id"]
    skill = defaultdict(dict)                      # (s, w) -> {sleeper id: (v, a, pos)}
    nomap = 0
    for pos in ("RB", "WR", "TE"):
        z = np.load(pad / "stage6" / f"cuts_{pos}.npz", allow_pickle=True)
        for s, w, pid, v, a in zip(z["season"], z["week"], z["pid"], z["ref"], z["y"]):
            sid = g2s.get(str(pid))
            if sid is None:
                nomap += 1
                sid = "g:" + str(pid)
            skill[(int(s), int(w))][sid] = (float(v), float(a), pos)
    kd = defaultdict(dict)                         # (s, w, pos) -> {entity: (v, a)}
    for r in json.loads((pad / "stage5" / "kdef_rows.json").read_text()):
        ent = r["team"] if r["pos"] == "DEF" else r["id"]
        if ent and r["pred"] is not None and r["played"] and r["actual"] is not None:
            kd[(r["s"], r["w"], r["pos"])][ent] = (r["pred"], r["actual"])
    c = R.Cache(ROOT / ".cache")
    cfg = json.loads((ROOT / "config.json").read_text())
    H = R.history(c, str(cfg["league_id"]))
    prev, cur = {}, {}                             # (s, w) -> {rid: set ids}; cur also starters
    for s, h in H.items():
        for w, mus in h["matchups"].items():
            norm = lambda ps: {(nflverse_team(p) if p.isalpha() else p) for p in (ps or []) if p}   # noqa: E731
            prev[(s, w + 1)] = {m["roster_id"]: norm(m.get("players")) for m in mus}
            cur[(s, w)] = {m["roster_id"]: (norm(m.get("players")), norm(m.get("starters"))) for m in mus}
    return skill, kd, prev, cur, nomap


def lineup(ps):
    """ps: [(v, a, pos, id)] -> (V, A, ids started, spots filled) for RB, WR, WR, TE, FLEX, FLEX on v."""
    ps = sorted(ps, key=lambda p: (-p[0], p[3]))
    need = {"RB": 1, "WR": 2, "TE": 1}
    got, rest = [], []
    for p in ps:
        if need[p[2]] > 0:
            need[p[2]] -= 1
            got.append(p)
        else:
            rest.append(p)
    got += rest[:2]
    return sum(p[0] for p in got), sum(p[1] for p in got), {p[3] for p in got}, len(got)


def rows_of(ids, pool):
    return [(pool[i][0], pool[i][1], pool[i][2], i) for i in ids if i in pool]


# ------------------------------------------------------------------ statistics
def boot(x, cl, w=None):
    """SE of mean(x) (or sum x / sum w) by bootstrap over clusters."""
    x = np.asarray(x, float)
    if len(x) == 0:
        return float("nan")
    w = np.ones(len(x)) if w is None else np.asarray(w, float)
    ids, inv = np.unique(cl, return_inverse=True)
    sx = np.bincount(inv, x); sw = np.bincount(inv, w)
    pick = RNG.integers(0, len(ids), (BOOT, len(ids)))
    return float(np.nanstd(sx[pick].sum(1) / np.maximum(sw[pick].sum(1), 1e-9)))


def ms(x, cl):
    x = np.asarray(x, float)
    return {"n": int(len(x)), "mean": round(float(x.mean()), 3) if len(x) else None,
            "se": round(boot(x, cl), 3) if len(x) > 4 else None}


def binned(g, real, cl, bins=GBINS):
    out = []
    for lo, hi in bins:
        k = (g >= lo) & (g < hi)
        d = ms(real[k], cl[k]); d["bin"] = [lo, hi]
        d["won"] = round(float((real[k] > 0).mean() + 0.5 * (real[k] == 0).mean()), 3) if k.sum() else None
        d["proj"] = round(float(g[k].mean()), 3) if k.sum() else None
        out.append(d)
    return out


def line(g, real, cl, lo=0.0, hi=99.0):
    k = (g >= lo) & (g < hi)
    if k.sum() < 30:
        return None
    X = np.c_[np.ones(k.sum()), g[k]]
    fit = lambda idx: np.linalg.lstsq(X[idx], real[k][idx], rcond=None)[0]   # noqa: E731
    b = fit(np.arange(k.sum()))
    ids, inv = np.unique(cl[k], return_inverse=True)
    groups = [np.where(inv == i)[0] for i in range(len(ids))]
    bs = np.array([fit(np.concatenate([groups[j] for j in RNG.integers(0, len(ids), len(ids))])) for _ in range(400)])
    return {"a": round(float(b[0]), 3), "a_se": round(float(bs[:, 0].std()), 3),
            "b": round(float(b[1]), 3), "b_se": round(float(bs[:, 1].std()), 3), "n": int(k.sum())}


def bar_table(g, net, season, cl, today, bars=None, units=None):
    """Policy 'move when g >= bar', net points a unit (team-week). net: per-row points if moved."""
    bars = K.BARS if bars is None else bars
    units = len(g) if units is None else units
    M = np.array([np.where(g >= b, net, 0.0) for b in bars])          # bars x rows
    ti = bars.index(today)
    curve = [{"bar": b, "v_today": round(float((M[i] - M[ti]).sum() / units), 4),
              "se": round(boot(M[i] - M[ti], cl) * len(g) / units, 4), "moves": round(float((g >= b).mean()), 3)}
             for i, b in enumerate(bars)]
    tot = lambda k: M[:, k].sum(1)                                  # noqa: E731
    seasons = sorted(set(season.tolist()))
    best_all = bars[int(np.argmax(tot(np.ones(len(g), bool))))]
    best_s = {int(s): bars[int(np.argmax(tot(season == s)))] for s in seasons}
    nested = np.zeros(len(g)); picks, wf = {}, {}
    for s in seasons:
        i = int(np.argmax(tot(season != s)))
        d = (M[i] - M[ti]) * (season == s)
        nested += d
        k = season == s
        se = boot(d[k], cl[k])
        picks[int(s)] = {"bar": bars[i], "v_today": round(float(d[k].mean()), 4), "se": round(se, 4),
                         "z": round(float(d[k].mean() / se), 2) if se > 0 else 0.0}
        if (season < s).any():
            wf[int(s)] = bars[int(np.argmax(tot(season < s)))]
    se = boot(nested, cl)
    return {"curve": curve, "best_all": best_all, "best_by_season": best_s, "loso": picks, "walk_forward": wf,
            "nested": {"mean": round(float(nested.mean()), 4), "se": round(se, 4),
                       "z": round(float(nested.mean() / se), 2) if se > 0 else 0.0,
                       "seasons_won": int(sum(1 for p in picks.values() if p["v_today"] > 0))}}


# ------------------------------------------------------------------ the samples
def pickups(skill, prev):
    """Best free skill candidate per team-week (and per position), and every candidate with a gain."""
    best, bypos, allc, pairs, bench_best = [], [], [], [], []
    for s in K.LEAGUE_SEASONS:
        for w in range(2, last_week(s) + 1):
            ro, pool = prev.get((s, w)), skill.get((s, w))
            if not ro or not pool:
                continue
            held = set().union(*ro.values())
            free = [(v, a, p, i) for i, (v, a, p) in pool.items() if i not in held]
            for rid, ids in sorted(ro.items()):
                mine = rows_of(ids, pool)
                V0, A0, st0, n0 = lineup(mine)
                if n0 < 6:
                    continue                                   # a hole: a need, not a bar question
                started = [p for p in mine if p[3] in st0]
                bench = sorted((p for p in mine if p[3] not in st0), key=lambda p: (p[0], p[3]))
                flexmin = min(started, key=lambda p: (p[0], p[3]))
                for b in bench:                                # bench v the weakest starter he may replace
                    # the starter his entry would push out: start him by force and see who leaves
                    _, _, st1, _ = lineup([p for p in mine if p[3] != b[3]] + [(1e6, b[1], b[2], b[3])])
                    weak = next(p for p in started if p[3] not in st1)
                    pairs.append((s, w, weak[0] - b[0], weak[1] - b[1], b[0] / weak[0] if weak[0] > 0 else np.nan,
                                  pairwise.hit(weak[0], b[0], weak[1], b[1]) if weak[0] != b[0] else np.nan,
                                  "RWT".index(b[2][0])))
                if bench:
                    bb = max(bench, key=lambda p: (p[0], p[3]))
                    bench_best.append((s, w, bb[0], bb[1]))
                cands = []
                for c in free:
                    if c[0] <= flexmin[0]:
                        continue
                    V1, A1, st1, _ = lineup(mine + [c])
                    if V1 - V0 > 1e-9:
                        cands.append((V1 - V0, A1 - A0, c))
                if not cands:
                    best.append((s, w, rid, 0.0, 0.0, -1, 0.0, 0.0)); continue
                cands.sort(key=lambda x: (-x[0], x[2][3]))
                for gg, rr, c in cands:
                    allc.append((s, w, gg, rr))
                for pos in ("RB", "WR", "TE"):
                    pc = [x for x in cands if x[2][2] == pos]
                    if pc:
                        bypos.append((s, w, pc[0][0], pc[0][1], "RWT".index(pos[0])))
                gg, rr, c = cands[0]
                # held 4 weeks and the drop's cost: roster frozen, each week's lineup on that week's numbers
                drop = bench[0][3] if bench else None
                held4, dcost = [rr], 0.0
                for v in range(w + 1, min(w + 3, last_week(s)) + 1):
                    pv = skill.get((s, v), {})
                    base = rows_of(ids, pv)
                    _, Ab, _, _ = lineup(base)
                    if c[3] in pv:
                        _, Ac, _, _ = lineup(base + rows_of([c[3]], pv))
                        held4.append(Ac - Ab)
                    else:
                        held4.append(0.0)
                    if drop:
                        _, Ad, _, _ = lineup([p for p in base if p[3] != drop])
                        dcost += Ab - Ad
                best.append((s, w, rid, gg, rr, "RWT".index(c[2][0]), float(np.mean(held4)), dcost))
    f = lambda x, n: np.array(x, float).reshape(-1, n)          # noqa: E731
    return f(best, 8), f(bypos, 5), f(allc, 4), f(pairs, 7), f(bench_best, 4)


def kdef_moves(kd, prev, cur):
    mv, two = {"K": [], "DEF": []}, {"K": [], "DEF": []}
    for pos in ("K", "DEF"):
        for s in K.LEAGUE_SEASONS:
            for w in range(2, last_week(s) + 1):
                ro, pool = prev.get((s, w)), kd.get((s, w, pos))
                if not ro or not pool:
                    continue
                held = set().union(*ro.values())
                free = sorted((e for e in pool if e not in held), key=lambda e: (-pool[e][0], e))
                for rid, ids in sorted(ro.items()):
                    mine = [e for e in ids if e in pool]
                    if not mine or not free:
                        continue
                    inc = max(mine, key=lambda e: (pool[e][0], e))
                    c1 = free[0]; c2 = free[1] if len(free) > 1 else None
                    mv[pos].append((s, w, pool[c1][0] - pool[inc][0], pool[c1][1] - pool[inc][1],
                                    (pool[c2][0] - pool[inc][0]) if c2 else np.nan,
                                    (pool[c2][1] - pool[inc][1]) if c2 else np.nan))
                for rid, (ids, starters) in sorted((cur.get((s, w)) or {}).items()):
                    mine = sorted(e for e in ids if e in pool)
                    st = [e for e in mine if e in starters]
                    if len(mine) >= 2 and len(st) == 1:
                        o = max((e for e in mine if e != st[0]), key=lambda e: (pool[e][0], e))
                        two[pos].append((s, w, pool[o][0] - pool[st[0]][0], pool[o][1] - pool[st[0]][1]))
    return ({p: np.array(v, float).reshape(-1, 6) for p, v in mv.items()},
            {p: np.array(v, float).reshape(-1, 4) for p, v in two.items()})


def top12_pairs(kd):
    out = {"K": [], "DEF": []}
    for pos in ("K", "DEF"):
        for s in K.SEASONS:
            tot = defaultdict(list)
            for w in range(1, last_week(s) + 1):
                pool = kd.get((s, w, pos), {})
                if w >= 2:
                    top = [e for e in sorted(tot, key=lambda e: (-np.mean(tot[e]), e))[:12] if e in pool]
                    for i in range(len(top)):
                        for j in range(i + 1, len(top)):
                            a, b = pool[top[i]], pool[top[j]]
                            if a[0] != b[0]:
                                hi, lo = (a, b) if a[0] > b[0] else (b, a)
                                out[pos].append((s, w, hi[0] - lo[0], hi[1] - lo[1]))
                for e, r in pool.items():
                    tot[e].append(r[1])
    return {p: np.array(v, float).reshape(-1, 4) for p, v in out.items()}


def generic_close(skill):
    """Same-position pairs 2021-26 among each week's top 36 RB / 48 WR / 18 TE by our number: (s, w, ratio, hit)."""
    out, top = [], {"RB": 36, "WR": 48, "TE": 18}
    for (s, w), pool in sorted(skill.items()):
        if w > last_week(s):
            continue
        for pos, n in top.items():
            ps = sorted(((v, a, i) for i, (v, a, p) in pool.items() if p == pos), key=lambda x: (-x[0], x[2]))[:n]
            for i in range(len(ps)):
                for j in range(i + 1, len(ps)):
                    hi, lo = ps[i], ps[j]
                    if hi[0] > lo[0] > 0:
                        out.append((s, w, lo[0] / hi[0], pairwise.hit(hi[0], lo[0], hi[1], lo[1]), hi[0] - lo[0], hi[1] - lo[1]))
    return np.array(out, float).reshape(-1, 6)


def close_curve(ratio, hit, season, cl):
    ok = ~np.isnan(ratio) & ~np.isnan(hit)
    ratio, hit, season, cl = ratio[ok], hit[ok], season[ok], cl[ok]
    edges = [round(0.5 + 0.05 * i, 2) for i in range(10)]
    bins, above = [], []
    for lo in edges:
        k = (ratio >= lo) & (ratio < lo + 0.05)
        d = ms(hit[k], cl[k]); d["bin"] = [lo, round(lo + 0.05, 2)]; bins.append(d)
        k = ratio >= lo
        d = ms(hit[k], cl[k]); d["from"] = lo; above.append(d)

    def derived(k):
        for lo in edges:
            kk = k & (ratio >= lo)
            if kk.sum() >= 30 and hit[kk].mean() <= 0.55:
                return lo
        return None
    allk = np.ones(len(ratio), bool)
    return {"n": int(len(ratio)), "bins": bins, "at_or_above": above, "derived": derived(allk),
            "by_season": {int(s): derived(season == s) for s in sorted(set(season.tolist()))},
            "others": {int(s): derived(season != s) for s in sorted(set(season.tolist()))},
            "share_flagged_0.9": round(float((ratio >= 0.9).mean()), 3)}


# ------------------------------------------------------------------ score
def score(scratch: Path):
    skill, kd, prev, cur, nomap = load(scratch)
    out = {"today": K.TODAY, "unmapped_skill_rows": nomap}
    best, bypos, allc, pairs, bench_best = pickups(skill, prev)
    cl = best[:, 0] * 100 + best[:, 1]
    g, real, season = best[:, 3], best[:, 4], best[:, 0]
    has = g > 0
    claim = CLAIM["skill"]
    mg = {"team_weeks": int(len(best)), "with_candidate": int(has.sum()),
          "curve_best": binned(g[has], real[has], cl[has]),
          "curve_held4": binned(g[has], best[has, 6], cl[has]),
          "line_0_3": line(g[has], real[has], cl[has], 0, 3), "line_held4_0_3": line(g[has], best[has, 6], cl[has], 0, 3),
          "drop_cost_3wk": ms(best[has, 7], cl[has]),
          "bar_cost0": bar_table(g, np.where(has, real, 0.0), season, cl, 0.5),
          "bar_claim": bar_table(g, np.where(has, real - claim, 0.0), season, cl, 0.5),
          "bar_claim_drop": bar_table(g, np.where(has, real - claim - best[:, 7], 0.0), season, cl, 0.5),
          "bar_held4_claim_drop": bar_table(g, np.where(has, 4 * best[:, 6] - claim - best[:, 7], 0.0), season, cl, 0.5)}
    mg["under_0.5"] = ms(real[has & (g < 0.5)], cl[has & (g < 0.5)])
    mg["0.5_to_1"] = ms(real[has & (g >= 0.5) & (g < 1)], cl[has & (g >= 0.5) & (g < 1)])
    mg["by_position"] = {}
    for i, pos in enumerate(("RB", "WR", "TE")):
        k = bypos[:, 4] == i
        c2 = bypos[k, 0] * 100 + bypos[k, 1]
        mg["by_position"][pos] = {"curve": binned(bypos[k, 2], bypos[k, 3], c2), "line_0_3": line(bypos[k, 2], bypos[k, 3], c2, 0, 3)}
    c3 = allc[:, 0] * 100 + allc[:, 1]
    mg["all_candidates"] = {"n": int(len(allc)), "curve": binned(allc[:, 2], allc[:, 3], c3), "line_0_3": line(allc[:, 2], allc[:, 3], c3, 0, 3)}
    out["min_gain"] = mg

    mv, two = kdef_moves(kd, prev, cur)
    fe, kk, ds = {}, {}, {}
    t12 = top12_pairs(kd)
    for pos in ("K", "DEF"):
        m = mv[pos]; c4 = m[:, 0] * 100 + m[:, 1]
        pk = m[:, 2] > 0
        mg["by_position"][pos] = {"curve": binned(m[pk, 2], m[pk, 3], c4[pk]), "line_0_3": line(m[pk, 2], m[pk, 3], c4[pk], 0, 3)}
        # Stage 5's stream bar again, cost = the claim
        ds[pos] = bar_table(m[:, 2], m[:, 3] - CLAIM[pos], m[:, 0], c4, 0.5, bars=K.BARS)
        ds[pos]["v_1.5"] = next(c for c in ds[pos]["curve"] if c["bar"] == 1.5)
        # free add v claim
        stream = m[:, 2] >= STREAM_GAIN
        both = stream & (m[:, 4] >= STREAM_GAIN)
        d = m[:, 2] - m[:, 4]
        fe[pos] = {"stream_team_weeks": int(stream.sum()), "second_also_clears": int(both.sum()),
                   "gap_curve": binned(d[both], (m[:, 3] - m[:, 5])[both], c4[both],
                                       bins=[(0, 0.25), (0.25, 0.5), (0.5, 1.0), (1.0, 1.5), (1.5, 2.0), (2.0, 99)]),
                   "gap_line": line(d[both], (m[:, 3] - m[:, 5])[both], c4[both], 0, 99)}
        for tag, p in (("p_main", P_LAND[pos]), ("p_1", 1.0)):
            claim_net = p * (m[:, 3] - CLAIM[pos])
            free_net = m[:, 5]
            # policy "claim when d > e": the bar_table form with g = d and net = claim - free, on rows both clear
            gg = np.where(both, d, -1.0)
            fe[pos][tag] = bar_table(gg + 1e-9, np.where(both, claim_net - free_net, 0.0), m[:, 0], c4, 0.5,
                                     units=int(stream.sum()))
        t = two[pos]
        kk[pos] = {"league_pairs": int(len(t))}
        if len(t):
            c5 = t[:, 0] * 100 + t[:, 1]
            kk[pos]["league_curve"] = binned(t[:, 2], t[:, 3], c5, bins=[(-99, -1), (-1, 0), (0, 0.5), (0.5, 1), (1, 2), (2, 99)])
            kk[pos]["sleeper_started_higher"] = round(float((t[:, 2] < 0).mean()), 3)
        tp = t12[pos]; c6 = tp[:, 0] * 100 + tp[:, 1]
        kk[pos]["top12_pairs"] = int(len(tp))
        kk[pos]["top12_curve"] = binned(tp[:, 2], tp[:, 3], c6, bins=[(0, 0.25), (0.25, 0.5), (0.5, 0.75), (0.75, 1), (1, 1.5), (1.5, 2), (2, 99)])
        kk[pos]["top12_line"] = line(tp[:, 2], tp[:, 3], c6, 0, 99)
        kk[pos]["top12_bar"] = bar_table(tp[:, 2], tp[:, 3], tp[:, 0], c6, 0.5)
    out["fa_edge"], out["kdef_keep"], out["def_stream_bar"] = fe, kk, ds

    # slot switch / swap cost / close: the bench v weakest-starter pairs
    cp = pairs[:, 0] * 100 + pairs[:, 1]
    gap, rgap = pairs[:, 2], pairs[:, 3]
    sw = {"pairs": int(len(pairs)),
          "curve": binned(gap, rgap, cp, bins=[(0, 0.25), (0.25, 0.5), (0.5, 0.75), (0.75, 1), (1, 1.5), (1.5, 2), (2, 3), (3, 99)]),
          "line_0_3": line(gap, rgap, cp, 0, 3), "line_0_6": line(gap, rgap, cp, 0, 6)}
    # a bar b on switching = these pairs' mirror: a switch gaining under b is skipped; what that gives up a team-week
    tw = len(set(zip(pairs[:, 0], pairs[:, 1]))) * 12
    for b in (0.25, 0.5, 0.75, 1.0):
        k = gap < b
        sw[f"skipped_under_{b}"] = {"pairs_a_team_week": round(float(k.sum() / tw), 3), "mean": round(float(rgap[k].mean()), 3),
                                    "se": round(boot(rgap[k], cp[k]), 3)}
    out["slot_switch"] = sw
    cb = bench_best[:, 0] * 100 + bench_best[:, 1]
    B = ms(bench_best[:, 3], cb)
    ln = sw["line_0_3"]
    miss, n_miss = Q_MISS
    miss_se = (miss * (1 - miss) / n_miss) ** 0.5
    sims = (RNG.normal(miss, miss_se, 4000) * RNG.normal(B["mean"], B["se"], 4000)) / np.maximum(RNG.normal(ln["b"], ln["b_se"], 4000), 0.05)
    out["swap_cost"] = {"best_bench_scored": B, "best_bench_projected": round(float(bench_best[:, 2].mean()), 3),
                        "slope": ln, "miss": miss, "miss_se": round(miss_se, 3),
                        "break_even_at_slope": round(miss * B["mean"] / ln["b"], 2),
                        "break_even_slope_1": round(miss * B["mean"], 2),
                        "range_p16_p84": [round(float(np.percentile(sims, 16)), 2), round(float(np.percentile(sims, 84)), 2)],
                        "by_miss": {str(q): round(q * B["mean"] / ln["b"], 2) for q in (0.1, 0.2, 0.3, 0.5)}}
    out["close"] = {"league": close_curve(pairs[:, 4], pairs[:, 5], pairs[:, 0], cp)}
    gc = generic_close(skill)
    out["close"]["generic"] = close_curve(gc[:, 2], gc[:, 3], gc[:, 0], gc[:, 0] * 100 + gc[:, 1])
    gcl = gc[:, 0] * 100 + gc[:, 1]
    sw["generic_pairs"] = int(len(gc))
    sw["generic_curve"] = binned(gc[:, 4], gc[:, 5], gcl, bins=[(0, 0.25), (0.25, 0.5), (0.5, 0.75), (0.75, 1), (1, 1.5), (1.5, 2), (2, 3)])
    sw["generic_line_0_3"] = line(gc[:, 4], gc[:, 5], gcl, 0, 3)
    k = gc[:, 4] < 0.5
    sw["generic_under_0.5"] = ms(gc[k, 5], gcl[k])
    for i, pos in enumerate(("RB", "WR", "TE")):
        kp = (bypos[:, 4] == i) & (bypos[:, 2] < 1.0)
        mg["by_position"][pos]["under_1"] = ms(bypos[kp, 3], (bypos[kp, 0] * 100 + bypos[kp, 1]))
    kp = (bypos[:, 4] >= 1) & (bypos[:, 2] < 1.0)
    mg["by_position"]["WR_TE_under_1"] = ms(bypos[kp, 3], (bypos[kp, 0] * 100 + bypos[kp, 1]))
    k = has & (g < 1.0)
    mg["under_1"] = ms(real[k], cl[k]); mg["under_1_held4"] = ms(best[k, 6], cl[k])
    k = has & (g < 0.5)
    mg["under_0.5_held4"] = ms(best[k, 6], cl[k])
    mg["by_season_under_1"] = {int(s): ms(real[has & (g < 1.0) & (season == s)], cl[has & (g < 1.0) & (season == s)]) for s in K.LEAGUE_SEASONS}
    (scratch / "stage7.json").write_text(json.dumps(out, indent=1))
    print("wrote", scratch / "stage7.json", "team-weeks", len(best), "pairs", len(pairs), "unmapped", nomap)


def record(scratch: Path):
    import protocol
    o = json.loads((scratch / "stage7.json").read_text())
    r = protocol.Registry(K.REG)
    slim = lambda b: {"best_all": b["best_all"], "loso": {s: v["bar"] for s, v in b["loso"].items()},   # noqa: E731
                      "nested": b["nested"], "curve": [[c["bar"], c["v_today"], c["se"]] for c in b["curve"]]}
    m = o["min_gain"]
    r.record("min_gain", "pickup_bar", {"verdict": "confirmed", "team_weeks": m["team_weeks"], "line_0_3": m["line_0_3"],
                                        **{k: slim(m[k]) for k in ("bar_cost0", "bar_claim", "bar_claim_drop", "bar_held4_claim_drop")}})
    r.record("min_gain", "by_position", {p: {"line_0_3": v.get("line_0_3"), "under_1": v.get("under_1")}
                                         for p, v in m["by_position"].items()})
    r.record("min_gain", "all_candidates", {"n": m["all_candidates"]["n"], "line_0_3": m["all_candidates"]["line_0_3"]})
    r.record("fa_edge", "free_vs_claim", {"verdict": "not derivable", **{p: {
        "stream_team_weeks": v["stream_team_weeks"], "second_also_clears": v["second_also_clears"],
        "p_main": slim(v["p_main"]), "p_1": slim(v["p_1"])} for p, v in o["fa_edge"].items()}})
    r.record("fa_edge", "def_stream_bar", {p: slim(v) for p, v in o["def_stream_bar"].items()})
    r.record("kdef_keep", "two_kdef", {"verdict": "not derivable on league pairs; diagnostic: level 0 to 0.5, 0.75+ loses",
                                       **{p: {"league_pairs": v["league_pairs"], "top12_line": v["top12_line"],
                                              "top12_bar": slim(v["top12_bar"])} for p, v in o["kdef_keep"].items()}})
    s = o["slot_switch"]
    r.record("slot_switch", "lineup_reshape", {"verdict": "costs points, a little", "pairs": s["pairs"],
                                               "skipped_under_0.5": s["skipped_under_0.5"], "generic_under_0.5": s["generic_under_0.5"],
                                               "generic_line_0_3": s["generic_line_0_3"], "line_0_3": s["line_0_3"]})
    r.record("swap_cost", "late_swap", {"verdict": "1.0 is under the derived range; cannot adopt (not replayed)", **o["swap_cost"],
                                        "break_even_generic_slope": round(o["swap_cost"]["miss"] * o["swap_cost"]["best_bench_scored"]["mean"]
                                                                          / s["generic_line_0_3"]["b"], 2)})
    c = o["close"]
    r.record("close", "close_ratio", {"verdict": "confirmed", **{k: {"derived": v["derived"], "by_season": v["by_season"],
                                                                   "others": v["others"], "at_or_above": [[a["from"], a["mean"], a["se"], a["n"]] for a in v["at_or_above"]]}
                                                               for k, v in c.items()}})
    print("recorded")
