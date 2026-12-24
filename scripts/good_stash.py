"""Good stashes (owner, 16 Dec 2026, on the Waivers tab: "Good stash should also be a category. Like sean tucker
as the new rb2 if bucky would be to go down or similar ... Have a list of max 5 good stashes").

A good stash is a free agent who becomes a starter if the player ahead of him goes down: the next man up behind a
lead with a key role. The rule is general (never a named player):
  - the lead: an RB/WR/TE on his team with a key role over the team's last four games (spikes.KEY_SHARE over
    spikes.team_shares: RB 40%+ of the TEAM's carries, quarterback runs included, WR/TE 20%+ of the team's
    targets; review 16 Dec 2026: the shared key-teammate meaning, not the backs' carries), still expected to
    play (a lead already out makes his backup a starter now: Go for it and the heir line, not a stash);
  - the stash: a free agent at the lead's position on the same team, the lead's direct backup. Among the lead's
    same-position teammates who are neither ruled out nor themselves key-role leads, Sleeper's depth chart names
    him (the next order in the lead's own chart spot, e.g. the same receiver spot; with no spot on the lead, order
    2 at the position) UNLESS recent usage clearly says otherwise (owner, 16 Dec 2026: the chart can lag, a third
    back out-carrying the second; and the owner's own claim of a depth RB2 the day a 5-to-3 touch edge named the
    RB3). The depth-fix rule: the most used teammate over the team's last four games (RB: carries + targets;
    WR/TE: targets; snap share then depth order break ties) replaces the chart's man only when he has at least
    USAGE_RATIO (2x) the chart man's count AND at least USAGE_MARGIN (6) more over those four games; else the
    chart's man stays. No chart man in the pool (unlisted, ruled out, a lead): the most used; no usage for anyone
    either: none. A rostered backup means no stash;
  - if he starts: his number with the lead sitting. With / without's "sits" value (matrix.live with the lead
    forced Out), run for every qualifying lead whose backup is a free agent (owner, 16 Dec 2026, "Yes, plus your
    depth fix"; reports/research_stash_if_sits.md: at RB it beats 0.7 in 5 of 5 seasons, MAE 7.41 -> 6.67, and
    lists 34 backs with 22 usable starts against 9 with 8), else, where it couldn't run, the lead's healthy
    number x INHERIT, the fallback share by position (derived_r6: RB 0.99, WR 0.64, TE 0.33 from the derivation in
    reports/redo_r6_sweep.md, switched on by the owner, 23 Dec 2026; off, today's 0.7); never below the stash's own healthy number with the lead
    playing (review 16 Dec 2026: a committee back such as a 9-point RB2 behind a 10-point lead read 7.3);
    he must rank as a starter at his position on that number (RB 24, WR 36, TE 12 here: go_for_it.starter_counts
    over every player's value this week);
  - ranked by if_starter x the chance the lead misses: the larger of 1 - his served chance this week and one week's
    miss rate from the delivery table (delivery.delivery(pos, 1)); top MAX_ROWS.
Point in time (this week's shares, depth chart and values); nothing here moves anyone's own number."""
from __future__ import annotations

import math

import derived_r6
import spikes

POSITIONS = ("RB", "WR", "TE")
MAX_ROWS = 5
INHERIT = 0.7          # fallback only, switch off: the share of the lead's healthy number his backup is credited with
                       # (display only); on, derived_r6's per-position share (reports/redo_r6_sweep.md; owner, 23 Dec)
USAGE_RATIO = 2.0      # depth fix: usage overrides the depth chart only at 2x the chart man's count ...
USAGE_MARGIN = 6.0     # ... and 6+ more (RB touches, WR/TE targets) over the team's last four games
MAX_SITS_LEADS = 64    # build-time cap on the leads forced Out for "if he sits" (biggest healthy number first)
SAY_MAX = 140


def inherit_words() -> str:
    """The fallback share as the page and warnings word it: "RB 99%, WR 64%, TE 33%" with derived_r6's INHERIT on,
    "0.7" (today's) when off."""
    vals = [(pos, float(derived_r6.value("INHERIT", INHERIT, pos))) for pos in POSITIONS]
    if all(v == INHERIT for _, v in vals):
        return f"{INHERIT:g}"
    return ", ".join(f"{pos} {round(v * 100)}%" for pos, v in vals)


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


