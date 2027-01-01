"""Trades tab: our trade value chart, keeper-aware trade offers and past trades
(standard library only at runtime).

One currency: projected fantasy points over a waiver pickup, as counted on the
Waivers tab (rest of season, playoff Weeks 15-17 at 1.5x).

    value to a team = c_team x (its best-lineup points, rest of season)
                    + delta  x (next season: its picks + its best two keepers)
                    + c_team x faab_per_dollar x FAAB

- Rest of season: every player's weekly projection from ONE function
  (ros_weekly: Ctx.ros_live, the function behind every card on the board, then
  return timelines, then the shared no-timeline injury rule), the same for my
  roster, every other roster and the free agents behind replacement level, so
  a player has one value whichever team's board is built. A team's points =
  its best legal lineup each remaining week from its roster, with a waiver
  pickup (the second-best free agent at the
  position) filling any hole. So need is built in: a third QB adds nothing, a
  TE-less team gains a lot from a TE. Games that kick off before a trade could
  clear Sleeper's review stay with the old team.
- c_team (contention): how much a point a week moves that team's title odds,
  from the league simulation (league_sim.py), relative to the league average
  (bounded 0.1-3). A 2-9 team barely cares about rest-of-season points.
- delta: a Weeks 1-14 point next season in today's points, from the same
  simulation run on a fresh season of equal teams (title odds per point next
  season / title odds per point now, league average).
- Next season: keepers.py's carryover projection, points above replacement,
  minus the value of the pick he costs; only keepable players (two seasons in a
  row at most, a pick held in that round), only a team's best two, plus the
  value of every pick it holds (keepers.pick_value, middle of the round).
- FAAB: what a dollar has bought on waivers lately (this week's targets'
  rest-of-season gain over the likely winning bid).

Chart value = the average gain to the other 11 teams' lineups (c = 1) plus
delta x keeper value. Offers: packages of 1-3 players a side, optionally a
pick each way or FAAB, both rosters legal, ranked by my gain while the other
side loses no more than TOL_MIN points or TOL_PCT of what they give.

    trades.gather_inputs(fetcher, league_id, season)   # in build_board.gather
    trades.trades_block(inp, ctx, players, km, dm, board, trade_inputs)  # in model.build_board
"""
from __future__ import annotations

import itertools
import json
import math
import os
import statistics
from datetime import datetime, timedelta, timezone
from pathlib import Path

import gameclock as GC
import keepers as KP
import lineup as LU
import playoff_weight
import team_weight
import status as AV
from weekkeys import wk_get, wk_items

ROOT = Path(__file__).resolve().parent.parent
REPORT_PATH = ROOT / "reports" / "trades.json"
HISTORY_NAME = "trade_values_history.json"
PLAYOFF_WEEKS = (15, 16, 17)
PLAYOFF_WEIGHT = playoff_weight.flat()         # 1.5; the same flat form as model.ros (Stage 9)
LAST_WEEK = 17
TRADE_POS = ("QB", "RB", "WR", "TE")          # K/DEF are streamed, not traded
TOL_MIN = 3.0          # the other side may lose at most this many points ...
TOL_PCT = 0.05         # ... or this share of what they give, whichever is larger
CHART_MIN = 5.0        # ... and on the neutral chart at most this many points ...
CHART_PCT = 0.25       # ... or this share of what they give
EVEN_MIN = 3.0         # "even" when the two gains are within this ...
EVEN_PCT = 0.15        # ... or this share of the larger gain
C_MIN, C_MAX = 0.3, 3.0  # contention bounds: even a team out of the race plays its season out
MY_POOL, THEIR_POOL = 12, 8   # candidate players a side (by chart value)
MAX_PLAYERS = 5        # players in one offer, both sides together
BALANCE_TOP = 30       # packages tried with picks / FAAB added
SIZE_PENALTY = 0.5     # ranking only: points per item beyond a 1-for-1
BOOST = 10.0           # points a week added to one team to measure its title sensitivity
SIM_N = 3000
FAAB_STEP = 5
MAX_SIDE = 3
LATE_HOURS = GC.GAME_LENGTH.total_seconds() / 3600   # a game is over this long after kickoff (gameclock)
DEFAULT_TARGETS: tuple = ()   # no fixed target: config.json "trade_targets" (optional) adds a watch list


# ---------------------------------------------------------------------------
# Sleeper inputs (network; called from build_board.gather)
# ---------------------------------------------------------------------------
def gather_inputs(f, league_id: str, season: int) -> dict:
    """Everything the tab needs from Sleeper beyond the board's own inputs:
    every season's draft picks (is_keeper), trades, users and rosters back
    through previous_league_id, next season's traded picks and draft rounds.
    Past seasons are cached for 30 days."""
    out = {"seasons": {}, "traded_picks": [], "rounds": None}
    lid = league_id
    while lid and lid != "0":
        cur = lid == league_id
        age = 3600 if cur else 30 * 86400
        info = f.sleeper_cached(f"/league/{lid}", age)
        yr = int(info["season"])
        did = info.get("draft_id")
        picks = f.sleeper_cached(f"/draft/{did}/picks", 7 * 86400 if cur else 30 * 86400) if did else []
        draft = f.sleeper_cached(f"/draft/{did}", 7 * 86400 if cur else 30 * 86400) if did else {}
        trades = []
        for w in range(1, 19):
            tx = f.sleeper_cached(f"/league/{lid}/transactions/{w}", age)
            trades += [t for t in tx if t.get("type") == "trade" and t.get("status") == "complete"]
        users = f.sleeper_cached(f"/league/{lid}/users", age)
        rosters = f.sleeper_cached(f"/league/{lid}/rosters", age)
        out["seasons"][yr] = {"league_id": lid, "picks": picks, "trades": trades,
                              "rounds": int((draft.get("settings") or {}).get("rounds") or 0) or None,
                              "names": roster_names(rosters, users), "settings": info.get("settings") or {}}
        if cur:
            out["traded_picks"] = f.sleeper(f"/league/{lid}/traded_picks")
            out["rounds"] = out["seasons"][yr]["rounds"]
        lid = info.get("previous_league_id")
    return out


def roster_names(rosters: list[dict], users: list[dict]) -> dict:
    by = {u["user_id"]: u for u in users or []}
    out = {}
    for r in rosters or []:
        u = by.get(r.get("owner_id")) or {}
        out[r["roster_id"]] = (u.get("metadata") or {}).get("team_name") or u.get("display_name") or f"Roster {r['roster_id']}"
    return out


# ---------------------------------------------------------------------------
# Lineups
# ---------------------------------------------------------------------------
def week_weight(w: int) -> float:
    """1.0 every week (team_weight "flat", owner 23 Dec 2026); "today": playoff weeks rule 8's 1.5."""
    return team_weight.flat_weight() if w in PLAYOFF_WEEKS else 1.0


def lineup_points(cands: list[tuple[str, float]], slots: list[str], repl: dict, floors=None) -> float:
    """Best lineup's points from (pos, points) candidates; any slot can take a
    waiver pickup at replacement level instead (lineup.py: the league's one lineup rule).
    floors: LU.slot_floors(slots, repl), when the caller keeps it."""
    good = [c for c in cands if c[1] is not None and c[1] > 0]
    return LU.best_total(slots, [c[0] for c in good], [c[1] for c in good], repl, floors)


