"""Future weeks: the lineup I'd set and what to do about each coming week (standard library only).

Owner, 29 Nov 2026: "For a time like now where all games are not done, I would like to look at
the future weeks lineup and the data suggestions. That will obviously update when the latest
week's data is pulled into our calcs, but add a future view."

For every week after the current one, to the end of the fantasy season:
- each rostered player's projection that week on This week's basis (owner, 14 Dec 2026): the median if he
  plays x his chance that week (players[].weeks_shown, week_value.card_weeks), the number Start/Sit shows for
  the same player and week; the lineup is picked on it. Each week's total adds its starters' rows
  (week_total; owner, 28 Dec 2026, CLAUDE.md "Median, not mean"). Without a shown week, his rest-of-season weekly value (board players[].ros.weekly:
  the volume, K and DEF models, and for QBs model.qb_ros: his level now x how the QB component model rates
  that week's opponent and game), else the trade model's weekly value (trades.engine), 0 on a bye or a long
  absence (IR, PUP, suspended). A week his card prices for a chance of being back (ros.p_back, already in
  ros.weekly: chance x value) keeps that number and competes for a slot on it, like This week; under even
  odds he is "in doubt" and the chance shows beside him (coming.week_absence, coming.is_chance). Only a
  certain absence (bye, IR, ruled out: chance ~0) is "out" and never starts;
- the best legal lineup from those numbers (the most restrictive slots first, then the flex);
- the week's matchup and what it's worth (league_odds swing: opponent, win chance, playoff odds with a
  win or a loss; playoff weeks from playoff_swing);
- up to three suggestions: an unfillable slot (and a free agent who'd start), lineup changes from this
  week's lineup, close calls (one per slot). No per-week "must-win": the block carries the playoff path
  instead (league_sim.path_text: how many of my remaining win points get me in).

It reads only what the board already holds, so it updates on every build, and properly once the current
week's games are in the stats.

    future.future_block(board) -> board["future"]
"""
from __future__ import annotations

import bracket as BR
import delivery as DL
import lineup as LU
import status as AV
import week_value as WV
from coming import is_chance, week_absence
from sched_view import cell as sched_cell   # that week's opponent and its rank against his position
from model import say_cap, say_fit        # the one cap for a suggestion's line and its why
from weekkeys import wk_get, wk_has, wk_in, wk_items

LAST_WEEK = 17
CLOSE = 0.9          # a bench player within 10% of the starter he'd replace


def week_total(lineup: list) -> float:
    """A future week's Starters total: each starter's row number (proj: projection x chance, 0 on a bye or an
    absence) to 1 decimal as the page shows it, added up, so the band equals its rows (This week's rule,
    scripts/team_score.py)."""
    from team_score import r1
    return r1(sum(r1(l.get("proj") or 0.0) for l in lineup))


def short(name: str | None) -> str:
    """A player's last name: the shared rule (suggestions.last_name), so "Amon-Ra St. Brown" is
    "St. Brown" here as on every other line."""
    from suggestions import last_name
    return last_name(name) if name else ""


def shorts(names: list[str | None]) -> list[str]:
    """Each name short (surname), unless two in the list share it: those keep their full names
    (a hole reason read "Washington (...), Washington (out)" for two different Washingtons).
    The shared rule: suggestions.short_names."""
    from suggestions import short_names
    nm = short_names(names)
    return [nm(n) if n else short(n) for n in names]


def _and(xs: list[str]) -> str:
    return "" if not xs else xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]


def _more(xs: list[str], keep: int = 2) -> str:
    """A list that names its first players and counts the rest (suggestions._more)."""
    from suggestions import _more as more
    return more(xs, keep)


def _num(x) -> float | None:
    try:
        return None if x is None else float(x)
    except (TypeError, ValueError):
        return None


def week_projection(p: dict, w: int, engine: dict, bye: bool = False) -> tuple[float, str | None]:
    """(points, why he's out or None) for player p in week w, on This week's basis (owner, 14 Dec 2026):
    his card's shown week (players[].weeks_shown, week_value.card_weeks: the median if he plays x his chance that week,
    the number Start/Sit shows for the same player and week), else the card's own week (week_mean).
    The reasons (IR, a reserve list, a bye, coming.week_absence) are week_mean's."""
    v, why = week_mean(p, w, engine, bye)
    if _no_game(p, w, bye):
        return v, why                                       # IR, a reserve list, a bye: no game for him
    s = wk_get(p.get("weeks_shown"), w)
    if isinstance(s, dict) and _num(s.get("v")) is not None:
        return float(s["v"]), (None if why == "no projection" else why)
    return v, why


