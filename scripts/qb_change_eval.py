"""Offline evaluation: receivers across a QB change, QB quality on receiver efficiency, and
mid-season starters' progression (numpy; not a runtime module).

    python scripts/qb_change_eval.py        # writes reports/qb_change.json, prints a summary

Rolling origin, 2021-2026. Every season is predicted game by game from earlier games only.
Any setting with more than one value is chosen for season Y on the seasons before Y (2020
counts as a selection season only). SEs are paired and clustered by team-game
(stats.paired_diff).

1. Role across a QB change. Rows are WR/TE games (snap share 20%+) with at least two
   healthy earlier games for the team this season. A "QB-change row" is one whose
   last-4 window, or the game itself (expected starter, qb_context, before kickoff),
   has more than one starting QB. Target share is predicted by:
     current     model.role: last 4 healthy games, weights 4/3/2/1, 45+ pass games x0.5
     season      season-to-date share (targets / team targets, healthy games)
     pre-change  games before the expected starter's first start of the season
     blends      current and season mixed (a), equal weights in the last 4, last 8 at 4..1
   Predicted targets = share x the team's mean targets over its last 5 games; actual
   targets are graded. Points = predicted targets x his points per target (this season
   plus last at half weight, shrunk by 30 targets to the position).
2. QB quality on efficiency: points per target x (quality now / quality behind his
   targets)^e, where quality is qb_context's passing points per dropback (league = 1);
   and team volume x (the starter's projected dropbacks / the team's recent ones)^e.
3. Progression: residuals of qb_proj's projection (actual - projected, league points)
   and of EPA/dropback (actual - his prior), by start number with the team, for QBs who
   took over mid-season vs Week 1 starters.

The role here follows model.role without the inflated-role and left-hurt rules (those need
Sleeper's injury reports); the comparison is between windows on the same rows.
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

import qb_context_eval as QE  # noqa: E402
import qb_proj_eval as QPE  # noqa: E402
import stats  # noqa: E402
from sources import FIRST_SEASON, ROOT, norm_name, num  # noqa: E402

CURRENT = 2026
SEASONS = tuple(range(FIRST_SEASON, CURRENT + 1))
EVAL = tuple(range(FIRST_SEASON + 1, CURRENT + 1))
OUT = ROOT / "reports" / "qb_change.json"
W4 = (4, 3, 2, 1)
BIG_PASS = 45
PPT_SHRINK = 30.0


# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------
def load():
    f = QE.readonly_fetcher()
    cfg = json.loads((ROOT / "config.json").read_text())
    league = f.sleeper(f"/league/{cfg['league_id']}")
    ctx, pj = QPE.build(f, league)
    games = defaultdict(list)       # (season, gsis) -> [game dict] in week order
    team = {}                       # (s, w, team) -> {"tgt", "att", "opp"}
    for s in SEASONS:
        snaps = {(norm_name(r["player"]), r["team"], int(r["week"])): num(r["offense_pct"])
                 for r in f.snaps(s, CURRENT) if r.get("game_type", "REG") == "REG"}
        for r in f.team_weeks(s, CURRENT):
            if r.get("season_type", "REG") == "REG":
                team[(s, int(r["week"]), r["team"])] = {"tgt": num(r["targets"]), "att": num(r["attempts"]),
                                                        "opp": r["opponent_team"]}
        for r in f.player_weeks(s, CURRENT):
            if r.get("season_type", "REG") != "REG" or r["position"] not in ("WR", "TE"):
                continue
            w = int(r["week"])
            tt = team.get((s, w, r["team"]))
            if not tt or not tt["tgt"]:
                continue
            sn = snaps.get((norm_name(r["player_display_name"]), r["team"], w))
            games[(s, r["player_id"])].append({
                "s": s, "w": w, "team": r["team"], "pos": r["position"], "name": r["player_display_name"],
                "tgt": num(r["targets"]), "share": num(r["targets"]) / tt["tgt"], "snap": sn,
                "pts": num(r["fantasy_points_ppr"]), "team_tgt": tt["tgt"], "team_att": tt["att"],
                "qb": ctx.game_starter(s, w, r["team"])})
    for v in games.values():
        v.sort(key=lambda g: g["w"])
    return f, league, ctx, pj, games, team


def healthy(g, usual):
    return g["snap"] is None and g["tgt"] > 0 or (g["snap"] or 0) >= 0.2 and (usual is None or g["snap"] >= 0.6 * usual)


def build_rows(ctx, games, team):
    """One row per receiver game with 2+ healthy earlier games for that team this season."""
    rows = []
    team_list = defaultdict(list)
    for (s, w, t), v in team.items():
        team_list[(s, t)].append((w, v))
    for v in team_list.values():
        v.sort()
    for (s, gsis), gl in games.items():
        for i, g in enumerate(gl):
            if not healthy(g, None):
                continue
            prior = [x for x in gl[:i] if x["team"] == g["team"]]
            snaps = [x["snap"] for x in prior if x["snap"]]
            usual = float(np.median(snaps)) if snaps else None
            hist = [x for x in prior if healthy(x, usual)][::-1]   # newest first
            if len(hist) < 2:
                continue
            tl = [tv for wk, tv in team_list[(s, g["team"])] if wk < g["w"]][::-1][:5]
            vol = float(np.mean([tv["tgt"] for tv in tl])) if tl else g["team_tgt"]
            exp_qb = ctx.expected_starter(g["team"], s, g["w"])[0]
            win_qbs = {x["qb"] for x in hist[:4]}
            rows.append({"s": s, "w": g["w"], "team": g["team"], "gsis": gsis, "name": g["name"], "pos": g["pos"],
                         "actual_share": g["share"], "actual_tgt": g["tgt"], "actual_pts": g["pts"],
                         "team_tgt": g["team_tgt"], "vol": vol, "hist": hist, "exp_qb": exp_qb,
                         "game_qb": g["qb"], "change": len(win_qbs | {exp_qb}) > 1,
                         "cl": stats.game_cluster(s, g["w"], g["team"], team.get((s, g["w"], g["team"]), {}).get("opp"))})
    return rows


# ---------------------------------------------------------------------------
# 1. Share predictors
# ---------------------------------------------------------------------------
def _wmean(gs, ws):
    ws = [w * (0.5 if g["team_att"] >= BIG_PASS else 1.0) for g, w in zip(gs, ws)]
    return sum(w * g["share"] for g, w in zip(gs, ws)) / (sum(ws) or 1.0)


def current(r):
    h = r["hist"][:4]
    return _wmean(h, W4[:len(h)])


def season(r):
    return _wmean(r["hist"], [1.0] * len(r["hist"]))


def season_tw(r):
    """Season-to-date as sum of targets / sum of team targets."""
    return sum(g["tgt"] for g in r["hist"]) / (sum(g["team_tgt"] for g in r["hist"]) or 1.0)


def equal4(r):
    h = r["hist"][:4]
    return _wmean(h, [1.0] * len(h))


def last8(r):
    h = r["hist"][:8]
    return _wmean(h, [8, 7, 6, 5, 4, 3, 2, 1][:len(h)])


def pre_change(r):
    """Games before the expected starter's first start this season (all games if none yet)."""
    q = r["exp_qb"]
    with_q = [g for g in r["hist"] if g["qb"] == q]
    if not with_q:
        return season(r)
    first = min(g["w"] for g in with_q)
    pre = [g for g in r["hist"] if g["w"] < first]
    return _wmean(pre, [1.0] * len(pre)) if len(pre) >= 2 else season(r)


