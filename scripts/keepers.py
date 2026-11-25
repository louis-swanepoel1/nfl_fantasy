"""Keeper values (standard library only). The league keeps two players a season.

    value = projected points above replacement next season (Weeks 1-14)
            - value of the draft pick the keeper costs
            ± sqrt(carryover residual SD^2 + pick-curve band SD^2)

Rules (owner and the commissioner's 2026 survey; history in reports/keepers.md):
- Cost: the round before the round he was drafted (or kept) in this season. A
  drafted player keeps that original round even if he was dropped and picked up
  again, by anyone (the "drop and re-sign loophole" is closed from the 2027
  keepers on). An undrafted waiver or free-agent pickup costs a round-7 pick.
  Traded players carry their cost. A first-round player can't be kept.
- At most two CONSECUTIVE seasons per player, and the count follows the player
  across teams: anyone kept in both of the last two drafts is back in the pool.
- A team needs a pick in the round the keeper costs: if it traded that pick
  away (and holds no other pick in that round) it can't keep him. Two keepers
  in the same round need two picks there; otherwise one moves a round.
- Two keepers may be the same position.
- Through 2026 the league charged a drafted player picked up again as a round-7
  pickup (47 of 51 keepers fit that); keeper_cost(..., drop_resets=True) is that
  old rule, used by keepers_fit.py to read the history.
- Carryover and the pick curve are fitted offline by keepers_fit.py into
  data/keepers_params.json.

    keepers.keepers_block(...)   # for model.build_board (see its docstring)
"""
from __future__ import annotations

import itertools
import json
import math
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PARAMS_PATH = ROOT / "data" / "keepers_params.json"
POSITIONS = ("QB", "RB", "WR", "TE", "K", "DEF")
FA_ROUND = 7
MINUS = 1
MAX_CONSECUTIVE = 2      # seasons in a row a player may be kept (the count follows him across teams)
RELEVANT_PPG = {"QB": 10.0, "RB": 6.0, "WR": 6.0, "TE": 5.0, "K": 5.0, "DEF": 4.0}
SEASON_SHARE = [0.50, 0.20, 0.12, 0.08, 0.05, 0.03, 0.02]  # = model.SEASON_SHARE (data policy)
RULE_TEXT = ("A keeper costs the round before the one he was drafted or kept in this season, even if he was "
             f"dropped and picked up again; an undrafted pickup costs a round-{FA_ROUND} pick; first-rounders can't "
             f"be kept. A player can be kept at most {MAX_CONSECUTIVE} seasons in a row, whoever keeps him, and a team "
             "needs a pick in the round he costs. Two keepers may be the same position; when they land on the "
             "same round and the team holds one pick there, one moves a round.")
RULES = [
    "Each team keeps up to two players; they may be the same position.",
    "A keeper costs the round before the round he was drafted (or kept) in this season.",
    "A drafted player keeps his original draft round even if he was dropped and picked up again, by any team.",
    f"An undrafted waiver or free-agent pickup costs a round-{FA_ROUND} pick; a first-round player can't be kept.",
    "Traded players carry their keeper cost to the new team.",
    f"A player can be kept at most {MAX_CONSECUTIVE} seasons in a row, and the limit follows him across teams.",
    "A team that has traded away its pick in the round a keeper costs (and holds no other pick in that round) "
    "can't keep him.",
]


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
# Cost rule and eligibility
# ---------------------------------------------------------------------------
def keeper_cost(pid: str, roster_id: int, picks: list[dict], transactions: list[dict],
                fa_round: int = FA_ROUND, minus: int = MINUS, drop_resets: bool = False) -> tuple[int | None, str]:
    """Round a player costs to keep next season, from this season's draft picks
    and transactions. (None, reason) when the cost rule alone rules him out.

    drop_resets=True is the league's rule through 2026 (a drafted player picked up
    again cost a round-7 pick); the default is today's: his draft round survives."""
    adds = [t for t in transactions if t.get("status") == "complete" and pid in (t.get("adds") or {})]
    adds.sort(key=lambda t: (t.get("leg") or 0, t.get("status_updated") or 0))
    mine = [t for t in adds if (t.get("adds") or {}).get(pid) == roster_id]
    last = mine[-1] if mine else None
    pick = next((p for p in picks if p.get("player_id") == pid), None)
    if last and last.get("type") in ("waiver", "free_agent") and (drop_resets or pick is None):
        return fa_round, f"{'waiver' if last['type'] == 'waiver' else 'free-agent'} pickup (Week {last.get('leg')}): round {fa_round}"
    if pick is None:
        return fa_round, f"not drafted: round {fa_round}"
    r = int(pick["round"]) - minus
    label = "kept" if pick.get("is_keeper") else "drafted"
    if r < 1:
        return None, f"{label} in round {pick['round']}: no earlier round to keep him in"
    via = ""
    if last and last.get("type") == "trade":
        via = " (via trade)"
    elif last and last.get("type") in ("waiver", "free_agent"):
        via = f" (picked up Week {last.get('leg')}; his draft round still counts)"
    return r, f"{label} in round {pick['round']}{via}: round {r}"


