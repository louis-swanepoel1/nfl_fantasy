"""Research 1 Dec 2026: RB/WR/TE later weeks (players[].ros.weekly beyond next week), tested
rolling origin (offline; numpy). Writes reports/research_later_weeks.json.

    python scripts/research_later_weeks.py            # build the rows (~10 min) and score them
    python scripts/research_later_weeks.py --score    # re-score the cached rows

The live board fills RB/WR/TE weeks wk+2 .. 17 with model.Ctx.skill_ros: the volume model's week
(target/carry share x projected team volume x points per touch; future lines from each side's
points scored and allowed) times k = matrix.scale(base, mean), the matrix's view of him this week
over the volume model's, bounded 0.5-1.5. Next week (wk+1) is our own model run on that game.

For each origin week w0 of 2020-26 (2020 only to fit the shrink weights), every RB/WR/TE with a
matrix row at w0 is projected for weeks w0+1 .. w0+5 with what was known at w0:
  - own_model is fitted on rows before (s, w0), exactly as the walk-forward (own_model_eval.walk);
    its prediction for w0 is the level (identical to the walk-forward value);
  - the volume model is model.Ctx cut at w0. The week after w0 keeps its closing lines (books post
    a week ahead); later weeks get no lines, so model.Data.lines estimates them from each side's
    points scored and allowed before w0, as on the live schedule;
  - "own direct" runs the w0 model on the w0 row with the game inputs swapped for week w's (the
    volume model's week, lines or their estimate, implied points and the products with it, the
    opponent's points allowed to the position as of w0, short rest; weather as the training rows'
    average outdoor week, zero in a dome). That is what the board does for next week.
Graded: the weeks he played for the same team, on league scoring of Sleeper's stat lines (the
matrix rows' actual), rows graded as everywhere else (played, level 3+). h = 1 is reported only as a
reference (next week runs own_model directly now); the verdicts use h = 2 .. 5, pooled, paired and
clustered by the target team-game, seasons at equal weight (protocol.adopt / own_model.adopt_verdict).

Methods (L = own level at w0, N = own direct at w0+1, V(w) = volume model's week w as of w0):
  live       V(w) x clip(L / V(w0), 0.5, 1.5)                 (model.Ctx.skill_ros x matrix.scale)
  flat_next  N held                                          (b)
  flat_now   L held                                          (c)
  ratio      L x clip(V(w) / V(w0), 0.75, 1.30)              (d, the QB method)
  ratio_raw / ratio_half   unclipped / square root
  anchor     N x clip(V(w) / V(w0+1), 0.75, 1.30)            (d from next week, as qb_weekly)
  anchor_half             N x (V(w) / V(w0+1)) ^ 0.5
  direct     own_model run on week w's game as of w0         (what the board does for next week)
  neutral    own_model at w0 with a neutral game (spread 0, total 44, average opponent), held
  shrink_*   (1 - lam_h) x base + lam_h x his season average (e), lam_h per horizon fitted on the
             seasons before (2021 on 2020), grid 0 .. 1
  pick       rolling choice: each season uses the method best on the seasons before it
"""
from __future__ import annotations

import argparse
import gzip
import json
import math
import statistics
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import calibrate as C  # noqa: E402
import model as M  # noqa: E402
import own_model as OM  # noqa: E402
import own_model_eval as E  # noqa: E402
import protocol as P  # noqa: E402
import stats as ST  # noqa: E402
import later_weeks as LW  # noqa: E402
from sources import CACHE, ROOT, Fetcher  # noqa: E402

OUT = ROOT / "reports" / "research_later_weeks.json"
ROWS_CACHE = CACHE / "research_later_weeks_rows.json.gz"
SKILL = ("RB", "WR", "TE")
HORIZONS = (1, 2, 3, 4, 5)
GRADED_H = (2, 3, 4, 5)
FIRST_ORIGIN_SEASON = 2021      # 2020 has no earlier season: its own_model fits are unstable
LAST_GAME_WEEK = 17
IMP_SCALED = ("opp_x_imp", "om_xpts_imp", "om_xpts_imp_c", "om_xpts_imp_q", "om_xpts_imp_cq")
LIVE_K = (0.5, 1.5)
RATIO_CLIP = (0.75, 1.30)


def log(*a):
    print(*a, flush=True)