def same_qb(r, k):
    """His games with the expected starter, shrunk toward his season share by k games."""
    q = r["exp_qb"]
    with_q = [g for g in r["hist"] if g["qb"] == q][:4]
    n = len(with_q)
    m = _wmean(with_q, W4[:n]) if n else 0.0
    return (n * m + k * season(r)) / (n + k)


def blend(a):
    return lambda r: a * current(r) + (1 - a) * season(r)


def window_shrunk(k):
    """Current window shrunk toward his season-to-date share by k games."""
    return lambda r: (min(len(r["hist"]), 4) * current(r) + k * season(r)) / (min(len(r["hist"]), 4) + k)


SHARE = {
    "current (model.role)": current,
    "season to date": season,
    "season to date (target-weighted)": season_tw,
    "pre-change only": pre_change,
    "equal weights, last 4": equal4,
    "last 8, weights 8..1": last8,
    "blend 0.75 current": blend(0.75),
    "blend 0.5": blend(0.5),
    "blend 0.25 current": blend(0.25),
    "window shrunk to season, k=2": window_shrunk(2),
    "same QB, shrunk k=2": lambda r: same_qb(r, 2),
    "same QB, shrunk k=4": lambda r: same_qb(r, 4),
}
FAMILIES = {   # rolling choice among these (with the current window) per season
    "blend (rolling a)": ("blend 0.75 current", "blend 0.5", "blend 0.25 current", "season to date"),
    "same QB (rolling k)": ("same QB, shrunk k=2", "same QB, shrunk k=4"),
}


def ppt_of(r, games, pos_ppt):
    """His points per target this season (earlier games) plus last season at half weight, shrunk."""
    t = sum(g["tgt"] for g in r["hist"]); p = sum(g["pts"] for g in r["hist"])
    last = games.get((r["s"] - 1, r["gsis"]), [])
    t += 0.5 * sum(g["tgt"] for g in last); p += 0.5 * sum(g["pts"] for g in last)
    m = pos_ppt.get((r["s"], r["pos"]), 1.8)
    return (p + PPT_SHRINK * m) / (t + PPT_SHRINK)


