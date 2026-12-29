"""The team score: one function, one field (owner, 28 Dec 2026: "Same data displaying differently depending
on location is inexcusable ... Is should be pulled from one source, should it not? Keep it simple stupid").

board["score"] = {"me", "them", "left_me", "left_them", "rows_me", "rows_them", "played_me", "played_them",
"final"}, written once per board build (model.build_board) and read by every view that prints a team total
(index.html teamScore) and by Coming weeks' "N of your M starters have played" (coming.score_note). Both
sides are scored by ONE function, side(), over normalised starter entries; my_side and opponent_side only
build the entries. A side's score is its starters' numbers added up, the total rounded to 1 decimal:
  kicked off      -> the points he has scored, exact (0 before any are in; never his projection), so a
                     final score is Sleeper's points to the decimal shown (78.74 -> 78.7);
  an auto-sub still to play behind him -> his slot's worth (players[].slot_value.pts, model.slot_value);
  otherwise       -> our projection x his chance to play (exp_pts).
The last two are rounded to 1 decimal per row first, as the page shows each row (n1); a scored row's
own rounding can leave the rows 0.05 a scored starter apart from the total, never more.
The simulation's mean (matchup.my_mean / their_mean) feeds only win %, odds and the hero's bars.
The opponent's side uses the same rule on his Sleeper starters with the build's values for them (the
values the matchup simulation is given). No auto-sub of his is counted: the build knows of none (the
auto-subs on a board are the ones that board recommends to its own team; the simulation's bench covers
are a share of managers who swap, an odds input, not a set sub), so each of his starters still to play
counts projection x chance. His own board can therefore show another number before kickoff (his
suggested lineup and its auto-subs): the registered, non-gating cross-board diagnostic.
rows_me / rows_them: each starter still to play at the build, {name, kickoff (UTC ISO), pts (the 1-decimal row
number counted)}; left_me / left_them are their names. A starter who kicks off after the build: the page's
teamScore takes his row's pts off and drops his name, the same code for both sides (week timing D2).
Standard library only; it computes no player number of its own.
"""
from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal


def r1(x) -> float:
    """x to 1 decimal exactly as the page's n1 shows it (JavaScript toFixed(1): half away from zero on the
    exact binary value), so the field is the shown rows added up."""
    return float(Decimal(float(x)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def _num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def played(p: dict) -> bool:
    """Kicked off at build time: the build's own lock and game state (players[].locked, game_state)."""
    return bool(p.get("locked")) or p.get("game_state") in ("live", "final")


def row_pts(p: dict) -> float:
    """One starter's number in the total (the page's rowPts for a starter): scored points exact, a number
    still to come as its row shows it (1 decimal)."""
    sv = p.get("slot_value") or {}
    if played(p):
        v = p.get("actual_pts")
        return float(v) if _num(v) else 0.0
    v = sv["pts"] if _num(sv.get("pts")) else p.get("exp_pts")
    return r1(v) if _num(v) else 0.0


def _iso(ko) -> str | None:
    if ko is None or isinstance(ko, str):
        return ko or None
    return ko.strftime("%Y-%m-%dT%H:%M:%SZ")


def entry(*, played: bool, pts, kickoff=None, name=None, bye: bool = False) -> dict:
    """One starter, normalised: played (kicked off at the build), pts (scored points if played, else the number
    his row counts), kickoff (UTC ISO or datetime), full name (side() shortens it), bye (no game this week: never
    to play)."""
    return {"played": bool(played), "pts": pts, "kickoff": _iso(kickoff), "name": name, "bye": bool(bye)}


def side(entries) -> dict:
    """THE side score, for me and for the opponent alike: {"score", "rows", "played"}. A played starter counts his
    points exact, any other his number rounded as its row shows it; rows = the starters still to play (not on
    bye) with name, kickoff and the row number counted; played = how many have kicked off. Names: the last name,
    first and last where two of this side's starters share it (suggestions.short_names, one roster's words)."""
    import suggestions
    entries = list(entries)
    nm = suggestions.short_names([e.get("name") for e in entries])
    total, rows, n = 0.0, [], 0
    for e in entries:
        v = e.get("pts")
        if e.get("played"):
            n += 1
            total += float(v) if _num(v) else 0.0
            continue
        pts = r1(v) if _num(v) else 0.0
        total += pts
        if not e.get("bye"):
            rows.append({"name": nm(e.get("name")) if e.get("name") else e.get("name"), "kickoff": e.get("kickoff"), "pts": pts})
    return {"score": r1(total), "rows": rows, "played": n}


def my_side(board: dict) -> dict:
    """My starters (board.lineup, the board's own lineup, in order) as entries for side(). A row without its own
    kickoff takes his team's from board.clock.kickoffs (the page's koOf)."""
    by_id = {p.get("id"): p for p in board.get("players") or []}
    clock = (board.get("clock") or {}).get("kickoffs") or {}
    out = []
    for l in board.get("lineup") or []:
        p = by_id.get(l.get("player_id"))
        if not p:
            continue
        out.append(entry(played=played(p), pts=row_pts(p), kickoff=p.get("kickoff_utc") or clock.get(p.get("team")),
                         name=p.get("name"), bye=bool(p.get("bye"))))
    return side(out)


def opponent_side(starters, points, values, sleeper_players, kickoffs, now) -> dict:
    """The opponent's Sleeper starters as entries for side(). points: Sleeper's players_points; values: the
    build's values by Sleeper id ({"value"} or {"healthy", "p_play"}); kickoffs: {nflverse team: kickoff}
    this week (a team without one is on bye: 0, not to play); kicked off = his game has started by the
    simulation's clock (sim.game_left < 1)."""
    import sim
    out = []
    for pid in starters or []:
        if not pid or pid == "0":
            continue
        sp = (sleeper_players or {}).get(pid, {})
        pos = sp.get("position") or ("DEF" if str(pid).isalpha() else None)
        team = sim.nflverse_team(sp.get("team") or (pid if pos == "DEF" else None))
        ko = (kickoffs or {}).get(team)
        if ko is None:
            continue
        if sim.game_left(ko, now) < 1.0:
            out.append(entry(played=True, pts=(points or {}).get(pid), kickoff=ko))
            continue
        x = (values or {}).get(pid) or {}
        v = x.get("value")
        if not _num(v) and _num(x.get("healthy")):
            v = x["healthy"] * (x.get("p_play") if _num(x.get("p_play")) else 1.0)
        name = sp.get("full_name") or " ".join(s for s in (sp.get("first_name"), sp.get("last_name")) if s) or pid
        out.append(entry(played=False, pts=v, kickoff=ko, name=name))
    return side(out)


def board_score(board: dict, them: dict | None = None) -> dict:
    """The board's one team score. them: opponent_side's result, None when there is no opponent."""
    me = my_side(board)
    t = them or {"score": None, "rows": [], "played": 0}
    return {"me": me["score"], "them": t["score"],
            "left_me": [r["name"] for r in me["rows"]], "left_them": [r["name"] for r in t["rows"]],
            "rows_me": me["rows"], "rows_them": list(t["rows"]), "played_me": me["played"], "played_them": t["played"],
            "final": not me["rows"] and not t["rows"]}
