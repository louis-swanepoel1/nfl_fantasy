"""Trade tools for the Trades tab (standard library only at runtime):

1. Suggested trades: for every other team, the best realistic offers (1-3
   players a side, with or without a pick or FAAB) ranked by my gain, each
   tagged with why: a weak starting slot, the playoff Weeks 15-17, buy-low /
   sell-high against FantasyPros' rest-of-season ranks (display only), keeper
   upside for 2027, or consolidation (2-for-1 frees a bench spot).
2. Search ("who I want"): for every QB/RB/WR/TE on another roster, the top 3
   realistic offers to get him, or why there's none (what he's worth to them
   against my best package).
3. Analyser ("someone offers me one"): the page evaluates any trade itself.
   `engine()` exports what the page needs (per player per remaining week the
   mean projection, positions, locks, IR eligibility and keeper rows; rosters,
   slots, replacement levels, contention weights, pick and FAAB values), and
   the page's JS mirrors trades.League.evaluate plus `analyse()` below.
   tests/test_trade_tools.py runs the JS (extracted from index.html) under
   Node on fixtures and checks it against this Python.

Everything runs on one League built from the universe rounded the way it's
exported (`rounded`), so the page and the board agree to the cent.

Same currency and realism rules as trades.py: points over a waiver pickup,
playoff weeks 1.5x, weighted by title-odds leverage, keeper value x delta; an
offer must gain me points and cost the other side no more than
trades.tolerance() by its own values and trades.chart_floor() on the chart.

    trade_tools.tools_block(u, block, experts)   # hook in trades.trades_block
"""
from __future__ import annotations

import copy
import itertools
import math
import statistics
import time

import lineup as LU
import trades as T

ACCEPT_MIN = 1.0       # accept when the trade gains me at least this many points
COUNTER_MIN = 8.0      # no counter for an offer that costs me more than this ...
COUNTER_PCT = 0.25     # ... or this share of what I give (chart): decline
FAAB_MAX_ASK = 100     # counters ask for at most this much FAAB
RIDE_ALONG = 4         # their other players who can join a target (top by chart)
EVAL_CAP = 36          # packages evaluated per set of players I get (closest on the chart first)
BAL_TOP = 2            # packages per target tried with a pick or FAAB added
TOP_SEARCH = 3         # offers per searched player
SUGGEST_N = 3          # suggested trades shown (owner, Nov 2026: only 3, concise)
PER_TEAM = 2           # ... at most this many with one team
RANK_GAP = 6           # positional places between our rank and FantasyPros' for buy-low / sell-high
PLAYOFF_NOTE = 3.0     # playoff-week lineup points for the "playoffs" tag
KEEPER_NOTE = 3.0      # keeper points (x delta) for the "keeper" tag
TIME_BUDGET = 25.0     # seconds: the search stops early (and says so) past this
CATS = ("need", "playoffs", "buy_low", "sell_high", "keeper", "consolidation")
CAT_LABEL = {"need": "Fills a weak spot", "playoffs": "Playoff weeks", "buy_low": "Buy low", "sell_high": "Sell high",
             "keeper": "Keeper upside", "consolidation": "Frees a bench spot"}


# ---------------------------------------------------------------------------
# The exported universe
# ---------------------------------------------------------------------------
def rounded(u: dict) -> dict:
    """The universe with every number rounded as the page receives it."""
    v = copy.deepcopy(u)
    for x in v["players"].values():
        wk = x.get("weekly") if isinstance(x.get("weekly"), dict) else {}
        x["weekly"] = {int(w): (None if p is None else round(float(p), 2)) for w, p in wk.items()}
        x["par"] = round(float(x.get("par") or 0.0), 2)
    v["repl"] = {k: round(float(x), 2) for k, x in v["repl"].items()}
    v["c"] = {int(k): round(float(x), 3) for k, x in v["c"].items()}
    v["delta"] = round(float(v["delta"]), 4)
    v["faab_per_dollar"] = round(float(v.get("faab_per_dollar") or 0.0), 4)
    v["pick_value"] = {int(k): round(float(x), 2) for k, x in v["pick_value"].items()}
    v["rosters"] = {int(k): r for k, r in v["rosters"].items()}
    for r in v["rosters"].values():
        r["faab"] = round(float(r.get("faab") or 0.0), 2)
        r["picks"] = {int(k): int(n) for k, n in (r.get("picks") or {}).items()}
    return v


