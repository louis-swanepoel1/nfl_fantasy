"""Could spike: free agents likely to jump in the coming week or weeks because of
last week's events (standard library only).

The owner asked for players who could have a big spike "because of most recent
gameweek relevant events". This list is display only: it ranks on the breakout
triggers studied in reports/own_model.md (Part B), each firing on what is known
before kickoff, and says which fired and why.

Triggers, with how often a player who fired went on to beat his prior level over
his next four games (reports/own_model.md, "Beats prior (next 4)"):

- Snap step-up: last healthy game's snap share 15+ points over his earlier games
  (RB 70%, WR 55%, TE 59%). The one signal our model doesn't already follow.
- Usage step-up: target share (WR/TE) or carry share (RB) of the last two games
  over the earlier ones by 7 / 12 points (RB 65%, WR 58%, TE 64%).
- Teammate out: a teammate with 15%+ of the targets (receivers) or 30%+ of the
  carries (backs) over the last four team games is listed Out, Doubtful, IR, PUP
  or suspended this week (new role after a change: RB 66%, WR 65%, TE 72%).
- New QB: his team starts a quarterback with no start for them in the last six
  games (a mild signal: the role mostly survives a QB change, reports/qb_change.md).
- Trending: 1,000+ Sleeper adds in the last 24 hours (the market noticed; no
  history to validate, so it only breaks ties and adds a reason).

    spikes.rank(cands)                       # pure: list of candidate dicts -> ranked rows
    spikes.candidate(...)                    # one candidate from waivers.build's data
"""
from __future__ import annotations

import math
from datetime import datetime

import gameclock as GC
import status as AV
from weekkeys import wk_items

SNAP_STEP = 0.15            # snap share points (own_model breakout trigger)
SHARE_STEP = {"WR": 0.07, "TE": 0.07, "RB": 0.12}   # target share (WR/TE) / carry share (RB)
MATE_SHARE = {"WR": 0.15, "TE": 0.15, "RB": 0.30}   # teammate's share that counts as a core role
TREND_MIN = 1000            # Sleeper adds in 24 hours
# Share who beat their prior level over the next 4 games (reports/own_model.md).
RATE = {
    "snap": {"RB": 0.70, "WR": 0.55, "TE": 0.59},
    "usage": {"RB": 0.65, "WR": 0.58, "TE": 0.64},
    "mate_out": {"RB": 0.66, "WR": 0.65, "TE": 0.72},
    "new_qb": {"RB": 0.50, "WR": 0.52, "TE": 0.50},
}
MAX_ROWS = 6
# A key teammate out (his share of the targets / carries over the last four team games)
# always surfaces up to KEY_PER_MATE free agents who gain, beyond MAX_ROWS (at most
# MAX_KEY_ROWS more, the biggest roles out first). A WR1 out moves +28% targets to the WR2 and +15% to the TE1
# (reports/own_model.md), but who is "WR2" among free agents isn't clear, so it is the ones
# our projection this week rates best.
KEY_SHARE = {"WR": 0.20, "TE": 0.20, "RB": 0.40}
KEY_PER_MATE = 3
MAX_KEY_ROWS = 12


THIS_WEEK_CODES = ("mate_out", "new_qb")   # triggers about this week's game (a teammate out for it, a new QB starting it)


def _ko(v) -> datetime | None:
    """A kickoff given as a UTC datetime or an ISO string ("...Z"); None for anything else."""
    if isinstance(v, datetime):
        return v
    if isinstance(v, str) and v:
        try:
            return datetime.fromisoformat(v.replace("Z", "+00:00"))
        except ValueError:
            return None
    return None


def clock(c: dict, now: datetime | None) -> dict:
    """What the clock says about this week's game for one candidate (week timing audit D7):
      played   his game has kicked off (live or final); None when `now` isn't known; False on a bye
      over     his game is final (gameclock.game_over); False when unknown
    now is passed in, never read from the wall clock."""
    ko = _ko(c.get("kickoff_utc"))
    if now is None:
        return {"played": None, "over": False}
    return {"played": GC.kicked_off(ko, now), "over": GC.game_over(ko, now)}


def _from_week(c: dict, played: bool | None) -> tuple[int | None, float | None]:
    """(value_from_week, value_from): this week and this week's number while his game is still to
    come (or unknown); after it kicks off, the first later week with a number in his weekly values."""
    wk = c.get("week")
    if not played:
        return (wk, c.get("this_week")) if wk is not None else (None, c.get("this_week"))
    nxt = next(((w, v) for w, v in wk_items(c.get("weekly") or {}) if wk is not None and w > wk and v is not None), None)
    return (nxt[0], round(nxt[1], 1)) if nxt else (None, None)


