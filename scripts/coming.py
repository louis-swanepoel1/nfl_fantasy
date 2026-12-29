"""Coming weeks: what each position needs, week by week, from byes and injuries
(standard library only). Replaces the Byes tab (owner, Nov 2026: "a future looking
segment for what is needed per position based on byes").

For every week from now to Week 17 it counts the rostered players who can play at
each lineup position (not on bye, not out long term: IR, PUP, NFI, suspended, the
COVID list, not on the active roster or did not report (status.is_long_term), and
not Out or Doubtful in the current week) against the slots the league's lineup
needs, flex included, and names the starters who are missing. Weeks 15-17 also list every starter's playoff opponent.
With the build's schedule table on the board (board["sched"], scripts/sched_view.py), a missing starter
carries that week's cell ("sched") and each playoff opponent its home/away, rank against his position
and the games behind it. Display only: no count or text here reads them.

A later week reads the player's card (Dec 2026): his rest of season carries the chance he is back by
each week (ros.p_back, set once by waivers.priced_ros: returns.py's curve, else the curve by
status), already in his weekly number (chance x value). Only a certain absence (a bye, IR or a
reserve list, out with a chance of ~0: "out") counts him as missing. A chance above that leaves him a
body: the week's lineup is chosen on the priced numbers (future.week_lineup, as This week's is), and
a starter in it under even odds (week_absence's reason states the chance, is_chance) is named "in
doubt" with his chance, not as a need. This week reads This week's lineup the same way: a starter
listed Out or Doubtful with a chance of playing (p_play) above 0 is in doubt, not missing. Future
lineups reads the same functions, so the two views agree week by week.

Where it starts (week timing audit D9, Dec 2026). The current week counts only while it can still
change: once every one of my starters' games has kicked off (my lineup for it is locked), or the
week is over (board.clock, else my players' kickoffs), "No spare at TE" would be advice nobody can
use, so the block starts at the next week (`from_week`, `skipped`). While only some of my starters
have played, the week stays, and says so (`partial`, `note`): a pickup can still cover a starter
whose game is to come, or an empty starting spot or one on bye while a game of the week is still
to come (review M2). `at` is the clock, passed in (default: board.clock.built, else generated_at); the wall
clock is never read.

    coming.coming_block(board, at=None) -> board["coming"]
    coming.score_note(board)  -> this week's played note from board.score (the build calls it after the score)
"""
from __future__ import annotations

from datetime import datetime

import bracket as BR
import gameclock as GC
import lineup as LU
import status as AV
from sched_view import cell as sched_cell
from weekkeys import wk_get

BASE = ("QB", "RB", "WR", "TE", "K", "DEF")
PLAYOFF_WEEKS = (15, 16, 17)
# A later week whose chance he is back by it is under this names him "in doubt" with that chance
# (week_absence's reason). It decides only the words: his number that week stays the priced one
# (value x chance), he competes for a slot on it, and he is a body unless the chance is ~0.
P_BACK_AVAILABLE = 0.5
SURE_OUT = 0.005     # a chance this small is a certain absence ("out")


def week_absence(p: dict, week: int) -> str | None:
    """Why the card says he likely misses `week` (a week after the current one), or None: from
    ros.p_back, read through weekkeys so the JSON board gives the same answer."""
    pb = (p.get("ros") or {}).get("p_back")
    v = wk_get(pb, week) if pb else None
    try:
        v = None if v is None else float(v)
    except (TypeError, ValueError):
        return None
    if v is None or v >= P_BACK_AVAILABLE:
        return None
    if v <= SURE_OUT:
        return "out"                     # certain, whatever the reason he is out
    hurt = hurt_reason(p, week, v)
    if hurt:
        return hurt
    from model import back_by
    return f"Out: {back_by(v, week)}"


def is_chance(reason: str | None) -> bool:
    """Does this reason state a chance, not a certainty? "Out: 24% back by Week 14" and "Hurt in
    Week 12 (knee): ..." do (week_absence, hurt_reason); "bye", "IR" and "out" don't. So a view can
    say "can't play" only of the certain ones."""
    return bool(reason) and (reason.startswith("Hurt in Week") or (reason.startswith("Out: ") and "% back by " in reason))


