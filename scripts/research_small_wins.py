"""Which adoption bar gives the best model over time? (owner, 2 Dec 2026: "incorporate the wins").
Offline; numpy. Reads only the per-season results the reports already hold; fits no model.

    python scripts/research_small_wins.py        # writes reports/research_small_wins.json

1. Pool: every one-change variant with per-season paired gains on identical rows that a
   reports/*.json still records (challenger evidence, the own-model experiment harness, the
   dated research rounds, the matrix-era challengers). A remove-a-group challenger is read
   with its sign flipped: "add the group" (these are the changes that were adopted).
2. Forward replay: at the end of season s a bar sees seasons 2021..s only; what it adopts is
   scored on season s+1.
3. Multiple testing: the z distribution against the null, realised next-season gain by z
   bucket, and an empirical-Bayes prior over the true gain (null spike + two exponential sides).
Gains are in % of the position's error. Summing them over changes is an approximation.
"""
from __future__ import annotations

import json
import math
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
REP = ROOT / "reports"
OUT = REP / "research_small_wins.json"
YEARS = [2021, 2022, 2023, 2024, 2025, 2026]
POS = ("QB", "RB", "WR", "TE", "K", "DEF")
SKIP = re.compile(r"control|final|greedy|wired|^_|\bown\b|own_split|sleeper|^board|^comp", re.I)
REMOVAL = re.compile(r"^-|remove", re.I)
TIE_SE = 1.0   # protocol.TIE_SE: a season within 1 SE of zero is a tie
BIG_Z = 3.0    # a family with a member above this over six seasons "has a big winner"


def _load(name):
    try:
        return json.loads((REP / f"{name}.json").read_text())
    except Exception:
        return None


def seasons_of(e: dict):
    """{year: (pct, se_pct)} from any of the shapes the reports use; None when absent."""
    if not isinstance(e, dict):
        return None
    out = {}
    s = e.get("seasons") if isinstance(e.get("seasons"), dict) else e.get("per_season")
    if isinstance(s, dict) and s and all(isinstance(v, dict) for v in s.values()):
        for y, v in s.items():
            pct, z, g, se, ma = (v.get(k) for k in ("pct", "z", "gain", "se", "mae_a"))
            if g is not None and se and ma:
                out[int(y)] = (100 * g / ma, 100 * se / ma)
            elif g is not None and se and pct is not None and abs(g) >= 0.002:
                out[int(y)] = (100 * pct, 100 * se * abs(pct / g))
            elif pct is not None and z is not None:
                out[int(y)] = (100 * pct, abs(100 * pct / z) if abs(z) >= 0.2 and abs(pct) >= 0.0003 else None)
    elif isinstance(e.get("season_pct"), dict) and isinstance(e.get("season_z"), dict):
        for y, pct in e["season_pct"].items():
            z = e["season_z"].get(y)
            if pct is None or z is None:
                continue
            out[int(y)] = (100 * pct, abs(100 * pct / z) if abs(z) >= 0.2 and abs(pct) >= 0.0003 else None)
    out = {y: v for y, v in out.items() if y in YEARS and v[0] is not None}
    if len(out) < 6 or all(abs(v[0]) < 1e-9 for v in out.values()):
        return None
    known = [v[1] for v in out.values() if v[1]]
    if len(known) < 3:
        return None
    med = float(np.median(known))  # a season whose SE the rounding hides takes the variant's median
    return {y: (v[0], v[1] or med) for y, v in out.items()}


def family(name: str) -> str:
    n = re.split(r"[:(|]", name.strip().lstrip("+- "))[0].strip()
    return (re.split(r"[ _]", n)[0] or n).lower()


