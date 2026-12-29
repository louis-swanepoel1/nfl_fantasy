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
import playoff_weight
import team_weight

PLAYOFF_WEEKS = (15, 16, 17)
PLAYOFF_WEIGHT = playoff_weight.by_chance()    # 1.5, x my playoff chance in week_weights (Stage 9: measured 1.9, wired off)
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
# NOT READ since Dec 2026 (kept for the record): _hazard reads scripts/delivery.py, one table.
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
# The ladder's rungs (Stage 10, reports/stage10_bid_ladder.md; this league's bidder seats 2023-26). suggest_bid reads
# them through ladder(); LADDER_TUNED changes only on the owner's word.
LADDER_Q = 0.75             # starts now: MEASURED, level from the 50th to the 75th percentile; the 90th loses (z -3.7)
NEED_Q = 0.90               # fills an empty spot: CHOSEN
NEED_Q_DERIVED = 0.75       # ... measured: the 75th does better (4 fewer wins of 112 for $834 less; z 5.3, 4 of 4 seasons)
NO_RUSH = 1.1               # starts later: MEASURED, level 1.0 to 1.25 (the same claims won); 1.5 loses (z -2.8)
LADDER_TUNED = True          # on (owner, 23 Dec 2026: "Switch to 75th"): an empty spot bids over the 75th


# Round 2 of the derivation protocol (owner, 23 Dec 2026: "It must be derived from data";
# reports/redo_r2_bars_rungs.md). Values read from this league's claims on realised lineup dollars, each past the
# sound path; each on only by the owner's word. True turns every entry on, a set of names only those.
#   LADDER_Q  0.10: "starts now" and empty-spot bids a dollar over the 10th percentile of comparable wins (198 of
#             217 claims kept for $277 against $2,670; z 6.3, 2026 z 2.3); the market's own mark "pq" carries it.
#             Rivals reacting (owner, 23 Dec 2026: "Re-test with rivals reacting"; reports/ladder_react.md): rivals
#             who drift as this league's bids do, who bid their own 90th percentile, or who raise by the usual
#             winning gap all still pick 0.05 to 0.10 (0.10 gives up at most 9 points of 2,370), because only 43
#             of the 280 claims had a rival at all. Only rivals ENTERING unopposed claims moves it.
#   LADDER_Q_HEDGE 0.35: the hedge against that entry, on BY NAME ONLY (never by True): the least-regret rung if
#             anywhere from none to all of today's unopposed claims drew a rival (205 claims for $864 as bid
#             today; z 8.0, 2026 z 4.2 against the 75th). The data put entry at under 1 claim in 100.
#   NO_RUSH   1.0:  the rule's floor (likely + 1) alone; 0.5 to 1.0 bid the same (the same 48 claims for $11 less).
#   GO_BID_Q  0.80: the quantile whose price won 3 claims in 4 walk-forward (0.75 won 70%).
# NO_RUSH and GO_BID_Q ON (owner, 23 Dec 2026, option card: "Switch all six on"; reports/redo_r2_bars_rungs.md).
# LADDER_Q_HEDGE ON (owner, 23 Dec 2026, option card: "35th now, log, revisit"; reports/ladder_react.md): "starts
# now" bids a dollar over the 35th percentile, a hedge against rivals reacting; LADDER_Q (the derived 10th) stays out.
DERIVED_R2 = frozenset({"NO_RUSH", "GO_BID_Q", "LADDER_Q_HEDGE"})
DERIVED_R2_VALUES = {"LADDER_Q": 0.10, "LADDER_Q_HEDGE": 0.35, "NO_RUSH": 1.0, "GO_BID_Q": 0.80}
BY_NAME_ONLY = ("LADDER_Q_HEDGE",)      # an alternative to another entry: True never turns it on


def derived_r2(name: str, today):
    """Today's value, or the derived one when DERIVED_R2 is True or names it."""
    named = isinstance(DERIVED_R2, (set, frozenset, tuple, list)) and name in DERIVED_R2
    on = named or (DERIVED_R2 is True and name not in BY_NAME_ONLY)
    return DERIVED_R2_VALUES[name] if on else today


