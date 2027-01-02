"""The wide prediction ledger: every rostered player on all the league's boards, plus the free agents any
board shows, frozen before kickoff (season review 2026, items 1 and 6: 29 graded player-weeks were too few).

The build writes data/ledger_wide.json beside the owner's ledger_board.json (never deployed), and
`ledger.update` records its rows in the week's ledger under "league" (the owner's board players stay in
"players", whose meaning is unchanged). Each row carries what the boards publish for him this week:

  exp_pts (value x chance of playing), healthy_pts (value if he plays), own_pts (our median), mean_pts (the
  mean, for sums), p_play, range (p10/p25/p50/p75/p90), sleeper_pts (Sleeper's line as served before his
  kickoff), own_model / own_fit / recipe (which model published it), the factor table through
  own_model.rank_safe (no rank input's value; factor keys and points, no display labels), the situational
  adjustments, and roster (a roster id, or "fa").

Point-in-time or nothing: a player whose game has kicked off gets no row from this build (the ledger keeps
his last pre-kickoff entry). The values are the ones the owner's board just used (ctx.matrix_values after
the owner's board), so no network call and no model run is added; on a fast team-news build the same
values exist, so the rows cost well under a second.

Who is written: every player on any roster (Sleeper /rosters: players, reserve, taxi), every free agent a
board shows (waiver targets, second look, players to gamble on, the plan's claims, K/DEF stream and switch
rows, the FLEX check's rows), and every player already in this week's ledger (so a free agent shown on
Tuesday keeps his last pre-kickoff version). Standard library only.

plan_n (owner, 17 Dec 2026: "Close it, honest K/DEF words"; reports/research_rival_demand.md, proposal 4): each
free agent's row counts the league boards whose waiver plan claims him this build (any step that adds him, a
board once), so real board counts can be tested against the league's claims next season. Ledger only: the
published boards never carry it (display.public_board strips it).

Derivation logging (reports/derivation_protocol.md section 6: a constant that can't be replayed is logged so it can be
derived next season). The doc's "derive" holds, per build: `faab` (every team's FAAB left, from a board's
waivers.league: the who-can-outbid re-run), and per board (`teams`, by roster id) its K/DEF free-agent rows'
`ros` beside that team's `my_ros` and its own kicker's or defense's (PIVOT_GAIN), each waiver row's `p_start` by
week (the bid ladder's starts-soon chance: SOON_P), and stakes.week_values' table with the bracket shares in playoff
weeks (the per-team weight re-grade). A rostered K/DEF row adds `ros_wk` (his priced weeks as his board shows them).
`lookahead_lines` is the book's line for every game still to come, written to the ledger's signals. Floats are
rounded to 2 dp (stakes to 4: they are chances per point); nothing here reaches a published board.
Bid ladder (owner, 23 Dec 2026: "35th now, log, revisit"; reports/ladder_react.md section 6): `claims`, each claim the
owner's plan makes (player, bid, the bid ladder's class, the market's quantile mark `pq` where the build has one,
the likely winning bid), and `results`, from Sleeper's transactions, every waiver run since last week on a player a
plan claimed (this build's, or this or last week's ledger): [run hour, the owner's result (won, lost, or None when he
didn't bid), his bid, the winning bid, the best losing bid, the winner's roster id, losing bids].
Round 2 (reports/redo_r6_sweep.md section 9), for the constants a replay can't settle: per board `drops` (its drop
candidates and plan drops, QBs too), `reshape` (model._plan_week's switches weighed: ids in, ids out, slot-worth gain,
kept) and `no_cover` (starters in doubt with no bench cover); league-wide `opp` (this week's opponents), `gains`
(each drop's gain to every other team's best lineup: block FULL_GAIN at QB and in the opponent cell), `adds` (every
waiver claim and free add since last week: who added a drop, a cover, a trending free agent, and at which run),
`starters` (Sleeper's), `points` (final points, kept by the ledger only for players a reshape, cover or drop names),
`floor` (waivers.floor_table: REPL_RANK), `trend` (trending adds of each shown free agent: HOT_ADDS) and `stash`
(each good stash's lead and who led the usage in the team's last game: USAGE_RATIO, USAGE_MARGIN).
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import own_model as OM

LEDGER_WIDE = "ledger_wide.json"
# The second build's doc (build_board.others_only, owner 30 Dec 2026: "Record them in the second build (Recommended)"):
# what the other 11 boards add (Collector(..., owner_board=False)), folded in by `ledger.py update-others`.
LEDGER_WIDE_OTHERS = "ledger_wide_others.json"
OTHERS_SOURCE = "others"
FA = "fa"
RANGE_KEYS = ("p10", "p25", "p50", "p75", "p90")
# The free agents a board shows: waivers lists that carry a player id
FA_LISTS = ("targets", "second_look", "spikes", "mate_out", "returns_demoted")   # mate_out: Teammate out (display)
# Role and status inputs the matrix row carries (matrix.live): status, final practice, depth-chart rank, committee
ROLE_KEYS = ("status", "practice", "depth_rank", "committee")
# Derivation logging ("derive", above); STAKE_KEYS: the order of a stake-table week's list
KDEF_BLOCKS = (("K", "kicker"), ("DEF", "defense"))
P_START_LISTS = ("targets", "second_look")
STAKE_KEYS = ("win", "median", "title", "playoff", "last", "utility")
STAKE_DP = 4


def r(x, dp: int = 2):
    """x rounded (None or a non-number: None)."""
    return round(float(x), dp) if isinstance(x, (int, float)) and not isinstance(x, bool) else None


def faab_left(board: dict) -> dict[str, float]:
    """{roster id: FAAB left} for every team a board's waivers.league lists (the owner's board lists all 12)."""
    return {str(t["roster_id"]): r(t.get("faab_left")) for t in ((board or {}).get("waivers") or {}).get("league") or []
            if t.get("roster_id") is not None and r(t.get("faab_left")) is not None}


def kdef_table(board: dict) -> dict:
    """{"K"/"DEF": {"mine": [id, this week, ros, playoff_avg], "rows": {id: [this week, ros, my_ros, from week,
    playoff_avg]}}} from a board's K/DEF cards: the switch compares ros with my_ros (waivers.PIVOT_GAIN)."""
    wv = (board or {}).get("waivers") or {}
    out = {}
    for pos, key in KDEF_BLOCKS:
        blk = wv.get(key) or {}
        rows = {}
        for c in list(blk.get("stream") or []) + list(blk.get("pivot") or []):
            if isinstance(c, dict) and c.get("player_id") is not None:
                rows[str(c["player_id"])] = [r(c.get("this_week")), r(c.get("ros")), r(c.get("my_ros")),
                                             c.get("ros_from_week"), r(c.get("playoff_avg"))]
        mine = blk.get("mine") or {}
        if rows or mine:
            out[pos] = {"mine": [mine.get("id"), r(mine.get("this_week")), r(mine.get("ros")),
                                 r(mine.get("playoff_avg"))] if mine else None, "rows": rows}
    return out