def engine(L: T.League, chart: dict) -> dict:
    """What the page's analyser needs, compact (short keys, weekly as arrays)."""
    W = L.weeks
    P = {}
    for pid, x in L.P.items():
        row = {"n": x["name"], "p": x["pos"], "t": x.get("team"), "w": [x["weekly"].get(w) for w in W]}
        if x.get("delivered"):
            row["d"] = 1      # later weeks carry the delivery factor (Future lineups reads if-plays)
        if x.get("locked"):
            row["lk"] = 1
        if x.get("ir_ok"):
            row["ir"] = 1
        if x.get("keepable") and x.get("keep_round"):
            row["kr"] = x["keep_round"]
            row["par"] = x["par"]
        if pid in chart:
            row["v"] = chart[pid]["value"]
        P[pid] = row
    R = {}
    for rid, r in L.R.items():
        R[str(rid)] = {"n": r["name"], "pl": list(r["players"]), "rs": list(r.get("reserve") or []),
                       "f": r.get("faab", 0), "pk": {str(k): n for k, n in sorted(r["picks"].items())},
                       "rec": r.get("record")}
    u = L.u
    return {"v": 1, "weeks": W, "cur": L.cur, "slots": L.slots, "active_max": u["active_max"], "ir_max": u["ir_max"],
            "repl": L.repl, "c": {str(k): v for k, v in L.c.items()}, "delta": L.delta,
            "fpd": u["faab_per_dollar"], "pv": {str(k): v for k, v in sorted(L.pv.items())},
            "me": int(u["my_roster"]), "next_season": u.get("next_season"), "playoff_weeks": list(T.PLAYOFF_WEEKS),
            "playoff_weight": T.PLAYOFF_WEIGHT, "tol_min": T.TOL_MIN, "tol_pct": T.TOL_PCT,
            "even_min": T.EVEN_MIN, "even_pct": T.EVEN_PCT,
            "accept_min": ACCEPT_MIN, "counter_min": COUNTER_MIN, "counter_pct": COUNTER_PCT,
            "faab_step": T.FAAB_STEP, "faab_max_ask": FAAB_MAX_ASK, "players": P, "rosters": R}


# ---------------------------------------------------------------------------
# Lineups with the players named (same fill as trades.lineup_points)
# ---------------------------------------------------------------------------
def lineup_assign(cands: list[tuple[str, str, float]], slots: list[str], repl: dict, floors=None) -> tuple[float, list]:
    """(total, [(slot, pid or None, points)]) from (pid, pos, points) candidates.
    floors: lineup.slot_floors(slots, repl), when the caller keeps it (a loop over weeks)."""
    good = sorted((c for c in cands if c[2] is not None and c[2] > 0), key=lambda c: c[0])  # ties by id, as on the page
    vals = [c[2] for c in good]
    if floors is None and repl:
        floors = LU.slot_floors(slots, repl)                     # a slot is worth at least a waiver pickup
    total, picks = LU.pick_total(slots, [c[1] for c in good], vals, floors=floors)
    return total, [(slots[j], good[picks[j]][0], vals[picks[j]]) if picks[j] >= 0
                   else (slots[j], None, floors[j] if floors else 0.0)
                   for j in LU.fill_order(slots)]                # rows in seating order, as on the page


def starters(L: T.League, roster, current=None) -> dict:
    """{week: set of my starters} (the current week from `current` when given)."""
    out = {}
    floors = LU.slot_floors(L.slots, L.repl) if L.repl else None
    for w in L.weeks:
        ros = current if (w == L.cur and current is not None) else roster
        c = [(p, L.P[p]["pos"], L.P[p]["weekly"].get(w)) for p in ros if p in L.P and L.P[p]["pos"] in T.TRADE_POS]
        out[w] = {pid for _, pid, _ in lineup_assign(c, L.slots, L.repl, floors)[1] if pid}
    return out


