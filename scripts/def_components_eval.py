"""Offline evaluation of the component DEF projection (numpy; not a runtime module).

    python scripts/def_components_eval.py            # writes reports/def_components.json

1. Decomposition: league points by component (Sleeper DEF stat lines, 2020-2026), each
   component's mean, SD and how much of it is predictable out of sample.
2. Sacks and INTs: QB vs offensive line vs defense (season-to-season, QBs who changed
   teams, backups behind the same line), pressure-to-sack vs pressure rate, OL starters out.
3. Rolling origin 2021-2026 (each season walk-forward, fitted only on earlier games): the
   component model against the current DefenseModel, the board's DEF design, Sleeper, and
   the current model + single new terms; protocol.adopt; stream decisions (rule 8).
4. Live: 2026 Week 12.
"""
from __future__ import annotations

import argparse
import gzip
import json
import math
import pickle
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import def_components as DC  # noqa: E402
import protocol  # noqa: E402
import stats  # noqa: E402
import status as AV  # noqa: E402
from sources import CACHE, FIRST_SEASON, ROOT, nflverse_team  # noqa: E402

CURRENT = 2026
OUT = ROOT / "reports" / "def_components.json"
SCRATCH = Path("/tmp/claude-0/-home-user-nfl-fantasy/49b152fd-9444-5709-ad69-3ddcc86b5199/scratchpad")
LEAGUES = {2023: "989901107994345472", 2024: "1049438427567071232", 2025: "1180793812712361984",
           2026: "1313900125680054272"}
STREAM_MARGIN = 1.5
QB_MIN_DB = 150      # dropbacks for a QB-team-season to count in the QB-vs-line comparisons


def log(*a):
    print(f"[{time.strftime('%H:%M:%S')}]", *a, flush=True)


# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------
def load(rebuild=False):
    pk = SCRATCH / "def_comp_data.pkl"
    if pk.exists() and not rebuild:
        return pickle.loads(pk.read_bytes())
    import qb_context_eval as QE
    f = QE.readonly_fetcher()
    cfg = json.loads((ROOT / "config.json").read_text())
    league = f.sleeper(f"/league/{cfg['league_id']}")
    sched = f.schedule_all()
    pbp = {s: json.loads((CACHE / f"qbproj_pbp_{s}.json").read_text()) for s in range(FIRST_SEASON, CURRENT + 1)}
    tw = {s: f.team_weeks(s, CURRENT) for s in range(FIRST_SEASON, CURRENT + 1)}
    extra = {s: DC.load_extra(f, s, CURRENT) for s in range(FIRST_SEASON, CURRENT + 1)}
    pfr_map = f.pfr_map()
    log("raw loaded")
    hist = DC.History(pbp, tw, sched, extra, pfr_map)
    log("history built")
    ctx = QE.build_context(f, league)
    log("qb context built")
    import def_absences as DA
    absn = DA.Absences({s: DA.load_season(f, s, CURRENT) for s in range(FIRST_SEASON, CURRENT + 1)}, sched)
    log("absences built")
    starter = lambda t, s, w: ctx.expected_starter(t, s, w)[0]  # noqa: E731
    dstate = {}
    feats = []
    for (s, w, team), o in sorted(hist.dg.items()):
        g = hist.games.get((s, w, team))
        if g is None or not hist.team_window(team, s, w, 1):
            continue
        st = absn.state(team, s, w)
        q = starter(g["opp"], s, w)
        fe = DC.features(hist, team, s, w, starter=q, def_state=st)
        if fe is None:
            continue
        fe["_qbname"] = ctx.names.get(q or "", q)
        dstate[(s, w, team)] = st
        feats.append((fe, o))
    log("features", len(feats))
    # Live week: 2026 Week 12 (no outcome yet).
    live = {}
    sp = json.loads((CACHE / "sleeper_players.json").read_text())
    for (s, w, team), g in hist.games.items():
        if s == CURRENT and w == 12:
            st = absn.state(team, s, w, None)
            q = starter(g["opp"], s, w)
            lo = DC.live_ol_status(sp, g["opp"])
            fe = DC.features(hist, team, s, w, starter=q, def_state=st, live_ol=lo)
            fe["_qbname"] = ctx.names.get(q or "", q)
            live[team] = {"f": fe, "live_ol": lo, "def_state": st, "starter": q}
    names = dict(ctx.names)
    data = {"hist": hist, "feats": feats, "live": live, "scoring": league["scoring_settings"], "names": names}
    pk.write_bytes(pickle.dumps(data))
    return data


def matrix_rows():
    import qb_context_eval as QE
    out = {}
    for s in range(FIRST_SEASON, CURRENT + 1):
        for r in QE.load_rows(s, range(2, 19)):
            if r["pos"] == "DEF":
                out[(s, r["week"], r["team"])] = r
    return out


