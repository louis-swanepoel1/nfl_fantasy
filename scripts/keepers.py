"""Keeper values (standard library only). The league keeps two players a season.

    value = projected points above replacement next season (Weeks 1-14)
            - value of the draft pick the keeper costs
            ± sqrt(carryover residual SD^2 + pick-curve band SD^2)

- Cost rule, read from this league's 2024-2026 drafts (reports/keepers.md):
  a kept player costs the round before the one he was drafted (or kept) in last
  season; a waiver or free-agent pickup (including a drafted player dropped and
  picked up again) costs a round-7 pick. A first-round player can't be kept.
  Trades carry the original round (assumed). When a team's two keepers land on
  the same round the commissioner moves one by a round.
- Carryover and the pick curve are fitted offline by keepers_fit.py into
  data/keepers_params.json.

    keepers.keepers_block(...)   # for model.build_board (see its docstring)
"""
from __future__ import annotations

import json
import math
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PARAMS_PATH = ROOT / "data" / "keepers_params.json"
POSITIONS = ("QB", "RB", "WR", "TE", "K", "DEF")
FA_ROUND = 7
MINUS = 1
RELEVANT_PPG = {"QB": 10.0, "RB": 6.0, "WR": 6.0, "TE": 5.0, "K": 5.0, "DEF": 4.0}
SEASON_SHARE = [0.50, 0.20, 0.12, 0.08, 0.05, 0.03, 0.02]  # = model.SEASON_SHARE (data policy)
RULE_TEXT = ("A keeper costs the round before the one he was drafted or kept in this season; a waiver or "
             f"free-agent pickup costs a round-{FA_ROUND} pick; first-rounders can't be kept. Read from this "
             "league's 2024–2026 drafts; when a team's two keepers land on the same round one moves a round.")


def season_share(season: int, current: int) -> float:
    back = current - season
    return SEASON_SHARE[back] if 0 <= back < len(SEASON_SHARE) else 0.0


_CACHE: dict = {}


def load_params(path: Path | None = None) -> dict:
    path = path or PARAMS_PATH
    if path not in _CACHE:
        _CACHE[path] = json.loads(path.read_text()) if path.exists() else {}
    return _CACHE[path]


# ---------------------------------------------------------------------------
# Cost rule
# ---------------------------------------------------------------------------
def keeper_cost(pid: str, roster_id: int, picks: list[dict], transactions: list[dict],
                fa_round: int = FA_ROUND, minus: int = MINUS) -> tuple[int | None, str]:
    """Round a player costs to keep next season, from this season's draft picks
    and transactions. (None, reason) when he can't be kept."""
    adds = [t for t in transactions if t.get("status") == "complete" and pid in (t.get("adds") or {})]
    adds.sort(key=lambda t: (t.get("leg") or 0, t.get("status_updated") or 0))
    mine = [t for t in adds if (t.get("adds") or {}).get(pid) == roster_id]
    last = mine[-1] if mine else None
    if last and last.get("type") in ("waiver", "free_agent"):
        return fa_round, f"{'waiver' if last['type'] == 'waiver' else 'free-agent'} pickup (Week {last.get('leg')}): round {fa_round}"
    pick = next((p for p in picks if p.get("player_id") == pid), None)
    if pick is None:
        return fa_round, f"not drafted: round {fa_round}"
    r = int(pick["round"]) - minus
    label = "kept" if pick.get("is_keeper") else "drafted"
    if r < 1:
        return None, f"{label} in round {pick['round']}: no earlier round to keep him in"
    via = " (via trade)" if last and last.get("type") == "trade" else ""
    return r, f"{label} in round {pick['round']}{via}: round {r}"


# ---------------------------------------------------------------------------
# Projection and pick value
# ---------------------------------------------------------------------------
def project(pos: str, ppg: float, games: int, age: float | None, params: dict | None = None) -> tuple[float, float]:
    """Next season's Weeks 1-14 points (mean, residual SD) from this season."""
    params = params if params is not None else load_params()
    m = (params.get("carryover") or {}).get(pos)
    if not m:
        return 0.0, 0.0
    a = 0.0 if pos in ("K", "DEF") or age is None else age - 27.0
    mean = m["alpha"] + m["beta"] * ppg + m["gamma_age"] * a + m["delta_games"] * min(games, 17) / 17
    return max(mean, 0.0), m["sd"]


def pick_value(pick: float, params: dict | None = None) -> tuple[float, float, float]:
    """(value, 2.5%, 97.5%) points above replacement of the player taken at an overall pick."""
    params = params if params is not None else load_params()
    c = params.get("pick_curve")
    if not c:
        return 0.0, 0.0, 0.0
    v = c["a"] * math.exp(-c["b"] * pick) + c["c"]
    band = c.get("band") or []
    if band:
        i = min(max(int(round(pick)) - 1, 0), len(band) - 1)
        return v, band[i][1], band[i][2]
    return v, v, v


def expected_par(mu: float, sd: float) -> float:
    """E[max(X, 0)] for X ~ N(mu, sd): points above replacement can't go below
    zero, because a team plays a waiver pickup instead of a bust. The pick
    curve is fitted on the same floored values, so the two compare like for like."""
    if sd <= 0:
        return max(mu, 0.0)
    z = mu / sd
    return mu * 0.5 * math.erfc(-z / math.sqrt(2)) + sd * math.exp(-z * z / 2) / math.sqrt(2 * math.pi)


