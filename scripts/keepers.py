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
  Picks can be traded back, so such a player is "keepable if you trade for a
  pick in that round": reacquire() prices that pick (the chart's pick value,
  scaled by what this league has paid in pick-only trades, pick_market()) and
  says whether keeping him on it beats what it costs.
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
NO_KEEP = ("K", "DEF")   # never kept: a kicker or defense is streamed on waivers (owner, Nov 2026)
NO_KEEP_WHY = "kickers and defenses aren't kept: stream them on waivers instead"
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
    "can't keep him, unless it trades for a pick in that round before keepers are due.",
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
                kept: dict | None = None, owned: dict | None = None, pos: str | None = None) -> dict:
    """{"round", "keepable", "why"} for keeping him next season on `roster_id`.
    kept: kept_by_season(...) for this season and earlier. owned: that roster's
    {round: picks held} next season (None = not checked). "round" is what he'd
    cost even when he can't be kept (a trade partner may still hold that pick).
    pos: a K or DEF is never keepable (NO_KEEP)."""
    if pos in NO_KEEP:
        return {"round": None, "keepable": False, "why": NO_KEEP_WHY}
    rnd, why = keeper_cost(pid, roster_id, picks, transactions)
    if rnd is None:
        return {"round": None, "keepable": False, "why": why}
    n = kept_seasons(pid, kept or {}, season)
    if n >= MAX_CONSECUTIVE:
        yrs = f"{season - 1} and {season}" if n == 2 else f"{n} seasons in a row"
        return {"round": rnd, "keepable": False, "limit": True,
                "why": f"kept {yrs}: back in the draft pool for {season + 1} (max {MAX_CONSECUTIVE} seasons in a row)"}
    if owned is not None and not owned.get(rnd):
        return {"round": rnd, "keepable": False, "needs_pick": rnd,
                "why": f"{why}, but that round's {season + 1} pick has been traded away: keepable only with a "
                       f"{season + 1} {ordinal(rnd)} traded back"}
    if n == 1:
        why += f"; kept in {season}, so {season + 1} would be his last season in a row"
    return {"round": rnd, "keepable": True, "why": why}


def best_pair(rows: list[dict], owned: dict | None, keep: int = 2) -> list[dict]:
    """The keepers (up to `keep`) that maximise total value given the picks held.
    rows: [{"id", "value", "round", "value_at": {round: value}?}] (value None = not
    keepable). Two keepers on a round where the team holds one pick: the second
    moves to the nearest round held, at most one away (earlier first)."""
    return best_keepers(rows, owned, keep)[0]


def best_keepers(rows: list[dict], owned: dict | None, keep: int = 2) -> tuple[list[dict], float]:
    """(best_pair(...), their total value)."""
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
    return best, best_v


def article(word: str) -> str:
    """'a' or 'an' before an ordinal or a word ("an 11th", "an 8th", "a 6th")."""
    w = str(word)
    return "an" if w.startswith(("8", "11", "18")) or w[:1].lower() in "aeiou" else "a"


def ordinal(n: int) -> str:
    n = int(n)
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


# ---------------------------------------------------------------------------
# Trading back a pick for a keeper
# ---------------------------------------------------------------------------
MARKET_MIN_TRADES = 2          # pick-only trades needed before the league's price replaces the chart's
MARKET_BOUNDS = (0.75, 1.5)    # ... and how far it may move it


def pick_market(trades: list[dict] | None, teams: int, params: dict | None = None) -> dict:
    """What this league has paid for picks, from its pick-only trades (no players,
    no FAAB). In each, the side that got the earliest pick paid `gave / got` on the
    chart (round_value, middle of the round). {"n", "ratio", "measured", "trades"};
    the ratio is 1.0 (the chart) with fewer than MARKET_MIN_TRADES trades."""
    params = params if params is not None else load_params()
    rows = []
    for t in trades or []:
        dp = t.get("draft_picks") or []
        if not dp or t.get("adds") or t.get("drops") or t.get("waiver_budget"):
            continue
        first = min(dp, key=lambda p: int(p["round"]))
        side = first.get("owner_id")
        got = [int(p["round"]) for p in dp if p.get("owner_id") == side]
        gave = [int(p["round"]) for p in dp if p.get("previous_owner_id") == side]
        v_got = sum(round_value(r, teams, params) for r in got)
        v_gave = sum(round_value(r, teams, params) for r in gave)
        if v_got > 0 and v_gave > 0:
            rows.append({"season": dp[0].get("season"), "week": t.get("leg"), "got": sorted(got),
                         "gave": sorted(gave), "ratio": round(v_gave / v_got, 3)})
    n = len(rows)
    measured = sum(r["ratio"] for r in rows) / n if n else None
    used = min(max(measured, MARKET_BOUNDS[0]), MARKET_BOUNDS[1]) if n >= MARKET_MIN_TRADES else 1.0
    return {"n": n, "ratio": round(used, 3), "measured": round(measured, 3) if n else None, "trades": rows}


