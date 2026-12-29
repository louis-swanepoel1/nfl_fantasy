"""One player's number for one coming week, on This week's basis (standard library only).

Owner, 14 Dec 2026, asked whether Start/Sit's next-week number (our median x chance of playing, as This
week) and Future lineups' (the mean if he plays) should share a basis: "This week's basis. Sounds like we
should update future weeks." So every per-player, per-week number a view shows or ranks on is

    number = the median if he plays (QB/RB/WR/TE; K/DEF their model's number as it is) x his chance that week

made here, once (CLAUDE.md "One method per quantity"):
  chance()      his chance for a week: the absence rule's chance he is back by it (ros.p_back, waivers.priced_ros)
                when he is listed and the rule priced him, else our model's chance of playing that week (next week:
                next_values' p_play; later weeks: 1, as the card's healthy weeks); 0 on a reserve list.
  number()      (shown, chance): the median x the chance, 0 under coming.SURE_OUT ("ruled out").
  no_game()     why he has no game for his fantasy team that week (a reserve list, an IR spot): 0 and out in both views.
  card_weeks()  {week: {"v", "h", "pp"}} for every week after this one, on a card (model.build_board's
                players[].weeks_shown): next week our model on that game (ctx.next_values' healthy, what Start/Sit
                reads), weeks after next Ctx.ros_live(basis="median") (RB/WR/TE (next + neutral)/2 on the median,
                QB qb_ros's scaling from the median anchor: both rules were tested on the median), K/DEF's later
                weeks as they are.
Start/Sit (start_sit._next_fields) and Future lineups (future.week_projection) read these, so the two show the
same number for the same player and week. Sums keep the mean (CLAUDE.md "Median, not mean": team totals,
win %, ranges, league odds): ros.weekly and Future's week totals are unchanged.
"""
from __future__ import annotations

import status as AV
from weekkeys import wk_get, wk_items

SKILL = ("QB", "RB", "WR", "TE")


def _num(x) -> float | None:
    try:
        return None if x is None else float(x)
    except (TypeError, ValueError):
        return None


def chance(p_back_w, p_play, status) -> float:
    """His chance of playing a coming week: the absence rule's (p_back_w, the chance he is back by it) when he is
    listed (a status that isn't healthy) and the rule priced him, else p_play (None: 1). A reserve list,
    suspension or not with the team: 0 every coming week."""
    pb = _num(p_back_w)
    pp = pb if pb is not None and status and not AV.is_healthy(status) else _num(p_play)
    pp = 1.0 if pp is None else pp
    if AV.is_long_term(status):
        pp = 0.0
    return pp


def no_game(status, in_ir: bool = False) -> str | None:
    """Why he has no game for his fantasy team in a coming week, whatever his number: a reserve list, suspension or
    not with the team (status.reason), or a reserve (IR) spot on his fantasy roster ("IR"); None when he has one.
    One rule for Future lineups (future._no_game: 0 and out) and Start/Sit's next week (audit row 6, owner, 28 Dec
    2026: "Is should be pulled from one source"), so a player in an IR spot never reads a chance in one view and 0
    in the other."""
    if AV.is_long_term(status):
        return AV.reason(status)
    return "IR" if in_ir else None


def number(healthy: float, pp: float) -> tuple[float, float, float, bool]:
    """(shown, if he plays, chance, ruled out): if he plays rounded to 0.1 first (the row shows it), then x the
    chance. Under coming.SURE_OUT he is ruled out: 0 and chance 0."""
    from coming import SURE_OUT
    h = round(float(healthy), 1)
    if pp <= SURE_OUT:
        return 0.0, h, 0.0, True
    return round(h * pp, 1), h, pp, False


def next_healthy(ctx, pid: str, sp: dict, wk: int, nv: dict, status, med: dict | None = None) -> float:
    """Next week's median if he plays: ctx.next_values' healthy, except a starting QB ruled out now, whose next-week
    row is a backup's (the matrix carries his status into that run: model._qb_backup_row). His median if he plays
    is then his level as the starter, qb_ros's healthy anchor (model.qb_out_starter), on the median basis. One rule
    for Start/Sit and his card's weeks. med: his ctx.ros_live(basis="median") when the caller has it (card_weeks),
    so it isn't run twice."""
    h = float(nv["healthy"])
    pos = sp.get("position") or ("DEF" if str(pid).isalpha() else None)
    if pos != "QB" or not status or not AV.expected_out(status):
        return h
    try:
        import model
        if not model._qb_backup_row(nv):
            return h
        if med is None:
            med = ctx.ros_live(pid, sp, wk, basis="median") or {}
        if not med.get("healthy_anchor"):
            return h
        x = _num(wk_get(med.get("weekly"), wk + 1))
        return h if x is None else x
    except Exception:  # noqa: BLE001  (the row's own number stands)
        return h


def card_weeks(ctx, pid: str, sp: dict, wk: int, ros: dict | None, status) -> dict:
    """{week: {"v": shown, "h": if he plays, "pp": chance}} for weeks wk+1 .. on This week's basis (module doc).
    ros: his card's priced rest of season (waivers.ros_priced: its p_back and absence rule); status: his listing
    as Start/Sit reads it (start_sit.listing). A week with no number (a bye, no value) is left out, so a view
    falls back to the card's own week."""
    nv = (getattr(ctx, "next_values", None) or {}).get(pid)
    try:
        med = ctx.ros_live(pid, sp, wk, basis="median") or {}
    except Exception:  # noqa: BLE001  (no median weeks: the views keep the card's own)
        med = {}
    mw = dict(wk_items(med.get("weekly")))
    ros = ros or {}
    pb = ros.get("p_back")
    # A fill-in re-priced because a teammate returns (no p_back): the rule's own effect on each week (priced
    # over unpriced, on the mean, as returns_adjust applies it) carried onto the median.
    fill = {}
    rule = ros.get("absence_rule") or {}
    if rule.get("source") == "teammate_return" and not pb:
        import delivery as DL
        try:
            base = dict(wk_items((ctx.ros_live(pid, sp, wk) or {}).get("weekly")))
        except Exception:  # noqa: BLE001
            base = {}
        for w, x in wk_items(DL.if_plays(ros)):
            b = _num(base.get(w))
            if b and _num(x) is not None:
                fill[w] = float(x) / b
    from model import LAST_REG_WEEK
    no_ros_next = False
    if nv and nv.get("healthy") is not None and wk + 1 <= LAST_REG_WEEK and wk + 1 not in mw:
        mw[wk + 1] = None                    # a QB with no rest of season still has next week's game (Start/Sit's)
        no_ros_next = True
    out = {}
    for w, h in sorted(mw.items()):
        if w <= wk:
            continue
        p_play, f = 1.0, fill.get(w, 1.0)
        if w == wk + 1 and nv and nv.get("healthy") is not None:
            h, p_play, f = next_healthy(ctx, pid, sp, wk, nv, status, med), nv.get("p_play", 1.0), 1.0   # Start/Sit's, exactly
        if h is None:
            continue
        h = float(h) * f
        v, hh, pp, _ = number(h, chance(wk_get(pb, w) if pb else None, p_play, status))
        out[w] = {"v": v, "h": hh, "pp": round(pp, 3)}
        if no_ros_next and w == wk + 1:
            # No card week to sum: the week's total takes next week's mean x the same chance (m), never the
            # median (CLAUDE.md "Median, not mean": sums use the mean). future.week_lineup reads it.
            mean = _num(nv.get("mean"))
            out[w]["m"] = round((float(mean) if mean is not None else hh) * pp, 1) if v else 0.0
    return out