def hurt_reason(p: dict, week: int, v: float | None = None) -> str | None:
    """The reason for a player hurt in the game just played whose week's injury report has not ruled
    yet (ros.absence_rule.hurt, set by waivers.priced_ros: returns.HURT): "Hurt in Week 12
    (concussion): 46% to play Week 13", the chance in the page's one wording, the per cent his card
    shows (model.to_play, model.back_by; never "about 1 in 2" beside a card's 46%). None for anyone
    else. v: the chance he is back by `week` (ros.p_back). This week (v None): the curve's first game
    when he has played this week's game is not this week; when it is this week and priced by today's
    status (hurt.now), "counts as Out until the report rules", with no chance the number doesn't use."""
    rule = (p.get("ros") or {}).get("absence_rule") or {}
    hurt = rule.get("hurt")
    if not hurt:
        return None
    from model import back_by, to_play
    from returns import body_words
    games = [int(g) for g in hurt.get("games") or []]
    head = f"Hurt in Week {hurt.get('week')} ({body_words(hurt.get('body'), hurt.get('body_text'))})"
    if v is None:
        if games and week != games[0]:
            return None      # he has played this week's game: the hurt curve is about the next one
        if hurt.get("now"):
            # This week's number is the matrix's (today's status), not the curve's: say so, with no
            # chance the number doesn't use (returns.hurt_text `now`).
            return f"{head}: counts as {hurt['now']} until the report rules"
        curve = hurt.get("curve") or []
        v = curve[0] if curve else None
    if v is None:
        return None
    return f"{head}: " + (to_play(float(v), week) if games and week <= games[0] else back_by(float(v), week))


def _unavailable(p: dict, week: int, now: int, bye: bool) -> str | None:
    if bye:
        return "bye"
    st = (p.get("injury") or {}).get("status")
    if AV.is_long_term(st) or p.get("slot") == "IR" or p.get("on_ir"):
        return AV.reason(st) if AV.is_long_term(st) else "IR"
    if week == now and AV.expected_out(st):
        return hurt_reason(p, week) or AV.reason(st)
    if week > now:
        return week_absence(p, week)
    return None


def _doubt_now(p: dict, week: int, why: str) -> str | None:
    """This week: why a player listed Out or Doubtful is in doubt, or None when he is missing. The
    one rule This week's lineup uses (model.hurt_pending, behind model._available): only a player
    hurt in his last game and not ruled on yet, with a chance above 0, is in doubt; a plain Out or
    Doubtful stays missing, as This week leaves him out."""
    from model import hurt_pending, to_play
    if not hurt_pending(p):
        return None
    if is_chance(why):
        return why
    return f"{why[:1].upper() + why[1:]}: {to_play(float(p.get('p_play')), week)}"


def _chance(why: str) -> str:
    """The chance in a reason: "Hurt in Week 12 (knee): 46% to play Week 13" -> "46% to play Week 13"."""
    return why.rsplit(": ", 1)[-1]


def classify(p: dict, week: int, now: int, bye: bool) -> tuple[str | None, str | None]:
    """(why he is missing, why he is in doubt) for player p in `week`; at most one is set. Missing:
    a certain absence (a bye, IR or a long-term list, ruled out with a chance of ~0). In doubt: any
    other reason, a chance of playing above ~0; he stays a body and his number is the priced one."""
    why = _unavailable(p, week, now, bye)
    if not why or why == "bye" or AV.is_long_term((p.get("injury") or {}).get("status")) \
            or p.get("slot") == "IR" or p.get("on_ir"):
        return why, None
    maybe = _doubt_now(p, week, why) if week <= now else (why if is_chance(why) else None)
    return (None, maybe) if maybe else (why, None)


def _ts(v) -> datetime | None:
    if isinstance(v, str) and v:
        try:
            return datetime.fromisoformat(v.replace("Z", "+00:00"))
        except ValueError:
            return None
    return None