class League:
    """Plain-data view of the league for valuing trades (no Ctx needed, so it
    can be built from synthetic data in tests).

    u = {"week", "weeks": [w...], "slots": [starting slots, K/DEF left out],
         "active_max", "ir_max", "teams": 12, "rounds", "my_roster",
         "players": {pid: {"name","pos","team","weekly": {w: pts|None},
                           "locked": bool (current week's game kicks off before a trade clears),
                           "ir_ok": bool, "keep_round", "keepable", "keep_why", "par"}},
         "rosters": {rid: {"name","players": [...], "reserve": [...], "faab", "picks": {round: n}}},
         "repl": {pos: points a week}, "c": {rid: contention}, "delta", "faab_per_dollar",
         "pick_value": {round: next-season points}}"""

    def __init__(self, u: dict):
        self.u = u
        self.P = u["players"]
        for x in self.P.values():   # JSON round trips turn int keys into strings
            if isinstance(x.get("weekly"), dict) and any(isinstance(w, str) for w in x["weekly"]):
                x["weekly"] = dict(wk_items(x["weekly"]))
        self.R = {int(k): v for k, v in u["rosters"].items()}
        for r in self.R.values():
            r["picks"] = {int(k): v for k, v in (r.get("picks") or {}).items()}
        self.weeks = list(u["weeks"])
        self.cur = u["week"]
        self.slots = u["slots"]
        self.repl = u["repl"]
        self.floors = LU.slot_floors(self.slots, self.repl)
        self.delta = u["delta"]
        self.c = {int(k): v for k, v in u["c"].items()}
        self.pv = {int(k): v for k, v in u["pick_value"].items()}
        self._lu: dict = {}
        self._ns: dict = {}

    # ---- rest of season -------------------------------------------------
    def lineup_value(self, rid: int, roster: frozenset, current: frozenset | None = None) -> float:
        """Weighted best-lineup points over the remaining weeks. `current`: the
        roster that counts for the current week (locked players stay put)."""
        key = (roster, current)
        if key in self._lu:
            return self._lu[key]
        total = 0.0
        for w in self.weeks:
            ros = current if (w == self.cur and current is not None) else roster
            cands = [(self.P[p]["pos"], (self.P[p]["weekly"].get(w) if isinstance(self.P[p]["weekly"], dict) else None))
                     for p in ros if p in self.P and self.P[p]["pos"] in TRADE_POS]
            total += week_weight(w) * lineup_points(cands, self.slots, self.repl, self.floors)
        self._lu[key] = total
        return total

    def _kc(self, pid: str) -> dict | None:
        """His keeper row if keeping him could ever beat the pick he costs."""
        if not hasattr(self, "_kcs"):
            self._kcs = {}
        if pid in self._kcs:
            return self._kcs[pid]
        x = self.P.get(pid)
        row = None
        if x and x.get("keepable") and x.get("keep_round"):
            r = x["keep_round"]
            row = {"id": pid, "round": r, "value": x["par"] - self.pv.get(r, 0.0),
                   "value_at": {k: x["par"] - self.pv.get(k, 0.0) for k in (r - 1, r + 1) if k in self.pv}}
            if max([row["value"]] + list(row["value_at"].values())) <= 0:
                row = None
        self._kcs[pid] = row
        return row

    def _best(self, roster, owned: dict) -> tuple[list[dict], float]:
        rows = [k for k in (self._kc(p) for p in roster) if k]
        best = KP.best_pair(rows, owned)
        used: dict = {}
        keep_v = 0.0
        for x in best:
            rnd = x["round"]
            if used.get(rnd, 0) >= owned.get(rnd, 0):
                rnd = min((r for r in owned if abs(r - rnd) == 1 and used.get(r, 0) < owned[r]), default=rnd)
            used[rnd] = used.get(rnd, 0) + 1
            keep_v += x["value_at"].get(rnd, x["value"]) if rnd != x["round"] else x["value"]
        return best, keep_v

    def next_value(self, roster: frozenset, picks: tuple) -> float:
        """Picks held (middle-of-round value) + best two keepers given the picks."""
        cands = frozenset(p for p in roster if self._kc(p))
        key = (cands, picks)
        if key in self._ns:
            return self._ns[key]
        owned = dict(picks)
        _, keep_v = self._best(cands, owned)
        v = sum(self.pv.get(r, 0.0) * n for r, n in owned.items()) + keep_v
        self._ns[key] = v
        return v

    def keepers_of(self, roster, picks: dict) -> list[str]:
        return [x["id"] for x in self._best(roster, dict(picks))[0]]

    # ---- a team's whole value -------------------------------------------
    def team_value(self, rid: int, roster: frozenset, picks: tuple, faab: float,
                   current: frozenset | None = None) -> tuple[float, float]:
        c = self.c.get(rid, 1.0)
        ros = c * (self.lineup_value(rid, roster, current) + self.u["faab_per_dollar"] * faab)
        return ros, self.delta * self.next_value(roster, picks)

    # ---- legality ------------------------------------------------------
    def settle(self, rid: int, roster: set, reserve: set, received: list[str], picks: tuple, faab: float,
               current: frozenset | None):
        """Fit the roster after a trade: received players go to an empty IR slot
        if eligible, otherwise to the bench; extra players are dropped (the ones
        whose loss costs the team least; never one whose game has started).
        Returns (roster, reserve, drops, current) or None if the fixed starting
        slots (QB, RB, WR, TE) can no longer be filled from the roster."""
        reserve = set(reserve)
        for p in received:
            if self.P.get(p, {}).get("ir_ok") and len(reserve) < self.u["ir_max"]:
                reserve.add(p)
        drops = []
        lk = self._locked()
        active = [p for p in roster if p not in reserve]
        while len(active) > self.u["active_max"]:
            best = None
            for p in active:
                if p in received or p in lk:
                    continue
                pos = self.P.get(p, {}).get("pos")
                if pos not in TRADE_POS and sum(1 for q in roster if self.P.get(q, {}).get("pos") == pos) < 2:
                    continue      # his only K or DEF (not in the lineup sums, but he has to stay)
                trial = frozenset(roster - {p})
                cur = None if current is None else frozenset(current - {p})
                v = sum(self.team_value(rid, trial, picks, faab, cur))
                if best is None or v > best[0]:
                    best = (v, p)
            if best is None:
                return None
            roster = roster - {best[1]}
            current = None if current is None else frozenset(current - {best[1]})
            drops.append(best[1])
            active = [p for p in roster if p not in reserve]
        need = {"QB": 0, "RB": 0, "WR": 0, "TE": 0}
        for s in self.slots:
            if s in need:
                need[s] += 1
        before = self.R[rid]["players"]
        for k in need:
            have = sum(1 for p in roster if self.P.get(p, {}).get("pos") == k)
            had = sum(1 for p in before if self.P.get(p, {}).get("pos") == k)
            if have < min(need[k], had):
                return None
        return roster, reserve, drops, current

    def _locked(self) -> set:
        if not hasattr(self, "_lk"):
            self._lk = {p for p, x in self.P.items() if x.get("locked")}
        return self._lk

    def _before(self, rid: int) -> tuple[float, float]:
        if not hasattr(self, "_bf"):
            self._bf = {}
        if rid not in self._bf:
            r = self.R[rid]
            b = frozenset(r["players"])
            self._bf[rid] = self.team_value(rid, b, tuple(sorted(r["picks"].items())), r.get("faab", 0), b)
        return self._bf[rid]

    # ---- one trade ------------------------------------------------------
    def evaluate(self, me: int, them: int, give: list[str], get: list[str], my_picks_out: tuple = (),
                 their_picks_out: tuple = (), my_faab: float = 0.0, their_faab: float = 0.0) -> dict | None:
        """Both sides' gains (rest of season and next season) for a trade, or
        None when it isn't legal. my_picks_out / their_picks_out: rounds sent."""
        out = {}
        lk = self._locked()
        for rid, send, recv, p_out, p_in, f_out, f_in in (
                (me, give, get, my_picks_out, their_picks_out, my_faab, their_faab),
                (them, get, give, their_picks_out, my_picks_out, their_faab, my_faab)):
            r = self.R[rid]
            if any(p not in r["players"] for p in send):
                return None
            owned = dict(r["picks"])
            for rnd in p_out:
                if owned.get(rnd, 0) < 1:
                    return None
                owned[rnd] -= 1
            for rnd in p_in:
                owned[rnd] = owned.get(rnd, 0) + 1
            owned = {k: v for k, v in owned.items() if v > 0}
            if f_out > r.get("faab", 0):
                return None
            before = frozenset(r["players"])
            after = set(before - set(send)) | set(recv)
            cur_after = frozenset((before - {p for p in send if p not in lk}) | {p for p in recv if p not in lk})
            res = set(x for x in r.get("reserve", []) if x not in send)
            picks = tuple(sorted(owned.items()))
            faab = r.get("faab", 0) - f_out + f_in
            settled = self.settle(rid, after, res, list(recv), picks, faab, cur_after)
            if settled is None:
                return None
            after, _, drops, cur_after = settled
            b_ros, b_next = self._before(rid)
            a_ros, a_next = self.team_value(rid, frozenset(after), picks, faab, cur_after)
            out[rid] = {"ros": a_ros - b_ros, "next": a_next - b_next, "drops": drops,
                        "before": before, "after": frozenset(after), "owned": owned}
        return out

    def keepers_change(self, ev_side: dict, rid: int) -> tuple[list[str], list[str]]:
        """(best keepers before, after) for one side of an evaluated trade."""
        return (self.keepers_of(ev_side["before"], self.R[rid]["picks"]),
                self.keepers_of(ev_side["after"], ev_side["owned"]))

    # ---- chart ----------------------------------------------------------
    def ros_value(self, pid: str) -> float:
        """Average gain to the other teams' lineups (contention 1) if he joined them."""
        owner = self.owner(pid)
        gains = []
        for rid, r in self.R.items():
            if rid == owner:
                continue
            base = frozenset(r["players"])
            gains.append(self.lineup_value(rid, base | {pid}) - self.lineup_value(rid, base))
        return statistics.mean(gains) if gains else 0.0

    def keeper_value(self, pid: str) -> float:
        """A player's keeper worth in a this-season trade: the option on keeping him next August
        (keepers.option_value on his margin over his round's pick, reports/research_keeper_option.md),
        not max(0, mean surplus). Offers' team keeper totals (next_value, best two given the picks)
        stay on the mean, like the keeper verdict."""
        x = self.P[pid]
        if not x.get("keepable") or x.get("keep_round") is None:
            return 0.0
        pv = self.pv.get(x["keep_round"], 0.0)
        if x.get("proj_par") is None or x.get("sd_proj") is None:     # a values file from before the option
            return max(0.0, x["par"] - pv)
        return KP.option_value(x["proj_par"] - pv, x["sd_proj"])

    def keeper_p(self, pid: str) -> float | None:
        """His chance to beat his round's pick next season (keepers.p_worth), None when not known. The chance reads
        keepers.spread_sd (the in-season spread under keepers.DERIVED_R3; reports/redo_r3_odds_keepers.md), as the
        keeper rows do; keeper_value's option keeps sd_proj."""
        x = self.P[pid]
        if not x.get("keepable") or x.get("keep_round") is None or x.get("proj_par") is None or not x.get("sd_proj"):
            return None
        return KP.p_worth(x["proj_par"] - self.pv.get(x["keep_round"], 0.0), KP.spread_sd(x["sd_proj"]))

    def owner(self, pid: str) -> int | None:
        if not hasattr(self, "_own"):
            self._own = {p: rid for rid, r in self.R.items() for p in r["players"]}
        return self._own.get(pid)


# ---------------------------------------------------------------------------
# Offers
# ---------------------------------------------------------------------------
def tolerance(given_value: float) -> float:
    """How much the other side may lose, by its own values, for an offer to count as realistic."""
    return max(TOL_MIN, TOL_PCT * max(given_value, 0.0))


def chart_floor(given_value: float) -> float:
    """...and by the neutral chart (managers look at value charts too, so a team out
    of the race isn't assumed to give players away)."""
    return max(CHART_MIN, CHART_PCT * max(given_value, 0.0))


def favours(mine: float, theirs: float) -> str:
    gap = mine - theirs
    if abs(gap) <= max(EVEN_MIN, EVEN_PCT * max(abs(mine), abs(theirs))):
        return "even"
    return "you" if gap > 0 else "them"


def _subsets(items: list, lo: int, hi: int):
    for k in range(lo, hi + 1):
        yield from itertools.combinations(items, k)


def search(L: League, me: int, them: int, chart: dict, must_get: tuple = (), my_pool: list | None = None,
           their_pool: list | None = None, max_side: int = MAX_SIDE, top: int = 3, picks: bool = True,
           balance_top: int = BALANCE_TOP) -> list[dict]:
    """Trade packages with `them`, best for me first, that they'd plausibly accept
    (see tolerance and chart_floor). must_get: players I must receive. Pools:
    candidate players each side (default: all their QB/RB/WR/TE)."""
    mine_all = [p for p in L.R[me]["players"] if L.P.get(p, {}).get("pos") in TRADE_POS and p in chart]
    theirs_all = [p for p in L.R[them]["players"] if L.P.get(p, {}).get("pos") in TRADE_POS and p in chart]
    my_pool = sorted(my_pool if my_pool is not None else mine_all, key=lambda p: -chart[p]["value"])[:MY_POOL]
    extra = [p for p in (their_pool if their_pool is not None else theirs_all) if p not in must_get]
    extra = sorted(extra, key=lambda p: -chart[p]["value"])[:THEIR_POOL]
    base = []
    for k_get in range(0, max_side - len(must_get) + 1):
        for add in itertools.combinations(extra, k_get):
            get = list(must_get) + list(add)
            if not get:
                continue
            get_v = sum(chart[p]["value"] for p in get)
            for give in _subsets(my_pool, 1, max_side):
                if len(give) + len(get) > MAX_PLAYERS:
                    continue
                give_v = sum(chart[p]["value"] for p in give)
                if abs(give_v - get_v) > 0.5 * max(give_v, get_v) + 10:
                    continue          # far apart on the chart: not realistic either way
                ev = L.evaluate(me, them, list(give), get)
                if ev is not None:
                    base.append(_offer(L, me, them, list(give), get, ev, chart))
    offers = list(base)
    if picks:
        # Balance the most promising packages with a pick, a pick swap or FAAB.
        def promise(o):
            return o["my_gain"] - max(0.0, -(o["their_gain"] + o["_tol"]))
        for o in sorted([o for o in base if o["my_gain"] > 0], key=promise, reverse=True)[:balance_top]:
            offers += _balanced(L, me, them, o, chart)
    ok = [o for o in offers if _realistic(o)]
    ok.sort(key=lambda o: -_rank(o))
    chosen, seen = [], set()
    plain = next((o for o in ok if not o["_extras"]), None)
    extra_o = next((o for o in ok if o["_extras"]), None)
    simple = min(ok, key=lambda o: (_size(o), -o["my_gain"]), default=None)
    for o in [plain, extra_o, simple] + ok:
        if o is None:
            continue
        key = (tuple(sorted(o["_give"])), tuple(sorted(o["_get"])))
        if key in seen:
            continue
        seen.add(key)
        chosen.append(o)
        if len(chosen) >= top:
            break
    chosen.sort(key=lambda o: -o["my_gain"])
    return chosen


def _realistic(o: dict) -> bool:
    return o["my_gain"] > 0 and o["their_gain"] >= -o["_tol"] and o["_their_chart"] >= -o["_floor"]


def _size(o: dict) -> int:
    return len(o["_give"]) + len(o["_get"]) + len(o["_picks"][0]) + len(o["_picks"][1]) + (1 if any(o["_faab"]) else 0)


def _rank(o: dict) -> float:
    """My gain, with a small preference for simpler offers."""
    return o["my_gain"] - SIZE_PENALTY * max(0, _size(o) - 2)


def _offer(L: League, me, them, give, get, ev, chart, my_picks=(), their_picks=(), my_faab=0, their_faab=0):
    mg = ev[me]["ros"] + ev[me]["next"]
    tg = ev[them]["ros"] + ev[them]["next"]
    pv = lambda rs: sum(L.delta * L.pv.get(r, 0.0) for r in rs)  # noqa: E731
    fv = L.u["faab_per_dollar"]
    get_v = sum(chart[p]["value"] for p in get) + pv(their_picks) + fv * their_faab
    give_v = sum(chart[p]["value"] for p in give) + pv(my_picks) + fv * my_faab
    return {"_give": give, "_get": get, "_tol": tolerance(get_v), "_floor": chart_floor(get_v),
            "_their_chart": give_v - get_v,
            "_extras": bool(my_picks or their_picks or my_faab or their_faab),
            "_ev": ev, "_picks": (tuple(my_picks), tuple(their_picks)), "_faab": (my_faab, their_faab),
            "my_gain": round(mg, 1), "my_ros": round(ev[me]["ros"], 1), "my_keeper": round(ev[me]["next"], 1),
            "their_gain": round(tg, 1), "their_ros": round(ev[them]["ros"], 1), "their_keeper": round(ev[them]["next"], 1)}


