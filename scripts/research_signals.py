"""Retired 5 Dec 2026: expert ranks removed (owner; reports/remove_expert_ranks.md). The rank inputs this script
measured are no longer in own_model or keepers; kept as the record, it may measure nothing now.

Research 29 Nov 2026: can free, dated sources close the big-season gap? (offline; numpy)

    python scripts/research_signals.py [--only ecr ngs route] [--quick]

Sources (each cached compactly by its own module, point-in-time):
  1. FantasyPros expert ranks, dated (scripts/ecr_hist.py): weekly, rest-of-season and preseason
     rank within position, from the latest scrape dated before the player's game.
  2. nflverse Next Gen Stats (scripts/ngs.py): separation, cushion, air-yard share, YAC over
     expected (receiving); rush yards over expected, efficiency, 8-man boxes (rushing). Earlier
     weeks only, volume-weighted and shrunk.
  3. Route share (scripts/route_share.py): share of team dropbacks on the field, 2020-2025 only.

Each variant is own_model (no Sleeper input) plus one group of inputs, walked week by week
(each week fitted only on earlier weeks), compared on identical graded rows with own_model as is
(the control), paired and clustered by team-game, seasons pooled with equal weights, ONLY on the
seasons where the source exists (ECR weekly/ROS 2021-24, preseason 2021-25, route share 2021-25,
NGS 2021-26). The verdict is own_model.adopt_verdict with the last covered season as "current".
Also: the sleeper-gap rows (Sleeper 3+ above the control: grading only), the four event subsets,
the player-season view (big seasons: the over-performer decile's late residual) and week by week.
A "stale" walk fits the variant only on seasons <= s-2 (kept from the first pass, when 2025-26 had no ranks).
Writes reports/research_2026_11_29.json.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import calibrate as C  # noqa: E402
import ecr_hist as EH  # noqa: E402
import ngs as NG  # noqa: E402
import own_model as OM  # noqa: E402
import own_model_eval as E  # noqa: E402
import protocol as P  # noqa: E402
import route_share as RS  # noqa: E402
from sources import CACHE, ROOT  # noqa: E402

OUT = ROOT / "reports" / "research_2026_11_29.json"
ALLPOS = ("QB", "RB", "WR", "TE", "K", "DEF")
SKILL = ("RB", "WR", "TE")
SLEEPER_GAP = 3.0


# ---------------------------------------------------------------------------
# Columns aligned to the lab's rows
# ---------------------------------------------------------------------------
def gamedays() -> dict:
    """{(season, week, team): (gameday, first gameday of the week)} from the schedule (ET dates)."""
    out, first = {}, {}
    with (CACHE / "games.csv").open(newline="") as fh:
        for g in csv.DictReader(fh):
            if g["game_type"] != "REG":
                continue
            s, w = int(g["season"]), int(g["week"])
            for t in (g["home_team"], g["away_team"]):
                out[(s, w, t)] = g["gameday"]
            first[(s, w)] = min(first.get((s, w), "9999"), g["gameday"])
    return {k: (v, first[(k[0], k[1])]) for k, v in out.items()}


def ecr_columns(lab, mode="game") -> dict:
    D = lab.D
    with (CACHE / "db_playerids.csv").open(newline="") as fh:
        fp2sl = EH.fp_to_sleeper(csv.DictReader(fh))
    ecr = EH.ECR(EH.load(), fp2sl)
    gd = gamedays()
    cols = {k: np.full(D.n, np.nan) for k in EH.FIELDS}
    g = lab.cols.col("om_g")
    for i, r in enumerate(D.rows):
        day = gd.get((r["season"], r["week"], r["team"]))
        if not day:
            continue
        before = day[0] if mode == "game" else day[1]
        key = r["team"] if r["pos"] == "DEF" else r.get("sleeper_id")
        f = ecr.features(key, r["pos"], r["season"], before, float(g[i]) if r["pos"] in SKILL + ("QB",) else 0.0)
        for k, v in f.items():
            if v is not None:
                cols[k][i] = v
    return cols


def ngs_columns(lab) -> dict:
    D = lab.D
    ng = NG.NGS(NG.load())
    cols = {k: np.full(D.n, np.nan) for k in NG.FIELDS}
    for i, r in enumerate(D.rows):
        if r["pos"] not in SKILL:
            continue
        f = ng.features(lab.key[i], r["season"], r["week"])
        for k, v in f.items():
            cols[k][i] = v
    return cols


def rs_columns(lab) -> dict:
    D = lab.D
    tg = {}
    for s in E.SEASONS:
        with (CACHE / f"stats_player_week_{s}.csv").open(newline="") as fh:
            for r in csv.DictReader(fh):
                if r.get("season_type", "REG") == "REG":
                    tg[(r["player_id"], s, int(r["week"]))] = float(r.get("targets") or 0)
    rs = RS.RouteShare(RS.load(), tg)
    cols = {k: np.full(D.n, np.nan) for k in RS.FIELDS}
    for i, r in enumerate(D.rows):
        if r["pos"] not in SKILL:
            continue
        f = rs.features(lab.key[i], r["season"], r["week"], r["pos"])
        for k, v in f.items():
            if v is not None:
                cols[k][i] = v
    return cols


def fill(cols: dict, D, flag: str | None = None) -> dict:
    """NaN -> the position's median in that season (rows with no scrape / no data), plus a flag."""
    out = {}
    miss = None
    for k, v in cols.items():
        x = v.copy()
        m = np.isnan(x)
        miss = m if miss is None else (miss | m)
        for p in np.unique(D.pos):
            for s in np.unique(D.season):
                sel = (D.pos == p) & (D.season == s)
                ok = sel & ~m
                med = float(np.median(x[ok])) if ok.any() else 0.0
                x[sel & m] = med
        out[k] = x
    if flag:
        out[flag] = miss.astype(float)
    return out


