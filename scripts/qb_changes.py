"""League-wide QB-change alert (standard library only).

Whenever a team's expected starting QB this week isn't the man who started its last game,
the board says so: board.qb_changes, one row per team, with who's in and out, what the
board based it on, and the players it touches on my roster and on waivers. A change moves
every receiver on that team at once (own_model's QB-specific volume and catch rate, the
QB-downgrade layer, the "held, don't drop" rule), so it's worth a look before any lock or bid.

The expected starter is qb_context.QBContext.expected_starter: the nflverse depth chart
dated before kickoff, skipping anyone ruled out (Out, Doubtful, IR, PUP, suspended) by the
nflverse report or, on live boards, by Sleeper's current status (qb_context.apply_live).

Two kinds of row, never mixed (owner, 1 Dec 2026: "QB changes showing a change from and to
the same player? Fix it"):
- a CHANGE (row["change"] True; kind "first start" or "back as starter"): the expected starter
  is not the last game's starter. It names who is in, who is out and why: the QBs qb_context
  passed over because they are ruled out (team_week "skipped"), or the depth chart when nobody
  was. Plus the new man's starts in the team's last six games.
- a CHECK (kind "check news"): the same starter as last game, but Sleeper's depth chart lists a
  different QB first who is not ruled out. It reads "Sleeper lists X first; we expect Y", never
  old -> new. Sleeper's chart moves first on a benching, but it also keeps an injured starter on
  top: a QB1 who is himself ruled out (status.py) is no disagreement and raises no row.
No row carries the same man as "old" and "new".

    qb_changes.rows(qbc, ...)      # pure: rows from qb_context.qb_context's team weeks
"""
from __future__ import annotations

import status as AV

SKILL = ("RB", "WR", "TE")
MINE = ("QB",) + SKILL   # my QB losing or gaining the job is affected too
MAX_FA = 4
SUFFIX = {"Jr.", "Jr", "Sr.", "Sr", "II", "III", "IV", "V"}


def short(name: str | None) -> str:
    """Last name for a one-line row ("Anthony Richardson Sr." -> "Richardson")."""
    parts = [x for x in str(name or "?").split() if x not in SUFFIX]
    return parts[-1] if parts else str(name or "?")


def sleeper_qb1(sleeper_players: dict, nfl_team) -> dict[str, str]:
    """{nflverse team: name of Sleeper's depth-chart QB1}, for the teams whose QB1 Sleeper has
    not ruled out itself (status.player_out_now: Out, IR, PUP, suspended, not with the team).
    An injured starter left on top of the chart is not an opinion about who starts."""
    best = {}
    for sp in (sleeper_players or {}).values():
        if sp.get("position") != "QB" or not sp.get("team") or sp.get("depth_chart_order") is None:
            continue
        t = nfl_team(sp["team"])
        o = sp["depth_chart_order"]
        if t not in best or o < best[t][0]:
            best[t] = (o, sp.get("full_name") or f"{sp.get('first_name', '')} {sp.get('last_name', '')}".strip(), sp)
    return {t: v[1] for t, v in best.items() if not AV.player_out_now(v[2])}


def _starts(n: int) -> str:
    return f"{n} start{'' if n == 1 else 's'} in last 6"


