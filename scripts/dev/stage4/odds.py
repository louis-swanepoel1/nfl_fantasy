"""Stage 4 of reports/constants_inventory.md: league odds' TAU and BLEND (scripts/league_sim.py).

Research only (numpy; never imported at runtime). Replays this league 2023-26 point-in-time with
league_backtest.py's own inputs (rosters as of each week, results from earlier weeks, walk-forward
projections) and scores the odds that drive decisions.

    python scripts/dev/stage4/odds.py register            # before any score
    python scripts/dev/stage4/odds.py prep  <scratch>     # team distributions per (season, as-of week)
    python scripts/dev/stage4/odds.py check <scratch>     # numpy simulator against league_sim.simulate
    python scripts/dev/stage4/odds.py grid  <scratch>     # the grid, nested picks, variants -> <scratch>/grid.json
"""
from __future__ import annotations

import json
import math
import pickle
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

import league_backtest as LB  # noqa: E402
import league_sim as LS  # noqa: E402
import lineup as LU  # noqa: E402
import protocol  # noqa: E402
import sim  # noqa: E402
import sim_fit as SF  # noqa: E402

SEASONS = [2023, 2024, 2025, 2026]
FULL = [2023, 2024, 2025]            # seasons whose title and last place are decided
LEAGUE_2026 = "1313900125680054272"
AS_OF = list(range(1, 15))
TAUS = [0.0, 12.0, 24.0, 36.0, 48.0, 60.0, 72.0, 96.0, 128.0, 160.0]
BLENDS = [0.0, 0.25, 0.5, 0.75, 1.0]
COMBOS = [(t, b) for t in TAUS for b in BLENDS]
TODAY = (48.0, 0.5)
MODES = ("all", "nooff_now", "card_now")
GOALS = ("playoff", "title", "last")
NAIVE = {"playoff": 6 / 12, "title": 1 / 12, "last": 1 / 12}
N = 4000
REG = ROOT / "reports" / "registry" / "stage4_league_odds.jsonl"
IDEA = "league_odds_tau_blend"


def register():
    r = protocol.Registry(REG)
    r.register(IDEA, "nested_pick", primary=True, spec=(
        "TAU in {0,12,24,36,48,60,72,96} (128,160 computed as the edge extension) x BLEND in {0,.25,.5,.75,1}; "
        "this league 2023-26, as-of weeks 1-14, league_backtest.py's point-in-time inputs, 4000 draws with common "
        "random numbers across the grid. Objective: mean Brier skill vs naive (6/12, 1/12, 1/12) over playoff, title "
        "and last-place odds (the three goals stakes.py weighs). Pick leave-one-season-out over 2023-25 (the seasons "
        "with all three decided); 2026 is scored on playoff odds only at the pick of 2023-25. Ties go to the smaller "
        "TAU then BLEND nearer 0.5. Adopt only if the held-out pick beats today's (48, 0.5) in at least 3 of 4 "
        "seasons, is not worse on 2026, and the pooled held-out gain is over 2 SE (bootstrap over team-seasons); "
        "else the values stand as 'confirmed' (today's inside 1 SE of the best) or 'no evidence either way'. "
        "Log loss and this week's head-to-head and median win Brier are reported for every value, never selected on."))
    r.register(IDEA, "nooff_now", primary=False, spec=(
        "SWL-3: the current week drawn with no TAU offset (the offset starts next week); form blend kept. Scored at "
        "(48, 0.5): this week's win Brier (head to head, median) and the three season odds, against today's."))
    r.register(IDEA, "card_now", primary=False, spec=(
        "SWL-3: the current week drawn as the matchup card does: no TAU offset and no form blend that week."))
    r.register(IDEA, "curve", primary=False, spec="Every grid value's pooled score with a paired bootstrap SE vs today.")
    print("registered", REG)


# ---------------------------------------------------------------------------
# prep: one case per (season, as-of week)
# ---------------------------------------------------------------------------
def outcomes(season: int, lid: str) -> dict:
    wb = SF.sleeper_json(f"/league/{lid}/winners_bracket", f"winners_bracket_{season}",
                         max_age=3600 if season == 2026 else 1e12)
    lb = SF.sleeper_json(f"/league/{lid}/losers_bracket", f"losers_bracket_{season}",
                         max_age=3600 if season == 2026 else 1e12)
    made = {t for m in wb for t in (m.get("t1"), m.get("t2")) if isinstance(t, int)}
    champ = next((m.get("w") for m in wb if m.get("p") == 1), None)
    # The toilet bowl's final: the team that "advances" (Sleeper's w) finishes last.
    last = next((m.get("w") for m in lb if m.get("p") == 1), None)
    return {"made": sorted(made), "champ": champ, "last": last}