# ---------------------------------------------------------------------------
# Walks and verdicts
# ---------------------------------------------------------------------------
def walk(lab, names_fn, positions, seasons, override, gap=0, need=None):
    """E.walk on `seasons` with override columns (each week fitted only on earlier weeks).
    gap=2: each target season fitted only on seasons <= s-2 (median offsets from those too).
    need: rows that have the source; the variant is fitted only on them and predicts only them,
    every other row keeps the control (live: no ranks -> own_model as is)."""
    D = lab.D
    cols = E.Cols.__new__(E.Cols)
    cols.D, cols.clean, cols.cache = lab.cols.D, lab.cols.clean, dict(lab.cols.cache)
    cols.cache.update(override)
    have = np.ones(D.n, bool) if need is None else need
    if not gap and need is None:
        got = E.walk(D, cols, names_fn, seasons=seasons, positions=positions)
    else:
        got = np.full(D.n, np.nan)
        for s in seasons:
            for w in C.proto_weeks(s):
                test_all = D.graded & (D.season == s) & (D.week == w) & have
                train = ((D.season <= s - gap) if gap else ((D.season < s) | ((D.season == s) & (D.week < w)))) & have
                for pos in positions:
                    test = test_all & (D.pos == pos)
                    if not test.any():
                        continue
                    m = E.fit_np(D, cols, train, pos, s - gap, names_fn(pos), OM.RIDGE.get(pos, 1.0))
                    if m is not None:
                        got[test] = E.predict_np(D, cols, m, test, pos)
    pred = lab.R.base.copy()
    k = np.isin(D.pos, positions) & ~np.isnan(got)
    pred[k] = got[k]
    return pred


def judge(lab, name, pred, positions, seasons, sound=None, target=None, views=True):
    D, a = lab.D, lab.R.base
    cur = max(seasons)
    smask = np.isin(D.season, seasons)
    tab = E.by_pos_season(D, a, pred, positions=tuple(positions), mask=smask)
    gap = np.nan_to_num(D.sleeper - a, nan=-99.0) >= SLEEPER_GAP
    masks = {"sleeper_gap": gap}
    masks.update({k: v for k, v in lab.ev.items()})
    out = {}
    for p in tuple(positions) + ("ALL",):
        sub = {}
        for mk, mm in masks.items():
            sub[mk] = lab.subset(a, pred, mm & smask, p) if p in SKILL + ("ALL",) else \
                C.compare(D, a, pred, D.graded & smask & mm & (D.pos == p))
        tm = sub.get(target) if target else None
        v = OM.adopt_verdict(tab[p]["seasons"], tm, sound, cur)
        out[p] = {"adopt": bool(v["adopt"]) and p != "ALL", "path": v["path"] if p != "ALL" else None,
                  "reasons": v["reasons"] or v["two_se"], "two_se": v["two_se"], "wins_or_ties": v["wins_or_ties"],
                  "pooled": tab[p]["pooled"],
                  "seasons": {Y: {"pct": d.get("pct"), "z": P._z(d), "n": d.get("n")} for Y, d in tab[p]["seasons"].items()},
                  "subsets": sub}
    res = {"positions": out, "seasons": list(seasons), "current": cur, "target": target, "sound": sound}
    if views and set(positions) & set(SKILL):
        k = ~smask
        a2, b2 = a.copy(), pred.copy()
        a2[k], b2[k] = np.nan, np.nan
        ev, ps = lab.views(np.where(k, np.nan, a), np.where(k, np.nan, pred))
        res["player_season"] = {side: {kk: ps[side][kk] for kk in ("late_gain", "late_se", "late_z")} |
                                {"late_resid": [ps[side]["control"]["late_resid"], ps[side]["variant"]["late_resid"]]}
                                for side in ("over", "under")}
        res["weeks_last"] = week_by_week(lab, a, pred, cur, positions)
    lab.results[name] = res
    print(line(name, res), flush=True)
    return res


