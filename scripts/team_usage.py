"""Team usage: for every team, its RB, WR and TE ranked by role over the last 4 team games (owner,
16 Dec 2026), so one man can be read against his position mates (standard library only).

Built once per build from data already loaded (nflverse weekly stats, snap counts, team totals, the
play-by-play red-zone counts, the league's scoring), written once as the shared file data/usage.json
(about 100 KB; 12 copies in the boards would be 12 times that), and read by the page for any team's
board. Display only: no model reads it.

Per player (keys short, the page spells them out):
  id sleeper id (the page marks mine / a free agent from the board's rosters)   n name
  g4   his games among the team's last 4 played games
  sn4  snap share, mean over those games he played (None: no snap row)   rt4 routes: None until
       nflverse publishes 2026 participation (route_share.available(); nothing is fetched here)
  tg4 targets, ts4 his share of the team's targets over the 4 team games, rc4 receptions,
  ca4 carries, cs4 his share of the team's carries, rz4 red-zone touches (targets + carries inside
  the 20, play-by-play; None while that play-by-play isn't out), pp4 league-scoring points a game
  l    his team's LAST played game alone (owner, 18 Dec 2026: "who got the most targets in the lac vs sf
       game"): {sn, tg, ts, rc, ca, cs, rz, pp}, the same measures of that one game (shares of that game's
       team totals); absent when he didn't play in it ("—", never his previous game)
  top-level last_games {team: {w: week, opp: opponent}} names that game for the page.
       Each team's own latest FINISHED game (owner, 26 Dec 2026: "The last game of each team should show
       even if it is different games"; gameclock's confirmed final): nflverse's line when it has the
       game, else Sleeper's stat lines for that week (sleeper_last): targets, carries, receptions, snap
       share (off_snp / tm_off_snp; None until Sleeper fills snaps), league-scoring points
       (actuals.score), rz None (no play-by-play). A player only Sleeper knows (no usage row) is added
       when he had a target, carry or snap in it. The 4-game window and season stay nflverse-only.
  sn, ts, pp   the same snap share, target share (his season targets over the team's, every team
  game) and points a game over the season; st his Sleeper status (Q, D, O, IR, NA) when listed.
Point-in-time: only team games with published stat lines count; a missed game is not a game."""
from __future__ import annotations

import re
from collections import defaultdict

WINDOW = 4
MAX_PER_POS = 6
POSITIONS = ("RB", "WR", "TE")
ST_CODES = {"questionable": "Q", "doubtful": "D", "out_this_week": "O", "long_term": "IR", "not_with_team": "NA"}


def _n(v) -> float:
    try:
        return float(v) if v not in (None, "", "NA") else 0.0
    except (TypeError, ValueError):
        return 0.0


def _norm(name) -> str:
    s = re.sub(r"[^a-z ]", "", (name or "").lower())
    return re.sub(r"\b(jr|sr|ii|iii|iv|v)\b", "", s).strip()


def _r(x, k=3):
    return None if x is None else round(x, k)


def _regular(rows):
    return [r for r in rows if (r.get("season_type") or "REG") == "REG"]


