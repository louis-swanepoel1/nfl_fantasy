"""Phase 1 research: does the opponent's blitz rate shift which receivers get
the targets? (owner, 4 Dec 2026: Bryce Young -> Tetairoa McMillan vs the
Vikings' blitz). Descriptive only; nothing here feeds the model.

Data (all nflverse, free):
  * FTN charting (`ftn_charting_<season>.csv`, 2022+): per play `n_blitzers`,
    `n_pass_rushers`; one row per play with `date_pulled`. Published weekly
    in season, about two days after Monday night (2024 and 2026 weeks 8-12),
    so week w is usable from week w+1 on (`LAG`).
  * pbp participation (2022-25): `was_pressure`, `defense_man_zone_type`.
    Published after the season only (2025: 10 Feb 2026; no 2026 file), so
    in season it can only give prior-season numbers.
  * play-by-play: passer, targeted receiver, air yards, PPR points.

Usage (numpy, offline research):
  python scripts/research_blitz_share.py --dl .cache_blitz/dl --pbp .cache/pbp_raw \
      --out reports/research_blitz_share_tables.json
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np

SEASONS = (2022, 2023, 2024, 2025, 2026)
LAG = 1                 # FTN week w usable from week w+1
MIN_HALF_BLITZ = 25     # blitzed targeted attempts per half for the pair split
MIN_HALF_NOBLITZ = 60
ROSTER = Path(".cache")


# ---------------------------------------------------------------- loading
def _num(x, default=None):
    try:
        return float(x)
    except (TypeError, ValueError):
        return default


def load_positions(cache: Path) -> dict:
    pos = {}
    for s in SEASONS:
        p = cache / f"roster_weekly_{s}.csv"
        if not p.exists():
            continue
        with open(p, newline="") as fh:
            for r in csv.DictReader(fh):
                if r.get("gsis_id"):
                    pos[r["gsis_id"]] = r.get("position") or ""
    return pos


def load_season(season: int, dl: Path, pbp_dir: Path) -> list[dict]:
    """Dropback plays (REG, charted by FTN) with blitz flag, pressure and
    man/zone where participation has them, and the target if any."""
    ftn = {}
    with open(dl / f"ftn_charting_{season}.csv", newline="") as fh:
        for r in csv.DictReader(fh):
            rush = _num(r["n_pass_rushers"], 0)
            if 3 <= rush <= 11:
                ftn[(r["nflverse_game_id"], r["nflverse_play_id"])] = (
                    1 if _num(r["n_blitzers"], 0) > 0 else 0, int(rush))
    part = {}
    pp = dl / f"pbp_participation_{season}.csv"
    if pp.exists():
        with open(pp, newline="") as fh:
            for r in csv.DictReader(fh):
                wp = (r.get("was_pressure") or "").upper()
                mz = (r.get("defense_man_zone_type") or "").upper()
                part[(r["nflverse_game_id"], r["play_id"])] = (
                    1 if wp == "TRUE" else 0 if wp == "FALSE" else None,
                    1 if mz.startswith("MAN") else 0 if mz.startswith("ZONE") else None)
    src = dl / f"play_by_play_{season}.csv.gz"
    if not src.exists():
        src = pbp_dir / f"play_by_play_{season}.csv.gz"
    out = []
    with gzip.open(src, "rt", newline="") as fh:
        rd = csv.reader(fh)
        h = {k: i for i, k in enumerate(next(rd))}
        g = lambda row, k: row[h[k]]  # noqa: E731
        for row in rd:
            if g(row, "season_type") != "REG" or g(row, "qb_dropback") != "1":
                continue
            if g(row, "two_point_attempt") == "1":
                continue
            key = (g(row, "game_id"), g(row, "play_id"))
            f = ftn.get(key)
            if f is None:
                continue
            pr, mz = part.get(key, (None, None))
            rec = g(row, "receiver_player_id")
            target = g(row, "pass_attempt") == "1" and g(row, "sack") != "1" and rec not in ("", "NA")
            pts = None
            if target:
                pts = (1.0 if g(row, "complete_pass") == "1" else 0.0) \
                    + 0.1 * (_num(g(row, "yards_gained"), 0) if g(row, "complete_pass") == "1" else 0.0) \
                    + (6.0 if g(row, "pass_touchdown") == "1" else 0.0)
            out.append({
                "s": season, "w": int(g(row, "week")), "gid": key[0],
                "off": g(row, "posteam"), "dfn": g(row, "defteam"),
                "qb": g(row, "passer_player_id"), "qbn": g(row, "passer_player_name"),
                "rec": rec if target else None, "recn": g(row, "receiver_player_name") if target else None,
                "air": _num(g(row, "air_yards")) if target else None, "pts": pts,
                "blitz": f[0], "rush": f[1], "press": pr, "man": mz,
            })
    return out


# ---------------------------------------------------------------- helpers
def wcorr(x, y, w=None):
    x, y = np.asarray(x, float), np.asarray(y, float)
    w = np.ones_like(x) if w is None else np.asarray(w, float)
    mx, my = np.average(x, weights=w), np.average(y, weights=w)
    cov = np.average((x - mx) * (y - my), weights=w)
    return float(cov / math.sqrt(np.average((x - mx) ** 2, weights=w) * np.average((y - my) ** 2, weights=w)))


def boot_cov(a, b, n=2000, seed=7):
    """Covariance of two noisy halves = variance of the persistent part.
    Returns (cov, bootstrap SE) over units."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    rng = np.random.default_rng(seed)
    c = float(np.mean((a - a.mean()) * (b - b.mean())))
    bs = []
    for _ in range(n):
        i = rng.integers(0, len(a), len(a))
        bs.append(np.mean((a[i] - a[i].mean()) * (b[i] - b[i].mean())))
    return c, float(np.std(bs))


