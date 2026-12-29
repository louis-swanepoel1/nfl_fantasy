"""When the schedule makes the next build (standard library only): board.build_due_utc.

The page's build status (top of How this works) compares the time now with this field: the first
cron firing after this build, read from .github/workflows/board.yml, at which the schedule makes a
NEW build (registry reports/registry/build_status.jsonl, variant build_due_status):

- a regular cron always builds: its text starts with the prefix in board.yml's own gate condition,
  startsWith(github.event.schedule, '<prefix>') (regular_prefix; the workflow skips the gate for those). A
  workflow without that condition is unreadable: None and the plain warning, never a guess;
- a new-ranks cron (ci_gate.RANKS_CRONS) never counts: it builds only when an outside scrape lands;
- any other cron counts when the gate itself would let it build by the clock alone:
  ci_gate.decide_any(*ci_gate.gate_kickoffs(games, kickoff, t), t, [built]), no feed. So a team-news
  window opening (kickoff - 90 min) or a game going final (kickoff + GAME_LENGTH) moves the due time
  only through the first gated cron the gate would let build; a window with no gated cron falls to
  the next regular cron. This build counts as the only run (it closes a window it started after).

Another league member's board is rebuilt only by the crons in OTHERS_CRONS (board.yml's
OTHER_TEAMS_BUDGET line; a test keeps them in step), so its field counts only those (others=True).
Pushes to main also rebuild, but nobody can schedule them: they are left out.

    build_due(built, games, kickoff, workflow_text=None, others=False, warnings=None) -> datetime | None
    stamp(board, schedule, others=False, warnings=None, workflow_text=None)   # writes board["build_due_utc"]
"""
from __future__ import annotations

import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import ci_gate  # noqa: E402  (the gate's own rules: decide_any, gate_kickoffs, RANKS_CRONS)
from sources import iso, kickoff_utc  # noqa: E402  (generated_at's format; nflverse kickoffs in UTC)

ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = ROOT / ".github" / "workflows" / "board.yml"
LOOKAHEAD = timedelta(hours=48)           # the schedule always has a regular build within a day
OTHERS_CRONS = ("10 4 * * *", "10 16 * * 3")   # board.yml OTHER_TEAMS_BUDGET: the crons that rebuild other teams
_CRON = re.compile(r'^\s*- cron:\s*"([^"]+)"', re.M)
_REGULAR = re.compile(r"startsWith\(\s*github\.event\.schedule\s*,\s*'([^']+)'\s*\)")


def crons(text: str) -> list[str]:
    """Every '- cron:' line of board.yml, in file order."""
    return _CRON.findall(text)


def regular_prefix(text: str) -> str:
    """The regular-cron prefix from board.yml's gate condition, startsWith(github.event.schedule, '<prefix>'):
    the one place the rule lives. No such condition, or two that disagree: ValueError (unreadable)."""
    found = set(_REGULAR.findall(text))
    if len(found) != 1:
        raise ValueError("no regular-cron condition" if not found else "regular-cron conditions disagree")
    return found.pop()


def _field(f: str, lo: int, hi: int) -> set[int]:
    out: set[int] = set()
    for part in f.split(","):
        rng, step = (part.split("/") + ["1"])[:2]
        if rng == "*":
            a, b = lo, hi
        elif "-" in rng:
            a, b = map(int, rng.split("-"))
        else:
            a = b = int(rng)
            if "/" in part:
                b = hi
        if not (lo <= a <= b <= hi) or int(step) < 1:
            raise ValueError(f"cron field {f!r} out of range")
        out |= set(range(a, b + 1, int(step)))
    return out


def cron_sets(cron: str) -> tuple[set, set, set, set, set, bool, bool]:
    """(minutes, hours, days of month, months, days of week (0 = Sunday), dom restricted, dow restricted)."""
    mi, h, dom, mon, dow = cron.split()
    dows = {d % 7 for d in _field(dow, 0, 7)}   # 7 is Sunday too
    return (_field(mi, 0, 59), _field(h, 0, 23), _field(dom, 1, 31), _field(mon, 1, 12), dows,
            dom != "*", dow != "*")


