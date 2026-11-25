"""Offline evaluation: how good is a QB, how much does it move his receivers, and does it
improve our projections? (numpy; not a runtime module)

    python scripts/qb_quality_eval.py [metrics] [effects] [cases] [usage] [matrix]
                                       # no argument = all; writes reports/qb_quality.json

Protocol: rolling origin over 2021-2026 (scripts/protocol.py). Every season is predicted
week by week from earlier weeks only; any setting is chosen on the seasons before it.
SEs are paired and clustered by team-game (stats.paired_diff), or by receiver-season for
within-receiver slopes.

1. metrics  Which measure of "good" predicts what his receivers score next game?
            QB-game rows (the starter: most dropbacks, 15+), 2021-2026. Outcome: receivers'
            PPR points per target in that game / league (target-weighted), and team plays.
            Each measure (shrunk, point-in-time, qb_quality.QBQuality) is scored by its
            out-of-sample MSE reduction against the league average, fitted on earlier
            seasons. Also: prior strength k, opponent adjustment, the draft-round prior,
            year-to-year stability, and a combined index (ridge on every measure).
2. effects  Within-receiver effects: receiver-games 2020-2026, the game's starter rated
            before kickoff; receiver-season fixed effects; slopes of points per target,
            catch rate, yards per target, TD rate, targets per game, red-zone targets, and
            team plays / targets per game (team-season fixed effects).
3. cases    JSN with Darnold vs Geno Smith, DeVonta Smith with Hurts vs the backup, and
            the receivers with the biggest within-season QB changes.
4. usage    The usage model (vol = expected targets x points per target + rushing): points
            per target scaled by (QB now / QBs behind his recent targets)^e; team volume by
            the drive-extension index. Standalone, every skill row.
5. matrix   Decision-matrix factors (qb_good, qb_good_delta, qb_good_pts, vol_qb swap) in
            the own / own_split designs and the live designs (calibrate.py harness).
"""
from __future__ import annotations

import json
import math
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import qb_quality as Q  # noqa: E402
import stats  # noqa: E402
from sources import CACHE, FIRST_SEASON, ROOT, num  # noqa: E402

CURRENT = 2026
SEASONS = tuple(range(FIRST_SEASON, CURRENT + 1))
EVAL = tuple(range(FIRST_SEASON + 1, CURRENT + 1))
OUT = ROOT / "reports" / "qb_quality.json"
MIN_START_DB = 15
RESULTS: dict = {}


def log(*a):
    print(*a, flush=True)


# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------
def scoring() -> dict:
    cfg = json.loads((ROOT / "config.json").read_text())
    return json.loads((CACHE / f"sleeper_league_{cfg['league_id']}.json").read_text())["scoring_settings"]


def load_games() -> dict:
    pbp = {}
    for s in SEASONS:
        p = CACHE / f"qbq_pbp_{s}.json"
        if not p.exists():
            import gzip
            with gzip.open(CACHE / "pbp_raw" / f"play_by_play_{s}.csv.gz", "rt", newline="") as fh:
                agg = Q.aggregate_pbp(fh, scoring())
            p.write_text(json.dumps(agg, separators=(",", ":")))
        pbp[s] = json.loads(p.read_text())
    return Q.games_from_pbp(pbp)


def draft() -> dict:
    import csv
    out = {}
    with (CACHE / "calib_draft_picks.csv").open(newline="") as fh:
        for r in csv.DictReader(fh):
            if r.get("position") == "QB" and r.get("gsis_id"):
                out[r["gsis_id"]] = (int(r["season"]), int(r["round"]))
    return out


def starter_of(games, s, w, team):
    e = games.get((s, w, team))
    if not e or not e["qbs"]:
        return None, 0.0
    g = max(e["qbs"], key=lambda k: e["qbs"][k]["db"])
    return g, e["qbs"][g]["db"]


def qb_game_rows(games) -> list[dict]:
    """One row per team-game with a starter (most dropbacks, 15+): outcomes of that game."""
    rows = []
    for (s, w, team), e in sorted(games.items()):
        g, db = starter_of(games, s, w, team)   # 2020 rows train only (oos scores 2021+)
        if not g or db < MIN_START_DB:
            continue
        q = e["qbs"][g]
        t = e["team"]
        rows.append({"s": s, "w": w, "team": team, "opp": e["opp"], "g": g, "db": db,
                     "tgt": q["tgt"], "rec_pts": q["rec_pts"], "epa": q["epa"],
                     "plays": t["plays"], "team_tgt": t["tgt"], "team_rec": t["rec_pts"],
                     "share": db / max(t["db"], 1), "cl": stats.game_cluster(s, w, team, e["opp"])})
    return rows


# ---------------------------------------------------------------------------
# Generic helpers
# ---------------------------------------------------------------------------
def wls(X, y, w, ridge=0.0):
    Z = np.column_stack([np.ones(len(y)), X])
    P = np.eye(Z.shape[1]) * ridge
    P[0, 0] = 0
    return np.linalg.solve(Z.T @ (w[:, None] * Z) + P, Z.T @ (w * y))


def paired(ea, eb, cl, squared=False) -> dict:
    d = stats.paired_diff(list(map(float, ea)), list(map(float, eb)), list(cl), squared=squared)
    return {"gain": round(d["mean"], 5), "se": None if d["se"] is None else round(d["se"], 5),
            "z": None if d["z"] is None else round(d["z"], 2),
            "pct": round(100 * d["mean"] / d["loss_a"], 3) if d["loss_a"] else None, "n": d["n"],
            "mae_a": d["loss_a"], "mae_b": d["loss_b"]}