def rate_reliability(groups):
    """groups: list of (k, n) per unit. True SD of the rate across units after
    removing binomial noise, and the share of observed variance that is real."""
    k = np.array([g[0] for g in groups], float)
    n = np.array([g[1] for g in groups], float)
    p = k / n
    pbar = k.sum() / n.sum()
    obs = float(np.var(p))
    noise = float(np.mean(pbar * (1 - pbar) / n))
    true = max(obs - noise, 0.0)
    return {"units": len(groups), "mean": round(pbar, 4), "obs_sd": round(math.sqrt(obs), 4),
            "true_sd": round(math.sqrt(true), 4), "signal_share": round(true / obs, 3) if obs else 0.0}


# ---------------------------------------------------------------- Q2
def example(plays, qb_name="B.Young", team="CAR", rec_name="T.McMillan", dfn="MIN"):
    res = {}
    for s in (2025, 2026):
        att = defaultdict(int)
        tg = defaultdict(int)
        for p in plays:
            if p["s"] != s or p["off"] != team or p["qbn"] != qb_name or p["rec"] is None:
                continue
            # games McMillan was targeted at least once (he was active)
            att[p["blitz"]] += 1
            if p["recn"] == rec_name:
                tg[p["blitz"]] += 1
        row = {}
        for b in (1, 0):
            n, k = att[b], tg[b]
            if n:
                ph = k / n
                row["blitz" if b else "no_blitz"] = {"att": n, "tgt": k, "share": round(ph, 3),
                                                     "se": round(math.sqrt(ph * (1 - ph) / n), 3)}
        if len(row) == 2:
            d = row["blitz"]["share"] - row["no_blitz"]["share"]
            se = math.hypot(row["blitz"]["se"], row["no_blitz"]["se"])
            row["diff"] = round(d, 3)
            row["z"] = round(d / se, 2) if se else None
        res[s] = row
    # pooled 2025-26
    a = [x for s in (2025, 2026) for x in [res.get(s)] if x and "blitz" in x]
    if len(a) == 2:
        kb = sum(x["blitz"]["tgt"] for x in a); nb = sum(x["blitz"]["att"] for x in a)
        kn = sum(x["no_blitz"]["tgt"] for x in a); nn = sum(x["no_blitz"]["att"] for x in a)
        pb, pn = kb / nb, kn / nn
        se = math.sqrt(pb * (1 - pb) / nb + pn * (1 - pn) / nn)
        res["pooled"] = {"blitz": [kb, nb, round(pb, 3)], "no_blitz": [kn, nn, round(pn, 3)],
                         "diff": round(pb - pn, 3), "se": round(se, 3), "z": round((pb - pn) / se, 2)}
    # defence blitz rates
    rates = {}
    for s in SEASONS:
        tm = defaultdict(lambda: [0, 0])
        for p in plays:
            if p["s"] == s:
                tm[p["dfn"]][0] += p["blitz"]; tm[p["dfn"]][1] += 1
        lg = sum(v[0] for v in tm.values()) / sum(v[1] for v in tm.values())
        order = sorted(tm, key=lambda t: -tm[t][0] / tm[t][1])
        if dfn in tm:
            rates[s] = {"team": round(tm[dfn][0] / tm[dfn][1], 3), "league": round(lg, 3),
                        "rank": order.index(dfn) + 1, "of": len(order),
                        "max": [order[0], round(tm[order[0]][0] / tm[order[0]][1], 3)]}
    res["defence"] = rates
    # CAR games vs MIN, McMillan targets
    vs = defaultdict(lambda: [0, 0, 0, 0])
    for p in plays:
        if p["off"] == team and p["dfn"] == dfn and p["s"] in (2025, 2026):
            v = vs[p["gid"]]
            v[0] += 1; v[1] += p["blitz"]
            if p["rec"] is not None:
                v[2] += 1; v[3] += int(p["recn"] == rec_name)
    res["vs_defence_games"] = {g: {"dropbacks": v[0], "blitz_rate": round(v[1] / v[0], 3),
                                   "targets": v[2], "rec_targets": v[3]} for g, v in vs.items()}
    return res