def week_state(board: dict, now: datetime | None) -> dict:
    """Where the board's week stands for my lineup, from the clock (D9):
      locked   every starter who has a game has kicked off (None starters with a game: not locked)
      over     the week's last game is final (board.clock.kickoffs, else my players' kickoffs)
      played / starters   how many of my starters with a game have kicked off, of how many
      open     starting spots empty or on bye that a game still to come could fill (0 when none is to come)"""
    if now is None:
        return {"locked": False, "over": False, "played": 0, "starters": 0}
    players = board.get("players") or []
    kos = [_ts(p.get("kickoff_utc")) for p in players if p.get("slot") not in LU.BENCH_SLOTS and p.get("slot")]
    kos = [k for k in kos if k]
    played = sum(1 for k in kos if GC.kicked_off(k, now))
    clock = board.get("clock") or {}
    clock_map = {t: k for t, k in ((t, _ts(v)) for t, v in (clock.get("kickoffs") or {}).items()) if k}
    clock_ko = list(clock_map.values())
    week_kos = clock_ko or [k for k in (_ts(p.get("kickoff_utc")) for p in players) if k]
    # An empty starting spot, or a starter on bye, can still take a player from a game still to come
    # (review M2): the lineup isn't locked while one is open and a game of the week hasn't kicked off.
    slots = LU.starting_slots((board.get("league") or {}).get("roster_positions")) \
        or [l.get("slot") for l in board.get("lineup") or [] if l.get("slot")]
    open_spots = max(0, len(slots) - len(kos))
    to_come = any(not GC.kicked_off(k, now) for k in week_kos)
    fillable = open_spots if to_come else 0
    # Over: every game final, confirmed (a game the build saw not complete is still on: gameclock.open_teams).
    over = GC.week_over(clock_map, now, GC.open_teams(clock)) if clock_map else GC.week_over(week_kos, now)
    return {"locked": bool(kos) and played == len(kos) and not fillable, "over": over,
            "played": played, "starters": len(kos), "open": fillable}


def coming_block(board: dict, at: datetime | None = None) -> dict | None:
    by = board.get("byes") or {}
    weeks = by.get("weeks") or []
    if not weeks:
        return None
    now = board.get("week") or weeks[0]          # the board's week (the clock is `at`)
    if at is None:
        at = _ts((board.get("clock") or {}).get("built")) or _ts(board.get("generated_at"))
    st = week_state(board, at)
    skip_now = st["locked"] or st["over"]
    players = {p["id"]: p for p in board.get("players") or [] if p.get("id")}
    slots = LU.starting_slots((board.get("league") or {}).get("roster_positions")) \
        or [l.get("slot") for l in board.get("lineup") or [] if l.get("slot")]
    if not slots:
        return None
    need = {pos: sum(1 for s in slots if s == pos) for pos in BASE}
    flex = [LU.eligible(s) for s in slots if len(LU.eligible(s)) > 1 and set(LU.eligible(s)) <= set(BASE)]
    flex_words = "/".join(p for p in BASE if any(p in f for f in flex))      # the positions a flex slot takes
    rows = [r for r in by.get("rows") or [] if r.get("pos") in BASE]
    tab = board.get("sched")
    now_ids = {l.get("player_id") for l in board.get("lineup") or [] if l.get("player_id")}
    import future
    fctx = future.context(board)
    out_weeks = []
    skipped = None
    no_game = []
    bw = (board.get("bracket") or {}).get("weeks")
    for i, w in enumerate(weeks):
        if not BR.plays(bw, w):        # a playoff bye or a season over (bracket.py): nothing to cover
            no_game.append({"week": w, "why": BR.no_game_reason(wk_get(bw, w))})
            continue
        if w == now and skip_now:
            skipped = {"week": w, "why": (f"Week {w} is over" if st["over"] else
                                          f"Week {w}: every starter's game has kicked off, so the lineup is locked")}
            continue
        avail, missing, doubt = {pos: [] for pos in BASE}, [], []
        # Who starts that week: This week's lineup now, else the lineup on that week's priced numbers.
        starts = now_ids if w <= now else {l["id"] for l in future.week_lineup(board, w, slots, fctx)[0] if l.get("id")}
        for r in rows:
            cell = (r.get("cells") or [])[i] if i < len(r.get("cells") or []) else {}
            why, maybe = classify(players.get(r.get("player_id"), {}), w, now, bool(cell.get("bye")))
            if maybe:
                # A chance of playing: a body, as in the lineup; named only if that week's lineup starts him.
                avail[r["pos"]].append(r["name"])
                if r.get("player_id") in starts:
                    doubt.append({"name": r["name"], "pos": r["pos"], "why": maybe})
            elif why:
                if r.get("starter"):
                    missing.append({"name": r["name"], "pos": r["pos"], "why": why})
                    sc = sched_cell(tab, r.get("team"), r.get("pos"), w)
                    if sc:
                        missing[-1]["sched"] = sc
            else:
                avail[r["pos"]].append(r["name"])
        positions = []
        spare = {pos: len(avail[pos]) - need[pos] for pos in BASE}
        for pos in BASE:
            if not need[pos]:
                continue
            have = len(avail[pos])
            state = "short" if have < need[pos] else ("thin" if have == need[pos] and pos in ("RB", "WR", "TE") else "ok")
            positions.append({"pos": pos, "need": need[pos], "have": have, "state": state,
                              "out": [m["name"] for m in missing if m["pos"] == pos]})
        # Flex: what's left at the eligible positions after the base slots.
        if flex:
            left = sum(max(0, spare[p]) for p in set(x for f in flex for x in f))
            have = left
            positions.append({"pos": "FLEX", "need": len(flex), "have": have,
                              "state": "short" if have < len(flex) else ("thin" if have == len(flex) else "ok"),
                              "out": []})
        short = [x for x in positions if x["state"] == "short"]
        if short:
            text = "Need " + ", ".join(f"{x['need'] - x['have']} {flex_words if x['pos'] == 'FLEX' else x['pos']}"
                                       for x in short)
        elif any(x["state"] == "thin" for x in positions):
            text = "Covered, no spare at " + ", ".join(x["pos"] for x in positions if x["state"] == "thin")
        else:
            text = "Covered"
        if missing:
            text += ": " + ", ".join(f"{m['name']} ({m['why']})" for m in missing)
        if doubt:
            # Its own sentence, with his position: a need line is about its own position (review,
            # 2 Dec: "Need 1 DEF: Jets (bye); in doubt: Watson" read as if Watson were the DEF).
            from future import shorts
            from model import say_cap
            text = say_cap(text + ".", "In doubt: " + ", ".join(
                f"{n} ({m['pos']}, {_chance(m['why'])})" for n, m in zip(shorts([m["name"] for m in doubt]), doubt)),
                stop=False)
        row = {"week": w, "playoff": w in PLAYOFF_WEEKS, "positions": positions,
               "missing": missing, "doubt": doubt, "short": bool(short), "text": text}
        out_weeks.append(row)
    def rank_of(r: dict, week) -> dict:
        sc = sched_cell(tab, r.get("team"), r.get("pos"), week) or {}
        return {k: sc[k] for k in ("home", "rank", "games") if k in sc}

    playoffs = [{"name": r["name"], "pos": r["pos"], "starter": bool(r.get("starter")),
                 "opps": [{"week": c["week"], "opp": None if c.get("bye") else c.get("opp"), **rank_of(r, c["week"])}
                          for c in r.get("cells") or [] if c.get("week") in PLAYOFF_WEEKS and BR.plays(bw, c["week"])]}
                for r in rows]
    playoffs.sort(key=lambda x: (not x["starter"], BASE.index(x["pos"]) if x["pos"] in BASE else 9))
    first = next((x for x in out_weeks if x["short"]), None)
    return score_note(board, {"weeks": out_weeks, "playoffs": playoffs, "slots": slots,
            "from_week": out_weeks[0]["week"] if out_weeks else None, "skipped": skipped,
            **({"no_game": no_game} if no_game else {}),
            "summary": (f"Week {first['week']}: {first['text']}" if first else
                        f"Every lineup spot is covered through Week {out_weeks[-1]['week']}." if out_weeks else
                        "No games left this season.")}, at)