def cluster_slope(x, y, w, groups):
    """Weighted slope of y on x (both already demeaned within groups), CR1 SE by group."""
    x, y, w = map(np.asarray, (x, y, w))
    sxx = float((w * x * x).sum())
    if sxx <= 0:
        return {"slope": None, "se": None}
    b = float((w * x * y).sum()) / sxx
    e = y - b * x
    sc = defaultdict(float)
    for gi, v in zip(groups, w * x * e):
        sc[gi] += v
    G = len(sc)
    var = G / max(G - 1, 1) * sum(v * v for v in sc.values()) / sxx ** 2
    return {"slope": round(b, 4), "se": round(math.sqrt(var), 4), "z": round(b / math.sqrt(var), 2) if var > 0 else None,
            "n": int(len(x)), "groups": G}


def demean(vals, w, groups):
    vals, w = np.asarray(vals, float), np.asarray(w, float)
    sw, sv = defaultdict(float), defaultdict(float)
    for gi, v, k in zip(groups, vals, w):
        sw[gi] += k
        sv[gi] += k * v
    return np.array([v - sv[gi] / sw[gi] if sw[gi] else 0.0 for gi, v in zip(groups, vals)])


# ---------------------------------------------------------------------------
# 1. Which measure of "good"?
# ---------------------------------------------------------------------------
def features(qq: Q.QBQuality, rows) -> dict:
    """{metric: array of shrunk deviation from league} for each QB-game row (before kickoff)."""
    out = {m: np.zeros(len(rows)) for m in Q.METRICS}
    lg_ppt, lg_plays, dbw = np.zeros(len(rows)), np.zeros(len(rows)), np.zeros(len(rows))
    for i, r in enumerate(rows):
        m = qq.measures(r["g"], r["s"], r["w"])
        lg = qq.league(r["s"], r["w"])
        for k in Q.METRICS:
            out[k][i] = m["dev"][k]
        lg_ppt[i], lg_plays[i], dbw[i] = lg["ppt"], lg["plays"], m["db"]
    out["_lg_ppt"], out["_lg_plays"], out["_db"] = lg_ppt, lg_plays, dbw
    return out


def oos(rows, X, y, w, ridge=0.0, seasons=EVAL) -> dict:
    """Per season Y: fit y ~ X on seasons < Y (weighted), predict Y; squared-error gain vs the
    training mean (intercept only). Returns {season: paired, "pooled": paired, "r": corr}."""
    S = np.array([r["s"] for r in rows])
    cl = np.array([r["cl"] for r in rows])
    X = X.reshape(len(rows), -1)
    res = {}
    allA, allB, allC = [], [], []
    selA, selB, selC = [], [], []
    for Y in seasons:
        tr, te = S < Y, S == Y
        if not te.any() or tr.sum() < 50:
            continue
        mu, sd = X[tr].mean(0), X[tr].std(0)
        sd[sd == 0] = 1
        beta = wls((X[tr] - mu) / sd, y[tr], w[tr], ridge * w[tr].sum() / tr.sum())
        pred = beta[0] + ((X[te] - mu) / sd) @ beta[1:]
        base = np.average(y[tr], weights=w[tr])
        # weighted squared errors: each row's error x its weight (target-weighted MSE)
        ea = w[te] * (y[te] - base) ** 2
        eb = w[te] * (y[te] - pred) ** 2
        res[str(Y)] = paired(ea, eb, cl[te])
        allA += list(ea); allB += list(eb); allC += list(cl[te])
        if Y < CURRENT:
            selA += list(ea); selB += list(eb); selC += list(cl[te])
    res["pooled"] = paired(allA, allB, allC)
    res["sel"] = paired(selA, selB, selC)    # 2021-2025: what any choice is made on
    return res


def corr_w(x, y, w):
    mx, my = np.average(x, weights=w), np.average(y, weights=w)
    c = np.average((x - mx) * (y - my), weights=w)
    return float(c / math.sqrt(np.average((x - mx) ** 2, weights=w) * np.average((y - my) ** 2, weights=w)))


