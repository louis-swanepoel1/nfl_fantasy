"""Research Dec 2026: what a player DELIVERS of the level his later weeks are priced at (offline;
numpy). Writes reports/research_delivery.json; the report is reports/research_delivery.md.

    python scripts/research_delivery.py build     # the rows (~15 min), cached
    python scripts/research_delivery.py score     # measure, test, the return-curve reruns
    python scripts/research_delivery.py params    # write data/delivery_params.json (every season)

The board prices a player's later weeks at what he scores in a week he plays (this week and next
from our own model, later weeks (next week + a neutral game) / 2: scripts/later_weeks.py, whose
test graded only the weeks he played). Every later week then counts in full, though he misses
games, loses his role or gets hurt. This script measures the share he delivers, including the
zeros, and tests rest-of-season values with that share applied (scripts/delivery.py).

Rows: one per origin (season, week w0) and player with a matrix row at w0, every position, 2020-26.
Point-in-time, as scripts/research_later_weeks.py: own_model fitted on rows before (s, w0), the
volume model's Ctx cut at w0 with lines for w0 and w0 + 1 only. 2020 has no earlier season, so its
level is own_model fitted on all of 2020: those rows only ever TRAIN the factor for later seasons
(all of 2020 is before 2021), they are never tested.
  RB/WR/TE  the weeks the board publishes (model.Ctx.skill_ros_live): this week our mean, next week
            our model on that game, later weeks later_weeks.later_value; byes empty
  QB/K/DEF  our mean at w0, held (the board's QB weeks move by the component model's ratio, K/DEF by
            our K/DEF model's weeks: second order for a share of the level)
Each row carries what he scored in every week to 17 (0 when he didn't play, any team), whether he
played, his injury listing and absence state at w0 (returns.Returns.state on the report, as a
replay reads him), and the event flags of scripts/own_views.py.
"""
from __future__ import annotations

import argparse
import gzip
import json
import math
import os
import statistics
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import calibrate as C  # noqa: E402
import delivery as DL  # noqa: E402
import later_weeks as LW  # noqa: E402
import model as M  # noqa: E402
import own_model as OM  # noqa: E402
import own_model_eval as E  # noqa: E402
import own_views as OV  # noqa: E402
import protocol as P  # noqa: E402
import research_later_weeks as RL  # noqa: E402
import returns as R  # noqa: E402
import returns_fit as RF  # noqa: E402
import stats as ST  # noqa: E402
from sources import CACHE, ROOT  # noqa: E402

OWN = Path(os.environ.get("DELIVERY_CACHE") or CACHE)     # this script's own caches
ROWS = OWN / "research_delivery_rows.json.gz"
OUT = ROOT / "reports" / "research_delivery.json"
SKILL = ("RB", "WR", "TE")
POSITIONS = ("QB", "RB", "WR", "TE", "K", "DEF")
LAST = 17                      # the fantasy season's last week
TEST_SEASONS = tuple(range(P.FIRST_SCORED, P.CURRENT + 1))


def log(*a):
    print(*a, flush=True)


# ---------------------------------------------------------------------------
# Building the rows
# ---------------------------------------------------------------------------
def source(L: RF.Loader) -> RL.Source:
    """research_later_weeks.Source on the Loader's raw data (one copy in memory)."""
    src = RL.Source.__new__(RL.Source)
    src.league = RF.league()
    src.scoring = src.league["scoring_settings"]
    src.schedule, src.raw, src.cache, src.rest, src.roof = L.schedule, L.raw, {}, {}, {}
    for g in src.schedule:
        s, w = int(g["season"]), int(g["week"])
        for side, home in ((g["home_team"], True), (g["away_team"], False)):
            src.rest[(s, w, side)] = M.num(g.get("home_rest" if home else "away_rest"), None)
            src.roof[(s, w, side)] = g.get("roof") in ("dome", "closed")
    return src


def fit_models(D, cols, s, w0, pos, insample: bool = False):
    """research_later_weeks.fit_models; insample (the first season only): fitted on the whole season."""
    names = OM.FEATURES[pos]
    need = [n for n in names if n in OM.NEEDS]
    train = (D.season == s) if insample else (D.season < s) | ((D.season == s) & (D.week < w0))
    have = cols.present(need) if need else None
    ridge = OM.RIDGE.get(pos, 1.0)
    full = E.fit_np(D, cols, train if have is None else train & have, pos, s, names, ridge, True)
    rest = E.fit_np(D, cols, train, pos, s, [n for n in names if n not in OM.NEEDS], ridge, True) if need else None
    return {"full": full, "rest": rest, "have": have}


