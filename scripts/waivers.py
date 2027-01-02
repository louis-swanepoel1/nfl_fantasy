"""Rule 8: waiver targets, drop candidates, K/DEF streaming and FAAB bids.

Bids are learned from this league's own winning claims since 2023. Each past
bid is turned into a fraction of the league's average remaining FAAB at that
moment, so a late-season $10 and an early-season $40 can be compared.
"""
from __future__ import annotations

import json
import os
import math
import statistics
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo

import bid_value
import derived_bars
import derived_r6
import gameclock
import lineup as LU
import status as AV
from model import (LAST_REG_WEEK, PLAYOFF_WEEKS, PLAYOFF_WEIGHT, SKILL, Ctx, back_by, pct, player_name, recent_team, role,
                   season_share)
from sources import iso, nflverse_team, sast
from weekkeys import wk_get, wk_items

PT = ZoneInfo("America/Los_Angeles")
MIN_GAIN = 0.5           # projected points a week a pickup must add
# The add bar (owner, 23 Dec 2026: "I believe it should be 1 point or more"; reports/research_add_bar.md). On points 0.5
# stands: replayed over 48 team-seasons a bar of 1.0 scores 3.2 +/- 3.3 lineup points a season less (z -1.0, lower in
# each of 4 seasons) and saves $9 of FAAB; 1.5 loses (z -2.2). What 1.0 buys is a shorter list (about half the rows,
# hit rate 58% -> 62%). MIN_GAIN_ALT is the owner's value, not a derived one; MIN_GAIN_TUNED changes only on his word.
# It moves the two tests that make a row and a claim (plays_for_me, worth_adding), nothing else that reads MIN_GAIN.
MIN_GAIN_ALT = 1.0
MIN_GAIN_TUNED = False


def add_bar() -> float:
    """Points a weighted week a free agent must add to be a waiver row or a claim."""
    return MIN_GAIN_ALT if MIN_GAIN_TUNED else MIN_GAIN


# The list bar (owner, 23 Dec 2026, option card after reports/research_add_bar.md: "List 1.0+, claim from 0.5
# (Recommended)"). Rows between 0.5 and 1.0 a week that aren't the week's best add hit 56% and are two thirds of what
# a 0.5 bar lists; but when the best add is only 0.5-1.0 (12% of weeks) claiming him still paid (+2.4 points after
# the bid), and raising the whole bar to 1.0 costs about 3 points a season (z -1.0). So Best adds lists rows worth
# LIST_BAR+ a week (plays_for_me's gain) and the plan's own claim from add_bar() (rule 8's 0.5). Display only: the
# plan, the claim, drop costs, second looks, stash rows, Go for it rows and K/DEF keep their own bars.
LIST_BAR = 1.0


def row_gain(imp: dict | None) -> float:
    """The row's shown gain a week (importance.gain_wk, else pts_over_lineup): what both bars read."""
    imp = imp or {}
    g = imp.get("gain_wk")
    return g if g is not None else (imp.get("pts_over_lineup") or 0.0)


def on_list(r: dict, claim_id=None) -> bool:
    """Shown under Best adds: a row that plays for me worth LIST_BAR+ a week, or the plan's own claim (claim_id,
    from add_bar()), or a Go for it row (its band names it)."""
    if not plays_for_me(r) or (r.get("add_reason") or {}).get("kind") == "gamble":
        return False
    if claim_id is not None and str(r.get("player_id")) == str(claim_id):
        return True
    return bool(r.get("go_for_it")) or row_gain(r.get("importance")) >= LIST_BAR


def plan_claim_id(plan: dict | None):
    """The player id of the plan's QB/RB/WR/TE add (None without one)."""
    for st in (plan or {}).get("steps") or []:
        a = st.get("add") or {}
        if st.get("fallback_of") is None and a.get("id") is not None and a.get("pos") in SKILL:
            return a["id"]
    return None


# Stage 5 (22 Dec 2026, reports/stage5_kdef_bars.md). STREAM_GAIN is measured: on this league's 2023-26 team-weeks
# the points a stream nets are level for a bar from 1.0 to 2.0 (K and DEF); a DEF bar of 2.5+ gives points away
# and a K bar under 0.75 loses a little; the bar picked on the other seasons never beat 1.5. PIVOT_GAIN is still
# chosen: the live rest-of-season K/DEF number can't be replayed from the cache and two stand-ins disagree.
STREAM_GAIN = 1.5        # K/DEF: this-week edge worth a stream
PIVOT_GAIN = 0.75        # K/DEF: rest-of-season edge (per week) worth a permanent switch
NEIGHBOURS = 12
STASH_MIN_PLAYOFF = 0.3  # an injured free agent is a stash only if this likely back by Week 15


# ---------------------------------------------------------------------------
# Waiver timing
# ---------------------------------------------------------------------------
def stream_record(pos: str, season: int | None = None, path: Path | None = None) -> dict | None:
    """How streaming at this position has gone in the backtest (reports/kdef_qb.json):
    streams the rule would have made, share that beat the replaced K/DEF, points per
    roster-week. Weak (under 50% or not gaining points) seasons get a caution."""
    if pos != "DEF":
        return None
    path = path or Path(__file__).resolve().parent.parent / "reports" / "kdef_qb.json"
    try:
        d = json.loads(path.read_text())
    except (OSError, ValueError):
        return None
    seasons = sorted((k for k in d if k.isdigit() and (d[k].get("streams") or {}).get("model")), reverse=True)
    if season is not None:
        seasons = [k for k in seasons if int(k) <= season]
    if not seasons:
        return None
    cur = d[seasons[0]]["streams"]["model"]
    prev = d[seasons[1]]["streams"]["model"] if len(seasons) > 1 else None
    hit, ppw = cur.get("stream_hit_rate"), cur.get("points_per_roster_week")
    if hit is None or ppw is None:
        return None
    weak = hit < 0.5 or ppw <= 0
    # Marks (sweep, 3 Dec 2026): "Weak stream year: 42% of 26 beat the defense replaced (76% in 2025). Stream only on a clear edge."
    text = (f"Weak stream year: {round(hit * 100)}% of {cur['streams']} beat the defense replaced ({ppw:+.2f}/wk)"
            + (f", {round(prev['stream_hit_rate'] * 100)}% in {seasons[1]}" if prev else "")
            + ". Stream only on a clear edge." if weak else
            f"Streams in {seasons[0]}: {round(hit * 100)}% of {cur['streams']} beat the defense replaced ({ppw:+.2f}/wk).")
    return {"season": int(seasons[0]), "streams": cur["streams"], "hit_rate": hit, "points_per_week": ppw,
            "weak": weak, "text": text}


def _ts(ms: int) -> datetime:
    return datetime.fromtimestamp(ms / 1000, timezone.utc)


def claim_rates(tx: list[dict], sps: dict, tm: dict, weeks_done: int) -> dict:
    """Adds a daily run at each position this season, other than the main run: waiver claims
    processed on the other run days plus free adds (game-day adds after a run). This is how
    likely another team is to take a player between now and a later run (stakes.claim_risk)."""
    names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    main = names.index(tm.get("main_day_pt") or "Wed")
    days = [names.index(d) for d in tm.get("run_days_pt") or [] if d in names]
    others = [d for d in days if d != main]
    n_runs = len(others) * max(weeks_done, 1)
    if not n_runs:
        return {}
    cnt = defaultdict(int)
    for t in tx:
        if t.get("status") != "complete" or t.get("type") not in ("waiver", "free_agent") or not t.get("status_updated"):
            continue
        if t["type"] == "waiver" and _ts(t["status_updated"]).astimezone(PT).weekday() == main:
            continue
        for pid in (t.get("adds") or {}):
            pos = (sps.get(pid) or {}).get("position") or ("DEF" if str(pid).isalpha() else None)
            if pos:
                cnt[pos] += 1
    return {pos: round(c / n_runs, 4) for pos, c in cnt.items()}


def recent_drops(tx: list[dict], roster_id: int, wk: int, now: datetime, days: int = 7) -> set[str]:
    """Players I dropped this week (or in the last `days`) and haven't re-added. They are never
    suggested as adds: the plan told me to drop them, so re-adding one is flip-flopping."""
    dropped: dict[str, int] = {}
    readded: dict[str, int] = {}
    cut = (now.timestamp() - days * 86400) * 1000
    for t in tx or []:
        if t.get("status") != "complete":
            continue
        ts = t.get("status_updated") or t.get("created") or 0
        if (t.get("leg") or 0) < wk and ts < cut:
            continue
        for pid, rid in (t.get("drops") or {}).items():
            if rid == roster_id:
                dropped[pid] = max(dropped.get(pid, 0), ts)
        for pid, rid in (t.get("adds") or {}).items():
            if rid == roster_id:
                readded[pid] = max(readded.get(pid, 0), ts)
    return {pid for pid, ts in dropped.items() if readded.get(pid, -1) < ts}


def timing(tx: list[dict], settings: dict, now: datetime) -> dict:
    runs = sorted({_ts(t["status_updated"]).replace(second=0, microsecond=0)
                   for t in tx if t["type"] == "waiver" and t.get("status_updated")})
    last_run = runs[-1] if runs else None
    recent = [r for r in runs if r > now - timedelta(days=21)] or runs
    days = defaultdict(int)
    for t in tx:
        if t["type"] == "waiver" and t.get("status_updated") and _ts(t["status_updated"]) > now - timedelta(days=21):
            days[_ts(t["status_updated"]).astimezone(PT).weekday()] += 1
    run_days = sorted(days) or [2]
    main_day = max(days, key=days.get) if days else 2
    hour = int(settings.get("daily_waivers_hour") or 7)
    minute = statistics.median([r.astimezone(PT).minute for r in recent]) if recent else 0
    nxt, main = None, None
    local = now.astimezone(PT)
    for i in range(0, 9):
        day = (local + timedelta(days=i)).replace(hour=hour, minute=int(minute), second=0, microsecond=0)
        if day <= local or day.weekday() not in run_days:
            continue
        nxt = nxt or day
        if day.weekday() == main_day:
            main = day
            break
    names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    upcoming = []
    for i in range(0, 9):
        day = (local + timedelta(days=i)).replace(hour=hour, minute=int(minute), second=0, microsecond=0)
        if day > local and day.weekday() in run_days:
            upcoming.append(day.astimezone(timezone.utc))
    return {
        # Daily waivers (Sleeper setting): nobody is ever a free agent; every add is a
        # claim processed at the next daily run.
        "daily": bool(settings.get("daily_waivers")),
        "min_bid": float(settings.get("waiver_bid_min") or 0),   # Sleeper's live minimum bid ($0 here)
        "runs_utc": [iso(r) for r in upcoming], "runs_sast": [sast(r) for r in upcoming],
        "last_run_utc": iso(last_run), "next_run_utc": iso(nxt), "next_run_sast": nxt and sast(nxt),
        "next_main_run_utc": iso(main), "next_main_run_sast": main and sast(main),
        "run_days_pt": [names[d] for d in run_days], "main_day_pt": names[main_day],
        "clear_days": settings.get("waiver_clear_days"),
    }


def week_lock(ctx: Ctx, now: datetime) -> datetime | None:
    """Kickoff of the last game of the latest week whose games have all kicked off:
    from then until the next waiver run, nobody can be added without a claim."""
    by_week = defaultdict(list)
    for (t, w), g in ctx.cur.games.items():
        if g.get("kickoff"):
            by_week[w].append(g["kickoff"])
    done = [max(k) for w, k in by_week.items() if max(k) <= now]
    return max(done) if done else None


def claim_week(ctx: Ctx, now: datetime) -> int | None:
    """The week a claim made now can still help: the earliest week with a game not yet kicked off."""
    return min((w for (t, w), g in ctx.cur.games.items() if g.get("kickoff") and g["kickoff"] > now), default=None)


def daily_claim(ctx: Ctx, team: str | None, tm: dict, now: datetime) -> dict:
    """Daily waivers: every add is a claim at a daily run. A claim only helps this week
    if it runs before his game THIS week kicks off; the runs that do are listed in order.
    Once that game has kicked off (or he's on bye), no run helps this week: a later week's
    game never makes him read as claimable for this one."""
    runs = [datetime.fromisoformat(r.replace("Z", "+00:00")) for r in tm.get("runs_utc") or []]
    last = datetime.fromisoformat(tm["last_run_utc"].replace("Z", "+00:00")) if tm.get("last_run_utc") else None
    cw = claim_week(ctx, now)
    g = ctx.cur.games.get((team, cw)) if team and cw is not None else None
    ko = g.get("kickoff") if g else None
    gone = "kicked off" if ko is not None and ko <= now else "bye" if team and cw is not None and g is None else None
    before = [] if gone else [r for r in runs if ko is None or r < ko]
    # On his game day, once that day's run has gone through, he's a free add until kickoff
    # (Sunday 20:00 SAST player: free after Sunday's 17:06 run).
    day_run = None if gone else max((r for r in ([last] if last else []) + runs
                                     if ko and r < ko and ko - r < timedelta(hours=24)), default=None)
    base = {"runs_utc": [iso(r) for r in before], "runs_sast": [sast(r) for r in before],
            "kickoff_utc": iso(ko) if ko else None,
            "free_from_sast": sast(day_run) if day_run else None, "free_until_sast": sast(ko) if ko and day_run else None}
    if day_run and day_run <= now < ko:
        return {**base, "status": "free_agent", "clears_sast": None,
                "why": f"game day: a free add until his kickoff ({sast(ko)})"}
    why = ("daily waivers: claim at the next run" + (f"; {len(before)} run(s) before his game" if ko else "")) \
        if before else "daily waivers: his game this week has kicked off, so a claim helps from next week" \
        if gone == "kicked off" else "daily waivers: on bye this week, so a claim helps from next week" \
        if gone == "bye" else "daily waivers: his game kicks off before the next run, so he can't help this week"
    if day_run:
        why += f"; or add him free after the {sast(day_run)} run, before his kickoff"
    return {**base, "status": "waivers", "clears_sast": sast(before[0]) if before else tm.get("next_run_sast"),
            "why": why}


def availability(ctx: Ctx, team: str | None, pid: str, tx: list[dict], tm: dict, now: datetime) -> dict:
    """Free agent now, or on waivers until the next run: a player locks to
    waivers once his game kicks off, and a dropped player waits a day. Every answer carries
    kickoff_utc, his game in the week a claim can still help (None on bye), so the page can tell
    when "free now" has gone stale (index.html runOf)."""
    a = _availability(ctx, team, pid, tx, tm, now)
    if "kickoff_utc" not in a:
        cw = claim_week(ctx, now)
        g = ctx.cur.games.get((team, cw)) if team and cw is not None else None
        a["kickoff_utc"] = iso(g["kickoff"]) if g and g.get("kickoff") else None
    return a


def _availability(ctx: Ctx, team: str | None, pid: str, tx: list[dict], tm: dict, now: datetime) -> dict:
    last_run = datetime.fromisoformat(tm["last_run_utc"].replace("Z", "+00:00")) if tm["last_run_utc"] else None
    reason = None
    if tm.get("daily"):
        return daily_claim(ctx, team, tm, now)
    lock = week_lock(ctx, now)
    if lock and (last_run is None or lock > last_run):
        return {"status": "waivers", "clears_sast": tm["next_run_sast"],
                "why": "every player is on waivers from the week's last game until the next run"}
    if team and last_run:
        kicked = [g["kickoff"] for (t, w), g in ctx.cur.games.items() if t == team and g["kickoff"] <= now]
        if kicked and max(kicked) > last_run:
            reason = "his game kicked off since the last waiver run"
    for t in tx:
        if t.get("drops") and pid in t["drops"] and t["status"] == "complete" and last_run \
                and _ts(t["status_updated"]) > last_run:
            reason = "dropped since the last waiver run"
    if reason:
        return {"status": "waivers", "clears_sast": tm["next_run_sast"], "why": reason}
    return {"status": "free_agent", "clears_sast": None, "why": "claim instantly in Sleeper"}


def kicked_off(ctx: Ctx, team: str | None, wk: int, now: datetime) -> bool:
    """Has this team's week-wk game kicked off?"""
    g = ctx.cur.games.get((team, wk)) if team else None
    return gameclock.kicked_off(g.get("kickoff") if g else None, now)


def game_over(ctx: Ctx, team: str | None, wk: int, now: datetime) -> bool:
    """Is this team's week-wk game final (gameclock: GAME_LENGTH after kickoff, confirmed)? A bye: False."""
    g = ctx.cur.games.get((team, wk)) if team else None
    return gameclock.game_over(g.get("kickoff") if g else None, now, g.get("confirmed") if g else None)


def counting_from(ctx: Ctx, team: str | None, wk: int, now: datetime, weekly: dict | None) -> dict:
    """The first week that still counts for one of my players, for lines that would otherwise print
    this week's number after his game has kicked off (week timing audit D5, D6).
      this_week_played  his week-wk game has kicked off (live or final)
      value_from_week   wk while it hasn't; else the first later week with a value (None if none)
      value_from        that week's value in `weekly` (None when unknown)
    Rows that haven't played: value_from_week == wk and value_from is his week-wk value."""
    played = kicked_off(ctx, team, wk, now)
    if not played:
        frm = wk
    else:
        frm = next((w for w, v in wk_items(weekly or {}) if w > wk and v is not None), None)
    v = wk_get(weekly or {}, frm) if frm is not None else None
    return {"this_week_played": played, "value_from_week": frm,
            "value_from": None if v is None else round(v, 1)}


def held_rows(ctx: Ctx, my_skill: list[dict], wk: int, now: datetime) -> list[dict]:
    """Hold, don't drop, a player whose team starts a new QB this week ("new" = his first start for
    the team in the last six games; a QB with a start already is judged on his games). The hold is
    about seeing that game, so it ends once it is final (week timing audit D8): after that he is
    judged like any other. `ends_utc` is when it ends (kickoff + GAME_LENGTH; None on a bye)."""
    out = []
    for p in my_skill:
        qb = p.get("qb") or {}
        if not qb.get("new_qb") or qb.get("starts") or hold_ends(ctx, p.get("team"), wk, now):
            continue
        ko = (ctx.cur.games.get((p.get("team"), wk)) or {}).get("kickoff")
        out.append({"player_id": p["id"], "name": p["name"], "pos": p["pos"],
                    "why": f"{p['team']} starts a new QB ({qb.get('starter')}) this week: wait a game to see",
                    "ends_utc": iso(ko + GAME_LENGTH) if ko else None})
    return out


def hold_ends(ctx: Ctx, team: str | None, wk: int, now: datetime) -> bool:
    """A "held, don't drop" waits for his team's game this week; it ends once that game is final."""
    return game_over(ctx, team, wk, now)


def helps_this_week(ctx: Ctx, team: str | None, wk: int, avail: dict, tm: dict, now: datetime) -> bool:
    """Can a pickup play for me in week wk? Only if he can be added before his game that week kicks off:
    a free add now, or a claim at a run before it (owner, 1 Dec 2026: Sampson "starts for you this week"
    on the Monday after his Week 12 game). False on his bye or once his game has kicked off."""
    g = ctx.cur.games.get((team, wk)) if team else None
    ko = g.get("kickoff") if g else None
    if ko is None or ko <= now:
        return False
    if avail.get("status") == "free_agent":
        return True
    return claim_before(ko, now, tm)


def _utc(x) -> datetime | None:
    """An ISO time (or a datetime) as a datetime; None for nothing."""
    if not x:
        return None
    return datetime.fromisoformat(x.replace("Z", "+00:00")) if isinstance(x, str) else x


def claim_before(ko: datetime, now: datetime, tm: dict) -> bool:
    """Is there a waiver run between now and kickoff ko (tm: timing())? A claim there lands in time."""
    return any(now < r < ko for r in (_utc(x) for x in tm.get("runs_utc") or []))


def addable_before(ko, now, tm: dict | None) -> bool:
    """Can a player on no roster now still be added before his kickoff ko (UTC; datetime or ISO)?
    The rule helps_this_week applies, read without a Ctx (the odds' last-resort free-agent cover,
    sim.attach_covers): a claim at a run between now and his kickoff, or, with daily waivers, a free
    add on his game day once that day's run has gone through (daily_claim). Without daily waivers a
    free agent is an instant add. False once his game has kicked off; True when the kickoff is unknown."""
    ko, now = _utc(ko), _utc(now)
    if ko is None:
        return True
    if now is not None and ko <= now:
        return False
    if now is None or not tm or not tm.get("daily"):
        return True
    if claim_before(ko, now, tm):
        return True
    runs = [r for r in (_utc(x) for x in [tm.get("last_run_utc")] + list(tm.get("runs_utc") or [])) if r]
    day_run = max((r for r in runs if r < ko and ko - r < timedelta(hours=24)), default=None)
    return bool(day_run and day_run <= now)


# ---------------------------------------------------------------------------
# Bid model
# ---------------------------------------------------------------------------
def volume_value(ctx: Ctx, d, sp: dict, pos: str, before: int) -> float:
    """Role-based weekly points at a point in time (no betting lines needed),
    so past claims and today's targets are valued the same way."""
    gsis = d.gsis_for(sp)
    if not gsis or gsis not in d.rows:
        return 0.0
    weeks = [w for w in d.rows[gsis] if w < before]
    if not weeks:
        return 0.0
    team = d.rows[gsis][max(weeks)]["team"]
    r = role(d, gsis, sp.get("full_name", ""), team, before=before)
    if len(r["window"]) < 1:
        return 0.0
    ppt, ppc = ctx.prior.get(pos, (1.5, 0.6))
    tgt = recent_team(d, team, before, "tgt") or 0.0
    car = recent_team(d, team, before, "car") or 0.0
    return r["share"] * tgt * ppt + r["carry_share"] * car * ppc


def replacement(ctx: Ctx, season: int, leg: int, sp: dict, pos: str) -> bool:
    """Was a same-position teammate listed Out (or on IR) on that week's
    pre-game injury report? Leagues pay far more for an injury replacement."""
    team = None
    d = next((x for x in ctx.seasons if x.season == season), None)
    if d is None or pos not in SKILL:
        return False
    gsis = d.gsis_for(sp)
    rows = d.rows.get(gsis or "", {})
    prior = [w for w in rows if w < leg]
    team = rows[max(prior)]["team"] if prior else nflverse_team(sp.get("team"))
    key = (season, leg, team, pos)
    cache = ctx.__dict__.setdefault("_repl", {})
    if key not in cache:
        reports = ctx.inp.injuries if season == ctx.inp.season else ctx.inp.history.get(season, {}).get("injuries", [])
        cache[key] = {r["gsis_id"] for r in reports if int(r["week"]) == leg and r["team"] == team
                      and r["position"] == pos and AV.is_out_now(r["report_status"])}
    return bool(cache[key] - {gsis})


class BidModel:
    def __init__(self, ctx: Ctx, history: list[dict], budget: float, teams: int, value_fn=None):
        """value_fn(season, leg, player_id, sleeper_player, pos) -> value of a past
        claim; default is role-based volume_value."""
        self.ctx, self.budget, self.teams = ctx, budget, teams
        by_season = {d.season: d for d in ctx.seasons}
        sps = ctx.inp.sleeper_players
        # League-average FAAB remaining at the moment of each claim.
        spent = defaultdict(lambda: defaultdict(float))
        rows = []
        for c in sorted(history, key=lambda c: (c["season"], c["processed"])):
            avg_left = budget - sum(spent[c["season"]].values()) / teams
            spent[c["season"]][c["roster_id"]] += c["bid"]
            sp = sps.get(c["player_id"], {})
            pos = sp.get("position") or ("DEF" if c["player_id"].isalpha() else None)
            if pos not in SKILL + ("K", "DEF", "QB"):
                continue
            d = by_season.get(c["season"])
            if value_fn is not None:
                value = value_fn(c["season"], c["leg"], c["player_id"], sp, pos)
            else:
                value = volume_value(ctx, d, sp, pos, c["leg"]) if (d and pos in SKILL) else 0.0
            rows.append({**c, "pos": pos, "name": player_name(c["player_id"], sp), "value": value,
                         "frac": c["bid"] / avg_left if avg_left > 0 else 0.0,
                         "replacement": replacement(ctx, c["season"], c["leg"], sp, pos)})
        self.rows = rows
        self.n = len(rows)
        # Tested (scripts/bid_eval.py, reports/bid_eval.json): pricing injury
        # replacements against each other didn't beat the plain model, so off.
        self.use_replacement = False

    def comparables(self, pos: str, value: float, repl: bool = False) -> list[dict]:
        cur = self.ctx.inp.season
        pool = [r for r in self.rows if r["pos"] == pos and (pos not in SKILL or r["value"] > 0)
                and (not self.use_replacement or r["replacement"] == repl)]
        if not pool:  # no claims like this: fall back to the whole position
            pool = [r for r in self.rows if r["pos"] == pos and (pos not in SKILL or r["value"] > 0)]
        if not pool:
            return []
        scale = max(1.0, statistics.pstdev([r["value"] for r in pool]) or 1.0)
        for r in pool:
            closeness = 1.0 / (1.0 + abs(r["value"] - value) / (0.25 * scale))
            r["_w"] = closeness * season_share(r["season"], cur) / season_share(cur, cur)
        return sorted(pool, key=lambda r: -r["_w"])[:derived_bars.get("waivers.NEIGHBOURS", NEIGHBOURS)]

    @staticmethod
    def _wquant(vals: list[tuple[float, float]], q: float) -> float:
        vals = sorted(vals)
        tot = sum(w for _, w in vals)
        acc = 0.0
        for v, w in vals:
            acc += w
            if acc >= q * tot:
                return v
        return vals[-1][0] if vals else 0.0

    def suggest(self, pos: str, value: float, gain: float, my_left: float, avg_left_now: float,
                lefts: dict[str, float], repl: bool = False) -> dict:
        comps = self.comparables(pos, value, repl)
        if not comps:
            return {"likely": 0, "suggested": 0, "range": [0, 0], "p90": 0, "comparables": [], "outbid_by": 0}
        fr = [(c["frac"], c["_w"]) for c in comps]
        likely = self._wquant(fr, 0.5) * avg_left_now
        lo, hi = self._wquant(fr, 0.25) * avg_left_now, self._wquant(fr, 0.75) * avg_left_now
        if gain < MIN_GAIN:
            sug = 0
        else:
            # Bid a touch over the likely winner, scaled down for small gains.
            sug = math.ceil(likely * 1.1 + 0.5) if likely >= 1 else (1 if gain >= 1.5 else 0)
            sug = min(sug, int(my_left))
        same_pos = [r["bid"] for r in self.rows if r["pos"] == pos]
        beats = round(100 * sum(1 for b in same_pos if b <= sug) / len(same_pos)) if same_pos else None
        return {
            "likely": round(likely), "range": [round(lo), round(hi)], "suggested": sug,
            "p90": round(self._wquant(fr, 0.9) * avg_left_now),
            **({"pq": round(self._wquant(fr, bid_value.ladder()["q"]) * avg_left_now)}
               if bid_value.ladder()["q"] != bid_value.LADDER_Q else {}),        # the derived rung's mark (DERIVED_R2)
            "pct_of_past_wins_at_or_below": beats,
            "outbid_by": sum(1 for v in lefts.values() if v > sug),
            "short_of_likely": my_left < likely,
            "comparables": [{"name": c["name"], "season": c["season"], "week": c["leg"], "bid": c["bid"]}
                            for c in comps[:4]],
        }


# ---------------------------------------------------------------------------
# Returns: absent first choices coming back (scripts/returns.py)
# ---------------------------------------------------------------------------
def returns_context(ctx: Ctx, inp):
    """Return-aware rest of season, or None without parameters. Live boards add
    Sleeper's current status (IR, Out, ...) for every skill player."""
    import returns
    params = returns.load_params()
    if not params:
        return None
    live = returns.live_statuses(ctx, inp.sleeper_players) if inp.injury_source == "sleeper" else {}
    return returns.Returns(ctx, params, live)


def this_week_healthy(t: dict | None) -> float | None:
    """A free agent's number this week if he plays, for a row that marks him in doubt (owner, 3 Dec
    2026: "Show healthy number with asterisk"): the matrix row's healthy value when its chance of
    playing is above 0 and under 1. Display only; this_week stays value x chance. None otherwise."""
    t = t or {}
    h, c = t.get("healthy"), t.get("p_play")
    if h is None or c is None or not 0 < c < 1:
        return None
    return round(h, 1)


def this_week_chance(p_now: float | None, this_week: float | None, curve_p: float | None) -> float | None:
    """The chance of playing this week that this week's number uses (the matrix's, p_now), for a
    player whose number this week is not the curve's. Without it: 0 when the number is 0 (a
    left-over Out), else the curve's (nothing better is known)."""
    if p_now is not None:
        return round(p_now, 2)
    return 0.0 if not this_week else curve_p


def returns_adjust(ret, prof: dict, ros: dict, k: float, name: str, wk: int, this_week: float | None = None,
                   p_now: float | None = None, p_basis: str | None = None):
    """(adjusted ros, note) when a return applies, else (ros, None).
    p_now: the matrix's chance of playing this week behind this_week (this_week_chance).
    p_basis: where p_now comes from; "hurt" when the matrix's hook already priced this week by the
    hurt family's game 0 (matrix.hurt_this_week), so the words give that chance for this week.
    this_week: our mean x his chance of playing. A player ruled out with no game missed yet keeps
    it as this week's number (the curve prices the weeks after); left out, this week counts by the
    curve's game 0, as for a player who has missed games."""
    if ret is None or not prof:
        return ros, None
    import returns
    adj = ret.adjust(prof, k)
    if not adj:
        return ros, None
    own = adj.get("own")
    if own and own["status"] == returns.HURT and this_week is not None and (own.get("games") or [None])[0] == wk:
        # Hurt in the game just played, his team's next game is this week's: this week's number is the
        # matrix's (this_week), so its chance is the matrix's too. Since Dec 2026 the matrix prices it
        # by the family's game 0 (p_basis "hurt": the same chance the words give); without that hook
        # (no matrix row, a pregame value) the words say he counts as his status (hurt_text `now`).
        p_wk = this_week_chance(p_now, this_week, own["p_back"].get(wk))
        # Hooked: the words read the very number this week uses (the curve's game 0, or a QB's cap).
        hooked = ({"curve": [p_wk] + list(own.get("curve") or [])[1:]} if p_basis == "hurt"
                  else {"now": own.get("live_status") or "Out"})
        adj = {**adj, "own": {**own, **hooked, "p_back": {**own["p_back"], wk: p_wk}}}
    note = returns.note(name, adj, prof["pos"], wk)
    out = {"value": adj["value"], "playoff_avg": adj["playoff_avg"], "byes": adj["byes"], "weekly": adj["weekly"],
           "before_returns": ros["value"], "returns_note": note}
    if ros.get("later"):
        # ros is our own model's weeks (Ctx.skill_ros_live), the return curve the volume model's: apply
        # the return's effect on each week (adjusted / unadjusted volume weeks) to our weeks.
        weekly = {}
        for w, v in wk_items(ros["weekly"]):
            x = ret.ctx.skill_week(prof, w)
            base = x["exp_pts"] * k if x else None
            a = wk_get(adj["weekly"], w)
            weekly[w] = None if v is None or a is None else round(v * a / base, 1) if base else a
        out.update({**ret.ctx.ros(weekly), "weekly": weekly, "later": ros["later"]})
    if adj.get("own"):
        p = adj["own"]["p_back"]
        out["p_back"] = {w: round(v, 2) for w, v in p.items()}
        if adj["own"]["status"] == returns.HURT:
            # Hurt in the game just played, before the week's report: what the reason text says.
            out["hurt"] = {"week": adj["own"]["last_played"], "body": adj["own"]["body"],
                           "body_text": returns.body_words(adj["own"]["body"], adj["own"].get("body_text")),
                           "games": adj["own"].get("games", [])[:2],
                           "curve": [round(x, 2) for x in adj["own"].get("curve", [])[:2]]}
            if adj["own"].get("now"):
                out["hurt"]["now"] = adj["own"]["now"]
            if not (adj["own"].get("hurt_served") or {"later": True})["later"]:
                out["hurt"]["cautious"] = True      # later weeks: today's curve, not the family's (returns.week_only_curve)
        if adj["own"]["missed"] == 0:
            out["none_missed"] = True
            if this_week is not None and out["weekly"].get(wk) is not None:
                weekly = {**out["weekly"], wk: round(this_week, 1)}
                out.update({**ret.ctx.ros(weekly), "weekly": weekly})
    else:
        out["share_factor"] = adj["share_factor"]
    return out, note