# ---------------------------------------------------------------- Q3 pairs
def pair_counts(plays, keyfn, flag="blitz"):
    """{(season, team, qb, rec, half): [tgt_f1, att_f1, tgt_f0, att_f0]} over
    games the receiver was targeted in (he was active)."""
    active = set((p["gid"], p["rec"]) for p in plays if p["rec"])
    att = defaultdict(lambda: [0, 0])          # (gid, qb) -> attempts by flag
    tgt = defaultdict(lambda: [0, 0])          # (gid, qb, rec)
    meta = {}
    for p in plays:
        if p["rec"] is None or p[flag] is None:
            continue
        att[(p["gid"], p["qb"])][p[flag]] += 1
        tgt[(p["gid"], p["qb"], p["rec"])][p[flag]] += 1
        meta[p["gid"]] = (p["s"], p["w"], p["off"])
    recs_by_game = defaultdict(set)
    for g, r in active:
        recs_by_game[g].add(r)
    out = defaultdict(lambda: [0, 0, 0, 0])
    for (gid, qb), (a0, a1) in att.items():
        s, w, off = meta[gid]
        for rec in recs_by_game[gid]:
            t0, t1 = tgt.get((gid, qb, rec), (0, 0))
            k = keyfn(s, w, off, qb, rec)
            o = out[k]
            o[0] += t1; o[1] += a1; o[2] += t0; o[3] += a0
    return out


def split_stats(c):
    t1, a1, t0, a0 = c
    p1, p0 = t1 / a1, t0 / a0
    d = p1 - p0
    pb = (t1 + t0) / (a1 + a0)
    se2 = pb * (1 - pb) * (1 / a1 + 1 / a0)
    return d, se2, pb


