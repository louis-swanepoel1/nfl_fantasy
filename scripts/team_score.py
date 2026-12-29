"""The team score: one function, one field (owner, 28 Dec 2026: "Same data displaying differently depending
on location is inexcusable ... Is should be pulled from one source, should it not? Keep it simple stupid").

board["score"] = {"me", "them", "left_me", "left_them", "final"}, written once per board build
(model.build_board) and read by every view that prints a team total (index.html teamScore). A side's
score is its starters' numbers added up, the total rounded to 1 decimal:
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
A starter who kicks off after the build: the page's teamScore takes his row number off (week timing D2).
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


def _last(name) -> str:
    import suggestions     # the one last-name rule
    return suggestions.last_name(name)


def my_side(board: dict) -> tuple[float, list[str]]:
    """My starters (board.lineup, the board's own lineup): (score, last names still to play, lineup order)."""
    by_id = {p.get("id"): p for p in board.get("players") or []}
    total, left = 0.0, []
    for l in board.get("lineup") or []:
        p = by_id.get(l.get("player_id"))
        if not p:
            continue
        total += row_pts(p)
        if not played(p) and not p.get("bye"):
            left.append(_last(p.get("name")))
    return r1(total), left


def opponent_side(starters, points, values, sleeper_players, kickoffs, now) -> tuple[float, list[str]]:
    """The opponent's Sleeper starters by the same rule. points: Sleeper's players_points; values: the
    build's values by Sleeper id ({"value"} or {"healthy", "p_play"}); kickoffs: {nflverse team: kickoff}
    this week (a team without one is on bye: 0, not to play); kicked off = his game has started by the
    simulation's clock (sim.game_left < 1)."""
    import sim
    total, left = 0.0, []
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
            v = (points or {}).get(pid)
            total += float(v) if _num(v) else 0.0
            continue
        x = (values or {}).get(pid) or {}
        v = x.get("value")
        if not _num(v) and _num(x.get("healthy")):
            v = x["healthy"] * (x.get("p_play") if _num(x.get("p_play")) else 1.0)
        name = sp.get("full_name") or " ".join(s for s in (sp.get("first_name"), sp.get("last_name")) if s) or pid
        left.append(_last(name))
        total += r1(v) if _num(v) else 0.0
    return r1(total), left


def board_score(board: dict, them: tuple[float, list[str]] | None = None) -> dict:
    """The board's one team score. them: opponent_side's (score, left), None when there is no opponent."""
    me, left_me = my_side(board)
    t, left_them = (r1(them[0]), list(them[1])) if them is not None else (None, [])
    return {"me": me, "them": t, "left_me": left_me, "left_them": left_them, "final": not left_me and not left_them}
