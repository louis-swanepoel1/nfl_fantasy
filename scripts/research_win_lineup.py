"""Does the lineup that maximises the chance to win beat the median lineup? (reports/win_lineup.md)

For every team's week in this league (2023-25 Weeks 2-14, 2026 Weeks 2-13): each team's whole
roster with the point-in-time projections the matchup backtests use (the walk-forward decision-matrix
value if he plays, sim_fit.board_projections, and the injury report's chance of playing), the
simulation's distributions fitted only on earlier weeks (sim.fit) and correlations fitted only on
earlier weeks (sim_fit.corr_fit). Every other team keeps the starters it actually set.

    median lineup  lineup.best_lineup on chance of playing x his median if he plays (K/DEF the mean)
    win lineup     win_lineup.choose: the median lineup and every one- and two-player swap of sound
                   players, the one with the most expected win points (h2h + median game), kept
                   only when it adds MIN_GAIN

The choice is made on one set of simulated weeks (seed A); its simulated gain is re-scored on an
independent set (seed B), so the winner's curse of picking the best of many is not counted.
The actual gain uses the real scores (Sleeper's players_points): my hypothetical total against the
opponent's real total and the other teams' real totals for the median game.

    python3 scripts/research_win_lineup.py run 2025      # one season, cached in .cache/win_lineup_<season>.json
    python3 scripts/research_win_lineup.py report        # the table from the cached seasons
Offline research (numpy not needed); reads the caches the matchup backtests use.
"""
from __future__ import annotations

import json
import math
import sys
import time
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import league_backtest as LB  # noqa: E402
import lineup as LU  # noqa: E402
import sim  # noqa: E402
import sim_fit as SF  # noqa: E402
import win_lineup as WL  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
WEEKS = {2023: range(2, 15), 2024: range(2, 15), 2025: range(2, 15), 2026: range(2, 14)}
N_CHOOSE, N_EVAL = 5000, 10000
SEED_A, SEED_B = 11, 29
THRESHOLDS = (0.0, 0.005, 0.01, 0.02, 0.03)
PRIMARY = 0.01
PROJ_EXTRA = SF.CACHE / "win_lineup_proj.json"


def projections(raw: list[dict]) -> dict:
    """sim_fit's walk-forward matrix values, extended to weeks its cache lacks (same method)."""
    proj = json.loads((SF.CACHE / "sim_proj.json").read_text())
    if PROJ_EXTRA.exists():
        proj.update(json.loads(PROJ_EXTRA.read_text()))
    missing = sorted({(r["season"], r["week"]) for r in raw if SF.row_key(r) not in proj})
    if not missing:
        return proj
    import matrix as M
    choice, helped = M.load_selection()
    extra = json.loads(PROJ_EXTRA.read_text()) if PROJ_EXTRA.exists() else {}
    for s, w in missing:
        before = [r for r in raw if (r["season"], r["week"]) < (s, w)]
        models = M.Models(before, s, helped)
        for r in raw:
            if (r["season"], r["week"]) != (s, w):
                continue
            v = models.predict(r, choice.get(r["pos"], "all"))[0]
            if v is None:
                v = r.get("sleeper") if r.get("sleeper") is not None else M.base_value(r)
            extra[SF.row_key(r)] = round(v, 3) if v is not None else None
        print(f"proj {s} W{w}", flush=True)
        PROJ_EXTRA.write_text(json.dumps(extra))
    proj.update(extra)
    return proj