def age_next(sp: dict, season: int) -> float | None:
    b = (sp or {}).get("birth_date")
    try:
        y, m, d = (int(v) for v in b.split("-"))
        return (date(season, 9, 1) - date(y, m, d)).days / 365.25
    except (AttributeError, ValueError):
        return None


def season_points(stats_by_week: dict, scoring: dict, sleeper_players: dict) -> dict:
    """{Sleeper id: {"ppg", "games"}} from Sleeper's weekly stat lines
    ({week: actuals.week_stats(...)}) scored with the league's settings."""
    from actuals import played, score
    out = {}
    for _, stats in sorted(stats_by_week.items()):
        for pid, st in stats.items():
            pos = (sleeper_players.get(pid) or {}).get("position") or ("DEF" if pid.isalpha() else None)
            if pos not in POSITIONS:
                continue
            on = played(st) or (pos in ("DEF", "K") and (st.get("gp") or st.get("fga") or st.get("xpa")))
            if not on:
                continue
            x = out.setdefault(pid, {"pts": 0.0, "games": 0})
            x["pts"] += score(st, scoring)
            x["games"] += 1
    return {pid: {"ppg": x["pts"] / x["games"], "games": x["games"]} for pid, x in out.items() if x["games"]}


# ---------------------------------------------------------------------------
# The board block
# ---------------------------------------------------------------------------
def player_value(pid: str, pos: str, sp: dict, pts: dict | None, cost: int | None, season: int, teams: int,
                 params: dict) -> dict:
    ppg, games = (pts or {}).get("ppg", 0.0), (pts or {}).get("games", 0)
    age = age_next(sp, season + 1)
    proj, sd = project(pos, ppg, games, age, params)
    repl = (params.get("replacement") or {}).get(pos, 0.0)
    par = expected_par(proj - repl, sd)
    out = {"proj_pts": round(proj, 1), "par": round(par, 1), "ppg": round(ppg, 1), "games": games,
           "age": round(age, 1) if age else None}
    if cost is None:
        return {**out, "value": None, "sd": None, "pick": None, "pick_value": None}
    pick = (cost - 1) * teams + (teams + 1) / 2
    v, lo, hi = pick_value(pick, params)
    band_sd = (hi - lo) / 3.92
    return {**out, "pick": pick, "pick_value": round(v, 1), "value": round(par - v, 1),
            "sd": round(math.sqrt(sd ** 2 + band_sd ** 2), 1)}


def keepers_block(season: int, rosters: list[dict], picks: list[dict], transactions: list[dict],
                  season_pts: dict, sleeper_players: dict, my_roster_id: int, names: dict | None = None,
                  dynasty: dict | None = None, params: dict | None = None, teams: int | None = None,
                  keep: int = 2) -> dict | None:
    """board["keepers"]: every rostered player's keeper value for next season.

    season: this season. rosters: /league/{id}/rosters. picks: this season's
    /draft/{id}/picks. transactions: this season's /league/{id}/transactions/{w}, all weeks.
    season_pts: season_points(...) for this season so far. dynasty: optional
    {Sleeper id: rank text} shown beside (no weight)."""
    params = params if params is not None else load_params()
    if not params.get("carryover") or not params.get("pick_curve"):
        return None
    teams = teams or (params.get("rule") or {}).get("teams") or len(rosters) or 12
    names = names or {}
    league = []
    mine = []
    for r in rosters:
        rows = []
        for pid in (r.get("players") or []):
            sp = sleeper_players.get(pid) or {}
            pos = sp.get("position") or ("DEF" if pid.isalpha() else None)
            if pos not in POSITIONS:
                continue
            cost, why = keeper_cost(pid, r["roster_id"], picks, transactions)
            v = player_value(pid, pos, sp, season_pts.get(pid), cost, season, teams, params)
            name = sp.get("full_name") or " ".join(x for x in (sp.get("first_name"), sp.get("last_name")) if x) or pid
            rows.append({"id": pid, "name": name, "pos": pos, "team": sp.get("team"), "cost_round": cost,
                         "cost_why": why, **v, **({"dynasty": dynasty[pid]} if dynasty and pid in dynasty else {})})
        rows.sort(key=lambda x: -(x["value"] if x["value"] is not None else -1e9))
        best = [x for x in rows if x["value"] is not None][:keep]
        league.append({"roster_id": r["roster_id"], "team": names.get(r["roster_id"], f"Roster {r['roster_id']}"),
                       "me": r["roster_id"] == my_roster_id,
                       "best": [{"id": x["id"], "name": x["name"], "pos": x["pos"], "cost_round": x["cost_round"],
                                 "value": x["value"]} for x in best]})
        if r["roster_id"] == my_roster_id:
            mine = rows
    if not mine:
        return None
    best_ids = [x["id"] for x in mine if x["value"] is not None][:keep]
    return {"season": season + 1, "rule": RULE_TEXT, "keep": keep, "mine": mine, "best": best_ids,
            "league": league, "fitted": params.get("fitted")}
