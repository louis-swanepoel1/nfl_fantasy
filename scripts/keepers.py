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

import derived_keeper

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


def _rnd_of(x: dict):
    return x.get("round") or x.get("cost_round")


def _assign(combo, owned: dict | None) -> tuple[list[int], float] | None:
    """(the round each keeper in `combo` uses, their total value), or None when the picks held
    can't cover them. A second keeper on a round with one pick moves to the nearest round held,
    at most one away (earlier first)."""
    used: dict = {}
    rounds, total = [], 0.0
    for x in combo:
        rnd = _rnd_of(x)
        if owned is not None and used.get(rnd, 0) >= owned.get(rnd, 0):
            alt = sorted((r for r in owned if used.get(r, 0) < owned[r] and abs(r - rnd) == 1),
                         key=lambda r: r)
            if not alt:
                return None
            rnd = alt[0]
        used[rnd] = used.get(rnd, 0) + 1
        rounds.append(rnd)
        total += (x.get("value_at") or {}).get(rnd, x["value"])
    return rounds, total


def best_keepers(rows: list[dict], owned: dict | None, keep: int = 2) -> tuple[list[dict], float]:
    """(best_pair(...), their total value)."""
    rnd_of = _rnd_of
    cand = sorted([x for x in rows if x.get("value") is not None and x["value"] > 0 and rnd_of(x)
                   and (owned is None or owned.get(rnd_of(x), 0) > 0)], key=lambda x: -x["value"])[:12]
    best, best_v = [], 0.0
    for k in range(1, keep + 1):
        for combo in itertools.combinations(cand, k):
            got = _assign(combo, owned)
            if got and got[1] > best_v + 1e-9:
                best, best_v = list(combo), got[1]
    return best, best_v


# ---------------------------------------------------------------------------
# The keeper count (owner, 2 Dec 2026: "Other teams have keepers and wouldn't trade for both ...
# Add a count of keeper values"). One function for every team; every view reads its result.
# ---------------------------------------------------------------------------
def team_keepers(rows: list[dict], owned: dict | None, keep: int = 2) -> dict:
    """One team's keeper count for next season.

    rows: its players, [{"id", "name", "pos", "value", "round" or "cost_round", "value_at"?}];
    value is points over the pick he costs, None when a rule bars him (keep_status: first-rounder,
    K/DEF, the two-season limit). owned: {round: picks held} next season (None = not checked).
    Returns
      count:   players worth more than their pick who can be kept on a pick the team holds;
      best:    the best `keep` of them, each with "cost_round" (his rule round) and "round" (the
               pick he uses; a second keeper on a one-pick round moves a round);
      needs:   [{"round", "players": [{"id", "name"}]}], the picks those keepers use;
      held:    {"<round>": picks held} (None when not checked);
      spare:   rounds where it holds more picks than its keepers use (None when not checked);
      surplus: the keeper-worthy players beyond the best `keep`, best first."""
    worthy = sorted([x for x in rows if x.get("value") is not None and x["value"] > 0 and _rnd_of(x)
                     and (owned is None or owned.get(_rnd_of(x), 0) > 0)],
                    key=lambda x: (-x["value"], str(x.get("name") or x.get("id"))))
    best, _ = best_keepers(worthy, owned, keep)
    rounds = (_assign(best, owned) or ([_rnd_of(x) for x in best], 0.0))[0]

    def brief(x, rnd):
        return {"id": x["id"], "name": x.get("name") or x["id"], "pos": x.get("pos"), "cost_round": _rnd_of(x),
                "round": rnd, "value": round(x["value"], 1)}
    needs: dict = {}
    for x, rnd in zip(best, rounds):
        needs.setdefault(rnd, []).append({"id": x["id"], "name": x.get("name") or x["id"]})
    ids = {x["id"] for x in best}
    return {"count": len(worthy), "best": [brief(x, r) for x, r in zip(best, rounds)],
            "needs": [{"round": r, "players": ps} for r, ps in sorted(needs.items())],
            "held": None if owned is None else {str(r): n for r, n in sorted(owned.items()) if n > 0},
            "spare": None if owned is None else [r for r, n in sorted(owned.items()) if n > len(needs.get(r, []))],
            "surplus": [brief(x, _rnd_of(x)) for x in worthy if x["id"] not in ids]}


def needs_for(entry: dict | None, rnd: int) -> list[str] | None:
    """The keepers (names) that use every pick this team holds in round `rnd`: it can't spare
    one. None when it can (two picks there, or no keeper in the round) or its picks aren't known."""
    if not entry or entry.get("held") is None:
        return None
    need = next((n for n in entry.get("needs") or [] if n["round"] == rnd), None)
    if not need or int(entry["held"].get(str(rnd), 0)) > len(need["players"]):
        return None
    return [p["name"] for p in need["players"]]


def mark_holders(holders: list[dict], table: dict | None, rnd: int) -> list[dict]:
    """Marks each holder of a round-`rnd` pick ({"roster_id", ...}) with "needs_for" (it needs its
    only pick there for that keeper) or "spare", from table = {roster_id: team_keepers(...)}; sorts
    the ones that need it last (the least likely yes). Returns the holders who don't need it.
    A team missing from the table is left unmarked and counts as able to spare it."""
    for h in holders:
        entry = (table or {}).get(h.get("roster_id", h.get("roster")))
        nf = needs_for(entry, rnd)
        if nf:
            h["needs_for"] = nf
        elif entry and entry.get("held") is not None:
            h["spare"] = True
    holders.sort(key=lambda h: bool(h.get("needs_for")))        # stable: the callers' order within each group
    return [h for h in holders if not h.get("needs_for")]


def needs_text(names: list[str]) -> str:
    return "needs it for " + " and ".join(names)


def attach_market(block: dict, market: dict | None) -> None:
    """Adds the trade engine's off-season offer (trades.keeper_market) to each surplus player."""
    offers = {p["id"]: p for t in (market or {}).get("sellers") or [] for p in t.get("players") or []}
    for t in block.get("surplus") or []:
        for p in t["players"]:
            got = offers.get(p["id"]) or {}
            if "offer" in got:
                p["offer"], p["offer_note"] = got["offer"], got.get("offer_note")
    if market and market.get("basis"):
        block["surplus_basis"] = market["basis"]


def league_surplus(league: list[dict], keep: int = 2) -> list[dict]:
    """Sellers: teams with more keeper-worthy players than they can keep, each with the ones
    beyond its best `keep` (team_keepers "surplus"), the deepest team first."""
    out = [{"roster_id": t["roster_id"], "team": t.get("team"), "me": bool(t.get("me")), "count": t["count"],
            "players": [dict(p) for p in t.get("surplus") or []]}
           for t in league if t.get("count", 0) > keep and t.get("surplus")]
    out.sort(key=lambda t: (-t["count"], t["roster_id"]))
    return out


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


NO_SPARE = "no team can spare one"


def no_spare_text(nxt, rnd: int, kept: list[dict], holders: list[dict], names: dict | None = None) -> str:
    """The reacquire text when keeping him on the pick would pay but every holder needs its own."""
    o = ordinal(rnd)
    who = "; ".join(f"{h.get('team') or (names or {}).get(h['roster_id']) or 'Roster ' + str(h['roster_id'])} "
                    f"{needs_text(h['needs_for'])}" for h in holders if h.get("needs_for"))
    return (f"No team can spare {article(o)} {nxt} {o} to keep {' and '.join(p['name'] for p in kept)}: "
            f"each holder needs its only one for a keeper of its own ({who}).")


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
              params: dict, market: dict | None = None, names: dict | None = None, keep: int = 2,
              table: dict | None = None) -> list[dict]:
    """Rounds where a player of mine could be kept if I traded for a pick there.

    rows: player_rows(...) for my roster (players with "needs_pick" and "par").
    For each such round, with k = 1..2 extra picks there:
        gain = best keepers with them - best keepers now + k x (pick value - cost)
    The pick's value counts because I'd own it; the cost is what I'd give for it
    (pick_cost: chart x the league's pick price). Worth it when the gain is
    positive and he makes my best two. Next-season points above replacement.
    table: {roster_id: team_keepers(...)}; a holder that needs its only pick there for its own
    keeper isn't named, and when every holder does the round is "available": False."""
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
        free = mark_holders(holders, table, rnd)
        available = bool(free) or not holders
        ht = holders_text(free, names) if available else NO_SPARE
        price = ("" if pc["market_trades"] < MARKET_MIN_TRADES else
                 f" (the league's {pc['market_trades']} pick-only trades went at {pc['ratio']:.2f}x the chart)")
        if worth and not available:
            text = no_spare_text(nxt, rnd, [p for p in players if p["id"] in best["who"]], holders, names)
        elif worth:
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
                    "gain": round(best["gain"], 1) if best else None, "worth": worth, "available": available,
                    "holders": holders, "holders_text": ht, "text": text})
    out.sort(key=lambda r: -(r["gain"] if r["gain"] is not None else -1e9))
    return out