def week_points(L: T.League, roster, current=None) -> dict:
    out = {}
    for w in L.weeks:
        ros = current if (w == L.cur and current is not None) else roster
        c = [(L.P[p]["pos"], L.P[p]["weekly"].get(w)) for p in ros if p in L.P and L.P[p]["pos"] in T.TRADE_POS]
        out[w] = T.lineup_points(c, L.slots, L.repl)
    return out


def _current_after(L: T.League, rid: int, send, recv, drops) -> frozenset:
    lk = L._locked()
    before = frozenset(L.R[rid]["players"])
    cur = (before - {p for p in send if p not in lk}) | {p for p in recv if p not in lk}
    return frozenset(cur - set(drops))


# ---------------------------------------------------------------------------
# The analyser (mirrored in index.html: ttAnalyse)
# ---------------------------------------------------------------------------
def _chart_v(L, chart, pid):
    return (chart.get(pid) or {}).get("value", 0.0) if chart else 0.0


def given_value(L: T.League, chart: dict, players, picks, faab) -> float:
    """Chart value of one side of a trade (players + picks x delta + FAAB)."""
    return (sum(_chart_v(L, chart, p) for p in players) + sum(L.delta * L.pv.get(r, 0.0) for r in picks)
            + L.u["faab_per_dollar"] * faab)


def _gains(L, me, them, give, get, mp, tp, mf, tf):
    ev = L.evaluate(me, them, list(give), list(get), tuple(mp), tuple(tp), mf, tf)
    if ev is None:
        return None
    return ev, ev[me]["ros"] + ev[me]["next"], ev[them]["ros"] + ev[them]["next"]


def counter(L: T.League, me: int, them: int, give, get, mp=(), tp=(), mf=0.0, tf=0.0, chart=None) -> dict | None:
    """One change to an offer that makes it gain me ACCEPT_MIN while they lose no
    more than trades.tolerance(what they give): drop one of my players, add one
    of theirs (top 6 on the chart), add one of their picks, or ask for FAAB.
    The one they'd like best (their gain) wins; ties go to the earlier kind."""
    give, get, mp, tp = list(give), list(get), list(mp), list(tp)
    trials = []
    if len(give) + len(mp) + (1 if mf else 0) > 1:
        for p in give:
            trials.append(("drop_give", p, [q for q in give if q != p], get, mp, tp, mf, tf))
    theirs = sorted([p for p in L.R[them]["players"] if p not in get and L.P.get(p, {}).get("pos") in T.TRADE_POS],
                    key=lambda p: (-_chart_v(L, chart, p), p))[:6]
    for p in theirs:
        trials.append(("add_get", p, give, get + [p], mp, tp, mf, tf))
    held = dict(L.R[them]["picks"])
    for r in tp:
        held[r] = held.get(r, 0) - 1
    for r in sorted(k for k, n in held.items() if n > 0):
        trials.append(("add_pick", r, give, get, mp, tp + [r], mf, tf))
    best = None
    base = _gains(L, me, them, give, get, mp, tp, mf, tf)
    per = L.c.get(me, 1.0) * L.u["faab_per_dollar"]
    if base is not None and per > 0 and base[1] < ACCEPT_MIN:
        need = int(math.ceil((ACCEPT_MIN - base[1]) / per / T.FAAB_STEP - 1e-9) * T.FAAB_STEP)
        room = L.R[them].get("faab", 0) - tf
        if 0 < need <= min(room, FAAB_MAX_ASK):
            trials.append(("add_faab", need, give, get, mp, tp, mf, tf + need))
    for kind, what, g, r, a, b, f1, f2 in trials:
        res = _gains(L, me, them, g, r, a, b, f1, f2)
        if res is None:
            continue
        _, mg, tg = res
        tol = T.tolerance(given_value(L, chart or {}, r, b, f2))
        if mg >= ACCEPT_MIN and tg >= -tol and (best is None or tg > best["their_gain"] + 1e-9):
            best = {"kind": kind, "what": what, "give": g, "get": r, "my_picks": a, "their_picks": b,
                    "my_faab": f1, "their_faab": f2, "my_gain": round(mg, 2), "their_gain": round(tg, 2)}
    return best