def _healthy(games: list[dict]) -> list[dict]:
    return [g for g in games or [] if g.get("played") and g.get("healthy", True)]


def _mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def triggers(c: dict) -> list[dict]:
    """The triggers that fire for one candidate, strongest first.

    c: {"pos", "games": [{"played", "healthy", "snap", "share", "carry_share"}] most recent
    first, "mates_out": [{"name", "share"}], "new_qb": "Name" | None, "trending": int | None}."""
    pos = c.get("pos")
    if pos not in ("RB", "WR", "TE"):
        return []
    out = []
    over = bool(c.get("game_over"))       # set by rank() from the clock: this week's game is final
    hg = _healthy(c.get("games"))
    # Snap step-up: last healthy game vs the up-to-three healthy games before it.
    if len(hg) >= 2 and hg[0].get("snap") is not None:
        prior = _mean([g.get("snap") for g in hg[1:4]])
        if prior is not None and hg[0]["snap"] - prior >= SNAP_STEP:
            out.append({"code": "snap", "rate": RATE["snap"][pos],
                        "text": f"Snap share {hg[0]['snap']:.0%} last game, up from {prior:.0%}"})
    # Usage step-up: last two healthy games vs the earlier ones in the window.
    key = "carry_share" if pos == "RB" else "share"
    if len(hg) >= 3:
        recent, earlier = _mean([g.get(key) for g in hg[:2]]), _mean([g.get(key) for g in hg[2:6]])
        if recent is not None and earlier is not None and recent - earlier >= SHARE_STEP[pos]:
            what = "carries" if pos == "RB" else "targets"
            out.append({"code": "usage", "rate": RATE["usage"][pos],
                        "text": f"{recent:.0%} of the {what} in his last two games, up from {earlier:.0%}"})
    mates = [m for m in c.get("mates_out") or [] if (m.get("share") or 0) >= MATE_SHARE[pos]]
    if mates and not over:
        m = max(mates, key=lambda x: x["share"])
        what = "carries" if pos == "RB" else "targets"
        more = f" (and {len(mates) - 1} more)" if len(mates) > 1 else ""
        out.append({"code": "mate_out", "rate": RATE["mate_out"][pos],
                    "text": f"{m['name']} ({m['share']:.0%} of the {what}) is {m.get('status') or 'out'}{more}"})
    if c.get("new_qb") and pos in ("WR", "TE", "RB") and not over:
        out.append({"code": "new_qb", "rate": RATE["new_qb"][pos], "text": f"New QB: {c['new_qb']} starts"})
    t = c.get("trending") or 0
    if t >= TREND_MIN:
        out.append({"code": "trending", "rate": None, "text": f"{int(t):,} Sleeper adds in 24h"})
    out.sort(key=lambda x: -(x["rate"] or 0))
    return out


def score(trig: list[dict], trending: int | None) -> float:
    """Ranking score: the chance at least one fired trigger leads to a step-up, treating
    them as independent (a ranking device, not a calibrated probability), plus a small
    tie-breaker for market interest."""
    miss = 1.0
    for x in trig:
        if x["rate"]:
            miss *= 1.0 - x["rate"]
    s = 1.0 - miss if any(x["rate"] for x in trig) else 0.0
    t = trending or 0
    if t >= TREND_MIN:
        s += 0.05 * min(2.0, math.log10(t / TREND_MIN) + 1)
    return round(s, 3)


def key_mates(c: dict) -> list[dict]:
    """His teammates out who held a key role (KEY_SHARE of the targets or carries)."""
    pos = c.get("pos")
    if pos not in KEY_SHARE or c.get("game_over"):
        return []
    return [m for m in c.get("mates_out") or [] if (m.get("share") or 0) >= KEY_SHARE[pos]]