def predict2(D, m, X, rows_i, pos):
    """(median, mean) for an explicit feature matrix: own_model_eval.predict_np, and the same without
    the median offsets (own_model.mean_of: the board's sums use the mean)."""
    raw = np.maximum(m["beta"][0] + ((X - m["mu"]) / m["sd"]) @ m["beta"][1:], 0.0)
    med = raw.copy()
    if m["offsets"]:
        b = np.searchsorted(np.array(OM.CALIB_EDGES, float), raw, side="right")
        off = np.array([m["offsets"].get(int(x), 0.0) for x in b])
        med = np.where(off != 0, np.maximum(raw + off, 0.0), raw)
    mean = raw.copy()
    if E.LAYER and pos in OM.QB_LAYER_POS:
        import qb_quality as Q
        prm = OM.layer_params()
        for j, i in enumerate(rows_i):
            k = Q.qb_upgrade_adj(pos, float(med[j]), D.rows[i], prm)[0]
            med[j] *= k
            mean[j] *= k
    return med, mean


def build() -> list[dict]:
    import matrix as MX
    t0 = time.time()
    L = RF.Loader()
    src = source(L)
    rows = E.augmented_rows(log)
    D = C.Data(rows, C.opponents())
    cols = E.Cols(D)
    ids = E.sleeper_to_gsis()
    key = [("DEF:" + r["team"]) if r["pos"] == "DEF" else (r.get("gsis") or ids.get(r.get("sleeper_id") or ""))
           for r in D.rows]
    at = {(r["season"], r["week"], key[i]): i for i, r in enumerate(D.rows) if key[i]}
    out = []
    for s in range(P.FIRST_SEASON, P.CURRENT + 1):
        last = min(LAST, C.LAST_WEEK.get(s, 18))
        act, full = RF.actual_points(L, s), L.data(s)
        reserve = RF.reserve_weeks(L.raw[s]["rosters"])
        insample = s == P.FIRST_SEASON
        fits0, pg = {}, {}

        def games_of(g, name, team):
            if (g, team) not in pg:
                pg[(g, team)] = {x["week"]: x for x in M.player_games(full, g, name, team, 99)}
            return pg[(g, team)]

        for w0 in range(2, last):
            idx0 = [i for i in np.where((D.season == s) & (D.week == w0))[0] if key[i]]
            if not idx0:
                continue
            ctx = src.ctx(s, w0)
            ret = R.Returns(ctx, {"cells": {}}, {})
            allowed = MX.opp_allowed(ctx.cur, src.scoring, w0)
            vals = [(to or 44) / 2 + (sp or 0) / 2 for (team, wk) in ctx.cur.games if wk == w0 + 1
                    for sp, to, _ in [ctx.cur.lines(team, w0 + 1)]]
            imp_next = statistics.mean(vals) if vals else 22.0
            k_out = (D.season < s) & np.isin(D.pos, SKILL) & (cols.col("dome") == 0)
            if not k_out.any():
                k_out = (D.season == s) & np.isin(D.pos, SKILL) & (cols.col("dome") == 0)
            wind_avg = (float(cols.col("wind")[k_out].mean()), float(cols.col("cold")[k_out].mean()))
            for pos in POSITIONS:
                ii = [i for i in idx0 if D.pos[i] == pos]
                if not ii:
                    continue
                if insample:
                    if pos not in fits0:
                        fits0[pos] = fit_models(D, cols, s, w0, pos, True)
                    fm = fits0[pos]
                else:
                    fm = fit_models(D, cols, s, w0, pos)
                for i0 in ii:
                    r0 = D.rows[i0]
                    team, g = r0["team"], key[i0]
                    use = fm["full"] if (fm["have"] is None or fm["have"][i0]) and fm["full"] else fm["rest"]
                    if use is None:
                        continue
                    names = use["names"]
                    x0 = np.array([cols.col(n)[i0] for n in names], float)
                    weeks = [w for w in range(w0, last + 1) if (team, w) in ctx.cur.games]
                    if not weeks or weeks[0] != w0:
                        continue
                    rec = {"s": s, "w0": w0, "pos": pos, "key": g, "name": r0.get("name") or g, "team": team,
                           "weeks": weeks, "opp": [ctx.cur.games[(team, w)]["opp"] for w in weeks],
                           "p_play": r0.get("p_play"), "miss": OM.value(cols.clean[i0], "om_miss"),
                           "back": OM.value(cols.clean[i0], "om_back"), "yrs": OM.value(cols.clean[i0], "om_yrs"),
                           "games": OM.value(cols.clean[i0], "om_g"), "depth": r0.get("depth_rank"),
                           "snap4": OM.value(cols.clean[i0], "snap4"), "shr": OM.value(cols.clean[i0], "om_shr"),
                           "ev": [k for k, v in OV.events(r0).items() if v]}
                    if pos in SKILL:
                        sp = {"player_id": "gsis:" + g, "gsis_id": g, "full_name": r0.get("name") or g,
                              "position": pos, "team": team}
                        prof = ctx.profile("gsis:" + g, sp)
                        if not prof or prof["team"] != team:
                            continue
                        vols = {w: (ctx.skill_week(prof, w) or {}).get("exp_pts") for w in weeks}
                        X = [x0, np.array(OM.vector(LW.neutral_row(r0), names), float)]
                        nxt = (team, w0 + 1) in ctx.cur.games and w0 + 1 <= last
                        if nxt:
                            w = w0 + 1
                            vol_row = float(OM.value(cols.clean[i0], "vol"))
                            imp0 = float(OM.value(cols.clean[i0], "implied")) or 22.0
                            snap4 = float(OM.value(cols.clean[i0], "snap4"))
                            spread, total, _ = ctx.cur.lines(team, w)
                            imp = (total or 44) / 2 + (spread or 0) / 2
                            dome = src.roof.get((s, w, team), False)
                            wa, ca = (0.0, 0.0) if dome else wind_avg
                            rest = src.rest.get((s, w, team))
                            vw = (vol_row * (vols[w] / vols[w0]) if vols.get(w0) and vols.get(w) is not None
                                  else (vols.get(w) or 0.0))
                            ov = RL.game_inputs(x0, names, vw, vol_row, imp0, snap4, imp, spread or 0.0,
                                                total or 44.0, allowed.get((ctx.cur.games[(team, w)]["opp"], pos), 1.0),
                                                imp_next, wa, ca, 1.0 if rest is not None and rest < 6 else 0.0)
                            xw = x0.copy()
                            for n, v in ov.items():
                                xw[names.index(n)] = v
                            X.append(xw)
                        med, mean = predict2(D, use, np.vstack(X), [i0] * len(X), pos)
                        rec.update(Lmed=float(med[0]), L=float(mean[0]), neutral=float(mean[1]),
                                   N=float(mean[2]) if nxt else None, vol=[vols[w] for w in weeks])
                    else:
                        med, mean = predict2(D, use, x0[None, :], [i0], pos)
                        if pos == "QB" and D.qb_backup[i0]:
                            med = mean = np.array([float(D.qb_own_raw[i0])])
                        rec.update(Lmed=float(med[0]), L=float(mean[0]), qb_start=r0.get("qb_start"))
                    if pos == "DEF":
                        rec["act"] = [float(D.actual[at[(s, w, g)]]) if (s, w, g) in at
                                      and not math.isnan(D.actual[at[(s, w, g)]]) else None for w in weeks]
                        rec["played"] = [int(a is not None) for a in rec["act"]]
                        rec["act"] = [a or 0.0 for a in rec["act"]]
                    else:
                        gm = games_of(g, rec["name"], team) if pos != "K" else {}
                        rec["act"] = [float(act.get((g, w), 0.0)) for w in weeks]
                        rec["played"] = [int(bool((gm.get(w) or {}).get("played")) or (g, w) in act) for w in weeks]
                        lst = ret.rep.final(g, rec["name"], team, w0)
                        rec["listed"], rec["body"] = (lst[0] or None, lst[1] or None) if lst else (None, None)
                        st = ret.state(g, team)
                        if st:
                            rec["state"] = {k: st[k] for k in ("status", "missed", "ir_served", "ir_confirmed", "body",
                                                               "pos", "start", "last_played")}
                        rec["placed"] = int(w0 in reserve.get(g, ()))
                    out.append(rec)
            log(f"{s} W{w0}: {len(out)} rows ({time.time() - t0:.0f}s)")
    return out