# ---------------------------------------------------------------------------
# Offline data: the shared cache, never re-downloaded
# ---------------------------------------------------------------------------
def readonly_fetcher() -> Fetcher:
    f = Fetcher()
    orig = f._csv

    def _csv(label, url, max_age=0, **kw):
        return orig(label, url, max_age=1e12, **kw)
    f._csv = _csv
    return f


class Source:
    def __init__(self):
        cfg = json.loads((ROOT / "config.json").read_text())
        self.league = json.loads((CACHE / f"sleeper_league_{cfg['league_id']}.json").read_text())
        self.scoring = self.league["scoring_settings"]
        f = readonly_fetcher()
        self.schedule = f.schedule_all()
        self.raw = {s: {"player_weeks": f.player_weeks(s, P.CURRENT), "team_weeks": f.team_weeks(s, P.CURRENT),
                        "snaps": f.snaps(s, P.CURRENT), "injuries": f.injuries(s, P.CURRENT)}
                    for s in range(P.FIRST_SEASON, P.CURRENT + 1)}
        self.cache = {}
        self.rest = {}
        self.roof = {}
        for g in self.schedule:
            s, w = int(g["season"]), int(g["week"])
            for side, home in ((g["home_team"], True), (g["away_team"], False)):
                self.rest[(s, w, side)] = M.num(g.get("home_rest" if home else "away_rest"), None)
                self.roof[(s, w, side)] = g.get("roof") in ("dome", "closed")

    def ctx(self, s: int, w0: int) -> M.Ctx:
        """model.Ctx as the board had it before week w0 (stats before w0; lines for w0 and w0 + 1 only)."""
        r = self.raw[s]
        inp = M.Inputs(season=s, week=w0, league=self.league, roster_name="", roster_id=0, roster_players=[],
                       starters=[], reserve=[], sleeper_players={}, player_weeks=r["player_weeks"],
                       team_weeks=r["team_weeks"], snaps=r["snaps"], injuries=r["injuries"], schedule=self.schedule,
                       injury_source="nflverse", history={y: self.raw[y] for y in self.raw if y < s}, id_map={})
        ctx = M.Ctx(inp, cache=self.cache)
        for (team, wk), g in ctx.cur.games.items():
            if wk >= w0 + 2:   # books post a week ahead: later weeks use model.Data.lines' estimate
                g["spread"] = g["total"] = None
        # rule 3, conditional: teammates listed Out or Doubtful for w0 (matrix.week_rows: rows_out_now, p_play_roles < 0.5)
        ctx.cur.out_now = {x["gsis_id"] for x in r["injuries"]
                           if int(x["week"]) == w0 and x.get("report_status") in ("Out", "Doubtful")}
        return ctx


# ---------------------------------------------------------------------------
# own_model at an origin: fit as the walk-forward does, predict any feature matrix
# ---------------------------------------------------------------------------
def fit_models(D, cols, s, w0, pos):
    names = OM.FEATURES[pos]
    need = [n for n in names if n in OM.NEEDS]
    train = (D.season < s) | ((D.season == s) & (D.week < w0))
    have = cols.present(need) if need else None
    full = E.fit_np(D, cols, train if have is None else train & have, pos, s, names, OM.RIDGE.get(pos, 1.0), True)
    rest = E.fit_np(D, cols, train, pos, s, [n for n in names if n not in OM.NEEDS],
                    OM.RIDGE.get(pos, 1.0), True) if need else None
    return {"full": full, "rest": rest, "have": have, "names": names}


def predict_rows(D, m, X, rows_i, pos) -> np.ndarray:
    """own_model_eval.predict_np on an explicit feature matrix (rows_i: the D rows the layer reads)."""
    v = np.maximum(m["beta"][0] + ((X - m["mu"]) / m["sd"]) @ m["beta"][1:], 0.0)
    if m["offsets"]:
        b = np.searchsorted(np.array(OM.CALIB_EDGES, float), v, side="right")
        off = np.array([m["offsets"].get(int(x), 0.0) for x in b])
        v = np.where(off != 0, np.maximum(v + off, 0.0), v)
    if E.LAYER and pos in OM.QB_LAYER_POS:
        import qb_quality as Q
        prm = OM.layer_params()
        for j, i in enumerate(rows_i):
            v[j] *= Q.qb_upgrade_adj(pos, float(v[j]), D.rows[i], prm)[0]
    return v


