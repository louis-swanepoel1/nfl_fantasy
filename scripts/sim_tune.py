"""Research: derive the simulator's three tuned settings on the clean pre-kickoff rows (owner, 23 Dec 2026:
every number derived from data; reports/derivation_protocol.md; report reports/sim_tune_clean.md).

  spread[pos]         scales each position's simulated results about their median (sim.Marginal)
  corr_scale          multiplies the fitted correlations (sim_fit.write_params)
  lineup_dnp_factor   the share of would-be zeros that reach a final lineup (sim._sim_input)

Offline research (numpy for the analysis; the simulator itself is the live standard-library code). Nothing live
reads this file. Steps, each cached in --work:

  python scripts/sim_tune.py register --work W     pre-registration (reports/registry/sim_tune_clean.jsonl)
  python scripts/sim_tune.py players  --work W     p10/p90 of every relevant row at every spread, walk-forward
  python scripts/sim_tune.py league   --work W --stage control|corr|diag|final
  python scripts/sim_tune.py analyse  --work W     tables (W/sim_tune_results.json)

Rows: sim_fit.attach on sim_fit.pregame_projections (pre-kickoff only, reserve rows out; LeakError otherwise)."""
from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
import time
from collections import defaultdict
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import protocol  # noqa: E402
import sim  # noqa: E402
import sim_fit as SF  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
REGISTRY = protocol.REGISTRY_DIR / "sim_tune_clean.jsonl"
# 0.60 .. 1.40 step 0.05 (registered), refined at half the step around the optimum (protocol section 3)
SPREAD_GRID = sorted([round(0.60 + 0.05 * i, 2) for i in range(17)] + [0.875, 0.925, 0.975, 1.025, 1.075])
CORR_GRID = [round(0.25 * i, 2) for i in range(11)]                     # 0 .. 2.5
DNP_GRID = [0.0, 0.02, 0.04, 0.06, 0.08, 0.10, 0.15, 0.25, 0.50, 1.0]
GLOBAL_GRID = [0.7, 0.8, 0.9, 1.0, 1.1, 1.2, 1.3]                       # x every position's spread (diagnostic)
PLAYER_SEASONS = list(range(2021, 2027))                                # seasons our own model walked
LEAGUE_SEASONS = [2023, 2024, 2025, 2026]                               # this league's first season is 2023
REG_WEEKS = list(range(2, 15))                                          # regular season (playoffs from Week 15)
STAGES = (("W2-6", 2, 6), ("W7-12", 7, 12), ("W13+", 13, 18))
N_SIMS = 4000
WORK = Path(".")
PAIR = False          # --pair: rows carry the recalibrated chance of playing (play_calib), walk-forward
PRE_PAIR = {"spread": {"QB": 0.9, "RB": 0.95, "WR": 0.975, "TE": 0.975, "K": 0.95, "DEF": 0.975}, "corr": 1.0, "dnp": 0.16}


def stage_of(week: int) -> str:
    return next(n for n, lo, hi in STAGES if lo <= week <= hi)


def today() -> dict:
    p = json.loads(sim.PARAMS_PATH.read_text())
    return {"spread": p["spread"], "corr": p["fitted"]["corr_scale"], "dnp": p["lineup_dnp_factor"]}


def load():
    raw = SF.load_rows()
    doc = SF.pregame_projections(raw, WORK)
    reserve = SF.reserve_status()
    if PAIR:
        print("recalibrated chance:", recalibrate(raw, reserve), flush=True)
    rows = SF.attach(raw, doc["proj"], reserve)
    SF.require_pregame(rows)
    return rows