def harvest():
    pool, seen = [], set()

    def add(src, name, pos, e, kind="add", flip=False, era="own"):
        if pos not in POS or SKIP.search(name):
            return
        s = seasons_of(e)
        if not s:
            return
        if flip:
            s = {y: (-g, se) for y, (g, se) in s.items()}
        sig = (pos, tuple(round(s[y][0], 2) for y in YEARS))
        if sig in seen:  # the same test recorded twice
            return
        seen.add(sig)
        pool.append({"id": f"{src}|{pos}|{name}", "src": src, "name": name, "pos": pos, "kind": kind, "era": era,
                     "fam": f"{src}/{family(name)}/{pos}", "g": [s[y][0] for y in YEARS], "se": [s[y][1] for y in YEARS]})

    def by_pos(src, name, d, **kw):
        if not isinstance(d, dict):
            return
        d = d.get("positions", d.get("score", d))
        if isinstance(d.get("verdict"), dict):
            d = d["verdict"].get("positions", {})
        for pos, e in d.items():
            rem = bool(REMOVAL.search(name))
            add(src, name, pos, e, kind="adopted (removal flipped)" if rem else kw.get("kind", "add"),
                flip=rem, era=kw.get("era", "own"))

    ev = _load("challenger_evidence") or {}
    for cid, e in (ev.get("comparisons") or {}).items():
        pos, name = cid.split("|", 1)
        rem = name.startswith("-")
        kind = "adopted (removal flipped)" if rem else "add" if name.startswith("+") else "setting"
        add("challengers", name, pos, e, kind=kind, flip=rem)
    for src in ("own_model_exp", "own_model_exp2", "experiments_latest", "research_2026_11_29", "research_2026_11_30",
                "research_2026_12_01", "research_rb_2026_12"):
        for name, d in (_load(src) or {}).items():
            by_pos(src, name, d)
    for name, d in ((_load("research_k_2026_12") or {}).get("tests") or {}).items():
        by_pos("research_k_2026_12", name, d)
    for name, d in ((_load("research_return_ramp") or {}).get("test") or {}).items():
        by_pos("research_return_ramp", name, d)
    for name, d in ((_load("own_model_breakout") or {}).get("judged") or {}).items():
        by_pos("own_model_breakout", name, d)
    for name, d in ((_load("research_offsets") or {}).get("modes") or {}).items():
        by_pos("research_offsets", "offsets " + name, d)
    for name, d in ((_load("def_newqb") or {}).get("variants") or {}).items():
        add("def_newqb", name, "DEF", d)
    for cid, e in (((_load("protocol") or {}).get("challengers") or {}).get("verdicts") or {}).items():
        pos, _, name = cid.split("|", 2)
        add("protocol", name, pos, e, era="matrix")
    for name, e in (((_load("def_components") or {}).get("rolling_origin") or {}).get("vs_model") or {}).items():
        if name.startswith("model+"):
            add("def_components", name, "DEF", e, era="matrix")
    cluster(pool)
    return pool


def cluster(pool):
    """`fam2`: the name family, joined with any same-position variant whose six season gains move
    together (correlation 0.97+, size within 2x): the same idea recorded in two reports, or siblings."""
    par = list(range(len(pool)))

    def find(i):
        while par[i] != i:
            par[i] = par[par[i]]
            i = par[i]
        return i

    first = {}
    for i, p in enumerate(pool):
        j = first.setdefault(p["fam"], i)
        par[find(i)] = find(j)
    for pos in POS:
        idx = [i for i, p in enumerate(pool) if p["pos"] == pos]
        if len(idx) < 2:
            continue
        G = np.array([pool[i]["g"] for i in idx])
        C = np.corrcoef(G)
        nrm = np.linalg.norm(G, axis=1) + 1e-12
        for a in range(len(idx)):
            close = np.where((C[a] >= 0.97) & (nrm / nrm[a] <= 2) & (nrm / nrm[a] >= 0.5))[0]
            for b in close:
                par[find(idx[a])] = find(idx[b])
    for i, p in enumerate(pool):
        p["fam2"] = find(i)


# ---- bars -----------------------------------------------------------------------------------
def pooled(g, se, k):
    """Seasons 2021..2021+k-1, equal weights: gain, se, z."""
    gg = float(np.mean(g[:k]))
    ss = float(np.sqrt(np.sum(np.square(se[:k]))) / k)
    return gg, ss, gg / ss if ss > 0 else 0.0


def season_ok(g, se, k):
    """protocol.adopt's season conditions, scaled to k seasons: a win or tie (z >= -1) in two
    thirds of them (4 of 6), and the latest season's mean gain not negative."""
    ties = sum(1 for x, s in zip(g[:k], se[:k]) if x >= -TIE_SE * s)
    return ties >= math.ceil(2 * k / 3) and g[k - 1] >= 0