def week_by_week(lab, a, b, season, positions):
    D = lab.D
    m = D.graded & (D.season == season) & np.isin(D.pos, positions) & ~np.isnan(a) & ~np.isnan(b)
    out = {}
    for w in sorted(set(D.week[m].tolist())):
        k = m & (D.week == w)
        ea, eb = np.abs(a[k] - D.actual[k]).mean(), np.abs(b[k] - D.actual[k]).mean()
        out[int(w)] = round(float((ea - eb) / ea), 4)
    return out


def line(name, res):
    s = []
    for p, d in res["positions"].items():
        pl = d["pooled"]
        zz = " ".join(f"{(x['z'] or 0):+.1f}" for x in d["seasons"].values())
        g = d["subsets"].get("sleeper_gap") or {}
        s.append(f"{p} {100 * (pl['pct'] or 0):+.2f}% z {pl['z']} [{zz}] gap {100 * (g.get('pct') or 0):+.1f}%"
                 + (f" ADOPT({d['path']})" if d["adopt"] else ""))
    ps = res.get("player_season")
    tail = (f" || over late {ps['over']['late_resid'][0]:.2f}->{ps['over']['late_resid'][1]:.2f} z {ps['over']['late_z']}"
            f" under z {ps['under']['late_z']}") if ps else ""
    return f"{name:26s} " + " | ".join(s) + tail


def add(names, positions):
    return lambda p: OM.FEATURES[p] + ([n for n in names if n not in OM.FEATURES[p]] if p in positions else [])


# ---------------------------------------------------------------------------
# Diagnostics: does the source explain the big-season residual?
# ---------------------------------------------------------------------------
def residual_link(lab, col, positions=SKILL, seasons=None):
    """Correlation of the control's residual with a column (rows with data), per position, and
    the mean column among the over-performer decile vs the rest."""
    D, a = lab.D, lab.R.base
    out = {}
    for p in positions:
        m = D.graded & (D.pos == p) & ~np.isnan(a) & ~np.isnan(col)
        if seasons:
            m &= np.isin(D.season, seasons)
        if m.sum() < 100:
            continue
        r = D.actual[m] - a[m]
        x = col[m]
        out[p] = {"n": int(m.sum()), "corr": round(float(np.corrcoef(r, x)[0, 1]), 3)}
        # partial: residual on x given the projection (x orthogonalised against the projection)
        Z = np.column_stack([np.ones(m.sum()), a[m]])
        xr = x - Z @ np.linalg.lstsq(Z, x, rcond=None)[0]
        out[p]["partial_corr"] = round(float(np.corrcoef(r, xr)[0, 1]), 3)
    return out


def over_decile_keys(lab, positions=SKILL, seasons=None):
    import own_views as V
    D, a = lab.D, lab.R.base
    items = [it for it in lab.items({"control": a}, pos=list(positions)) if (not seasons or it["season"] in seasons)]
    ps = V.seasons_of(items, ["control"])
    sel = V.select(ps, ["control"])
    return set(sel["over"]), set(sel["under"])


