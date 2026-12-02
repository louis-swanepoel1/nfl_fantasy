"""How much a waiver pickup is worth to MY team (standard library only).

The market (waivers.BidModel) says what similar players went for. This module
says what a player is worth to this roster: would he start, in which weeks,
and how many lineup points he'd add over the player he'd push out of the
lineup (not over the bench player he's paired with as a drop).

    importance = lineup_impact(...)            # weeks he'd start, points over the lineup
               + dollars_per_point(...)        # my FAAB left spread over the weeks left
               + a capped keeper component     # next season (scripts/keepers.py)
    suggested  = suggest_bid(value, market)    # win when he's worth it, $0-1 when he isn't

Lineups: every remaining week (this week through Week 17) my best lineup is
filled with and without him (and without the paired drop), using the board's
weekly projections (this week: chance of playing x value; later weeks: the
rest-of-season weekly values, which carry byes, IR and return timelines).
Later weeks aren't certain: projections move and players get hurt. Each later
week is simulated with every player's projection drifting by the week-to-week
change measured on Sleeper's own projections 2023-25 (DRIFT) and a chance of
dropping to nothing (HAZARD: injury, benching), so depth behind a starter who
might go down is worth something and a clear starter mostly stays one.

Weights: regular-season weeks 1; playoff Weeks 15-17 1.5x (the board's rule)
times my chance of making the playoffs (scripts/league_sim.py).

Dollars (reports/bid_value.md): FAAB left has no value after the season, so a
starter-week is worth my FAAB left / weighted weeks left (250 / 17 = $14.7 at
the start of a season: the owner's "$15 a starter-week", and close to what a
start from a paid claim actually cost in this league, $11-17 in 2023-26). A
waiver starter-week here adds about PTS_PER_START lineup points, which turns
that into $ per lineup point.
"""
from __future__ import annotations

import math
import random

import lineup as LU    # imports nothing itself

PLAYOFF_WEEKS = (15, 16, 17)
PLAYOFF_WEIGHT = 1.5
LAST_WEEK = 17

# Week-to-week change in a player's projection: SD of log(proj in week w+k / proj
# in week w), Sleeper's weekly projections 2023-25, players projected 4+ points
# (reports/bid_value.json "drift"). Skill players move a lot (role changes,
# matchups), kickers barely.
DRIFT = {
    "SKILL": {1: 0.27, 2: 0.34, 3: 0.37, 4: 0.40, 5: 0.41},
    "QB": {1: 0.13, 2: 0.15, 3: 0.18, 4: 0.18, 5: 0.17},
    "K": {1: 0.07, 2: 0.07, 3: 0.08, 4: 0.08, 5: 0.08},
    "DEF": {1: 0.30, 2: 0.29, 3: 0.29, 4: 0.31, 5: 0.29},
}
# Chance a player projected 4+ this week is projected under half a point k weeks
# later on a week his team plays (injury, benching, release): Sleeper 2023-25.
# Lineups turn over mostly through these, not through small moves.
HAZARD = {
    "SKILL": {1: 0.06, 2: 0.09, 3: 0.11, 4: 0.13, 5: 0.14},
    "QB": {1: 0.10, 2: 0.15, 3: 0.18, 4: 0.20, 5: 0.24},
    "K": {1: 0.04, 2: 0.07, 3: 0.09, 4: 0.11, 5: 0.12},
    "DEF": {1: 0.0, 2: 0.0, 3: 0.0, 4: 0.0, 5: 0.0},
}
N_SIMS = 300
SEED = 11
# Lineup points a start from a paid waiver claim added over the best bench
# alternative that week, this league 2023-26 (5.3-7.2 a season; reports/bid_value.md).
PTS_PER_START = 6.0
MIN_START_GAIN = 0.3        # a "start" that adds less than this isn't a start worth paying for
SOON_P = 0.5                # later-week chance of starting that makes him "starter soon"
SOON_GAIN = 1.0             # ... with at least this many lineup points that week
FUTURE_CAP = 0.25           # the keeper component never uses more than this share of FAAB left
FUTURE_DISCOUNT = 0.5       # next season's points, this season's money: counted at half
HOT_ADDS = 100_000          # Sleeper trending adds that make a bidding war likely
CLASSES = ("starter now", "starter soon", "future", "bench")


