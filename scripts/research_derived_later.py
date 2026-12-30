"""Derivation job 7, task 1 (29 Dec 2026): the later-week constants, read from data (offline; numpy).

    python scripts/research_derived_later.py delivery [--record]   # delivery.py's settings (idea later_delivery)
    python scripts/research_derived_later.py qbclip   [--record]   # model.QB_WEEK_CLIP (idea later_qb_clip)
    python scripts/research_derived_later.py neutral-build         # own_model's neutral game at every total (rows)
    python scripts/research_derived_later.py neutral  [--record]   # later_weeks.NEUTRAL_* (idea later_neutral)
    python scripts/research_derived_later.py coming   [--record]   # coming.P_BACK_AVAILABLE (idea coming_cut) + classed
    python scripts/research_derived_later.py summary               # the table of constants from the blocks written

Pre-registered in reports/registry/derive_later_clocks_20261229.jsonl (reports/derivation_protocol.md): today's
value is the control (scores exactly 0), the derived value is the nested walk-forward pick, the pooled optimum
(bootstrap interval) and the plateau centre are reported beside it. Nothing live is read or changed: the existing
fits are parametrised here (delivery.fit's arithmetic in numpy, checked against delivery.fit; research_qbros's rows;
later_weeks.neutral_row at another total), never by editing delivery.py, model.py or later_weeks.py. No arm refits
trees or boosted models (0 seeds). Without --record nothing is appended to the registry. Numbers go to
reports/derived_later_t1.json (one block per sub-command). Rows come from a scratch cache (--cache or
DERIVED_LATER_CACHE): research_delivery.py build with DELIVERY_CACHE there, research_qbros's rows saved as
qbros_rows.json.gz (see qb_rows()), and neutral-build's own file.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import math
import os
import statistics
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import delivery as DL  # noqa: E402
import later_weeks as LW  # noqa: E402
import pairwise as PW  # noqa: E402
import protocol as P  # noqa: E402
import stats as ST  # noqa: E402
from sources import CACHE, ROOT  # noqa: E402

REG = ROOT / "reports" / "registry" / "derive_later_clocks_20261229.jsonl"
OUT = ROOT / "reports" / "derived_later_t1.json"
SEASONS = tuple(range(P.FIRST_SCORED, P.CURRENT + 1))
NEXT = P.CURRENT + 1
POS = ("QB", "RB", "WR", "TE", "K", "DEF")
SKILL = ("RB", "WR", "TE")
BOOT = 300
SEED = 20261229
SOUND = {"later_delivery": "a player expected to play now misses games, loses his role or gets hurt in later weeks; "
                           "the settings decide which player-weeks teach that share and how cells borrow",
         "later_qb_clip": "a later week's opponent and game move a quarterback's level, within a band the data shows",
         "later_neutral": "an average game is a fact: the league's mean closing total"}


def log(*a):
    print(*a, flush=True)


def clean(o):
    if isinstance(o, dict):
        return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    if isinstance(o, (np.floating, float)):
        return None if math.isnan(float(o)) else round(float(o), 5)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, np.bool_):
        return bool(o)
    return o


def save(block: str, value) -> None:
    old = json.loads(OUT.read_text()) if OUT.exists() else {}
    old.setdefault("about", "Derivation job 7 task 1 (later weeks): scripts/research_derived_later.py; registry "
                            "reports/registry/derive_later_clocks_20261229.jsonl; season rule " + P.RULE +
                            "; 0 seeds (no arm refits trees or boosted models); nothing live changed.")
    old[block] = clean(value)
    OUT.write_text(json.dumps(old, indent=1) + "\n")


def record(args, idea: str, variant: str, result) -> None:
    if args.record:
        P.Registry(REG).record(idea, variant, clean(result))
        log(f"recorded {idea} / {variant}")


# ---------------------------------------------------------------------------
# Shared measures
# ---------------------------------------------------------------------------
def pd(ea, eb, cl) -> dict:
    """stats.paired_diff on absolute errors already taken (numpy): gain + = B better, SE clustered by cl."""
    n = len(ea)
    if not n:
        return {"n": 0}
    d = ea - eb
    d = np.where(np.abs(d) < 1e-9, 0.0, d)        # float noise from a different summation order is no difference
    mean = float(d.mean())
    _, inv = np.unique(cl, return_inverse=True)
    s = np.bincount(inv, weights=d - mean)
    G = len(s)
    if not d.any():
        mean, se = 0.0, 0.0
    elif G < ST.MIN_CLUSTERS:
        se = None
    else:
        se = math.sqrt(G / (G - 1) * float((s ** 2).sum())) / n
    a = float(ea.mean())
    return {"gain": mean, "se": se, "z": ST._z(mean, se), "n": int(n), "mae_a": a, "mae_b": float(eb.mean()),
            "pct": mean / a if a else None}


def per_season(ea, eb, cl, s, m=None) -> dict:
    out = {}
    for y in SEASONS:
        k = (s == y) if m is None else (m & (s == y))
        if k.any():
            out[y] = pd(ea[k], eb[k], cl[k])
    return out


def brief(per: dict) -> dict:
    """Pooled (seasons equal) and each season: % of MAE and z."""
    pl = P.pooled(per)
    return {"pooled": {"pct": None if pl["pct"] is None else round(100 * pl["pct"], 3), "z": pl["z"], "gain": pl["gain"],
                       "se": pl["se"], "n": pl["n"], "mae_today": pl["mae_a"], "mae_arm": pl["mae_b"]},
            "seasons": {y: {"pct": None if d.get("pct") is None else round(100 * d["pct"], 3), "z": P._z(d), "n": d["n"],
                            "mae_today": round(d["mae_a"], 4), "mae_arm": round(d["mae_b"], 4)} for y, d in per.items()}}


def subset(per: dict) -> dict:
    pl = P.pooled(per)
    return {"gain": pl["gain"], "se": pl["se"], "z": pl["z"], "n": pl["n"],
            "pct": None if pl["pct"] is None else round(100 * pl["pct"], 3)}


def verdict(idea: str, variant: str, per: dict, per_target: dict | None) -> dict:
    v = P.verdict(per, subset(per_target) if per_target else None, SOUND[idea],
                  registry_entry=P.Registry(REG).entry(idea, variant))
    keys = ("adopt", "path", "verdict", "reasons", "two_se", "small_win", "season_block", "guard", "season_guard",
            "wins_or_ties", "seasons_needed", "expected_realised", "realised_factor", "rule", "registry", "watch")
    out = {k: v[k] for k in keys}
    if v["registry"]:      # a diagnostic is never adoptable: what the rule alone would say is shown beside the refusal
        r = P.verdict(per, subset(per_target) if per_target else None, SOUND[idea])
        out["rule_alone"] = {k: r[k] for k in ("adopt", "path", "verdict", "reasons", "season_block", "expected_realised")}
    return out


def control_line(name: str, ea, cl, s) -> dict:
    per = per_season(ea, ea, cl, s)
    z = {y: (d["gain"], d["z"]) for y, d in per.items()}
    assert all(g == 0.0 and zz == 0.0 for g, zz in z.values()), z
    log(f"CONTROL {name}: today's against today's, every season gain 0.0 z 0.0 -> {z}")
    return {y: {"gain": g, "z": zz} for y, (g, zz) in z.items()}


def nested_picks(mae, key, today_i: int) -> dict:
    """mae [grid, season]; key(i): the tie-break sort key (nearest today's, then the lower). {season: grid index}:
    the first scored season reads today's; season Y the best mean MAE over the scored seasons before it; NEXT all."""
    picks = {SEASONS[0]: today_i}
    for j in range(1, len(SEASONS) + 1):
        obj = mae[:, :j].mean(1)
        best = [i for i in range(len(obj)) if obj[i] <= obj.min() + 1e-12]
        picks[SEASONS[j] if j < len(SEASONS) else NEXT] = min(best, key=key)
    return picks


def cluster_sums(E, cl, s):
    """Per season: (sums [grid, clusters], counts [clusters]) of the absolute errors, for the bootstrap."""
    out = []
    for y in SEASONS:
        k = s == y
        _, inv = np.unique(cl[k], return_inverse=True)
        G = inv.max() + 1
        out.append((np.vstack([np.bincount(inv, weights=e[k], minlength=G) for e in E]), np.bincount(inv, minlength=G)))
    return out


def boot_optimum(cs, rng) -> np.ndarray:
    """BOOT resamples of clusters within each season; the grid index with the best season-equal MAE each time."""
    pick = np.empty(BOOT, int)
    for b in range(BOOT):
        tot = 0.0
        for sums, cnt in cs:
            i = rng.integers(0, len(cnt), len(cnt))
            tot = tot + sums[:, i].sum(1) / cnt[i].sum()
        pick[b] = int(np.argmin(tot))
    return pick


def pooled_vs(E, cl, s, a: int, b: int, m=None) -> dict:
    return P.pooled(per_season(E[a], E[b], cl, s, m))


def plateau(E, cl, s, best: int) -> list[int]:
    """Grid indexes within 1 SE of the best (paired, seasons equal)."""
    keep = []
    for i in range(len(E)):
        if i == best:
            keep.append(i)
            continue
        pl = pooled_vs(E, cl, s, i, best)
        if pl["se"] is not None and pl["gain"] <= pl["se"]:
            keep.append(i)
    return keep


def curve(E, cl, s, grid, today_i: int, cells: dict | None = None, bounds=(), min_n: int = 300) -> dict:
    """The three readings of one 1-D constant. E [grid, rows] absolute errors with each grid value applied in every
    season; bounds: grid values that are the parameter's natural limit (an optimum there is not a grid edge)."""
    mae = np.array([[E[i][s == y].mean() for y in SEASONS] for i in range(len(grid))])
    key = lambda i: (abs(grid[i] - grid[today_i]), grid[i])     # noqa: E731
    picks = nested_picks(mae, key, today_i)
    pooled = mae.mean(1)
    best = min([i for i in range(len(grid)) if pooled[i] <= pooled.min() + 1e-12], key=key)
    bp = boot_optimum(cluster_sums(E, cl, s), np.random.default_rng(SEED))
    bv = np.array([grid[i] for i in bp])
    pla = plateau(E, cl, s, best)
    vs = pooled_vs(E, cl, s, today_i, best)
    out = {"today": grid[today_i], "grid": list(grid), "pooled_mae": [round(float(x), 5) for x in pooled],
           "per_season_mae": {y: [round(float(x), 5) for x in mae[:, j]] for j, y in enumerate(SEASONS)},
           "nested_picks": {y: grid[i] for y, i in picks.items()}, "nested_pick": grid[picks[NEXT]],
           "pooled_optimum": grid[best],
           "interval": [float(np.percentile(bv, 2.5)), float(np.percentile(bv, 97.5))],
           "boot_share_today": round(float((bp == today_i).mean()), 3),
           "plateau": [grid[i] for i in pla], "plateau_centre": float(statistics.median([grid[i] for i in pla])),
           "optimum_over_today": {"pct": None if vs["pct"] is None else round(100 * vs["pct"], 3), "z": vs["z"]},
           "edge": bool(best in (0, len(grid) - 1) and grid[best] not in bounds)}
    if cells:
        ct = {}
        for name, m in cells.items():
            n = int(m.sum())
            if n < min_n:
                ct[name] = {"n": n, "thin": True}
                continue
            cm = np.array([[E[i][m & (s == y)].mean() if (m & (s == y)).any() else np.nan for y in SEASONS]
                           for i in range(len(grid))])
            cp = np.nanmean(cm, 1)
            cb = min([i for i in range(len(grid)) if cp[i] <= cp.min() + 1e-12], key=key)
            pl = pooled_vs(E, cl, s, best, cb, m)
            ct[name] = {"n": n, "optimum": grid[cb], "z_over_pooled_optimum": pl["z"],
                        "split": bool(cb != best and pl["z"] is not None and pl["z"] > 2.0)}
        out["cells"] = ct
        out["cells_split"] = [k for k, v in ct.items() if v.get("split")]
    return out, picks


def pick_right(group, origin, num_a, num_b, act, s, close: float = PW.CLOSE) -> dict:
    """pairwise.hit_rate's count (a pair of the same group whose numbers differ; a hit when the higher number
    scored more, half when the scores tie; close = numbers within `close`) for two arms on the same rows, in numpy.
    Difference on close pairs with a bootstrap SE over origin weeks."""
    order = np.argsort(group, kind="stable")
    g = group[order]
    cut = np.flatnonzero(np.diff(g)) + 1
    starts, ends = np.r_[0, cut], np.r_[cut, len(g)]
    tri, rows = {}, []
    for a, b in zip(starts, ends):
        n = b - a
        if n < 2:
            continue
        if n not in tri:
            tri[n] = np.triu_indices(n, 1)
        i, j = tri[n]
        ix = order[a:b]
        dy = act[ix][i] - act[ix][j]
        rec = [origin[ix[0]], s[ix[0]]]
        for num in (num_a, num_b):
            dn = num[ix][i] - num[ix][j]
            ok = dn != 0
            h = np.where(dy == 0, 0.5, ((dn > 0) == (dy > 0)).astype(float))
            c = ok & (np.abs(dn) <= close)
            rec += [int(ok.sum()), float(h[ok].sum()), int(c.sum()), float(h[c].sum())]
        rows.append(rec)
    R = np.array(rows, float)
    if not len(R):
        return {"pairs": 0}

    def rate(M):
        t = M.sum(0)
        return [t[2], t[3] / t[2] if t[2] else None, t[4], t[5] / t[4] if t[4] else None,
                t[7] / t[6] if t[6] else None, t[8], t[9] / t[8] if t[8] else None]
    full = rate(R)
    og, inv = np.unique(R[:, 0], return_inverse=True)
    S = np.vstack([np.bincount(inv, weights=R[:, k], minlength=len(og)) for k in range(2, 10)]).T
    rng = np.random.default_rng(SEED)
    d = []
    for _ in range(BOOT):
        t = S[rng.integers(0, len(og), len(og))].sum(0)
        if t[2] and t[6]:
            d.append(t[7] / t[6] - t[3] / t[2])
    se = float(np.std(d, ddof=1)) if len(d) > 1 else None
    diff = None if full[3] is None or full[6] is None else full[6] - full[3]
    out = {"pairs": int(full[0]), "hit_today": full[1], "hit_arm": full[4], "close_pairs_today": int(full[2]),
           "close_pairs_arm": int(full[5]), "close_hit_today": full[3], "close_hit_arm": full[6],
           "close_diff_points": None if diff is None else round(100 * diff, 3),
           "close_diff_se_points": None if se is None else round(100 * se, 3),
           "close_diff_z": None if not se or diff is None else round(diff / se, 2), "seasons": {}}
    for y in SEASONS:
        r = rate(R[R[:, 1] == y])
        if r[3] is not None and r[6] is not None:
            out["seasons"][y] = {"close_hit_today": round(r[3], 4), "close_hit_arm": round(r[6], 4),
                                 "diff_points": round(100 * (r[6] - r[3]), 3), "close_pairs": int(r[2])}
    return out


def check_pick_right():
    """pick_right against scripts/pairwise.py on a synthetic board."""
    rng = np.random.default_rng(1)
    n = 400
    g = rng.integers(0, 12, n)
    num = np.round(rng.normal(10, 4, n), 1)
    act = np.round(rng.normal(10, 6, n), 0)
    ref = PW.hit_rate(list(zip(g.tolist(), num.tolist(), act.tolist())))
    got = pick_right(g, g, num, num, act, np.full(n, SEASONS[0]))
    assert got["pairs"] == ref["pairs"] and abs(got["hit_today"] - ref["hit"]) < 1e-12, (got, ref)
    assert got["close_pairs_today"] == ref["close_pairs"] and abs(got["close_hit_today"] - ref["close_hit"]) < 1e-12


# ---------------------------------------------------------------------------
# 1. later_delivery
# ---------------------------------------------------------------------------
TODAY_DL = {"PRIOR": DL.PRIOR, "SNAP_RB": DL.STARTER_SNAP["RB"], "SNAP_WR": DL.STARTER_SNAP["WR"],
            "SNAP_TE": DL.STARTER_SNAP["TE"], "RETURN_GAMES": DL.RETURN_GAMES, "MIN_LEVEL": DL.MIN_LEVEL,
            "MIN_P_PLAY": DL.MIN_P_PLAY, "FLATTEN": DL.HORIZONS[-1]}
GRIDS_DL = {"PRIOR": [0.0, 100.0, 300.0, 1000.0, 2000.0, 3000.0, 5000.0, 10000.0, 30000.0, 100000.0, 1e9],
            "SNAP_RB": [round(0.20 + 0.05 * i, 2) for i in range(17)],
            "SNAP_WR": [round(0.30 + 0.05 * i, 2) for i in range(15)],
            "SNAP_TE": [round(0.30 + 0.05 * i, 2) for i in range(15)],
            "RETURN_GAMES": [0, 1, 2, 3, 4, 5, 6, 8, 10, 12, 16],
            "MIN_LEVEL": [0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 8.0, 10.0, 12.0, 15.0, 20.0],
            "MIN_P_PLAY": [0.0, 0.25, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95],
            "FLATTEN": list(range(1, 16))}
# natural limits of each setting (an optimum there is not a grid edge): no prior / all prior, nobody or everybody a
# starter (snap share 1.0), never or always a returner (16 = every week left), no floor, 15 = the frame's last horizon
BOUNDS_DL = {"PRIOR": (0.0, 1e9), "SNAP_RB": (1.0,), "SNAP_WR": (1.0,), "SNAP_TE": (1.0,), "RETURN_GAMES": (0, 16),
             "MIN_LEVEL": (0.0,), "MIN_P_PLAY": (0.0,), "FLATTEN": (1, 15)}
SERVED_SETTINGS = ("MIN_LEVEL", "MIN_P_PLAY", "FLATTEN")     # the only ones delivery.delivery()'s number reads
HM = 17
ABSENT = ("Out", "Doubtful", "IR")


class Frame:
    """research_delivery's rows as flat arrays, one per (origin row, week ahead 0 .. to Week 17)."""

    def __init__(self, rs: list[dict]):
        gsb = {}
        for r in rs:
            if r.get("back") == 1.0:
                for j, w in enumerate(r["weeks"][:16]):
                    k = (r["s"], r["key"], w)
                    gsb[k] = min(gsb.get(k, 99), j + 1)
        rank = defaultdict(list)
        for i, r in enumerate(rs):
            rank[(r["s"], r["w0"], r["pos"])].append((-r["L"], i))
        top = np.zeros(len(rs), bool)
        for (_, _, pos), v in rank.items():
            for _, i in sorted(v)[:24 if pos in ("RB", "WR") else 12]:
                top[i] = True
        c, cl = defaultdict(list), {}
        for i, r in enumerate(rs):
            pos, L = r["pos"], r["L"]
            if pos in SKILL:
                later = LW.later_value(r.get("N"), r["neutral"], L)
                nxt = r["N"] if r.get("N") is not None else LW.later_value(None, r["neutral"], L)
            else:
                nxt = later = L
            st = r.get("state") or {}
            listed = r.get("listed")
            absent = bool(listed in ABSENT or st.get("status") in ABSENT or r.get("placed"))
            pp = r.get("p_play")
            try:
                snap = float(r.get("snap4"))
            except (TypeError, ValueError):
                snap = float("nan")
            for j, w in enumerate(r["weeks"]):
                h = w - r["w0"]
                c["rid"].append(i); c["s"].append(r["s"]); c["w0"].append(r["w0"]); c["h"].append(h); c["w"].append(w)
                c["pos"].append(POS.index(pos)); c["L"].append(L)
                c["pub"].append(L if h == 0 else nxt if h == 1 else later)
                c["act"].append(r["act"][j]); c["absent"].append(absent)
                c["pp"].append(1.0 if pp is None else pp); c["quest"].append(listed == "Questionable")
                c["snap"].append(snap); c["qbs"].append(r.get("qb_start") == 1.0 or r.get("qb_start") is True)
                c["gsb"].append(gsb.get((r["s"], r["key"], r["w0"]), 99)); c["top"].append(bool(top[i]))
                c["cl"].append(cl.setdefault((r["s"], w, r["team"]), len(cl)))
                c["ts"].append(cl.setdefault((r["s"], 0, r["team"]), len(cl)))
        for k, v in c.items():
            setattr(self, k, np.array(v, bool if k in ("absent", "quest", "qbs", "top") else
                                      float if k in ("L", "pub", "act", "pp", "snap") else int))
        self.n_rows = len(rs)
        self.elig = (self.L >= DL.MIN_LEVEL) & ~self.absent & (self.pp >= DL.MIN_P_PLAY)   # TODAY's population
        self.T = self.elig & (self.s >= P.FIRST_SCORED) & (self.h >= 1)

    def state(self, st: dict):
        thr = np.full(len(self.s), np.nan)
        for p in SKILL:
            thr[self.pos == POS.index(p)] = st["SNAP_" + p]
        with np.errstate(invalid="ignore"):
            start = np.where(self.pos == 0, self.qbs, np.where(self.pos >= 4, True, self.snap >= thr))
        ret = self.gsb <= st["RETURN_GAMES"]
        return np.where(ret, 3, np.where(self.quest, 2, np.where(start, 0, 1)))

    def fit(self, st: dict, before: int, state=None):
        """delivery.fit's arithmetic: (pooled [h], position [pos, h], cell [pos, h, state]) on the settings'
        population of the seasons before `before`; horizons past the flatten horizon read its value."""
        H = int(st["FLATTEN"])
        state = self.state(st) if state is None else state
        m = ((self.L >= st["MIN_LEVEL"]) & ~self.absent & (self.pp >= st["MIN_P_PLAY"]) & (self.h >= 1) & (self.h <= H)
             & (self.s < before))
        idx = (self.pos[m] * HM + self.h[m]) * 4 + state[m]
        A = np.bincount(idx, weights=self.act[m], minlength=6 * HM * 4).reshape(6, HM, 4)
        B = np.bincount(idx, weights=self.pub[m], minlength=6 * HM * 4).reshape(6, HM, 4)
        pr = float(st["PRIOR"])
        with np.errstate(invalid="ignore", divide="ignore"):
            a, b = A.sum((0, 2)), B.sum((0, 2))
            pooled = np.where(b > 0, a / b, 1.0)
            a, b = A.sum(2), B.sum(2)
            dpos = np.where(b + pr > 0, (a + pr * pooled[None, :]) / (b + pr), pooled[None, :])
            cell = np.where(B + pr > 0, (A + pr * dpos[:, :, None]) / (B + pr), dpos[:, :, None])
        return pooled, dpos, cell, state, H

    def factors(self, by_season: dict, kind: str = "cell"):
        """Each scored season's factor per cell from the table fitted on the seasons before it. kind "cell": his
        position, horizon and state (research cells, delivery.cell); "served": delivery.delivery()'s number, the
        pooled horizon factor for QB/RB/WR/TE/K, a DEF 1.0."""
        f = np.ones(len(self.s))
        for y in SEASONS:
            pooled, _, cell, state, H = self.fit(by_season[y], y)
            k = (self.s == y) & (self.h >= 1)
            hh = np.minimum(self.h[k], H)
            f[k] = cell[self.pos[k], hh, state[k]] if kind == "cell" else np.where(self.pos[k] == 5, 1.0, pooled[hh])
        return f


def check_fit(F: Frame, rs: list[dict]):
    """Frame.fit against delivery.fit (the live arithmetic) under today's settings, horizons 1-5, one season."""
    pooled, dpos, cell, state, _ = F.fit(TODAY_DL, 2024)
    m = F.elig & (F.h >= 1) & (F.h <= 5)
    agg = defaultdict(lambda: [0.0, 0.0])
    for s, p, h, st, pub, act in zip(F.s[m], F.pos[m], F.h[m], state[m], F.pub[m], F.act[m]):
        a = agg[(int(s), POS[p], int(h), DL.STATES[st])]
        a[0] += float(pub)
        a[1] += float(act)
    t = DL.fit([(k[0], k[1], k[2], k[3], v[0], v[1]) for k, v in agg.items()], 2024)
    for h in DL.HORIZONS:
        assert abs(t["pooled"][h] - pooled[h]) < 1e-9
        for pi, p in enumerate(POS):
            assert abs(t[p][h]["all"] - dpos[pi, h]) < 1e-9
            for si, stn in enumerate(DL.STATES):
                assert abs(t[p][h][stn] - cell[pi, h, si]) < 1e-9, (p, h, stn)
    log("CHECK Frame.fit equals delivery.fit (today's settings, table before 2024)")


def dl_errors(F: Frame, f, objective: str):
    """(absolute errors, clusters, seasons) of the delivered values pub x f. "weekly": one per later player-week of
    today's population, clustered by team-game; "ros": one per origin row, the sum of his later weeks to Week 17,
    clustered by team-season."""
    T = F.T
    if objective == "weekly":
        return np.abs(F.pub * f - F.act)[T], F.cl[T], F.s[T]
    rid = F.rid[T]
    sv = np.bincount(rid, weights=(F.pub * f)[T], minlength=F.n_rows)
    return np.abs(sv - F.rsum)[F.rhave], F.rts[F.rhave], F.rs[F.rhave]


def dl_measures(F: Frame, fa, fb, idea_variant=None, with_pairs: bool = True, objective: str = "weekly") -> dict:
    """Arm b against arm a (factors per cell) on today's population: weekly MAE (zeros included), the
    rest-of-season sum, each with starters; scored / delivered by horizon; pick-right on close pairs. The verdict
    is on `objective`."""
    T = F.T
    out, pers = {}, {}
    for ob, top in (("weekly", F.top[T]), ("ros", F.rtop[F.rhave])):
        ea, cl, s = dl_errors(F, fa, ob)
        eb = dl_errors(F, fb, ob)[0]
        pers[ob] = (per_season(ea, eb, cl, s), per_season(ea, eb, cl, s, top))
        out["weekly" if ob == "weekly" else "ros_sum"] = brief(pers[ob][0])
        out["starters" if ob == "weekly" else "ros_sum_starters"] = brief(pers[ob][1])
    if idea_variant:
        out["verdict_on"] = objective
        out["verdict"] = verdict(*idea_variant, *pers[objective])
    band = np.minimum(F.h[T], 6)
    out["scored_over_delivered"] = {("+%d" % h if h < 6 else "+6 on"): {
        "today": round(float(F.act[T][band == h].sum() / (F.pub * fa)[T][band == h].sum()), 4),
        "arm": round(float(F.act[T][band == h].sum() / (F.pub * fb)[T][band == h].sum()), 4),
        "n": int((band == h).sum())} for h in range(1, 7)}
    out["scored_over_delivered"]["all"] = {"today": round(float(F.act[T].sum() / (F.pub * fa)[T].sum()), 4),
                                           "arm": round(float(F.act[T].sum() / (F.pub * fb)[T].sum()), 4)}
    if with_pairs:
        grp = ((F.s[T] * 100 + F.w0[T]) * 10 + F.pos[T]) * 100 + F.w[T]
        out["pick_right"] = pick_right(grp, F.s[T] * 100 + F.w0[T], (F.pub * fa)[T], (F.pub * fb)[T], F.act[T], F.s[T])
    return out


DL_RUNS = (("cell", "weekly", "joint_nested_delivered"), ("served", "weekly", "served_pooled_factor"),
           ("served", "ros", "served_ros_sum_objective"))


def run_delivery(args):
    cache = Path(args.cache)
    rs = json.loads(gzip.decompress((cache / "research_delivery_rows.json.gz").read_bytes()))
    F = Frame(rs)
    check_fit(F, rs)
    check_pick_right()
    T = F.T
    F.rsum = np.bincount(F.rid[T], weights=F.act[T], minlength=F.n_rows)
    F.rhave = np.bincount(F.rid[T], minlength=F.n_rows) > 0
    F.rs, F.rts, F.rtop = np.zeros(F.n_rows, int), np.zeros(F.n_rows, int), np.zeros(F.n_rows, bool)
    rpos, rw0 = np.zeros(F.n_rows, int), np.zeros(F.n_rows, int)
    F.rs[F.rid], F.rts[F.rid], F.rtop[F.rid], rpos[F.rid], rw0[F.rid] = F.s, F.ts, F.top, F.pos, F.w0
    today_all = {y: dict(TODAY_DL) for y in SEASONS}
    out = {"rows": len(rs), "player_weeks_scored": int(T.sum()), "origin_rows_scored": int(F.rhave.sum()), "seeds": 0,
           "frame": "research_delivery.py's rows (own_model's mean level; RB/WR/TE later weeks later_weeks.later_value "
                    "on own_model's next week and neutral game), today's population (chance 0.5+, level 3+, not "
                    "absence-priced), weeks w0+1 .. 17, zeros for missed games included",
           "starters": int((T & F.top).sum())}
    wk = lambda a: a[T]                 # noqa: E731
    ro = lambda a: a[F.rhave]           # noqa: E731
    cells = {"weekly": {**{"pos " + p: wk(F.pos) == i for i, p in enumerate(POS)}, "next week": wk(F.h) == 1,
                        "later": wk(F.h) >= 2, "origin weeks 1-6": wk(F.w0) <= 6,
                        "origin weeks 7-12": (wk(F.w0) >= 7) & (wk(F.w0) <= 12), "origin weeks 13-17": wk(F.w0) >= 13,
                        "starters": wk(F.top), "rest": ~wk(F.top)},
             "ros": {**{"pos " + p: ro(rpos) == i for i, p in enumerate(POS)}, "origin weeks 1-6": ro(rw0) <= 6,
                     "origin weeks 7-12": (ro(rw0) >= 7) & (ro(rw0) <= 12), "origin weeks 13-17": ro(rw0) >= 13,
                     "starters": ro(F.rtop), "rest": ~ro(F.rtop)}}
    res = {}
    for kind, objective, variant in DL_RUNS:
        f0 = F.factors(today_all, kind)
        e0, cl, s = dl_errors(F, f0, objective)
        ctl = control_line(f"later_delivery ({variant})", e0, cl, s)
        const, picks = {}, {}
        for name, grid in GRIDS_DL.items():
            if kind == "served" and name not in SERVED_SETTINGS:
                continue
            E = [dl_errors(F, F.factors({y: dict(TODAY_DL, **{name: g}) for y in SEASONS}, kind), objective)[0]
                 for g in grid]
            ti = grid.index(TODAY_DL[name])
            assert np.allclose(E[ti], e0, atol=1e-9)
            const[name], picks[name] = curve(E, cl, s, grid, ti, cells[objective], BOUNDS_DL.get(name, ()))
            c = const[name]
            # this setting alone at its nested picks, the others at today's
            fa = F.factors({y: dict(TODAY_DL, **{name: grid[picks[name][y]]}) for y in SEASONS}, kind)
            alone = dl_measures(F, f0, fa, with_pairs=False)
            c["alone"] = {k: alone[k] for k in ("weekly", "starters", "ros_sum", "ros_sum_starters")}
            key = "weekly" if objective == "weekly" else "ros_sum"
            log(f"{variant} {name}: today {c['today']} nested {c['nested_picks']} pooled optimum {c['pooled_optimum']} "
                f"interval {c['interval']} plateau centre {c['plateau_centre']} edge {c['edge']} "
                f"alone {alone[key]['pooled']['pct']}% z {alone[key]['pooled']['z']} split {c['cells_split']}")
        joint = {y: dict(TODAY_DL, **{n: GRIDS_DL[n][picks[n][y]] for n in picks}) for y in SEASONS}
        m = dl_measures(F, f0, F.factors(joint, kind), ("later_delivery", variant), objective=objective)
        res[variant] = {"kind": kind, "objective": objective, "control": ctl, "constants": const,
                        "joint_settings_by_season": joint,
                        "proposed_2027": {n: GRIDS_DL[n][picks[n][NEXT]] for n in picks}, "joint": m}
        log(f"{variant} JOINT: weekly {m['weekly']['pooled']} starters {m['starters']['pooled']}\n  ros {m['ros_sum']['pooled']}"
            f" ros starters {m['ros_sum_starters']['pooled']}\n  verdict on {objective}: {m['verdict']['verdict']} "
            f"({m['verdict']['path']}) reasons {m['verdict']['reasons']} rule alone {m['verdict'].get('rule_alone')}")
        log("  weekly seasons", {y: (d["pct"], d["z"]) for y, d in m["weekly"]["seasons"].items()})
        log("  ros seasons", {y: (d["pct"], d["z"]) for y, d in m["ros_sum"]["seasons"].items()})
        log("  scored/delivered", m["scored_over_delivered"])
        log("  pick-right", {k: v for k, v in m["pick_right"].items() if k != "seasons"})
    # the hard-coded table (fitted on every season) against the point-in-time refit, today's settings
    f0 = F.factors(today_all, "cell")
    k = F.h >= 1
    hh = np.minimum(F.h, DL.HORIZONS[-1])
    st0 = F.state(TODAY_DL)
    ft = np.ones(len(F.s))
    ft[k] = [DL.cell(POS[p], int(h), DL.STATES[x]) for p, h, x in zip(F.pos[k], hh[k], st0[k])]
    served = dl_measures(F, f0, ft, with_pairs=False)
    log("today_table_as_served", served["weekly"]["pooled"], served["ros_sum"]["pooled"])
    prim = res["joint_nested_delivered"]
    out.update(primary=prim, served=res["served_pooled_factor"], served_ros=res["served_ros_sum_objective"],
               today_table_as_served=served)
    v = prim["joint"]["verdict"]
    adopt = bool(v["adopt"])
    conflict = prim["joint"]["ros_sum"]["pooled"]["z"] is not None and prim["joint"]["ros_sum"]["pooled"]["z"] < P.SOUND_Z
    out["objective_conflict"] = None if not conflict else (
        "The registered objective (weekly MAE, zeros included) and the rest-of-season sum disagree: the joint arm's "
        "weekly MAE is better but its rest-of-season sum's MAE is worse beyond noise and scored / delivered moves away "
        "from 1.0. Weekly MAE rewards a factor under the mean (missed weeks are zeros), and the served factor is a "
        "factor on the MEAN read by sums (value, drop cost, bids, trades). The verdict below is the registered one; "
        "the values are NOT recommended for a switch-on until the owner or chief of staff settles which measure "
        "decides (the diagnostic served_ros_sum_objective shows the picks on the sum).")
    derived = {}
    for n, c in prim["constants"].items():
        same = c["nested_pick"] == c["today"]
        sv, sr = res["served_pooled_factor"]["constants"].get(n), res["served_ros_sum_objective"]["constants"].get(n)
        derived[n] = {"today": c["today"], "nested_pick": c["nested_pick"], "pooled_optimum": c["pooled_optimum"],
                      "interval": c["interval"], "plateau_centre": c["plateau_centre"], "edge": c["edge"],
                      "cells_split": c["cells_split"],
                      "served_weekly_pick": None if not sv else sv["nested_pick"],
                      "served_ros_sum_pick": None if not sr else {"nested_pick": sr["nested_pick"],
                                                                  "pooled_optimum": sr["pooled_optimum"],
                                                                  "interval": sr["interval"],
                                                                  "plateau_centre": sr["plateau_centre"], "edge": sr["edge"]},
                      "derived": c["nested_pick"] if adopt else c["today"],
                      "status": ("MEASURED-STANDS" if same else "DERIVED on the registered objective (wire OFF)"
                                 + ("; see objective_conflict" if conflict and n in SERVED_SETTINGS else "")) if adopt else
                                ("MEASURED-STANDS" if same else "NOT-ADOPTED: the joint arm fails the sound path; today's stays"),
                      "reads": ("delivery.TABLE['pooled'] (the served later-week factor: ros.weekly, value, playoff_avg, "
                                "drop cost, bids, trades) and the research cells; a stored table (delivery.TABLE), "
                                "not a Blend input" if n in SERVED_SETTINGS else
                                "research cells only (delivery.cell, the position and state rows of TABLE): no served "
                                "number reads it (delivery.delivery() serves TABLE['pooled']); not a Blend input")}
    out["derived"] = derived
    save("later_delivery", out)
    short = lambda m: {"weekly": m["weekly"], "starters": m["starters"]["pooled"], "ros_sum": m["ros_sum"],    # noqa: E731
                       "ros_sum_starters": m["ros_sum_starters"]["pooled"], "scored_over_delivered": m["scored_over_delivered"],
                       "pick_right": {k: x for k, x in m["pick_right"].items() if k != "seasons"}}
    cons = lambda r: {n: {k: c[k] for k in ("today", "nested_pick", "nested_picks", "pooled_optimum", "interval",   # noqa: E731
                                            "plateau_centre", "edge", "cells_split")} for n, c in r["constants"].items()}
    record(args, "later_delivery", "joint_nested_delivered",
           {**short(prim["joint"]), "verdict": v, "proposed_2027": prim["proposed_2027"], "seeds": 0,
            "control": "0 in every season", "objective_conflict": out["objective_conflict"],
            "detail": "reports/derived_later_t1.json later_delivery.primary"})
    record(args, "later_delivery", "each_setting_alone",
           {n: {**{k: c[k] for k in ("today", "nested_pick", "pooled_optimum", "interval", "plateau_centre", "edge",
                                     "cells_split")},
                "weekly": c["alone"]["weekly"]["pooled"], "starters": c["alone"]["starters"]["pooled"],
                "ros_sum": c["alone"]["ros_sum"]["pooled"]} for n, c in prim["constants"].items()})
    record(args, "later_delivery", "today_table_as_served",
           {"weekly": served["weekly"], "starters": served["starters"]["pooled"], "ros_sum": served["ros_sum"]["pooled"],
            "note": "delivery.TABLE (fitted on every season, look-ahead) against the point-in-time refit, today's settings"})
    for variant in ("served_pooled_factor", "served_ros_sum_objective"):
        r = res[variant]
        record(args, "later_delivery", variant,
               {**short(r["joint"]), "verdict_on": r["joint"]["verdict_on"], "verdict": r["joint"]["verdict"],
                "proposed_2027": r["proposed_2027"], "constants": cons(r)})


# ---------------------------------------------------------------------------
# 2. later_qb_clip
# ---------------------------------------------------------------------------
def qb_rows(cache: Path) -> list[dict]:
    """research_qbros.run()'s rows (flat, ratio_raw, actual, cluster). Saved once by running research_qbros.run
    with its score() wrapped to dump the rows and its OUT pointed at the scratch cache (no report is rewritten)."""
    p = cache / "qbros_rows.json.gz"
    if not p.exists():
        import research_qbros as RQ
        RQ.OUT = cache / "qbros_out.json"
        orig = RQ.score

        def sc(rs):
            p.write_bytes(gzip.compress(json.dumps(rs, default=str).encode()))
            return orig(rs)
        RQ.score = sc
        RQ.run()
    return json.loads(gzip.decompress(p.read_bytes()))


def run_qbclip(args):
    import model as M
    rs = qb_rows(Path(args.cache))
    check_pick_right()
    s = np.array([r["s"] for r in rs])
    flat = np.array([r["flat"] for r in rs], float)
    act = np.array([r["actual"] for r in rs], float)
    ratio = np.where(flat > 0, np.array([r["ratio_raw"] for r in rs], float) / np.where(flat > 0, flat, 1.0), 1.0)
    cmap = {}
    cl = np.array([cmap.setdefault(r["cluster"], len(cmap)) for r in rs])
    h = np.array([r["h"] for r in rs])
    w0 = np.array([r["w0"] for r in rs])
    w = np.array([r["w"] for r in rs])
    los = [round(0.30 + 0.05 * i, 2) for i in range(15)]
    his = [round(1.00 + 0.05 * i, 2) for i in range(41)]
    grid = [(lo, hi) for lo in los for hi in his] + [(0.0, 1e9)]            # the last one: no clip
    E = [np.abs(flat * np.clip(ratio, lo, hi) - act) for lo, hi in grid]
    today = tuple(M.QB_WEEK_CLIP)
    ti = grid.index(today)
    assert np.allclose(E[ti], np.abs(np.array([r["ratio"] for r in rs]) - act), atol=1e-9)
    ctl = control_line("later_qb_clip", E[ti], cl, s)
    mae = np.array([[e[s == y].mean() for y in SEASONS] for e in E])
    key = lambda i: (math.hypot(grid[i][0] - today[0], min(grid[i][1], 9) - today[1]), grid[i])   # noqa: E731
    picks = nested_picks(mae, key, ti)
    pooled = mae.mean(1)
    best = min([i for i in range(len(grid)) if pooled[i] <= pooled.min() + 1e-12], key=key)
    bp = boot_optimum(cluster_sums(E, cl, s), np.random.default_rng(SEED))
    blo, bhi = np.array([grid[i][0] for i in bp]), np.array([min(grid[i][1], 9.0) for i in bp])
    pla = plateau(E, cl, s, best)
    # refine at half the step around the pooled optimum
    blo0, bhi0 = grid[best] if best != len(grid) - 1 else (0.5, 2.0)
    fine = [(round(blo0 + 0.025 * i, 3), round(bhi0 + 0.025 * j, 3)) for i in range(-4, 5) for j in range(-4, 5)
            if blo0 + 0.025 * i <= 1.0 and bhi0 + 0.025 * j >= 1.0]
    fm = [float(np.mean([np.abs(flat * np.clip(ratio, lo, hi) - act)[s == y].mean() for y in SEASONS])) for lo, hi in fine]
    arm = np.empty(len(rs))
    for y in SEASONS:
        arm[s == y] = E[picks[y]][s == y]
    binds = (ratio < today[0]) | (ratio > today[1])
    per, pt = per_season(E[ti], arm, cl, s), per_season(E[ti], arm, cl, s, binds)
    v = verdict("later_qb_clip", "nested_clip_mae", per, pt)
    num_arm = np.empty(len(rs))
    for y in SEASONS:
        lo, hi = grid[picks[y]]
        num_arm[s == y] = (flat * np.clip(ratio, lo, hi))[s == y]
    grp = (s * 100 + w0) * 100 + w
    pr = pick_right(grp, s * 100 + w0, flat * np.clip(ratio, *today), num_arm, act, s)
    cells = {"next week": h == 1, "weeks +2..+5": h >= 2, "origin weeks 1-6": w0 <= 6,
             "origin weeks 7-12": (w0 >= 7) & (w0 <= 12), "origin weeks 13-17": w0 >= 13, "clip binds today": binds}
    ct = {}
    for name, m in cells.items():
        cp = np.array([np.mean([e[m & (s == y)].mean() for y in SEASONS if (m & (s == y)).any()]) for e in E])
        cb = min([i for i in range(len(grid)) if cp[i] <= cp.min() + 1e-12], key=key)
        pl = pooled_vs(E, cl, s, best, cb, m)
        ct[name] = {"n": int(m.sum()), "optimum": grid[cb], "z_over_pooled_optimum": pl["z"],
                    "split": bool(m.sum() >= 300 and cb != best and pl["z"] is not None and pl["z"] > 2.0)}
    vs = pooled_vs(E, cl, s, ti, best)
    half = np.abs(np.array([r["ratio_half"] for r in rs], float) - act)
    flat_e = np.abs(flat - act)
    lab = lambda g: "no clip" if g[1] > 100 else [g[0], g[1]]       # noqa: E731
    same = grid[picks[NEXT]] == today
    out = {"rows": len(rs), "seeds": 0, "today": list(today), "control": ctl,
           "frame": "research_qbros.py's rows: every expected starter, origin weeks of 2021-26, weeks w0+1 .. w0+5, "
                    "level = own_model's walk-forward projection at w0, graded on the weeks he started (2021-26 only: "
                    "the frame builds no season before 2021, so the wide QB window adds nothing here)",
           "grid": {"lo": los, "hi": his, "also": "no clip; lo = hi = 1 is flat; extended past the registered "
                    "0.50-1.00 / 1.00-2.00 to 0.30 / 3.00"},
           "nested_picks": {y: lab(grid[i]) for y, i in picks.items()}, "nested_pick": lab(grid[picks[NEXT]]),
           "pooled_optimum": lab(grid[best]), "pooled_optimum_mae": round(float(pooled[best]), 5),
           "today_mae": round(float(pooled[ti]), 5), "flat_mae": round(float(pooled[grid.index((1.0, 1.0))]), 5),
           "no_clip_mae": round(float(pooled[-1]), 5),
           "refined_half_step": {"optimum": list(fine[int(np.argmin(fm))]), "mae": round(min(fm), 5)},
           "interval": {"lo": [float(np.percentile(blo, 2.5)), float(np.percentile(blo, 97.5))],
                        "hi": [float(np.percentile(bhi, 2.5)), float(np.percentile(bhi, 97.5))]},
           "boot_share_today": round(float((bp == ti).mean()), 3),
           "plateau": {"points": len(pla), "of": len(grid), "lo_range": [min(grid[i][0] for i in pla), max(grid[i][0] for i in pla)],
                       "hi_range": [min(grid[i][1] for i in pla), min(max(grid[i][1] for i in pla), 9.0)],
                       "today_inside": ti in pla},
           "plateau_centre": [float(statistics.median([grid[i][0] for i in pla])),
                              float(statistics.median([min(grid[i][1], 9.0) for i in pla]))],
           "optimum_over_today": {"pct": None if vs["pct"] is None else round(100 * vs["pct"], 3), "z": vs["z"]},
           "edge": bool(grid[best][0] == los[0] or grid[best][1] == his[-1]),
           "lo_profile_at_today_hi": {lo: round(float(pooled[grid.index((lo, today[1]))]), 5) for lo in los},
           "hi_profile_at_today_lo": {hi: round(float(pooled[grid.index((today[0], hi))]), 5) for hi in his},
           "cells": ct, "cells_split": [k for k, x in ct.items() if x["split"]],
           "clip_binds_today": {"rows": int(binds.sum()), "of": len(rs),
                                "ratio_percentiles_1_5_50_95_99": [round(float(np.percentile(ratio, q)), 3)
                                                                   for q in (1, 5, 50, 95, 99)],
                                "note": "the component ratio rarely leaves today's band on this frame (later weeks run "
                                        "on neutral lines), so every band wider than the ratio's range scores the same"},
           "per_season": brief(per)["seasons"], "pooled": brief(per)["pooled"],
           "targeted": {"rows": "ratio outside today's 0.75-1.30", **brief(pt)}, "pick_right": pr, "verdict": v,
           "expected_realised": v["expected_realised"],
           "half_power": brief(per_season(E[ti], half, cl, s)),
           "today_over_flat": brief(per_season(flat_e, E[ti], cl, s)),
           "derived": list(grid[picks[NEXT]]) if (v["adopt"] and grid[picks[NEXT]][1] < 100) else list(today),
           "status": ("MEASURED-STANDS" if same else "DERIVED (wire OFF)") if v["adopt"] else
                     ("MEASURED-STANDS" if same else "NOT-ADOPTED: the nested pick fails the sound path; today's stays"),
           "reads": "model.qb_weekly: a QB's weeks after next (players[].ros.weekly, value, playoff_avg, Future lineups, "
                    "waivers and trades through Ctx.ros_live); not a Blend input, no stored field"}
    save("later_qb_clip", out)
    log(json.dumps(clean({k: out[k] for k in ("today", "nested_picks", "pooled_optimum", "refined_half_step", "interval",
                                               "plateau", "plateau_centre", "optimum_over_today", "edge", "pooled",
                                               "per_season", "targeted", "cells", "verdict", "status", "derived")}), indent=1))
    log("pick-right", {k: x for k, x in pr.items() if k != "seasons"})
    log("half_power", out["half_power"]["pooled"], "today over flat", out["today_over_flat"]["pooled"])
    record(args, "later_qb_clip", "nested_clip_mae",
           {k: out[k] for k in ("today", "nested_picks", "nested_pick", "pooled_optimum", "interval", "plateau_centre",
                                "pooled", "per_season", "targeted", "verdict", "status", "derived")}
           | {"pick_right": {k: x for k, x in pr.items() if k != "seasons"}, "seeds": 0, "control": "0 in every season"})
    record(args, "later_qb_clip", "half_power", out["half_power"])


# ---------------------------------------------------------------------------
# 3. later_neutral
# ---------------------------------------------------------------------------
T_GRID = [40.0, 41.0, 42.0, 43.0, 44.0, 45.0, 46.0, 47.0, 48.0, 49.0, 50.0]


def schedule_totals() -> dict:
    """{season: [(week, closing total)]} for regular-season games (nflverse games.csv in the cache)."""
    out = defaultdict(list)
    with open(CACHE / "games.csv") as f:
        for r in csv.DictReader(f):
            if r.get("game_type") != "REG":
                continue
            try:
                out[int(r["season"])].append((int(r["week"]), float(r["total_line"])))
            except (TypeError, ValueError):
                pass
    return out


def walk_total(tot: dict, season: int) -> float:
    """The mean closing total of every regular-season game of the seasons from 2020 before `season`."""
    x = [t for y in range(P.FIRST_SEASON, season) for _, t in tot.get(y, ())]
    return statistics.mean(x) if x else LW.NEUTRAL_TOTAL


def trailing_total(tot: dict, season: int, week: int) -> float:
    x = [t for _, t in tot.get(season - 1, ())] + [t for w, t in tot.get(season, ()) if w < week]
    return statistics.mean(x) if x else LW.NEUTRAL_TOTAL


def neutral_row_at(row: dict, total: float) -> dict:
    """later_weeks.neutral_row with the neutral game's total (and implied = total / 2) as an argument. The row's
    `total` is stored as total - 44 (matrix.week_rows' centring, not the neutral game), so it reads total - 44."""
    imp = total / 2.0
    r = dict(row)
    imp0, li0 = LW._num(row.get("implied")), LW._num(row.get("li"))
    week_avg = imp0 / math.exp(li0) if imp0 is not None and imp0 >= 5 and li0 is not None else LW.NEUTRAL_IMPLIED
    r.update(implied=imp, opp_implied=total - imp, spread=0.0, total=total - 44.0, li=math.log(imp / week_avg),
             opp_allowed=1.0)
    snap4 = LW._num(row.get("snap4"))
    if snap4 is not None:
        r["snap_x_imp"] = snap4 * imp
    for n in LW.IMP_SCALED:
        v = LW._num(row.get(n))
        if v is not None:
            r[n] = v * imp / imp0 if imp0 else v
    return r


def neutral_build(args):
    """research_delivery.build() once more, with own_model's neutral game also predicted at every grid total, the
    walk-forward league mean and the trailing mean (the fits are own_model's ridge / median fits: no trees)."""
    cache = Path(args.cache)
    os.environ["DELIVERY_CACHE"] = str(cache)
    import own_model as OM
    import research_delivery as RD
    tot = schedule_totals()
    pending, alts = [], []
    orig_nr, orig_p2 = LW.neutral_row, RD.predict2

    def nr(row):
        s, w = int(row["season"]), int(row["week"])
        pending.append((row, [*T_GRID, walk_total(tot, s), trailing_total(tot, s, w)]))
        return orig_nr(row)

    def p2(D, m, X, rows_i, pos):
        if not pending:
            return orig_p2(D, m, X, rows_i, pos)
        row, totals = pending.pop()
        extra = np.array([OM.vector(neutral_row_at(row, t), m["names"]) for t in totals], float)
        med, mean = orig_p2(D, m, np.vstack([X, extra]), [rows_i[0]] * (len(X) + len(extra)), pos)
        n = len(X)
        alts.append([int(row["season"]), int(row["week"]), totals[-2], totals[-1]] + [float(x) for x in mean[n:]])
        return med[:n], mean[:n]

    class _LW:
        def __getattr__(self, k):
            return nr if k == "neutral_row" else getattr(LW, k)
    RD.LW, RD.predict2 = _LW(), p2
    rs = RD.build()
    skill = [r for r in rs if r["pos"] in SKILL]
    assert len(skill) == len(alts), (len(skill), len(alts))
    i44 = T_GRID.index(44.0)
    for r, a in zip(skill, alts):
        assert (r["s"], r["w0"]) == (a[0], a[1])
        assert abs(a[4 + i44] - r["neutral"]) < 1e-9, "the wrapper at 44 must equal later_weeks.neutral_row"
        r["alt"] = {"walk_total": a[2], "trail_total": a[3], "grid": a[4:4 + len(T_GRID)], "walk": a[-2], "trail": a[-1]}
    (cache / "neutral_rows.json.gz").write_bytes(gzip.compress(json.dumps(skill).encode(), 6))
    log(f"{len(skill)} RB/WR/TE rows with neutral games at {len(T_GRID)} totals -> {cache / 'neutral_rows.json.gz'}")


READERS = [
    {"reader": "later_weeks.neutral_row <- matrix.py live rows (own_models.predict / mean_for on the neutral row)",
     "serves": "own_model's neutral game: half of the Base's own later value (later_weeks.base_own_value), which is 30% "
               "of an RB's or WR's weeks after next (DERIVED_R1_FLAT, mean and median), and half of every RB/WR/TE week "
               "after next when a position falls back to own_model",
     "scored_here": True},
    {"reader": "fs_live.neutral (lines 510-524: neutral_row, g_total, t_g_implied, t_g_opp_implied, t_g_li, om_k_imp2)",
     "serves": "the Blend's neutral game: half of every RB/WR/TE week after next the board serves (70% of it at RB/WR "
               "under the lean, all of it at TE). A Blend SCORING input (the neutral row's line columns); no stored "
               "field and no FIELDS_VERSION change, the exports are not refitted",
     "scored_here": False},
    {"reader": "K, DEF and team volume for a week with no posted line",
     "serves": "replaced by the later-week line estimate (data/line_estimate_switch.json, all three readers on; owner, "
               "26 Dec 2026: \"Def, k and volume on\"): they no longer read the neutral game. The literal 44 / 22 "
               "fall-backs left in matrix.py, kdef.py and qb_proj.py ((total or 44)) are separate literals for a "
               "missing line, not NEUTRAL_TOTAL",
     "scored_here": False}]


def run_neutral(args):
    cache = Path(args.cache)
    tot = schedule_totals()
    fact = {y: {"games": len(tot[y]), "mean_total": round(statistics.mean(t for _, t in tot[y]), 3)}
            for y in range(P.FIRST_SEASON, P.CURRENT + 1)}
    walk = {}
    for y in list(SEASONS) + [NEXT]:
        x = [t for yy in range(P.FIRST_SEASON, y) for _, t in tot[yy]]
        walk[y] = {"total": round(statistics.mean(x), 3), "se": round(statistics.stdev(x) / math.sqrt(len(x)), 3),
                   "implied": round(statistics.mean(x) / 2, 3), "games": len(x),
                   "trailing_one_season": round(statistics.mean(t for _, t in tot[y - 1]), 3)}
    diff = walk[NEXT]["total"] - LW.NEUTRAL_TOTAL
    log("FACT mean closing total by season", {y: d["mean_total"] for y, d in fact.items()})
    log("FACT walk-forward value", {y: (d["total"], d["se"]) for y, d in walk.items()}, f"2027 minus today's {diff:+.2f}")
    # weather default fact (as-played outdoor games in the schedule file)
    wx = defaultdict(lambda: ([], []))
    with open(CACHE / "games.csv") as f:
        for r in csv.DictReader(f):
            if r.get("game_type") == "REG" and r.get("roof") == "outdoors":
                for k, j in (("wind", 0), ("temp", 1)):
                    try:
                        wx[int(r["season"])][j].append(float(r[k]))
                    except (TypeError, ValueError):
                        pass
    import game_wx
    wfact = {}
    for y in list(SEASONS) + [NEXT]:
        wi = [v for yy in range(P.FIRST_SEASON, y) for v in wx[yy][0]]
        te = [v for yy in range(P.FIRST_SEASON, y) for v in wx[yy][1]]
        wfact[y] = {"wind_mph": round(statistics.mean(wi), 2), "temp_f": round(statistics.mean(te), 1), "games": len(wi)}
    wd = {"default": {"wind": game_wx.DEFAULT["wind"], "temp_f": game_wx.DEFAULT["temp_f"]}, "walk_forward": wfact,
          "by_season": {y: {"wind_mph": round(statistics.mean(wx[y][0]), 2) if wx[y][0] else None,
                            "temp_f": round(statistics.mean(wx[y][1]), 1) if wx[y][1] else None, "games": len(wx[y][0])}
                        for y in range(P.FIRST_SEASON, P.CURRENT + 1)},
          "difference_2027": {"wind_mph": round(wfact[NEXT]["wind_mph"] - game_wx.DEFAULT["wind"], 2),
                              "temp_f": round(wfact[NEXT]["temp_f"] - game_wx.DEFAULT["temp_f"], 1)}}
    wd["verdict"] = ("MEASURED-STANDS as a fact check: within the registered 1 mph / 5 F, so no MAE run is owed; the "
                     "default is read only for a game with no weather at all (source 'default', wind_missing)"
                     if abs(wd["difference_2027"]["wind_mph"]) <= 1 and abs(wd["difference_2027"]["temp_f"]) <= 5
                     else "differs by more than 1 mph or 5 F: an MAE run is owed")
    wd["source"] = "as-played wind and temp of outdoor regular-season games in nflverse games.csv (2022 and 2026 have holes)"
    out = {"today": {"NEUTRAL_TOTAL": LW.NEUTRAL_TOTAL, "NEUTRAL_IMPLIED": LW.NEUTRAL_IMPLIED}, "seeds": 0,
           "fact_by_season": fact, "walk_forward": walk, "difference_2027": round(diff, 3), "readers": READERS,
           "weather_default_fact": wd}
    p = cache / "neutral_rows.json.gz"
    res = None
    if abs(diff) < 0.5:
        out["status"] = "MEASURED-STANDS (confirmed fact: under 0.5 points from today's; no MAE run owed)"
    elif p.exists():
        rs = json.loads(gzip.decompress(p.read_bytes()))
        res = neutral_score(rs)
        out.update(res)
    record_w = {"default": wd["default"], "walk_forward_2027": wfact[NEXT], "difference_2027": wd["difference_2027"],
                "verdict": wd["verdict"]}
    if res:
        v = res["own_model_reader"]["verdict"]
        out["blend_reader"] = {
            "status": "NOT-RUN",
            "reason": "the Blend's point-in-time frame (scripts/dev/blendrecheck/frame.py) refits the export at every "
                      "origin (234 train_blend fits, boosted trees) and no saved per-origin exports exist in the cache; "
                      "the registration scores no arm that refits trees (0 seeds). It needs a fresh registration with "
                      "refits=True (3 seeds, protocol.DEFAULT_SEEDS), then fs_live.neutral scored at the derived total"}
        out["derived"] = {"NEUTRAL_TOTAL": LW.NEUTRAL_TOTAL, "NEUTRAL_IMPLIED": LW.NEUTRAL_IMPLIED,
                          "fact_2027": {"NEUTRAL_TOTAL": walk[NEXT]["total"], "NEUTRAL_IMPLIED": walk[NEXT]["implied"]}}
        out["status"] = ("FACT DERIVED (" + str(walk[NEXT]["total"]) + " / " + str(walk[NEXT]["implied"]) + "), NOT "
                         "PROPOSED FOR WIRING YET: own_model's reader " + v["verdict"] + " (" + str(v["path"]) + "); the "
                         "Blend's reader, most of the served number, is NOT-RUN. Today's 44 / 22 stays until it is scored")
        out["wiring_note"] = ("later_weeks.neutral_row writes total=0.0 (total - 44, the matrix's centring) by hand: a "
                              "derived total needs total = NEUTRAL_TOTAL - 44 there and in fs_live.neutral")
        out["reads"] = "see readers: own_model's and the Blend's neutral game (RB/WR/TE weeks after next); a Blend scoring input"
    save("later_neutral", out)
    record(args, "later_neutral", "walk_forward_league_mean",
           {"fact_by_season": {y: d["mean_total"] for y, d in fact.items()},
            "walk_forward": {y: [d["total"], d["se"]] for y, d in walk.items()}, "difference_2027": round(diff, 3),
            "own_model_reader": None if not res else {k: res["own_model_reader"][k] for k in
                                                      ("pooled", "per_season", "targeted", "verdict", "pick_right_close")},
            "blend_reader": (out.get("blend_reader") or {}).get("status"), "status": out.get("status"), "seeds": 0,
            "control": "0 in every season"})
    if res:
        record(args, "later_neutral", "trailing_one_season", res["trailing_one_season"])
    record(args, "later_neutral", "weather_default_fact", record_w)


def neutral_score(rs: list[dict]) -> dict:
    """own_model's later value (0.5 x next week or the level + 0.5 x its neutral game) on research_delivery's rows:
    weeks after next to Week 17, the weeks he played, mean basis; today's 44 against the walk-forward league mean."""
    c, cl = defaultdict(list), {}
    rank = defaultdict(list)
    for i, r in enumerate(rs):
        rank[(r["s"], r["w0"], r["pos"])].append((-r["L"], i))
    top = set()
    for (_, _, pos), v in rank.items():
        top.update(i for _, i in sorted(v)[:24 if pos in ("RB", "WR") else 12])
    for i, r in enumerate(rs):
        if r["s"] < P.FIRST_SCORED:
            continue
        a = r["alt"]
        first = r["N"] if r.get("N") is not None else r["L"]
        vals = [LW.later_value(first, x, r["L"]) for x in [r["neutral"], a["walk"], a["trail"], *a["grid"]]]
        for j, w in enumerate(r["weeks"]):
            if w - r["w0"] < 2 or not r["played"][j]:
                continue
            c["s"].append(r["s"]); c["w0"].append(r["w0"]); c["w"].append(w); c["pos"].append(POS.index(r["pos"]))
            c["act"].append(r["act"][j]); c["top"].append(i in top); c["v"].append(vals)
            c["cl"].append(cl.setdefault((r["s"], w, r["team"]), len(cl)))
    s, w0, w, pos = (np.array(c[k]) for k in ("s", "w0", "w", "pos"))
    act, topm, clu, V = np.array(c["act"], float), np.array(c["top"], bool), np.array(c["cl"]), np.array(c["v"], float)
    e0, ew, et = (np.abs(V[:, k] - act) for k in range(3))
    E = [np.abs(V[:, 3 + k] - act) for k in range(len(T_GRID))]
    ti = T_GRID.index(LW.NEUTRAL_TOTAL)
    assert np.allclose(E[ti], e0, atol=1e-9)
    ctl = control_line("later_neutral (own_model's reader)", e0, clu, s)
    cells = {**{"pos " + p: pos == POS.index(p) for p in SKILL}, "starters": topm, "rest": ~topm,
             "origin weeks 1-6": w0 <= 6, "origin weeks 7-12": (w0 >= 7) & (w0 <= 12), "origin weeks 13-17": w0 >= 13}
    cv, _ = curve(E, clu, s, T_GRID, ti, cells)
    per, pt = per_season(e0, ew, clu, s), per_season(e0, ew, clu, s, topm)
    v = verdict("later_neutral", "walk_forward_league_mean", per, pt)
    grp = ((s * 100 + w0) * 10 + pos) * 100 + w
    pr = pick_right(grp, s * 100 + w0, V[:, 0], V[:, 1], act, s)
    pert = per_season(e0, et, clu, s)
    out = {"own_model_reader": {
        "frame": "research_delivery.py's RB/WR/TE rows rebuilt with own_model's neutral game at every total "
                 "(neutral-build): later value = 0.5 x next week (the level on a bye) + 0.5 x neutral game, mean basis, "
                 "weeks after next to Week 17, graded on the weeks he played; today's lean and NEXT_WEIGHT untouched",
        "graded_weeks": int(len(s)), "control": ctl, "pooled": brief(per)["pooled"], "per_season": brief(per)["seasons"],
        "targeted": {"rows": "starters (top 24 RB/WR, top 12 TE by level at the origin)", **brief(pt)},
        "by_position": {p: brief(per_season(e0, ew, clu, s, pos == POS.index(p)))["pooled"] for p in SKILL},
        "pick_right": pr, "pick_right_close": {k: x for k, x in pr.items() if k != "seasons"}, "verdict": v,
        "expected_realised": v["expected_realised"],
        "fixed_total_curve": cv,
        "note": "the walk-forward mean is the registered arm (a fact); the fixed-total curve shows which total the MAE "
                "itself would pick (nested pick, pooled optimum, plateau), reported beside it"},
        "trailing_one_season": {"arm": "mean closing total of the season before Y and of season Y's weeks before the "
                                       "origin", **brief(pert),
                                "over_walk_forward": brief(per_season(ew, et, clu, s))["pooled"]}}
    o = out["own_model_reader"]
    log("NEUTRAL own_model reader: pooled", o["pooled"], "seasons", {y: (d["pct"], d["z"]) for y, d in o["per_season"].items()})
    log("  starters", o["targeted"]["pooled"], "by position", o["by_position"], "verdict", v["verdict"], v["path"], v["reasons"])
    log("  pick-right", o["pick_right_close"])
    log("  fixed-total curve: nested", cv["nested_picks"], "pooled optimum", cv["pooled_optimum"], "interval", cv["interval"],
        "plateau", cv["plateau"], "centre", cv["plateau_centre"], "edge", cv["edge"], "split", cv["cells_split"])
    log("  trailing one season", out["trailing_one_season"]["pooled"], "over walk", out["trailing_one_season"]["over_walk_forward"])
    return out


# ---------------------------------------------------------------------------
# 4. coming_cut and the classed constants
# ---------------------------------------------------------------------------
def run_coming(args):
    import coming
    import future
    out = {"today": coming.P_BACK_AVAILABLE, "status": "ALREADY-DERIVED (MEASURED-STANDS), NOT-RUN here",
           "reason": "the registration scores coming_cut only if reports/constants_status.md still lists it NOT-DONE; "
                     "row 24 lists coming.P_BACK_AVAILABLE as MEASURED-STANDS from reports/availability_cuts.md (23 Dec "
                     "2026): derived 0.50, bootstrap interval 0.45 to 0.55, 0.45 to 0.55 by season, 0.50 for 2026; "
                     "'Derived equals today's; nothing to wire'. Cited, not redone",
           "derived": coming.P_BACK_AVAILABLE, "nested_pick": 0.5, "interval": [0.45, 0.55],
           "report": "reports/availability_cuts.md",
           "reads": "Coming weeks' have / need counts and DropCost's later weeks; no served projection moves (no MAE or "
                    "pick-right applies); not a Blend input"}
    classed = {
        "future.LAST_WEEK": {"value": future.LAST_WEEK, "class": "league rule",
                             "why": "the fantasy season ends with the Week 17 final (playoffs Weeks 15-17)"},
        "coming.PLAYOFF_WEEKS": {"value": list(coming.PLAYOFF_WEEKS), "class": "league rule",
                                 "why": "playoffs are Weeks 15-17, top 6, reseeded (CLAUDE.md League)"},
        "future.CLOSE": {"value": future.CLOSE, "class": "earlier job (MEASURED-STANDS)",
                         "why": "reports/constants_status.md row 7: CLOSE 0.9 (future, suggestions), R2 derived 0.905"},
        "coming.SURE_OUT": {"value": coming.SURE_OUT, "class": "earlier job (MOOT)",
                            "why": "reports/constants_status.md row 24, reports/research_out_now.md (27 Dec 2026, job 1): "
                                   "no chance between 0 and 0.109 is ever served, so the cut decides nothing"}}
    save("coming_cut", out)
    save("classed", classed)
    record(args, "coming_cut", "calibrated_half",
           {"status": out["status"], "reason": out["reason"], "derived": 0.5, "interval": [0.45, 0.55],
            "report": "reports/availability_cuts.md"})
    log(json.dumps(out, indent=1))


def run_summary(args):
    """The table of constants (today, derived, verdict) and what was not run, from the blocks already written."""
    d = json.loads(OUT.read_text())
    dl, qb, ne, co = d["later_delivery"], d["later_qb_clip"], d["later_neutral"], d["coming_cut"]
    j = dl["primary"]["joint"]
    rows = [{"constant": "delivery." + n, "today": c["today"], "nested_pick": c["nested_pick"],
             "pooled_optimum": c["pooled_optimum"], "interval": c["interval"], "plateau_centre": c["plateau_centre"],
             "derived": c["derived"], "status": c["status"], "served": n in SERVED_SETTINGS} for n, c in dl["derived"].items()]
    rows.append({"constant": "model.QB_WEEK_CLIP", "today": qb["today"], "nested_pick": qb["nested_pick"],
                 "pooled_optimum": qb["pooled_optimum"], "interval": qb["interval"], "plateau_centre": qb["plateau_centre"],
                 "derived": qb["derived"], "status": qb["status"], "served": True})
    rows.append({"constant": "later_weeks.NEUTRAL_TOTAL / NEUTRAL_IMPLIED", "today": [LW.NEUTRAL_TOTAL, LW.NEUTRAL_IMPLIED],
                 "nested_pick": [ne["walk_forward"][str(NEXT)]["total"], ne["walk_forward"][str(NEXT)]["implied"]],
                 "pooled_optimum": ne["own_model_reader"]["fixed_total_curve"]["pooled_optimum"],
                 "interval": ne["own_model_reader"]["fixed_total_curve"]["interval"],
                 "plateau_centre": ne["own_model_reader"]["fixed_total_curve"]["plateau_centre"],
                 "derived": [LW.NEUTRAL_TOTAL, LW.NEUTRAL_IMPLIED], "status": ne["status"], "served": True})
    rows.append({"constant": "game_wx.DEFAULT wind / temp", "today": [8.0, 55.0],
                 "nested_pick": [ne["weather_default_fact"]["walk_forward"][str(NEXT)]["wind_mph"],
                                 ne["weather_default_fact"]["walk_forward"][str(NEXT)]["temp_f"]],
                 "derived": [8.0, 55.0], "status": ne["weather_default_fact"]["verdict"], "served": False})
    rows.append({"constant": "coming.P_BACK_AVAILABLE", "today": co["today"], "nested_pick": co["nested_pick"],
                 "interval": co["interval"], "derived": co["derived"], "status": co["status"], "served": False})
    out = {"constants": rows,
           "later_delivery": {"verdict": j["verdict"]["verdict"], "path": j["verdict"]["path"], "guard": j["verdict"]["guard"],
                              "weekly": j["weekly"]["pooled"], "starters": j["starters"]["pooled"],
                              "ros_sum": j["ros_sum"]["pooled"], "scored_over_delivered": j["scored_over_delivered"]["all"],
                              "pick_right_close_points": [j["pick_right"]["close_diff_points"], j["pick_right"]["close_diff_z"]],
                              "expected_realised": j["verdict"]["expected_realised"],
                              "objective_conflict": dl["objective_conflict"]},
           "later_qb_clip": {"verdict": qb["verdict"]["verdict"], "reasons": qb["verdict"]["reasons"], "pooled": qb["pooled"],
                             "pick_right_close_points": [qb["pick_right"]["close_diff_points"], qb["pick_right"]["close_diff_z"]],
                             "clip_binds_today": qb["clip_binds_today"]["rows"]},
           "later_neutral": {"fact_2027": ne["walk_forward"][str(NEXT)], "own_model_reader": ne["own_model_reader"]["pooled"],
                             "starters": ne["own_model_reader"]["targeted"]["pooled"],
                             "verdict": ne["own_model_reader"]["verdict"]["verdict"],
                             "reasons": ne["own_model_reader"]["verdict"]["reasons"]},
           "not_run": [
               {"what": "later_neutral / walk_forward_league_mean, the Blend's reader (fs_live.neutral)",
                "reason": ne["blend_reader"]["reason"]},
               {"what": "coming_cut / calibrated_half", "reason": co["reason"]},
               {"what": "later_qb_clip on seasons before 2021 (the wide QB window)",
                "reason": "research_qbros's frame builds 2021-26 only; old seasons could only add pooled precision"}],
           "variants_run": ["later_delivery: joint_nested_delivered (primary), each_setting_alone, today_table_as_served, "
                            "served_pooled_factor and served_ros_sum_objective (both registered by this task before "
                            "their scores)", "later_qb_clip: nested_clip_mae (primary), half_power",
                            "later_neutral: walk_forward_league_mean (primary; own_model's reader and the fact table), "
                            "trailing_one_season, weather_default_fact", "coming_cut: calibrated_half (cited, not re-scored)"],
           "seeds": 0, "controls": "today's against today's scores exactly 0 (gain 0.0, z 0.0) in every season, every idea"}
    save("summary", out)
    for r in rows:
        log(f"{r['constant']}: today {r['today']} | nested {r.get('nested_pick')} | pooled opt {r.get('pooled_optimum')} "
            f"{r.get('interval')} | plateau {r.get('plateau_centre')} | derived {r['derived']} | {r['status']}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("delivery", "qbclip", "neutral-build", "neutral", "coming", "summary"))
    ap.add_argument("--cache", default=os.environ.get("DERIVED_LATER_CACHE") or str(CACHE))
    ap.add_argument("--record", action="store_true", help="append the results to the registry")
    args = ap.parse_args()
    {"delivery": run_delivery, "qbclip": run_qbclip, "neutral-build": neutral_build, "neutral": run_neutral,
     "coming": run_coming, "summary": run_summary}[args.cmd](args)


if __name__ == "__main__":
    main()