def recalibrate(raw: list[dict], reserve: dict) -> dict:
    """The served chance of playing as live builds read it since PR 128 (play_calib.apply), point in time: each
    week's in-scope rows (play_calib.in_scope: RB/WR/TE with a line, chance strictly between 0 and 1) get the
    layer fitted on the in-scope rows of every earlier week from 2021 (the layer's own recipe: scripts/dev/pcalib
    run.irls on b0, logit p, active, starter, unlisted). Under pcalib's MIN_ROWS (300) earlier rows the report's
    chance stays. Reserve-list rows are out of the fit and untouched (attach rules them out). `active`: he played
    one of his last two weeks in these rows; `starter`: play_calib.starters on points a game before the week.
    The plays-hurt discount is not applied: it moves the number shown if he plays, never the mean the simulator
    reads (plays_hurt.py: "The mean (sums, odds) ... unchanged"). Returns a summary; raw rows change in place."""
    import numpy as np
    import play_calib as PC
    import status as AV
    sys.path.insert(0, str(ROOT / "scripts" / "dev" / "pcalib"))
    import run as PR
    played = {(r["season"], r["week"], r.get("sleeper_id")) for r in raw if r.get("played") and r.get("sleeper_id")}
    by = defaultdict(list)
    for r in raw:
        if r["season"] >= 2021:
            by[(r["season"], r["week"])].append(r)
    X, y, moved, weeks, last, first = [], [], 0, 0, None, None
    before = after = 0.0
    for (s, w) in sorted(by):
        rs = [dict(r, gsis=r.get("sleeper_id")) for r in by[(s, w)]]
        active = {r["gsis"] for r in rs if r["gsis"] and ((s, w - 1, r["gsis"]) in played or (s, w - 2, r["gsis"]) in played)}
        top = PC.starters(rs, active)
        scope = [(r0, r) for r0, r in zip(by[(s, w)], rs)
                 if r["gsis"] and PC.in_scope(r) and not SF.on_reserve(r0, reserve)]
        fx = [[1.0, PC._logit(float(r["p_play"])), float(r["gsis"] in active), float(r["gsis"] in top),
               float(AV.category(r.get("status")) == AV.HEALTHY)] for _, r in scope]
        if len(X) >= PR.MIN_ROWS:
            b = PR.irls(np.array(X), np.array(y, float))
            last = dict(zip(PC.COEF, (round(float(v), 4) for v in b)))
            first = first or (s, w)
            weeks += 1
            for (r0, _), f in zip(scope, fx):
                q = 1.0 / (1.0 + math.exp(-sum(a * c for a, c in zip(b, f))))
                before += float(r0["p_play"])
                after += q
                r0["p_play_report"], r0["p_play"] = r0["p_play"], round(q, 4)
                moved += 1
        X.extend(fx)
        y.extend(float(bool(r0.get("played"))) for r0, _ in scope)
    return {"rows_moved": moved, "weeks": weeks, "first_week": first, "mean_before": round(before / max(moved, 1), 4),
            "mean_after": round(after / max(moved, 1), 4), "fit_rows": len(X), "last_coef": last,
            "served_coef": (PC.load() or {}).get("coef")}


