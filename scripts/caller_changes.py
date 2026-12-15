"""New play caller alert (standard library only; display only, never a number).

Owner, 14 Dec 2026 ("the scheme is different. It's not the same offense anymore ... that should be like a
trigger to say, okay, something has changed"), chosen option "Alert + dated record". Research:
reports/research_coach_change.md (no model change: re-weighting around a change lowered the error nowhere).

board.caller_changes: one row per team whose offensive play caller or head coach for its coming game is not the
one who had its first game this season, with MAX_GAMES or fewer played games under the new one. Each row says
old -> new and which role changed, the games played under the new one, the team's receivers' target shares
before -> after once a game is played (with a "teammate out" tag when a regular missed a post-change game), my
affected players, the free agents on that team, the list's fetch time and one history line from the research.

Source: the hand-kept play-caller list (samhoppen/NFL_public `all_playcallers.csv`, offensive and defensive play
caller and head coach for every team-game; the Blend's store reads the same file, fs_facts_scheme.CALLERS_URL).
The list is back-filled by one person and lagged the 2026 Chargers change by up to six days, so:
  - the alert is silent when the list is silent (the coming game's record still names the old caller, or the
    team's coming game has no record);
  - a fill-in ends when the old caller is back (the coming game's caller is the first game's again);
  - point-in-time: games under the new caller, shares and absences read only PLAYED games before the coming
    game (a score in the schedule); never a later or an unplayed game. The coming game's own record is the list's
    claim about it, dated by our fetch time.
The live copy is fetched at most once a day into its own cache folder (.cache/callers_live/), so the Blend's copy
(.cache/all_playcallers.csv, its source cache) is never touched and no number moves.

Dated record (`record`): each build's ledger signals keep a compact copy of the current season's rows with the
fetch time (ledger.update_signals "callers"), so the first game after a change becomes testable from now on.

    caller_changes.fetch(f)                                  # {"rows", "fetched_at", "source_updated_at"}
    caller_changes.league_rows(lst, schedule, player_weeks, season, week, ...)   # pure, league-wide
    caller_changes.rows(league, my_players)                  # pure: this board's rows (my players added)
    caller_changes.annotate(players, spike_rows, rows, ...)  # the caller_note on rows the page already draws
    caller_changes.record(lst, season)                       # the ledger's compact copy
"""
from __future__ import annotations

import re
from collections import defaultdict
from pathlib import Path

URL = "https://raw.githubusercontent.com/samhoppen/NFL_public/main/data/all_playcallers.csv"
LABEL = "Play-caller list (NFL_public)"
CACHE_SUB = "callers_live"        # its own folder: the Blend's copy (.cache/all_playcallers.csv) stays as it is
MAX_AGE = 24 * 3600               # the list changes rarely and by hand: once a day, like the player file
MAX_GAMES = 5                     # games under the new one, after which the row ends
REGULAR_SHARE = 0.10              # a "regular": 10%+ of the targets before the change ...
REGULAR_LAST4 = 2                 # ... and in 2+ of the last four games before it
MAX_SHARE_ROWS = 6
SKILL = ("RB", "WR", "TE")
MINE = ("QB",) + SKILL
ROLE = {"opc": "play caller", "hc": "head coach"}
# reports/research_coach_change.md, "Do shares move more after a change?" (26 lasting in-season caller changes,
# 2020-26, against 2,182 placebo splits): +4.0 +- 1.7 team points in the first game, +0.4 +- 0.8 over four; the
# target distribution moved 0.279-0.362 against the placebo's 0.252-0.327 (about a tenth more).
# Worded so it can't read as a boost (review, 15 Dec 2026): on average nothing lasting moved (the research's verdict).
HISTORY = ("After 26 changes since 2020, scoring and target shares didn't move on average, beyond a first-game bounce "
           "that faded within four games.")


def norm(n) -> str:
    return re.sub(r"[^a-z]", "", (n or "").lower())


def _int(x):
    try:
        return int(x)
    except (TypeError, ValueError):
        return None