def _no_game(p: dict, w: int, bye: bool) -> str | None:
    """Why he has no game for me in week w whatever his number: a reserve list, my IR slot, a bye."""
    no = WV.no_game((p.get("injury") or {}).get("status"), p.get("slot") == "IR" or bool(p.get("on_ir")))
    if no:
        return no                                           # Start/Sit's next week reads the same rule
    if wk_in((p.get("ros") or {}).get("byes"), w) or bye:
        return "bye"
    return None


def week_mean(p: dict, w: int, engine: dict, bye: bool = False) -> tuple[float, str | None]:
    """(points, why he's out or None) for player p in week w on the card's own weeks: the mean, for sums
    (each future week's total, CLAUDE.md "Median, not mean").

    Source order: his rest-of-season week (ros.weekly), then the trade model's week (engine); "no
    projection" only when neither has one. Weeks are read through weekkeys, so the in-memory board
    (int keys) and the JSON board (str keys) give the same answer.
    A week his card prices under coming.P_BACK_AVAILABLE (ros.p_back: the chance he is back by it)
    keeps that number (already chance x value: never priced again, never zeroed) and says why he may
    miss it (coming.week_absence). split_reason tells a chance ("in doubt": he competes on that number)
    from a certainty ("out": best_lineup never starts him).
    bye: the board's bye grid says his team doesn't play (a card with no weeks of its own, read from
    the trades engine, never starts on his bye: Coming weeks counts him out that week)."""
    ros = p.get("ros") or {}
    no = _no_game(p, w, bye)
    if no:
        return 0.0, no
    # A later week's lineup is chosen on "if he plays" numbers (delivery.if_plays): the delivery factor
    # (ros.delivery) is for totals, gains and bids. An absence-priced card has only its priced weeks.
    weekly = DL.if_plays(ros)
    v = _num(wk_get(weekly, w))
    if v is None and engine:
        e = (engine.get("players") or {}).get(p.get("id")) or {}
        weeks = engine.get("weeks") or []
        if w in weeks and len(e.get("w") or []) > weeks.index(w):
            v = _num(e["w"][weeks.index(w)])
            if v is not None and e.get("d") and weeks:
                v = v / DL.delivery(e.get("p"), w - weeks[0])   # the engine's weeks are delivered
    if v is None and wk_has(weekly, w):
        return 0.0, "bye"                                   # listed with no value: no game that week
    if v is None:
        return 0.0, "no projection"
    return v, week_absence(p, w)


def split_reason(why: str | None) -> tuple[str | None, str | None]:
    """(out, doubt) from week_projection's reason: a reason that states a chance (coming.is_chance) is
    "in doubt" and leaves his priced number to compete; any other (bye, IR, out) is "out"."""
    return (None, why) if is_chance(why) else (why, None)


def healthy_number(p: dict, w: int, pts: float) -> float | None:
    """A player in doubt's number for week w if he plays: his shown week's (weeks_shown h, the median if he
    plays: week_value), else his priced week (chance x value) over the chance he is back by it (ros.p_back).
    Display only (owner, 3 Dec 2026: "Show healthy number with asterisk"): the row shows it, the lineup stays
    on the priced number. None when the card has no chance for that week, so the row keeps the priced number."""
    s = wk_get(p.get("weeks_shown"), w)
    if isinstance(s, dict) and _num(s.get("h")) is not None and _num(s.get("pp")) is not None and s["pp"] > 0:
        return round(float(s["h"]), 1)
    pb = _num(wk_get((p.get("ros") or {}).get("p_back"), w))
    if pb is None or not 0 < pb <= 1 or not pts:
        return None
    return round(pts / pb, 1)


def context(board: dict) -> dict:
    """What every week's pool reads from the board once: the trade engine (fallback values), each
    player's opponent by week and the bye grid."""
    opp, on_bye = {}, set()
    for r in (board.get("byes") or {}).get("rows") or []:
        for c in r.get("cells") or []:
            opp[(r.get("player_id"), c.get("week"))] = c.get("opp")
            if c.get("bye"):
                on_bye.add((r.get("player_id"), c.get("week")))
    return {"engine": (board.get("trades") or {}).get("engine") or {}, "opp": opp, "on_bye": on_bye}