def build(season: int, player_weeks: list, team_weeks: list, snaps: list, scoring: dict, rz: dict | None = None,
          pbp_weeks: set | None = None, to_sleeper: dict | None = None, status_of=None, points=None,
          sleeper_pos: dict | None = None, finished: dict | None = None, sleeper_rows: dict | None = None,
          sleeper_points=None) -> dict:
    """The usage block. rz: {"gsis|week": red-zone touches}; pbp_weeks: {(team, week)} whose play-by-play is
    out (a game outside it has rz None, a game inside with no touch of his counts 0); to_sleeper: gsis -> Sleeper id;
    status_of(sleeper id) -> Sleeper's status string; points(row, scoring, pos) the league scoring.
    finished: {team: {"w", "opp"}} its latest finished game (finished_games); sleeper_rows: {week: [Sleeper
    stat rows as served, with team and player]}; sleeper_points(stats, scoring) scores them (actuals.score)."""
    if points is None:
        import model
        points = model.total_points
    to_sleeper = to_sleeper or {}
    team_games = defaultdict(dict)                  # team -> week -> team totals
    for r in _regular(team_weeks):
        team_games[r["team"]][int(r["week"])] = {"tgt": _n(r.get("targets")), "car": _n(r.get("carries"))}
    snap = {}
    for r in snaps:
        snap[(_norm(r.get("player")), r.get("team"), int(r["week"]))] = _n(r.get("offense_pct"))
    by_player = defaultdict(dict)                   # gsis -> week -> row
    for r in _regular(player_weeks):
        if r.get("position") in POSITIONS:
            by_player[r["player_id"]][int(r["week"])] = r
    opp_of = {}                                     # (team, week) -> opponent code
    for r in _regular(player_weeks):
        if r.get("opponent_team"):
            opp_of[(r["team"], int(r["week"]))] = r["opponent_team"]
    through = max((w for g in team_games.values() for w in g), default=0)
    sl = sleeper_last(team_games, finished or {}, sleeper_rows or {})
    if sl and sleeper_points is None:
        import actuals
        sleeper_points = actuals.score
    out = {}
    for gsis, weeks in by_player.items():
        last = weeks[max(weeks)]
        team = last["team"]
        tg_all = team_games.get(team) or {}
        window = sorted(tg_all)[-WINDOW:]
        mine = {w: r for w, r in weeks.items() if r["team"] == team and w in tg_all}
        w4 = [w for w in window if w in mine]
        if not w4:
            continue
        pos = last["position"]
        name = last.get("player_display_name") or ""

        def mean_sn(ws):
            v = [snap[(_norm(name), team, w)] for w in ws if (_norm(name), team, w) in snap]
            return sum(v) / len(v) if v else None

        sn4 = mean_sn(w4)
        tg4 = sum(_n(mine[w].get("targets")) for w in w4)
        ca4 = sum(_n(mine[w].get("carries")) for w in w4)
        if (sn4 is not None and sn4 <= 0) or (sn4 is None and tg4 + ca4 <= 0):
            continue                                # no snaps in the window
        team_t4 = sum(tg_all[w]["tgt"] for w in window)
        team_c4 = sum(tg_all[w]["car"] for w in window)
        rz4 = None
        if rz is not None:
            got = [rz.get(f"{gsis}|{w}") for w in w4]
            known = [0 if g is None and pbp_weeks is not None and (team, w) in pbp_weeks else g for w, g in zip(w4, got)]
            vals = [k for k in known if k is not None]
            rz4 = sum(vals) if vals else None
        pts = [points(mine[w], scoring, pos) for w in w4]
        wl = max(tg_all)                            # the team's last game with published stats
        one = None
        if team in sl:                              # its latest finished game is only in Sleeper's lines
            one = _sleeper_one(sl[team], to_sleeper.get(gsis), scoring, sleeper_points)
        elif wl in mine and (mean_sn([wl]) is None or mean_sn([wl]) > 0 or _n(mine[wl].get("targets")) + _n(mine[wl].get("carries")) > 0):
            m1, g1 = mine[wl], tg_all[wl]
            rz1 = rz.get(f"{gsis}|{wl}") if rz is not None else None
            if rz1 is None and rz is not None and pbp_weeks is not None and (team, wl) in pbp_weeks:
                rz1 = 0
            t1, c1 = _n(m1.get("targets")), _n(m1.get("carries"))
            one = {"sn": _r(mean_sn([wl])), "tg": int(t1), "ts": _r(t1 / g1["tgt"]) if g1["tgt"] else None,
                   "rc": int(_n(m1.get("receptions"))), "ca": int(c1), "cs": _r(c1 / g1["car"]) if g1["car"] else None,
                   "rz": rz1, "pp": _r(points(m1, scoring, pos), 1)}
        s_all = sorted(mine)
        team_t_s = sum(g["tgt"] for g in tg_all.values())
        sid = to_sleeper.get(gsis)
        code = ST_CODES.get(_cat(status_of(sid))) if (status_of and sid) else None
        row = {"id": sid or gsis, "n": name, "g4": len(w4), "sn4": _r(sn4), "rt4": None, "tg4": int(tg4),
               "ts4": _r(tg4 / team_t4) if team_t4 else None, "rc4": int(sum(_n(mine[w].get("receptions")) for w in w4)),
               "ca4": int(ca4), "cs4": _r(ca4 / team_c4) if team_c4 else None, "rz4": rz4,
               "pp4": _r(sum(pts) / len(pts), 1), "sn": _r(mean_sn(s_all)),
               "ts": _r(sum(_n(mine[w].get("targets")) for w in s_all) / team_t_s) if team_t_s else None,
               "pp": _r(sum(points(mine[w], scoring, pos) for w in s_all) / len(s_all), 1), "st": code}
        if one is not None:
            row["l"] = one
        out.setdefault(team, {}).setdefault(pos, []).append(row)
    known = {t: {str(r["id"]) for rows in by_pos.values() for r in rows}            # by id, and by name and
             | {(_norm(r["n"]), pos) for pos, rows in by_pos.items() for r in rows}   # position where ids don't map
             for t, by_pos in out.items()}
    for team, by_pos in out.items():
        for pos, rows in by_pos.items():
            rows.sort(key=lambda p: (-(p["sn4"] if p["sn4"] is not None else -1), -p["tg4"], -p["ca4"], str(p["id"])))
            del rows[MAX_PER_POS:]
    for team, g in sl.items():                      # in that game, but no usage row: Sleeper's line alone
        if team not in out:
            continue
        for sid, line in sorted(g["lines"].items()):
            pos = line["pos"]
            if sid in known[team] or (_norm(line["name"]), pos) in known[team] or pos not in POSITIONS:
                continue
            one = _sleeper_one(g, sid, scoring, sleeper_points)
            st_ = line["stats"]
            if one is None or not (_n(st_.get("rec_tgt")) + _n(st_.get("rush_att")) + _n(st_.get("off_snp")) > 0):
                continue
            code = ST_CODES.get(_cat(status_of(sid))) if status_of else None
            out[team].setdefault(pos, []).append(
                {"id": sid, "n": line["name"], "g4": 0, "sn4": None, "rt4": None, "tg4": 0, "ts4": None, "rc4": 0,
                 "ca4": 0, "cs4": None, "rz4": None, "pp4": None, "sn": None, "ts": None, "pp": None, "st": code, "l": one})
    last_games = {t: {"w": max(g), "opp": opp_of.get((t, max(g)))} for t, g in team_games.items() if g and t in out}
    last_games.update({t: {"w": g["w"], "opp": g["opp"]} for t, g in sl.items() if t in out})
    return {"season": season, "through_week": through, "teams": {t: out[t] for t in sorted(out)},
            "last_games": {t: last_games[t] for t in sorted(last_games)}}