# ---------------------------------------------------------------------------
# Projection and pick value
# ---------------------------------------------------------------------------
# The carryover is fitted on players with 4+ games (keepers_fit.pairs). Below that, points a game
# count the missing games up to CARRY_MIN_GAMES as zero-point games: season points / max(games, 4).
# Unshrunk, RB/WR/TE with 1-3 games by Week 13 were projected 104 points next season and scored 47
# (2020-24, n 28). Rolling origin 2022-26 (QB/RB/WR/TE, cuts at Weeks 6, 9, 13 and the full season):
# error in points above replacement -1.7% pooled (z 5.5), every season, 1-3-game rows -36% (z 6.3);
# 4+ games unchanged (reports/research_keeper_fewgames.md). The prospect model is fitted on any games
# and reads the raw points a game.
CARRY_MIN_GAMES = 4


def carry_ppg(ppg: float, games: int) -> float:
    """Points a game the carryover reads: season points / max(games, CARRY_MIN_GAMES)."""
    return ppg * games / CARRY_MIN_GAMES if 0 < games < CARRY_MIN_GAMES else ppg


# The carryover's games handling, re-derived (owner, 23 Dec 2026: "It must be derived from data";
# reports/research_carry_games.md, reports/derivation_protocol.md). Off = today. Today's games term reads
# min(games, 17) / 17 under a ridge penalty of 0.5, which leaves 2 to 10 points for a full season; held out, a player
# who played under half his team's games was projected 15 points too high at the season's end and one who played
# 80%+ 15 too low. Derived: the term reads games / his team's games so far (a share, so 7 of 7 in October is a full
# season) and its penalty is refitted: none once his team has played over CARRY_EARLY_GAMES games (a full season is
# then worth 38 to 128 points by position), 0.25 before that (where the term adds nothing: plateau 0.06 and up).
# Held out against today, origins 2023-25: points MAE z 2.7 (2025 origin 1.5, rows under 80% played 1.8), Brier z
# 0.9, best two +2.0 a team-season (z 0.8); with DERIVED_KPROJ on, MAE z 2.1 / 1.5 / 3.0, best two +4.8 (z 2.0).
# The floor stays CARRY_MIN_GAMES 4 (the walk-forward pick in every origin). QB/RB/WR/TE only; K and DEF, the
# prospect model and callers that pass their own fit (keepers_fit, research) never read it.
# ON (owner, 23 Dec 2026, option card: "Re-check cut, then on"; reports/research_keeper_cut_recheck.md): with the
# spread, the projection correction and this on, POSSIBLE_P 0.35 passes every leg (bench rows +0.7 a team-season
# against the reference rule, z 0.5; 2025 origin z 1.0; changed rows z 0.5; Brier z 1.6). Was off.
DERIVED_CARRY = True
CARRY_PARAMS_PATH = ROOT / "data" / "keepers_carry_params.json"
CARRY_EARLY_GAMES = 8       # team games up to which the early fit serves (decisions replayed at 4 and 7 v 10, 13, all)


def carry_derived(pos: str, ppg: float, games: int, age: float | None, team_games: float | None) -> tuple[float, float] | None:
    """The derived carryover's (mean, residual SD), or None when its params don't hold the position.
    team_games: his team's games with published stats this season; None reads a full season."""
    p = load_params(CARRY_PARAMS_PATH)
    early = bool(team_games) and team_games <= CARRY_EARLY_GAMES
    m = ((early and p.get("carryover_early")) or p.get("carryover") or {}).get(pos)
    if not m or pos in NO_KEEP:
        return None
    share = min(1.0, games / team_games) if team_games else min(games, 17) / 17
    a = 0.0 if age is None else age - 27.0
    mean = m["alpha"] + m["beta"] * carry_ppg(ppg, games) + m["gamma_age"] * a + m["delta_games"] * share
    return max(mean, 0.0), m["sd"]


def project(pos: str, ppg: float, games: int, age: float | None, params: dict | None = None,
            team_games: float | None = None, served: bool = False) -> tuple[float, float]:
    """Next season's Weeks 1-14 points (mean, residual SD) from this season. ppg is his points a game
    over his games; under CARRY_MIN_GAMES games it is shrunk by carry_ppg. served: the board's own call
    (player_value), the only one that reads the derived games handling when DERIVED_CARRY is on."""
    params = params if params is not None else load_params()
    m = (params.get("carryover") or {}).get(pos)
    if not m:
        return 0.0, 0.0
    if DERIVED_CARRY and served:
        d = carry_derived(pos, ppg, games, age, team_games)
        if d is not None:
            return d
    ppg = carry_ppg(ppg, games)
    a = 0.0 if pos in ("K", "DEF") or age is None else age - 27.0
    mean = m["alpha"] + m["beta"] * ppg + m["gamma_age"] * a + m["delta_games"] * min(games, 17) / 17
    return max(mean, 0.0), m["sd"]


# Prospects: first- and second-year RB/WR/TE (keepers_fit.py prospect; reports/keepers_prospect.md).
PROSPECT_POS = ("RB", "WR", "TE")
# osh_s / osh_l4 (opportunity share) added 28 Nov 2026 on the sound path (reports/research_2026_11_28.md,
# reports/prospect_eval.json): a young player's role, beside his points, predicts next season.
PROSPECT_FEATURES = ["ppg", "games", "capital", "rookie", "team_off", "trend", "osh_s", "osh_l4"]
# Per-position extras (research Dec 2026, reports/research_prospects_2026_12.md, 2-SE path at WR):
# his FantasyPros dynasty rank within position (log rank capped at DYN_CAP, a not-ranked flag) and the
# off-season context: the share of his team's targets held by players gone by next season's Week 1
# (vac), same-position rookies his team drafts in the top 100 (comp, exp(-pick/64) each) and a team
# change (moved). An input the build doesn't know (no dynasty file; next season's rosters before the
# off-season) reads its training mean (`fill` in the params).
PROSPECT_EXTRA = {"WR": ["dyn_l", "dyn_na", "vac", "comp", "moved"]}
PROSPECT_LABEL = {"ppg": "points a game", "games": "games played (on a full season, up to 17)", "capital": "draft capital (log overall pick)",
                  "rookie": "rookie season", "team_off": "team points a game vs league average",
                  "trend": "last 4 games vs his season (role trend)",
                  "osh_s": "opportunity share (targets + carries of the team's), season",
                  "osh_l4": "opportunity share, last 4 games",
                  "dyn_l": "dynasty rank within position (log)", "dyn_na": "not in the dynasty ranks",
                  "vac": "team targets vacated by next season", "comp": "same-position rookies drafted (top 100)",
                  "moved": "changed teams"}
UNDRAFTED_PICK = 260
DYN_CAP = {"RB": 100, "WR": 140, "TE": 50}
DYN_PAGES = {"dynasty-rb": "RB", "dynasty-wr": "WR", "dynasty-te": "TE"}
DYN_MAX_AGE = 45          # days a dynasty scrape stays usable
ROOKIE_COMP_PICK = 100    # drafted competition: picks up to here, weighted exp(-pick / 64)


def prospect_feature_list(pos: str) -> list[str]:
    return PROSPECT_FEATURES + PROSPECT_EXTRA.get(pos, [])


def season_games(games: int, team_games: int | None = None) -> float:
    """Games played on a full season's count, the input the prospect model is fitted on.
    keepers_fit.prospect_rows fits on each season's raw game count (its "games" overwrites the feature), so
    the coefficients are per game of a full season: a count, not a share (keeper diagnosis, 21 Dec 2026).
    Midseason the count is only games so far, so it is scaled to a full season by his team's games with
    published stats: min(17, 17 x games / team_games) (owner, 21 Dec 2026: "Count games to date fairly");
    9 of 14 team games reads 10.9. 17 team games or team games unknown: the raw count. After the season the
    build serves Week 18 and reads Weeks 1-17 (16 team games), so the count is scaled by 17/16: training's
    full season runs to Week 18 (17 games), which the live season points never read (review, 21 Dec 2026).
    Training's pre-2021 rows are 16-game seasons; live always scales to 17 (a small, accepted difference)."""
    if team_games and 0 < team_games < 17:
        return min(17.0, 17.0 * games / team_games)
    return float(min(games, 17))


def prospect_features(ppg: float, games: int, last4: float | None, ovr: int | None, rookie: bool,
                      team_off: float | None, usage: dict | None = None, extra: dict | None = None,
                      team_games: int | None = None) -> dict:
    """usage: opportunity_share's {"osh_s", "osh_l4"} (0 when unknown, as in training). extra: the
    PROSPECT_EXTRA inputs (dynasty_features, offseason_inputs); None or missing reads the fill.
    team_games: his team's games with published stats this season (season_games); None reads the raw count."""
    u = usage or {}
    return {"ppg": ppg, "games": season_games(games, team_games),
            "capital": math.log(ovr if ovr and ovr > 0 else UNDRAFTED_PICK), "rookie": 1.0 if rookie else 0.0,
            "team_off": team_off or 0.0, "trend": (last4 - ppg) if (last4 is not None and games >= 5) else 0.0,
            "osh_s": float(u.get("osh_s") or 0.0), "osh_l4": float(u.get("osh_l4") or 0.0),
            **{k: v for k, v in (extra or {}).items() if v is not None}}


