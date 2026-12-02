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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("build", "score", "params"))
    args = ap.parse_args()
    if args.cmd == "build":
        rs = build()
        ROWS.write_bytes(gzip.compress(json.dumps(rs).encode(), 6))
        log(f"{len(rs)} rows -> {ROWS}")


if __name__ == "__main__":
    main()
