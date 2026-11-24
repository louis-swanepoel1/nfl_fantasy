"""Offline evaluation of the QB-context factors (numpy; not a runtime module).

    python scripts/qb_context_eval.py      # writes reports/qb_context.json, prints a summary (~5 min)

Every player-week from 2020 on (the decision matrix's cached rows) is joined to
qb_context.QBContext for its team-week. Two questions:

1. Effect sizes (2020-2025) and season-by-season holdout. Per position,
       actual = a + b*pred                 (baseline, refitted)
       actual = a + b*pred + c*pred*z      (z = one QB factor; "a|b" = a on top of b)
   against our own volume model (`vol`; `recent` for QBs) and Sleeper's
   projection. c is the fractional change in points per unit of z. Holdout:
   fit on every earlier season, score the next (2021-2025); then fit on
   2020-2025 and score 2026 Weeks 2-10 untouched.

2. The decision matrix itself, walk-forward as matrix.evaluate (each week fitted
   on everything before it): the design chosen per position in
   reports/design_selection.json, against the same design plus one QB factor, and
   against Sleeper's projection x (1 + c z). Selection on 2025 (Weeks 2-18), then
   confirmation on 2026 Weeks 2-10, untouched.

All SEs are clustered by team-game (stats.paired_diff / stats.game_cluster). The
bar for recommending a factor: more than 2 SE better and at least 0.5% of error,
on the selection season and again on the confirmation season.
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
import stats  # noqa: E402
from sources import FIRST_SEASON, ROOT, Fetcher  # noqa: E402

CURRENT = 2026
POSITIONS = ("WR", "TE", "RB", "QB")
GROUPS = {"WR": ("WR",), "TE": ("TE",), "REC": ("WR", "TE"), "RB": ("RB",), "QB": ("QB",)}
LINEAR_FACTORS = ("new_qb", "starts", "q", "epa", "delta", "pdelta", "form", "form_pts", "form|q")
BASES = ("vol", "sleeper")          # QB rows use `recent` in place of `vol`
BAR_Z, BAR_PCT = 2.0, 0.5           # recommend only above 2 SE and 0.5% of error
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
OPP: dict = {}                           # (season, week, team) -> opponent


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
    schedule = f.schedule_all()
    for g in schedule:
        s, w = int(g["season"]), int(g["week"])
        OPP[(s, w, g["home_team"])] = g["away_team"]
        OPP[(s, w, g["away_team"])] = g["home_team"]
    return Q.build(f, raw, schedule, league["scoring_settings"], CURRENT)


def window(gsis: str, s: int, w: int, n: int = 4) -> list[tuple[int, int, str]]:
    """His last n games before (s, w), this season and last: a stand-in for the role window."""
    return [g for g in PLAYER_GAMES.get(gsis or "", []) if (g[0] < s or g[0] == s and g[1] < w) and g[0] >= s - 1][-n:]


def cluster(r: dict) -> str:
    return stats.game_cluster(r["season"], r["week"], r["team"], OPP.get((r["season"], r["week"], r["team"])))


def gain(err_a, err_b, clusters, squared=False) -> dict:
    """B against A on the same rows: + = B more accurate. pct is of A's error."""
    d = stats.paired_diff(list(map(float, err_a)), list(map(float, err_b)), clusters, squared=squared)
    pct = 100 * d["mean"] / d["loss_a"] if d["loss_a"] else 0.0
    return {"gain": round(d["mean"], 4), "se": None if d["se"] is None else round(d["se"], 4),
            "z": None if d["z"] is None else round(d["z"], 2), "pct": round(pct, 2), "n": d["n"],
            "passes": bool(d["z"] is not None and d["z"] > BAR_Z and pct >= BAR_PCT)}


# ---------------------------------------------------------------------------
# Joining QB context to rows
# ---------------------------------------------------------------------------
def attach(rows, ctx):
    """Add the QB-context fields to matrix rows (as the chief of staff would)."""
    cache = {}
    out = []
    for r in rows:
        key = (r["team"], r["season"], r["week"])
        if key not in cache:
            cache[key] = ctx.team_week(*key)
        c = cache[key]
        if c["starter_gsis"] is None:
            continue
        pd = ctx.player_delta(r["team"], r["season"], r["week"], window(r.get("gsis"), r["season"], r["week"])) \
            if r.get("gsis") else None
        pd = c["quality_delta"] if pd is None else pd
        out.append({**r, "qb_new": float(c["new_qb"]), "qb_starts": c["starts_last6"] / 6.0,
                    "qb_quality": c["qb_quality"] - 1.0, "qb_epa": c["qb_epa"], "qb_delta": c["quality_delta"],
                    "qb_down": min(c["quality_delta"], 0.0), "qb_backup": 1.0 if c["quality_delta"] < -0.1 else 0.0,
                    "qb_pdelta": pd, "qb_pdown": min(pd, 0.0),
                    "qb_form": c["qb_form"] - 1.0, "qb_form_pts": c["qb_form_pts"] - 1.0,
                    "_cl": cluster(r)})
    return out


