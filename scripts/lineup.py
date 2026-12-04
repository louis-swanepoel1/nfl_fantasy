"""One lineup module: who may start where, and the best lineup (standard library only).

Every "best lineup" in the app (this week's lineup, late swaps, waiver impact, trade values, future
weeks, league odds, the wrap, the ledger's grading) answers the same question, so it is answered
in one place. A free agent, a rostered player and a trade target must be put through the same
lineup rule, or two views can disagree about who starts (reports/lineup_status_inventory.md).

The slots always come from the league (`starting_slots(league["roster_positions"])`); nothing here
knows this league's lineup. Only Sleeper's slot codes are listed (SLOT_ELIGIBLE).

    import lineup as LU                                                   # see the note on the name below
    slots = LU.starting_slots(league["roster_positions"])
    ids = LU.best_lineup(slots, players, value={id: points})              # [id or None per slot]
    ids = LU.best_lineup(slots, players, value=score, fixed={0: "a"}, exclude={"b"})
    total, rows = LU.lineup_points(slots, players, value, replacement={"RB": 6.1})
    picks = LU.pick(slots, positions, values)                             # the fast core: indices
    total, picks = LU.pick_total(slots, positions, values, floors=floors)  # hot loops: no ids, no dicts

Import it as `LU`, never as `lineup`: functions all over scripts/ already have a local or a
parameter called `lineup` (model._swap_plan, future.best_lineup, suggestions.week_lineup, ...),
and there the bare module name is the local list. Nothing in scripts/ binds `LU`
(tests/test_lineup.py checks).

The rule ("best"):
1. as many slots filled as the players allow;
2. among those, the highest total value;
3. ties go to the player listed first.
Then the players are seated the way a manager reads a lineup: the most restrictive slot first
(QB before FLEX before SUPER_FLEX; equal slots in league order), each taking the best starter who
can sit there. With values above zero, rule 1 follows from rule 2. Pass `above=0` to leave a slot
empty rather than start a player worth nothing.

How: when the league's slots are nested (every pair of slots either shares no position or one
holds all of the other's: QB/RB/WR/TE/K/DEF with FLEX and SUPER_FLEX, or with one of WRRB_FLEX
and REC_FLEX), filling the most restrictive slot first with the best eligible player left is
optimal, and that is all the fast path does. WRRB_FLEX next to REC_FLEX is not nested (WR is in
both, RB and TE in one each), and there the greedy fill can be wrong: the general path picks the
starters with augmenting paths (a best-first matching, exact for any slot mix) and seats them in
the same order. Both paths give the same lineup on nested slots (tests/test_lineup.py).
"""
from __future__ import annotations

from functools import lru_cache

# Sleeper's roster_positions codes that never start.
BENCH_SLOTS = ("BN", "IR", "TAXI")
# Sleeper's starting-slot codes -> the positions that may start there, in Sleeper's display order.
# A code that isn't listed takes only its own position (an IDP slot such as "LB").
SLOT_ELIGIBLE = {
    "QB": ("QB",), "RB": ("RB",), "WR": ("WR",), "TE": ("TE",), "K": ("K",), "DEF": ("DEF",),
    "FLEX": ("RB", "WR", "TE"), "WRRB_FLEX": ("RB", "WR"), "REC_FLEX": ("WR", "TE"),
    "SUPER_FLEX": ("QB", "RB", "WR", "TE"),
    "IDP_FLEX": ("DL", "LB", "DB"),
}
FLEX_SLOTS = tuple(s for s, ps in SLOT_ELIGIBLE.items() if len(ps) > 1)


# ---------------------------------------------------------------------------
# Slots and eligibility
# ---------------------------------------------------------------------------
def starting_slots(roster_positions, skip=()) -> list[str]:
    """The league's starting slots, in league order: roster_positions without the bench, IR and
    taxi spots. `skip` leaves out slot codes a caller doesn't value (trades: ("K", "DEF"))."""
    return [s for s in roster_positions or [] if s not in BENCH_SLOTS and s not in skip]


def eligible(slot: str) -> tuple[str, ...]:
    """Positions that may start in this slot."""
    return SLOT_ELIGIBLE.get(slot) or (slot,)


def can_start(pos: str | None, slot: str) -> bool:
    return pos in eligible(slot)