def pos_ppt_table(games):
    """Position points per target, from the previous season (point-in-time for every week)."""
    acc = defaultdict(lambda: [0.0, 0.0])
    for (s, _), gl in games.items():
        for g in gl:
            acc[(s + 1, g["pos"])][0] += g["pts"]; acc[(s + 1, g["pos"])][1] += g["tgt"]
    return {k: v[0] / v[1] for k, v in acc.items() if v[1]}


def err_sets(rows, preds, key):
    """{season: [errors]} for a predictor (share -> targets or points)."""
    out = defaultdict(list)
    for r, p in zip(rows, preds):
        out[r["s"]].append(p - r[key])
    return out


def gain(rows_by, ea, eb, seasons):
    a = [x for s in seasons for x in ea[s]]; b = [x for s in seasons for x in eb[s]]
    cl = [r["cl"] for s in seasons for r in rows_by[s]]
    return QE.gain(a, b, cl) if a else None


def compare(rows, base_pred, var_pred, key):
    by = defaultdict(list)
    for r in rows:
        by[r["s"]].append(r)
    ea, eb = err_sets(rows, base_pred, key), err_sets(rows, var_pred, key)
    res = {str(s): gain(by, ea, eb, (s,)) for s in EVAL}
    res["pooled"] = gain(by, ea, eb, EVAL)
    per = [res[str(s)] for s in EVAL if res[str(s)]]
    ok = sum(1 for g in per if g["se"] is not None and g["gain"] >= -g["se"])
    p = res["pooled"]
    res["verdict"] = {"passes": bool(p and p["z"] is not None and p["z"] > 2 and p["pct"] >= 0.5 and ok >= 4
                                     and res[str(EVAL[-1])] and res[str(EVAL[-1])]["gain"] >= 0),
                      "seasons_ok": ok}
    return res


def rolling(rows, preds: dict, members, key):
    """Per season, the member (or current) with the lowest MAE on earlier seasons."""
    by = defaultdict(list)
    for i, r in enumerate(rows):
        by[r["s"]].append(i)
    out = [None] * len(rows)
    chosen = {}
    cands = ["current (model.role)"] + list(members)
    for s in SEASONS:
        prior = [i for y in SEASONS if y < s for i in by[y]]
        if prior:
            best = min(cands, key=lambda c: np.mean([abs(preds[c][i] - rows[i][key]) for i in prior]))
        else:
            best = "current (model.role)"
        chosen[s] = best
        for i in by[s]:
            out[i] = preds[best][i]
    return out, chosen


def role_study(rows, games):
    pos_ppt = pos_ppt_table(games)
    ppt = [ppt_of(r, games, pos_ppt) for r in rows]
    shares = {lab: [fn(r) for r in rows] for lab, fn in SHARE.items()}
    preds_t = {lab: [sh * r["vol"] for sh, r in zip(v, rows)] for lab, v in shares.items()}
    preds_p = {lab: [t * k for t, k in zip(v, ppt)] for lab, v in preds_t.items()}
    out = {}
    for subset, keep in (("QB-change rows", lambda r: r["change"]), ("all rows", lambda r: True),
                         ("same-QB rows", lambda r: not r["change"])):
        idx = [i for i, r in enumerate(rows) if keep(r)]
        rs = [rows[i] for i in idx]
        sub = {"n": len(rs), "n_by_season": {str(s): sum(1 for r in rs if r["s"] == s) for s in SEASONS},
               "mae_current_targets": round(float(np.mean([abs(preds_t["current (model.role)"][i] - rows[i]["actual_tgt"])
                                                           for i in idx])), 4), "variants": {}}
        for key, P in (("actual_tgt", preds_t), ("actual_pts", preds_p)):
            Ps = {lab: [v[i] for i in idx] for lab, v in P.items()}
            for lab in SHARE:
                if lab == "current (model.role)":
                    continue
                sub["variants"].setdefault(lab, {})[key] = compare(rs, Ps["current (model.role)"], Ps[lab], key)
            for fam, mem in FAMILIES.items():
                sel, chosen = rolling(rs, Ps, mem, key)
                sub["variants"].setdefault(fam, {})[key] = {**compare(rs, Ps["current (model.role)"], sel, key),
                                                            "chosen": {str(k): v for k, v in chosen.items()}}
        out[subset] = sub
    return out, shares, ppt