def metric_study(games, drf) -> dict:
    rows = qb_game_rows(games)
    log(f"QB-game rows: {len(rows)}")
    out = {"n": len(rows)}
    variants = {}
    t = time.time()
    for lab, kw in (("default", {}), ("no opponent adjustment", {"adjust_opp": False}),
                    ("k x 0.125", {"shrink": {m: v * 0.125 for m, v in Q.SHRINK.items()}}),
                    ("k x 0.25", {"shrink": {m: v * 0.25 for m, v in Q.SHRINK.items()}}),
                    ("k x 0.5", {"shrink": {m: v * 0.5 for m, v in Q.SHRINK.items()}}),
                    ("k x 2", {"shrink": {m: v * 2 for m, v in Q.SHRINK.items()}}),
                    ("k x 4", {"shrink": {m: v * 4 for m, v in Q.SHRINK.items()}}),
                    *[(f"k x 0.25, prior x{f:g}", {"shrink": {m: v * 0.25 for m, v in Q.SHRINK.items()},
                                                   "prior_dev": {g: {m: o * f for m, o in d.items()} for g, d in Q.PRIOR_DEV.items()}})
                      for f in (1.5, 2, 3)],
                    ("decay 0.15", {"decay": 0.15}), ("decay 0.6", {"decay": 0.6}), ("decay 0.9", {"decay": 0.9}),
                    ("no draft prior", {"prior_dev": {}})):
        qq = Q.QBQuality(games, drf, **kw)
        variants[lab] = features(qq, rows)
        log(f"  features {lab}: {time.time() - t:.0f}s")
    tgt = np.array([r["tgt"] for r in rows], float)
    F0 = variants["default"]
    y_ppt = np.array([r["rec_pts"] / r["tgt"] if r["tgt"] else 0 for r in rows]) / F0["_lg_ppt"]
    y_plays = np.array([r["plays"] for r in rows]) / F0["_lg_plays"]
    y_rec = np.array([r["team_rec"] for r in rows]) / (F0["_lg_ppt"] * 33.0)
    ones = np.ones(len(rows))
    y_tt = np.array([r["team_tgt"] for r in rows], float)
    outcomes = {"ppt": (y_ppt, tgt), "plays": (y_plays, ones), "team receiving pts": (y_rec, ones),
                "team targets": (y_tt / y_tt.mean(), ones)}
    single = {}
    for oname, (y, w) in outcomes.items():
        tab = {}
        for lab, F in variants.items():
            for m in Q.METRICS:
                if lab != "default" and oname != "ppt":
                    continue
                r_ = oos(rows, F[m], y, w)
                tab.setdefault(m, {})[lab] = {"pooled": r_["pooled"], "sel": r_["sel"],
                                              "seasons": {k: v["pct"] for k, v in r_.items() if k not in ("pooled", "sel")},
                                              "corr": round(corr_w(F[m], y, w), 4)}
        single[oname] = tab
    out["single"] = single
    # Combined index: ridge on every measure (default settings)
    names = list(Q.METRICS)
    Xall = np.column_stack([F0[m] for m in names])
    combos = {}
    for oname, (y, w) in outcomes.items():
        for ridge in (0.0, 1.0, 10.0):
            combos[f"{oname}: all measures, ridge {ridge:g}"] = oos(rows, Xall, y, w, ridge)["pooled"]
        for sub in (("ppt", "epa"), ("ppt", "epa", "fd"), ("ppt", "epa", "succ"), ("ppt", "epa", "pdb"),
                    ("ppt", "epa", "cpoe", "sack"), ("epa", "cpoe", "sack", "to", "air"),
                    ("ppt", "pdb", "anya"), ("plays", "ser", "fd", "ptsd"), ("pdb", "epa", "sack", "ser"),
                    ("sack", "pdb"), ("sack", "pdb", "plays"), ("ppt", "epa", "sack", "pdb", "plays")):
            X = np.column_stack([F0[m] for m in sub])
            r_ = oos(rows, X, y, w, 1.0)
            combos[f"{oname}: {'+'.join(sub)}"] = {**r_["pooled"], "sel_pct": r_["sel"]["pct"],
                                                   "seasons": {k: v["pct"] for k, v in r_.items() if k not in ("pooled", "sel")}}
    out["combined"] = combos
    # Fitted combination on 2020-2025 for the runtime constants (ridge 1, standardised)
    S = np.array([r["s"] for r in rows])
    fit = {}
    for oname, sub in (("ppt", COMBO_SET), ("team targets", VOL_SET)):
        y, w = outcomes[oname]
        tr = S < CURRENT
        X = np.column_stack([F0[m] for m in sub])[tr]
        mu, sd = X.mean(0), X.std(0)
        beta = wls((X - mu) / sd, y[tr], w[tr], 1.0 * w[tr].sum() / tr.sum())
        fit[oname] = {"intercept": round(float(beta[0]), 4),
                      "beta": {m: round(float(b), 4) for m, b in zip(sub, beta[1:])},
                      "sd": {m: round(float(v), 5) for m, v in zip(sub, sd)},
                      "mean_dev": {m: round(float(v), 5) for m, v in zip(sub, mu)}}
        # rolling-origin score of exactly this set (the combined index)
        fit[oname]["oos"] = oos(rows, np.column_stack([F0[m] for m in sub]), y, w, 1.0)
    out["combo_fit"] = fit
    out["prior"] = prior_table(rows, games, drf)
    out["stability"] = stability(games)
    return out


COMBO_SET = ("ppt", "epa")
VOL_SET = ("sack", "pdb", "plays")


def prior_table(rows, games, drf) -> dict:
    """Game rates of QBs with little history (under 150 weighted dropbacks before the game),
    by draft group, against the league: what the prior should be. ppt / pdb as a fraction of
    league, epa in EPA per dropback. Seasons before 2026 only (the runtime constants)."""
    qq = Q.QBQuality(games, drf, prior_dev={})
    acc = defaultdict(lambda: defaultdict(float))
    for r in rows:
        if r["s"] >= CURRENT:
            continue
        m = qq.measures(r["g"], r["s"], r["w"])
        grp = qq.group(r["g"], r["s"]) if m["db"] < 150 else "experienced"
        lg = qq.league(r["s"], r["w"])
        q = games[(r["s"], r["w"], r["team"])]["qbs"][r["g"]]
        a = acc[grp]
        a["n"] += 1
        a["ppt_n"] += q["rec_pts"]; a["ppt_d"] += lg["ppt"] * q["tgt"]
        a["pdb_n"] += q["pdb_pts"]; a["pdb_d"] += lg["pdb"] * q["db"]
        a["epa_n"] += q["epa"] - lg["epa"] * q["db"]; a["db"] += q["db"]
        a["sack_n"] += q["sack"]; a["sack_d"] += lg["sack"] * q["db"]
    return {g: {"n": int(a["n"]), "ppt": round(a["ppt_n"] / a["ppt_d"] - 1, 4), "pdb": round(a["pdb_n"] / a["pdb_d"] - 1, 4),
                "epa": round(a["epa_n"] / a["db"], 4), "sack": round(a["sack_n"] / a["sack_d"] - 1, 4)}
            for g, a in acc.items()}