def big_season_profile(lab, cols: dict, names, seasons):
    """Mean of each column for the over-performer decile, the under decile and the rest
    (RB/WR/TE rows of covered seasons) and its gap to the rest in SDs."""
    D = lab.D
    over, under = over_decile_keys(lab, seasons=seasons)
    key = np.array([f"{k}|{s}" for k, s in zip(lab.key, D.season)])
    ok = np.array([(k, int(s)) in over for k, s in zip(lab.key, D.season)])
    uk = np.array([(k, int(s)) in under for k, s in zip(lab.key, D.season)])
    base = D.graded & np.isin(D.pos, SKILL) & np.isin(D.season, seasons)
    out = {}
    for n in names:
        x = cols[n]
        m = base & ~np.isnan(x)
        sd = float(np.nanstd(x[m])) or 1.0
        rest = m & ~ok & ~uk
        out[n] = {"over": round(float(x[m & ok].mean()), 3), "under": round(float(x[m & uk].mean()), 3),
                  "rest": round(float(x[rest].mean()), 3),
                  "over_vs_rest_sd": round(float((x[m & ok].mean() - x[rest].mean()) / sd), 2)}
    del key
    return out


# ---------------------------------------------------------------------------
def fam_ecr(lab, quick=False):
    t = time.time()
    raw = ecr_columns(lab, "game")
    print(f"ecr columns ({time.time() - t:.0f}s)", flush=True)
    D = lab.D
    cov = {}
    for k in ("ecr_wk_l", "ecr_ros_l", "ecr_pre_l"):
        cov[k] = {int(s): round(float((~np.isnan(raw[k][D.graded & (D.season == s)])).mean()), 3) for s in E.SEASONS}
    lab.results["ecr_coverage"] = cov
    print("coverage", cov, flush=True)
    ranked = {k: round(float(((raw[k.replace('_l', '_na')] == 0) & D.graded & np.isin(D.pos, SKILL)).sum()
                             / max(1, (~np.isnan(raw[k]) & D.graded & np.isin(D.pos, SKILL)).sum())), 3)
              for k in ("ecr_wk_l", "ecr_ros_l", "ecr_pre_l")}
    lab.results["ecr_ranked_share"] = ranked
    def prep(raw):
        out = {}
        for kind in ("wk", "ros", "pre"):
            l = raw[f"ecr_{kind}_l"]
            out[f"ecr_{kind}_l"] = np.nan_to_num(l)
            out[f"ecr_{kind}_l2"] = np.nan_to_num(l) ** 2
            out[f"ecr_{kind}_inv"] = np.nan_to_num(np.exp(-l))
            out[f"ecr_{kind}_na"] = np.nan_to_num(raw[f"ecr_{kind}_na"])
        out["ecr_pre_fade"] = np.nan_to_num(raw["ecr_pre_fade"])
        return out
    ov = prep(raw)
    have = {k: ~np.isnan(raw[f"ecr_{k}_l"]) for k in ("wk", "ros", "pre")}
    lab.ecr, lab.ecr_have = ov, have
    lab.results["ecr_residual_link"] = {k: residual_link(lab, raw[k], positions=ALLPOS,
                                                         seasons=list(E.TARGETS))
                                        for k in ("ecr_wk_l", "ecr_ros_l", "ecr_pre_l")}
    lab.results["ecr_big_season_profile"] = big_season_profile(lab, raw, ["ecr_wk_l", "ecr_ros_l", "ecr_pre_l"],
                                                               list(E.TARGETS))
    print("residual link", lab.results["ecr_residual_link"], flush=True)
    print("big-season profile", lab.results["ecr_big_season_profile"], flush=True)
    sound = ("experts' consensus ranks carry pre-game information our inputs lack (roles, depth-chart "
             "moves, news); measured: given our projection, a better weekly rank goes with a higher "
             "residual (partial r -0.12 to -0.14 at QB/RB/WR/TE, ecr_residual_link)")
    S4 = S5 = list(E.TARGETS)   # 2021-26: the archive plus the latest file's git history cover every season
    WK = ["ecr_wk_l", "ecr_wk_na"]
    WKS = ["ecr_wk_l", "ecr_wk_l2", "ecr_wk_inv", "ecr_wk_na"]
    ROS = ["ecr_ros_l", "ecr_ros_na"]
    PRE = ["ecr_pre_l", "ecr_pre_na", "ecr_pre_fade"]
    runs = [("ecr_wk", WK, S4, have["wk"]), ("ecr_wk_shape", WKS, S4, have["wk"]),
            ("ecr_ros", ROS, S4, have["ros"]), ("ecr_wk_ros", WK + ROS, S4, have["wk"] & have["ros"]),
            ("ecr_pre", PRE, S5, have["pre"]), ("ecr_all", WK + ROS + PRE, S4, have["wk"] & have["ros"] & have["pre"])]
    for name, names, seasons, need in runs:
        pred = walk(lab, add(names, ALLPOS), ALLPOS, seasons, ov, need=need)
        judge(lab, name, pred, ALLPOS, seasons, sound, "sleeper_gap")
        lab.preds[name] = pred
    if quick:
        return
    # Robustness: the week's first kickoff instead of his game (a Friday scrape serves next week).
    raw1 = ecr_columns(lab, "first")
    pred = walk(lab, add(WK, ALLPOS), ALLPOS, S4, {**ov, **prep(raw1)}, need=~np.isnan(raw1["ecr_wk_l"]))
    judge(lab, "ecr_wk_first_kickoff", pred, ALLPOS, S4, sound, "sleeper_gap")
    # Shape and combinations (every season covered).
    WKS_ROS = WKS + ["ecr_ros_l", "ecr_ros_l2", "ecr_ros_inv", "ecr_ros_na"]
    for name, names, need in (("ecr_wk_shape_ros", WKS_ROS, have["wk"] & have["ros"]),
                              ("ecr_shape_all", WKS_ROS + PRE, have["wk"] & have["ros"] & have["pre"])):
        pred = walk(lab, add(names, ALLPOS), ALLPOS, S4, ov, need=need)
        judge(lab, name, pred, ALLPOS, S4, sound, "sleeper_gap")
        lab.preds[name] = pred
    # Choosing among the shaped sets is itself a selection: per position, each season takes the
    # candidate with the lowest MAE pooled over the seasons before it (2021: the simplest).
    cands = ["ecr_wk_shape", "ecr_wk_shape_ros", "ecr_shape_all"]
    D = lab.D
    pred = lab.R.base.copy()
    chosen = {}
    for p in SKILL:
        for Y in S4:
            prior = [s for s in S4 if s < Y]
            if prior:
                def mae(c):
                    return np.mean([np.nanmean(np.abs(lab.preds[c] - D.actual)[D.graded & (D.pos == p) & (D.season == s)])
                                    for s in prior])
                c = min(cands, key=mae)
            else:
                c = cands[0]
            chosen[f"{p}|{Y}"] = c
            k = (D.pos == p) & (D.season == Y)
            pred[k] = lab.preds[c][k]
    lab.results["ecr_selected_choice"] = chosen
    judge(lab, "ecr_selected", pred, SKILL, S4, sound, "sleeper_gap")