def week_lineup(board: dict, w: int, slots: list[str], ctx: dict | None = None) -> tuple[list[dict], list[dict]]:
    """The lineup I'd set in later week w and its bench, on each player's priced number for that week
    (week_projection). The one method for a later week's lineup: Future lineups shows it and Coming
    weeks reads its needs from it."""
    ctx = ctx or context(board)
    pool = []
    for p in board.get("players") or []:
        if not p.get("id"):
            continue
        bye = (p["id"], w) in ctx["on_bye"]
        pts, why = week_projection(p, w, ctx["engine"], bye)
        out, doubt = split_reason(why)
        # proj: the shown number (This week's basis), what the lineup is picked on; mean: the card's week,
        # what the week's total sums (CLAUDE.md "Median, not mean").
        mv, mwhy = week_mean(p, w, ctx["engine"], bye)
        if mwhy == "no projection":
            # No card week (a QB with no rest of season): the shown week's mean x chance (week_value.card_weeks m),
            # never the median; the shown number only on a board without it.
            s = wk_get(p.get("weeks_shown"), w)
            mv = _num(s.get("m")) if isinstance(s, dict) and _num(s.get("m")) is not None else pts
        pool.append({"id": p["id"], "name": p.get("name"), "pos": p.get("pos"), "team": p.get("team"),
                     "proj": round(pts, 1), "mean": round(mv, 1),
                     "out": out, "opp": ctx["opp"].get((p["id"], w))})
        if doubt:
            pool[-1]["doubt"] = doubt
            h = healthy_number(p, w, pts)
            if h is not None:
                pool[-1]["healthy"] = h           # display only: the lineup is still chosen on proj
                # The chance behind it (ros.p_back for that week), for the row's asterisk in words
                # (owner, 4 Dec 2026: "We need an asterisk explainer in the dropdown for each player").
                s = wk_get(p.get("weeks_shown"), w)
                c = s.get("pp") if isinstance(s, dict) and s.get("pp") else wk_get(p["ros"]["p_back"], w)
                pool[-1]["chance"] = round(_num(c), 2)
        elif not out:
            # Priced by our model's chance of playing (a Questionable player next week, week_value.chance) with
            # no absence reason: the row says so, as one in doubt does, so a number under his healthy one
            # never shows without its chance (owner, 3 Dec 2026: "Show healthy number with asterisk").
            s = wk_get(p.get("weeks_shown"), w)
            pp = _num(s.get("pp")) if isinstance(s, dict) else None
            st = (p.get("injury") or {}).get("status")
            listed = bool(st) and not AV.is_healthy(st)
            if pp is not None and 0 < pp < 1 and _num(s.get("h")) is not None and (listed or pp < 0.5):
                from model import to_play
                pool[-1].update(doubt=f"{st if listed else 'In doubt'}: {to_play(pp, w)}",
                                healthy=round(float(s["h"]), 1), chance=round(pp, 2))
        sc = sched_cell(board.get("sched"), p.get("team"), p.get("pos"), w)   # display only
        if sc:
            pool[-1]["sched"] = sc
    return best_lineup(slots, pool)


def best_lineup(slots: list[str], pool: list[dict]) -> tuple[list[dict], list[dict]]:
    """The best lineup (lineup.py): the most restrictive slots first, each the best eligible player
    left. A player with a reason he's out that week (q["out"]) never starts, whatever his number."""
    ids = LU.best_lineup(slots, pool, lambda q: 0.0 if q.get("out") else q["proj"], above=0)
    by = {q["id"]: q for q in pool}
    lineup = [{"slot": s, **(by[i] if i is not None else {"id": None, "name": None, "pos": None, "proj": 0.0})}
              for s, i in zip(slots, ids)]
    bench = sorted(LU.bench(pool, ids), key=lambda q: -q["proj"])
    return lineup, bench


