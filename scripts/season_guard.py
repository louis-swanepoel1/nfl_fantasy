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
A monitor may instead watch rest-of-season totals (rule.measure "ros_sum"; owner, 29 Dec 2026: "Rest-of-season
totals (Recommended)", later_delivery): at each graded week the rows so far are summed per (player, origin week)
and d is on those totals, clustered by team-season (reports/season_guard.md "Rest-of-season totals").

One format, read and written by everything (data/season_guard.json, tracked on main and not deployed; the
weekly job's state guard/season_guard_state.json on the blend-train branch; its CI copy .cache/season_guard.json):
    {"version": 1, "changes": [{"id", "label", "pos", "adopted", "owner", "remembers", "rule", "switch",
        "answers": {"2027": {"word": "off" | "keep", "at": iso}},          # the owner's answer (data/ only)
        "seasons": {
        "2027": {"state": "watch" | "flag", "flag_after_week": w | None, "weeks_graded": n,
                 "path": [{"week", "rows", "points", "z"}, ...],
                 "flag_row": {"week", "rows", "points", "z"},              # only on a flag kept for the season
                 "told": {"page": time | None, "wrap": week | None, "scorecard": week | None},
                 "owner": None | {"word": str, "at": iso},
                 ...audit keys of the weekly job (through_week, pairs, pairs_sha256, arms, z_cut, min_weeks)}}}]}
A flag stays for the season (update, take): a season already flagged keeps its first flag_after_week whatever
later rows say, with the row it fired on as flag_row; a new season starts on watch. The owner's answer lives in
data/season_guard.json's "answers" (the answer command); load_merged copies it into the season's "owner", so a
weekly state that does not know it never drops it. An answer changes no switch: "off" is applied by the chief of
staff as a normal switch PR; applied() reads the live code (APPLIED, per switch kind), so the lines say "switch PR
pending" only until that PR lands, then "switched off" (Wrap) and nothing on the page.

    python3 scripts/season_guard.py show [path]                       # each change's Wrap line, latest season
    python3 scripts/season_guard.py take <fetched state file>         # CI: copy a valid weekly state to .cache
    python3 scripts/season_guard.py answer <id> <season> off|keep     # the owner's answer into data/
Standard library only.
"""
from __future__ import annotations

import copy
import json
import math
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import protocol as P  # noqa: E402
import stats as ST  # noqa: E402

GUARD_MIN_WEEKS = 6   # no fire before the 6th graded week of a season (the registered primary's N)

ROOT = Path(__file__).resolve().parent.parent
DEFAULT = ROOT / "data" / "season_guard.json"            # the guarded changes (entries); a state may sit in it too
CACHE_STATE = ROOT / ".cache" / "season_guard.json"      # the weekly job's state, copied in by CI (round 2)
STATE_ENV = "SEASON_GUARD_STATE"                         # an explicit state file wins
NOT_EVALUATED = "not evaluated"
STATES = ("watch", "flag")
CHANNELS = ("page", "wrap", "scorecard")
ANSWERS = ("off", "keep")


# ------------------------------------------------------------------ the rule
# The case-count guard for rare events (kind "monitor_cases"): no fire before the season holds GUARD_MIN_CASES
# graded cases. Derived, not chosen: nested walk-forward over held-out 2023-2026 on the hurt-family week cases
# (reports/adopt_and_guard_min_cases.json, scripts/dev/adoptguard/min_cases.py; registered primary
# hurt_case_guard_min_cases / nested_min_cases in reports/registry/adopt_and_guard_20261225.jsonl).
GUARD_MIN_CASES = 6      # nested pick 8/6/6/6 (2023-26), 1 held-out false fire (bar <= 1: pass); all six seasons: 6

KINDS = ("monitor", "monitor_cases", "tally")
# What a monitor's rows are scored on (rule key "measure"; owner, 29 Dec 2026: "Rest-of-season totals (Recommended)"
# for later_delivery, reports/season_guard.md "Rest-of-season totals (29 Dec 2026)"):
#   weekly   each row on its own (the default; every entry before 29 Dec 2026)
#   ros_sum  rest-of-season totals: rows grouped by (key, origin week), each group's off, on and actual summed over
#            its target weeks graded so far, one paired row per group, clustered by its team-season (team_season)
MEASURES = ("weekly", "ros_sum")


def team_season(season, team) -> str:
    """The team-season cluster key of a ros_sum row ('2026:KC')."""
    return f"{int(season)}:{team}"


def _rule_read(rule) -> dict:
    """The rule read into the one walk's settings {min_weeks, min_cases, squared, flags}, after checking it is a
    rule this module knows. Raises ValueError otherwise.
      monitor        points form: d = |off - actual| - |on - actual|; fires from the min_weeks-th graded week.
      monitor_cases  case form for rare events (a chance against what happened, 1 played / 0 not):
                     d = (off - actual)^2 - (on - actual)^2; fires once the season holds min_cases cases.
      tally          the case form's running tally only (k of n played, said p%): never flags."""
    if not isinstance(rule, dict):
        raise ValueError("a guard rule must be a dict")
    kind = rule.get("kind")
    if kind not in KINDS:
        raise ValueError(f"unknown guard rule kind {kind!r}")
    if rule.get("z", "protocol.SEASON_BLOCK_Z") != "protocol.SEASON_BLOCK_Z":
        raise ValueError("the guard's cut is protocol.SEASON_BLOCK_Z; no second cut")
    if rule.get("rows", "all") != "all":
        raise ValueError(f"unknown guard rows {rule.get('rows')!r}")
    measure = rule.get("measure", "weekly")
    if measure not in MEASURES:
        raise ValueError(f"unknown guard measure {measure!r}")
    if measure != "weekly" and kind != "monitor":
        raise ValueError(f"the {measure!r} measure is for kind 'monitor' only, not {kind!r}")
    if kind == "monitor":
        n = rule.get("min_weeks", GUARD_MIN_WEEKS)
        if isinstance(n, bool) or not isinstance(n, int) or n < 1:
            raise ValueError(f"min_weeks must be a positive whole number, not {n!r}")
        out = {"min_weeks": n, "min_cases": 1, "squared": False, "flags": True}
        if measure != "weekly":
            out["measure"] = measure
        return out
    if kind == "tally":
        return {"min_weeks": 1, "min_cases": 1, "squared": True, "flags": False}
    n = rule.get("min_cases", GUARD_MIN_CASES)
    if isinstance(n, bool) or not isinstance(n, int) or n < 1:
        raise ValueError(f"min_cases must be a positive whole number, not {n!r}")
    return {"min_weeks": 1, "min_cases": n, "squared": True, "flags": True}


def _rule(rule) -> int:
    """The rule's min_weeks (1 for the case kinds), after checking it is a rule this module knows."""
    return _rule_read(rule)["min_weeks"]


def is_ros_sum(entry_or_rule) -> bool:
    """True for a monitor on rest-of-season totals (rule.measure "ros_sum"): the words say so."""
    r = entry_or_rule.get("rule", entry_or_rule) if isinstance(entry_or_rule, dict) else None
    return isinstance(r, dict) and r.get("measure") == "ros_sum"


def is_cases(entry_or_rule) -> bool:
    """True for the case kinds (monitor_cases, tally): the words say cases, not weeks."""
    r = entry_or_rule.get("rule", entry_or_rule) if isinstance(entry_or_rule, dict) else None
    return isinstance(r, dict) and r.get("kind") in ("monitor_cases", "tally")


def _row(r):
    if isinstance(r, dict):
        w, c, off, on, y = r["week"], r["cluster"], r["off"], r["on"], r["actual"]
    else:
        w, c, off, on, y = r
    return int(w), c, float(off), float(on), float(y)


def _ros_row(r):
    """A ros_sum row: (week, cluster, off, on, actual, (key, origin)); week = the target week (graded when it is
    played), origin = the week the values were published, key = the player."""
    if isinstance(r, dict):
        w, o, k, c, off, on, y = r["week"], r["origin"], r["key"], r["cluster"], r["off"], r["on"], r["actual"]
    else:
        w, o, k, c, off, on, y = r
    return int(w), c, float(off), float(on), float(y), (str(k), int(o))


def _totals(sub) -> list:
    """ros_sum: the rows so far grouped by (key, origin), off, on and actual summed per group (math.fsum), one
    (week, cluster, off, on, actual) row per group, clustered by the group's first row's cluster (its team-season)."""
    groups = {}
    for t in sub:
        groups.setdefault(t[5], []).append(t)
    return [(g[0][0], g[0][1], math.fsum(t[2] for t in g), math.fsum(t[3] for t in g), math.fsum(t[4] for t in g))
            for _, g in sorted(groups.items())]


def walk(rows, min_weeks: int = GUARD_MIN_WEEKS, min_cases: int = 1, squared: bool = False,
         flags: bool = True, measure: str = "weekly") -> dict:
    """The one walk behind every rule (evaluate) and every derivation (scripts/dev/adoptguard/min_cases.py).
    rows: (week, cluster, off, on, actual). For each graded week w in order, d on the rows with week <= w through
    stats.paired_diff clustered by team-game (squared: the case form). The fire is the first week that is at
    least the min_weeks-th graded week, with at least min_cases rows so far and protocol.clearly_worse(z).
    measure "ros_sum": rows (week, origin, key, cluster, off, on, actual) are first summed per (key, origin) over
    the weeks <= w (_totals), so d is on rest-of-season totals so far, clustered by team-season; rows = groups."""
    if measure not in MEASURES:
        raise ValueError(f"unknown guard measure {measure!r}")
    ros = measure == "ros_sum"
    rows = sorted((_ros_row(r) if ros else _row(r) for r in rows), key=lambda t: t[0])
    weeks = sorted({t[0] for t in rows})
    loss = (lambda e: e * e) if squared else abs
    path, flag = [], None
    for i, w in enumerate(weeks):
        sub = [t for t in rows if t[0] <= w]
        if ros:
            sub = _totals(sub)
        d = ST.paired_diff([t[2] - t[4] for t in sub], [t[3] - t[4] for t in sub], [t[1] for t in sub],
                           squared=squared)
        points = math.fsum(loss(t[2] - t[4]) - loss(t[3] - t[4]) for t in sub)
        row = {"week": w, "rows": len(sub), "points": points, "z": d["z"]}
        if squared:   # the tally: how many played and the chance said on average
            row["played"] = int(round(math.fsum(t[4] for t in sub)))
            row["said"] = math.fsum(t[3] for t in sub) / len(sub)
        path.append(row)
        if flags and flag is None and i + 1 >= min_weeks and len(sub) >= min_cases and P.clearly_worse(d["z"]):
            flag = w
    return {"state": "flag" if flag is not None else "watch", "flag_after_week": flag,
            "weeks_graded": len(weeks), "path": path}


def evaluate(pairs, rule) -> dict:
    """The guard's state for ONE season from its graded rows (week, cluster, off, on, actual), tuples or dicts.
    cluster is the team-game key (stats.game_cluster). Returns {state, flag_after_week, weeks_graded, path, told,
    owner}; path has one row per graded week, {week, rows, points, z}: points = the season-to-date sum of
    loss(off err) - loss(on err) (negative = more miss with the change; loss |e|, or e^2 for the case kinds, whose
    rows also carry played and said), z = stats.paired_diff's (None when too few team-games). An unknown rule
    kind raises ValueError. One code path for every kind (walk). rule.measure "ros_sum" (kind monitor only): the
    rows are dicts {week (target week), origin, key, cluster (team_season), off, on, actual}, scored on each
    (key, origin)'s rest-of-season total so far; path rows count groups."""
    st = walk(pairs, **_rule_read(rule))
    st.update(told=_told(), owner=None)
    return st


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
    out.setdefault("seasons", {})[str(int(season))] = keep_flag(st, old) if old else st
    return out


def keep_flag(new: dict, old: dict | None) -> dict:
    """Pure: a flag stays for the season. `new` and `old` are states of the SAME season; when `old` is flagged and
    `new` is not (or flags later), `new` keeps old's flag_after_week, with the row it fired on as flag_row (new's
    path may no longer bear it out). A flag week missing from new's path keeps `old` whole. Else `new`."""
    if not isinstance(old, dict) or old.get("state") != "flag" or old.get("flag_after_week") is None:
        return new
    f = old["flag_after_week"]
    if new.get("state") == "flag" and new.get("flag_after_week") is not None and new["flag_after_week"] <= f:
        return new
    row = old.get("flag_row") if isinstance(old.get("flag_row"), dict) else \
        next((r for r in old.get("path") or [] if r.get("week") == f), None)
    if f not in [r.get("week") for r in new.get("path") or []] or row is None:
        return copy.deepcopy(old)
    out = copy.deepcopy(new)
    out.update(state="flag", flag_after_week=f, flag_row=copy.deepcopy(row))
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
    kept = st.get("flag_row")
    if isinstance(kept, dict) and kept.get("week") == st["flag_after_week"]:
        return kept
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


def _season_problem(st, min_weeks: int = GUARD_MIN_WEEKS, min_cases: int = 1, flags: bool = True) -> str | None:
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
    if f is not None:   # a flag the path does not bear out is a bad file, never a fire (the rule, as evaluate)
        i = weeks.index(f)
        kept = st.get("flag_row")
        if kept is not None:   # a flag kept for the season (keep_flag): the row it fired on must be a fire
            if not isinstance(kept, dict) or kept.get("week") != f or (kept.get("z") is not None
                                                                         and not _num(kept.get("z"))):
                return "the season's kept flag has no fire row"
            z = kept.get("z")
        else:
            z = path[i].get("z")
        rows = (kept if kept is not None else path[i]).get("rows", path[i].get("rows"))
        if not flags or i + 1 < min_weeks or not P.clearly_worse(z) or \
                (min_cases > 1 and not (isinstance(rows, int) and rows >= min_cases)):
            return "the season's flag is not a fire by its path"
    o = st.get("owner")
    if o is not None and not (isinstance(o, dict) and o.get("word") in ANSWERS):
        return "the season's owner answer is unreadable"
    return None


def _answers_problem(a) -> str | None:
    if a is None:
        return None
    if not isinstance(a, dict):
        return "its answers are not a record"
    for s, v in a.items():
        if not str(s).isdigit():
            return f"answer season {s!r} is not a year"
        if not isinstance(v, dict) or v.get("word") not in ANSWERS or not isinstance(v.get("at"), str):
            return f"the answer for {s} is unreadable"
    return None


def _entry_problem(e) -> str | None:
    if not isinstance(e, dict):
        return "an entry is not a record"
    for k in ("id", "pos", "rule"):
        if not e.get(k):
            return f"it has no {k}"
    try:
        rr = _rule_read(e["rule"])
    except ValueError as ex:
        return str(ex)
    why = _answers_problem(e.get("answers"))
    if why:
        return why
    seasons = e.get("seasons", {})
    if not isinstance(seasons, dict):
        return "its seasons are not a record"
    for s, st in seasons.items():
        if not str(s).isdigit():
            return f"season {s!r} is not a year"
        why = _season_problem(st, rr["min_weeks"], rr["min_cases"], rr["flags"])
        if why:
            return f"season {s}: {why}"
    return None


def _doc_off(why: str) -> tuple[dict, list[str]]:
    return ({"version": None, "changes": [], "state": NOT_EVALUATED, "why": why},
            [f"Season guard not evaluated ({why})."])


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
        return _doc_off(f"{p.name} is unreadable: {type(ex).__name__}")
    return _check(doc, p.name)


def _check(doc, name: str) -> tuple[dict, list[str]]:
    """load()'s checks on a parsed doc (also used on a merged doc)."""
    if not isinstance(doc, dict) or not isinstance(doc.get("changes"), list):
        return _doc_off(f"{name} has no list of changes")
    warnings, changes = [], []
    for e in doc["changes"]:
        why = _entry_problem(e)
        if why:
            name = e.get("label") or e.get("id") if isinstance(e, dict) else None
            bad = dict(e) if isinstance(e, dict) else {"raw": e}
            bad["state"], bad["why"] = NOT_EVALUATED, why
            changes.append(bad)
            warnings.append(f"Season guard: {name or 'a change'} not evaluated, {why}.")
        else:
            changes.append(e)
    return dict(doc, changes=changes), warnings


# ------------------------------------------------------------------ the state file and the merge
def state_path(env=None) -> Path:
    """Where a build reads the guard's state: $SEASON_GUARD_STATE, else .cache/season_guard.json when present
    (CI copies the weekly job's state there, round 2), else data/season_guard.json (entries only today: no line).
    Full, fast and team-news builds read the same file."""
    env = os.environ if env is None else env
    if env.get(STATE_ENV):
        return Path(env[STATE_ENV])
    return CACHE_STATE if CACHE_STATE.exists() else DEFAULT


def load_merged(state=None, entries=DEFAULT, ledger=None) -> tuple[dict, list[str]]:
    """The arm kinds' seasons from `state`, then the ledger kinds' from `ledger` (default ledger_state_path())."""
    doc, warnings = _load_merged_arm(state, entries)
    if ledger is False:
        return doc, warnings
    doc, more = _merge_ledger(doc, ledger_state_path() if ledger is None else ledger)
    return doc, warnings + more


def _load_merged_arm(state=None, entries=DEFAULT) -> tuple[dict, list[str]]:
    """(doc, warnings): the guarded changes from `entries` with each one's seasons taken from the state file
    `state` (same format; matched by id). No state, or the entries file itself: the entries as they are. A state
    file that is missing or malformed makes the whole doc 'not evaluated' (one warning): never a fire. A change
    the state does not hold keeps its own seasons (none today). Never raises."""
    doc, warnings = load(entries)
    try:
        same = state is None or Path(state).resolve() == Path(entries).resolve()
    except (OSError, RuntimeError, TypeError) as ex:
        return _doc_off(f"state path unusable: {type(ex).__name__}")
    if same or doc.get("state") == NOT_EVALUATED:
        return doc, warnings
    sdoc, swarn = load(state)
    if sdoc.get("state") == NOT_EVALUATED:
        return sdoc, swarn
    held = {e.get("id"): e for e in sdoc["changes"] if isinstance(e, dict) and e.get("id")}
    merged = []
    for e in doc["changes"]:
        s = held.get(e.get("id")) if isinstance(e, dict) else None
        if s is None or e.get("state") == NOT_EVALUATED:
            merged.append(e)
        elif s.get("state") == NOT_EVALUATED:
            merged.append(dict(e, state=NOT_EVALUATED))
        else:
            merged.append(with_answers(dict(e, seasons=copy.deepcopy(s.get("seasons") or {}))))
    out, more = _check(dict(doc, changes=merged), Path(state).name)
    return out, warnings + [w for w in swarn + more if w not in warnings]


def with_answers(entry: dict) -> dict:
    """Pure: the entry with each answered season's state carrying the owner's answer ("answers" -> "owner"); the
    answer in "answers" (data/season_guard.json) wins over a state's copy. Seasons with no state are left alone."""
    ans = entry.get("answers") if isinstance(entry, dict) else None
    if not isinstance(ans, dict) or not isinstance(entry.get("seasons"), dict):
        return entry
    out = copy.deepcopy(entry)
    for s, v in ans.items():
        st = out["seasons"].get(str(s))
        if isinstance(st, dict) and isinstance(v, dict):
            st["owner"] = {"word": v.get("word"), "at": v.get("at")}
    return out


def as_of(entry, season, week) -> dict | None:
    """Pure: the entry as it stood after `week` of `season` (path rows to that week; a fire after it not yet
    seen). Each path row is already season-to-date, so the cut is exact. week None: the entry as it is."""
    if week is None or season_state(entry, season) is None:
        return entry
    out = copy.deepcopy(entry)
    st = out["seasons"][str(int(season))]
    st["path"] = [r for r in st.get("path") or [] if r.get("week") is not None and r["week"] <= int(week)]
    f = st.get("flag_after_week")
    if f is not None and f > int(week):
        st["state"], st["flag_after_week"] = "watch", None
        st.pop("flag_row", None)
    return out


def owner_warnings(season, path=None) -> list[str]:
    """The owner's page warnings: one page_line per guarded change that has fired this season. A file that could
    not be read adds NO page line, only a build-log note (printed). Append to the OWNER's warnings only, after the
    other teams' snapshot (build_board.py). Nothing else changes: a fire never changes a number."""
    doc, warnings = load_merged(state_path() if path is None else path)
    out = [x for x in (page_line(e, season) for e in doc.get("changes") or []) if x]
    for w in warnings:
        print(f"season guard (build log only): {w}")
    return out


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


def answer_of(entry, season) -> str | None:
    """The owner's word for this season ('off' or 'keep'), or None."""
    o = (season_state(entry, season) or {}).get("owner")
    w = o.get("word") if isinstance(o, dict) else None
    return w if w in ANSWERS else None


RETURNS_PARAMS = ROOT / "data" / "returns_params.json"   # hurt_served.week.pos.<POS>.served (returns_fit.py)
OWN_SWITCH = ROOT / "data" / "own_switch.json"           # positions.<POS> (own_model.switch_verdict / overrides)


def _remove(switch: dict) -> list:
    rm = switch.get("remove") or []
    if not rm:
        raise ValueError("a switch with nothing to remove is never applied")
    return list(rm)


def _share_split_applied(switch: dict) -> bool:
    """share_split_pos: applied once none of switch['remove'] is in model.SHARE_SPLIT_POS (the live constant)."""
    import model
    return not any(p in model.SHARE_SPLIT_POS for p in _remove(switch))


def _hurt_served_applied(switch: dict) -> bool:
    """hurt_served_week_pos: applied once none of switch['remove'] is served this week in the live table
    (data/returns_params.json hurt_served.week.pos.<POS>.served, written only by returns_fit.py hurt-served)."""
    pos = json.loads(Path(RETURNS_PARAMS).read_text())["hurt_served"]["week"]["pos"]
    return not any(bool((pos.get(p) or {}).get("served")) for p in _remove(switch))


def _own_switch_applied(switch: dict) -> bool:
    """own_switch_pos: applied once none of switch['remove'] is on in data/own_switch.json positions."""
    on = json.loads(Path(OWN_SWITCH).read_text())["positions"]
    return not any(bool(on.get(p)) for p in _remove(switch))


def _mate_mix_applied(switch: dict) -> bool:
    """mate_mix_pos: applied once the mix is off (with_without.MIX) or none of switch['remove'] is in MIX_POS."""
    import with_without as WW
    return (not WW.MIX) or not any(p in WW.MIX_POS for p in _remove(switch))


def _line_estimate_applied(switch: dict) -> bool:
    """line_estimate_reader: applied once none of switch['remove'] (readers of scripts/line_estimate.py: K, DEF,
    volume) is on in data/line_estimate_switch.json, read through line_estimate.load_switch (the live reader). A
    reader the live code does not know raises (pending, never "switched off")."""
    import line_estimate as LE
    rm = _remove(switch)
    unknown = [r for r in rm if r not in LE.READERS]
    if unknown:
        raise ValueError(f"unknown line-estimate reader(s) {unknown}")
    on = LE.load_switch()
    return not any(on.get(r) for r in rm)


def _derived_qbstat_applied(switch: dict) -> bool:
    """derived_qbstat_value: applied once derived_qbstat is off or none of switch['remove'] (constant names such
    as "qb_rush.K_SCR_DB") has a derived value (scripts/derived_qbstat.py)."""
    import derived_qbstat as DQ
    rm = _remove(switch)
    unknown = [r for r in rm if r not in DQ.DERIVED]
    if unknown:
        raise ValueError(f"unknown derived_qbstat constant(s) {unknown}")
    return not DQ.ON


def _derived_keyrole_applied(switch: dict) -> bool:
    """derived_keyrole_value: applied once derived_keyrole is off or none of switch['remove'] (constant names such
    as "returns.LEAD") is served (scripts/derived_keyrole.py: ON, SERVED). A name it has no derived value for
    raises (pending, never "switched off")."""
    import derived_keyrole as DK
    rm = _remove(switch)
    unknown = [r for r in rm if r not in DK.DERIVED]
    if unknown:
        raise ValueError(f"unknown derived_keyrole constant(s) {unknown}")
    return (not DK.ON) or not any(r in DK.SERVED for r in rm)


def _derived_later_applied(switch: dict) -> bool:
    """derived_later_value: applied once derived_later is off or none of switch['remove'] (constant names such as
    "delivery.MIN_LEVEL") is served (scripts/derived_later.py: ON, SERVED). A name it has no derived value for
    raises (pending, never "switched off")."""
    import derived_later as DLR
    rm = _remove(switch)
    unknown = [r for r in rm if r not in DLR.DERIVED]
    if unknown:
        raise ValueError(f"unknown derived_later constant(s) {unknown}")
    return (not DLR.ON) or not any(r in DLR.SERVED for r in rm)


# What "applied" means per switch kind, read from the live code or data (an unknown kind is never applied: still
# pending). "Applied" = the change is off for every position the entry names; nothing here writes a switch.
APPLIED = {"share_split_pos": _share_split_applied, "hurt_served_week_pos": _hurt_served_applied,
           "own_switch_pos": _own_switch_applied, "mate_mix_pos": _mate_mix_applied,
           "line_estimate_reader": _line_estimate_applied, "derived_qbstat_value": _derived_qbstat_applied,
           "derived_keyrole_value": _derived_keyrole_applied, "derived_later_value": _derived_later_applied}


def applied(entry) -> bool:
    """True once the entry's switch-off is in the code (the owner's 'off' has landed as a switch PR)."""
    sw = entry.get("switch") if isinstance(entry, dict) else None
    fn = APPLIED.get(sw.get("kind")) if isinstance(sw, dict) else None
    try:
        return bool(fn and fn(sw))
    except Exception:  # noqa: BLE001  (unreadable: say pending, never "switched off")
        return False


def _lab_at(entry) -> str:
    """The label with what is watched: 'Later-week delivery settings, rest-of-season totals' for a ros_sum entry."""
    return f"{_label(entry)}, rest-of-season totals" if is_ros_sum(entry) else _label(entry)


def _at(entry, row) -> str:
    """Where a path row stands: 'Week 9' (points form) or '17 cases' (case form: cases, not weeks)."""
    if is_cases(entry):
        n = row.get("rows")
        return f"{n} case{'' if n == 1 else 's'}"
    return f"Week {row['week']}"


def _tally(row) -> str:
    """The case form's running tally: '1 of 17 played, said 42%'."""
    said = row.get("said")
    pct = "n/a" if not _num(said) else f"{round(100 * said)}%"
    return f"{row.get('played', 0)} of {row.get('rows', 0)} played, said {pct}"


def page_line(entry, season) -> str | None:
    """The owner's page warning once this season has fired and he has not answered; after 'off', 'switch PR
    pending' while the switch-off is not in the code (applied), then None; after 'keep', None. A change that is
    already off (applied, no answer) has nothing to warn about: None."""
    word = answer_of(entry, season)
    if word == "off":
        return None if applied(entry) else _fit(f"{_lab_at(entry)}: off on the owner's word, switch PR pending.")
    r = _fire_row(entry, season)
    if r is None or word == "keep" or applied(entry):
        return None
    lab, z = _lab_at(entry), _fz(r.get("z"))
    if is_cases(entry):
        return _fit(f"{lab}: {_tally(r)}, worse than chance 0 (z {z} after {_at(entry, r)}): see the Wrap.",
                    f"{lab}: {_tally(r)}, worse than chance 0: see the Wrap.",
                    f"{lab} has missed by more this season: see the Wrap.")
    if is_ros_sum(entry):
        lab = _label(entry)
        return _fit(f"{lab}: rest-of-season totals have missed by more this season (z {z} after {_at(entry, r)}): "
                    f"see the Wrap.",
                    f"{lab}: rest-of-season totals have missed by more this season: see the Wrap.")
    return _fit(f"{lab} has missed by more this season (z {z} after {_at(entry, r)}): see the Wrap.",
                f"{lab} has missed by more this season: see the Wrap.")


def wrap_line(entry, season) -> str | None:
    """One line a week once the season has a path; 'not evaluated' for an entry that could not be read. The case
    form says cases, not weeks, with the running tally ('1 of 17 played, said 42%')."""
    lab = _lab_at(entry)
    if isinstance(entry, dict) and entry.get("state") == NOT_EVALUATED:
        return _fit(f"{lab}: not evaluated this week.")
    last = latest(entry, season)
    if last is None:
        return None
    z, at = last.get("z"), _at(entry, last)
    word = answer_of(entry, season)
    if word == "off" and applied(entry):
        return _fit(f"{lab}: switched off on the owner's word (z {_fz(z)} after {at}).",
                    f"{lab}: switched off on the owner's word.")
    if word == "off":
        return _fit(f"{lab}: off on the owner's word, switch PR pending (z {_fz(z)} after {at}).",
                    f"{lab}: off on the owner's word, switch PR pending.")
    if applied(entry):
        return _fit(f"{lab}: switched off; not watched.")
    pre = f"{lab}: {_tally(last)};" if is_cases(entry) else f"{lab}:"
    if isinstance(entry, dict) and (entry.get("rule") or {}).get("kind") == "tally":
        return _fit(f"{lab}: {_tally(last)}.")
    if fired(entry, season) and word == "keep":
        f = _fire_row(entry, season)
        return _fit(f"{pre} flagged after {_at(entry, f)}, kept on the owner's word; now z {_fz(z)} after {at}.",
                    f"{lab}: flagged after {_at(entry, f)}, kept on the owner's word.")
    if fired(entry, season):
        f = _fire_row(entry, season)
        if P.clearly_worse(z):
            return _fit(f"{pre} season so far z {_fz(z)} after {at}, worse than without it. Switch it off?",
                        f"{lab}: worse than without it this season. Switch it off?")
        return _fit(f"{pre} flagged after {_at(entry, f)} (z {_fz(f.get('z'))}), now z {_fz(z)} after {at}. "
                    f"Switch it off?",
                    f"{lab}: flagged after {_at(entry, f)} this season. Switch it off?")
    if z is None and is_cases(entry):
        return _fit(f"{pre} too few cases for a read; watching.", f"{lab}: watching.")
    if z is None:
        return _fit(f"{pre} too few games for a read after {at}; watching.", f"{lab}: watching.")
    return _fit(f"{pre} season so far z {_fz(z)} after {at}; watching.", f"{lab}: watching.")


# ------------------------------------------------------------------ the ledger kinds (no second model)
# Three switch kinds read their off and on numbers from the private ledger's graded rows (grade_ledger.entry_row)
# (a fourth, the rest-of-season kind ROS_LEDGER_KINDS below, from the rows' frozen later weeks),
# so they cost no training minutes: the weekly job's state holds only the arm kinds (share_split_pos). Their
# seasons live in LEDGER_STATE, written where grade_ledger grades (write_ledger_state) and merged by load_merged.
LEDGER_KINDS = ("hurt_served_week_pos", "own_switch_pos", "mate_mix_pos")
LEDGER_STATE = ROOT / ".cache" / "season_guard_ledger.json"
LEDGER_ENV = "SEASON_GUARD_LEDGER"


def ledger_state_path(env=None) -> Path:
    env = os.environ if env is None else env
    return Path(env[LEDGER_ENV]) if env.get(LEDGER_ENV) else LEDGER_STATE


def _positions(entry) -> set:
    return {p.strip() for p in str(entry.get("pos") or "").split(",") if p.strip()}


def ledger_pairs(entry: dict, rows) -> tuple[list[dict], dict]:
    """(pairs, missing): one guard row per graded ledger row of the entry's positions, and {week: rows without the
    off number}, counted and never filled in.
      hurt_served_week_pos  the case form: rows whose chance came from the hurt family (p_basis "hurt"); off = 0,
                            on = the published chance (p_play), actual = 1 if he played, else 0.
      own_switch_pos        played rows; off = the matrix design's number (bench_pts), on = own_pts.
      mate_mix_pos          played rows; off = healthy_pts less the mate_doubt line, on = healthy_pts.
    Every kind: cluster = the row's team-game (grade_ledger's)."""
    kind = (entry.get("switch") or {}).get("kind")
    if kind not in LEDGER_KINDS:
        raise ValueError(f"{kind!r} is not a ledger kind")
    pos = _positions(entry)
    out, missing = [], {}

    def miss(w):
        missing[int(w)] = missing.get(int(w), 0) + 1

    for r in rows:
        if r.get("pos") not in pos or r.get("week") is None or r.get("cluster") is None:
            continue
        w = int(r["week"])
        if kind == "hurt_served_week_pos":
            if r.get("p_basis") != "hurt":
                continue
            if not _num(r.get("p_play")):
                miss(w)
                continue
            out.append({"week": w, "cluster": r["cluster"], "off": 0.0, "on": float(r["p_play"]),
                        "actual": 1.0 if r.get("played") else 0.0})
            continue
        if not r.get("played") or not _num(r.get("actual")):
            continue
        if kind == "own_switch_pos":
            off, on = r.get("bench_pts"), r.get("own_pts")
        else:
            on = r.get("healthy_pts")
            off = on - r["mate_doubt"] if _num(on) and _num(r.get("mate_doubt")) else None
        if not (_num(off) and _num(on)):
            miss(w)
            continue
        out.append({"week": w, "cluster": r["cluster"], "off": float(off), "on": float(on),
                    "actual": float(r["actual"])})
    return out, missing


# The rest-of-season kind (owner, 29 Dec 2026: "Rest-of-season totals (Recommended)"; reports/season_guard.md
# "Rest-of-season totals (29 Dec 2026)", "Live path"): later_delivery's off and on totals come from the ledger's
# frozen origin entries (ledger.ros_fields: ros_weekly, ros_if_plays, ros_delivery), its actuals from Sleeper's
# stat lines for each target week graded so far. Only an entry whose rule.measure is "ros_sum".
ROS_LEDGER_KINDS = ("derived_later_value",)


def is_ros_ledger(entry) -> bool:
    """True for an entry the ledger's rest-of-season rows evaluate (a ROS_LEDGER_KINDS switch on ros_sum)."""
    return isinstance(entry, dict) and (entry.get("switch") or {}).get("kind") in ROS_LEDGER_KINDS \
        and is_ros_sum(entry)


def _off_today(if_plays: float, horizon: int) -> float:
    """What main served before the switch for a later week: the if-plays number x delivery.TABLE_TODAY's pooled
    factor h weeks out (the last one beyond), rounded as delivery.deliver rounds."""
    import delivery as DL
    pooled = DL.TABLE_TODAY["pooled"]
    return round(if_plays * float(pooled[min(int(horizon), max(pooled))]), 2)


def ledger_ros_pairs(entry: dict, origin_rows, actual_of, graded_weeks=None) -> tuple[list[dict], dict]:
    """(pairs, missing) for a ros_sum entry from the ledger (pure apart from actual_of):
      origin_rows   graded ledger rows (grade_ledger.entry_row: frozen before his kickoff in their week w0) with
                    ros_weekly, ros_if_plays and ros_delivery ({week: value}); rows without ros_delivery are
                    skipped (an absence-priced card, a DEF: off = on there)
      actual_of     (player id, week, pos) -> Sleeper's scored points under league scoring (0 when he did not
                    play), or None when unreadable: counted in missing {week: rows} and left out, never filled in
      graded_weeks  the target weeks graded so far (default: the weeks of origin_rows); later weeks are ignored
    One row per (player, w0, delivered week t > w0 graded): on = ros_weekly[t] (the published delivered value),
    off = ros_if_plays[t] x delivery.TABLE_TODAY pooled at t - w0 (_off_today), cluster = team_season(season,
    team) of the origin row, key = the player id, origin = w0, week = t."""
    from weekkeys import wk_get, wk_items
    if not is_ros_ledger(entry):
        raise ValueError(f"{(entry.get('switch') or {}).get('kind')!r} on {entry.get('rule')!r} is not a "
                         "rest-of-season ledger entry")
    pos = _positions(entry)
    rows = [r for r in origin_rows or [] if isinstance(r, dict)]
    graded = {int(w) for w in (graded_weeks if graded_weeks is not None else {r.get("week") for r in rows})
              if w is not None}
    out, missing, seen = [], {}, set()
    for r in rows:
        fac = r.get("ros_delivery")
        if not isinstance(fac, dict) or not fac or r.get("week") is None or not r.get("team") \
                or r.get("season") is None or ("all" not in pos and r.get("pos") not in pos):
            continue
        w0, pid = int(r["week"]), str(r.get("id"))
        if (pid, w0) in seen:                 # one origin per player-week (the owner's row wins: it comes first)
            continue
        seen.add((pid, w0))
        cluster = team_season(r["season"], r["team"])
        for t, _f in wk_items(fac):
            if t <= w0 or t not in graded:
                continue
            on, ip = wk_get(r.get("ros_weekly"), t), wk_get(r.get("ros_if_plays"), t)
            if not (_num(on) and _num(ip)):
                continue                      # no number published for that week (a bye listed as None)
            y = actual_of(pid, t, r.get("pos"))
            if not _num(y):
                missing[t] = missing.get(t, 0) + 1
                continue
            out.append({"week": t, "origin": w0, "key": pid, "cluster": cluster,
                        "off": _off_today(float(ip), t - w0), "on": float(on), "actual": float(y)})
    return out, missing


def ledger_update(entries_doc: dict, season, rows, actual_of=None, graded_weeks=None) -> dict:
    """Pure: {version, season, changes} with each ledger-kind entry's season re-evaluated from the graded rows
    (update: the one evaluator; a flag stays for the season), plus audit keys 'missing_off' ({week: rows}) and
    'missing_weeks' (weeks with any row lacking the off number). Entries that are not ledger kinds are left out.
    A rest-of-season entry (is_ros_ledger) is evaluated from ledger_ros_pairs(rows, actual_of, graded_weeks), its
    audit keys 'missing_actual' and 'missing_weeks' (target weeks with an actual unread); without actual_of it is
    carried over as held (no season re-evaluated)."""
    changes = []
    for e in (entries_doc or {}).get("changes") or []:
        if not isinstance(e, dict) or e.get("state") == NOT_EVALUATED:
            continue
        if is_ros_ledger(e):
            if actual_of is None:
                changes.append(copy.deepcopy(e))
                continue
            pairs, missing = ledger_ros_pairs(e, rows, actual_of, graded_weeks)
            new = update(e, season, pairs)
            st = new["seasons"][str(int(season))]
            st["missing_actual"] = {str(w): n for w, n in sorted(missing.items())}
            st["missing_weeks"] = sorted(missing)
            changes.append(new)
            continue
        if (e.get("switch") or {}).get("kind") not in LEDGER_KINDS:
            continue
        pairs, missing = ledger_pairs(e, rows)
        new = update(e, season, pairs)
        st = new["seasons"][str(int(season))]
        st["missing_off"] = {str(w): n for w, n in sorted(missing.items())}
        st["missing_weeks"] = sorted(missing)
        changes.append(new)
    return {"version": 1, "season": int(season), "changes": changes}


def write_ledger_state(season, rows, entries=DEFAULT, path=None, actual_of=None,
                       graded_weeks=None) -> tuple[bool, list[str]]:
    """(written, notes): the ledger kinds' seasons from grade_ledger's graded rows into LEDGER_STATE, atomically, a
    flag of the same season already there kept (keep_flag). actual_of and graded_weeks feed the rest-of-season
    entries (ledger_ros_pairs). Never raises; changes no switch."""
    notes = []
    try:
        path = Path(path or ledger_state_path())
        doc, warns = load(entries)
        if doc.get("state") == NOT_EVALUATED:
            return False, [f"season guard (ledger): entries not read ({doc.get('why')})"]
        old = None
        if path.exists():
            od, ow = load(path)
            old = od if od.get("state") != NOT_EVALUATED and not ow else None
        held = {e.get("id"): e for e in (old or {}).get("changes") or []}
        base = copy.deepcopy(doc)
        for e in base["changes"]:      # the old seasons first, so update keeps what was told and the flag
            if e.get("id") in held:
                e["seasons"] = copy.deepcopy(held[e["id"]].get("seasons") or {})
        out = ledger_update(base, season, rows, actual_of, graded_weeks)
        _, w2 = _check(copy.deepcopy(out), path.name)
        if w2:
            return False, [f"season guard (ledger): not written ({w2[0]})"]
        _atomic(path, _dump(out))
        for e in out["changes"]:
            st = (e.get("seasons") or {}).get(str(int(season)))
            if st is None:
                notes.append(f"season guard (ledger): {e['id']} {season}: not evaluated (no actuals passed)")
                continue
            what = "actual missing" if is_ros_ledger(e) else "off number missing"
            notes.append(f"season guard (ledger): {e['id']} {season}: {st['state']}, {len(st['path'])} weeks"
                         + (f", {what} in weeks {st['missing_weeks']}" if st.get("missing_weeks") else ""))
        return True, notes
    except Exception as ex:  # noqa: BLE001  (never a failed grade)
        return False, notes + [f"season guard (ledger): failed softly ({type(ex).__name__}: {ex})"]


def _merge_ledger(doc: dict, ledger_path) -> tuple[dict, list[str]]:
    """The ledger kinds' seasons from LEDGER_STATE into a merged doc (matched by id). Missing: nothing merged, no
    warning (no season graded yet). Unreadable: those entries keep no season, one warning; never a fire."""
    p = Path(ledger_path)
    if not p.exists() or doc.get("state") == NOT_EVALUATED:
        return doc, []
    ldoc, lw = load(p)
    if ldoc.get("state") == NOT_EVALUATED or lw:
        return doc, [f"Season guard: ledger kinds not evaluated ({(lw or [ldoc.get('why')])[0]})."]
    held = {e.get("id"): e for e in ldoc["changes"] if isinstance(e, dict)}
    out = []
    for e in doc["changes"]:
        s = held.get(e.get("id")) if isinstance(e, dict) else None
        if s is None or e.get("state") == NOT_EVALUATED or not \
                ((e.get("switch") or {}).get("kind") in LEDGER_KINDS or is_ros_ledger(e)):
            out.append(e)
        else:
            out.append(with_answers(dict(e, seasons=copy.deepcopy(s.get("seasons") or {}))))
    return dict(doc, changes=out), []


# ------------------------------------------------------------------ the frame kind (line_estimate_reader)
# The later-week line estimate's off and on numbers are not in the ledger (a build serves one of them) nor in a
# second walk-forward file: they come from the point-in-time frame scripts/dev/lineest/frame.py rebuilds from raw
# (offline; it needs the fitting libraries). frame_pairs turns its RB/WR/TE rows into guard rows;
# scripts/dev/lineest/guard_pairs.py writes them as guard/<id>/pairs_<season>.json.gz (reports/season_guard_arm.md,
# "The pairs file") and evaluates a season with update (the one evaluator). The weekly job does not run the frame
# yet (reports/line_estimate_live.md, "Switched on (26 Dec 2026)"): until it does the entry has no season and its
# Wrap line is silent.
FRAME_KINDS = ("line_estimate_reader",)
FRAME_ARMS = ("e0", "pick")        # off = today's estimate (last 8 games), on = lines.py's nested pick


def frame_pairs(entry: dict, rows) -> list[dict]:
    """Guard rows from the line-estimate frame's SKILL rows (frame.py run <season>): the rows whose served RB/WR/TE
    later-week number reads the estimated line (group C, reads_line) and have an actual. off / on = the served
    number (round(vol, 1), as scripts/dev/lineest/score.py serves it) with today's estimate / the nested pick;
    week = the target week (graded when it is played); cluster = the target game's team-game key; key = the
    player's gsis id (audits only; evaluate never reads it)."""
    kind = (entry.get("switch") or {}).get("kind")
    if kind not in FRAME_KINDS:
        raise ValueError(f"{kind!r} is not a frame kind")
    pos = _positions(entry)
    off_k, on_k = FRAME_ARMS
    out = []
    for r in rows:
        if r.get("group") != "C" or not r.get("reads_line") or r.get("pos") not in pos:
            continue
        vol = r.get("vol") or {}
        if not (_num(r.get("actual")) and _num(vol.get(off_k)) and _num(vol.get(on_k))):
            continue
        out.append({"week": int(r["w"]), "cluster": r["cluster"], "off": round(float(vol[off_k]), 1),
                    "on": round(float(vol[on_k]), 1), "actual": float(r["actual"]), "key": str(r.get("id") or "")})
    out.sort(key=lambda x: (x["week"], x["cluster"], x["key"]))
    return out


# ------------------------------------------------------------------ CI: take the weekly state; the owner's answer
def _atomic(path: Path, text: str) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp{os.getpid()}")
    tmp.write_text(text)
    os.replace(tmp, path)


def _dump(doc) -> str:
    return json.dumps(doc, indent=2) + "\n"


def take(src, dst=None) -> tuple[bool, list[str]]:
    """(written, notes): CI's copy of the weekly job's state (fetched from blend-train) to .cache/season_guard.json.
    Copies only a file season_guard.load reads with no warning; missing or broken -> no copy, a note. A flag once
    read is kept for the season: a flag the destination already holds stays when the new file is missing, broken,
    or of the same season without it (merged in through keep_flag; a note says so). Never raises."""
    dst = Path(CACHE_STATE if dst is None else dst)
    notes = []
    old = None
    if dst.exists():
        od, ow = load(dst)
        old = od if od.get("state") != NOT_EVALUATED and not ow else None
    new = None
    if src is None or not Path(src).is_file():
        notes.append(f"season guard: no weekly state at {src}: nothing copied")
    else:
        nd, nw = load(src)
        if nd.get("state") == NOT_EVALUATED or nw:
            notes.append(f"season guard: weekly state {Path(src).name} not taken ({(nw or ['unreadable'])[0]})")
        else:
            new = nd
    if new is None:
        if old is not None and any(fired(e, s) for e in old["changes"] for s in (e.get("seasons") or {})):
            notes.append(f"season guard: {dst.name} kept as it was, with its flags")
        return False, notes
    out = copy.deepcopy(new)
    held = {e.get("id"): e for e in out["changes"]}
    for e in (old or {}).get("changes") or []:
        for s, ost in (e.get("seasons") or {}).items():
            if not fired(e, s):
                continue
            ne = held.get(e.get("id"))
            if ne is None:
                ne = copy.deepcopy(e)
                out["changes"].append(ne)
                held[e.get("id")] = ne
                notes.append(f"season guard: kept the flag of {e.get('id')} {s} (absent from the new state)")
                continue
            nst = (ne.get("seasons") or {}).get(s)
            kept = keep_flag(nst, ost) if isinstance(nst, dict) else copy.deepcopy(ost)
            if kept is not nst:
                ne.setdefault("seasons", {})[s] = kept
                notes.append(f"season guard: kept the flag of {e.get('id')} {s} after Week {ost['flag_after_week']}")
    chk, warns = _check(out, dst.name)
    if warns or chk.get("state") == NOT_EVALUATED:      # a merge that would not read back: the new file alone
        notes.append(f"season guard: kept flags not merged ({(warns or ['unreadable'])[0]})")
        out = new
    try:
        _atomic(dst, _dump(out))
    except OSError as ex:
        notes.append(f"season guard: could not write {dst.name}: {type(ex).__name__}")
        return False, notes
    notes.append(f"season guard: weekly state taken into {dst}")
    return True, notes


def answer(change: str, season, word: str, path=None, now=None) -> dict:
    """Writes the owner's answer (word, UTC time) for one change and season into data/season_guard.json's
    "answers", atomically. Raises ValueError (file unchanged) for an unknown id, a season that is not a whole
    number, a word other than off/keep, or a file that does not read cleanly. Changes no switch: 'off' is applied
    by the chief of staff as a normal switch PR."""
    import datetime as dt
    path = Path(DEFAULT if path is None else path)
    if word not in ANSWERS:
        raise ValueError(f"the answer is one of {ANSWERS}, not {word!r}")
    if isinstance(season, bool) or not (isinstance(season, int) or str(season).isdigit()):
        raise ValueError(f"season must be a whole number, not {season!r}")
    doc, warns = load(path)
    if doc.get("state") == NOT_EVALUATED or warns:
        raise ValueError(f"{path.name} does not read cleanly: {(warns or [doc.get('why')])[0]}")
    raw = json.loads(path.read_text())
    e = next((x for x in raw["changes"] if isinstance(x, dict) and x.get("id") == change), None)
    if e is None:
        raise ValueError(f"no guarded change {change!r} in {path.name}")
    when = (now or dt.datetime.now(dt.timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ")
    e.setdefault("answers", {})[str(int(season))] = {"word": word, "at": when}
    chk, w2 = _check(copy.deepcopy(raw), path.name)
    if w2:
        raise ValueError(w2[0])
    _atomic(path, _dump(raw))
    return e["answers"][str(int(season))]


# ------------------------------------------------------------------ CLI
def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] == "take":
        try:
            _, notes = take(argv[1] if len(argv) > 1 else None)
        except Exception as ex:  # noqa: BLE001  (never a failed build)
            notes = [f"season guard: take failed softly ({type(ex).__name__})"]
        for n in notes:
            print(n)
        return 0
    if argv and argv[0] == "answer":
        if len(argv) != 4:
            print("usage: season_guard.py answer <id> <season> off|keep", file=sys.stderr)
            return 2
        try:
            got = answer(argv[1], argv[2], argv[3])
        except ValueError as ex:
            print(f"refused: {ex}", file=sys.stderr)
            return 1
        print(f"{argv[1]} {argv[2]}: {got['word']} at {got['at']} (no switch changed"
              + ("; the switch PR is the chief of staff's" if got["word"] == "off" else "") + ")")
        return 0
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