def fam_ngs(lab, quick=False):
    t = time.time()
    raw = ngs_columns(lab)
    print(f"ngs columns ({time.time() - t:.0f}s)", flush=True)
    D = lab.D
    ov = fill(raw, D)
    lab.results["ngs_residual_link"] = {k: residual_link(lab, raw[k]) for k in NG.FIELDS}
    lab.results["ngs_big_season_profile"] = big_season_profile(lab, raw, list(NG.FIELDS), E.TARGETS)
    print("ngs link", lab.results["ngs_residual_link"], flush=True)
    sound_rec = ("separation, air-yard share and YAC over expected measure how open and how used a receiver is "
                 "beyond his targets (talent and role)")
    sound_rush = "rush yards over expected per carry separates the back from his line and boxes (talent)"
    S = E.TARGETS
    REC = ["ngs_sep", "ngs_cush", "ngs_iay", "ngs_ays", "ngs_yacoe", "ngs_n"]
    variants = [("ngs_rec", REC, ("WR", "TE"), sound_rec), ("ngs_rec_rb", REC, ("RB",), sound_rec),
                ("ngs_rush", ["ngs_ryoe", "ngs_eff", "ngs_box8", "ngs_rn"], ("RB",), sound_rush)]
    if not quick:
        variants += [("ngs_sep", ["ngs_sep"], ("WR", "TE"), sound_rec), ("ngs_ays", ["ngs_ays"], ("WR", "TE"), sound_rec),
                     ("ngs_yacoe", ["ngs_yacoe"], ("WR", "TE"), sound_rec),
                     ("ngs_ryoe", ["ngs_ryoe"], ("RB",), sound_rush)]
    for name, names, pos, sound in variants:
        pred = walk(lab, add(names, pos), pos, S, ov)
        judge(lab, name, pred, pos, S, sound, "sleeper_gap")
        lab.preds[name] = pred


