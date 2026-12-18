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
          sleeper_pos: dict | None = None) -> dict:
    """The usage block. rz: {"gsis|week": red-zone touches}; pbp_weeks: {(team, week)} whose play-by-play is
    out (a game outside it has rz None, a game inside with no touch of his counts 0); to_sleeper: gsis -> Sleeper id;
    status_of(sleeper id) -> Sleeper's status string; points(row, scoring, pos) the league scoring."""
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
        if wl in mine and (mean_sn([wl]) is None or mean_sn([wl]) > 0 or _n(mine[wl].get("targets")) + _n(mine[wl].get("carries")) > 0):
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
    for team, by_pos in out.items():
        for pos, rows in by_pos.items():
            rows.sort(key=lambda p: (-(p["sn4"] if p["sn4"] is not None else -1), -p["tg4"], -p["ca4"], str(p["id"])))
            del rows[MAX_PER_POS:]
    last_games = {t: {"w": max(g), "opp": opp_of.get((t, max(g)))} for t, g in team_games.items() if g and t in out}
    return {"season": season, "through_week": through, "teams": {t: out[t] for t in sorted(out)},
            "last_games": {t: last_games[t] for t in sorted(last_games)}}


def _cat(status):
    import status as AV
    return AV.category(status)


def from_inputs(inp) -> dict | None:
    """The block for a build's Inputs (None without the matrix: the page says so)."""
    U = getattr(inp, "matrix", None)
    if U is None:
        return None
    pbp = (U.pbp.get(inp.season) or {})
    sp = inp.sleeper_players or {}
    team_weeks = [r for r in inp.team_weeks if (r.get("season_type") or "REG") == "REG"]
    pbp_weeks = {(r["team"], int(r["week"])) for r in team_weeks
                 if f"{r['team']}|{r['week']}" in (pbp.get("proe") or {}) or f"{r['team']}|{r['week']}" in (pbp.get("team_rz") or {})}
    return build(inp.season, inp.player_weeks, inp.team_weeks, inp.snaps or [], U.scoring, rz=pbp.get("rz") or {},
                 pbp_weeks=pbp_weeks, to_sleeper=U.to_sleeper,
                 status_of=lambda sid: (sp.get(sid) or {}).get("injury_status"))


def write(inp, path) -> str | None:
    """Build, publish (display.page_board: team codes as the page shows them) and write data/usage.json.
    Never raises: returns a warning text, or None."""
    import json
    try:
        block = from_inputs(inp)
        if block is None:
            return "Team usage unavailable (no game history loaded)"
        from display import page_board
        path.write_text(json.dumps(page_board(block), separators=(",", ":")))
    except Exception as e:  # noqa: BLE001
        return f"Team usage unavailable ({type(e).__name__})"
    return None