def dynasty_features(rank: int | None, pos: str, known: bool = True) -> dict:
    """His dynasty rank within position as inputs: log rank capped at DYN_CAP, and "not ranked"
    (the cap). known=False (no usable scrape): both None, so the model reads the fill."""
    if not known or pos not in DYN_CAP:
        return {"dyn_l": None, "dyn_na": None}
    cap = DYN_CAP[pos]
    return {"dyn_l": math.log(min(rank, cap)) if rank else math.log(cap), "dyn_na": 0.0 if rank else 1.0}


def dynasty_ranks(rows, fp2sl: dict) -> dict:
    """{"date": scrape date, "ranks": {pos: {Sleeper id: ordinal rank}}} from FantasyPros dynasty
    position pages (DynastyProcess's db_fpecr rows: fp_page, id, ecr, scrape_date)."""
    by = {}
    dates = {}
    for r in rows:
        page = (r.get("fp_page") or "").replace("/nfl/rankings/", "").replace(".php", "").strip("/")
        pos = DYN_PAGES.get(page)
        if not pos:
            continue
        try:
            e = float(r.get("ecr"))
        except (TypeError, ValueError):
            continue
        by.setdefault(pos, []).append((e, r.get("id")))
        if r.get("scrape_date"):
            dates[pos] = max(dates.get(pos, ""), r["scrape_date"])
    ranks = {}
    for pos, v in by.items():
        v.sort(key=lambda x: x[0])
        ranks[pos] = {fp2sl[fp]: i for i, (_e, fp) in enumerate(v, 1) if fp2sl.get(fp)}
    return {"date": max(dates.values()) if dates else None, "dates": dates, "ranks": ranks}


def load_dynasty(cache_dir: Path | None = None, today: date | None = None) -> dict | None:
    """Today's dynasty ranks from the live DynastyProcess file the build fetches (db_fpecr_latest.csv),
    or None when it's missing or its scrape is over DYN_MAX_AGE days old."""
    import csv
    cache_dir = cache_dir or ROOT / ".cache"
    live, ids = cache_dir / "db_fpecr_latest.csv", cache_dir / "db_playerids.csv"
    if not live.exists() or not ids.exists():
        return None
    with ids.open(newline="") as fh:
        fp2sl = {r["fantasypros_id"]: r["sleeper_id"] for r in csv.DictReader(fh)
                 if r.get("fantasypros_id") not in (None, "", "NA") and r.get("sleeper_id") not in (None, "", "NA")}
    with live.open(newline="") as fh:
        d = dynasty_ranks(csv.DictReader(fh), fp2sl)
    today = today or date.today()
    # each position page on its own: a page missing, undated or over DYN_MAX_AGE days old is unknown
    # (the fill) for that position, never "not ranked" for all its players
    d["ranks"] = {pos: r for pos, r in d["ranks"].items() if r and d["dates"].get(pos)
                  and (today - date.fromisoformat(d["dates"][pos][:10])).days <= derived_keeper.get("keepers.DYN_MAX_AGE", DYN_MAX_AGE)}
    if not d["ranks"]:
        return None
    d["date"] = max(d["dates"][pos] for pos in d["ranks"])
    return d


def team_opportunities(hist, season: int) -> dict:
    """{(team, "tgt" | "rb"): {gsis: n}}: each RB/WR/TE's targets (and an RB's targets + carries)
    for each team in `season` (own_model.History)."""
    out: dict = {}
    for g, gm in hist.games.items():
        for (s, _w), x in gm:
            if s != season or x.get("pos") not in PROSPECT_POS:
                continue
            d = out.setdefault((x["team"], "tgt"), {})
            d[g] = d.get(g, 0.0) + x["tgt"]
            if x["pos"] == "RB":
                d = out.setdefault((x["team"], "rb"), {})
                d[g] = d.get(g, 0.0) + x["tgt"] + x["car"]
    return out


def offseason_inputs(opps: dict, gsis: str, last_team: str | None, pos: str, next_team: dict,
                     drafted: dict) -> dict:
    """Next season's context for a young player once rosters are known (off-season): vac, the share of
    his next team's targets this season (an RB's targets + carries among the backs) held by players
    not on it now; comp, same-position rookies it drafted (exp(-pick / 64) each, picks <= 100); moved.
    next_team: {gsis: team next season} (final cuts / Week 1); drafted: {(team, pos): weight}."""
    nt = next_team.get(gsis)
    t = nt or last_team
    kind = "rb" if pos == "RB" else "tgt"
    pool = opps.get((t, kind)) or {}
    tot = sum(pool.values())
    gone = sum(v for q, v in pool.items() if q != gsis and next_team.get(q) != t)
    return {"vac": gone / tot if tot else 0.0, "comp": float(drafted.get((t, pos), 0.0)),
            "moved": 1.0 if (nt and last_team and nt != last_team) else 0.0}


def rookie_competition(rows, season: int) -> dict:
    """{(team, pos): weight} for rookies drafted in `season` (nflverse weekly roster rows:
    team, position, entry_year, draft_number), top-ROOKIE_COMP_PICK picks, exp(-pick / 64) each."""
    out: dict = {}
    seen = set()
    for r in rows:
        if str(r.get("entry_year")) != str(season) or r.get("gsis_id") in seen:
            continue
        try:
            pk = float(r.get("draft_number"))
        except (TypeError, ValueError):
            continue
        if pk <= ROOKIE_COMP_PICK:
            seen.add(r.get("gsis_id"))
            k = (r.get("team"), r.get("position"))
            out[k] = out.get(k, 0.0) + math.exp(-pk / 64)
    return out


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
    c, fill = m["coef"], m.get("fill") or {}

    def val(k):
        v = feats.get(k)
        return v if v is not None else fill.get(k, 0.0)
    mean = c["intercept"] + sum(b * val(k) for k, b in c.items() if k != "intercept")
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


# ---------------------------------------------------------------------------
# Keeper value as an option (owner, 4 Dec 2026: "Douglas is a keeper. Your -9 on the prediction makes
# no sense ... Possible keepers should not be a drop candidate"; reports/research_keeper_option.md).
# The keep-or-not choice is made next August with more information, so what a keeper is worth TODAY
# is E[max(0, surplus)], not max(0, E[surplus]). The surplus is max(X - repl, 0) - pick with X his
# Weeks 1-14 points ~ N(proj, sd_proj); for a pick worth > 0 that is E[max(0, X - repl - pick)], an
# option on margin = proj - repl - pick (the row's "margin") at the projection's own SD (sd_proj).
# Held out 2022-25 (1,275 player-seasons x rounds 2-13): sd_proj is calibrated (realised RMSE / SD
# 1.02 carryover, 1.03 prospect), P(worth) = p_worth(margin, sd_proj) matches the realised share in
# every bin. The option on the full-season SD is an upper bound on the August option (only the news
# between now and August moves the choice); it tracks the perfect-foresight worth, realised max(0,
# surplus), better than max(0, value) (RMSE 21.97 vs 22.75, z 4.8), not today's decision value. The normal on the published (value, sd) is NOT used: value is already
# floored at -pick, so it overstates the option 2.3x (RMSE 25.2) and P(worth) (36% said, 4% happened).
# ---------------------------------------------------------------------------
# A judgment cut, not an estimate: held out, the players at or above it were worth keeping 51.6%
# of the time (SE 2.7, so within 1 SE of 50%); the cut where that crosses 50% is 0.20-0.35 by season.
# It stays because the owner asked that possible keepers never be drop candidates (4 Dec 2026).
# Measured, 22 Dec 2026 (reports/stage8_possible_keeper.md): hold when chance x keeper value beats the
# freed bench spot gives 0.23 (68% 0.13-0.35); every cut from 0.10 to 0.50 is inside 1 SE of this one.
# 0.35 (owner, 23 Dec 2026, option card: "On, cut 35%"; reports/research_keeper_proj_bias.md): measured with the
# in-season spread (DERIVED_R3) and the under-replacement projection correction (DERIVED_KPROJ), where 0.25 holds
# too many bench players (z -1.8) and 0.35 passes every leg. Was 0.25.
# Re-checked with the games fix (DERIVED_CARRY) on as well, 23 Dec 2026 (reports/research_keeper_cut_recheck.md):
# 0.35 passes again (z 0.5 / 1.0 / 0.5); the cost-ratio cut reads 0.27 (68% 0.16-0.39) and still fails 2025.
POSSIBLE_P = 0.35
# The keeper stash's "contender" (in my best two in this share of draws) kept its own 0.25 when the cut moved:
# a different question (could he beat my second keeper), not the hold rule the owner re-cut.
CONTENDER_P = 0.25