def rank(cands: list[dict], n: int = MAX_ROWS, now: datetime | None = None) -> list[dict]:
    """Ranked "could spike" rows: only candidates with at least one trigger beyond
    trending alone (unless trending is all there is), best first.

    A key teammate out always surfaces the players who gain: for each teammate with
    KEY_SHARE+ of the role listed out, the KEY_PER_MATE free agents at his position group
    with the best projection this week (which already carries his vacated targets or
    carries) are kept even when stacked signs rank others higher (Week 12 of 2026: a WR1 out,
    and his free-agent teammates were cut by the six-row limit).

    now (UTC datetime, passed in): the clock for week timing audit D7. A candidate whose game this week
    has kicked off carries no "This week" number: this_week is None, this_week_played True, and
    value_from_week / value_from say which week and value count now. Once the game is final the triggers
    about it (a teammate out, a new QB) no longer apply, and a row left with no trigger is dropped.
    Without now every row has this_week_played None (unknown) and nothing changes."""
    cands = [{**c, "game_over": clock(c, now)["over"]} for c in cands or []]
    rows = []
    for c in cands:
        trig = triggers(c)
        if not trig:
            continue
        core = [x for x in trig if x["code"] != "trending"]
        if not core and (c.get("trending") or 0) < 3 * TREND_MIN:
            continue   # a little market buzz alone isn't a reason
        s = score(trig, c.get("trending"))
        lead = core[0] if core else trig[0]
        played = clock(c, now)["played"]
        vfw, vf = _from_week(c, played)
        rows.append({
            "player_id": c.get("id"), "name": c.get("name"), "pos": c.get("pos"), "team": c.get("team"),
            "score": s, "reasons": [x["text"] for x in trig], "codes": [x["code"] for x in trig],
            "why": lead["text"],          # the row's "3 signs" counts them; opened, each is listed
            "history": (f"Players with this sign beat their level over the next 4 games {round(lead['rate'] * 100)}% of the time"
                        if lead.get("rate") else "No history to test market interest alone"),
            "rate": lead.get("rate"), "ros": c.get("ros"), "this_week": None if played else c.get("this_week"),
            "this_week_played": played, "value_from_week": vfw, "value_from": vf,
            "kickoff_utc": c.get("kickoff_utc"), "trending": c.get("trending"),
            "is_target": bool(c.get("is_target")), "availability": c.get("availability"),
            "key_mate_out": None,
        })
    rows.sort(key=lambda r: (-r["score"], -(r["ros"] or 0.0)))
    # Key teammate out: the beneficiaries, best projection this week first, per (team, teammate).
    by_id = {r["player_id"]: r for r in rows}
    groups: dict = {}
    for c in cands:
        for m in key_mates(c):
            grp = "RB" if c["pos"] == "RB" else "REC"
            groups.setdefault((c.get("team"), m["name"], grp), (m["share"], []))[1].append(c)
    keep = []
    # The biggest roles out first (a 55% back before a 25% receiver), then team and name.
    for (team, mate, _), (_, cs) in sorted(groups.items(), key=lambda kv: (-kv[1][0], kv[0][0] or "", kv[0][1])):
        cs.sort(key=lambda c: -((c.get("this_week") or 0.0) + 1e-3 * (c.get("ros") or 0.0)))
        for c in cs[:KEY_PER_MATE]:
            r = by_id.get(c.get("id"))
            if r is None:
                continue
            m = next(x for x in key_mates(c) if x["name"] == mate)
            if r.get("key_mate_out") is None or m["share"] > r["key_mate_out"]["share"]:
                r["key_mate_out"] = {"name": mate, "share": m["share"], "status": m.get("status")}
            if r not in keep:
                keep.append(r)
    # Possible new starters lead (owner, 11 Dec 2026: "One player that will start or could break out
    # and become a starter should be prioritised"): a free agent whose role opens (a key teammate out
    # or gone) ranks ahead of every other reason, by the sign's hit rate x the role's size; his row
    # leads with that reason. The rest keep their order (score, then rest of season).
    for r in keep:
        mt = next((x for x in triggers({**next(c for c in cands if c.get("id") == r["player_id"])})
                   if x["code"] == "mate_out"), None)
        if mt is not None:
            r["why"], r["rate"] = mt["text"], mt["rate"]
            r["history"] = f"Players with this sign beat their level over the next 4 games {round(mt['rate'] * 100)}% of the time"
    # The same rows as before (the best n by score, plus the openings up to MAX_KEY_ROWS more), in the
    # new order.
    out = rows[:n]
    for r in keep:
        if r not in out and len(out) < n + MAX_KEY_ROWS:
            out.append(r)
    out.sort(key=lambda r: (r["key_mate_out"] is None,
                            -((r["rate"] or 0.0) * r["key_mate_out"]["share"]) if r["key_mate_out"] else -r["score"],
                            -(r["ros"] or 0.0)))
    return out