# ---------------------------------------------------------------------------
# Importance: would he start for me, and what is that worth (scripts/bid_value.py)
# ---------------------------------------------------------------------------
# ONE rule for an absent player with no return timeline of his own (code review 30 Nov 2026,
# TK-1), shared by as_drop (my drops), the free-agent targets, lineup_entry (my lineup's later
# weeks, for bids) and trades.ros_weekly (every roster's players and free agents).
# returns.py comes first wherever it can build a state: an RB, WR or TE who has missed games, or
# who is ruled out before missing one (Dec 2026). This is only the fallback, for a player no
# state can be built for: no id match, no model file, or a position returns.adjust doesn't serve
# (QB, K). It is the same measurement by status alone (reports/returns.md, "No game missed yet"):
# - Out or Doubtful: the chance a player with that status is back by his team's j-th game after
#   this week. Before Dec 2026 it was a constant nobody had measured (half of every later week).
# - A reserve list, a suspension, or not with the team (status.is_long_term): every later week counts
#   0. The measured return from a reserve list (nothing for four games, then 19% rising to 59%)
#   is fitted but not used: counting those weeks made the error in his points worse than 0 does
#   (returns.served_curve). IR, PUP, NFI and suspended counted 0 before Dec 2026 too; NA, DNR
#   and COV counted half then.
# The curves when there is no model file (the fitted values of Dec 2026, 2020-26 through Week
# 11, rounded; tests/test_waiver_streams.py holds them to the file). Game 0 is this week.
DEFAULT_STATUS_CURVES = {
    "Out": [0.0, 0.24, 0.50, 0.66, 0.79, 0.87, 0.90, 0.93, 0.96],
    "Doubtful": [0.0, 0.39, 0.62, 0.76, 0.84, 0.90, 0.92, 0.94, 0.96],
    "IR": [0.0] * 9,
}


def status_class(status: str | None, body: str | None = None) -> str | None:
    """Which curve an injury status reads: "IR" (a reserve list, a suspension or not with the
    team: status.is_long_term, as a state built from Sleeper's status; later weeks 0), "Out",
    "Doubtful", or None when he isn't ruled out (healthy, Questionable: this week's chance of
    playing prices those).
    body: the reason given with the status (Sleeper's injury_body_part, the report's primary
    injury). Out or Doubtful for a reason that isn't an injury (a coach's decision, a personal
    matter, rest: returns.is_injury) is not an absence, as returns.ruled_out_state reads it: the
    curve was measured on injuries only, so his later weeks count in full. A reserve list or a
    suspension counts 0 whatever the reason."""
    import returns
    if AV.is_long_term(status):
        return "IR"
    if AV.category(status) not in (AV.OUT, AV.DOUBTFUL):
        return None
    status = AV.report_status(status)     # "OUT", "out", "INA" -> "Out"
    return None if body and not returns.is_injury(body) else status


@lru_cache(maxsize=1)
def status_curves() -> dict:
    """{class: [share of game j that counts]} read from the fitted model
    (data/returns_params.json: returns.status_curve, the served curve); the defaults above
    without it."""
    import returns
    params = returns.load_params()
    if not params or returns.ROOT_NONE_MISSED not in params.get("cells", {}):
        return DEFAULT_STATUS_CURVES
    model = returns.ReturnModel(params)
    return {c: returns.status_curve(model, c) for c in DEFAULT_STATUS_CURVES}


def absent_share(status: str | None, j: int = 1) -> float:
    """The share of his team's j-th game after this week that counts for a player with this
    injury status and no return timeline of his own: the measured chance he is back by it (Out:
    about 24%, 50%, 66%, 79%), and nothing on a reserve list. All of it when he isn't ruled out.
    By status alone, never by whose roster or which slot he is in, so one player has one value."""
    c = status_class(status)
    if c is None:
        return 1.0
    curve = status_curves()[c]
    return curve[max(0, min(j, len(curve) - 1))]


def absent_back(weekly: dict, status: str | None, wk: int, from_next: bool = False,
                curve: list[float] | None = None) -> dict[int, float]:
    """{week: share that counts} under the no-timeline rule, every week from this one: the chance
    he is back by it (absent_share by his team's game number; a bye, None, is not a game and keeps
    the last game's chance). from_next: he has played this week's game and his status is about the
    next one (returns.Returns.played_now, as returns.py reads it), so this week counts 1 and his
    team's next game is game 0; else this week is game 0 and the next game game 1.
    curve: the hurt family's curve when he is hurt in the game just played and the week's report has
    not ruled (hurt_curve): game j counts by it instead of by status, as a receiver in that spot."""
    def share(j: int) -> float:
        return curve[max(0, min(j, len(curve) - 1))] if curve else absent_share(status, j)
    out, j = {}, (-1 if from_next else 0)
    last = 1.0 if from_next else share(0)
    for w in sorted(weekly):
        if w < wk:
            continue
        if w == wk:
            out[w] = last
            continue
        if weekly[w] is not None:
            j += 1
            last = share(j)
        out[w] = last
    return out


def absent_weeks(weekly: dict, status: str | None, wk: int, this_week: bool = True,
                 body: str | None = None, from_next: bool = False, curve: list[float] | None = None) -> dict | None:
    """{week: value} with every week counted by absent_share: this week is game 0 and his team's
    first game after it game 1 (a bye, None, is not a game). None when the status isn't an
    absence. this_week=False leaves this week's value alone, for a caller that has already set it
    (our mean x his chance of playing). body: the reason with the status (status_class).
    from_next: he played this week's game, so his status is about the next one (absent_back)."""
    if status_class(status, body) is None:
        return None
    back = absent_back(weekly, status, wk, from_next, curve)
    out = {}
    for w in sorted(weekly):
        v = weekly[w]
        if v is not None and (w > wk or (w == wk and this_week)):
            v = v * back[w]
        out[w] = v
    return out


def absent_ros(ctx: Ctx, ros: dict, status: str | None, wk: int, this_week: float | None = None,
               body: str | None = None, from_next: bool = False, curve: list[float] | None = None) -> dict | None:
    """A rest of season under the no-timeline rule, for a drop and for a target alike; None when
    the rule doesn't apply (he isn't ruled out, or returns.py gave him a curve of his own:
    ros["p_back"]). this_week: our mean x his chance of playing. It carries the chance he is back
    by each week (p_back, as returns.py's curve does) and his weeks before the rule."""
    if not ros.get("weekly") or ros.get("p_back"):
        return None
    raw = dict(wk_items(ros["weekly"]))
    curve = curve if status_class(status, body) in ("Out", "Doubtful") else None
    weekly = absent_weeks(raw, status, wk, body=body, from_next=from_next, curve=curve)
    if weekly is None:
        return None
    weekly = {w: (None if v is None else round(v, 2)) for w, v in weekly.items()}
    if this_week is not None and weekly.get(wk) is not None:
        weekly[wk] = round(this_week, 2)
    r = Ctx.ros(ctx, weekly)      # a pure summary (no state): any ctx, a test's stand-in included
    return {**ros, "value": r["value"], "playoff_avg": r["playoff_avg"], "weekly": weekly,
            "p_back": {w: round(v, 2) for w, v in absent_back(raw, status, wk, from_next, curve).items()},
            "absent": status_class(status), "before_absent": ros.get("value")}


def player_gsis(ctx, pid: str, sp: dict) -> str | None:
    """His nflverse id: the board's name/id match, else the matrix's id map (a QB)."""
    cur = getattr(ctx, "cur", None)
    gsis = cur.gsis_for(sp) if cur is not None and hasattr(cur, "gsis_for") else None
    return gsis or (getattr(getattr(getattr(ctx, "inp", None), "matrix", None), "id_map", None) or {}).get(pid)


def hurt_fallback(ret, ctx, pid: str, sp: dict, team: str | None, status: str | None, body: str | None,
                  from_next: bool = False, week_chance: float | None = None) -> list[float] | None:
    """The hurt curve for a player no state is built for (a QB, a kicker, no id match) who is where
    a receiver would be HURT: Out or Doubtful for an injury, his position and injury served by the
    family (the fit's table: returns.HurtServed), he played his team's latest game and the coming
    game's report has not ruled (returns.Returns.hurt_curve: the family where his later weeks are
    served, else the curve by status with the family's game 0 first). None otherwise: the curve by
    status, as before. So a QB, a kicker and a receiver in the same spot are read the same way.
    week_chance: this week's chance as the matrix's hook served it (a QB's is capped by his starter
    certainty): where his later weeks keep the curve by status, they are joined at that chance."""
    c = status_class(status, body)
    if ret is None or c not in ("Out", "Doubtful"):
        return None
    fn = getattr(ret, "hurt_curve", None)
    return fn(player_gsis(ctx, pid, sp), team, sp.get("position"), body, from_next, c, week_chance,
              sp.get("injury_notes")) if fn else None


def unhooked_week(ros: dict, status: str | None, wk: int) -> float | None:
    """This week's number for a player in the hurt state whom our model has no value for this week
    (no matrix row: matrix.hurt_this_week, the one place the family's game 0 becomes this week's
    chance, never saw him). Today's reading of that game: his week x the chance by status alone
    (absent_share game 0: about 0 for Out or Doubtful), as the lineup and bids count him. None on
    a bye (no game this week)."""
    v = wk_get(ros.get("weekly"), wk)
    return None if v is None else round(v * absent_share(status, 0), 2)


def hurt_note(hurt: dict) -> str:
    """The reason text for a player hurt in the game just played (returns.hurt_text)."""
    import returns
    return returns.hurt_text({"last_played": hurt.get("week"), "body": hurt.get("body"), "body_text": hurt.get("body_text")},
                             hurt.get("curve") or [], hurt.get("games") or [], hurt.get("now"),
                             bool(hurt.get("cautious")))


# ---------------------------------------------------------------------------
# The ONE place an absent player's rest of season is priced (Dec 2026, integration review of
# Phase 2): every card on every team's board (model.build_board), every drop (as_drop), every bid
# (lineup_entry), every free-agent target and every trade value (trades.ros_weekly) reads a rest of
# season that went through priced_ros once, whatever his position. Before, the return curve was
# applied to RB/WR/TE cards inside waivers.build only, so a ruled-out QB's card (model.qb_ros keeps
# a starter's level) showed him in full while trades discounted him.
# ---------------------------------------------------------------------------
PRICED_KEYS = ("absence_rule", "p_back", "before_returns", "absent")   # any of them: priced already


def is_priced(ros: dict | None) -> bool:
    """True when the absence rule has been applied to this rest of season (never twice)."""
    return bool(ros) and any(k in ros for k in PRICED_KEYS)


def shared_returns(ctx: Ctx, inp=None):
    """returns.Returns for this build, made once and shared by every board on the Ctx (it is
    league-wide). Raises as returns_context does; the callers say so."""
    import model as MD
    return MD.shared(ctx, "trade_returns", lambda: returns_context(ctx, inp or ctx.inp))


def played_this_week(ret, ctx, pid: str, sp: dict, team: str | None) -> bool:
    """He has played this week's game (published stats: returns.Returns.played_now), so a status
    he carries now is about his team's next game, as returns.py reads it."""
    played = getattr(ret, "played_now", None)
    if not played or not team:
        return False
    cur = getattr(ctx, "cur", None)
    gsis = cur.gsis_for(sp) if cur is not None and hasattr(cur, "gsis_for") else None
    if not gsis:      # a QB is matched by the id map (model.qb_ros)
        gsis = (getattr(getattr(getattr(ctx, "inp", None), "matrix", None), "id_map", None) or {}).get(pid)
    from sources import norm_name
    return (gsis, team) in played or (norm_name(sp.get("full_name") or ""), team) in played


def _report_index(ctx: Ctx, inp) -> dict:
    """This week's nflverse report rows by gsis and by (name, team) (a replay's statuses)."""
    import model as MD
    from sources import norm_name

    def build():
        out = {}
        for r in getattr(inp, "injuries", None) or []:
            if int(r["week"]) == inp.week:
                out[r.get("gsis_id")] = r
                out[(norm_name(r.get("full_name") or ""), r.get("team"))] = r
        return out
    return MD.shared(ctx, ("report_index", inp.week), build)


def injury_of(ctx: Ctx, inp, sp: dict) -> tuple[str | None, str | None]:
    """(status, body) the absence rule reads, as model._status gives the card: Sleeper's now on a
    live board, this week's nflverse report on a replay."""
    if getattr(inp, "injury_source", "sleeper") == "sleeper" or not getattr(inp, "injuries", None):
        return sp.get("injury_status") or None, sp.get("injury_body_part") or None
    from sources import nflverse_team, norm_name
    idx = _report_index(ctx, inp)
    cur = getattr(ctx, "cur", None)
    gsis = cur.gsis_for(sp) if cur is not None else None
    r = idx.get(gsis) or idx.get((norm_name(sp.get("full_name") or ""), nflverse_team(sp.get("team")))) or {}
    return r.get("report_status") or None, r.get("report_primary_injury") or None


def delivered(ctx: Ctx, ros: dict | None, pos: str | None, wk: int, before: dict | None = None) -> dict | None:
    """ros with its later weeks counted at the delivery factor (scripts/delivery.py: the pooled
    share of a later-week number players go on to score, because they miss games), once.
    NEVER on top of the return curve: a card an absence rule priced (p_back, the status curve, the
    hurt family: PRICED_KEYS) comes back unchanged. The one priced card that IS delivered is a
    healthy player re-priced only because a teammate returns (absence_rule.source "teammate_return",
    no p_back); his before_returns moves to the delivered basis too (before: his weeks before the rule).
    The factor sits under its own key, ros.delivery, with ros.weekly_if_plays beside the delivered
    ros.weekly: never under p_back, so a healthy player never reads as out or in doubt."""
    if not ros or not ros.get("weekly"):
        return ros                                   # (delivered already: delivery.deliver returns it as it is)
    mate = (ros.get("absence_rule") or {}).get("source") == "teammate_return" and not ros.get("p_back") \
        and "absent" not in ros
    if is_priced(ros) and not mate:
        return ros
    import delivery as DL
    out = DL.deliver(ros, pos, wk, lambda weekly: Ctx.ros(ctx, weekly))
    if out is not ros and mate and before and before.get("weekly"):
        out["before_returns"] = DL.deliver(before, pos, wk, lambda weekly: Ctx.ros(ctx, weekly))["value"]
    return out


def priced_ros(ctx: Ctx, ret, pid: str, sp: dict, ros: dict | None, wk: int, status: str | None = None,
               body: str | None = None, this_week: float | None = None, name: str | None = None) -> dict | None:
    """ros (Ctx.ros_live's answer, or a card's fallback) as every view reads it: the absence rule
    (absence_ros), then the delivery factor on a healthy player's later weeks (delivered). One or the
    other, never both, and each at most once. The same object when nothing applies."""
    if not ros or not ros.get("weekly") or "delivery" in ros:
        return ros
    pos = sp.get("position") or ("DEF" if pid.isalpha() else None)
    return delivered(ctx, absence_ros(ctx, ret, pid, sp, ros, wk, status, body, this_week, name), pos, wk, ros)


def absence_ros(ctx: Ctx, ret, pid: str, sp: dict, ros: dict | None, wk: int, status: str | None = None,
                body: str | None = None, this_week: float | None = None, name: str | None = None) -> dict | None:
    """ros (Ctx.ros_live's answer, or a card's fallback) with the absence rule applied once:
      1. returns.py's curve where it can build a state (an RB, WR or TE: returns_adjust): an absent
         player counts each week by his chance of being back; a fill-in's role shrinks as the
         starter he filled in for returns;
      2. else, ruled out for an injury, the same curve by status alone (absent_ros: a QB, a K, or
         no id match), counted from his team's next game when he has played this week's;
      3. this week: our mean x his chance of playing (this_week; Ctx.live_values when left out).
    The answer carries p_back {week: chance he is back by it} (both sources), before_returns (his
    value before the rule) and absence_rule {"source": "own_curve" | "teammate_return" |
    "status_curve", "note"}. Unchanged (the same object) when nothing applies or it is priced
    already."""
    if not ros or not ros.get("weekly") or is_priced(ros):
        return ros
    import model as MD
    pos = sp.get("position") or ("DEF" if pid.isalpha() else None)
    team = MD.nflverse_team(sp.get("team") or (pid if pos == "DEF" else None))
    this, now, _ = ctx.live_values(pid, team)
    mean = lambda x: x.get("mean", x["healthy"])  # noqa: E731
    if this_week is None and this:
        this_week = mean(this) * this.get("p_play", 1.0)
    name = name or MD.player_name(pid, sp)
    out, rule = ros, None
    if ret is not None and pos in SKILL:
        from matrix import scale
        k = scale(now["base"], mean(now)) if now else 1.0
        new, note = returns_adjust(ret, ctx.profile(pid, sp), ros, k, name, wk, this_week,
                                   this.get("p_play") if this else None, this.get("p_basis") if this else None)
        if note and this_week is None and (new.get("hurt") or {}).get("games", [None])[:1] == [wk]:
            # Hurt, his next game is this week's, and our model has no number for him (no matrix
            # row, so the hook never saw him): this week is today's reading (unhooked_week), and the
            # words say so. The family's game 0 becomes a this-week number in one place only.
            this_week = unhooked_week(ros, status, wk)
            new, note = returns_adjust(ret, ctx.profile(pid, sp), ros, k, name, wk, this_week)
        if note:
            out = new
            rule = {"source": "own_curve" if new.get("p_back") else "teammate_return", "note": note}
            if new.get("hurt"):
                rule["hurt"] = new["hurt"]
    if not out.get("p_back"):
        nxt = played_this_week(ret, ctx, pid, sp, team)
        curve = hurt_fallback(ret, ctx, pid, sp, team, status, body, nxt,
                              this.get("p_play") if this and this.get("p_basis") == "hurt" and not nxt else None)
        if curve and not nxt and this_week is None:
            this_week = unhooked_week(out, status, wk)     # as above: no number from our model, so today's reading
        fb = absent_ros(ctx, out, status, wk, this_week, body, from_next=nxt, curve=curve)
        if fb is not None:
            out = fb
            # His team's games counted 1, 2, 3 by the curve (absent_back): after this week's, or after
            # the next one when he has played this week's (its game 0).
            later = [w for w in sorted(int(x) for x in out["weekly"]) if w > wk and out["weekly"][w] is not None]
            text = absent_text(status, later[int(bool(nxt)):])
            if curve:
                import returns
                last = wk if nxt else next((g["week"] for g in ret.games(player_gsis(ctx, pid, sp), team)[:1]), None)
                hurt = {"week": last, "body": returns.body_group(body), "body_text": returns.body_words(None, body),
                        "games": [w for w in sorted(int(x) for x in out["weekly"]) if w >= wk + nxt
                                  and out["weekly"][w] is not None][:2],
                        "curve": [round(x, 2) for x in curve[:2]]}
                if not (ret.hurt_served(sp.get("position"), body) or {"later": True})["later"]:
                    hurt["cautious"] = True     # later weeks: the curve by status, not the family's
                if this_week is not None and hurt["games"][:1] == [wk]:
                    # His next game is this week's, priced by the matrix (as returns_adjust): by the
                    # family's game 0 when the matrix's hook did it (p_basis "hurt"), else by status.
                    p_wk = this_week_chance(this.get("p_play") if this else None, this_week, out["p_back"].get(wk))
                    if this and this.get("p_basis") == "hurt":
                        hurt["curve"] = [p_wk] + hurt["curve"][1:]     # the words read this week's number
                    else:
                        hurt["now"] = status
                    out["p_back"] = {**out["p_back"], wk: p_wk}
                text = hurt_note(hurt)
            rule = {"source": "status_curve", "status": status,
                    "note": "; ".join(x for x in ((rule or {}).get("note"), text) if x)}
            if curve:
                rule["hurt"] = hurt
    if rule is None:
        return ros
    weekly = dict(wk_items(out["weekly"]))
    if this_week is not None and weekly.get(wk) is not None:
        weekly[wk] = round(this_week, 2)
    out = {**out, **Ctx.ros(ctx, weekly), "weekly": weekly, "before_returns": ros.get("value"), "absence_rule": rule}
    # His value before the rule as a healthy card would read (delivered): what a drop is compared with.
    import delivery as DL
    out["before_delivered"] = (DL.deliver(ros, pos, wk, lambda w: Ctx.ros(ctx, w)) or ros).get("value")
    if out.get("p_back"):
        out["p_back"] = dict(wk_items(out["p_back"]))
    return out


def ros_priced(ctx: Ctx, inp, pid: str, sp: dict, ret=None) -> dict | None:
    """ANY player's rest of season as every view reads it: Ctx.ros_live, then priced_ros (status:
    injury_of). The same function for his card (model.build_board), his value in trades
    (trades.ros_weekly) and as a free-agent target, so they are the same numbers. Not cached here:
    trades caches its own per player, and a card is one call."""
    status, body = injury_of(ctx, inp, sp)
    return priced_ros(ctx, ret, pid, sp, ctx.ros_live(pid, sp, inp.week), inp.week, status, body)


def card_flag(ros: dict | None) -> dict | None:
    """The card's flag for the rule that priced him: "returns" (returns.py's curve) or "absent" (by status)."""
    rule = (ros or {}).get("absence_rule")
    if not rule or not rule.get("note") or not ros.get("before_returns"):
        return None      # nothing to say when he was worth nothing before the rule (an IR slot at 0)
    if rule["source"] == "status_curve":
        return {"code": "absent", "level": "info", "text": rule["note"]}
    return {"code": "returns", "level": "medium", "text": rule["note"]}


def price_card(ctx: Ctx, ret, p: dict, wk: int, sp: dict | None = None) -> dict:
    """A card with its rest of season priced (priced_ros) and the rule's flag; a NEW dict when the
    rule changed it, else the card itself. Status from the card (model._status), this week from
    our model (Ctx.live_values), else the card's mean x chance of playing."""
    ros = p.get("ros")
    if not ros or is_priced(ros):
        return p
    inj = p.get("injury") or {}
    this = None if p.get("mean_pts") is None else p["mean_pts"] * p.get("p_play", 1.0)
    if getattr(ctx, "live_values", None):
        t, _, _ = ctx.live_values(p["id"], p.get("team"))
        if t:
            this = t.get("mean", t["healthy"]) * t.get("p_play", 1.0)
    sp = sp if sp is not None else ((getattr(getattr(ctx, "inp", None), "sleeper_players", None) or {}).get(p["id"]) or
                                    {"position": p.get("pos"), "team": p.get("team"), "full_name": p.get("name")})
    new = priced_ros(ctx, ret, p["id"], {**sp, "position": sp.get("position") or p.get("pos")}, ros, wk,
                     inj.get("status"), inj.get("body_part"), this, p.get("name"))
    if new is ros:
        return p
    flag = card_flag(new)
    return {**p, "ros": new, "flags": list(p.get("flags") or []) + ([flag] if flag else [])}


def absent_text(status: str | None, games: list[int] | None = None) -> str:
    """The note on a player priced by his status alone, in the page's one wording for a chance
    (model.back_by), as the other absence notes: "Out, no timeline: 24% back by Week 14, 66% by
    Week 16." games: the weeks of his team's games the curve counts 1, 2, 3 (absent_back), so the
    first and the third carry its numbers. A week the schedule in hand doesn't reach is left out,
    never guessed; with no weeks at all the games are named in words."""
    c = status_curves()[status_class(status)]
    if not any(c):
        return f"{status} with no return timeline: his later weeks count 0"
    games = list(games or [])
    if not games:
        return f"{status}, no timeline: {back_by(c[1], 'the next game')}, {pct(c[3])} by the third."
    return (f"{status}, no timeline: {back_by(c[1], games[0])}"
            + (f", {pct(c[3])} by Week {games[2]}" if len(games) > 2 else "") + ".")


def as_drop(ctx: Ctx, p: dict, wk: int) -> dict:
    """One of my players as a drop candidate, valued as the target who would replace him is and as
    trades and bids value him (trades.ros_weekly, lineup_entry), so the two are compared like for
    like: his card's rest of season (Ctx.ros_live, then return timelines), and with no return
    timeline of his own the no-timeline rule (absent_ros) on every later week; this week is our
    mean x his chance of playing. An Out player with no curve counted in full as a drop while
    trades and bids discounted him (code review 30 Nov 2026, TK-1 follow-up). A board's card is
    priced already (model.build_board: price_card), so it is the card itself; a card that isn't
    gets the same rule here, on a copy (no return state: the status curve)."""
    return price_card(ctx, None, p, wk)


RISING = 1.15            # later weeks this much over the next two: a rising projection ("future")
TARGET_ROWS = 10         # RB/WR/TE targets the page shows
IMPORTANCE_ROWS = 20     # rows that get the full lineup simulation up front: twice those shown
QUICK_SIMS = 50          # draws a week that rank a longer list first (bid_value.N_SIMS for the full one)
QUICK_ROWS = 60          # rows that get that short simulation: three times IMPORTANCE_ROWS
SECOND_LOOK = 12         # second-look rows the page shows
KEEPERS = 2              # keepers a team keeps each season
REPL_RANK = 4            # the 4th-best free agent at a position: still there next week
PLAYS_P = AV.SUB_SOUND_P  # our model says he plays at this chance or more: the line's "best add" bar, DropCost's later weeks


def plays_p() -> float:
    """PLAYS_P for this week's chance of playing (the Questionable line's best-add bar), or the derived cut when
    derived_r6 switches SUB_SOUND_P on (listed and unlisted rows want no separate value: reports/availability_cuts.md).
    DropCost's later weeks (later_if_plays) read the return curve's chance, whose own derived cut is 0.5: PLAYS_P."""
    return PLAYS_P if PLAYS_P != AV.SUB_SOUND_P else AV.sub_sound_p()


def team_byes(ctx: Ctx, wk: int) -> dict[str, set[int]]:
    teams = {t for (t, w) in ctx.cur.games}
    return {t: {w for w in range(wk, LAST_REG_WEEK + 1) if (t, w) not in ctx.cur.games} for t in teams}


def lineup_entry(p: dict, wk: int, byes: dict) -> dict:
    """A rostered player for bid_value: this week his chance of playing x value (0 if he can't
    play), later weeks his rest-of-season weekly values (byes, return timelines).
    - Later weeks come from his card's ros.weekly (Ctx.ros_live: every rostered player has one,
      a QB, K or DEF on his bye included).
    - The explicit fallback for a card without it: his level this week (mean, healthy or expected
      points), else his rest-of-season value a week, in every week his team plays. A player we
      have a value for never counts 0 for the rest of the season (a QB on his bye did, and the
      empty QB slot pushed a free-agent QB's bid up to the "need" tier; code review, BM-3). Only a
      player with no value anywhere counts 0.
    - Absent with no return timeline of his own: absent_weeks (the measured return by status), as
      trades and drops, unless his card is priced already (priced_ros: never twice)."""
    status = (p.get("injury") or {}).get("status")
    avail = not p.get("bye") and not p.get("on_ir") and not p.get("inactive") \
        and not AV.expected_out(status)
    ros = p.get("ros") or {}
    # "If he plays" weeks (sim_weeks): the simulation draws the missed games itself (bid_value._hazard
    # is 1 - the delivery factor), so delivered weeks would count them twice. Absence-priced: as priced.
    rw = dict(wk_items(sim_weeks(ros)))
    tb = byes.get(p.get("team"), set())
    flat = next((v for v in (p.get("mean_pts"), p.get("healthy_pts"), p.get("exp_pts"), ros.get("value")) if v), 0.0)

    def weeks(rw: dict) -> dict:
        weekly = {}
        for w in range(wk, LAST_REG_WEEK + 1):
            if w == wk:
                weekly[w] = None if p.get("bye") else ((p.get("exp_pts") or 0.0) if avail else 0.0)
                continue
            weekly[w] = rw.get(w) if rw else (None if w in tb else flat)
        return weekly
    weekly = weeks(rw)
    if not is_priced(ros):
        # The curve by status goes on his if-plays weeks, never on delivered ones (never both).
        weekly = absent_weeks(weekly, status, wk, this_week=False,
                              body=(p.get("injury") or {}).get("body_part")) or weekly
    return {"id": p["id"], "pos": p["pos"], "weekly": weekly}


def hurt_pending_ids(ctx) -> frozenset:
    """Sleeper ids of players hurt in the game just played whose report hasn't ruled: the matrix gives
    them a chance this week (model.hurt_pending on matrix_values, the one rule their cards use)."""
    import model
    return frozenset(pid for pid, m in (getattr(ctx, "matrix_values", None) or {}).items()
                     if model.hurt_pending(m))


_PENDING = ("hurt pending",)   # mates_out's cache key for hurt_pending_ids (never a team)
_REPORT = ("report",)          # mates_out's cache key for this week's nflverse report statuses by gsis


def mates_out(ctx, inp, team, pos, wk, pid, cache: dict) -> list[dict]:
    """Players to gamble on: his teammates listed out or in doubt (spikes.mates_out), in this board's
    words. A teammate whose card gives him a chance (hurt_pending_ids) is "listed Out, not ruled on yet",
    never "is out": no two places on a board disagree about a player (review, 2 Dec 2026). Statuses are
    the more serious of this week's nflverse report and Sleeper's live status (one rule)."""
    import spikes
    if _PENDING not in cache:
        cache[_PENDING] = hurt_pending_ids(ctx)
    if _REPORT not in cache:
        cache[_REPORT] = {k: r.get("report_status") for k, r in _report_index(ctx, inp).items()
                          if isinstance(k, str) and r.get("report_status")} if getattr(inp, "injuries", None) else {}
    return spikes.mates_out(ctx.cur, inp.sleeper_players, team, pos, wk, pid, nflverse_team, cache,
                            pending=cache[_PENDING], live=getattr(inp, "injury_source", None) == "sleeper",
                            report=cache[_REPORT])


def pickup_player(ctx: Ctx, inp, pid: str, pos: str, this_week: float | None, sp: dict, wk: int) -> dict:
    """A free agent as the planner reads a player (model.planner_player): this week's number as his
    waiver row shows it, his value if he plays and his listing from the same sources as my own
    players' cards (matrix_values, model._status), and his team's game."""
    import model
    team = nflverse_team(sp.get("team") or (pid if pos == "DEF" else None))
    g = ctx.cur.games.get((team, wk)) if team else None
    m = (getattr(ctx, "matrix_values", None) or {}).get(pid) or {}
    gsis = ctx.cur.gsis_for(sp) if pos not in ("DEF",) else None
    return model.planner_player(pid, player_name(pid, sp), pos, team, this_week, g,
                                injury=model._status(inp, sp, gsis), healthy_pts=m.get("healthy"),
                                mean_pts=m.get("mean"), p_basis=m.get("p_basis"))


TARGET_POS = SKILL + ("QB",)   # ranked waiver targets (rule 8 has no position limit); K/DEF: kdef_block


def qb_target(ctx: Ctx, inp, pid: str, sp: dict, ret, wk: int) -> tuple | None:
    """A free-agent QB as a waiver target (BACKLOG M4), in the shape build's targets loop keeps:
    (pid, sp, prof, ros, this, rnote, stash, m, usage). Valued as every QB card is: the priced rest
    of season (ros_priced: Ctx.ros_live -> model.qb_ros, then the absence rule), this week our
    model's value (Ctx.live_values, else matrix_values), as the RB/WR/TE targets read theirs.
    None for a QB our model can't value (no rest of season: model._keep_qbs, an unvalued QB never
    outranks a valued one), one with no team, or one ruled out or off the active list (no QB stash:
    a hurt QB's return is priced on my roster's cards only). No usage model at QB: usage = ros."""
    team = nflverse_team(sp.get("team")) if sp.get("team") else None
    if not team or AV.is_out_now(sp.get("injury_status")) or sp.get("status") != "Active":
        return None
    ros = ros_priced(ctx, inp, pid, sp, ret)
    if not ros or not ros.get("weekly") or not ros.get("value"):
        return None
    m = (getattr(ctx, "matrix_values", None) or {}).get(pid)
    t = ((ctx.live_values(pid, team)[0] if getattr(ctx, "live_values", None) else None) or m) if m else None
    if t:
        this = {"exp_pts": t["value"], "healthy": this_week_healthy(t), "p_play": t.get("p_play")}
    else:
        v = wk_get(ros["weekly"], wk)
        this = None if v is None else {"exp_pts": v, "healthy": None, "p_play": None}
    rnote = (ros.get("absence_rule") or {}).get("note")
    prof = {"pos": "QB", "team": team, "role": None}
    return pid, sp, prof, ros, this, rnote, False, m, ros["value"]


def usage_priced(ctx: Ctx, inp, ret, pid: str, sp: dict, prof: dict, wk: int) -> dict | None:
    """Our usage model's rest of season (Ctx.skill_ros, k = 1) as a card reads: priced_ros with his
    injury, so the second look compares it with a drop on one basis (both delivered, or his curve)."""
    return priced_ros(ctx, ret, pid, sp, ctx.skill_ros(prof, wk, 1.0), wk, *injury_of(ctx, inp, sp))


def sim_weeks(ros: dict | None) -> dict:
    """The weeks the lineup simulation (bid_value) is fed: "if he plays" for a delivered card, the
    priced weeks for a card an absence rule priced. One basis for my roster, the candidate and the
    replacement level; the simulation's hazard is the delivery factor (never counted twice)."""
    import delivery as DL
    return DL.if_plays(ros)


def cand_entry(pid: str, pos: str, this_week: float | None, weekly: dict, wk: int) -> dict:
    out = {}
    for w in range(wk, LAST_REG_WEEK + 1):
        v = wk_get(weekly, w)
        out[w] = (this_week or 0.0) if (w == wk and v is not None) else v
    return {"id": pid, "pos": pos, "weekly": out}


def rising(weekly: dict, wk: int) -> bool:
    near = [v for w, v in weekly.items() if wk <= w <= wk + 1 and v]
    far = [v for w, v in weekly.items() if w >= wk + 2 and v]
    return bool(near and far) and statistics.mean(far) >= RISING * statistics.mean(near)


def future_signal(sp: dict, weekly: dict, wk: int) -> bool:
    """The breakout sign behind a "future" class (bid_value.future_sign): a rising projection, for
    any player. Being a rookie is not one: his future is his keeper value, which bid_value counts in
    dollars (future_dollars), so a rookie with neither is a bench player like anyone else."""
    return rising(weekly, wk)