# ---------------------------------------------------------------------------
# 2. QB quality on efficiency (and volume)
# ---------------------------------------------------------------------------
def quality_study(rows, games, ctx, pj, shares, ppt):
    """Points = current-window targets x ppt x (q_now / q_behind)^e; volume x (db_now / db_team)^e."""
    qnow, qbehind = [], []
    for r in rows:
        qn = ctx.quality(r["exp_qb"], r["s"], r["w"])[0] if r["exp_qb"] else 1.0
        # quality of the starters behind his points per target: his games this season, target-weighted
        tw = defaultdict(float)
        for g in r["hist"]:
            if g["qb"]:
                tw[g["qb"]] += g["tgt"]
        tot = sum(tw.values())
        qb_ = sum(v * ctx.quality(q, r["s"], r["w"])[0] for q, v in tw.items()) / tot if tot else qn
        qnow.append(qn); qbehind.append(qb_)
    ratio = np.array(qnow) / np.maximum(np.array(qbehind), 0.3)
    base_t = np.array([sh * r["vol"] for sh, r in zip(shares["current (model.role)"], rows)])
    base_p = base_t * np.array(ppt)
    preds = {f"efficiency x ratio^{e}": list(base_p * ratio ** e) for e in (0.25, 0.5, 1.0)}
    # volume: the expected starter's projected dropbacks against the team's recent dropbacks
    vr = []
    for r in rows:
        p = pj.project(r["exp_qb"], r["team"], r["s"], r["w"], raw=True) if r["exp_qb"] else None
        recent = [x for x in pj.team_list.get(r["team"], []) if x[0] == r["s"] and x[1] < r["w"]][-5:]
        tdb = np.mean([x[2] for x in recent]) if recent else None
        vr.append(p["dropbacks"] / tdb if p and tdb else 1.0)
    vr = np.clip(np.array(vr), 0.6, 1.5)
    for e in (0.5, 1.0):
        preds[f"volume x dropback ratio^{e}"] = list(base_p * vr ** e)
    preds["efficiency^0.5 and volume^0.5"] = list(base_p * ratio ** 0.5 * vr ** 0.5)
    out = {}
    for subset, keep in (("QB-change rows", lambda r: r["change"]), ("all rows", lambda r: True)):
        idx = [i for i, r in enumerate(rows) if keep(r)]
        rs = [rows[i] for i in idx]
        bp = [float(base_p[i]) for i in idx]
        sub = {"n": len(rs), "variants": {}}
        allp = {"current (model.role)": bp, **{k: [v[i] for i in idx] for k, v in preds.items()}}
        for lab in preds:
            sub["variants"][lab] = compare(rs, bp, allp[lab], "actual_pts")
        for fam, mem in (("efficiency (rolling e)", [k for k in preds if k.startswith("efficiency x")]),
                         ("volume (rolling e)", [k for k in preds if k.startswith("volume")])):
            sel, chosen = rolling(rs, allp, mem, "actual_pts")
            sub["variants"][fam] = {**compare(rs, bp, sel, "actual_pts"), "chosen": {str(k): v for k, v in chosen.items()}}
        out[subset] = sub
    return out, qnow, qbehind