def load_rows() -> list[dict]:
    return json.loads(gzip.decompress(ROWS.read_bytes()))


# ---------------------------------------------------------------------------
# Scoring: one cell per (origin row, week ahead)
# ---------------------------------------------------------------------------
ABSENT = ("Out", "Doubtful", "IR")
SOUND = ("a player expected to play now misses games, loses his role or gets hurt in later weeks; "
         "measured on every player-week, zeros included")


VARIANTS = ("control", "uniform", "pos", "pos+returner", "state")


class Cells:
    """Flat arrays, one per (row, horizon 0..5). pub: the number the board publishes for that week
    (model.Ctx.ros_live offline: RB/WR/TE skill_ros_live = this week the mean, next week our model on
    that game, later later_weeks.later_value; QB/K/DEF the mean held)."""

    def __init__(self, rs: list[dict]):
        back = set()
        for r in rs:
            if r.get("back") == 1.0:
                for w in r["weeks"][:DL.RETURN_GAMES]:
                    back.add((r["s"], r["key"], w))
        cl, c = {}, defaultdict(list)
        self.rows = rs
        for i, r in enumerate(rs):
            pos, L = r["pos"], r["L"]
            if pos in SKILL:
                later = LW.later_value(r.get("N"), r["neutral"], L)
                nxt = r["N"] if r.get("N") is not None else LW.later_value(None, r["neutral"], L)
            else:
                nxt = later = L
            listed = r.get("listed")
            absent = bool(listed in ABSENT or (r.get("state") or {}).get("status") in ABSENT or r.get("placed"))
            reserve = bool((r.get("state") or {}).get("status") == "IR" or r.get("placed"))
            ret = (r["s"], r["key"], r["w0"]) in back
            start = DL.starter(pos, r.get("snap4"), r.get("qb_start"))
            state = DL.state_of(listed, ret, start)
            pp = r.get("p_play")
            for j, w in enumerate(r["weeks"]):
                h = w - r["w0"]
                if h > DL.HORIZONS[-1]:     # the table's last horizon (5 off, 15 with derived_later on)
                    break
                c["rid"].append(i); c["s"].append(r["s"]); c["w0"].append(r["w0"]); c["h"].append(h)
                c["pos"].append(POSITIONS.index(pos)); c["L"].append(L)
                c["pub"].append(L if h == 0 else nxt if h == 1 else later)
                c["act"].append(r["act"][j]); c["played"].append(r["played"][j]); c["played0"].append(r["played"][0])
                c["absent"].append(absent); c["res"].append(reserve); c["ret"].append(ret); c["quest"].append(listed == "Questionable")
                c["listed"].append(listed is not None); c["start"].append(start)
                c["state"].append(DL.STATES.index(state)); c["pp"].append(1.0 if pp is None else pp)
                c["cl"].append(cl.setdefault((r["s"], w, r["team"]), len(cl)))
                c["ts"].append(cl.setdefault((r["s"], 0, r["team"]), len(cl)))
        for k, v in c.items():
            setattr(self, k, np.array(v, bool if k in ("absent", "res", "ret", "quest", "listed", "start") else float
                                      if k in ("L", "pub", "act", "played", "played0", "pp") else int))
        self.lvl = self.L >= DL.MIN_LEVEL
        self.scored = self.s >= P.FIRST_SCORED
        # the factor's population: expected to play this week, not priced by an absence rule
        self.elig = self.lvl & ~self.absent & (self.pp >= DL.MIN_P_PLAY)


