"""With / without a key teammate in doubt (owner, 3 Dec 2026, on Chris Rodriguez Jr. and Tuten:
"whether or not tuten is out should change the prediction calc for him ... Maybe a with/without
player x score if questionable for the other player?"). DISPLAY ONLY: the row's number, the
lineup, bids and odds stay as they are; this adds one line to the opened row.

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


def compute(run, d, sleeper_players: dict, values: dict, id_map: dict, week: int, locked=frozenset()) -> dict:
    """{Sleeper id: [{teammate_id, teammate, chance, sits: values, plays: values}]} for every
    player on a team with a key teammate in doubt (before the per-board choice of number and the
    MIN_GAP / MAX_MATES cut, model.with_without_rows). run(force, only) -> {sid: values}: matrix.live."""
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


def rows_for(entries: list[dict], shown, row_number: float | None) -> list[dict]:
    """The stored field for one board row: shown(values) is the number the row shows (exp or
    healthy, as the page's shownPts). row_assumes says which of the two the row's number is today
    ("sits", "plays"; absent when it is neither)."""
    out = []
    for e in entries or []:
        s, p = round(shown(e["sits"]), 1), round(shown(e["plays"]), 1)
        if abs(s - p) < MIN_GAP:
            continue
        r = {"teammate_id": e["teammate_id"], "teammate": e["teammate"], "chance": e["chance"],
             "if_sits": s, "if_plays": p}
        if row_number is not None:
            near = min((abs(row_number - s), "sits"), (abs(row_number - p), "plays"))
            if near[0] <= 0.05:
                r["row_assumes"] = near[1]
        out.append(r)
    out.sort(key=lambda r: (-abs(r["if_sits"] - r["if_plays"]), r["teammate_id"]))
    return out[:MAX_MATES]