def analyse(L: T.League, me: int, them: int, give=(), get=(), mp=(), tp=(), mf=0.0, tf=0.0,
            chart: dict | None = None, with_counter: bool = True) -> dict:
    """Both sides' gains, a verdict (accept / counter / decline) and why."""
    give, get = list(give), list(get)
    res = _gains(L, me, them, give, get, mp, tp, mf, tf)
    if res is None:
        return {"legal": False, "verdict": "decline", "why": "Not a legal trade: a roster couldn't fill its starting "
                "QB/RB/WR/TE slots, a pick or the FAAB isn't theirs to send, or a player isn't on that roster."}
    ev, mg, tg = res
    out = {"legal": True, "my_gain": round(mg, 2), "my_ros": round(ev[me]["ros"], 2), "my_keeper": round(ev[me]["next"], 2),
           "their_gain": round(tg, 2), "their_ros": round(ev[them]["ros"], 2), "their_keeper": round(ev[them]["next"], 2),
           "favours": T.favours(mg, tg), "drops_me": list(ev[me]["drops"]), "drops_them": list(ev[them]["drops"])}
    before = frozenset(L.R[me]["players"])
    after = ev[me]["after"]
    cur_after = _current_after(L, me, give, get, ev[me]["drops"])
    sb, sa = starters(L, before, before), starters(L, after, cur_after)
    pb, pa = week_points(L, before, before), week_points(L, after, cur_after)
    ins, outs = {}, {}
    for w in L.weeks:
        for p in sa[w] - sb[w]:
            ins[p] = ins.get(p, 0) + 1
        for p in sb[w] - sa[w]:
            outs[p] = outs.get(p, 0) + 1
    out["starts_in"] = sorted(([p, n] for p, n in ins.items()), key=lambda x: (-x[1], x[0]))
    out["starts_out"] = sorted(([p, n] for p, n in outs.items()), key=lambda x: (-x[1], x[0]))
    out["weekly"] = [[w, round(pa[w] - pb[w], 2)] for w in L.weeks]
    out["playoffs"] = round(sum(pa[w] - pb[w] for w in L.weeks if w in T.PLAYOFF_WEEKS), 2)
    kb, ka = L.keepers_change(ev[me], me)
    out["keepers_before"], out["keepers_after"] = kb, ka
    room = max(COUNTER_MIN, COUNTER_PCT * given_value(L, chart or {}, give, mp, mf))
    out["counter_room"] = round(room, 2)
    c = None
    if mg >= ACCEPT_MIN:
        v = "accept"
    elif mg <= -room:
        v = "decline"
    else:
        c = counter(L, me, them, give, get, mp, tp, mf, tf, chart) if with_counter else None
        v = "counter" if c else ("accept" if mg >= 0 else "decline")
    out["verdict"] = v
    out["counter"] = c
    out["why"] = explain(L, out, them)
    return out


def _names(L, ids):
    n = [L.P[p]["name"] for p in ids if p in L.P]
    return n[0] if len(n) == 1 else ", ".join(n[:-1]) + " and " + n[-1] if n else ""


def sg(x: float) -> str:
    """+1.5 / −1.5 (a real minus sign, as on the page)."""
    return f"{x:+.1f}".replace("-", "−")