def p_start_table(board: dict) -> dict:
    """{player id: [first week, p_start that week, the next week's, ...]} for each waiver row (targets, second look,
    K/DEF cards) whose bid ladder read a starts-soon chance (bid_value: importance.p_start), from his first week
    above 0 to his last (a week between missing from the table reads 0); a row at 0 every week is left out."""
    wv = (board or {}).get("waivers") or {}
    rows = [x for k in P_START_LISTS for x in wv.get(k) or []]
    rows += [c for _, key in KDEF_BLOCKS for k in ("stream", "pivot") for c in (wv.get(key) or {}).get(k) or []]
    out = {}
    for x in rows:
        ps = (x.get("importance") or {}).get("p_start") if isinstance(x, dict) else None
        if not isinstance(ps, dict) or x.get("player_id") is None:
            continue
        try:
            t = {int(w): r(p) for w, p in ps.items() if r(p)}
        except (TypeError, ValueError):
            continue
        if t:
            out.setdefault(str(x["player_id"]), [min(t)] + [t.get(w, 0.0) for w in range(min(t), max(t) + 1)])
    return out


def stake_table(board: dict) -> dict:
    """{"weeks": {week: stakes.week_values' entry as a list in STAKE_KEYS order (None where the week has no such
    key: a playoff week has no median)}, "shares": {week: bracket share}} (shares only when my team has a week_goal:
    stakes.bracket_week_shares); {} without league odds."""
    if not (board or {}).get("league_odds"):
        return {}
    import stakes
    out = {"weeks": {str(w): [r(v.get(k), STAKE_DP) for k in STAKE_KEYS]
                     for w, v in sorted(stakes.week_values(board).items())}}
    me = next((t for t in board["league_odds"].get("teams") or [] if t.get("me")), {}) or {}
    if me.get("week_goal"):
        out["shares"] = {str(w): r(v, STAKE_DP) for w, v in stakes.bracket_week_shares(me["week_goal"]).items()}
    return out


def ros_weeks(p: dict) -> dict | None:
    """A board row's priced weeks (ros.weekly), {week: points} at 2 dp; None without them."""
    wk = (p.get("ros") or {}).get("weekly") if isinstance(p.get("ros"), dict) else None
    if not isinstance(wk, dict) or not wk:
        return None
    try:
        return {str(w): r(v) for w, v in sorted(wk.items(), key=lambda kv: int(kv[0]))}
    except (TypeError, ValueError):
        return None


def LU_slots(league: dict | None) -> list:
    import lineup as LU
    return LU.starting_slots((league or {}).get("roster_positions") or [])


def _first_key(key, *dicts):
    return next((d[key] for d in dicts if isinstance(d, dict) and d.get(key) is not None), None)