def ladder_q() -> float:
    """The 'starts now' quantile: today's, round 2's derived one, or (by name only) the entry hedge, which wins
    over the derived one when both are named."""
    return derived_r2("LADDER_Q_HEDGE", derived_r2("LADDER_Q", LADDER_Q))


def ladder() -> dict:
    """The rungs suggest_bid uses: today's, Stage 10's measured ones when LADDER_TUNED, round 2's when DERIVED_R2."""
    return {"q": ladder_q(), "need_q": NEED_Q_DERIVED if LADDER_TUNED else NEED_Q,
            "no_rush": derived_r2("NO_RUSH", NO_RUSH)}


CLASSES = ("starter now", "starter soon", "future", "bench")   # no "auto-sub": covering a starter in doubt is no waiver need (owner, 11 Dec 2026)
# One label per class (sweep, 3 Dec 2026): the waiver chip (index.html IMP_LABEL) and the lead of the
# why (impact()) and suggestions read the same words; test_switch_board pins the page to this table.
LABELS = {"starter now": "Starts now", "starter soon": "Starts soon",
          "future": "Future", "bench": "Bench"}


# ---------------------------------------------------------------------------
# Weights and money
# ---------------------------------------------------------------------------
def week_weights(current: int, playoff_prob: float | dict | None = None, last: int = LAST_WEEK,
                 playoff_weeks=PLAYOFF_WEEKS) -> dict[int, float]:
    """A regular-season week: every week left counts 1 (team_weight "flat"); under "today", playoff weeks 1.5x times
    my chance of being in them (no odds: one half, six of twelve teams make it). In the playoffs playoff_prob is
    {week: share} from the brackets (stakes.bracket_week_shares: a title or last-place game's goal
    weight, 0 for a bye, a place game or a season over); a week it leaves out counts 0."""
    if isinstance(playoff_prob, dict):
        sh = {int(w): max(0.0, min(1.0, float(v or 0.0))) for w, v in playoff_prob.items()}
        # playoff weeks: the bracket's share x rule 8's 1.5, whatever playoff_weight.TUNED says (Stage 9 is regular weeks)
        return {w: (playoff_weight.TODAY * sh.get(w, 0.0) if w in playoff_weeks else 1.0) for w in range(current, last + 1)}
    # A regular-season week: every week counts the same (team_weight.MODE "flat"; owner, 23 Dec 2026: "Flat now,
    # log per-team", reports/redo_r5_team_weight.md); "today" keeps rule 8's old 1.5 x my playoff chance.
    if team_weight.flat_regular():
        return {w: 1.0 for w in range(current, last + 1)}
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
    """The chance a draw of a later week is 0: ONE table with the board's delivery factor
    (1 - delivery.delivery: the share of a later-week number players don't score because they miss
    games; a DEF 0). The simulation is fed "if he plays" weeks (delivery.if_plays), so missed games
    are counted once, here. HAZARD above is the Sleeper-projection measurement it replaced (Dec 2026)."""
    import delivery
    return 1.0 - delivery.delivery(pos, k) if k > 0 else 0.0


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