def ratio(c: Cells, m) -> dict | None:
    """Scored / published (ratio of sums), SE clustered by the target team-game; the share of the
    published points in weeks he played, and scored / published in those weeks."""
    pub, act, pl = c.pub[m], c.act[m], c.played[m]
    B = pub.sum()
    if not len(pub) or B <= 0:
        return None
    R = act.sum() / B
    _, inv = np.unique(c.cl[m], return_inverse=True)
    cs = np.bincount(inv, weights=act - R * pub)
    G = len(cs)
    se = math.sqrt(G / (G - 1) * float((cs ** 2).sum())) / B if G > 1 else None
    pb = float((pub * pl).sum())
    return {"n": int(len(pub)), "ratio": round(float(R), 4), "se": None if se is None else round(se, 4),
            "play": round(pb / B, 4), "when": round(float((act * pl).sum()) / pb, 4) if pb else None}


def fit_table(c: Cells, before: int | None, prior: float = DL.PRIOR) -> dict:
    """delivery.fit on the eligible cells of the seasons before `before` (2020 trains only)."""
    m = c.elig & (c.h >= 1)
    if before is not None:
        m = m & (c.s < before)
    agg = defaultdict(lambda: [0.0, 0.0])
    for s, p, h, st, pub, act in zip(c.s[m], c.pos[m], c.h[m], c.state[m], c.pub[m], c.act[m]):
        a = agg[(int(s), POSITIONS[p], int(h), DL.STATES[st])]
        a[0] += float(pub)
        a[1] += float(act)
    return DL.fit([(k[0], k[1], k[2], k[3], v[0], v[1]) for k, v in agg.items()], before, prior)


def factors(c: Cells, prior: float = DL.PRIOR) -> dict:
    """{variant: factor per cell}, each season's from the table fitted on the seasons before it."""
    out = {k: np.ones(len(c.s)) for k in VARIANTS}
    for y in TEST_SEASONS:
        t = fit_table(c, y, prior)
        for i in np.where((c.s == y) & (c.h >= 1))[0]:
            pos, h = POSITIONS[c.pos[i]], int(c.h[i])
            out["uniform"][i] = t["pooled"][h]
            out["pos"][i] = DL.cell(pos, h, None, t)
            out["state"][i] = DL.cell(pos, h, DL.STATES[c.state[i]], t)
            out["pos+returner"][i] = out["state"][i] if c.ret[i] else out["pos"][i]
    return out