def plan_claims(board: dict) -> list[dict]:
    """The claims a board's waiver plan makes (steps with a bid): player, bid, the ladder's class, the market's
    quantile mark (pq, where the build carries one: step, its importance or the player's waiver row) and the likely
    winning bid."""
    wv = (board or {}).get("waivers") or {}
    by_id = {str(x.get("player_id")): x for k in ("targets", "second_look", "go_for_it") for x in wv.get(k) or []
             if isinstance(x, dict) and x.get("player_id") is not None}
    for _, key in KDEF_BLOCKS:
        for k in ("stream", "pivot"):
            for c in (wv.get(key) or {}).get(k) or []:
                if isinstance(c, dict) and c.get("player_id") is not None:
                    by_id.setdefault(str(c["player_id"]), c)
    out = []
    for st in (wv.get("plan") or {}).get("steps") or []:
        pid = (st.get("add") or {}).get("id")
        if pid is None or st.get("bid") is None:
            continue
        row = by_id.get(str(pid)) or {}
        imp, rimp, rbid = st.get("importance") or {}, row.get("importance") or {}, row.get("bid") or {}
        out.append({"id": str(pid), "pos": (st.get("add") or {}).get("pos"), "bid": st.get("bid"),
                    "class": _first_key("class", imp, rimp), "pq": _first_key("pq", st, imp, rbid, rimp),
                    "likely": r(st.get("likely")), "fallback": st.get("fallback_of") is not None})
    return out


def claim_results(transactions, pids, owner_rid, since_leg: int) -> dict[str, list]:
    """{player id: [[run hour UTC, owner's result, owner's bid, winning bid, best losing bid, winner's roster id,
    losing bids high to low], ...]} for every waiver run (leg since_leg on) with a claim on a player in pids:
    Sleeper's waiver transactions, complete = won, failed = lost, grouped by the hour they were processed."""
    pids = {str(x) for x in pids}
    runs: dict[tuple, dict] = {}
    for t in transactions or []:
        if t.get("type") != "waiver" or t.get("status") not in ("complete", "failed") or (t.get("leg") or 0) < since_leg:
            continue
        ms = t.get("status_updated") or t.get("created") or 0
        hour = datetime.fromtimestamp(ms / 1000, timezone.utc).replace(minute=0, second=0, microsecond=0)
        bid = (t.get("settings") or {}).get("waiver_bid", 0) or 0
        rid = (t.get("roster_ids") or [None])[0]
        for pid, add_rid in (t.get("adds") or {}).items():
            if str(pid) not in pids:
                continue
            g = runs.setdefault((str(pid), hour), {"won": None, "lost": []})
            if t["status"] == "complete":
                g["won"] = (add_rid if add_rid is not None else rid, bid)
            else:
                g["lost"].append((rid, bid))
    out: dict[str, list] = {}
    for (pid, hour), g in sorted(runs.items(), key=lambda kv: (kv[0][0], kv[0][1])):
        lost = sorted((b for _, b in g["lost"]), reverse=True)
        win_rid, win_bid = g["won"] if g["won"] else (None, None)
        mine_lost = [b for x, b in g["lost"] if x == owner_rid]
        res, my_bid = (("won", win_bid) if g["won"] and win_rid == owner_rid else
                       ("lost", max(mine_lost)) if mine_lost else (None, None))
        out.setdefault(pid, []).append([_iso(hour), res, my_bid, win_bid, lost[0] if lost else None, win_rid, lost])
    return out


def reshape_table(board: dict) -> list | None:
    """The lineup reshapes the board's planner weighed (model._plan_week's log): per round, [ids in, ids out,
    slot-worth gain, kept 0/1]."""
    return ((board or {}).get("derive_log") or {}).get("reshapes") or None


def no_cover_table(board: dict) -> list | None:
    """Starters in doubt the board's rule-5 plan found no bench cover for (late_swap no_cover), by id."""
    return sorted({str(e["player_id"]) for e in (board or {}).get("late_swap") or []
                   if isinstance(e, dict) and e.get("no_cover") and e.get("player_id") is not None}) or None


def board_drops(board: dict) -> list | None:
    """The players a board offers as drops (QBs too): its drop candidates and every plan step's drop."""
    wv = (board or {}).get("waivers") or {}
    ids = {str(d["player_id"]) for d in wv.get("drop_candidates") or [] if isinstance(d, dict) and d.get("player_id")}
    for st in (wv.get("plan") or {}).get("steps") or []:
        d = st.get("drop") or {}
        if d.get("id") or d.get("player_id"):
            ids.add(str(d.get("id") or d.get("player_id")))
    return sorted(ids) or None


def board_derive(board: dict) -> dict:
    """One board's derivation tables (each part fails softly to absent)."""
    out = {}
    for key, fn in (("kdef", kdef_table), ("p_start", p_start_table), ("stakes", stake_table),
                    ("reshape", reshape_table), ("no_cover", no_cover_table), ("drops", board_drops)):
        try:
            v = fn(board)
        except Exception:  # noqa: BLE001  (the ledger never fails the build)
            v = None
        if v:
            out[key] = v
    return out