def covered_lineup(players: list[dict], slots: list[str], pts: dict[str, float],
                   covers: dict | None = None) -> tuple[float, dict[int, str | None]]:
    """best_lineup with this week's auto-subs (model.slot_value), for a caller without the planner
    (the board itself values this week with it: lineup_impact's this_week).

    covers: {starter id: {"sub": his auto-sub's id, "pts": his slot's worth with that sub, and
    optionally "p_play" (his chance of playing), "sub_pts" (that sub's number) and "subs_ok" (ids
    who could be his sub instead)}}. A starter counts at his slot's worth only while a sub of his is
    on this roster and does NOT start: a sub who starts, or is dropped, covers nobody. The cover
    then passes to anyone in subs_ok who sits (the slot moves by (1 - chance) x the difference
    between the two subs' numbers), or to nobody.
    Who sits to be a sub and who starts are decided together: every choice of one sub (or none) for
    each covered starter is tried, the chosen subs sit out, the rest fill the lineup, and the best
    total counts (the old rule dropped the cover whenever the sub would start, and could not find
    "the starter keeps his cover and the next man starts": review, 2 Dec 2026). A league allows one
    or two auto-subs, so that is a handful of fills. No covers on this roster: best_lineup, exactly."""
    ids = {p["id"] for p in players}
    opts: dict[str, list[tuple[str, float]]] = {}
    for q, c in (covers or {}).items():
        own = pts.get(q) or 0.0
        if q not in ids or own <= 0:
            continue
        o = [(c["sub"], float(c["pts"]))] if c.get("sub") in ids else []
        ref = c.get("sub_pts") if c.get("sub_pts") is not None else pts.get(c.get("sub"))
        if c.get("p_play") is not None and ref is not None:
            o += [(x, c["pts"] + (1.0 - c["p_play"]) * (pts[x] - ref)) for x in c.get("subs_ok") or []
                  if x in ids and x not in (q, c.get("sub")) and (pts.get(x) or 0) > 0]
        o = [(b, v) for b, v in o if v > own]
        if o:
            opts[q] = o
    best = best_lineup(players, slots, pts)                     # nobody covered
    if not opts:
        return best
    qs = list(opts)

    def go(k: int, held: dict[str, str], on: dict[str, float]) -> None:
        """held: {sub: the starter he sits behind}; on: the points with those slots' worth."""
        nonlocal best
        if k == len(qs):
            if held:
                t, a = best_lineup([p for p in players if p["id"] not in held], slots, on)
                # A covered starter who doesn't make this lineup holds no sub: that is the choice
                # without his cover, tried on its own.
                if t > best[0] + 1e-9 and set(held.values()) <= set(a.values()):
                    best = (t, a)
            return
        go(k + 1, held, on)
        for b, v in opts[qs[k]]:
            if b not in held and b not in held.values():
                go(k + 1, {**held, b: qs[k]}, {**on, qs[k]: v})

    go(0, {}, dict(pts))
    return best


def lineup_impact(roster: list[dict], cand: dict, drop_id: str | None, slots: list[str], current: int,
                  weeks: list[int] | None = None, sims: int = N_SIMS, names: dict | None = None,
                  replacement: dict | None = None, covers: dict | None = None, this_week=None,
                  start_gain: dict | None = None) -> dict:
    """What adding `cand` (and dropping `drop_id`) does to my lineup, week by week.

    roster, cand: [{"id", "pos", "weekly": {week: expected points, None on a bye}}];
    this week's value already includes the chance of playing.
    Returns per week: whether he starts at today's projections, the chance he starts
    once projections move and players get hurt, the expected lineup points gained
    (with the drop's lost starts netted off) and whom he'd push out of the lineup.
    replacement: {pos: points} a free agent gives in a later week. From next week on
    a hole can be filled off waivers, so depth is worth only what it adds over that;
    this week's holes are real (the claims are this run).
    this_week: the board's own planner on the roster after the move (waivers.week_move):
    this_week(cand, drop_id) -> {"gain", "own_gain", "starts", "replaces", "fills_hole", "sub"}
    or None. When it answers, this week is its answer (the lineup, the auto-subs and each slot's
    worth as the lineup card sets them) and `covers` is not used; later weeks never use either.
    start_gain: {week: lineup points the move adds that week} for the weeks after this one, worked
    out by the caller on the priced weekly values (waivers.start_week_gain, any position: owner,
    11 Dec 2026, "An add counts only if he plays for me"). Given, a later week is that number, never simulated (no
    injury depth or drift): he starts that week when it is MIN_START_GAIN or more."""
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
        # With covers anyone on the bench may be the next sub, so the drop always counts.
        tk = t0 if drop_id not in a0.values() and not cov else covered_lineup(kept, slots, pts, cov)[0]
        t1, a1 = covered_lineup(kept + [cand], slots, pts, cov)
        return t1 - t0, t1 - tk, a0, a1

    out = []
    for w in weeks:
        k = w - current
        extra = repl if k > 0 else []
        pts = {p["id"]: (p["weekly"].get(w) or 0.0) for p in base + [cand]}
        pts.update({r["id"]: r["repl"] for r in extra})
        planned = this_week(cand, drop_id) if (k == 0 and this_week is not None) else None
        if planned:
            out.append({"week": w, "starts": bool(planned["starts"]), "p_start": 1.0 if planned["starts"] else 0.0,
                        "gain": round(planned["gain"], 2), "own_gain": round(planned["own_gain"], 2),
                        "proj": round(pts[cand["id"]], 1), "replaces": list(planned.get("replaces") or []),
                        "fills_hole": bool(planned.get("fills_hole")),
                        **{k: planned[k] for k in ("sub",) if planned.get(k)}})
            continue
        net, own, a0, a1 = fills(pts, extra, covers if k == 0 else None)
        starts = cand["id"] in a1.values() and own >= MIN_START_GAIN
        if k > 0 and start_gain is not None:
            net = own = float(start_gain.get(w) or 0.0)
            starts = own >= MIN_START_GAIN
        out_ids = [pid for pid in a0.values() if pid and pid not in a1.values()]
        empty = [slots[i] for i, pid in a0.items() if pid is None and a1.get(i) is not None]
        if k == 0 or sims <= 0 or start_gain is not None:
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
    """starter now: in my lineup this week (never as a starter's auto-sub: owner, 11 Dec 2026, a starter
    in doubt is no waiver need). starter soon: in it in a later week at
    today's projections, or likely to be (half the time) with a real gain (a point
    that week). future: a measured future sign, which is a rising projection or keeper value above
    $0 (future_sign); being a rookie is not one. bench: none of these; the depth he'd add when
    starters get hurt still counts in his value, not in his class."""
    now = next((x for x in weeks if x["week"] == current), None)
    if now and now["starts"]:
        return "starter now"
    later = [x for x in weeks if x["week"] > current]
    if any(x["starts"] or (x["p_start"] >= SOON_P and x["gain"] >= SOON_GAIN) for x in later):
        return "starter soon"
    if future_signal:
        return "future"
    return "bench"


