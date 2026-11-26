"""Playoff, bye and title odds for the fantasy league (standard library only).

Simulates the rest of the regular season week by week, then the playoffs:
- Each team's score in a week is drawn from its projected lineup: the best
  lineup its current roster can field that week (byes removed), each player's
  mean and variance from his own distribution (sim.py), plus the covariance of
  teammates and opponents in the same NFL game. A team total is the sum of nine
  such players, so it is drawn as a normal with that mean and variance (the
  matchup backtest showed team totals inside their 10-90 range ~85-90% of the
  time; see reports/sim_calibration.md).
- A team's strength for the rest of the season is itself uncertain (injuries,
  trades, waiver pickups): each simulated season draws one offset per team,
  N(0, TAU^2) points a week, shared by all its weeks. TAU is chosen on
  2023-2024 league seasons (scripts/league_backtest.py).
- Head-to-head games from Sleeper's schedule (matchup_id pairs); with
  league_average_match every team also plays the league median each week.
- Standings: wins (ties half), then points for (Sleeper's tiebreakers).
  The top playoff_teams make the bracket; with 6 teams the top 2 get byes.
  Rounds are one week each from playoff_week_start, re-seeded after each round
  when playoff_seed_type is 1 (top seed plays the lowest left), otherwise the
  fixed bracket (1 v winner of 4/5, 2 v winner of 3/6).

    league_sim.simulate(teams, schedule, results, dists, settings, n=10000, seed=7, my=11)
    league_sim.league_block(...)   # for model.build_board
"""
from __future__ import annotations

import json
import math
import random
from collections import defaultdict

import sim

TAU = 48.0              # points a week: season-long strength uncertainty, chosen on 2023-2024 (league_backtest.py)
BLEND = 0.5             # share of the gap between scoring so far and projection kept (see blend_form)
SLOT_ELIGIBLE = {
    "QB": {"QB"}, "RB": {"RB"}, "WR": {"WR"}, "TE": {"TE"}, "K": {"K"}, "DEF": {"DEF"},
    "FLEX": {"RB", "WR", "TE"}, "WRRB_FLEX": {"RB", "WR"}, "REC_FLEX": {"WR", "TE"},
    "SUPER_FLEX": {"QB", "RB", "WR", "TE"},
}
LONG_OUT = {"Out", "Doubtful", "IR", "PUP", "Sus", "Suspended", "NA", "DNR", "COV"}


# ---------------------------------------------------------------------------
# A team's score distribution in one week
# ---------------------------------------------------------------------------
def player_moments(pos: str, proj: float, p_play: float, params: dict) -> tuple[float, float]:
    """Mean and variance of a player's points, including the zero if he sits."""
    m = sim._marginal(pos, params)
    if m is None or proj is None:
        return 0.0, 0.0
    q = m.healthy(proj)
    pp = sim.play_prob(p_play, m.dnp(proj))
    pp = 1.0 - (1.0 - pp) * params.get("lineup_dnp_factor", 1.0)  # managers bench most ruled-out players
    e1 = sum(q) / len(q)
    e2 = sum(x * x for x in q) / len(q)
    mean = pp * e1
    return mean, max(pp * e2 - mean * mean, 0.0)


def week_play_prob(p: dict, week: int, current: int) -> float:
    """This week: the injury-report chance. Later weeks: a player listed out or
    doubtful now counts half (return date unknown); everyone else is expected back."""
    if week == current:
        return p.get("p_play", 1.0)
    return 0.5 if p.get("status") in LONG_OUT or p.get("p_play", 1.0) < 0.3 else 1.0


def best_lineup(players: list[dict], slots: list[str], week: int, byes: dict, current: int,
                params: dict) -> list[tuple[dict, float, float]]:
    """The highest-expected lineup this roster can field in `week`:
    [(player, mean, variance)]. Fixed slots first, flexible slots after."""
    cand = []
    for p in players:
        if p.get("team") is None or week in byes.get(p["team"], ()):
            continue
        mean, var = player_moments(p["pos"], p["proj"], week_play_prob(p, week, current), params)
        if mean > 0:
            cand.append((p, mean, var))
    cand.sort(key=lambda x: -x[1])
    used, out = set(), []
    order = sorted(slots, key=lambda s: len(SLOT_ELIGIBLE.get(s, ())))
    for s in order:
        ok = SLOT_ELIGIBLE.get(s)
        if not ok:
            continue
        pick = next((c for c in cand if c[0]["id"] not in used and c[0]["pos"] in ok), None)
        if pick:
            used.add(pick[0]["id"])
            out.append(pick)
    return out