def kept_by_season(picks_by_season: dict) -> dict:
    """{season: {player ids kept}} from {season: /draft/{id}/picks}."""
    return {int(s): {p["player_id"] for p in (ps or []) if p.get("is_keeper") and p.get("player_id")}
            for s, ps in picks_by_season.items()}


def kept_seasons(pid: str, kept: dict, season: int) -> int:
    """Seasons in a row, ending with `season`, that anyone kept him."""
    n = 0
    while pid in (kept.get(season) or ()):
        n += 1
        season -= 1
    return n


def picks_owned(roster_ids, season: int, traded_picks: list[dict], rounds: int) -> dict:
    """{roster_id: {round: picks held}} in `season`'s draft, from
    /league/{id}/traded_picks (round, season, roster_id = original owner,
    owner_id = holder now). Rounds with no pick are left out."""
    own = {r: {k: 1 for k in range(1, rounds + 1)} for r in roster_ids}
    for t in traded_picks or []:
        if str(t.get("season")) != str(season):
            continue
        rnd, orig, holder = int(t["round"]), t.get("roster_id"), t.get("owner_id")
        if orig == holder or rnd > rounds:
            continue
        if orig in own:
            own[orig][rnd] = own[orig].get(rnd, 0) - 1
        if holder in own:
            own[holder][rnd] = own[holder].get(rnd, 0) + 1
    return {r: {k: v for k, v in x.items() if v > 0} for r, x in own.items()}


def keep_status(pid: str, roster_id: int, picks: list[dict], transactions: list[dict], season: int,
                kept: dict | None = None, owned: dict | None = None) -> dict:
    """{"round", "keepable", "why"} for keeping him next season on `roster_id`.
    kept: kept_by_season(...) for this season and earlier. owned: that roster's
    {round: picks held} next season (None = not checked). "round" is what he'd
    cost even when he can't be kept (a trade partner may still hold that pick)."""
    rnd, why = keeper_cost(pid, roster_id, picks, transactions)
    if rnd is None:
        return {"round": None, "keepable": False, "why": why}
    n = kept_seasons(pid, kept or {}, season)
    if n >= MAX_CONSECUTIVE:
        yrs = f"{season - 1} and {season}" if n == 2 else f"{n} seasons in a row"
        return {"round": rnd, "keepable": False, "limit": True,
                "why": f"kept {yrs}: back in the draft pool for {season + 1} (max {MAX_CONSECUTIVE} seasons in a row)"}
    if owned is not None and not owned.get(rnd):
        return {"round": rnd, "keepable": False, "why": f"{why}, but that round's {season + 1} pick has been traded away"}
    if n == 1:
        why += f"; kept in {season}, so {season + 1} would be his last season in a row"
    return {"round": rnd, "keepable": True, "why": why}


def best_pair(rows: list[dict], owned: dict | None, keep: int = 2) -> list[dict]:
    """The keepers (up to `keep`) that maximise total value given the picks held.
    rows: [{"id", "value", "round", "value_at": {round: value}?}] (value None = not
    keepable). Two keepers on a round where the team holds one pick: the second
    moves to the nearest round held, at most one away (earlier first)."""
    def rnd_of(x):
        return x.get("round") or x.get("cost_round")
    cand = sorted([x for x in rows if x.get("value") is not None and x["value"] > 0 and rnd_of(x)
                   and (owned is None or owned.get(rnd_of(x), 0) > 0)], key=lambda x: -x["value"])[:12]
    best, best_v = [], 0.0
    for k in range(1, keep + 1):
        for combo in itertools.combinations(cand, k):
            used: dict = {}
            total, ok = 0.0, True
            for x in combo:
                rnd = rnd_of(x)
                if owned is not None and used.get(rnd, 0) >= owned.get(rnd, 0):
                    alt = sorted((r for r in owned if used.get(r, 0) < owned[r] and abs(r - rnd) == 1),
                                 key=lambda r: r)
                    if not alt:
                        ok = False
                        break
                    rnd = alt[0]
                used[rnd] = used.get(rnd, 0) + 1
                total += (x.get("value_at") or {}).get(rnd, x["value"])
            if ok and total > best_v + 1e-9:
                best, best_v = list(combo), total
    return best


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


