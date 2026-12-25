#!/usr/bin/env python3
"""season_guard.py: watch an adopted change season by season and tell the owner when this season is clearly worse.

Owner, 25 Dec 2026 ("Watch and tell (Recommended)"; reports/season_guard.md 3.9, last paragraph): each week after
grading, an adopted change whose season so far is clearly worse is flagged to the owner; he says the word and it is
switched off. NOTHING here switches anything off: a fire only tells (page_line, wrap_line). There is no is_on().

The rule (the back-tested monitor, reports/registry/season_guard_20261225.jsonl, primary monitor_z-2_N6_FG_seed1):
for one season and each graded week w in order, d = |off - actual| - |on - actual| on the rows with week <= w,
through stats.paired_diff clustered by team-game (positive = the change misses by less; a NEGATIVE z = the change
misses by more). The first week that is at least the GUARD_MIN_WEEKS-th graded week (graded weeks counted, not week
numbers) with protocol.clearly_worse(z) is the fire. The cut is protocol.SEASON_BLOCK_Z, read through
protocol.clearly_worse only (exactly the cut does not fire; None never fires). The path is kept in full, before
and after the fire.

data/season_guard.json (tracked on main, not deployed to the site):
    {"version": 1, "changes": [{"id", "label", "pos", "adopted", "owner", "remembers", "rule", "seasons": {
        "2027": {"state": "watch" | "flag", "flag_after_week": w | None, "weeks_graded": n,
                 "path": [{"week", "rows", "points", "z"}, ...],
                 "told": {"page": time | None, "wrap": week | None, "scorecard": week | None},
                 "owner": None | {"word": str, "at": iso}}}}]}
"owner" is the owner's answer; no code writes it in this round.

    python3 scripts/season_guard.py show [path]   # each change's Wrap line for its latest season
Standard library only.
"""
from __future__ import annotations

import copy
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import protocol as P  # noqa: E402
import stats as ST  # noqa: E402

GUARD_MIN_WEEKS = 6   # no fire before the 6th graded week of a season (the registered primary's N)

DEFAULT = Path(__file__).resolve().parent.parent / "data" / "season_guard.json"
NOT_EVALUATED = "not evaluated"
STATES = ("watch", "flag")
CHANNELS = ("page", "wrap", "scorecard")
_RULE_KEYS = {"kind", "min_weeks", "z", "rows"}


# ------------------------------------------------------------------ the rule
def _rule(rule) -> int:
    """The rule's min_weeks, after checking it is the one rule this module knows. Raises ValueError otherwise."""
    if not isinstance(rule, dict):
        raise ValueError("a guard rule must be a dict")
    if rule.get("kind") != "monitor":
        raise ValueError(f"unknown guard rule kind {rule.get('kind')!r}")
    if rule.get("z", "protocol.SEASON_BLOCK_Z") != "protocol.SEASON_BLOCK_Z":
        raise ValueError("the guard's cut is protocol.SEASON_BLOCK_Z; no second cut")
    if rule.get("rows", "all") != "all":
        raise ValueError(f"unknown guard rows {rule.get('rows')!r}")
    n = rule.get("min_weeks", GUARD_MIN_WEEKS)
    if isinstance(n, bool) or not isinstance(n, int) or n < 1:
        raise ValueError(f"min_weeks must be a positive whole number, not {n!r}")
    return n


def _row(r):
    if isinstance(r, dict):
        w, c, off, on, y = r["week"], r["cluster"], r["off"], r["on"], r["actual"]
    else:
        w, c, off, on, y = r
    return int(w), c, float(off), float(on), float(y)


def evaluate(pairs, rule) -> dict:
    """The guard's state for ONE season from its graded rows (week, cluster, off, on, actual), tuples or dicts.
    cluster is the team-game key (stats.game_cluster). Returns {state, flag_after_week, weeks_graded, path, told,
    owner}; path has one row per graded week, {week, rows, points, z}: points = the season-to-date sum of
    |off err| - |on err| (negative = more miss with the change), z = stats.paired_diff's (None when too few
    team-games). An unknown rule kind raises ValueError."""
    min_weeks = _rule(rule)
    rows = sorted((_row(r) for r in pairs), key=lambda t: t[0])
    weeks = sorted({t[0] for t in rows})
    path, flag = [], None
    for i, w in enumerate(weeks):
        sub = [t for t in rows if t[0] <= w]
        d = ST.paired_diff([t[2] - t[4] for t in sub], [t[3] - t[4] for t in sub], [t[1] for t in sub])
        points = math.fsum(abs(t[2] - t[4]) - abs(t[3] - t[4]) for t in sub)
        path.append({"week": w, "rows": len(sub), "points": points, "z": d["z"]})
        if flag is None and i + 1 >= min_weeks and P.clearly_worse(d["z"]):
            flag = w
    return {"state": "flag" if flag is not None else "watch", "flag_after_week": flag,
            "weeks_graded": len(weeks), "path": path, "told": _told(), "owner": None}