# Redo R3 (owner, 23 Dec 2026: "It must be derived from data"; reports/redo_r3_odds_keepers.md). Both off = today.
# DERIVED_R3, the in-season spread: sd_proj is the full-season fit's, so in season p_worth read low under 20%
# (slope of worth on p_worth 0.68 before Week 5, 0.98 at the season's end). p_worth reads
# sd_proj x sqrt(1 + SPREAD_C_R3 x (1 - share of the season played)): c = 2.0 is the pooled optimum, the plateau
# centre and the walk-forward pick (68% 1.75-2.5), origins 2022-25. Brier 0.1591 -> 0.1546 (z 3.0; 2025 origin
# z 2.0; rows under 20% z 3.0), slope 0.81 -> 0.95. Nothing moves at the season's end or with the share unknown.
# The option and keeper_loss keep sd_proj: on the wider SD the option overshoots (16.2 said, 13.0 realised;
# today 10.6), so the spread is a chance fix only.
# DERIVED_R3_CUT, the possible-keeper cut as derived: 0.23 (cost ratio on the calibrated p_worth, 68% 0.13-0.35).
# It does not pass the sound path on the 2025 origin's bench rows (z -1.6), so it waits for the owner.
# ON (owner, 23 Dec 2026, option card on the spread: "Switch on"; reports/redo_r3_odds_keepers.md).
# DERIVED_R3_CUT stays OFF: the derived cut 0.23 fails on 2025 (POSSIBLE_P is the owner's 0.35, below).
DERIVED_R3 = True
SPREAD_C_R3 = 2.0
DERIVED_R3_CUT = False
POSSIBLE_P_R3 = 0.23
SEASON_TEAM_GAMES = 16      # team games with published stats once Week 17 is in (the build's full season)


# Keeper projection bias (owner, 23 Dec 2026: "It must be derived from data"; reports/research_keeper_proj_bias.md).
# Off = today. Held out 2022-25 the projection read 7.1 points low (SE 2.2), 0.2 / 10.8 / 10.3 / 7.6 by origin. The
# interaction test puts it in players projected under replacement (+9.4, SE 2.3; level optimum 12.5) and not in
# projected starters (-3.3, SE 5.7; optimum 0, 2.5 SE from the pooled level). So the level is added only under
# replacement and capped there (nobody passes a projected starter): 12.5 is the pooled optimum on the Brier of
# "worth keeping" and the pick of 2022-25 (68% 10-17.5, 95% 7.5-22.5). Held out against today: Brier z 2.7
# (2025 origin 1.7, rows at 10-50% 2.2), points MAE z 0.7, the option's error z 2.5, best two +0.8 a team-season
# (z 1.2). The hold rule on bench rows loses at POSSIBLE_P 0.25 on the corrected chance (z -1.8), so this waits
# for the owner with the cut. QB/RB/WR/TE only.
# ON (owner, 23 Dec 2026, option card: "On, cut 35%"), with POSSIBLE_P 0.35.
DERIVED_KPROJ = True
KPROJ_REST_B = 12.5


def kproj(pos: str, proj: float, repl: float | None) -> float:
    """The projection the keeper values read: with DERIVED_KPROJ on, a QB/RB/WR/TE projected under replacement
    gains KPROJ_REST_B points, capped at replacement; at or over replacement, or off, unchanged."""
    if not DERIVED_KPROJ or pos in NO_KEEP or not repl or proj >= repl:
        return proj
    return min(proj + KPROJ_REST_B, repl)


def season_played() -> float | None:
    """The share of the season played, from the build's team games (set_prospect_inputs): the most games any
    team has played over SEASON_TEAM_GAMES, at most 1. None when the build hasn't set them."""
    tg = [v for v in (_PROSPECT.get("team_games") or {}).values() if isinstance(v, (int, float))]
    return min(1.0, max(tg) / SEASON_TEAM_GAMES) if tg else None


def spread_sd(sd: float, share: float | None = None) -> float:
    """The SD p_worth reads: sd_proj, widened in season when DERIVED_R3 is on (the option keeps sd_proj)."""
    if not DERIVED_R3:
        return sd
    share = season_played() if share is None else share
    if share is None:
        return sd
    return sd * math.sqrt(1.0 + SPREAD_C_R3 * (1.0 - min(max(share, 0.0), 1.0)))


def possible_cut() -> float:
    return POSSIBLE_P_R3 if DERIVED_R3_CUT else POSSIBLE_P


def option_value(mean: float, sd: float) -> float:
    """E[max(0, V)] for V ~ N(mean, sd): what the right, not the duty, to keep him is worth now.
    Pass a row's margin and sd_proj (the surplus before the replacement floor), not value and sd."""
    return expected_par(mean, sd)


def p_worth(mean: float, sd: float) -> float:
    """P(V > 0) for V ~ N(mean, sd): his chance to be worth the pick he costs (margin, sd_proj)."""
    if sd <= 0:
        return 1.0 if mean > 0 else 0.0
    return 0.5 * math.erfc(-(mean / sd) / math.sqrt(2))


def option_fields(margin: float | None, sd_proj: float | None) -> dict:
    """{"margin", "option", "p_worth"} for a row (empty when he has no keep round)."""
    if margin is None or sd_proj is None:
        return {}
    return {"margin": round(margin, 1), "option": round(option_value(margin, sd_proj), 1),
            "p_worth": round(p_worth(margin, spread_sd(sd_proj)), 3)}


def possible(row: dict) -> bool:
    """A possible keeper: keepable (or keepable once a traded-away pick is back, needs_pick), not a
    K/DEF, not a first-rounder (no keep round), and p_worth >= POSSIBLE_P."""
    return bool(row.get("pos") not in NO_KEEP and row.get("keep_round") is not None
                and (row.get("keepable") or row.get("needs_pick")) and (row.get("p_worth") or 0.0) >= possible_cut())


def keeper_losses(rows: list[dict], keep: int = 2, draws: int = 4000, seed: int = 0) -> dict:
    """{player id: the keeper value (season points) lost by giving him up}, as an option: next August
    the team keeps the best `keep` of its players whose surplus then is above 0, so a player's loss is
    E[best `keep` with him] - E[best `keep` without him], V_i ~ N(margin_i, sd_proj_i) independent,
    common draws (seeded: the same rows give the same losses). A player alone is worth his option;
    one of three possible keepers loses only the draws where he is in the best two. Rows without a
    margin (K/DEF, first-rounders, the two-season limit) lose nothing. The keeper VERDICT (whom to
    keep) still uses the mean: that decision is made at keeper time (verdict, best_pair)."""
    import random
    cand = sorted(((x["id"], x["margin"], x["sd_proj"]) for x in rows
                   if x.get("margin") is not None and x.get("sd_proj") is not None and x.get("pos") not in NO_KEEP
                   and (x.get("keepable") or x.get("needs_pick"))), key=lambda c: c[0])
    if not cand:
        return {}
    rng = random.Random(seed)
    tot = dict.fromkeys((c[0] for c in cand), 0.0)
    for _ in range(draws):
        v = sorted(((max(m + s * rng.gauss(0.0, 1.0), 0.0), i) for i, m, s in cand), reverse=True)
        nxt = v[keep][0] if len(v) > keep else 0.0
        for val, i in v[:keep]:
            tot[i] += val - nxt
    return {i: round(t / draws, 1) for i, t in tot.items()}


def keeper_loss(kc: dict | None, pid: str) -> float:
    """Keeper value lost by dropping or trading `pid`, for the waiver and trade views: keeper_losses on
    the keeper context's rows (league_context: my rows, worked out once per context). Replaces
    max(0, value) over the next keeper (waivers.keeper_loss), which gave every player below his
    pick on the mean the same 0, whatever his chance to beat it."""
    if not kc:
        return 0.0
    if "_losses" not in kc:
        kc["_losses"] = keeper_losses(kc.get("rows") or [], kc.get("keep") or 2)
    return kc["_losses"].get(pid, 0.0)


def is_possible_keeper(kc: dict | None, pid: str) -> bool:
    """True when `pid` is one of the keeper context's possible keepers (possible()): never a drop
    candidate (owner, 4 Dec 2026). kc: league_context(...) (waivers.keeper_context passes it through)."""
    return any(x["id"] == pid and x.get("possible") for x in (kc or {}).get("rows") or [])


def option_facts(kc: dict | None, pid: str) -> dict | None:
    """{"round", "p_worth", "option", "possible", "loss"} for one of my players (a drop row's keeper
    dict), or None when he has no keeper row."""
    x = next((r for r in (kc or {}).get("rows") or [] if r["id"] == pid), None)
    if x is None or x.get("p_worth") is None:
        return None
    return {"round": x.get("keep_round"), "p_worth": x["p_worth"], "option": x["option"],
            "possible": bool(x.get("possible")), "loss": keeper_loss(kc, pid)}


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