# ---------------------------------------------------------------------------
# Building the rows
# ---------------------------------------------------------------------------
def build(src: Source | None = None) -> list[dict]:
    import matrix as MX
    t0 = time.time()
    src = src or Source()
    rows = E.augmented_rows(log)
    D = C.Data(rows, C.opponents())
    cols = E.Cols(D)
    ids = E.sleeper_to_gsis()
    key = [r.get("gsis") or ids.get(r.get("sleeper_id") or "") for r in D.rows]
    at = {}
    for i, r in enumerate(D.rows):
        if r["pos"] in SKILL and key[i]:
            at[(r["season"], r["week"], key[i])] = i
    # weather for weeks whose forecast isn't out: the average outdoor week of earlier seasons
    wind_avg = {}
    for s in range(P.FIRST_SEASON, P.CURRENT + 1):
        k = (D.season < s) & np.isin(D.pos, SKILL) & (cols.col("dome") == 0)
        if not k.any():
            k = (D.season == s) & np.isin(D.pos, SKILL) & (cols.col("dome") == 0)
        wind_avg[s] = (float(cols.col("wind")[k].mean()), float(cols.col("cold")[k].mean()))
    out = []
    check = []
    for s in range(FIRST_ORIGIN_SEASON, P.CURRENT + 1):
        last = min(LAST_GAME_WEEK, C.LAST_WEEK.get(s, 18))
        for w0 in range(2, last - 1):
            idx0 = [i for i in np.where((D.season == s) & (D.week == w0) & np.isin(D.pos, SKILL))[0] if key[i]]
            if not idx0:
                continue
            ctx = src.ctx(s, w0)
            allowed = MX.opp_allowed(ctx.cur, src.scoring, w0)
            weeks = range(w0, min(w0 + max(HORIZONS), last) + 1)
            imp_week = {}
            for w in weeks:
                vals = []
                for (team, wk) in ctx.cur.games:
                    if wk == w:
                        sp, to, _ = ctx.cur.lines(team, w)
                        vals.append((to or 44) / 2 + (sp or 0) / 2)
                imp_week[w] = statistics.mean(vals) if vals else 22.0
            for pos in SKILL:
                ii = [i for i in idx0 if D.pos[i] == pos]
                if not ii:
                    continue
                fm = fit_models(D, cols, s, w0, pos)
                for i0 in ii:
                    r0 = D.rows[i0]
                    team, g = r0["team"], key[i0]
                    use = fm["full"] if (fm["have"] is None or fm["have"][i0]) and fm["full"] else fm["rest"]
                    if use is None:
                        continue
                    sp = {"player_id": "gsis:" + g, "gsis_id": g, "full_name": r0.get("name") or g,
                          "position": pos, "team": team}
                    prof = ctx.profile("gsis:" + g, sp)
                    if not prof or prof["team"] != team:
                        continue
                    names = use["names"]
                    x0 = np.array([cols.col(n)[i0] for n in names], float)
                    vol_row = float(OM.value(cols.clean[i0], "vol"))
                    imp0 = float(OM.value(cols.clean[i0], "implied")) or 22.0
                    snap4 = float(OM.value(cols.clean[i0], "snap4"))
                    X, vols, wks, neutral = [], {}, [], None
                    for w in weeks:
                        if (team, w) not in ctx.cur.games:
                            vols[w] = None
                            continue
                        x = ctx.skill_week(prof, w)
                        vols[w] = None if x is None else float(x["exp_pts"])
                        if w == w0:
                            X.append(x0.copy()); wks.append(w)
                            # a neutral game (later_weeks.neutral_row: the function the board runs)
                            neutral = np.array(OM.vector(LW.neutral_row(D.rows[i0]), names), float)
                            continue
                        spread, total, _ = ctx.cur.lines(team, w)
                        imp = (total or 44) / 2 + (spread or 0) / 2
                        opp = ctx.cur.games[(team, w)]["opp"]
                        dome = src.roof.get((s, w, team), False)
                        wa, ca = (0.0, 0.0) if dome else wind_avg[s]
                        rest = src.rest.get((s, w, team))
                        vw = vol_row * (vols[w] / vols[w0]) if vols.get(w0) and vols[w] is not None else (vols[w] or 0.0)
                        ov = game_inputs(x0, names, vw, vol_row, imp0, snap4, imp, spread or 0.0, total or 44.0,
                                         allowed.get((opp, pos), 1.0), imp_week[w], wa, ca,
                                         1.0 if rest is not None and rest < 6 else 0.0)
                        xw = x0.copy()
                        for n, v in ov.items():
                            xw[names.index(n)] = v
                        X.append(xw); wks.append(w)
                    if not wks or wks[0] != w0:
                        continue
                    pred = predict_rows(D, use, np.vstack(X + [neutral]), [i0] * (len(X) + 1), pos)
                    own = dict(zip(wks, pred[:-1].tolist()))
                    if len(check) < 2000:
                        check.append((i0, own[w0]))
                    # his season so far (league scoring), for the shrink
                    prior = [D.actual[at[(s, wk, g)]] for wk in range(1, w0) if (s, wk, g) in at
                             and D.trainable[at[(s, wk, g)]]]
                    base = {"s": s, "w0": w0, "pos": pos, "key": g, "i0": int(i0), "L": own[w0],
                            "N": own.get(w0 + 1), "neutral": float(pred[-1]), "V0": vols.get(w0),
                            "V1": vols.get(w0 + 1), "vol_row": vol_row,
                            "savg": float(np.mean(prior)) if len(prior) >= 2 else None, "n_prior": len(prior),
                            "om_shr": float(OM.value(cols.clean[i0], "om_shr"))}
                    for h in HORIZONS:
                        w = w0 + h
                        i = at.get((s, w, g))
                        if i is None or not D.graded[i] or D.rows[i]["team"] != team or w not in own:
                            continue
                        out.append({**base, "h": h, "w": w, "i": int(i), "actual": float(D.actual[i]),
                                    "cluster": str(D.cluster[i]), "Vw": vols.get(w), "direct": own[w]})
            log(f"{s} W{w0}: {len(out)} rows ({time.time() - t0:.0f}s)")
    # the level must be own_model's walk-forward value (spot check against own_model_eval.walk)
    if check:
        ref = E.walk(D, cols, lambda p: OM.FEATURES[p], seasons=[int(D.season[check[0][0]])], positions=SKILL)
        diffs = [abs(ref[i] - v) for i, v in check if not np.isnan(ref[i])]
        log(f"level vs walk-forward: {len(diffs)} rows, max |diff| {max(diffs) if diffs else None}")
    return out


