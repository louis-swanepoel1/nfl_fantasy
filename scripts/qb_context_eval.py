"""Offline evaluation of the QB-context factors (numpy; not a runtime module).

    python scripts/qb_context_eval.py            # writes reports/qb_context.json and prints a summary

For every player-week from 2020 on (the decision matrix's cached rows), join
qb_context.QBContext for that team-week, then ask: does the QB situation
explain what our volume model (`vol`, receivers), the last-4 average
(`recent`, QBs) or Sleeper's projection (`sleeper`) got wrong?

Model per position:  actual = a + b * pred                (baseline, refitted)
                     actual = a + b * pred + c * pred * z  (z = one QB factor)
so c is the fractional change in points per unit of z. Standard errors are
clustered by team-game. Holdout: fit on every earlier season, score the next
(2021-2025); then fit on 2020-2025 and score 2026 Weeks 2-10, untouched.
"""
from __future__ import annotations

import gzip
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import qb_context as Q  # noqa: E402
import sources  # noqa: E402
from sources import FIRST_SEASON, ROOT, Fetcher  # noqa: E402

CURRENT = 2026
POSITIONS = ("WR", "TE", "RB", "QB")
# "a|b" = factor a measured on top of factor b (e.g. form beyond quality)
FACTORS = ("new_qb", "q", "delta", "epa", "epa_delta", "starts", "form", "form_pts", "form|q", "form_pts|q")
BASES = ("vol", "sleeper")          # QB rows use `recent` in place of `vol`
OUT = ROOT / "reports" / "qb_context.json"


def readonly_fetcher() -> Fetcher:
    """Never re-download (and so never overwrite) a cache file that exists."""
    f = Fetcher()
    orig = f._csv

    def _csv(label, url, max_age=0, **kw):
        return orig(label, url, max_age=1e12, **kw)
    f._csv = _csv
    return f


def load_rows(season: int, weeks=range(2, 19)) -> list[dict]:
    out = []
    for w in weeks:
        p = sources.CACHE / f"matrix_rows_{season}_{w:02d}.json"
        if p.exists():
            out.extend(json.loads(p.read_text()))
    if not out:
        packed = ROOT / "data" / "training" / f"rows_{season}.json.gz"
        if packed.exists():
            out = [r for r in json.loads(gzip.decompress(packed.read_bytes())) if r["week"] in weeks]
    return out


PLAYER_GAMES: dict = defaultdict(list)   # gsis -> [(season, week, team)] games with a touch or target


def build_context(f: Fetcher, league: dict) -> Q.QBContext:
    raw = {s: {"player_weeks": f.player_weeks(s, CURRENT), "injuries": f.injuries(s, CURRENT)}
           for s in range(FIRST_SEASON, CURRENT + 1)}
    PLAYER_GAMES.clear()
    for s, d in raw.items():
        for r in d["player_weeks"]:
            if r["season_type"] == "REG" and sources.num(r["targets"]) + sources.num(r["carries"]) > 0:
                PLAYER_GAMES[r["player_id"]].append((s, int(r["week"]), r["team"]))
    for v in PLAYER_GAMES.values():
        v.sort()
    return Q.build(f, raw, f.schedule_all(), league["scoring_settings"], CURRENT)


def window(gsis: str, s: int, w: int, n: int = 4) -> list[tuple[int, int, str]]:
    """His last n games before (s, w), this season and last: a stand-in for the role window."""
    return [g for g in PLAYER_GAMES.get(gsis or "", []) if (g[0] < s or g[0] == s and g[1] < w) and g[0] >= s - 1][-n:]


def zvals(c: dict) -> dict:
    return {"new_qb": float(c["new_qb"]), "q": c["qb_quality"] - 1.0, "delta": c["quality_delta"],
            "epa": c["qb_epa"], "epa_delta": c["epa_delta"], "starts": c["starts_last6"] / 6.0,
            "form": c["qb_form"] - 1.0, "form_pts": c["qb_form_pts"] - 1.0}


def ols(X, y):
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    return beta


def cluster_se(X, resid, groups):
    """Cluster-robust (by team-game) standard errors for OLS."""
    XtX_inv = np.linalg.pinv(X.T @ X)
    meat = np.zeros((X.shape[1], X.shape[1]))
    idx = defaultdict(list)
    for i, g in enumerate(groups):
        idx[g].append(i)
    for ii in idx.values():
        s = X[ii].T @ resid[ii]
        meat += np.outer(s, s)
    G = len(idx)
    k = X.shape[1]
    n = X.shape[0]
    adj = G / (G - 1) * (n - 1) / (n - k) if G > 1 else 1.0
    return np.sqrt(np.diag(XtX_inv @ meat @ XtX_inv) * adj)


