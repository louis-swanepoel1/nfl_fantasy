"""With / without a key teammate in doubt (owner, 3 Dec 2026, on Chris Rodriguez Jr. and Tuten:
"whether or not tuten is out should change the prediction calc for him ... Maybe a with/without
player x score if questionable for the other player?"). BACKLOG plan row 4: the card's line
"If <mate> sits X · plays Y", and (phase 2, 7 Dec 2026, reports/research_teammate_doubt.md) the
row's number itself is the chance-weighted mix of the two (`mix`), applied once to the shared Ctx's
values (model.teammate_doubt_mix), so the row, lineup, auto-subs, odds, waivers and trades read it.
Adopted: hurt-pending mate on the small-win path (+1.15% on the targeted rows, z 2.58); a
Questionable/Doubtful mate on the sound path (level).

A key teammate is the one definition the Players to gamble on list uses (spikes.KEY_SHARE over
spikes.team_shares, his team's last four games): 20%+ of the targets or 40%+ of the carries. He is
in doubt when his game is still to come and his chance this week is strictly between 0 and 1 with
a Questionable or Doubtful listing, or he is hurt in the game just played and not ruled on yet
(model.hurt_pending). Point-in-time: only this week's statuses.

The two numbers are the model's own this-week values (matrix.live, own_model included) re-run for
his team with that teammate's report entry forced (matrix.week_rows `force`): "Out" (he sits: rule
3's out_now, vacated volume and own_model's conditional shares all read him out) or no listing (he
plays). One build runs the league once per state per round, a round flipping at most one teammate
per team (the k-th in doubt), so two teammates in doubt on one team are each judged with the other
as he stands today."""
from __future__ import annotations

import spikes
import status as AV
from sources import nflverse_team

MAX_MATES = 2          # teammates shown per player, the biggest effect first
MIN_GAP = 0.5          # points between the two numbers below which the line isn't worth a line
TGT_KEY = min(spikes.KEY_SHARE["WR"], spikes.KEY_SHARE["TE"])
CAR_KEY = spikes.KEY_SHARE["RB"]
POSITIONS = ("QB", "RB", "WR", "TE")
MIX = True             # the switch: the row's number is the mix (this week, and next week by ros.p_back)
MIX_NEXT = True        # next week's mix by ros.p_back: no rolling-origin test of its own yet (review, 7 Dec); its own switch
MIX_FIELDS = ("healthy", "mean", "own")   # moved by the mix; value = healthy x his own chance, after
MIX_FACTOR = "mate_doubt"                 # the factor-table line that carries the mix's points (ledger)
MIX_POS = ("RB", "WR", "TE")   # the rows the mix moves: the tested ones (research scored RB/WR/TE only; a QB keeps
                               # today's number though his rec_out moves; review, 7 Dec 2026). His card line stays.


def is_key(tgt: float, car: float) -> bool:
    """spikes.KEY_SHARE: 20%+ of his team's targets or 40%+ of its carries (last four games)."""
    return (tgt or 0.0) >= TGT_KEY or (car or 0.0) >= CAR_KEY


def in_doubt(v: dict | None, status) -> bool:
    """A teammate whose playing is open: a chance strictly between 0 and 1 with a Questionable or
    Doubtful listing, or the hurt family's chance (model.hurt_pending, Sleeper's left-over Out)."""
    if not v:
        return False
    p = v.get("p_play")
    if p is None or not 0 < p < 1:
        return False
    cat = AV.category(status)
    return cat in (AV.QUESTIONABLE, AV.DOUBTFUL) or v.get("p_basis") == "hurt"


def doubts(d, sleeper_players: dict, values: dict, id_map: dict, week: int, locked=frozenset()) -> dict:
    """{team: [{pid, gsis, name, chance}]}: key teammates in doubt, the biggest share first."""
    shares, out = {}, {}
    for pid, sp in (sleeper_players or {}).items():
        if sp.get("position") not in POSITIONS[1:] or not sp.get("team"):
            continue
        team = nflverse_team(sp["team"])
        if team in locked or not in_doubt(values.get(pid), sp.get("injury_status")):
            continue
        g = id_map.get(pid) or sp.get("gsis_id")
        if team not in shares:
            shares[team] = spikes.team_shares(d, team, week)
        tgt, car = shares[team].get(g, (0.0, 0.0)) if g else (0.0, 0.0)
        if not g or not is_key(tgt, car):
            continue
        out.setdefault(team, []).append({"pid": pid, "gsis": g, "chance": values[pid]["p_play"],
                                         "name": sp.get("last_name") or sp.get("full_name") or pid,
                                         "_k": max(tgt / TGT_KEY, car / CAR_KEY)})
    for team in out:
        out[team].sort(key=lambda m: (-m["_k"], m["pid"]))
    return out


