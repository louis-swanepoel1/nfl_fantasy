"""Redo R3 (reports/derivation_protocol.md): league odds' TAU, BLEND and NOW_AS_CARD, derived.

Research only (numpy; never imported at runtime). Builds on Stage 4's replay (scripts/dev/stage4/odds.py:
its cases.pkl, numpy simulator and outcomes), read from <stage4 scratch>.

    python scripts/dev/redo_r3/odds.py register
    python scripts/dev/redo_r3/odds.py grid    <stage4 scratch> <scratch>   # -> <scratch>/odds_grid.pkl
    python scripts/dev/redo_r3/odds.py po_prep <stage4 scratch> <scratch>   # playoff weeks 15-17 -> po_cases.pkl
    python scripts/dev/redo_r3/odds.py po_grid <stage4 scratch> <scratch>   # bracket_odds.simulate -> po_rows.pkl
    python scripts/dev/redo_r3/odds.py score   <stage4 scratch> <scratch>   # -> <scratch>/odds.json
"""
from __future__ import annotations

import copy
import importlib.util
import json
import pickle
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
_spec = importlib.util.spec_from_file_location("stage4_odds", ROOT / "scripts" / "dev" / "stage4" / "odds.py")
S4 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(S4)

import protocol  # noqa: E402

LS, LB, SF, LU, sim = S4.LS, S4.LB, S4.SF, S4.LU, S4.sim
REG = ROOT / "reports" / "registry" / "redo_r3_odds_keepers.jsonl"
TAUS = [0.0, 6.0, 12.0, 18.0, 24.0, 30.0, 36.0, 42.0, 48.0, 54.0, 60.0, 72.0, 96.0, 128.0, 160.0]
BLENDS = [0.0, 0.125, 0.25, 0.375, 0.5, 0.625, 0.75, 0.875, 1.0]
SHAPE_BLENDS = [0.0, 0.25, 0.5, 0.75]
SHAPES = [0.5, 1.0]                     # tau_eff = TAU x (regular weeks left / 14) ** a
TODAY = (48.0, 0.5)
BANDS = {"1-6": (1, 6), "7-12": (7, 12), "13-14": (13, 14)}
GOALS = S4.GOALS
FULL = S4.FULL
N = S4.N
B = 2000
PO_TAUS = [0.0, 12.0, 24.0, 36.0, 48.0, 60.0, 96.0, 160.0]
PO_BLENDS = [0.0, 0.5, 1.0]
PO_N = 3000


def register():
    r = protocol.Registry(REG)
    r.register("tau_blend_derived", "derived_constant", primary=True, spec=(
        "league_sim.TAU, BLEND, derived under reports/derivation_protocol.md. Stage 4's replay (this league 2023-26, "
        "as-of weeks 1-14, 4000 draws, common random numbers), grid TAU " + str(TAUS) + " x BLEND " + str(BLENDS) +
        ". Objective J: mean Brier skill vs naive over playoff, title, last on 2023-25 (log loss beside it). Three "
        "readings: nested walk-forward (2024 at 2023's pick, 2025 at 2023-24's, 2026 playoff odds at 2023-25's; "
        "leave-one-season-out beside it), pooled optimum with a bootstrap interval over team-seasons (2000 draws, the "
        "optimum re-picked in each), plateau centre (median TAU and median BLEND of the grid values within 1 paired SE "
        "of the best). Derived value, fixed now: the pooled optimum if every nested fold picks it; otherwise the "
        "plateau centre, moved to the nearest grid value. Cells: as-of week bands 1-6, 7-12, 13-14 and each goal, "
        "each with its own optimum; a cell keeps its own value only if its optimum differs from the pooled one by over "
        "2 bootstrap SE of the difference. Sound path for the derived value against today's (48, 0.5): pooled J, 2026 "
        "playoff skill and the targeted rows (this week's head-to-head and median games, Brier) all z >= -1."))
    r.register("tau_blend_derived", "tau_weeks_left", primary=False, spec=(
        "TAU x (regular weeks left / 14) ** a, a = 0.5 (the brief's form) and a = 1, TAU on the same grid, BLEND in " +
        str(SHAPE_BLENDS) + ". Against the constant: best shape J less best constant J over the same BLENDs, both "
        "re-picked in each bootstrap draw. Kept only if over 2 SE (an interaction: a separate value per cell)."))
    r.register("now_as_card", "card_now", primary=True, spec=(
        "league_sim.NOW_AS_CARD on: the schedule's first week drawn with no strength offset and no form blend. "
        "Objective: Brier of this week's games, head to head and median game pooled as one mean (336 + 672 games; log "
        "loss beside it), at today's (48, 0.5) and at the derived constants. SE: bootstrap over season-weeks (56). "
        "Sound path: pooled z, 2026 z and targeted z all >= -1, targeted = games where the two chances differ by 3+ "
        "points; and the season odds J not worse (z >= -1, team-season bootstrap). Week bands 1-6, 7-12, 13-14 "
        "reported. Passing: the derived setting is 'on', wired behind league_sim.DERIVED_R3 (off)."))
    r.register("now_as_card", "playoff_week_path", primary=False, spec=(
        "Playoff weeks 15-17 through bracket_odds.simulate (seasons 2023-25: the shared cache has no 2026 playoff "
        "matchups), brackets as they stood before each round, " + str(PO_N) + " draws: TAU " + str(PO_TAUS) + " x BLEND " +
        str(PO_BLENDS) + ", and the card form (this week's game from its own distribution: `live`). Scored on this "
        "round's bracket games (Brier), title and last-place odds. About 40 games and 36 team-seasons: thin by the "
        "protocol's bar, so it borrows the regular-season value unless it contradicts it by 2 SE."))
    print("registered", REG)