def split(factor):
    """(baseline factors, full factors) for a factor spec."""
    if not factor:
        return (), ()
    extra, _, cond = factor.partition("|")
    return ((cond,) if cond else ()), ((cond, extra) if cond else (extra,))


def design(rows, base, factor):
    """actual ~ 1 + pred + pred*z for each z; with base="full" the factor's own column is last."""
    pred = np.array([r["_pred"] for r in rows])
    cols = [np.ones(len(rows)), pred]
    for z in (split(factor)[1] if base != "base" else split(factor)[0]):
        cols.append(pred * np.array([r["_z"][z] for r in rows]))
    return np.column_stack(cols)


def diff_se(d, groups):
    """Mean of per-row differences and its team-game clustered SE."""
    d = np.asarray(d)
    sums = defaultdict(float)
    for v, g in zip(d, groups):
        sums[g] += v
    m = d.mean()
    n = len(d)
    G = len(sums)
    cnt = defaultdict(int)
    for g in groups:
        cnt[g] += 1
    var = sum((sums[g] - m * cnt[g]) ** 2 for g in sums) / n ** 2 * G / max(G - 1, 1)
    return float(m), float(np.sqrt(var))


def prepare(rows, ctx, base):
    out = []
    cache = {}
    for r in rows:
        if r["pos"] not in POSITIONS or not r.get("played") or r.get("actual") is None:
            continue
        b = base if not (base == "vol" and r["pos"] == "QB") else "recent"
        p = r.get(b)
        if p is None or p < 3:
            continue
        key = (r["team"], r["season"], r["week"])
        if key not in cache:
            cache[key] = ctx.team_week(*key)
        c = cache[key]
        if c["starter_gsis"] is None:
            continue
        out.append({**r, "_pred": float(p), "_z": zvals(c), "_ctx": c, "_g": f"{r['season']}|{r['week']}|{r['team']}"})
    return out


def effects(rows_by_pos, factor):
    res = {}
    for pos, rows in rows_by_pos.items():
        if len(rows) < 100:
            continue
        X = design(rows, None, factor)
        y = np.array([r["actual"] for r in rows])
        beta = ols(X, y)
        se = cluster_se(X, y - X @ beta, [r["_g"] for r in rows])
        n1 = sum(1 for r in rows if r["_z"]["new_qb"]) if factor == "new_qb" else None
        res[pos] = {"c": round(float(beta[-1]), 4), "se": round(float(se[-1]), 4),
                    "t": round(float(beta[-1] / se[-1]), 2), "n": len(rows), **({"n_new": n1} if n1 is not None else {})}
    return res


def holdout(train, test, factor):
    """Per-row gains in squared and absolute error from adding the factor."""
    Xb, Xf = design(train, "base", factor), design(train, None, factor)
    y = np.array([r["actual"] for r in train])
    bb, bf = ols(Xb, y), ols(Xf, y)
    Tb, Tf = design(test, "base", factor), design(test, None, factor)
    yt = np.array([r["actual"] for r in test])
    eb, ef = yt - Tb @ bb, yt - Tf @ bf
    return (eb ** 2 - ef ** 2), (np.abs(eb) - np.abs(ef)), bf[-1]


def summarise(gs, ga, groups, n_new=None):
    m2, s2 = diff_se(gs, groups)
    m1, s1 = diff_se(ga, groups)
    return {"mse_gain": round(m2, 4), "mse_se": round(s2, 4), "mae_gain": round(m1, 4), "mae_se": round(s1, 4),
            "n": len(gs)}