def stability(games) -> dict:
    """Year-to-year correlation of each raw season rate (QBs with 250+ dropbacks both seasons)."""
    acc = defaultdict(lambda: defaultdict(float))
    for (s, w, team), e in games.items():
        tdb = sum(v["db"] for v in e["qbs"].values()) or 1
        for g, v in e["qbs"].items():
            d = Q._derive(v)
            a = acc[(g, s)]
            for m, (nk, dk, src, _) in Q.METRICS.items():
                if src == "qb":
                    a[m + "_n"] += d.get(nk, 0); a[m + "_d"] += d.get(dk, 0)
                elif v["db"] / tdb >= Q.START_SHARE:
                    a[m + "_n"] += e["team"].get(nk, 0); a[m + "_d"] += 1 if dk == "games" else e["team"].get(dk, 0)
            a["db"] += v["db"]
    out = {}
    for m in Q.METRICS:
        xs, ys = [], []
        for (g, s), a in acc.items():
            b = acc.get((g, s + 1))
            if b and a["db"] >= 250 and b["db"] >= 250 and a[m + "_d"] and b[m + "_d"]:
                xs.append(a[m + "_n"] / a[m + "_d"]); ys.append(b[m + "_n"] / b[m + "_d"])
        if len(xs) > 10:
            out[m] = {"r": round(float(np.corrcoef(xs, ys)[0, 1]), 3), "n": len(xs)}
    return out


# ---------------------------------------------------------------------------
# Rolling-origin index: for season Y, COMBO refitted on starters' games of seasons < Y
# ---------------------------------------------------------------------------
def rolling_combos(games, drf) -> dict:
    """{Y: combo dict (intercept + coef per measure)} for Y in 2021..2027 (2027 = all seasons;
    the runtime constants). Same fit as metric_study's combo_fit, in raw units."""
    rows = qb_game_rows(games)
    qq = Q.QBQuality(games, drf)
    F = features(qq, rows)
    S = np.array([r["s"] for r in rows])
    tgt = np.array([r["tgt"] for r in rows], float)
    y = np.array([r["rec_pts"] / r["tgt"] if r["tgt"] else 0 for r in rows]) / F["_lg_ppt"]
    out = {}
    for Y in list(EVAL) + [CURRENT + 1]:
        tr = S < Y
        X = np.column_stack([F[m] for m in COMBO_SET])[tr]
        mu, sd = X.mean(0), X.std(0)
        beta = wls((X - mu) / sd, y[tr], tgt[tr], 1.0 * tgt[tr].sum() / tr.sum())
        coef = {m: float(b / s_) for m, b, s_ in zip(COMBO_SET, beta[1:], sd)}
        coef["intercept"] = float(beta[0] - sum(coef[m] * u for m, u in zip(COMBO_SET, mu)))
        out[Y] = coef
    return out


class Rated:
    """Index of any QB at any (s, w) with the combo fitted on seasons before s."""

    def __init__(self, games, drf, combos):
        self.qq = Q.QBQuality(games, drf)
        self.combos = combos
        self._m: dict = {}

    def index(self, g, s, w):
        key = (g, s, w)
        if key not in self._m:
            c = self.combos.get(s, self.combos[min(self.combos)])
            self._m[key] = self.qq._combine(g, s, w, c) if g else 1.0
        return self._m[key]

    def mix(self, qbs: dict, s, w):
        tot = sum(qbs.values())
        return sum(v * self.index(g, s, w) for g, v in qbs.items()) / tot if tot else None


# ---------------------------------------------------------------------------
# 2. Effects on receivers (within receiver), and on team volume (within team-season)
# ---------------------------------------------------------------------------
def receiver_games(games) -> list[dict]:
    import qb_context_eval as QE
    f = QE.readonly_fetcher()
    out = []
    for s in SEASONS:
        for r in f.player_weeks(s, CURRENT):
            if r.get("season_type", "REG") != "REG" or r["position"] not in ("WR", "TE", "RB"):
                continue
            w = int(r["week"])
            tg, ca = num(r["targets"]), num(r["carries"])
            if tg + ca <= 0:
                continue
            e = games.get((s, w, r["team"]))
            if not e:
                continue
            g, db = starter_of(games, s, w, r["team"])
            tdb = sum(v["db"] for v in e["qbs"].values()) or 1
            rec, yds, td = num(r["receptions"]), num(r["receiving_yards"]), num(r["receiving_tds"])
            out.append({"s": s, "w": w, "team": r["team"], "gsis": r["player_id"], "name": r["player_display_name"],
                        "pos": r["position"], "tgt": tg, "rec": rec, "yds": yds, "td": td,
                        "rpts": rec + 0.1 * yds + 6 * td, "pts": num(r["fantasy_points_ppr"]),
                        "qb": g, "qb_db": db, "clean": bool(g) and db >= MIN_START_DB and db / tdb >= Q.START_SHARE,
                        "team_tgt": e["team"]["tgt"], "cl": stats.game_cluster(s, w, r["team"], e["opp"])})
    out.sort(key=lambda x: (x["s"], x["w"]))
    return out