def future_sign(rising: bool, future_dollars: float) -> bool:
    """A "future" class needs a real sign: a rising projection, or keeper value that shows as more
    than $0 on the row (future_dollars, one decimal). Without one the row reads "Future" beside
    "future $0" and outranks bench rows worth more (owner's board, Week 13 of 2026)."""
    return bool(rising) or round(future_dollars, 1) > 0


def dollars(x: float) -> int:
    """A dollar amount as the page prints it (whole dollars, rounded down): the one rounding for a bid's
    words, its comparisons and its cap, so a bid never sits under the price its own words say wins and
    never above its worth to my lineup (owner, 17 Dec 2026: a $1.50 worth bid $2 when this rounded half up).
    The tiny tolerance keeps a float 1.9999999 at $2."""
    return int(math.floor(max(0.0, x or 0.0) + 1e-9))


def suggest_bid(value: float, market: dict, faab_left: float, cls: str, need: bool = False,
                hot: bool = False, contested: float | None = None) -> tuple[int, str, str]:
    """(suggested $, verdict, words). Never above my value or my FAAB.
      - worth under $1 to me: skip;
      - worth less than the likely winning bid: $0-1, not worth chasing;
      - fills an empty lineup slot (need): enough to win a bidding war (90th percentile; the 75th when
        LADDER_TUNED, Stage 10);
      - starts now: above the 75th percentile of comparable wins (a hot name: and above
        this season's contested winners at the position);
      - starts later or a future piece: a touch over the likely winner (he can come back
        next run), all capped at value."""
    v = max(0.0, min(value, faab_left))
    likely, p75, p90 = market.get("likely") or 0, market.get("p75") or 0, market.get("p90") or 0
    # Words are marks (owner, 2 Dec: one fact once): "worth $2 · market $6 · bid $1"; the reason
    # for the bid's size goes in brackets only where the bid isn't the market's.
    if v < 1:
        return 0, "skip", "worth under $1 · no claim"
    # One number for the worth: the bid is compared and capped in the whole dollars the words print
    # (gap hunt, 17 Dec 2026: worth $1.9 read "worth $2 · market $2 · bid $1"), never above my FAAB.
    vd = min(dollars(v), int(math.floor(faab_left)))
    if vd < dollars(likely):
        return 1, "below market", f"worth ${vd} · market ${dollars(likely)} · bid $1"
    rungs = ladder()
    floor = likely
    pq = market.get("pq") if rungs["q"] != LADDER_Q else None     # the derived quantile's own mark (DERIVED_R2)
    if pq is not None and (need or cls == "starter now"):
        # round 2: one quantile for an empty spot and a starter; under the median the rule's floor comes down with it
        floor = min(likely, pq)
        target = max(pq, floor) + 1
        how = "to win: fills an empty spot" if need else f"over {round(rungs['q'] * 100)}% of similar wins"
        if hot and contested and not need:
            target, how = max(target, contested + 1), how + " and contested claims"
    elif need:
        # the market holds two upper marks (p75, p90): the empty-spot rung reads the one its quantile names
        top = max(p90, p75, likely) if rungs["need_q"] > LADDER_Q else max(p75, likely)
        target, how = top + 1, "to win: fills an empty spot"
    elif cls == "starter now":
        target, how = max(p75, likely) + 1, ("over 75% of similar wins" + (" and contested claims" if hot and contested else ""))
        if hot and contested:
            target = max(target, contested + 1)
    else:
        target, how = math.ceil(likely * rungs["no_rush"] + 0.5), "no rush"
    target = max(target, math.ceil(floor) + 1) if floor >= 1 else max(target, 1)
    sug = int(min(vd, target, faab_left))
    capped = sug < target
    return sug, ("value-capped" if capped else "bid to win"), (
        f"worth ${vd} · market ${dollars(likely)} · bid ${sug} ({how})"
        + (f" · winning may take ${target:.0f}" if capped else ""))