# ---------------------------------------------------------------------------
def grid(src: Path, scratch: Path):
    import numpy as np
    cases = pickle.load((src / "cases.pkl").open("rb"))
    runs = ([("c", t, b, "all") for t in TAUS for b in BLENDS] + [("c", t, b, "card_now") for t in TAUS for b in BLENDS]
            + [(a, t, b, "all") for a in SHAPES for t in TAUS for b in SHAPE_BLENDS])
    P = {k: [] for k in runs}
    meta = []
    t0 = time.time()
    for c in cases:
        Z = S4.draws(np, c)
        pts = c["points"]
        med = sorted(pts.values())
        med = (med[5] + med[6]) / 2
        opp = {a: b for p in c["remaining"][0]["pairs"] for a, b in (p, p[::-1])}
        wl = len(c["remaining"])
        first = True
        for k in runs:
            a, tau, blend, mode = k
            r = S4.simulate_np(np, c, tau if a == "c" else tau * (wl / 14.0) ** a, blend, mode, Z)
            for t in c["teams"]:
                for g in GOALS:
                    y = S4.truth(c, t, g)
                    if y is not None:
                        P[k].append(r["teams"][t][g])
                        if first:
                            meta.append((c["season"], c["week"], t, g, y))
                if t in opp and pts[t] != pts[opp[t]] and t < opp[t]:
                    P[k].append(r["now"][("h", t)])
                    if first:
                        meta.append((c["season"], c["week"], t, "h2h", 1.0 if pts[t] > pts[opp[t]] else 0.0))
                P[k].append(r["now"][("m", t)])
                if first:
                    meta.append((c["season"], c["week"], t, "med", 1.0 if pts[t] > med else 0.0))
            first = False
        print(c["season"], c["week"], f"{time.time() - t0:.0f}s", flush=True)
    pickle.dump({"meta": meta, "P": {k: np.array(v) for k, v in P.items()}}, (scratch / "odds_grid.pkl").open("wb"))


# ---------------------------------------------------------------------------
# playoff weeks: bracket_odds.simulate
# ---------------------------------------------------------------------------
def _as_of(games, r_cur):
    """Sleeper's final bracket as it stood before round r_cur."""
    out = []
    for g in games:
        g = dict(g)
        if g["r"] >= r_cur:
            g["w"] = g["l"] = None
        if g["r"] > r_cur:
            played = {t for h in games if r_cur <= h["r"] < g["r"] for t in (h.get("t1"), h.get("t2"))}
            for side in ("t1", "t2"):
                if g.get(side) in played:
                    g[side] = None
        out.append(g)
    return out