def game_inputs(x0, names, vol, vol0, imp0, snap4, imp, spread, total, opp_allowed, week_imp, wind, cold, short):
    """The own_model inputs that belong to the game, for another week's game."""
    ov = {"vol": vol, "implied": imp, "spread": spread, "total": total - 44.0, "opp_allowed": opp_allowed,
          "li": math.log(max(imp, 5) / week_imp), "snap_x_imp": snap4 * imp}
    for n in IMP_SCALED:
        if n in names:
            ov[n] = x0[names.index(n)] * imp / imp0 if imp0 else x0[names.index(n)]
    if wind is not None:
        ov["wind"], ov["cold"] = wind, cold
    if short is not None:
        ov["short_rest"] = short
    return {n: v for n, v in ov.items() if n in names}


# ---------------------------------------------------------------------------
# Methods and scoring
# ---------------------------------------------------------------------------
def _clip(x, lo, hi):
    return min(max(x, lo), hi)


def methods(r: dict) -> dict:
    """Every method's prediction for one graded row (dict of name -> value)."""
    L, Vw, V0, V1 = r["L"], r["Vw"], r["V0"], r["V1"]
    N = r["N"] if r["N"] is not None else L          # next week a bye: the level
    out = {"flat_now": L, "flat_next": N, "direct": r["direct"], "neutral": r["neutral"],
           "mid": 0.5 * (L + N)}
    k = _clip(L / V0, *LIVE_K) if V0 and V0 > 0 else 1.0
    out["live"] = (Vw if Vw is not None else L) * k
    ratio = Vw / V0 if (V0 and V0 > 0 and Vw is not None) else 1.0
    out["ratio"] = L * _clip(ratio, *RATIO_CLIP)
    out["ratio_raw"] = L * ratio
    out["ratio_half"] = L * max(ratio, 0.0) ** 0.5
    ra = Vw / V1 if (V1 and V1 > 0 and Vw is not None and r["N"] is not None) else 1.0
    out["anchor"] = N * _clip(ra, *RATIO_CLIP)
    out["anchor_half"] = N * max(ra, 0.0) ** 0.5
    out["direct_mid"] = 0.5 * (r["direct"] + N)
    for g in (0.25, 0.5, 0.75):   # week w's game effect (direct - neutral) shrunk toward a neutral game
        out[f"game_{int(100 * g)}"] = r["neutral"] + g * (r["direct"] - r["neutral"])
    out["next_neutral"] = 0.5 * (N + r["neutral"])
    out["next_neutral_25"] = 0.25 * N + 0.75 * r["neutral"]
    out["next_neutral_75"] = 0.75 * N + 0.25 * r["neutral"]
    out["adopted"] = LW.later_value(r["N"], r["neutral"], L)   # the shipped function (= next_neutral)
    out["tri"] = (N + r["direct"] + r["neutral"]) / 3
    return out


