"""Sleeper's playoff brackets: who plays whom in a playoff week, and what the game is for (stdlib only).

Sleeper serves two brackets (/league/{id}/winners_bracket and /losers_bracket), each a list of games
{"r": round, "m": game id, "t1", "t2": roster ids (null until known), "t1_from"/"t2_from":
{"w"|"l": game id}, "w", "l": the teams that went on and out, "p": the place it decides (1 the final,
3 and 5 place games; absent on the main path before the final)}. In the losers bracket (the toilet
bowl) the team that "wins" its way on is the one with the LOWER score, so the loser of the p=1 game's
score is last place, and Sleeper records it as `w`.

Round r is played in week playoff_week_start + r - 1 (playoff_round_type 0, one week a round: this
league's; other round types are not read here, and every caller then keeps Sleeper's matchups).

What a playoff week means for one team (`team_week`):
- "game": in a bracket game this round, with its opponent once Sleeper has set it ("opponent" None
  while the bracket waits on last week's result: "tbd" is that state's own name below);
- "bye": in the bracket, but its first game is in a later round (the top two seeds, and in the toilet
  bowl the two worst records);
- "tbd": may play this round, but the game isn't set yet (last round still to finish or be processed);
- "out": no game this round or after (eliminated from both the title and the place games).
"stakes": "title" (winners bracket main path and final), "last" (toilet bowl main path and final:
a lower score moves you toward last place), "place" (3rd/5th place games: none of the owner's goals).

Sleeper's own /matchups/{week} carries matchup_id for bracket games once the bracket is set (2025:
the byes and the teams with no game were null), but before that its playoff weeks hold the regular
schedule's placeholder pairs (2026 Week 14: Week 15 showed 11 v 7 while the bracket had 11 v 10).
`apply` therefore rewrites a playoff week's matchup_ids from the brackets, the one source.

    bracket.team_week(brackets, roster_id, week, settings) -> {"state", "opponent", "stakes", ...}
    bracket.apply(matchups, brackets, week, settings) -> (matchups with bracket matchup_ids, note)
    bracket.first_round_final(matchups, brackets, settings) -> False while round 1 is still a projection
    bracket.opponent(matchups, roster_id) -> the other team's matchup row, or None (a bye: null id)
"""
from __future__ import annotations

KINDS = ("winners", "losers")


def start_week(settings: dict | None) -> int:
    return int((settings or {}).get("playoff_week_start") or 15)


def round_of(week: int, settings: dict | None) -> int | None:
    """The bracket round played in `week`, or None (regular season, or a round type not read here)."""
    st = settings or {}
    if int(st.get("playoff_round_type") or 0) != 0:
        return None
    s = start_week(st)
    return week - s + 1 if week >= s else None


def opponent(matchups: list | None, roster_id) -> dict | None:
    """The other team's row with the same matchup_id. A null matchup_id (a bye, no game) has no
    opponent: two teams without a game are not playing each other."""
    me = next((m for m in matchups or [] if m.get("roster_id") == roster_id), None)
    if not me or me.get("matchup_id") is None:
        return None
    return next((m for m in matchups or [] if m.get("matchup_id") == me["matchup_id"]
                 and m.get("roster_id") != roster_id), None)


def _teams(g: dict) -> list:
    return [t for t in (g.get("t1"), g.get("t2")) if isinstance(t, int)]


def _stakes(kind: str, g: dict) -> str:
    p = g.get("p")
    if p in (None, 1):
        return "title" if kind == "winners" else "last"
    return "place"


def _may_fill(kind: str, games: list, g: dict, side: str, rid) -> bool:
    """Could `rid` fill this empty slot of game g? A from-link names the earlier game whose winner
    (w) or loser (l) comes here; a slot with neither team nor link is filled after the earlier round
    by Sleeper (re-seeding): any team that played that round may come."""
    src = g.get(f"{side}_from")
    by_m = {x.get("m"): x for x in games}
    if src:
        (how, m), = src.items()
        prev = by_m.get(m) or {}
        if prev.get(how) is not None:
            return prev[how] == rid
        return rid in _teams(prev) or any(_may_fill(kind, games, prev, s, rid) for s in ("t1", "t2")
                                         if prev.get(s) is None)
    r = g.get("r") or 0
    prev = [x for x in games if x.get("r") == r - 1 and rid in _teams(x)]
    if not prev:
        return False
    x = prev[0]
    if x.get("w") is None:
        return True
    # Decided: those who went on fill the main path's open slots, those out of it the place games'.
    return (x["w"] == rid) == (_stakes(kind, g) != "place")