def po_prep(src: Path, scratch: Path):
    raw = SF.load_rows()
    proj = json.loads((src / "proj.json").read_text())
    rows = SF.attach(raw, proj)
    pr = SF.pairs(SF.normal_scores(rows), SF.opponents())
    params0 = sim.load_params()
    scoring = SF.sim_scoring()
    cases = []
    for season in FULL:
        lid = SF.LEAGUES[season]
        league = SF.sleeper_json(f"/league/{lid}", f"league_{lid}", max_age=1e12)
        mw = {w: SF.sleeper_json(f"/league/{lid}/matchups/{w}", f"matchups_{season}_{w}", max_age=1e12)
              for w in range(1, 18)}
        br = {"winners": SF.sleeper_json("", f"winners_bracket_{season}", max_age=1e12),
              "losers": SF.sleeper_json("", f"losers_bracket_{season}", max_age=1e12)}
        idx = LB.player_index(raw, proj, season)
        byes, opp = LB.schedule_info(season)
        slots = LU.starting_slots(league["roster_positions"])
        results, _ = LS.schedule_from_matchups(mw, 15, 14)
        teams = [m["roster_id"] for m in mw[14]]
        w0, pf0 = LS.standings(results, teams, bool(league["settings"].get("league_average_match")))
        seeds = sorted(teams, key=lambda t: (-w0[t], -pf0[t]))
        for week in (15, 16, 17):
            params = sim.fit(rows, season, week)
            params.update(spread=params0.get("spread", {}), lineup_dnp_factor=params0.get("lineup_dnp_factor", 1.0),
                          corr=dict(SF.corr_fit(pr, season, week)))
            sl = LB.sleeper_week(season, week, scoring)
            dists = {}
            for m in mw[week]:
                players = LB.roster_players(m.get("players"), week, idx, sl)
                for w in range(week, 18):
                    dists.setdefault(w, {})[m["roster_id"]] = LS.team_dist(
                        players, slots, w, byes, week, params, opp.get(w) if w == week else None)
            cases.append({"season": season, "week": week, "teams": teams, "results": results, "dists": dists,
                          "settings": league["settings"], "seeds": seeds, "final": br,
                          "brackets": {k: _as_of(v, week - 14) for k, v in br.items()}})
            print(season, week, "ok", flush=True)
    pickle.dump(cases, (scratch / "po_cases.pkl").open("wb"))


def po_grid(src: Path, scratch: Path):
    import bracket_odds as BO
    cases = pickle.load((scratch / "po_cases.pkl").open("rb"))
    rows = []
    t0 = time.time()
    for c in cases:
        r_cur = c["week"] - 14
        champ = next(g["w"] for g in c["final"]["winners"] if g.get("p") == 1)
        last = next(g["w"] for g in c["final"]["losers"] if g.get("p") == 1)
        games = [(k, g) for k in ("winners", "losers") for g in c["brackets"][k]
                 if g["r"] == r_cur and g.get("t1") is not None and g.get("t2") is not None]
        fin = {(k, g["m"]): g["w"] for k in ("winners", "losers") for g in c["final"][k]}
        for tau in PO_TAUS:
            for blend in PO_BLENDS:
                d = LS.blend_form(c["teams"], c["results"], c["dists"], blend)
                for mode in ("all", "card_now"):
                    res = BO.simulate(c["brackets"], c["seeds"], d, c["settings"], c["week"], n=PO_N, seed=7, tau=tau,
                                      live=c["dists"][c["week"]] if mode == "card_now" else None, views=c["teams"])
                    for t in c["teams"]:
                        x = res["teams"][t]
                        rows.append((tau, blend, mode, c["season"], c["week"], t, "title", x["title_prob"], float(t == champ)))
                        rows.append((tau, blend, mode, c["season"], c["week"], t, "last", x["last_prob"], float(t == last)))
                    for k, g in games:
                        sw = next(s for s in res["views"][g["t1"]] if s["week"] == c["week"])
                        assert sw["p_play"] > 0.999, (c["season"], c["week"], g)
                        rows.append((tau, blend, mode, c["season"], c["week"], g["t1"], "game", sw["win_prob"],
                                     float(fin[(k, g["m"])] == g["t1"])))
        print(c["season"], c["week"], len(games), f"{time.time() - t0:.0f}s", flush=True)
    pickle.dump(rows, (scratch / "po_rows.pkl").open("wb"))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "register":
        register()
    elif cmd == "score":
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import odds_score
        odds_score.score(Path(sys.argv[2]), Path(sys.argv[3]))
    else:
        {"grid": grid, "po_prep": po_prep, "po_grid": po_grid}[cmd](Path(sys.argv[2]), Path(sys.argv[3]))