BARS = {
    "A strict: z>2, >=0.5%, seasons": lambda gg, z, ok, pm: z > 2 and gg >= 0.5 and ok,
    "B small wins: z>2, seasons": lambda gg, z, ok, pm: z > 2 and ok,
    "C z>1.5, seasons": lambda gg, z, ok, pm: z > 1.5 and ok,
    "D z>1, seasons": lambda gg, z, ok, pm: z > 1 and ok,
    "E any gain>0": lambda gg, z, ok, pm: gg > 0,
    "G shrunk gain>=0.05%": lambda gg, z, ok, pm: pm >= 0.05,
    "G1 shrunk gain>=0.02%": lambda gg, z, ok, pm: pm >= 0.02,
    "H z>2.5, seasons": lambda gg, z, ok, pm: z > 2.5 and ok,
    "I z>3, seasons": lambda gg, z, ok, pm: z > 3 and ok,
    "B0 z>2 only": lambda gg, z, ok, pm: z > 2,
    "C0 z>1.5 only": lambda gg, z, ok, pm: z > 1.5,
    "S sound path's numbers: z>=-1": lambda gg, z, ok, pm: z >= -1,
    "-- only B adds: z>2, <0.5%": lambda gg, z, ok, pm: z > 2 and gg < 0.5 and ok,
    "-- only C adds: 1.5<z<=2": lambda gg, z, ok, pm: 1.5 < z <= 2 and ok,
    "-- only D adds: 1<z<=1.5": lambda gg, z, ok, pm: 1 < z <= 1.5 and ok,
}

GRID = np.concatenate([-np.geomspace(6.0, 0.01, 70), [0.0], np.geomspace(0.01, 3.0, 60)])
_W = np.gradient(GRID)
SE_FLOOR = 0.02


def _prior(p0, pp, lp, ln, rho):
    pos, neg = GRID > 0, GRID < 0
    w = np.zeros(len(GRID))
    w[GRID == 0] = p0
    d = np.exp(-GRID[pos] / lp) * _W[pos]
    w[pos] = pp * d / d.sum()
    d1 = np.exp(GRID[neg] / ln) * _W[neg]
    d2 = np.exp(GRID[neg] / 1.5) * _W[neg]
    w[neg] = (1 - p0 - pp) * ((1 - rho) * d1 / d1.sum() + rho * d2 / d2.sum())
    return w


_PARAMS = [(p0, pp, lp, ln, rho) for p0 in np.arange(0.0, 0.91, 0.1) for pp in (0.01, 0.02, 0.04, 0.07, 0.1, 0.15, 0.2, 0.3)
           for lp in (0.05, 0.1, 0.2, 0.4, 0.8) for ln in (0.05, 0.1, 0.2, 0.4) for rho in (0.0, 0.1, 0.25, 0.5)
           if p0 + pp < 0.999]
_PRIORS = np.array([_prior(*p) for p in _PARAMS])


def _like(g, se):
    g, se = np.asarray(g, float)[:, None], np.maximum(np.asarray(se, float), SE_FLOOR)[:, None]
    return np.exp(-0.5 * ((g - GRID[None, :]) / se) ** 2) / se + 1e-300


def fit_prior(g, se):
    """Maximum likelihood over _PARAMS: true gain = 0 (share p0), or positive (share pp, exponential
    with mean lp), or negative (the rest: exponential with mean ln, a share rho of them wide)."""
    ll = np.log(_like(g, se) @ _PRIORS.T).sum(0)
    b = int(np.argmax(ll))
    return _PRIORS[b], dict(zip(("null", "positive", "mean_positive", "mean_negative", "wide_negative"),
                                (round(float(x), 3) for x in _PARAMS[b])))


def posterior(w, g, se):
    like = _like(g, se) * w
    like /= like.sum(1, keepdims=True)
    return like @ GRID, like[:, GRID <= 0].sum(1)