def close_call_line(slot: str, start: str, nxt: str, alternatives: int) -> str:
    """A close call's line (suggestions this week, Future lineups): "Close call at WR: start A, B is
    next" names the next player only when 2+ bench players could take that slot. With one, he is
    the only one there is (owner, 4 Dec 2026: "Close call at QB: start Daniels, Williams is next --
    Obviously Williams is next. Remove that part"); the why still names him with his number.
    alternatives: bench players eligible for the slot (can_start) who could start there."""
    return f"Close call at {slot}: start {start}" + (f", {nxt} is next" if alternatives >= 2 else "")


def slots_for(pos: str | None, slots) -> list[int]:
    """Indices of the league's slots this position may start in."""
    return [i for i, s in enumerate(slots) if pos in eligible(s)]


def share_slot(pos_a: str | None, pos_b: str | None, slots) -> bool:
    """Can one take the other's place: is there a slot in THIS league both may start in?"""
    return any(pos_a in e and pos_b in e for e in map(eligible, slots))


def fill_order(slots) -> list[int]:
    """Slot indices in seating order: the most restrictive first, equal slots in league order."""
    return list(_plan(tuple(slots))[0])


def is_nested(slots) -> bool:
    """True when every pair of slots shares no position or one holds all of the other's (the
    fast path applies). False for WRRB_FLEX beside REC_FLEX."""
    return _plan(tuple(slots))[2]


@lru_cache(maxsize=256)
def _plan(slots: tuple) -> tuple:
    """(seating order, eligible set per slot, nested?) for one slot list, worked out once."""
    elig = tuple(frozenset(eligible(s)) for s in slots)
    order = tuple(sorted(range(len(slots)), key=lambda i: (len(elig[i]), i)))
    sets = set(elig)
    nested = all(a <= b or b <= a or not (a & b) for a in sets for b in sets)
    return order, elig, nested


# ---------------------------------------------------------------------------
# The core: candidate indices per slot
# ---------------------------------------------------------------------------
def pick(slots, positions, values, replacement: dict | None = None, floors=None) -> list[int]:
    """The best lineup as candidate indices: [index into positions/values, or -1, per slot].

    positions[i] and values[i] (two lists) describe candidate i; every candidate may start (drop
    the ones who may not before calling) and is a different player (there are no ids here, so a
    player passed twice is two candidates; best_lineup and lineup_points drop the repeat).
    replacement {pos: points}: any slot can instead take a waiver pickup worth the best
    replacement level among its positions, so a candidate starts only when he is worth at least
    that; such a slot reads -1 and is worth slot_floors(...)[slot] (`floors`: that list, when the
    caller already has it).
    This is the function to call in a hot loop (league odds, trade values)."""
    order, elig, nested = _plan(tuple(slots))
    if floors is None and replacement:
        floors = slot_floors(slots, replacement)
    if nested:
        return _pick_nested(order, elig, positions, values, floors)
    return _pick_general(order, elig, positions, values, floors)


def slot_floors(slots, replacement: dict | None) -> list[float]:
    """What an empty slot is worth with a waiver pickup in it: the best replacement level among
    the slot's positions (0 without one)."""
    r = replacement or {}
    return [max([r.get(p) or 0.0 for p in eligible(s)], default=0.0) for s in slots]


def _pick_nested(order, elig, positions, values, floors) -> list[int]:
    """Nested slots: the most restrictive slot first, each the best eligible candidate left.
    Candidates wait in one best-first queue per position, so a slot looks at one head per
    position instead of scanning the roster."""
    queues: dict = {}
    # Best first, equal values in the order given (the sort is stable), then turned round so that
    # pop() takes the best.
    for i in sorted(range(len(positions)), key=values.__getitem__, reverse=True):
        queues.setdefault(positions[i], []).append(i)
    for q in queues.values():
        q.reverse()
    out = [-1] * len(elig)
    for j in order:
        best, bq = -1, None
        for p in elig[j]:
            q = queues.get(p)
            if q:
                i = q[-1]
                if best < 0 or values[i] > values[best] or (values[i] == values[best] and i < best):
                    best, bq = i, q
        if best >= 0 and (floors is None or values[best] >= floors[j]):
            bq.pop()
            out[j] = best
    return out