def main():
    f = readonly_fetcher()
    cfg = json.loads((ROOT / "config.json").read_text())
    league = f.sleeper(f"/league/{cfg['league_id']}")
    ctx = build_context(f, league)
    report = {"starter_accuracy": starter_accuracy(ctx), "prior": prior_check(ctx)}
    seasons = list(range(FIRST_SEASON, CURRENT))
    all_rows = {s: load_rows(s) for s in seasons}
    all_rows[CURRENT] = load_rows(CURRENT, range(2, 11))
    for base in BASES:
        prepped = {s: prepare(rs, ctx, base) for s, rs in all_rows.items()}
        pooled = defaultdict(list)
        for s in seasons:
            for r in prepped[s]:
                pooled[r["pos"]].append(r)
        pooled["REC"] = pooled["WR"] + pooled["TE"]
        rb = report.setdefault(base, {})
        rb["descriptive"] = descriptive(pooled)
        rb["effects_2020_2025"] = {fac: effects(pooled, fac) for fac in FACTORS}
        # Season-by-season holdout 2021-2025, and the 2025-only selection season.
        hold = {}
        for fac in FACTORS:
            hold[fac] = {}
            for pos in ("WR", "TE", "REC", "RB", "QB"):
                keep = (lambda r, p=pos: r["pos"] in (("WR", "TE") if p == "REC" else (p,)))
                gs, ga, grp, per = [], [], [], {}
                for t in range(FIRST_SEASON + 1, CURRENT):
                    train = [r for s in range(FIRST_SEASON, t) for r in prepped[s] if keep(r)]
                    test = [r for r in prepped[t] if keep(r)]
                    if len(train) < 100 or not test:
                        continue
                    a, b, c = holdout(train, test, fac)
                    g = [r["_g"] for r in test]
                    per[t] = {**summarise(a, b, g), "c": round(float(c), 4)}
                    gs.extend(a); ga.extend(b); grp.extend(g)
                hold[fac][pos] = {"pooled_2021_2025": summarise(gs, ga, grp), "by_season": per}
        rb["holdout"] = hold
        # 2026 confirmation: fit on 2020-2025, score 2026 W2-10.
        conf = {}
        for fac in FACTORS:
            conf[fac] = {}
            for pos in ("WR", "TE", "REC", "RB", "QB"):
                keep = (lambda r, p=pos: r["pos"] in (("WR", "TE") if p == "REC" else (p,)))
                train = [r for s in seasons for r in prepped[s] if keep(r)]
                test = [r for r in prepped[CURRENT] if keep(r)]
                a, b, c = holdout(train, test, fac)
                conf[fac][pos] = {**summarise(a, b, [r["_g"] for r in test]), "c": round(float(c), 4),
                                  "n_new": sum(1 for r in test if r["_z"]["new_qb"])}
        rb["confirm_2026"] = conf
    report["matrix"] = matrix_experiment(ctx, all_rows)
    report["cases"] = cases(ctx)
    OUT.write_text(json.dumps(report, indent=1))
    print_summary(report)


# ---------------------------------------------------------------------------
# The decision matrix itself: does adding the factors to the chosen design help?
# ---------------------------------------------------------------------------
QB_FIELDS = ("qb_new", "qb_quality", "qb_delta", "qb_epa", "qb_starts", "qb_adj", "qb_down", "qb_down_adj", "qb_backup",
             "qb_pdelta", "qb_pdown", "qb_form", "qb_form_pts")


def mult_fit(rows, positions, current, z):
    """Raw Sleeper times (1 + sum c_i z_i): c by season-weighted least squares through the
    origin on actual - sleeper. z is a field name or a tuple of them."""
    from model import season_share
    zs = (z,) if isinstance(z, str) else tuple(z)
    data = [r for r in rows if r["pos"] in positions and r.get("played") and r.get("actual") is not None
            and r.get("sleeper") is not None and all(k in r for k in zs)]
    if not data:
        return np.zeros(len(zs))
    count = defaultdict(int)
    for r in data:
        count[r["season"]] += 1
    w = np.sqrt([season_share(r["season"], current) / count[r["season"]] for r in data])
    X = np.array([[r["sleeper"] * r[k] for k in zs] for r in data]) * w[:, None]
    y = np.array([r["actual"] - r["sleeper"] for r in data]) * w
    return np.linalg.lstsq(X, y, rcond=None)[0]


def mult_apply(c, r, z):
    zs = (z,) if isinstance(z, str) else tuple(z)
    sl = r["sleeper"] if r.get("sleeper") is not None else 0.0
    return max(sl * (1 + float(sum(ci * r[k] for ci, k in zip(c, zs)))), 0.0)


