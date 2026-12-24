"""fa_check.py: a benchmark check of the Waivers page against the free agents Sleeper projects highest
(owner, 13 Dec 2026: "when looking at players who are available and sorting by projected for the week,
those players are normally a good waiver ... see if we also suggest them or not and why").

Sleeper's projection never feeds our numbers (CLAUDE.md): this only reads the one it already served for
the coming week (ctx.matrix_values[pid]["sleeper"], no new network call) to ask whether our page lists the
five highest FLEX-eligible free agents (owner, 13 Dec: QB, K and DEF are picked up on general waivers
already) and, when it doesn't, why. Display only, in How this works beside the accuracy
benchmark: board.waivers.fa_check = [{name, pos, team, ours_listed, reason}], no Sleeper number on a row.

Reasons, first that applies:
  cant_play  can't play for me this week (bye, game kicked off, no claim lands before it)
  unranked   not in our free-agent pool at all (waivers.build skips him: too few recent healthy games,
             not active); "no projection of ours" when we have no number for him either
  no_gain    not a gain over the player I'd drop (our rest-of-season value)
  lower      we have him lower this week than Sleeper does
  starter_q  his position's starter on his team is only Questionable (the backup case)
  unvalued   no projection of ours
  else       adds too little to my lineup
Standard library only."""
from __future__ import annotations

TOP = 5
LOWER_BY = 1.0            # points Sleeper must be above ours for "we have him lower"

REASONS = {
    "no_gain": "no gain over the player I'd drop",
    "lower": "we have him lower",
    "unvalued": "no projection of ours",
    "unranked": "too few recent games for us to rank him",
    "other": "adds too little to your lineup",
}


def explain(f: dict) -> str | None:
    """The one plain reason a free agent isn't on our list, from his facts (None: no reason found).
    f: cant_play (str or None), ros / drop_ros (ours, rest of season; None unknown), ours / sleeper (this
    week), starter_q (a name or None), in_pool (False: not in waivers' free-agent pool; None unknown)."""
    if f.get("cant_play"):
        return f["cant_play"]
    if f.get("in_pool") is False:     # waivers.build never ranked him: nothing below applies
        return REASONS["unvalued"] if f.get("ours") is None else REASONS["unranked"]
    ros, drop = f.get("ros"), f.get("drop_ros")
    if f.get("gain") is not None:          # the Waivers page's own pairing with its drop
        no_gain = f["gain"] <= 0
    else:                                   # not ranked there: same-position floor
        no_gain = ros is not None and drop is not None and ros <= drop
    if no_gain:
        return REASONS["no_gain"]
    ours, slp = f.get("ours"), f.get("sleeper")
    if ours is not None and slp is not None and slp - ours >= LOWER_BY:
        return REASONS["lower"]
    if f.get("starter_q"):
        return f"{f['starter_q']} is only Questionable"
    if ours is None:
        return REASONS["unvalued"]
    return REASONS["other"]


def rows(facts: list[dict], listed: set[str], top: int = TOP) -> list[dict]:
    """The check: the top free agents by Sleeper's number (facts: pid, name, pos, team, sleeper, plus the
    keys explain reads), each listed or with his reason. No Sleeper number in a row."""
    pool = sorted((f for f in facts if f.get("sleeper") is not None), key=lambda f: (-f["sleeper"], f["name"]))
    out = []
    for f in pool[:top]:
        on = f["pid"] in listed
        out.append({"pid": f["pid"], "name": f["name"], "pos": f["pos"], "team": f.get("team"), "ours_listed": on,
                    "reason": None if on else explain(f)})
    return out


def flex_positions(roster_positions) -> tuple[str, ...]:
    """The positions the league's FLEX slots take (scripts/lineup.py slot rules, read from roster_positions):
    the union over its flex slots, SUPER_FLEX and IDP slots left out. Empty when the league has no FLEX."""
    import lineup as LU
    out = []
    for sl in LU.starting_slots(roster_positions or []):
        if sl in LU.FLEX_SLOTS and sl not in ("SUPER_FLEX", "IDP_FLEX"):
            out += [p for p in LU.eligible(sl) if p not in out]
    return tuple(out)


STASH_SHOWN = 5           # keeper stashes the page shows (index.html stashCard)