# ---------------------------------------------------------------------------
# 3. Mid-season starters' progression
# ---------------------------------------------------------------------------
def progression(ctx, pj, sc):
    """Per start with the team this season: actual - qb_proj projection (league points), and
    EPA/dropback, YPA, sack rate, completion rate against his own prior (qb_proj history,
    shrunk), for mid-season takeovers vs Week 1 starters."""
    from qb_proj import P
    ix = {k: i for i, k in enumerate(P)}
    starts = defaultdict(list)    # (s, team, q) -> [weeks started]
    w1 = {}
    for (s, w, team) in sorted(pj.games):
        if s < FIRST_SEASON + 1:
            continue
        q = ctx.game_starter(s, w, team)
        if not q:
            continue
        starts[(s, team, q)].append(w)
        w1.setdefault((s, team), q)    # the team's first game of the season
    recs = []
    for s in SEASONS:
        pj.calibration(s)          # fitted with the real expected starters before the override below
    orig = pj.starter
    for (s, team, q), wks in starts.items():
        mid = w1.get((s, team)) != q
        for k, w in enumerate(wks, 1):
            act = pj.actual_line(q, s, w, team)
            # project him as the starter: no backup share for a surprise start
            pj.starter = lambda t, ss, ww, _q=q, _k=(team, s, w): _q if (t, ss, ww) == _k else orig(t, ss, ww)
            p = pj.project(q, team, s, w)
            pj.starter = orig
            if not act or not p:
                continue
            g = next(x for x in pj.qb[q] if x[0] == s and x[1] == w and x[2] == team)
            pv = g[3]
            if pv[ix["db"]] < 10:
                continue
            hist = pj.history(q, s, w)
            hp, _, _ = pj._sums(hist, s)
            pr = pj.priors(s, w)
            lo = pr["lo_p"]

            def rate(n, d, k=300):
                prior = lo[ix[n]] / lo[ix[d]] if lo[ix[d]] else 0.0
                return (hp[ix[n]] + k * prior) / (hp[ix[d]] + k)
            actual_pts = sum(v * sc.get(kk, 0.0) for kk, v in act.items())
            recs.append({"s": s, "w": w, "team": team, "q": q, "k": k, "mid": mid, "prior_db": hp[ix["db"]],
                         "planned": ctx.expected_starter(team, s, w)[0] == q, "db": pv[ix["db"]],
                         "res_pts": actual_pts - p["pts"],
                         "res_epa": pv[ix["epa"]] / pv[ix["db"]] - rate("epa", "db"),
                         "res_ypa": (pv[ix["yds"]] / pv[ix["att"]] - rate("yds", "att")) if pv[ix["att"]] else 0.0,
                         "res_sack": pv[ix["sack"]] / pv[ix["db"]] - rate("sack", "db"),
                         "res_cmp": (pv[ix["cmp"]] / pv[ix["att"]] - rate("cmp", "att")) if pv[ix["att"]] else 0.0,
                         "cl": stats.game_cluster(s, w, team, pj.games[(s, w, team)][0])})
    out = {}
    for grp, keep in (("mid-season takeovers", lambda x: x["mid"]), ("Week 1 starters", lambda x: not x["mid"]),
                      ("takeovers with < 300 prior dropbacks", lambda x: x["mid"] and x["prior_db"] < 300),
                      ("takeovers, planned starts (expected starter before kickoff)", lambda x: x["mid"] and x["planned"]),
                      ("takeovers, unplanned (came in for the expected starter)", lambda x: x["mid"] and not x["planned"])):
        rs = [x for x in recs if keep(x)]
        tab = {}
        for lo_, hi_ in ((1, 2), (3, 4), (5, 6), (7, 8), (9, 17)):
            b = [x for x in rs if lo_ <= x["k"] <= hi_]
            if len(b) < 10:
                continue
            tab[f"starts {lo_}-{hi_}"] = {"n": len(b), "dropbacks": round(float(np.mean([x["db"] for x in b])), 1), **{
                m: _cm([x[m] for x in b], [x["cl"] for x in b]) for m in ("res_pts", "res_epa", "res_ypa", "res_sack", "res_cmp")}}
        # slope of the residual on log(start number), clustered SE (via the pairs bootstrap-free CR1)
        slope = {m: _slope([math.log(x["k"]) for x in rs], [x[m] for x in rs], [x["cl"] for x in rs])
                 for m in ("res_pts", "res_epa", "res_ypa", "res_sack", "res_cmp")}
        out[grp] = {"n": len(rs), "by_start": tab, "slope_per_log_start": slope}
    out["panel"] = panel(recs)
    return out, recs


def panel(recs, n_min=6):
    """Same QB, same team-season, 6+ starts: starts 4-6 minus starts 1-3, per QB-season (each one
    a unit), for takeovers and Week 1 starters; and the difference between the two groups."""
    by = defaultdict(list)
    for x in recs:
        by[(x["s"], x["team"], x["q"], x["mid"])].append(x)
    diffs = {True: defaultdict(list), False: defaultdict(list)}
    for (s, team, q, mid), xs in by.items():
        xs = sorted(xs, key=lambda x: x["k"])
        if len(xs) < n_min or xs[n_min - 1]["k"] != n_min:
            continue
        a, b = xs[:3], xs[3:6]
        for m in ("res_pts", "res_epa", "res_ypa", "res_sack", "res_cmp"):
            diffs[mid][m].append(np.mean([x[m] for x in b]) - np.mean([x[m] for x in a]))
    out = {}
    for mid, lab in ((True, "takeovers"), (False, "Week 1 starters")):
        out[lab] = {m: {"n": len(v), "mean": round(float(np.mean(v)), 4),
                        "se": round(float(np.std(v, ddof=1) / math.sqrt(len(v))), 4)} for m, v in diffs[mid].items() if len(v) > 2}
    out["takeovers - Week 1 starters"] = {
        m: {"mean": round(out["takeovers"][m]["mean"] - out["Week 1 starters"][m]["mean"], 4),
            "se": round(math.hypot(out["takeovers"][m]["se"], out["Week 1 starters"][m]["se"]), 4)}
        for m in out.get("takeovers", {}) if m in out.get("Week 1 starters", {})}
    return out


def _cm(v, cl):
    c = stats.cluster_mean(list(map(float, v)), cl)
    return {"mean": round(c["mean"], 4), "se": None if c["se"] is None else round(c["se"], 4)}