def prep(scratch: Path):
    SF.LEAGUES[2026] = LEAGUE_2026
    raw = SF.load_rows()
    proj = json.loads((scratch / "proj.json").read_text())     # sim_proj.json + the rows it lacked (fillproj.py)
    assert all(SF.row_key(r) in proj for r in raw if r["season"] >= 2023)
    rows = SF.attach(raw, proj)
    pr = SF.pairs(SF.normal_scores(rows), SF.opponents())
    params0 = sim.load_params()
    scoring = SF.sim_scoring()
    cases = []
    t0 = time.time()
    for season in SEASONS:
        lid = SF.LEAGUES[season]
        league = SF.sleeper_json(f"/league/{lid}", f"league_{lid}", max_age=1e12)
        mw = {w: SF.sleeper_json(f"/league/{lid}/matchups/{w}", f"matchups_{season}_{w}", max_age=1e12)
              for w in range(1, 15)}
        out = outcomes(season, lid)
        idx = LB.player_index(raw, proj, season)
        byes, opp = LB.schedule_info(season)
        slots = LU.starting_slots(league["roster_positions"])
        for week in AS_OF:
            corr = dict(SF.corr_fit(pr, season, week))
            params = sim.fit(rows, season, week)
            params.update(spread=params0.get("spread", {}),
                          lineup_dnp_factor=params0.get("lineup_dnp_factor", 1.0), corr=corr)
            results, remaining = LS.schedule_from_matchups(mw, week, 14)
            sl = LB.sleeper_week(season, week, scoring)
            teams = [m["roster_id"] for m in mw[week]]
            dists, nplayers = {}, {}
            for m in mw[week]:
                players = LB.roster_players(m.get("players"), week, idx, sl)
                nplayers[m["roster_id"]] = len(players)
                for w in [x["week"] for x in remaining] + [15, 16, 17]:
                    dists.setdefault(w, {})[m["roster_id"]] = LS.team_dist(
                        players, slots, w, byes, week, params, opp.get(w) if w == week else None)
            cases.append({"season": season, "week": week, "teams": teams, "results": results,
                          "remaining": remaining, "dists": dists, "settings": league["settings"],
                          "outcome": out, "nplayers": nplayers,
                          "points": {m["roster_id"]: float(m.get("points") or 0.0) for m in mw[week]}})
            print(f"{season} W{week} min players {min(nplayers.values())} ({time.time() - t0:.0f}s)", flush=True)
    pickle.dump(cases, (scratch / "cases.pkl").open("wb"))


# ---------------------------------------------------------------------------
# A numpy copy of league_sim.simulate (6-team reseeded bracket, toilet bowl, median game)
# ---------------------------------------------------------------------------
def _bracket(np, seeds, S):
    """seeds: [6, n] team indices in seed order; S: [3, T, n] scores. Winner per sim (reseeded)."""
    n = seeds.shape[1]
    ar = np.arange(n)

    def play(r, a, b):
        return np.where(S[r, a, ar] >= S[r, b, ar], a, b)
    w36, w45 = play(0, seeds[2], seeds[5]), play(0, seeds[3], seeds[4])
    hi36 = w36 == seeds[2]                      # the 3 seed won: he is the better of the two winners
    third, fourth = np.where(hi36, w36, w45), np.where(hi36, w45, w36)
    a, b = play(1, seeds[0], fourth), play(1, seeds[1], third)
    # seed order of the finalists: a holds seed 1 if he won, else the 4th alive; b seed 2 or the 3rd alive
    rank = {}
    pos = np.zeros((seeds.shape[0], n), dtype=int)
    return np.where(_first(np, seeds, a, b), play(2, a, b), play(2, b, a))


def _first(np, seeds, a, b):
    """True where a is the better seed than b."""
    T = int(seeds.max()) + 1
    n = seeds.shape[1]
    seed_of = np.zeros((T, n), dtype=int)
    for k in range(seeds.shape[0]):
        seed_of[seeds[k], np.arange(n)] = k
    ar = np.arange(n)
    return seed_of[a, ar] <= seed_of[b, ar]


def draws(np, case, n=N):
    rng = np.random.default_rng(case["season"] * 100 + case["week"])
    T, W = len(case["teams"]), len(case["remaining"])
    return {"off": rng.standard_normal((T, n)), "wk": rng.standard_normal((W, T, n)),
            "po": rng.standard_normal((3, T, n))}