def _balanced(L: League, me, them, o: dict, chart) -> list[dict]:
    """Variants of one package with a pick (either way), a pick swap or FAAB, so the
    other side comes out within tolerance, or I get a pick back when they have room."""
    give, get = o["_give"], o["_get"]
    mine = sorted(L.R[me]["picks"])
    theirs = sorted(L.R[them]["picks"])
    trials = []
    if not _realistic(o):
        trials += [{"my_picks_out": (r,)} for r in mine]
        trials += [{"my_picks_out": (r,), "their_picks_out": (r2,)} for r in mine for r2 in theirs if 0 < r2 - r <= 3]
        per = L.u["faab_per_dollar"] * L.c.get(them, 1.0)
        short = max(-(o["their_gain"] + o["_tol"]), 0.0)
        if per > 0 and short > 0:
            need = int(math.ceil(short / per / FAAB_STEP) * FAAB_STEP)
            if 0 < need <= L.R[me].get("faab", 0):
                trials.append({"my_faab": need})
    else:
        trials += [{"their_picks_out": (r,)} for r in theirs]
        trials += [{"my_picks_out": (r,), "their_picks_out": (r2,)} for r in mine for r2 in theirs if 0 < r - r2 <= 3]
    out = []
    for kw in trials:
        e = L.evaluate(me, them, give, get, **kw)
        if e:
            v = _offer(L, me, them, give, get, e, chart, my_picks=kw.get("my_picks_out", ()),
                       their_picks=kw.get("their_picks_out", ()), my_faab=kw.get("my_faab", 0))
            if _realistic(v) and v["my_gain"] > 0:
                out.append(v)
    return sorted(out, key=lambda v: -_rank(v))[:2]


# ---------------------------------------------------------------------------
# Plain-language
# ---------------------------------------------------------------------------
def describe(L: League, me: int, them: int, o: dict, chart: dict, context: dict) -> dict:
    """Contract shape for one offer, with the why."""
    my_picks, their_picks = o["_picks"]
    my_faab, their_faab = o["_faab"]
    nxt = L.u.get("next_season")

    def side(players, picks, faab):
        rows = [{"kind": "player", "id": p, "name": L.P[p]["name"], "pos": L.P[p]["pos"], "round": None, "amount": None}
                for p in players]
        rows += [{"kind": "pick", "id": f"{nxt}-R{r}", "name": f"{nxt} round {r}", "pos": None, "round": r,
                  "amount": None} for r in picks]
        if faab:
            rows.append({"kind": "faab", "id": "faab", "name": f"${faab:g} FAAB", "pos": None, "round": None,
                         "amount": faab})
        return rows

    ev = o["_ev"]
    fav = favours(o["my_gain"], o["their_gain"])
    bits = []
    ct = context.get(them, {})
    c_t = L.c.get(them, 1.0)
    rec = f"{ct.get('record')}, " if ct.get("record") else ""
    if c_t <= 0.6:
        bits.append(f"{L.R[them]['name']} ({rec}{round(100 * (ct.get('playoff_prob') or 0))}% playoff odds) get only "
                    f"{c_t:.1f}x from a point this season, so next season matters more to them")
    elif c_t >= 1.4:
        bits.append(f"{L.R[them]['name']} ({rec}{round(100 * (ct.get('title_prob') or 0))}% title odds) are contending: "
                    f"a point this season is worth {c_t:.1f}x to them")
    if o["my_ros"] >= 0.5:
        bits.append(f"you gain {o['my_ros']:.0f} rest-of-season lineup points")
    elif o["my_ros"] <= -0.5:
        bits.append(f"you give up {-o['my_ros']:.0f} rest-of-season lineup points")
    kb, ka = L.keepers_change(ev[me], me)
    if abs(o["my_keeper"]) >= 0.5:
        new = [L.P[p]["name"] for p in ka if p not in kb]
        bits.append(f"next season {o['my_keeper']:+.0f} for you"
                    + (f" ({' and '.join(new)} {'join' if len(new) > 1 else 'joins'} your best two keepers)" if new else ""))
    for p in o["_get"]:
        x = L.P[p]
        kv = L.keeper_value(p)
        # The option in now-points (delta x next-season points), the chart's threshold. "Next season +N"
        # above is the mean of the best two; a player outside them is still a chance, said as one.
        if x.get("keepable") and x.get("keep_round") and L.delta * kv >= 0.5:
            held = ev[me]["owned"].get(x["keep_round"], 0) > 0
            pw = L.keeper_p(p)
            bits.append(f"{x['name']} would be a round-{x['keep_round']} keeper chance for you ("
                        + (f"{pw:.0%} to beat that pick, " if pw is not None else "")
                        + f"worth +{L.delta * kv:.0f} now"
                        + ("" if p in ka else "; not in your best two on today's numbers") + ")"
                        + ("" if held else f", but you'd need a {nxt} round-{x['keep_round']} pick"))
        elif not x.get("keepable") and x.get("keep_why") and "draft pool" in x["keep_why"]:
            bits.append(f"{x['name']} isn't keepable ({x['keep_why'].split(':')[0]})")
    tb, ta = L.keepers_change(ev[them], them)
    lost = [L.P[p]["name"] for p in o["_give"] if p in ta and p not in tb]
    if lost:
        bits.append(f"{' and '.join(lost)} would become one of their best two keepers")
    for rid, who in ((me, "you"), (them, "they")):
        if ev[rid]["drops"]:
            bits.append(f"{who} drop {', '.join(L.P[p]['name'] for p in ev[rid]['drops'])} to make room")
    why = "; ".join(bits)
    why = (why[0].upper() + why[1:] + ".") if why else "About even by our values."
    return {"give": side(o["_give"], my_picks, my_faab), "get": side(o["_get"], their_picks, their_faab),
            "my_gain": o["my_gain"], "my_ros": o["my_ros"], "my_keeper": o["my_keeper"],
            "their_gain": o["their_gain"], "their_ros": o["their_ros"], "their_keeper": o["their_keeper"],
            "favours": fav, "why": why}


# ---------------------------------------------------------------------------
# Building the League from the board's machinery
# ---------------------------------------------------------------------------
def _mean(m: dict) -> float:
    """The matrix's mean (QB/RB/WR/TE headline numbers are medians; sums use the mean)."""
    return m.get("mean", m["healthy"])


def ros_weekly(ctx, inp, pid: str, sp: dict, ret=None, delivered: set | None = None) -> dict:
    """{week: points, None on a bye} for one player from this week to Week 17: the SAME steps for
    my roster, any other roster and a free agent (code review 30 Nov 2026, TK-1: one method per
    quantity; my QBs were valued per opponent and everyone else's flat at this week's mean, and
    only other rosters' injured players were halved).
      1. Ctx.ros_live, the function behind every card on the board: RB/WR/TE skill_ros_live,
         QB model.qb_ros, K/DEF waivers.kdef_ros_live.
      2-3. waivers.priced_ros, the one absence rule every card goes through (waivers.ros_priced,
         shared with his card on every board): return timelines (returns.py) where it has a curve
         (an absent back or receiver counts each week by his chance of being back; a fill-in's role
         shrinks as the starter returns), else, ruled out for an injury with no curve of his own (a
         QB, a kicker, or no id match; not a coach's decision: waivers.status_class), the same
         curve by status alone.
      4. This week: our model's mean x his chance of playing, as known before kickoff once his
         game has kicked off (Ctx.live_values).
    Empty when we have nothing for him."""
    import model as MD
    import waivers
    wk = inp.week
    # Steps 1-3 are waivers.ros_priced, the function behind every card: one priced rest of season.
    ros = waivers.ros_priced(ctx, inp, pid, sp, ret)
    if not ros or not ros.get("weekly"):
        return {}
    pos = sp.get("position") or ("DEF" if pid.isalpha() else None)
    this, _, _ = ctx.live_values(pid, MD.nflverse_team(sp.get("team") or (pid if pos == "DEF" else None)))
    weekly = dict(wk_items(ros["weekly"]))
    if this and weekly.get(wk) is not None:
        weekly[wk] = _mean(this) * this.get("p_play", 1.0)
    if delivered is not None and "delivery" in ros:
        delivered.add(pid)     # his later weeks carry the delivery factor (waivers.delivered)
    return weekly