def sleeper_lines(scoring):
    """{(s, w, team): component points} from Sleeper's DEF stat lines."""
    out = {}
    for s in range(FIRST_SEASON, CURRENT + 1):
        for w in range(1, 19):
            p = CACHE / f"sleeper_root_stats_nfl_{s}_{w}_season_type_regular.json"
            if not p.exists():
                continue
            for r in json.loads(p.read_text()):
                if (r.get("player") or {}).get("position") == "DEF" or (r.get("player_id", "").isalpha()
                                                                         and len(r.get("player_id", "")) <= 3):
                    st = r.get("stats") or {}
                    if not st.get("gp") and not st.get("pts_allow") and not st.get("yds_allow"):
                        continue
                    t = nflverse_team(r.get("team") or r["player_id"])
                    cp = DC.component_points(st, scoring)
                    cp["_stats"] = {k: st.get(k, 0.0) for k in ("sack", "int", "fum_rec", "ff", "def_td", "pts_allow", "yds_allow")}
                    out[(s, w, t)] = cp
    return out


# ---------------------------------------------------------------------------
# numpy Poisson for speed in the walk-forward (same model as DC.poisson_fit)
# ---------------------------------------------------------------------------
def np_poisson(X, y, w, ridge=DC.RIDGE, iters=30):
    X, y, w = np.asarray(X, float), np.asarray(y, float), np.asarray(w, float)
    k = X.shape[1]
    beta = np.zeros(k)
    beta[0] = math.log(max((w * y).sum() / w.sum(), 1e-3))
    lam = ridge * w.sum() / len(w)
    P = np.eye(k) * lam
    P[0, 0] = 0
    for _ in range(iters):
        mu = np.exp(np.minimum(X @ beta, 30))
        g = X.T @ (w * (y - mu)) - P @ beta
        H = (X * (w * mu)[:, None]).T @ X + P
        step = np.linalg.solve(H, g)
        beta += step
        if np.abs(step).max() < 1e-8:
            break
    return beta, H


def use_numpy_poisson():
    def fit(X, y, w, ridge=None, iters=25):
        if not X:
            return None
        b, _ = np_poisson(X, y, w, DC.RIDGE if ridge is None else ridge, iters)
        return [float(v) for v in b]
    DC.poisson_fit = fit


def robust_se(X, y, w, beta, H, clusters):
    """Sandwich SEs (clustered) for a weighted Poisson fit."""
    X, y, w = np.asarray(X, float), np.asarray(y, float), np.asarray(w, float)
    mu = np.exp(X @ beta)
    sc = X * (w * (y - mu))[:, None]
    idx = defaultdict(list)
    for i, c in enumerate(clusters):
        idx[c].append(i)
    meat = np.zeros((X.shape[1], X.shape[1]))
    for ii in idx.values():
        v = sc[ii].sum(0)
        meat += np.outer(v, v)
    Hi = np.linalg.inv(H)
    G = len(idx)
    return np.sqrt(np.diag(Hi @ meat @ Hi) * G / max(G - 1, 1))


def cl(f):
    return stats.game_cluster(f["season"], f["week"], f["team"], f["opp"])


# ---------------------------------------------------------------------------
# 1. Decomposition and predictable variance
# ---------------------------------------------------------------------------
def decomposition(sl, preds_by_comp):
    """sl: Sleeper component points; preds_by_comp: {(s,w,t): {comp: predicted points}}
    (walk-forward). Predictable variance = Var(y) - MSE(y - yhat), with yhat the
    walk-forward prediction (a constant league mean gives ~0)."""
    keys = [k for k in sl if k[0] >= FIRST_SEASON]
    comps = list(DC.COMPONENTS) + ["other"]
    out = {"rows": len(keys), "components": {}}
    tot = np.array([sum(sl[k][c] for c in comps) for k in keys])
    out["total"] = {"mean": round(float(tot.mean()), 3), "sd": round(float(tot.std()), 3)}
    pk = [k for k in keys if k in preds_by_comp and k[0] >= 2021]
    for c in comps:
        y = np.array([sl[k][c] for k in keys])
        d = {"mean_pts": round(float(y.mean()), 3), "sd_pts": round(float(y.std()), 3),
             "share_of_mean": round(float(y.mean() / tot.mean()), 3),
             "cov_with_total": round(float(np.cov(y, tot)[0, 1] / tot.var()), 3)}
        if c in ("other",):
            out["components"][c] = d
            continue
        yy = np.array([sl[k][c] for k in pk])
        yh = np.array([preds_by_comp[k][c] for k in pk])
        mse_const = float(((yy - np.array([preds_by_comp[k]["_const"][c] for k in pk])) ** 2).mean())
        mse = float(((yy - yh) ** 2).mean())
        d.update({"oos_rows": len(pk), "var": round(float(yy.var()), 3),
                  "explained_var": round(mse_const - mse, 3), "explained_share": round((mse_const - mse) / float(yy.var()), 4),
                  "pred_sd": round(float(yh.std()), 3)})
        out["components"][c] = d
    # Total: the same for the summed prediction
    yy = np.array([sum(sl[k][c] for c in comps) for k in pk])
    yh = np.array([sum(preds_by_comp[k][c] for c in DC.COMPONENTS) for k in pk])
    yc = np.array([sum(preds_by_comp[k]["_const"][c] for c in DC.COMPONENTS) for k in pk])
    # Error each component's prediction removes from the total (others kept at their prediction)
    out["marginal"] = {}
    for c in DC.COMPONENTS:
        alt = yh - np.array([preds_by_comp[k][c] - preds_by_comp[k]["_const"][c] for k in pk])
        out["marginal"][c] = {"mse_removed": round(float(((yy - alt) ** 2).mean() - ((yy - yh) ** 2).mean()), 3),
                              "mae_removed": round(float(np.abs(yy - alt).mean() - np.abs(yy - yh).mean()), 4)}
    out["total"].update({"mae_const": round(float(np.abs(yy - yc).mean()), 4), "mae_comp_raw": round(float(np.abs(yy - yh).mean()), 4)})
    out["total"].update({"explained_var": round(float(((yy - yc) ** 2).mean() - ((yy - yh) ** 2).mean()), 3),
                         "var": round(float(yy.var()), 3), "pred_sd": round(float(yh.std()), 3)})
    return out