def attach(rows, ctx):
    """Add the QB-context fields to matrix rows (as the chief of staff would)."""
    cache = {}
    for r in rows:
        key = (r["team"], r["season"], r["week"])
        if key not in cache:
            cache[key] = ctx.team_week(*key)
        c = cache[key]
        if c["starter_gsis"] is None:
            continue
        base = r.get("sleeper") if r.get("sleeper") is not None else (r.get("vol") if r.get("vol") is not None else r.get("recent"))
        down = min(c["quality_delta"], 0.0)
        pd = ctx.player_delta(r["team"], r["season"], r["week"], window(r.get("gsis"), r["season"], r["week"])) \
            if r.get("gsis") else None
        pd = c["quality_delta"] if pd is None else pd
        r.update(qb_new=float(c["new_qb"]), qb_quality=c["qb_quality"] - 1.0, qb_delta=c["quality_delta"],
                 qb_epa=c["qb_epa"], qb_starts=c["starts_last6"] / 6.0,
                 qb_adj=(base or 0.0) * (c["qb_quality"] - 1.0),
                 qb_down=down, qb_down_adj=(base or 0.0) * down,
                 qb_backup=1.0 if c["quality_delta"] < -0.1 else 0.0,
                 qb_pdelta=pd, qb_pdown=min(pd, 0.0),
                 qb_form=c["qb_form"] - 1.0, qb_form_pts=c["qb_form_pts"] - 1.0)
    return rows


def np_fit(rows, positions, current, names):
    """numpy copy of matrix.fit (same season weights, standardisation and ridge)."""
    import matrix as M
    from model import season_share
    data = [(r, M._vector(r, names)) for r in rows
            if r["pos"] in positions and r.get("played") and r.get("actual") is not None]
    if len(data) < 30:
        return None
    count = defaultdict(int)
    for r, _ in data:
        count[r["season"]] += 1
    w = np.array([season_share(r["season"], current) / count[r["season"]] for r, _ in data])
    X = np.array([x for _, x in data]); y = np.array([r["actual"] for r, _ in data])
    tw = w.sum()
    mu = (w[:, None] * X).sum(0) / tw
    sd = np.sqrt((w[:, None] * (X - mu) ** 2).sum(0) / tw); sd[sd == 0] = 1.0
    Z = np.column_stack([np.ones(len(X)), (X - mu) / sd])
    lam = M.RIDGE * tw / len(data)
    A = Z.T @ (w[:, None] * Z) + lam * np.diag([0.0] + [1.0] * len(names))
    beta = np.linalg.solve(A, Z.T @ (w * y))
    return names, mu, sd, beta


def np_predict(m, r):
    import matrix as M
    names, mu, sd, beta = m
    x = np.array(M._vector(r, names))
    return max(float(beta[0] + ((x - mu) / sd) @ beta[1:]), 0.0)


MULT_Z = ("qb_down", "qb_pdown", "qb_quality", "qb_epa", "qb_new", "qb_backup", "qb_form", "qb_form_pts")


def matrix_variants():
    """Per position: the design chosen in reports/design_selection.json first, then candidates.
    ("fit", label, positions, factors): a ridge design as matrix.fit; ("raw", label): raw Sleeper;
    ("mult", label, positions, z): raw Sleeper x (1 + c z)."""
    import matrix as M
    sk = M.FACTORS["skill"]
    helped = ["sleeper", "recent", "implied", "wind"]
    skill = ("RB", "WR", "TE")

    def mults(pos):
        return [("raw", "raw_sleeper")] * (pos in ("WR", "RB")) + \
               [("mult", f"raw_sleeper x (1 + c {z})", (pos,), z) for z in MULT_Z] + \
               [("mult", "raw_sleeper x (1 + c qb_quality + d qb_form)", (pos,), ("qb_quality", "qb_form")),
                ("mult", "raw_sleeper x (1 + c qb_epa + d qb_form)", (pos,), ("qb_epa", "qb_form"))]

    return {
        "WR": [("fit", "chosen: all", skill, sk)]
              + [("fit", f"all + {z}", skill, sk + [z]) for z in
                 ("qb_quality", "qb_adj", "qb_delta", "qb_new", "qb_epa", "qb_down", "qb_down_adj", "qb_backup",
                  "qb_pdown", "qb_pdelta", "qb_form", "qb_form_pts")]
              + mults("WR"),
        "RB": [("fit", "chosen: helped", skill, helped)]
              + [("fit", f"helped + {z}", skill, helped + [z]) for z in ("qb_quality", "qb_adj", "qb_new", "qb_down_adj",
                                                                         "qb_down", "qb_pdown", "qb_form")]
              + mults("RB"),
        "TE": [("raw", "chosen: raw_sleeper"), ("fit", "sleeper recalibrated", skill, ["sleeper"]),
               ("fit", "sleeper + qb_quality", skill, ["sleeper", "qb_quality"]),
               ("fit", "sleeper + qb_adj", skill, ["sleeper", "qb_adj"])] + mults("TE"),
        "QB": [("raw", "chosen: raw_sleeper"), ("fit", "sleeper, recent", ("QB",), ["sleeper", "recent"])]
              + [("fit", f"sleeper, recent + {z}", ("QB",), ["sleeper", "recent", z]) for z in
                 ("qb_new", "qb_epa", "qb_quality", "qb_starts", "qb_adj", "qb_form", "qb_form_pts")] + mults("QB"),
    }