GO_FOR_IT_HOW = "go for it: this league's price to win"


def go_for_it_bid(imp: dict | None, price_bid: int | None, faab_left: float) -> dict | None:
    """The importance block with its bid raised to the price to win (scripts/go_for_it.py; owner, 13 Dec 2026:
    "a price to win, and bids allowed to reach that price"), or None when nothing changes. Only a Go for it
    player who starts for me now ("starter now") and is worth $1+ to my goals (value_dollars: the week
    weights already carry a playoff or eliminated state, so a team with nothing left to play for keeps its
    $0) is raised; never above my FAAB, never lowered. Every other bid stays as suggest_bid set it."""
    if not imp or price_bid is None or imp.get("class") != "starter now":
        return None
    if imp.get("verdict") in ("free agent", "skip") or (imp.get("value_dollars") or 0) < 1:
        return None
    target = int(min(price_bid, math.floor(max(0.0, faab_left))))
    if target <= (imp.get("suggested") or 0):
        return None
    import re
    why = re.sub(r"bid \$\d+( \([^)]*\))?( · winning may take \$\d+)?", f"bid ${target} ({GO_FOR_IT_HOW})",
                 imp.get("why") or "", count=1)
    return {**imp, "suggested": target, "verdict": "go for it", "why": why, "go_for_it": True}