def boot(vals, fams, n=400, seed=7):
    """Mean and its SE, resampling whole families (siblings are correlated)."""
    if not len(vals):
        return None, None
    by = defaultdict(list)
    for v, f in zip(vals, fams):
        by[f].append(v)
    groups = list(by.values())
    if len(groups) < 2:
        return float(np.mean(vals)), None
    rng = np.random.default_rng(seed)
    ms = []
    for _ in range(n):
        pick = rng.integers(0, len(groups), len(groups))
        ms.append(np.mean(np.concatenate([groups[i] for i in pick])))
    return float(np.mean(vals)), float(np.std(ms))


BUCKETS = [(-99, -1), (-1, 0), (0, 1), (1, 1.5), (1.5, 2), (2, 3), (3, 99)]
SIZES = [(-99, 0.2), (0.2, 0.5), (0.5, 99)]


def _cell(ev):
    m, se = boot([e["next"] for e in ev], [e["fam"] for e in ev])
    obs = float(np.mean([e["gg"] for e in ev])) if ev else None
    return {"n": len(ev), "fams": len({e["fam"] for e in ev}), "observed": obs, "next": m, "next_se": se,
            "share_pos": float(np.mean([e["next"] > 0 for e in ev])) if ev else None,
            "kept": (m / obs) if ev and obs and abs(obs) > 0.02 else None}


def analyse(pool, label, ks=(2, 3, 4, 5)):
    G = np.array([p["g"] for p in pool])
    S = np.array([p["se"] for p in pool])
    events = []  # one per (candidate, decision season)
    priors = {}
    for k in ks:
        st = [pooled(G[i], S[i], k) for i in range(len(pool))]
        w, priors[YEARS[k - 1]] = fit_prior([s[0] for s in st], [s[1] for s in st])
        pm, p0 = posterior(w, [s[0] for s in st], [s[1] for s in st])
        for i, p in enumerate(pool):
            gg, ss, z = st[i]
            events.append({"i": i, "k": k, "gg": gg, "se": ss, "z": z, "ok": season_ok(G[i], S[i], k), "pm": float(pm[i]),
                           "p0": float(p0[i]), "next": float(G[i, k]), "later": float(np.mean(G[i, k:])),
                           "fam": p["fam2"], "pos": p["pos"]})
    out = {"label": label, "n": len(pool), "families": len({p["fam2"] for p in pool}), "events": len(events),
           "priors_by_decision_season": priors}
    out["buckets"] = [dict(z=f"{lo}..{hi}", **_cell([e for e in events if lo < e["z"] <= hi])) for lo, hi in BUCKETS]
    out["cells"] = [dict(z=f"{lo}..{hi}", size=f"{a}..{b}",
                         **_cell([e for e in events if lo < e["z"] <= hi and a <= e["gg"] < b]))
                    for lo, hi in BUCKETS[3:] for a, b in SIZES]
    bars, fam_held = {}, {}
    for name, rule in BARS.items():
        ev = [e for e in events if rule(e["gg"], e["z"], e["ok"], e["pm"])]
        c = _cell(ev)
        first = {}  # the stack: a family's first pass (its best z that season), held from then on
        for e in sorted(ev, key=lambda e: (e["k"], -e["z"])):
            first.setdefault(e["fam"], e)
        st = list(first.values())
        held = [(e, y) for e in st for y in range(e["k"], 6)]
        held_f = []  # F: removed after a season whose realised gain is under -1 SE
        for e in st:
            for y in range(e["k"], 6):
                held_f.append((e, y))
                if G[e["i"], y] < -S[e["i"], y]:
                    break
        held_z = []  # F2: removed once the pooled z, with the new season in, is under 1
        for e in st:
            for y in range(e["k"], 6):
                held_z.append((e, y))
                if pooled(G[e["i"]], S[e["i"]], y + 1)[2] < 1.0:
                    break
        tot = lambda h: float(sum(G[e["i"], y] for e, y in h))
        sc = _cell(st)
        for nm, h in ((name, held), (name + " +F", held_f), (name + " +F2", held_z)):
            d = defaultdict(float)
            for e, y in h:
                d[e["fam"]] += float(G[e["i"], y])
            fam_held[nm] = d
        hm, hse = boot([float(G[e["i"], y]) for e, y in held], [e["fam"] for e, y in held])
        bars[name] = {
            "passes": len(ev), "fams": c["fams"], "next_mean": c["next"], "next_se": c["next_se"],
            "share_pos": c["share_pos"], "observed": c["observed"], "kept": c["kept"],
            "false_eb": float(np.mean([e["p0"] for e in ev])) if ev else None,
            "stack_n": len(st), "stack_next_mean": sc["next"], "stack_next_se": sc["next_se"],
            "stack_share_pos": sc["share_pos"], "stack_next_sum": float(sum(e["next"] for e in st)),
            "stack_reversed": float(np.mean([e["later"] <= 0 for e in st])) if st else None,
            "stack_held_sum": tot(held), "stack_held_n": len(held),
            "stack_held_sum_removal": tot(held_f), "stack_held_n_removal": len(held_f),
            "stack_held_sum_zcheck": tot(held_z), "stack_held_n_zcheck": len(held_z),
            "held_mean": hm, "held_mean_se": hse,
            "removed": len({e["i"] for e, y in held}) and sum(1 for e in st if any(
                G[e["i"], y] < -S[e["i"], y] for y in range(e["k"], 5))),
        }
    out["bars"] = bars
    # differences between stacks (sum of realised gains over the seasons held), families resampled
    fams = sorted({p["fam2"] for p in pool})
    rng = np.random.default_rng(11)
    picks = rng.integers(0, len(fams), (600, len(fams)))
    A, B, C, D, E = (next(b for b in BARS if b.startswith(x + " ")) for x in "ABCDE")
    diffs = {}
    for x, y in ((B, A), (C, B), (C, A), (D, C), (E, D), (B + " +F", B), (B + " +F2", B), (C + " +F2", C), (C + " +F", C)):
        d = np.array([fam_held[x].get(f, 0.0) - fam_held[y].get(f, 0.0) for f in fams])
        short = lambda b: b.split(":")[0].split(",")[0] + (" " + b.rsplit(" ", 1)[1] if b.endswith(("+F", "+F2")) else "")
        diffs[f"{short(x)} minus {short(y)}"] = {"sum": float(d.sum()), "se": float(d[picks].sum(1).std())}
    out["stack_differences"] = diffs
    out["base_share_pos"] = float(np.mean([e["next"] > 0 for e in events]))
    out["base_next"] = float(np.mean([e["next"] for e in events]))
    return out


