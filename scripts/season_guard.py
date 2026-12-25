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


def _season_problem(st, min_weeks: int = GUARD_MIN_WEEKS) -> str | None:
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
        if i + 1 < min_weeks or not P.clearly_worse(z):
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
        min_weeks = _rule(e["rule"])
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
        why = _season_problem(st, min_weeks)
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


def load_merged(state=None, entries=DEFAULT) -> tuple[dict, list[str]]:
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


def _share_split_applied(switch: dict) -> bool:
    """share_split_pos: applied once none of switch['remove'] is in model.SHARE_SPLIT_POS (the live constant)."""
    import model
    rm = switch.get("remove") or []
    return bool(rm) and not any(p in model.SHARE_SPLIT_POS for p in rm)


# What "applied" means per switch kind, read from the live code (an unknown kind is never applied: still pending).
APPLIED = {"share_split_pos": _share_split_applied}


def applied(entry) -> bool:
    """True once the entry's switch-off is in the code (the owner's 'off' has landed as a switch PR)."""
    sw = entry.get("switch") if isinstance(entry, dict) else None
    fn = APPLIED.get(sw.get("kind")) if isinstance(sw, dict) else None
    try:
        return bool(fn and fn(sw))
    except Exception:  # noqa: BLE001  (unreadable: say pending, never "switched off")
        return False


def page_line(entry, season) -> str | None:
    """The owner's page warning once this season has fired and he has not answered; after 'off', 'switch PR
    pending' while the switch-off is not in the code (applied), then None; after 'keep', None."""
    word = answer_of(entry, season)
    if word == "off":
        return None if applied(entry) else _fit(f"{_label(entry)}: off on the owner's word, switch PR pending.")
    r = _fire_row(entry, season)
    if r is None or word == "keep":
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
    word = answer_of(entry, season)
    if word == "off" and applied(entry):
        return _fit(f"{lab}: switched off on the owner's word (z {_fz(z)} after Week {w}).",
                    f"{lab}: switched off on the owner's word.")
    if word == "off":
        return _fit(f"{lab}: off on the owner's word, switch PR pending (z {_fz(z)} after Week {w}).",
                    f"{lab}: off on the owner's word, switch PR pending.")
    if fired(entry, season) and word == "keep":
        f = _fire_row(entry, season)
        return _fit(f"{lab}: flagged after Week {f['week']}, kept on the owner's word; now z {_fz(z)} after Week {w}.",
                    f"{lab}: flagged after Week {f['week']}, kept on the owner's word.")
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