def importance(roster: list[dict], cand: dict, drop_id: str | None, slots: list[str], current: int,
               faab_left: float, market: dict, playoff_prob: float | None = None, weeks: list[int] | None = None,
               future_pts: float = 0.0, future_signal: bool = False, hot: bool = False,
               future_note: str | None = None, contested: float | None = None, names: dict | None = None, sims: int = N_SIMS,
               replacement: dict | None = None, this_week=None,
               start_gain: dict | None = None) -> dict:
    """The waiver row's "importance" block: class, weeks he'd start, points over the
    lineup player he'd replace, value to me in $, the market's likely winner, the
    suggested bid and why. future_pts: next-season keeper points he adds to my best
    keepers (keepers.pickup's gain; 0 if none), in dollars at this season's dollars a lineup point,
    halved (FUTURE_DISCOUNT) and capped at FUTURE_CAP of my FAAB; future_note: that fact in words;
    future_signal: a rising projection (waivers.rising);
    replacement: {pos: points} still on waivers in later weeks; this_week: the
    board's planner on the roster after the move (lineup_impact), which then decides this week.
    Rule 8: he is a target when he raises this week's lineup by starting (never as a better auto-sub
    for a starter in doubt: owner, 11 Dec 2026, waivers.doubt_plays).
    start_gain (lineup_impact): the later weeks' gains as given (waivers.start_week_gain: the weeks he
    would be in my best lineup). Every row's points, start_gain or not, are weighted as its dollars a
    point are (week_weights: Weeks 15-17 at 1.5x my playoff chance; review B1, one method)."""
    imp = lineup_impact(roster, cand, drop_id, slots, current, weeks, sims, names, replacement, None, this_week,
                        start_gain)
    wts = week_weights(current, playoff_prob)
    dpp = dollars_per_point(faab_left, wts)
    wk = imp["weeks"]
    gain = {x["week"]: x["gain"] for x in wk}
    if isinstance(playoff_prob, dict) and cand.get("pos") in ("K", "DEF"):
        # Playoff weeks: a K or DEF is re-claimed week to week, so after the first week that counts a week
        # where mine is better is a switch back, never a loss that vetoes that first game (gap hunt).
        first = min((w for w in gain if wts.get(w, 0.0) > 0), default=None)
        gain = {w: (g if w == first else max(g, 0.0)) for w, g in gain.items()}
    pts = sum(wts.get(w, 0.0) * g for w, g in gain.items())
    now_value = max(pts, 0.0) * dpp
    fut = min(FUTURE_CAP * faab_left, max(future_pts, 0.0) * dpp * FUTURE_DISCOUNT)
    if dpp == 0 and future_pts > 0 and faab_left > 0:
        # No week left that decides a goal (eliminated): FAAB buys nothing this season, so his keeper
        # value takes the most the keeper component may use.
        fut = FUTURE_CAP * faab_left
    value = min(now_value + fut, faab_left)
    # A week that decides no goal (weight 0: a playoff bye, a place game, a season over) has no game
    # that counts: the class, the need and the words read from the next week that counts, never "Starts
    # now" on a bye (gap hunt, 17 Dec 2026). Its dollars were already 0 through the weights.
    live = [x for x in wk if wts.get(x["week"], 1.0) > 0]
    cls = classify(live, current, future_sign(future_signal, fut))
    need_weeks = [x["week"] for x in live if x["fills_hole"] and x["week"] <= current + 1]
    sug, verdict, why = suggest_bid(value, market, faab_left, cls, need=bool(need_weeks), hot=hot, contested=contested)
    this = next((x for x in live if x["week"] == current), None)
    if cls == "bench" and sug > 1:
        sug, verdict = 1, "bench"
        why = (f"worth ${min(dollars(min(value, faab_left)), int(math.floor(faab_left)))} · "
               f"market ${dollars(market.get('likely') or 0)} · bid $1")
    start_weeks = [x["week"] for x in live if x["starts"]]
    lead = LABELS[cls]
    detail = []
    if this and this["starts"]:
        # True words for a start that projects under the man it replaces (a K/DEF switch drops mine, so
        # he starts at -0.6): "0.6 under Saints", never "-0.6 over Saints" (28 Dec 2026, Week 16 boards).
        g, who = round(this["gain"], 1), ", ".join(this["replaces"]) or "your lineup"
        detail.append(f"{g:+.1f} over {who}" if g > 0 else f"{-g:.1f} under {who}" if g < 0 else f"level with {who}")
        if this.get("sub"):   # a pickup in doubt: the slot counts his auto-sub, so it beats his own number
            detail.append(f"with {this['sub']['name']} as auto-sub {this['sub']['slot']:.1f}")
    later = [x["week"] for x in live if x["week"] > current and (x["starts"] or x["p_start"] >= SOON_P)]
    if later:
        # "Starts soon · W14, W16": the lead already says he starts; "also" after a start this week.
        detail.append({"starter soon": "", "starter now": "also "}.get(cls, "starts ") + "W" + ", W".join(map(str, later)))
    if need_weeks:
        detail.append(f"fills W{need_weeks[0]}'s empty spot")
    kn = future_note or "keeper value"       # "keeps at a 10th (+4.2)", the round and points over its pick
    if fut >= 1:
        detail.append(f"{kn} ${fut:.0f}" if not future_note else f"{kn}, ${fut:.0f} of it")
    elif cls == "future" and round(fut, 1) > 0:
        detail.append(f"{kn} under $1" if not future_note else kn)
    if cls == "future" and future_signal:
        detail.append("projection rising")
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
        "why": " · ".join([lead] + detail) + f". {why[0].upper() + why[1:]}.",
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
            (("likely", 0.5), ("p25", 0.25), ("p75", 0.75), ("p90", 0.9))
            + ((("pq", ladder()["q"]),) if ladder()["q"] != LADDER_Q else ())} | {"n": len(pool)}