def pick_cost(rnd: int, teams: int, params: dict | None = None, market: dict | None = None) -> dict:
    """What a pick in round `rnd` costs to trade for, in next-season points above
    replacement: its chart value (middle of the round) x the league's pick price."""
    v = round_value(rnd, teams, params)
    ratio = (market or {}).get("ratio") or 1.0
    return {"chart": round(v, 1), "cost": round(v * ratio, 1), "ratio": round(ratio, 3),
            "market_trades": (market or {}).get("n", 0)}


def holders_text(holders: list[dict], names: dict | None = None) -> str:
    """'Team X holds two' / 'Team X holds one' / '9 teams hold one'."""
    names = names or {}

    def nm(h):
        return h.get("team") or names.get(h["roster_id"]) or f"Roster {h['roster_id']}"
    many = [h for h in holders if h["n"] >= 2]
    if many:
        word = {2: "two", 3: "three"}.get(many[0]["n"], str(many[0]["n"]))
        return (f"{nm(many[0])} holds {word}" if len(many) == 1 else
                " and ".join(nm(h) for h in many[:2]) + " hold extras")
    if not holders:
        return "no other team holds one"
    if len(holders) <= 2:
        return " and ".join(nm(h) for h in holders) + (" holds one" if len(holders) == 1 else " hold one each")
    return f"{len(holders)} teams hold one"


def reacquire(rows: list[dict], owned: dict, owned_all: dict | None, me: int, season: int, teams: int,
              params: dict, market: dict | None = None, names: dict | None = None, keep: int = 2) -> list[dict]:
    """Rounds where a player of mine could be kept if I traded for a pick there.

    rows: player_rows(...) for my roster (players with "needs_pick" and "par").
    For each such round, with k = 1..2 extra picks there:
        gain = best keepers with them - best keepers now + k x (pick value - cost)
    The pick's value counts because I'd own it; the cost is what I'd give for it
    (pick_cost: chart x the league's pick price). Worth it when the gain is
    positive and he makes my best two. Next-season points above replacement."""
    nxt = season + 1
    base_rows = [x for x in rows if x.get("keepable") and x.get("value") is not None]
    _, base_total = best_keepers(base_rows, owned, keep)
    by_round: dict = {}
    for x in rows:
        if x.get("needs_pick") and x.get("par") is not None:
            by_round.setdefault(x["needs_pick"], []).append(x)
    out = []
    for rnd, xs in sorted(by_round.items()):
        pv = round_value(rnd, teams, params)
        pc = pick_cost(rnd, teams, params, market)
        ids = {x["id"] for x in xs}
        hyp = [{"id": x["id"], "round": rnd, "value": x["par"] - pv,
                "value_at": {r: x["par"] - round_value(r, teams, params) for r in (rnd - 1, rnd + 1) if r >= 1}}
               for x in xs]
        best = None
        for k in range(1, min(len(xs), keep) + 1):
            own2 = {**owned, rnd: owned.get(rnd, 0) + k}
            combo, total = best_keepers(base_rows + hyp, own2, keep)
            who = [c["id"] for c in combo if c["id"] in ids]
            gain = total - base_total + k * (pv - pc["cost"])
            if len(who) >= k and (best is None or gain > best["gain"] + 1e-9):
                best = {"k": k, "gain": gain, "who": who, "combo": [c["id"] for c in combo]}
        holders = sorted(({"roster_id": rid, "team": (names or {}).get(rid), "n": o.get(rnd, 0)}
                          for rid, o in (owned_all or {}).items() if rid != me and o.get(rnd, 0) > 0),
                         key=lambda h: (-h["n"], h["roster_id"]))
        players = sorted(({"id": x["id"], "name": x["name"], "pos": x["pos"], "par": x["par"],
                           "keeper_value": round(x["par"] - pv, 1)} for x in xs), key=lambda p: -p["keeper_value"])
        worth = bool(best and best["gain"] > 0)
        o = ordinal(rnd)
        ht = holders_text(holders, names)
        price = ("" if pc["market_trades"] < MARKET_MIN_TRADES else
                 f" (the league's {pc['market_trades']} pick-only trades went at {pc['ratio']:.2f}x the chart)")
        if worth:
            k = best["k"]
            kept = [p for p in players if p["id"] in best["who"]]
            text = (f"Trade for {'a' if k == 1 else 'two'} {nxt} {o}{'' if k == 1 else 's'} ({ht}) — worth it: "
                    + " and ".join(f"{p['name']} as a {o}-round keeper is {p['keeper_value']:+.1f} over the pick"
                                   for p in kept)
                    + f"; {article(o)} {o} costs about {pc['cost']:.1f} next-season points{price}, "
                      f"so the trade gains {best['gain']:+.1f}.")
        else:
            lead = players[0]
            text = (f"Not worth trading for {article(str(nxt))} {nxt} {o}: {lead['name']} as {article(o)} {o}-round "
                    f"keeper is {lead['keeper_value']:+.1f} over the pick"
                    + ("" if best else ", not enough to make your best two")
                    + f"; {article(o)} {o} costs about {pc['cost']:.1f} next-season points{price}.")
        out.append({"round": rnd, "season": nxt, "players": players, "picks_needed": best["k"] if best else 1,
                    "keep": best["who"] if best else [], "best_with": best["combo"] if best else [],
                    "pick_value": round(pv, 1), "cost": pc["cost"], "chart": pc["chart"], "ratio": pc["ratio"],
                    "market_trades": pc["market_trades"],
                    "gain": round(best["gain"], 1) if best else None, "worth": worth,
                    "holders": holders, "holders_text": ht, "text": text})
    out.sort(key=lambda r: -(r["gain"] if r["gain"] is not None else -1e9))
    return out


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