def collect(inp, ctx, players: list[dict], km=None, dm=None, board: dict | None = None,
            trade_inputs: dict | None = None, now: datetime | None = None) -> dict:
    """The plain-data universe for League(), from the board's inputs and models. Every player's
    weeks come from ros_weekly, whoever owns him: `players` (this board's cards) is not read."""
    import model as MD
    from sources import nflverse_team
    ti = trade_inputs or {}
    board = board or {}
    wk = inp.week
    season = inp.season
    now = now or inp.now or datetime.now(timezone.utc)
    st = inp.league.get("settings") or {}
    review = timedelta(days=float(st.get("trade_review_days") or 0))
    clears = now + review
    sps = inp.sleeper_players
    rosters = inp.rosters or (inp.waiver or {}).get("rosters") or []
    names = dict(inp.team_names or {})
    budget = float(st.get("waiver_budget") or 0)
    mv = getattr(ctx, "matrix_values", None) or {}
    nv = getattr(ctx, "next_values", None) or {}
    weeks = list(range(wk, LAST_WEEK + 1))
    import waivers
    # League-wide: a player's weeks don't depend on whose board this is, so the 12-team build
    # (league_boards.py, one shared Ctx) computes the return timelines and each player once.
    try:
        ret = waivers.shared_returns(ctx, inp)
    except Exception:  # noqa: BLE001 - return timelines only refine the numbers
        ret = None
    cache = MD.shared(ctx, "trade_weekly", dict)
    failed = MD.shared(ctx, "trade_weekly_failed", list)
    delivered = MD.shared(ctx, "trade_weekly_delivered", set)   # ids whose later weeks are delivered

    owned = set()
    for r in rosters:
        owned.update(r.get("players") or [])

    def weekly_for(pid: str, sp: dict) -> tuple[dict, str | None, str | None]:
        pos = sp.get("position") or ("DEF" if pid.isalpha() else None)
        team = nflverse_team(sp.get("team") or (pid if pos == "DEF" else None))
        if pid not in cache:
            try:
                cache[pid] = ros_weekly(ctx, inp, pid, sp, ret, delivered) if pos in KP.POSITIONS else {}
            except Exception as e:  # noqa: BLE001 - one player never stops the tab; said on every
                cache[pid] = {}     # board built on this Ctx (u["unvalued"], trades_block)
                failed.append(f"{MD.player_name(pid, sp)} ({type(e).__name__})")
            # A rostered player who can't reach the chart is named too, never silently left out
            # (owner, 2 Dec 2026: a top-10 back looked missing): no position we value (an id the
            # player file doesn't have, or a position outside the league's).
            if pid in owned and pos not in KP.POSITIONS:
                failed.append(f"{MD.player_name(pid, sp)} ({pos or 'not in the player file'})")
        return dict(cache[pid]), pos, team

    out_players = {}
    kept = KP.kept_by_season({yr: s.get("picks") for yr, s in (ti.get("seasons") or {}).items()})
    if season not in kept and inp.keeper_inputs:
        kept[season] = {p["player_id"] for p in inp.keeper_inputs.get("picks") or [] if p.get("is_keeper")}
    rounds = ti.get("rounds") or (ti.get("seasons") or {}).get(season, {}).get("rounds") or 13
    teams_n = len(rosters) or 12
    params = KP.load_params()
    picks_this = (inp.keeper_inputs or {}).get("picks") or []
    tx = (inp.waiver or {}).get("transactions") or []
    spts = (inp.keeper_inputs or {}).get("season_points") or {}
    owned_picks = KP.picks_owned([r["roster_id"] for r in rosters], season + 1, ti.get("traded_picks") or [], rounds)
    for r in rosters:
        for pid in (r.get("players") or []):
            sp = sps.get(pid, {})
            weekly, pos, team = weekly_for(pid, sp)
            if pos not in KP.POSITIONS:
                continue
            g = ctx.cur.games.get((team, wk)) if team else None
            stt = KP.keep_status(pid, r["roster_id"], picks_this, tx, season, kept, None, pos)
            kv = KP.player_value(pid, pos, sp, spts.get(pid), stt["round"] if stt["keepable"] else None,
                                 season, teams_n, params) if params.get("carryover") else {"par": 0.0}
            out_players[pid] = {
                "name": MD.player_name(pid, sp), "pos": pos, "team": team, "weekly": weekly,
                "delivered": pid in delivered,
                "locked": bool(g and g["kickoff"] <= clears),
                "status": sp.get("injury_status"), "ir_ok": AV.ir_slot_ok(sp.get("injury_status"), st),
                "keep_round": stt["round"], "keepable": stt["keepable"], "keep_why": stt["why"],
                "par": kv.get("par") or 0.0, "proj_next": kv.get("proj_pts"),
                "proj_par": kv.get("proj_par"), "sd_proj": kv.get("sd_proj"),
                "age": kv.get("age"), "ppg": kv.get("ppg"),
            }
    # Replacement: the second-best free agent at each position (rest-of-season points a week).
    repl = {}
    fa = {"QB": [], "RB": [], "WR": [], "TE": []}
    recent_cut = wk - 3
    for pid, sp in sps.items():
        pos = sp.get("position")
        if pos not in fa or pid in owned or not sp.get("team") or AV.expected_out(sp.get("injury_status")):
            continue
        if pos == "QB":
            # A free-agent QB's rest of season, as a rostered QB's (it was this week's mean, flat).
            if pid not in mv and pid not in nv:
                continue   # no row from our model this week or next: nothing to value
        else:
            gsis = ctx.cur.gsis_for(sp)
            if not gsis or not any(w >= recent_cut for w in ctx.cur.rows.get(gsis, {})):
                continue
        weekly, _, _ = weekly_for(pid, sp)
        vals = [v for w, v in weekly.items() if v is not None]
        if vals:
            fa[pos].append(sum(vals) / len(vals))
    for pos, vals in fa.items():
        vals.sort(reverse=True)
        repl[pos] = round(vals[1] if len(vals) > 1 else (vals[0] if vals else 0.0), 2)
    # Contention and next-season exchange rate from the league simulation.
    # League-wide (every team's sensitivity): computed once per build when boards share a Ctx.
    sims = MD.shared(ctx, "contention", lambda: contention(inp, ctx, board.get("league_odds"))) \
        if ctx is not None else contention(inp, ctx, board.get("league_odds"))
    delta, delta_source = calibrated_delta(load_report(), sims)
    # FAAB: what a dollar has bought on this week's waiver targets.
    fpd = faab_value(board.get("waivers"), weeks)
    slots = LU.starting_slots(inp.league["roster_positions"], skip=("K", "DEF"))
    active_max = len(LU.starting_slots(inp.league["roster_positions"])) + inp.league["roster_positions"].count("BN")
    lo = board.get("league_odds") or {}
    odds = {t["roster_id"]: t for t in lo.get("teams", [])}
    out_rosters = {}
    for r in rosters:
        rid = r["roster_id"]
        o = odds.get(rid, {})
        out_rosters[rid] = {
            "name": names.get(rid) or f"Roster {rid}",
            "players": [p for p in (r.get("players") or []) if p in out_players],
            "reserve": [p for p in (r.get("reserve") or []) if p in out_players],
            "faab": budget - float((r.get("settings") or {}).get("waiver_budget_used") or 0),
            "picks": owned_picks.get(rid, {}),
            "record": (f"{o['wins_now']:g}-{o['losses_now']:g}" if o.get("wins_now") is not None else
                       f"{(r.get('settings') or {}).get('wins', 0)}-{(r.get('settings') or {}).get('losses', 0)}"),
            "playoff_prob": o.get("playoff_prob"), "title_prob": o.get("title_prob"),
        }
    pick_value = {rnd: round(KP.round_value(rnd, teams_n, params), 2) for rnd in range(1, rounds + 1)} \
        if params.get("pick_curve") else {rnd: 0.0 for rnd in range(1, rounds + 1)}
    deadline = int(st.get("trade_deadline") or 0)
    return {"season": season, "next_season": season + 1, "week": wk, "weeks": weeks, "slots": slots,
            "active_max": active_max, "ir_max": int(st.get("reserve_slots") or 0), "teams": teams_n,
            "rounds": rounds, "my_roster": inp.roster_id, "players": out_players, "rosters": out_rosters,
            "repl": repl, "c": sims["c"], "delta": delta, "delta_source": delta_source, "sims": sims,
            "faab_per_dollar": 0.0 if getattr(inp, "season_state", None) else fpd,
            "offseason": bool(getattr(inp, "season_state", None)),
            "pick_value": pick_value, "deadline_week": deadline, "review_days": float(st.get("trade_review_days") or 0),
            "playoff_start": int(st.get("playoff_week_start") or 15),
            "now": now.isoformat(), "clears": clears.isoformat(),
            "deadline_utc": _deadline(ctx, deadline), "kept_counts": {},
            # Players whose rest of season raised an error: they count 0 in every value below. Kept
            # with the league-wide values (every board built on this Ctx gets the same list) and
            # said on the page by trades_block (unvalued_note).
            "unvalued": list(failed),
            "pick_market": KP.pick_market([t for s in (ti.get("seasons") or {}).values() for t in s.get("trades") or []],
                                          teams_n, params) if params.get("pick_curve") else None}


def unvalued_note(u: dict) -> str | None:
    """The line the page shows when collect() could not value a player (u["unvalued"]): he counts 0
    in the chart, in every offer and in Future lineups (future.py reads the trade engine's weeks),
    so it is never silent. None when everyone was valued."""
    failed = u.get("unvalued") or []
    if not failed:
        return None
    return (f"Trades: no rest-of-season value for {', '.join(failed[:5])}"
            + (f" and {len(failed) - 5} more" if len(failed) > 5 else "")
            + ". They count 0 in trade values, offers and Future lineups")


MIN_CAL_TRADES = 10


def calibrated_delta(report: dict, sims: dict) -> tuple[float, str]:
    """The exchange rate for next-season points: how this league has actually
    traded (reports/trades.json, trades_fit.py) when there are enough trades,
    else the simulation's title-odds rate."""
    cal = (report or {}).get("calibration") or {}
    if cal.get("implied_delta") is not None and (cal.get("usable") or 0) >= MIN_CAL_TRADES:
        return float(cal["implied_delta"]), f"the league's {cal['usable']} past trades"
    return float(sims.get("delta") or DEFAULT_DELTA), sims.get("source") or "default"


def _deadline(ctx, week: int) -> str | None:
    kos = [g["kickoff"] for (t, w), g in ctx.cur.games.items() if w == week and g.get("kickoff")]
    if not kos:
        return None
    return (max(kos) + timedelta(hours=LATE_HOURS)).astimezone(timezone.utc).isoformat()


def faab_value(wv: dict | None, weeks: list[int]) -> float:
    """Points a FAAB dollar buys: the best waiver target's rest-of-season gain
    (chart's weighted points) spread over the league's average FAAB left. FAAB
    only buys pickups, and every team has plenty for the few that matter, so a
    marginal dollar is worth little this late."""
    if not wv:
        return 0.0
    span = sum(week_weight(w) for w in weeks)
    gains = [t["gain"] * span for t in wv.get("targets") or [] if t.get("gain")]
    left = wv.get("avg_faab_left") or 0
    if not gains or left <= 0:
        return 0.0
    return round(max(gains) / max(left, 25.0), 3)


def contention(inp, ctx, league_odds: dict | None, n: int = SIM_N, seed: int = 11) -> dict:
    """c per team: title odds gained from +BOOST points a week, relative to the
    league average; delta: the same per Weeks 1-14 point of a fresh, even season
    over the league average now. Falls back to c = 1, delta from DEFAULT_DELTA."""
    import league_sim as LS
    import sim
    out = {"c": {}, "delta": DEFAULT_DELTA, "source": "default"}
    try:
        params = sim.load_params()
        st = inp.league.get("settings") or {}
        start = int(st.get("playoff_week_start") or 15)
        rosters = inp.rosters or []
        teams = [r["roster_id"] for r in rosters]
        results, remaining = LS.schedule_from_matchups(inp.matchups_by_week, inp.week, start - 1)
        if not params.get("marginals") or not remaining or not teams:
            raise ValueError("no simulation inputs")
        slots = LU.starting_slots(inp.league.get("roster_positions"))
        d = ctx.cur
        tl = {t for (t, w) in d.games}
        byes = {t: {w for w in range(1, 19) if (t, w) not in d.games} for t in tl}
        mv = getattr(ctx, "matrix_values", {}) or {}
        dists = {}
        for r in rosters:
            ps = []
            for pid in (r.get("players") or []):
                if pid in (r.get("reserve") or []) or pid not in mv:
                    continue
                sp = inp.sleeper_players.get(pid, {})
                pos = sp.get("position") or ("DEF" if pid.isalpha() else None)
                team = sim.nflverse_team(sp.get("team") or (pid if pos == "DEF" else None))
                ps.append({"id": pid, "pos": pos, "team": team, "proj": _mean(mv[pid]),
                           "p_play": mv[pid].get("p_play", 1.0), "status": mv[pid].get("status") or sp.get("injury_status")})
            for w in [x["week"] for x in remaining] + list(range(start, start + 3)):
                dists.setdefault(w, {})[r["roster_id"]] = LS.team_dist(ps, slots, w, byes, inp.week, params)
        base = LS.blend_form(teams, results, dists, LS.BLEND)
        b0 = LS.simulate(teams, remaining, results, base, st, n=n, seed=seed, blend=0)
        span = sum(week_weight(w) for w in base)
        sens = {}
        for t in teams:
            boosted = {w: {k: ((mu + BOOST * (1.0 if w < start else 1.0), sd) if k == t else (mu, sd))
                           for k, (mu, sd) in dd.items()} for w, dd in base.items()}
            b1 = LS.simulate(teams, remaining, results, boosted, st, n=n, seed=seed, blend=0)
            sens[t] = max(b1["teams"][t]["title_prob"] - b0["teams"][t]["title_prob"], 0.0) / (BOOST * span)
        avg = statistics.mean(sens.values()) or 1e-9
        out["c"] = {t: round(min(C_MAX, max(C_MIN, s / avg)), 3) for t, s in sens.items()}
        out["title_per_point"] = avg
        # A fresh season of equal teams: same schedule shape (weeks 1..start-1).
        mus = [mu for dd in base.values() for mu, _ in dd.values()]
        sds = [sd for dd in base.values() for _, sd in dd.values()]
        mu0, sd0 = statistics.mean(mus), statistics.mean(sds)
        sched, _ = LS.schedule_from_matchups(inp.matchups_by_week, start, start - 1)
        fresh = [{"week": x["week"], "pairs": x["pairs"]} for x in sched]
        even = {w: {t: (mu0, sd0) for t in teams} for w in range(1, start + 3)}
        e0 = LS.simulate(teams, fresh, [], even, st, n=n, seed=seed, blend=0)
        gains = []
        for t in teams[:4]:
            boosted = {w: {k: ((mu + BOOST, sd) if (k == t and w < start) else (mu, sd)) for k, (mu, sd) in dd.items()}
                       for w, dd in even.items()}
            e1 = LS.simulate(teams, fresh, [], boosted, st, n=n, seed=seed, blend=0)
            gains.append((e1["teams"][t]["title_prob"] - e0["teams"][t]["title_prob"]) / (BOOST * (start - 1)))
        nxt = statistics.mean(gains)
        out["next_title_per_point"] = nxt
        out["delta"] = round(min(1.0, max(0.05, nxt / avg)), 3)
        out["source"] = "league simulation"
        out["n"] = n
    except Exception as e:  # noqa: BLE001
        out["error"] = f"{type(e).__name__}: {e}"
        out["c"] = {r["roster_id"]: 1.0 for r in (inp.rosters or [])}
    return out


DEFAULT_DELTA = 0.25