ZMAP = {"new_qb": "qb_new", "starts": "qb_starts", "q": "qb_quality", "epa": "qb_epa", "delta": "qb_delta",
        "pdelta": "qb_pdelta", "form": "qb_form", "form_pts": "qb_form_pts"}


# ---------------------------------------------------------------------------
# 1. Effect sizes and season-by-season holdout (linear recalibration)
# ---------------------------------------------------------------------------
def split(factor):
    """(baseline factors, full factors) for a spec like "form|q"."""
    extra, _, cond = factor.partition("|")
    return ((cond,) if cond else ()), ((cond, extra) if cond else (extra,))


def design(rows, factors):
    pred = np.array([r["_pred"] for r in rows])
    cols = [np.ones(len(rows)), pred] + [pred * np.array([r[ZMAP[z]] for r in rows]) for z in factors]
    return np.column_stack(cols)


def ols(X, y):
    return np.linalg.lstsq(X, y, rcond=None)[0]


def cluster_se(X, resid, groups):
    """Cluster-robust (CR1, by team-game) SEs for OLS coefficients."""
    bread = np.linalg.pinv(X.T @ X)
    idx = defaultdict(list)
    for i, g in enumerate(groups):
        idx[g].append(i)
    meat = np.zeros((X.shape[1], X.shape[1]))
    for ii in idx.values():
        s = X[ii].T @ resid[ii]
        meat += np.outer(s, s)
    G, n, k = len(idx), X.shape[0], X.shape[1]
    adj = G / (G - 1) * (n - 1) / (n - k) if G > 1 else 1.0
    return np.sqrt(np.diag(bread @ meat @ bread) * adj)


def prepare(rows, base):
    out = []
    for r in rows:
        if not r.get("played") or r.get("actual") is None:
            continue
        p = r.get("recent" if base == "vol" and r["pos"] == "QB" else base)
        if p is not None and p >= 3:
            out.append({**r, "_pred": float(p)})
    return out


def effect(rows, factor):
    base, full = split(factor)
    X = design(rows, full)
    y = np.array([r["actual"] for r in rows])
    beta = ols(X, y)
    se = cluster_se(X, y - X @ beta, [r["_cl"] for r in rows])
    return {"c": round(float(beta[-1]), 4), "se": round(float(se[-1]), 4), "t": round(float(beta[-1] / se[-1]), 2),
            "n": len(rows)}


def holdout(train, test, factor):
    """Signed test errors without and with the factor (both refitted on train)."""
    base, full = split(factor)
    y = np.array([r["actual"] for r in train])
    yt = np.array([r["actual"] for r in test])
    eb = design(test, base) @ ols(design(train, base), y) - yt
    bf = ols(design(train, full), y)
    return eb, design(test, full) @ bf - yt, float(bf[-1])


def linear_section(prepped, seasons):
    out = {"effects_2020_2025": {}, "holdout_2021_2025": {}, "selection_2025": {}, "confirm_2026": {}, "descriptive": {}}
    for g, poss in GROUPS.items():
        pooled = [r for s in seasons for r in prepped[s] if r["pos"] in poss]
        out["descriptive"][g] = descriptive(pooled)
        for fac in LINEAR_FACTORS:
            out["effects_2020_2025"].setdefault(fac, {})[g] = effect(pooled, fac)
            ea, eb, cl = [], [], []
            for t in range(FIRST_SEASON + 1, CURRENT):
                train = [r for s in range(FIRST_SEASON, t) for r in prepped[s] if r["pos"] in poss]
                test = [r for r in prepped[t] if r["pos"] in poss]
                a, b, _ = holdout(train, test, fac)
                ea.extend(a); eb.extend(b); cl.extend(r["_cl"] for r in test)
                if t == CURRENT - 1:
                    out["selection_2025"].setdefault(fac, {})[g] = {
                        "mae": gain(a, b, [r["_cl"] for r in test]), "mse": gain(a, b, [r["_cl"] for r in test], True)}
            out["holdout_2021_2025"].setdefault(fac, {})[g] = {"mae": gain(ea, eb, cl), "mse": gain(ea, eb, cl, True)}
            test = [r for r in prepped[CURRENT] if r["pos"] in poss]
            a, b, c = holdout(pooled, test, fac)
            out["confirm_2026"].setdefault(fac, {})[g] = {"mae": gain(a, b, [r["_cl"] for r in test]),
                                                          "mse": gain(a, b, [r["_cl"] for r in test], True), "c": round(c, 4)}
    return out