# ---------------------------------------------------------------------------------------------- the list
def fetch(f) -> dict:
    """The live list through the build's Fetcher (sources.Fetcher), cached a day in its own folder. A failed fetch
    falls back to the copy already in that folder (marked "stale": the error's name; gather warns); with none it
    raises (the caller warns softly). {"rows": csv dicts, "fetched_at", "source_updated_at"}."""
    from sources import Fetcher
    sub = Fetcher(Path(f.cache_dir) / CACHE_SUB)
    keep = ("season", "week", "team", "game_id", "off_play_caller", "def_play_caller", "head_coach")
    stale = None
    try:
        rows = sub._csv(LABEL, URL, max_age=MAX_AGE, keep=keep)
    except Exception as e:  # noqa: BLE001  (today's fetch failed: the newest copy in our folder, said by gather)
        if not any(p.is_file() for p in sub.cache_dir.glob("*.csv")):
            raise
        rows = sub._csv(LABEL, URL, max_age=float("inf"), keep=keep)
        stale = type(e).__name__
    info = sub.refreshed.get(LABEL) or {}
    if hasattr(f, "refreshed"):
        f.refreshed[LABEL] = info            # the How this works refresh times
    out = {"rows": rows, "fetched_at": info.get("fetched_at"), "source_updated_at": info.get("source_updated_at")}
    if stale:
        out["stale"] = stale
    return out


def gather(f, season: int, signals: dict | None, warnings: list) -> dict | None:
    """build_board.gather's step: the list (fetch) and its dated copy in this build's signals (record). A failure
    appends one line to `warnings` and returns None: no alert, and the build carries on."""
    try:
        lst = fetch(f)
        if lst.get("stale"):
            when = (lst.get("fetched_at") or "")[:10] or "an earlier day"
            warnings.append(f"Play-caller list: today's fetch failed ({lst['stale']}); using the copy from {when}")
        rec = record(lst, season)
        if rec and signals is not None:
            signals["callers"] = rec
        return lst
    except Exception as e:  # noqa: BLE001
        warnings.append(f"Play-caller list unavailable ({type(e).__name__}); no New play caller alert")
        return None


def season_list(rows, season: int) -> dict:
    """{team: {week: {"opc", "hc", "dpc"}}} of a season's regular-season rows (weeks 1-18), names as listed."""
    out: dict = defaultdict(dict)
    for r in rows or []:
        if _int(r.get("season")) != season:
            continue
        w = _int(r.get("week"))
        if w is None or w > 18 or not r.get("team"):
            continue
        clean = lambda v: (v or "").strip() if (v or "").strip() not in ("", "NA") else None  # noqa: E731
        out[r["team"]][w] = {"opc": clean(r.get("off_play_caller")), "hc": clean(r.get("head_coach")),
                             "dpc": clean(r.get("def_play_caller"))}
    return out


def games(schedule, season: int) -> dict:
    """{team: {week: played?}} for the season's regular-season games (played: a score is in the schedule)."""
    out: dict = defaultdict(dict)
    for g in schedule or []:
        if _int(g.get("season")) != season or (g.get("game_type") or "REG") != "REG":
            continue
        w = _int(g.get("week"))
        done = (g.get("home_score") or "") not in ("", "NA") and (g.get("away_score") or "") not in ("", "NA")
        for side in ("home_team", "away_team"):
            if g.get(side):
                out[g[side]][w] = done
    return out


def team_state(calls: dict, sched: dict, week: int, kind: str = "opc") -> dict | None:
    """One team's change for its coming game (the first unplayed game in `week` or later), or None.

    calls: {week: record} (season_list's), sched: {week: played?} (games'). Point-in-time: only played games
    before the coming game count, and the coming game's own record is the list's claim about it.
    {"old", "new", "games", "coming_week", "first_week", "weeks_pre", "weeks_post"}."""
    coming = min((w for w, done in sched.items() if w >= week and not done), default=None)
    if coming is None:
        return None
    played = sorted(w for w, done in sched.items() if done and w < coming)
    if not played:
        return None
    rec = calls.get(coming)
    new = (rec or {}).get(kind)
    first = (calls.get(played[0]) or {}).get(kind)
    if not new or not first or norm(new) == norm(first):
        return None             # the list is silent, the same man, or a fill-in that ended
    post: list = []
    for w in reversed(played):                      # the trailing run under the new one
        if norm((calls.get(w) or {}).get(kind)) != norm(new):
            break
        post.insert(0, w)
    if len(post) > MAX_GAMES:
        return None
    pre = [w for w in played if w < (post[0] if post else coming)]
    old = next((calls[w][kind] for w in reversed(pre) if (calls.get(w) or {}).get(kind)), first)
    return {"old": old, "new": new, "games": len(post), "coming_week": coming, "first_week": post[0] if post else coming,
            "weeks_pre": pre, "weeks_post": post}