def set_prospect_inputs(draft: dict | None, team_off: dict | None, team_games: dict | None = None) -> None:
    """draft: {Sleeper id: (draft year, overall pick)}; team_off: {nflverse team: points a game
    this season minus the league average}; team_games: {nflverse team: games with published stats this
    season} (team_games(); prospect_features scales games played to a full season by it)."""
    _PROSPECT.clear()
    _PROSPECT.update({"draft": draft or {}, "team_off": team_off or {}, "team_games": team_games or {}})


_LOAD = object()


def set_prospect_usage(hist, id_map: dict, season: int, dynasty=_LOAD) -> None:
    """Opportunity shares this season for the young players in the draft inputs (Sleeper id ->
    opportunity_share), from own_model.History and the Sleeper -> gsis id map; and today's dynasty
    ranks (load_dynasty from the build's cache unless given; None = unknown, the fill)."""
    use = {}
    for pid, (yr, _ovr) in (_PROSPECT.get("draft") or {}).items():
        if yr is not None and season - yr in (0, 1) and id_map.get(pid):
            use[pid] = opportunity_share(hist, id_map[pid], season)
    _PROSPECT["usage"] = use
    if dynasty is _LOAD:
        try:
            dynasty = load_dynasty()
        except (OSError, ValueError, KeyError):
            dynasty = None
    _PROSPECT["dynasty"] = dynasty


def set_prospect_offseason(hist, id_map: dict, season: int, next_team: dict, drafted: dict) -> None:
    """Off-season (next season's rosters and rookie class known): offseason_inputs for the young
    players in the draft inputs. Until this is called the model reads the fill (training mean)."""
    opps = team_opportunities(hist, season)
    out = {}
    for pid, (yr, _ovr) in (_PROSPECT.get("draft") or {}).items():
        g = id_map.get(pid)
        if yr is None or season - yr not in (0, 1) or not g:
            continue
        gm = [x for k, x in (hist.games.get(g) or []) if k[0] == season]
        if gm:
            out[pid] = offseason_inputs(opps, g, gm[-1]["team"], gm[-1]["pos"], next_team, drafted)
    _PROSPECT["offseason"] = out


def prospect_extra(pid: str, pos: str) -> dict:
    """The PROSPECT_EXTRA inputs the build knows for a player (dynasty rank, off-season context)."""
    d = _PROSPECT.get("dynasty")
    r = (d or {}).get("ranks", {}).get(pos)
    out = dynasty_features(r.get(pid), pos) if r else dynasty_features(None, pos, False)   # no page: the fill
    out.update((_PROSPECT.get("offseason") or {}).get(pid) or {})
    return out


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


def team_games(games_csv: Path, season: int, through_week: int) -> dict:
    """{nflverse team: regular-season games with a final score in weeks 1..through_week} (byes count no game),
    from nflverse's games.csv: the denominator that puts games played so far on a full season's count."""
    import csv
    from sources import nflverse_team
    out: dict = {}
    if not games_csv.exists():
        return {}
    with games_csv.open(newline="") as fh:
        for r in csv.DictReader(fh):
            if (r.get("game_type") != "REG" or str(r.get("season")) != str(season)
                    or r.get("home_score") in (None, "", "NA") or int(r.get("week") or 99) > through_week):
                continue
            for t in (r["home_team"], r["away_team"]):
                out[nflverse_team(t)] = out.get(nflverse_team(t), 0) + 1
    return out


def team_offense(games_csv: Path, season: int) -> dict:
    """{team: points a game minus the league average} this season."""
    tp = team_ppg(games_csv).get(season) or {}
    if not tp:
        return {}
    avg = sum(tp.values()) / len(tp)
    return {t: v - avg for t, v in tp.items()}


# ---------------------------------------------------------------------------
# Season rollover (audit, Dec 2026; reports/keeper_audit.md). Sleeper links a renewed league only
# backwards (previous_league_id), so a build on config.json's league can't see the next season's
# league, where off-season pick trades, roster moves and keepers happen. Until the build reads it,
# the page says so.
# ---------------------------------------------------------------------------
def successor_league(f, league: dict, user_id: str | None, max_age: float = 86400) -> dict | None:
    """The next season's Sleeper league renewed from `league` (its previous_league_id is this
    league's id), from the user's leagues for season + 1 (/user/{id}/leagues/nfl/{season}, cached
    a day), or None: not renewed yet, the season not complete, or no user. f: sources.Fetcher."""
    if not user_id or league.get("status") != "complete":
        return None
    nxt = int(league["season"]) + 1
    for lg in f.sleeper_cached(f"/user/{user_id}/leagues/nfl/{nxt}", max_age) or []:
        if str(lg.get("previous_league_id")) == str(league.get("league_id")):
            return lg
    return None


def rollover_warning(league: dict, nxt: dict | None) -> str | None:
    """The page's warning while the build reads a finished league whose renewal exists."""
    if not nxt:
        return None
    s = int(league["season"])
    return (f"Sleeper has opened the {s + 1} league. This board still reads the {s} league, so pick trades, "
            f"roster moves and keepers made in the {s + 1} league aren't counted yet: keeper verdicts, "
            f"Get a pick and the Draft board may be out of date. Check Sleeper before you trade or keep.")


# ---------------------------------------------------------------------------
# The board block
# ---------------------------------------------------------------------------
def carry_team_games(sp: dict) -> float | None:
    """His team's games with published stats (set_prospect_inputs), for the derived carryover: no team reads the
    most any team has played; None when the build hasn't set them. Only read with DERIVED_CARRY on."""
    if not DERIVED_CARRY:
        return None
    tg = {k: v for k, v in (_PROSPECT.get("team_games") or {}).items() if isinstance(v, (int, float))}
    if not tg:
        return None
    from sources import nflverse_team
    return tg.get(nflverse_team(sp.get("team"))) or max(tg.values())


def player_value(pid: str, pos: str, sp: dict, pts: dict | None, cost: int | None, season: int, teams: int,
                 params: dict) -> dict:
    ppg, games = (pts or {}).get("ppg", 0.0), (pts or {}).get("games", 0)
    age = age_next(sp, season + 1)
    proj, sd = project(pos, ppg, games, age, params, team_games=carry_team_games(sp), served=True)
    basis = None
    yr, ovr = (_PROSPECT.get("draft") or {}).get(pid, (None, None))
    if pos in PROSPECT_POS and yr is not None and season - yr in (0, 1):
        from sources import nflverse_team
        toff = (_PROSPECT.get("team_off") or {}).get(nflverse_team(sp.get("team")))
        tg = (_PROSPECT.get("team_games") or {}).get(nflverse_team(sp.get("team")))
        pp = prospect_project(pos, prospect_features(ppg, games, (pts or {}).get("last4"), ovr, season == yr, toff,
                                                     (_PROSPECT.get("usage") or {}).get(pid),
                                                     prospect_extra(pid, pos), team_games=tg), params)
        if pp is not None:
            proj, sd = pp
            bits = ["rookie" if season == yr else "second season", f"pick {ovr}" if ovr else "undrafted"]
            if toff is not None and abs(toff) >= 1:
                bits.append(f"{sp.get('team') or 'his team'} scores {toff:+.1f} a game vs average")
            dr = ((_PROSPECT.get("dynasty") or {}).get("ranks") or {}).get(pos, {}).get(pid)
            if dr and "dyn_l" in PROSPECT_EXTRA.get(pos, []):
                bits.append(f"dynasty {pos}{dr}")
            basis = "Prospect model (" + ", ".join(bits) + ")"
    repl = (params.get("replacement") or {}).get(pos, 0.0)
    proj = kproj(pos, proj, repl)
    par = expected_par(proj - repl, sd)
    out = {"proj_pts": round(proj, 1), "par": round(par, 1), "ppg": round(ppg, 1), "games": games,
           "age": round(age, 1) if age else None, "proj_par": round(proj - repl, 1), "sd_proj": round(sd, 1),
           **({"basis": basis} if basis else {})}
    if cost is None:
        return {**out, "value": None, "sd": None, "pick": None, "pick_value": None}
    pick = (cost - 1) * teams + (teams + 1) / 2
    v, lo, hi = pick_value(pick, params)
    band_sd = (hi - lo) / 3.92
    # value/sd: the mean surplus (the verdict's number). option/p_worth: what keeping him is worth
    # now and his chance to beat the pick (option_value on the margin, before the floor).
    return {**out, "pick": pick, "pick_value": round(v, 1), "value": round(par - v, 1),
            "sd": round(math.sqrt(sd ** 2 + band_sd ** 2), 1), **option_fields(proj - repl - v, sd)}