# Prospects: first- and second-year RB/WR/TE (keepers_fit.py prospect; reports/keepers_prospect.md).
PROSPECT_POS = ("RB", "WR", "TE")
# osh_s / osh_l4 (opportunity share) added 28 Nov 2026 on the sound path (reports/research_2026_11_28.md,
# reports/prospect_eval.json): a young player's role, beside his points, predicts next season.
PROSPECT_FEATURES = ["ppg", "games", "capital", "rookie", "team_off", "trend", "osh_s", "osh_l4"]
PROSPECT_LABEL = {"ppg": "points a game", "games": "share of games played", "capital": "draft capital (log overall pick)",
                  "rookie": "rookie season", "team_off": "team points a game vs league average",
                  "trend": "last 4 games vs his season (role trend)",
                  "osh_s": "opportunity share (targets + carries of the team's), season",
                  "osh_l4": "opportunity share, last 4 games"}
UNDRAFTED_PICK = 260


def prospect_features(ppg: float, games: int, last4: float | None, ovr: int | None, rookie: bool,
                      team_off: float | None, usage: dict | None = None) -> dict:
    """usage: opportunity_share's {"osh_s", "osh_l4"} (0 when unknown, as in training)."""
    u = usage or {}
    return {"ppg": ppg, "games": min(games, 17) / 17,
            "capital": math.log(ovr if ovr and ovr > 0 else UNDRAFTED_PICK), "rookie": 1.0 if rookie else 0.0,
            "team_off": team_off or 0.0, "trend": (last4 - ppg) if (last4 is not None and games >= 5) else 0.0,
            "osh_s": float(u.get("osh_s") or 0.0), "osh_l4": float(u.get("osh_l4") or 0.0)}


def opportunity_share(hist, gsis: str | None, season: int) -> dict:
    """His targets + carries over his team's RB/WR/TE targets + RB carries in his games of `season`,
    and over his last 4 of them (own_model.History; nflverse weekly stats). Zeros without games."""
    games = [(k, g) for k, g in (hist.games.get(gsis or "") or []) if k[0] == season]

    def share(rows):
        me = sum(g["tgt"] + g["car"] for _, g in rows)
        tm = sum((hist.team_week.get((g["team"], k[0], k[1])) or {}).get("tgt", 0.0)
                 + (hist.team_week.get((g["team"], k[0], k[1])) or {}).get("rb_car", 0.0) for k, g in rows)
        return me / tm if tm else 0.0
    if not games:
        return {"osh_s": 0.0, "osh_l4": 0.0}
    return {"osh_s": share(games), "osh_l4": share(games[-4:])}