def _told() -> dict:
    return {c: None for c in CHANNELS}


def update(entry: dict, season, pairs) -> dict:
    """Pure: the entry with this season's state re-evaluated from its rows; what was told and the owner's answer
    are kept."""
    out = copy.deepcopy(entry)
    old = season_state(entry, season) or {}
    st = evaluate(pairs, entry["rule"])
    if isinstance(old.get("told"), dict):
        st["told"] = {c: old["told"].get(c) for c in CHANNELS}
    st["owner"] = old.get("owner")
    out.setdefault("seasons", {})[str(int(season))] = st
    return out


# ------------------------------------------------------------------ reading a state
def season_state(entry, season) -> dict | None:
    """This season's state of an entry, or None (no state, or the entry is not evaluated)."""
    if not isinstance(entry, dict) or entry.get("state") == NOT_EVALUATED:
        return None
    st = (entry.get("seasons") or {}).get(str(int(season)))
    return st if isinstance(st, dict) else None


def fired(entry, season) -> bool:
    st = season_state(entry, season)
    return bool(st) and st.get("state") == "flag" and st.get("flag_after_week") is not None


def latest(entry, season) -> dict | None:
    st = season_state(entry, season)
    path = (st or {}).get("path") or []
    return path[-1] if path else None


def _fire_row(entry, season) -> dict | None:
    st = season_state(entry, season)
    if not fired(entry, season):
        return None
    return next((r for r in st["path"] if r.get("week") == st["flag_after_week"]), None)


def mark_told(entry: dict, season, channel: str, value) -> dict:
    """Pure: the entry with told[channel] = value for this season (page: a time; wrap, scorecard: a week)."""
    if channel not in CHANNELS:
        raise ValueError(f"unknown channel {channel!r}; one of {CHANNELS}")
    if season_state(entry, season) is None:
        raise ValueError(f"no state for season {season} to mark")
    out = copy.deepcopy(entry)
    st = out["seasons"][str(int(season))]
    told = st.get("told") if isinstance(st.get("told"), dict) else _told()
    told[channel] = value
    st["told"] = told
    return out


# ------------------------------------------------------------------ load
def _num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _season_problem(st) -> str | None:
    if not isinstance(st, dict):
        return "a season state is not a record"
    if st.get("state") not in STATES:
        return f"unknown season state {st.get('state')!r}"
    path = st.get("path")
    if not isinstance(path, list):
        return "a season has no weekly path"
    for r in path:
        if not isinstance(r, dict) or isinstance(r.get("week"), bool) or not isinstance(r.get("week"), int):
            return "a weekly path row has no week"
        if r.get("z") is not None and not _num(r.get("z")):
            return "a weekly path row has an unreadable z"
    weeks = [r["week"] for r in path]
    if weeks != sorted(set(weeks)):
        return "the weekly path is out of order"
    f = st.get("flag_after_week")
    if (st["state"] == "flag") != (f is not None) or (f is not None and f not in weeks):
        return "the season's flag does not match its path"
    return None


def _entry_problem(e) -> str | None:
    if not isinstance(e, dict):
        return "an entry is not a record"
    for k in ("id", "pos", "rule"):
        if not e.get(k):
            return f"it has no {k}"
    try:
        _rule(e["rule"])
    except ValueError as ex:
        return str(ex)
    seasons = e.get("seasons", {})
    if not isinstance(seasons, dict):
        return "its seasons are not a record"
    for s, st in seasons.items():
        if not str(s).isdigit():
            return f"season {s!r} is not a year"
        why = _season_problem(st)
        if why:
            return f"season {s}: {why}"
    return None


def _doc_off(why: str) -> tuple[dict, list[str]]:
    return ({"version": None, "changes": [], "state": NOT_EVALUATED},
            [f"Season guard not evaluated: {why}."])