def player_row(pid: str, roster_id: int | None, sp: dict, picks: list[dict], transactions: list[dict],
               season_pts: dict, season: int, teams: int, params: dict, kept: dict | None = None,
               owned: dict | None = None) -> dict | None:
    """One player's keeper status and value next season on `roster_id` (None: a free agent, whose
    draft round stands whoever picks him up). The one row every view reads: a roster's players
    (player_rows) and a free agent on the waiver list (pickup). None for a position nobody keeps
    a value for."""
    pos = sp.get("position") or ("DEF" if pid.isalpha() else None)
    if pos not in POSITIONS:
        return None
    st = keep_status(pid, roster_id, picks, transactions, season, kept, owned, pos)
    v = player_value(pid, pos, sp, season_pts.get(pid), st["round"] if st["keepable"] else None,
                     season, teams, params)
    if st.get("needs_pick"):
        v["needs_pick"] = st["needs_pick"]
    value_at = {}
    if st["keepable"]:
        for r in (st["round"] - 1, st["round"] + 1):
            if r >= 1:
                value_at[r] = round(v["par"] - round_value(r, teams, params), 1)
    elif st["round"] is not None and pos not in NO_KEEP:   # a traded pick or the limit: price his round anyway
        v.update(option_fields(v["proj_par"] - round_value(st["round"], teams, params), v["sd_proj"]))
    from display import def_name
    name = def_name(sp, pid) if pos == "DEF" else sp.get("full_name") or " ".join(x for x in (sp.get("first_name"), sp.get("last_name")) if x) or pid
    return {"id": pid, "name": name, "pos": pos, "team": sp.get("team"),
            "cost_round": st["round"] if st["keepable"] else None, "cost_why": st["why"],
            "keep_round": st["round"], "keepable": st["keepable"], **v,
            **({"value_at": value_at} if value_at else {}),
            "possible": possible({"pos": pos, "keep_round": st["round"], "keepable": st["keepable"],
                                  "needs_pick": st.get("needs_pick"), "p_worth": v.get("p_worth")})}


def player_rows(season: int, roster: dict, picks: list[dict], transactions: list[dict], season_pts: dict,
                sleeper_players: dict, params: dict, teams: int, kept: dict | None = None,
                owned: dict | None = None, dynasty: dict | None = None) -> list[dict]:
    """Every player on one roster with his keeper status and value next season."""
    rows = []
    for pid in (roster.get("players") or []):
        x = player_row(pid, roster["roster_id"], sleeper_players.get(pid) or {}, picks, transactions, season_pts,
                       season, teams, params, kept, owned)
        if x is not None:
            rows.append({**x, **({"dynasty": dynasty[pid]} if dynasty and pid in dynasty else {})})
    rows.sort(key=lambda x: -(x["value"] if x["value"] is not None else -1e9))
    return rows


def pickup(pid: str, sp: dict, my_rows: list[dict], owned: dict | None, picks: list[dict],
           transactions: list[dict], season_pts: dict, season: int, teams: int, params: dict,
           kept: dict | None = None, keep: int = 2) -> dict | None:
    """A free agent's keeper facts for the team that would add him (owner, 2 Dec 2026: "Get him
    and maybe keep for a 10th next year?"): player_row, the row a rostered player gets.
      round:      the round he keeps at by the league rule (None: a first-rounder, K, DEF);
      value:      his points over that round's pick (None when no round); shown, never added;
      keepable:   the rule allows it and the team holds that round's pick;
      needs_pick: the round to trade back for, when that is all that stops it;
      gain:       what adding him adds to the team's best keepers (best_keepers with him less
                  without him): 0 unless he beats its last keeper or fills an empty spot on a
                  pick it holds. The bid counts this, nothing else.
    my_rows: that team's player_rows; owned: its {round: picks held} next season."""
    row = player_row(pid, None, sp, picks, transactions, season_pts, season, teams, params, kept, owned)
    if row is None:
        return None
    rnd, value, gain = row["keep_round"], row["value"], 0.0
    if row["keepable"]:
        gain = max(best_keepers(my_rows + [row], owned, keep)[1] - best_keepers(my_rows, owned, keep)[1], 0.0)
    elif rnd is not None:      # the limit or a traded pick stops him: still say what the round is worth
        value = round(row["par"] - round_value(rnd, teams, params), 1)
    return {"round": rnd, "value": value, "keepable": row["keepable"], "needs_pick": row.get("needs_pick"),
            "why": row["cost_why"], "gain": round(gain, 1), **({"basis": row["basis"]} if row.get("basis") else {}),
            "p_worth": row.get("p_worth"), "option": row.get("option"), "possible": row["possible"]}


def league_rows(cache: dict, season: int, rosters: list[dict], picks: list[dict], transactions: list[dict],
                season_pts: dict, sleeper_players: dict, params: dict, teams: int, keep: int = 2,
                kept: dict | None = None, owned_all: dict | None = None) -> dict:
    """Every team's player_rows and keeper count, worked out once a build into `cache` (the dict
    on the build's shared Ctx) and read by the keeper block, the waiver bids and each team's board."""
    if "rows" not in cache:
        cache["rows"] = {r["roster_id"]: player_rows(season, r, picks, transactions, season_pts, sleeper_players,
                                                     params, teams, kept,
                                                     owned_all.get(r["roster_id"]) if owned_all else None)
                         for r in rosters}
        cache["table"] = {rid: team_keepers(rows, owned_all.get(rid) if owned_all else None, keep)
                          for rid, rows in cache["rows"].items()}
    return cache


def league_args(inp) -> dict:
    """The league facts keepers_block and league_context take from a build's inputs (model.Inputs):
    who was kept in which season, the traded picks and next season's draft rounds."""
    ti = inp.trade_inputs or {}
    return {"kept": kept_by_season({y: s_["picks"] for y, s_ in (ti.get("seasons") or {}).items()}) or None,
            "traded_picks": ti.get("traded_picks"), "rounds": ti.get("rounds")}


def league_context(inp, cache: dict, keep: int = 2) -> dict | None:
    """What a view outside the keeper block needs to value a keeper the way the block does: the
    params, the team count, the kept seasons, my rows (the shared cache's) and my picks."""
    ki = inp.keeper_inputs
    params = load_params()
    if not ki or not inp.rosters or not params.get("carryover") or not params.get("pick_curve"):
        return None
    a = league_args(inp)
    teams = (params.get("rule") or {}).get("teams") or len(inp.rosters) or 12
    kept = a["kept"] if a["kept"] is not None else kept_by_season({inp.season: ki.get("picks") or []})
    owned_all = (picks_owned([r["roster_id"] for r in inp.rosters], inp.season + 1, a["traded_picks"], a["rounds"])
                 if a["traded_picks"] is not None and a["rounds"] else None)
    tx = (inp.waiver or {}).get("transactions", [])
    league_rows(cache, inp.season, inp.rosters, ki.get("picks") or [], tx, ki["season_points"], inp.sleeper_players,
                params, teams, keep, kept, owned_all)
    return {"params": params, "teams": teams, "kept": kept, "keep": keep, "picks": ki.get("picks") or [],
            "transactions": tx, "season_points": ki["season_points"], "season": inp.season,
            "rows": cache["rows"].get(inp.roster_id) or [],
            "owned": owned_all.get(inp.roster_id) if owned_all else None}


# ---------------------------------------------------------------------------
# Gamble on (owner, 4 Dec 2026: "if not many keepers are viable, there can also be a gamble on list.
# This is where my gamble a 10th on Douglas comes from. Little hit in late rounds"). A long-shot list,
# always built: open when I have fewer possible keepers than keeper spots, folded under the candidates
# at that many or more (gamble_open). Late-round keeps (round FA_ROUND or later: a 7th, the undrafted
# price, and below), on my roster or free, ranked by the option on the margin (option_value, the
# candidates' own math). Display only: it changes no verdict, bid or drop.
# ---------------------------------------------------------------------------
GAMBLE_MIN_ROUND = FA_ROUND
GAMBLE_MAX = 8
GAMBLE_POS = ("QB", "RB", "WR", "TE")


def gamble_odds(p: float | None, rnd: int | None) -> str:
    """"about 6% to beat a 10th-round pick": a gamble line's honest odds (p_worth, rounded)."""
    if p is None or rnd is None:
        return ""
    pc = round(100 * p)
    pc_txt = "under 1%" if pc < 1 else f"about {pc}%"
    o = ordinal(rnd)
    return f"{pc_txt} to beat {article(o)} {o}-round pick"