def effects(games, rated: Rated, rg, at_start: bool = True) -> dict:
    """at_start: each QB rated as he entered the season (week 1), so the rating cannot drift with
    the very games being compared (a within-season rating partly reflects the same receivers)."""
    out = {}
    clean = [x for x in rg if x["clean"]]
    for x in clean:
        x["idx"] = rated.index(x["qb"], x["s"], 1 if at_start else x["w"])
    for pos_lab, poss in (("WR", ("WR",)), ("TE", ("TE",)), ("RB", ("RB",)), ("WR+TE", ("WR", "TE"))):
        xs = [x for x in clean if x["pos"] in poss]
        grp = [(x["gsis"], x["s"], x["team"]) for x in xs]
        idx = np.array([x["idx"] for x in xs])
        tg = np.array([x["tgt"] for x in xs], float)
        res = {"n_games": len(xs)}
        has = tg > 0
        sub = [x for x, h in zip(xs, has) if h]
        g2 = [k for k, h in zip(grp, has) if h]
        w2 = tg[has]
        xi = demean(idx[has], w2, g2)
        for lab, vals in (("ppt", [x["rpts"] / x["tgt"] for x in sub]), ("catch rate", [x["rec"] / x["tgt"] for x in sub]),
                          ("yards per target", [x["yds"] / x["tgt"] for x in sub]), ("TD per target", [x["td"] / x["tgt"] for x in sub])):
            v = np.array(vals)
            res[lab] = {**cluster_slope(xi, demean(v, w2, g2), w2, g2), "mean": round(float(np.average(v, weights=w2)), 4)}
        # targets per game (all his games with a touch), equal weight
        ones = np.ones(len(xs))
        xi_all = demean(idx, ones, grp)
        for lab, vals in (("targets per game", tg), ("receiving pts per game", np.array([x["rpts"] for x in xs])),
                          ("target share", np.array([x["tgt"] / max(x["team_tgt"], 1) for x in xs]))):
            res[lab] = {**cluster_slope(xi_all, demean(vals, ones, grp), ones, grp), "mean": round(float(vals.mean()), 4)}
        # only receiver-seasons with a QB change (two starters, 2+ games each)
        by = defaultdict(lambda: defaultdict(int))
        for x in sub:
            by[(x["gsis"], x["s"], x["team"])][x["qb"]] += 1
        chg = {k for k, v in by.items() if sum(1 for n in v.values() if n >= 2) >= 2}
        sel = np.array([k in chg for k in g2])
        if sel.sum() > 50:
            gg = [k for k, s_ in zip(g2, sel) if s_]
            v = np.array([x["rpts"] / x["tgt"] for x in sub])[sel]
            res["ppt, QB-change receiver-seasons only"] = {
                **cluster_slope(demean(idx[has][sel], w2[sel], gg), demean(v, w2[sel], gg), w2[sel], gg),
                "receiver_seasons": len(chg)}
        out[pos_lab] = res
    # Team volume within team-season
    tg_rows = []
    for (s, w, team), e in games.items():
        g, db = starter_of(games, s, w, team)
        tdb = sum(v["db"] for v in e["qbs"].values()) or 1
        if not g or db < MIN_START_DB or db / tdb < Q.START_SHARE or s < FIRST_SEASON:
            continue
        t = e["team"]
        tg_rows.append({"grp": (team, s), "idx": rated.index(g, s, 1 if at_start else w), "vidx": rated.qq.vol_index(g, s, 1 if at_start else w),
                        "tgt": t["tgt"], "plays": t["plays"], "drives": t["drives"], "rz": t["rz_drives"],
                        "pts": t["pts"], "rec_pts": t["rec_pts"], "db": t["db"]})
    grp = [r["grp"] for r in tg_rows]
    ones = np.ones(len(tg_rows))
    team = {}
    for xname in ("idx", "vidx"):
        xi = demean([r[xname] for r in tg_rows], ones, grp)
        team[xname] = {k: {**cluster_slope(xi, demean([r[k] for r in tg_rows], ones, grp), ones, grp),
                           "mean": round(float(np.mean([r[k] for r in tg_rows])), 3)}
                       for k in ("tgt", "plays", "drives", "rz", "pts", "rec_pts", "db")}
    out["team (within team-season)"] = team
    out["spread"] = index_spread(games, rated)
    return out


def index_spread(games, rated: Rated) -> dict:
    """Average index of the top-5, middle and bottom-5 starters in a week (2021-2026 weeks 2-17)."""
    top, bot, mid, sd = [], [], [], []
    for s in EVAL:
        for w in range(2, 18):
            v = sorted(rated.index(starter_of(games, s, w - 1, t)[0], s, w)
                       for (ss, ww, t) in games if ss == s and ww == w - 1 and starter_of(games, s, w - 1, t)[0])
            if len(v) < 20:
                continue
            top.append(np.mean(v[-5:])); bot.append(np.mean(v[:5])); mid.append(np.median(v)); sd.append(np.std(v))
    return {"top5": round(float(np.mean(top)), 4), "bottom5": round(float(np.mean(bot)), 4),
            "median": round(float(np.mean(mid)), 4), "sd": round(float(np.mean(sd)), 4)}


# ---------------------------------------------------------------------------
# 3. Case studies
# ---------------------------------------------------------------------------
CASES = ("Jaxon Smith-Njigba", "DeVonta Smith", "A.J. Brown", "Ja'Marr Chase", "Garrett Wilson", "Drake London",
         "CeeDee Lamb", "Davante Adams", "Tee Higgins", "Mike Evans", "Chris Olave", "George Pickens", "Brock Bowers")