def team_shares(d, team: str, week: int) -> dict:
    """{gsis: (target share, carry share)} over the team's last four games before `week`
    (the same window as matrix.vacated)."""
    weeks = [w for w in range(week - 1, 0, -1) if (team, w) in d.team][:4]
    tt = sum(d.team[(team, w)]["tgt"] for w in weeks) or 1.0
    tc = sum(d.team[(team, w)]["car"] for w in weeks) or 1.0
    tg, ca = {}, {}
    for w in weeks:
        for r in d.by_team_week.get((team, w), []):
            g = r["player_id"]
            tg[g] = tg.get(g, 0.0) + float(r.get("targets") or 0)
            ca[g] = ca.get(g, 0.0) + float(r.get("carries") or 0)
    return {g: (tg.get(g, 0.0) / tt, ca.get(g, 0.0) / tc) for g in set(tg) | set(ca)}


def _is_words(st) -> str:
    """After "is": out, doubtful, on IR, suspended, away from the team."""
    r = AV.reason(st)
    if AV.category(st) == AV.NOT_WITH_TEAM:
        return "away from the team"
    return f"on {r}" if r in ("IR", "PUP", "NFI") else "on the COVID list" if r == "COVID list" else r


def _gone_words(now: str) -> str:
    """After "is": a teammate traded or released this season."""
    return f"now with {now} (gone for good)" if now else "no longer with the team (gone for good)"


PENDING_WORDS = "listed {status}, not ruled on yet"   # after "is": hurt in his last game, the report not out


def mates_out(d, sleeper_players: dict, team: str, pos: str, week: int, me_pid: str, nfl_team,
              cache: dict, pending=frozenset(), live: bool = False) -> list[dict]:
    """Teammates in his position group (receivers for WR/TE, backs for RB) listed out this
    week, with their share over the last four team games.
    pending: Sleeper ids of players hurt in the game just played whose report hasn't ruled (their
    cards give a chance of playing, model.hurt_pending). The words say "listed Out, not ruled on
    yet", never "is out" beside a card that gives him a chance.
    A teammate traded or released this season is gone for good and counts as out (rule 3): one who
    shared this team's last four games, is no longer on it, and is in the board's rule-3 set
    (d.out_now, set by model.build_board from model.out_now_from_statuses). Live builds only
    (`live`, Sleeper's statuses): a replay would read today's teams for a past week."""
    if team not in cache:
        shares = team_shares(d, team, week)
        gone_set = getattr(d, "out_now", None) or ()
        rows = []
        for pid, sp in sleeper_players.items():
            now = nfl_team(sp.get("team")) if sp.get("team") else None
            if now == team:
                if not AV.expected_out(sp.get("injury_status")):
                    continue
                gone = None
            elif not live:
                continue
            else:
                gone = now or ""          # "" = on no team (released)
            g = d.gsis_for(sp)
            if not g or g not in shares or (gone is not None and g not in gone_set):
                continue
            rows.append({"pid": pid, "name": sp.get("full_name") or pid, "pos": sp.get("position"),
                         "status": sp.get("injury_status"), "gone": gone,
                         "tgt": shares[g][0], "car": shares[g][1]})
        cache[team] = rows
    group = ("RB",) if pos == "RB" else ("WR", "TE")
    key = "car" if pos == "RB" else "tgt"
    return [{"name": m["name"],
             "status": (_gone_words(m["gone"]) if m.get("gone") is not None
                        else PENDING_WORDS.format(status=m["status"]) if m["pid"] in pending
                        else _is_words(m["status"])),
             "share": round(m[key], 3)} for m in cache[team] if m["pos"] in group and m["pid"] != me_pid]


def candidate(pid: str, name: str, prof: dict, ros: dict, this: dict | None, trending, mates: list[dict],
              new_qb: str | None, is_target: bool, availability: dict | None,
              week: int | None = None, kickoff=None) -> dict:
    """One candidate from waivers.build's free-agent pool (prof = Ctx.profile).
    week, kickoff: the board week and his game's kickoff that week (UTC datetime or ISO string; None on
    a bye). Without kickoff the claim week's kickoff in `availability` stands in (it is this week's
    game until this week's games are all under way)."""
    ko = kickoff if kickoff is not None else (availability or {}).get("kickoff_utc")
    return {"week": week, "kickoff_utc": ko if isinstance(ko, str) or ko is None else ko.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "weekly": {w: round(v, 2) for w, v in wk_items((ros or {}).get("weekly") or {}) if v is not None},
            "id": pid, "name": name, "pos": prof["pos"], "team": prof["team"],
            "games": [{k: g.get(k) for k in ("played", "healthy", "snap", "share", "carry_share")}
                      for g in (prof.get("role") or {}).get("games") or []],
            "mates_out": mates, "new_qb": new_qb, "trending": trending,
            "ros": round((ros or {}).get("value") or 0.0, 1),
            "this_week": None if not this else round(this.get("exp_pts") or 0.0, 1),
            "is_target": is_target, "availability": availability}
