"""Offline checks for team_state.py (not run in CI).

    python scripts/team_state_eval.py tune         # rating settings on 2021-2023 future-game margins
    python scripts/team_state_eval.py calibrate    # playoff-odds Brier 2020-2025 vs naive baselines
    python scripts/team_state_eval.py build        # cache team_state for 2020-2026, every week

Writes reports/team_state_calibration.json.
"""
from __future__ import annotations

import argparse
import csv
import itertools
import json
import math
import statistics
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import team_state as TS  # noqa: E402
from sources import CACHE, FIRST_SEASON, ROOT, Fetcher  # noqa: E402
from stats import paired_diff  # noqa: E402


class _U:
    pass


def universe():
    U = _U()
    U.f = Fetcher()
    U.schedule = U.f.schedule_all()
    U.current = max(int(g["season"]) for g in U.schedule)
    return U


def actual_playoffs() -> dict[int, set]:
    """Teams that played a postseason game, per season (2020+)."""
    out = defaultdict(set)
    with (CACHE / "games.csv").open(newline="") as fh:
        for r in csv.DictReader(fh):
            if r["game_type"] != "REG" and int(r["season"]) >= FIRST_SEASON:
                out[int(r["season"])].update((r["home_team"], r["away_team"]))
    return out


def actual_division_winners(U, season: int) -> set:
    games = TS.season_games(U.schedule, season)
    tab = TS.Table()
    for g in games:
        if g["hs"] is not None:
            tab.add(g["home"], g["away"], g["hs"] - g["as"])
    import random
    seeds = tab.seeds(random.Random(0))
    return {t for t, s in seeds.items() if s <= 4}


def last_week(U, season):
    return max(int(g["week"]) for g in U.schedule if int(g["season"]) == season)


# ---------------------------------------------------------------------------
def tune(U, seasons=(2021, 2022, 2023)):
    """Squared error of predicted margin (rating gap + home field) for every
    game still to come, from every week's point of view."""
    grid = list(itertools.product((0.0, 0.3, 0.5, 0.6, 0.7, 0.8, 1.0), (0.75, 1.5, 3.0, 6.0), (0.3, 0.5, 0.7, 0.85), (1.0, 1.5, 2.0, 2.5)))
    res = {}
    for blend, lam, keep, hfa in grid:
        TS._PRIOR_CACHE.clear()
        err = []
        for s in seasons:
            games = TS.season_games(U.schedule, s)
            prior = TS.preseason_prior(U.schedule, s, keep=keep, lam=lam, blend=blend, hfa=hfa)
            for w in range(1, last_week(U, s) + 1):
                r = TS.fit_ratings([g for g in games if g["week"] < w], prior, lam=lam, blend=blend, hfa=hfa)
                for g in games:
                    if g["week"] >= w + 1 and g["hs"] is not None:   # beyond this week's posted line
                        err.append((g["hs"] - g["as"]) - (hfa + r[g["home"]] - r[g["away"]]))
        res[(blend, lam, keep, hfa)] = math.sqrt(statistics.mean(e * e for e in err))
    best = sorted(res.items(), key=lambda kv: kv[1])[:8]
    for k, v in best:
        print("blend %.1f lam %.1f keep %.1f hfa %.1f  rmse %.3f" % (*k, v))
    worst = max(res.values())
    print("worst", round(worst, 3), "zero-rating rmse",
          round(math.sqrt(statistics.mean(e * e for e in _zero_err(U, seasons))), 3))
    TS._PRIOR_CACHE.clear()
    return best


def _zero_err(U, seasons):
    for s in seasons:
        games = TS.season_games(U.schedule, s)
        for w in range(1, last_week(U, s) + 1):
            for g in games:
                if g["week"] >= w + 1 and g["hs"] is not None:
                    yield (g["hs"] - g["as"]) - TS.HFA


def holdout_rmse(U, seasons=(2024, 2025)):
    """The chosen settings on seasons not used for tuning, against zero ratings."""
    err, zero = [], []
    for s in seasons:
        games = TS.season_games(U.schedule, s)
        prior = TS.preseason_prior(U.schedule, s)
        for w in range(1, last_week(U, s) + 1):
            r = TS.fit_ratings([g for g in games if g["week"] < w], prior)
            for g in games:
                if g["week"] >= w + 1 and g["hs"] is not None:
                    m = g["hs"] - g["as"]
                    err.append(m - (TS.HFA + r[g["home"]] - r[g["away"]]))
                    zero.append(m - TS.HFA)
    return math.sqrt(statistics.mean(e * e for e in err)), math.sqrt(statistics.mean(e * e for e in zero))