def per_season(s, a, b, y, cl, m, squared=False) -> dict:
    per = {}
    for yy in TEST_SEASONS:
        k = m & (s == yy)
        if not k.any():
            continue
        d = ST.paired_diff((a[k] - y[k]).tolist(), (b[k] - y[k]).tolist(), cl[k].tolist(), squared)
        per[yy] = {"gain": d["mean"], "se": d["se"], "z": d["z"], "n": d["n"], "mae_a": d["loss_a"],
                   "mae_b": d["loss_b"], "pct": d["mean"] / d["loss_a"] if d["loss_a"] else None}
    return per


def both_paths(per: dict, subset: dict | None) -> dict:
    """The two adoption paths of CLAUDE.md, each stated whatever the other says."""
    two = P.adopt(per)
    pl = two["pooled"]
    cz = P._z(per.get(P.CURRENT))
    sz = subset.get("z") if subset else None
    snd = [x for x in (None if pl["z"] is not None and pl["z"] >= OM.SOUND_Z else f"pooled z {pl['z']}",
                       None if cz is not None and cz >= OM.SOUND_Z else f"{P.CURRENT} z {cz and round(cz, 2)}",
                       None if subset is None or not subset.get("n") or (sz is not None and sz >= OM.SOUND_Z)
                       else f"targeted z {sz and round(sz, 2)}") if x]
    house = OM.adopt_verdict(per, subset, SOUND)
    return {"pct": None if pl["pct"] is None else round(100 * pl["pct"], 2), "z": pl["z"], "n": pl["n"],
            "seasons": {y: (None if d.get("pct") is None else round(100 * d["pct"], 2), P._z(d)) for y, d in per.items()},
            "wins_or_ties": two["wins_or_ties"], "two_se": two["adopt"], "two_se_reasons": two["reasons"],
            "sound": not snd, "sound_reasons": snd, "house": [bool(house["adopt"]), house["path"]],
            "subset": None if not subset else {"pct": subset.get("pct"), "z": subset.get("z"), "n": subset.get("n")}}


def one(s, a, b, y, cl, m, squared=False) -> dict:
    """One pooled paired comparison on the rows m (every season together)."""
    if not m.any():
        return {"n": 0}
    d = ST.paired_diff((a[m] - y[m]).tolist(), (b[m] - y[m]).tolist(), cl[m].tolist(), squared)
    return {"pct": round(100 * d["mean"] / d["loss_a"], 2) if d["loss_a"] else None, "z": d["z"], "n": d["n"]}


def _ranks(x):
    r = np.empty(len(x))
    r[np.argsort(x, kind="stable")] = np.arange(len(x))
    return r


def decisions(g, a, b, y, keep) -> dict:
    """Does the factor reorder players? Per origin week (g): rank correlation of the 5-week sum with
    what was scored, level against level x d; and the pairs whose order the factor flips, with the
    share of those the new order gets right."""
    rho, flips, pairs, net, tot = [], 0, 0, [], []
    for gg in np.unique(g[keep]):
        m = keep & (g == gg)
        if m.sum() < 8:
            continue
        aa, bb, yy = a[m], b[m], y[m]
        ry = _ranks(yy)
        rho.append((np.corrcoef(_ranks(aa), ry)[0, 1], np.corrcoef(_ranks(bb), ry)[0, 1]))
        iu = np.triu_indices(len(aa), 1)
        da = np.sign(aa[:, None] - aa[None, :])[iu]
        db = np.sign(bb[:, None] - bb[None, :])[iu]
        dy = np.sign(yy[:, None] - yy[None, :])[iu]
        fl = da * db < 0
        r, w = int((fl & (db * dy > 0)).sum()), int((fl & (db * dy < 0)).sum())
        pairs += len(da)
        flips += int(fl.sum())
        net.append(r - w)
        tot.append(r + w)
    if not rho:
        return {"groups": 0}
    rho = np.array(rho)
    dr = rho[:, 1] - rho[:, 0]
    net, tot = np.array(net, float), np.array(tot, float)
    T = tot.sum()
    share = (net.sum() / T + 1) / 2 if T else None
    e = net - (net.sum() / T) * tot if T else net
    se = math.sqrt(len(net) / (len(net) - 1) * float((e ** 2).sum())) / T / 2 if T and len(net) > 1 else None
    return {"groups": int(len(rho)), "rho_level": round(float(rho[:, 0].mean()), 4),
            "rho_d": round(float(rho[:, 1].mean()), 4), "rho_gain": round(float(dr.mean()), 5),
            "rho_z": round(float(dr.mean() / (dr.std(ddof=1) / math.sqrt(len(dr)))), 2) if dr.std() > 0 else 0.0,
            "pairs": pairs, "flipped": flips, "flip_share": round(flips / pairs, 5) if pairs else None,
            "right": None if share is None else round(float(share), 4), "right_se": None if se is None else round(se, 4)}