def _pick_general(order, elig, positions, values, floors) -> list[int]:
    """Any slot mix: choose the starters best first, keeping a candidate when he and everyone
    chosen before him can still all be seated (an augmenting path); that is exact, because the
    sets of players who can start together form a matroid. Then seat them in `order`.
    With floors, each slot has its own stand-in worth the floor, who can sit only there."""
    n, m = len(positions), len(elig)
    vals = list(values) + (list(floors) if floors else [])

    def ok(i: int, j: int) -> bool:
        return positions[i] in elig[j] if i < n else i - n == j

    def seat(i: int, slots_left, seated: dict, seen: set) -> bool:
        for j in slots_left:
            if j in seen or not ok(i, j):
                continue
            seen.add(j)
            if j not in seated or seat(seated[j], slots_left, seated, seen):
                seated[j] = i
                return True
        return False

    # Best first. Equal values: a player before a stand-in, players in the order given, and the
    # stand-in of the slot seated last first (so the earlier slot keeps the player, as on the
    # fast path).
    rank = {j: k for k, j in enumerate(order)}
    chosen: dict[int, int] = {}                                   # slot -> candidate (any seating)
    for i in sorted(range(len(vals)), key=lambda i: (-vals[i], i) if i < n else (-vals[i], n, -rank[i - n])):
        seat(i, order, chosen, set())
    starters = sorted(chosen.values(), key=lambda i: (-vals[i], min(i, n)))
    # Seat them the way the fast path does: each slot in order takes the best starter who can sit
    # there and still leaves a seat for every other starter.
    out = [-1] * m
    left = list(order)
    for j in order:
        left.remove(j)
        for i in starters:
            if not ok(i, j):
                continue
            rest: dict[int, int] = {}
            if all(seat(k, left, rest, set()) for k in starters if k != i):
                out[j] = i if i < n else -1
                starters.remove(i)
                break
    return out


# ---------------------------------------------------------------------------
# The friendly forms
# ---------------------------------------------------------------------------
def _ids(players, key) -> list:
    if key is not None:
        return [key(p) for p in players]
    return [p["id"] if isinstance(p, dict) else p for p in players]


def _fixed(fixed) -> dict:
    """`fixed` with whole-number slot indices. A key that came back from JSON as text ("0")
    counts as that index; a key that isn't a slot index is no lock and is ignored."""
    out = {}
    for j, pid in (fixed or {}).items():
        if isinstance(j, str) and j.strip().isdigit():
            j = int(j)
        if isinstance(j, int):
            out[j] = pid
    return out


def _candidates(slots, players, value, fixed, exclude, pos, key, above):
    """(free slot indices, candidate ids, positions, values, {fixed id: value}) once fixed slots,
    excluded players and players not worth starting are taken out. A player listed twice counts
    once, as first listed: nobody starts in two slots."""
    players = list(players)
    ids = _ids(players, key)
    # value and pos: a {id: x} mapping or a function of the player; pos defaults to player["pos"].
    if callable(value):
        vals = [value(p) or 0.0 for p in players]
    else:
        get = value.get
        vals = [get(i) or 0.0 for i in ids]
    held = set(fixed.values()) if fixed else ()
    gone = set(exclude) if exclude else ()
    keep, held_val = range(len(ids)), {}
    if held or gone or above is not None or len(set(ids)) != len(ids):
        keep, seen = [], set()
        for k, pid in enumerate(ids):
            if pid in seen:
                continue
            seen.add(pid)
            if pid in held:
                held_val[pid] = vals[k]
            elif pid not in gone and (above is None or vals[k] > above):
                keep.append(k)
    if pos is None:
        c_pos = [players[k]["pos"] for k in keep]
    elif callable(pos):
        c_pos = [pos(players[k]) for k in keep]
    else:
        c_pos = [pos.get(ids[k]) for k in keep]
    free = [j for j in range(len(slots)) if j not in fixed] if fixed else range(len(slots))
    return free, [ids[k] for k in keep], c_pos, [vals[k] for k in keep], held_val