# ---------------------------------------------------------------------------
# Weights and money
# ---------------------------------------------------------------------------
def week_weights(current: int, playoff_prob: float | None = None, last: int = LAST_WEEK,
                 playoff_weeks=PLAYOFF_WEEKS) -> dict[int, float]:
    """Regular weeks count 1; playoff weeks 1.5x times my chance of being in them
    (no odds: one half, six of twelve teams make it)."""
    p = 0.5 if playoff_prob is None else max(0.0, min(1.0, playoff_prob))
    return {w: (PLAYOFF_WEIGHT * p if w in playoff_weeks else 1.0) for w in range(current, last + 1)}


def dollars_per_week(faab_left: float, weights: dict[int, float]) -> float:
    """$ a starter-week is worth to me now: FAAB left spread over the weighted
    weeks left (money left over after Week 17 is worth nothing)."""
    tot = sum(weights.values())
    return max(faab_left, 0.0) / tot if tot > 0 else 0.0


def dollars_per_point(faab_left: float, weights: dict[int, float], pts_per_start: float = PTS_PER_START) -> float:
    return dollars_per_week(faab_left, weights) / pts_per_start


# ---------------------------------------------------------------------------
# Lineups
# ---------------------------------------------------------------------------
def best_lineup(players: list[dict], slots: list[str], pts: dict[str, float]) -> tuple[float, dict[int, str | None]]:
    """Highest-scoring lineup: the most restrictive slots first, each taking the
    best eligible player left (lineup.py). players: [{"id", "pos"}].
    Returns (total, {slot index: id or None}) with the slots in seating order (K and
    DEF before the flex slots): lineup_impact names the players pushed out in that order."""
    good = [p for p in players if (pts.get(p["id"]) or 0) > 0]
    total, picks = LU.pick_total(slots, [p["pos"] for p in good], [pts[p["id"]] for p in good])
    return total, {j: good[picks[j]]["id"] if picks[j] >= 0 else None for j in LU.fill_order(slots)}


def _group(pos: str) -> str:
    return pos if pos in ("QB", "K", "DEF") else "SKILL"


def _drift(pos: str, k: int) -> float:
    t = DRIFT[_group(pos)]
    return t[min(k, max(t))] if k > 0 else 0.0


def _hazard(pos: str, k: int) -> float:
    t = HAZARD[_group(pos)]
    return t[min(k, max(t))] if k > 0 else 0.0


def _z(pid: str, sims: int) -> list[list[tuple[float, float]]]:
    """(normal, uniform) draws for one player: [week offset][sim], the same every
    run (common random numbers: with and without him see the same weeks)."""
    rng = random.Random(f"{SEED}:{pid}")
    return [[(rng.gauss(0.0, 1.0), rng.random()) for _ in range(sims)] for _ in range(LAST_WEEK + 1)]


def holes(players: list[dict], slots: list[str], weeks: list[int]) -> dict[int, list[str]]:
    """Slots my roster can't fill in each week (byes, injuries, IR): {week: [slot]}."""
    out = {}
    for w in weeks:
        pts = {p["id"]: (p["weekly"].get(w) or 0.0) for p in players}
        _, a = best_lineup(players, slots, pts)
        empty = [slots[i] for i, pid in a.items() if pid is None]
        if empty:
            out[w] = empty
    return out


def replacement_players(replacement: dict | None) -> list[dict]:
    """Waiver-wire fill-ins for later weeks: whoever is still on waivers then
    (replacement level by position; two per skill position, one otherwise)."""
    out = []
    for pos, pts in (replacement or {}).items():
        if pts and pts > 0:
            for i in range(2 if pos in ("RB", "WR", "TE") else 1):
                out.append({"id": f"_repl_{pos}_{i}", "pos": pos, "repl": float(pts)})
    return out