def pairs_reliability(plays, pos, rec_air, flag="blitz", min1=MIN_HALF_BLITZ, min0=MIN_HALF_NOBLITZ):
    half = pair_counts(plays, lambda s, w, off, qb, rec: (s, off, qb, rec, 0 if w <= 9 else 1), flag)
    rows = []
    for (s, off, qb, rec, h), c in half.items():
        if h != 0:
            continue
        c2 = half.get((s, off, qb, rec, 1))
        if not c2 or min(c[1], c2[1]) < min1 or min(c[3], c2[3]) < min0:
            continue
        if c[0] + c[2] + c2[0] + c2[2] < 20:
            continue
        d1, v1, b1 = split_stats(c)
        d2, v2, b2 = split_stats(c2)
        rows.append({"s": s, "rec": rec, "pos": pos.get(rec, "?"), "d1": d1, "d2": d2, "v1": v1, "v2": v2,
                     "base": (b1 + b2) / 2, "air": rec_air.get((s, rec), 0.0)})
    if not rows:
        return {"pairs": 0}
    d1 = np.array([r["d1"] for r in rows]); d2 = np.array([r["d2"] for r in rows])
    cov, cse = boot_cov(d1, d2)
    noise = float(np.mean([r["v1"] for r in rows] + [r["v2"] for r in rows]))
    obs = float(np.var(np.concatenate([d1, d2])))
    # role: position x aDOT tercile x base-share tercile, group means of the pooled split
    def role(r):
        a = "deep" if r["air"] >= 11 else "mid" if r["air"] >= 6 else "short"
        b = "lead" if r["base"] >= 0.2 else "mid" if r["base"] >= 0.1 else "low"
        return (r["pos"], a, b)
    g = defaultdict(list)
    for r in rows:
        g[role(r)].append((r["d1"] + r["d2"]) / 2)
    # leave-one-out role means so the role does not absorb the pair itself
    rm = []
    for r in rows:
        vals = g[role(r)]
        m = (sum(vals) - (r["d1"] + r["d2"]) / 2) / (len(vals) - 1) if len(vals) > 1 else 0.0
        rm.append(m)
    rm = np.array(rm)
    rcov, rcse = boot_cov(d1 - rm, d2 - rm)
    by_pos = {}
    for p_ in ("WR", "TE", "RB"):
        idx = [i for i, r in enumerate(rows) if r["pos"] == p_]
        if len(idx) > 10:
            by_pos[p_] = {"pairs": len(idx), "mean_d": round(float(np.mean((d1[idx] + d2[idx]) / 2)), 4),
                          "se_mean": round(float(np.std((d1[idx] + d2[idx]) / 2) / math.sqrt(len(idx))), 4),
                          "corr_halves": round(wcorr(d1[idx], d2[idx]), 3)}
    return {"pairs": len(rows), "obs_sd": round(math.sqrt(obs), 4), "noise_sd": round(math.sqrt(noise), 4),
            "cov_halves": round(cov, 5), "cov_se": round(cse, 5),
            "true_sd": round(math.sqrt(max(cov, 0)), 4), "corr_halves": round(wcorr(d1, d2), 3),
            "reliability_half": round(cov / (obs) if obs else 0, 3),
            "after_role_cov": round(rcov, 5), "after_role_cov_se": round(rcse, 5),
            "after_role_true_sd": round(math.sqrt(max(rcov, 0)), 4), "by_pos": by_pos}


def pairs_season(plays, pos, flag="blitz", min1=40, min0=120):
    sea = pair_counts(plays, lambda s, w, off, qb, rec: (s, qb, rec), flag)
    rows = []
    for (s, qb, rec), c in sea.items():
        c2 = sea.get((s + 1, qb, rec))
        if not c2 or min(c[1], c2[1]) < min1 or min(c[3], c2[3]) < min0:
            continue
        d1, v1, _ = split_stats(c)
        d2, v2, _ = split_stats(c2)
        rows.append((d1, d2, v1, v2, pos.get(rec, "?")))
    if not rows:
        return {"pairs": 0}
    d1 = np.array([r[0] for r in rows]); d2 = np.array([r[1] for r in rows])
    cov, cse = boot_cov(d1, d2)
    return {"pairs": len(rows), "corr": round(wcorr(d1, d2), 3), "cov": round(cov, 5), "cov_se": round(cse, 5),
            "true_sd": round(math.sqrt(max(cov, 0)), 4),
            "noise_sd": round(math.sqrt(float(np.mean([r[2] for r in rows] + [r[3] for r in rows]))), 4),
            "obs_sd": round(float(np.std(np.concatenate([d1, d2]))), 4)}