def _depth_key(lead: dict, cand: dict) -> tuple:
    """Sleeper's depth order as a tie-break: the chart's direct backup first, then lower orders, unlisted last."""
    o = cand.get("dc_order")
    return (0 if is_backup(lead, cand) else 1, o if isinstance(o, (int, float)) else 99)


def _usage_key(pos: str, u) -> tuple | None:
    """A sortable usage (higher = more used) or None when unknown or nil. u: {"car", "tgt", "snap"} over the team's
    last four games (counts; snap = mean offensive snap share over those games, None when unpublished)."""
    if not u:
        return None
    car, tgt, snap = float(u.get("car") or 0), float(u.get("tgt") or 0), u.get("snap")
    key = (car + tgt, float(snap or 0)) if pos == "RB" else (tgt, float(snap or 0))
    return key if any(key) else None


def _primary(pos: str, u) -> float:
    """The usage count the depth fix compares: RB carries + targets, WR/TE targets (team's last four games)."""
    if not u:
        return 0.0
    return float(u.get("car") or 0) + float(u.get("tgt") or 0) if pos == "RB" else float(u.get("tgt") or 0)


def clearly_more(pos: str, top, chart) -> bool:
    """The depth fix: top's usage clearly beats the chart man's (at least USAGE_RATIO x his count and at least
    USAGE_MARGIN more over the team's last four games)."""
    a, b = _primary(pos, top), _primary(pos, chart)
    return a >= USAGE_RATIO * b and a - b >= USAGE_MARGIN


def backup(lead: dict, players: list[dict], shares: dict, values: dict) -> dict | None:
    """The lead's direct backup: the depth chart's next man unless recent usage clearly names another (the depth
    fix, module doc); no chart man in the pool: the most used (depth order, then id, breaking ties). Never the lead,
    a ruled-out player (status or a chance of 0) or another key-role lead. Rostered or not: the caller decides."""
    pos, team = lead["pos"], lead["team"]
    tsh = shares.get(team) or {}
    pool = []
    for c in players:
        if c["team"] != team or c["pos"] != pos or c["id"] == lead["id"] or c.get("out"):
            continue
        cv = values.get(c["id"]) or {}
        if cv.get("p_play") is not None and cv["p_play"] <= 0:
            continue                       # ruled out: the next man up is someone else
        sh = tsh.get(c["id"])
        if sh and (sh[1] if pos == "RB" else sh[0]) >= spikes.KEY_SHARE[pos]:
            continue                       # a lead himself, not a backup
        pool.append(c)
    used = [(k, c) for c in pool if (k := _usage_key(pos, c.get("usage"))) is not None]
    used.sort(key=lambda kc: (tuple(-x for x in kc[0]), _depth_key(lead, kc[1]), kc[1]["id"]))
    top = used[0][1] if used else None
    chart = sorted((c for c in pool if is_backup(lead, c)), key=lambda c: c["id"])
    if not chart:
        return top
    if top is not None and top["id"] != chart[0]["id"] and clearly_more(pos, top.get("usage"), chart[0].get("usage")):
        return top
    return chart[0]


def _healthy(v: dict | None):
    v = v or {}
    return v.get("healthy") if v.get("healthy") is not None else v.get("value")


def sits_pairs(players: list[dict], shares: dict, values: dict, rostered: set, have=frozenset(),
               cap: int = MAX_SITS_LEADS) -> list[tuple[dict, dict]]:
    """[(lead, backup)] whose "if he sits" with / without should run: every lead find() would consider (key role,
    not ruled out) whose backup is a free agent with a gsis id, not already in `have` ((backup id, lead id) pairs
    with / without ran). At most `cap`, the biggest lead's healthy number first (ties on the lead's id)."""
    out = []
    for lead in players:
        pos, team = lead["pos"], lead["team"]
        if pos not in POSITIONS or not team or not lead.get("gsis"):
            continue
        sh = (shares.get(team) or {}).get(lead["id"])
        if not sh or (sh[1] if pos == "RB" else sh[0]) < spikes.KEY_SHARE[pos]:
            continue
        lv = values.get(lead["id"]) or {}
        if lv.get("p_play") is not None and lv["p_play"] <= 0:
            continue
        c = backup(lead, players, shares, values)
        if c is None or c["id"] in rostered or (c["id"], lead["id"]) in have:
            continue
        out.append((lead, c))
    out.sort(key=lambda lc: (-float(_healthy(values.get(lc[0]["id"])) or 0.0), lc[0]["id"]))
    return out[:cap]