def descriptive(rows):
    """Actual / projected, summed, by QB situation."""
    out = {}
    for lab, sel in (("all", lambda r: True), ("new_qb", lambda r: r["qb_new"] == 1), ("same_qb", lambda r: r["qb_new"] == 0),
                     ("quality<0.9", lambda r: r["qb_quality"] < -0.1), ("quality>1.1", lambda r: r["qb_quality"] > 0.1),
                     ("downgrade>0.1", lambda r: r["qb_delta"] < -0.1), ("upgrade>0.1", lambda r: r["qb_delta"] > 0.1),
                     ("player_downgrade>0.1", lambda r: r["qb_pdelta"] < -0.1),
                     ("cold_form<0.85", lambda r: r["qb_form"] < -0.15), ("hot_form>1.15", lambda r: r["qb_form"] > 0.15)):
        rs = [r for r in rows if sel(r)]
        if rs:
            out[lab] = {"n": len(rs), "actual_over_pred": round(sum(r["actual"] for r in rs) / sum(r["_pred"] for r in rs), 3)}
    return out


# ---------------------------------------------------------------------------
# 2. The decision matrix, walk-forward
# ---------------------------------------------------------------------------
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
    return names, mu, sd, np.linalg.solve(A, Z.T @ (w * y))


def np_predict(m, r):
    import matrix as M
    names, mu, sd, beta = m
    x = np.array(M._vector(r, names))
    return max(float(beta[0] + ((x - mu) / sd) @ beta[1:]), 0.0)


def mult_fit(rows, positions, current, zs):
    """Sleeper x (1 + sum c_i z_i): c by season-weighted least squares on actual - sleeper."""
    from model import season_share
    data = [r for r in rows if r["pos"] in positions and r.get("played") and r.get("actual") is not None
            and r.get("sleeper") is not None]
    if not data:
        return np.zeros(len(zs))
    count = defaultdict(int)
    for r in data:
        count[r["season"]] += 1
    w = np.sqrt([season_share(r["season"], current) / count[r["season"]] for r in data])
    X = np.array([[r["sleeper"] * r[k] for k in zs] for r in data]) * w[:, None]
    y = np.array([r["actual"] - r["sleeper"] for r in data]) * w
    return np.linalg.lstsq(X, y, rcond=None)[0]


ADD_Z = ("qb_new", "qb_starts", "qb_quality", "qb_epa", "qb_down", "qb_pdown", "qb_backup", "qb_form", "qb_form_pts")
MULT_Z = (("qb_new",), ("qb_quality",), ("qb_epa",), ("qb_down",), ("qb_pdown",), ("qb_backup",), ("qb_form",),
          ("qb_form_pts",), ("qb_quality", "qb_form"))


def matrix_variants():
    """Per position: the chosen design first, then that design + one QB factor (ridge
    designs), then Sleeper x (1 + c z). ("fit", label, positions, factors) | ("raw", label) |
    ("mult", label, positions, zs)."""
    import matrix as M
    choice, helped = M.load_selection()
    out = {}
    for pos in POSITIONS:
        design = choice.get(pos, "all")
        sp = M.spec(design, pos, helped)
        if sp[0] == "raw":
            vs = [("raw", f"chosen: {design}")]
        else:
            _, members, names = sp
            vs = [("fit", f"chosen: {design}", members, list(names))]
            vs += [("fit", f"{design} + {z}", members, list(names) + [z]) for z in ADD_Z]
        vs += [("mult", "sleeper x (1 + " + " + ".join(f"c {z}" for z in zs) + ")", (pos,), zs) for zs in MULT_Z]
        out[pos] = vs
    return out


SUBSETS = {"downgrade": lambda r: r["qb_down"] < -0.1, "player_downgrade": lambda r: r["qb_pdown"] < -0.1,
           "new_qb": lambda r: r["qb_new"] == 1, "cold_form": lambda r: r["qb_form"] < -0.15}