def multiple_testing(pool):
    G = np.array([p["g"] for p in pool])
    S = np.array([p["se"] for p in pool])
    st = np.array([pooled(G[i], S[i], 6) for i in range(len(pool))])
    z = st[:, 2]
    n = len(z)
    tail = lambda c: 0.5 * math.erfc(c / math.sqrt(2))
    fam = np.array([p["fam2"] for p in pool])
    counts = {str(c): {"observed_above": int((z > c).sum()), "families_above": len(set(fam[z > c])),
                       "observed_below": int((z < -c).sum()), "expected_if_all_null": round(n * tail(c), 1),
                       "expected_families_if_all_null": round(len(set(fam)) * tail(c), 1)}
              for c in (1, 1.5, 2, 2.5, 3)}
    best = defaultdict(lambda: -9.0)
    for f, zz in zip(fam, z):
        best[f] = max(best[f], zz)
    bz = np.array(list(best.values()))
    w, prior = fit_prior(st[:, 0], st[:, 1])
    grid = []
    for zz in (1.0, 1.5, 2.0, 2.5, 3.0, 4.0):
        for gg in (0.1, 0.2, 0.3, 0.4, 0.5, 0.8):
            pm, p0 = posterior(w, [gg], [gg / zz])
            grid.append({"z": zz, "gain": gg, "expected_true": float(pm[0]), "p_not_positive": float(p0[0])})
    hist = np.histogram(np.clip(z, -5, 5), bins=np.arange(-5, 5.01, 0.5))[0].tolist()
    return {"n": n, "families": len(bz), "z_mean": float(z.mean()), "z_sd": float(z.std()), "counts": counts,
            "family_best_z_above": {str(c): int((bz > c).sum()) for c in (1, 1.5, 2, 2.5, 3)},
            "prior": prior, "at": grid, "z_hist_-5..5_by_0.5": hist}, st, w


