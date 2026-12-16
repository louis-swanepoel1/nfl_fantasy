"""Good stashes (owner, 16 Dec 2026, on the Waivers tab: "Good stash should also be a category. Like sean tucker
as the new rb2 if bucky would be to go down or similar ... Have a list of max 5 good stashes").

A good stash is a free agent who becomes a starter if the player ahead of him goes down: the next man up behind a
lead with a key role. The rule is general (never a named player):
  - the lead: an RB/WR/TE on his team with a key role over the team's last four games (spikes.KEY_SHARE over
    spikes.team_shares: RB 40%+ of the TEAM's carries, quarterback runs included, WR/TE 20%+ of the team's
    targets; review 16 Dec 2026: the shared key-teammate meaning, not the backs' carries), still expected to
    play (a lead already out makes his backup a starter now: Go for it and the heir line, not a stash);
  - the stash: a free agent at the lead's position on the same team, the lead's direct backup on the depth chart
    (Sleeper's depth_chart_position and order: the next order in the lead's own chart spot, e.g. the same receiver
    spot; with no spot on the lead, order 2 at the position);
  - if he starts: his number with the lead sitting. With / without's "sits" value where the build ran it (a lead in
    doubt), else the lead's healthy number x INHERIT (a judgment cut, display only, not measured yet: BACKLOG §3),
    never below the stash's own healthy number with the lead playing (review 16 Dec 2026: a committee back such
    as a 9-point RB2 behind a 10-point lead read 7.3 "if he sits", under his own number);
    he must rank as a starter at his position on that number (RB 24, WR 36, TE 12 here: go_for_it.starter_counts
    over every player's value this week);
  - ranked by if_starter x the chance the lead misses: the larger of 1 - his served chance this week and one week's
    miss rate from the delivery table (delivery.delivery(pos, 1)); top MAX_ROWS.
Point in time (this week's shares, depth chart and values); nothing here moves anyone's own number."""
from __future__ import annotations

import math

import spikes

POSITIONS = ("RB", "WR", "TE")
MAX_ROWS = 5
INHERIT = 0.7          # judgment cut: the share of the lead's healthy number his backup is credited with (display only)
SAY_MAX = 140


def _short(name: str | None) -> str:
    parts = (name or "").split()
    if not parts:
        return "the starter"
    if len(parts) > 2 and parts[-1].rstrip(".").lower() in ("jr", "sr", "ii", "iii", "iv", "v"):
        return parts[-2]
    return parts[-1]


def cut_values(values: dict, pos_of: dict, counts: dict) -> dict:
    """{pos: the value of the last startable player at pos this week} (RB 24th, WR 36th, TE 12th here)."""
    by = {}
    for pid, v in values.items():
        p = pos_of.get(pid)
        if p in POSITIONS and v is not None:
            by.setdefault(p, []).append(float(v))
    out = {}
    for p, xs in by.items():
        n = int(math.floor(counts.get(p, 0) + 1e-9))
        if n >= 1:
            xs.sort(reverse=True)
            out[p] = xs[min(n, len(xs)) - 1]
    return out


def is_backup(lead: dict, cand: dict) -> bool:
    """cand is lead's direct backup: same team and position, the next depth order in the lead's chart spot (same
    depth_chart_position, e.g. the same receiver spot), else order 2 at the position when the lead has no spot."""
    if cand["team"] != lead["team"] or cand["pos"] != lead["pos"] or cand["id"] == lead["id"]:
        return False
    o = cand.get("dc_order")
    if o is None:
        return False
    if lead.get("dc_pos"):
        return cand.get("dc_pos") == lead["dc_pos"] and o == (lead.get("dc_order") or 1) + 1
    return o == 2


def find(players: list[dict], shares: dict, values: dict, counts: dict, rostered: set, miss_week: dict,
         sits: dict | None = None) -> list[dict]:
    """Board rows, at most MAX_ROWS.
    players: [{"id", "name", "pos", "team", "dc_pos", "dc_order"}] (RB/WR/TE with a team);
    shares: {team: {id: (target share, carry share)}} over the team's last four games (spikes.team_shares);
    values: {id: {"value", "healthy", "p_play"}} this week (our model's values); counts: starter_counts;
    rostered: ids on any roster; miss_week: {pos: one week's miss rate}; sits: {(stash id, lead id): his number
    with the lead out} where with / without ran."""
    sits = sits or {}
    pos_of = {p["id"]: p["pos"] for p in players}
    cut = cut_values({k: (v or {}).get("value") for k, v in values.items()}, pos_of, counts)
    out = []
    for lead in players:
        pos, team = lead["pos"], lead["team"]
        if pos not in POSITIONS or not team:
            continue
        sh = (shares.get(team) or {}).get(lead["id"])
        if not sh:
            continue
        share = sh[1] if pos == "RB" else sh[0]
        if share < spikes.KEY_SHARE[pos]:
            continue
        lv = values.get(lead["id"]) or {}
        p_play = lv.get("p_play")
        if p_play is not None and p_play <= 0:
            continue                       # already out: his backup starts now (Go for it), not a stash
        healthy = lv.get("healthy") if lv.get("healthy") is not None else lv.get("value")
        for c in players:
            if c["id"] in rostered or not is_backup(lead, c):
                continue
            cv = values.get(c["id"]) or {}
            if cv.get("p_play") is not None and cv["p_play"] <= 0:
                continue                   # the stash himself is out
            x = sits.get((c["id"], lead["id"]))
            if x is None:
                if healthy is None:
                    continue
                x = INHERIT * float(healthy)
                own = cv.get("healthy") if cv.get("healthy") is not None else cv.get("value")
                if own is not None:
                    x = max(x, float(own))  # the lead sitting never lowers his number (review, 16 Dec 2026)
            if pos not in cut or x < cut[pos]:
                continue                   # wouldn't rank as a starter even with the job
            miss = max(1.0 - (p_play if p_play is not None else 1.0), miss_week.get(pos, 0.0))
            lead_short = _short(lead.get("name"))
            reason = f"{lead_short}'s backup: {x:.1f} a week if he sits"
            out.append({"id": c["id"], "name": c["name"], "pos": pos, "team": team, "behind": lead_short,
                        "behind_id": lead["id"], "if_starter": round(x, 1), "miss": round(miss, 3),
                        "score": round(x * miss, 3), "reason": reason[:SAY_MAX]})
    best = {}
    for r in out:                         # one row a stash: his best lead
        if r["id"] not in best or (r["score"], r["behind_id"]) > (best[r["id"]]["score"], best[r["id"]]["behind_id"]):
            best[r["id"]] = r
    rows = sorted(best.values(), key=lambda r: (-r["score"], -r["if_starter"], r["id"]))
    return rows[:MAX_ROWS]