def matrix_experiment(rows):
    import matrix as M
    variants = matrix_variants()
    out = {}
    for season, weeks in ((CURRENT - 1, range(2, 19)), (CURRENT, range(2, 11))):
        past = [r for s in range(FIRST_SEASON, season) for r in rows[s]]
        errs = defaultdict(lambda: defaultdict(list))
        coefs = defaultdict(lambda: defaultdict(list))
        kept = defaultdict(list)
        for w in weeks:
            train = past + [r for r in rows[season] if r["week"] < w]
            fitted = {}
            for r in rows[season]:
                if r["week"] != w or r["pos"] not in variants or not r.get("played") or r.get("actual") is None:
                    continue
                base = M.base_value(r)
                if max(r.get("sleeper") or 0, base or 0) < 3:
                    continue
                pos = r["pos"]
                sl = r["sleeper"] if r.get("sleeper") is not None else (base or 0.0)
                for v in variants[pos]:
                    if v[0] == "raw":
                        pred = sl if "sleeper" in v[1] else (base or 0.0)
                    elif v[0] == "mult":
                        key = ("mult", v[2], v[3])
                        if key not in fitted:
                            fitted[key] = mult_fit(train, v[2], season, v[3])
                        pred = max(sl * (1 + float(sum(c * r[z] for c, z in zip(fitted[key], v[3])))), 0.0)
                        coefs[pos][v[1]].append([round(float(c), 3) for c in fitted[key]])
                    else:
                        key = (v[2], tuple(v[3]))
                        if key not in fitted:
                            fitted[key] = np_fit(train, v[2], season, v[3])
                        pred = np_predict(fitted[key], r)
                    errs[pos][v[1]].append(pred - r["actual"])
                kept[pos].append(r)
        res = {}
        for pos, by in errs.items():
            labels = list(by)
            ref = by[labels[0]]
            cl = [r["_cl"] for r in kept[pos]]
            res[pos] = {"n": len(ref), "baseline": labels[0],
                        "baseline_mae": round(float(np.mean(np.abs(ref))), 4), "variants": {}}
            for lab in labels[1:]:
                x = gain(ref, by[lab], cl)
                x["mae"] = round(float(np.mean(np.abs(by[lab]))), 4)
                for name, sel in SUBSETS.items():
                    ii = [i for i, r in enumerate(kept[pos]) if sel(r)]
                    if len(ii) >= 5:
                        g = gain([ref[i] for i in ii], [by[lab][i] for i in ii], [cl[i] for i in ii])
                        x[name] = {k: g[k] for k in ("n", "gain", "se", "z")}
                if coefs[pos].get(lab):
                    x["coef_mean"] = [round(float(c), 3) for c in np.mean(coefs[pos][lab], axis=0)]
                res[pos]["variants"][lab] = x
        out[str(season)] = res
    return out


def verdict(mx):
    """Variants that clear the bar on 2025 (selection), and how they fare on 2026."""
    out = []
    for pos, v in mx[str(CURRENT - 1)].items():
        for lab, x in v["variants"].items():
            if x["passes"]:
                c = mx[str(CURRENT)][pos]["variants"].get(lab, {})
                out.append({"pos": pos, "variant": lab, "selection_2025": {k: x[k] for k in ("gain", "se", "z", "pct")},
                            "confirm_2026": {k: c.get(k) for k in ("gain", "se", "z", "pct")},
                            "confirmed": bool(c.get("passes"))})
    return out


# ---------------------------------------------------------------------------
# Diagnostics and case studies
# ---------------------------------------------------------------------------
def starter_accuracy(ctx):
    """How often the expected starter took the most dropbacks, by season and source."""
    tally = defaultdict(lambda: [0, 0])
    for (s, w, team) in ctx.games:
        if w < 2:
            continue
        g, src = ctx.expected_starter(team, s, w)
        hit = int(g == ctx.game_starter(s, w, team))
        for k in (f"{s}", f"src:{src}", "all"):
            tally[k][0] += hit; tally[k][1] += 1
    return {k: {"hit": round(a / b, 3), "n": b} for k, (a, b) in sorted(tally.items())}


def prior_check(ctx):
    """Do QBs with little history play below league average? (justifies PRIOR)."""
    lo, hi = [], []
    for (s, w, team), qbs in ctx.games.items():
        if s == CURRENT:
            continue
        for g, v in qbs.items():
            if v["db"] >= 15:
                lp, _ = ctx.league_rate(s, w)
                (lo if ctx.quality(g, s, w)[2] < 60 else hi).append((v["pts"], v["db"], lp))

    def rate(xs):
        db = sum(d for _, d, _ in xs)
        return round(sum(p for p, _, _ in xs) / db / (sum(l * d for _, d, l in xs) / db), 3)
    return {"little_history": {"n": len(lo), "pts_per_db_vs_league": rate(lo)},
            "established": {"n": len(hi), "pts_per_db_vs_league": rate(hi)}}