def opponents(matchups) -> dict[str, int]:
    """{roster id: this week's opponent's roster id} from Sleeper's matchups (same matchup_id)."""
    by = {}
    for m in matchups or []:
        if m.get("matchup_id") is not None and m.get("roster_id") is not None:
            by.setdefault(m["matchup_id"], []).append(m["roster_id"])
    out = {}
    for ids in by.values():
        if len(ids) == 2:
            out[str(ids[0])], out[str(ids[1])] = ids[1], ids[0]
    return dict(sorted(out.items()))


def starters_by_roster(matchups) -> dict[str, list]:
    """{roster id: Sleeper's starters this week} (empty spots dropped)."""
    return {str(m["roster_id"]): [str(x) for x in m.get("starters") or [] if x and str(x) != "0"]
            for m in sorted(matchups or [], key=lambda m: m.get("roster_id") or 0) if m.get("roster_id") is not None}


def league_adds(transactions, since_leg: int) -> list[list]:
    """Every add since leg since_leg (waiver claims won or lost, free adds): [player id, roster id, type, status,
    hour UTC, bid, leg], in time order: who added a dropped player, a cover, a trending free agent, and when."""
    out = []
    for t in transactions or []:
        if t.get("type") not in ("waiver", "free_agent") or t.get("status") not in ("complete", "failed"):
            continue
        if (t.get("leg") or 0) < since_leg:
            continue
        ms = t.get("status_updated") or t.get("created") or 0
        hour = _iso(datetime.fromtimestamp(ms / 1000, timezone.utc).replace(minute=0, second=0, microsecond=0))
        bid = (t.get("settings") or {}).get("waiver_bid")
        rid = (t.get("roster_ids") or [None])[0]
        for pid, add_rid in sorted((t.get("adds") or {}).items()):
            out.append([str(pid), add_rid if add_rid is not None else rid, t["type"], t["status"], hour, bid,
                        t.get("leg")])
    out.sort(key=lambda x: (x[4], x[0], str(x[1]), x[3]))
    return out


def final_points(matchups, games: dict, team_of, now: datetime) -> dict[str, float]:
    """{player id: Sleeper's points} for rostered players whose game is final (gameclock: kickoff + GAME_LENGTH,
    confirmed by the game's `confirmed`): the realised side of a reshape, a cover or a drop. team_of(pid) -> his
    nflverse team."""
    from gameclock import game_over
    out = {}
    for m in matchups or []:
        for pid, pts in (m.get("players_points") or {}).items():
            g = games.get(team_of(str(pid)))
            ko = _ts((g or {}).get("kickoff"))
            if pts is not None and ko and game_over(ko, now, (g or {}).get("confirmed")):
                out[str(pid)] = round(float(pts), 2)
    return dict(sorted(out.items()))


def trend_bucket(n) -> int:
    """Sleeper's trending adds to 1 significant figure (812 -> 800, 104_317 -> 100_000; under 10 exact): a log
    scale, 9 steps a decade, enough against bid_value.HOT_ADDS; the ledger keeps a copy only when it changes, and
    the raw count creeps up between builds."""
    n = int(n)
    if n < 10:
        return n
    k = 10 ** (len(str(n)) - 1)
    return n // k * k


def block_gains(pids, rosters, values: dict, pos_of, slots) -> dict[str, dict]:
    """{player id: {roster id: his gain to that team's best lineup this week}} for every team that doesn't hold
    him, nonzero at 1 decimal only: block_value's gain (our this-week value x chance of playing, QB/RB/WR/TE, their reserve
    and taxi left out), for every board's drops, so FULL_GAIN can be derived at QB and in the opponent cell."""
    import block_value as BV
    import lineup as LU

    def val(pid):
        m = values.get(pid) or {}
        if m.get("healthy") is None and m.get("value") is None:
            return None
        v = m["value"] if m.get("value") is not None else m["healthy"] * (m.get("p_play") or 1.0)
        return float(v or 0.0)
    teams = []
    for r in sorted(rosters or [], key=lambda r: r.get("roster_id") or 0):
        gone = {str(x) for x in (r.get("reserve") or []) + (r.get("taxi") or [])}
        ps = [str(x) for x in r.get("players") or [] if str(x) not in gone]
        row = [(pos_of(p), v) for p in ps if pos_of(p) in BV.BLOCK_POS and (v := val(p)) is not None]
        base = LU.best_total(slots, [p for p, _ in row], [v for _, v in row])
        teams.append((r.get("roster_id"), set(ps), row, base))
    out = {}
    for pid in sorted({str(p) for p in pids}):
        pos, v = pos_of(pid), val(pid)
        if pos not in BV.BLOCK_POS or not v or v <= 0:
            continue
        for rid, held, row, base in teams:
            if pid in held:
                continue
            g = round(LU.best_total(slots, [p for p, _ in row] + [pos], [x for _, x in row] + [v]) - base, 1)
            if g > 0:
                out.setdefault(pid, {})[str(rid)] = g
    return out