def _slope(x, y, cl):
    x = np.array(x); y = np.array(y)
    if len(x) < 20:
        return None
    X = np.column_stack([np.ones(len(x)), x])
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    res = y - X @ b
    inv = np.linalg.inv(X.T @ X)
    groups = defaultdict(lambda: np.zeros(2))
    for xi, ri, c in zip(X, res, cl):
        groups[c] += xi * ri
    meat = sum(np.outer(g, g) for g in groups.values())
    G = len(groups)
    V = inv @ meat @ inv * G / (G - 1)
    return {"slope": round(float(b[1]), 4), "se": round(float(math.sqrt(V[1, 1])), 4)}


def ramp_test(ctx, pj, sc, recs):
    """If takeovers' residuals rise with starts, a shrunk ramp on their projection:
    pts x (1 + c (log k - mean log k)) for mid-season takeovers, c from earlier seasons."""
    by = defaultdict(list)
    for x in recs:
        if x["mid"] and x["planned"]:   # the board only projects a takeover once he is the expected starter
            by[x["s"]].append(x)
    base, var, cl, seasons_of = [], [], [], []
    chosen = {}
    for s in EVAL:
        train = [x for y in EVAL if y < s for x in by[y]] + ([x for x in recs if x["s"] == FIRST_SEASON + 1 and x["mid"]]
                                                             if False else [])
        if len(train) >= 50:
            xs = np.array([math.log(x["k"]) for x in train]); ys = np.array([x["res_pts"] for x in train])
            c = float(np.polyfit(xs, ys, 1)[0])
            m = float(xs.mean())
        else:
            c, m = 0.0, 0.0
        chosen[s] = round(c, 3)
        for x in by[s]:
            base.append(-x["res_pts"])   # projection - actual
            var.append(-x["res_pts"] + c * (math.log(x["k"]) - m))
            cl.append(x["cl"]); seasons_of.append(s)
    res = {}
    for s in EVAL:
        ii = [i for i, y in enumerate(seasons_of) if y == s]
        if ii:
            res[str(s)] = QE.gain([base[i] for i in ii], [var[i] for i in ii], [cl[i] for i in ii])
    res["pooled"] = QE.gain(base, var, cl) if base else None
    res["slope_used"] = chosen
    return res


# ---------------------------------------------------------------------------
MATRIX_SHARES = ("season to date (target-weighted)", "blend 0.25 current", "blend 0.5", "last 8, weights 8..1",
                 "same QB, shrunk k=4", "pre-change only")


def qb_volume_ratio(rows, pj, ctx):
    """The expected starter's projected dropbacks over the projection for the starter of the
    team's previous game, same game (1 when he started it): the QB's own effect on volume."""
    out, cache = [], {}
    for r in rows:
        prev = r["hist"][0]["qb"] if r["hist"] else None
        q = r["exp_qb"]
        if not q or not prev or prev == q:
            out.append(1.0)
            continue
        key = (r["s"], r["w"], r["team"])
        if key not in cache:
            a = pj.project(q, r["team"], r["s"], r["w"], raw=True)
            b = pj.project(prev, r["team"], r["s"], r["w"], raw=True)
            cache[key] = float(np.clip(a["dropbacks"] / b["dropbacks"], 0.7, 1.4)) if a and b else 1.0
        out.append(cache[key])
    return out


def smith(rows, shares, ppt, qnow, qbehind):
    """DeVonta Smith (PHI) 2026 under every share variant."""
    out = {}
    for i, r in enumerate(rows):
        if r["s"] == CURRENT and r["name"] == "DeVonta Smith" and r["w"] >= 10:
            out[r["w"]] = {"actual_targets": r["actual_tgt"], "actual_share": round(r["actual_share"], 3),
                           "team_vol": round(r["vol"], 1), "ppt": round(ppt[i], 3),
                           "qb_quality_now": round(qnow[i], 3), "qb_quality_behind": round(qbehind[i], 3),
                           "shares": {k: round(v[i], 3) for k, v in shares.items()},
                           "window": [(g["w"], round(g["share"], 3), g["qb"]) for g in r["hist"][:6]]}
    return out