def my_playoff_prob(ctx: Ctx, inp) -> float | dict | None:
    """My chance of making the playoffs (scripts/league_sim.py), or None without
    the league's matchups (bid_value then counts playoff weeks at one half).
    In the playoff weeks, {week: share} instead (stakes.bracket_week_shares on the bracket block's
    week_goal): the goal weight of the title or last-place game I may play that week, 0 for a bye,
    a place game or a season over, so an eliminated team bids only its keeper dollars."""
    # The simulation is league-wide (every team's odds): run once per Ctx, read per roster.
    odds = ctx.__dict__.get("_playoff_odds")
    if odds is None:
        odds = {}
        if inp.matchups_by_week and inp.rosters:
            try:
                import league_sim
                teams = {t for (t, w) in ctx.cur.games}
                blk = league_sim.league_block(
                    inp.league, inp.matchups_by_week, getattr(ctx, "matrix_values", {}) or {}, inp.sleeper_players,
                    team_byes={t: {w for w in range(1, 19) if (t, w) not in ctx.cur.games} for t in teams},
                    week=inp.week, my_roster_id=inp.roster_id, rosters=inp.rosters, n=2000,
                    brackets=getattr(inp, "brackets", None))
                if (blk or {}).get("bracket"):
                    import stakes
                    g = stakes.config_goals()
                    odds = {t["roster_id"]: stakes.bracket_week_shares(t.get("week_goal"), g)
                            for t in blk.get("teams", [])}
                else:
                    odds = {t["roster_id"]: t["playoff_prob"] for t in (blk or {}).get("teams", [])}
            except Exception as e:  # noqa: BLE001
                inp.warnings.append(f"Bid values without playoff odds ({type(e).__name__})")
        ctx.__dict__["_playoff_odds"] = odds
    return odds.get(inp.roster_id)


def keeper_context(inp, players: list[dict], teams: int, ctx=None) -> dict | None:
    """My keepers as the keeper block has them (keepers.league_context: the same rows, picks held
    and kept seasons, from the build's shared cache), for what a drop loses (keeper_loss) and what
    a pickup adds (keeper_facts)."""
    import keepers
    import model as MD
    kc = keepers.league_context(inp, MD.shared(ctx, "keeper_rows", dict) if ctx is not None else {})
    if not kc:
        return None
    mine = {x["id"]: x["value"] for x in kc["rows"] if x.get("value") is not None}
    return {**kc, "mine": mine, "fa": {}}


def stakes_mod():
    import stakes
    return stakes


def keepers_mod():
    import keepers
    return keepers


def keeper_loss(kc: dict | None, pid: str) -> float:
    """Keeper value (season points) I lose by dropping one of my players: keepers.keeper_loss, the
    option (his chance to be worth his pick next August, among my best KEEPERS). The one method."""
    return keepers_mod().keeper_loss(kc, pid)


def later_if_plays(v: float, pb: float) -> float:
    """A later week the absence rule priced at v = his number x pb (the chance he is back by then), as
    DropCost's lineup reads it (owner, 11 Dec 2026: "Our model should be able to judge whether or not
    a player will play"; review S2): his if-plays number at PLAYS_P or more, else a hole (0)."""
    return v / pb if pb >= PLAYS_P else 0.0   # pb is the return curve's chance: derived 0.5 on its own rows, so not plays_p()


def playoff_goal_weeks(p_po) -> bool:
    """True in the playoff weeks, when my_playoff_prob gives each week's share from the brackets
    (stakes.bracket_week_shares): waivers then weigh every week by bid_value.week_weights on those
    shares, the one weight (owner, 16 Dec 2026: "This week is the most important")."""
    return isinstance(p_po, dict)


def goal_avg(weekly: dict, first: int, wts: dict) -> float:
    """Points a weighted week from `first` on the playoff weights (bid_value.week_weights on the
    brackets' shares): sum(weight x points) / sum(weight); a bye counts 0, a dead week (weight 0,
    a bye, a place game, a season over) not at all. 0 when no week from `first` counts: a switch or
    an add that only helps in weeks I'm unlikely to play a game that matters is worth that little."""
    ws = [(w, float(v)) for w, v in wk_items(wts) if w >= first and v and v > 0]
    n = sum(v for _, v in ws)
    if n <= 0:
        return 0.0
    return round(sum(v * float(wk_get(weekly, w) or 0.0) for w, v in ws) / n, 2)


class DropCost:
    """The one method for what dropping one of my players costs (owner, 4 Dec 2026: "Drop Warren is
    still a suggestion in waivers. This is wrong ... He is the TE to play for me rest of season"):
    the points the best lineup I'd set (lineup.py on the league's slots) loses in each week without
    him, each week weighted as the rows and bids are (bid_value.week_weights: Weeks 15-17 at 1.5x my
    playoff chance; `weights`, built once a build; review S1, 11 Dec 2026) (rule 8).
    Each week's values are the cards' priced weeks (Ctx.ros_live, then the absence rule: as_drop),
    for my whole roster; a missing week (bye, None) is 0.
    - Weeks: those after this one always. This week counts only when the move lands before this
      week's games (now=True: a pickup who plays this week, rule 8), on this week's values
      (this_week: {id: our mean x his chance of playing}, lineup_entry's), and never for a player
      whose game has kicked off (`locked`: his points are banked whoever is dropped). Otherwise
      what a drop costs this week is the claim-now-or-wait call's (stakes).
    - floors {pos: points or {week: points}}: the free agent still there (the REPL_RANK-th best at
      his position that week, on the cards' basis: weekly_floors). A slot is worth at least him
      (lineup.py's replacement), so a player starts only when he beats what waivers offer: a bye
      cover no better than the waiver pool is still a bench player, and a drop costs only what he
      adds over the pool. The one-week stream's drop cost is this number too (lineup_cost).
    - starts(pid): the weeks after this one he is in that best lineup. A player who starts in any
      of them, or in this week's lineup, is not a bench drop (bench_drop): a TE on bye this week who
      starts every week after it is the TE I play, not a spare.
    - loss(pid, add, now): weighted points lost without him; with `add` ((pos, {week: pts}), a
      pickup in his place) what the lineup loses net of the pickup (negative: the move gains). A
      drop's rank (key) and every place a drop is chosen (best_drop) read it.
    - block {pid: points} (scripts/block_value.py; owner, 17 Dec 2026, on Daniels): what dropping him
      hands this week's opponent, in the same weighted lineup points; the drop's rank (key), its
      lineup_cost (the list, a stream's cost) and drop_worth add it, as they add keeper value."""

    def __init__(self, slots, cards: list[dict], wk: int, floors: dict | None = None,
                 this_week: dict | None = None, locked=(), keeper: dict | None = None,
                 weights: dict | None = None, playoff: bool = False, block: dict | None = None):
        self.slots = list(slots)
        self.block = {k: v for k, v in (block or {}).items() if v}
        # playoff: a playoff week (the brackets' shares, playoff_goal_weeks). A drop made before his
        # game costs this week too, at its full weight, and this week's starter is no bench drop:
        # this week is the one that counts most (owner, 16 Dec 2026, on McConkey). Needs this_week.
        self.playoff = bool(playoff) and this_week is not None
        self.keeper = dict(keeper or {})      # {id: keeper_loss}: a drop row's own keeper_loss wins
        self.wk = wk
        self.weeks = [w for w in range(wk + 1, LAST_REG_WEEK + 1)]
        self.all_weeks = ([wk] if this_week is not None else []) + self.weeks
        # weights: bid_value.week_weights(wk, my playoff chance), the rows' table; none given (a library
        # call) is that table at a playoff chance of 1 (Weeks 15-17 at 1.5x).
        wts = weights if weights is not None else bid_value.week_weights(wk, 1.0)
        self.wt = {w: float(wts.get(w, 0.0)) for w in self.all_weeks}
        self.locked = set(locked)
        self.floors = {}
        for w in self.all_weeks:
            f = {pos: (wk_get(v, w) if isinstance(v, dict) else v) for pos, v in (floors or {}).items()}
            f = {pos: v for pos, v in f.items() if v}
            self.floors[w] = LU.slot_floors(self.slots, f) if f else None
        self.pos = {p["id"]: p["pos"] for p in cards}
        self.val = {}
        for p in cards:
            wkly = (p.get("ros") or {}).get("weekly") or {}
            vals = {w: wk_get(wkly, w) for w in self.weeks}
            # A later week the absence rule chance-scaled (ros.p_back, 0 < p < 1): our model judges
            # whether he plays (owner, 11 Dec 2026; review S2). At PLAYS_P or more he counts at his
            # if-plays number, under it the week is a hole. A certain absence (p 0) stays a hole.
            back = (p.get("ros") or {}).get("p_back") or {}
            for w in self.weeks:
                pb = wk_get(back, w)
                if vals.get(w) is not None and pb is not None and 0 < pb < 1:
                    vals[w] = later_if_plays(vals[w], pb)
            if this_week is not None:
                vals[wk] = this_week.get(p["id"])
            self.val[p["id"]] = {w: float(v) for w, v in vals.items() if v is not None and v > 0}
        self.base, self.lineups = {}, {}
        for w in self.all_weeks:
            self.base[w], self.lineups[w] = self._best(w)
        self._loss = {}

    def _best(self, w, drop=None, add=None):
        ids = [i for i in self.val if i != drop and self.val[i].get(w)]
        pos = [self.pos[i] for i in ids]
        vals = [self.val[i][w] for i in ids]
        if add is not None and (add[1] or {}).get(w):
            ids.append(None)
            pos.append(add[0])
            vals.append(float(add[1][w]))
        total, picks = LU.pick_total(self.slots, pos, vals, floors=self.floors[w])
        return total, {ids[i] for i in picks if i >= 0}

    def starts(self, pid) -> list[int]:
        """Weeks after this one the best lineup misses him by MIN_GAIN or more: a player a hair over the
        waiver floor in one week (a spare K over the 4th free-agent K by 0.4) still counts as bench."""
        # A playoff week: this week's starter counts whatever the margin (owner, 16 Dec 2026, on
        # McConkey: a starter in the week that matters most is no drop, even with his sub close behind).
        now_ = [self.wk] if self.playoff_starter(pid) else []
        return now_ + [w for w in self.weeks if pid in self.lineups[w] and self.base[w] - self._best(w, pid)[0] >= MIN_GAIN]

    def playoff_starter(self, pid) -> bool:
        """In a playoff week (playoff=True) whose game counts (weight above 0: not a bracket bye, a
        place game, out or a season over), he is in this week's best lineup and hasn't kicked off."""
        return (self.playoff and self.wt.get(self.wk, 0.0) > 0 and pid not in self.locked
                and pid in self.lineups.get(self.wk, set()))

    def loss(self, pid, add=None, now: bool = False) -> float:
        """Weighted lineup points lost without him (net of `add`, a pickup): the weeks after this
        one, and this week too when now (and DropCost was given this week's values)."""
        ck = (pid, now)
        if add is None and ck in self._loss:
            return self._loss[ck]
        aw = None
        if add is not None:
            aw = (add[0], {w: v for w, v in wk_items(add[1]) if v is not None})
        out = 0.0
        for w in (self.all_weeks if (now or self.playoff) else self.weeks):
            gone = None if (w == self.wk and pid in self.locked) else pid
            # In a playoff week the drop costs this week even when the pickup can't play it (now
            # False): he comes in only from next week.
            aw_ = aw if (w != self.wk or now or aw is None) else (aw[0], {k: v for k, v in aw[1].items() if k != w})
            if gone not in self.lineups[w] and (aw_ is None or not aw_[1].get(w)):
                continue        # he doesn't start that week and nobody comes in: no change
            out += self.wt[w] * (self.base[w] - self._best(w, gone, aw_)[0])
        out = round(out, 2)
        if add is None:
            self._loss[ck] = out
        return out

    def weekly_loss(self, pid, add=None) -> dict[int, float]:
        """{week: lineup points lost without him (net of `add`)} in the weeks after this one,
        unweighted: loss() week by week, for pricing a drop in playoff odds (stakes.week_values)."""
        aw = None
        if add is not None:
            aw = (add[0], {w: v for w, v in wk_items(add[1]) if v is not None})
        out = {}
        for w in self.weeks:
            if pid not in self.lineups[w] and (aw is None or not aw[1].get(w)):
                continue
            d = self.base[w] - self._best(w, pid, aw)[0]
            if abs(d) >= 0.005:
                out[w] = round(d, 2)
        return out

    def key(self, d: dict, add=None, now: bool = False) -> tuple:
        """A drop's rank, cheapest first: lineup points lost (plus the keeper value he takes with
        him), then this week's starter after a bench player (dropped now he costs this week too),
        then rest of season, then name. d: a drop row (player_id) or a card (id)."""
        pid = d.get("player_id", d.get("id"))
        ros = d.get("ros")
        ros = ros.get("value") if isinstance(ros, dict) else ros
        # A playoff week: this week's starters are the last drops (playoff_starter), whatever the sums.
        return (self.playoff_starter(pid), self.loss(pid, add, now) + self.kl(d) + self.bl(d), bool(d.get("starter")), ros or 0.0,
                d.get("name") or "")

    def best_drop(self, drops: list[dict], add=None, now: bool = False) -> dict | None:
        """The drop the best lineup misses least (key), with `add` in his place when given."""
        return min(drops, key=lambda d: self.key(d, add, now), default=None)

    def mark(self, d: dict) -> dict:
        """A drop row's lineup facts: start_weeks (weeks after this one he starts) and lineup_cost
        (the weeks after this one, plus keeper value: the candidates' rank and a stream's cost)."""
        d["start_weeks"] = self.starts(d["player_id"])
        d["lineup_cost"] = round(self.loss(d["player_id"]) + self.kl(d) + self.bl(d), 1)
        if self.bl(d):
            d["block"] = self.bl(d)
        return d

    def bl(self, d: dict) -> float:
        """What dropping him hands this week's opponent (block_value), 0 when nothing."""
        return self.block.get(d.get("player_id", d.get("id")), 0.0)

    def kl(self, d: dict) -> float:
        """The keeper value he takes with him: the row's keeper_loss, else the one DropCost was given."""
        if d.get("keeper_loss") is not None:
            return d["keeper_loss"]
        return self.keeper.get(d.get("player_id", d.get("id")), 0.0)


def block_claims(ctx: Ctx, blk, rows: list[dict], plan: dict, drops_any: list[dict], dcost: "DropCost",
                 owned: set, dropped: set, sps: dict, my_left: float, wts: dict, wk: int | None = None,
                 min_bid: float = 0.0) -> list[dict]:
    """Block moves on the claim side (scripts/block_value.py; owner, 17 Dec 2026). A row that plays for me
    carries its block value as a mark (`block`, `block_mark`; its gain, rank and bid are unchanged). A pure
    block (a free agent I'd not start, my recent drops included: re-claiming Daniels is the owner's case,
    and the only way a recent drop comes back, rule 8) is listed only when its block value clears MIN_NET
    after its drop's cost (DropCost.key: lineup points, keeper value and that drop's own block), never with
    a drop or an add the plan already uses, after every real add (a separate list)."""
    import block_value as BV
    if blk is None or not blk.team:
        return []
    mark_blocks(blk, rows)
    steps = plan.get("steps") or []
    used = {(s_.get("drop") or {}).get("id") for s_ in steps} | {(s_.get("add") or {}).get("id") for s_ in steps}
    skip = {r["player_id"] for r in rows} | used
    pool = [d for d in drops_any if d["id"] not in used]

    def drop_cost():
        # The block claim lands before his game this week, so the drop goes now: this week counts too.
        d = dcost.best_drop(pool, None, True)
        if d is None:
            return None, 0.0
        return {"player_id": d["id"], "name": d["name"], "pos": d["pos"]}, dcost.key(d, None, True)[1]
    mv = getattr(ctx, "matrix_values", None) or {}
    cands = sorted({pid for pid in mv if pid not in owned} | set(dropped))
    fas = [(pid, player_name(pid, sps.get(pid, {}))) for pid in cands
           if (sps.get(pid) or {}).get("position") in BV.BLOCK_POS]
    out = BV.block_rows(blk, fas, drop_cost, skip, bid_value.dollars_per_point(my_left, wts), my_left, min_bid=min_bid)
    for r in out:
        r["recent_drop"] = r["player_id"] in dropped
        g = ctx.cur.games.get(((sps.get(r["player_id"]) or {}).get("team"), wk)) if wk is not None else None
        r["kickoff_utc"] = iso(g["kickoff"]) if g and g.get("kickoff") else None
    return out


FLOOR_LOG_TOP = 5     # derivation logging: the best free agents kept per position beside the floor


def floor_table(targets, floors: dict, wk: int) -> dict:
    """The drop floor's log (waivers "derive_floor", the wide ledger's "floor"; reports/redo_r6_sweep.md section 9):
    per position the rank in use (k), this and next week's floor (fl: [[week, floor]]) and the FLOOR_LOG_TOP best free agents by next
    week's value, [id, this week, next week], so the best one still free a week on can be checked against it.
    targets: build()'s tuples (id, Sleeper row, profile, ros, ..., rostered at [6])."""
    out = {}
    for pos in TARGET_POS:
        pool = sorted(((wk_get(t[3].get("weekly") or {}, wk + 1) or 0.0, str(t[0]), wk_get(t[3].get("weekly") or {}, wk))
                       for t in targets if t[2]["pos"] == pos and not t[6]), key=lambda x: (-x[0], x[1]))
        if not pool and not floors.get(pos):
            continue
        out[pos] = {"k": repl_rank(pos), "fl": [[w, round(v, 2)] for w, v in wk_items(floors.get(pos)) if w <= wk + 1],
                    "top": [[pid, None if a is None else round(a, 2), round(b, 2)] for b, pid, a in pool[:FLOOR_LOG_TOP]]}
    for pos in ("K", "DEF"):        # their floors only (their free agents are kdef_pool's, not targets)
        if floors.get(pos):
            out[pos] = {"k": repl_rank(pos), "fl": [[w, round(v, 2)] for w, v in wk_items(floors[pos]) if w <= wk + 1]}
    return out


def repl_rank(pos: str | None = None) -> int:
    """REPL_RANK, or the rank derived for `pos` when derived_r6 switches it on (K and DEF under their own name)."""
    return max(1, int(derived_r6.value("REPL_RANK_KDEF" if pos in ("K", "DEF") else "REPL_RANK", REPL_RANK, pos)))


def weekly_floors(weeklies: list[dict], weeks, pos: str | None = None) -> dict[int, float]:
    """{week: the REPL_RANK-th best value that week} over free agents' weekly values (fewer than
    REPL_RANK playing that week: the last one): DropCost's floor at one position (`pos`: repl_rank)."""
    k = repl_rank(pos)
    out = {}
    for w in weeks:
        vals = sorted((v for x in weeklies if (v := wk_get(x, w)) is not None), reverse=True)
        if vals:
            out[w] = vals[min(k, len(vals)) - 1]
    return out


def bench_drop(d: dict) -> bool:
    """Rule 8's bench player, for a one-week stream's drop: he isn't in this week's lineup, nor in
    the best lineup in any week after it (DropCost.starts), nor a starter's auto-sub this week. The
    stream is a this-week move but its drop is gone for the rest of the season, so "bench" is bench
    in every week left."""
    return not d.get("starter") and not d.get("start_weeks") and not d.get("auto_sub_for")


def starters_note(starting: list[dict], cap: int = 80) -> str:
    """": Warren, McConkey and 3 more start later weeks; Okonkwo this week": who a stream may not drop
    because he starts (bench_drop), in last names, two a group at most, kept short (cap) so the K/DEF
    card's hold line ("Keep X: no stream of Y, " + this) stays within 140 characters."""
    if not starting:
        return ""
    from suggestions import last_name

    def names(ds):
        nm = [last_name(d.get("name")) for d in ds[:2]]
        more = len(ds) - len(nm)
        return (", ".join(nm) + f" and {more} more") if more else " and ".join(nm)
    later = [d for d in starting if d.get("start_weeks")]
    now_ = [d for d in starting if not d.get("start_weeks") and d.get("starter")]
    sub = [d for d in starting if not d.get("start_weeks") and not d.get("starter") and d.get("auto_sub_for")]
    parts = []
    if later:
        parts.append(f"{names(later)} start{'s' if len(later) == 1 else ''} later weeks")
    if now_:
        parts.append(f"{names(now_)} this week")
    if sub:
        parts.append(f"{names(sub)} {'is an auto-sub' if len(sub) == 1 else 'are auto-subs'}")
    out = ": " + "; ".join(parts)
    return out if len(out) <= cap else ": " + parts[0][:cap - 2]


def drop_candidates_by_cost(drop_all: list[dict], wk: int, n: int = 3, weights: dict | None = None,
                            playoff: bool = False) -> list[dict]:
    """The first n drop candidates, cheapest first on lineup_cost (DropCost: the points the best
    lineup loses without him in the weeks after this one, on DropCost's week weights (`weights`,
    bid_value.week_weights: Weeks 15-17 at 1.5x my playoff chance), plus keeper value);
    ties: this week's bench before this week's starter, then rest of season, then name. Each row
    gets cost_wk, that cost a weighted week, and cost_from, the first week it counts, so the order
    and the number shown agree. A row without lineup_cost (never in practice) sorts last.
    A player who starts in a week after this one (start_weeks) is not a bench drop and is not listed
    (owner, 4 Dec 2026: Warren); a pickup can still take his place as a target's drop, which that row
    shows. drop_all's own order is left as it is (the plan reads it)."""
    wts = weights if weights is not None else bid_value.week_weights(wk, 1.0)
    # playoff (DropCost playoff=True): this week is in the cost, so it is in the weeks too.
    first = wk if playoff else wk + 1
    weeks = sum(wts.get(w, 0.0) for w in range(first, LAST_REG_WEEK + 1))
    for d in drop_all:
        c = d.get("lineup_cost")
        d["cost_wk"] = round(c / weeks, 2) if c is not None and weeks > 0 else None
        d["cost_from"] = first if weeks > 0 else None
    key = lambda d: (d.get("lineup_cost") is None, d.get("lineup_cost") or 0.0, bool(d.get("starter")),
                     d.get("ros") or 0.0, d.get("name") or "")
    return sorted((d for d in drop_all if not d.get("start_weeks")), key=key)[:n]


def keeper_facts(kc: dict | None, pid: str, sp: dict) -> dict | None:
    """A free agent's keeper facts for my team (keepers.pickup, the roster's own row): the round he
    keeps at, his value over that pick, whether I hold it, and "gain", what he adds to my best
    keepers. Worked out once a player a build."""
    if not kc:
        return None
    if pid not in kc["fa"]:
        import keepers
        kc["fa"][pid] = keepers.pickup(pid, sp, kc["rows"], kc["owned"], kc["picks"], kc["transactions"],
                                       kc["season_points"], kc["season"], kc["teams"], kc["params"], kc["kept"],
                                       kc["keep"])
    return kc["fa"][pid]


def keeper_points(kc: dict | None, pid: str, sp: dict) -> float:
    """Next-season keeper value (season points) a pickup adds to my keepers: keeper_facts' gain,
    0 unless he beats my second keeper (or fills an empty spot) at his own round, on a pick I hold."""
    return (keeper_facts(kc, pid, sp) or {}).get("gain") or 0.0


def keeper_mark(k: dict | None) -> str | None:
    """"keeps at a 10th (+4.2)": the keeper fact in a bid's reason, for a player worth more than
    the pick he costs on a pick I hold."""
    if not k or not k.get("keepable") or (k.get("value") or 0) <= 0:
        return None
    import keepers
    o = keepers.ordinal(k["round"])
    return f"keeps at {keepers.article(o)} {o} ({k['value']:+.1f})"


# ---------------------------------------------------------------------------
# Keeper stashes (owner, 7 Dec 2026; keepers.stash_list): free agents worth adding now to keep next
# season, each with the drop it costs me and, once the league odds are in (price_stashes), what that
# drop does to this season's playoff odds.
# ---------------------------------------------------------------------------
def last_waiver_run(ctx: Ctx, settings: dict, tm: dict) -> dict:
    """The last waiver run of the season. Sleeper's settings have no waiver deadline (only
    `trade_deadline`, `disable_adds` and `offseason_adds`), so claims run daily until the fantasy
    season's last game (Week LAST_REG_WEEK): the last run is the latest run day, at the run hour
    (Pacific), before that week's last kickoff. A keeper must be on the roster when the season
    ends (no adds in the off-season unless `offseason_adds`), so this is the last day to stash one."""
    kos = [g["kickoff"] for (t, w), g in ctx.cur.games.items() if w == LAST_REG_WEEK and g.get("kickoff")]
    out = {"week": LAST_REG_WEEK, "trade_deadline": settings.get("trade_deadline"),
           "disable_adds": bool(settings.get("disable_adds")), "offseason_adds": bool(settings.get("offseason_adds"))}
    if not kos or out["disable_adds"]:
        return out
    last_ko = max(kos).astimezone(PT)
    names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    days = {names.index(d) for d in (tm.get("run_days_pt") or []) if d in names}
    if tm.get("daily") or not days:
        days = set(range(7))
    hour = int(settings.get("daily_waivers_hour") or 7)
    for back in range(0, 8):
        run = (last_ko - timedelta(days=back)).replace(hour=hour, minute=0, second=0, microsecond=0)
        if run < last_ko and run.weekday() in days:
            run_utc = run.astimezone(timezone.utc)
            return {**out, "run_utc": iso(run_utc), "run_sast": sast(run_utc)}
    return out


def keeper_stash(ctx: Ctx, inp, kc: dict | None, drop_rows: list[dict], dcost, fa_weekly: dict,
                 dropped: set, last_run: dict) -> dict | None:
    """board.waivers.keeper_stash: keepers.stash_list over every free agent (keepers.free_agent_rows,
    every round), each with the drop it costs (the cheapest drop candidate, DropCost's order; none
    when my roster has an open spot) and that drop's weekly lineup loss net of the stash's own
    weeks this season (`_loss_weeks`, priced in playoff odds by price_stashes)."""
    import keepers
    import model as MD
    if not kc:
        return None
    cache = MD.shared(ctx, "keeper_rows", dict) if ctx is not None else {}
    fa = keepers.free_agent_rows(cache, inp.rosters, kc["picks"], kc["transactions"], kc["season_points"],
                                 inp.sleeper_players, kc["season"], kc["teams"], kc["params"], kc["kept"],
                                 kc["owned"], min_round=1)
    me = next((r for r in inp.rosters if r["roster_id"] == inp.roster_id), {})
    active = len(set(me.get("players") or []) - set(me.get("reserve") or []) - set(me.get("taxi") or []))
    # Sleeper's roster_positions are the active spots (starters and BN); IR and taxi are separate settings.
    open_spots = max(len(inp.league.get("roster_positions") or []) - active, 0)
    drop = None if open_spots else (drop_rows[0] if drop_rows else None)
    blk = keepers.stash_list(kc["rows"], fa, kc["keep"], kc["owned"], drop and drop["player_id"], dropped)
    for r in blk["rows"]:
        r["line"] = keepers.stash_line(r["round"], r["p_worth"])
        if drop is not None:
            add = (r["pos"], fa_weekly.get(r["id"]) or {})
            r["drop"] = {"id": drop["player_id"], "name": drop["name"], "pos": drop["pos"],
                         "ros_cost": round(dcost.loss(drop["player_id"], add), 1),
                         "keeper_loss": drop.get("keeper_loss") or 0.0}
            r["_loss_weeks"] = dcost.weekly_loss(drop["player_id"], add)
    return {**blk, "open_spots": open_spots, "no_drop": drop is None and not open_spots,
            "last_run": last_run, "season": kc["season"] + 1, "keep": kc["keep"]}


def price_stashes(board: dict) -> None:
    """Each stash's drop in this season's odds (stakes.week_values: per point, each week): playoff
    (and title) odds lost, and `suggest` on the top row when he clearly beats the drop on keeper
    value (adds STASH_SUGGEST_ADD or more net of the drop, could beat my 2nd keeper) at no cost to
    my playoff odds (under half a point) and the last waiver run is still ahead."""
    import keepers
    import stakes
    ks = (board.get("waivers") or {}).get("keeper_stash")
    if not ks:
        return
    wv = stakes.week_values(board) if board.get("league_odds") else {}
    for r in ks.get("rows") or []:
        lw = r.pop("_loss_weeks", None)
        if r.get("drop") is None or not wv:
            continue
        r["drop"]["playoff_cost"] = round(sum(v * (wk_get(wv, w) or {}).get("playoff", 0.0) for w, v in (lw or {}).items()), 4)
        r["drop"]["title_cost"] = round(sum(v * (wk_get(wv, w) or {}).get("title", 0.0) for w, v in (lw or {}).items()), 4)
        # Playoff weeks (the bracket block): the toilet bowl's stake, odds of not finishing last lost.
        r["drop"]["last_cost"] = round(sum(v * (wk_get(wv, w) or {}).get("last", 0.0) for w, v in (lw or {}).items()), 4)
    # The gate's cost: playoff odds in the regular season; in the playoff weeks (playoff odds are
    # settled) the title and last-place odds the drop loses.
    bracket_mode = bool((board.get("league_odds") or {}).get("bracket"))

    def cheap(d: dict) -> bool:
        keys = ("title_cost", "last_cost") if bracket_mode else ("playoff_cost",)
        return all(d.get(k) is not None and d[k] < 0.005 for k in keys)
    run = (ks.get("last_run") or {}).get("run_utc")
    gen = board.get("generated_at")
    if run and gen and gen >= run:
        return
    # The first row (best option first) that passes every gate; a carryover projection on fewer than
    # CARRY_MIN_GAMES games is outside the fit (keepers.CARRY_MIN_GAMES) and is never suggested.
    for r in ks.get("rows") or []:
        if (r.get("kind") == "contender" and (r.get("adds") or 0.0) >= keepers.STASH_SUGGEST_ADD
                and (r.get("basis") or (r.get("games") or 0) >= keepers.CARRY_MIN_GAMES)
                and (ks.get("open_spots") or (r.get("drop") and cheap(r["drop"])))):
            r["suggest"] = True
            break


def mark_keepers(kc: dict | None, rows: list[dict], sps: dict) -> None:
    """row["keeper"] on every listed free agent but K and DEF: {round, value, keepable, needs_pick, why,
    p_worth, option, possible} (keepers.pickup)."""
    for r in rows:
        pid = r.get("player_id")
        k = keeper_facts(kc, pid, sps.get(pid) or {}) if pid and r.get("pos") in SKILL + ("QB",) else None
        if k:
            r["keeper"] = {x: k.get(x) for x in ("round", "value", "keepable", "needs_pick", "why",
                                                 "p_worth", "option", "possible")}


def market_of(bid: dict) -> dict:
    lo, hi = (bid.get("range") or [0, 0])[:2]
    return {"likely": bid.get("likely") or 0, "p25": lo, "p75": hi, "p90": bid.get("p90", hi),
            **({"pq": bid["pq"]} if "pq" in bid else {})}


def doubt_plays(players: list[dict], lineup_ids, played=()) -> list[dict]:
    """My roster as waivers value this week (owner, 11 Dec 2026: "A player like Devonta smith was
    limited twice this week, but it's to manage his workload and he wil play... Our model should be
    able to judge whether or not a player will play"): a starter of mine in doubt (status.in_doubt,
    model.player_in_doubt) and still to play counts as playing, at his healthy number, so no pickup
    gains this week by covering him (no row, bid, plan step or pre-screen admission). A certain
    absence (chance 0, ruled out) or a bye is still a hole. The page names those starters in one
    line instead (questionable_line). Copies only; later weeks are untouched (his card's weeks)."""
    import model
    out = []
    for p in players:
        h = p.get("healthy_pts") or 0.0
        if p["id"] in lineup_ids and p["id"] not in played and not p.get("bye") and h > 0 \
                and model.player_in_doubt(p):
            p = {**p, "exp_pts": max(h, p.get("exp_pts") or 0.0), "p_play": 1.0, "p_basis": None, "in_doubt": False,
                 "injury": {**(p.get("injury") or {}), "status": None}, "slot_value": None}
        out.append(p)
    return out


def _doubt_order(doubts: list[dict], nm) -> list[dict]:
    return sorted(doubts, key=lambda d: (d["p_play"] if d.get("p_play") is not None else 1.0, nm(d["name"]), d["name"]))


def questionable_add(doubts: list[dict], free_agents: list[dict], now=None, tm: dict | None = None,
                     nm=None) -> tuple[dict, dict] | None:
    """(starter, free agent) the questionable line names as "the best add before his game", or None:
    the most at-risk starter under PLAYS_P with a free agent who fits his spot, can be added before both
    games and beats my best sound cover (questionable_line's rule; fa_check counts that free agent as on
    my list, by his "id")."""
    if nm is None:
        import suggestions
        nm0 = suggestions.short_names([d["name"] for d in doubts] + [f["name"] for f in free_agents])

        def nm(n):
            return " ".join(nm0(n).replace(".", " ").split())
    for d in _doubt_order(doubts, nm):
        if d.get("p_play") is None or d["p_play"] >= plays_p():
            break
        fits = [f for f in free_agents if f["pos"] in d["fits"] and f.get("kickoff") is not None
                and (f.get("exp_pts") or 0.0) > (d.get("cover") or 0.0)
                and addable_before(f["kickoff"], now, tm) and addable_before(d.get("kickoff"), now, tm)]
        best = max(fits, key=lambda f: (f["exp_pts"], nm(f["name"])), default=None) if fits else None
        if best is not None:
            return d, best
    return None