def stash_usage_log(rows, cur, sps: dict, week: int) -> dict[str, list]:
    """{stash id: [lead id, the team's last played week, the lead played it 0/1, who led the position's usage in
    it (RB carries + targets, WR/TE targets; Sleeper id, else gsis)]} for the good stashes named: the backup
    rule's check when the lead sits (good_stash.USAGE_RATIO, USAGE_MARGIN)."""
    from sources import nflverse_team
    out = {}
    for r in rows or []:
        team, pos, lead = r.get("team"), r.get("pos"), str(r.get("behind_id") or "")
        weeks = [w for w in range(week - 1, 0, -1) if cur.by_team_week.get((team, w))]
        if not weeks or not lead:
            continue
        w = weeks[0]
        ids = {}
        for pid, sp in sps.items():
            if nflverse_team(sp.get("team")) == team and sp.get("position") == pos:
                g = cur.gsis_for(sp)
                if g:
                    ids[g] = str(pid)
        use = []
        for x in cur.by_team_week.get((team, w)) or []:
            if ids.get(x.get("player_id")) is None and x.get("position") not in (pos, None):
                continue
            u = float(x.get("targets") or 0) + (float(x.get("carries") or 0) if pos == "RB" else 0.0)
            use.append((u, ids.get(x.get("player_id")) or str(x.get("player_id")), x.get("player_id")))
        use.sort(key=lambda t: (-t[0], t[1]))
        lead_g = next((g for g, p in ids.items() if p == lead), None)
        played = int(any(t[2] == lead_g for t in use)) if lead_g else None
        out[str(r["id"])] = [lead, w, played, use[0][1] if use and use[0][0] > 0 else None]
    return out


def lookahead_lines(games: dict, week: int, now: datetime | None = None) -> dict[str, list]:
    """{"week|home team": [home spread (+ favoured), total]} for every game from this week on that the book has a
    line for and that hasn't kicked off (the look-ahead line each build read; ledger.update_signals "lines")."""
    out = {}
    for (team, w), g in sorted((games or {}).items(), key=lambda kv: (kv[0][1], kv[0][0])):
        if w < week or not g or not g.get("home") or g.get("spread") is None or g.get("total") is None:
            continue
        ko = _ts(g.get("kickoff")) if g.get("kickoff") else None
        if now is not None and ko is not None and ko <= now:
            continue
        out[f"{w}|{team}"] = [r(g["spread"], 1), r(g["total"], 1)]
    return out


def _ts(s):
    if isinstance(s, datetime):
        return s
    return datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None


def _iso(dt):
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if dt else None


def rostered(rosters) -> dict[str, int]:
    """{player id: roster id} for every player on any roster (players, reserve, taxi)."""
    out = {}
    for r in rosters or []:
        for k in ("players", "reserve", "taxi"):
            for pid in r.get(k) or []:
                if pid and pid != "0":
                    out.setdefault(str(pid), r["roster_id"])
    return out


def plan_adds(board: dict) -> set[str]:
    """The player ids a board's waiver plan adds (any step: a claim, a fallback, a free add)."""
    steps = (((board or {}).get("waivers") or {}).get("plan") or {}).get("steps") or []
    return {str((st.get("add") or {}).get("id")) for st in steps if (st.get("add") or {}).get("id") is not None}


def shown_free_agents(board: dict, by_name: dict | None = None) -> dict[str, list[str]]:
    """{player id: [where the board shows him]} for the free agents a board lists. by_name: {(name, pos):
    player id} for rows that carry no id (the FLEX check). Rostered players are filtered by the caller."""
    wv = (board or {}).get("waivers") or {}
    out: dict[str, list[str]] = {}

    def add(pid, where):
        if pid is None:
            return
        pid = str(pid)
        if pid and pid != "None" and where not in out.setdefault(pid, []):
            out[pid].append(where)

    for key in FA_LISTS:
        for r in wv.get(key) or []:
            add((r or {}).get("player_id"), key)
    for st in (wv.get("plan") or {}).get("steps") or []:
        add((st.get("add") or {}).get("id"), "plan")
    for key in ("kicker", "defense"):
        blk = wv.get(key) or {}
        for sub in ("stream", "pivot"):
            rows = blk.get(sub)
            for r in (rows if isinstance(rows, list) else [rows] if isinstance(rows, dict) else []):
                add((r or {}).get("player_id"), f"{key}_{sub}")
    for r in wv.get("fa_check") or []:
        add((by_name or {}).get((r.get("name"), r.get("pos"))), "fa_check")
    return out


def sleeper_store_line(store: dict | None, pid: str, kickoff, scoring: dict | None) -> float | None:
    """Sleeper's line from the pregame cache (actuals.PREGAME_FILE), only if served before his kickoff."""
    e = (store or {}).get(pid)
    ko = _ts(kickoff)
    if not e or not scoring or ko is None or not e.get("as_of") or _ts(e["as_of"]) >= ko:
        return None
    st = e.get("stats") or {}
    if not any(k in st for k in ("pts_ppr", "pts_std", "pts_half_ppr")):
        return None
    return round(sum(v * scoring[k] for k, v in st.items() if k in scoring and isinstance(v, (int, float))), 1)