def score_note(board: dict, block: dict | None = None, at: datetime | None = None) -> dict | None:
    """This week's "N of your M starters have played; Week W still counts for the K to come" (partial, note) from
    board.score, the team score's own count (team_score.side: played_me, left_me; owner, 28 Dec 2026: "Is should
    be pulled from one source"). No board.score, or none of my starters played: no note. Every starter with a
    game played and the week not locked: the empty spots a later game can fill (week_state's open). Called by
    coming_block and again by the build once board.score is written (model.build_board). block: default
    board["coming"]; returned."""
    block = board.get("coming") if block is None else block
    row = next((r for r in (block or {}).get("weeks") or [] if r.get("week") == board.get("week")), None)
    if row is None:
        return block
    row.pop("partial", None)
    row.pop("note", None)
    sc = board.get("score") or {}
    played, left = sc.get("played_me") or 0, len(sc.get("left_me") or [])
    if not played:
        return block
    row["partial"] = True
    if left:
        row["note"] = (f"{played} of your {played + left} starters have played; "
                       f"Week {row['week']} still counts for the {left} to come")
    else:
        if at is None:
            at = _ts((board.get("clock") or {}).get("built")) or _ts(board.get("generated_at"))
        n = week_state(board, at)["open"]
        row["note"] = (f"Every starter with a game has played; a player from a later game can "
                       f"still fill {'an empty spot' if n == 1 else f'{n} empty spots'}")
    return block
