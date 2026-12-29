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
- Key teammate in doubt (owner, 8 Dec 2026, the "Vaki case": "Gibbs went down with an injury and the
  rb2 of lions will definitely have so much work"): a key teammate (KEY_SHARE: 20%+ of the targets or
  40%+ of the carries) listed Questionable (an unknown listing counts as questionable, status.py), or hurt
  in the game just played with no ruling yet (model.hurt_pending), whose game is still to come. His
  group's best free agents surface beside the teammate-out ones. Our model's number is untouched (the
  with/without mix already prices him, scripts/with_without.py). Its own measured rate, never the Out
  sign's (reports/q_backup.md, scripts/research_q_backup.py, 2021-26 point in time): the starter missed
  20% (Questionable) / 44% (hurt) of the time; his best free-agent backup was a usable start 17% / 14%
  of the time (25% / 21% when the starter sat), level with a free agent with no sign (18%). Doubtful is
  expected out (status.expected_out) and stays on the teammate-out sign: never both.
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

import delivery as DL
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
# Key teammate in doubt (reports/q_backup.md): the share of events in which his best free-agent backup
# was a usable start (that week's RB24 / WR36 / TE12 score or better), and how often the starter missed.
# A different measure from RATE's "beat his level": the history line says which.
DOUBT_RATE = {
    "questionable": {"usable": 0.17, "missed": 0.20, "usable_if_missed": 0.25, "n": 381},
    "hurt": {"usable": 0.14, "missed": 0.44, "usable_if_missed": 0.21, "n": 110},
}
DOUBT_BASE = 0.18            # a free agent's best backup with no sign at all, the same measure
# The page's label for a row's rate: "hit N%" (beat his level) for every sign but the in-doubt one, whose
# rate is a usable start (index.html spikeRow reads the row's rate_label).
RATE_LABEL = "usable start"
MAX_ROWS = 6
UNSCORED = ("mate_doubt",)   # signs left out of score(): not a "beat his level" rate
# A key teammate out (his share of the targets / carries over the last four team games)
# always surfaces up to KEY_PER_MATE free agents who gain, beyond MAX_ROWS (at most
# MAX_KEY_ROWS more, the biggest roles out first). A WR1 out moves +28% targets to the WR2 and +15% to the TE1
# (reports/own_model.md), but who is "WR2" among free agents isn't clear, so it is the ones
# our projection this week rates best.
KEY_SHARE = {"WR": 0.20, "TE": 0.20, "RB": 0.40}
KEY_PER_MATE = 3
MAX_KEY_ROWS = 12