def split_ir(board: dict, bench: list[dict]) -> tuple[list[dict], list[dict]]:
    """(bench, ir): the week's bench without the players in my IR slot, and those players, so Future
    lineups shows Starters, Bench and IR as This week does (owner, 4 Dec 2026: "For future weeks: show the
    bench. Basically same view as lineup"). The IR slot is the board's (players[].slot "IR" or on_ir); the
    weekly values are week_lineup's, unchanged."""
    on_ir = {p.get("id") for p in board.get("players") or [] if p.get("slot") == "IR" or p.get("on_ir")}
    return [q for q in bench if q["id"] not in on_ir], [q for q in bench if q["id"] in on_ir]


def _matchup(board: dict, w: int) -> dict | None:
    lo = board.get("league_odds") or {}
    s = next((x for x in lo.get("swing") or [] if x.get("week") == w), None)
    if s:
        return {"opponent": s.get("opponent_name"), "win_prob": s.get("win_prob"),
                "playoff_if_win": s.get("playoff_if_win"), "playoff_if_lose": s.get("playoff_if_lose"),
                "last_if_win": s.get("last_if_win"), "last_if_lose": s.get("last_if_lose"), "playoff": False}
    s = next((x for x in lo.get("playoff_swing") or [] if x.get("week") == w), None)
    if s:
        return {"opponent": s.get("opponent_name"), "win_prob": s.get("win_prob"), "p_play": s.get("p_play"),
                "title_if_win": s.get("title_if_win"), "title_if_lose": s.get("title_if_lose"),
                "last_if_win": s.get("last_if_win"), "last_if_lose": s.get("last_if_lose"), "playoff": True}
    return None


def _pct(x) -> str:
    return "–" if x is None else f"{round(100 * x)}%"


def suggestions(w: int, lineup: list[dict], bench: list[dict], now_ids: set, mu: dict | None,
                targets: list[dict]) -> list[dict]:
    out = []
    # 1. A slot nobody can fill: say who's missing and who on waivers would start that week.
    for l in lineup:
        if l["id"] is None:
            ok = LU.eligible(l["slot"])
            gone = [q for q in bench if q["pos"] in ok and q.get("out")]
            fa = next((t for t in targets if t.get("pos") in ok and any(
                x.get("starts") and int(x.get("week", -1)) == w for x in (t.get("importance") or {}).get("weeks") or [])), None)
            # Only a certainty (a bye, IR, ruled out) leaves a slot empty: a chance competes on its
            # priced number (split_reason), so whoever is named here can't play.
            def who(reasons: bool) -> str:
                named = [n + (' (' + q['out'] + ')' if reasons else '') for n, q in zip(shorts([q['name'] for q in gone]), gone)]
                return f"{_and(named)} can't play" if named else "Nobody on your roster can play it"
            # Over the cap, the free agent's clause shortens and goes first (the line already says
            # "claim him"), then the reasons in brackets; who is missing always stays.
            claim = (f"; {fa['name']} would start for you that week", f"; {short(fa['name'])} would start that week") \
                if fa else ("", "")
            out.append({"text": f"No {l['slot']} for Week {w}" + (f": claim {short(fa['name'])}" if fa else ": look on waivers"),
                        "why": say_fit(who(True) + claim[0], who(True) + claim[1], who(True), who(False) + claim[1],
                                       who(False), stop=False),
                        "priority": 1, "kind": "hole"})
    # 2. Changes from this week's lineup.
    ins = [l for l in lineup if l["id"] and l["id"] not in now_ids]
    outs = [q for q in bench if q["id"] in now_ids]
    if ins or outs:
        start = [f"{short(l['name'])} at {l['slot']}" for l in ins]
        names = shorts([q["name"] for q in outs])
        sit = [n + (f" ({q.get('out') or q.get('doubt')})" if q.get("out") or q.get("doubt") else "")
               for n, q in zip(names, outs)]
        line = lambda start, sit: ("Start " + start if start else "") + ("; " if start and sit else "") + \
            (("bench " if start else "Bench ") + sit if sit else "")  # noqa: E731
        ins_ = [short(l["name"]) for l in ins]
        # Whole within the cap: the reasons in brackets give way first, then the slots, then each
        # list names two and counts the rest (the same last step as this week's line).
        text = say_fit(line(_and(start), _and(sit)), line(_and(start), _and(names)), line(_and(ins_), _and(names)),
                       line(_more(ins_), _more(names)), stop=False)
        why = ("Projected: " + ", ".join(f"{short(l['name'])} {l['proj']:.1f}" for l in ins)
               + (" vs " + ", ".join(f"{short(q['name'])} {q['proj']:.1f}" for q in outs if not q.get("out")) if
                  any(not q.get("out") for q in outs) else ""))
        out.append({"text": text, "why": why + ". Changes from this week's lineup.", "priority": 2, "kind": "lineup"})
    # 3. Close calls (a bench player within 10% of the weakest starter he could replace), closest
    #    first, one per slot (owner, 30 Nov: Williams or Daniels in Week 13 was hidden behind a
    #    closer TE call).
    calls = {}
    moved = {l["id"] for l in ins} | {q["id"] for q in outs}     # already in the change line
    for q in bench:
        if q.get("out") or q["proj"] <= 0 or q["id"] in moved:
            continue
        pool = [l for l in lineup if l["id"] and LU.can_start(q["pos"], l["slot"])]
        if not pool:
            continue
        weak = min(pool, key=lambda l: l["proj"])
        if weak["id"] in moved:
            continue
        gap = weak["proj"] - q["proj"]
        if weak["proj"] > 0 and q["proj"] >= CLOSE * weak["proj"] and (weak["slot"] not in calls or gap < calls[weak["slot"]][0]):
            calls[weak["slot"]] = (gap, weak, q)
    for _, weak, q in sorted(calls.values(), key=lambda x: x[0])[:3]:
        alts = sum(1 for x in bench if not x.get("out") and x["proj"] > 0 and x["id"] not in moved
                   and LU.can_start(x["pos"], weak["slot"]))
        out.append({"text": LU.close_call_line(weak["slot"], short(weak["name"]), short(q["name"]), alts),
                    "why": f"{short(weak['name'])} {weak['proj']:.1f}" + (f" ({weak['opp']})" if weak.get("opp") else "")
                           + f" vs {short(q['name'])} {q['proj']:.1f}" + (f" ({q['opp']})" if q.get("opp") else "")
                           + " projected; check news before the lock",
                    "priority": 3, "kind": "close_call"})
    out.sort(key=lambda x: x["priority"])
    # The cap is a rule for every line and why here (model.say_cap), whatever a rule above wrote.
    return [{**x, "text": say_cap(x["text"], stop=False), "why": say_cap(x["why"])} for x in out[:3]]