# ---------------------------------------------------------------------------------------------- shares
def shares(player_weeks, team: str, season: int, pre: list, post: list, snaps=None) -> dict:
    """The team's receivers' target shares before -> after (RB/WR/TE targets of the team's), from nflverse weekly
    rows of the played weeks given. {"rows": [{gsis, name, pos, before, before_last4, after, games_after}],
    "teammate_out": [{gsis, name, pos, before, missed: [weeks]}]}. Before a game is played under the new one,
    `after` is None (the page shows shares once one is)."""
    pre_s, post_s = set(pre), set(post)
    last4 = set(sorted(pre)[-4:])
    tg = {"pre": defaultdict(float), "post": defaultdict(float), "l4": defaultdict(float)}
    tot = {"pre": 0.0, "post": 0.0, "l4": 0.0}
    seen: dict = defaultdict(set)
    who: dict = {}
    for r in player_weeks or []:
        if r.get("team") != team or _int(r.get("season")) not in (season, None) or \
                (r.get("season_type") or "REG") != "REG":
            continue
        w = _int(r.get("week"))
        if w not in pre_s and w not in post_s:
            continue
        g = r.get("player_id") or r.get("player_display_name")
        seen[g].add(w)
        if r.get("position") not in SKILL:
            continue
        who[g] = (r.get("player_display_name"), r.get("position"))
        try:
            t = float(r.get("targets") or 0)
        except ValueError:
            t = 0.0
        for k, ok in (("pre", w in pre_s), ("post", w in post_s), ("l4", w in last4)):
            if ok:
                tg[k][g] += t
                tot[k] += t
    sh = lambda k, g: round(tg[k].get(g, 0.0) / tot[k], 3) if tot[k] else None  # noqa: E731
    played_snap = defaultdict(set)                  # (norm name, week) with offensive snaps: played, stats or not
    for s in snaps or []:
        if s.get("team") == team and (s.get("game_type") or "REG") == "REG":
            try:
                if float(s.get("offense_pct") or 0) > 0:
                    played_snap[norm(s.get("player"))].add(_int(s.get("week")))
            except ValueError:
                pass
    out, mates = [], []
    for g, (name, pos) in who.items():
        b, a = sh("pre", g), sh("post", g)
        if not (b or a):
            continue
        out.append({"gsis": g, "name": name, "pos": pos, "before": b, "before_last4": sh("l4", g), "after": a,
                    "games_after": len(seen[g] & post_s)})
    out.sort(key=lambda x: -max(x["before"] or 0, x["after"] or 0))
    out = out[:MAX_SHARE_ROWS]    # the team's main receivers (the free agents come from them too)
    if post:
        for g, (name, pos) in who.items():
            b = sh("pre", g)
            if (b or 0) < REGULAR_SHARE or len(seen[g] & last4) < REGULAR_LAST4:
                continue
            missed = [w for w in sorted(post_s) if w not in seen[g] and w not in played_snap.get(norm(name), ())]
            if missed:
                mates.append({"gsis": g, "name": name, "pos": pos, "before": b, "missed": missed})
        mates.sort(key=lambda x: -x["before"])
    return {"rows": out, "teammate_out": mates}


def _weeks(ws: list) -> str:
    return ("Week " if len(ws) == 1 else "Weeks ") + ", ".join(str(w) for w in ws)


def _games(n: int) -> str:
    return "no game yet" if n == 0 else f"{n} game{'' if n == 1 else 's'}"