# ---------------------------------------------------------------------------
# 4. The decision matrix with each variant's volume (calibrate.py's vectorised walk-forward)
# ---------------------------------------------------------------------------
def matrix_test(f, rows, variants: dict, last_week=11, design=None):
    """vol x (variant / current) on WR/TE rows; RB/WR/TE refitted walk-forward with the chosen
    designs; WR+TE graded rows scored per season against the matrix as is."""
    import calibrate as C
    import matrix as M
    C.LAST_WEEK[CURRENT] = last_week
    mrows = C.load_rows()
    to_gsis = f.id_map()
    D = C.Data(mrows, C.opponents())
    idx = {(r["s"], r["w"], r["gsis"]): i for i, r in enumerate(rows)}
    name_idx = {(r["s"], r["w"], r["team"], norm_name(r["name"])): i for i, r in enumerate(rows)}
    join = np.full(D.n, -1)
    for j, r in enumerate(mrows):
        if r["pos"] not in ("WR", "TE"):
            continue
        g = to_gsis.get(r.get("sleeper_id"))
        i = idx.get((r["season"], r["week"], g), name_idx.get((r["season"], r["week"], r.get("team"), norm_name(r.get("name", "")))))
        if i is not None:
            join[j] = i
    vol = D.col("vol").copy()
    choice, helped = M.load_selection()
    fn = C.chosen_fn(choice, helped) if design is None else C.design_fn(design, helped)
    rec = (D.pos == "WR") | (D.pos == "TE")
    out = {"joined": int((join >= 0).sum()), "wr_te_rows": int(rec.sum())}
    base = {}
    for s in EVAL:
        D.extra.pop("vol", None)
        base[s] = C.walk(D, s, {"m": fn})["m"]
    preds = {}
    for lab, ratio in variants.items():
        r_ = np.ones(D.n)
        ok = join >= 0
        r_[ok] = np.array(ratio)[join[ok]]
        D.extra["vol"] = vol * r_
        preds[lab] = {s: C.walk(D, s, {"m": fn})["m"] for s in EVAL}
    D.extra.pop("vol", None)
    change = np.zeros(D.n, bool)
    change[join >= 0] = np.array([rows[i]["change"] for i in join[join >= 0]])
    for lab in variants:
        res = {}
        for sub, msk in (("WR+TE", rec), ("WR+TE QB-change rows", rec & change)):
            per = {}
            for s in EVAL:
                m = msk & (D.season == s) & D.graded
                per[str(s)] = C.compare(D, base[s], preds[lab][s], m)
            pa = np.concatenate([base[s][msk & (D.season == s) & D.graded] for s in EVAL])
            pb = np.concatenate([preds[lab][s][msk & (D.season == s) & D.graded] for s in EVAL])
            act = np.concatenate([D.actual[msk & (D.season == s) & D.graded] for s in EVAL])
            cl = np.concatenate([D.cluster[msk & (D.season == s) & D.graded] for s in EVAL])
            ok = ~np.isnan(pa) & ~np.isnan(pb)
            g = QE.gain((pa - act)[ok], (pb - act)[ok], cl[ok].tolist())
            nok = sum(1 for s in EVAL if per[str(s)].get("se") is not None and per[str(s)]["gain"] >= -per[str(s)]["se"])
            last = per[str(EVAL[-1])]
            res[sub] = {"pooled": g, "per_season": per, "seasons_ok": nok,
                        "passes": bool(g["z"] is not None and g["z"] > 2 and g["pct"] >= 0.5 and nok >= 4
                                       and last.get("gain", -1) >= 0)}
        out[lab] = res
        print(f"  matrix {lab[:40]:40s} " + " | ".join(
            f"{sub}: {_f(v['pooled'])} [" + " ".join(f"{s[2:]}:{100 * v['per_season'][s].get('gain', 0) / max(v['per_season'][s].get('mae_a', 1), 1e-9):+.1f}"
                                                   for s in map(str, EVAL)) + f"] ok {v['seasons_ok']}/6{' PASS' if v['passes'] else ''}"
            for sub, v in res.items()), flush=True)
    return out


def smith_week(games, ctx, team, week=12, gsis=None, name="DeVonta Smith", tm="PHI"):
    """His role for an upcoming week under every variant (history: games before `week`)."""
    gl = next((v for (s, g), v in games.items() if s == CURRENT and v and v[0]["name"] == name), [])
    snaps = [x["snap"] for x in gl if x["snap"] and x["w"] < week]
    usual = float(np.median(snaps)) if snaps else None
    hist = [x for x in gl if x["w"] < week and x["team"] == tm and healthy(x, usual)][::-1]
    tl = sorted(((w, v) for (s, w, t), v in team.items() if s == CURRENT and t == tm and w < week), reverse=True)[:5]
    r = {"hist": hist, "exp_qb": ctx.expected_starter(tm, CURRENT, week)[0], "vol": float(np.mean([v["tgt"] for _, v in tl]))}
    return {"week": week, "expected_qb": ctx.names.get(r["exp_qb"], r["exp_qb"]), "team_targets_last5": round(r["vol"], 1),
            "window": [(g["w"], round(g["share"], 3), ctx.names.get(g["qb"], g["qb"])) for g in hist],
            "shares": {k: round(fn(r), 3) for k, fn in SHARE.items()},
            "targets": {k: round(fn(r) * r["vol"], 1) for k, fn in SHARE.items()}}