BASES = ("flat_next", "direct", "anchor")
LAMS = [round(x, 2) for x in np.arange(0.0, 1.0001, 0.05)]


def season_avg(r):
    return r["savg"] if r["savg"] is not None else r["L"]


def add_shrink(rs: list[dict]) -> dict:
    """shrink_<base>: (1 - lam_h) base + lam_h his season average, lam_h per horizon from earlier seasons."""
    lam = {}
    seasons = sorted({r["s"] for r in rs})
    for b in BASES:
        for s in seasons:
            for h in HORIZONS:
                tr = [r for r in rs if P.FIRST_SCORED <= r["s"] < s and r["h"] == h]
                if not tr:
                    lam[(b, s, h)] = 0.0
                    continue
                pv = np.array([r["m"][b] for r in tr]); av = np.array([season_avg(r) for r in tr])
                y = np.array([r["actual"] for r in tr])
                err = [np.abs((1 - x) * pv + x * av - y).mean() for x in LAMS]
                lam[(b, s, h)] = LAMS[int(np.argmin(err))]
        for r in rs:
            x = lam[(b, r["s"], r["h"])]
            r["m"][f"shrink_{b}"] = (1 - x) * r["m"][b] + x * season_avg(r)
    return {f"{b}|{s}|h{h}": v for (b, s, h), v in lam.items()}


STACK_GRID = [w for w in __import__("itertools").product([x / 10 for x in range(11)], repeat=3) if sum(w) <= 1.0001]


def add_stack(rs: list[dict]) -> dict:
    """stack: weights on (next week, week w direct, neutral, season average), a 0.1 simplex grid, per
    horizon, fitted on the seasons before (2021: a third each on the first three)."""
    feats = {id(r): np.array([r["m"]["flat_next"], r["direct"], r["neutral"], season_avg(r)]) for r in rs}
    W = {}
    for s in sorted({r["s"] for r in rs}):
        for h in HORIZONS:
            tr = [r for r in rs if P.FIRST_SCORED <= r["s"] < s and r["h"] == h]
            if not tr:
                W[(s, h)] = np.array([1 / 3, 1 / 3, 1 / 3, 0.0])
                continue
            X = np.array([feats[id(r)] for r in tr]); y = np.array([r["actual"] for r in tr])
            best = min(((float(np.abs(X @ np.array(list(w) + [1 - sum(w)]) - y).mean()), w) for w in STACK_GRID))
            W[(s, h)] = np.array(list(best[1]) + [1 - sum(best[1])])
    for r in rs:
        r["m"]["stack"] = float(feats[id(r)] @ W[(r["s"], r["h"])])
    return {f"{s}|h{h}": [round(float(x), 2) for x in v] for (s, h), v in W.items()}


def per_season(rs, a, b):
    per = {}
    for s in sorted({r["s"] for r in rs}):
        ss = [r for r in rs if r["s"] == s]
        d = ST.paired_diff([r["m"][a] - r["actual"] for r in ss], [r["m"][b] - r["actual"] for r in ss],
                           [r["cluster"] for r in ss])
        per[s] = {"gain": d["mean"], "se": d["se"], "z": d["z"], "n": d["n"], "mae_a": d["loss_a"],
                  "mae_b": d["loss_b"], "pct": d["mean"] / d["loss_a"] if d["loss_a"] else None}
    return per


def compare(rs, a, b, sound=None) -> dict:
    per = per_season(rs, a, b)
    v = OM.adopt_verdict(per, None, sound)
    pl = P.pooled({s: d for s, d in per.items() if s in P.ADOPT_SEASONS})
    return {"pct": pl.get("pct"), "z": pl.get("z"), "n": pl.get("n"), "adopt": bool(v["adopt"]), "path": v["path"],
            "wins_or_ties": v["wins_or_ties"], "reasons": v["reasons"] or v["two_se"],
            "seasons": {s: (None if d.get("pct") is None else round(100 * d["pct"], 2), P._z(d)) for s, d in per.items()}}


