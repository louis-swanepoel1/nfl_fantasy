"""League-wide QB-change alert (standard library only).

Whenever a team's expected starting QB this week isn't the man who started its last game,
the board says so: board.qb_changes, one row per team, with who's in and out, what the
board based it on, and the players it touches on my roster and on waivers. A change moves
every receiver on that team at once (own_model's QB-specific volume and catch rate, the
QB-downgrade layer, the "held, don't drop" rule), so it's worth a look before any lock or bid.

The expected starter is qb_context.QBContext.expected_starter: the nflverse depth chart
dated before kickoff, skipping anyone ruled out (Out, Doubtful, IR, PUP, suspended) by the
nflverse report or, on live boards, by Sleeper's current status (qb_context.apply_live).
Sleeper's own depth chart is shown beside it: when its QB1 isn't our expected starter the
row says "check news" (Sleeper's chart moves first on a benching, but also lists a starter
who's only questionable lower, so it doesn't decide).

    qb_changes.rows(qbc, ...)      # pure: rows from qb_context.qb_context's team weeks
"""
from __future__ import annotations

SKILL = ("RB", "WR", "TE")
MINE = ("QB",) + SKILL   # my QB losing or gaining the job is affected too
MAX_FA = 4


def sleeper_qb1(sleeper_players: dict, nfl_team) -> dict[str, str]:
    """{nflverse team: name of Sleeper's depth-chart QB1}."""
    best = {}
    for sp in (sleeper_players or {}).values():
        if sp.get("position") != "QB" or not sp.get("team") or sp.get("depth_chart_order") is None:
            continue
        t = nfl_team(sp["team"])
        o = sp["depth_chart_order"]
        if t not in best or o < best[t][0]:
            best[t] = (o, sp.get("full_name") or f"{sp.get('first_name', '')} {sp.get('last_name', '')}".strip())
    return {t: v[1] for t, v in best.items()}


def rows(qbc: dict, my_players: list[dict], free_agents: list[dict], *, sleeper_qb1: dict | None = None,
         live_changes: dict | None = None, kickoffs: dict | None = None, now_iso: str | None = None) -> list[dict]:
    """One row per team whose expected starter changed, or whose Sleeper depth chart disagrees.

    qbc: {team: qb_context team_week} ("starter", "prev_starter", "source", "starts_last6",
         "quality_delta"); my_players: board players ({"id", "name", "pos", "team"});
    free_agents: [{"player_id", "name", "pos", "team", "ros"}] (waivers' pool);
    sleeper_qb1: {team: name}; live_changes: {team: [{"name", "sleeper", "report"}]}, the QB
    statuses Sleeper made more serious than the report (qb_context.apply_live);
    kickoffs: {team: ISO UTC kickoff}."""
    from sources import norm_name
    out = []
    for team, q in sorted((qbc or {}).items()):
        new, old = q.get("starter"), q.get("prev_starter")
        sl = (sleeper_qb1 or {}).get(team)
        changed = bool(new and old and new != old)
        disagree = bool(sl and new and norm_name(sl) != norm_name(new))   # "Jr."/"Sr." aren't news
        if not changed and not disagree:
            continue
        starts = q.get("starts_last6") or 0
        kind = ("first start" if starts == 0 else "back as starter") if changed else "check news"
        src = q.get("source") or "none"
        why = {"depth chart": "nflverse depth chart", "injury report": f"{old} ruled out (injury report)",
               "last game": "last game's starter"}.get(src, src)
        # Sleeper ruled out last game's starter before the report did: say so (a backup's status
        # changing isn't why the starter changed).
        for c in (live_changes or {}).get(team) or []:
            if old and norm_name(c.get("name") or "") == norm_name(old):
                why = f"{c['name']} {c['sleeper']} on Sleeper" + (f" (report: {c['report']})" if c.get("report")
                                                                  else " (not on the report yet)")
        ko = (kickoffs or {}).get(team)
        mine = [{"player_id": p["id"], "name": p["name"], "pos": p["pos"]}
                for p in my_players if p.get("team") == team and p.get("pos") in MINE]
        fas = sorted((f for f in free_agents or [] if f.get("team") == team and f.get("pos") in SKILL),
                     key=lambda f: -(f.get("ros") or 0.0))[:MAX_FA]
        qd = q.get("quality_delta")
        text = (f"{team}: {new} starts for {old}" if changed else
                f"{team}: Sleeper's depth chart has {sl} first, we expect {new}")
        if changed and starts == 0:
            text += " (his first start for them in six games)"
        out.append({
            "team": team, "old": old, "new": new, "kind": kind, "source": why, "sleeper_qb1": sl,
            "quality_delta": qd, "kickoff_utc": ko, "played": bool(ko and now_iso and ko <= now_iso),
            "mine": mine, "free_agents": [{k: f.get(k) for k in ("player_id", "name", "pos", "ros")} for f in fas],
            "text": text,
        })
    # Changes before disagreements; my players' teams first.
    out.sort(key=lambda r: (r["kind"] == "check news", r["played"], not r["mine"], r["team"]))
    return out