def gamble_list(mine: list[dict], free_agents: list[dict] | None, keep: int = 2,
                n: int = GAMBLE_MAX) -> list[dict]:
    """The gamble-on list, always built (the page opens it when gamble_open(), else folds it).
    mine: my keeper rows; free_agents: free agents' rows for my team
    (player_row with roster None, as pickup). A row qualifies when it is keepable on a pick I hold
    (not blocked by the two-season limit, a traded pick or a first round), not K/DEF, keeps at round
    GAMBLE_MIN_ROUND or later, and, on my roster, is not already a possible keeper (those are the
    candidates; a free agent who is one stays: nothing else lists him).
    Ranked by option (then p_worth, then name); at most n rows."""
    out = []
    for src, rows in (("mine", mine), ("fa", free_agents or [])):
        for x in rows:
            rnd = x.get("keep_round")
            if (x.get("pos") not in GAMBLE_POS or not x.get("keepable") or rnd is None or rnd < GAMBLE_MIN_ROUND
                    or (src == "mine" and x.get("possible")) or x.get("option") is None):
                continue
            out.append({"id": x["id"], "name": x["name"], "pos": x["pos"], "team": x.get("team"), "src": src,
                        "round": rnd, "option": x["option"], "p_worth": x.get("p_worth"),
                        "margin": x.get("margin"), "proj_pts": x.get("proj_pts"), "pick_value": x.get("pick_value"),
                        "ppg": x.get("ppg"), "games": x.get("games"), "why": x.get("cost_why"),
                        **({"basis": x["basis"]} if x.get("basis") else {}),
                        "odds": gamble_odds(x.get("p_worth"), rnd)})
    out.sort(key=lambda r: (-(r["option"] or 0.0), -(r["p_worth"] or 0.0), r["name"]))
    return out[:n]


def gamble_open(mine: list[dict], keep: int = 2) -> bool:
    """True when fewer than `keep` of my rows are possible keepers (needs-a-pick ones count): the
    gamble list opens; otherwise it sits folded under the candidates."""
    return sum(1 for x in mine if x.get("possible")) < keep


def free_agent_pool(rosters: list[dict], sleeper_players: dict, season_pts: dict, season: int) -> list[str]:
    """Free agents worth a keeper look: not on any roster (players, reserve, taxi), a skill position or
    QB, on an NFL team, and with a game this season or drafted this year (a rookie). Sorted ids."""
    rostered = {pid for r in rosters for k in ("players", "reserve", "taxi") for pid in (r.get(k) or [])}
    draft = _PROSPECT.get("draft") or {}
    out = []
    for pid, sp in (sleeper_players or {}).items():
        if pid in rostered or (sp or {}).get("position") not in GAMBLE_POS or not sp.get("team"):
            continue
        if (season_pts.get(pid) or {}).get("games") or (draft.get(pid) or (None,))[0] == season:
            out.append(pid)
    return sorted(out)


def free_agent_rows(cache: dict, rosters: list[dict], picks: list[dict], transactions: list[dict],
                    season_pts: dict, sleeper_players: dict, season: int, teams: int, params: dict,
                    kept: dict | None, owned: dict | None, min_round: int = GAMBLE_MIN_ROUND) -> list[dict]:
    """Free agents' keeper rows for a team holding `owned` (player_row with roster None: the row
    pickup reads), keeping at round `min_round` or later (the gamble list's 7th; the keeper
    stashes take every round, min_round 1). Worked out once a build per set of picks held and
    min_round, in `cache` (the shared one)."""
    key = (min_round, tuple(sorted((owned or {}).items())) if owned is not None else None)
    store = cache.setdefault("fa_rows", {})
    if key not in store:
        if "fa_pool" not in cache:
            cache["fa_pool"] = free_agent_pool(rosters, sleeper_players, season_pts, season)
        rows = []
        for pid in cache["fa_pool"]:
            x = player_row(pid, None, sleeper_players.get(pid) or {}, picks, transactions, season_pts, season,
                           teams, params, kept, owned)
            if x is not None and x.get("keep_round") is not None and x["keep_round"] >= min_round:
                rows.append(x)
        store[key] = rows
    return store[key]


# ---------------------------------------------------------------------------
# Keeper stashes (owner, 7 Dec 2026: "It's not a lot of weeks left of waivers, and maybe it is worth
# it to get someone on waivers that could be kept for 7th round in next year's draft"). Free agents
# at every round (a 7th undrafted, a drafted one his own round less one), valued for MY keepers the
# way a drop's keeper loss is (keeper_losses: next August I keep the best `keep` whose surplus is
# above 0), net of the bench player he would replace. Ranked by his own option (option_value on
# the margin: the chance and size of beating the pick he costs). He qualifies when he adds at
# least STASH_MIN_ADD to my keepers net of that drop, and either
#   "contender": he is one of my best `keep` with a surplus over 0 in CONTENDER_P of the draws or
#                more, i.e. he could beat my second keeper (or fill an empty spot); or
#   "cheap":     he keeps at round FA_ROUND or later, a late pick that costs little.
# Display, plus one suggestion at most (waivers.price_stashes); it changes no bid, drop or verdict.
# ---------------------------------------------------------------------------
STASH_MAX = 5              # rows on the page
STASH_MIN_ADD = 0.5        # season points of keeper value he must add, net of the drop
STASH_SUGGEST_ADD = 3.0    # ... and for a suggestion (with no cost to this season's playoff odds)
# A carryover row (no `basis`) needs CARRY_MIN_GAMES games before it is suggested as a stash
# (waivers.price_stashes); the prospect model (a row with `basis`) is fitted on any games.


def stash_odds(mine: list[dict], row: dict, keep: int = 2, drop_id: str | None = None,
               draws: int = 2000, seed: int = 0) -> dict:
    """What adding `row` (a free agent's keeper row) does to my keepers next August, as the option
    keeper_losses prices: V_i ~ N(margin_i, sd_proj_i), the best `keep` above 0 are kept.
      adds:  E[best keep, my rows less drop_id plus him] - E[best keep, my rows], common draws;
      p_in:  the share of draws where he is one of those kept (with a surplus over 0)."""
    import random

    def cand_ok(x):
        return (x.get("margin") is not None and x.get("sd_proj") is not None and x.get("pos") not in NO_KEEP
                and (x.get("keepable") or x.get("needs_pick")))
    if not cand_ok(row) or row.get("keep_round") is None:
        return {"adds": 0.0, "p_in": 0.0}
    base = sorted(((x["id"], x["margin"], x["sd_proj"]) for x in mine if cand_ok(x) and x["id"] != row["id"]),
                  key=lambda c: c[0])
    rng = random.Random(seed)
    gain, inside = 0.0, 0
    for _ in range(draws):
        v = {i: max(m + s * rng.gauss(0.0, 1.0), 0.0) for i, m, s in base}
        me = max(row["margin"] + row["sd_proj"] * rng.gauss(0.0, 1.0), 0.0)
        before = sum(sorted(v.values(), reverse=True)[:keep])
        after_vals = sorted([val for i, val in v.items() if i != drop_id] + [me], reverse=True)
        gain += sum(after_vals[:keep]) - before
        if me > 0 and (len(after_vals) <= keep or me > after_vals[keep]):
            inside += 1
    return {"adds": round(gain / draws, 1), "p_in": round(inside / draws, 3)}


def second_keeper(mine: list[dict], owned: dict | None, keep: int = 2) -> dict | None:
    """My last likely keeper (best_pair on the mean): the one a stash has to beat. None when I keep
    fewer than `keep` (an empty spot)."""
    best = best_pair(mine, owned, keep)
    return best[keep - 1] if len(best) >= keep else None


def stash_list(mine: list[dict], free_agents: list[dict], keep: int = 2, owned: dict | None = None,
               drop_id: str | None = None, exclude=(), n: int | None = None) -> dict:
    """{"rows": the qualifying stashes (at most n, STASH_MAX by default), "qualified": how many
    qualify, "keepers": my likely keepers (names, rounds), "second": the one to beat (None: an empty
    spot)}. A row qualifies when it is QB/RB/WR/TE (never K/DEF), has a keep round (never a
    first-rounder), is keepable on a pick I hold, is not in `exclude` (players I just dropped), and
    passes the contender or cheap test above. Ranked by option, then p_worth, then name."""
    n = STASH_MAX if n is None else n
    best = best_pair(mine, owned, keep)
    sec = best[keep - 1] if len(best) >= keep else None
    out = []
    for x in free_agents or []:
        rnd = x.get("keep_round")
        if (x.get("pos") not in GAMBLE_POS or x.get("pos") in NO_KEEP or rnd is None or not x.get("keepable")
                or x.get("option") is None or x["id"] in exclude or x["option"] < STASH_MIN_ADD):
            continue      # adds can't beat his own option: skip the simulation below the bar
        odds = stash_odds(mine, x, keep, drop_id)
        if odds["adds"] < STASH_MIN_ADD:
            continue
        kind = "contender" if odds["p_in"] >= CONTENDER_P else "cheap" if rnd >= FA_ROUND else None
        if kind is None:
            continue
        out.append({"id": x["id"], "name": x["name"], "pos": x["pos"], "team": x.get("team"), "round": rnd,
                    "option": x["option"], "p_worth": x.get("p_worth"), "margin": x.get("margin"),
                    "proj_pts": x.get("proj_pts"), "pick_value": x.get("pick_value"), "ppg": x.get("ppg"),
                    "games": x.get("games"), "why": x.get("cost_why"), "kind": kind, **odds,
                    **({"basis": x["basis"]} if x.get("basis") else {})})
    out.sort(key=lambda r: (-(r["option"] or 0.0), -(r["p_worth"] or 0.0), r["name"]))
    return {"rows": out[:n], "qualified": len(out),
            "keepers": [{"id": x["id"], "name": x["name"], "round": x.get("cost_round"), "value": x.get("value"),
                         "p_worth": x.get("p_worth")} for x in best],
            "second": sec and {"id": sec["id"], "name": sec["name"], "round": sec.get("cost_round"),
                               "p_worth": sec.get("p_worth")}}