def finished_games(schedule, season, now) -> dict:
    """{team: {"w", "opp"}}: each team's latest regular-season game that is final (gameclock.state with
    its confirmation: Sleeper "complete" or an nflverse result; the clock alone when no feed speaks)."""
    import gameclock
    from sources import kickoff_utc
    out = {}
    for g in schedule or []:
        if str(g.get("season")) != str(season) or (g.get("game_type") or "REG") != "REG":
            continue
        try:
            ko = kickoff_utc(g)
        except (KeyError, TypeError, ValueError):
            continue
        if gameclock.state(ko, now, gameclock.confirmed_of(g)) != gameclock.FINAL:
            continue
        w, home, away = int(g["week"]), g.get("home_team"), g.get("away_team")
        for t, o in ((home, away), (away, home)):
            if t and w > (out.get(t) or {}).get("w", 0):
                out[t] = {"w": w, "opp": o}
    return out


def sleeper_last(team_games: dict, finished: dict, sleeper_rows: dict) -> dict:
    """{team: {"w", "opp", "lines": {sid: {"stats", "name", "pos"}}, "tgt", "car"}} for each team whose
    latest finished game is later than nflverse's last and has Sleeper stat lines for that team (someone
    played: gp or off_snp, actuals.played). Team totals are the sums over all its lines that week."""
    from sources import nflverse_team
    import actuals
    out = {}
    for team, f in finished.items():
        w = f.get("w")
        if not w or w <= max(team_games.get(team) or [0]) or w not in sleeper_rows:
            continue
        lines = {}
        for r in sleeper_rows.get(w) or []:
            if not isinstance(r, dict) or nflverse_team(r.get("team")) != team or not r.get("player_id"):
                continue
            p = r.get("player") or {}
            name = " ".join(x for x in (p.get("first_name"), p.get("last_name")) if x)
            lines[str(r["player_id"])] = {"stats": r.get("stats") or {}, "name": name, "pos": p.get("position")}
        tot = [x["stats"] for x in lines.values() if x["pos"] == "TEAM"]     # Sleeper's team line, when served
        men = [x["stats"] for x in lines.values() if x["pos"] not in ("TEAM", "DEF")]
        if not any(actuals.played(x) for x in men):
            continue
        out[team] = {"w": w, "opp": f.get("opp"), "lines": lines,
                     "tgt": _n(tot[0].get("rec_tgt")) if tot and tot[0].get("rec_tgt") else sum(_n(x.get("rec_tgt")) for x in men),
                     "car": _n(tot[0].get("rush_att")) if tot and tot[0].get("rush_att") else sum(_n(x.get("rush_att")) for x in men)}
    return out