def case_table(rg, rated: Rated, names=CASES, auto=6) -> dict:
    by = defaultdict(list)
    for x in rg:
        by[x["name"]].append(x)
    out = {}

    def summarize(xs):
        per = defaultdict(list)
        for x in xs:
            per[(x["s"], x["team"], rated.qq.names.get(x["qb"], x["qb"]) if x["qb"] else "?")].append(x)
        tab = []
        for (s, team, qn), gl in sorted(per.items()):
            t = sum(x["tgt"] for x in gl)
            tab.append({"season": s, "team": team, "qb": qn, "games": len(gl),
                        "qb_index": round(float(np.mean([rated.index(x["qb"], x["s"], x["w"]) for x in gl])), 3),
                        "tgt_pg": round(t / len(gl), 1), "ppt": round(sum(x["rpts"] for x in gl) / t, 2) if t else None,
                        "catch": round(sum(x["rec"] for x in gl) / t, 3) if t else None,
                        "ypt": round(sum(x["yds"] for x in gl) / t, 2) if t else None,
                        "td_pt": round(sum(x["td"] for x in gl) / t, 3) if t else None,
                        "ppr_pg": round(float(np.mean([x["pts"] for x in gl])), 1)})
        return tab
    for n in names:
        if n in by:
            out[n] = summarize([x for x in by[n] if x["clean"] and x["s"] >= 2022 or n == "Jaxon Smith-Njigba" and x["clean"]])
    # the biggest within-season QB changes for high-volume receivers
    seasons = defaultdict(lambda: defaultdict(list))
    for x in rg:
        if x["clean"] and x["pos"] in ("WR", "TE"):
            seasons[(x["name"], x["s"], x["team"])][x["qb"]].append(x)
    cands = []
    for k, qbs in seasons.items():
        big = {q: v for q, v in qbs.items() if len(v) >= 4}
        if len(big) < 2:
            continue
        ix = {q: np.mean([rated.index(q, x["s"], x["w"]) for x in v]) for q, v in big.items()}
        gap = max(ix.values()) - min(ix.values())
        vol = sum(x["tgt"] for v in big.values() for x in v) / sum(len(v) for v in big.values())
        if vol >= 6:
            cands.append((gap, k))
    cands.sort(reverse=True)
    auto_out = {}
    for gap, (name, s, team) in cands[:auto]:
        auto_out[f"{name} {s} {team}"] = [r for r in summarize([x for q in seasons[(name, s, team)].values() for x in q])]
    out["_biggest QB changes"] = auto_out
    # pooled: all receiver-seasons with two starters (4+ games each): the better-QB half vs the worse
    d_ppt, d_tpg, d_idx, d_pts = [], [], [], []
    for k, qbs in seasons.items():
        big = {q: v for q, v in qbs.items() if len(v) >= 3}
        if len(big) < 2:
            continue
        ix = {q: np.mean([rated.index(q, x["s"], 1) for x in v]) for q, v in big.items()}
        hi, lo = max(ix, key=ix.get), min(ix, key=ix.get)
        th, tl = sum(x["tgt"] for x in big[hi]), sum(x["tgt"] for x in big[lo])
        if not th or not tl:
            continue
        d_idx.append(ix[hi] - ix[lo])
        d_ppt.append(sum(x["rpts"] for x in big[hi]) / th - sum(x["rpts"] for x in big[lo]) / tl)
        d_tpg.append(th / len(big[hi]) - tl / len(big[lo]))
        d_pts.append(np.mean([x["pts"] for x in big[hi]]) - np.mean([x["pts"] for x in big[lo]]))
    n = len(d_idx)
    se = lambda v: float(np.std(v, ddof=1) / math.sqrt(len(v)))  # noqa: E731
    out["_better vs worse QB, same receiver-season"] = {
        "receiver_seasons": n, "index_gap": round(float(np.mean(d_idx)), 3),
        "ppt_gain": [round(float(np.mean(d_ppt)), 3), round(se(d_ppt), 3)],
        "targets_pg_gain": [round(float(np.mean(d_tpg)), 2), round(se(d_tpg), 2)],
        "ppr_pg_gain": [round(float(np.mean(d_pts)), 2), round(se(d_pts), 2)]}
    return out


# ---------------------------------------------------------------------------
# 4-5. Usage model and decision matrix (calibrate.py harness)
# ---------------------------------------------------------------------------
TEAM_TGT_SLOPE = 14.0   # team targets per game per unit of index, within team-season (effects: 14.3 +/- 5.9)
PPT_SHRINK = 30.0


def ppt_table(rg):
    """{(gsis, s, w): his points per target before (s, w)}: this season + last at half weight,
    shrunk by 30 targets toward last season's position average (point-in-time)."""
    pos_acc = defaultdict(lambda: [0.0, 0.0])
    for x in rg:
        pos_acc[(x["s"] + 1, x["pos"])][0] += x["rpts"]; pos_acc[(x["s"] + 1, x["pos"])][1] += x["tgt"]
    pos_ppt = {k: v[0] / v[1] for k, v in pos_acc.items() if v[1]}
    by = defaultdict(list)
    for x in rg:
        by[x["gsis"]].append(x)
    return by, pos_ppt


def player_ppt(by, pos_ppt, gsis, pos, s, w):
    t = p = 0.0
    for x in by.get(gsis, []):
        if x["s"] == s and x["w"] < w:
            t += x["tgt"]; p += x["rpts"]
        elif x["s"] == s - 1:
            t += 0.5 * x["tgt"]; p += 0.5 * x["rpts"]
    m = pos_ppt.get((s, pos), {"WR": 1.75, "TE": 1.75, "RB": 1.5}.get(pos, 1.7))
    return (p + PPT_SHRINK * m) / (t + PPT_SHRINK)


def behind(by, games, gsis, s, w, n=4) -> dict:
    """{qb: weight} over his last n games before (s, w) (this season and last): his targets
    (at least 1) x each QB's share of that team-game's dropbacks."""
    prior = [x for x in by.get(gsis, []) if (x["s"] == s and x["w"] < w or x["s"] == s - 1)][-n:]
    out = defaultdict(float)
    for x in prior:
        e = games.get((x["s"], x["w"], x["team"]))
        if not e:
            continue
        tdb = sum(v["db"] for v in e["qbs"].values()) or 1
        for q, v in e["qbs"].items():
            out[q] += max(x["tgt"], 1.0) * v["db"] / tdb
    return dict(out)