def questionable_line(doubts: list[dict], free_agents: list[dict], now=None, tm: dict | None = None) -> str | None:
    """The one line at the end of Waivers on my starters in doubt (owner, 11 Dec 2026: "rather have a
    one liner at the end of waivers specifically speaking to questionable players. Our model should be
    able to judge whether or not a player will play"). A starter in doubt is no waiver need
    (doubt_plays); this line names them with our chance (model.to_play), most at risk first (ties on
    the short name): "Questionable: Kelce 88% to play, Smith 94% to play." The heading is
    "Questionable:" only when every starter it names is listed Questionable, else "In doubt:". For one
    under PLAYS_P (50%) it names the best free agent who fits his spot and can still be added before
    his game (addable_before), on our model's number this week, only when he beats my best sound bench
    cover for that starter (d["cover"]: rule 5's sub, status.sub_sound; review B1, 11 Dec): "Hurts 35%
    to play: Minshew is the best add before his game." Otherwise only the chance.
    doubts: [{"name", "p_play", "status", "fits": positions for his spot, "kickoff", "cover": points}]
    still to play; free_agents: [{"name", "pos", "exp_pts", "kickoff"}]. <= 2 sentences and SAY_MAX
    characters (model._say): numbers give way first, then names ("+N more"). A full stop in a name
    ("St. Brown") is dropped, so it never ends a sentence. None when nobody is in doubt."""
    import model
    import suggestions
    if not doubts:
        return None
    nm0 = suggestions.short_names([d["name"] for d in doubts] + [f["name"] for f in free_agents])

    def nm(n):
        return " ".join(nm0(n).replace(".", " ").split())
    rows = _doubt_order(doubts, nm)
    add = questionable_add(doubts, free_agents, now, tm, nm)

    def listing(ds, num=True, keep=None):
        ds = ds if keep is None else ds[:keep]
        more = 0 if keep is None else len(rows) - len(ds) - (1 if add else 0)
        bits = [nm(d["name"]) + (f" {model.to_play(d['p_play'])}" if num and d.get("p_play") is not None else "")
                for d in ds]
        if more > 0:
            bits.append(f"+{more} more")
        if not bits:
            return None
        head = "Questionable" if ds and all(AV.is_questionable(d.get("status")) for d in ds) else "In doubt"
        return f"{head}: " + ", ".join(bits)
    rest = [d for d in rows if not (add and d is add[0])]
    lead = f"{nm(add[0]['name'])} {model.to_play(add[0]['p_play'])}: {nm(add[1]['name'])} is the best add before his game" \
        if add else None
    short_lead = f"{nm(add[0]['name'])} in doubt: {nm(add[1]['name'])} is the best add before his game" if add else None
    leads = []
    for num, keep in [(True, None), (False, None)] + [(False, k) for k in range(len(rest) - 1, -1, -1)]:
        for ld in [lead, short_lead] if add else [None]:
            text = ". ".join(x for x in (ld, listing(rest, num, keep)) if x)
            if text:
                leads.append(text)
    return model._say(leads) if leads else None


class WeekMoves:
    """Rule 8, this week (owner, 1 Dec 2026: "When a player is projected higher than a starter of
    mine, he should be a waiver target, right? Otherwise, if he would replace the auto-sub, still a
    waiver target. We want the most points."). A pickup helps this week when the lineup is worth
    more after the move, and the lineup's worth is the board's own: the planner (model.week_planner:
    the lineup choice, rule 5's auto-subs and each slot's worth, model.lineup_worth) is run on the
    roster as it is, without the drop, and with the pickup in the drop's place. So he counts when he
    beats a starter's number or fills a hole (a bye, a certain absence). A starter of mine in doubt
    is no waiver need (owner, 11 Dec 2026: "This is too wide... rather have a one liner at the end of
    waivers"): `players` here is doubt_plays' roster (my starters in doubt counted as playing), and a
    pickup who would only sit on my bench, a better auto-sub included, gains nothing this week.
    plan: model.week_planner(...); players: the roster (read, never changed)."""

    def __init__(self, plan, players: list[dict]):
        self.plan, self.players = plan, players
        self.by_id = {p["id"]: p for p in players}
        self._kept: dict = {}
        self._moves: dict = {}

    def gone(self, drop_id: str | None) -> str | None:
        """The drop as this week's plan sees him: None when he is not mine or his game has kicked off
        (locked: his points are banked whoever is dropped and his spot can't change, as DropCost counts
        him), so a kicked-off drop never frees a spot for the pickup this week (key-role r3, 29 Dec 2026)."""
        p = self.by_id.get(drop_id)
        return None if p is None or p.get("locked") else drop_id

    def kept(self, drop_id: str | None) -> dict:
        """The plan for my roster without `drop_id` (None: as it is; a kicked-off drop stays, gone())."""
        drop_id = self.gone(drop_id)
        if drop_id not in self._kept:
            self._kept[drop_id] = self.plan([p for p in self.players if p["id"] != drop_id])
        return self._kept[drop_id]

    def move(self, cand: dict, drop_id: str | None) -> dict:
        """bid_value.lineup_impact's this-week record for adding `cand` (model.planner_player) and
        dropping `drop_id`: gain (over today's roster), own_gain (over the roster without the drop,
        so "he helps" doesn't hinge on the drop), starts, replaces, fills_hole, and
        would sit behind a starter in doubt: {"for", "than", "pts", "than_pts"} (short names), and
        "sub" when he would start in doubt with an auto-sub of his own: {"name", "slot"}."""
        drop_id = self.gone(drop_id)
        key = (cand["id"], round(cand.get("exp_pts") or 0.0, 3), drop_id)
        if key in self._moves:
            return self._moves[key]
        before, mid = self.kept(None), self.kept(drop_id)
        roster = [p for p in self.players if p["id"] not in (drop_id, cand["id"])] + [cand]
        after = self.plan(roster, (cand["id"],))
        if after["worth"] < mid["worth"] or cand["id"] not in [pid for _, pid in after["lineup"]]:
            # Only a start counts (rule 8: an add counts only if he plays for me): a pickup on my
            # bench, as anyone's auto-sub, adds nothing this week (owner, 11 Dec 2026).
            # A pickup I don't use costs nothing this week: the lineup without him is still there.
            # (Rule 5's manual plan may give up to a point to hold a late backup, which lineup_worth
            # doesn't count, so one more bench player can make the planner's own total dip.)
            after = mid
        net, own = after["worth"] - before["worth"], after["worth"] - mid["worth"]
        was, now = [pid for _, pid in before["lineup"]], [pid for _, pid in after["lineup"]]
        starts = cand["id"] in now and own >= bid_value.MIN_START_GAIN
        import suggestions
        nm = suggestions.short_names([p["name"] for p in self.players] + [cand["name"]])
        hole = [sl for (sl, a), b in zip(before["lineup"], now) if a is None and b is not None]
        out = {"gain": net, "own_gain": own, "starts": starts,
               "replaces": ([self.by_id[x]["name"] for x in was if x and x not in now]
                            or ["empty " + sl for sl in hole[:1]]) if starts else [],
               "fills_hole": bool(starts and hole)}
        behind = self.by_id.get(after["subs"].get(cand["id"])) if starts else None
        if behind:   # in doubt himself: he starts with an auto-sub of his own, and the slot is worth more than his number
            out["sub"] = {"name": nm(behind["name"]), "id": behind["id"], "slot": round(after["slots"][cand["id"]], 1)}
        self._moves[key] = out
        return out




def clean_importance(imp: dict) -> dict:
    return {k: v for k, v in imp.items() if k != "weeks"} | {
        "weeks": [{k: v for k, v in x.items() if k != "own_gain"} for x in imp["weeks"]]}


def apply_importance(row: dict, imp: dict) -> None:
    """The importance block on a waiver row; the row's bid follows it (the old
    market-only suggestion is kept as bid.market_suggested)."""
    free = (row.get("availability") or {}).get("status") == "free_agent"
    if free:
        imp = {**imp, "suggested": 0, "verdict": "free agent",
               "why": imp["why"].split(". ")[0] + "."}   # "Free" and "Add now" are on the row
    row["importance"] = imp = clean_importance(imp)
    b = row.get("bid")
    if b is not None:
        b["market_suggested"] = b.get("suggested")
        b["suggested"] = imp["suggested"]


# ---------------------------------------------------------------------------
# Claim plan: the week's moves as Sleeper claims (rule 8)
# ---------------------------------------------------------------------------
STREAM_CHAIN = 3            # stream claims stacked on the same drop
FA_EDGE = 0.5               # a free agent within this of the best claim this week is taken instead (certain, free)
# A judgment, not derivable (Stage 5, reports/stage5_kdef_bars.md): 30 of this league's 611 K/DEF claims bid 40%+
# of the bidder's FAAB left, 24 of them with $36 or less left, so the cap mostly bites on a nearly empty budget.
PIVOT_SHARE_CAP = 0.4       # a rest-of-season K/DEF bid never uses more than this share of FAAB left
# Rival demand (owner, 17 Dec 2026: "Close it, honest K/DEF words"; reports/research_rival_demand.md §1, §4,
# reports/registry/rival_demand_20261217.json q1; this league's 1,035 won claims, 2023-26). No demand count
# prices a bid; the K/DEF switch states these measured odds, as per cents (the board's one wording for a chance), instead of "it wins an uncontested claim".
CONTEST_RATE = {"DEF": {"main": 0.51, "other": 0.14, "any": 0.31},   # share of won claims a second team chased:
                "K": {"main": 0.20, "other": 0.05, "any": 0.12}}     # the week's main run (most claims), other runs, all
PLAYOFF_CONTEST_RATE = 0.07  # Weeks 15-17, every position (8 of 110): half the league has stopped bidding
CONTEST_WIN = {"DEF": 0.14, "K": 0.27}   # the K/DEF bid rule's seats won when contested (DEF 15 of 106, K 4 of 15)
CONTEST_PAID = {"DEF": 8, "K": 5}        # median winning bid of a contested claim
CONTEST_FALLBACK = 0.25     # a switch claimed where 1 in 4+ claims are contested names a second choice (same drop)

# Round 2 of the derivation protocol (owner, 23 Dec 2026: "It must be derived from data";
# reports/redo_r2_bars_rungs.md). Each value passed the sound path; on by the owner's word. True turns every
# entry on, a set of names only those.
#   STREAM_GAIN 1.875: the walk-forward pick on this league's K/DEF team-weeks at the claim's price and landing
#               chance (plateau 1.25 to 2.25; K and DEF not different, z 0.95 and -0.78).
#   FA_EDGE "landing": no fixed edge. The free add is taken when its gain >= the claim's landing chance x (the
#               claim's gain - its bid in points): at the main DEF run (56% to land) the free add wins, at other
#               runs (88%) the claim does.
#   KDEF_KEEP 0.0: bench Sleeper's starter for any higher number (plateau -0.375 to 0.375; a tie keeps his).
#   SWAP_CLOSE 0.9: model._swap_plan's close call on the page's ratio (calls from 0.85 to 0.9 are right 59%).
# ON, all four (owner, 23 Dec 2026, option card: "Switch all six on"; reports/redo_r2_bars_rungs.md).
DERIVED_R2 = frozenset({"STREAM_GAIN", "FA_EDGE", "KDEF_KEEP", "SWAP_CLOSE"})
DERIVED_R2_VALUES = {"STREAM_GAIN": 1.875, "FA_EDGE": "landing", "KDEF_KEEP": 0.0, "SWAP_CLOSE": 0.9}
FAAB_POINT = 0.39           # lineup points a FAAB dollar stands for (the bid rule's $2.56 a point; Stage 10: 0.42 bought)


def derived_r2(name: str, today):
    """Today's value, or the derived one when DERIVED_R2 is True or names it."""
    on = DERIVED_R2 is True or (isinstance(DERIVED_R2, (set, frozenset, tuple, list)) and name in DERIVED_R2)
    return DERIVED_R2_VALUES[name] if on else today


def stream_gain() -> float:
    return derived_r2("STREAM_GAIN", STREAM_GAIN)


def free_add_over_claim(fa_week: float, claim_week: float, base_week: float, odds: dict | None, bid: float | None) -> bool:
    """Is the free K/DEF taken instead of the best claim? Today: within FA_EDGE of it. Derived (FA_EDGE "landing"):
    when his gain is at least the claim's chance to land x (the claim's gain - its bid in points)."""
    if derived_r2("FA_EDGE", None) != "landing":
        return fa_week >= claim_week - FA_EDGE
    rate, win = (odds or {}).get("rate") or 0.0, (odds or {}).get("win") or 0.0
    p_land = 1.0 - rate * (1.0 - win)
    return fa_week - base_week >= p_land * (claim_week - base_week - (bid or 0) * FAAB_POINT)


def pct(p: float) -> str:
    """A rate as the board writes every chance (one wording, a per cent): 0.51 -> "51%"."""
    return f"{round(p * 100)}%"


def contest_odds(pos: str, run_utc: str | None, tm: dict | None, playoff: bool = False) -> dict | None:
    """The measured chance that a K/DEF claim at this run draws a rival (CONTEST_RATE): the week's main run
    (timing's next_main_run_utc) or another run; in the playoff weeks PLAYOFF_CONTEST_RATE; without a timing
    the position's rate over every run. None for any other position."""
    rates = CONTEST_RATE.get(pos)
    if not rates:
        return None
    main = (tm or {}).get("next_main_run_utc")
    run = run_utc or (tm or {}).get("next_run_utc")
    if playoff:
        rate, where = PLAYOFF_CONTEST_RATE, " in playoff weeks"
    elif main and run:
        rate, where = rates["main" if _utc(run) == _utc(main) else "other"], " at this run"
    else:
        rate, where = rates["any"], ""
    return {"rate": rate, "where": where, "win": CONTEST_WIN[pos], "paid": CONTEST_PAID[pos]}


def contest_words(odds: dict, bid: int) -> str:
    """The switch's bid in measured odds (one sentence): how often such a claim is contested, and whether
    this bid is at the usual contested winning price or how often a bid under it wins a contest."""
    head = f"Contested {pct(odds['rate'])} of the time{odds['where']}"
    if bid >= odds["paid"]:
        return f"{head}; ${bid} meets the usual contested win, ${odds['paid']}."
    return f"{head}; a ${bid} bid wins {pct(odds['win'])} of those."
GAME_LENGTH = gameclock.GAME_LENGTH   # a game is over this long after kickoff (the one clock, gameclock.py)


def switch_run(mine: dict, tm: dict | None) -> dict | None:
    """When a rest-of-season switch can't play for me this week, dropping mine before his own
    game this week is over throws away his points this week for nothing. Then the claim waits
    for the first run after mine's game (kickoff + GAME_LENGTH); None when the next run is
    already after it, or mine has no game left this week (bye, or a lock long over)."""
    over = _utc(mine.get("game_over_utc"))
    tm = tm or {}
    runs = [_utc(r) for r in tm.get("runs_utc") or []]
    nxt = _utc(tm.get("next_run_utc")) or (runs[0] if runs else None)
    if over is None or (nxt is not None and nxt >= over):
        return None
    i = next((i for i, r in enumerate(runs) if r >= over), None)
    return {"run_utc": iso(runs[i]) if i is not None else None,
            "run_sast": ((tm.get("runs_sast") or [None] * len(runs))[i]) if i is not None else None,
            "after_sast": sast(over - GAME_LENGTH)}


def kdef_market(tx: list[dict], pos: str, sps: dict) -> dict:
    """This season's K/DEF claims: what won uncontested and what won a bidding war
    (two or more teams claimed the same player in the same run)."""
    claims = defaultdict(list)
    for t in tx:
        if t.get("type") != "waiver":
            continue
        bid = (t.get("settings") or {}).get("waiver_bid") or 0
        for pid in (t.get("adds") or {}):
            ppos = sps.get(pid, {}).get("position") or ("DEF" if pid.isalpha() else None)
            if ppos == pos:
                claims[(t.get("leg"), pid)].append((bid, t.get("status")))
    unc, con = [], []
    for cl in claims.values():
        won = [b for b, st in cl if st == "complete"]
        if not won:
            continue
        (con if len(cl) > 1 else unc).append(max(won))

    def q(v, x):
        v = sorted(v)
        return v[min(len(v) - 1, int(x * len(v)))] if v else None
    return {"uncontested": {"n": len(unc), "median": q(unc, 0.5), "max": max(unc) if unc else None},
            "contested": {"n": len(con), "median": q(con, 0.5), "p75": q(con, 0.75), "max": max(con) if con else None}}


def claim_plan(kd: dict, pos: str, market: dict, my_left: float, drops: list[dict], used_drops: set,
               free_now: list[dict], run_sast: str | None, faab: float | None = None,
               replace_ros: float | None = None, tm: dict | None = None) -> dict | None:
    """K/DEF moves as Sleeper claims. Sleeper processes claims from the highest bid
    down; once a drop player is gone, the remaining claims with that drop fail.
      1. rest-of-season switch (advice "pivot"): drop the current one, bid the row's bid rule
         (importance_pivot.suggested), capped at PIVOT_SHARE_CAP of FAAB;
      2. this week's stream (advice "stream"): up to STREAM_CHAIN claims stacked on one
         bench drop, bids descending so they're tried in order;
      3. if every stream claim fails: the best free agent, added after the run.
    A switch who can't play for me this week (this_week None) replaces mine only from next week,
    so mine still plays this week: the claim waits for the first run after mine's game this week
    (switch_run) and its gain this week is 0, never mine's points thrown away."""
    mine = kd.get("mine") or {}
    pv = next((a for a in kd.get("advice", []) if a["kind"] == "pivot"), None)
    st = next((a for a in kd.get("advice", []) if a["kind"] == "stream"), None)
    if not pv and not st:
        return None
    by_id = {c["player_id"]: c for c in kd.get("stream", []) + kd.get("pivot", [])}
    steps, left = [], int(my_left)
    uncont = (market.get("uncontested") or {}).get("median") or 1
    cont = market.get("contested") or {}
    pivot = by_id.get(pv["player_id"]) if pv else None
    skipped, refused = [], []   # refused: ids the plan weighed and turned down (suggestions.waivers_kdef)
    piv_imp = (pivot or {}).get("importance_pivot")
    if pivot and piv_imp and piv_imp["value_dollars"] < 1:
        # Worth nothing to my lineup (he'd rarely start over mine): no claim.
        skipped.append(f"Switch to {pivot['name']} not claimed: {piv_imp['why']}")
        refused.append(pivot["player_id"])
        pivot = None
    if pivot:
        # Mine over the same weeks as the switch (kdef_block: from the first week he can play for me).
        my_piv = pivot.get("my_ros", mine.get("ros") or 0.0)
        # One bid per row (gap hunt, 17 Dec 2026): the row's own bid rule (bid_value.suggest_bid, its
        # importance block), capped at PIVOT_SHARE_CAP of FAAB and the money left; the old "beat every
        # contested claim" price only where the row has no importance block.
        want = (cont.get("max") or cont.get("p75") or 2 * uncont) + 1
        share_cap = PIVOT_SHARE_CAP * (faab if faab is not None else my_left)
        rule = piv_imp.get("suggested") if piv_imp and piv_imp.get("suggested") is not None else None
        # A skipped bid is no claim (rule 8; owner, 17 Dec 2026): the bid rule skips under $1 of FAAB
        # left (worth under $1 · no claim) and FAAB under the league's live minimum bid can't claim.
        min_bid = float((tm or {}).get("min_bid") or 0)
        if pivot["availability"]["status"] != "free_agent" and left < max(1.0, min_bid):
            skipped.append(f"Switch to {pivot['name']} not claimed: ${max(left, 0)} of FAAB left · no claim")
            refused.append(pivot["player_id"])
            pivot = None
    if pivot:
        bid = int(max(1, math.ceil(min_bid), min(want if rule is None else rule, share_cap, left)))
        worth = bid_value.dollars(piv_imp["value_dollars"]) if piv_imp else None
        if rule is None:
            bid_why = (f"The bid beats every contested {pos} claim this season (those went for "
                       f"${cont.get('median')}–${cont.get('max')}; uncontested ones ${uncont})." if bid >= want else
                       f"Capped at {round(PIVOT_SHARE_CAP * 100)}% of your FAAB.")
        elif bid < rule:
            bid_why = f"Capped at {round(PIVOT_SHARE_CAP * 100)}% of your FAAB."
        no_game = bool(kd.get("no_game_now"))
        later = pivot["this_week"] is None          # he plays for me only from a later week
        wait = switch_run(mine, tm) if later else None
        # Honest odds (research_rival_demand.md): the measured contest rate at this run, never "it wins one".
        odds = contest_odds(pos, wait and wait["run_utc"], tm, playoff=bool(kd.get("goal_weeks")))
        if rule is not None and bid >= rule:
            bid_why = contest_words(odds, bid) if odds else f"The bid follows his worth to your lineup, ${worth}."
        frm = pivot.get("ros_from_week")
        if wait:
            when = (f"Claim at the {wait['run_sast']} run" if wait["run_utc"] else "Claim at the first run")
            wait_if = (f"{when}, after {mine.get('name')}'s game this week ({wait['after_sast']}): {pivot['name']} "
                       f"can't play for you until Week {frm}, and dropping {mine.get('name')} sooner throws away "
                       f"his {mine.get('this_week') or 0:.1f} points this week")
        steps.append({"kind": "claim" if pivot["availability"]["status"] != "free_agent" else "now",
                      "add": {"id": pivot["player_id"], "name": pivot["name"], "pos": pos, "team": pivot["team"]},
                      "drop": {"id": mine.get("id"), "name": mine.get("name"), "pos": pos},
                      "bid": bid if pivot["availability"]["status"] != "free_agent" else None,
                      "likely": uncont, "contested": cont.get("p75"),
                      "this_week": pivot["this_week"], "ros": pivot["ros"],
                      # Mine still plays this week when the switch can't (the claim waits for his game).
                      "gain_week": 0.0 if later or no_game else
                      round((pivot["this_week"] or 0) - (mine.get("this_week") or 0), 1),
                      "gain_ros": round(pivot["ros"] - my_piv, 2), "fallback_of": None,
                      "from_week": frm, "this_week_only": False,
                      "run_utc": wait and wait["run_utc"], "run_sast": wait and wait["run_sast"],
                      # The final week's words say this week, so its number is this week's (never the ros mean).
                      "why": (f"This week {pivot['this_week'] or 0:.1f} vs {mine.get('this_week') or 0:.1f} for {mine.get('name')}"
                              if kd.get("final_week") else
                              f"In the games that count {pivot['ros']:.1f} a week vs {my_piv:.1f} for {mine.get('name')}"
                              if kd.get("goal_weeks") else
                              f"Rest of season {pivot['ros']:.1f} a week vs {my_piv:.1f} for {mine.get('name')}")
                             + (f" from Week {frm}" if later and frm else "")
                             + ("" if kd.get("goal_weeks") or kd.get("final_week") else
                                f" (playoffs {pivot['playoff_avg']} vs {mine.get('playoff_avg')})") + ". "
                             + bid_why,
                      "importance": piv_imp, "if": wait_if if wait else None,
                      **({"contest_rate": odds["rate"]} if odds else {})})
        piv_step = steps[-1]
        left -= bid if steps[-1]["bid"] else 0
    # A one-week stream may only drop a bench player worth no more than what's still on
    # waivers: never a starter or a real contributor for one week of K/DEF. `drops` are the
    # caller's stream-eligible drops (build_plan: stream_caps); replace_ros is an optional extra cap.
    # A starter's auto-sub is part of that starter's slot this week (model.slot_value, waivers.build
    # marks him "auto_sub_for"), so he is never a stream drop: the Auto-subs card sets him.
    # Each step is measured against the roster after the steps before it: a stream gains only what it
    # adds this week over the better of mine and a switch claimed above it (base_week), never over mine
    # alone, so one K or DEF slot is never counted twice.
    streams = [c for c in kd.get("stream", []) if c["availability"]["status"] != "free_agent"
               and (not pivot or c["player_id"] != pivot["player_id"])
               and (c.get("importance_stream") is None or c["importance_stream"]["value_dollars"] >= 1)]
    base_week = max((pivot or {}).get("this_week") or 0, mine.get("this_week") or 0)
    alternatives = []
    fa = next((c for c in free_now if c["availability"]["status"] == "free_agent"
               and (not pivot or c["player_id"] != pivot["player_id"])), None)
    best_claim = max((c["this_week"] or 0 for c in streams), default=0)
    best_gain = round(max([best_claim] + [(fa or {}).get("this_week") or 0]) - base_week, 1)
    # The drop must cost less than the stream gains (his cost: DropCost's lineup_cost, what the best
    # lineup loses after this week over the waiver floor, Weeks 15-17 at 1.5x, plus keeper value);
    # the cheapest such drop goes.
    eligible = sorted((d for d in drops if d["player_id"] not in used_drops and bench_drop(d)
                       and (replace_ros is None or d["ros"] <= replace_ros)),
                      key=lambda d: (d.get("cost", 0.0), d["ros"]))
    stream_drop = next((d for d in eligible if d.get("cost", 0.0) < best_gain), None)
    cost = (stream_drop or {}).get("cost", 0.0)
    # A stream the K/DEF card would advise but the plan can't make says why (stream_off): no drop cheap
    # enough, or too little over a switch claimed above it. The card and the suggestions read it, so no
    # stream is ever advised that the plan doesn't hold (suggestions.waivers_kdef).
    stream_off = None
    # The stream is the switch's own player (claimed above): the switch already starts him this week,
    # so there's no stream to make or refuse (owner, 16 Dec 2026: "No stream of Chiefs ... over Chiefs").
    if st and not (pivot and pivot["player_id"] == st["player_id"]):
        who = next((c["name"] for c in kd.get("stream", []) if c["player_id"] == st["player_id"]), "the stream")
        reason = None
        # The words name the plan's own reason, never a negative or zero "over" (owner, 28 Nov 2026: fixes
        # are general). The card's stream left out of the claims because it is worth under $1 to my lineup
        # (importance_stream) says so: best_gain then reads the other rows, not his (Week 16 of 2026:
        # "only -7.6 this week over yours" for a stream 3.6 over mine). base_week is the switch's number
        # only when it beats mine this week; else mine.
        st_row = by_id.get(st["player_id"]) or {}
        st_cut = (st_row.get("importance_stream") is not None and st_row["importance_stream"]["value_dollars"] < 1
                  and all(c["player_id"] != st["player_id"] for c in streams)
                  and (fa or {}).get("player_id") != st["player_id"])
        ref = (f"{pivot['name']}, the switch claimed above it"
               if pivot and pivot.get("this_week") is not None
               and (pivot.get("this_week") or 0) >= (mine.get("this_week") or 0) else "yours")
        if best_gain < stream_gain() and st_cut:
            reason = "worth under $1 to your lineup"
        elif best_gain < stream_gain():
            reason = (f"only {best_gain:+.1f} this week over {ref}" if best_gain > 0
                      else f"no claim projects more this week than {ref}")
        elif not stream_drop and eligible:
            d0 = eligible[0]
            reason = (f"no bench player to drop (the cheapest, {d0['name']}, costs {d0.get('cost', 0.0):.0f} rest of season; "
                      f"the stream gains {best_gain:+.1f})")
        elif not stream_drop:
            reason = "no bench player to drop" + starters_note(
                [d for d in drops if d["player_id"] not in used_drops and not bench_drop(d)])
        if reason:
            stream_off = {"player_id": st["player_id"], "name": who, "reason": reason}
            skipped.append(f"Stream {who} not claimed: {reason}")
    if st and stream_drop and fa and fa["this_week"] and fa["this_week"] - base_week > max(cost, 0.0) \
            and fa["this_week"] - base_week >= stream_gain() \
            and free_add_over_claim(fa["this_week"], best_claim, base_week,
                                    contest_odds(pos, None, tm, playoff=bool(kd.get("goal_weeks"))), uncont + 2):
        # A free agent nearly as good as the best claim: take him now (no bid, no
        # bidding war); the claim stack becomes the alternative.
        steps.append({"kind": "now", "add": {"id": fa["player_id"], "name": fa["name"], "pos": pos, "team": fa["team"]},
                      "drop": {"id": stream_drop["player_id"], "name": stream_drop["name"], "pos": stream_drop["pos"]},
                      "bid": None, "likely": None, "contested": None, "this_week": fa["this_week"], "ros": fa["ros"],
                      "gain_week": round(fa["this_week"] - base_week, 1), "gain_ros": None,
                      "fallback_of": None, "drop_cost": cost,
                      "why": f"Free agent now: no bid, no bidding war. This week {fa['this_week']} vs {fa['opp']} "
                             f"(best claim {best_claim})" + ("" if kd.get("final_week") else
                                                              f"; rest of season {fa['ros']:.1f} a week, playoffs {fa['playoff_avg']}")
                             + (f", so with {pivot['name']} you can start the better of the two each week" if pivot else ""),
                      "if": None})
        used_drops.add(stream_drop["player_id"])
        alternatives = [{"add": c["name"], "drop": stream_drop["name"], "bid": max(1, int(min(uncont + 2, left)) - i),
                         "this_week": c["this_week"], "ros": c["ros"]} for i, c in enumerate(streams[:STREAM_CHAIN])]
        streams = []
    if st and stream_drop and streams:
        first = len(steps) + 1
        n0 = len(steps)
        bid0 = int(max(1, min(uncont + 2, left - STREAM_CHAIN)))
        for i, c in enumerate(streams[:STREAM_CHAIN]):
            gw = round((c["this_week"] or 0) - base_week, 1)
            if gw <= max(cost, 0.0) or (i == 0 and gw < stream_gain()):
                break
            bid = max(1, bid0 - i)
            si = c.get("importance_stream")
            if si:  # a one-week starter: never more than this week's lineup points are worth
                bid = max(1, min(bid, math.floor(si["value_dollars"]) - i))
            steps.append({"kind": "claim", "add": {"id": c["player_id"], "name": c["name"], "pos": pos, "team": c["team"]},
                          "drop": {"id": stream_drop["player_id"], "name": stream_drop["name"], "pos": stream_drop["pos"]},
                          "bid": bid, "likely": uncont, "contested": cont.get("p75"),
                          "this_week": c["this_week"], "ros": c["ros"],
                          "gain_week": gw, "drop_cost": cost,
                          "gain_ros": None, "fallback_of": None if i == 0 else first + i - 1,
                          "this_week_only": True,
                          "why": f"This week {c['this_week']} vs {c['opp']}"
                                 + (f": {gw:+.1f} over {pivot['name']} if that claim wins" if pivot else "")
                                 + (f". A one-week starter worth ${si['value_dollars']:.0f} to your lineup" if si else ""),
                          "importance": si,
                          "if": None if i == 0 else "Only if the claims above it with the same drop fail"})
        if len(steps) > n0 and fa and fa["this_week"] and fa["this_week"] - base_week > max(cost, 0.0):
            steps.append({"kind": "now", "add": {"id": fa["player_id"], "name": fa["name"], "pos": pos, "team": fa["team"]},
                          "drop": {"id": stream_drop["player_id"], "name": stream_drop["name"], "pos": stream_drop["pos"]},
                          "bid": None, "likely": None, "contested": None, "this_week": fa["this_week"], "ros": fa["ros"],
                          "gain_week": round(fa["this_week"] - base_week, 1), "gain_ros": None,
                          "fallback_of": first, "drop_cost": cost,
                          "why": f"Free agent: no bid, no waiting. This week {fa['this_week']} vs {fa['opp']}"
                                 + ("." if kd.get("final_week") else f"; rest of season {fa['ros']:.1f}."),
                          "if": f"If no stream claim wins, add him after the run ({run_sast}) before his game"})
        if len(steps) > n0:
            used_drops.add(stream_drop["player_id"])
    if st and not stream_off and not (pivot and pivot["player_id"] == st["player_id"]) \
            and not any(x.get("this_week_only") or (x["kind"] == "now" and x["drop"]["id"] != mine.get("id"))
                                         for x in steps):
        who = next((c["name"] for c in kd.get("stream", []) if c["player_id"] == st["player_id"]), "the stream")
        stream_off = {"player_id": st["player_id"], "name": who,
                      "reason": "no claim left that gains more this week than its drop costs"}
        skipped.append(f"Stream {who} not claimed: {stream_off['reason']}")
    second = second_choice(kd, pos, pivot, piv_step if pivot else None, steps, st, faab, my_left, left)
    if second:
        steps.append(second)
    for i, x in enumerate(steps, 1):
        x["order"] = i
    return {"steps": steps, "alternatives": alternatives, "skipped": skipped, "refused": refused,
            **({"stream_off": stream_off} if stream_off else {})}