# ---------------------------------------------------------------------------------------------- the rows
def league_rows(lst: dict | None, schedule, player_weeks, season: int, week: int, *, snaps=None,
                sleeper_ids: dict | None = None, sleeper_players: dict | None = None, rostered=None,
                nfl_team=None) -> list[dict]:
    """Every team's row (league-wide; computed once per build). lst: fetch()'s dict; sleeper_ids: {gsis: Sleeper
    id}; rostered: the Sleeper ids on any roster (free agents are the share table's players not on one and still
    on the team); nfl_team: Sleeper team code -> nflverse."""
    if not lst or not lst.get("rows"):
        return []
    cal, sched = season_list(lst["rows"], season), games(schedule, season)
    rostered = set(rostered or ())
    nfl_team = nfl_team or (lambda t: t)
    out = []
    for team in sorted(sched):
        ch = {k: team_state(cal.get(team, {}), sched[team], week, k) for k in ROLE}
        ch = {k: v for k, v in ch.items() if v}
        if not ch:
            continue
        lead = ch.get("opc") or ch["hc"]
        if "opc" in ch and "hc" in ch and norm(ch["opc"]["new"]) == norm(ch["hc"]["new"]):
            role = "head coach and play caller"
        else:
            role = " and ".join(ROLE[k] for k in ROLE if k in ch)
        sh = shares(player_weeks, team, season, lead["weeks_pre"], lead["weeks_post"], snaps)
        for x in sh["rows"] + sh["teammate_out"]:
            x["player_id"] = (sleeper_ids or {}).get(x["gsis"])
        fa = []
        for x in sh["rows"]:       # every main receiver, before or after (an announced change has no "after" yet)
            sid = x["player_id"]
            sp = (sleeper_players or {}).get(sid) if sid else None
            if sid and sp and sid not in rostered and nfl_team(sp.get("team")) == team:
                fa.append({"player_id": sid, "name": x["name"], "pos": x["pos"]})
        mates = [f"{m['name']} ({round(100 * m['before'])}% of targets before) missed {_weeks(m['missed'])}"
                 for m in sh["teammate_out"]]
        changes = [{"role": ROLE[k], "old": v["old"], "new": v["new"], "games": v["games"], "first_week": v["first_week"]}
                   for k, v in ch.items()]
        what = (f"{lead['old']} → {lead['new']}" if len(changes) == 1 or role == "head coach and play caller"
                else "; ".join(f"{c['role']} {c['old']} → {c['new']}" for c in changes))
        text = f"{team}: new {role}, {what} ({_games(lead['games'])} under the new one)"
        out.append({
            "team": team, "role": role, "old": lead["old"], "new": lead["new"], "games": lead["games"],
            "first_week": lead["first_week"], "coming_week": lead["coming_week"], "changes": changes,
            "shares": sh["rows"] if lead["games"] else [], "teammate_out": sh["teammate_out"], "teammate_out_text": mates,
            "free_agents": fa, "fetched_at": lst.get("fetched_at"), "source_updated_at": lst.get("source_updated_at"),
            "history": HISTORY, "text": text, "note": note_for(role, lead["new"], lead["games"]),
        })
    return out


def note_for(role: str, new: str, n: int) -> str:
    """The card note: the change, and that our number has not moved."""
    when = "first game this week" if n == 0 else _games(n)
    return (f"New {role} ({new}, {when}): roles can shift. Our number still counts the earlier games.")


def rows(league: list[dict], my_players: list[dict]) -> list[dict]:
    """board.caller_changes: every league row, with this roster's affected players (QB/RB/WR/TE on the team);
    my teams first. Every board gets every row (a free agent on a changed team matters to any roster)."""
    out = []
    for r in league or []:
        mine = [{"player_id": p["id"], "name": p["name"], "pos": p["pos"]}
                for p in my_players or [] if p.get("team") == r["team"] and p.get("pos") in MINE]
        mine_ids = {m["player_id"] for m in mine}
        out.append({**r, "mine": mine, "free_agents": [x for x in r["free_agents"] if x["player_id"] not in mine_ids]})
    out.sort(key=lambda r: (not r["mine"], r["games"], r["team"]))
    return out


def annotate(players: list[dict], spike_rows: list[dict] | None, cc_rows: list[dict], played=None) -> int:
    """The caller_note on rows the page already draws: lineup rows (board players; not one whose game has kicked
    off, `played(p)`) and Players to gamble on rows another trigger surfaced. Never a trigger, a reason or a
    rate. Returns how many rows got the note."""
    by_team = {r["team"]: r["note"] for r in cc_rows or []}
    n = 0
    for p in players or []:
        if p.get("team") in by_team and p.get("pos") in MINE and not (played and played(p)):
            p["caller_note"] = by_team[p["team"]]
            n += 1
    for s in spike_rows or []:
        if s.get("team") in by_team and s.get("pos") in MINE:
            s["caller_note"] = by_team[s["team"]]
            n += 1
    return n


# ---------------------------------------------------------------------------------------------- the ledger
def record(lst: dict | None, season: int) -> dict | None:
    """The dated copy for the ledger's signals: the season's rows as [week, team, off caller, def caller, head
    coach], with the fetch time and the source's own last-modified time."""
    if not lst or not lst.get("rows"):
        return None
    cal = season_list(lst["rows"], season)
    rs = sorted([w, t, r["opc"], r["dpc"], r["hc"]] for t, ws in cal.items() for w, r in ws.items())
    if not rs:
        return None
    return {"fetched_at": lst.get("fetched_at"), "source_updated_at": lst.get("source_updated_at"),
            "season": season, "cols": ["week", "team", "off_play_caller", "def_play_caller", "head_coach"],
            "rows": rs}
