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
  passed over because they are ruled out (team_week "skipped"), and last game's starter when he
  is listed Out or Doubtful himself (team_week "listed": the report, or Sleeper when it moved
  first); otherwise the depth chart. Plus the new man's starts in the team's last six games, and
  "Sleeper lists X first/next" when the first QB on Sleeper's chart who isn't ruled out is another man.
- a CHECK (kind "check news"): the same starter as last game, but Sleeper's depth chart lists a
  different QB first who is not ruled out. It reads "Sleeper lists X first; we expect Y", never
  old -> new. Sleeper's chart moves first on a benching, but it also keeps an injured starter on
  top: a QB1 who is himself ruled out (status.py) is no disagreement and raises no row.
No row carries the same man as "old" and "new". Two QBs on a team with one surname are named in
full (suggestions.short_names, the one short-name helper).

    qb_changes.rows(qbc, ...)      # pure: rows from qb_context.qb_context's team weeks
"""
from __future__ import annotations

import status as AV
from suggestions import short_names

SKILL = ("RB", "WR", "TE")
MINE = ("QB",) + SKILL   # my QB losing or gaining the job is affected too
MAX_FA = 4


class SleeperQB1(dict):
    """sleeper_qb1's answer: {team: QB1's name} as before, plus `.order`, {team: the QBs on Sleeper's
    chart in order, without those Sleeper has ruled out itself}, for "Sleeper lists X next"."""
    order: dict = {}


def sleeper_qb1(sleeper_players: dict, nfl_team) -> dict[str, str]:
    """{nflverse team: name of Sleeper's depth-chart QB1}, for the teams whose QB1 Sleeper has
    not ruled out itself (status.player_out_now: Out, IR, PUP, suspended, not with the team).
    An injured starter left on top of the chart is not an opinion about who starts."""
    chart: dict[str, list] = {}
    for sp in (sleeper_players or {}).values():
        if sp.get("position") != "QB" or not sp.get("team") or sp.get("depth_chart_order") is None:
            continue
        name = sp.get("full_name") or f"{sp.get('first_name', '')} {sp.get('last_name', '')}".strip()
        chart.setdefault(nfl_team(sp["team"]), []).append((sp["depth_chart_order"], name, AV.player_out_now(sp)))
    out = SleeperQB1()
    out.order = {}
    for t, qbs in chart.items():
        qbs.sort(key=lambda x: x[0])     # stable: the first seen wins a tie, as before
        if not qbs[0][2]:
            out[t] = qbs[0][1]
        out.order[t] = [name for _, name, gone in qbs if not gone]
    return out


def _starts(n: int) -> str:
    return f"{n} start{'' if n == 1 else 's'} in last 6"


def rows(qbc: dict, my_players: list[dict], free_agents: list[dict], *, sleeper_qb1: dict | None = None,
         live_changes: dict | None = None, kickoffs: dict | None = None, now_iso: str | None = None) -> list[dict]:
    """One row per team whose expected starter changed, or whose Sleeper depth chart disagrees.

    qbc: {team: qb_context team_week} ("starter", "prev_starter", "source", "starts_last6",
         "quality_delta", "skipped": the QBs passed over as ruled out, [{"name", "status"}],
         "listed": the team's QBs with a listing this week, same shape);
    my_players: board players ({"id", "name", "pos", "team"});
    free_agents: [{"player_id", "name", "pos", "team", "ros"}] (waivers' pool);
    sleeper_qb1: {team: name} (sleeper_qb1(): with `.order`); live_changes: {team: [{"name", "sleeper", "report"}]}, the QB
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
        # Last game's starter is named as out only when he is listed Out or Doubtful himself, by the
        # report or by Sleeper (review, 2 Dec 2026: he was named only while Sleeper was ahead of the
        # report, so the line stopped naming him once the report confirmed it; and a Questionable
        # one was called out). qb_context's "listed" has his status whoever starts; a team week
        # without it (an older caller) reads Sleeper's live change.
        listed = {norm_name(x.get("name") or ""): x.get("status") for x in q.get("listed") or []}
        if changed and not any(same(g["name"], old) for g in gone):
            c = live.get(norm_name(old))
            st = listed.get(norm_name(old)) if "listed" in q else (c or {}).get("sleeper")
            if AV.expected_out(st):
                gone.insert(0, {"name": old, "status": st, "basis": "Sleeper" if c else "injury report",
                                "report": (c or {}).get("report")})
        ruled_out = {norm_name(g["name"] or "") for g in gone if g["status"] is None or AV.is_out_now(g["status"])}
        ruled_out |= {n for n, st in listed.items() if AV.is_out_now(st)}   # by the report alone, too

        # Sleeper's QB1: a disagreement only when he isn't ours and isn't ruled out.
        sl = (sleeper_qb1 or {}).get(team)
        disagree = bool(sl and not same(sl, new) and norm_name(sl) not in ruled_out)
        # With its QB1 ruled out, Sleeper's chart still has a next man. On a change he is worth a
        # note when he isn't ours (often last game's starter); it never makes a row by itself.
        nxt = next((n for n in (getattr(sleeper_qb1, "order", None) or {}).get(team) or []
                    if norm_name(n) not in ruled_out), None)
        nxt = nxt if changed and not disagree and nxt and not same(nxt, new) and not same(nxt, sl) else None
        if not changed and not disagree:
            continue
        short = short_names([new, old, sl, nxt] + [g["name"] for g in gone])   # two Allens: say which
        sl_status = (next((g["status"] for g in gone if same(g["name"], sl)), None) or listed.get(norm_name(sl))) if disagree else None
        sl_note = (f"Sleeper lists {short(sl)} first" + (f" ({sl_status})" if sl_status else "") if disagree else
                   f"Sleeper lists {short(nxt)} next" if nxt else None)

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
            "starts_last6": starts, "sleeper_qb1": sl, "sleeper_next": nxt,
            "quality_delta": q.get("quality_delta"), "kickoff_utc": ko, "played": bool(ko and now_iso and ko <= now_iso),
            "mine": mine, "free_agents": [{k: f.get(k) for k in ("player_id", "name", "pos", "ros")} for f in fas],
            "note": note, "text": text,
        })
    # Changes before disagreements; my players' teams first.
    out.sort(key=lambda r: (r["kind"] == "check news", r["played"], not r["mine"], r["team"]))
    return out