def run_sits(run, pairs: list[tuple[dict, dict]], team_ids: dict | None = None) -> dict:
    """{(backup id, lead id): his healthy number with the lead forced Out}. run(force, only) -> {sid: values}
    (matrix.live, a side path: it returns values and moves nobody's). One lead a team a round, as
    with_without.compute, so two leads on one team are each judged with the other as he stands today.
    team_ids: {team: Sleeper ids} run with the backup (with_without runs the whole team: QB/RB/WR/TE)."""
    by_team = {}
    for lead, c in pairs:
        by_team.setdefault(lead["team"], []).append((lead, c))
    out = {}
    for k in range(max((len(v) for v in by_team.values()), default=0)):
        rnd = [v[k] for _, v in sorted(by_team.items()) if len(v) > k]
        only = {c["id"] for _, c in rnd}
        for lead, _ in rnd:
            only |= set((team_ids or {}).get(lead["team"]) or ())
        got = run({lead["gsis"]: "Out" for lead, _ in rnd}, only) or {}
        for lead, c in rnd:
            x = _healthy(got.get(c["id"]))
            if isinstance(x, (int, float)) and not isinstance(x, bool) and x == x and abs(x) != float("inf"):
                out[(c["id"], lead["id"])] = float(x)
    return out


def find(players: list[dict], shares: dict, values: dict, counts: dict, rostered: set, miss_week: dict,
         sits: dict | None = None) -> list[dict]:
    """Board rows, at most MAX_ROWS.
    players: [{"id", "name", "pos", "team", "dc_pos", "dc_order", "out", "usage"}] (RB/WR/TE with a team; out =
    ruled out by Sleeper's status, usage = {"car", "tgt", "snap"} over the team's last four games, see backup());
    shares: {team: {id: (target share, carry share)}} over the team's last four games (spikes.team_shares);
    values: {id: {"value", "healthy", "p_play"}} this week (our model's values); counts: starter_counts;
    rostered: ids on any roster; miss_week: {pos: one week's miss rate}; sits: {(stash id, lead id): his number
    with the lead out} where with / without ran (run_sits, and the build's leads in doubt)."""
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
        c = backup(lead, players, shares, values)
        if c is not None and c["id"] not in rostered:
            cv = values.get(c["id"]) or {}
            x = sits.get((c["id"], lead["id"]))
            if x is None:                  # the fallback: with / without couldn't run for this lead
                if healthy is None:
                    continue
                x = float(derived_r6.value("INHERIT", INHERIT, pos)) * float(healthy)
            own = _healthy(cv)
            if own is not None:
                x = max(float(x), float(own))  # the lead sitting never lowers his number (review, 16 Dec 2026)
            if pos not in cut or x < cut[pos]:
                continue                   # wouldn't rank as a starter even with the job
            miss = max(1.0 - (p_play if p_play is not None else 1.0), miss_week.get(pos, 0.0))
            out.append({"id": c["id"], "name": c["name"], "pos": pos, "team": team, "_lead": lead.get("name"),
                        "behind_id": lead["id"], "if_starter": round(x, 1), "miss": round(miss, 3),
                        "score": round(x * miss, 3)})
    best = {}
    for r in out:                         # one row a stash: his best lead
        if r["id"] not in best or (r["score"], r["behind_id"]) > (best[r["id"]]["score"], best[r["id"]]["behind_id"]):
            best[r["id"]] = r
    rows = sorted(best.values(), key=lambda r: (-r["score"], -r["if_starter"], r["id"]))[:MAX_ROWS]
    return name_leads(rows)


def name_leads(rows: list[dict]) -> list[dict]:
    """Each row's lead named once, by suggestions.short_names over every name the card shows (the stashes and
    their leads): the last name, or first and last when two of them share it, so Brian Robinson Jr. behind
    Bijan Robinson reads "Bijan Robinson's backup, if he sits", never "Robinson's backup" (owner, 24 Dec 2026:
    the number is the row's big number, stated once). Pops the working "_lead" key."""
    from suggestions import short_names
    nm = short_names([r.get("name") for r in rows] + [r.get("_lead") for r in rows])
    for r in rows:
        lead = r.pop("_lead", None)
        r["behind"] = nm(lead) if lead and str(lead).split() else "the starter"
        r["reason"] = f"{r['behind']}'s backup, if he sits"[:SAY_MAX]
    return rows
