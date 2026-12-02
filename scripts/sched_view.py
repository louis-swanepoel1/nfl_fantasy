"""The schedule, shown: each later week's opponent and how tough it is against the player's position
(standard library only). Display only: no projection, ranking, lineup, plan, bid or suggestion reads it.

Owner, 1 Dec 2026: "upcoming schedule makes me think Okonkwo can be dropped next week instead of
Strange." Later-week numbers are held flat, and putting the opponent into them has not passed the
adoption bar (reports/research_later_weeks.md), so the page shows the schedule and the call is made by eye.

The rank is the model's own measure of a defence against a position, not a second one:
matrix.allowed_recent / allowed_ratio (the "opponent allowed" input: fantasy points in league scoring
it allowed to the position over its last five games, relative to the league, shrunk toward average).
K and DEF use the same definition; for a DEF the "defence" ranked is the opposing OFFENCE, on the
points it gives up to defences. Point-in-time: only games played and published before this week.

    table(ctx)      built once per build on the shared Ctx (model.shared), put on board["sched"]:
                    {"week", "last_week", "toughest": 1, "window": 5, "min_games": 3,
                     "ranks": {pos: {team: {"rank": 1..N or None, "games": n}}},   N = teams ranked
                     "games": {team: {week: [opponent, home]}}}                    no entry = bye
    cell(tab, team, pos, week)   one week of one player's schedule:
                    {"week", "opp", "home", "rank", "games"} or {"week", "bye": True};
                    rank None = the opponent has under MIN_GAMES games behind it
    annotate(board) adds, and only adds, to the finished board:
                    players[].ros.sched            a cell for every week ros.weekly lists
                    players[].sched_sum            (and every waiver row, the plan's add and drop)
                                                   {"next": the next four weeks' cells,
                                                    "playoffs": Weeks 15-17's cells}, in week order
                    future.weeks[].lineup[]/bench[].sched      that week's cell
                    coming.weeks[].missing[].sched             that week's cell
                    coming.playoffs[].opps[]       + home, rank, games (bye) beside week and opp

Every reader goes through cell(), on the in-memory board or its JSON round trip (weekkeys)."""
from __future__ import annotations

from weekkeys import wk_get, wk_items

# The direction, stated once: rank 1 is the TOUGHEST defence against the position (it allows the
# least), the highest rank (32 with every team ranked) the SOFTEST. Every view reads this one.
TOUGHEST = 1
MIN_GAMES = 3            # games behind a rank; fewer and the opponent is shown without one
NEXT_WEEKS = 4           # the summary's "next" weeks, after the current one
POSITIONS = ("QB", "RB", "WR", "TE", "K", "DEF")


def rank_teams(values: dict) -> dict:
    """{team: rank} from {team: points allowed relative to the league}: TOUGHEST (1) for the lowest
    value, counting up to the softest. Equal values share a rank and the next rank is skipped
    (1, 2, 2, 4)."""
    return {t: TOUGHEST + sum(1 for x in values.values() if x < v) for t, v in values.items()}


def rank_positions(recent: dict, avg: dict, teams) -> dict:
    """{pos: {team: {"rank", "games"}}} from matrix.allowed_recent's output. A team with fewer than
    MIN_GAMES games behind it has rank None and is left out of the others' ranks."""
    from matrix import allowed_ratio
    out = {}
    for pos in POSITIONS:
        a = avg.get(pos)
        got = {t: recent.get((t, pos)) or [] for t in teams}
        ranks = rank_teams({t: round(allowed_ratio(r, a), 6) for t, r in got.items() if a and len(r) >= MIN_GAMES})
        out[pos] = {t: {"rank": ranks.get(t), "games": len(got[t])} for t in sorted(got)}
    return out


def table(ctx) -> dict:
    """The build's one schedule table (league-wide: model.shared(ctx, "sched", ...))."""
    import matrix as M
    from model import LAST_REG_WEEK
    d, wk = ctx.cur, int(ctx.inp.week)
    teams = sorted({t for (t, _w) in d.games})
    recent, avg = M.allowed_recent(d, ctx.s, wk, with_kdef=True)
    games = {t: {w: [d.games[(t, w)]["opp"], bool(d.games[(t, w)]["home"])]
                 for w in range(wk, LAST_REG_WEEK + 1) if (t, w) in d.games} for t in teams}
    return {"week": wk, "last_week": LAST_REG_WEEK, "toughest": TOUGHEST, "window": M.ALLOWED_WINDOW,
            "min_games": MIN_GAMES, "ranks": rank_positions(recent, avg, teams), "games": games}