def table(factors):
    """The factor table as the ledger keeps it for a wide row: own_model.rank_safe (no rank input's value),
    without the display labels (the factor key names each row; a third of the file's size)."""
    safe = OM.rank_safe(factors)
    return None if safe is None else [{k: v for k, v in c.items() if k != "label"} if isinstance(c, dict) else c
                                      for c in safe]


def value_entry(m: dict, *, name, pos, team, opp, kickoff_utc, roster, range_fn=None, adjust_fn=None,
                switch: dict | None = None, sleeper_fallback: float | None = None) -> dict | None:
    """One ledger row from a player's matrix value (ctx.matrix_values[pid]), as model.build_board turns it into
    a board row: the factor table through own_model.rank_safe."""
    if not m or m.get("healthy") is None:
        return None
    healthy = round(m["healthy"], 1)
    mean = round(m.get("mean", m["healthy"]), 1)
    exp = round(m["value"], 1) if m.get("value") is not None else round(m["healthy"] * m.get("p_play", 1.0), 1)
    e = {"name": name, "pos": pos, "team": team, "opp": opp, "kickoff_utc": kickoff_utc, "roster": roster,
         "exp_pts": exp, "healthy_pts": healthy, "mean_pts": mean, "p_play": m.get("p_play"),
         "own_pts": None if m.get("own") is None else round(m["own"], 1),
         "sleeper_pts": None if m.get("sleeper") is None else round(m["sleeper"], 1),
         "matrix": {"intercept": m.get("intercept"), "factors": table(m.get("factors"))},
         "own_fit": m.get("fit")}
    if e["sleeper_pts"] is None and sleeper_fallback is not None:
        e["sleeper_pts"], e["sleeper_src"] = sleeper_fallback, "pregame_cache"
    e["own_model"] = (switch or {}).get(pos) if switch else None
    if m.get("recipe"):
        e["own_model"], e["recipe"] = "blend", m["recipe"]
        if m.get("lean") is not None:
            e["lean"], e["median_raw"] = m["lean"], m.get("median_raw")
        if m.get("trig") is not None:
            e["trig"] = m["trig"]
        if m.get("hi_line"):
            e["hi_line"] = m["hi_line"]
    if m.get("p_basis"):
        e["p_basis"] = m["p_basis"]
    if isinstance(m.get("bench"), (int, float)) and not isinstance(m.get("bench"), bool):
        e["bench_pts"] = round(m["bench"], 1)   # the matrix design's number (season guard own_switch_pos, private)
    for k in ROLE_KEYS:                       # role and status inputs as the row saw them (before kickoff)
        if m.get(k) is not None:
            e[k] = m[k]
    if range_fn is not None:
        try:
            r = range_fn(pos, mean, m.get("p_play", 1.0), exp, healthy)
            if r:
                e["range"] = {k: r.get(k) for k in RANGE_KEYS if k in r}
        except Exception:  # noqa: BLE001  (no range rather than no row)
            pass
    if adjust_fn is not None:
        try:
            e["adjustments"] = adjust_fn(m)
        except Exception:  # noqa: BLE001
            pass
    return e