def compute(run, d, sleeper_players: dict, values: dict, id_map: dict, week: int, locked=frozenset(),
            by_team: dict | None = None) -> dict:
    """{Sleeper id: [{teammate_id, teammate, chance, sits: values, plays: values}]} for every
    player on a team with a key teammate in doubt (before the per-board choice of number and the
    MIN_GAP / MAX_MATES cut, model.with_without_rows). run(force, only) -> {sid: values}: matrix.live.
    by_team: doubts() already made (next week's run reuses this week's teammates in doubt)."""
    if by_team is None:
        by_team = doubts(d, sleeper_players, values, id_map, week, locked)
    if not by_team:
        return {}
    team_of = {pid: nflverse_team(sp["team"]) for pid, sp in sleeper_players.items()
               if sp.get("team") and sp.get("position") in POSITIONS}
    res = {}
    for k in range(max(len(v) for v in by_team.values())):
        flip = {t: ms[k] for t, ms in by_team.items() if len(ms) > k}
        only = {pid for pid, t in team_of.items() if t in flip}
        sits = run({m["gsis"]: "Out" for m in flip.values()}, only)
        plays = run({m["gsis"]: None for m in flip.values()}, only)
        for pid in only:
            m = flip[team_of[pid]]
            if pid == m["pid"] or pid not in sits or pid not in plays:
                continue
            res.setdefault(pid, []).append({"teammate_id": m["pid"], "teammate": m["name"],
                                            "chance": round(m["chance"], 2),
                                            "sits": sits[pid], "plays": plays[pid]})
    return res


def _num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and x == x and abs(x) != float("inf")


def mix(today: dict | None, entries: list[dict] | None, chance=None, base: dict | None = None) -> dict | None:
    """The row's number with each teammate in doubt priced by his chance (reports/research_teammate_doubt.md):
    every MIX_FIELDS field moves by sum_k [p_k x plays_k + (1 - p_k) x sits_k - base], floored at 0, and
    value = healthy x his own chance (p_play, which no teammate's state moves). A NEW dict; today unchanged.
    today: the values entry the board serves (after the model blend); base: the same player's entry from the
    pass the what-ifs came from (matrix.live before the blend; default today), so the move is in own_model's
    units and lands on the blend's number, as BL.shifted moves the card's two numbers.
    chance(entry) -> p: this week the teammate's served p_play (after matrix.hurt_this_week); next week
    ros.p_back. Default: the entry's own `chance`. An entry with no chance, or no sits/plays number, adds
    nothing. Floor and ceiling follow: the range is read from the mixed mean like any row's."""
    if not today or not entries:
        return today
    base = base or today
    delta = dict.fromkeys(MIX_FIELDS, 0.0)
    used = []
    for e in entries:
        p = e.get("chance") if chance is None else chance(e)
        if not _num(p):
            continue
        p = min(max(float(p), 0.0), 1.0)
        s, q = e.get("sits") or {}, e.get("plays") or {}
        moved = False
        for f in MIX_FIELDS:
            t, a, b = base.get(f), s.get(f), q.get(f)
            if _num(t) and _num(a) and _num(b):
                delta[f] += p * b + (1 - p) * a - t
                moved = True
        if moved:
            used.append({"teammate_id": e.get("teammate_id"), "chance": round(p, 4)})
    if not used:
        return today
    out = dict(today)
    for f in MIX_FIELDS:
        if _num(today.get(f)):
            out[f] = round(max(float(today[f]) + delta[f], 0.0), 2)
    for f, d in (("later_healthy", "healthy"), ("later_mean", "mean")):     # today's next-week number beside a
        if _num(today.get(f)):                     # new one (blend_live next_week_switch) moves with it
            out[f] = round(max(float(today[f]) + delta[d], 0.0), 2)
    if _num(out.get("healthy")) and _num(today.get("p_play")):
        out["value"] = round(out["healthy"] * float(today["p_play"]), 2)
    out["mate_mix"] = used
    if isinstance(today.get("factors"), list):
        out["factors"] = list(today["factors"]) + [{
            "factor": MIX_FACTOR, "label": "Key teammate in doubt (chance-weighted)",
            "value": round(sum(u["chance"] for u in used) / len(used), 2), "points": round(delta["healthy"], 2)}]
    return out


def rows_for(entries: list[dict], shown) -> list[dict]:
    """The stored field for one board row: shown(values) is the number in the unit the row shows (exp or
    healthy, as the page's shownPts). The row's own number is the mix of the two (mix), so neither."""
    out = []
    for e in entries or []:
        s, p = round(shown(e["sits"]), 1), round(shown(e["plays"]), 1)
        if abs(s - p) < MIN_GAP:
            continue
        out.append({"teammate_id": e["teammate_id"], "teammate": e["teammate"], "chance": e["chance"],
                    "if_sits": s, "if_plays": p})
    out.sort(key=lambda r: (-abs(r["if_sits"] - r["if_plays"]), r["teammate_id"]))
    return out[:MAX_MATES]