# ---------------------------------------------------------------- Q3 defences
def defence_stability(plays, flag):
    tw = defaultdict(lambda: [0, 0])
    for p in plays:
        if p[flag] is None:
            continue
        tw[(p["s"], p["dfn"], p["w"])][0] += p[flag]
        tw[(p["s"], p["dfn"], p["w"])][1] += 1
    if not tw:
        return {}
    seasons = sorted({k[0] for k in tw})
    # team-season reliability, split half (odd/even weeks)
    ts = defaultdict(lambda: [0, 0, 0, 0])
    for (s, t, w), (k, n) in tw.items():
        o = ts[(s, t)]
        if w % 2:
            o[0] += k; o[1] += n
        else:
            o[2] += k; o[3] += n
    a = [(o[0] / o[1], o[2] / o[3]) for o in ts.values() if o[1] > 50 and o[3] > 50]
    r_half = wcorr([x[0] for x in a], [x[1] for x in a])
    season_rel = rate_reliability([(o[0] + o[2], o[1] + o[3]) for o in ts.values()])
    week_rel = rate_reliability([v for v in tw.values() if v[1] >= 15])
    # season to season
    full = {k: (o[0] + o[2]) / (o[1] + o[3]) for k, o in ts.items()}
    ss = [(full[(s, t)], full[(s + 1, t)]) for (s, t) in full if (s + 1, t) in full]
    # point-in-time prediction of this week's rate: prior weeks this season,
    # shrunk to last season's team rate (or the league) with K plays
    lg = {s: sum(v[0] for k, v in tw.items() if k[0] == s) / sum(v[1] for k, v in tw.items() if k[0] == s)
          for s in seasons}
    K = 150.0
    pred, act, n_ = [], [], []
    for (s, t, w), (k, n) in tw.items():
        prior = [(kk, nn) for (s2, t2, w2), (kk, nn) in tw.items() if s2 == s and t2 == t and w2 <= w - LAG]
        if w <= 3 or n < 15:
            continue
        pk = sum(x[0] for x in prior); pn = sum(x[1] for x in prior)
        base = full.get((s - 1, t), lg.get(s - 1, lg[s]))
        pred.append((pk + K * base) / (pn + K)); act.append(k / n); n_.append(n)
    pred, act, n_ = np.array(pred), np.array(act), np.array(n_, float)
    pbar = float(np.average(act, weights=n_))
    sst = float(np.average((act - pbar) ** 2, weights=n_))
    sse = float(np.average((act - pred) ** 2, weights=n_))
    noise = float(np.mean(pbar * (1 - pbar) / n_))
    return {"seasons": seasons, "league": {s: round(v, 3) for s, v in lg.items()},
            "team_season": season_rel, "team_week": week_rel,
            "split_half_corr": round(r_half, 3), "season_to_season_corr": round(wcorr(*zip(*ss)), 3) if len(ss) > 5 else None,
            "pit_week_r2": round(1 - sse / sst, 3), "pit_week_r2_ceiling": round(1 - noise / sst, 3),
            "pit_rows": len(act)}