def firings(cron: str, t0: datetime, t1: datetime) -> list[datetime]:
    """UTC times the cron fires in [t0, t1). Day of month and day of week both restricted: either matches
    (cron's rule)."""
    mi, h, dom, mon, dow, dom_set, dow_set = cron_sets(cron)
    t0, t1 = t0.astimezone(timezone.utc), t1.astimezone(timezone.utc)
    out, day = [], t0.replace(hour=0, minute=0, second=0, microsecond=0)
    while day < t1:
        in_dom, in_dow = day.day in dom, (day.weekday() + 1) % 7 in dow
        ok_day = (in_dom or in_dow) if (dom_set and dow_set) else (in_dom and in_dow)
        if day.month in mon and ok_day:
            out += [t for t in (day.replace(hour=a, minute=b) for a in sorted(h) for b in sorted(mi)) if t0 <= t < t1]
        day += timedelta(days=1)
    return out


def counts(cron: str, t: datetime, built: datetime, games: list[dict], kickoff, prefix: str,
           others: bool = False) -> bool:
    """Does this cron's firing at t make a new build after `built`? (the rules in the module docstring;
    `prefix` is regular_prefix(board.yml))"""
    if others:
        return cron in OTHERS_CRONS
    if cron.startswith(prefix):
        return True
    if cron in ci_gate.RANKS_CRONS:
        return False
    return bool(ci_gate.decide_any(*ci_gate.gate_kickoffs(games, kickoff, t), t, [built])[0])


def _games(games, kickoff) -> tuple[list[dict], object]:
    """The schedule rows whose kickoff reads, and a kickoff function that reads each once."""
    memo, rows = {}, []
    for g in games or ():
        try:
            k = kickoff(g)
        except Exception:  # noqa: BLE001  (a row without a time can't open a window)
            continue
        if k is not None:
            memo[id(g)] = k
            rows.append(g)
    return rows, lambda g: memo[id(g)]


def build_due(built: datetime, games: list[dict], kickoff, workflow_text: str | None = None,
              others: bool = False, warnings: list | None = None) -> datetime | None:
    """The earliest cron firing t > built (within LOOKAHEAD) at which the schedule makes a new build, or None
    (workflow unreadable, or nothing due). Never raises: a problem appends a plain line to `warnings`."""
    def warn(msg):
        if warnings is not None and msg not in warnings:
            warnings.append(msg)
    try:
        text = WORKFLOW.read_text() if workflow_text is None else workflow_text
        rows = crons(text)
        if not rows:
            raise ValueError("no cron lines")
        prefix = regular_prefix(text)
    except Exception as e:  # noqa: BLE001
        warn(f"Build schedule unreadable ({type(e).__name__}): the build status can't tell when the next update is due")
        return None
    try:
        built = built.astimezone(timezone.utc)
        games, ko = _games(games, kickoff)
        start, end = built + timedelta(microseconds=1), built + LOOKAHEAD
        cands = []
        for c in rows:
            try:
                cands += [(t, c) for t in firings(c, start, end + timedelta(minutes=1))]
            except Exception:  # noqa: BLE001
                warn(f"Build schedule: cron {c!r} unreadable, left out of the build status")
        for t, c in sorted(cands):
            if counts(c, t, built, games, ko, prefix, others):
                return t
    except Exception as e:  # noqa: BLE001
        warn(f"Build-due time unavailable ({type(e).__name__}: {e})")
    return None


def stamp(board: dict, schedule: list[dict], others: bool = False, warnings: list | None = None,
          workflow_text: str | None = None, kickoff=None) -> None:
    """board["build_due_utc"] (ISO UTC, generated_at's format) from board["generated_at"]; left out when it
    can't be worked out (the page then reads the build as far behind). Never raises."""
    if not isinstance(board, dict):
        return
    if not board.get("generated_at"):
        board.pop("build_due_utc", None)
        return
    try:
        built = datetime.fromisoformat(str(board["generated_at"]).replace("Z", "+00:00"))
        due = build_due(built, schedule, kickoff or kickoff_utc, workflow_text, others, warnings)
    except Exception as e:  # noqa: BLE001
        due = None
        if warnings is not None:
            warnings.append(f"Build-due time unavailable ({type(e).__name__}: {e})")
    if due is None:
        board.pop("build_due_utc", None)
    else:
        board["build_due_utc"] = iso(due)