def best_lineup(slots, players, value, fixed: dict | None = None, exclude=None, *,
                pos=None, key=None, above: float | None = None) -> list:
    """The best lineup from `players`: [player id or None, per slot], aligned with `slots`.

    players  the players who may start (leave out byes, IR and whoever is ruled out). Dicts with
             "id" and "pos" by default, or ids with `pos` given as {id: pos}.
    value    {id: points} or a function of the player. A missing value counts 0.
    fixed    {slot index: id} locked in place (a starter whose game has kicked off). He keeps the
             slot whether or not he is in `players` or eligible, and plays nowhere else. An index
             read back from JSON as text ("5") is honoured.
    exclude  ids that must not start (a locked bench player, a late swap's backup).
    pos, key readers for other shapes: {id: pos} or a function of the player; key(player) -> id.
    above    start only players worth more than this (0: an empty slot beats a zero)."""
    slots = list(slots)
    fixed = _fixed(fixed)
    free, ids, c_pos, c_val, _ = _candidates(slots, players, value, fixed, exclude, pos, key, above)
    out = [None] * len(slots)
    for j, pid in fixed.items():
        if 0 <= j < len(slots):
            out[j] = pid
    for j, i in zip(free, pick([slots[j] for j in free] if fixed else slots, c_pos, c_val)):
        if i >= 0:
            out[j] = ids[i]
    return out


def lineup_points(slots, players, value, fixed: dict | None = None, exclude=None, *,
                  pos=None, key=None, above: float | None = None,
                  replacement: dict | None = None) -> tuple[float, list[tuple]]:
    """(total, [(slot, id or None, points)] per slot) for the best lineup, as best_lineup.
    The total is added in seating order (fill_order), as the fills it replaces add it.
    replacement {pos: points}: a slot is worth at least a waiver pickup at replacement level, and
    a player starts only when he is worth at least that (the slot then reads id None with the
    replacement's points). A fixed player counts his own value."""
    slots = list(slots)
    fixed = _fixed(fixed)
    free, ids, c_pos, c_val, held = _candidates(slots, players, value, fixed, exclude, pos, key, above)
    sub = [slots[j] for j in free] if fixed else slots
    floors = slot_floors(sub, replacement) if replacement else None
    rows: list = [(s, None, 0.0) for s in slots]
    for j, pid in fixed.items():
        if 0 <= j < len(slots):
            rows[j] = (slots[j], pid, held.get(pid, 0.0))
    for k, (j, i) in enumerate(zip(free, pick(sub, c_pos, c_val, floors=floors))):
        if i >= 0:
            rows[j] = (slots[j], ids[i], c_val[i])
        elif floors:
            rows[j] = (slots[j], None, floors[k])
    return _total(slots, [r[2] for r in rows]), rows


def pick_total(slots, positions, values, replacement: dict | None = None, floors=None) -> tuple[float, list[int]]:
    """(the best lineup's points, pick(...)'s indices) from parallel positions/values: the
    hot-loop form of lineup_points (waiver impact, trade values). Candidates must already be the
    ones worth starting. `floors`: slot_floors(slots, replacement), when the caller keeps it; a
    slot left to a waiver pickup counts its floor.
    The points are added slot by slot in seating order. The fills this module replaces add them
    that way, and float addition depends on the order (so does the built-in sum, which
    compensates): a migrated total stays the same number to the last bit."""
    order, elig, nested = _plan(tuple(slots))
    if floors is None and replacement:
        floors = slot_floors(slots, replacement)
    picks = (_pick_nested if nested else _pick_general)(order, elig, positions, values, floors)
    total = 0.0
    for j in order:
        i = picks[j]
        if i >= 0:
            total += values[i]
        elif floors is not None:
            total += floors[j]
    return total, picks


def best_total(slots, positions, values, replacement: dict | None = None, floors=None) -> float:
    """pick_total's points alone."""
    return pick_total(slots, positions, values, replacement, floors)[0]


def _total(slots, points) -> float:
    """Points per slot, added in seating order (see pick_total)."""
    total = 0.0
    for j in _plan(tuple(slots))[0]:
        total += points[j]
    return total


def feasible(positions, slots) -> bool:
    """Can players at these positions all start together in these slots?"""
    positions = list(positions)
    picks = pick(slots, positions, [1.0] * len(positions))
    return sum(1 for i in picks if i >= 0) == len(positions)


def bench(players, lineup_ids, *, key=None) -> list:
    """The players not in the lineup, in the order given."""
    started = {x for x in lineup_ids if x is not None}
    players = list(players)
    return [p for p, i in zip(players, _ids(players, key)) if i not in started]