def fam_route(lab, quick=False):
    t = time.time()
    raw = rs_columns(lab)
    print(f"route share columns ({time.time() - t:.0f}s)", flush=True)
    D = lab.D
    ov = fill(raw, D)
    S5 = [2021, 2022, 2023, 2024, 2025]
    lab.results["rs_residual_link"] = {k: residual_link(lab, raw[k], seasons=S5) for k in RS.FIELDS}
    lab.results["rs_big_season_profile"] = big_season_profile(lab, raw, list(RS.FIELDS), S5)
    print("rs link", lab.results["rs_residual_link"], flush=True)
    sound = "route participation is the role behind targets: a receiver on the field for every dropback earns targets"
    for name, names in (("route_share", ["rs_l4", "rs_s"]), ("route_share_tprr", ["rs_l4", "rs_s", "rs_tprr"])):
        pred = walk(lab, add(names, SKILL), SKILL, S5, ov)
        judge(lab, name, pred, SKILL, S5, sound, "sleeper_gap")


def fam_wired(lab, quick=False):
    """Full check of the adopted inputs through the code the build runs: rows rebuilt from raw
    (own_model.add_fields -> add_ecr at FIELDS_VERSION 9), own_model_eval.walk with NEEDS (rows
    without a dated scrape use the model without ranks), against own_model before the ranks."""
    pred = lab.R.base.copy()
    got = E.walk(lab.D, lab.cols, lambda p: ADOPTED[p], positions=SKILL)
    k = np.isin(lab.D.pos, SKILL) & ~np.isnan(got)
    pred[k] = got[k]
    D = lab.D
    have = lab.cols.present(["ecr_wk_l"])
    lab.results["wired_coverage"] = {int(s): round(float(have[D.graded & np.isin(D.pos, SKILL) & (D.season == s)].mean()), 3)
                                     for s in E.SEASONS}
    sound = "expert ranks carry pre-game news and roles (ecr_residual_link)"
    judge(lab, "wired_ecr (adopted, rows rebuilt)", pred, SKILL, list(E.TARGETS), sound, "sleeper_gap")
    ev, _ = lab.views(lab.R.base, pred)
    lab.results["wired_events"] = {k: {p: {kk: v.get(kk) for kk in ("n", "pct", "z")} for p, v in d.items()}
                                   for k, d in ev.items()}
    print("events", lab.results["wired_events"], flush=True)
    # The 28 Nov live check: big seasons of 2026, means over graded weeks (actual / before / after / Sleeper).
    out = {}
    for nm in ("Jaxon Smith-Njigba", "Puka Nacua", "Bijan Robinson", "Ja'Marr Chase", "Trey McBride",
               "George Pickens", "Chase Brown", "Ladd McConkey", "Tyler Warren"):
        k = D.graded & (D.season == P.CURRENT) & np.array([r.get("name") == nm for r in D.rows])
        if k.any():
            out[nm] = {"n": int(k.sum()), "actual": round(float(D.actual[k].mean()), 1),
                       "before": round(float(lab.R.base[k].mean()), 1), "after": round(float(pred[k].mean()), 1),
                       "sleeper": round(float(np.nanmean(D.sleeper[k])), 1)}
    lab.results["wired_players_2026"] = out
    print("players", out, flush=True)


FAMILIES = {"ecr": fam_ecr, "ngs": fam_ngs, "route": fam_route, "wired": fam_wired}
ADOPTED = dict(OM.FEATURES)   # own_model as adopted (with the expert ranks)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", default=None)
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--on-adopted", action="store_true", help="control = own_model with the ranks (second pass)")
    a = ap.parse_args()
    import own_model_exp2 as X2
    # The control is own_model before this research (no expert ranks): every family is measured
    # against it, and "wired" puts the adopted inputs back through the build's code path.
    if not a.on_adopted:
        OM.FEATURES = {p: [n for n in v if n not in OM.NEEDS] for p, v in ADOPTED.items()}
    t = time.time()
    lab = X2.Lab(lambda *x: None)
    lab.preds = {}
    print(f"lab ready ({time.time() - t:.0f}s)", flush=True)
    for name, fn in FAMILIES.items():
        if a.only and name not in a.only:
            continue
        n0 = set(lab.results)
        fn(lab, a.quick)
        if a.on_adopted:   # second pass: keep both
            for k in set(lab.results) - n0:
                lab.results[f"on_adopted|{k}"] = lab.results.pop(k)
        print(f"-- {name} done ({time.time() - t:.0f}s)", flush=True)
    old = json.loads(OUT.read_text()) if OUT.exists() else {}
    old.update(E._clean(lab.results))
    old["date"] = "2026-11-29"
    OUT.write_text(json.dumps(E._clean(old), indent=1, default=str))
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