def second_choice(kd: dict, pos: str, pivot: dict | None, piv_step: dict | None, steps: list[dict],
                  st: dict | None, faab: float | None, my_left: float,
                  left: int) -> dict | None:
    """A switch claimed where 1 in 4+ claims draw a rival (contest_rate >= CONTEST_FALLBACK: a DEF at the
    week's main run) names a second choice on the same drop (mine), so Sleeper tries it only if the switch
    loses: no FAAB unless it does (research_rival_demand.md, proposal 2). The next switch candidate kdef_block
    already ranked, on no other step and not the stream the card advises, who can still be added before his
    game this week (this_week not None) and clears the switch's own bars (PIVOT_GAIN a week over mine, worth
    $1+ to my lineup). Its bid is its own row's rule, under the switch's, capped as the switch is."""
    if not (pivot and piv_step and (piv_step.get("contest_rate") or 0) >= CONTEST_FALLBACK):
        return None
    mine = kd.get("mine") or {}
    taken = {x["add"]["id"] for x in steps} | {(st or {}).get("player_id")}
    for c in kd.get("pivot") or []:
        imp = c.get("importance_pivot") or {}
        if c["player_id"] in taken or c["player_id"] == pivot["player_id"] or c.get("this_week") is None \
                or c["ros"] - c.get("my_ros", mine.get("ros") or 0.0) < PIVOT_GAIN or imp.get("value_dollars", 0) < 1:
            continue
        free = c["availability"]["status"] == "free_agent"
        rule = imp.get("suggested") if imp.get("suggested") is not None else 1
        cap = PIVOT_SHARE_CAP * (faab if faab is not None else my_left)
        bid = None if free else int(max(1, min(rule, cap, left + (piv_step["bid"] or 0), (piv_step["bid"] or 1) - 1)))
        my_ros = c.get("my_ros", mine.get("ros") or 0.0)
        return {"kind": "now" if free else "claim",
                "add": {"id": c["player_id"], "name": c["name"], "pos": pos, "team": c["team"]},
                "drop": {"id": mine.get("id"), "name": mine.get("name"), "pos": pos},
                "bid": bid, "likely": None, "contested": None, "this_week": c["this_week"], "ros": c["ros"],
                "gain_week": 0.0 if kd.get("no_game_now") else round((c["this_week"] or 0) - (mine.get("this_week") or 0), 1),
                "gain_ros": round(c["ros"] - my_ros, 2), "fallback_of": piv_step.get("order") or 1,
                "from_week": c.get("ros_from_week"), "this_week_only": False, "second_choice": True,
                "why": f"Second choice: {_second_vs(kd, c, mine, my_ros)}. "
                       f"Costs nothing unless the {pivot['name']} claim loses.",
                "importance": imp or None,
                "if": f"Only if the {pivot['name']} claim loses" + (": add him after the run" if free else "")}
    return None


def _second_vs(kd: dict, c: dict, mine: dict, my_ros: float) -> str:
    """The second choice's comparison in words. In the season's last week (owner, 1 Jan 2027: "no more weeks
    after this one") it says this week's two numbers, the ones the step's gain_week uses, never the
    rest-of-season means; with no number for mine this week (no game left, locked) it names the candidate's
    alone. Otherwise the rest-of-season means a week."""
    if not kd.get("final_week"):
        return f"{c['ros']:.1f} a week vs {my_ros:.1f} for {mine.get('name')}"
    if mine.get("this_week") is None:
        return f"{c['this_week'] or 0:.1f} this week, in place of {mine.get('name')}"
    return f"{c['this_week'] or 0:.1f} this week vs {mine['this_week']:.1f} for {mine.get('name')}"


def value_block(my_left: float, wk: int, p_po: float | dict | None, repl: dict | None = None) -> dict:
    """How the board turns lineup points into dollars this week (bid_value.py). p_po: my playoff
    chance, or in the playoff weeks each week's share (my_playoff_prob)."""
    wts = bid_value.week_weights(wk, p_po)
    shares = p_po if isinstance(p_po, dict) else None
    return {"playoff_prob": None if shares is not None else p_po, **({"week_shares": shares} if shares is not None else {}),
            "weights": wts, "replacement": repl, "week": wk,
            "dollars_per_starter_week": round(bid_value.dollars_per_week(my_left, wts), 1),
            "dollars_per_point": round(bid_value.dollars_per_point(my_left, wts), 2),
            "pts_per_start": bid_value.PTS_PER_START,
            "note": (f"${my_left:.0f} left over {sum(wts.values()):.1f} weighted weeks ("
                     + ("playoff weeks 1.5x times your chance of a title or last-place game that week, weighted by your "
                        "goals; a bye or a place game counts 0" if isinstance(p_po, dict) else
                        "every week counts the same" if bid_value.team_weight.flat_regular() else
                        "playoff weeks 1.5x times your "
                        f"{'playoff chance ' + str(round(100 * p_po)) + '%' if p_po is not None else 'assumed 50% playoff chance'}")
                     + f"): a starter-week is worth ${bid_value.dollars_per_week(my_left, wts):.0f}, and a waiver starter adds "
                     f"about {bid_value.PTS_PER_START:.0f} lineup points a start here, so a lineup point is worth "
                     f"${bid_value.dollars_per_point(my_left, wts):.2f}. Bench players are worth only the lineup points "
                     f"they'd add, whatever similar players cost.")}


def board_lineup(players: list[dict], starters) -> set:
    """Who starts, for the drop list: the board's own suggested lineup (p["suggested"], set by
    model.build_board before the waivers run), never Sleeper's. A player Sleeper starts and the board
    benches is a bench player on every other view, so he is one here too; else a stream the board
    advises finds no drop. Players with no suggestion at all (a caller without a lineup): `starters`."""
    if any(p.get("suggested") for p in players):
        return {p["id"] for p in players if p.get("suggested") == "start"}
    return set(starters)


def gain_ok(r: dict) -> bool:
    """The row's own bar, every position: the weeks he'd be in my best lineup add MIN_GAIN+ lineup
    points (plays_for_me), so a one-week start that pays is never refused for its small average."""
    return plays_for_me(r)


def plan_target(r: dict) -> bool:
    """A QB/RB/WR/TE target worth a step in the plan: he plays for me (plays_for_me: a bye, a
    certain absence, a starter beaten, this week's auto-sub) and the bid rule makes it a claim.
    There is no bench-depth step (owner, 11 Dec 2026: "Random adds make no sense")."""
    if r.get("stash") or not gain_ok(r):
        return False
    # the bid rule decides a claim: a rounded $1 (0.95-0.99) that suggest_bid skips is no claim.
    # A free add (game day, after the run) costs no FAAB, so only the points count (owner, 4 Dec).
    return worth_adding(r, r["importance"])


def is_free_add(r: dict) -> bool:
    """He can be added now for no FAAB (game day, after that day's run, before his kickoff)."""
    return ((r.get("availability") or {}).get("status")) == "free_agent"


def worth_adding(r: dict, imp: dict) -> bool:
    """Points over my lineup at MIN_GAIN or more; a claim also needs the bid rule's $1+ and no skip."""
    if imp["pts_over_lineup"] < add_bar():
        return False
    return is_free_add(r) or (imp["value_dollars"] >= 1 and imp.get("verdict") != "skip")


QB_BEAT_MARGIN = 2.0      # a free-agent QB's week counts only when he beats my starting QB by this (owner, 12 Dec 2026)


def qb_margin_weeks(dc: "DropCost", add: tuple, first: int) -> set[int] | None:
    """The weeks from `first` a free-agent QB may count in (owner, 12 Dec 2026, "Bigger bar for QB": a
    QB must beat my starter by a clear margin or cover a bye or a certain absence). My starting QB is
    the QB of mine in DropCost's best lineup most weeks (then most points, then id). A week counts when
    he (a) fills a hole: my starter has no value that week on DropCost's priced basis (a bye; a certain
    absence: chance 0, reserve list, long absence; a later week under PLAYS_P: later_if_plays), or
    (b) the pickup's weekly number beats my starter's by QB_BEAT_MARGIN or more on that same basis.
    None (no margin rule) when a QB spot is shared with other positions (superflex). add: (pos, {week:
    points}), DropCost's weeks (this week too when DropCost holds it)."""
    if any(s_ != "QB" for s_ in dc.slots if "QB" in LU.eligible(s_)):
        return None
    weeks = [w for w in dc.all_weeks if w >= first]
    aw = {w: v for w, v in wk_items(add[1]) if v is not None}
    mine = sorted(i for i, p in dc.pos.items() if p == "QB")
    if not mine:
        return set(weeks)
    starter = max(mine, key=lambda i: (sum(i in dc.lineups[w] for w in dc.all_weeks),
                                       sum(dc.val.get(i, {}).values()), i))
    sv = dc.val.get(starter, {})
    return {w for w in weeks if not sv.get(w) or (aw.get(w) or 0.0) - sv[w] >= QB_BEAT_MARGIN}


def plays_for_me(r: dict) -> bool:
    """A row (any position) stays a target only when the weeks he'd be in my best lineup add MIN_GAIN+
    lineup points a weighted week (owner, 11 Dec 2026: "Moves only improve the team if a player
    plays"; 12 Dec 2026: the bar is the row's own "/wk"): gain_wk, the importance block's
    pts_over_lineup (this week's planner gain plus each later week's start_week_gain: a bye, a
    certain absence, a starter beaten on the priced weekly values, net of the drop, weighted as
    bid_value weights every row) over the weighted weeks from his first, the very number the row
    shows as "gain". A QB's weeks are only those qb_margin_weeks allows. Simulated injury cover counts
    nothing, so there is no class gate and no cliff. Without importance, no row. A block without
    gain_wk (a library call) reads its pts_over_lineup."""
    imp = r.get("importance")
    if not imp:
        return False
    return row_gain(imp) >= add_bar()


def weeks_in_lineup(imp: dict | None, first: int, last: int = LAST_REG_WEEK) -> list[dict]:
    """[{"week", "in"}] from `first` to `last`: whether he'd be in my best lineup that week (owner, 16 Dec 2026:
    "a small bar with blocks and coloured green if he'd play that week for me"). Read from the importance
    block's weeks, rule 8's own test (this week the planner's start; a later week start_week_gain's start: a bye,
    a certain absence or a starter beaten), never a second lineup method. A week the block doesn't cover (before
    his first playable week) is out. A block without weeks (a library call) reads its class for this week."""
    imp = imp or {}
    ws = {x["week"]: bool(x.get("starts")) for x in imp.get("weeks") or []}
    if not ws and imp.get("class") == "starter now":
        ws = {first: True}
    return [{"week": w, "in": ws.get(w, False)} for w in range(first, last + 1)]


# Stand-out stash for next week (owner, 23 Dec 2026: "If no player on waivers would start this week for me, but
# would next week, they can be a stash suggestion on waivers"; bars "Build with 3.0 / 6.0"). The bars are
# reports/research_stash_next_week.md's: the best row a team-week paid from 3.0 points in next week (hit 82%,
# +7.4 +- 1.3 net; under 3 it was level and half weren't in my lineup by the week) and from 6.0 two weeks out
# (3 to 6 hit 36%, 6+ 89%). Under them he stays an ordinary row on rule 8's MIN_GAIN, never a stash.
STASH_GAIN_1 = 3.0     # lineup points he adds in week + 1 (importance.weeks' gain, net of his drop)
STASH_GAIN_2 = 6.0     # the same two weeks out
STASH_MAX = 3          # rows shown, one per uncovered spot
STASH_POS = ("RB", "WR", "TE")   # K/DEF stream week to week (kdef_block), so no stash there


def stash_cover(pos: str, w: int, mine: list[dict], val: dict) -> dict | None:
    """The starter of mine (this week's lineup) a stash fills in for in week w: no value that week on
    DropCost's priced basis (a bye, a certain absence), at his position, else one whose lineup spot he
    can take (a FLEX). Same position first, then most points this season (val), then id: stable."""
    fits = []
    for p in mine:
        if not p.get("starter") or (val.get(p["id"]) or {}).get(w):
            continue
        same = p["pos"] == pos
        if not same and pos not in LU.eligible(p.get("slot") or ""):
            continue
        fits.append((not same, -sum((val.get(p["id"]) or {}).values()), str(p["id"]), p))
    return min(fits, key=lambda x: x[:3])[3] if fits else None


def stash_next(rows: list[dict], wk: int, wts: dict, mine: list[dict], val: dict,
               last: int = LAST_REG_WEEK, kept=()) -> list[dict]:
    """board.waivers.stash_next: free RB/WR/TE who don't start for me this week (importance.weeks: the
    planner's start) but start in week + 1 by STASH_GAIN_1+ or week + 2 by STASH_GAIN_2+ (that week's
    start_week_gain, net of the row's drop: rule 8's own test, never a second lineup method). A target week
    must count (week weight above 0: a playoff bye, a place game or a finished season has none). The best
    per uncovered spot (the starter he covers, else whom he replaces), at most STASH_MAX, most gain first.
    The bid is the row's (bid_value's "starter soon" class); the drop the row's (best_drop: never a possible
    keeper; `kept`, the possible keepers' ids, is checked again here). rows: the waiver rows with importance,
    before plays_for_me's listing cut."""
    kept = {str(k) for k in kept}
    best = {}
    for r in rows:
        imp = r.get("importance") or {}
        if r.get("pos") not in STASH_POS or r.get("stash") or not imp.get("weeks") or not r.get("drop") \
                or str(r["drop"].get("player_id")) in kept:
            continue
        ws = {x["week"]: x for x in imp["weeks"]}
        if (ws.get(wk) or {}).get("starts"):
            continue    # he starts for me now: an ordinary add
        for lead, bar in ((1, STASH_GAIN_1), (2, STASH_GAIN_2)):
            w = wk + lead
            x = ws.get(w) or {}
            if w > last or float(wts.get(w, 0.0)) <= 0 or not x.get("starts") or (x.get("gain") or 0.0) < bar:
                continue
            key, reason, why_add, cov = cover_reason(r["pos"], w, x, mine, val)
            byes = (cov or {}).get("byes") or []
            bid = r.get("bid") or {}
            row = {"id": r["player_id"], "name": r["name"], "pos": r["pos"], "team": r.get("team"),
                   "week": w, "gain": round(float(x["gain"]), 1), "reason": reason,
                   "bye_cover": bool(cov is not None and w in byes),
                   "bid": None if (r.get("availability") or {}).get("status") == "free_agent"
                   else int(bid.get("suggested") or 0),
                   "kickoff_utc": (r.get("availability") or {}).get("kickoff_utc"),   # "Free" ends at his kickoff
                   "class": imp.get("class"), "add_reason": why_add,
                   "drop": {"id": r["drop"]["player_id"], "name": r["drop"]["name"]},
                   "worth_claim": worth_adding(r, imp)}
            if key not in best or (row["gain"], -row["week"]) > (best[key]["gain"], -best[key]["week"]):
                best[key] = row
            break   # the nearer week decides
    out = sorted(best.values(), key=lambda q: (-q["gain"], q["week"], str(q["id"])))
    seen, keep = set(), []
    for q in out:          # one row a player (two spots, one man)
        if q["id"] not in seen:
            seen.add(q["id"])
            keep.append(q)
    return keep[:STASH_MAX]


def stash_text(q: dict) -> str:
    """The row's one line: "Stash Tucker for Week 16: covers Olave's bye, +3.5. Bid $2." (<= 140 characters)."""
    bid = "Free add." if q.get("bid") is None else f"Bid ${q['bid']}."
    return f"Stash {_last(q['name'])} for Week {q['week']}: {q['reason']}, {q['gain']:+.1f}. {bid}"


# Every waiver needs a reason (owner, 1 Jan 2027: "How is this a suggested waiver? This player would not start,
# would he? If he would, state that as the reason. Every waiver needs a reason. If no reason, it's a "gamble".
# Also, no more weeks after this one."). One function names it for every row, plan step, stash, block, K/DEF row
# and claim suggestion, read only from what the row already carries (rule 8's start test in importance, the stash
# cover, the Questionable line's cover, the keeper row, the block mark): no new model, no new number. A row with
# no reason is a gamble: never a Best add, a plan claim or a claim suggestion, only Players to gamble on.
REASON_KINDS = ("start_now", "start_week", "bye_cover", "absence_cover", "auto_sub", "keeper", "block", "gamble")
GAMBLE = {"kind": "gamble", "text": "Gamble", "to": ""}
GAMBLE_MAX = 6          # demoted rows published under waivers.gamble


def _reason(kind: str, text: str, to: str) -> dict:
    """{kind, text (leads a row, ~40 characters), to (the claim suggestion's phrase: "to start over Waddle")}."""
    return {"kind": kind, "text": text, "to": to}


def _real(names) -> list[str]:
    return [n for n in names or [] if n and not str(n).startswith(("a waiver", "empty"))]


def cover_reason(pos: str, w: int, x: dict, mine: list[dict], val: dict):
    """(key, stash words, reason, starter covered) for a later week w he starts in: the starter of mine he fills
    in for (stash_cover: a bye or a certain absence), else whom he beats (x["replaces"]). One method for the
    stash rows and every row's later-week reason."""
    cov = stash_cover(pos, w, mine, val)
    if cov is not None:
        n = _last(cov["name"])
        if w in (cov.get("byes") or []):
            return (("cover", w, str(cov["id"])), f"covers {n}'s bye",
                    _reason("bye_cover", f"Covers {n}'s bye Week {w}", f"to cover {n}'s bye Week {w}"), cov)
        return (("cover", w, str(cov["id"])), f"fills in for {n}, out Week {w}",
                _reason("absence_cover", f"Fills in for {n}, out Week {w}", f"to fill in for {n}, out Week {w}"), cov)
    rep = _real(x.get("replaces"))
    key = ("over", w, tuple(rep) or pos)
    if rep:
        n = _last(rep[0])
        return key, f"starts over {n}", _reason("start_week", f"Starts Week {w} over {n}",
                                                f"to start Week {w} over {n}"), None
    return key, f"starts at {pos}", _reason("start_week", f"Starts Week {w} at {pos}", f"to start Week {w} at {pos}"), None


def add_reason(row: dict, final_week: bool = False, week: int | None = None, last: int | None = None,
               cover=None) -> dict:
    """Why this free agent is a waiver row: {kind, text, to}, kind in REASON_KINDS. In order:
      start_now   starts for me this week (importance.class "starter now"): "Starts at WR over Waddle",
                  an empty spot "Fills the empty TE";
      start_week / bye_cover / absence_cover  the first later week he starts (importance.weeks' start, a week
                  after `week` and not after `last`, one that counts: class "starter soon"), in the stash's words
                  (cover(w, x) -> cover_reason's reason; without it, whom he beats). Never in the final week;
      auto_sub    the free agent the Questionable line names as cover for a starter under 50% to play
                  (row["auto_sub_for"]: {name, p_play}): "Covers Smith (40% to play)";
      keeper      a possible keeper (keeper.possible, or p_worth >= keepers.POSSIBLE_P, keepable): "Keeper: rd 10";
      block       a block mark or block row (this week's opponent): "Blocks Daybreakers";
      gamble      none of them: "Gamble".
    A row that starts and blocks leads with the start (the block stays a mark)."""
    imp = row.get("importance") or {}
    pos = row.get("pos") or ""
    cls = imp.get("class")
    if cls == "starter now":
        rep = imp.get("replaces_now") or []
        real = _real(rep)
        if real:
            n = _last(real[0])
            return _reason("start_now", f"Starts at {pos} over {n}", f"to start over {n}")
        empty = next((str(n)[len("empty "):] for n in rep if str(n).startswith("empty ")), None)
        if empty:
            return _reason("start_now", f"Fills the empty {empty}", f"to fill the empty {empty}")
        return _reason("start_now", f"Starts at {pos}", f"to start at {pos}")
    if not final_week and cls == "starter soon":
        import bid_value
        # A week that counts is bid_value.classify's "starter soon" week: he starts, or is SOON_P+ to start
        # with SOON_GAIN+ lineup points (one definition: the reason never calls a "starter soon" row a Gamble).
        soon = lambda x: x.get("starts") or ((x.get("p_start") or 0.0) >= bid_value.SOON_P  # noqa: E731
                                             and (x.get("gain") or 0.0) >= bid_value.SOON_GAIN)
        ws = sorted((x for x in imp.get("weeks") or [] if soon(x)
                     and (week is None or x["week"] > week) and (last is None or x["week"] <= last)),
                    key=lambda x: x["week"])
        if ws:
            x = ws[0]
            if cover is not None:
                got = cover(x["week"], x)
                if got:
                    return got
            rep = _real(x.get("replaces"))
            n = _last(rep[0]) if rep else None
            return (_reason("start_week", f"Starts Week {x['week']} over {n}", f"to start Week {x['week']} over {n}")
                    if n else _reason("start_week", f"Starts Week {x['week']} at {pos}", f"to start Week {x['week']} at {pos}"))
    aus = row.get("auto_sub_for") or {}
    if aus.get("name"):
        import model
        n = _last(aus["name"])
        pct = f" ({model.to_play(aus['p_play'])})" if aus.get("p_play") is not None else ""
        return _reason("auto_sub", f"Covers {n}{pct}", f"to cover {n}{pct}")
    k = row.get("keeper") or {}
    if k.get("keepable") and k.get("round") and (k.get("possible") or (k.get("p_worth") or 0.0) >= keepers_mod().POSSIBLE_P):
        return _reason("keeper", f"Keeper: rd {k['round']}", f"as a keeper (rd {k['round']})")
    mark = row.get("block_mark") or row.get("mark")
    if mark and " from " in str(mark):
        team = str(mark).split(" from ", 1)[1]
        return _reason("block", f"Blocks {team}", f"to block {team}")
    return dict(GAMBLE)


def final_week(inp) -> bool:
    """No fantasy week after this one (the league's last week, last_week: never a hard-coded 17)."""
    try:
        return int(getattr(inp, "week", 0) or 0) >= last_week(inp)
    except (TypeError, ValueError):
        return False


def mark_blocks(blk, rows: list[dict]) -> None:
    """row["block"], row["block_mark"] on every row this week's opponent would start (block_value)."""
    if blk is None or not getattr(blk, "team", None):
        return
    for r in rows:
        v = blk.value(r["player_id"])
        if v:
            r["block"], r["block_mark"] = v, blk.mark(r.get("name"))


def _last(name: str | None) -> str:
    import suggestions
    return suggestions.last_name(name)


def start_week_gain(dc: "DropCost", drop_id: str | None, add: tuple, first: int) -> dict[int, float]:
    """{week: lineup points a pickup adds that week, net of his drop}, the weeks after this one from
    `first`, any position (owner, 11 Dec 2026, "An add counts only if he plays for me"): DropCost's
    best lineup on the priced weekly values (Ctx.ros_live, then the absence rule and delivery: the
    cards' and pickups' weeks; a bye or a certain absence is a 0 week there), each spot floored at the
    4th-best free agent; unweighted (bid_value.importance weights them). A week he'd sit and the drop
    isn't missed is left out (0): no simulated injury depth. This week is the planner's
    (bid_value.lineup_impact's this_week: a start or a better auto-sub).
    A QB pickup (owner, 12 Dec 2026) gains only in the weeks qb_margin_weeks allows (a hole of my
    starting QB's, or beating him by QB_BEAT_MARGIN+); any other week counts 0 (a loss stays)."""
    out = {w: round(-v, 2) for w, v in dc.weekly_loss(drop_id, add).items() if w >= first}
    ok = qb_margin_weeks(dc, add, first) if add[0] == "QB" else None
    if ok is not None:
        out = {w: (v if w in ok else min(v, 0.0)) for w, v in out.items()}
    return out


def plan_top(rows: list[dict], imp_of=None) -> dict | None:
    """The plan's QB/RB/WR/TE step: the row worth most to my lineup (importance value in $, then its
    start-week points), of those plan_target passes (he plays for me and the bid rule claims him)."""
    imp_of = imp_of or (lambda r: r.get("importance"))
    ok = []
    for r in rows:
        q = {**r, "importance": imp_of(r)}
        if plan_target(q):
            i = q["importance"]
            ok.append(((i.get("value_dollars") or 0.0, i.get("pts_over_lineup") or 0.0), r))
    return max(ok, key=lambda x: x[0])[1] if ok else None


def gain_span(gain: float, drop: str, final: bool = False) -> str:
    """A row's gain over its drop in words: "+1.2 a week over Price for the rest of the season", in the season's
    last week "+1.2 this week over Price" (owner, 1 Jan 2027: no weeks after this one)."""
    return f"{gain:+.1f} this week over {drop}" if final else f"{gain:+.1f} a week over {drop} for the rest of the season"


def build_plan(out: dict, drops: list[dict], skill_rows: list[dict], market: dict) -> dict:
    """Every suggested move in one list: the QB/RB/WR/TE row worth most to my lineup (plan_top, own
    drop), then the DEF and K moves. Bids never add up to more than the FAAB left. There is no
    bench-depth step (owner, 11 Dec 2026: an add counts only if he plays for me): a row that only
    adds injury cover is no row, so the K/DEF moves have every drop the skill step leaves."""
    my_left = out["faab_left"]
    fin = bool(out.get("final_week"))       # the season's last week: "this week" words only (owner, 1 Jan 2027)
    # A gamble (add_reason: no reason) is never the plan's claim, nor named as a row left unclaimed (owner, 1 Jan 2027).
    skill_rows = [r for r in skill_rows if (r.get("add_reason") or {}).get("kind") != "gamble"]
    steps, used = [], set()
    top = plan_top(skill_rows)
    # A stand-out stash (stash_next) is the skill step when no add that starts for me this week is there,
    # and it is worth more to my lineup than the best later-week add (owner, 23 Dec 2026). The bid rule
    # still decides the claim (worth_claim: worth_adding); the plan and the stash block never disagree.
    stash_q, wk_ = None, out.get("_week")
    full = out.get("_stash_rows") or {}
    cands = [(q, full.get(q["id"])) for q in out.get("stash_next") or [] if q.get("worth_claim")]
    cands = [(q, r) for q, r in cands if r is not None and r.get("importance")]
    if cands:
        q0, r0 = cands[0]
        dollars_of = lambda r: (r.get("importance") or {}).get("value_dollars") or 0.0  # noqa: E731
        starts_now = top is not None and any(x.get("starts") and x["week"] == wk_
                                             for x in (top.get("importance") or {}).get("weeks") or [])
        same = next((q for q, _ in cands if top is not None and top["player_id"] == q["id"]), None)
        if same is not None:      # the plan's own claim is a stash row: it says so (one wording, block and plan)
            stash_q = same
        elif top is None or (not starts_now and dollars_of(r0) > dollars_of(top)):
            top, stash_q = r0, q0

    def skill_step() -> dict:
        b = top["bid"]["suggested"] if top["availability"]["status"] != "free_agent" else None
        if b is not None:
            b = int(max(0, min(b, my_left - sum(s_["bid"] or 0 for s_ in steps if s_["fallback_of"] is None))))
        return {"kind": "claim" if b is not None else "now",
                      "add": {"id": top["player_id"], "name": top["name"], "pos": top["pos"], "team": top["team"]},
                      "drop": {"id": top["drop"]["player_id"], "name": top["drop"]["name"], "pos": None},
                      "bid": b, "likely": top["bid"]["likely"], "contested": None,
                      # R6: this week's planner gain apart from the later weeks' (a weighted week),
                      # so stakes.prune_plan reads a this-week-only move as one (rule 8).
                      "this_week": top["this_week"], "ros": top["ros"], "gain_week": top.get("gain_week"),
                      "gain_ros": top.get("gain_ros", top["gain"]),
                      "from_week": top.get("ros_from_week"), "this_week_only": bool(top.get("this_week_only")),
                      # The step already shows the gain a week and the drop: the why is the importance's marks.
                      "fallback_of": None, "why": (top.get("importance") or {}).get("why")
                                                  or gain_span(top['gain'], top['drop']['name'], fin),
                      "importance": top.get("importance"), "if": None}

    if top:
        steps.append(skill_step())
        used.add(top["drop"]["player_id"])
        if stash_q is not None:
            steps[-1]["stash"] = {"week": stash_q["week"], "reason": stash_q["reason"], "gain": stash_q["gain"]}
    skipped = []
    # The best row left unclaimed, in words and as numbers (suggestions.waivers_plan). A row with a
    # bigger rest-of-season gain than the claim is explained by what each is worth to the lineup,
    # never by "he'd sit on your bench": the claim may sit there too (bench depth, an auto-sub).
    best_unclaimed = None
    rest = [r for r in skill_rows if r is not top and r.get("importance") and r["gain"] >= 1.0 and not r.get("stash")]
    over = [r for r in rest if top and r["gain"] > top["gain"]]
    if over and top.get("importance"):
        b0 = max(over, key=lambda r: r["gain"])
        v0, v1 = b0["importance"]["value_dollars"], top["importance"]["value_dollars"]
        f = ".0f" if round(v0) != round(v1) else ".1f"
        skipped.append(f"{b0['name']} ({gain_span(b0['gain'], b0['drop']['name'], fin)}) "
                       f"not claimed: worth ${v0:{f}} to your lineup, less than {top['name']}'s ${v1:{f}}")
    elif not top and rest:
        b0 = max(rest, key=lambda r: (r["importance"]["value_dollars"], r["gain"]))
        i0 = b0["importance"]
        short_of = ("worth under $1 to your lineup" if i0["value_dollars"] < 1 else
                    f"he'd add only {max(i0['pts_over_lineup'], 0.0):.1f} lineup points")
        best_unclaimed = {"name": b0["name"], "gain": round(b0["gain"], 1), "drop": b0["drop"]["name"],
                          "value_dollars": i0["value_dollars"], "class": i0["class"], "short_of": short_of}
        skipped.append(f"{b0['name']} ({gain_span(b0['gain'], b0['drop']['name'], fin)}) "
                       f"not claimed: {short_of}. {i0['why']}")
    # Streams: a one-week K/DEF stream may only drop a bench player worth no more than the best
    # free agent still on waivers at his position, from the whole pool (CLAUDE.md, Streams);
    # with no pool there, no stream drop. Bench = bench in every week left (bench_drop, applied in
    # claim_plan, which names the starters it leaves out): the drop is gone for the rest of the season.
    # His cost is DropCost's (lineup_cost: what the best lineup loses after this week over the weekly
    # waiver floor, plus keeper value), the one number every drop is ranked on.

    def kdef_moves(taken: set, claimed: set, spent: float, extra: dict | None = None) -> dict:
        """extra: {drop id: points} added to a drop's stream cost (a depth claim that wants the same drop)."""
        caps = stream_caps(out.get("_fa_pool") or [], out, claimed)
        stream_drops = [{**d, "cost": d.get("lineup_cost", d.get("cost", 0.0))} for d in drops
                        if d["pos"] in caps and (d["ros"] <= caps[d["pos"]] or not bench_drop(d))]
        stream_drops = [{**d, "cost": round(d.get("cost", 0.0) + (extra or {}).get(d["player_id"], 0.0), 1)}
                        if (extra or {}).get(d["player_id"]) else d for d in stream_drops]
        res = {"steps": [], "alternatives": [], "skipped": [], "refused": [], "outcomes": [], "used": set(taken), "stream_off": {}}
        for pos, key in (("DEF", "defense"), ("K", "kicker")):
            kd = out.get(key) or {}
            p = claim_plan(kd, pos, market.get(pos, {}), my_left - spent - sum(s_["bid"] or 0 for s_ in res["steps"]),
                           stream_drops, res["used"], kd.get("stream", []), out["timing"].get("next_run_sast"),
                           faab=my_left, tm=out.get("timing"))
            if not p:
                continue
            res["steps"].extend(p["steps"])
            res["alternatives"] += [{**x, "pos": pos} for x in p.get("alternatives", [])]
            res["skipped"] += p.get("skipped", [])
            res["refused"] += p.get("refused", [])
            if p.get("stream_off"):
                res["stream_off"][pos] = p["stream_off"]
            if pos == "DEF":
                res["outcomes"] = def_outcomes(kd, p["steps"])
        return res

    kd_ = kdef_moves(used, {top["player_id"]} if top else set(), sum(s_["bid"] or 0 for s_ in steps))
    steps.extend(kd_["steps"])
    used = kd_["used"]
    alternatives, outcomes, refused = kd_["alternatives"], kd_["outcomes"], kd_["refused"]
    skipped += kd_["skipped"]
    # Each add's kickoff this week (availability.kickoff_utc), so the page can drop a this-week move
    # once his game has started (index.html planCard; suggestions.waiver_item).
    ko_of = {str(r.get("player_id")): (r.get("availability") or {}).get("kickoff_utc")
             for r in list(skill_rows) + list(full.values()) + [c for k in ("kicker", "defense") for lst in ("stream", "pivot")
                                          for c in (out.get(k) or {}).get(lst) or []]}
    for i, x in enumerate(steps, 1):
        x["order"] = i
        x["add"]["kickoff_utc"] = ko_of.get(str(x["add"]["id"]))
        x["add"]["news_url"] = "https://news.google.com/search?q=" + x["add"]["name"].replace(" ", "+") + "+NFL"
    # Re-point fallbacks after renumbering (they referred to positions within their block).
    for x in steps:
        if x["fallback_of"] is not None:
            same = [y for y in steps if y["drop"]["id"] == x["drop"]["id"] and y["order"] < x["order"]]
            x["fallback_of"] = same[-1]["order"] if same else None
    spend = sum(x["bid"] or 0 for x in steps if x["fallback_of"] is None)
    return {"run_sast": out["timing"].get("next_run_sast"), "faab_left": my_left, "spend": spend,
            "left_after": round(my_left - spend), "steps": steps, "outcomes": outcomes,
            "alternatives": alternatives, "skipped": skipped,
            **({"best_unclaimed": best_unclaimed} if best_unclaimed else {}), "refused": refused,
            "stream_off": kd_["stream_off"],
            "later_runs": later_runs(out, steps, skill_rows),
            "notes": ["Sleeper processes claims from the highest bid down; once a drop player is gone, the remaining "
                      "claims with that drop fail, so stacked claims are tried in order.",
                      "Spend counts the first claim of each stack (at most one per stack can win)."]}