def attach_qb(D, games, rated: Rated, rg, ctx) -> dict:
    """D.extra columns: qb_good, qb_good_delta, qb_good_pts, qb_vol_pts, vol_qb (+ helpers)."""
    import matrix as M  # noqa: F401
    cache = {}
    for w_ in sorted({(int(s), int(w)) for s, w in zip(D.season, D.week)}):
        s, w = w_
        for p in sorted(CACHE.glob(f"matrix_rows_{s}_{w:02d}.json")):
            for r in json.loads(p.read_text()):
                cache[(r["season"], r["week"], r.get("sleeper_id"), r["pos"], r["team"])] = r
    by, pos_ppt = ppt_table(rg)
    n = D.n
    cols = {k: np.zeros(n) for k in ("qb_good", "qb_good_delta", "qb_good_pts", "qb_vol_pts", "qb_good_lg_pts",
                                     "idx_now", "idx_then", "ppt_i", "exp_tgt", "share")}
    cols["vol_qb"] = np.array(D.col("vol"), float).copy()
    starter_cache = {}
    miss = 0
    for i, r in enumerate(D.rows):
        s, w, pos, team = r["season"], r["week"], r["pos"], r["team"]
        if pos not in ("QB", "RB", "WR", "TE"):
            continue
        c = cache.get((s, w, r.get("sleeper_id"), pos, team))
        gsis = c.get("gsis") if c else None
        if pos == "QB":
            if gsis:
                cols["qb_good"][i] = rated.index(gsis, s, w) - 1.0
            continue
        key = (team, s, w)
        if key not in starter_cache:
            starter_cache[key] = ctx.expected_starter(team, s, w)[0]
        st = starter_cache[key]
        now = rated.index(st, s, w) if st else 1.0
        if not gsis:
            miss += 1
            cols["qb_good"][i] = now - 1.0
            continue
        bq = behind(by, games, gsis, s, w)
        then = rated.mix(bq, s, w) if bq else None
        then = now if then is None else then
        et = float(c.get("exp_targets") or 0.0)
        sh = float(c.get("share") or 0.0)
        ppt = player_ppt(by, pos_ppt, gsis, pos, s, w)
        ratio = now / max(then, 0.5) - 1.0
        cols["qb_good"][i] = now - 1.0
        cols["qb_good_delta"][i] = now - then
        cols["qb_good_pts"][i] = et * ppt * ratio
        cols["qb_good_lg_pts"][i] = et * ppt * (now - 1.0)
        cols["qb_vol_pts"][i] = sh * TEAM_TGT_SLOPE * (now - then) * ppt
        cols["idx_now"][i], cols["idx_then"][i], cols["ppt_i"][i], cols["exp_tgt"][i], cols["share"][i] = now, then, ppt, et, sh
    cols["vol_qb"] = cols["vol_qb"] + cols["qb_good_pts"]
    cols["vol_qb_v"] = cols["vol_qb"] + cols["qb_vol_pts"]
    # Upgrades only: Sleeper under-reacts to a better QB, not to a worse one (usage _residuals)
    cols["qb_up"] = np.maximum(cols["qb_good_delta"], 0.0)
    cols["qb_up_pts"] = np.maximum(cols["qb_good_pts"], 0.0) + np.maximum(cols["qb_vol_pts"], 0.0)
    D.extra.update(cols)
    log(f"attached QB columns ({miss} skill rows without a gsis)")
    return cols


def usage_study(D, cols) -> dict:
    """Standalone: the usage model's vol against vol with the QB terms, graded skill rows."""
    import calibrate as C
    import protocol as P
    vol = np.maximum(np.array(D.col("vol"), float), 0.0)
    variants = {
        "efficiency vs QBs behind his targets, x1": vol + cols["qb_good_pts"],
        "efficiency vs QBs behind his targets, x0.5": vol + 0.5 * cols["qb_good_pts"],
        "efficiency vs league (double counts his own history)": vol + cols["qb_good_lg_pts"],
        "efficiency x1 + team volume": vol + cols["qb_good_pts"] + cols["qb_vol_pts"],
        "team volume only": vol + cols["qb_vol_pts"],
        "upgrades only (efficiency + volume)": vol + cols["qb_up_pts"],
    }
    out = {}
    for pos in ("RB", "WR", "TE"):
        mask = D.graded & (D.pos == pos) & np.isin(D.season, EVAL) & (D.week <= C.PROTO_LAST)
        res = {}
        for lab, v in variants.items():
            per = C.by_season(D, vol, np.maximum(v, 0.0), mask, EVAL)
            res[lab] = P.adopt(per)
        # QB-change rows only: the expected starter differs from the QBs behind his window by 0.03+
        chg = mask & (np.abs(cols["qb_good_delta"]) >= 0.03)
        res["_QB-change rows (|delta| >= 0.03)"] = {
            "n": int(chg.sum()),
            "efficiency x1": P.adopt(C.by_season(D, vol, np.maximum(variants["efficiency vs QBs behind his targets, x1"], 0), chg, EVAL))}
        # Does Sleeper (or our vol) already price the QB? Residual slopes on the QB terms,
        # clustered by team-game, and actual / projected by bins of the QB delta.
        resid = {}
        for bname, base in (("sleeper", D.sleeper), ("vol", vol)):
            mm = mask & ~np.isnan(base)
            r_ = D.actual[mm] - base[mm]
            for x in ("qb_good_delta", "qb_good_pts", "qb_good"):
                xc = cols[x][mm] - cols[x][mm].mean()
                resid[f"{bname} ~ {x}"] = cluster_slope(xc, r_ - r_.mean(), np.ones(int(mm.sum())), list(D.cluster[mm]))
            dl = cols["qb_good_delta"][mm]
            resid[f"{bname}: actual/projected by delta"] = {
                f"[{lo},{hi})": {"n": int(((dl >= lo) & (dl < hi)).sum()),
                                 "ratio": round(float(D.actual[mm][(dl >= lo) & (dl < hi)].sum()
                                                      / max(base[mm][(dl >= lo) & (dl < hi)].sum(), 1e-9)), 3)}
                for lo, hi in ((-1, -0.08), (-0.08, -0.03), (-0.03, 0.03), (0.03, 0.08), (0.08, 1))}
        res["_residuals"] = resid
        out[pos] = res
    return out