def explain(L: T.League, a: dict, them: int) -> str:
    """One paragraph of why, for the report and suggestions (the page writes its own)."""
    if not a.get("legal"):
        return a.get("why", "")
    bits = [f"You {sg(a['my_gain'])} (this season {sg(a['my_ros'])}, keeper {sg(a['my_keeper'])}); "
            f"{L.R[them]['name']} {sg(a['their_gain'])}"]
    if a["starts_in"]:
        bits.append("starts gained: " + ", ".join(f"{L.P[p]['name']} {n} wk" for p, n in a["starts_in"][:3]))
    if a["starts_out"]:
        bits.append("starts lost: " + ", ".join(f"{L.P[p]['name']} {n} wk" for p, n in a["starts_out"][:3]))
    if abs(a["playoffs"]) >= 0.5:
        bits.append(f"Weeks 15–17 lineup {sg(a['playoffs'])} pts")
    new = [p for p in a["keepers_after"] if p not in a["keepers_before"]]
    gone = [p for p in a["keepers_before"] if p not in a["keepers_after"]]
    if new or gone:
        bits.append("keepers: " + ", ".join([f"+{L.P[p]['name']}" for p in new] + [f"−{L.P[p]['name']}" for p in gone]))
    if a["drops_me"]:
        bits.append(f"you drop {_names(L, a['drops_me'])}")
    c = a.get("counter")
    if c:
        what = {"drop_give": lambda w: f"keep {L.P[w]['name']}", "add_get": lambda w: f"ask for {L.P[w]['name']} too",
                "add_pick": lambda w: f"ask for their {L.u.get('next_season')} round-{w} pick",
                "add_faab": lambda w: f"ask for ${w:g} FAAB"}[c["kind"]](c["what"])
        bits.append(f"counter: {what} (you {sg(c['my_gain'])}, them {sg(c['their_gain'])})")
    return "; ".join(bits) + "."


# ---------------------------------------------------------------------------
# Searching for offers
# ---------------------------------------------------------------------------
class Searcher:
    def __init__(self, L: T.League, me: int, chart: dict, budget: float = TIME_BUDGET):
        self.L, self.me, self.chart = L, me, chart
        mine = [p for p in L.R[me]["players"] if L.P.get(p, {}).get("pos") in T.TRADE_POS and p in chart]
        mine.sort(key=lambda p: (-chart[p]["value"], p))
        self.give_sets = []
        for k in range(1, T.MAX_SIDE + 1):
            for g in itertools.combinations(mine, k):
                self.give_sets.append((g, sum(chart[p]["value"] for p in g)))
        self.t0 = time.time()
        self.budget = budget
        self.evals = 0
        self.truncated = False

    def over(self) -> bool:
        if time.time() - self.t0 > self.budget:
            self.truncated = True
        return self.truncated

    def packages(self, them: int, get: tuple, cap: int = EVAL_CAP) -> list[dict]:
        L, chart = self.L, self.chart
        get_v = sum(chart[p]["value"] for p in get)
        cands = []
        for g, gv in self.give_sets:
            if len(g) + len(get) > T.MAX_PLAYERS:
                continue
            if abs(gv - get_v) > 0.5 * max(gv, get_v) + 10:
                continue
            cands.append((abs(gv - get_v), len(g), g))
        cands.sort(key=lambda c: (c[0], c[1]))
        out = []
        for _, _, g in cands[:cap]:
            ev = L.evaluate(self.me, them, list(g), list(get))
            self.evals += 1
            if ev is not None:
                out.append(T._offer(L, self.me, them, list(g), list(get), ev, chart))
        return out

    def for_player(self, pid: str) -> tuple[list[dict], list[dict]]:
        """(realistic offers best first, every package evaluated) to get him."""
        L, chart = self.L, self.chart
        them = L.owner(pid)
        others = sorted([p for p in L.R[them]["players"] if p != pid and p in chart],
                        key=lambda p: (-chart[p]["value"], p))[:RIDE_ALONG]
        gets = [(pid,)] + [(pid, x) for x in others]
        allo = []
        for get in gets:
            if self.over():
                break
            allo += self.packages(them, get)
        def promise(o):
            return o["my_gain"] - max(0.0, -(o["their_gain"] + o["_tol"]))
        extra = []
        if not self.over():
            for o in sorted([o for o in allo if o["my_gain"] > 0], key=promise, reverse=True)[:BAL_TOP]:
                extra += T._balanced(L, self.me, them, o, chart)
        ok = [o for o in allo + extra if T._realistic(o)]
        ok.sort(key=lambda o: -T._rank(o))
        chosen, seen = [], set()
        for o in ok:
            key = (tuple(sorted(o["_give"])), tuple(sorted(o["_get"])), o["_picks"], o["_faab"])
            base = (tuple(sorted(o["_give"])), tuple(sorted(o["_get"])))
            if key in seen or base in seen or any(_padded(o, c) for c in chosen):
                continue
            seen.add(key)
            seen.add(base)
            chosen.append(o)
            if len(chosen) >= TOP_SEARCH:
                break
        return chosen, allo