def add_pick(rs, cands) -> dict:
    """pick: each season uses the candidate with the lowest MAE (h 2-5) on the seasons before it."""
    chosen = {}
    for s in sorted({r["s"] for r in rs}):
        tr = [r for r in rs if P.FIRST_SCORED <= r["s"] < s and r["h"] in GRADED_H]
        if not tr:
            chosen[s] = "live"
        else:
            chosen[s] = min(cands, key=lambda m: np.mean([abs(r["m"][m] - r["actual"]) for r in tr]))
        for r in rs:
            if r["s"] == s:
                r["m"]["pick"] = r["m"][chosen[s]]
    return chosen


SOUND = ("our own model is what the board shows for this week and next; carrying the volume model's level "
         "into later weeks (k bounded 0.5-1.5) mixes two models, while the own-model level is the better "
         "estimate of the player and a later week's game (lines unknown, estimated from scoring) moves it little")


def score(rs: list[dict]) -> dict:
    rs = [r for r in rs if r["s"] >= FIRST_ORIGIN_SEASON]
    for r in rs:
        r["m"] = methods(r)
    lam = add_shrink(rs)
    stack_w = add_stack(rs)
    names = list(rs[0]["m"])
    chosen = add_pick(rs, [m for m in names if m != "pick"])
    names = list(rs[0]["m"])
    g = [r for r in rs if r["h"] in GRADED_H and r["s"] >= P.FIRST_SCORED]
    out = {"rows": len(g), "rows_h1": sum(1 for r in rs if r["h"] == 1 and r["s"] >= P.FIRST_SCORED),
           "players": len({(r["s"], r["key"]) for r in g}), "lambda": lam, "stack_weights": stack_w, "pick": chosen,
           "mae": {}, "vs_live": {}, "vs_flat_next": {}, "by_h": {}, "by_pos": {}, "h1": {}}
    for m in names:
        out["mae"][m] = round(float(np.mean([abs(r["m"][m] - r["actual"]) for r in g])), 4)
        out["vs_live"][m] = compare(g, "live", m, SOUND)
        out["vs_flat_next"][m] = compare(g, "flat_next", m)
    for h in HORIZONS:
        sub = [r for r in rs if r["h"] == h and r["s"] >= P.FIRST_SCORED]
        out["by_h"][h] = {"n": len(sub), "mae": {m: round(float(np.mean([abs(r["m"][m] - r["actual"]) for r in sub])), 4)
                                                 for m in names},
                          "vs_live": {m: {k: v for k, v in compare(sub, "live", m).items() if k in ("pct", "z")}
                                      for m in names if m != "live"}}
    for p in SKILL:
        sub = [r for r in g if r["pos"] == p]
        out["by_pos"][p] = {"n": len(sub), "vs_live": {m: compare(sub, "live", m, SOUND) for m in names if m != "live"},
                            "vs_flat_next": {m: {k: v for k, v in compare(sub, "flat_next", m).items()
                                                 if k in ("pct", "z")} for m in names if m != "flat_next"}}
    # bias: mean (pred - actual), the mean level matters for sums
    out["bias"] = {m: round(float(np.mean([r["m"][m] - r["actual"] for r in g])), 3) for m in names}
    out["adopted_vs"] = {m: compare(g, m, "adopted") for m in ("tri", "stack", "next_neutral_25", "next_neutral_75",
                                                               "flat_next", "neutral", "direct_mid", "game_50")
                         if m in names}
    out["under_share"] = {m: round(float(np.mean([r["actual"] < r["m"][m] for r in g])), 3) for m in names}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--score", action="store_true", help="re-score the cached rows")
    args = ap.parse_args()
    if args.score and ROWS_CACHE.exists():
        rs = json.loads(gzip.decompress(ROWS_CACHE.read_bytes()))
    else:
        rs = build()
        ROWS_CACHE.write_bytes(gzip.compress(json.dumps(rs).encode(), 6))
    res = score(rs)
    OUT.write_text(json.dumps(E._clean(res), indent=1, default=str))
    log(json.dumps({k: res[k] for k in ("rows", "rows_h1", "players", "mae", "bias", "pick")}, indent=1, default=str))
    for m, v in res["vs_live"].items():
        log(f"{m:20s} vs live {100 * (v['pct'] or 0):+.2f}% z {v['z']} {v['seasons']} adopt {v['adopt']} {v['path']}")


if __name__ == "__main__":
    main()