def round_value(rnd: int, teams: int, params: dict | None = None) -> float:
    """Value of a pick in the middle of a round (next season's order isn't known)."""
    return pick_value((rnd - 1) * teams + (teams + 1) / 2, params)[0]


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


def player_rows(season: int, roster: dict, picks: list[dict], transactions: list[dict], season_pts: dict,
                sleeper_players: dict, params: dict, teams: int, kept: dict | None = None,
                owned: dict | None = None, dynasty: dict | None = None) -> list[dict]:
    """Every player on one roster with his keeper status and value next season."""
    rows = []
    for pid in (roster.get("players") or []):
        sp = sleeper_players.get(pid) or {}
        pos = sp.get("position") or ("DEF" if pid.isalpha() else None)
        if pos not in POSITIONS:
            continue
        st = keep_status(pid, roster["roster_id"], picks, transactions, season, kept, owned)
        v = player_value(pid, pos, sp, season_pts.get(pid), st["round"] if st["keepable"] else None,
                         season, teams, params)
        value_at = {}
        if st["keepable"]:
            for r in (st["round"] - 1, st["round"] + 1):
                if r >= 1:
                    value_at[r] = round(v["par"] - round_value(r, teams, params), 1)
        name = sp.get("full_name") or " ".join(x for x in (sp.get("first_name"), sp.get("last_name")) if x) or pid
        rows.append({"id": pid, "name": name, "pos": pos, "team": sp.get("team"),
                     "cost_round": st["round"] if st["keepable"] else None, "cost_why": st["why"],
                     "keep_round": st["round"], "keepable": st["keepable"], **v,
                     **({"value_at": value_at} if value_at else {}),
                     **({"dynasty": dynasty[pid]} if dynasty and pid in dynasty else {})})
    rows.sort(key=lambda x: -(x["value"] if x["value"] is not None else -1e9))
    return rows


def keepers_block(season: int, rosters: list[dict], picks: list[dict], transactions: list[dict],
                  season_pts: dict, sleeper_players: dict, my_roster_id: int, names: dict | None = None,
                  dynasty: dict | None = None, params: dict | None = None, teams: int | None = None,
                  keep: int = 2, kept: dict | None = None, traded_picks: list | None = None,
                  rounds: int | None = None) -> dict | None:
    """board["keepers"]: every rostered player's keeper value for next season.

    season: this season. rosters: /league/{id}/rosters. picks: this season's
    /draft/{id}/picks. transactions: this season's /league/{id}/transactions/{w}, all weeks.
    season_pts: season_points(...) for this season so far. dynasty: optional
    {Sleeper id: rank text} shown beside (no weight). kept: kept_by_season(...) for
    this season and the one before (the two-in-a-row limit; None = not checked).
    traded_picks: /league/{id}/traded_picks and rounds: next season's draft rounds
    (a traded-away round can't be used for a keeper; None = not checked)."""
    params = params if params is not None else load_params()
    if not params.get("carryover") or not params.get("pick_curve"):
        return None
    teams = teams or (params.get("rule") or {}).get("teams") or len(rosters) or 12
    names = names or {}
    kept = kept if kept is not None else kept_by_season({season: picks})
    owned_all = (picks_owned([r["roster_id"] for r in rosters], season + 1, traded_picks, rounds)
                 if traded_picks is not None and rounds else None)
    league = []
    mine = []
    for r in rosters:
        owned = owned_all.get(r["roster_id"]) if owned_all else None
        rows = player_rows(season, r, picks, transactions, season_pts, sleeper_players, params, teams,
                           kept, owned, dynasty)
        best = best_pair(rows, owned, keep)
        league.append({"roster_id": r["roster_id"], "team": names.get(r["roster_id"], f"Roster {r['roster_id']}"),
                       "me": r["roster_id"] == my_roster_id,
                       "best": [{"id": x["id"], "name": x["name"], "pos": x["pos"], "cost_round": x["cost_round"],
                                 "value": x["value"]} for x in best]})
        if r["roster_id"] == my_roster_id:
            mine, my_best = rows, best
    if not mine:
        return None
    return {"season": season + 1, "rule": RULE_TEXT, "rules": RULES, "keep": keep, "mine": mine,
            "best": [x["id"] for x in my_best], "league": league, "fitted": params.get("fitted"),
            "checked": {"consecutive": kept is not None and len(kept) > 1, "picks": owned_all is not None}}