# -- Sleeper reads go to the work folder, never the shared cache ----------------------------------------------
def _sleeper_json(path: str, name: str, max_age: float = 0):
    import urllib.request
    f = WORK / f"sim_{name}.json"
    if f.exists():
        return json.loads(f.read_text())
    req = urllib.request.Request("https://api.sleeper.app/v1" + path, headers={"User-Agent": "fantasy-coach"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        body = resp.read()
    f.write_bytes(body)
    time.sleep(0.3)
    return json.loads(body)


def league_id(season: int) -> str:
    return SF.LEAGUES.get(season) or json.loads((ROOT / "config.json").read_text())["league_id"]


def matchups(season: int, week: int) -> list[dict]:
    return _sleeper_json(f"/league/{league_id(season)}/matchups/{week}", f"matchups_{season}_{week}")


def patch():
    SF.sleeper_json = _sleeper_json
    SF.sleeper_players = lambda: json.loads((WORK / "sleeper_players.json").read_text())
    sim.league_games = _league_games


def _league_games(totals, index, pairs, n):
    """sim.league_games plus each team's p10/p90 (the same draws)."""
    k = len(totals)
    beats = [0] * k
    for s in range(n):
        col = sorted(totals[t][s] for t in range(k))
        med = (col[(k - 1) // 2] + col[k // 2]) / 2
        for t in range(k):
            beats[t] += totals[t][s] > med
    out = []
    for a, b in pairs:
        ta, tb = totals[index[a]], totals[index[b]]
        wins = sum(1.0 if x > y else 0.5 if x == y else 0.0 for x, y in zip(ta, tb))
        out.append({"a": a, "b": b, "p": wins / n, "pm": [beats[index[a]] / n, beats[index[b]] / n],
                    "mean": [sum(ta) / n, sum(tb) / n],
                    "p10": [sim._quantile(ta, 0.1), sim._quantile(tb, 0.1)],
                    "p90": [sim._quantile(ta, 0.9), sim._quantile(tb, 0.9)]})
    return out


def season_weeks(rows, season):
    have = {r["week"] for r in rows if r["season"] == season}
    return [w for w in REG_WEEKS if w in have]


# -- Players: every relevant row's p10/p90 at every spread, from the fit known before his week ------------------
def players(rows):
    starters = set()
    for s in LEAGUE_SEASONS:
        for w in season_weeks(rows, s):
            for m in matchups(s, w):
                starters.update((s, w, p) for p in m.get("starters") or [])
    by = defaultdict(list)
    for r in rows:
        if r["season"] in PLAYER_SEASONS and r["p_play"] > 0 and sim.relevant(r["pos"], r["proj"]):
            by[(r["season"], r["week"])].append(r)
    out, t0 = [], time.time()
    for (s, w) in sorted(by):
        base = sim.fit(rows, s, w)
        ps = [{**base, "spread": {p: k for p in sim.POSITIONS}} for k in SPREAD_GRID]
        for r in by[(s, w)]:
            rg = [sim.player_range(r["pos"], r["proj"], r["p_play"], p) for p in ps]
            out.append({"s": s, "w": w, "pos": r["pos"], "team": r["team"], "y": r["actual"], "proj": r["proj"], "pp": r["p_play"],
                        "st": (s, w, r["sleeper_id"]) in starters,
                        "p10": [x["p10"] for x in rg], "p90": [x["p90"] for x in rg]})
        print(f"players {s} W{w}: {len(by[(s, w)])} rows ({time.time() - t0:.0f}s)", flush=True)
    (WORK / "tune_players.json").write_text(json.dumps(out))


# -- League: every matchup's odds under each configuration (one simulation a week, the same draws) --------------
_G = {}


def _season(args):
    season, configs = args
    rows, pr, opp = _G["rows"], _G["pr"], _G["opp"]
    plist, scoring = SF.sleeper_players(), SF.sim_scoring()
    out = {name: [] for name in configs}
    lineup_rows = []
    for w in season_weeks(rows, season):
        t0 = time.time()
        base = sim.fit(rows, season, w)
        corr = SF.corr_fit(pr, season, w)
        by_id = {r["sleeper_id"]: r for r in rows if r["season"] == season and r["week"] == w}
        fb = SF.sleeper_proj_points(season, w, scoring)
        teams = {}
        for m in matchups(season, w):
            lp, miss = SF.lineup_players(m, by_id, plist, fb, opp, season, w)
            teams[m["roster_id"]] = (m, lp, SF.team_points(m, by_id))
            for pid in m.get("starters") or []:
                if not pid or pid == "0":
                    continue
                r = by_id.get(pid)
                row = {"s": season, "w": w, "rid": m["roster_id"], "pid": pid, "row": bool(r)}
                if r:
                    mg = sim._marginal(r["pos"], base)
                    row.update(pos=r["pos"], exp=1 - sim.play_prob(r["p_play"], mg.dnp(r["proj"])),
                               sat=not r["played"], p_play=r["p_play"])
                lineup_rows.append(row)
        ids = list(teams)
        lineups = [teams[i][1] for i in ids]
        med = statistics.median(teams[i][2] for i in ids)
        bym = defaultdict(list)
        for i in ids:
            if teams[i][0].get("matchup_id"):
                bym[teams[i][0]["matchup_id"]].append(i)
        pairs = [tuple(v) for v in bym.values() if len(v) == 2]
        for name, c in configs.items():
            params = {**base, "spread": c["spread"], "lineup_dnp_factor": c["dnp"],
                      "corr": {k: v * c["corr"] for k, v in corr.items()}}
            res = sim.simulate_matchup(lineups[0], lineups[1], lineups, n=N_SIMS, seed=7, params=params,
                                       league_ids=ids, pairs=pairs)
            for g in res["league_games"]:
                pa, pb = teams[g["a"]][2], teams[g["b"]][2]
                out[name].append({"s": season, "w": w, "a": g["a"], "b": g["b"], "p": round(g["p"], 4),
                                  "y": 1.0 if pa > pb else 0.0 if pa < pb else 0.5,
                                  "pm": [round(x, 4) for x in g["pm"]], "ym": [float(pa > med), float(pb > med)],
                                  "pts": [pa, pb], "mean": [round(x, 2) for x in g["mean"]],
                                  "p10": [round(x, 2) for x in g["p10"]], "p90": [round(x, 2) for x in g["p90"]]})
        print(f"league {season} W{w}: {len(pairs)} games x {len(configs)} configs ({time.time() - t0:.0f}s)", flush=True)
    return season, out, lineup_rows


def league(rows, configs: dict, tag: str, procs: int = 3):
    opp = SF.opponents()
    _G.update(rows=rows, opp=opp, pr=SF.pairs(SF.normal_scores(rows), opp))
    for s in LEAGUE_SEASONS:                 # fetch in the parent, so the workers only read
        SF.sim_scoring()
        for w in season_weeks(rows, s):
            matchups(s, w)
    with Pool(procs) as pool:
        res = pool.map(_season, [(s, configs) for s in LEAGUE_SEASONS], chunksize=1)
    games = {name: [g for _, out, _ in sorted(res) for g in out[name]] for name in configs}
    (WORK / f"tune_league_{tag}.json").write_text(json.dumps({"configs": configs, "games": games,
                                                             "lineups": [x for _, _, lr in sorted(res) for x in lr]}))


def stage_configs(stage: str) -> dict:
    t = today()
    control = {"spread": t["spread"], "corr": t["corr"], "dnp": t["dnp"]}
    if stage == "control":
        return {"control": control}
    d = json.loads((WORK / "tune_derived.json").read_text())      # written by analyse after each stage
    sp, f = d["spread"], d["dnp"]
    if stage == "corr":
        return {f"corr_{c}": {"spread": sp, "corr": c, "dnp": f} for c in CORR_GRID}
    c = d["corr"]
    if stage == "diag":
        out = {f"dnp_{x}": {"spread": sp, "corr": c, "dnp": x} for x in DNP_GRID}
        out.update({f"g_{g}": {"spread": {p: round(v * g, 4) for p, v in sp.items()}, "corr": c, "dnp": f}
                    for g in GLOBAL_GRID})
        return out
    if stage == "final":
        return {"control": control, "candidate": {"spread": sp, "corr": c, "dnp": f},
                "spread_only": {"spread": sp, "corr": t["corr"], "dnp": t["dnp"]},
                "dnp_only": {"spread": t["spread"], "corr": t["corr"], "dnp": f},
                **({"pre_pair_candidate": PRE_PAIR} if PAIR else {"corr_centre_1.125": {"spread": sp, "corr": 1.125, "dnp": f}})}
    raise SystemExit(stage)


def register_pair():
    """The re-run on the recalibrated chance of playing (PR 128 on main): the same protocol, new idea names."""
    reg = protocol.Registry(REGISTRY)
    same = ("Re-run of the idea without the suffix, identical grids, objectives, cells, plateau rule and sound path "
            "(see its registration), on rows whose chance of playing is play_calib's, walk-forward "
            "(sim_tune.recalibrate: each week's in-scope RB/WR/TE rows read the layer fitted on earlier weeks from "
            "2021, pcalib's recipe; the report's chance stays until 300 in-scope rows exist). The plays-hurt "
            "discount is not applied: the simulator reads the mean, which it does not move. Projections unchanged. "
            "Spread grid: 0.60-1.40 step 0.05 plus the half steps 0.875-1.075, fixed before any score. ")
    reg.register("sim_spread_pair", "per_position_pinball", same + "Control: today's spread.")
    reg.register("sim_spread_pair", "coverage_error", "Diagnostic, as before.", primary=False)
    reg.register("sim_spread_pair", "global_multiplier_matchups", "Diagnostic, as before.", primary=False)
    reg.register("sim_lineup_dnp_factor_pair", "sat_over_expected", same + "Expected sitters now come from the "
                 "recalibrated chance. Control: 0.08.")
    reg.register("sim_lineup_dnp_factor_pair", "brier_grid", "Diagnostic, as before.", primary=False)
    reg.register("sim_corr_scale_pair", "matchup_brier", same + "Kept at 1.0 unless the plateau pick moves.")
    reg.register("sim_corr_scale_pair", "logloss", "Diagnostic, as before.", primary=False)
    reg.register("sim_tuned_set_pair", "candidate_vs_today", same + "The derived set against today's three values, "
                 "both on the recalibrated rows; the owner's 2026 odds week by week.")
    reg.register("sim_tuned_set_pair", "pre_pair_candidate", "Diagnostic: the set derived before the pair (spread "
                 "QB .9 RB .95 WR .975 TE .975 K .95 DEF .975, factor 0.16, corr 1.0) scored on the recalibrated "
                 "rows beside the new one.", primary=False)
    print(protocol.registry_table(REGISTRY))


def register():
    reg = protocol.Registry(REGISTRY)
    common = ("Rows: sim_fit.attach on pregame_projections (pre-kickoff, reserve out). Control = today's value, scores 0. "
              "Derived value = plateau centre (median of grid values within 1 paired SE of the best) on the seasons "
              "before 2026; nested walk-forward: each season scored at the plateau centre of the seasons before it; "
              "pooled optimum with a cluster bootstrap interval. Verdict: sound path (pooled nested z, 2026 z, "
              "targeted z all >= -1) against today's value. A cell (position; weeks 2-6 / 7-12 / 13+) gets its own "
              "value only if the pooled value costs it more than 2 SE against its own best; cells under 300 "
              "player-weeks or 30 team-seasons are thin and borrow the pooled value.")
    reg.register("sim_spread", "per_position_pinball",
                 "spread[pos], grid 0.60-1.40 step 0.05 (extended if an edge wins). Objective: pinball loss of the "
                 "simulator's p10 and p90 (sim.player_range, fit known before the week) on relevant rows with a "
                 "chance to play, 2021-26, paired SEs clustered by team-game. Targeted rows: this league's starters "
                 "2023-26. Hit rates (below p10 / above p90) reported beside it. " + common)
    reg.register("sim_spread", "coverage_error", "Diagnostic: |below p10 - 10%| + |above p90 - 10%| per position "
                 "(the old tune's objective), same grid.", primary=False)
    reg.register("sim_spread", "global_multiplier_matchups", "Diagnostic: every position's derived spread x g, "
                 "g 0.7-1.3 step 0.1, on matchup Brier, log loss and team p10/p90 hit rates.", primary=False)
    reg.register("sim_lineup_dnp_factor", "sat_over_expected",
                 "lineup_dnp_factor = starters in final lineups who sat / the simulator's expected sitters "
                 "(sum of 1 - play_prob from the fit known before the week), this league 2023-26, regular-season "
                 "weeks 2-14. The count ratio is the quantity the factor states; interval by bootstrap over "
                 "team-seasons; nested by season. Sound path on matchup Brier (clustered by week). " + common,)
    reg.register("sim_lineup_dnp_factor", "brier_grid", "Diagnostic: grid 0, .02, .04, .06, .08, .10, .15, .25, "
                 ".50, 1.0 on matchup Brier / log loss / median-game Brier.", primary=False)
    reg.register("sim_corr_scale", "matchup_brier",
                 "corr_scale, grid 0-2.5 step 0.25 (extended if an edge wins), at the derived spread and factor. "
                 "Objective: Brier score of the matchup win chance plus Brier of beating the median (the league "
                 "plays the median game every season), this league's regular-season matchups 2023-26 (weeks 2-14; "
                 "2026 through the last walked week), one 4,000-draw simulation a week with common random numbers, "
                 "paired SEs clustered by league-week. Targeted rows: close games (control chance 35-65%). "
                 "Limitation stated up front: the spread and factor inside this grid are the ones derived on "
                 "seasons before 2026, so only 2026 is fully out of sample. " + common)
    reg.register("sim_corr_scale", "logloss", "Diagnostic: log loss of the win chance, same grid.", primary=False)
    reg.register("sim_corr_scale", "team_range", "Diagnostic: team totals below p10 / above p90, same grid.",
                 primary=False)
    reg.register("sim_tuned_set", "candidate_vs_today", "The three derived values together against today's "
                 "three (spread QB 1, RB 1, WR 1, TE 0.9, K 1, DEF 1.1; corr_scale 1.0; factor 0.08): matchup Brier "
                 "+ median Brier, sound path; the owner's 2026 win odds week by week under both.")
    print(protocol.registry_table(REGISTRY))


def main():
    global WORK
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["register", "players", "league", "analyse"])
    ap.add_argument("--work", required=True)
    ap.add_argument("--stage", default="control")
    ap.add_argument("--procs", type=int, default=3)
    ap.add_argument("--pair", action="store_true", help="rows with the recalibrated chance of playing (walk-forward)")
    a = ap.parse_args()
    global PAIR
    WORK, PAIR = Path(a.work), a.pair
    if a.cmd == "register":
        return register_pair() if PAIR else register()
    if a.cmd == "analyse":
        import sim_tune_analyse
        return sim_tune_analyse.run(WORK)
    patch()
    rows = load()
    if a.cmd == "players":
        players(rows)
    else:
        league(rows, stage_configs(a.stage), a.stage, a.procs)


if __name__ == "__main__":
    main()