def kdef_advice_from_plan(out: dict) -> None:
    """The K and DEF cards say what the plan does, on the plan's numbers (one valuation: the plan's steps
    read kdef_ros_live through kdef_block's candidates). A stream the plan holds names its drop and its gain
    over the roster after the steps above it; a stream or switch the plan doesn't make becomes a hold
    with the plan's reason (plan.stream_off, plan.refused), so the card never advises a move the plan
    can't make or measures one against a K/DEF the plan replaces."""
    plan = out.get("plan") or {}
    steps = plan.get("steps") or []
    off = plan.get("stream_off") or {}
    for pos, key in (("DEF", "defense"), ("K", "kicker")):
        kd = out.get(key) or {}
        mine = kd.get("mine") or {}
        mine_name = mine.get("name") or "yours"
        names = {c["player_id"]: c["name"] for c in kd.get("stream", []) + kd.get("pivot", [])}
        mine_steps = [x for x in steps if x["add"].get("pos") == pos]
        switch = next((x for x in mine_steps if mine.get("id") and x["drop"]["id"] == mine.get("id")
                       and x["fallback_of"] is None), None)
        new = []
        for a in kd.get("advice") or []:
            pid, name = a.get("player_id"), names.get(a.get("player_id"), "")
            step = next((x for x in mine_steps if x["add"]["id"] == pid and x is not switch), None)
            if a.get("kind") == "stream" and switch and switch["add"]["id"] == pid:
                continue        # the switch claims him and starts him this week: one move, one line
            if a.get("kind") == "stream" and step:
                ref = (f"{switch['add']['name']} (the switch above)" if switch and switch.get("this_week") is not None
                       else mine_name + (" (on bye)" if mine.get("bye") else ""))
                base = round((step["this_week"] or 0) - (step["gain_week"] or 0), 1)
                new.append({**a, "drop": step["drop"]["name"], "gain_week": step["gain_week"],
                            "text": f"Stream {name}: {step['this_week']} vs {base:.1f} for {ref}; "
                                    f"drop {step['drop']['name']}"})
            elif a.get("kind") == "stream":
                why = (off.get(pos) or {}).get("reason") or "the claim plan doesn't make it"
                new.append({"kind": "hold", "streamed": pid,
                            "text": (f"No stream of {name} at {pos}: {why}" if switch else
                                     f"Keep {mine_name}: no stream of {name}, {why}")})
            elif a.get("kind") == "pivot" and pid in (plan.get("refused") or []):
                why = next((x.split(" not claimed: ", 1)[1] for x in plan.get("skipped") or []
                            if x.startswith(f"Switch to {name} not claimed: ")), "worth under $1 to your lineup")
                new.append({"kind": "hold", "switched": pid,
                            "text": f"Keep {mine_name}: switching to {name} isn't worth a claim. {why.rsplit('. ', 1)[-1]}"})   # its worth only, not the row's marks again
            else:
                new.append(a)
        if kd.get("advice") is not None:
            # One line once: two advices that end in the same words (two refused moves for one reason)
            # print one line on the card.
            seen = set()
            kd["advice"] = [a for a in new if not a.get("text") or not (a["text"] in seen or seen.add(a["text"]))]


def later_runs(out: dict, steps: list[dict], skill_rows: list[dict], n: int = 3) -> list[dict]:
    """Daily waivers: what to claim at each later run this week if the first run's
    claims fail. A claim only helps this week before his game kicks off, so each run
    lists the claims to repeat, the ones that are now too late, and the next-best
    players still claimable then (lineup importance first, then rest-of-season gain).
    Only a one-week stream is ever too late: a rest-of-season claim (a switch, the top target)
    whose game this week has gone is still worth repeating, now from next week
    ("from_next_week"), and a claim planned for a later run (switch_run) isn't repeated before it."""
    tm = out.get("timing") or {}
    runs = tm.get("runs_utc") or []
    if not tm.get("daily") or len(runs) < 2:
        return []
    avail = {r["player_id"]: r.get("availability") or {} for r in skill_rows}
    for key in ("kicker", "defense"):
        for c in (out.get(key) or {}).get("stream", []) + (out.get(key) or {}).get("pivot", []):
            avail.setdefault(c["player_id"], c.get("availability") or {})
    in_plan = {x["add"]["id"] for x in steps}
    order = {"starter now": 0, "starter soon": 1, "future": 2, "bench": 3}
    pool = sorted([r for r in skill_rows if r["player_id"] not in in_plan
                   and (r.get("importance") or {}).get("class") != "bench"],
                  key=lambda r: (order.get((r.get("importance") or {}).get("class"), 4), -r["gain"]))
    res = []
    for i, run in enumerate(runs[1:n + 1], 1):
        ok = lambda pid: run in (avail.get(pid) or {}).get("runs_utc", [])  # noqa: E731
        due = [x for x in steps if x["kind"] == "claim" and (not x.get("run_utc") or _utc(run) > _utc(x["run_utc"]))]
        one_week = lambda x: x.get("this_week_only", x.get("gain_ros") is None)  # noqa: E731
        retry = [{"name": x["add"]["name"], "bid": x["bid"], "drop": (x.get("drop") or {}).get("name"),
                  "from_next_week": not ok(x["add"]["id"])}
                 for x in due if ok(x["add"]["id"]) or not one_week(x)]
        late = [x["add"]["name"] for x in due if one_week(x) and not ok(x["add"]["id"])]
        alts = [{"name": r["name"], "pos": r["pos"], "team": r["team"], "bid": r["bid"]["suggested"],
                 "drop": r["drop"]["name"], "why": (r.get("importance") or {}).get("why") or
                 f"{r['gain']:+.1f} a week over {r['drop']['name']}"} for r in pool if ok(r["player_id"])][:2]
        if not (retry or late or alts):
            continue
        res.append({"run_sast": (tm.get("runs_sast") or [None] * len(runs))[i], "retry": retry, "too_late": late,
                    "alternatives": alts})
    return res


def def_outcomes(kd: dict, steps: list[dict]) -> list[dict]:
    """Which defense starts this week in each way the DEF claims can go. A switch who can't
    play for me this week (this_week None) joins only after mine's game, so mine starts this week."""
    mine = kd.get("mine") or {}
    piv = next((s_ for s_ in steps if s_["drop"]["id"] == mine.get("id") and s_["kind"] == "claim"), None)
    sure = [s_ for s_ in steps if s_ is not piv and s_["kind"] == "now" and s_["fallback_of"] is None]
    stream = [s_ for s_ in steps if s_ is not piv and s_ not in sure and s_["fallback_of"] is None]
    out = []
    for piv_won in ([True, False] if piv else [False]):
        for st in (stream[:1] + [None]) if stream else [None]:
            if piv and piv_won and piv["this_week"] is not None:
                held = [(piv["add"]["name"], piv["this_week"])]
            else:
                held = [(mine.get("name"), mine.get("this_week") or 0)]
            held += [(x["add"]["name"], x["this_week"]) for x in sure]
            if st:
                held.append((st["add"]["name"], st["this_week"]))
            start = max(held, key=lambda h: h[1] or 0)
            cond = [f"{piv['add']['name']} {'wins' if piv_won else 'fails'}"] if piv else []
            if stream:
                cond.append(f"{st['add']['name']} wins" if st else "no stream claim wins")
            roster = " + ".join(h[0] for h in held)
            if piv and piv_won and piv["this_week"] is None:
                roster += f"; {piv['add']['name']} replaces {mine.get('name')} from Week {piv.get('from_week') or 'next'}"
            out.append({"if": ", ".join(cond) or "as planned",
                        "roster": roster, "start_def": start[0], "week_pts": start[1]})
    return out


def kdef_ros_live(ctx: Ctx, pid: str, weekly: dict, wk: int, basis: str = "mean") -> dict:
    """A K/DEF's rest of season as the board publishes it, the same for mine and a free agent
    (the K/DEF twin of Ctx.skill_ros_live), so a switch or a spare is judged like for like:
      every week   our K/DEF model's weeks (kdef.py, from wk) x k, the matrix's view of him over
                   that model (matrix.scale): this week's row when he plays this week; on his bye
                   next week's row (ctx.next_values), so his later weeks don't lose k for the bye
                   week and jump (he was scaled a week earlier and is again a week later)
      next week    our matrix on that week's game (ctx.next_values), when it has him
    Byes stay empty. The same steps model.build_board applies to my rostered K/DEF.
    basis "median": next week is the matrix's healthy number (what Start/Sit shows); the weeks after are
    the K/DEF model's as they are (week_value.card_weeks)."""
    from matrix import scale
    m = (getattr(ctx, "matrix_values", None) or {}).get(pid)
    nv = (getattr(ctx, "next_values", None) or {}).get(pid)
    weekly = dict(wk_items(weekly))
    ref = m if weekly.get(wk) is not None else nv   # no game this week: the matrix has no row for him
    if ref:
        k = scale(ref["base"], ref.get("mean", ref["healthy"]))
        weekly = {w: (None if v is None else round(v * k, 1)) for w, v in weekly.items()}
    direct = bool(nv) and weekly.get(wk + 1) is not None
    if direct:
        weekly[wk + 1] = round(nv["healthy"] if basis == "median" else nv.get("mean", nv["healthy"]), 1)
    return {**ctx.ros(weekly), "weekly": weekly, "next_direct": direct}


def stream_caps(fa_pool: list[dict], kdef: dict, skip: set) -> dict[str, float]:
    """What a one-week stream may drop, by position: the best free agent still on waivers at the
    drop's position (the whole pool, not just rows that beat a drop; claimed targets and stashes
    left out). A spare K/DEF is capped by the best free agent at his position. A position with
    no pool gets no cap entry, so nobody there is a stream drop (CLAUDE.md, Streams)."""
    caps = {}
    for r in fa_pool:
        if r["player_id"] not in skip and not r.get("stash") and r.get("ros") is not None:
            caps[r["pos"]] = max(caps.get(r["pos"], r["ros"]), r["ros"])
    for pos, key in (("DEF", "defense"), ("K", "kicker")):
        vals = [c["ros"] for c in (kdef.get(key) or {}).get("pivot", []) if c.get("ros") is not None]
        if vals:
            caps[pos] = max(vals)
    return caps


def spare_kdef(ctx: Ctx, players: list[dict], wk: int) -> list[dict]:
    """A K or DEF beyond the first at his position, as a drop candidate. Keep the one
    with the better rest of season; the spare's value is what he adds over it each week,
    max(0, spare - kept), the spare's full value when the kept one is on bye, playoff
    weeks 1.5x as everywhere (ctx.ros). Two rostered defenses where the kept one is
    better every week make the spare worth ~0: a bench spot for a player."""
    out = []
    for pos in ("K", "DEF"):
        mine = [p for p in players if p["pos"] == pos and not p.get("on_ir") and (p.get("ros") or {}).get("weekly")]
        if len(mine) < 2:
            continue
        mine.sort(key=lambda p: -p["ros"]["value"])
        kept = mine[0]
        kw = dict(wk_items(kept["ros"]["weekly"]))
        for sp_ in mine[1:]:
            weekly = {}
            for w, v in wk_items(sp_["ros"]["weekly"]):
                if v is None:
                    weekly[w] = None
                    continue
                k = kw.get(w)
                weekly[w] = round(max(0.0, v - (k or 0.0)), 2)
            r = ctx.ros(weekly)
            add_w = [w for w, v in weekly.items() if v]
            out.append({**sp_, "ros": {**sp_["ros"], "value": r["value"], "gross": sp_["ros"]["value"],
                                       "weekly_over_kept": weekly},
                        "spare_of": kept["name"],
                        "flags": list(sp_.get("flags") or []) + [{
                            "code": "spare", "level": "info",
                            "text": f"spare {pos}: {kept['name']} is better; "
                                    + (f"{sp_['name']} adds {r['value']:.1f} a week over him" if round(r["value"], 1) > 0
                                       else f"{sp_['name']} adds nothing over him")   # never "0.0 ... over"
                                    + (f" (W{', W'.join(map(str, add_w))})" if add_w else "")}]})
    return out


# ---------------------------------------------------------------------------
# Go for it (scripts/go_for_it.py): a free agent we'd start, the first time he qualifies
# ---------------------------------------------------------------------------
def go_for_it_history(ctx: Ctx, inp, claims: list[dict], counts: dict) -> tuple[dict, dict]:
    """(first weeks, prices by group), league-wide: once per build on the shared Ctx (model.shared).
    Our own model's rows (matrix._live_models: the fit this build's values came from) rank every player
    in every earlier week of the claim seasons and this one; the claims give each class's price."""
    import go_for_it
    import matrix as M
    from model import shared

    def work():
        U = getattr(inp, "matrix", None)
        om = M._live_models(U, inp.season, inp.week, M.load_selection()[1])[1] if U is not None else None
        rows = list(getattr(om, "rows", None) or [])
        seasons = {int(c["season"]) for c in claims if c.get("season")} | {int(inp.season)}
        wr = go_for_it.week_ranks(rows, go_for_it.own_value(om), counts, seasons) if om is not None else {}
        games = {d.season: d.games for d in ctx.seasons}
        kos = defaultdict(dict)
        for r in rows:
            if r.get("pos") in go_for_it.POSITIONS and r.get("sleeper_id") and r.get("season") in seasons:
                g = games.get(int(r["season"]), {}).get((r.get("team"), int(r["week"])))
                if g:
                    kos[(int(r["season"]), str(r["sleeper_id"]))][int(r["week"])] = g["kickoff"]
        sps = inp.sleeper_players
        cb = go_for_it.class_bids(claims, lambda pid: (sps.get(pid) or {}).get("position"), wr, kos,
                               current=inp.season, week=inp.week)
        cur = {k: v for k, v in wr.items() if k[0] == inp.season and k[1] < inp.week}
        return go_for_it.first_weeks(cur), {g: go_for_it.price(e) for g, e in cb.items()}
    return shared(ctx, ("go_for_it", inp.season, inp.week, json.dumps(counts, sort_keys=True)), work)


def go_for_it_market(ctx: Ctx, inp, claims: list[dict], counts: dict) -> dict:
    """The Go big research's facts from this league's claim history (scripts/go_for_it.py; owner, 14 Dec 2026),
    league-wide, once per build on the shared Ctx: {"heir_max": the top winning bid on past reserve-list heir
    claims (None without dated rosters or any such claim), "all_in": go_for_it.all_in_record}. Game history and
    nflverse's weekly rosters come from own_model.history_for (the build's matrix Universe)."""
    import go_for_it
    from model import shared

    def work():
        U = getattr(inp, "matrix", None)
        hist = None
        if U is not None:
            import own_model
            hist = own_model.history_for(U)
        sps = inp.sleeper_players

        def pos_of(pid):
            return (sps.get(pid) or {}).get("position")

        def gsis_of(pid):
            return ctx.cur.gsis_for({**(sps.get(pid) or {}), "player_id": pid})
        budget = float(((inp.league or {}).get("settings") or {}).get("waiver_budget") or 0)
        if hist is None:
            return {"heir_max": None, "all_in": go_for_it.all_in_record(claims, pos_of, gsis_of, None, counts, budget)}
        G = go_for_it._Games(hist)
        # The claim's week by kickoff (go_for_it.claim_week): his team's games that season, from the game history.
        games = {d.season: d.games for d in ctx.seasons}
        kos = {}
        for c in claims:
            pid, sn = str(c.get("player_id")), int(c.get("season") or 0)
            g = gsis_of(pid)
            team = G.team(g, sn, int(c.get("leg") or 0)) if g else None
            if team and (sn, pid) not in kos:
                kos[(sn, pid)] = {w: gm["kickoff"] for (t, w), gm in (games.get(sn) or {}).items()
                                  if t == team and gm.get("kickoff") is not None}
        news = getattr(hist, "news", None)
        heir_max = None
        if news is not None and getattr(news, "ros", None):
            import news as NW

            def reserve(sn, w, g):
                return ((news.ros.get((sn, w, g)) or ("",))[0] or "") in NW.RESERVE
            bids = go_for_it.heir_bids(claims, pos_of, gsis_of, G, reserve, kos, inp.season, inp.week)
            heir_max = max(bids) if bids else None
        return {"heir_max": heir_max,
                "all_in": go_for_it.all_in_record(claims, pos_of, gsis_of, G, counts, budget, kos, inp.season, inp.week)}
    return shared(ctx, ("go_for_it_market", inp.season, inp.week, json.dumps(counts, sort_keys=True)), work)


def stud_backs(ctx: Ctx, inp, hist) -> dict[str, list[dict]]:
    """{NFL team: go_for_it.stud_down's backs list} for this build's week, from the data the board has: this
    season's stat lines (ctx.cur: go_for_it.backs_shares, spikes.games_missed), the RB rank and the lead's own
    carry share on the game history (go_for_it.rb_ranks, lead_share), statuses by the one rule (spikes._status_now with this week's report; hurt-pending ids,
    hurt_pending_ids), Sleeper's team now (a back who shared the team's last four games and is now elsewhere or
    released is gone, live builds only, as spikes.mates_out) and, where the dated weekly rosters cover the
    season (hist.news.ros), whether a lead was already ruled out long-term in an earlier week."""
    import go_for_it
    import spikes
    d = ctx.cur
    season, week = int(inp.season), int(inp.week)
    G = go_for_it._Games(hist)
    ranks = go_for_it.rb_ranks(G, season, week)
    pending = hurt_pending_ids(ctx)
    report = {k: r.get("report_status") for k, r in _report_index(ctx, inp).items()
              if isinstance(k, str) and r.get("report_status")} if getattr(inp, "injuries", None) else {}
    live = getattr(inp, "injury_source", None) == "sleeper"
    news = getattr(hist, "news", None)
    dated = news is not None and season in (getattr(news, "seasons_ros", None) or set())
    teams = sorted({t for (t, _) in getattr(d, "team", {}) or {}})
    shares = {t: go_for_it.backs_shares(d, t, week) for t in teams}

    def earlier(g, team) -> bool:
        if not dated or not g:
            return False
        import news as NW
        tw = [w for w in hist.team_games.get((team, season), []) if hist.played(team, season, w)]
        played = {k[1] for k, gm in G.at.get(g, {}).items() if k[0] == season}
        return go_for_it.earlier_ruled(
            tw, played, week, lambda w: ((news.ros.get((season, w, g)) or ("",))[0] or "") in NW.RESERVE,
            lambda w: (news.report(season, w, g) or (None,))[0])

    out = defaultdict(list)
    for pid, sp in (inp.sleeper_players or {}).items():
        if sp.get("position") != "RB":
            continue
        g = d.gsis_for(sp)
        now = nflverse_team(sp.get("team")) if sp.get("team") else None
        homes = [now] if now in shares else []
        if live and g:
            homes += [t for t in teams if t != now and g in shares[t]]
        for team in homes:
            st = spikes._status_now(sp, g, report, live)
            gone = team != now
            cat = AV.category(st)
            sh = shares[team].get(g) or (0.0, 0.0)
            rank = ranks.get(g) if g else None
            out[team].append({
                "id": pid, "name": sp.get("full_name") or pid, "rank": rank, "car": sh[0], "tgt": sh[1],
                "lead_car": go_for_it.lead_share(G, g, season, week) if g else 0.0,
                "long_term": AV.is_long_term(st) or (live and AV.player_category(sp) in (AV.LONG_TERM, AV.NOT_WITH_TEAM)),
                "out": cat == AV.OUT, "doubtful": cat == AV.DOUBTFUL, "pending": pid in pending, "gone": gone,
                "missed": spikes.games_missed(d, team, week, g), "games": go_for_it.team_games(d, team, week),
                "earlier": bool(rank is not None and rank <= go_for_it.STUD_RANK and earlier(g, team))})
    return dict(out)


def stud_heirs(ctx: Ctx, inp) -> dict[str, dict]:
    """{heir's Sleeper id: go_for_it.stud_down info} league-wide, once per build on the shared Ctx (every board
    reads the same). Display only: "Stud down, one heir" on the heir's rows; nothing decides on it. No game
    history (no matrix) or a week after go_for_it.STUD_LAST_WEEK: nobody. Recomputed on fast builds too (cheap,
    and the statuses are the build's own)."""
    import go_for_it
    from model import shared
    U = getattr(inp, "matrix", None)
    if U is None or int(inp.week) > go_for_it.STUD_LAST_WEEK:
        return {}

    def work():
        import own_model
        hist = own_model.history_for(U)
        if hist is None:
            return {}
        out = {}
        for team, backs in stud_backs(ctx, inp, hist).items():
            hit = go_for_it.stud_down(backs, int(inp.week))
            if hit:
                out[str(hit["heir"])] = dict(hit, team=team)
        return out
    return shared(ctx, ("stud_heirs", inp.season, inp.week), work)


def stud_heir_rows(triggered: dict, candidate_ids) -> dict[str, dict]:
    """{player_id: go_for_it.stud_heir_text()} for the triggered heirs who are free agents in this league (a
    waiver candidate); a rostered heir gets nothing."""
    import go_for_it
    ids = {str(c) for c in candidate_ids}
    return {pid: go_for_it.stud_heir_text() for pid in triggered or {} if str(pid) in ids}


def _rookie(ctx: Ctx, inp, pid: str) -> bool:
    """go_for_it.is_rookie on the build's player data: Sleeper's rookie year, else the ID map's draft year."""
    import go_for_it
    sp = inp.sleeper_players.get(pid) or {}
    dy = None
    U = getattr(inp, "matrix", None)
    if U is not None and hasattr(U, "draft_year"):
        try:
            dy = U.draft_year(ctx.cur.gsis_for({**sp, "player_id": pid}))
        except Exception:  # noqa: BLE001  (no ID map: Sleeper's rookie year alone)
            dy = None
    return go_for_it.is_rookie(sp, inp.season, dy)


def go_for_it_rows(ctx: Ctx, inp, cands: list[dict], rows: list[dict], my_left: float, n_teams: int) -> list[dict]:
    """This week's Go for it rows (go_for_it.find) for this team, and the bid rule applied to its Best adds rows
    (bid_value.go_for_it_bid: raised only when he starts for me now). cands: spikes.candidate dicts for my
    RB/WR/TE free agents (games, mates out, availability)."""
    import go_for_it
    import spikes
    counts = go_for_it.starter_counts(inp.league["roster_positions"], n_teams)
    earlier, prices = go_for_it_history(ctx, inp, (inp.waiver or {}).get("history") or [], counts)
    sps = inp.sleeper_players
    vals = []
    for pid, m in (getattr(ctx, "matrix_values", None) or {}).items():
        sp = sps.get(pid) or {}
        if sp.get("position") in go_for_it.POSITIONS:
            t = ctx.live_values(pid, nflverse_team(sp.get("team")) if sp.get("team") else None)[0] or m
            vals.append((pid, sp["position"], t.get("value")))
    now = getattr(inp, "now", None) or datetime.now(timezone.utc)

    def played(ko) -> bool:
        """His game this week (the candidate's week and kickoff) has kicked off: the rank's words name the week."""
        try:
            return gameclock.kicked_off(datetime.fromisoformat(ko.replace("Z", "+00:00")) if isinstance(ko, str) else ko, now)
        except (TypeError, ValueError):
            return False
    fas = [{"player_id": c["id"], "name": c["name"], "pos": c["pos"], "team": c["team"], "games": c.get("games"),
            "mates": c.get("mates_out"), "availability": c.get("availability"), "rookie": _rookie(ctx, inp, str(c["id"])),
            "spikes": [t["text"] for t in spikes.triggers(c) if t["code"] in ("snap", "usage")],
            "week": c.get("week") or inp.week, "week_ko": c.get("kickoff_utc"), "played": played(c.get("kickoff_utc"))}
           for c in cands]
    # The Go big research's facts (heir line, all-in record); a failure keeps the band without them.
    market = {}
    try:
        market = go_for_it_market(ctx, inp, (inp.waiver or {}).get("history") or [], counts)
    except Exception as e:  # noqa: BLE001
        inp.warnings.append(f"Go for it claim record unavailable ({type(e).__name__}: {e})")
    by_id = {str(r["player_id"]): r for r in rows}
    for r in rows:     # rule 8's weeks in my best lineup (the band and Best adds both read them); every row a Best add
        r["weeks_in_lineup"] = weeks_in_lineup(r.get("importance"), inp.week, last_week(inp))
        r["tier"] = "best_add"
    pending = {}   # pid -> the raised importance block (None: his bid stands); applied once find has returned

    def bid_of(pid: str, price_bid: int) -> int | None:
        """His Best adds bid after the Go for it rule: raised to the price (bid_value.go_for_it_bid) when he starts
        for me now and is worth $1+ to my goals; a bid already at or over it stands; else None."""
        imp = by_id[pid].get("importance") or {}
        new = bid_value.go_for_it_bid(imp, price_bid, my_left)
        if new:
            pending[pid] = new
            return new["suggested"]
        if imp.get("verdict") in ("free agent", "skip") or (imp.get("value_dollars") or 0) < 1:
            return None
        pending[pid] = None
        return int(imp.get("suggested") or 0)
    # Stud down, one heir (display only; owner, 16 Dec 2026): the label reads nothing the bids wrote and nothing
    # reads it. A failure labels nobody.
    stud = {}
    try:
        stud = stud_heir_rows(stud_heirs(ctx, inp), [c["id"] for c in cands])
    except Exception as e:  # noqa: BLE001
        inp.warnings.append(f"Stud down, one heir unavailable ({type(e).__name__}: {e})")
    out = go_for_it.find(fas, vals, counts, earlier, inp.season, prices, my_left, by_id, bid_of,
                         heir_max=market.get("heir_max"), all_in=market.get("all_in"), stud=stud)
    # Only now are the rows changed, so a failure inside find leaves every bid as it was (the warning's promise).
    # r["go_for_it"]: the band carries this row's bid, so Best adds shows "Go for it" in its place (one number once)
    for pid, new in pending.items():
        r = by_id[pid]
        if new:
            r["importance"] = new
            if r.get("bid") is not None:
                r["bid"]["suggested"] = new["suggested"]
        r["go_for_it"] = True
    for g in out:      # one tier a row: the band's (go_for_it) on his Best adds row too
        if g["player_id"] in by_id:
            by_id[g["player_id"]]["tier"] = g["tier"]
    for pid, lab in stud.items():
        if pid in by_id:
            by_id[pid]["stud_heir"] = lab
    return out


def stash_usage(d, team: str, week: int) -> dict:
    """{gsis: {"car", "tgt", "snap"}} over the team's last four games before `week` (spikes.team_shares' window):
    carries and targets as counts, snap = his mean offensive snap share over those games (0 in a game he has no
    snap count for), None when no snap counts are published for the window. Good stashes' backup by usage."""
    weeks = [w for w in range(week - 1, 0, -1) if (team, w) in d.team][:4]
    snap_weeks = {w for (_, tm, w) in (getattr(d, "snap", None) or {}) if tm == team and w in weeks}
    from sources import norm_name
    out = {}
    for w in weeks:
        for r in d.by_team_week.get((team, w), []):
            u = out.setdefault(r["player_id"], {"car": 0.0, "tgt": 0.0, "snap": 0.0, "_name": r.get("player_display_name")})
            u["car"] += float(r.get("carries") or 0)
            u["tgt"] += float(r.get("targets") or 0)
    for u in out.values():
        name = norm_name(u.pop("_name") or "")
        u["snap"] = (round(sum(float(d.snap.get((name, team, w)) or 0) for w in snap_weeks) / len(snap_weeks), 3)
                     if snap_weeks else None)
    return out


def good_stashes(ctx: Ctx, inp, owned: set, n_teams: int) -> list[dict]:
    """board.waivers.good_stashes (owner, 16 Dec 2026): up to 5 free agents who'd start if the lead ahead of them
    went down (scripts/good_stash.py). Shares are spikes.team_shares (the team's last four games), the depth chart
    Sleeper's, values our model's this week (ctx.matrix_values), "if he sits" with / without's where it ran."""
    import delivery
    import go_for_it
    import good_stash
    import spikes
    wk = inp.week
    players, teams = [], set()
    for pid, sp in (inp.sleeper_players or {}).items():
        if sp.get("position") in good_stash.POSITIONS and sp.get("team"):
            t = nflverse_team(sp["team"])
            players.append({"id": str(pid), "name": sp.get("full_name") or player_name(pid, sp), "pos": sp["position"],
                            "team": t, "dc_pos": sp.get("depth_chart_position"), "dc_order": sp.get("depth_chart_order"),
                            "gsis": ctx.cur.gsis_for(sp), "out": AV.player_out_now(sp)})
            teams.add(t)
    shares = {}
    for t in sorted(teams):
        by_g = spikes.team_shares(ctx.cur, t, wk)
        shares[t] = {p["id"]: by_g[p["gsis"]] for p in players if p["team"] == t and p["gsis"] in by_g}
        use = stash_usage(ctx.cur, t, wk)
        for p in players:
            if p["team"] == t and p["gsis"] in use:
                p["usage"] = use[p["gsis"]]
    sits = {}
    for pid, es in ((ctx.__dict__.get("_shared") or {}).get(("with_without", wk)) or {}).items():
        for e in es or []:
            v = e.get("sits") or {}
            x = v.get("healthy") if v.get("healthy") is not None else v.get("value")
            if x is not None:
                sits[(str(pid), str(e.get("teammate_id")))] = float(x)
    vals = getattr(ctx, "matrix_values", None) or {}
    rost = {str(x) for x in owned}
    # The forced-Out pass reads the league's rosters only (never this team's own recent drops), so every board
    # builds the same pairs and shares one pass; find() still leaves out everything in `owned`.
    league_rost = set()
    for r in (getattr(inp, "waiver", None) or {}).get("rosters") or []:
        for k in ("players", "reserve", "taxi"):
            league_rost.update(str(x) for x in (r.get(k) or []))
    sits.update(stash_sits(ctx, inp, players, shares, vals, league_rost or rost, frozenset(sits)))
    counts = go_for_it.starter_counts(inp.league["roster_positions"], n_teams)
    miss = {p: 1.0 - delivery.delivery(p, 1) for p in good_stash.POSITIONS}
    return good_stash.find(players, shares, vals, counts, rost, miss, sits)


STASH_SITS_TIMES: list = []   # seconds each build's forced-Out passes took (read by the build-time check)
STASH_SITS_LOG: list = []     # leads forced Out in each of those runs


def stash_sits(ctx: Ctx, inp, players: list[dict], shares: dict, values: dict, rostered: set, have) -> dict:
    """Good stashes' "if he sits" for every qualifying lead whose backup is a free agent (good_stash.sits_pairs,
    run_sits): matrix.live with the lead forced Out, one lead a team a round, at most good_stash.MAX_SITS_LEADS
    leads. A side path: it reads values and moves nobody's (rows, lineup, odds and waivers never see it). Once a
    build on the shared Ctx (every board reads the same pairs). No matrix (a replay without one), or a failure:
    {} and the INHERIT fallback stands (good_stash.inherit_words), with a warning."""
    import time

    import good_stash
    import matrix as M
    from model import shared
    if getattr(inp, "matrix", None) is None:
        return {}
    pairs = good_stash.sits_pairs(players, shares, values, rostered, have)
    if not pairs:
        return {}
    key = ("stash_sits", inp.week, tuple(sorted((lead["id"], c["id"]) for lead, c in pairs)))
    team_ids = {}
    for pid, sp in (inp.sleeper_players or {}).items():
        if sp.get("team") and sp.get("position") in ("QB", "RB", "WR", "TE"):
            team_ids.setdefault(nflverse_team(sp["team"]), set()).add(str(pid))

    path = stash_sits_cache(inp.season, inp.week)

    def go():
        # A team-news build (FAST_BUILD=1) reuses the last full build's pass for this week (about 46 s saved);
        # none saved: {} and the INHERIT fallback stands.
        if os.environ.get("FAST_BUILD") == "1":
            return read_stash_sits(path)
        t0 = time.monotonic()
        try:
            out = good_stash.run_sits(
                lambda force, only: M.live(inp.matrix, inp.season, inp.week, inp.sleeper_players, only=only,
                                           force=force)[0], pairs, team_ids)
            write_stash_sits(path, out)
            return out
        except Exception as e:  # noqa: BLE001
            inp.warnings.append(f"Good stashes: 'if he sits' read {good_stash.inherit_words()} of the lead "
                                f"({type(e).__name__}: {e})")
            return {}
        finally:
            STASH_SITS_TIMES.append(round(time.monotonic() - t0, 2))
            STASH_SITS_LOG.append(len(pairs))
    return shared(ctx, key, go)


def stash_sits_cache(season, week):
    """Where a full build keeps Good stashes' forced-Out pass for team-news builds of the same week."""
    from sources import CACHE
    return CACHE / f"stash_sits_{season}_{week}.json"