# ---------------------------------------------------------------- Q4 size
def effect_size(plays, pos, tau_sd, seasons=(2023, 2024, 2025, 2026), role=None):
    """Point-in-time shift in targets for each receiver-game.
    pair split d: all earlier games of the same QB-receiver pair (FTN weeks
    before this one, LAG), shrunk to 0 (the role mean is ~0, Q3) with
    k = tau^2/(tau^2+SE^2). Opponent blitz rate: its earlier weeks this
    season shrunk to its last-season rate with 150 plays. Shift in targets =
    d x (opp - league) x the QB's targeted attempts in the game (actual)."""
    order = sorted({(p["s"], p["w"]) for p in plays})
    idx = {sw: i for i, sw in enumerate(order)}
    # per game aggregates
    g_att = defaultdict(lambda: [0, 0])               # (gid, qb) attempts by blitz
    g_tgt = defaultdict(lambda: [0, 0])               # (gid, qb, rec)
    g_pts = defaultdict(float)
    g_meta = {}
    g_def = defaultdict(lambda: [0, 0])               # (s, dfn, w)
    for p in plays:
        g_def[(p["s"], p["dfn"], p["w"])][0] += p["blitz"]
        g_def[(p["s"], p["dfn"], p["w"])][1] += 1
        if p["rec"] is None:
            continue
        g_att[(p["gid"], p["qb"])][p["blitz"]] += 1
        g_tgt[(p["gid"], p["qb"], p["rec"])][p["blitz"]] += 1
        g_pts[(p["gid"], p["rec"])] += p["pts"]
        g_meta[p["gid"]] = (p["s"], p["w"], p["off"], p["dfn"])
    lg = defaultdict(lambda: [0, 0])
    for (s, t, w), v in g_def.items():
        lg[s][0] += v[0]; lg[s][1] += v[1]
    team_season = defaultdict(lambda: [0, 0])
    for (s, t, w), v in g_def.items():
        team_season[(s, t)][0] += v[0]; team_season[(s, t)][1] += v[1]
    # walk games in time order, accumulate pair history
    hist = defaultdict(lambda: [0, 0, 0, 0])          # (qb, rec) -> t1 a1 t0 a0 (usable)
    pending = defaultdict(list)                       # order index at which to release
    games_by_sw = defaultdict(list)
    for (gid, qb), a in g_att.items():
        s, w, off, dfn = g_meta[gid]
        games_by_sw[(s, w)].append((gid, qb))
    recs = defaultdict(list)
    for (gid, qb, rec) in g_tgt:
        recs[(gid, qb)].append(rec)
    ppt = defaultdict(lambda: [0.0, 0])               # rec -> pts, targets (usable)
    tau2 = tau_sd ** 2
    rows = []
    for i, sw in enumerate(order):
        for upd in pending.pop(i, []):
            for k, v in upd[0]:
                h = hist[k]
                for j in range(4):
                    h[j] += v[j]
            for r, pt, n in upd[1]:
                ppt[r][0] += pt; ppt[r][1] += n
        s, w = sw
        lgs = lg[s - 1] if (s - 1) in lg else lg[s]
        lgr = lgs[0] / lgs[1]
        upd_pairs, upd_pts = [], []
        for gid, qb in games_by_sw[sw]:
            _, _, off, dfn = g_meta[gid]
            prior_k = sum(v[0] for (s2, t2, w2), v in g_def.items() if s2 == s and t2 == dfn and w2 <= w - LAG)
            prior_n = sum(v[1] for (s2, t2, w2), v in g_def.items() if s2 == s and t2 == dfn and w2 <= w - LAG)
            ls = team_season.get((s - 1, dfn))
            base = ls[0] / ls[1] if ls else lgr
            opp = (prior_k + 150 * base) / (prior_n + 150)
            ex_opp = g_def[(s, dfn, w)][0] / max(g_def[(s, dfn, w)][1], 1)
            a1, a0 = g_att[(gid, qb)]
            att = a1 + a0
            if att < 10:
                continue
            for rec in recs[(gid, qb)]:
                t1, t0 = g_tgt[(gid, qb, rec)]
                h = hist[(qb, rec)]
                if s in seasons and h[1] >= 5 and h[3] >= 10:
                    pb = (h[0] + h[2]) / (h[1] + h[3])
                    d = h[0] / h[1] - h[2] / h[3]
                    se2 = max(pb * (1 - pb) * (1 / h[1] + 1 / h[3]), 1e-6)
                    rm = (role or {}).get(pos.get(rec, "?"), 0.0)
                    dk = rm + (d - rm) * tau2 / (tau2 + se2)
                    pp = ppt[rec]
                    ppt_ = (pp[0] + 30 * 1.75) / (pp[1] + 30)
                    shift_t = dk * (opp - lgr) * att
                    rows.append({"s": s, "w": w, "gid": gid, "rec": rec, "pos": pos.get(rec, "?"),
                                 "base": pb, "d": dk, "opp": opp - lgr, "ex_opp": ex_opp - lgr,
                                 "att": att, "shift_t": shift_t, "shift_p": shift_t * ppt_,
                                 "shift_t_ex": dk * (ex_opp - lgr) * att,
                                 "resid_t": (t1 + t0) - pb * att,
                                 "resid_sh": (t1 + t0) / att - pb})
                upd_pairs.append(((qb, rec), (t1, a1, t0, a0)))
                upd_pts.append((rec, g_pts[(gid, rec)], t1 + t0))
        # this week's games become usable LAG weeks later (next week in the order)
        pending[i + LAG].append((upd_pairs, upd_pts))
    if not rows:
        return {}
    st = np.array([r["shift_t"] for r in rows]); sp = np.array([r["shift_p"] for r in rows])
    out = {"rows": len(rows),
           "abs_shift_targets_quantiles": {q: round(float(np.quantile(np.abs(st), q / 100)), 3) for q in (50, 75, 90, 95, 99)},
           "abs_shift_points_quantiles": {q: round(float(np.quantile(np.abs(sp), q / 100)), 3) for q in (50, 75, 90, 95, 99)},
           "share_over_1_target": round(float(np.mean(np.abs(st) > 1.0)), 4),
           "share_over_0.5_target": round(float(np.mean(np.abs(st) > 0.5)), 4),
           "share_over_0.5_points": round(float(np.mean(np.abs(sp) > 0.5)), 4),
           "share_over_0.25_points": round(float(np.mean(np.abs(sp) > 0.25)), 4),
           "sd_d": round(float(np.std([r["d"] for r in rows])), 4),
           "sd_opp": round(float(np.std([r["opp"] for r in rows])), 4),
           "sd_ex_opp": round(float(np.std([r["ex_opp"] for r in rows])), 4)}
    # ex-post signal check: actual targets over the base share vs the predicted shift
    gids = np.array([r["gid"] for r in rows])
    res = np.array([r["resid_t"] for r in rows])
    for name, x in (("pit", st), ("ex_opp", np.array([r["shift_t_ex"] for r in rows]))):
        out[f"slope_{name}"] = _cluster_slope(x, res, gids)
    by = {}
    for p_ in ("WR", "TE", "RB"):
        m = np.array([r["pos"] == p_ for r in rows])
        if m.sum() > 100:
            by[p_] = {"rows": int(m.sum()), "p90_abs_targets": round(float(np.quantile(np.abs(st[m]), 0.9)), 3),
                      "slope_pit": _cluster_slope(st[m], res[m], gids[m])}
    out["by_pos"] = by
    # game level: does a receiver's share move with the opponent's blitz rate
    # at all (whatever his play-level split)? slope of share residual on the
    # opponent's rate (point-in-time and ex post), by position
    gl = {}
    for p_ in ("WR", "TE", "RB"):
        m = np.array([r["pos"] == p_ for r in rows])
        y = np.array([r["resid_sh"] for r in rows])[m]
        gl[p_] = {"pit": _cluster_slope(np.array([r["opp"] for r in rows])[m], y, gids[m]),
                  "ex_post": _cluster_slope(np.array([r["ex_opp"] for r in rows])[m], y, gids[m])}
    out["game_level_share_on_opp_blitz"] = gl
    return out