# ---------------------------------------------------------------------------
def odds_for(U, s, w, mode, sims):
    games = TS.season_games(U.schedule, s)
    if mode == "model":
        r = TS.fit_ratings([g for g in games if g["week"] < w], TS.preseason_prior(U.schedule, s))
        return TS.simulate(games, w, r, sims=sims, seed=s * 100 + w)["teams"]
    if mode == "model_tau0":
        r = TS.fit_ratings([g for g in games if g["week"] < w], TS.preseason_prior(U.schedule, s))
        return TS.simulate(games, w, r, sims=sims, seed=s * 100 + w, tau=0.0)["teams"]
    if mode == "record_only":   # every future game a coin flip: standings alone
        return TS.simulate(games, w, {}, sims=sims, seed=s * 100 + w, tau=0.0, hfa=0.0, use_lines=False)["teams"]
    raise ValueError(mode)


def calibrate(U, seasons=range(2020, 2026), sims=1000, modes=("model", "model_tau0", "record_only")):
    po = actual_playoffs()
    rows = []
    for s in seasons:
        dw = actual_division_winners(U, s)
        for w in range(2, last_week(U, s) + 1):
            got = {m: odds_for(U, s, w, m, sims) for m in modes}
            for t in TS.TEAMS:
                rows.append({"season": s, "week": w, "team": t, "y": 1.0 if t in po[s] else 0.0,
                             "ydiv": 1.0 if t in dw else 0.0,
                             **{m: got[m][t]["playoff_prob"] for m in modes},
                             **{m + "_div": got[m][t]["division_prob"] for m in modes}})
        print("calibrated", s, flush=True)
    return rows


def summarise(rows, modes=("model", "model_tau0", "record_only")):
    out = {"n": len(rows), "brier": {}, "by_phase": {}, "deciles": [], "vs_naive": {}}
    naive = 7 / 16
    clusters = [f"{r['season']}-{r['team']}" for r in rows]   # a team's season is one cluster
    for m in list(modes) + ["naive"]:
        p = [naive if m == "naive" else r[m] for r in rows]
        out["brier"][m] = round(statistics.mean((pi - r["y"]) ** 2 for pi, r in zip(p, rows)), 4)
    for m in modes:
        d = paired_diff([naive - r["y"] for r in rows], [r[m] - r["y"] for r in rows], clusters, squared=True)
        out["vs_naive"][m] = {"gain": round(d["mean"], 4), "se": round(d["se"], 4), "z": round(d["z"], 1)}
    d = paired_diff([r["record_only"] - r["y"] for r in rows], [r["model"] - r["y"] for r in rows], clusters, squared=True)
    out["model_vs_record_only"] = {"gain": round(d["mean"], 4), "se": round(d["se"], 4), "z": round(d["z"], 1)}
    out["division_brier"] = {m: round(statistics.mean((r[m + "_div"] - r["ydiv"]) ** 2 for r in rows), 4) for m in modes}
    out["division_brier"]["naive"] = round(statistics.mean((0.25 - r["ydiv"]) ** 2 for r in rows), 4)
    for lo, hi, name in ((2, 6, "Weeks 2-5"), (6, 11, "Weeks 6-10"), (11, 15, "Weeks 11-14"), (15, 19, "Weeks 15-18")):
        sub = [r for r in rows if lo <= r["week"] < hi]
        out["by_phase"][name] = {m: round(statistics.mean(((naive if m == "naive" else r[m]) - r["y"]) ** 2 for r in sub), 4)
                                 for m in list(modes) + ["naive"]}
    edges = [0, 0.01, 0.05, 0.15, 0.3, 0.5, 0.7, 0.85, 0.95, 0.99, 1.0001]
    for lo, hi in zip(edges, edges[1:]):
        sub = [r for r in rows if lo <= r["model"] < hi]
        if sub:
            out["deciles"].append({"range": f"{lo:.2f}-{min(hi, 1):.2f}", "n": len(sub),
                                   "predicted": round(statistics.mean(r["model"] for r in sub), 3),
                                   "actual": round(statistics.mean(r["y"] for r in sub), 3)})
    # "Eliminated" (under 0.5%) and "clinched" (over 99.5%): how often wrong?
    el = [r for r in rows if r["model"] < 0.005]
    cl = [r for r in rows if r["model"] > 0.995]
    out["eliminated_flag"] = {"n": len(el), "made_playoffs": sum(r["y"] for r in el)}
    out["clinched_flag"] = {"n": len(cl), "missed_playoffs": sum(1 - r["y"] for r in cl)}
    return out


def build(U, seasons=range(2020, 2027)):
    for s in seasons:
        for w in range(1, last_week(U, s) + 1):
            TS.team_state(U, s, w)
        print("built", s, flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["tune", "calibrate", "build"])
    ap.add_argument("--sims", type=int, default=1000)
    a = ap.parse_args()
    U = universe()
    if a.cmd == "tune":
        tune(U)
        print("holdout 2024-2025 rmse (model, zero ratings):", [round(x, 3) for x in holdout_rmse(U)])
    elif a.cmd == "calibrate":
        rows = calibrate(U, sims=a.sims)
        out = summarise(rows)
        out["holdout_rmse_2024_2025"] = [round(x, 3) for x in holdout_rmse(U)]
        (ROOT / "reports" / "team_state_calibration.json").write_text(json.dumps(out, indent=1))
        print(json.dumps(out, indent=1))
    else:
        build(U)


if __name__ == "__main__":
    main()