def write_stash_sits(path, out: dict) -> None:
    """{(backup, lead): value} as {"backup|lead": value}; a write failure only loses the reuse."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({f"{b}|{l}": v for (b, l), v in sorted(out.items())}))
    except (OSError, TypeError, ValueError):
        pass


def read_stash_sits(path) -> dict:
    """The saved pass, or {} (missing or unreadable)."""
    try:
        raw = json.loads(path.read_text())
    except (OSError, ValueError):
        return {}
    return {tuple(k.split("|", 1)): v for k, v in raw.items() if "|" in k}


def last_week(inp) -> int:
    """The season's last fantasy week from the league's settings (playoff_week_start + the rounds), else
    LAST_REG_WEEK."""
    st = (getattr(inp, "league", None) or {}).get("settings") or {}
    try:
        start, teams = int(st.get("playoff_week_start") or 0), int(st.get("playoff_teams") or 0)
    except (TypeError, ValueError):
        return LAST_REG_WEEK
    if not start or not teams:
        return LAST_REG_WEEK
    rounds = max(1, math.ceil(math.log2(teams)))
    return start + rounds - 1


def build(ctx: Ctx, km, dm, players: list[dict], starters: set[str], inp) -> dict:
    w = inp.waiver
    now = inp.now or datetime.now(timezone.utc)
    wk = inp.week
    sps = inp.sleeper_players
    settings = inp.league.get("settings", {})
    budget = float(settings.get("waiver_budget") or 0)
    tx = w["transactions"]
    tm = timing(tx, settings, now)

    owned = set()
    for r in w["rosters"]:
        owned.update(r.get("players") or [])
        owned.update(r.get("reserve") or [])
        owned.update(r.get("taxi") or [])
    dropped = recent_drops(tx, inp.roster_id, wk, now)
    owned |= dropped
    names = {u["user_id"]: (u.get("metadata") or {}).get("team_name") or u.get("display_name") for u in w["users"]}
    lefts = {}
    league = []
    for r in w["rosters"]:
        left = budget - float(r["settings"].get("waiver_budget_used") or 0)
        team_name = names.get(r.get("owner_id"), f"Roster {r['roster_id']}")
        if r["roster_id"] != inp.roster_id:
            lefts[team_name] = left
        adds = [t for t in tx if t["type"] in ("waiver", "free_agent") and t["status"] == "complete"
                and r["roster_id"] in (t.get("roster_ids") or []) and (t.get("leg") or 0) >= wk - 2]
        league.append({
            "roster_id": r["roster_id"], "team": team_name, "faab_left": left,
            "waiver_position": r["settings"].get("waiver_position"), "me": r["roster_id"] == inp.roster_id,
            "recent_adds": [{"name": player_name(pid, sps.get(pid, {})), "pos": sps.get(pid, {}).get("position"),
                             "bid": (t.get("settings") or {}).get("waiver_bid"), "type": t["type"], "week": t.get("leg")}
                            for t in adds for pid in (t.get("adds") or {})],
        })
    league.sort(key=lambda x: -x["faab_left"])
    my_left = next(x["faab_left"] for x in league if x["me"])
    avg_left_now = statistics.mean([x["faab_left"] for x in league])
    bids = BidModel(ctx, w["history"], budget, len(w["rosters"]))

    # Returns (scripts/returns.py), shared with the cards and trades on this Ctx.
    ret = None
    try:
        ret = shared_returns(ctx, inp)
    except Exception as e:  # noqa: BLE001
        msg = f"Return timelines unavailable ({type(e).__name__}: {e})"
        if msg not in inp.warnings:      # model.build_board said it already
            inp.warnings.append(msg)
    # The cards come priced from model.build_board (ros_priced: returns.py's curve, else the status
    # curve), its only caller: they are read as they are, never priced again.
    my_skill = [p for p in players if p["pos"] in SKILL and not p["on_ir"] and p.get("ros")]
    clash_weeks = defaultdict(list)
    for p in players:
        if p["id"] in starters and p.get("ros"):
            for b in p["ros"]["byes"]:
                clash_weeks[b].append(p["name"])

    # The league's RB/WR/TE starting slots (roster_positions): a drop must leave enough players to
    # fill each skill position's own slots, and all but one of the skill slots, flex included.
    skill_slots = [s for s in LU.starting_slots(inp.league["roster_positions"]) if set(LU.eligible(s)) <= set(SKILL)]
    lineup_min = {pos: skill_slots.count(pos) for pos in SKILL}

    def can_drop(p: dict) -> bool:
        left = [q for q in my_skill if q["id"] != p["id"] and not q.get("inactive")]
        cnt = defaultdict(int)
        for q in left:
            cnt[q["pos"]] += 1
        return all(cnt[k] >= v for k, v in lineup_min.items()) and len(left) >= len(skill_slots) - 1

    # Hold, don't drop, a player whose team starts a new QB this week: wait a game to
    # see what the change does to his role (Warren, Week 12 of 2026: Richardson in).
    # "New" = his first start for the team in the last six games; a QB with a start
    # already (Milton, PHI) is judged on the games he's played with him.
    held = held_rows(ctx, my_skill, wk, now)
    held_ids = {h["player_id"] for h in held}
    # The ONE place a drop's value is set: as_drop (absent with no return timeline of his own:
    # absent_ros, as targets, trades and bids), for my RB/WR/TE and the K/DEF a spare is measured against.
    kc = None
    try:
        kc = keeper_context(inp, players, len(w["rosters"]), ctx)
    except Exception as e:  # noqa: BLE001
        inp.warnings.append(f"Keeper values for waiver bids unavailable ({type(e).__name__})")
    # Possible keepers are never drops (owner, 4 Dec 2026: "Possible keepers should not be a drop
    # candidate"; keepers.is_possible_keeper): not a candidate, a plan step, a later run, a second
    # look, a stream's drop or a target's drop, since every one of those reads `drops`.
    kept_ids = {p["id"] for p in my_skill if keepers_mod().is_possible_keeper(kc, p["id"])}
    drops = [as_drop(ctx, p, wk) for p in my_skill if can_drop(p) and p["id"] not in held_ids
             and p["id"] not in kept_ids]
    # A second K or DEF is a spare: worth only what it adds over the one I'd keep
    # (the better rest of season), week by week, so it can go for a player.
    priced = [as_drop(ctx, p, wk) for p in players]
    drops += spare_kdef(ctx, priced, wk)
    # My QBs are drop candidates for any add (owner, 11 Dec 2026: "Yes, any add"), priced by the same
    # DropCost below: a spare QB costs what he adds over the waiver QB (the QB floor), my only valued
    # starter his weeks over it, so he goes only when the add takes his place at QB. Never a possible
    # keeper, never one on IR (as my RB/WR/TE). Every place that reads `drops` sees them: a target's
    # drop, the drop list, the plan, a stream's drop (a bench one whose cost is below its gain and
    # who is worth no more than the best free-agent QB: stream_caps), the second look.
    qb_drops = [as_drop(ctx, p, wk) for p in players if p["pos"] == "QB" and not p.get("on_ir") and p.get("ros")
                and not keepers_mod().is_possible_keeper(kc, p["id"])]
    drops += qb_drops
    # R3 (review B2): a QB of mine is a drop for a non-QB add only when the valued, non-IR QBs left
    # still fill the QB-only slots (can_drop's check for the QB spot): DropCost prices the move, but
    # a weak only QB is never dropped for a receiver, however my other drops are protected. A QB add
    # may still take any of them (he fills the spot himself).
    qb_only = sum(1 for s_ in LU.starting_slots(inp.league["roster_positions"]) if set(LU.eligible(s_)) == {"QB"})
    my_qbs = [p for p in players if p["pos"] == "QB" and not p.get("on_ir") and (p.get("ros") or {}).get("value")]

    def qb_spare(p: dict) -> bool:
        return p["pos"] != "QB" or sum(1 for q in my_qbs if q["id"] != p["id"]) >= qb_only
    lineup_ids = board_lineup(players, starters)
    # This week as waivers value it: my starters in doubt count as playing (doubt_plays; owner, 11 Dec
    # 2026), so the only this-week needs are byes and certain absences. Later weeks read the cards.
    played_ids = {p["id"] for p in players if p.get("locked") or kicked_off(ctx, p.get("team"), wk, now)}
    wplayers = doubt_plays(players, lineup_ids, played_ids)
    # What each drop costs the best lineup in the weeks after this one (DropCost, the one method):
    # drops are ranked on it everywhere (the candidates, each target's drop, the second look), and a
    # player who starts in any week left is never a stream's bench drop (owner, 4 Dec 2026: Warren,
    # on bye in Week 13 and my TE in Weeks 14-17, read as a bench player and was offered as a drop).
    slots = LU.starting_slots(inp.league["roster_positions"])
    drops.sort(key=lambda p: p["ros"]["value"])      # until DropCost ranks them (after the pool is known)
    # This week's auto-subs (model.attach_slot_values): a sub is part of his starter's slot this week,
    # so a one-week stream never drops him (claim_plan); {sub id: his starter's name}.
    sub_for = {p["slot_value"]["sub_id"]: p["name"] for p in players if (p.get("slot_value") or {}).get("sub_id")}
    def _drop_week(ctx, p, wk, now):
        """This week's value and where it counts from. After his game has kicked off there is no
        "this week" to show (audit D5): this_week is None, value_from_week/value_from name the first
        week that still counts."""
        cf = counting_from(ctx, p.get("team"), wk, now, (p.get("ros") or {}).get("weekly"))
        return {"this_week": None if cf["this_week_played"] else p["exp_pts"], **cf}

    drop_all = [{"player_id": p["id"], "name": p["name"], "pos": p["pos"], "ros": p["ros"]["value"],
                 **_drop_week(ctx, p, wk, now),
                 "byes": p["ros"]["byes"], "starter": p["id"] in lineup_ids,
                 **({"auto_sub_for": sub_for[p["id"]]} if p["id"] in sub_for else {}),
                 "reason": "; ".join(f["text"] for f in p["flags"]
                                     if f["code"] in ("volume_risk", "inactive", "returns", "spare", "absent"))}
                for p in drops if qb_spare(p)]     # drop_all: the list and the K/DEF moves (non-QB adds)
    drop_rows = drop_all[:3]          # drop_candidates_by_cost sets the list shown, below

    # ---- QB/RB/WR/TE targets -------------------------------------------------
    # A free-agent QB is a target too (rule 8: "any free agent who raises my lineup's expected
    # points"; BACKLOG M4): valued as every QB card (qb_target), ranked, paired and bid on by the
    # same machinery below. My QBs are drop candidates for any add (qb_drops, above).
    targets = []
    usage_ros = {}      # {pid: our usage model's rest of season, priced as his card}
    recent_cut = wk - 3
    for pid, sp in sps.items():
        pos = sp.get("position")
        if pos not in TARGET_POS or pid in owned or not sp.get("team"):
            continue
        if pos == "QB":
            t_ = qb_target(ctx, inp, pid, sp, ret, wk)
            if t_:
                targets.append(t_)
            continue
        ruled_out = AV.is_out_now(sp.get("injury_status"))
        injured = ruled_out or sp.get("status") != "Active"
        if injured and (ret is None or not ruled_out):
            continue
        gsis = ctx.cur.gsis_for(sp)
        if not gsis or not any(wkk >= recent_cut for wkk in ctx.cur.rows.get(gsis, {})):
            continue
        prof = ctx.profile(pid, sp)
        if not prof or len(prof["role"]["window"]) < 2:
            continue
        healthy_recent = [g for g in prof["role"]["games"][:3] if g["healthy"]]
        # An injured first choice can be a stash: only with return timelines.
        own = ret.state(gsis, prof["team"]) if (ret is not None and gsis) else None
        if injured and not own:
            continue
        if not healthy_recent and not own:
            continue  # last healthy game is more than three team games ago
        m = getattr(ctx, "matrix_values", {}).get(pid)
        this = ctx.skill_week(prof, wk)
        k = 1.0
        if m:
            from matrix import scale
            k = scale(m["base"], m.get("mean", m["healthy"]))
            # This week as his card shows it (Ctx.live_values: the value known before kickoff once
            # his game has kicked off), the same source as his priced rest of season's this week.
            t = ctx.live_values(pid, prof["team"])[0] or m
            this = {**(this or {}), "exp_pts": t["value"], "healthy": this_week_healthy(t), "p_play": t.get("p_play")}
        # Valued exactly as my own players are (the drop he'd replace): Ctx.skill_ros_live.
        # Then the absence rule my drops get (as_drop), so the two are compared like for like:
        # returns.py's curve where it has a state for him, else the no-timeline rule by status
        # (a Doubtful free agent counted in full against my discounted drop; code review 30 Nov).
        # The one priced rest of season (ros_priced: Ctx.ros_live, then priced_ros), as his card
        # and his trade value read it.
        ros = ros_priced(ctx, inp, pid, sp, ret) or ctx.skill_ros_live(prof, pid, wk)
        rnote = (ros.get("absence_rule") or {}).get("note")
        if own:
            if (ros.get("p_back") or {}).get(PLAYOFF_WEEKS[0], 0.0) < STASH_MIN_PLAYOFF:
                continue
            if not (m and ros.get("none_missed")):   # m["value"] is already our value x his chance of playing
                this = {**(this or {}), "exp_pts": (this or {}).get("exp_pts", 0.0) * ros["p_back"].get(wk, 0.0)}
        # Our usage model's weeks through the same function as every card (priced_ros: his absence
        # rule, else delivered), so "usage" and a drop's value are on one basis (second look).
        usage_ros[pid] = ros if k == 1.0 else usage_priced(ctx, inp, ret, pid, sp, prof, wk) or ros
        usage = usage_ros[pid]["value"]
        targets.append((pid, sp, prof, ros, this, rnote, bool(own), m, usage))
    # The whole free-agent pool, compact, for the league-wide QB-change alert (model pops it).
    fa_pool = [{"player_id": t[0], "name": player_name(t[0], t[1]), "pos": t[2]["pos"], "team": t[2]["team"],
                "ros": round(t[3]["value"], 1), "stash": t[6]} for t in targets]

    # ---- importance: would he start for me, and what is that worth -------------
    byes_by_team = team_byes(ctx, wk)
    names_by_id = {p["id"]: p["name"] for p in players}
    my_lineup = [lineup_entry(p, wk, byes_by_team) for p in wplayers]
    # Free-agent QBs that can become importance jobs (review of M4, B1 and S3; job_ok below).
    # B1: a QB the board's lineup starts whom our model can't value (no rest of season, no matrix
    # value: model._keep_qbs keeps Sleeper's starter) is not an empty QB spot, though the simulation
    # would read him as 0. While one starts, no free-agent QB is a target: a valued free agent is
    # never measured against 0 (as _keep_qbs: an unvalued starter keeps his place). A roster with
    # no QB at all is a real empty spot and keeps its targets.
    qb_blind = any(p["pos"] == "QB" and p["id"] in lineup_ids and not (p.get("ros") or {}).get("value")
                   and not p.get("matrix") for p in players)
    qb_slots = [s for s in slots if "QB" in LU.eligible(s)]
    # My starting QB in doubt and still to play (doubt_plays' own test: model.player_in_doubt, not
    # kicked off, not on bye; review S4, 11 Dec 2026): his bench cover is a starter (R5 below).
    import model as _md
    my_qb_doubt = any(p["pos"] == "QB" and p["id"] in lineup_ids and p["id"] not in played_ids
                      and not p.get("bye") and _md.player_in_doubt(p) for p in players)


    def job_ok(pos, this_week, add, first) -> bool:
        """A cheap pre-screen before a free agent takes a place among the importance jobs (and the
        QUICK_ROWS/IMPORTANCE_ROWS cut, the rows shown, plan_top), any position. It never drops a row
        plays_for_me would list: his points come only from a week he'd be in my best lineup, so he
        passes when (this week) DropCost's this-week lineup gains with him in it (a starter of mine in
        doubt counts as playing, doubt_plays: covering him is no waiver need) (a QB also when within
        doubt counts as playing, doubt_plays: covering him is no waiver need), or when (a later week)
        DropCost's lineup gains anything with him in it, before any drop (start_week_gain's lineup,
        which a drop can only lower). A QB (owner, 12 Dec 2026) only in the weeks qb_margin_weeks
        allows: none, no job; this week allowed (a hole, or my starter beaten by QB_BEAT_MARGIN+), a
        job; a later week, as start_week_gain counts it (those weeks only). So it never drops a QB the
        listing rule would list. B1: no QB while an unvalued QB starts for me. With a QB slot shared
        with other positions (superflex) a QB is always screened in."""
        if pos == "QB":
            if qb_blind:
                return False
            if any(s_ != "QB" for s_ in qb_slots):
                return True
            ok = qb_margin_weeks(dcost, add, first)
            if not ok:
                return False
            if first <= wk and wk in ok and this_week is not None:
                return True
        elif first <= wk:
            if this_week is not None and dcost._best(wk, None, (pos, {wk: this_week}))[0] - dcost.base[wk] > 0:
                return True
        return any(v > 0 for v in start_week_gain(dcost, None, add, first).values())
    # This week is valued by the board's own planner on the roster after the move (WeekMoves, rule 8),
    # on doubt_plays' roster: a pickup counts this week only when he starts (a bye, a certain
    # absence, a starter beaten), never as a starter's auto-sub (owner, 11 Dec 2026).
    plan_ = getattr(inp, "week_plan", None)
    moves = WeekMoves(plan_, wplayers) if plan_ is not None else None
    p_po = my_playoff_prob(ctx, inp)
    # The one set of week weights (bid_value.week_weights: Weeks 15-17 at 1.5x my playoff chance):
    # a row's points, its dollars a point and its "/wk" all read them (review B1, one method).
    wts = bid_value.week_weights(wk, p_po)
    # Playoff weeks that decide no goal (weight 0 from the brackets): a gain then keeps no move.
    dead_wks = {w for w, v in wts.items() if v <= 0} if isinstance(p_po, dict) else set()
    # Playoff weeks (the brackets' shares): every rest of season, switch and drop reads the weeks
    # that count (goal_avg, DropCost playoff=True), this week first (owner, 16 Dec 2026).
    goal_weeks = playoff_goal_weeks(p_po)

    def weighted(g: dict) -> float:
        return sum(wts.get(w, 0.0) * v for w, v in wk_items(g))

    def span(first: int, last: int = LAST_REG_WEEK) -> float:
        return sum(v for w, v in wts.items() if first <= w <= last)
    pos_market = {pos: kdef_market(tx, pos, sps) for pos in TARGET_POS + ("K", "DEF")}
    imp_errors = []
    # Replacement level: what's still on waivers in a later week (the REPL_RANK-th best
    # free agent's rest of season at the position). Depth is worth only what it adds over him.
    repl_levels = {}
    for pos in TARGET_POS:
        # if he plays, as every week the simulation is fed (sim_weeks); someone is always on waivers
        vals = sorted((t[3].get("value_if_plays", t[3]["value"]) for t in targets if t[2]["pos"] == pos and not t[6]), reverse=True)
        if vals:
            repl_levels[pos] = vals[min(repl_rank(pos), len(vals)) - 1]
    # The QB level goes only to the simulation of a row with a QB add or a QB drop (as K/DEF rows get
    # theirs: repl_pos), so the other rows' importance and board.waivers.bid_value read what they did.
    repl_qb = dict(repl_levels)
    repl_levels.pop("QB", None)

    def importance_for(pid, pos, this_week, weekly, drop_id, sp, market, weeks=None, repl=None, sims=None,
                       start_gain=None):
        """sims: simulated lineups a later week (bid_value.N_SIMS when left out). A claim that only
        counts this week needs none: this week is today's projections, never simulated, so 0 gives
        the same block without drawing 300 weeks for every player first."""
        if sims is None:
            sims = 0 if weeks is not None and all(w <= wk for w in weeks) else bid_value.N_SIMS
        hold = False
        if pos == "QB" and this_week is not None and (weeks is None or wk in weeks):
            # Owner, 12 Dec 2026: a QB's this week counts only when it is a hole of my starter's or he
            # beats him by QB_BEAT_MARGIN+ (qb_margin_weeks); else he counts 0 this week (no planner).
            ok = qb_margin_weeks(dcost, (pos, {wk: this_week}), wk)
            if ok is not None and wk not in ok:
                this_week, hold = None, True
        f_ = weeks[0] if weeks else wk
        try:
            kf = keeper_facts(kc, pid, sp) if pos in SKILL + ("QB",) else None
            fut = (kf or {}).get("gain") or 0.0
            sig = future_signal(sp, weekly, wk)
            trend = inp.signals.get("trending", {}).get(pid) or 0
            planned = None
            if moves is not None and not hold and (weeks is None or wk in weeks):
                def planned(cand, drop):
                    try:
                        return moves.move(pickup_player(ctx, inp, pid, pos, this_week, sp, wk), drop)
                    except Exception as e:  # noqa: BLE001  (the covers stand in for this row)
                        imp_errors.append(f"planner: {type(e).__name__}: {e}")
                        return None
            q = bid_value.importance(
                my_lineup, cand_entry(pid, pos, this_week, weekly, wk), drop_id, slots, wk, my_left, market,
                playoff_prob=p_po, weeks=weeks, future_pts=fut, future_signal=sig, future_note=keeper_mark(kf),
                hot=trend >= bid_value.HOT_ADDS,
                contested=((pos_market.get(pos) or {}).get("contested") or {}).get("p75"), names=names_by_id,
                replacement=repl or repl_levels, sims=sims, this_week=planned,
                start_gain=start_gain)
            # The row's "/wk" (owner, 12 Dec 2026: the listing bar): its points over the weighted weeks
            # from his first, the one week_weights scale; plays_for_me and the row's gain read it.
            q["gain_wk"] = q["pts_over_lineup"] / span(f_) if span(f_) else 0.0
            return q
        except Exception as e:  # noqa: BLE001  (a row without importance keeps its market bid)
            imp_errors.append(f"{type(e).__name__}: {e}")
            return None

    def from_week(r: dict, first: int) -> float:
        """Rest of season counted from `first` (a spare K/DEF: what he adds over the kept one).
        In the playoff weeks the weeks that count (goal_avg on wts, the brackets' goal weights):
        a later week only by the chance my game then decides a goal (owner, 16 Dec 2026)."""
        wkly = r.get("weekly_over_kept") or r.get("weekly")
        if goal_weeks and wkly:
            return goal_avg(wkly, max(first, wk), wts)
        if first <= wk or not wkly:
            return r["value"]
        later = {w: v for w, v in wk_items(wkly) if w >= first}
        return ctx.ros(later)["value"] if later else r["value"]

    _kdef_pools = {}

    def kdef_pool(pos: str):
        """Mine and every K/DEF free agent, valued once a build (kdef_ros_live, then priced_ros): the
        K/DEF cards (kdef_block) and DropCost's K/DEF floor read the same rows.
        (mine_all, mine_p, mine_ros, locked, cands)."""
        if pos in _kdef_pools:
            return _kdef_pools[pos]
        # With two rostered (a spare, spare_kdef), "mine" is the one I'd keep: the better
        # rest of season; this week compares with the better of them this week.
        # wplayers: my K/DEF in doubt counts as playing this week (doubt_plays), so no stream covers him.
        mine_all = [p for p in wplayers if p["pos"] == pos and not p.get("on_ir")]
        mine_p = max(mine_all, key=lambda p: ((p.get("ros") or {}).get("value") or 0.0), default=None)

        def model_ros(pid: str, sp: dict, team: str | None) -> dict | None:
            """Our K/DEF model's weeks from this week, before the board's steps (kdef_ros_live)."""
            if not team:
                return None
            return km.ros(pid, sp, team, wk) if pos == "K" else dm.ros(team, wk)

        # Mine and every free agent through the same steps (kdef_ros_live), so a switch compares
        # like for like; the board's own number stands if the K/DEF model has no weeks for mine.
        mine_ros = None
        if mine_p:
            base = model_ros(mine_p["id"], sps.get(mine_p["id"], {}), mine_p.get("team"))
            # Mine is his card (model.build_board: kdef_ros_live, then priced_ros with his injury);
            # only a card without weeks is rebuilt here, through the same priced_ros.
            mine_ros = mine_p.get("ros")
            if base and not (mine_ros or {}).get("weekly"):
                msp = sps.get(mine_p["id"], {})
                mine_ros = priced_ros(ctx, ret, mine_p["id"], {**msp, "position": pos},
                                      kdef_ros_live(ctx, mine_p["id"], base["weekly"], wk), wk, *injury_of(ctx, inp, msp))
        # A stream only helps while my K/DEF slot is open this week: once my starting K/DEF's
        # game has kicked off, Sleeper has locked the slot and nobody streams into it.
        locked = any(kicked_off(ctx, p.get("team"), wk, now) for p in mine_all if p["id"] in starters)
        cands = []
        # Only kickers who are their team's kicker: kicked in the last 3 weeks (a ruled-out one too: his
        # card prices the absence), or kdef.team_kickers counts him (Sleeper's depth chart lists him
        # first, or a newly signed one whose team has no other sound kicker; owner, 15 Dec 2026: "If
        # they switch kickers, it's done").
        import kdef
        team_k = kdef.team_kickers(sps, wk, kdef.kick_weeks(ctx.cur), km._gsis) if pos == "K" else {}
        for pid, sp in sps.items():
            if (sp.get("position") != pos) or pid in owned or not sp.get("team"):
                continue
            if pos == "K" and sp.get("status") != "Active":
                continue
            team = nflverse_team(sp.get("team") if pos == "K" else pid)
            if pos == "K":
                gsis = km._gsis(sp)
                recent = gsis and any(w_ >= wk - kdef.DK.get("kdef.RECENT_WEEKS", kdef.RECENT_WEEKS) for w_ in ctx.cur.rows.get(gsis, {}))
                if not recent and str(pid) not in team_k:
                    continue
                this = km.project(pid, sp, team, wk)
            else:
                this = dm.project(team, wk)
            # A free agent as any card: the absence rule by his injury, else delivered (priced_ros).
            ros = priced_ros(ctx, ret, pid, {**sp, "position": pos},
                             kdef_ros_live(ctx, pid, model_ros(pid, sp, team)["weekly"], wk), wk, *injury_of(ctx, inp, sp))
            m = getattr(ctx, "matrix_values", {}).get(pid)
            if m and this is not None:
                this = m["value"]
            # A claim only helps this week if it lands before his game kicks off (rule 8, as for
            # RB/WR/TE), and only while my slot is open: otherwise he's no stream, and a switch is
            # valued from next week, mine too.
            avail = availability(ctx, team, pid, tx, tm, now)
            first = wk if not locked and helps_this_week(ctx, team, wk, avail, tm, now) else wk + 1
            if first > wk:
                this = None
            has_weeks = first <= LAST_REG_WEEK  # no week left he could play for me: worth nothing either way
            # The matchup of the first week he counts from (audit D1): a row valued from next week
            # names next week's opponent, not the played game.
            game = ctx.cur.games.get((team, first)) or {}
            cands.append({"player_id": pid, "name": player_name(pid, sp), "team": team,
                          "this_week": this and round(this, 1), "ros": from_week(ros, first) if has_weeks else 0.0,
                          "ros_from_week": first,
                          "my_ros": from_week(mine_ros, first) if (mine_ros and has_weeks) else 0.0,
                          "sleeper_pts": None if not (m and m.get("sleeper") is not None) else round(m["sleeper"], 1),
                          "playoff_avg": ros["playoff_avg"], "bye": ros["byes"][0] if ros["byes"] else None,
                          "opp": game.get("opp"), "home": game.get("home"),   # home: the page writes "@ TEN" away
                          "opp_week": first,                                  # the week opp/home/def_card are for
                          "availability": avail, "_weekly": sim_weeks(ros), "_ros_weekly": ros.get("weekly") or {},
                          # replacement level for the simulation: if he plays (someone is always on waivers)
                          "_ros_if": from_week({**ros, "weekly": sim_weeks(ros), "value": ros.get("value_if_plays", ros["value"])}, first)
                          if has_weeks else 0.0})
        _kdef_pools[pos] = (mine_all, mine_p, mine_ros, locked, cands)
        return _kdef_pools[pos]

    # The same free agent on the cards' own basis (delivered, as my players' weeks are), week by
    # week: DropCost's floor (weekly_floors). K and DEF from their free agents (kdef_pool), so a
    # spare K who covers a bye no better than a free-agent K is a bench drop too. Drops are ranked
    # on DropCost from here on, and drop_all (the plan's list) in the same order.
    fweeks = range(wk, LAST_REG_WEEK + 1)
    floors = {pos: weekly_floors([t[3].get("weekly") or {} for t in targets if t[2]["pos"] == pos and not t[6]], fweeks, pos)
              for pos in TARGET_POS}
    for pos in ("K", "DEF"):
        floors[pos] = weekly_floors([c["_ros_weekly"] for c in kdef_pool(pos)[4]], fweeks, pos)
    try:     # derivation logging (ledger only): this and next week's floor, and the best free agents
        floor_log = floor_table(targets, floors, wk)
    except Exception:  # noqa: BLE001  (logging never costs the board)
        floor_log = {}
    # This week counts for a pickup who plays this week (DropCost now=True): lineup_entry's week
    # (our mean x his chance of playing, 0 on a bye or ruled out), never a player already kicked off.
    this_vals = {p["id"]: lineup_entry(p, wk, {})["weekly"].get(wk) for p in wplayers}
    locked_ids = {p["id"] for p in players if kicked_off(ctx, p.get("team"), wk, now)}
    # Block moves (scripts/block_value.py; owner, 17 Dec 2026): what each of my drops hands this week's
    # opponent, on this week's weight; every drop DropCost ranks or prices adds it. Fails softly to none.
    blk, block_of = None, {}
    try:
        import block_value as BV
        blk = BV.from_inputs(ctx, inp, slots, tm, now, wts.get(wk, 0.0), isinstance(p_po, dict))
        if blk is not None:
            block_of = {p["id"]: blk.value(p["id"]) for p in drops + qb_drops}
    except Exception as e:  # noqa: BLE001
        inp.warnings.append(f"Block values unavailable ({type(e).__name__}: {e})")
    dcost = DropCost(slots, priced, wk, floors, this_vals, locked_ids,
                     {p["id"]: keeper_loss(kc, p["id"]) for p in drops + qb_drops}, wts, playoff=goal_weeks,
                     block=block_of)
    drops.sort(key=lambda p: dcost.key({**p, "starter": p["id"] in lineup_ids}))
    rank_ = {p["id"]: i for i, p in enumerate(drops)}
    drops_any = [p for p in drops if qb_spare(p)]      # a non-QB add's drops (R3), DropCost's order
    drop_all.sort(key=lambda d: rank_[d["player_id"]])
    # R5 (review S2): a QB of mine starts this week when DropCost's this-week lineup has him, or my
    # starting QB is in doubt and he is the cover (the best of my other QBs this week): a one-week
    # K/DEF stream never drops him (bench_drop reads "starter").
    cover_qb = max((p for p in players if p["pos"] == "QB" and p["id"] not in lineup_ids and not p.get("on_ir")),
                   key=lambda p: this_vals.get(p["id"]) or 0.0, default=None) if my_qb_doubt else None
    for d in drop_all:
        if d["pos"] == "QB" and (d["player_id"] in dcost.lineups.get(wk, set())
                                 or (cover_qb is not None and d["player_id"] == cover_qb["id"])):
            d["starter"] = True

    def drop_worth(p: dict, first: int, pos: str) -> float:
        """A drop's worth a week, from `first`, against a pickup at `pos`: his rest of season, as
        rule 8 ranks RB/WR/TE (and a QB against a QB). A QB of mine against an RB/WR/TE/K/DEF add is
        worth what DropCost's lineup loses without him (his weeks over the waiver QB, + keeper value)
        a weighted week, the drop list's cost_wk: a spare QB's rest of season is points I never start."""
        if p["pos"] != "QB" or pos == "QB":
            return from_week(p["ros"], first)
        now_ = first <= wk
        n = sum(wts.get(w, 0.0) for w in range(wk if now_ else wk + 1, LAST_REG_WEEK + 1))
        return (dcost.loss(p["id"], None, now_) + dcost.kl(p) + dcost.bl(p)) / n if n else 0.0

    rows, demoted = [], []
    second, second_jobs, jobs = [], [], []   # importance comes after the loop, for the rows that can use it
    for pid, sp, prof, ros, this, rnote, stash, m, usage in targets:
        # A claim only helps this week if it lands before his game kicks off (rule 8): when it
        # can't (his game is over, or no run before it), he and the drop are compared from next week.
        avail = availability(ctx, prof["team"], pid, tx, tm, now)
        first = wk if helps_this_week(ctx, prof["team"], wk, avail, tm, now) else wk + 1
        tv = from_week(ros, first)
        # His drop: of my players he may drop (drops for a QB add, drops_any otherwise: R3's QB
        # legality; never a possible keeper or an IR player, never a recent drop, as `drops` holds),
        # the one the best lineup misses least with him in it (DropCost.best_drop, rule 8: "A drop
        # costs what my best lineup loses without him"). No rest-of-season bar against the drop
        # (owner, 11 Dec 2026: "Moves only improve the team if a player plays"): which drop and what
        # the row is worth are DropCost's and the start-week gain's alone, so a bye cover may take a
        # bench player who never plays whatever their rest of season.
        # A pickup who plays this week (first == wk) costs his drop this week too (DropCost now).
        add_w = {**(ros.get("weekly") or {}), **({wk: (this or {}).get("exp_pts") or 0.0} if first == wk else {})}
        drop = dcost.best_drop(drops if prof["pos"] == "QB" else drops_any, (prof["pos"], add_w), now=first == wk)
        # Display only from here: the rest of season over the drop names a second look (usage model
        # over the blend) and a return that cost him his place; it never gates a row.
        ros_gain = tv - drop_worth(drop, first, prof["pos"]) if drop else 0.0
        sg = None
        gain = ros_gain
        if drop is not None:
            # Every row's gain is his start weeks' (owner, 11 Dec 2026: "An add counts only if he
            # plays for me"): the later weeks here (start_week_gain), this week the planner's
            # (importance); the row's gain a week is set from importance below.
            sg = start_week_gain(dcost, drop["id"], (prof["pos"], add_w), first)
            gain = weighted(sg) / span(first) if span(first) else 0.0
        d0_w = drop_worth(drops_any[0], wk, prof["pos"]) if drops_any else 0.0
        if (drop is None or ros_gain < MIN_GAIN) and drops_any and not stash and prof["pos"] in SKILL \
                and usage - d0_w >= MIN_GAIN:
            # Our usage model rates him over the drop; the blended model doesn't.
            # Shown with both numbers so the call is visible (e.g. a back who just
            # returned from injury as the lead back: the blend under-rates returners).
            g = prof["role"]["games"]
            back = next((i for i, x in enumerate(g) if not x["played"]), None) == 1 and any(x["played"] for x in g[2:])
            second.append({"player_id": pid, "name": player_name(pid, sp), "pos": prof["pos"], "team": prof["team"],
                           "usage_ros": round(usage, 1), "blended_ros": round(ros["value"], 1),
                           "this_week": this and round(this["exp_pts"], 1),
                           "sleeper_pts": None if not (m and m.get("sleeper") is not None) else round(m["sleeper"], 1),
                           "carry_share": round(prof["role"]["carry_share"], 2), "share_l4": round(prof["role"]["share_l4"], 3),
                           "drop": drops_any[0]["name"], "usage_gain": round(usage - d0_w, 1),
                           "returned": bool(back), "trending_adds": inp.signals.get("trending", {}).get(pid),
                           "availability": availability(ctx, prof["team"], pid, tx, tm, now),
                           "bid": bids.suggest(prof["pos"], volume_value(ctx, ctx.cur, sp, prof["pos"], wk),
                                               usage - d0_w, my_left, avg_left_now, lefts),
                           "note": ("Back from injury. " if back else "")      # no Sleeper number (page rule)
                                   + f"Usage model {usage:.1f}/wk · blended {ros['value']:.1f}/wk."})
            use_w = {**(usage_ros[pid].get("weekly") or {}),
                     **({wk: (this or {}).get("exp_pts") or 0.0} if first == wk else {})}
            second_jobs.append((second[-1], pid, sp, prof, ros, this, first, use_w))
        if drop is None or ros_gain < MIN_GAIN:
            # Would he have been a target if nobody came back? Say why he isn't.
            # (returns.py's curve only: the status curve's discount is not a return to name)
            before = ros.get("before_delivered", ros.get("before_returns")) \
                if (ros.get("absence_rule") or {}).get("source") != "status_curve" else None   # the drop's basis
            d0 = next((p for p in drops if before is not None and drop_worth(p, wk, prof["pos"]) < before), None)
            if rnote and d0 and before - drop_worth(d0, wk, prof["pos"]) >= MIN_GAIN:
                demoted.append({"player_id": pid, "name": player_name(pid, sp), "pos": prof["pos"],
                                "team": prof["team"], "ros": ros["value"], "ros_before_returns": before,
                                "drop": d0["name"], "note": rnote})
        if drop is None:
            continue
        team = prof["team"]
        bye = ros["byes"][0] if ros["byes"] else None
        notes = []
        if rnote:
            notes.append(rnote)
        if stash:
            notes.append("Stash: he can go on IR while he's out" if AV.ir_slot_ok(sp.get("injury_status"), settings)
                         else "Stash: a bench spot while he's out")
        if bye and clash_weeks.get(bye):
            notes.append(f"Week {bye} bye adds to {', '.join(clash_weeks[bye])}")
        if first > wk:
            notes.append(f"Can't play for you in Week {wk} (his game is before a claim can land): "
                         f"compared from Week {first}")
        if drop["id"] in starters:
            fixed = [b for b in drop["ros"]["byes"] if len(clash_weeks.get(b, [])) >= 2]
            if fixed:
                notes.append(f"Dropping {drop['name']} clears the Week {fixed[0]} bye clash")
        if not job_ok(prof["pos"], this and this["exp_pts"], (prof["pos"], add_w), first):
            continue     # no row: he can't start or cover for me in any week (job_ok)
        po = [(w_, ctx.cur.games.get((team, w_))) for w_ in PLAYOFF_WEEKS]
        value_now = volume_value(ctx, ctx.cur, sp, prof["pos"], wk) if prof["pos"] in SKILL else 0.0
        rows.append({
            "player_id": pid, "name": player_name(pid, sp), "pos": prof["pos"], "team": team,
            "injury": sp.get("injury_status"),
            "share_l4": round(prof["role"]["share_l4"], 3) if prof["role"] else None,
            "this_week": this and round(this["exp_pts"], 1),
            "this_week_healthy": (this or {}).get("healthy"),
            # His chance to play this week (the matrix's p_play, the one this_week uses): the page's
            # asterisk in words, "* 72% to play; 8.4 is his healthy number" (astWords).
            "this_week_p_play": None if (this or {}).get("p_play") is None else round(this["p_play"], 3),
            # Display only: in doubt this week by the shared rule (status.in_doubt), as the lineup's rows.
            "in_doubt": AV.in_doubt(sp.get("injury_status"), (this or {}).get("p_play"), pos=prof["pos"]),
            # His game this week has kicked off (gameclock): the page shows no This week number or
            # in-doubt words for him (week timing, the Best adds twin of D5-D7).
            "this_week_played": kicked_off(ctx, team, wk, now),
            "sleeper_pts": None if not (m and m.get("sleeper") is not None) else round(m["sleeper"], 1),
            "ros": round(tv, 2), "ros_from_week": first, "playoff_avg": ros["playoff_avg"], "bye": bye,
            "ros_before_returns": ros.get("before_returns"), "stash": stash,
            "playoff_opps": [{"week": w_, "opp": None if g is None else (g["opp"] if g["home"] else "@" + g["opp"])}
                             for w_, g in po],
            "drop": {"player_id": drop["id"], "name": drop["name"], "ros": round(from_week(drop["ros"], first), 2)},
            "gain": round(gain, 1), "notes": notes,
            "availability": avail,
            "bid": bids.suggest(prof["pos"], value_now, gain, my_left, avg_left_now, lefts),
            "trending_adds": inp.signals.get("trending", {}).get(pid),
            "replacement": replacement(ctx, inp.season, wk, sp, prof["pos"]),
            "news_url": f"https://news.google.com/search?q={player_name(pid, sp).replace(' ', '+')}+NFL",
        })
        jobs.append((rows[-1], dict(
            pid=pid, pos=prof["pos"], this_week=this and this["exp_pts"], weekly=sim_weeks(ros), drop_id=drop["id"],
            sp=sp, market=market_of(rows[-1]["bid"]),
            weeks=None if first <= wk else list(range(first, LAST_REG_WEEK + 1)),
            # A QB add or a QB drop is simulated with the waiver QB on hand (repl_qb), as DropCost
            # floors the QB spot: a spare QB dropped for a receiver costs only his cover over him.
            **({"repl": repl_qb} if "QB" in (prof["pos"], drop["pos"]) else {}),
            start_gain=sg)))
    # Importance simulates my lineup 300 times for every week left: about 0.09 s a row. How many
    # rows there are follows my cheapest drop (an Out player on his return curve, a reserve-list
    # player on the bench at 0: nearly every free agent beats him), so the cost is bounded here (code review
    # 30 Nov 2026: 92 rows where 30 were, the owner's board 6 s slower, and the same on every
    # other team's board with such a player). A longer list is cut down in two steps, each row
    # keeping the last block it got, marked quick: True, unless it goes on to the next:
    #   over QUICK_ROWS       today's projections alone (sims=0, almost free) keep the best
    #                         QUICK_ROWS: everyone who would start as things stand, then by gain
    #   over IMPORTANCE_ROWS  a short simulation (QUICK_SIMS draws, a sixth of the cost) keeps the
    #                         best IMPORTANCE_ROWS, who get the full one
    # How far down a ranking a row of the full top ten can sit sets the numbers. On the short
    # simulation: 18th on the owner's Week 12 lineup with 58 rows (22nd on 30 draws), 16th at
    # worst on 12 synthetic leagues of 90 rows. At today's projections: 24th on those leagues
    # (a bench player is worth 0 until someone is hurt, which is what the ranking is about).
    imps, args, best = {}, {r["player_id"]: a for r, a in jobs}, list(jobs)

    def kept(r: dict) -> bool:
        """R4 (review B3, S1): the listing rule (plays_for_me, every position) on the row's latest
        block, applied in the cut and before the rows shown and plan_top are chosen, so a row that
        won't be listed (start-week points under MIN_GAIN, whatever its drop) takes no place."""
        return plays_for_me({"importance": imps.get(r["player_id"])})

    def rank(r: dict) -> tuple:
        """Rows that play for me first, then most valuable to my lineup ($), then the start-week
        points the $ come from: one quantity, never a mixed "gain" column."""
        i = imps.get(r["player_id"]) or {}
        return not kept(r), -(i.get("value_dollars") or 0.0), -(i.get("pts_over_lineup") or 0.0)

    for keep, sims in ((QUICK_ROWS, 0), (IMPORTANCE_ROWS, QUICK_SIMS)):
        if len(best) <= keep:
            continue
        for r, a in best:
            q = importance_for(**a, sims=sims)
            imps[r["player_id"]] = q and {**q, "quick": True}
        best = sorted(best, key=lambda j: rank(j[0]))[:keep]
    for r, a in best:
        imps[r["player_id"]] = importance_for(**a)

    # What the page acts on always has the full simulation: a quick row that ranks among the
    # TARGET_ROWS shown, or that would be the plan's claim (build_plan: the first row plan_target
    # passes), gets it and the order is taken again, for at most IMPORTANCE_ROWS more rows.
    spare = IMPORTANCE_ROWS
    while spare > 0:
        order = sorted((r for r in rows if kept(r)), key=rank)
        top = plan_top(order, lambda r: imps.get(r["player_id"]))
        # the rows Best adds will show: LIST_BAR+ a week, or the plan's claim (on_list)
        view = [r for r in order if r is top or row_gain(imps.get(r["player_id"])) >= LIST_BAR][:TARGET_ROWS]
        used = [r for r in view + ([top] if top and top not in view else [])
                if (imps.get(r["player_id"]) or {}).get("quick")]
        if not used:
            break
        for r in used[:spare]:
            imps[r["player_id"]] = importance_for(**args[r["player_id"]])
            spare -= 1
    for r in rows:
        if imps.get(r["player_id"]):
            apply_importance(r, imps[r["player_id"]])
            # Every row reads the same start-week gain as its bid and the plan: pts_over_lineup (this
            # week's planner gain + the later start weeks, at wts) over the weighted weeks from his
            # first (R2: the same weights). R6: gain_week is this week's planner gain, gain_ros the
            # later weeks' a weighted week, so a this-week-only move reads as one (stakes.prune_plan).
            f_ = args[r["player_id"]]["weeks"][0] if args[r["player_id"]].get("weeks") else wk
            ws = {x["week"]: x["gain"] for x in r["importance"]["weeks"]}
            later = {w: g for w, g in ws.items() if w > wk}
            r["gain"] = round(r["importance"]["gain_wk"], 2)
            r["gain_week"] = round(ws[wk], 1) if wk in ws else None
            r["gain_ros"] = round(weighted(later) / span(max(f_, wk + 1)), 2) if span(max(f_, wk + 1)) else 0.0
            r["this_week_only"] = not stakes_mod().future_value(r, wk, dead_wks)   # stakes' one test (review N4)
    # A row (any position) is a target only when the weeks he'd play for me add MIN_GAIN+ lineup
    # points (plays_for_me): a player who'd only sit as injury depth is not listed.
    # Stand-out stash (owner, 23 Dec 2026): read off every row's importance before the listing cut, so a
    # one-week cover whose average falls under MIN_GAIN still shows. Display, and the plan's skill step
    # only when no add beats it (build_plan). A failure costs only the block.
    stash_rows, stash_full = [], {}
    final, last_wk = wk >= last_week(inp), last_week(inp)     # no fantasy week after this one (owner, 1 Jan 2027)
    mine_ = []
    try:
        mine_ = [{"id": p["id"], "name": p["name"], "pos": p["pos"], "slot": p.get("slot"),
                  "byes": (p.get("ros") or {}).get("byes") or [], "starter": p["id"] in lineup_ids} for p in players]
        stash_rows = stash_next([r for r in rows if r.get("importance")], wk, wts, mine_, dcost.val, last_week(inp),
                                kept_ids)
        stash_full = {q["id"]: next(r for r in rows if r["player_id"] == q["id"]) for q in stash_rows}
        for q in stash_rows:
            q["text"] = stash_text(q)
    except Exception as e:  # noqa: BLE001
        inp.warnings.append(f"Stash for next week unavailable ({type(e).__name__}: {e})")
    rows = [r for r in rows if plays_for_me(r)]
    rows.sort(key=rank)
    listed = {r["player_id"] for r in rows}
    demoted = [d for d in demoted if d["player_id"] not in listed]   # a listed row was not demoted
    # Second look: the same listing gate as every row (owner, 11 Dec 2026: an add counts only if he
    # plays for me). On our usage model's weeks (the reason he's here), his start weeks over
    # drops_any[0] (start_week_gain, this week the planner's) must add MIN_GAIN+ (plays_for_me);
    # no simulated injury depth. Only the rows that pass, best SECOND_LOOK, are shown.
    passed = []
    for sl, pid, sp, prof, ros, this, first, use_w in (second_jobs if SECOND_LOOK > 0 else []):
        d_id = drops_any[0]["id"]
        sg_u = start_week_gain(dcost, d_id, (prof["pos"], use_w), first)
        iu = importance_for(pid, prof["pos"], use_w.get(wk) if first <= wk else None, sim_weeks(usage_ros[pid]),
                            d_id, sp, market_of(sl["bid"]),
                            weeks=None if first <= wk else list(range(first, LAST_REG_WEEK + 1)), start_gain=sg_u)
        if not plays_for_me({"importance": iu}):
            continue
        sl["importance_usage"] = {k: iu[k] for k in ("class", "start_weeks", "pts_over_lineup", "gain_wk",
                                                     "value_dollars", "suggested", "verdict")}
        passed.append((sl, pid, sp, prof, ros, this, first))
    second = sorted([x[0] for x in passed], key=lambda r: -r["usage_gain"])[:SECOND_LOOK]
    shown = {id(sl) for sl in second}
    for sl, pid, sp, prof, ros, this, first in passed:
        if id(sl) not in shown:
            continue
        add_w = {**(ros.get("weekly") or {}), **({wk: (this or {}).get("exp_pts") or 0.0} if first == wk else {})}
        imp = importance_for(pid, prof["pos"], this and this["exp_pts"], sim_weeks(ros), drops_any[0]["id"], sp,
                             market_of(sl["bid"]),
                             start_gain=start_week_gain(dcost, drops_any[0]["id"], (prof["pos"], add_w), first))
        if imp:
            apply_importance(sl, imp)

    # ---- K and DEF: weekly stream and rest-of-season pivot ---------------------
    def kdef_block(pos: str) -> dict:
        mine_all, mine_p, mine_ros, locked, cands = kdef_pool(pos)
        my_this = max(((p.get("exp_pts") or 0.0) for p in mine_all), default=0.0)
        my_ros = (mine_ros or {}).get("value") or 0.0
        stream = sorted([c for c in cands if c["this_week"] is not None], key=lambda c: -c["this_week"])[:5]
        # Switches rank by what they add over mine from the first week they can play for me.
        pivot = sorted(cands, key=lambda c: -(c["ros"] - c["my_ros"]))[:5]
        # Mine's game this week: a switch who can't play this week waits until it's over (switch_run).
        my_ko = ((ctx.cur.games.get((mine_p.get("team"), wk)) or {}).get("kickoff")
                 if mine_p and mine_p.get("team") else None)
        out = {"mine": mine_p and {"id": mine_p["id"], "name": mine_p["name"], "this_week": my_this, "ros": my_ros,
                                   "playoff_avg": (mine_ros or {}).get("playoff_avg"),
                                   "bye": mine_p["bye"], "locked": locked,
                                   **counting_from(ctx, mine_p.get("team"), wk, now, (mine_ros or {}).get("weekly")),
                                   "game_utc": iso(my_ko) if my_ko else None,
                                   "game_over_utc": iso(my_ko + GAME_LENGTH) if my_ko else None},
               "stream": stream, "pivot": pivot, "advice": [], **({"goal_weeks": True} if goal_weeks else {}),
               # No game that counts this week (a playoff bye, a place game): a switch has no "now".
               **({"no_game_now": True} if wk in dead_wks else {}), **({"final_week": True} if final else {})}
        if stream and stream[0]["this_week"] - my_this >= stream_gain():
            c = stream[0]
            out["advice"].append({"kind": "stream", "player_id": c["player_id"],
                                  "text": f"Stream {c['name']}: {c['this_week']} vs {my_this:.1f} for yours"
                                          + (" (yours is on bye)" if mine_p and mine_p["bye"] else "")})
        if pivot and pivot[0]["ros"] - pivot[0]["my_ros"] >= PIVOT_GAIN:
            c = pivot[0]
            frm = f" from Week {c['ros_from_week']}" if c["ros_from_week"] > wk else ""
            out["advice"].append({"kind": "pivot", "player_id": c["player_id"],
                                  "text": f"Switch to {c['name']}: {c['this_week'] or 0:.1f} vs {my_this:.1f} this week"
                                          if final else
                                          f"Switch to {c['name']}: {c['ros']:.1f} vs {c['my_ros']:.1f} a week "
                                          + ("in the games that count" if goal_weeks else "rest of season") + frm})
        if not out["advice"]:
            out["advice"].append({"kind": "hold", "text": f"Keep {mine_p['name'] if mine_p else 'yours'}: "
                                                          f"no free agent is clearly better"})
        rec = stream_record(pos)
        if rec and final:   # the final week's words never say "/wk" (owner, 1 Jan 2027: no weeks after this one)
            rec = {**rec, "text": rec["text"].replace("/wk)", " a stream)")}
        if rec:
            out["stream_record"] = rec  # shown on the Defense card; a weak season is a caution
        for c in stream + pivot:
            c.setdefault("bid", bids.suggest(pos, 0.0, max(c["this_week"] or 0, 0) - my_this,
                                             my_left, avg_left_now, lefts))
        # Importance: a stream is a one-week starter by definition (this week only, a
        # bench spot dropped); a switch replaces mine for the rest of the season.
        rv = sorted((c["_ros_if"] for c in cands if c.get("_ros_if")), reverse=True)
        repl_pos = {**repl_levels, **({pos: rv[min(repl_rank(pos), len(rv)) - 1]} if rv else {})}
        for lst, key, weeks, drop_id in ((stream, "importance_stream", [wk], None),
                                         (pivot, "importance_pivot", None, mine_p and mine_p["id"])):
            for c in lst:
                if key in c:
                    continue
                cw = weeks
                if cw is None and c["ros_from_week"] > wk:   # a switch that can't play for me this week
                    cw = list(range(c["ros_from_week"], LAST_REG_WEEK + 1))
                    if not cw:
                        continue
                imp = importance_for(c["player_id"], pos, c["this_week"], c["_weekly"], drop_id,
                                     sps.get(c["player_id"], {}), market_of(c["bid"]), weeks=cw, repl=repl_pos)
                if imp:
                    c[key] = clean_importance(imp)
        if pos == "DEF" and getattr(inp, "matrix", None) is not None:
            try:  # display only (scripts/def_components.py)
                import def_components
                # Each row's card is for the week his numbers count from (opp_week), so a switch valued
                # from next week never carries this week's opposing QB (audit D1).
                rows_ = stream + pivot
                for w_ in sorted({c["opp_week"] for c in rows_ if c["opp_week"] <= LAST_REG_WEEK}):
                    cards = def_components.board_cards(inp.matrix, inp.season, w_,
                                                       [c["team"] for c in rows_ if c["opp_week"] == w_],
                                                       inp.sleeper_players)
                    for c in rows_:
                        if c["opp_week"] == w_ and cards.get(c["team"]):
                            c["def_card"] = cards[c["team"]]
                            c["def_card_week"] = w_
            except Exception as e:  # noqa: BLE001
                inp.warnings.append(f"Defense components on waivers unavailable ({type(e).__name__})")
        for c in cands:
            c.pop("_weekly", None)
            c.pop("_ros_if", None)
            c.pop("_ros_weekly", None)
            best = max((c.get(k) for k in ("importance_stream", "importance_pivot") if c.get(k)),
                       key=lambda x: x["value_dollars"], default=None)
            if best:
                c["importance"] = best
            c["add_reason"] = add_reason({**c, "pos": pos}, final, wk, last_wk)
        return out

    # ---- could spike: free agents whose role just changed (scripts/spikes.py) ----
    spike_rows, mate_rows = [], []
    cands = []
    try:
        import spikes
        qbc = {}
        if getattr(inp, "matrix", None) is not None:
            try:
                import qb_context
                qbc = qb_context.qb_context(inp.matrix, inp.season, wk)
            except Exception:  # noqa: BLE001  (the new-QB sign is optional)
                qbc = {}
        tids = {r["player_id"] for r in rows[:TARGET_ROWS]}
        mate_cache, cands = {}, []
        for pid, sp, prof, ros, this, rnote, stash, m, usage in targets:
            if stash or prof["pos"] not in SKILL:
                continue
            q = qbc.get(prof["team"] or "") or {}
            mates = mates_out(ctx, inp, prof["team"], prof["pos"], wk, pid, mate_cache)
            cands.append(spikes.candidate(pid, player_name(pid, sp), prof, ros, this,
                                          inp.signals.get("trending", {}).get(pid), mates,
                                          q.get("starter") if q.get("new_qb") else None, pid in tids,
                                          availability(ctx, prof["team"], pid, tx, tm, now),
                                          week=wk, kickoff=(ctx.cur.games.get((prof["team"], wk)) or {}).get("kickoff"),
                                          confirmed=(ctx.cur.games.get((prof["team"], wk)) or {}).get("confirmed")))
        spike_rows = spikes.rank(cands, now=now)
    except Exception as e:  # noqa: BLE001  (display only)
        inp.warnings.append(f"Could-spike list unavailable ({type(e).__name__}: {e})")
    # Teammate out (owner, 24 Dec 2026): the rows a key teammate out alone surfaced leave Players to gamble on
    # for their own folded list (spikes.split_mate_out, mate_list). Display only: nothing below reads mate_out.
    try:
        spike_rows, mate_rows = spikes.split_mate_out(spike_rows)
        mate_rows = spikes.mate_list(mate_rows)
    except Exception as e:  # noqa: BLE001  (display only)
        mate_rows = []
        inp.warnings.append(f"Teammate out list unavailable ({type(e).__name__}: {e})")

    # Go for it (scripts/go_for_it.py; owner, 13 Dec 2026): a free agent we'd start, first time this season, with
    # this league's price to win; his Best adds bid may rise to it when he starts for me now. Before the plan
    # (build_plan reads the rows' bids). A failure fails softly: no band, bids as they were.
    go_rows = []
    try:
        go_rows = go_for_it_rows(ctx, inp, cands, rows, my_left,
                              int(settings.get("num_teams") or len(w["rosters"])))
    except Exception as e:  # noqa: BLE001
        inp.warnings.append(f"Go for it list unavailable ({type(e).__name__}: {e})")
    try:
        mark_keepers(kc, rows[:TARGET_ROWS] + second + list(spike_rows or []), sps)
    except Exception as e:  # noqa: BLE001  (display only; the bids above already counted it or failed aloud)
        inp.warnings.append(f"Keeper marks on waiver rows unavailable ({type(e).__name__}: {e})")
    out = {
        "timing": tm,
        "spikes": spike_rows,
        "mate_out": mate_rows,                                   # display only (spikes.mate_list)
        "mate_out_likely": spikes.mate_likely() if mate_rows else None,
        "go_for_it": go_rows,
        "_fa_pool": fa_pool,
        "_fa_gain": {str(r["player_id"]): r.get("gain") for r in rows if r.get("gain") is not None},  # fa_check reads, model pops
        "claim_rates": claim_rates(tx, sps, tm, wk - 1),
        "faab_left": my_left, "budget": budget, "avg_faab_left": round(avg_left_now, 1),
        "league": league,
        "targets": [r for r in rows if on_list(r, (plan_top(rows) or {}).get("player_id"))][:TARGET_ROWS],
        # Targets on the old rest-of-season value that a returning first choice
        # (scripts/returns.py) takes off the list, with the reason.
        "returns_demoted": sorted(demoted, key=lambda r: -r["ros_before_returns"])[:5],
        "drop_candidates": drop_rows,
        "recent_drops": sorted(player_name(pid, sps.get(pid, {})) for pid in dropped),
        "held": held,
        "second_look": second,
        "stash_next": stash_rows,
        "_stash_rows": stash_full,
        "kicker": kdef_block("K"),
        "defense": kdef_block("DEF"),
        "bid_model": {"claims": bids.n, "seasons": sorted({r["season"] for r in bids.rows}),
                      "note": "Winning bids since 2023, as a share of the league's average FAAB left at the time; "
                              "nearest claims by role value at the same position, this season weighted most."},
        "bid_value": value_block(my_left, wk, p_po, repl_levels),
    }
    if imp_errors:
        inp.warnings.append(f"Bid importance unavailable for {len(imp_errors)} players ({imp_errors[0]})")
    try:   # display only: my starters in doubt, one line at the end of Waivers (owner, 11 Dec 2026)
        import model as _model
        def cover(p: dict) -> float:
            """My best sound bench player who fits his spot this week (rule 5's sub: status.sub_sound,
            the planner's could_sub; the board's own sub, slot_value.sub_id, among them): his number."""
            fits = LU.eligible(p["slot"]) if p.get("slot") in slots else (p["pos"],)
            sid = (p.get("slot_value") or {}).get("sub_id")
            bench = [b for b in players if b["id"] not in lineup_ids and b["id"] not in played_ids
                     and not b.get("bye") and not b.get("on_ir") and b["pos"] in fits and (b["id"] == sid or
                     AV.sub_sound((b.get("injury") or {}).get("status"), b.get("p_play"), _model.hurt_pending(b)))]
            return max((_model.known_pts(b, now) for b in bench), default=0.0)
        doubts = [{"name": p["name"], "p_play": _model._chance(p), "kickoff": p.get("kickoff_utc"),
                   "status": (p.get("injury") or {}).get("status"), "cover": cover(p),
                   "fits": LU.eligible(p["slot"]) if p.get("slot") in slots else (p["pos"],)}
                  for p in players if p["id"] in lineup_ids and p["id"] not in played_ids and not p.get("bye")
                  and _model.player_in_doubt(p)
                  and not AV.slight_doubt((p.get("injury") or {}).get("status"), p.get("p_play"), _model.hurt_pending(p),
                                          _model.chance_recalibrated(p), p.get("pos"))]
        fas = [{"id": t[0], "name": player_name(t[0], t[1]), "pos": t[2]["pos"], "exp_pts": (t[4] or {}).get("exp_pts"),
                "kickoff": (ctx.cur.games.get((t[2]["team"], wk)) or {}).get("kickoff")}
               for t in targets if not t[6] and t[0] not in dropped]
        for pos in ("K", "DEF"):
            fas += [{"id": c.get("id") or c.get("player_id"), "name": c["name"], "pos": pos, "exp_pts": c["this_week"],
                     "kickoff": (ctx.cur.games.get((c["team"], wk)) or {}).get("kickoff")}
                    for c in kdef_pool(pos)[4] if c["this_week"] is not None]
        out["questionable_line"] = questionable_line(doubts, fas, now, tm)
        qa = questionable_add(doubts, fas, now, tm) if out["questionable_line"] else None
        # The free agent that line names (fa_check counts him as on my list; review finding, 13 Dec 2026).
        out["questionable_add"] = ({"id": qa[1].get("id"), "name": qa[1]["name"], "for": qa[0]["name"],
                                    "p_play": qa[0].get("p_play")} if qa and qa[1].get("id") else None)
    except Exception as e:  # noqa: BLE001
        inp.warnings.append(f"Questionable line unavailable ({type(e).__name__}: {e})")
    # Each drop's keeper facts and DropCost's numbers (start_weeks, lineup_cost: a stream's cost too).
    ros_by_id = {p["id"]: p["ros"] for p in drops}
    for d in drop_all:
        r_ = ros_by_id.get(d["player_id"]) or {}
        d["keeper_loss"] = dcost.kl(d)
        kf = keepers_mod().option_facts(kc, d["player_id"])
        if kf:
            d["keeper"] = kf
        d["spare"] = bool(r_.get("weekly_over_kept"))
        dcost.mark(d)
    # Drop candidates are ranked on what a claim's drop costs: the points the best lineup loses
    # without him in the weeks after this one (DropCost; this week is the claim-now-or-wait call's),
    # playoff weeks 1.5x, plus keeper value. A player on bye this week who starts after it is no
    # cheaper for the bye (owner, 4 Dec 2026: Warren). The page shows the same number a week.
    out["drop_candidates"] = drop_candidates_by_cost(drop_all, wk, weights=wts, playoff=goal_weeks)
    if floor_log:
        out["derive_floor"] = floor_log       # ledger only (display.STRIP_ANY)
    try:   # display (and one suggestion at most): never costs the plan
        out["keeper_stash"] = keeper_stash(
            ctx, inp, kc, out["drop_candidates"], dcost,
            {t[0]: (t[3].get("weekly") or {}) for t in targets}, dropped, last_waiver_run(ctx, settings, tm))
    except Exception as e:  # noqa: BLE001
        inp.warnings.append(f"Keeper stashes unavailable ({type(e).__name__}: {e})")
    try:   # display only: nothing reads it, nobody's own number moves
        out["good_stashes"] = good_stashes(ctx, inp, owned, int(settings.get("num_teams") or len(w["rosters"])))
    except Exception as e:  # noqa: BLE001
        inp.warnings.append(f"Good stashes unavailable ({type(e).__name__}: {e})")
    # Every waiver needs a reason (owner, 1 Jan 2027; add_reason): read off what each row carries, before the plan
    # so a reason-less row (a gamble) is never its claim. Nothing here changes a number.
    out["final_week"] = final
    mark_blocks(blk, rows)
    qa_ = out.get("questionable_add") or {}
    for r in rows + second:
        if qa_.get("for") and str(r["player_id"]) == str(qa_.get("id")):
            r["auto_sub_for"] = {"name": qa_["for"], "p_play": qa_.get("p_play")}
        r["add_reason"] = add_reason(r, final, wk, last_wk,
                                     lambda w_, x_, r=r: cover_reason(r["pos"], w_, x_, mine_, dcost.val)[2])
    out["gamble"] = [r for r in rows if r["add_reason"]["kind"] == "gamble"][:GAMBLE_MAX]
    try:
        market = {pos: kdef_market(tx, pos, sps) for pos in ("DEF", "K")}
        out["kdef_market"] = market
        out["_week"] = wk
        out["plan"] = build_plan(out, drop_all, rows, market)
        reasons = {str(r["player_id"]): r["add_reason"] for r in rows + second}
        reasons.update({str(q["id"]): q["add_reason"] for q in stash_rows if q.get("add_reason")})
        for k_ in ("kicker", "defense"):
            for c in (out[k_].get("stream") or []) + (out[k_].get("pivot") or []):
                reasons.setdefault(str(c["player_id"]), c.get("add_reason"))
        for st_ in (out["plan"].get("steps") or []) + (out["plan"].get("not_needed") or []):
            got = reasons.get(str((st_.get("add") or {}).get("id")))
            if got:
                st_["add_reason"] = got
    except Exception as e:  # noqa: BLE001  (the plan is a summary; the lists stand without it)
        out["plan"] = {"error": f"{type(e).__name__}: {e}", "steps": []}
    out.pop("_week", None)
    out.pop("_stash_rows", None)
    # Best adds: LIST_BAR+ a week, plus the plan's own claim from rule 8's 0.5 (on_list; owner, 23 Dec 2026)
    out["targets"] = [r for r in rows if on_list(r, plan_claim_id(out.get("plan")))][:TARGET_ROWS]
    try:   # Block moves (scripts/block_value.py; owner, 17 Dec 2026): never costs the plan
        # every row that plays for me (shown or under the list bar) keeps its mark and stays out of the block list
        blk_rows = out["targets"] + [r for r in rows[:TARGET_ROWS] if r not in out["targets"]]
        out["blocks"] = block_claims(ctx, blk, blk_rows, out.get("plan") or {}, drops_any, dcost,
                                     owned, dropped, sps, my_left, wts, wk, float(settings.get("waiver_bid_min") or 0))
        for r in out["blocks"]:
            r["add_reason"] = add_reason({**r, "block_mark": blk.mark(r.get("name"))}, final)
    except Exception as e:  # noqa: BLE001
        inp.warnings.append(f"Block moves unavailable ({type(e).__name__}: {e})")
    try:   # the K/DEF cards' wording: a failure here never costs the plan
        kdef_advice_from_plan(out)
    except Exception as e:  # noqa: BLE001
        inp.warnings.append(f"K/DEF advice not matched to the plan ({type(e).__name__}: {e})")
    return out