def live_check(plays, qb_name="B.Young", team="CAR", rec_name="T.McMillan", dfn="MIN",
               season=2026, week=13, tau_sd=0.015, role_mean=0.0):
    """The owner's example, point-in-time for the coming game."""
    h = [0, 0, 0, 0]
    att_games = defaultdict(int)
    active = {p["gid"] for p in plays if p["recn"] == rec_name and p["off"] == team}
    for p in plays:
        if p["off"] != team or p["qbn"] != qb_name or p["rec"] is None or p["gid"] not in active:
            continue
        if p["s"] > season or (p["s"] == season and p["w"] > week - LAG):
            continue
        hit = int(p["recn"] == rec_name)
        if p["blitz"]:
            h[0] += hit; h[1] += 1
        else:
            h[2] += hit; h[3] += 1
        if p["s"] == season:
            att_games[p["gid"]] += 1
    pb = (h[0] + h[2]) / (h[1] + h[3])
    d = h[0] / h[1] - h[2] / h[3]
    se2 = pb * (1 - pb) * (1 / h[1] + 1 / h[3])
    k = tau_sd ** 2 / (tau_sd ** 2 + se2)
    dk = role_mean + (d - role_mean) * k
    dk_tot = d * 0.0285 ** 2 / (0.0285 ** 2 + se2)
    tm = defaultdict(lambda: [0, 0])
    for p in plays:
        if p["s"] in (season - 1, season) and (p["s"] < season or p["w"] <= week - LAG):
            tm[(p["s"], p["dfn"])][0] += p["blitz"]; tm[(p["s"], p["dfn"])][1] += 1
    lgk = sum(v[0] for (s, t), v in tm.items() if s == season - 1)
    lgn = sum(v[1] for (s, t), v in tm.items() if s == season - 1)
    lg = lgk / lgn
    cur, last = tm[(season, dfn)], tm[(season - 1, dfn)]
    opp = (cur[0] + 150 * last[0] / last[1]) / (cur[1] + 150)
    att = sum(att_games.values()) / len(att_games)
    return {"pair": {"t_blitz": h[0], "a_blitz": h[1], "t_no": h[2], "a_no": h[3], "split": round(d, 3),
                     "se": round(math.sqrt(se2), 3), "base_share": round(pb, 3)},
            "shrunk_split_role": round(dk, 4), "shrunk_split_total_tau": round(dk_tot, 4),
            "opp_rate_pit": round(opp, 3), "league_prior_season": round(lg, 3), "targeted_att_per_game": round(att, 1),
            "shift_targets_role": round(dk * (opp - lg) * att, 3),
            "shift_targets_total_tau": round(dk_tot * (opp - lg) * att, 3),
            "shift_targets_raw": round(d * (opp - lg) * att, 3),
            "base_targets": round(pb * att, 2)}