COVER_SUBS = 3   # how many stand-in subs are tried for one covered starter (best first)


def covered_lineup(players: list[dict], slots: list[str], pts: dict[str, float],
                   covers: dict | None = None) -> tuple[float, dict[int, str | None]]:
    """best_lineup with this week's auto-subs (model.slot_value).

    covers: {starter id: {"sub": his auto-sub's id, "pts": his slot's worth with that sub,
    "subs_ok": [ids who could be his sub instead]}} (model.attach_slot_values). A starter counts at
    his slot's worth only while his sub is on this roster and does NOT start: a sub who starts, or
    is dropped, covers nobody. The cover then passes to the best of subs_ok who is on the roster and
    doesn't start either, in proportion to his points (the slot gains (1 - chance) x the sub's
    number), or to nobody.
    Who sits to be a sub and who starts are decided together: every choice of one sub (or none) for
    each covered starter is tried, the chosen subs sit out, the rest fill the lineup, and the
    highest total counts. Rosters have one or two covered starters, so that is a handful of fills.
    No covers on this roster: best_lineup, exactly."""
    ids = {p["id"] for p in players}
    act = {q: c for q, c in (covers or {}).items() if q in ids and (pts.get(q) or 0) > 0}
    opts = {}
    for q, c in act.items():
        gain = (c.get("pts") or 0.0) - pts[q]                   # what the set sub adds to the slot
        base = pts.get(c.get("sub")) or c.get("sub_pts") or 0.0
        if gain <= 0 or base <= 0:
            continue
        alts = sorted((x for x in c.get("subs_ok") or [] if x in ids and x != q and (pts.get(x) or 0) > 0),
                      key=lambda x: -pts[x])[:COVER_SUBS]
        own = [c["sub"]] if c.get("sub") in ids else []
        opts[q] = [(b, pts[q] + gain * min(1.0, pts[b] / base) if b != c.get("sub") else c["pts"]) for b in own + alts]
    if not opts:
        return best_lineup(players, slots, pts)
    best = best_lineup(players, slots, pts)                     # nobody covered
    qs = list(opts)

    def go(k, held, on):
        nonlocal best
        if k == len(qs):
            if held:
                t, a = best_lineup([p for p in players if p["id"] not in held], slots, on)
                # A covered starter who doesn't make this lineup holds no sub: that choice is the
                # same as the one without his cover, tried elsewhere.
                if all(q in a.values() for q in on if on[q] != pts.get(q) and q in opts) and t > best[0] + 1e-9:
                    best = (t, a)
            return
        q = qs[k]
        go(k + 1, held, on)
        for b, v in opts[q]:
            if b not in held and b not in qs[:k + 1] and v > pts[q]:
                go(k + 1, held | {b}, {**on, q: v})

    go(0, frozenset(), dict(pts))
    return best