def matrix_experiment(ctx, all_rows):
    """Walk-forward, as matrix.evaluate: each week fitted on every earlier week. Selection on
    2025 (Weeks 2-18), confirmation on 2026 Weeks 2-10. MAE, SE clustered by team-game."""
    import matrix as M
    rows = {s: attach([dict(r) for r in rs if r["pos"] in POSITIONS], ctx) for s, rs in all_rows.items()}
    out = {}
    for season, weeks in ((CURRENT - 1, range(2, 19)), (CURRENT, range(2, 11))):
        past = [r for s in range(FIRST_SEASON, season) for r in rows[s]]
        errs = defaultdict(lambda: defaultdict(list))
        coefs = defaultdict(lambda: defaultdict(list))
        groups = defaultdict(list)
        flags = defaultdict(list)
        for w in weeks:
            train = past + [r for r in rows[season] if r["week"] < w]
            fitted = {}
            test = [r for r in rows[season] if r["week"] == w and r.get("played") and r.get("actual") is not None
                    and "qb_new" in r]
            for pos, variants in matrix_variants().items():
                for r in (t for t in test if t["pos"] == pos):
                    base = M.base_value(r)
                    if max(r.get("sleeper") or 0, base or 0) < 3:
                        continue
                    for v in variants:
                        sl = r["sleeper"] if r.get("sleeper") is not None else (base or 0.0)
                        label = v[1]
                        if v[0] == "raw":
                            pred = sl
                        elif v[0] == "mult":
                            key = ("mult", v[2], v[3])
                            if key not in fitted:
                                fitted[key] = mult_fit(train, v[2], season, v[3])
                            pred = mult_apply(fitted[key], {**r, "sleeper": sl}, v[3])
                            coefs[pos][label].append(float(fitted[key][-1]))
                        else:
                            key = (v[2], tuple(v[3]))
                            if key not in fitted:
                                fitted[key] = np_fit(train, v[2], season, v[3])
                            pred = np_predict(fitted[key], r)
                        errs[pos][label].append(abs(pred - r["actual"]))
                    groups[pos].append(f"{r['season']}|{r['week']}|{r['team']}")
                    flags[pos].append((r["qb_down"] < -0.1, r["qb_new"] == 1, r["qb_pdown"] < -0.1))
        res = {}
        for pos, by in errs.items():
            labels = list(by)
            ref = np.array(by[labels[0]])
            res[pos] = {"n": len(ref), "baseline": labels[0], "baseline_mae": round(float(ref.mean()), 4), "variants": {}}
            for lab in labels[1:]:
                m, se = diff_se(ref - np.array(by[lab]), groups[pos])
                res[pos]["variants"][lab] = {"mae": round(float(np.mean(by[lab])), 4), "gain": round(m, 4),
                                             "se": round(se, 4), "pct": round(100 * m / ref.mean(), 2)}
                # Where it should matter: the QB got 10%+ worse, or the starter is new.
                d = ref - np.array(by[lab])
                for k, name in ((0, "downgrade"), (1, "new_qb"), (2, "player_downgrade")):
                    sel = [i for i, fl in enumerate(flags[pos]) if fl[k]]
                    if sel:
                        sm, sse = diff_se(d[sel], [groups[pos][i] for i in sel])
                        res[pos]["variants"][lab][name] = {"n": len(sel), "gain": round(sm, 3), "se": round(sse, 3)}
                if coefs[pos].get(lab):
                    res[pos]["variants"][lab]["c_mean"] = round(float(np.mean(coefs[pos][lab])), 3)
        out[str(season)] = res
    return out