def today(w_all):
    """What each bar would adopt now from the current challengers (as they stand, removals unflipped)."""
    ev = _load("challenger_evidence") or {}
    rows = []
    for cid, e in (ev.get("comparisons") or {}).items():
        s = seasons_of(e)
        if not s:
            continue
        g = [s[y][0] for y in YEARS]
        se = [s[y][1] for y in YEARS]
        gg, ss, z = pooled(g, se, 6)
        pm, p0 = posterior(w_all, [gg], [ss])
        ok = season_ok(g, se, 6)
        rows.append({"id": cid, "gain": gg, "se": ss, "z": z, "ties": sum(x >= -TIE_SE * s_ for x, s_ in zip(g, se)),
                     "g2026": g[5], "z2026": g[5] / se[5], "ok": ok, "shrunk": float(pm[0]), "p_not_positive": float(p0[0]),
                     "bars": [b.split()[0] for b, r in BARS.items() if not b.startswith("--") and r(gg, z, ok, float(pm[0]))]})
    return sorted(rows, key=lambda r: -r["z"])


def joint_qb():
    """The two nearest QB misses fitted alone and together on today's champion (do one-change gains add?)."""
    sys.path.insert(0, str(ROOT / "scripts"))
    import calibrate as C
    import own_model as OM
    import own_model_eval as E
    D = C.Data(E.augmented_rows(lambda *a: None), C.opponents())
    cols = E.Cols(D)
    base = E.walk(D, cols, lambda p: OM.FEATURES[p], positions=("QB",))
    q = list(OM.FEATURES["QB"])
    qm = [n for n in q if n != "opp_allowed"]
    out = {}
    for name, (names, calib) in {"no_median_offsets": (q, False), "-matchup": (qm, True), "both": (qm, False)}.items():
        pred = E.walk(D, cols, lambda p, ns=names: ns, positions=("QB",), ridge={"QB": OM.RIDGE.get("QB", 1.0)}, calib=calib)
        tab = E.by_pos_season(D, base, pred, positions=("QB",))["QB"]
        out[name] = {"pct": tab["pooled"].get("pct"), "z": tab["pooled"].get("z"),
                     "seasons_z": {str(y): d.get("z") for y, d in tab["seasons"].items()}}
    return out