def median_value(p: dict, params: dict) -> float:
    """The lineup rule's number in this replay: chance of playing x median if he plays (K/DEF mean)."""
    m = sim._marginal(p["pos"], params)
    if m is None:
        return 0.0
    pp = sim.play_prob(p.get("p_play"), m.dnp(p["proj"]))
    if p["pos"] in ("K", "DEF"):
        return pp * p["proj"]
    q = m.healthy(p["proj"])
    return pp * (q[sim.NQ // 2 - 1] + q[sim.NQ // 2]) / 2


def run(season: int, weeks=None) -> list[dict]:
    t0 = time.time()
    raw = [r for r in SF.load_rows() if r["season"] <= season]
    proj = projections(raw)
    rows = SF.attach(raw, proj)
    pr = SF.pairs(SF.normal_scores(rows), SF.opponents())
    params0 = sim.load_params()
    scoring = SF.sim_scoring()
    idx = LB.player_index(raw, proj, season)
    _, opp_by_week = LB.schedule_info(season)
    lid = SF.LEAGUES.get(season) or json.loads((ROOT / "config.json").read_text())["league_id"]
    league = json.loads((SF.CACHE / f"sim_league_{lid}.json").read_text())
    slots = LU.starting_slots(league["roster_positions"])
    median_game = bool(league["settings"].get("league_average_match"))
    out = []
    for week in weeks or WEEKS[season]:
        params = sim.fit(rows, season, week)
        params.update(spread=params0.get("spread", {}), lineup_dnp_factor=params0.get("lineup_dnp_factor", 1.0),
                      corr=SF.corr_fit(pr, season, week))
        dnp_factor = params["lineup_dnp_factor"]
        mw = SF.league_weeks(season, [week])[week]
        sl = LB.sleeper_week(season, week, scoring)
        topp = opp_by_week.get(week, {})
        rosters, all_rows = {}, []
        for m in mw:
            ps = [{**p, "opp": topp.get(p["team"])} for p in LB.roster_players(m.get("players"), week, idx, sl)]
            ps = [p for p in ps if p["team"] in topp]          # on bye: can't score
            rosters[m["roster_id"]] = ps
            all_rows.extend(ps)
        draws = {s: WL.player_draws(all_rows, params, n, seed) for s, n, seed in
                 (("A", N_CHOOSE, SEED_A), ("B", N_EVAL, SEED_B))}
        real = {m["roster_id"]: m for m in mw}
        # Other teams as set (opponents and the median field), on each seed's draws.
        set_tot = {s: {rid: WL.team_total([p for p in (m.get("starters") or []) if p and p != "0"],
                                          draws[s], dnp_factor, n)
                       for rid, m in real.items()} for s, n in (("A", N_CHOOSE), ("B", N_EVAL))}
        for m in mw:
            rid, mid = m["roster_id"], m.get("matchup_id")
            opp_m = next((x for x in mw if x.get("matchup_id") == mid and x["roster_id"] != rid), None) if mid else None
            if opp_m is None:
                continue
            pool = [p for p in rosters[rid] if p.get("p_play", 1.0) > 0]
            value = {p["id"]: median_value(p, params) for p in pool}
            others = [r for r in real if r != rid]
            res = {}
            for s in ("A", "B"):
                bar = WL.median_bar([set_tot[s][r] for r in others]) if median_game else None
                res[s] = (set_tot[s][opp_m["roster_id"]], bar)
            pick = WL.choose(slots, pool, value, draws["A"], *res["A"], min_gain=0.0)
            base_ids = [i for i in pick["base_ids"] if i]
            win_ids = [i for i in pick["ids"] if i]
            # Simulated win points on the independent seed.
            sim_b = {}
            for key, ids in (("base", base_ids), ("win", win_ids)):
                tot = WL.team_total(ids, draws["B"], 1.0, N_EVAL)
                sim_b[key] = WL.win_points(tot, *res["B"])
            # Actual win points with the real scores.
            pts = m.get("players_points") or {}
            opp_pts = float(opp_m.get("points") or 0.0)
            other_pts = sorted(float(real[r].get("points") or 0.0) for r in others)
            bar_pts = other_pts[(len(others)) // 2] if median_game and len(others) >= 3 else None

            def actual(ids):
                t = sum(float(pts.get(i) or 0.0) for i in ids)
                return t, (1.0 if t > opp_pts else 0.5 if t == opp_pts else 0.0), \
                    (1.0 if bar_pts is not None and t > bar_pts else 0.0)
            a_base, a_win = actual(base_ids), actual(win_ids)
            out.append({"season": season, "week": week, "team": rid, "changed": pick["changed"],
                        "gain_a": pick["gain"], "why": pick["why"], "favoured": pick["favoured"],
                        "base_h2h_a": round(pick["base"][0], 4),
                        "sim_b": {k: [round(x, 4) for x in v] for k, v in sim_b.items()},
                        "actual": {"base": a_base, "win": a_win}, "into": pick["into"], "out": pick["out"]})
        print(f"{season} W{week}: {sum(1 for r in out if r['week'] == week and r['changed'])} changed "
              f"({time.time() - t0:.0f}s)", flush=True)
    (SF.CACHE / f"win_lineup_{season}.json").write_text(json.dumps(out))
    return out


def _mean_se(xs: list[float], groups: list) -> tuple[float, float]:
    """Mean and its SE clustered by group (each group's sum is one unit)."""
    n = len(xs)
    if n < 2:
        return (xs[0] if xs else 0.0), 0.0
    mu = sum(xs) / n
    g = defaultdict(float)
    for x, k in zip(xs, groups):
        g[k] += x - mu
    var = sum(v * v for v in g.values()) * len(g) / max(len(g) - 1, 1)
    return mu, math.sqrt(var) / n


def summary(rows: list[dict], thr: float) -> dict:
    ch = [r for r in rows if r["changed"] and r["gain_a"] >= thr]
    def d_sim(r):
        return sum(r["sim_b"]["win"]) - sum(r["sim_b"]["base"])
    def d_act(r):
        return (r["actual"]["win"][1] + r["actual"]["win"][2]) - (r["actual"]["base"][1] + r["actual"]["base"][2])
    def d_pts(r):
        return r["actual"]["win"][0] - r["actual"]["base"][0]
    out = {"thr": thr, "team_weeks": len(rows), "changed": len(ch)}
    if not ch:
        return out
    tw = [(r["season"], r["week"], r["team"]) for r in ch]
    wk = [(r["season"], r["week"]) for r in ch]
    for name, f in (("sim", d_sim), ("actual", d_act), ("points", d_pts)):
        xs = [f(r) for r in ch]
        mu, se = _mean_se(xs, tw)
        _, se_w = _mean_se(xs, wk)
        out[name] = {"mean": mu, "se": se, "se_week": se_w, "total": sum(xs)}
    out["sim_a"] = sum(r["gain_a"] for r in ch) / len(ch)
    out["floor"] = sum(1 for r in ch if r["why"] == "floor")
    out["floor_fav"] = sum(1 for r in ch if r["why"] == "floor" and r["favoured"])
    out["ceil_dog"] = sum(1 for r in ch if r["why"] == "ceiling" and not r["favoured"])
    out["by_season"] = {}
    for s in sorted({r["season"] for r in ch}):
        xs = [d_act(r) for r in ch if r["season"] == s]
        ys = [d_sim(r) for r in ch if r["season"] == s]
        out["by_season"][s] = {"n": len(xs), "actual": sum(xs) / len(xs), "sim": sum(ys) / len(ys)}
    return out


def report() -> list[dict]:
    rows = []
    for s in WEEKS:
        p = SF.CACHE / f"win_lineup_{s}.json"
        if p.exists():
            rows.extend(json.loads(p.read_text()))
    res = [summary(rows, t) for t in THRESHOLDS]
    print(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    if sys.argv[1] == "run":
        ws = [int(x) for x in sys.argv[3:]] or None
        run(int(sys.argv[2]), ws)
    else:
        report()