def lineup_impact(roster: list[dict], cand: dict, drop_id: str | None, slots: list[str], current: int,
                  weeks: list[int] | None = None, sims: int = N_SIMS, names: dict | None = None,
                  replacement: dict | None = None, covers: dict | None = None) -> dict:
    """What adding `cand` (and dropping `drop_id`) does to my lineup, week by week.

    roster, cand: [{"id", "pos", "weekly": {week: expected points, None on a bye}}];
    this week's value already includes the chance of playing.
    Returns per week: whether he starts at today's projections, the chance he starts
    once projections move and players get hurt, the expected lineup points gained
    (with the drop's lost starts netted off) and whom he'd push out of the lineup.
    replacement: {pos: points} a free agent gives in a later week. From next week on
    a hole can be filled off waivers, so depth is worth only what it adds over that;
    this week's holes are real (the claims are this run)."""
    names = names or {}
    weeks = [w for w in (weeks or range(current, LAST_WEEK + 1)) if w >= current]
    base = [p for p in roster if p["id"] != cand["id"]]
    repl = replacement_players(replacement)
    zs = {p["id"]: _z(p["id"], sims) for p in base + [cand] + repl}

    def fills(pts, extra, cov=None):
        """(net gain, his own gain, lineups without / with): his own gain is over
        the roster without the drop, so "he starts" doesn't hinge on the drop.
        cov: this week's auto-subs (covered_lineup); a dropped sub covers nobody."""
        b = base + extra
        kept = [p for p in b if p["id"] != drop_id]
        t0, a0 = covered_lineup(b, slots, pts, cov)
        tk = t0 if drop_id not in a0.values() and not cov else covered_lineup(kept, slots, pts, cov)[0]
        t1, a1 = covered_lineup(kept + [cand], slots, pts, cov)
        return t1 - t0, t1 - tk, a0, a1

    out = []
    for w in weeks:
        k = w - current
        extra = repl if k > 0 else []
        pts = {p["id"]: (p["weekly"].get(w) or 0.0) for p in base + [cand]}
        pts.update({r["id"]: r["repl"] for r in extra})
        net, own, a0, a1 = fills(pts, extra, covers if k == 0 else None)
        starts = cand["id"] in a1.values() and own >= MIN_START_GAIN
        out_ids = [pid for pid in a0.values() if pid and pid not in a1.values()]
        empty = [slots[i] for i, pid in a0.items() if pid is None and a1.get(i) is not None]
        if k == 0 or sims <= 0:
            gain, p_start = net, 1.0 if starts else 0.0
        else:
            g_sum, n_start = 0.0, 0
            for s in range(sims):
                ps = {}
                for r in extra:   # the free agents then move too (and the best of them is picked)
                    z, _ = zs[r["id"]][k][s]
                    sd = _drift(r["pos"], k)
                    ps[r["id"]] = r["repl"] * math.exp(sd * z - sd * sd / 2)
                for p in base + [cand]:
                    v = pts[p["id"]]
                    if v > 0:
                        z, u = zs[p["id"]][k][s]
                        sd = _drift(p["pos"], k)
                        v = 0.0 if u < _hazard(p["pos"], k) else v * math.exp(sd * z - sd * sd / 2)
                    ps[p["id"]] = v
                n_, o_, _, b1 = fills(ps, extra)
                g_sum += n_
                n_start += cand["id"] in b1.values() and o_ >= MIN_START_GAIN
            gain, p_start = g_sum / sims, n_start / sims
        rname = lambda x: "a waiver pickup" if x.startswith("_repl_") else names.get(x, x)  # noqa: E731
        out.append({"week": w, "starts": bool(starts), "p_start": round(p_start, 2), "gain": round(gain, 2),
                    "own_gain": round(own, 2), "proj": round(pts[cand["id"]], 1),
                    "replaces": ([rname(x) for x in out_ids] or (["empty " + empty[0]] if empty else []))
                    if starts else [],
                    "fills_hole": bool(starts and empty)})
    return {"weeks": out}


# ---------------------------------------------------------------------------
# Class, value and bid
# ---------------------------------------------------------------------------
def classify(weeks: list[dict], current: int, future_signal: bool = False) -> str:
    """starter now: in my lineup this week. starter soon: in it in a later week at
    today's projections, or likely to be (half the time) with a real gain (a point
    that week). future: a breakout or keeper sign (rookie, rising projection,
    keeper value). bench: none of these; the depth he'd add when starters get hurt
    still counts in his value, not in his class."""
    now = next((x for x in weeks if x["week"] == current), None)
    if now and now["starts"]:
        return "starter now"
    later = [x for x in weeks if x["week"] > current]
    if any(x["starts"] or (x["p_start"] >= SOON_P and x["gain"] >= SOON_GAIN) for x in later):
        return "starter soon"
    if future_signal:
        return "future"
    return "bench"