def matrix_study(D, log_=log) -> dict:
    """Decision-matrix variants, walk-forward 2021-2026 (calibrate.walk_seasons)."""
    import calibrate as C
    import matrix as M
    import protocol as P
    choice, helped = M.load_selection()
    QBX = {"QB": ["qb_good"]}
    sets = {
        "+qb_good": {"skill": ["qb_good"], **QBX},
        "+qb_good_delta": {"skill": ["qb_good_delta"]},
        "+qb_good_pts": {"skill": ["qb_good_pts"]},
        "+qb_good_pts+qb_vol_pts": {"skill": ["qb_good_pts", "qb_vol_pts"]},
        "+all QB terms": {"skill": ["qb_good", "qb_good_delta", "qb_good_pts", "qb_vol_pts"], **QBX},
        "+qb_up (upgrades only)": {"skill": ["qb_up", "qb_up_pts"]},
    }
    swaps = {"vol -> vol_qb": {"vol": "vol_qb"}, "vol -> vol_qb + team volume": {"vol": "vol_qb_v"}}
    out = {}
    for fam in ("own", "own_split", "live"):
        def base_fn(pos, fam=fam):
            d = choice.get(pos, "all") if fam == "live" else fam
            return C.design_fn(d, helped)(pos)
        models = {"base": base_fn}
        for lab, ex in sets.items():
            models[lab] = (lambda pos, fam=fam, ex=ex: C.design_fn(choice.get(pos, "all") if fam == "live" else fam,
                                                                  helped, extra=ex)(pos))
        for lab, sw in swaps.items():
            models[lab] = (lambda pos, fam=fam, sw=sw: C.design_fn(choice.get(pos, "all") if fam == "live" else fam,
                                                                  helped, swap=sw)(pos))
        t = time.time()
        preds = C.walk_seasons(D, models, EVAL)
        log_(f"  matrix {fam}: {time.time() - t:.0f}s")
        res = {}
        for pos in ("QB", "RB", "WR", "TE"):
            mask = C.group_mask(D, pos) & ~np.isnan(preds["base"])
            pr = {}
            for lab in models:
                if lab == "base":
                    continue
                per = C.by_season(D, preds["base"], preds[lab], mask, EVAL)
                a = P.adopt(per)
                if a["pooled"]["n"]:
                    pr[lab] = a
            if pos != "QB":   # the same, on QB-change rows only (|delta| >= 0.03)
                chg = mask & (np.abs(D.extra["qb_good_delta"]) >= 0.03)
                pr["_qb_change_rows"] = {lab: P.pooled(C.by_season(D, preds["base"], preds[lab], chg, EVAL))
                                         for lab in models if lab != "base"}
            pr["_design"] = choice.get(pos, "all") if fam == "live" else fam
            pr["_base_mae"] = {s: C.summary(D, preds["base"], mask & (D.season == s)).get("mae") for s in EVAL}
            res[pos] = pr
        # Our own vs Sleeper with and without the best QB term (gap closed?)
        sl = np.maximum(np.where(np.isnan(D.sleeper), D.base, D.sleeper), 0)
        gap = {}
        for pos in ("QB", "RB", "WR", "TE"):
            mask = C.group_mask(D, pos) & ~np.isnan(preds["base"])
            gap[pos] = {lab: P.pooled(C.by_season(D, sl, preds[lab], mask, EVAL))
                        for lab in ("base", "+qb_good_pts", "+all QB terms", "vol -> vol_qb")}
        res["_vs_sleeper"] = gap
        out[fam] = res
    return out


def load_matrix_data():
    import calibrate as C
    rows = C.load_rows()
    D = C.Data(rows, C.opponents())
    return D


def expected_starters():
    import qb_context_eval as QE
    f = QE.readonly_fetcher()
    cfg = json.loads((ROOT / "config.json").read_text())
    league = f.sleeper(f"/league/{cfg['league_id']}")
    return QE.build_context(f, league)


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------
def save():
    old = json.loads(OUT.read_text()) if OUT.exists() else {}
    old.update(RESULTS)
    OUT.write_text(json.dumps(old, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)))


def main():
    want = set(sys.argv[1:]) or {"metrics", "effects", "cases", "usage", "matrix"}
    t = time.time()
    games = load_games()
    drf = draft()
    log(f"games {len(games)} ({time.time() - t:.0f}s)")
    if "metrics" in want:
        RESULTS["metrics"] = metric_study(games, drf)
        save()
    if want & {"effects", "cases", "usage", "matrix"}:
        combos = rolling_combos(games, drf)
        RESULTS["combos"] = {str(k): {m: round(v, 5) for m, v in c.items()} for k, c in combos.items()}
        rated = Rated(games, drf, combos)
        rg = receiver_games(games)
        log(f"receiver games {len(rg)} ({time.time() - t:.0f}s)")
    if "effects" in want:
        RESULTS["effects"] = effects(games, rated, rg)
        RESULTS["effects_in_season_rating"] = effects(games, rated, rg, at_start=False)
        save()
        log(f"effects ({time.time() - t:.0f}s)")
    if "cases" in want:
        RESULTS["cases"] = case_table(rg, rated)
        save()
    if want & {"usage", "matrix"}:
        ctx = expected_starters()
        D = load_matrix_data()
        log(f"matrix rows {D.n} ({time.time() - t:.0f}s)")
        cols = attach_qb(D, games, rated, rg, ctx)
        RESULTS["usage"] = usage_study(D, cols)
        save()
        log(f"usage ({time.time() - t:.0f}s)")
        if "matrix" in want:
            RESULTS["matrix"] = matrix_study(D)
            save()
    log(f"done {time.time() - t:.0f}s")


if __name__ == "__main__":
    main()