# ---------------------------------------------------------------------------
# History: the chart week by week, and how to score it
# ---------------------------------------------------------------------------
def history_path() -> Path:
    d = os.environ.get("LEDGER_DIR")
    if d and Path(d).is_dir():
        return Path(d) / HISTORY_NAME
    return ROOT / "data" / HISTORY_NAME


def load_history(path: Path | None = None) -> dict:
    path = path or history_path()
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return {"weeks": {}}


def record_history(hist: dict, season: int, week: int, chart: list[dict], built: str) -> dict:
    """Store this week's values (one entry per season-week, overwritten by later
    builds the same week): {pid: [value, ros_value, keeper_value, ros points a week]}."""
    key = f"{season}-{week:02d}"
    hist.setdefault("weeks", {})[key] = {
        "built": built, "values": {x["id"]: [x["value"], x["ros_value"], x["keeper_value"], x.get("ros_pw")]
                                   for x in chart}}
    return hist


def previous_values(hist: dict, season: int, week: int) -> dict:
    keys = sorted(k for k in hist.get("weeks", {}) if k < f"{season}-{week:02d}")
    return hist["weeks"][keys[-1]]["values"] if keys else {}


def spearman(a: list[float], b: list[float]) -> float | None:
    if len(a) < 3:
        return None

    def ranks(x):
        order = sorted(range(len(x)), key=lambda i: x[i])
        r = [0.0] * len(x)
        i = 0
        while i < len(order):
            j = i
            while j + 1 < len(order) and x[order[j + 1]] == x[order[i]]:
                j += 1
            for k in range(i, j + 1):
                r[order[k]] = (i + j) / 2
            i = j + 1
        return r
    ra, rb = ranks(a), ranks(b)
    ma, mb = statistics.mean(ra), statistics.mean(rb)
    num = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    den = math.sqrt(sum((x - ma) ** 2 for x in ra) * sum((y - mb) ** 2 for y in rb))
    return num / den if den else None


def score_history(hist: dict, week_points: dict, season: int) -> list[dict]:
    """How each stored week's chart held up: rank correlation between its rest-of-
    season points a week and what players actually scored a game since, and the
    mean absolute error. week_points: {pid: {week: points}} (games played only)."""
    out = []
    for key, snap in sorted(hist.get("weeks", {}).items()):
        yr, wk = (int(x) for x in key.split("-"))
        if yr != season:
            continue
        pred, act = [], []
        for pid, vals in snap["values"].items():
            pw = vals[3] if len(vals) > 3 else None
            got = [v for w, v in wk_items(week_points.get(pid)) if w >= wk]
            if pw is None or not got:
                continue
            pred.append(pw)
            act.append(statistics.mean(got))
        if len(pred) >= 10:
            out.append({"week": wk, "players": len(pred), "spearman": round(spearman(pred, act), 3),
                        "mae": round(statistics.mean(abs(p - a) for p, a in zip(pred, act)), 2)})
    return out


# ---------------------------------------------------------------------------
# Team context for a target's NFL team
# ---------------------------------------------------------------------------
def team_context(ctx, inp, pid: str, L: League) -> dict:
    """What his NFL team looks like for the rest of the season: QB, schedule,
    lines, matchups and the team's own situation."""
    x = L.P[pid]
    team, pos = x["team"], x["pos"]
    d = ctx.cur
    sched = []
    for w in L.weeks:
        g = d.games.get((team, w))
        if g is None:
            sched.append({"week": w, "opp": None, "bye": True})
            continue
        spread, total, proxy = d.lines(team, w)
        sched.append({"week": w, "opp": g["opp"] if g["home"] else "@" + g["opp"], "bye": False,
                      "implied": round(total / 2 + spread / 2, 1) if spread is not None and total is not None else None,
                      "lines": "estimated" if proxy else "book",
                      "matchup": round(ctx.matchups.factor(g["opp"], pos), 2) if pos in ("RB", "WR", "TE") else None,
                      "proj": wk_get(x["weekly"], w)})
    out = {"team": team, "schedule": sched}
    ts = (getattr(ctx, "team_state", None) or {}).get(team)
    if ts:
        out["team_state"] = {k: (round(v, 3) if isinstance(v, float) else v) for k, v in ts.items()
                             if k in ("playoff_prob", "eliminated", "tank_signal", "form")}
    try:
        if inp.matrix is not None:
            import qb_context
            q = qb_context.qb_context(inp.matrix, inp.season, inp.week).get(team)
            if q:
                out["qb"] = {"starter": q.get("starter"), "new_qb": bool(q.get("new_qb")),
                             "starts_last6": q.get("starts_last6"), "quality": round(q.get("qb_quality") or 1.0, 2)}
    except Exception:  # noqa: BLE001
        pass
    sp = inp.sleeper_players.get(pid, {})
    if pos in ("RB", "WR", "TE"):
        prof = ctx.profile(pid, sp)
        if prof:
            r = prof["role"]
            out["role"] = {"share_l4": round(r["share_l4"], 3), "weighted_share": round(r["share"], 3),
                           "carry_share": round(r.get("carry_share") or 0, 3), "recent_pts": prof.get("recent_pts")}
    games = [s for s in sched if not s["bye"]]
    imp = [s["implied"] for s in games if s.get("implied") is not None]
    po = [s for s in sched if s["week"] in PLAYOFF_WEEKS]
    bits = []
    if out.get("qb"):
        q = out["qb"]
        bits.append(f"{team}'s QB is {q['starter']}" + (" (new starter)" if q["new_qb"] else "")
                    + f", {q['quality']:.2f}x a league-average QB per dropback")
    if imp:
        bits.append(f"{team} is implied for {statistics.mean(imp):.1f} points a game over Weeks {L.weeks[0]}–{L.weeks[-1]}")
    if po:
        bits.append("playoff weeks " + ", ".join(f"W{s['week']} {'bye' if s['bye'] else s['opp']}" for s in po))
    ts = out.get("team_state") or {}
    if ts.get("eliminated"):
        bits.append(f"{team} is out of the NFL playoff race")
    elif ts.get("playoff_prob") is not None:
        bits.append(f"{team} has a {round(100 * ts['playoff_prob'])}% NFL playoff chance")
    out["summary"] = "; ".join(bits) + "." if bits else ""
    return out


# ---------------------------------------------------------------------------
# Past trades (offline verdicts in reports/trades.json, from trades_fit.py)
# ---------------------------------------------------------------------------
def load_report(path: Path = REPORT_PATH) -> dict:
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return {}


# ---------------------------------------------------------------------------
# The board block
# ---------------------------------------------------------------------------
def chart_rows(L: League, prev: dict, ctx_names: dict) -> list[dict]:
    rows = []
    for pid, x in L.P.items():
        if x["pos"] not in TRADE_POS:
            continue
        owner = L.owner(pid)
        if owner is None:
            continue
        ros = L.ros_value(pid)
        kv = L.keeper_value(pid)
        val = ros + L.delta * kv
        ws = [v for w, v in x["weekly"].items() if v is not None] if isinstance(x["weekly"], dict) else []
        pw = round(statistics.mean(ws), 1) if ws else 0.0
        p0 = prev.get(pid)
        # The row's columns show the value, rest of season and keeper points, and its meta the keep
        # round or "not keepable": the why says only what they don't (one fact once, owner 2 Dec).
        why = [f"{pw:.1f} pts a week"]
        if x.get("keepable") and x.get("keep_round"):
            why.append(f"keeper points ×{L.delta:.2f} now = {L.delta * kv:.0f}" if L.delta * kv >= 0.5 else
                       f"not worth his round-{x['keep_round']} pick")
        elif x.get("keep_why"):
            why.append(x["keep_why"])
        rows.append({"id": pid, "name": x["name"], "pos": x["pos"], "team": x["team"], "owner_roster": owner,
                     "owner_name": L.R[owner]["name"], "value": round(val, 1), "ros_value": round(ros, 1),
                     "keeper_value": round(kv, 1), "keep_round": x.get("keep_round"), "keepable": bool(x.get("keepable")),
                     "trend": None if p0 is None else round(val - p0[0], 1), "why": " · ".join(why),
                     "ros_pw": pw})
    rows.sort(key=lambda r: -r["value"])
    return rows


def weak_positions(L: League, me: int) -> list[str]:
    """My positions ranked by how far my starters trail the league's (points a week)."""
    def starters(rid):
        ps = [L.P[p] for p in L.R[rid]["players"] if L.P[p]["pos"] in TRADE_POS]
        out = {}
        need = {"QB": 1, "RB": 2, "WR": 3, "TE": 1}  # fixed slots plus a share of the flex
        for pos, k in need.items():
            vals = sorted([statistics.mean([v for v in p["weekly"].values() if v is not None] or [0.0])
                           for p in ps if p["pos"] == pos], reverse=True)
            vals += [L.repl.get(pos, 0.0)] * k
            out[pos] = sum(vals[:k]) / k
        return out
    mine = starters(me)
    league = {pos: statistics.mean([starters(r)[pos] for r in L.R]) for pos in mine}
    gap = {pos: mine[pos] - league[pos] for pos in mine}
    return sorted(gap, key=lambda p: gap[p])


def watch_targets(roster_id, root: Path | None = None) -> list:
    """config.json "trade_targets" (names or Sleeper ids, optional): the owner's watch list, on the board of
    config.json's roster_id only (board parity point 2; owner, 29 Dec 2026: "All four as recommended
    (Recommended)"); every other board gets DEFAULT_TARGETS."""
    try:
        cfg = json.loads(((root or ROOT) / "config.json").read_text())
    except (OSError, ValueError):
        cfg = {}
    mine = roster_id is not None and str(roster_id) == str(cfg.get("roster_id"))
    return (cfg.get("trade_targets") if mine else None) or list(DEFAULT_TARGETS)


def trades_block(inp, ctx, players: list[dict], km=None, dm=None, board: dict | None = None,
                 trade_inputs: dict | None = None, targets: list[str] | None = None,
                 write_history: bool = True, universe: dict | None = None,
                 tools_budget: float | None = None) -> dict:
    """board["trades"] (contract in the docstring at the top of this file and in
    reports/trades.md). universe: a ready collect() result (tests, dev)."""
    u = universe or collect(inp, ctx, players, km, dm, board, trade_inputs)
    if targets is None:
        targets = watch_targets(getattr(inp, "roster_id", None))
    block = build(u, targets=targets, write_history=write_history,
                  context_fn=(lambda pid, L: team_context(ctx, inp, pid, L)) if ctx is not None else None,
                  report=load_report())
    try:  # suggested trades, search and the analyser's data (scripts/trade_tools.py)
        import trade_tools
        block.update(trade_tools.tools_block(u, block,
                                             **({"budget": tools_budget} if tools_budget is not None else {})))
    except Exception as e:  # noqa: BLE001 - the rest of the tab still shows
        block.setdefault("notes", []).append(f"Trade tools unavailable ({type(e).__name__}: {e})")
    # A player collect() could not value: on this board's warnings (the top of the page) and in the
    # tab's notes. Not inp.warnings: model.build_board copied that list before any of this ran, so
    # nothing appended to it now reaches a board (code review 30 Nov 2026).
    note = unvalued_note(u)
    if note:
        block.setdefault("notes", []).insert(0, note + ".")
        if isinstance(board, dict):
            board.setdefault("warnings", []).append(note)
    return block