class Collector:
    """The rows one build records, made from the owner's board's values (snapshot) and extended with the free
    agents each other team's board shows. Every method fails softly: the board never depends on it."""

    def __init__(self, ctx, inp, board: dict, now: datetime | None = None, prior_ids=(), store=None,
                 prior_claims=(), owner_board: bool = True):
        """owner_board=False (the second build, build_board.others_only): `board` is only a stub naming the owner's
        roster; nothing of the owner's is collected (no owner board, no rostered or earlier rows, no claims), so the
        doc holds exactly what the other boards add through add_board. The owner's step's doc holds the rest."""
        import model
        import sim
        from sources import iso, nflverse_team
        self.now = now or inp.now or datetime.now(timezone.utc)
        self.season, self.week = inp.season, inp.week
        self.generated_at = board.get("generated_at") or iso(self.now)
        self.owner_rid = (board.get("team") or {}).get("roster_id", inp.roster_id)
        self.values = dict(getattr(ctx, "matrix_values", None) or {})     # this week's numbers, as published
        # The second build makes its collector right after Ctx(inputs), before any board has set ctx.matrix_values
        # (model.build_board does): its values are read at the first add_board instead (_late_values).
        self._ctx, self._owner_board = ctx, owner_board
        self.sps = inp.sleeper_players or {}
        self.games = {t: g for (t, w), g in ctx.cur.games.items() if w == inp.week}
        self.switch = ((board.get("model") or {}).get("matrix") or {}).get("own_switch") or {}
        self.scoring = (inp.league or {}).get("scoring_settings") or {}
        self.store = store
        self.roster = rostered(list(inp.rosters or (inp.waiver or {}).get("rosters") or []))
        self.shown: dict[str, list[str]] = {}
        self.plan_n: dict[str, int] = {}          # player id -> boards whose plan claims him (plan_adds)
        self.boards_n = 0
        self.faab: dict[str, float] = {}           # roster id -> FAAB left ("derive")
        self.derive_teams: dict[str, dict] = {}    # roster id -> board_derive
        self.rows: dict[str, dict] = {}
        self._nflverse_team, self._name = nflverse_team, model.player_name
        self._range = lambda pos, mean, pp, shown, healthy: sim.published_range(pos, mean, pp, shown=shown,
                                                                                healthy=healthy)
        self._adjust = lambda m: model.adjustments(m["factors"], m["healthy"], m)
        self._by_name = None
        self.drops: set[str] = set()               # every board's drops (block gains, "derive")
        self.league: dict = {}                     # round 2's league-wide tables ("derive", below)
        try:      # round 2 (reports/redo_r6_sweep.md section 9): opponents, starters, adds, realised points, the
            # floor, trending adds and the good stashes' usage check; each part fails softly to absent
            mus = list(getattr(inp, "matchups", None) or [])
            self._rosters = list(inp.rosters or (inp.waiver or {}).get("rosters") or [])
            self._slots = LU_slots(inp.league)
            parts = {
                "opp": lambda: opponents(mus),
                "starters": lambda: starters_by_roster(mus),
                "adds": lambda: league_adds((inp.waiver or {}).get("transactions"), (self.week or 1) - 1),
                "points": lambda: final_points(mus, self.games, self._team_of, self.now),
                "floor": lambda: ((board.get("waivers") or {}).get("derive_floor") or None),
                "stash": lambda: stash_usage_log((board.get("waivers") or {}).get("good_stashes"), ctx.cur,
                                                 self.sps, self.week),
            }
            for k, fn in parts.items():
                try:
                    v = fn()
                except Exception:  # noqa: BLE001  (the ledger never fails the build)
                    v = None
                if v:
                    self.league[k] = v
            self._trending = dict((getattr(inp, "signals", None) or {}).get("trending") or {})
        except Exception:  # noqa: BLE001
            self._trending = {}
        self.claims, self.results = [], {}
        if not owner_board:
            return
        try:      # the owner's plan's claims and, from Sleeper's transactions, how each run on them went
            self.claims = plan_claims(board)
            tx = (inp.waiver or {}).get("transactions") or []
            self.results = claim_results(tx, {c["id"] for c in self.claims} | {str(x) for x in prior_claims},
                                         self.owner_rid, (self.week or 1) - 1)
        except Exception:  # noqa: BLE001  (the ledger never fails the build)
            pass
        self.add_board(board)
        for pid in list(self.roster) + [str(p) for p in prior_ids]:
            self._row(pid)

    def by_name(self) -> dict:
        if self._by_name is None:
            self._by_name = {}
            for pid in self.values:
                sp = self.sps.get(pid) or {}
                pos = sp.get("position") or ("DEF" if str(pid).isalpha() else None)
                self._by_name.setdefault((self._name(pid, sp), pos), pid)
        return self._by_name

    def add_board(self, board: dict) -> None:
        """The free agents one team's board shows (any team's), with their rows, and that team's start/sit call
        and slot for each of its players (graded league-wide: season review item 8)."""
        rid = (board.get("team") or {}).get("roster_id")
        self._late_values()
        if not self.switch:        # the second build's collector has no owner board: the first board's (shared Ctx)
            self.switch = ((board.get("model") or {}).get("matrix") or {}).get("own_switch") or {}
        self.boards_n += 1
        for pid in plan_adds(board):
            self.plan_n[pid] = self.plan_n.get(pid, 0) + 1
        for k, v in faab_left(board).items():
            self.faab.setdefault(k, v)
        if rid is not None:
            d = board_derive(board)
            if d:
                self.derive_teams[str(rid)] = d
                self.drops.update(d.get("drops") or [])
        for p in board.get("players") or []:
            pid = str(p.get("id"))
            self._row(pid)
            if pid in self.rows and p.get("suggested") is not None and self.roster.get(pid) == rid:
                self.rows[pid].update(suggested=p["suggested"], slot=p.get("slot"))
            if pid in self.rows and p.get("pos") in ("K", "DEF"):
                wk = ros_weeks(p)
                if wk:
                    self.rows[pid]["ros_wk"] = wk
        for pid, where in shown_free_agents(board, self.by_name()).items():
            if pid in self.roster:
                continue
            seen = self.shown.setdefault(pid, [])
            seen += [w for w in where if w not in seen]
            self._row(pid)
        board_weights(self.__dict__.setdefault("weights", {}), board)

    def _late_values(self) -> None:
        """The second build only (owner_board=False): when the collector was made before the shared values existed,
        copy them (once) from the Ctx the first board was built on, so the other boards' free agents get rows. The
        owner's step always has its values at start and never reads them again."""
        if self._owner_board or self.values:
            return
        self.values = dict(getattr(self._ctx, "matrix_values", None) or {})
        self._by_name = None

    def _row(self, pid: str) -> None:
        if pid in self.rows:
            return
        m = self.values.get(pid)
        if not m:
            return
        sp = self.sps.get(pid) or {}
        pos = sp.get("position") or ("DEF" if str(pid).isalpha() else None)
        team = self._nflverse_team(sp.get("team") or (pid if pos == "DEF" else None))
        g = self.games.get(team)
        if not g or not g.get("kickoff"):
            return                                  # on bye or no game: nothing to grade
        ko = _ts(g["kickoff"])
        if ko <= self.now:
            return                                  # kicked off: point-in-time or nothing
        e = value_entry(m, name=self._name(pid, sp), pos=pos, team=team, opp=g.get("opp"),
                        kickoff_utc=_iso(ko), roster=self.roster.get(pid, FA), range_fn=self._range,
                        adjust_fn=self._adjust, switch=self.switch,
                        sleeper_fallback=(sleeper_store_line(self.store, pid, ko, self.scoring)
                                          if m.get("sleeper") is None else None))
        if e:
            self.rows[pid] = e

    def doc(self) -> dict:
        rows = {pid: (dict(r, plan_n=self.plan_n.get(pid, 0), plan_boards=self.boards_n) if r.get("roster") == FA
                      else r) for pid, r in self.rows.items()}
        out = {"season": self.season, "week": self.week, "generated_at": self.generated_at,
               "owner_roster_id": self.owner_rid, "rows": rows,
               "shown": {pid: w for pid, w in self.shown.items() if pid in self.rows}}
        league = dict(self.league)
        try:
            g = block_gains(self.drops, getattr(self, "_rosters", []), self.values, self._pos_of, self._slots)
            if g:
                league["gains"] = g
        except Exception:  # noqa: BLE001  (the ledger never fails the build)
            pass
        trend = {pid: trend_bucket(n) for pid in sorted(self.shown)
                 if (n := (getattr(self, "_trending", {}) or {}).get(pid))}
        if trend:
            league["trend"] = trend
        if self.faab or self.derive_teams or self.claims or self.results or league:
            out["derive"] = {"faab": dict(sorted(self.faab.items())), "stake_keys": list(STAKE_KEYS),
                             "teams": dict(sorted(self.derive_teams.items())), "claims": self.claims,
                             "results": self.results, **league}
        return out

    def _pos_of(self, pid: str):
        sp = self.sps.get(pid) or {}
        return sp.get("position") or ("DEF" if str(pid).isalpha() else None)

    def _team_of(self, pid: str):
        sp = self.sps.get(pid) or {}
        return self._nflverse_team(sp.get("team") or (pid if str(pid).isalpha() else None))

    def write(self, path: Path) -> None:
        doc = self.doc()
        if getattr(self, "weights", None):
            doc["weights"] = self.weights           # team_weight's per-team tables (board_weights)
        Path(path).write_text(json.dumps(doc, separators=(",", ":")))


