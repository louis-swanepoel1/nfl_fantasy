"""Week-keyed dicts, read one way (standard library only).

model.py builds `players[].ros.weekly` (and the other {week: value} dicts on the board) with int
keys; the same board read back from data/board.json has str keys, because JSON has no int keys.
A reader that looks up `d[w]` works on one and silently misses on the other (30 Nov 2026 review:
future.week_projection and suggestions.byes_single read `str(w)` on the in-memory board, so the
future view leaned on the trades engine and the bye rule always said "look on waivers").

Every reader of a week-keyed dict or week list goes through here, so it gives the same answer on
the in-memory board and on its JSON round trip:

    wk_get(d, w)    the value for week w, whichever way the key is written (default if not listed)
    wk_has(d, w)    week w is listed at all (a listed None means no game that week)
    wk_items(d)     [(int week, value)] in week order
    wk_in(xs, w)    week w is in a list of weeks (ros.byes)
"""
from __future__ import annotations

_MISSING = object()


def week(k) -> int | None:
    """A week key as an int (12, "12", 12.0 -> 12); None when it isn't a week."""
    if isinstance(k, bool):
        return None
    try:
        return int(k)
    except (TypeError, ValueError):
        return None


def wk_get(d: dict | None, w, default=None):
    """d[w] for an int or str key. An int key wins if both spellings are present."""
    w = week(w)
    if not d or w is None:
        return default
    v = d.get(w, _MISSING)
    if v is _MISSING:
        v = d.get(str(w), _MISSING)
    return default if v is _MISSING else v


def wk_has(d: dict | None, w) -> bool:
    return wk_get(d, w, _MISSING) is not _MISSING


def wk_items(d: dict | None) -> list[tuple[int, object]]:
    """[(week, value)] with int weeks, in week order; keys that aren't weeks are skipped."""
    out = {}
    for k, v in (d or {}).items():
        w = week(k)
        if w is not None and (w not in out or isinstance(k, int)):
            out[w] = v
    return sorted(out.items())


def wk_in(xs, w) -> bool:
    """Week w is in a list of weeks, whichever way they are written."""
    w = week(w)
    return w is not None and any(week(x) == w for x in xs or [])