def build(u: dict, targets: list[str] | None = None, write_history: bool = False, context_fn=None,
          report: dict | None = None, hist_path: Path | None = None) -> dict:
    """The block from a plain universe (see League)."""
    L = League(u)
    me = int(u["my_roster"])
    season, wk = u["season"], u["week"]
    hp = hist_path or history_path()
    hist = load_history(hp)
    chart = chart_rows(L, previous_values(hist, season, wk), {})
    by = {r["id"]: r for r in chart}
    if write_history:
        try:
            hp.parent.mkdir(parents=True, exist_ok=True)
            hp.write_text(json.dumps(record_history(hist, season, wk, chart, u.get("now") or ""), separators=(",", ":")))
        except OSError:
            pass
    context = {rid: {"record": r.get("record"), "playoff_prob": r.get("playoff_prob") or 0.0,
                     "title_prob": r.get("title_prob") or 0.0} for rid, r in L.R.items()}
    deadline = int(u.get("deadline_week") or 0)
    open_ = not deadline or wk <= deadline
    off = bool(u.get("offseason"))     # off-season (season_state): only next-season terms, KEEPER_BASIS
    if off:
        open_ = False
    # ---- my keepers --------------------------------------------------------
    my_owned = L.R[me]["picks"]
    best = set(L.keepers_of(L.R[me]["players"], my_owned))
    reacq = reacquire_rounds(L, me, u)
    my_keepers = []
    for pid in L.R[me]["players"]:
        x = L.P[pid]
        if x["pos"] not in KP.POSITIONS:
            continue
        keepable = bool(x.get("keepable")) and bool(my_owned.get(x.get("keep_round") or -1))
        why = x.get("keep_why") or ""
        needs = None
        rq = None
        if x.get("keepable") and not my_owned.get(x.get("keep_round") or -1):
            needs = x["keep_round"]
            rq = next((q for q in reacq if q["round"] == needs), None)
            o = KP.ordinal(needs)
            why += f", but you've traded your {u['next_season']} {o}"
            if rq:
                kv = next((p["keeper_value"] for p in rq["players"] if p["id"] == pid), None)
                why += (f". Needs {KP.article(o)} {o}: trade for one (~{rq['cost']:.1f} next-season points, "
                        f"{rq['cost_now']:.1f} in trade value; {rq['holders_text']}); as {KP.article(o)} {o}-round "
                        f"keeper he's {kv:+.1f} over the pick"
                        + (" — not worth it" if not (rq["worth"] and pid in rq["keep"]) else
                           " — worth it" if rq["available"] else " — worth it, but no team can spare one"))
        entry = {"id": pid, "name": x["name"], "pos": x["pos"], "keep_round": x.get("keep_round"),
                 "keepable": keepable, "why": why + (" · one of your best two" if pid in best else ""),
                 "keeper_value": round(L.keeper_value(pid) if keepable else 0.0, 1)}
        if needs:
            entry["needs_pick"] = needs
            entry["reacquire"] = None if not rq else {
                "round": needs, "cost": rq["cost"], "cost_now": rq["cost_now"], "pick_value": rq["pick_value"],
                "keeper_value": next((p["keeper_value"] for p in rq["players"] if p["id"] == pid), None),
                "worth": bool(rq["worth"] and rq["available"] and pid in rq["keep"]),
                "holders_text": rq["holders_text"]}
        my_keepers.append(entry)
    my_keepers.sort(key=lambda k: (-k["keeper_value"], k["name"]))
    # ---- offers -------------------------------------------------------------
    tgt_out = []
    ideas = []
    if open_:
        for t in targets or []:
            pid = t if t in L.P else next((p for p, x in L.P.items() if x["name"].lower() == str(t).lower()), None)
            if not pid or pid not in by:
                continue
            owner = by[pid]["owner_roster"]
            if owner == me:
                continue
            offers = search(L, me, owner, by, must_get=(pid,))
            entry = {"player": {k: by[pid][k] for k in ("id", "name", "pos", "team", "owner_roster", "owner_name")},
                     "offers": [describe(L, me, owner, o, by, context) for o in offers]}
            if context_fn:
                try:
                    entry["context"] = context_fn(pid, L)
                except Exception as e:  # noqa: BLE001
                    entry["context"] = {"summary": f"Team context unavailable ({type(e).__name__})"}
            entry["value"] = {k: by[pid][k] for k in ("value", "ros_value", "keeper_value", "keep_round", "keepable", "why")}
            tgt_out.append(entry)
        weak = weak_positions(L, me)[:2]
        for rid in L.R:
            if rid == me:
                continue
            # Their surplus at my weak positions: players worth more on the chart than to their own lineup.
            theirs = [p for p in L.R[rid]["players"] if L.P[p]["pos"] in weak and p in by]
            if not theirs:
                continue
            for o in search(L, me, rid, by, their_pool=theirs, max_side=2, top=1, must_get=()):
                d = describe(L, me, rid, o, by, context)
                d["partner"] = {"roster": rid, "name": L.R[rid]["name"]}
                d["_score"] = o["my_gain"]
                ideas.append(d)
        ideas.sort(key=lambda d: -d.pop("_score"))
        ideas = ideas[:6]
        # Offers that bring back a pick a keeper of mine needs (only when keeping him on it pays).
        hunts = pick_hunts(L, me, reacq, by, context, open_)
        for q in reacq:
            if not q["worth"] or not q["available"]:
                continue
            q["offers"] = []
            # The best option from each of the three teams that cost me least (pick_hunt's order).
            h = hunts["rounds"].get(str(q["round"])) or {"teams": []}
            for t in [t for t in h["teams"] if t["options"] and not t.get("needs_for")][:3]:
                d = dict(t["options"][0])
                d.pop("kind", None)
                d["acquire_pick"] = q["round"]
                ideas.append(d)
                q["offers"].append({"partner": d["partner"]["name"], "give": [x["name"] for x in d["give"]],
                                    "my_gain": d["my_gain"], "their_gain": d["their_gain"]})
    # Sell when out (owner, 23 Dec 2026): regular season, trades open, under SELL_ODDS for the playoffs.
    sell = None
    if open_ and wk < int(u.get("playoff_start") or 15):
        sell = sell_block(L, me, by, context)
    if not open_:                   # trades closed: who holds each pick; off-season, offers on KEEPER_BASIS
        hunts = pick_hunts(L, me, reacq, by, context, open_, keeper=off)
    # ---- the rest --------------------------------------------------------------
    rep = report or {}
    past = rep.get("past_trades") or []
    notes = [
        f"Values are projected points over a waiver pickup, counted like the Waivers tab (rest of season, "
        + (f"Weeks 15–17 at {week_weight(PLAYOFF_WEEKS[0]):g}x). " if week_weight(PLAYOFF_WEEKS[0]) != 1.0
           else "every week counting the same). ")
        + f"A next-season keeper point counts {L.delta:.2f} of a point now "
        f"(from {u.get('delta_source') or 'default'}"
        + (f"; title odds alone would say {u['sims']['delta']:.2f}" if (u.get('sims') or {}).get('source') == 'league simulation'
           and u.get('delta_source', '').startswith("the league") else "") + ").",
        f"Offers keep the other side within {TOL_MIN:g} points or {round(TOL_PCT * 100)}% of what they give "
        f"by their own needs and playoff odds, and within {CHART_MIN:g} points or {round(CHART_PCT * 100)}% on the "
        f"chart, so they're realistic, not lopsided.",
        "Each team values rest-of-season points by how much they move its title odds: "
        + ", ".join(f"{L.R[r]['name']} {c:.1f}x" for r, c in sorted(L.c.items(), key=lambda kv: -kv[1])[:3])
        + " lead; " + ", ".join(f"{L.R[r]['name']} {c:.1f}x" for r, c in sorted(L.c.items(), key=lambda kv: kv[1])[:2])
        + " trail.",
        (f"A FAAB dollar is worth about {u['faab_per_dollar']:.2f} points now (the best waiver target's gain over "
         f"the league's average FAAB left)." if u["faab_per_dollar"] > 0 else
         "FAAB is worth next to nothing in a trade right now: no free agent beats your roster, and FAAB doesn't carry "
         "into next season."),
        "The chart is stored every week (trade_values_history.json, on the ledger branch in CI) and scored as the "
        "season goes on: rank correlation and error of each week's rest-of-season points a week against what the "
        "players then scored a game.",
        "K and DEF aren't in offers: they're streamed on waivers.",
    ]
    cal = rep.get("calibration") or {}
    if cal.get("text"):
        notes.append(cal["text"])
    acc = rep.get("accuracy_text")
    if acc:
        notes.append(acc)
    if off:
        notes.insert(0, KEEPER_BASIS)
    elif not open_:
        notes.insert(0, f"Trades are closed for {season}: the deadline was Week {deadline}.")
    picks = [{"round": r, "value": round(L.delta * v, 1)} for r, v in sorted(L.pv.items())]
    return {
        "deadline_week": deadline, "deadline_note": deadline_note(u), "season": season,
        "rules": list(KP.RULES) + [
            f"Trades are allowed through Week {deadline}; Sleeper holds each accepted trade for "
            f"{u.get('review_days', 0):g} day(s) of review before it processes.",
            "Draft picks can be traded (and surplus picks for FAAB).",
        ],
        "my_keepers": my_keepers,
        "chart": [{k: v for k, v in r.items() if k != "ros_pw"} for r in chart],
        "picks": picks, "faab_value_per_dollar": u["faab_per_dollar"],
        "targets": tgt_out, "ideas": ideas, "sell": sell, "past_trades": past, "notes": notes,
        "reacquire": reacq, "pick_hunt": hunts, "keeper_market": keeper_market(L, me), "deadline_utc": u.get("deadline_utc"), "accept_by_utc": accept_by(u),
    }


# ---------------------------------------------------------------------------
# Sell when out (owner, 23 Dec 2026: "Yes, under 10%"; reports/research_sell_when_out.md §2b, §3 job A,
# reports/sell_line_build.md)
# ---------------------------------------------------------------------------
SELL_ODDS = 0.10       # playoff odds under which Trades leads with a sell line (research §2b: break-even 0.73
                       # keeper points a chart point under 10%, and no team under 25% in Weeks 6-12 made it)
# What a point this season is worth to a team at these odds, against the average team (research §2b, cost on
# the owner's goals: under 2% 0.26x, 2-5% 0.34x, 5-10% about 0.5x); never under C_MIN, the engine's floor.
SELL_WEIGHT = ((0.02, 0.26), (0.05, 0.34), (SELL_ODDS, 0.50))
# Last-place odds added per chart point sold (research §2b: cost x last-place share / avoid_last's 0.5):
# under 2% 0.26e-3 x 99%, 2-5% 0.32e-3 x 64%, 5-10% 0.50e-3 x 36%; 31.5 points sold adds about 1.4 points.
SELL_LAST = ((0.02, 0.26e-3 * 0.99 / 0.5), (0.05, 0.32e-3 * 0.64 / 0.5), (SELL_ODDS, 0.50e-3 * 0.36 / 0.5))
SELL_N = 3             # offers under the line
SELL_TARGETS = 8       # keepers tried (spare ones first, then what each adds to my best two)
SELL_KEEP_MAX = 0.5    # a player of mine "has keeper value" from this many now-points (describe's keeper-chance bar)


def _band(table, p: float) -> float:
    return next((v for b, v in table if p < b), table[-1][1])


def sell_weight(p: float) -> float:
    """The measured weight of my rest-of-season point at playoff odds p (SELL_WEIGHT), floored at C_MIN."""
    return max(C_MIN, _band(SELL_WEIGHT, p))


def sell_odds_text(p: float) -> str:
    if p <= 0:
        return "Out of the playoff race"
    if p < 0.01:
        return "Under 1% for the playoffs"
    return f"{round(100 * p)}% for the playoffs"


def _pts_text(x: float) -> str:
    t = f"{x:.0f}" if x >= 1 else f"{x:.1f}"
    return f"{t} point" + ("" if t == "1" else "s")


def sell_words(p: float, give: list[str], get: str, next_pts: float, last_pts: float) -> str:
    """The line (model._say, two sentences, SAY_MAX): odds, the sale and what it adds next season, and its
    last-place cost, which is never the part that gives way (shorter deals are tried first)."""
    import model as MD
    import suggestions as SG
    nm = SG.short_names(list(give) + [get])
    sells = last_pts >= 0.05            # a bench player for a keeper sells no points: said as a trade
    cost = f"last-place odds up {_pts_text(last_pts)}" if sells else "last-place odds unchanged"
    verb = "Sell points for a keeper" if sells else "Trade for a keeper"
    deals = [f"{verb}: {' and '.join(nm(g) for g in give)} for {nm(get)} adds {next_pts:.0f} next season",
             f"{verb}: {nm(get)} adds {next_pts:.0f} next season",
             verb]
    text = ""
    for d in deals:
        text = MD._say(sell_odds_text(p), d, cost)
        if cost in text:
            return text
    return text