CASES = {"LV": ("Jack Bech", "Brock Bowers", "Tre Tucker"), "PHI": ("DeVonta Smith", "Dallas Goedert"),
         "IND": ("Tyler Warren",)}


def cases(f, ctx, league):
    """What the factors said before each 2026 game, beside Sleeper's projection and the result."""
    from actuals import score, week_projections, week_stats
    to_sleeper = {g: s for s, g in f.id_map().items()}
    pw = [r for r in f.player_weeks(CURRENT, CURRENT) if r["season_type"] == "REG"]
    gsis = {r["player_display_name"]: r["player_id"] for r in pw}
    tgt = {(r["player_id"], int(r["week"])): int(sources.num(r["targets"])) for r in pw}
    out = {}
    for team, names in CASES.items():
        weeks = {}
        for w in range(2, 13):
            if (CURRENT, w, team) not in ctx.kickoffs:
                continue
            c = ctx.team_week(team, CURRENT, w)
            act = ctx.game_starter(CURRENT, w, team)
            proj = week_projections(f, CURRENT, w)
            st = week_stats(f, CURRENT, w) if w <= 11 else {}
            players = {}
            for n in names:
                g = gsis.get(n)
                last = window(g, CURRENT, w, 1)
                if last and last[0][2] != team:   # traded away: not this team's case
                    continue
                sid = to_sleeper.get(g)
                p, s_ = proj.get(sid), st.get(sid)
                players[n] = {"sleeper": score(p, league["scoring_settings"]) if p else None,
                              "actual": score(s_, league["scoring_settings"]) if s_ else None,
                              "targets": tgt.get((g, w)),
                              "player_delta": ctx.player_delta(team, CURRENT, w, window(g, CURRENT, w))}
            weeks[w] = {**c, "actual_starter": ctx.names.get(act, act), "players": players}
        out[team] = weeks
    return out


def main():
    f = readonly_fetcher()
    cfg = json.loads((ROOT / "config.json").read_text())
    league = f.sleeper(f"/league/{cfg['league_id']}")
    ctx = build_context(f, league)
    seasons = list(range(FIRST_SEASON, CURRENT))
    rows = {s: attach([r for r in load_rows(s) if r["pos"] in POSITIONS], ctx) for s in seasons}
    rows[CURRENT] = attach([r for r in load_rows(CURRENT, range(2, 11)) if r["pos"] in POSITIONS], ctx)
    report = {"bar": {"z": BAR_Z, "pct_of_error": BAR_PCT}, "starter_accuracy": starter_accuracy(ctx),
              "prior": prior_check(ctx)}
    for base in BASES:
        prepped = {s: prepare(rs, base) for s, rs in rows.items()}
        report[base] = linear_section(prepped, seasons)
    report["matrix"] = matrix_experiment(rows)
    report["verdict"] = verdict(report["matrix"])
    report["cases"] = cases(f, ctx, league)
    OUT.write_text(json.dumps(report, indent=1))
    print_summary(report)


def _g(x):
    se = "-" if x["se"] is None else f"{x['se']:.3f}"
    return f"{x['gain']:+.3f}±{se} ({x['pct']:+.2f}%){' PASS' if x['passes'] else ''}"


def print_summary(rep):
    print("starter accuracy", rep["starter_accuracy"]["all"], "prior", rep["prior"])
    for base in BASES:
        b = rep[base]
        print(f"\n===== linear, base {base} =====")
        for fac in LINEAR_FACTORS:
            print(f"effect  {fac:9s}", {g: f"{v['c']:+.3f}±{v['se']:.3f}" for g, v in b["effects_2020_2025"][fac].items()})
            print(f"  hold  {fac:9s}", {g: _g(v["mae"]) for g, v in b["holdout_2021_2025"][fac].items()})
            print(f"  2025  {fac:9s}", {g: _g(v["mae"]) for g, v in b["selection_2025"][fac].items()})
            print(f"  2026  {fac:9s}", {g: _g(v["mae"]) for g, v in b["confirm_2026"][fac].items()})
    for season, by in rep["matrix"].items():
        print(f"\n===== matrix walk-forward {season} =====")
        for pos, v in by.items():
            print(pos, "n", v["n"], v["baseline"], v["baseline_mae"])
            for lab, x in v["variants"].items():
                sub = " | ".join(f"{k} {x[k]['gain']:+.3f}±{x[k]['se'] or 0:.3f} n{x[k]['n']}" for k in SUBSETS if k in x)
                print(f"   {lab:42s} {_g(x)}  c={x.get('coef_mean', '')}  | {sub}")
    print("\nverdict", json.dumps(rep["verdict"], indent=1))


if __name__ == "__main__":
    main()