def _sleeper_one(g: dict, sid, scoring: dict, sleeper_points) -> dict | None:
    """One player's `l` from Sleeper's line for that game; None when he has no line or didn't play."""
    import actuals
    line = g["lines"].get(str(sid)) if sid else None
    if line is None:
        return None
    s = line["stats"]
    t1, c1 = _n(s.get("rec_tgt")), _n(s.get("rush_att"))
    if not (actuals.played(s) or t1 + c1 > 0):
        return None
    snp, tm = _n(s.get("off_snp")), _n(s.get("tm_off_snp"))
    return {"sn": _r(snp / tm) if snp and tm else None, "tg": int(t1), "ts": _r(t1 / g["tgt"]) if g["tgt"] else None,
            "rc": int(_n(s.get("rec"))), "ca": int(c1), "cs": _r(c1 / g["car"]) if g["car"] else None,
            "rz": None, "pp": _r(sleeper_points(s, scoring), 1)}


def _cat(status):
    import status as AV
    return AV.category(status)


def sleeper_weeks(inp) -> list:
    """The weeks whose Sleeper stat lines the last game needs: some team's latest finished game that
    nflverse's team totals don't have yet."""
    from datetime import datetime, timezone
    have = {(r["team"], int(r["week"])) for r in inp.team_weeks if (r.get("season_type") or "REG") == "REG"}
    fin = finished_games(inp.schedule, inp.season, inp.now or datetime.now(timezone.utc))
    return sorted({f["w"] for t, f in fin.items() if (t, f["w"]) not in have})


def from_inputs(inp, sleeper_rows: dict | None = None) -> dict | None:
    """The block for a build's Inputs (None without the matrix: the page says so). sleeper_rows:
    {week: Sleeper stat rows} for sleeper_weeks (the last game of a team nflverse hasn't published)."""
    U = getattr(inp, "matrix", None)
    if U is None:
        return None
    from datetime import datetime, timezone
    pbp = (U.pbp.get(inp.season) or {})
    sp = inp.sleeper_players or {}
    team_weeks = [r for r in inp.team_weeks if (r.get("season_type") or "REG") == "REG"]
    pbp_weeks = {(r["team"], int(r["week"])) for r in team_weeks
                 if f"{r['team']}|{r['week']}" in (pbp.get("proe") or {}) or f"{r['team']}|{r['week']}" in (pbp.get("team_rz") or {})}
    return build(inp.season, inp.player_weeks, inp.team_weeks, inp.snaps or [], U.scoring, rz=pbp.get("rz") or {},
                 pbp_weeks=pbp_weeks, to_sleeper=U.to_sleeper,
                 status_of=lambda sid: (sp.get(sid) or {}).get("injury_status"),
                 finished=finished_games(inp.schedule, inp.season, inp.now or datetime.now(timezone.utc)),
                 sleeper_rows=sleeper_rows or {})


def write(inp, path, fetch_rows=None) -> str | None:
    """Build, publish (display.page_board: team codes as the page shows them) and write data/usage.json.
    fetch_rows(week) -> Sleeper's stat rows for that week (build_board passes the cached stats call);
    a failed fetch warns and leaves that team on nflverse's last game. Never raises: returns a warning
    text, or None."""
    import json
    rows, warn = {}, None
    if fetch_rows is not None:
        try:
            for w in sleeper_weeks(inp):
                rows[w] = fetch_rows(w)
        except Exception as e:  # noqa: BLE001  (the last game stays nflverse's)
            rows, warn = {}, f"Team usage: Sleeper's latest stat lines unavailable ({type(e).__name__})"
    try:
        block = from_inputs(inp, rows)
        if block is None:
            return "Team usage unavailable (no game history loaded)"
        from display import page_board
        path.write_text(json.dumps(page_board(block), separators=(",", ":")))
    except Exception as e:  # noqa: BLE001
        return f"Team usage unavailable ({type(e).__name__})"
    return warn