def market_levels(bid: dict) -> dict:
    """The market numbers from waivers.BidModel.suggest (today's money)."""
    lo, hi = (bid.get("range") or [0, 0])[:2]
    return {"likely": bid.get("likely") or 0, "p25": lo, "p75": hi, "p90": bid.get("p90", hi)}


def suggest_bid(value: float, market: dict, faab_left: float, cls: str, need: bool = False,
                hot: bool = False, contested: float | None = None) -> tuple[int, str, str]:
    """(suggested $, verdict, words). Never above my value or my FAAB.
      - worth under $1 to me: skip;
      - worth less than the likely winning bid: $0-1, not worth chasing;
      - fills an empty lineup slot (need): enough to win a bidding war (90th percentile);
      - starts now: above the 75th percentile of comparable wins (a hot name: and above
        this season's contested winners at the position);
      - starts later or a future piece: a touch over the likely winner (he can come back
        next run), all capped at value."""
    v = max(0.0, min(value, faab_left))
    likely, p75, p90 = market.get("likely") or 0, market.get("p75") or 0, market.get("p90") or 0
    if v < 1:
        return 0, "skip", f"worth ${v:.0f} to you: not worth a claim"
    if v < likely:
        return 1, "below market", (f"worth ${v:.0f} to you; similar players went for ${likely:.0f}: "
                                   f"not worth chasing ($1 in case nobody else claims him)")
    if need:
        target, how = max(p90, p75, likely) + 1, "fills an empty lineup slot: bid to win (90th percentile of similar wins)"
    elif cls == "starter now":
        target, how = max(p75, likely) + 1, "starts for you now: bid above 75% of similar winning bids"
        if hot and contested:
            target, how = max(target, contested + 1), how + " and this season's contested claims"
    else:
        target, how = math.ceil(likely * 1.1 + 0.5), "a touch over the likely winner (no rush: he can come back next run)"
    target = max(target, math.ceil(likely) + 1) if likely >= 1 else max(target, 1)
    sug = int(min(math.floor(v), target, faab_left))
    capped = sug < target
    return sug, ("value-capped" if capped else "bid to win"), (
        f"worth ${v:.0f} to you, likely winner ${likely:.0f}: {how}"
        + (f"; capped at your value (winning may take ${target:.0f})" if capped else ""))