def simulate_np(np, case, tau, blend, mode="all", Z=None, n=N):
    teams = case["teams"]
    T = len(teams)
    ix = {t: i for i, t in enumerate(teams)}
    st = case["settings"]
    assert int(st.get("playoff_teams") or 6) == 6 and int(st.get("playoff_seed_type") or 0) == 1 and T == 12
    median = bool(st.get("league_average_match"))
    Z = Z or draws(np, case, n)
    d0 = case["dists"]
    d = LS.blend_form(teams, case["results"], d0, blend)
    w0, pf0 = LS.standings(case["results"], teams, median)
    wins = np.tile(np.array([w0[t] for t in teams])[:, None], (1, n)).astype(float)
    pf = np.tile(np.array([pf0[t] for t in teams])[:, None], (1, n)).astype(float)
    off = tau * Z["off"]
    now = {}
    for k, wk in enumerate(case["remaining"]):
        src = d0 if (k == 0 and mode == "card_now") else d
        mu = np.array([src[wk["week"]][t][0] for t in teams])[:, None]
        sd = np.array([src[wk["week"]][t][1] for t in teams])[:, None]
        sc = mu + sd * Z["wk"][k] + (0.0 if (k == 0 and mode != "all") else off)
        pf += sc
        for a, b in wk["pairs"]:
            res = (sc[ix[a]] > sc[ix[b]]).astype(float)
            wins[ix[a]] += res
            wins[ix[b]] += 1.0 - res
            if k == 0:
                now[("h", a)], now[("h", b)] = float(res.mean()), float(1.0 - res.mean())
        if median:
            beat = sc > np.median(sc, axis=0)[None, :]
            wins += beat
            if k == 0:
                for t in teams:
                    now[("m", t)] = float(beat[ix[t]].mean())
    order = np.argsort(-(wins * 1e5 + pf), axis=0, kind="stable")
    S = np.stack([np.array([d[15 + r][t][0] for t in teams])[:, None] + off
                  + np.array([d[15 + r][t][1] for t in teams])[:, None] * Z["po"][r] for r in range(3)])
    champ = _bracket(np, order[:6], S)
    loser = _bracket(np, order[6:][::-1], -S)
    made = np.zeros(T)
    for k in range(6):
        made += np.bincount(order[k], minlength=T)
    out = {"playoff": made / n, "title": np.bincount(champ, minlength=T) / n,
           "last": np.bincount(loser, minlength=T) / n}
    return {"teams": {t: {g: float(out[g][ix[t]]) for g in GOALS} for t in teams}, "now": now}


def check(scratch: Path):
    import numpy as np
    cases = pickle.load((scratch / "cases.pkl").open("rb"))
    worst = 0.0
    for c in (cases[0], cases[6], cases[20], cases[40], cases[55]):
        for tau, blend in ((48.0, 0.5), (0.0, 0.0), (24.0, 1.0)):
            a = LS.simulate(c["teams"], c["remaining"], c["results"], c["dists"], c["settings"], n=N, seed=7,
                            tau=tau, blend=blend)
            b = simulate_np(np, c, tau, blend)
            dif = {g: max(abs(a["teams"][t][k] - b["teams"][t][g]) for t in c["teams"])
                   for g, k in (("playoff", "playoff_prob"), ("title", "title_prob"), ("last", "last_prob"))}
            worst = max(worst, *dif.values())
            print(c["season"], c["week"], tau, blend, {g: round(v, 3) for g, v in dif.items()})
    print("worst abs difference", round(worst, 3), "(Monte Carlo SE at 4000 draws is about 0.011 on a difference)")


# ---------------------------------------------------------------------------
# grid
# ---------------------------------------------------------------------------
def truth(case, t, g):
    o = case["outcome"]
    if g == "playoff":
        return 1.0 if t in o["made"] else 0.0
    key = "champ" if g == "title" else "last"
    return None if o[key] is None else (1.0 if t == o[key] else 0.0)


def grid(scratch: Path):
    import numpy as np
    cases = pickle.load((scratch / "cases.pkl").open("rb"))
    rows = []      # one per (combo|mode, season, week, team, goal): p, y
    t0 = time.time()
    for c in cases:
        Z = draws(np, c)
        runs = [(tb, "all") for tb in COMBOS] + [(tb, m) for tb in COMBOS for m in MODES[1:]]
        pts = c["points"]
        med = sorted(pts.values())
        med = (med[5] + med[6]) / 2
        opp = {a: b for p in c["remaining"][0]["pairs"] for a, b in (p, p[::-1])}
        for (tau, blend), mode in runs:
            r = simulate_np(np, c, tau, blend, mode, Z)
            for t in c["teams"]:
                for g in GOALS:
                    y = truth(c, t, g)
                    if y is not None:
                        rows.append((tau, blend, mode, c["season"], c["week"], t, g, r["teams"][t][g], y))
                if t in opp and pts[t] != pts[opp[t]] and t < opp[t]:
                    rows.append((tau, blend, mode, c["season"], c["week"], t, "h2h", r["now"][("h", t)],
                                 1.0 if pts[t] > pts[opp[t]] else 0.0))
                rows.append((tau, blend, mode, c["season"], c["week"], t, "med", r["now"][("m", t)],
                             1.0 if pts[t] > med else 0.0))
        print(c["season"], c["week"], f"{time.time() - t0:.0f}s", flush=True)
    pickle.dump(rows, (scratch / "grid_rows.pkl").open("wb"))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "register":
        register()
    else:
        {"prep": prep, "check": check, "grid": grid}[cmd](Path(sys.argv[2]))