def sell_block(L: League, me: int, chart: dict, context: dict) -> dict | None:
    """board.trades.sell for a team under SELL_ODDS: a line and at most SELL_N offers from the trade
    search, giving only my players with rest-of-season value and no keeper value, for a keeper who would
    enter my best two (a team's spare keepers first, keepers.league_surplus). Fair by the search's
    realistic test and trade_tools.fair, with my side's points at sell_weight. No picks either way, so no
    offer names a pick a team needs. None when no such offer exists."""
    from trade_tools import fair
    p = L.R[me].get("playoff_prob")
    if p is None or p >= SELL_ODDS:
        return None
    roster, picks = frozenset(L.R[me]["players"]), tuple(sorted(L.R[me]["picks"].items()))
    mine = [q for q in roster if q in chart and L.P[q]["pos"] in TRADE_POS and (chart[q].get("ros_value") or 0) > 0
            and L.delta * L.keeper_value(q) < SELL_KEEP_MAX]
    if not mine:
        return None
    spare = {x["id"] for t in KP.league_surplus([{"roster_id": rid, "team": L.R[rid]["name"], "me": rid == me, **e}
                                                 for rid, e in keeper_table(L).items()]) if not t["me"]
             for x in t["players"]}
    base = L.next_value(roster, picks)
    cands = []
    for rid in sorted(L.R):
        if rid == me:
            continue
        for q in L.R[rid]["players"]:
            if q not in chart or L.P[q]["pos"] not in TRADE_POS or not L._kc(q):
                continue
            if q not in L.keepers_of(roster | {q}, dict(picks)):
                continue
            gain = L.next_value(roster | {q}, picks) - base
            if gain > 0:
                cands.append((q not in spare, -gain, q, rid))
    cands.sort()
    w = sell_weight(p)
    old = L.c.get(me, 1.0)
    L.c[me] = w
    L.__dict__.pop("_bf", None)       # before-trade values carry the weight
    found = []
    try:
        for _, _, q, rid in cands[:SELL_TARGETS]:
            for o in search(L, me, rid, chart, must_get=(q,), my_pool=mine, their_pool=[], max_side=2, top=3,
                            picks=False):
                ev = o["_ev"]
                if not fair(o["my_gain"], o["their_gain"]) or ev[me]["next"] <= 0:
                    continue
                if q not in L.keepers_of(ev[me]["after"], ev[me]["owned"]):
                    continue
                sold = max(0.0, -ev[me]["ros"] / w)          # chart points this season, unweighted
                # The words in the line's units: my_ros in lineup points as the chart counts them (not at
                # my weight), next season in keeper points (the line's "adds N next season"), so the
                # card's "next season +N" is the line's N, never a second number for it in now-points.
                nxt_pts = round(ev[me]["next"] / L.delta, 1) if L.delta else 0.0
                d = describe(L, me, rid, dict(o, my_ros=round(ev[me]["ros"] / w, 1), my_keeper=nxt_pts),
                             chart, context)
                d["my_keeper"] = o["my_keeper"]                # the data field stays in now-points
                d["partner"] = {"roster": rid, "name": L.R[rid]["name"]}
                d["spare"] = q in spare
                d["next_pts"] = nxt_pts
                d["last_pts"] = round(100 * _band(SELL_LAST, p) * sold, 1)
                d["_key"] = (not d["spare"], -o["my_gain"])
                found.append(d)
                break
    finally:
        L.c[me] = old
        L.__dict__.pop("_bf", None)
    if not found:
        return None
    found.sort(key=lambda d: d.pop("_key"))
    found = found[:SELL_N]
    top = found[0]
    give = [x["name"] for x in top["give"] if x["kind"] == "player"]
    get = next(x["name"] for x in top["get"] if x["kind"] == "player")
    return {"playoff_prob": round(p, 3),
            "line": sell_words(p, give, get, top["next_pts"], top["last_pts"]),
            "offers": found}


def accept_by(u: dict) -> str | None:
    """The latest a trade should be accepted to clear review before the lock (UTC ISO)."""
    end = u.get("deadline_utc")
    if not end or (u.get("deadline_week") and u["week"] > u["deadline_week"]):
        return None
    return (datetime.fromisoformat(end) - timedelta(days=float(u.get("review_days") or 0))).isoformat()


def reacquire_rounds(L: League, me: int, u: dict, keep: int = 2) -> list[dict]:
    """Rounds where a keeper of mine needs a pick I've traded away, and whether
    trading one back pays (keepers.reacquire, valued through League.next_value):
        gain = next value with k more picks there - next value now - k x cost
    next_value counts the pick itself and the best two keepers it allows; the
    cost is the chart's pick value x the league's pick price (pick_market).
    Next-season points; cost_now/gain_now are x delta (trade value today)."""
    r = L.R[me]
    owned = dict(r["picks"])
    roster = frozenset(r["players"])
    need: dict = {}
    for pid in r["players"]:
        x = L.P.get(pid) or {}
        rnd = x.get("keep_round")
        if x.get("keepable") and rnd and not owned.get(rnd) and rnd in L.pv:
            need.setdefault(rnd, []).append(pid)
    ratio = float((u.get("pick_market") or {}).get("ratio") or 1.0)
    n_mkt = int((u.get("pick_market") or {}).get("n") or 0)
    base = L.next_value(roster, tuple(sorted(owned.items())))
    nxt = u.get("next_season")
    out = []
    for rnd, pids in sorted(need.items()):
        pv = L.pv[rnd]
        cost = pv * ratio
        best = None
        for k in range(1, min(len(pids), keep) + 1):
            own2 = {**owned, rnd: owned.get(rnd, 0) + k}
            v = L.next_value(roster, tuple(sorted(own2.items())))
            who = [p for p in L.keepers_of(roster, own2) if p in pids]
            gain = v - base - k * cost
            if len(who) >= k and (best is None or gain > best["gain"] + 1e-9):
                best = {"k": k, "gain": gain, "who": who}
        holders = sorted(({"roster_id": rid, "team": x["name"], "n": x["picks"].get(rnd, 0)}
                          for rid, x in L.R.items() if rid != me and x["picks"].get(rnd, 0) > 0),
                         key=lambda h: (-h["n"], h["roster_id"]))
        players = sorted(({"id": p, "name": L.P[p]["name"], "pos": L.P[p]["pos"], "par": round(L.P[p]["par"], 1),
                           "keeper_value": round(L.P[p]["par"] - pv, 1)} for p in pids),
                         key=lambda p: -p["keeper_value"])
        worth = bool(best and best["gain"] > 0)
        o = KP.ordinal(rnd)
        free = KP.mark_holders(holders, keeper_table(L), rnd)     # a holder that needs its only one isn't named
        available = bool(free) or not holders
        ht = KP.holders_text(free) if available else KP.NO_SPARE
        price = (f"; the league's {n_mkt} pick-only trades went at {ratio:.2f}x the chart"
                 if n_mkt >= KP.MARKET_MIN_TRADES else "")
        if worth and not available:
            text = KP.no_spare_text(nxt, rnd, [p for p in players if p["id"] in best["who"]], holders)
        elif worth:
            kept = [p for p in players if p["id"] in best["who"]]
            text = (f"Trade for {'a' if best['k'] == 1 else 'two'} {nxt} {o}{'' if best['k'] == 1 else 's'} ({ht}) — "
                    f"worth it: " + " and ".join(f"{p['name']} as a {o}-round keeper is {p['keeper_value']:+.1f} "
                                                f"over the pick" for p in kept)
                    + f"; {KP.article(o)} {o} costs about {cost:.1f} next-season points ({L.delta * cost:.1f} in "
                      f"today's trade value{price}), so the trade gains {best['gain']:+.1f}.")
        else:
            lead = players[0]
            text = (f"Not worth trading for {KP.article(str(nxt))} {nxt} {o}: {lead['name']} as {KP.article(o)} {o}-round "
                    f"keeper is {lead['keeper_value']:+.1f} over the pick"
                    + ("" if best else ", not enough to make your best two")
                    + f"; {KP.article(o)} {o} costs about {cost:.1f} next-season points"
                    + (f" ({price[2:]})" if price else "") + ".")
        out.append({"round": rnd, "season": nxt, "players": players, "picks_needed": best["k"] if best else 1,
                    "keep": best["who"] if best else [], "pick_value": round(pv, 1), "cost": round(cost, 1),
                    "cost_now": round(L.delta * cost, 1), "ratio": round(ratio, 3), "market_trades": n_mkt,
                    "gain": round(best["gain"], 1) if best else None,
                    "gain_now": round(L.delta * best["gain"], 2) if best else None, "worth": worth,
                    "available": available,
                    "holders": holders, "holders_text": ht, "text": text})
    out.sort(key=lambda q: -(q["gain"] if q["gain"] is not None else -1e9))
    return out


PICK_FAIR = 0.95   # a pick-only offer must give them at least this share of the chart value they give up


def _pick_options(L: League, me: int, rid: int, rnd: int, chart: dict) -> dict:
    """The best way to get team `rid`'s pick in round `rnd` (next season), per currency:
    {"faab": o, "picks": o, "player": o} (each only when one passes).
    - FAAB: the smallest amount (in FAAB_STEP) they'd accept. FAAB is worth nothing to me once
      the season ends, so it's the cheapest currency for a keeper pick.
    - Picks: one or two of mine, giving them PICK_FAIR of the chart value they give up
      (the league trades picks at about chart value).
    - Player: one of mine (the usual tolerance and chart floor, _realistic)."""
    mine = [k for k, n in sorted(L.R[me]["picks"].items()) for _ in range(n)]
    pairs = sorted(set(itertools.combinations(mine, 2)))
    singles = sorted(set((k,) for k in mine))
    my_pool = sorted([p for p in L.R[me]["players"] if L.P.get(p, {}).get("pos") in TRADE_POS and p in chart],
                     key=lambda p: -chart[p]["value"])[:MY_POOL]
    best: dict = {}

    def keep(kind, o):
        if kind not in best or _rank(o) > _rank(best[kind]):
            best[kind] = o

    for my_picks in singles + pairs:
        if rnd in my_picks:
            continue
        ev = L.evaluate(me, rid, [], [], my_picks_out=tuple(my_picks), their_picks_out=(rnd,))
        if ev is None:
            continue
        o = _offer(L, me, rid, [], [], ev, chart, my_picks=tuple(my_picks), their_picks=(rnd,))
        if sum(L.pv.get(k, 0.0) for k in my_picks) >= PICK_FAIR * L.pv.get(rnd, 0.0) and \
                o["my_gain"] > 0 and o["their_gain"] >= -o["_tol"]:
            keep("picks", o)
    for p in my_pool:
        ev = L.evaluate(me, rid, [p], [], their_picks_out=(rnd,))
        if ev is None:
            continue
        o = _offer(L, me, rid, [p], [], ev, chart, their_picks=(rnd,))
        if _realistic(o):
            keep("player", o)
    have = float(L.R[me].get("faab", 0) or 0)
    amt = FAAB_STEP
    while amt <= have + 1e-9:
        ev = L.evaluate(me, rid, [], [], their_picks_out=(rnd,), my_faab=amt)
        if ev is not None:
            o = _offer(L, me, rid, [], [], ev, chart, their_picks=(rnd,), my_faab=amt)
            if o["my_gain"] > 0 and o["their_gain"] >= -o["_tol"]:
                best["faab"] = o          # the smallest amount that works
                break
            if o["my_gain"] <= 0:
                break                     # paying more only makes it worse for me
        amt += FAAB_STEP
    return best


KIND_LABEL = {"faab": "FAAB", "picks": "a pick swap", "player": "a player"}


def keeper_table(L: League) -> dict:
    """{roster_id: keepers.team_keepers(...)}: every team's keeper count on the engine's values
    (the same function the League tab's table uses), once a League."""
    if not hasattr(L, "_kt"):
        L._kt = {rid: KP.team_keepers(
            [{**k, "name": L.P[k["id"]]["name"], "pos": L.P[k["id"]]["pos"]}
             for k in (L._kc(p) for p in r["players"]) if k], dict(r["picks"])) for rid, r in L.R.items()}
    return L._kt