def future_block(board: dict) -> dict | None:
    now = board.get("week")
    players = [p for p in board.get("players") or [] if p.get("id")]
    if not now or not players:
        return None
    slots = LU.starting_slots((board.get("league") or {}).get("roster_positions")) \
        or [l.get("slot") for l in board.get("lineup") or [] if l.get("slot")]
    if not slots:
        return None
    now_ids = {l.get("player_id") for l in board.get("lineup") or [] if l.get("player_id")}
    targets = (board.get("waivers") or {}).get("targets") or []
    ctx = context(board)
    last = max([LAST_WEEK] + [k for p in players for k, _ in wk_items((p.get("ros") or {}).get("weekly"))])
    weeks, no_game = [], []
    bw = (board.get("bracket") or {}).get("weeks")
    for w in range(now + 1, last + 1):
        if not BR.plays(bw, w):        # a playoff bye or a season over (bracket.py): no lineup to set
            no_game.append({"week": w, "why": BR.no_game_reason(wk_get(bw, w))})
            continue
        lineup, bench = week_lineup(board, w, slots, ctx)
        mu = _matchup(board, w)
        bn, ir = split_ir(board, bench)
        weeks.append({"week": w, "playoff": bool(mu and mu.get("playoff")) or w >= 15,
                      # the Starters total is the rows' numbers added up, each as the page shows it (owner,
                      # 28 Dec 2026: "Is should be pulled from one source"; team_score.r1), as This week's band
                      "total": week_total(lineup), "lineup": lineup, "bench": bn, "ir": ir,
                      "matchup": mu,
                      "suggestions": suggestions(w, lineup, bench, now_ids, mu, targets)})
    if not weeks:
        return None
    L = board.get("league_odds") or {}
    try:
        import league_sim
        path = league_sim.path_text(L.get("path"), L.get("median_game", True))
    except Exception:  # noqa: BLE001
        path = None
    return {"from_week": now, "weeks": weeks, "path": path, **({"no_game": no_game} if no_game else {}),
            # The card's one line; how the numbers are made is in How this works (index.html).
            "note": f"These update once Week {now}'s games are in."}