def _cluster_slope(x, y, cl):
    x = x - x.mean(); y = y - y.mean()
    sxx = float(np.sum(x * x))
    if sxx == 0:
        return None
    b = float(np.sum(x * y)) / sxx
    e = y - b * x
    tot = defaultdict(float)
    for c, v in zip(cl, x * e):
        tot[c] += v
    var = sum(v * v for v in tot.values()) / sxx ** 2
    return {"slope": round(b, 3), "se": round(math.sqrt(var), 3), "z": round(b / math.sqrt(var), 2) if var else None}


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dl", default=".cache_blitz/dl")
    ap.add_argument("--pbp", default=".cache/pbp_raw")
    ap.add_argument("--cache", default=".cache")
    ap.add_argument("--out", default="reports/research_blitz_share_tables.json")
    a = ap.parse_args()
    dl, pbp_dir = Path(a.dl), Path(a.pbp)
    pos = load_positions(Path(a.cache))
    plays = []
    for s in SEASONS:
        ps = load_season(s, dl, pbp_dir)
        print(s, "dropbacks charted", len(ps), "targets", sum(1 for p in ps if p["rec"]))
        plays += ps
    air = defaultdict(lambda: [0.0, 0])
    for p in plays:
        if p["rec"] and p["air"] is not None:
            air[(p["s"], p["rec"])][0] += p["air"]; air[(p["s"], p["rec"])][1] += 1
    rec_air = {k: v[0] / v[1] for k, v in air.items() if v[1]}
    out = {"example": example(plays)}
    out["defence"] = {f: defence_stability(plays, f) for f in ("blitz", "press", "man")}
    out["pairs_half"] = {"blitz": pairs_reliability(plays, pos, rec_air, "blitz"),
                         "press": pairs_reliability([p for p in plays if p["press"] is not None], pos, rec_air, "press", 15, 60),
                         "man": pairs_reliability([p for p in plays if p["man"] is not None], pos, rec_air, "man", 25, 40)}
    out["pairs_half_by_season"] = {s: pairs_reliability([p for p in plays if p["s"] == s], pos, rec_air, "blitz")
                                   for s in SEASONS}
    out["pairs_season"] = {"blitz": pairs_season(plays, pos, "blitz")}
    # Q4 with the most generous persistent SD (the upper 2-SE bound from Q3)
    ph = out["pairs_half"]["blitz"]
    tau_hi = math.sqrt(max(ph["cov_halves"] + 2 * ph["cov_se"], 1e-6))
    tau_pt = math.sqrt(max(ph["cov_halves"], 1e-6))
    role = {p_: v["mean_d"] for p_, v in ph["by_pos"].items()}
    tau_r = math.sqrt(max(ph["after_role_cov"] + 2 * ph["after_role_cov_se"], 1e-6))
    out["live_check"] = live_check(plays, tau_sd=tau_r, role_mean=role.get("WR", 0.0))
    out["effect_size_role"] = {"role_means": role, "tau_after_role_upper": round(tau_r, 4),
                               "upper": effect_size(plays, pos, tau_r, role=role)}
    out["effect_size"] = {"tau_upper": round(tau_hi, 4), "tau_point": round(tau_pt, 4),
                          "upper": effect_size(plays, pos, tau_hi),
                          "point": effect_size(plays, pos, tau_pt),
                          "raw_unshrunk": effect_size(plays, pos, 1.0)}
    Path(a.out).write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps(out, indent=1, default=str)[:20000])


if __name__ == "__main__":
    main()