THIS_WEEK_CODES = ("mate_out", "mate_doubt", "new_qb")   # triggers about this week's game (a teammate out for it, a new QB starting it)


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
      over     his game is final (gameclock.game_over, confirmed by c["game_confirmed"]); False when unknown
    now is passed in, never read from the wall clock."""
    ko = _ko(c.get("kickoff_utc"))
    if now is None:
        return {"played": None, "over": False}
    return {"played": GC.kicked_off(ko, now), "over": GC.game_over(ko, now, c.get("game_confirmed"))}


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
                        "text": f"{recent:.0%} of the {what} in his last two games"})
    mates = [m for m in c.get("mates_out") or [] if not m.get("doubt") and (m.get("share") or 0) >= MATE_SHARE[pos]]
    if mates and not over:
        m = max(mates, key=lambda x: x["share"])
        what = "carries" if pos == "RB" else "targets"
        more = f" (and {len(mates) - 1} more)" if len(mates) > 1 else ""
        out.append({"code": "mate_out", "rate": RATE["mate_out"][pos],
                    "text": f"{m['name']} ({m['share']:.0%} of the {what}) is {m.get('status') or 'out'}{more}"})
    dm = key_doubts(c)
    if dm:
        m = max(dm, key=lambda x: x["share"])
        out.append({"code": "mate_doubt", "rate": DOUBT_RATE[m.get("doubt") or "questionable"]["usable"],
                    "text": doubt_text(m, pos), "kind": m.get("doubt")})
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
    # The in-doubt sign's rate is a different measure (a usable start, level with no sign at all:
    # reports/q_backup.md), so it adds nothing to the step-up chance; its rows surface by their own rule.
    rated = [x for x in trig if x["rate"] and x.get("code") not in UNSCORED]
    miss = 1.0
    for x in rated:
        miss *= 1.0 - x["rate"]
    s = 1.0 - miss if rated else 0.0
    t = trending or 0
    if t >= TREND_MIN:
        s += 0.05 * min(2.0, math.log10(t / TREND_MIN) + 1)
    return round(s, 3)


def key_mates(c: dict) -> list[dict]:
    """His teammates out who held a key role (KEY_SHARE of the targets or carries)."""
    pos = c.get("pos")
    if pos not in KEY_SHARE or c.get("game_over"):
        return []
    return [m for m in c.get("mates_out") or [] if not m.get("doubt") and (m.get("share") or 0) >= KEY_SHARE[pos]]


def key_doubts(c: dict) -> list[dict]:
    """His key teammates in doubt (mates_out's doubt rows: Questionable or an unknown listing, or hurt
    in the game just played and not ruled on yet), while their game is still to come. Once it kicks off
    (game_started, from the clock) the sign stops; one cleared or ruled out is no longer a doubt row."""
    pos = c.get("pos")
    if pos not in KEY_SHARE or c.get("game_over") or c.get("game_started"):
        return []
    return [m for m in c.get("mates_out") or [] if m.get("doubt") and (m.get("share") or 0) >= KEY_SHARE[pos]]


def doubt_text(m: dict, pos: str) -> str:
    what = "carries" if pos == "RB" else "targets"
    return f"{m['name']} ({m['share']:.0%} of the {what}) is {m.get('status') or 'in doubt'}, so his backups could start"


def doubt_history(kind: str | None) -> str:
    """The doubt sign's own measured record (reports/q_backup.md), never the Out sign's."""
    r = DOUBT_RATE[kind or "questionable"]
    who = "Key starters listed Questionable" if (kind or "questionable") == "questionable" \
        else "Key starters hurt in their last game, not yet ruled on,"
    # The usable-start rate itself is on the row's signs line (rate, labelled RATE_LABEL): not repeated here.
    # DOUBT_BASE is at or above every DOUBT_RATE usable rate, hence "no more often".
    return (f"{who} missed {round(r['missed'] * 100)}% of the time. Their best free-agent backup was a usable "
            f"start no more often than a free agent with no sign; {round(r['usable_if_missed'] * 100)}% of the "
            f"time when the starter sat")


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
    cands = [{**c, "game_over": clock(c, now)["over"], "game_started": clock(c, now)["played"] is True}
             for c in cands or []]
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
            "history": (doubt_history(lead.get("kind")) if lead["code"] == "mate_doubt"
                        else f"Players with this sign beat their level over the next 4 games {round(lead['rate'] * 100)}% of the time"
                        if lead.get("rate") else "No history to test market interest alone"),
            "rate": lead.get("rate"), "rate_label": RATE_LABEL if lead["code"] == "mate_doubt" else None,
            "ros": c.get("ros"), "ros_if_plays": c.get("ros_if_plays", c.get("ros")),
            "this_week": None if played else c.get("this_week"),
            "this_week_played": played, "value_from_week": vfw, "value_from": vf,
            "kickoff_utc": c.get("kickoff_utc"), "trending": c.get("trending"),
            "is_target": bool(c.get("is_target")), "availability": c.get("availability"),
            "key_mate_out": None, "key_mate_doubt": None,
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
                r["key_mate_out"] = {"name": mate, "share": m["share"], "status": m.get("status"),
                                     "games_out": m.get("games_out")}   # display only (mate_list's since)
            if r not in keep:
                keep.append(r)
    # Key teammate in doubt: the same surfacing, per (team, teammate), for rows no key teammate out
    # already surfaced through him (one listing per teammate: a Doubtful one is out, never both).
    dgroups: dict = {}
    for c in cands:
        for m in key_doubts(c):
            grp = "RB" if c["pos"] == "RB" else "REC"
            dgroups.setdefault((c.get("team"), m["name"], grp), (m["share"], []))[1].append(c)
    for (team, mate, _), (_, cs) in sorted(dgroups.items(), key=lambda kv: (-kv[1][0], kv[0][0] or "", kv[0][1])):
        cs.sort(key=lambda c: -((c.get("this_week") or 0.0) + 1e-3 * (c.get("ros") or 0.0)))
        for c in cs[:KEY_PER_MATE]:
            r = by_id.get(c.get("id"))
            if r is None:
                continue
            m = next(x for x in key_doubts(c) if x["name"] == mate)
            if r.get("key_mate_doubt") is None or m["share"] > r["key_mate_doubt"]["share"]:
                r["key_mate_doubt"] = {"name": mate, "share": m["share"], "status": m.get("status"),
                                       "kind": m.get("doubt")}
            if r not in keep:
                keep.append(r)
    # Possible new starters lead (owner, 11 Dec 2026: "One player that will start or could break out
    # and become a starter should be prioritised"): a free agent whose role opens (a key teammate out
    # or gone) ranks ahead of every other reason, by the sign's hit rate x the role's size; his row
    # leads with that reason. The rest keep their order (score, then rest of season).
    for r in keep:
        tr = triggers({**next(c for c in cands if c.get("id") == r["player_id"])})
        mt = next((x for x in tr if x["code"] == "mate_out"), None)
        md = next((x for x in tr if x["code"] == "mate_doubt"), None)
        if mt is not None:
            r["why"], r["rate"], r["rate_label"] = mt["text"], mt["rate"], None
            r["history"] = f"Players with this sign beat their level over the next 4 games {round(mt['rate'] * 100)}% of the time"
        elif md is not None and r.get("key_mate_doubt"):
            r["why"], r["rate"], r["rate_label"] = md["text"], md["rate"], RATE_LABEL
            r["history"] = doubt_history(r["key_mate_doubt"].get("kind"))
    # A row whose only reason is a key teammate in doubt is listed only when it is one of his group's
    # best KEY_PER_MATE (key_mate_doubt): never a fourth backup, never one the surfacing passed over.
    rows = [r for r in rows if r.get("key_mate_doubt") or set(r["codes"]) - {"trending"} != {"mate_doubt"}]
    # The same rows as before (the best n by score, plus the openings up to MAX_KEY_ROWS more), in the
    # new order.
    out = rows[:n]
    for r in keep:
        if r not in out and len(out) < n + MAX_KEY_ROWS:
            out.append(r)
    # Order: a key teammate out (his role opens), then a key teammate in doubt (it may open), then the
    # rest; within the first two by the sign's rate x the role's size.
    def opening(r):
        k = r["key_mate_out"] or r["key_mate_doubt"]
        return -((r["rate"] or 0.0) * k["share"]) if k else -r["score"]
    out.sort(key=lambda r: (0 if r["key_mate_out"] else 1 if r["key_mate_doubt"] else 2, opening(r), -(r["ros"] or 0.0)))
    return out


MATE_ONLY = frozenset({"mate_out"})    # the signs that alone send a key-teammate-out row to the Teammate out list


def split_mate_out(rows: list[dict]) -> tuple[list[dict], list[dict]]:
    """rank()'s rows as (gamble_rows, mate_rows) (owner, 24 Dec 2026: the Teammate out list, folded on Waivers).
    A row a key teammate out surfaced (key_mate_out) whose only sign beyond trending is that teammate out goes
    to mate_rows; one with another sign too (snap, usage, new QB, a teammate in doubt) stays in gamble_rows and
    is not repeated. No player is in both; rows in doubt only are untouched; both keep rank()'s order, so the
    gamble list is what it showed before minus the rows that moved (no row cut before comes back)."""
    gamble, mate = [], []
    for r in rows or []:
        only = set(r.get("codes") or ()) - {"trending"}
        (mate if r.get("key_mate_out") and only and only <= MATE_ONLY else gamble).append(r)
    return gamble, mate


MATE_LINE = "{mate} out · beats our number {pct}% of the time"


def mate_list(rows: list[dict]) -> list[dict]:
    """board.waivers.mate_out: the Teammate out rows (split_mate_out's mate_rows), display fields only.
    Order: WR/TE before RB, then the largest role out first, our number this week, name. Each row's line is
    "<teammate> out · beats our number N% of the time", N from scripts/mate_out_rates.py for his group and the
    games since the teammate went out (since = 1 + the games he has missed in a row, mates_out's games_out;
    unknown: the group's all-games rate); "<teammate> out" alone where the group has no rate. The same form
    under 50%. Shared surnames among these names read in full (suggestions.short_names). Nothing decides on
    it: no projection, rank, bid, drop or suggestion reads it."""
    import mate_out_rates as MR
    from model import say_cap
    from suggestions import short_names
    rows = [r for r in rows or [] if r.get("key_mate_out") and MR.group(r.get("pos"))]
    nm = short_names([r["key_mate_out"].get("name") for r in rows] + [r.get("name") for r in rows])
    out = []
    for r in rows:
        k = r["key_mate_out"]
        go = k.get("games_out")
        since = None if isinstance(go, bool) or not isinstance(go, int) or go < 0 else go + 1
        rt = MR.rate(r.get("pos"), since) or {}
        pct = None if rt.get("rate") is None else int(round(rt["rate"] * 100))
        mate = nm(k.get("name"))
        # A Doubtful teammate (expected out, not ruled out) is named so, never "out" (the sign's own word).
        word = "doubtful" if str(k.get("status") or "").strip().lower() == "doubtful" else "out"
        line = (MATE_LINE.format(mate=mate, pct=pct) if pct is not None else f"{mate} out").replace(" out", f" {word}", 1)
        out.append({"player_id": r.get("player_id"), "name": r.get("name"), "pos": r.get("pos"),
                    "team": r.get("team"), "this_week": r.get("this_week"),
                    "this_week_played": r.get("this_week_played"), "kickoff_utc": r.get("kickoff_utc"),
                    "mate": {"name": k.get("name"), "share": k.get("share"), "status": k.get("status")},
                    "since": since, "rate": rt.get("rate"), "n": rt.get("n"),
                    "likely": MR.likely(r.get("pos"), since),        # the card's "likely" needs every row's
                    "line": say_cap(line)})
    out.sort(key=lambda x: (0 if MR.group(x["pos"]) == "REC" else 1, -(x["mate"]["share"] or 0.0),
                            -(x["this_week"] if x["this_week"] is not None else -1e9), x["name"] or ""))
    return out


def mate_likely() -> dict:
    """board.waivers.mate_out_likely: per group, whether the card may say "likely to beat our number"
    (mate_out_rates.LIKELY, the registered wording rule)."""
    import mate_out_rates as MR
    return dict(MR.LIKELY)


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


def _status_now(sp: dict, g, report: dict | None, live: bool):
    """His status this week by the one rule (CLAUDE.md: the more serious of the nflverse report and
    Sleeper's status counts, matrix.merge_live_report): live, the more serious of the two; a replay with
    the week's report, the report alone (Sleeper's player file is today's); else Sleeper's."""
    rep = (report or {}).get(g) if g else None
    if live or not report:
        return AV.more_serious(rep, sp.get("injury_status")) if rep else sp.get("injury_status")
    return rep


def games_missed(d, team: str, week: int, g) -> int | None:
    """How many of the team's games this season immediately before `week` (latest first, consecutive) the
    teammate missed: no stat line of his for this team that week (a bye is no team game and is skipped). A
    teammate traded or released counts the games since he last played for the team. Display only: the
    Teammate out list's "games since he went out" (mate_list's since = 1 + this; the measured definition is
    scripts/dev/mategap/lib.py since_table). None when the team's games or stat lines aren't known."""
    tw, btw = getattr(d, "team", None), getattr(d, "by_team_week", None)
    if not tw or btw is None or not g or not team:
        return None
    weeks = [w for w in range(week - 1, 0, -1) if (team, w) in tw]
    if not weeks:
        return None
    n = 0
    for w in weeks:
        if any(r.get("player_id") == g for r in btw.get((team, w)) or ()):
            break
        n += 1
    return n


def mates_out(d, sleeper_players: dict, team: str, pos: str, week: int, me_pid: str, nfl_team,
              cache: dict, pending=frozenset(), live: bool = False, report: dict | None = None) -> list[dict]:
    """Teammates in his position group (receivers for WR/TE, backs for RB) listed out this
    week, with their share over the last four team games.
    pending: Sleeper ids of players hurt in the game just played whose report hasn't ruled (their
    cards give a chance of playing, model.hurt_pending). The words say "listed Out, not ruled on
    yet", never "is out" beside a card that gives him a chance, and the row is a doubt row
    (doubt "hurt"): the key-teammate-in-doubt sign, not the teammate-out one.
    A teammate listed Questionable (or a listing nobody has named, which counts as questionable:
    status.category) is a doubt row too (doubt "questionable"; owner, 8 Dec 2026, the Vaki case).
    Doubtful and anything that rules him out are out rows (status.expected_out): one row per teammate.
    report: {gsis: status} from this week's nflverse report; the status is _status_now's.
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
            g = d.gsis_for(sp)
            st = _status_now(sp, g, report, live)
            if now == team:
                if AV.category(st) == AV.HEALTHY:
                    continue
                gone = None
            elif not live:
                continue
            else:
                gone = now or ""          # "" = on no team (released)
            if not g or g not in shares or (gone is not None and g not in gone_set):
                continue
            rows.append({"pid": pid, "name": sp.get("full_name") or pid, "pos": sp.get("position"),
                         "status": st, "gone": gone,
                         "tgt": shares[g][0], "car": shares[g][1],
                         "games_out": games_missed(d, team, week, g)})
        cache[team] = rows
    group = ("RB",) if pos == "RB" else ("WR", "TE")
    key = "car" if pos == "RB" else "tgt"
    out = []
    for m in cache[team]:
        if m["pos"] not in group or m["pid"] == me_pid:
            continue
        if m.get("gone") is not None:
            words, doubt = _gone_words(m["gone"]), None
        elif m["pid"] in pending:
            words, doubt = PENDING_WORDS.format(status=m["status"]), "hurt"
        elif AV.expected_out(m["status"]):
            words, doubt = _is_words(m["status"]), None
        else:      # questionable, or a listing nobody has named
            words, doubt = _doubt_words(m["status"]), "questionable"
        row = {"name": m["name"], "status": words, "share": round(m[key], 3), "games_out": m.get("games_out")}
        if doubt:
            row["doubt"] = doubt
        elif m.get("gone") is None and AV.is_long_term(m["status"]):
            row["reserve"] = True     # on a reserve list or away: Go for it's heir line (go_for_it.heir_mate)
        out.append(row)
    return out


def _doubt_words(st) -> str:
    """After "is": Questionable, or an unknown listing as written (it counts as questionable)."""
    s = AV.norm(st) or "in doubt"
    return "Questionable" if s == "Questionable" else f"listed {s} (in doubt)"


def candidate(pid: str, name: str, prof: dict, ros: dict, this: dict | None, trending, mates: list[dict],
              new_qb: str | None, is_target: bool, availability: dict | None,
              week: int | None = None, kickoff=None, confirmed: bool | None = None) -> dict:
    """One candidate from waivers.build's free-agent pool (prof = Ctx.profile).
    week, kickoff: the board week and his game's kickoff that week (UTC datetime or ISO string; None on
    a bye). Without kickoff the claim week's kickoff in `availability` stands in (it is this week's
    game until this week's games are all under way)."""
    ko = kickoff if kickoff is not None else (availability or {}).get("kickoff_utc")
    return {"week": week, "kickoff_utc": ko if isinstance(ko, str) or ko is None else ko.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "game_confirmed": confirmed,      # gameclock confirmed final (a feed says his game is over)
            "weekly": {w: round(v, 2) for w, v in wk_items((ros or {}).get("weekly") or {}) if v is not None},
            "id": pid, "name": name, "pos": prof["pos"], "team": prof["team"],
            "games": [{k: g.get(k) for k in ("played", "healthy", "snap", "share", "carry_share")}
                      for g in (prof.get("role") or {}).get("games") or []],
            "mates_out": mates, "new_qb": new_qb, "trending": trending,
            "ros": round((ros or {}).get("value") or 0.0, 1),
            "ros_if_plays": round(DL.shown(ros) or 0.0, 1),     # what a row shows (the page's rosOf)
            "this_week": None if not this else round(this.get("exp_pts") or 0.0, 1),
            "is_target": is_target, "availability": availability}