def team_dist(players: list[dict], slots: list[str], week: int, byes: dict, current: int,
              params: dict, team_opp: dict | None = None) -> tuple[float, float]:
    """(mean, sd) of a team's total in `week`, with same-game covariance."""
    lu = best_lineup(players, slots, week, byes, current, params)
    corr = params.get("corr", {})
    mean = sum(m for _, m, _ in lu)
    var = sum(v for _, _, v in lu)
    opp = team_opp or {}
    for i in range(len(lu)):
        for j in range(i + 1, len(lu)):
            a, b = lu[i][0], lu[j][0]
            k = sim.pair_key({**a, "opp": opp.get(a["team"])}, {**b, "opp": opp.get(b["team"])})
            if k and k in corr:
                var += 2 * corr[k] * math.sqrt(lu[i][2] * lu[j][2])
    return mean, math.sqrt(max(var, 1.0))


# ---------------------------------------------------------------------------
# Simulating the season
# ---------------------------------------------------------------------------
def standings(results: list[dict], teams: list, median: bool) -> tuple[dict, dict]:
    """Wins and points for from finished weeks: [{"pairs": [(a, b)], "points": {rid: pts}}]."""
    wins = {t: 0.0 for t in teams}
    pf = {t: 0.0 for t in teams}
    for wk in results:
        pts = wk["points"]
        for t in teams:
            pf[t] += pts.get(t, 0.0)
        for a, b in wk["pairs"]:
            pa, pb = pts.get(a, 0.0), pts.get(b, 0.0)
            wins[a] += 1.0 if pa > pb else 0.5 if pa == pb else 0.0
            wins[b] += 1.0 if pb > pa else 0.5 if pa == pb else 0.0
        if median and pts:
            vals = sorted(pts.get(t, 0.0) for t in teams)
            k = len(vals)
            med = (vals[(k - 1) // 2] + vals[k // 2]) / 2
            for t in teams:
                wins[t] += 1.0 if pts.get(t, 0.0) > med else 0.0
    return wins, pf


def _fixed_order(size: int) -> list[int]:
    """Standard bracket order of seeds, e.g. 8 -> [1, 8, 4, 5, 2, 7, 3, 6]."""
    order = [1]
    while len(order) < size:
        m = len(order) * 2
        order = [x for s in order for x in (s, m + 1 - s)]
    return order


def playoffs(seeds: list, scores, s: int, reseed: bool, log: list | None = None) -> tuple[object, list]:
    """Champion and who played round 1. scores(round_index, team, s) -> points.
    log: if given, each game is appended as (round_index, a, b, winner)."""
    def play(rnd, a, b):
        w = a if scores(rnd, a, s) >= scores(rnd, b, s) else b
        if log is not None:
            log.append((rnd, a, b, w))
        return w

    n = len(seeds)
    size = 1
    while size < n:
        size *= 2
    seed_of = {t: i + 1 for i, t in enumerate(seeds)}
    rnd = 0
    if reseed:
        byes = size - n
        alive = list(seeds[:byes])
        first = seeds[byes:]
        # Round 1: the non-bye seeds, high v low.
        winners = []
        lo = list(first)
        while lo:
            a, b = lo.pop(0), lo.pop() if len(lo) else None
            if b is None:
                winners.append(a)
                continue
            winners.append(play(rnd, a, b))
        alive += winners
        rnd += 1
        while len(alive) > 1:
            alive.sort(key=seed_of.get)
            nxt = []
            while alive:
                a = alive.pop(0)
                b = alive.pop() if alive else None
                nxt.append(a if b is None else play(rnd, a, b))
            alive = nxt
            rnd += 1
        return alive[0], first
    slots = [seeds[x - 1] if x <= n else None for x in _fixed_order(size)]
    first = [t for i in range(0, size, 2) for t in slots[i:i + 2] if slots[i] and slots[i + 1]]
    while len(slots) > 1:
        nxt = []
        for i in range(0, len(slots), 2):
            a, b = slots[i], slots[i + 1]
            if a is None or b is None:
                nxt.append(a or b)
            else:
                nxt.append(play(rnd, a, b))
        slots = nxt
        rnd += 1
    return slots[0], first


def blend_form(teams: list, results: list[dict], dists: dict, blend: float) -> dict:
    """Move each team's projected strength part of the way toward how it has
    actually scored: relative to the league, mean += blend x (points a week so
    far - projected points a week). Rosters frozen at today miss what the
    standings already show (who manages actively, who is hurt)."""
    if not blend or not results:
        return dists
    so_far = {t: sum(wk["points"].get(t, 0.0) for wk in results) / len(results) for t in teams}
    proj = {t: [d[t][0] for d in dists.values() if t in d] for t in teams}
    proj = {t: sum(v) / len(v) if v else 0.0 for t, v in proj.items()}
    lo, lp = sum(so_far.values()) / len(teams), sum(proj.values()) / len(teams)
    shift = {t: blend * ((so_far[t] - lo) - (proj[t] - lp)) for t in teams}
    return {w: {t: (mu + shift.get(t, 0.0), sd) for t, (mu, sd) in d.items()} for w, d in dists.items()}


def simulate(teams: list, schedule: list[dict], results: list[dict], dists: dict, settings: dict,
             n: int = 10000, seed: int = 7, my=None, tau: float | None = None, blend: float | None = None,
             toilet: bool = True) -> dict:
    """teams: roster ids. schedule: remaining regular weeks [{"week", "pairs"}].
    results: finished weeks. dists: {week: {rid: (mean, sd)}} for remaining
    regular weeks and playoff weeks. settings: Sleeper league settings."""
    tau = TAU if tau is None else tau
    blend = BLEND if blend is None else blend
    dists = blend_form(teams, results, dists, blend)
    rng = random.Random(seed)
    median = bool(settings.get("league_average_match"))
    n_po = int(settings.get("playoff_teams") or 6)
    start = int(settings.get("playoff_week_start") or 15)
    reseed = int(settings.get("playoff_seed_type") or 0) == 1
    w0, pf0 = standings(results, teams, median)
    T = len(teams)
    idx = {t: i for i, t in enumerate(teams)}
    offset = [[rng.gauss(0.0, tau) for _ in range(n)] for _ in teams] if tau > 0 else [[0.0] * n for _ in teams]
    wins = [[w0[t]] * n for t in teams]
    pf = [[pf0[t]] * n for t in teams]
    my_week = {}  # week -> list of my head-to-head result per sim
    for wk in schedule:
        d = dists.get(wk["week"], {})
        sc = []
        for t in teams:
            mu, sd = d.get(t, (0.0, 1.0))
            off = offset[idx[t]]
            sc.append([mu + off[s] + sd * rng.gauss(0.0, 1.0) for s in range(n)])
        for i in range(T):
            pf[i] = [x + y for x, y in zip(pf[i], sc[i])]
        for a, b in wk["pairs"]:
            ia, ib = idx[a], idx[b]
            res = [1.0 if x > y else 0.0 for x, y in zip(sc[ia], sc[ib])]
            wins[ia] = [w + r for w, r in zip(wins[ia], res)]
            wins[ib] = [w + 1.0 - r for w, r in zip(wins[ib], res)]
            if my in (a, b):
                my_week[wk["week"]] = (b if my == a else a, res if my == a else [1.0 - r for r in res])
        if median:
            lo, hi = (T - 1) // 2, T // 2
            for s in range(n):
                col = sorted(sc[i][s] for i in range(T))
                med = (col[lo] + col[hi]) / 2
                for i in range(T):
                    if sc[i][s] > med:
                        wins[i][s] += 1.0
    # Playoff scores, drawn lazily per (round, team, sim).
    po_weeks = [start + r for r in range(8)]
    cache = {}

    def scores(rnd, t, s):
        key = (rnd, t, s)
        if key not in cache:
            mu, sd = dists.get(po_weeks[rnd], {}).get(t, (0.0, 1.0))
            cache[key] = mu + offset[idx[t]][s] + sd * rng.gauss(0.0, 1.0)
        return cache[key]

    made = [0] * T
    bye = [0] * T
    title = [0] * T
    last = [0] * T                       # last in the regular-season standings
    seed_sum = [0.0] * T
    my_made, my_title, my_last = [0] * n, [0] * n, [0] * n
    my_po = [[None] * n for _ in range(3)]   # my playoff-week games (either bracket): 1 won, 0 lost
    for s in range(n):
        order = sorted(teams, key=lambda t: (-wins[idx[t]][s], -pf[idx[t]][s]))
        seeds = order[:n_po]
        games = [] if my is not None else None
        champ, first = playoffs(seeds, scores, s, reseed, games)
        firsts = set(first)
        # Toilet bowl: the rest play a mirror bracket where the LOSER advances (Sleeper's
        # losers_bracket). The worst records get its byes; the loser of its final is last.
        bottom = order[n_po:]
        if toilet and len(bottom) >= 2:
            tgames = [] if my is not None else None
            loser, _ = playoffs(list(reversed(bottom)), lambda r, t, s_: -scores(r, t, s_), s, reseed, tgames)
            if my is not None:
                # In the toilet a "win" in the log is the lower score: flip to my real result.
                games += [(r, a, b, b if w == a else a) for r, a, b, w in tgames]
        else:
            loser = order[-1]
        for k, t in enumerate(seeds):
            i = idx[t]
            made[i] += 1
            seed_sum[i] += k + 1
            if t not in firsts:
                bye[i] += 1
        title[idx[champ]] += 1
        last[idx[loser]] += 1
        if my is not None:
            my_made[s] = 1 if my in seeds else 0
            my_title[s] = 1 if champ == my else 0
            my_last[s] = 1 if loser == my else 0
            for r, a, b, w in games:
                if my in (a, b):
                    my_po[r][s] = 1.0 if w == my else 0.0
        if len(cache) > 200000:
            cache.clear()
    out = {"teams": {}, "n": n, "seed": seed, "tau": tau, "blend": blend}
    games0 = {t: sum((1 if any(t in p for p in wk["pairs"]) else 0) + (1 if median and wk["points"] else 0)
                     for wk in results) for t in teams}
    for t in teams:
        i = idx[t]
        out["teams"][t] = {"wins": round(sum(wins[i]) / n, 2), "points_for": round(sum(pf[i]) / n, 1),
                           "playoff_prob": round(made[i] / n, 4), "bye_prob": round(bye[i] / n, 4),
                           "title_prob": round(title[i] / n, 4), "last_prob": round(last[i] / n, 4),
                           "wins_now": w0[t], "losses_now": games0[t] - w0[t], "points_for_now": round(pf0[t], 2)}
    if my is not None:
        swing = []
        for wk in schedule:
            if wk["week"] not in my_week:
                continue
            opp, res = my_week[wk["week"]]
            nw = sum(res)
            nl = n - nw

            def cond(flags, want):
                k = sum(f for f, r in zip(flags, res) if r == want)
                return round(k / (nw if want else nl), 4) if (nw if want else nl) else None
            swing.append({"week": wk["week"], "opponent": opp, "win_prob": round(nw / n, 3),
                          "playoff_if_win": cond(my_made, 1.0), "playoff_if_lose": cond(my_made, 0.0),
                          "title_if_win": cond(my_title, 1.0), "title_if_lose": cond(my_title, 0.0),
                          "last_if_win": cond(my_last, 1.0), "last_if_lose": cond(my_last, 0.0)})
        out["swing"] = swing
        # Playoff weeks: how often I play (either bracket) and what a win or loss does to my
        # title and last-place odds (the toilet bowl's loser advances toward last).
        po = []
        for r in range(3):
            res = my_po[r]
            idx_w = [k for k, x in enumerate(res) if x == 1.0]
            idx_l = [k for k, x in enumerate(res) if x == 0.0]
            if not idx_w and not idx_l:
                continue
            c = lambda flags, ids: round(sum(flags[k] for k in ids) / len(ids), 4) if ids else None  # noqa: E731
            po.append({"week": start + r, "p_play": round((len(idx_w) + len(idx_l)) / n, 4),
                       "win_prob": round(len(idx_w) / max(len(idx_w) + len(idx_l), 1), 3),
                       "title_if_win": c(my_title, idx_w), "title_if_lose": c(my_title, idx_l),
                       "last_if_win": c(my_last, idx_w), "last_if_lose": c(my_last, idx_l)})
        out["playoff_swing"] = po
    return out


# ---------------------------------------------------------------------------
# Inputs from Sleeper
# ---------------------------------------------------------------------------
def schedule_from_matchups(by_week: dict, current: int, last_regular: int) -> tuple[list, list]:
    """Finished weeks (before `current`, with points) and remaining regular weeks."""
    results, remaining = [], []
    for w in sorted(by_week):
        if w > last_regular:
            continue
        ms = by_week[w] or []
        groups = defaultdict(list)
        for m in ms:
            if m.get("matchup_id"):
                groups[m["matchup_id"]].append(m["roster_id"])
        pairs = [tuple(v) for v in groups.values() if len(v) == 2]
        if w < current:
            results.append({"week": w, "pairs": pairs,
                            "points": {m["roster_id"]: float(m.get("points") or 0.0) for m in ms}})
        else:
            remaining.append({"week": w, "pairs": pairs})
    return results, remaining


def league_block(league: dict, matchups_by_week: dict, values: dict, sleeper_players: dict, team_byes: dict,
                 week: int, my_roster_id, rosters: list[dict], names: dict | None = None,
                 team_opp: dict | None = None, params: dict | None = None, n: int = 10000,
                 seed: int = 7) -> dict | None:
    """board["league_odds"]: standings now, projected wins and playoff/bye/title
    odds per team, and my team's swing for each remaining week.

    league: /league/{id}. matchups_by_week: {week: /league/{id}/matchups/{week}} for weeks
    1..playoff_week_start-1 (finished weeks give results, later ones the schedule).
    values: matrix values by Sleeper id ({"healthy", "p_play", "status"}). sleeper_players:
    /players/nfl. team_byes: {nflverse team: {bye weeks}}. rosters: /league/{id}/rosters.
    team_opp: {team: opponent} this week (for same-game covariance)."""
    params = params if params is not None else sim.load_params()
    if not params.get("marginals"):
        return None
    st = league.get("settings") or {}
    start = int(st.get("playoff_week_start") or 15)
    if week >= start:
        return None
    slots = [s for s in league.get("roster_positions") or [] if s not in ("BN", "IR", "TAXI")]
    teams = [r["roster_id"] for r in rosters]
    results, remaining = schedule_from_matchups(matchups_by_week, week, start - 1)
    if not remaining:
        return None
    dists = {}
    for r in rosters:
        players = []
        for pid in (r.get("players") or []):
            if pid in (r.get("reserve") or []):
                continue
            v = values.get(pid)
            sp = sleeper_players.get(pid, {})
            if not v:
                continue
            pos = sp.get("position") or ("DEF" if pid.isalpha() else None)
            team = sim.nflverse_team(sp.get("team") or (pid if pos == "DEF" else None))
            players.append({"id": pid, "pos": pos, "team": team, "proj": v.get("mean", v["healthy"]),
                            "p_play": v.get("p_play", 1.0), "status": v.get("status") or sp.get("injury_status")})
        for w in [x["week"] for x in remaining] + list(range(start, start + 3)):
            dists.setdefault(w, {})[r["roster_id"]] = team_dist(players, slots, w, team_byes, week, params,
                                                              team_opp if w == week else None)
    res = simulate(teams, remaining, results, dists, st, n=n, seed=seed, my=my_roster_id)
    names = names or {}
    rows = []
    for t, x in res["teams"].items():
        rows.append({"roster_id": t, "team": names.get(t, f"Roster {t}"), "me": t == my_roster_id, **x})
    rows.sort(key=lambda x: (-x["wins_now"], -x["points_for_now"]))
    for i, x in enumerate(rows):
        x["rank_now"] = i + 1
    for sw in res.get("swing", []):
        sw["opponent_name"] = names.get(sw["opponent"], f"Roster {sw['opponent']}")
    return {"week": week, "teams": rows, "swing": res.get("swing", []), "playoff_swing": res.get("playoff_swing", []),
            "toilet_bowl": True,
            "n": n, "seed": seed, "tau": res["tau"], "blend": res["blend"],
            "playoff_teams": int(st.get("playoff_teams") or 6), "playoff_week_start": start,
            "median_game": bool(st.get("league_average_match")), "backtest": backtest_summary()}


BACKTEST_PATH = sim.ROOT / "data" / "league_backtest.json"


def backtest_summary() -> dict | None:
    """Brier skill vs naive odds on 2023-2025 (written by league_backtest.py)."""
    try:
        return json.loads(BACKTEST_PATH.read_text())
    except (OSError, ValueError):
        return None
