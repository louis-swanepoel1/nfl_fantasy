"""Fully healthy games: a healthy player's usage reads only the games he played off the injury report
(owner, 16 Dec 2026: "All players should be based on healthy numbers. If they're playing hurt, when they also did
that can be taken into account. But fully healthy people should only use those values."; reports/research_healthy_share.md).

Standard library. One definition, point-in-time:

  played hurt   a game he played while that week's injury report (nflverse's final report, published before the
                kickoff) listed him with a game status (Questionable, Doubtful; a "Note" is none) or with a limited
                or did-not-practise line whose reason is an injury (rest and personal lines are not: status.non_injury).
                A full-practice line with no status is healthy. A listing after the game (next week's report) never
                labels the game.
  listed now    the same reading of this week's line (live: with Sleeper's status merged, as the row has it).

A player who is not listed now reads his fully healthy games; his played-hurt games leave his usage base. A player
listed now reads every game, as before (his healthy and hurt games together). Few healthy games shrink toward every
game: value = (n x healthy + SHRINK_K x all) / (n + SHRINK_K), n his fully healthy games in the window; the role
window itself (model.role: expected points, red zone, snap share, recent points) moves to the healthy games only
with MIN_WINDOW of them this season.

Off unless data/healthy_switch.json turns a position on (RB, WR, TE). A switch changes the Base model's inputs and
the om_* columns the Blend model reads: turning one on needs own_model.FIELDS_VERSION bumped, data/training repacked
and the Blend's stores rebuilt and retrained first (the report's "What switching on needs").
"""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

import status as AV

ROOT = Path(__file__).resolve().parent.parent
SWITCH = ROOT / "data" / "healthy_switch.json"
POS = ("RB", "WR", "TE")
SHRINK_K = 2.0        # games of the all-games value in a healthy-games value (registered before scoring)
MIN_WINDOW = 2        # fully healthy games this season before the role window reads them alone
HURT_PRACTICE = ("limited", "dnp")

_switch: dict | None = None
FORCE: dict | None = None     # tests and offline experiments: {"WR": True, ...} overrides the file


def load_switch(path: Path | None = None) -> dict:
    """{pos: bool}; a missing or unreadable file, or anything but true, is off."""
    try:
        got = json.loads((path or SWITCH).read_text())
    except (OSError, ValueError):
        got = {}
    return {p: got.get(p) is True for p in POS}


def on(pos: str | None) -> bool:
    global _switch
    if FORCE is not None:
        return FORCE.get(pos) is True
    if _switch is None:
        _switch = load_switch()
    return _switch.get(pos, False)


def any_on() -> bool:
    return any(on(p) for p in POS)


def hurt_line(status, practice, reason=None) -> bool:
    """One report line (game status, practice status, the line's reason) read as "listed hurt"."""
    if AV.report_status(status) is not None:
        return True
    return AV.practice(practice) in HURT_PRACTICE and not AV.non_injury(reason)


def _reason(r: dict):
    for k in ("practice_primary_injury", "report_primary_injury"):
        v = r.get(k)
        if v and isinstance(v, str) and v.strip() and v != "NA":
            return v
    return None


def hurt_weeks(injuries, week: int) -> tuple[dict, set]:
    """One season's nflverse report rows -> ({gsis: {weeks before `week` he was listed hurt}}, {gsis listed hurt in
    `week` itself}). Rows of later weeks are never read (point-in-time)."""
    past, now = defaultdict(set), set()
    for r in injuries or []:
        g = r.get("gsis_id")
        if not g or (r.get("game_type") or "REG") != "REG":
            continue
        try:
            w = int(r["week"])
        except (KeyError, TypeError, ValueError):
            continue
        if w > week or not hurt_line(r.get("report_status"), r.get("practice_status"), _reason(r)):
            continue
        if w == week:
            now.add(g)
        else:
            past[g].add(w)
    return dict(past), now


def listed(report: dict, reasons: dict | None = None) -> set:
    """{gsis: (status, practice)} (matrix.week_rows' report, Sleeper merged live) -> gsis listed hurt now."""
    reasons = reasons or {}
    return {g for g, (st, pr) in report.items() if hurt_line(st, pr, reasons.get(g) if pr else None)}


def shrink(n: float, healthy: float, every: float, k: float | None = None) -> float:
    """A value over n fully healthy games against the value over every game."""
    k = SHRINK_K if k is None else k
    if n <= 0:
        return every
    return (n * healthy + k * every) / (n + k)