def stash_line(rnd: int, p: float | None) -> str:
    """"7th-round keeper: 12% worth it": a stash row's headline."""
    pc = round(100 * (p or 0.0))
    return f"{ordinal(rnd)}-round keeper: {'under 1' if pc < 1 else pc}% worth it"


GAMBLE_NOTE = ("A long-shot list, not advice to keep: late-round keeps (a 7th or later), mostly unlikely to beat "
               "the pick, but a hit costs little. Open when fewer than {keep} of your players are possible "
               "keepers, folded otherwise. Free agents keep at their draft round less one, or a 7th undrafted; a few games make "
               "a shaky projection.")


def verdict(best: list[dict], rows: list[dict], keep: int = 2, blocked: list[dict] | None = None,
            back: list[dict] | None = None) -> str:
    """One line: whom to keep, or "keep nobody" when no one beats the pick he costs.
    blocked: reacquire rounds that would pay but no team can spare (said first, plainly).
    back: reacquire rounds worth trading for that a team can spare (best gain first): the line then
    says whom to keep with that pick traded back, so it never says "no one else beats his pick" (or
    "keep nobody") beside a "worth it" trade for a keeper's pick."""
    if back and not blocked:
        q = back[0]
        o = ordinal(q["round"])
        nm = {x["id"]: x["name"] for x in rows}
        nm.update({p["id"]: p["name"] for p in q["players"]})
        with_ = " and ".join(nm.get(i, i) for i in q.get("best_with") or q["keep"])
        now = ("Keep nobody on the picks you hold" if not best else
               "Keep " + " and ".join(x["name"] for x in best) + ("" if len(best) == keep else " only"))
        picks = (f"two {q['season']} {o}s" if q.get("picks_needed") == 2 else
                 f"{article(o)} {q['season']} {o}")    # the reacquire text's "Trade for two ..."
        return f"{now}; with {picks} traded back, keep {with_}."
    if blocked:
        q = blocked[0]
        o = ordinal(q["round"])
        who = " and ".join(p["name"] for p in q["players"] if p["id"] in q["keep"]) or q["players"][0]["name"]
        rest = verdict(best, rows, keep)
        rest = "keep nobody." if not best else rest[0].lower() + rest[1:]
        return f"No team can spare {article(o)} {o} for {who}: {rest}"
    if not best:
        top = max((x for x in rows if x.get("value") is not None), key=lambda x: x["value"], default=None)
        return ("Keep nobody: no one beats his pick"
                + (f" (closest: {top['name']} {top['value']:+.0f})" if top else "") + ".")
    names = " and ".join(x["name"] for x in best)
    tail = "" if len(best) == keep else " only; no one else beats his pick"
    return f"Keep {names}{tail}."


UNCHECKED = {"consecutive": "the two-seasons-in-a-row limit", "picks": "traded-away picks"}


def checked_rules(season: int, kept: dict | None, owned_all: dict | None) -> dict:
    """Which league-history rules a build could check: the two-in-a-row limit needs who was kept this
    season AND the season before (the previous league's draft); traded picks need next season's
    picks held. A build whose league history failed to load checks neither."""
    k = kept or {}
    return {"consecutive": season in k and season - 1 in k, "picks": owned_all is not None}


def unchecked_note(checked: dict) -> str:
    """" Not checked: ..." for the verdict when a rule couldn't be checked: the verdict may then name
    a player the league can't let you keep (kept two seasons in a row, or his round's pick traded)."""
    miss = [UNCHECKED[k] for k in ("consecutive", "picks") if not checked.get(k)]
    return ("" if not miss else
            f" Not checked this build: {' or '.join(miss)} (league history didn't load); check before you keep.")


def keepers_block(season: int, rosters: list[dict], picks: list[dict], transactions: list[dict],
                  season_pts: dict, sleeper_players: dict, my_roster_id: int, names: dict | None = None,
                  dynasty: dict | None = None, params: dict | None = None, teams: int | None = None,
                  keep: int = 2, kept: dict | None = None, traded_picks: list | None = None,
                  rounds: int | None = None, pick_trades: list | None = None,
                  cache: dict | None = None) -> dict | None:
    """board["keepers"]: every rostered player's keeper value for next season.

    season: this season. rosters: /league/{id}/rosters. picks: this season's
    /draft/{id}/picks. transactions: this season's /league/{id}/transactions/{w}, all weeks.
    season_pts: season_points(...) for this season so far. dynasty: optional
    {Sleeper id: rank text} shown beside (no weight). kept: kept_by_season(...) for
    this season and the one before (the two-in-a-row limit; None = not checked).
    traded_picks: /league/{id}/traded_picks and rounds: next season's draft rounds
    (a traded-away round can't be used for a keeper; None = not checked).
    pick_trades: the league's past trades (any season), for the price of a pick
    (pick_market; None = the chart's value).
    cache: a dict kept on the build's shared Ctx; every team's rows and keeper count are worked
    out once a build and read from it by each team's board (model.shared)."""
    params = params if params is not None else load_params()
    if not params.get("carryover") or not params.get("pick_curve"):
        return None
    teams = teams or (params.get("rule") or {}).get("teams") or len(rosters) or 12
    names = names or {}
    kept = kept if kept is not None else kept_by_season({season: picks})
    owned_all = (picks_owned([r["roster_id"] for r in rosters], season + 1, traded_picks, rounds)
                 if traded_picks is not None and rounds else None)
    cache = cache if cache is not None else {}
    league_rows(cache, season, rosters, picks, transactions, season_pts, sleeper_players, params, teams, keep,
                kept, owned_all)
    table = cache["table"]
    league = [{"roster_id": r["roster_id"], "team": names.get(r["roster_id"], f"Roster {r['roster_id']}"),
               "me": r["roster_id"] == my_roster_id, **table[r["roster_id"]]} for r in rosters]
    if my_roster_id not in cache["rows"]:
        return None
    mine = [{**x, **({"dynasty": dynasty[x["id"]]} if dynasty and x["id"] in dynasty else {})}
            for x in cache["rows"][my_roster_id]]       # copies: the shared rows stay as built
    my_owned = owned_all.get(my_roster_id) if owned_all else None
    my_best = best_pair(mine, my_owned, keep)
    if not mine:
        return None
    market = pick_market(pick_trades, teams, params) if pick_trades is not None else None
    re_ = reacquire(mine, my_owned, owned_all, my_roster_id, season, teams, params, market, names, keep, table) \
        if my_owned is not None else []
    by_round = {x["round"]: x for x in re_}
    for x in mine:
        rq = by_round.get(x.get("needs_pick"))
        if rq:
            pv = next(p for p in rq["players"] if p["id"] == x["id"])
            x["reacquire"] = {"round": rq["round"], "keeper_value": pv["keeper_value"], "cost": rq["cost"],
                              "pick_value": rq["pick_value"],
                              "worth": rq["worth"] and rq["available"] and x["id"] in rq["keep"],
                              "gain": rq["gain"] if x["id"] in rq["keep"] else None,
                              "holders_text": rq["holders_text"]}
            o = ordinal(rq["round"])
            x["cost_why"] += (f" ({rq['holders_text']}; {article(o)} {o} costs about {rq['cost']:.1f}, "
                              f"keeping him on it is {pv['keeper_value']:+.1f} over the pick"
                              f"{' — worth it' if x['reacquire']['worth'] else ''})")
    blocked = [q for q in re_ if q["worth"] and not q["available"]]
    back = [q for q in re_ if q["worth"] and q["available"]]
    losses = keeper_losses(mine, keep)
    for x in mine:
        if x["id"] in losses:
            x["keeper_loss"] = losses[x["id"]]
    fa = free_agent_rows(cache, rosters, picks, transactions, season_pts, sleeper_players, season, teams,
                         params, kept, my_owned)
    gamble = gamble_list(mine, fa, keep)
    checked = checked_rules(season, kept, owned_all)
    return {**({"gamble": gamble, "gamble_open": gamble_open(mine, keep),
                "gamble_note": GAMBLE_NOTE.format(keep=keep)} if gamble else {}),
            "season": season + 1, "possible": [x["id"] for x in mine if x.get("possible")],
            "possible_p": possible_cut(), "verdict": verdict(my_best, mine, keep, blocked, back) + unchecked_note(checked),
            "reacquire": re_,
            "surplus": league_surplus(league, keep), "pick_market": market, "rule": RULE_TEXT, "rules": RULES, "keep": keep, "mine": mine,
            "best": [x["id"] for x in my_best], "league": league, "fitted": params.get("fitted"),
            "checked": checked}