# ---------------------------------------------------------------------------
# 2. QB vs offensive line
# ---------------------------------------------------------------------------
def qb_team_seasons(hist, min_db=150):
    """{(gsis, season, team): sums} for QB-team-seasons."""
    agg = defaultdict(lambda: defaultdict(float))
    for q, games in hist.qb.items():
        for (s, w, team, db, att, sk, it, prs, bad, has) in games:
            a = agg[(q, s, team)]
            a["db"] += db; a["att"] += att; a["sack"] += sk; a["int"] += it; a["g"] += 1
            if has:
                a["prs"] += prs; a["bad"] += bad; a["prs_db"] += db; a["bad_att"] += att; a["sack_p"] += sk
    return {k: v for k, v in agg.items() if v["db"] >= min_db}


def rate(a, m):
    if m == "sack":
        return a["sack"] / a["db"]
    if m == "prs":
        return a["prs"] / a["prs_db"] if a["prs_db"] else None
    if m == "p2s":
        return a["sack_p"] / a["prs"] if a["prs"] else None
    if m == "int":
        return a["int"] / a["att"] if a["att"] else None
    if m == "bad":
        return a["bad"] / a["bad_att"] if a["bad_att"] else None


def corr(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    if len(x) < 5:
        return None
    r = float(np.corrcoef(x, y)[0, 1])
    # Fisher-z SE
    return {"r": round(r, 3), "n": len(x), "se": round((1 - r * r) / math.sqrt(max(len(x) - 3, 1)), 3)}


def qb_vs_line(hist):
    qts = qb_team_seasons(hist)
    # team-season totals and each team-season's main QB
    team = defaultdict(lambda: defaultdict(float))
    for (q, s, t), a in qts.items():
        for k, v in a.items():
            team[(s, t)][k] += v
    main = {}
    for (q, s, t), a in qts.items():
        if (s, t) not in main or a["db"] > qts[(main[(s, t)], s, t)]["db"]:
            main[(s, t)] = q
    res = {}
    metrics = ("sack", "prs", "p2s", "int", "bad")
    for m in metrics:
        same_both, qb_moved, team_newqb = ([], []), ([], []), ([], [])
        reg = []   # QB movers: y = rate at new team; x1 = his rate last season; x2 = new team's rate last season (other QB)
        for (q, s, t), a in qts.items():
            if a["db"] < QB_MIN_DB or s == FIRST_SEASON:
                continue
            ra = rate(a, m)
            if ra is None:
                continue
            prev = [(k, v) for k, v in qts.items() if k[0] == q and k[1] == s - 1 and v["db"] >= QB_MIN_DB]
            for (q2, s2, t2), b in prev:
                rb = rate(b, m)
                if rb is None:
                    continue
                if t2 == t:
                    same_both[0].append(rb); same_both[1].append(ra)
                else:
                    qb_moved[0].append(rb); qb_moved[1].append(ra)
                    # the new team's rate last season with its own QBs (excluding him)
                    tb = team.get((s - 1, t))
                    if tb and tb["db"] >= QB_MIN_DB:
                        rt = rate(tb, m)
                        if rt is not None:
                            reg.append((ra, rb, rt))
            # same team, a different main QB than last season
            if main.get((s, t)) == q:
                pq = main.get((s - 1, t))
                if pq and pq != q:
                    b = qts.get((pq, s - 1, t))
                    if b and b["db"] >= QB_MIN_DB:
                        rb = rate(b, m)
                        if rb is not None:
                            team_newqb[0].append(rb); team_newqb[1].append(ra)
        out = {"same_qb_same_team": corr(*same_both), "qb_moved_his_old_rate": corr(*qb_moved),
               "team_new_qb_old_qb_rate": corr(*team_newqb)}
        if len(reg) >= 10:
            Y = np.array([r[0] for r in reg]); X = np.column_stack([np.ones(len(reg)), [r[1] for r in reg], [r[2] for r in reg]])
            b, *_ = np.linalg.lstsq(X, Y, rcond=None)
            e = Y - X @ b
            cov = np.linalg.inv(X.T @ X) * (e @ e) / (len(Y) - 3)
            se = np.sqrt(np.diag(cov))
            out["movers_regression"] = {"n": len(reg), "his_old_rate": round(float(b[1]), 3), "his_se": round(float(se[1]), 3),
                                        "new_team_old_rate": round(float(b[2]), 3), "team_se": round(float(se[2]), 3)}
        res[m] = out
    # Backups behind the same line (same team-season): does a backup look like the starter
    # (the line) or like himself elsewhere (the QB)?
    for m in ("sack", "p2s", "prs", "int"):
        xs_line, xs_self = ([], []), ([], [])
        reg = []
        for (q, s, t), a in qts.items():
            if main.get((s, t)) == q or a["db"] < 100:
                continue
            ra = rate(a, m)
            st = qts.get((main.get((s, t)), s, t))
            if ra is None or not st:
                continue
            rs = rate(st, m)
            others = [v for k, v in qts.items() if k[0] == q and (k[1], k[2]) != (s, t)]
            if others:
                tot = defaultdict(float)
                for v in others:
                    for k2, x in v.items():
                        tot[k2] += x
                ro = rate(tot, m) if (tot["db"] >= 150) else None
            else:
                ro = None
            if rs is not None:
                xs_line[0].append(rs); xs_line[1].append(ra)
            if ro is not None:
                xs_self[0].append(ro); xs_self[1].append(ra)
            if rs is not None and ro is not None:
                reg.append((ra, rs, ro))
        d = {"backup_vs_starter_same_line": corr(*xs_line), "backup_vs_himself_elsewhere": corr(*xs_self)}
        if len(reg) >= 10:
            Y = np.array([r[0] for r in reg]); X = np.column_stack([np.ones(len(reg)), [r[1] for r in reg], [r[2] for r in reg]])
            b, *_ = np.linalg.lstsq(X, Y, rcond=None)
            e = Y - X @ b
            se = np.sqrt(np.diag(np.linalg.inv(X.T @ X) * (e @ e) / max(len(Y) - 3, 1)))
            d["regression"] = {"n": len(reg), "starter_same_line": round(float(b[1]), 3), "line_se": round(float(se[1]), 3),
                               "himself_elsewhere": round(float(b[2]), 3), "self_se": round(float(se[2]), 3)}
        res[f"backups_{m}"] = d
    return res


# ---------------------------------------------------------------------------
# Per-component Poisson fits with clustered SEs (2020-2026, data-policy weights at 2026)
# ---------------------------------------------------------------------------
def component_coefs(feats, spec=None):
    spec = spec or {"sack": DC.SACK_X, "int": DC.INT_X, "fum_rec": DC.FR_X, "ff": DC.FF_X}
    cnt = defaultdict(int)
    for f, _ in feats:
        cnt[f["season"]] += 1
    w = np.array([DC._policy(f["season"], CURRENT) / cnt[f["season"]] for f, _ in feats])
    w = w / w.mean()
    cls = [cl(f) for f, _ in feats]
    out = {}
    for comp, names in spec.items():
        X = [[1.0] + [f["x"][n] for n in names] for f, _ in feats]
        y = [o[comp] for _, o in feats]
        b, H = np_poisson(X, y, w, ridge=0.0)
        se = robust_se(X, y, w, b, H, cls)
        sd = np.asarray(X, float).std(0)
        out[comp] = {n: {"coef": round(float(b[i + 1]), 3), "se": round(float(se[i + 1]), 3),
                         "z": round(float(b[i + 1] / se[i + 1]), 1), "sd_x": round(float(sd[i + 1]), 3),
                         "pct_per_sd": round(100 * (math.exp(float(b[i + 1] * sd[i + 1])) - 1), 1)}
                     for i, n in enumerate(names)}
    return out


def ol_effects(feats):
    """Effect of OL starters out on sacks, pressure rate and DEF points (within the
    offense's season: fixed effects), plus raw means by count."""
    rows = [(f, o) for f, o in feats if o["db"] > 0]
    by = defaultdict(list)
    for f, o in rows:
        k = min(int(round(f["ol"]["out"])), 3)
        by[k].append(o["sack"] / o["db"])
    raw = {k: {"n": len(v), "sack_rate": round(float(np.mean(v)), 4)} for k, v in sorted(by.items())}
    # FE regression: sack rate (and pressure rate) of the offense on ol_out, demeaned within offense-season,
    # controlling for the defense's shrunk sack rate (log ratio).
    out = {"raw": raw}
    for m in ("sack", "prs"):
        ys, xs, cs, gs, ws = [], [], [], [], []
        for f, o in rows:
            if m == "prs" and not o["prs_db"]:
                continue
            y = o["sack"] / o["db"] if m == "sack" else o["prs"] / o["prs_db"]
            ys.append(y); xs.append([f["ol"]["out"], f["x"]["def_sack"] if m == "sack" else f["x"]["def_prs"]])
            gs.append((f["season"], f["opp"])); cs.append(cl(f)); ws.append(o["db"])
        ys, xs, ws = np.array(ys), np.array(xs), np.array(ws)
        idx = defaultdict(list)
        for i, g in enumerate(gs):
            idx[g].append(i)
        yd, xd = ys.copy(), xs.copy()
        for ii in idx.values():
            wi = ws[ii]
            yd[ii] -= (wi * ys[ii]).sum() / wi.sum()
            xd[ii] -= (wi[:, None] * xs[ii]).sum(0) / wi.sum()
        A = (xd * ws[:, None]).T @ xd
        b = np.linalg.solve(A, (xd * ws[:, None]).T @ yd)
        e = yd - xd @ b
        meat = np.zeros((2, 2))
        cidx = defaultdict(list)
        for i, c in enumerate(cs):
            cidx[c].append(i)
        for ii in cidx.values():
            v = (xd[ii] * (ws[ii] * e[ii])[:, None]).sum(0)
            meat += np.outer(v, v)
        Ai = np.linalg.inv(A)
        se = np.sqrt(np.diag(Ai @ meat @ Ai))
        lg = float((ys * ws).sum() / ws.sum())
        out[m] = {"per_starter_out": round(float(b[0]), 4), "se": round(float(se[0]), 4),
                  "relative": round(float(b[0]) / lg, 3), "league_rate": round(lg, 4), "n": len(ys),
                  "games_with_2plus_out": int(sum(1 for f, _ in rows if f["ol"]["out"] >= 2))}
    return out


# ---------------------------------------------------------------------------
# 3. Rolling origin
# ---------------------------------------------------------------------------
def walk_forward(data, mrows, sl):
    """Walk-forward component predictions for every team-game 2021-2026 (and 2020 from W3
    for warm-up stats). Returns {(s,w,t): {"comp": total, comp: points, "_const": {...}}}."""
    feats = data["feats"]
    sc = data["scoring"]
    by_week = defaultdict(list)
    for fo in feats:
        by_week[(fo[0]["season"], fo[0]["week"])].append(fo)
    out = {}
    for s in range(2021, CURRENT + 1):
        for w in range(2, 19):
            test = by_week.get((s, w))
            if not test:
                continue
            m = DC.DefComponents(feats, sc, s, w)
            const = DC.DefComponents(feats, sc, s, w, spec={"sack": (), "int": (), "fum_rec": (), "ff": ()})
            for f, o in test:
                p = m.project_features(f)
                c = const.project_features(f)
                # the constant model's PA tier still uses the implied total; for "predictable
                # variance" of PA the baseline is the league-wide tier mix
                pa_flat = const_flat(const, sc)
                out[(s, w, f["team"])] = {"comp": p["total"], "comp_raw": p["raw_total"], **p["points"], "counts": p["counts"],
                                          "_const": {**c["points"], "pa": pa_flat[0], "ya": pa_flat[1]}}
        log("walk-forward", s)
    return out


_FLAT = {}


def const_flat(m, sc):
    key = (m.season, m.week)
    if key not in _FLAT:
        pa, ya = defaultdict(float), defaultdict(float)
        tot = 0.0
        for imp, p, y, wt in m.pa_rows:
            pa[DC._tier_key(p, DC.PTS_TIERS)] += wt
            if y is not None:
                ya[DC._tier_key(y, DC.YDS_TIERS)] += wt
            tot += wt
        _FLAT[key] = (sum(v / tot * sc.get(k, 0) for k, v in pa.items()), sum(v / tot * sc.get(k, 0) for k, v in ya.items()))
    return _FLAT[key]


def residual_terms(rows, season, terms):
    """kdef_eval-style: c refitted each week on earlier rows' residual (actual - model) on
    centred terms (season-weighted). rows: list of dict with season, week, actual, model, terms."""
    from model import season_share
    preds = {}
    for w in sorted({r["week"] for r in rows if r["season"] == season}):
        train = [r for r in rows if r["season"] < season or (r["season"] == season and r["week"] < w)]
        cnt = defaultdict(int)
        for r in train:
            cnt[r["season"]] += 1
        wt = np.array([season_share(r["season"], season) / cnt[r["season"]] for r in train])
        X = np.array([[r[t] for t in terms] for r in train])
        mu = (wt[:, None] * X).sum(0) / wt.sum()
        Xc = (X - mu) * np.sqrt(wt)[:, None]
        y = np.array([r["actual"] - r["model"] for r in train]) * np.sqrt(wt)
        c = np.linalg.solve(Xc.T @ Xc + 1e-6 * np.eye(len(terms)), Xc.T @ y)
        for r in rows:
            if r["season"] == season and r["week"] == w:
                preds[(r["season"], r["week"], r["team"])] = r["model"] + float(((np.array([r[t] for t in terms]) - mu) * c).sum())
    return preds


def matrix_design(rows, season, extra_factor=None, model_field="model"):
    """The board's DEF design ("own": model, opp_implied, wind; median offsets), walk-forward,
    with `model` replaced by `model_field` and an optional extra factor."""
    import matrix as M
    M.use_numpy()
    if extra_factor:
        M.CHALLENGER_GROUPS["_x"] = {"positions": ("DEF",), "factors": [extra_factor]}
    design = "own+_x" if extra_factor else "own"
    preds = {}
    conv = lambda r: {**r, "model": r[model_field]}  # noqa: E731
    for w in sorted({r["week"] for r in rows if r["season"] == season}):
        train = [conv(r) for r in rows if r["season"] < season or (r["season"] == season and r["week"] < w)]
        models = M.Models(train, season)
        for r in rows:
            if r["season"] == season and r["week"] == w:
                v, _, _ = models.predict(conv(r), design)
                preds[(r["season"], r["week"], r["team"])] = v
    return preds


def gain(a, b, cls):
    """B against A, + = B better (paired, clustered)."""
    d = stats.paired_diff(list(map(float, a)), list(map(float, b)), cls)
    return {"gain": round(d["mean"], 4), "se": None if d["se"] is None else round(d["se"], 4),
            "z": None if d["z"] is None else round(d["z"], 2), "pct": round(d["mean"] / d["loss_a"], 4) if d["loss_a"] else None,
            "mae_a": round(d["loss_a"], 4), "mae_b": round(d["loss_b"], 4), "n": d["n"]}


def evaluate(data, mrows, wf):
    feats = {(f["season"], f["week"], f["team"]): f for f, _ in data["feats"]}
    rows = []
    for k, r in sorted(mrows.items()):
        if not r.get("played") or r.get("actual") is None or r.get("model") is None or k not in feats:
            continue
        f = feats[k]
        x = f["x"]
        qb = f["qb"]
        row = {**r, "_cl": stats.game_cluster(k[0], k[1], k[2], f["opp"]),
               "opp_qb_sack": x["qb_sack"], "opp_qb_int": x["qb_int"], "ol_out": x["ol_out"], "opp_qb_p2s": x["qb_p2s"],
               "opp_qb_bad": x["qb_bad"], "off_prs": x["off_prs"], "d_rush": x["d_rush"],
               "def_comp": wf[k]["comp"] if k in wf else None,
               "def_comp_raw": wf[k]["comp_raw"] if k in wf else None,
               "ol_listed": sum(p["p_out"] for p in f["ol"]["players"] if AV.expected_out(p["status"])),
               "comp_sack": wf[k]["counts"]["sack"] if k in wf else None,
               "comp_int": wf[k]["counts"]["int"] if k in wf else None}
        rows.append(row)
    seasons = list(range(2021, CURRENT + 1))
    rows = [r for r in rows if r["season"] < 2021 or r["def_comp"] is not None]
    for r in rows:   # 2020 has no walk-forward component (warm-up): give it the current model
        if r["def_comp"] is None:
            r["def_comp"] = r["def_comp_raw"] = r["model"]
            r["comp_sack"] = r["comp_int"] = 0.0
    log("eval rows", len(rows))
    variants = {}
    variants["board"] = {s: matrix_design(rows, s) for s in seasons}
    variants["board_comp"] = {s: matrix_design(rows, s, model_field="def_comp") for s in seasons}
    variants["board+comp"] = {s: matrix_design(rows, s, extra_factor="def_comp") for s in seasons}
    log("matrix designs")
    terms = {"opp_qb_sack": ("opp_qb_sack",), "opp_qb_int": ("opp_qb_int",), "ol_out": ("ol_out",),
             "ol_listed": ("ol_listed",), "d_rush": ("d_rush",),
             "opp_qb_p2s": ("opp_qb_p2s",), "opp_qb_bad": ("opp_qb_bad",), "off_prs": ("off_prs",),
             "comp_sack": ("comp_sack",), "comp_int": ("comp_int",),
             "qb_sack+qb_int+ol_out": ("opp_qb_sack", "opp_qb_int", "ol_out"), "def_comp": ("def_comp",)}
    for name, t in terms.items():
        variants["model+" + name] = {s: residual_terms(rows, s, t) for s in seasons}
    for name in ("ol_out", "opp_qb_sack", "opp_qb_int"):
        variants["board+" + name] = {s: matrix_design(rows, s, extra_factor=name) for s in seasons}
    log("variants")
    res = {"per_season": {}, "vs_model": {}, "vs_board": {}, "vs_sleeper": {}}
    base = {}
    for s in seasons:
        rs = [r for r in rows if r["season"] == s]
        keys = [(r["season"], r["week"], r["team"]) for r in rs]
        act = np.array([r["actual"] for r in rs])
        cls = [r["_cl"] for r in rs]
        preds = {"model": np.array([r["model"] for r in rs]),
                 "sleeper": np.array([r["sleeper"] if r.get("sleeper") is not None else r["model"] for r in rs]),
                 "comp": np.array([r["def_comp"] for r in rs]),
                 "comp_raw": np.array([r["def_comp_raw"] for r in rs])}
        for v, by in variants.items():
            preds[v] = np.array([by[s][k] if by[s].get(k) is not None else r["model"] for k, r in zip(keys, rs)])
        base[s] = (preds, act, cls)
        res["per_season"][s] = {"n": len(rs), **{k: round(float(np.abs(v - act).mean()), 4) for k, v in preds.items()}}
    names = [k for k in base[seasons[0]][0]]
    for ref, tag in (("model", "vs_model"), ("board", "vs_board"), ("sleeper", "vs_sleeper")):
        for v in names:
            if v == ref:
                continue
            per = {s: gain(base[s][0][ref] - base[s][1], base[s][0][v] - base[s][1], base[s][2]) for s in seasons}
            res[tag][v] = {"per_season": per, "adopt": protocol.adopt(per)}
    # DEF points left unexplained, by OL starters out (model and board residuals), clustered
    res["ol_residual"] = {}
    for ref in ("model", "board"):
        e, x, c = [], [], []
        for s in seasons:
            preds, act, cls = base[s]
            rs = [r for r in rows if r["season"] == s]
            for i, r in enumerate(rs):
                e.append(float(act[i] - preds[ref][i])); x.append(r["ol_out"]); c.append(r["_cl"])
        e, x = np.array(e), np.array(x)
        xc = x - x.mean()
        b = float((xc * (e - e.mean())).sum() / (xc ** 2).sum())
        u = (e - e.mean() - b * xc) * xc
        g = defaultdict(float)
        for ui, ci in zip(u, c):
            g[ci] += ui
        se = math.sqrt(sum(v * v for v in g.values())) / float((xc ** 2).sum())
        by = defaultdict(list)
        for ei, xi in zip(e, x):
            by[min(int(round(xi)), 2)].append(ei)
        res["ol_residual"][ref] = {"pts_per_starter_out": round(b, 3), "se": round(se, 3),
                                   "mean_resid_by_out": {k: [round(float(np.mean(v)), 3), len(v)] for k, v in sorted(by.items())}}
    return res, rows, base


def streams(base, rows, variants=("model", "board", "comp", "comp_raw", "board_comp", "board+comp", "sleeper")):
    """Rule 8: per roster-week, stream the top-projected free-agent DEF when it projects 1.5+
    more than the roster's started DEF (2023-2026, this league's rosters)."""
    out = {}
    for name in variants:
        gained, hits, n, cls = [], 0, 0, []
        for s, lid in LEAGUES.items():
            if s not in base:
                continue
            preds, act, _ = base[s]
            rs = [r for r in rows if r["season"] == s]
            P = {(r["week"], r["sleeper_id"]): (float(preds[name][i]), float(act[i])) for i, r in enumerate(rs)}
            for w in range(2, 19):
                p = CACHE / f"sleeper_league_{lid}_matchups_{w}.json"
                if not p.exists():
                    continue
                m = json.loads(p.read_text())
                rostered = {x for t in m for x in (t.get("players") or [])}
                fa = [(P[(wk, d)][0], d) for (wk, d) in P if wk == w and d not in rostered]
                if not fa:
                    continue
                best_v, best = max(fa)
                for t in m:
                    mine = next((x for x in (t.get("starters") or []) if not x.isdigit() and (w, x) in P), None)
                    if not mine:
                        continue
                    if best_v >= P[(w, mine)][0] + STREAM_MARGIN:
                        g = P[(w, best)][1] - P[(w, mine)][1]
                        gained.append(g); n += 1; hits += g > 0
                    else:
                        gained.append(0.0)
                    cls.append(f"{s}-{w}")
        out[name] = {"roster_weeks": len(gained), "streams": n, "hit_rate": round(hits / n, 3) if n else None,
                     "pts_per_roster_week": round(float(np.mean(gained)), 3) if gained else None, "_g": gained, "_c": cls}
    for ref in ("model", "board"):
        b = out[ref]
        for name, v in out.items():
            if name != ref and len(v["_g"]) == len(b["_g"]):
                d = stats.cluster_mean([x - y for x, y in zip(v["_g"], b["_g"])], v["_c"])
                v["vs_" + ref] = {"gain": round(d["mean"], 3), "se": None if d["se"] is None else round(d["se"], 3)}
    for v in out.values():
        v.pop("_g"); v.pop("_c")
    return out


LEAN = {"sack": ("qb_sack", "def_sack", "spread"), "int": ("def_int", "spread"), "fum_rec": ("spread",), "ff": ("spread",)}


def sensitivity(data, mrows):
    """The component model's settings, each against the current DefenseModel (rolling
    origin, calibrated totals): reported, not used to choose (they were looked at after
    the main run)."""
    feats = data["feats"]
    by_week = defaultdict(list)
    for fo in feats:
        by_week[(fo[0]["season"], fo[0]["week"])].append(fo)
    out = {}
    for name, spec, ridge, cal in (("full, calibrated", None, DC.RIDGE, True), ("full, raw", None, DC.RIDGE, False),
                                   ("lean, calibrated", LEAN, DC.RIDGE, True), ("full, ridge 20", None, 20.0, True)):
        old = DC.RIDGE
        DC.RIDGE = ridge
        per = {}
        for s in range(2021, CURRENT + 1):
            P, Mm, C = [], [], []
            for w in range(2, 19):
                test = by_week.get((s, w))
                if not test:
                    continue
                m = DC.DefComponents(feats, data["scoring"], s, w, spec=spec, calibrate=cal)
                for f, o in test:
                    r = mrows.get((s, w, f["team"]))
                    if not r or not r.get("played") or r.get("actual") is None or r.get("model") is None:
                        continue
                    P.append(m.project_features(f)["total"] - r["actual"]); Mm.append(r["model"] - r["actual"])
                    C.append(stats.game_cluster(s, w, f["team"], f["opp"]))
            per[s] = gain(Mm, P, C)
        DC.RIDGE = old
        out[name] = protocol.adopt(per)
    return out


# ---------------------------------------------------------------------------
# 4. Live
# ---------------------------------------------------------------------------
def live_board(rows, mrows, live_comp, week=12):
    """The board's DEF design for the live week, as the board computes it (fitted on every
    graded row before the week), with the current model and with model := component."""
    import matrix as M
    M.use_numpy()
    train = [r for r in rows if r["season"] < CURRENT or r["week"] < week]
    out = {}
    for field in ("model", "def_comp"):
        tr = [{**r, "model": r[field]} for r in train]
        models = M.Models(tr, CURRENT)
        for (s, w, t), r in mrows.items():
            if s == CURRENT and w == week and t in live_comp:
                rr = {**r, "model": r["model"] if field == "model" else live_comp[t]}
                out.setdefault(t, {})["board" if field == "model" else "board_comp"] = round(models.predict(rr, "own")[0], 2)
    return out


def live_week(data, mrows, teams=("CLE", "TB")):
    hist = data["hist"]
    m = DC.DefComponents(data["feats"], data["scoring"], CURRENT, 12)
    out = {"model_summary": m.summary(), "teams": {}}
    lg = hist.league(CURRENT, 12)
    pool = DC.qb_pool(hist, CURRENT, 12, lg)
    every = {}
    for team, L in data["live"].items():
        p = m.project_features(L["f"])
        every[team] = round(p["total"], 2)
    out["all_defenses"] = dict(sorted(every.items(), key=lambda kv: -kv[1]))
    for team in teams:
        L = data["live"][team]
        c = DC.card(m, hist, team, CURRENT, 12, starter=L["starter"], starter_name=L["f"].get("_qbname"),
                    def_state=L["def_state"], live_ol=L["live_ol"], pool=pool)
        r = mrows.get((CURRENT, 12, team), {})
        c["board_model"] = r.get("model")
        c["sleeper"] = r.get("sleeper")
        c["x"] = {k: round(v, 3) for k, v in L["f"]["x"].items()}
        out["teams"][team] = c
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rebuild", action="store_true")
    args = ap.parse_args()
    use_numpy_poisson()
    data = load(args.rebuild)
    log("loaded", len(data["feats"]))
    mrows = matrix_rows()
    sl = sleeper_lines(data["scoring"])
    report = {}
    # nflverse-derived DEF points vs Sleeper's (sanity)
    report["coefs_2020_2026"] = component_coefs(data["feats"])
    log("coefs")
    report["qb_vs_line"] = qb_vs_line(data["hist"])
    log("qb vs line")
    report["ol_effects"] = ol_effects(data["feats"])
    wf = walk_forward(data, mrows, sl)
    report["decomposition"] = decomposition(sl, wf)
    log("decomposition")
    res, rows, base = evaluate(data, mrows, wf)
    report["rolling_origin"] = res
    report["streams"] = streams(base, rows)
    report["sensitivity_vs_model"] = sensitivity(data, mrows)
    log("sensitivity")
    report["live_2026_w12"] = live_week(data, mrows)
    report["live_2026_w12"]["board_values"] = live_board(rows, mrows, report["live_2026_w12"]["all_defenses"])
    OUT.write_text(json.dumps(report, indent=1, default=str))
    log("written", OUT)


if __name__ == "__main__":
    main()