def descriptive(pooled):
    out = {}
    for pos, rows in pooled.items():
        d = {}
        for lab, sel in (("new_qb", lambda r: r["_z"]["new_qb"] == 1), ("same_qb", lambda r: r["_z"]["new_qb"] == 0),
                         ("q<0.9", lambda r: r["_z"]["q"] < -0.1), ("q>1.1", lambda r: r["_z"]["q"] > 0.1),
                         ("delta<-0.1", lambda r: r["_z"]["delta"] < -0.1), ("delta>0.1", lambda r: r["_z"]["delta"] > 0.1)):
            rs = [r for r in rows if sel(r)]
            if rs:
                d[lab] = {"n": len(rs), "actual_over_pred": round(sum(r["actual"] for r in rs) / sum(r["_pred"] for r in rs), 3)}
        out[pos] = d
    return out


def starter_accuracy(ctx):
    """How often the expected starter took the most dropbacks, by source."""
    tally = defaultdict(lambda: [0, 0])
    for (s, w, team) in ctx.games:
        if w < 2:
            continue
        g, src = ctx.expected_starter(team, s, w)
        actual = ctx.game_starter(s, w, team)
        for k in (f"{s}", f"src:{src}", "all"):
            tally[k][0] += int(g == actual); tally[k][1] += 1
    return {k: {"hit": round(a / b, 3), "n": b} for k, (a, b) in sorted(tally.items())}


def prior_check(ctx):
    """Do QBs with little history play below league average? (justifies PRIOR)."""
    lo, hi = [], []
    for (s, w, team), qbs in ctx.games.items():
        if s == CURRENT:
            continue
        for g, v in qbs.items():
            if v["db"] < 15:
                continue
            _, _, db = ctx.quality(g, s, w)
            lp, _ = ctx.league_rate(s, w)
            (lo if db < 60 else hi).append((v["pts"], v["db"], lp))
    def rate(xs):
        return round(sum(p for p, _, _ in xs) / sum(d for _, d, _ in xs) / (sum(l * d for _, d, l in xs) / sum(d for _, d, _ in xs)), 3)
    return {"little_history": {"n": len(lo), "pts_per_db_vs_league": rate(lo)},
            "established": {"n": len(hi), "pts_per_db_vs_league": rate(hi)}}


def cases(ctx):
    out = {}
    for team in ("LV", "PHI", "IND"):
        out[team] = {w: ctx.team_week(team, CURRENT, w) for w in range(2, 13)
                     if (CURRENT, w, team) in ctx.kickoffs}
    return out


def print_matrix(rep):
    for season, by in rep["matrix"].items():
        print(f"\n=== matrix walk-forward {season} (gain = MAE drop vs {'/'.join(v['baseline'] for v in by.values())}) ===")
        for pos, v in by.items():
            print(pos, "n", v["n"], "baseline", v["baseline"], v["baseline_mae"])
            for lab, x in v["variants"].items():
                print(f"   {lab:40s} mae {x['mae']:.4f} gain {x['gain']:+.4f} ± {x['se']:.4f} ({x['pct']:+.2f}%)"
                      + (f" c={x['c_mean']}" if "c_mean" in x else "")
                      + "".join(f" | {k} {x[k]['gain']:+.3f}±{x[k]['se']:.3f} n{x[k]['n']}" for k in ("downgrade", "new_qb", "player_downgrade") if k in x))


def print_summary(rep):
    print_matrix(rep)
    print("starter accuracy", rep["starter_accuracy"])
    print("prior", rep["prior"])
    for base in BASES:
        print(f"\n===== base: {base} =====")
        for fac, by in rep[base]["effects_2020_2025"].items():
            print(f"effect {fac:9s}", {p: f"{v['c']:+.3f}±{v['se']:.3f}" for p, v in by.items()})
        for fac, by in rep[base]["holdout"].items():
            print(f"holdout {fac:9s}", {p: f"{v['pooled_2021_2025']['mse_gain']:+.3f}±{v['pooled_2021_2025']['mse_se']:.3f}"
                                        f" mae {v['pooled_2021_2025']['mae_gain']:+.4f}±{v['pooled_2021_2025']['mae_se']:.4f}"
                                        for p, v in by.items()})
            print(f"   2025 only {fac:9s}", {p: (f"{v['by_season'][2025]['mse_gain']:+.3f}±{v['by_season'][2025]['mse_se']:.3f}"
                                               if 2025 in v["by_season"] else "-") for p, v in by.items()})
        for fac, by in rep[base]["confirm_2026"].items():
            print(f"2026 {fac:9s}", {p: f"{v['mse_gain']:+.3f}±{v['mse_se']:.3f} mae {v['mae_gain']:+.4f}±{v['mae_se']:.4f}"
                                     for p, v in by.items()})


if __name__ == "__main__":
    main()