def score(rs: list[dict]) -> dict:
    c = Cells(rs)
    out = {"rows": len(rs), "cells": int(len(c.s)), "prior": DL.PRIOR}
    PI = {p: i for i, p in enumerate(POSITIONS)}
    test = c.elig & c.scored
    # 1. measured
    out["measure"] = {p: {h: ratio(c, test & (c.pos == PI[p]) & (c.h == h)) for h in range(0, 6)} for p in POSITIONS}
    out["measure"]["all"] = {h: ratio(c, test & (c.h == h)) for h in range(0, 6)}
    base = c.lvl & c.scored
    hp = base & ~c.absent & ~c.listed & ~c.ret & (c.played0 == 1)
    states = {"healthy and playing": hp, "  starter": hp & c.start, "  backup": hp & ~c.start,
              "Questionable": base & ~c.absent & c.quest & ~c.ret,
              "returner (first 3 games back)": base & ~c.absent & c.ret,
              "did not play, no listing": base & ~c.absent & ~c.listed & ~c.ret & (c.played0 == 0),
              "absent, Out or Doubtful, not on a reserve list (priced by the return curve)": base & c.absent & ~c.res,
              "absent, reserve list (later weeks count 0)": base & c.res}
    out["by_state"] = {k: {p: {h: ratio(c, m & (c.pos == PI[p]) & (c.h == h)) for h in range(0, 6)} for p in POSITIONS}
                       for k, m in states.items()}
    for k, m in states.items():
        out["by_state"][k]["all"] = {h: ratio(c, m & (c.h == h)) for h in range(0, 6)}
    out["starter_share"] = {p: round(float(c.start[test & (c.pos == PI[p]) & (c.h == 0)].mean()), 3) for p in POSITIONS}
    # 2. the fit (every season: what ships), and each test season's
    out["table"] = DL.rounded(fit_table(c, None))
    out["table_before"] = {y: DL.rounded(fit_table(c, y)) for y in TEST_SEASONS}
    # 3. the test
    f = factors(c)
    T = test & (c.h >= 1)
    targ = {"returner": T & c.ret, "questionable": T & c.quest & ~c.ret}
    tests = {}
    for sq in (False, True):
        lab = "mse" if sq else "mae"
        tests[lab] = {}
        for v in VARIANTS:
            b = c.pub * f[v]
            sub = one(c.s, c.pub, b, c.act, c.cl, targ["returner"] | targ["questionable"], sq)
            d = both_paths(per_season(c.s, c.pub, b, c.act, c.cl, T, sq), sub)
            d["by_h"] = {h: one(c.s, c.pub, b, c.act, c.cl, T & (c.h == h), sq) for h in range(1, 6)}
            d["by_pos"] = {p: both_paths(per_season(c.s, c.pub, b, c.act, c.cl, T & (c.pos == PI[p]), sq),
                                         one(c.s, c.pub, b, c.act, c.cl, (targ["returner"] | targ["questionable"])
                                             & (c.pos == PI[p]), sq)) for p in POSITIONS}
            d["targeted"] = {k: one(c.s, c.pub, b, c.act, c.cl, m, sq) for k, m in targ.items()}
            d["played"] = one(c.s, c.pub, b, c.act, c.cl, T & (c.played == 1), sq)
            d["bias"] = round(float((b[T] - c.act[T]).mean()), 3)
            tests[lab][v] = d
        # does the state (or the position) add anything over a plainer factor?
        for a, b in (("uniform", "pos"), ("pos", "pos+returner"), ("pos", "state")):
            d = both_paths(per_season(c.s, c.pub * f[a], c.pub * f[b], c.act, c.cl, T, sq),
                           one(c.s, c.pub * f[a], c.pub * f[b], c.act, c.cl, targ["returner"] | targ["questionable"], sq))
            d["targeted"] = {k: one(c.s, c.pub * f[a], c.pub * f[b], c.act, c.cl, m, sq) for k, m in targ.items()}
            tests[lab][f"{b} over {a}"] = d
    out["tests"] = tests
    # 5-week sums per origin row (the unit a waiver or trade value uses), clustered by team-season
    n = len(rs)
    sums = {v: np.bincount(c.rid[T], weights=(c.pub * f[v])[T], minlength=n) for v in f}
    ysum = np.bincount(c.rid[T], weights=c.act[T], minlength=n)
    cnt = np.bincount(c.rid[T], minlength=n)
    rs_s = np.array([r["s"] for r in rs])
    rs_w = np.array([r["w0"] for r in rs])
    rs_p = np.array([PI[r["pos"]] for r in rs])
    ts = np.zeros(n, int)
    ts[c.rid] = c.ts
    have = cnt >= 1
    out["sums"] = {lab: {v: both_paths(per_season(rs_s, sums["control"], sums[v], ysum, ts, have, sq), None)
                         for v in VARIANTS} for lab, sq in (("mae", False), ("mse", True))}
    # decision relevance
    g = rs_s * 100 + rs_w
    full = cnt >= 3
    lvl = sums["control"] / np.maximum(cnt, 1)
    dec = {}
    for v in VARIANTS[1:]:
        dec[v] = {}
        for name, m in (("RB/WR/TE one pool", np.isin(rs_p, [PI[p] for p in SKILL])),
                        *((p, rs_p == PI[p]) for p in POSITIONS)):
            dec[v][name] = {"all": decisions(g, sums["control"], sums[v], ysum, full & m),
                            "level 6+ a week": decisions(g, sums["control"], sums[v], ysum, full & m & (lvl >= 6))}
    out["decisions"] = dec
    return out


