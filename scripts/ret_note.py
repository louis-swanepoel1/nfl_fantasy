"""Return-yard note on suggested waiver players (owner, 13 Dec 2026: "If a player is suggested for a waiver,
it should be stated concisely that it's for/with return yards. Users generally don't want that type of
player so it should be stated.").

Display only: it changes no ranking, projection or bid. For every player the Waivers view suggests, the share of
his recent fantasy points that came from kick and punt returns (yards and return TDs), on the league's own
`scoring_settings` read live (model.return_points: kr_yd, pr_yd, st_td), over the window the waiver rows already
read: his last four healthy games, point in time (model.role, via Ctx.profile). A league that scores no return
points gets a share of 0 and no note.

`ret_share` (0-1) goes on the row; `ret_note` is True when it is meaningful: RET_SHARE_MIN of his recent
points, with returns in RET_GAMES_MIN or more of those games, so a one-game return touchdown is no note.
Threshold from 2021-26 RB/WR/TE four-game windows averaging 5+ points (13,342): 20% flags 10% of them, who
average 3.8 return points a game; the curve is smooth from 10% to 30%, with no gap to cut at, so one in five
points is the line. Requiring returns in 2+ games drops only 31 windows (single-game flukes), and the same two
thresholds hold at 15% and 25% to within 1.5 points of share (reports/return_note.md).
"""
from __future__ import annotations

RET_SHARE_MIN = 0.20     # share of his recent points that came from returns
RET_GAMES_MIN = 2        # games in the window with return points (a lone return TD isn't a role)


def from_games(window: list[dict], scoring: dict, pos: str | None = None) -> dict:
    """{share, per_game, games, note} for a role window (model.role()["window"]: games with a `row`)."""
    import model
    rows = [g["row"] for g in window if g.get("row")]
    if not rows:
        return {"share": 0.0, "per_game": 0.0, "games": 0, "note": False}
    pts = [model.return_points(r, scoring) for r in rows]
    total = sum(model.total_points(r, scoring, pos or r.get("position")) for r in rows)
    ret = sum(pts)
    share = ret / total if total > 0 and ret > 0 else 0.0
    share = min(share, 1.0)
    n = sum(1 for p in pts if p > 0)
    return {"share": round(share, 3), "per_game": round(ret / len(rows), 2), "games": n,
            "note": share >= RET_SHARE_MIN and n >= RET_GAMES_MIN}


def for_player(ctx, pid: str, sp: dict) -> dict | None:
    """The player's note facts from his profile window, or None when he has no stat lines (K, DEF, unknown)."""
    if not sp or sp.get("position") in (None, "K", "DEF"):
        return None
    prof = ctx.profile(pid, sp)
    if not prof or not prof.get("role"):
        return None
    return from_games(prof["role"]["window"], ctx.s, sp.get("position"))


def mark(row: dict, facts: dict | None) -> None:
    if facts is None:
        return
    row["ret_share"] = facts["share"]
    row["ret_note"] = bool(facts["note"])


def annotate(ctx, inp, wv: dict | None) -> int:
    """Put ret_share / ret_note on every suggested player in the waivers block (targets, second look, spikes,
    plan adds, keeper stashes, the FLEX free-agent check). Returns how many rows carry the note."""
    if not wv:
        return 0
    sps = inp.sleeper_players or {}
    cache: dict = {}

    def facts(pid):
        pid = str(pid) if pid is not None else None
        if not pid:
            return None
        if pid not in cache:
            try:
                cache[pid] = for_player(ctx, pid, sps.get(pid) or {})
            except Exception:  # noqa: BLE001  (display only: a player we can't read gets no note)
                cache[pid] = None
        return cache[pid]

    rows = []
    for key, idk in (("targets", "player_id"), ("second_look", "player_id"), ("spikes", "player_id"),
                     ("fa_check", "pid")):
        rows += [(r, idk) for r in wv.get(key) or [] if isinstance(r, dict)]
    if isinstance(wv.get("questionable_add"), dict):
        rows.append((wv["questionable_add"], "id"))
    rows += [(r, "id") for r in (wv.get("keeper_stash") or {}).get("rows") or [] if isinstance(r, dict)]
    plan = wv.get("plan") if isinstance(wv.get("plan"), dict) else {}
    for key in ("steps", "not_needed"):
        rows += [(s["add"], "id") for s in plan.get(key) or [] if isinstance(s, dict) and isinstance(s.get("add"), dict)]
    n = 0
    for r, idk in rows:
        mark(r, facts(r.get(idk)))
        n += bool(r.get("ret_note"))
    return n