def prospect_project(pos: str, feats: dict, params: dict | None = None) -> tuple[float, float] | None:
    """Next season's Weeks 1-14 points for a young player from the prospect model, or None
    where it isn't adopted for his position."""
    params = params if params is not None else load_params()
    m = (params.get("prospect") or {}).get(pos)
    if not m or not isinstance(m, dict) or "coef" not in m:
        return None
    c = m["coef"]
    mean = c["intercept"] + sum(c.get(k, 0.0) * feats.get(k, 0.0) for k in PROSPECT_FEATURES)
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
            x = out.setdefault(pid, {"pts": 0.0, "games": 0, "w": []})
            v = score(st, scoring)
            x["pts"] += v
            x["games"] += 1
            x["w"].append(v)
    return {pid: {"ppg": x["pts"] / x["games"], "games": x["games"], "last4": sum(x["w"][-4:]) / len(x["w"][-4:])}
            for pid, x in out.items() if x["games"]}


# Prospect inputs (draft capital, team scoring), set once per build by build_board so the
# keeper values on the League tab, the trade chart and waiver bids all use them.
_PROSPECT: dict = {}


def set_prospect_inputs(draft: dict | None, team_off: dict | None) -> None:
    """draft: {Sleeper id: (draft year, overall pick)}; team_off: {nflverse team: points a game
    this season minus the league average}."""
    _PROSPECT.clear()
    _PROSPECT.update({"draft": draft or {}, "team_off": team_off or {}})


def set_prospect_usage(hist, id_map: dict, season: int) -> None:
    """Opportunity shares this season for the young players in the draft inputs (Sleeper id ->
    opportunity_share), from own_model.History and the Sleeper -> gsis id map."""
    use = {}
    for pid, (yr, _ovr) in (_PROSPECT.get("draft") or {}).items():
        if yr is not None and season - yr in (0, 1) and id_map.get(pid):
            use[pid] = opportunity_share(hist, id_map[pid], season)
    _PROSPECT["usage"] = use


def draft_by_sleeper(db_playerids: Path) -> dict:
    """{Sleeper id: (draft year, overall pick or None)} from DynastyProcess's db_playerids.csv."""
    import csv
    out = {}
    if not db_playerids.exists():
        return out
    with db_playerids.open(newline="") as fh:
        for r in csv.DictReader(fh):
            sid = r.get("sleeper_id")
            if sid in (None, "", "NA") or r.get("draft_year") in (None, "", "NA"):
                continue
            try:
                ovr = r.get("draft_ovr")
                out[sid] = (int(float(r["draft_year"])), int(float(ovr)) if ovr not in (None, "", "NA") else None)
            except ValueError:
                continue
    return out


def team_ppg(games_csv: Path) -> dict:
    """{season: {nflverse team: points a game}}, regular season, from nflverse's games.csv."""
    import csv
    from sources import nflverse_team
    pts: dict = {}
    if not games_csv.exists():
        return {}
    with games_csv.open(newline="") as fh:
        for r in csv.DictReader(fh):
            if r.get("game_type") != "REG" or r.get("home_score") in (None, "", "NA"):
                continue
            d = pts.setdefault(int(r["season"]), {})
            d.setdefault(nflverse_team(r["home_team"]), []).append(float(r["home_score"]))
            d.setdefault(nflverse_team(r["away_team"]), []).append(float(r["away_score"]))
    return {s: {t: sum(v) / len(v) for t, v in d.items()} for s, d in pts.items()}


def team_offense(games_csv: Path, season: int) -> dict:
    """{team: points a game minus the league average} this season."""
    tp = team_ppg(games_csv).get(season) or {}
    if not tp:
        return {}
    avg = sum(tp.values()) / len(tp)
    return {t: v - avg for t, v in tp.items()}


# ---------------------------------------------------------------------------
# The board block
# ---------------------------------------------------------------------------
def player_value(pid: str, pos: str, sp: dict, pts: dict | None, cost: int | None, season: int, teams: int,
                 params: dict) -> dict:
    ppg, games = (pts or {}).get("ppg", 0.0), (pts or {}).get("games", 0)
    age = age_next(sp, season + 1)
    proj, sd = project(pos, ppg, games, age, params)
    basis = None
    yr, ovr = (_PROSPECT.get("draft") or {}).get(pid, (None, None))
    if pos in PROSPECT_POS and yr is not None and season - yr in (0, 1):
        from sources import nflverse_team
        toff = (_PROSPECT.get("team_off") or {}).get(nflverse_team(sp.get("team")))
        pp = prospect_project(pos, prospect_features(ppg, games, (pts or {}).get("last4"), ovr, season == yr, toff,
                                                     (_PROSPECT.get("usage") or {}).get(pid)), params)
        if pp is not None:
            proj, sd = pp
            bits = ["rookie" if season == yr else "second season", f"pick {ovr}" if ovr else "undrafted"]
            if toff is not None and abs(toff) >= 1:
                bits.append(f"{sp.get('team') or 'his team'} scores {toff:+.1f} a game vs average")
            basis = "Prospect model (" + ", ".join(bits) + ")"
    repl = (params.get("replacement") or {}).get(pos, 0.0)
    par = expected_par(proj - repl, sd)
    out = {"proj_pts": round(proj, 1), "par": round(par, 1), "ppg": round(ppg, 1), "games": games,
           "age": round(age, 1) if age else None, **({"basis": basis} if basis else {})}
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
        st = keep_status(pid, roster["roster_id"], picks, transactions, season, kept, owned, pos)
        v = player_value(pid, pos, sp, season_pts.get(pid), st["round"] if st["keepable"] else None,
                         season, teams, params)
        if st.get("needs_pick"):
            v["needs_pick"] = st["needs_pick"]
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