def main():
    t0 = time.time()
    f, league, ctx, pj, games, team = load()
    if sys.argv[1:] == ["prog"]:       # progression only, merged into the saved report
        rep = json.loads(OUT.read_text()) if OUT.exists() else {}
        rep["progression"], recs = progression(ctx, pj, league["scoring_settings"])
        rep["ramp"] = ramp_test(ctx, pj, league["scoring_settings"], recs)
        show_prog(rep["progression"], rep["ramp"])
        OUT.write_text(json.dumps(rep, indent=1, default=str))
        return
    rows = build_rows(ctx, games, team)
    print(f"{len(rows)} rows ({sum(r['change'] for r in rows)} QB-change) in {time.time() - t0:.0f}s", flush=True)
    rep = {}
    rep["role"], shares, ppt = role_study(rows, games)
    show_role(rep["role"])
    rep["quality"], qnow, qbehind = quality_study(rows, games, ctx, pj, shares, ppt)
    show_quality(rep["quality"])
    rep["smith"] = smith(rows, shares, ppt, qnow, qbehind)
    print(json.dumps(rep["smith"], indent=1))
    rep["smith_week12"] = smith_week(games, ctx, team)
    print(json.dumps(rep["smith_week12"], indent=1))
    OUT.write_text(json.dumps(rep, indent=1, default=str))
    variants = {lab: [SHARE[lab](r) / max(current(r), 1e-3) for r in rows] for lab in MATRIX_SHARES}
    q_ratio = np.clip(np.array(qnow) / np.maximum(np.array(qbehind), 0.3), 0.5, 1.5)
    variants["efficiency x quality ratio^0.5"] = list(q_ratio ** 0.5)
    variants["volume x QB dropbacks (expected vs previous starter)"] = qb_volume_ratio(rows, pj, ctx)
    rep["matrix"] = matrix_test(f, rows, variants)
    print("  -- with the own design (no Sleeper) for RB/WR/TE")
    rep["matrix_own"] = matrix_test(f, rows, variants, design="own")
    OUT.write_text(json.dumps(rep, indent=1, default=str))
    rep["progression"], recs = progression(ctx, pj, league["scoring_settings"])
    rep["ramp"] = ramp_test(ctx, pj, league["scoring_settings"], recs)
    show_prog(rep["progression"], rep["ramp"])
    OUT.write_text(json.dumps(rep, indent=1, default=str))


def _f(g):
    return f"{g['gain']:+.3f}±{g['se']:.3f} ({g['pct']:+.2f}%)" if g and g.get("se") is not None else "n/a"


def show_role(rep):
    for subset, sub in rep.items():
        print(f"\n== role, {subset}: n {sub['n']} {sub['n_by_season']}, current targets MAE {sub['mae_current_targets']}")
        for lab, v in sub["variants"].items():
            for key in ("actual_tgt", "actual_pts"):
                c = v[key]
                per = " ".join(f"{s[2:]}:{c[s]['pct']:+.1f}" for s in map(str, EVAL) if c.get(s))
                print(f"  {lab[:34]:34s} {key[7:]:4s} pooled {_f(c['pooled'])} [{per}] ok {c['verdict']['seasons_ok']}/6"
                      f"{' PASS' if c['verdict']['passes'] else ''}{' chosen ' + str(c.get('chosen')) if 'chosen' in c else ''}")


def show_quality(rep):
    for subset, sub in rep.items():
        print(f"\n== QB quality on receiver points, {subset}: n {sub['n']}")
        for lab, c in sub["variants"].items():
            per = " ".join(f"{s[2:]}:{c[s]['pct']:+.1f}" for s in map(str, EVAL) if c.get(s))
            print(f"  {lab[:34]:34s} pooled {_f(c['pooled'])} [{per}] ok {c['verdict']['seasons_ok']}/6"
                  f"{' PASS' if c['verdict']['passes'] else ''}")


def show_prog(rep, ramp):
    print("panel (starts 4-6 minus 1-3, same QB):", json.dumps(rep.get("panel")))
    for grp, v in rep.items():
        if grp == "panel":
            continue
        print(f"\n== progression, {grp}: n {v['n']}; slope per log(start): " +
              ", ".join(f"{m} {d['slope']:+.3f}±{d['se']:.3f}" for m, d in v["slope_per_log_start"].items() if d))
        for b, t in v["by_start"].items():
            print(f"  {b:12s} n {t['n']:4d} db {t['dropbacks']:5.1f} " + " ".join(f"{m} {t[m]['mean']:+.3f}±{t[m]['se']}" for m in
                                                       ("res_pts", "res_epa", "res_ypa", "res_sack", "res_cmp")))
    print("ramp test:", {k: (_f(v) if isinstance(v, dict) and "gain" in v else v) for k, v in ramp.items()})


if __name__ == "__main__":
    main()