def md(o: dict) -> str:
    """The report's tables."""
    L = []
    f2 = lambda x: "" if x is None else f"{x:.2f}"                               # noqa: E731
    r2 = lambda x: "" if x is None else round(x, 2)                              # noqa: E731
    cell = lambda d: "" if not d else f"{d['ratio']:.2f} ±{d['se']:.2f}"         # noqa: E731
    L.append("### Scored / published, by weeks ahead (expected to play, level 3+, no absence rule; 2021-26)\n")
    L.append("| | n at +1 | this week | +1 | +2 | +3 | +4 | +5 |\n|---|---|---|---|---|---|---|---|")
    for p in (*POSITIONS, "all"):
        m = o["measure"][p]
        L.append(f"| {p} | {m[1]['n']} | " + " | ".join(cell(m[h]) for h in range(6)) + " |")
    L.append("\n### The same, split: share of the published points in weeks he played | scored / published when he played\n")
    L.append("| | this week | +1 | +2 | +3 | +4 | +5 |\n|---|---|---|---|---|---|---|")
    for p in (*POSITIONS, "all"):
        m = o["measure"][p]
        L.append(f"| {p} | " + " | ".join(f"{m[h]['play']:.2f} \\| {m[h]['when']:.2f}" for h in range(6)) + " |")
    L.append("\n### By state at week W (level 3+; scored / published ± SE, n at +1; play share \\| when played at +3)\n")
    for k, t in o["by_state"].items():
        L.append(f"\n**{k.strip()}**\n\n| | n at +1 | +1 | +2 | +3 | +4 | +5 | +3 split |\n|---|---|---|---|---|---|---|---|")
        for p in (*POSITIONS, "all"):
            m = t[p]
            if not m.get(1):
                continue
            sp = f"{m[3]['play']:.2f} \\| {f2(m[3]['when'])}" if m.get(3) else ""
            L.append(f"| {p} | {m[1]['n']} | " + " | ".join(cell(m.get(h)) for h in range(1, 6)) + f" | {sp} |")
    L.append("\n### The fitted table (every season 2020-26; what scripts/delivery.py holds)\n")
    L.append("| | state | +1 | +2 | +3 | +4 | +5 |\n|---|---|---|---|---|---|---|")
    L.append("| every position | all | " + " | ".join(f"{o['table']['pooled'][h]:.3f}" for h in DL.HORIZONS) + " |")
    for p in POSITIONS:
        for st in ("all", *DL.STATES):
            L.append(f"| {p} | {st} | " + " | ".join(f"{o['table'][p][h][st]:.3f}" for h in DL.HORIZONS) + " |")
    for lab, title in (("mae", "absolute error (the house objective)"), ("mse", "squared error (the score a mean is graded on)")):
        t = o["tests"][lab]
        L.append(f"\n### Test, weeks +1 to +5, level x d against level: {title}\n")
        L.append("| change | gain | z | " + " | ".join(str(y) for y in TEST_SEASONS) + " | W/T | 2-SE path | sound path | targeted z | bias |\n"
                 + "|---|---|---|" + "---|" * len(TEST_SEASONS) + "---|---|---|---|---|")
        for v, d in t.items():
            ss = " | ".join(f"{d['seasons'][y][0]:+.2f}" if y in d["seasons"] else "" for y in TEST_SEASONS)
            L.append(f"| {v} | {d['pct']:+.2f}% | {d['z']} | {ss} | {d['wins_or_ties']} | {'yes' if d['two_se'] else 'no'} | "
                     f"{'yes' if d['sound'] else 'no: ' + '; '.join(d['sound_reasons'])} | {r2((d['subset'] or {}).get('z'))} | "
                     f"{d.get('bias', '')} |")
        L.append("\n| change | +1 | +2 | +3 | +4 | +5 | returners | Questionable | weeks he played |\n|---|---|---|---|---|---|---|---|---|")
        pz = lambda d: "" if not d or not d.get("n") else f"{d['pct']:+.2f}% (z {d['z']:.1f})"   # noqa: E731
        for v in VARIANTS[1:]:
            d = t[v]
            L.append(f"| {v} | " + " | ".join(pz(d["by_h"][h]) for h in range(1, 6))
                     + f" | {pz(d['targeted']['returner'])} | {pz(d['targeted']['questionable'])} | {pz(d['played'])} |")
        for v in ("pos over uniform", "pos+returner over pos", "state over pos"):
            d = t[v]
            L.append(f"| {v} | | | | | | {pz(d['targeted']['returner'])} | {pz(d['targeted']['questionable'])} | |")
        L.append("\n| by position | uniform | pos | pos+returner | state | pos: W/T | pos: 2026 (z) | pos: 2-SE | pos: sound |\n|---|---|---|---|---|---|---|---|---|")
        for p in POSITIONS:
            d = t["pos"]["by_pos"][p]
            cur = d["seasons"].get(P.CURRENT, (None, None))
            L.append(f"| {p} | " + " | ".join(f"{t[v]['by_pos'][p]['pct']:+.2f}% (z {t[v]['by_pos'][p]['z']:.1f})" for v in VARIANTS[1:])
                     + f" | {d['wins_or_ties']} | {cur[0]} ({r2(cur[1])}) | {'yes' if d['two_se'] else 'no'} | "
                     f"{'yes' if d['sound'] else 'no: ' + '; '.join(d['sound_reasons'])} |")
        L.append("\n| 5-week sums (team-season clusters) | gain | z | W/T | 2026 |\n|---|---|---|---|---|")
        for v, d in o["sums"][lab].items():
            cur = d["seasons"].get(P.CURRENT, (None, None))
            L.append(f"| {v} | {d['pct']:+.2f}% | {d['z']} | {d['wins_or_ties']} | {cur[0]} (z {r2(cur[1])}) |")
    L.append("\n### Does it reorder players? (5-week sums, per origin week)\n")
    L.append("| factor | pool | rows | rank corr, level | with d | gain (z) | pairs flipped | flipped pairs d gets right |\n|---|---|---|---|---|---|---|---|")
    for v, t in o["decisions"].items():
        for name, dd in t.items():
            for k, d in dd.items():
                if not d.get("groups"):
                    continue
                rt = "" if d["right"] is None else f"{100 * d['right']:.1f}% ±{100 * (d['right_se'] or 0):.1f}"
                L.append(f"| {v} | {name} | {k} | {d['rho_level']:.4f} | {d['rho_d']:.4f} | {d['rho_gain']:+.5f} ({d['rho_z']}) | "
                         f"{d['flipped']} of {d['pairs']} ({100 * d['flip_share']:.2f}%) | {rt} |")
    return "\n".join(L) + "\n"


def write_params(rs: list[dict]) -> None:
    import pprint
    t = DL.rounded(fit_table(Cells(rs), None))
    p = Path(DL.__file__)
    src = p.read_text()
    a, b = "# --- fitted table: research_delivery.py params (do not edit by hand) ---\n", "# --- end fitted table ---\n"
    i, j = src.index(a) + len(a), src.index(b)
    p.write_text(src[:i] + "TABLE = " + pprint.pformat(t, width=110, sort_dicts=False) + "\n" + src[j:])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("build", "score", "params"))
    args = ap.parse_args()
    if args.cmd == "build":
        rs = build()
        ROWS.write_bytes(gzip.compress(json.dumps(rs).encode(), 6))
        log(f"{len(rs)} rows -> {ROWS}")
    elif args.cmd == "score":
        o = score(load_rows())
        OUT.write_text(json.dumps(o, indent=1))
        (OWN / "research_delivery_tables.md").write_text(md(o))
        log(md(o))
    else:
        write_params(load_rows())
        log(json.dumps(DL.rounded(fit_table(Cells(load_rows()), None))["pooled"]))


if __name__ == "__main__":
    main()