def cell(tab: dict | None, team: str | None, pos: str | None, week) -> dict | None:
    """One week of a player's schedule, or None when the table doesn't cover it (no table, a team
    it doesn't know, a week before this one or after the fantasy season)."""
    try:
        w = int(week)
    except (TypeError, ValueError):
        return None
    if not tab or not team or team not in (tab.get("games") or {}) or not tab["week"] <= w <= tab["last_week"]:
        return None
    g = wk_get(tab["games"][team], w)
    if not g:
        return {"week": w, "bye": True}
    r = ((tab.get("ranks") or {}).get(pos) or {}).get(g[0]) or {}
    return {"week": w, "opp": g[0], "home": bool(g[1]), "rank": r.get("rank"), "games": r.get("games", 0)}


def cells(tab: dict | None, team, pos, weeks) -> list[dict]:
    return [c for c in (cell(tab, team, pos, w) for w in weeks) if c]


def summary(tab: dict | None, team, pos) -> dict | None:
    """For a row with no per-week list: the next four weeks and Weeks 15-17, in week order."""
    from coming import PLAYOFF_WEEKS
    if not tab or not team or team not in (tab.get("games") or {}):
        return None
    nxt = range(tab["week"] + 1, min(tab["week"] + NEXT_WEEKS, tab["last_week"]) + 1)
    return {"next": cells(tab, team, pos, nxt), "playoffs": cells(tab, team, pos, PLAYOFF_WEEKS)}


def _waiver_rows(w: dict):
    """(row, position when the row doesn't say) for every player row on the Waivers view."""
    for key in ("targets", "drop_candidates", "second_look", "spikes", "returns_demoted", "held"):
        for r in w.get(key) or []:
            if isinstance(r, dict):
                yield r, None
                if isinstance(r.get("drop"), dict):
                    yield r["drop"], None
    for key, pos in (("kicker", "K"), ("defense", "DEF")):
        blk = w.get(key) or {}
        for r in [blk.get("mine"), *(blk.get("pivot") or []), *(blk.get("stream") or [])]:
            if isinstance(r, dict):
                yield r, pos
    for st in (w.get("plan") or {}).get("steps") or []:
        for side in ("add", "drop"):
            if isinstance(st, dict) and isinstance(st.get(side), dict):
                yield st[side], None


def annotate(board: dict) -> None:
    """Add the schedule fields to the finished board from board["sched"] (the module docstring lists
    them). It only adds keys; a row whose team the table doesn't know is left as it is."""
    tab = board.get("sched")
    if not tab:
        return
    who = {}                                         # id -> (team, pos), for rows that don't carry both
    for p in board.get("players") or []:
        who[p.get("id")] = (p.get("team"), p.get("pos"))
    for r in (board.get("byes") or {}).get("rows") or []:
        who.setdefault(r.get("player_id"), (r.get("team"), r.get("pos")))

    def tp(r: dict, pos=None) -> tuple:
        t, q = who.get(r.get("player_id") or r.get("id")) or (None, None)
        return r.get("team") or t, r.get("pos") or pos or q

    def put(r: dict, key: str, val) -> None:
        if val:
            r[key] = val

    for p in board.get("players") or []:
        ros = p.get("ros")
        if isinstance(ros, dict) and ros.get("weekly"):
            sc = cells(tab, p.get("team"), p.get("pos"), [w for w, _v in wk_items(ros["weekly"])])
            if sc:
                p["ros"] = {**ros, "sched": sc}      # a new dict: his ros may be shared with other boards
        put(p, "sched_sum", summary(tab, p.get("team"), p.get("pos")))
    for fw in (board.get("future") or {}).get("weeks") or []:
        for r in [*(fw.get("lineup") or []), *(fw.get("bench") or [])]:
            put(r, "sched", cell(tab, *tp(r), fw.get("week")))
    com = board.get("coming") or {}
    for cw in com.get("weeks") or []:
        for m in cw.get("missing") or []:
            put(m, "sched", cell(tab, *tp(m), cw.get("week")))
    for row in com.get("playoffs") or []:
        for o in row.get("opps") or []:
            c = cell(tab, *tp(row), o.get("week")) or {}
            o.update({k: c[k] for k in ("home", "rank", "games", "bye") if k in c})
    for r, pos in _waiver_rows(board.get("waivers") or {}):
        put(r, "sched_sum", summary(tab, *tp(r, pos)))