KEEPER_BASIS = ("After the season a trade is valued on next-season terms only: a player counts his keeper "
                "value (points above replacement over the pick his round costs the team keeping him), a pick "
                "its chart value, FAAB 0 and rest-of-season points 0.")
MARKET_PICKS = 2    # picks of mine in one off-season offer for a surplus keeper


def keeper_market(L: League, me: int) -> dict:
    """Sellers after the season (owner, 2 Dec 2026): teams with more keeper-worthy players than the
    two they can keep, and for each such player on another team the cheapest fair way for me to
    get him, on KEEPER_BASIS (League.next_value on both sides: picks at chart value plus the best
    two keepers the picks allow; no FAAB, no rest-of-season points, no roster limits).
    An offer is one or two of my picks; it must gain me something, not cost them, and pass the
    trade engine's fairness rule (trade_tools.fair); of those, the one that leaves me the most."""
    from trade_tools import fair
    table = keeper_table(L)
    nxt = L.u.get("next_season")

    def tup(d):
        return tuple(sorted((r, n) for r, n in d.items() if n > 0))
    my_roster, my_picks = frozenset(L.R[me]["players"]), dict(L.R[me]["picks"])
    base_me = L.next_value(my_roster, tup(my_picks))
    held = [r for r, n in sorted(my_picks.items()) for _ in range(n)]
    gives = sorted({c for k in range(1, MARKET_PICKS + 1) for c in itertools.combinations(held, k)})
    sellers = KP.league_surplus([{"roster_id": rid, "team": L.R[rid]["name"], "me": rid == me, **e}
                                 for rid, e in table.items()])
    for t in sellers:
        if t["me"]:
            continue
        their_roster, their_picks = frozenset(L.R[t["roster_id"]]["players"]), dict(L.R[t["roster_id"]]["picks"])
        base_them = L.next_value(their_roster, tup(their_picks))
        for p in t["players"]:
            best, wanted = None, False
            for give in gives:
                mp, tp = dict(my_picks), dict(their_picks)
                for r in give:
                    mp[r] -= 1
                    tp[r] = tp.get(r, 0) + 1
                mg = L.next_value(my_roster | {p["id"]}, tup(mp)) - base_me
                tg = L.next_value(their_roster - {p["id"]}, tup(tp)) - base_them
                wanted = wanted or mg > 0
                if mg > 0 and tg >= 0 and fair(mg, tg) and (best is None or mg > best["my_gain"] + 1e-9):
                    best = {"give": [{"kind": "pick", "round": r, "name": f"{nxt} round {r}"} for r in give],
                            "my_gain": round(mg, 1), "their_gain": round(tg, 1)}
            p["offer"] = best
            p["offer_note"] = (None if best else "no fair pick offer" if wanted else
                               "not worth a pick to you")
    return {"basis": KEEPER_BASIS, "sellers": sellers}


def keeper_pick_options(L: League, me: int, rid: int, rnd: int) -> list[dict]:
    """Off-season ways to get team rid's pick in round rnd of next season's draft, on KEEPER_BASIS
    (League.next_value on both sides: picks at chart value plus the best two keepers the picks allow;
    FAAB 0, rest of season 0): the best pick swap (one or two of my picks) and the best player of mine
    (at keeper value), each fair by trade_tools.fair and costing them nothing. Same answer every run."""
    from trade_tools import fair
    nxt = L.u.get("next_season")

    def tup(d):
        return tuple(sorted((r, n) for r, n in d.items() if n > 0))
    my_roster, my_picks = frozenset(L.R[me]["players"]), dict(L.R[me]["picks"])
    th_roster, th_picks = frozenset(L.R[rid]["players"]), dict(L.R[rid]["picks"])
    base_me, base_th = L.next_value(my_roster, tup(my_picks)), L.next_value(th_roster, tup(th_picks))
    got_me, got_th = dict(my_picks), dict(th_picks)
    got_me[rnd] = got_me.get(rnd, 0) + 1
    got_th[rnd] -= 1
    pick_row = {"kind": "pick", "id": f"{nxt}-R{rnd}", "name": f"{nxt} round {rnd}", "pos": None, "round": rnd,
                "amount": None}

    def row(kind, give, mg, tg):
        return {"kind": kind, "give": give, "get": [dict(pick_row)], "my_gain": round(mg, 1), "my_ros": 0.0,
                "my_keeper": round(mg, 1), "their_gain": round(tg, 1), "their_ros": 0.0,
                "their_keeper": round(tg, 1), "favours": favours(mg, tg),
                "partner": {"roster": rid, "name": L.R[rid]["name"]},
                "why": f"On next-season terms: you {mg:+.1f}, {L.R[rid]['name']} {tg:+.1f}."}
    out = []
    held = [r for r, n in sorted(my_picks.items()) if r != rnd for _ in range(n)]
    best = None
    for give in sorted({c for k in range(1, MARKET_PICKS + 1) for c in itertools.combinations(held, k)}):
        mp, tp = dict(got_me), dict(got_th)
        for r in give:
            mp[r] -= 1
            tp[r] = tp.get(r, 0) + 1
        mg, tg = L.next_value(my_roster, tup(mp)) - base_me, L.next_value(th_roster, tup(tp)) - base_th
        if mg > 0 and tg >= 0 and fair(mg, tg) and (best is None or mg > best[0] + 1e-9):
            best = (mg, tg, give)
    if best:
        out.append(row("picks", [{"kind": "pick", "id": f"{nxt}-R{r}", "name": f"{nxt} round {r}", "pos": None,
                                  "round": r, "amount": None} for r in best[2]], best[0], best[1]))
    best = None
    for p in sorted(my_roster):
        if not L._kc(p):
            continue
        mg = L.next_value(my_roster - {p}, tup(got_me)) - base_me
        tg = L.next_value(th_roster | {p}, tup(got_th)) - base_th
        if mg > 0 and tg >= 0 and fair(mg, tg) and (best is None or mg > best[0] + 1e-9):
            best = (mg, tg, p)
    if best:
        p = best[2]
        out.append(row("player", [{"kind": "player", "id": p, "name": L.P[p]["name"], "pos": L.P[p]["pos"],
                                   "round": None, "amount": None}], best[0], best[1]))
    out.sort(key=lambda d: (-d["my_gain"], -d["their_gain"], d["kind"]))
    return out


def pick_hunt(L: League, me: int, rnd: int, chart: dict, context: dict, open_: bool,
              q: dict | None = None, keeper: bool = False) -> dict:
    """The Trades tab's "Get a pick" segment for one round of next season's draft (owner, 29 Nov:
    "trades where the priority is a pick, not a player"; any round can be chosen): every team
    holding that pick, with the cheapest fair way to get it from each (FAAB, a pick swap, a
    player), cheapest for me first. `q` (reacquire_rounds) adds which keeper of mine needs it.
    A holder that needs its only pick in the round for one of its own best two keepers
    (keeper_table) is marked "needs_for" and ranks last: the least likely yes. The rest are "spare"."""
    nxt = L.u.get("next_season")
    teams = []
    for rid, r in sorted(L.R.items()):
        if rid == me or r["picks"].get(rnd, 0) < 1:
            continue
        ct = context.get(rid, {})
        row = {"roster": rid, "name": r["name"], "n": r["picks"].get(rnd, 0), "record": ct.get("record"),
               "playoff_prob": round(ct.get("playoff_prob") or 0.0, 3), "options": []}
        if open_:
            opts = _pick_options(L, me, rid, rnd, chart)
            for kind in ("faab", "picks", "player"):
                if kind in opts:
                    d = describe(L, me, rid, opts[kind], chart, context)
                    d["kind"] = kind
                    d["partner"] = {"roster": rid, "name": r["name"]}
                    row["options"].append(d)
            # Cheapest for me first: the most I keep (my gain), then the likelier yes (their gain).
            row["options"].sort(key=lambda d: (-d["my_gain"], -d["their_gain"]))
        elif keeper:                # off-season: pick swaps and players at keeper value, no FAAB
            row["options"] = keeper_pick_options(L, me, rid, rnd)
        teams.append(row)
    teams.sort(key=lambda t: (not t["options"], -(t["options"][0]["my_gain"] if t["options"] else 0),
                              -(t["options"][0]["their_gain"] if t["options"] else 0), -t["n"]))
    free = KP.mark_holders(teams, keeper_table(L), rnd)           # the ones that need it go last
    for t in teams:
        t["mark"] = KP.needs_text(t["needs_for"]) if t.get("needs_for") else "spare"
        if t.get("needs_for"):
            for d in t["options"]:
                d["why"] += f" {t['name']} {t['mark']}: a likely no."
    o = KP.ordinal(rnd)
    who = sorted((q or {}).get("players") or [], key=lambda p: -p["keeper_value"])
    lines = [f"{p['name']} as {KP.article(o)} {o}-round keeper: {p['keeper_value']:+.1f} over the pick"
             + (" (worth it)" if p["id"] in ((q or {}).get("keep") or []) and q.get("worth") else " (not worth it)")
             for p in who]
    best = next((t for t in teams if t["options"]), None)
    held = sum(t["n"] for t in teams)
    if not teams:
        head = f"No other team holds a {nxt} {o}."
    elif not free:
        head = f"No team can spare a {nxt} {o}: each holder needs its only one for a keeper of its own."
    elif not open_ and not keeper:
        head = f"Closed until the off-season; {held} {nxt} {o}{'s' if held > 1 else ''} held by other teams."
    elif best:
        b0 = best["options"][0]
        give = " + ".join(x["name"] for x in b0["give"]) or "nothing"
        head = f"Cheapest: {give} to {best['name']} (you {b0['my_gain']:+.1f}, them {b0['their_gain']:+.1f})."
        if best.get("needs_for"):
            head += f" But {best['name']} {best['mark']}."
    else:
        head = f"No fair offer for a {nxt} {o} from what you have."
    return {"round": rnd, "season": nxt, "label": f"{nxt} {o}", "pick_value": round(L.pv.get(rnd, 0.0), 1),
            "worth": (q or {}).get("worth"), "keep": (q or {}).get("keep") or [], "players": who,
            "cost": (q or {}).get("cost"), "lines": lines, "head": head, "teams": teams, "open": open_ or keeper,
            **({"basis": KEEPER_BASIS} if keeper else {})}


def pick_hunts(L: League, me: int, reacq: list[dict], chart: dict, context: dict, open_: bool,
               keeper: bool = False) -> dict:
    """Every round of next season's draft another team holds; the default is the round a keeper
    of mine needs (the worth-it one first), else none."""
    rounds = sorted({rnd for rid, r in L.R.items() if rid != me for rnd, n in r["picks"].items() if n > 0})
    by_q = {q["round"]: q for q in reacq}
    out = {str(rnd): pick_hunt(L, me, rnd, chart, context, open_, by_q.get(rnd), keeper) for rnd in rounds}
    need = [q["round"] for q in sorted(reacq, key=lambda q: not q["worth"])]
    notes = [KEEPER_BASIS] if keeper else []
    if not keeper and (L.u.get("faab_per_dollar") or 0) <= 0:
        notes.append("FAAB is worth about nothing to other teams this late by our values (no waiver pickup beats a "
                     "roster by enough), so no FAAB offer clears their side; the offers use players.")
    notes.append("A pick swap must give them about chart value (the league trades picks near the chart); two of your "
                 "later picks usually cost you more than the one you get.")
    return {"rounds": out, "default": need[0] if need else None, "need": need, "notes": notes}


def deadline_note(u: dict) -> str:
    dl = u.get("deadline_week")
    if not dl:
        return "This league has no trade deadline."
    if u["week"] > dl:
        return f"The Week {dl} trade deadline has passed."
    end = u.get("deadline_utc")
    rev = u.get("review_days", 0)
    if not end:
        return f"Week {dl} is the last trade week."
    from sources import sast
    t = datetime.fromisoformat(end)
    accept = t - timedelta(days=rev)
    return (f"Week {dl} is the last trade week: Sleeper locks trades when Week {dl}'s last game ends "
            f"(about {sast(t)} SAST). With the league's {rev:g}-day review, get a trade accepted by about "
            f"{sast(accept)} SAST to be safe; in 2023 a trade accepted before the lock still went through after Monday night.")