def load(path=DEFAULT) -> tuple[dict, list[str]]:
    """(doc, warnings). Never raises and never reads as a fire: a missing, unreadable or malformed file is the
    whole doc 'not evaluated'; a bad entry (no id, pos or rule, an unknown rule kind, a malformed season) is that
    entry 'not evaluated'. One plain sentence per problem."""
    p = Path(path)
    try:
        doc = json.loads(p.read_text())
    except FileNotFoundError:
        return _doc_off(f"{p.name} is missing")
    except (OSError, ValueError) as ex:
        return _doc_off(f"{p.name} is unreadable ({type(ex).__name__})")
    if not isinstance(doc, dict) or not isinstance(doc.get("changes"), list):
        return _doc_off(f"{p.name} has no list of changes")
    warnings, changes = [], []
    for e in doc["changes"]:
        why = _entry_problem(e)
        if why:
            name = e.get("label") or e.get("id") if isinstance(e, dict) else None
            bad = dict(e) if isinstance(e, dict) else {"raw": e}
            bad["state"] = NOT_EVALUATED
            changes.append(bad)
            warnings.append(f"Season guard: {name or 'a change'} not evaluated, {why}.")
        else:
            changes.append(e)
    return dict(doc, changes=changes), warnings


# ------------------------------------------------------------------ the words
def _fz(z) -> str:
    """z to one decimal; more where one decimal would cross the cut (-2.03 reads -2.03, never -2.0)."""
    if z is None:
        return "n/a"
    for k in (1, 2, 3):
        r = round(z, k)
        if P.clearly_worse(r) == P.clearly_worse(z):
            break
    if r == 0:
        return f"{0:.{k}f}"
    return f"+{r:.{k}f}" if r > 0 else f"{r:.{k}f}"


def _label(entry) -> str:
    if isinstance(entry, dict):
        return str(entry.get("label") or entry.get("id") or "A guarded change")
    return "A guarded change"


def _fit(*forms: str) -> str:
    import model  # the one SAY_MAX and the one way to shrink (model.say_fit)
    return model.say_fit(*forms)


def page_line(entry, season) -> str | None:
    """The owner's page warning once this season has fired, else None."""
    r = _fire_row(entry, season)
    if r is None:
        return None
    lab, z, w = _label(entry), _fz(r.get("z")), r["week"]
    return _fit(f"{lab} has missed by more this season (z {z} after Week {w}): see the Wrap.",
                f"{lab} has missed by more this season: see the Wrap.")


def wrap_line(entry, season) -> str | None:
    """One line a week once the season has a path; 'not evaluated' for an entry that could not be read."""
    lab = _label(entry)
    if isinstance(entry, dict) and entry.get("state") == NOT_EVALUATED:
        return _fit(f"{lab}: not evaluated this week.")
    last = latest(entry, season)
    if last is None:
        return None
    z, w = last.get("z"), last["week"]
    if fired(entry, season):
        f = _fire_row(entry, season)
        if P.clearly_worse(z):
            return _fit(f"{lab}: season so far z {_fz(z)} after Week {w}, worse than without it. Switch it off?",
                        f"{lab}: worse than without it this season. Switch it off?")
        return _fit(f"{lab}: flagged after Week {f['week']} (z {_fz(f.get('z'))}), now z {_fz(z)} after Week {w}. "
                    f"Switch it off?",
                    f"{lab}: flagged after Week {f['week']} this season. Switch it off?")
    if z is None:
        return _fit(f"{lab}: too few games for a read after Week {w}; watching.", f"{lab}: watching.")
    return _fit(f"{lab}: season so far z {_fz(z)} after Week {w}; watching.", f"{lab}: watching.")


# ------------------------------------------------------------------ CLI
def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if not argv or argv[0] != "show":
        print(__doc__)
        return 2
    doc, warnings = load(argv[1] if len(argv) > 1 else DEFAULT)
    for w in warnings:
        print(w)
    for e in doc.get("changes", []):
        seasons = sorted((e.get("seasons") or {}), key=lambda s: int(s)) if isinstance(e.get("seasons"), dict) else []
        line = wrap_line(e, seasons[-1]) if seasons else (wrap_line(e, 0) if e.get("state") == NOT_EVALUATED
                                                            else None)
        print(f"{e.get('id', '?')}: {line or 'no season graded yet'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