def listed_ids(wv: dict) -> set[str]:
    """Everyone the Waivers page suggests: best adds, second look, players to gamble on (a key
    teammate's backups among them, out or in doubt), the plan's claims (its pick can rank below the
    shown adds), the keeper stashes the page shows and the free agent the Questionable-starter line names
    (waivers.questionable_add)."""
    ids = set()
    for key in ("targets", "second_look", "spikes", "mate_out"):     # mate_out: the Teammate out list (display)
        ids |= {str(r.get("player_id")) for r in (wv.get(key) or [])}
    for st in (wv.get("plan") or {}).get("steps") or []:
        if (st.get("add") or {}).get("id"):
            ids.add(str(st["add"]["id"]))
    for r in [x for x in ((wv.get("keeper_stash") or {}).get("rows") or []) if x][:STASH_SHOWN]:
        ids.add(str(r.get("id")))
    qa = wv.get("questionable_add") or {}
    if qa.get("id"):
        ids.add(str(qa["id"]))
    ids.discard("None")
    return ids


def gather(ctx, inp, players: list[dict], wv: dict, now) -> list[dict]:
    """Facts for every free agent Sleeper has a projection for this week (no network): unrostered, and
    not a player I dropped this week (waivers.recent_drops: never an add for me, as on the Waivers page)."""
    import status as AV
    import waivers as W
    from sources import nflverse_team
    sps, wk = inp.sleeper_players, inp.week
    positions = flex_positions(inp.league.get("roster_positions"))
    owned = set()
    for r in inp.waiver["rosters"]:
        for k in ("players", "reserve", "taxi"):
            owned.update(r.get(k) or [])
    tx, tm = inp.waiver["transactions"], wv.get("timing") or {}
    owned |= W.recent_drops(tx, inp.roster_id, wk, now)   # not available to me: no flip-flopping (rule 8)
    pool = {str(r["player_id"]): r for r in wv.get("_fa_pool") or []}
    gains = wv.get("_fa_gain") or {}
    mv = getattr(ctx, "matrix_values", None) or {}
    mine = {}
    for p in players:
        v = (p.get("ros") or {}).get("value")
        if v is not None and not p.get("on_ir"):
            mine[p["pos"]] = min(mine.get(p["pos"], v), v)
    doubts = {}    # (Sleeper team, position): players listed Questionable (status.py), read once
    for oid, o in sps.items():
        if o.get("position") in positions and AV.is_questionable(o.get("injury_status")):
            doubts.setdefault((o.get("team"), o.get("position")), []).append((oid, o))
    facts = []
    for pid, m in mv.items():
        sp = sps.get(pid) or {}
        pos = sp.get("position")
        if pid in owned or pos not in positions or not sp.get("team") or m.get("sleeper") is None:
            continue
        team = nflverse_team(sp.get("team"))
        cant = None
        if not ctx.cur.games.get((team, wk)):
            cant = f"on bye in Week {wk}"
        elif W.kicked_off(ctx, team, wk, now):
            cant = "his game has kicked off"
        elif not W.helps_this_week(ctx, team, wk, W.availability(ctx, team, pid, tx, tm, now), tm, now):
            cant = "a claim can't land before his game"
        ours = m.get("value")
        starter_q = next((W.player_name(oid, o) for oid, o in doubts.get((sp.get("team"), pos), ())
                          if oid != pid and ((mv.get(oid) or {}).get("value") or 0) > (ours or 0)), None)
        facts.append({"pid": pid, "name": W.player_name(pid, sp), "pos": pos, "team": team,
                      "sleeper": m["sleeper"], "ours": ours, "cant_play": cant, "starter_q": starter_q,
                      "ros": (pool.get(pid) or {}).get("ros"), "drop_ros": mine.get(pos),
                      "gain": gains.get(pid),
                      "in_pool": (pid in pool) if pool else None})
    return facts


def build(ctx, inp, players: list[dict], wv: dict, now) -> list[dict]:
    """board.waivers.fa_check. Empty without Sleeper's projections or a waivers block."""
    if not wv or not getattr(inp, "waiver", None):
        return []
    return rows(gather(ctx, inp, players, wv, now), listed_ids(wv))