def fair(my_gain: float, their_gain: float) -> bool:
    """A suggested trade is fair when neither side is favoured beyond the "even" band
    (trades.favours): a close one may lean to me, a lopsided one isn't suggested."""
    return T.favours(my_gain, their_gain) == "even"


def pick_note(chosen: list[dict], season=None) -> str | None:
    """For a searched player: say when getting him needs one of my draft picks."""
    if not chosen:
        return None
    yr = f"{int(season) + 1} " if season else ""
    mine = [o for o in chosen if (o.get("_picks") or ((), ()))[0]]
    if not mine:
        return None
    rounds = sorted({r for o in mine for r in o["_picks"][0]})
    which = ", ".join(f"round {r}" for r in rounds)
    if len(mine) == len(chosen):
        return f"Needs a draft pick: every realistic offer includes your {yr}{which} pick."
    if mine[0] is chosen[0]:
        return f"The best offer includes your {yr}{which} pick; there's an offer without one."
    return None


def _padded(o: dict, c: dict) -> bool:
    """o is c plus throw-ins (a superset on both sides) that gain me nothing more: not a new offer."""
    return (set(c["_give"]) <= set(o["_give"]) and set(c["_get"]) <= set(o["_get"])
            and set(c["_picks"][0]) <= set(o["_picks"][0]) and set(c["_picks"][1]) <= set(o["_picks"][1])
            and o["my_gain"] <= c["my_gain"] + 1.0)


# ---------------------------------------------------------------------------
# Tags and reasons for suggestions
# ---------------------------------------------------------------------------
def our_ranks(L: T.League) -> dict:
    """Positional rank by rest-of-season points a week among rostered players."""
    by = {}
    for pid, x in L.P.items():
        if x["pos"] in T.TRADE_POS and L.owner(pid) is not None:
            vals = [v for v in x["weekly"].values() if v is not None]
            by.setdefault(x["pos"], []).append((statistics.mean(vals) if vals else 0.0, pid))
    out = {}
    for pos, rows in by.items():
        for i, (_, pid) in enumerate(sorted(rows, key=lambda r: (-r[0], r[1]))):
            out[pid] = i + 1
    return out


def fp_rank(experts: dict, pid: str) -> int | None:
    s = ((experts or {}).get(pid) or {}).get("ros")
    if not s:
        return None
    digits = "".join(ch for ch in str(s) if ch.isdigit())
    return int(digits) if digits else None