def main():
    pool = harvest()
    mt, st, w_all = multiple_testing(pool)
    res = {"pool": {"n": len(pool), "families": len({p["fam2"] for p in pool}),
                    "by_pos": Counter(p["pos"] for p in pool), "by_kind": Counter(p["kind"] for p in pool),
                    "by_src": Counter(p["src"] for p in pool), "by_era": Counter(p["era"] for p in pool)}}
    bigfam = {p["fam2"] for i, p in enumerate(pool) if st[i, 2] > BIG_Z}
    res["pool"]["families_with_a_big_winner"] = len(bigfam)
    small = [p for p in pool if p["fam2"] not in bigfam]
    res["replay"] = {
        "all": analyse(pool, "whole pool, decided after 2022-25"),
        "no_big": analyse(small, "families with no member above z 3 (no siblings of a big winner)"),
        "no_flips": analyse([p for p in pool if "flipped" not in p["kind"]], "without the flipped removals"),
        "from_2023": analyse(pool, "decided after 2023-25 (3+ seasons seen)", ks=(3, 4, 5)),
        "last": analyse(pool, "decided after 2025, scored on 2026", ks=(5,)),
        "last_no_big": analyse(small, "no big-winner families; decided after 2025, scored on 2026", ks=(5,)),
    }
    res["multiple_testing"] = mt
    res["today"] = today(w_all)
    G6 = [(p, pooled(p["g"], p["se"], 6), season_ok(p["g"], p["se"], 6)) for p in pool]
    res["pool_passing_on_six_seasons"] = sorted(
        [{"id": p["id"], "kind": p["kind"], "fam": p["fam2"], "gain": round(g, 3), "z": round(z, 2), "g2026": round(p["g"][5], 2),
          "bar": "A" if g >= 0.5 and z > 2 else "B" if z > 2 else "C"} for p, (g, _, z), ok in G6 if ok and z > 1.5],
        key=lambda r: -r["z"])
    if "joint" in sys.argv:
        res["joint_qb"] = joint_qb()
    elif OUT.exists():
        res["joint_qb"] = json.loads(OUT.read_text()).get("joint_qb")
    res["candidates"] = [{"id": p["id"], "kind": p["kind"], "fam": p["fam2"], "g": [round(x, 3) for x in p["g"]],
                          "se": [round(x, 3) for x in p["se"]], "z6": round(float(st[i, 2]), 2)} for i, p in enumerate(pool)]
    OUT.write_text(json.dumps(res, indent=1, default=lambda o: dict(o)))
    # ---- short tables
    P = res["pool"]
    print("pool", P["n"], "families", P["families"], "big-winner families", len(bigfam), dict(P["by_pos"]), dict(P["by_kind"]),
          dict(P["by_era"]))
    print(dict(P["by_src"]))
    f = lambda x, d=2: "  n/a" if x is None else f"{x:+.{d}f}"
    for key, r in res["replay"].items():
        print(f"\n== {key}: {r['label']} (n {r['n']}, fams {r['families']}, events {r['events']}); base share+ "
              f"{r['base_share_pos']:.2f}, base next {r['base_next']:+.3f}; prior {list(r['priors_by_decision_season'].values())[-1]}")
        print("z bucket      n  fams  observed  next(se)        share+  kept")
        for b in r["buckets"]:
            print(f"{b['z']:>10} {b['n']:5d} {b['fams']:4d}  {f(b['observed'],3)}  {f(b['next'],3)} ({f(b['next_se'],3)})  "
                  f"{f(b['share_pos'])}  {f(b['kept'])}")
        print("cells z x size: " + "; ".join(f"z{c['z']} g{c['size']}: n{c['n']}/f{c['fams']} {f(c['next'],3)}({f(c['next_se'],3)})"
                                             for c in r["cells"] if c["n"]))
        print("bar                              pass fam  next(se)       share+ obs   kept falseEB | stack n next(se)      share+ sum   rev  held sum/n  w/removal  removed")
        for name, b in r["bars"].items():
            print(f"{name:32s} {b['passes']:4d} {b['fams']:3d}  {f(b['next_mean'],3)} ({f(b['next_se'],3)}) {f(b['share_pos'])} {f(b['observed'],3)} "
                  f"{f(b['kept'])} {f(b['false_eb'])} | {b['stack_n']:3d} {f(b['stack_next_mean'],3)} ({f(b['stack_next_se'],3)}) {f(b['stack_share_pos'])} "
                  f"{f(b['stack_next_sum'])} {f(b['stack_reversed'])} {f(b['stack_held_sum'])}/{b['stack_held_n']} "
                  f"{f(b['stack_held_sum_removal'])}/{b['stack_held_n_removal']} {b['removed']} | zcheck {f(b['stack_held_sum_zcheck'])}/{b['stack_held_n_zcheck']} "
                  f"held mean {f(b['held_mean'],3)} ({f(b['held_mean_se'],3)})")
        print("stack differences: " + "; ".join(f"{k}: {v['sum']:+.2f} (se {v['se']:.2f})" for k, v in r["stack_differences"].items()))
    print("\nmultiple testing:", json.dumps({k: mt[k] for k in ("n", "families", "z_mean", "z_sd", "counts", "family_best_z_above", "prior")}))
    print("z hist", mt["z_hist_-5..5_by_0.5"])
    for a in mt["at"]:
        if a["z"] in (1.5, 2.0, 3.0):
            print(f"  z {a['z']} gain {a['gain']}: expected true {a['expected_true']:+.3f}, P(not positive) {a['p_not_positive']:.2f}")
    print("\ntoday (current challengers):")
    for r in res["today"][:10]:
        print(f"  {r['id']:26s} {r['gain']:+.3f}% z {r['z']:+.2f} ties {r['ties']} 2026 {r['g2026']:+.2f} (z {r['z2026']:+.1f}) "
              f"shrunk {r['shrunk']:+.3f} P0 {r['p_not_positive']:.2f} bars {','.join(r['bars'])}")


if __name__ == "__main__":
    main()