def board_weights(book: dict, board: dict) -> None:
    """Per-team weight logging (owner, 23 Dec 2026: "Flat now, log per-team"; reports/redo_r5_team_weight.md section 4):
    book[roster id] = team_weight.ledger_entry(board): the "team" table (week_table) and the top add and drop under
    "today", "flat" and "team" (plan_alt), so 2027 grades the per-team weight on the real planner. Ledger only (the
    wide doc's "weights"); a failure logs nothing and never costs the rows."""
    rid = (board.get("team") or {}).get("roster_id")
    if rid is None:
        return
    try:
        import team_weight
        e = team_weight.ledger_entry(board)
    except Exception as ex:  # noqa: BLE001
        print(f"team weight logging skipped for {rid}: {type(ex).__name__}: {ex}")
        return
    if e:
        book[str(rid)] = e


def prior_ids(ledger_dir, season: int, week: int) -> list[str]:
    """Players this week's ledger already holds in its wide section (they keep their last pre-kickoff version)."""
    if not ledger_dir:
        return []
    import ledger
    try:
        rec = ledger.load(Path(ledger_dir), season, week) or {}
    except (OSError, ValueError):
        return []
    return list((rec.get("league") or {}).keys())


def prior_claims(ledger_dir, season: int, week: int) -> list[str]:
    """Players the owner's plan claimed in this week's and last week's ledgers ("derive" claims), so the runs on them
    are still read after the plan moves on."""
    if not ledger_dir:
        return []
    import ledger
    out = set()
    for w in (week - 1, week):
        try:
            rec = ledger.load(Path(ledger_dir), season, w) or {}
        except (OSError, ValueError):
            continue
        for _, claims in (rec.get("derive") or {}).get("claims") or []:
            out |= {str(c.get("id")) for c in claims or [] if c.get("id") is not None}
    return sorted(out)


def pregame_store(season: int, week: int) -> dict:
    """The cache of Sleeper's lines as served before each kickoff (actuals.PREGAME_FILE), or {}."""
    try:
        import actuals
        from sources import CACHE
        p = CACHE / actuals.PREGAME_FILE.format(season=season, week=week)
        return json.loads(p.read_text()) if p.exists() else {}
    except Exception:  # noqa: BLE001
        return {}