def tags(L: T.League, me: int, o: dict, a: dict, weak: list[str], ranks: dict, experts: dict) -> tuple[list[str], list[str]]:
    """(categories, reason fragments) for one offer, from its analysis."""
    cats, why = [], []
    weeks = len(L.weeks)
    for p, n in a["starts_in"]:
        if p in o["_get"] and L.P[p]["pos"] in weak and n >= max(1, weeks // 2):
            cats.append("need")
            why.append(f"{L.P[p]['name']} starts {n} of {weeks} weeks at your weak {L.P[p]['pos']}")
            break
    if a["playoffs"] >= PLAYOFF_NOTE:
        cats.append("playoffs")
        why.append(f"+{a['playoffs']:.1f} lineup points over Weeks 15–17")
    for p in o["_get"]:
        fr, ours = fp_rank(experts, p), ranks.get(p)
        if fr and ours and fr - ours >= RANK_GAP:
            cats.append("buy_low")
            why.append(f"buy low on {L.P[p]['name']}: we rank him {L.P[p]['pos']}{ours}, FantasyPros {L.P[p]['pos']}{fr}")
            break
    for p in o["_give"]:
        fr, ours = fp_rank(experts, p), ranks.get(p)
        if fr and ours and ours - fr >= RANK_GAP:
            cats.append("sell_high")
            why.append(f"sell high on {L.P[p]['name']}: FantasyPros rank him {L.P[p]['pos']}{fr}, we {L.P[p]['pos']}{ours}")
            break
    if a["my_keeper"] >= KEEPER_NOTE:
        new = [p for p in a["keepers_after"] if p not in a["keepers_before"] and p in o["_get"]]
        cats.append("keeper")
        nxt = L.u.get("next_season") or ""
        why.append(f"keeper +{a['my_keeper']:.1f}" + (f" ({_names(L, new)} {'become' if len(new) > 1 else 'becomes a'} "
                                                       f"{nxt} keeper{'s' if len(new) > 1 else ''})" if new else ""))
    if len(o["_give"]) > len(o["_get"]):
        cats.append("consolidation")
        why.append(f"{len(o['_give'])}-for-{len(o['_get'])} frees a bench spot")
    return cats, why


# ---------------------------------------------------------------------------
# Compact offers for the board
# ---------------------------------------------------------------------------
def compact(o: dict) -> dict:
    mp, tp = o["_picks"]
    mf, tf = o["_faab"]
    out = {"g": list(o["_give"]), "r": list(o["_get"]), "mg": o["my_gain"], "tg": o["their_gain"],
           "mr": o["my_ros"], "mk": o["my_keeper"], "fav": T.favours(o["my_gain"], o["their_gain"])}
    if mp:
        out["gp"] = list(mp)
    if tp:
        out["rp"] = list(tp)
    if mf:
        out["gf"] = mf
    if tf:
        out["rf"] = tf
    return out


def their_value(L: T.League, pid: str) -> float:
    """What he's worth to his owner: their loss (own contention, keepers) if he left for nothing."""
    them = L.owner(pid)
    r = L.R[them]
    before = sum(L._before(them))
    ros = frozenset(r["players"]) - {pid}
    cur = frozenset(r["players"]) - ({pid} if not L.P[pid].get("locked") else set())
    after = sum(L.team_value(them, ros, tuple(sorted(r["picks"].items())), r.get("faab", 0), cur))
    return before - after


def my_value(L: T.League, me: int, pid: str) -> float | None:
    """What he'd add to my team (my contention, keepers, my drop) if he came for nothing."""
    them = L.owner(pid)
    ev = L.evaluate(me, them, [], [pid])
    return None if ev is None else ev[me]["ros"] + ev[me]["next"]


# ---------------------------------------------------------------------------
# The block
# ---------------------------------------------------------------------------
def tools_block(u: dict, block: dict, experts: dict | None = None, budget: float = TIME_BUDGET) -> dict:
    """board.trades additions: "suggested", "search", "engine" (see the module docstring)."""
    t0 = time.time()
    ur = rounded(u)
    L = T.League(ur)
    me = int(ur["my_roster"])
    chart = {r["id"]: r for r in block.get("chart") or [] if r.get("pos") in T.TRADE_POS}
    eng = engine(L, chart)
    deadline = int(ur.get("deadline_week") or 0)
    if deadline and ur["week"] > deadline:
        return {"engine": eng, "suggested": [], "search": {"players": [], "note": "Trades are closed for the season."}}
    experts = experts or {}
    S = Searcher(L, me, chart, budget)
    ranks = our_ranks(L)
    weak = T.weak_positions(L, me)[:2]
    targets = [p for p, c in chart.items() if c["owner_roster"] != me and L.owner(p) is not None]
    targets.sort(key=lambda p: (-chart[p]["value"], p))
    search_rows, pool = [], []
    for pid in targets:
        them = L.owner(pid)
        x = L.P[pid]
        row = {"id": pid, "n": x["name"], "p": x["pos"], "t": x.get("team"), "o": them,
               "v": chart[pid]["value"], "vt": round(their_value(L, pid), 1)}
        vm = my_value(L, me, pid)
        row["vm"] = None if vm is None else round(vm, 1)
        fr = fp_rank(experts, pid)
        if fr:
            row["fp"] = f"{x['pos']}{fr}"
        if ranks.get(pid):
            row["rk"] = f"{x['pos']}{ranks[pid]}"
        if S.over():
            row["offers"], row["none"] = [], "Search ran out of time before this player."
            search_rows.append(row)
            continue
        chosen, allo = S.for_player(pid)
        row["offers"] = [compact(o) for o in chosen]
        note = pick_note(chosen, ur.get("season"))
        if note:
            row["pick_note"] = note
        if not chosen:
            gain = [o for o in allo if o["my_gain"] > 0]
            if not gain:
                row["none"] = (f"No realistic offer: nothing you can give gains you points "
                               f"({L.R[them]['name']} value him at {row['vt']:.0f}).")
            else:
                b = max(gain, key=lambda o: o["their_gain"])
                row["best"] = compact(b)
                row["none"] = (f"No realistic offer: {L.R[them]['name']} value him at {row['vt']:.0f}; your best package "
                               f"({_names(L, b['_give'])}) leaves them {sg(b['their_gain'])}, more than they'd accept "
                               f"(−{b['_tol']:.0f}).")
        search_rows.append(row)
        for o in chosen:
            pool.append((them, o))
    # Suggestions: every realistic offer found, de-duplicated, tagged and ranked by my gain.
    seen, cands = set(), []
    for them, o in pool:
        key = (them, tuple(sorted(o["_give"])), tuple(sorted(o["_get"])), o["_picks"], o["_faab"])
        if key in seen:
            continue
        seen.add(key)
        cands.append((them, o))
    cands.sort(key=lambda c: (-c[1]["my_gain"], -c[1]["their_gain"]))
    tagged = []
    for them, o in cands:
        mp, tp = o["_picks"]
        mf, tf = o["_faab"]
        a = analyse(L, me, them, o["_give"], o["_get"], mp, tp, mf, tf, chart, with_counter=False)
        cats, why = tags(L, me, o, a, weak, ranks, experts)
        tagged.append((them, o, a, cats, why))
    # Fair only (owner, Nov 2026): both sides' gains within the "even" band, so a close
    # call may lean to me but nothing lopsided either way is suggested.
    tagged = [t for t in tagged if fair(t[1]["my_gain"], t[1]["their_gain"])]
    picked, per, mains = [], {}, set()

    def take(item) -> bool:
        """At most PER_TEAM with one team, and one suggestion per main player I'd get."""
        them, o = item[0], item[1]
        main = max(o["_get"], key=lambda p: (chart[p]["value"], p))
        if any(item is x for x in picked) or per.get(them, 0) >= PER_TEAM or main in mains:
            return False
        picked.append(item)
        per[them] = per.get(them, 0) + 1
        mains.add(main)
        return True
    # The best of each kind first (a simple swap of 3 players or fewer, then each category), so
    # every kind with an offer shows; then the rest by my gain.
    kinds = [lambda t: len(t[1]["_give"]) + len(t[1]["_get"]) <= 3] + [(lambda t, c=c: c in t[3]) for c in CATS]
    for f in kinds:
        for t in tagged:
            if f(t) and take(t):
                break
    for t in tagged:
        if len(picked) >= SUGGEST_N:
            break
        take(t)
    picked = picked[:SUGGEST_N]
    picked.sort(key=lambda t: -t[1]["my_gain"])
    suggested = []
    for them, o, a, cats, why in picked:
        s = compact(o)
        s["partner"] = them
        s["cats"] = cats
        fav = {"you": "favours you", "them": "favours them", "even": "about even"}[s["fav"]]
        lead = "; ".join(why) if why else "gains you lineup points"
        s["why"] = (f"{lead[0].upper() + lead[1:]}. You {sg(o['my_gain'])}, {L.R[them]['name']} {sg(o['their_gain'])} "
                    f"by their own needs ({fav}).")
        suggested.append(s)
    secs = round(time.time() - t0, 1)
    note = (f"Searched {len(targets)} players on other rosters ({S.evals} packages) in {secs:g}s"
            + (" and stopped at the time limit: later players weren't searched." if S.truncated else "."))
    return {"engine": eng, "suggested": suggested, "weak": weak,
            "search": {"players": search_rows, "note": note, "evals": S.evals, "seconds": secs,
                       "truncated": S.truncated}}