def rows(qbc: dict, my_players: list[dict], free_agents: list[dict], *, sleeper_qb1: dict | None = None,
         live_changes: dict | None = None, kickoffs: dict | None = None, now_iso: str | None = None) -> list[dict]:
    """One row per team whose expected starter changed, or whose Sleeper depth chart disagrees.

    qbc: {team: qb_context team_week} ("starter", "prev_starter", "source", "starts_last6",
         "quality_delta", "skipped": the QBs passed over as ruled out, [{"name", "status"}]);
    my_players: board players ({"id", "name", "pos", "team"});
    free_agents: [{"player_id", "name", "pos", "team", "ros"}] (waivers' pool);
    sleeper_qb1: {team: name}; live_changes: {team: [{"name", "sleeper", "report"}]}, the QB
    statuses Sleeper made more serious than the report (qb_context.apply_live);
    kickoffs: {team: ISO UTC kickoff}."""
    from sources import norm_name
    out = []
    for team, q in sorted((qbc or {}).items()):
        new, old = q.get("starter"), q.get("prev_starter")
        if not new:
            continue
        same = lambda a, b: bool(a and b and norm_name(a) == norm_name(b))   # noqa: E731  "Jr."/"Sr." aren't news
        changed = bool(old and not same(new, old))
        src = q.get("source") or "none"
        starts = int(q.get("starts_last6") or 0)
        live = {norm_name(c.get("name") or ""): c for c in (live_changes or {}).get(team) or []}

        # Who is out, and on what basis: the QBs qb_context passed over. A team week without the
        # list (an older caller) falls back to last game's starter when the report is the source.
        passed = q.get("skipped")
        if passed is None:
            passed = [{"name": old, "status": None}] if changed and src == "injury report" else []
        gone = []
        for x in passed:
            c = live.get(norm_name(x.get("name") or ""))
            gone.append({"name": x.get("name"), "status": (c or {}).get("sleeper") or x.get("status"),
                         "basis": "Sleeper" if c else "injury report", "report": (c or {}).get("report")})
        # Sleeper ruled out last game's starter before the report did, and the chart already has
        # the new man first: he is why the starter changed (a backup's status changing isn't).
        if changed and not any(same(g["name"], old) for g in gone) and norm_name(old) in live:
            c = live[norm_name(old)]
            gone.insert(0, {"name": c.get("name") or old, "status": c.get("sleeper"), "basis": "Sleeper",
                            "report": c.get("report")})
        ruled_out = {norm_name(g["name"] or "") for g in gone if g["status"] is None or AV.is_out_now(g["status"])}

        # Sleeper's QB1: a disagreement only when he isn't ours and isn't ruled out.
        sl = (sleeper_qb1 or {}).get(team)
        disagree = bool(sl and not same(sl, new) and norm_name(sl) not in ruled_out)
        if not changed and not disagree:
            continue
        sl_status = next((g["status"] for g in gone if same(g["name"], sl)), None) if disagree else None
        sl_note = f"Sleeper lists {short(sl)} first" + (f" ({sl_status})" if sl_status else "") if disagree else None

        # The long form of the basis (kept as "source") and the short one the page shows ("why").
        long_form = "; ".join(
            f"{g['name']} {g['status']} on Sleeper" + (f" (report: {g['report']})" if g["report"] else " (not on the report yet)")
            if g["basis"] == "Sleeper" else f"{g['name']} {g['status'] or 'ruled out'} (injury report)" for g in gone)
        source = long_form or {"depth chart": "nflverse depth chart", "last game": "last game's starter"}.get(src, src)
        why = [f"{short(g['name'])} {g['status'] or 'out'}" + (" (Sleeper)" if g["basis"] == "Sleeper" else "") for g in gone]
        if changed and not any(same(g["name"], old) for g in gone):
            # Last game's starter isn't the one ruled out: the chart decides (a benching, a return,
            # or the next man up behind an injured QB1).
            why.append(f"{short(new)} next on the depth chart" if why else "depth chart")
        why = ", ".join(why)

        if changed:
            kind = "first start" if starts == 0 else "back as starter"
            note = f"{why}; {_starts(starts)}" + (f"; {sl_note}" if sl_note else "")
            text = f"{team}: {short(new)} in for {short(old)}; {note}"
        else:
            kind = "check news"
            note = f"{sl_note}; we expect {short(new)} ({_starts(starts)})"
            text = f"{team}: {note}"
        ko = (kickoffs or {}).get(team)
        mine = [{"player_id": p["id"], "name": p["name"], "pos": p["pos"]}
                for p in my_players if p.get("team") == team and p.get("pos") in MINE]
        fas = sorted((f for f in free_agents or [] if f.get("team") == team and f.get("pos") in SKILL),
                     key=lambda f: -(f.get("ros") or 0.0))[:MAX_FA]
        out.append({
            "team": team, "change": changed, "old": old if changed else None, "new": new, "kind": kind,
            "source": source, "why": why, "out": [{k: g[k] for k in ("name", "status", "basis")} for g in gone],
            "starts_last6": starts, "sleeper_qb1": sl,
            "quality_delta": q.get("quality_delta"), "kickoff_utc": ko, "played": bool(ko and now_iso and ko <= now_iso),
            "mine": mine, "free_agents": [{k: f.get(k) for k in ("player_id", "name", "pos", "ros")} for f in fas],
            "note": note, "text": text,
        })
    # Changes before disagreements; my players' teams first.
    out.sort(key=lambda r: (r["kind"] == "check news", r["played"], not r["mine"], r["team"]))
    return out