def verdict(best: list[dict], rows: list[dict], keep: int = 2) -> str:
    """One line: whom to keep, or "keep nobody" when no one beats the pick he costs."""
    if not best:
        top = max((x for x in rows if x.get("value") is not None), key=lambda x: x["value"], default=None)
        return ("Keep nobody: no player is worth more than the pick he'd cost"
                + (f" (closest: {top['name']}, {top['value']:+.0f})" if top else "") + ".")
    names = " and ".join(x["name"] for x in best)
    tail = "" if len(best) == keep else f"; nobody else beats his pick cost, so keep only {len(best)}"
    return f"Keep {names}{tail}."


def keepers_block(season: int, rosters: list[dict], picks: list[dict], transactions: list[dict],
                  season_pts: dict, sleeper_players: dict, my_roster_id: int, names: dict | None = None,
                  dynasty: dict | None = None, params: dict | None = None, teams: int | None = None,
                  keep: int = 2, kept: dict | None = None, traded_picks: list | None = None,
                  rounds: int | None = None, pick_trades: list | None = None) -> dict | None:
    """board["keepers"]: every rostered player's keeper value for next season.

    season: this season. rosters: /league/{id}/rosters. picks: this season's
    /draft/{id}/picks. transactions: this season's /league/{id}/transactions/{w}, all weeks.
    season_pts: season_points(...) for this season so far. dynasty: optional
    {Sleeper id: rank text} shown beside (no weight). kept: kept_by_season(...) for
    this season and the one before (the two-in-a-row limit; None = not checked).
    traded_picks: /league/{id}/traded_picks and rounds: next season's draft rounds
    (a traded-away round can't be used for a keeper; None = not checked).
    pick_trades: the league's past trades (any season), for the price of a pick
    (pick_market; None = the chart's value)."""
    params = params if params is not None else load_params()
    if not params.get("carryover") or not params.get("pick_curve"):
        return None
    teams = teams or (params.get("rule") or {}).get("teams") or len(rosters) or 12
    names = names or {}
    kept = kept if kept is not None else kept_by_season({season: picks})
    owned_all = (picks_owned([r["roster_id"] for r in rosters], season + 1, traded_picks, rounds)
                 if traded_picks is not None and rounds else None)
    league = []
    mine, my_owned = [], None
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
            mine, my_best, my_owned = rows, best, owned
    if not mine:
        return None
    market = pick_market(pick_trades, teams, params) if pick_trades is not None else None
    re_ = reacquire(mine, my_owned, owned_all, my_roster_id, season, teams, params, market, names, keep) \
        if my_owned is not None else []
    by_round = {x["round"]: x for x in re_}
    for x in mine:
        rq = by_round.get(x.get("needs_pick"))
        if rq:
            pv = next(p for p in rq["players"] if p["id"] == x["id"])
            x["reacquire"] = {"round": rq["round"], "keeper_value": pv["keeper_value"], "cost": rq["cost"],
                              "pick_value": rq["pick_value"], "worth": rq["worth"] and x["id"] in rq["keep"],
                              "gain": rq["gain"] if x["id"] in rq["keep"] else None,
                              "holders_text": rq["holders_text"]}
            o = ordinal(rq["round"])
            x["cost_why"] += (f" ({rq['holders_text']}; {article(o)} {o} costs about {rq['cost']:.1f}, "
                              f"keeping him on it is {pv['keeper_value']:+.1f} over the pick"
                              f"{' — worth it' if x['reacquire']['worth'] else ''})")
    return {"season": season + 1, "verdict": verdict(my_best, mine, keep), "reacquire": re_, "pick_market": market, "rule": RULE_TEXT, "rules": RULES, "keep": keep, "mine": mine,
            "best": [x["id"] for x in my_best], "league": league, "fitted": params.get("fitted"),
            "checked": {"consecutive": kept is not None and len(kept) > 1, "picks": owned_all is not None}}