def importance(roster: list[dict], cand: dict, drop_id: str | None, slots: list[str], current: int,
               faab_left: float, market: dict, playoff_prob: float | None = None, weeks: list[int] | None = None,
               future_pts: float = 0.0, future_signal: bool = False, hot: bool = False,
               contested: float | None = None, names: dict | None = None, sims: int = N_SIMS,
               replacement: dict | None = None, covers: dict | None = None) -> dict:
    """The waiver row's "importance" block: class, weeks he'd start, points over the
    lineup player he'd replace, value to me in $, the market's likely winner, the
    suggested bid and why. future_pts: next-season keeper points over my current
    keepers (0 if none); future_signal: a breakout sign (rookie, rising usage);
    replacement: {pos: points} still on waivers in later weeks; covers: this week's
    auto-subs, {starter id: {"sub": id, "pts": his slot's worth}} (covered_lineup)."""
    imp = lineup_impact(roster, cand, drop_id, slots, current, weeks, sims, names, replacement, covers)
    wts = week_weights(current, playoff_prob)
    dpp = dollars_per_point(faab_left, wts)
    wk = imp["weeks"]
    pts = sum(wts.get(x["week"], 0.0) * x["gain"] for x in wk)
    now_value = max(pts, 0.0) * dpp
    fut = min(FUTURE_CAP * faab_left, max(future_pts, 0.0) * dpp * FUTURE_DISCOUNT)
    value = min(now_value + fut, faab_left)
    cls = classify(wk, current, future_signal or fut >= 1)
    need_weeks = [x["week"] for x in wk if x["fills_hole"] and x["week"] <= current + 1]
    sug, verdict, why = suggest_bid(value, market, faab_left, cls, need=bool(need_weeks), hot=hot, contested=contested)
    if cls == "bench" and sug > 1:
        sug, verdict = 1, "bench"
    start_weeks = [x["week"] for x in wk if x["starts"]]
    this = next((x for x in wk if x["week"] == current), None)
    lead = {"starter now": "Starts for you this week", "starter soon": "Starts for you later",
            "future": "A future piece", "bench": "Would sit on your bench"}[cls]
    detail = []
    if this and this["starts"]:
        detail.append(f"{this['gain']:+.1f} this week over {', '.join(this['replaces']) or 'your lineup'}")
    later = [x["week"] for x in wk if x["week"] > current and (x["starts"] or x["p_start"] >= SOON_P)]
    if later:
        detail.append("starts Weeks " + ", ".join(map(str, later)))
    if need_weeks:
        detail.append(f"fills an empty slot in Week {need_weeks[0]}")
    if fut >= 1:
        detail.append(f"keeper value ${fut:.0f}")
    return {
        "class": cls,
        "start_weeks": start_weeks,
        "p_start": {x["week"]: x["p_start"] for x in wk},
        "pts_over_lineup": round(pts, 1),
        "pts_over_lineup_week": this and this["gain"],
        "replaces_now": this["replaces"] if this else [],
        "need": bool(need_weeks), "need_weeks": need_weeks,
        "value_dollars": round(value, 1), "future_dollars": round(fut, 1),
        "dollars_per_point": round(dpp, 2),
        "market_likely": market.get("likely"), "market_range": [market.get("p25"), market.get("p75")],
        "suggested": sug, "verdict": verdict,
        "why": f"{lead}" + (f" ({'; '.join(detail)})" if detail else "") + f". {why[0].upper() + why[1:]}.",
        "weeks": wk,
    }


# ---------------------------------------------------------------------------
# Walk-forward market for the backtest (scripts/bid_value_eval.py)
# ---------------------------------------------------------------------------
def season_share(season: int, current: int) -> float:
    back = current - season
    share = [0.50, 0.20, 0.12, 0.08, 0.05, 0.03, 0.02]   # = model.SEASON_SHARE (data policy)
    return share[back] if 0 <= back < len(share) else 0.0


def wquant(vals: list[tuple[float, float]], q: float) -> float:
    vals = sorted(vals)
    tot = sum(w for _, w in vals)
    acc = 0.0
    for v, w in vals:
        acc += w
        if acc >= q * tot:
            return v
    return vals[-1][0] if vals else 0.0


def market_before(rows: list[dict], season: int, leg: int, pos: str, value: float, avg_left_now: float,
                  neighbours: int = 12) -> dict:
    """Likely / 25-75-90% winning bid from claims strictly before (season, leg):
    each past bid as a share of the league's average FAAB left then, the nearest
    claims at the position by value, this season weighted most (waivers.BidModel's
    method, point-in-time). rows: [{"season", "leg", "pos", "value", "frac"}]."""
    pool = [r for r in rows if r["pos"] == pos and (r["season"], r["leg"]) < (season, leg)]
    if not pool:
        return {"likely": 0, "p25": 0, "p75": 0, "p90": 0, "n": 0}
    vals = [r["value"] for r in pool]
    mu = sum(vals) / len(vals)
    scale = max(1.0, math.sqrt(sum((v - mu) ** 2 for v in vals) / len(vals)))
    cur = season_share(season, season)
    wtd = []
    for r in pool:
        close = 1.0 / (1.0 + abs(r["value"] - value) / (0.25 * scale))
        wtd.append((r, close * season_share(r["season"], season) / cur))
    wtd.sort(key=lambda x: -x[1])
    fr = [(r["frac"], w) for r, w in wtd[:neighbours]]
    return {q: round(wquant(fr, x) * avg_left_now, 1) for q, x in
            (("likely", 0.5), ("p25", 0.25), ("p75", 0.75), ("p90", 0.9))} | {"n": len(pool)}