def team_week(brackets: dict | None, roster_id, week: int, settings: dict | None) -> dict | None:
    """One team's playoff week from the brackets (states in the module doc), or None outside the
    playoffs or without brackets."""
    rnd = round_of(week, settings)
    if rnd is None or not brackets or not any(brackets.get(k) for k in KINDS):
        return None
    for kind in KINDS:
        games = brackets.get(kind) or []
        if not any(roster_id in _teams(g) or g.get("w") == roster_id or g.get("l") == roster_id for g in games):
            continue
        here = [g for g in games if g.get("r") == rnd]
        g = next((g for g in here if roster_id in _teams(g)), None)
        if g:
            other = next((t for t in _teams(g) if t != roster_id), None)
            return {"week": week, "round": rnd, "bracket": kind, "state": "game" if other is not None else "tbd",
                    "opponent": other, "stakes": _stakes(kind, g), "place": g.get("p"), "game": g.get("m")}
        # Not named this round: a bye if a later round already names him, else maybe a slot to come.
        if any(roster_id in _teams(x) for x in games if (x.get("r") or 0) > rnd) and \
                not any(roster_id in _teams(x) for x in games if (x.get("r") or 0) < rnd):
            return {"week": week, "round": rnd, "bracket": kind, "state": "bye", "opponent": None,
                    "stakes": None, "place": None, "game": None}
        maybe = [x for x in here for s in ("t1", "t2") if x.get(s) is None and _may_fill(kind, games, x, s, roster_id)]
        if maybe:
            st = {_stakes(kind, x) for x in maybe}
            return {"week": week, "round": rnd, "bracket": kind, "state": "tbd", "opponent": None,
                    "stakes": st.pop() if len(st) == 1 else None, "place": None, "game": None}
        return {"week": week, "round": rnd, "bracket": kind, "state": "out", "opponent": None,
                "stakes": None, "place": None, "game": None}
    return {"week": week, "round": rnd, "bracket": None, "state": "out", "opponent": None,
            "stakes": None, "place": None, "game": None}


def season_weeks(brackets: dict | None, roster_id, week: int, settings: dict | None, last: int = 17) -> dict:
    """{week: team_week} for this playoff week and the later ones (empty before the playoffs)."""
    out = {}
    for w in range(week, last + 1):
        tw = team_week(brackets, roster_id, w, settings)
        if tw:
            out[w] = tw
    return out


def plays(weeks: dict | None, week: int) -> bool:
    """False only when the brackets say the team has no game that week ("bye" or "out"); a week the
    brackets don't cover (regular season, no brackets) or can't set yet ("tbd") counts as played."""
    tw = (weeks or {}).get(week) or (weeks or {}).get(str(week))
    return not tw or tw.get("state") not in ("bye", "out")


BRACKET_WORDS = {"winners": "the playoffs", "losers": "the toilet bowl"}


def no_game_reason(tw: dict | None) -> str | None:
    """Why the team has no game that week, in words ("Bye in the toilet bowl"), or None if it plays."""
    if not tw or tw.get("state") not in ("bye", "out"):
        return None
    if tw["state"] == "bye":
        return f"Bye in {BRACKET_WORDS.get(tw.get('bracket'), 'the playoffs')}"
    return "No game: your season is over"


def first_round_final(matchups: list | None, brackets: dict | None, settings: dict | None) -> bool:
    """Is round 1 as the brackets show it final? Sleeper fills round 1 from the standings so far all
    season, so until the last regular week is scored the brackets are a projection (2026 Week 14: a
    loss could still move a team out of a bye). Final once Sleeper says that week is scored
    (settings.last_scored_leg), or once its own matchups for the week agree with round 1 (each game's
    teams share an id, each bye team has none): it sets both when it processes the week. Without
    last_scored_leg, final."""
    st = settings or {}
    ls = st.get("last_scored_leg")
    if ls is None or int(ls) >= start_week(st) - 1:
        return True
    ids = {m.get("roster_id"): m.get("matchup_id") for m in matchups or []}
    games = [g for k in KINDS for g in (brackets or {}).get(k) or [] if g.get("r") == 1 and len(_teams(g)) == 2]
    first = {t for g in games for t in _teams(g)}
    byes = {t for k in KINDS for g in (brackets or {}).get(k) or [] if (g.get("r") or 0) > 1
            for t in _teams(g)} - first
    return bool(games) and all(ids.get(g["t1"]) is not None and ids.get(g["t1"]) == ids.get(g["t2"]) for g in games) \
        and all(ids.get(t) is None for t in byes)


def apply(matchups: list | None, brackets: dict | None, week: int, settings: dict | None) -> tuple[list | None, str | None]:
    """A playoff week's Sleeper matchups with matchup_id from the brackets: a set game's two teams
    share an id, every other team (bye, out, game not set yet) gets null, so nobody is shown a
    placeholder opponent. Outside the playoffs, or without brackets, the matchups are unchanged.
    The note says when some team's game isn't set yet."""
    if not matchups or round_of(week, settings) is None or not brackets or not any(brackets.get(k) for k in KINDS):
        return matchups, None
    if round_of(week, settings) == 1 and not first_round_final(matchups, brackets, settings):
        return ([{**m, "matchup_id": None} for m in matchups],
                f"Week {week}'s playoff games aren't final in Sleeper yet (Week {week - 1} still to be scored); "
                "no opponent is shown until they are")
    ids, pending = {}, []
    for m in matchups:
        rid = m.get("roster_id")
        tw = team_week(brackets, rid, week, settings) or {}
        if tw.get("state") == "game":
            ids[rid] = 1000 + 100 * KINDS.index(tw["bracket"]) + int(tw["game"])
        elif tw.get("state") == "tbd":
            pending.append(rid)
    out = [{**m, "matchup_id": ids.get(m.get("roster_id"))} for m in matchups]
    note = (f"Week {week}'s bracket game isn't set in Sleeper yet for {len(pending)} "
            f"team{'s' if len(pending) != 1 else ''}; no opponent is shown until it is") if pending else None
    return out, note
