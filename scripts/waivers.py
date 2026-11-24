"""Rule 8: waiver targets, drop candidates, K/DEF streaming and FAAB bids.

Bids are learned from this league's own winning claims since 2023. Each past
bid is turned into a fraction of the league's average remaining FAAB at that
moment, so a late-season $10 and an early-season $40 can be compared.
"""
from __future__ import annotations

import json
import math
import statistics
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from model import (PLAYOFF_WEEKS, SKILL, UNAVAILABLE, Ctx, player_name, recent_team, role,
                   season_share)
from sources import iso, nflverse_team, sast

PT = ZoneInfo("America/Los_Angeles")
MIN_GAIN = 0.5           # projected points a week a pickup must add
STREAM_GAIN = 1.5        # K/DEF: this-week edge worth a stream
PIVOT_GAIN = 0.75        # K/DEF: rest-of-season edge (per week) worth a permanent switch
NEIGHBOURS = 12
STASH_MIN_PLAYOFF = 0.3  # an injured free agent is a stash only if this likely back by Week 15
LINEUP_MIN = {"RB": 1, "WR": 2, "TE": 1}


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
    text = (f"Defense streams have been weak in {seasons[0]}: {round(hit * 100)}% of {cur['streams']} backtested streams "
            f"beat the defense they replaced ({ppw:+.2f} pts per team-week)"
            + (f", against {round(prev['stream_hit_rate'] * 100)}% in {seasons[1]}" if prev else "")
            + ". Only stream on a clear edge." if weak else
            f"Defense streams in {seasons[0]}: {round(hit * 100)}% of {cur['streams']} backtested streams beat the defense "
            f"they replaced ({ppw:+.2f} pts per team-week).")
    return {"season": int(seasons[0]), "streams": cur["streams"], "hit_rate": hit, "points_per_week": ppw,
            "weak": weak, "text": text}


def _ts(ms: int) -> datetime:
    return datetime.fromtimestamp(ms / 1000, timezone.utc)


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
    return {
        "last_run_utc": iso(last_run), "next_run_utc": iso(nxt), "next_run_sast": nxt and sast(nxt),
        "next_main_run_utc": iso(main), "next_main_run_sast": main and sast(main),
        "run_days_pt": [names[d] for d in run_days], "main_day_pt": names[main_day],
        "clear_days": settings.get("waiver_clear_days"),
    }


def availability(ctx: Ctx, team: str | None, pid: str, tx: list[dict], tm: dict, now: datetime) -> dict:
    """Free agent now, or on waivers until the next run: a player locks to
    waivers once his game kicks off, and a dropped player waits a day."""
    last_run = datetime.fromisoformat(tm["last_run_utc"].replace("Z", "+00:00")) if tm["last_run_utc"] else None
    reason = None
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
                      and r["position"] == pos and r["report_status"] in ("Out", "IR")}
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
        return sorted(pool, key=lambda r: -r["_w"])[:NEIGHBOURS]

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
            return {"likely": 0, "suggested": 0, "range": [0, 0], "comparables": [], "outbid_by": 0}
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
    live = {}
    if inp.injury_source == "sleeper":
        for pid, sp in inp.sleeper_players.items():
            if sp.get("position") in SKILL and sp.get("injury_status") and sp.get("team"):
                gsis = ctx.cur.gsis_for(sp)
                if gsis:
                    live[gsis] = {"status": sp.get("injury_status"), "body": sp.get("injury_body_part")}
    return returns.Returns(ctx, params, live)


def returns_adjust(ret, prof: dict, ros: dict, k: float, name: str, wk: int):
    """(adjusted ros, note) when a return applies, else (ros, None)."""
    if ret is None or not prof:
        return ros, None
    import returns
    adj = ret.adjust(prof, k)
    if not adj:
        return ros, None
    note = returns.note(name, adj, prof["pos"], wk)
    out = {"value": adj["value"], "playoff_avg": adj["playoff_avg"], "byes": adj["byes"], "weekly": adj["weekly"],
           "before_returns": ros["value"], "returns_note": note}
    if adj.get("own"):
        p = adj["own"]["p_back"]
        out["p_back"] = {w: round(v, 2) for w, v in p.items()}
    else:
        out["share_factor"] = adj["share_factor"]
    return out, note


# ---------------------------------------------------------------------------
# Build the waivers view
# ---------------------------------------------------------------------------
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

    mine = {p["id"]: p for p in players}
    # Returns: my players' rest of season counts absent first choices coming
    # back (and, for an absent player, his own chance of being back).
    ret = None
    try:
        ret = returns_context(ctx, inp)
    except Exception as e:  # noqa: BLE001
        inp.warnings.append(f"Return timelines unavailable ({type(e).__name__}: {e})")
    if ret is not None:
        for p in players:
            if p["pos"] not in SKILL or not p.get("ros"):
                continue
            prof = ctx.profile(p["id"], sps.get(p["id"], {}))
            m = getattr(ctx, "matrix_values", {}).get(p["id"])
            k = 1.0
            if m:
                from matrix import scale
                k = scale(m["base"], m["healthy"])
            new, note = returns_adjust(ret, prof, p["ros"], k, p["name"], wk)
            if note:
                p["ros"] = new
                p["flags"].append({"code": "returns", "level": "medium", "text": note})
    my_skill = [p for p in players if p["pos"] in SKILL and not p["on_ir"] and p.get("ros")]
    clash_weeks = defaultdict(list)
    for p in players:
        if p["id"] in starters and p.get("ros"):
            for b in p["ros"]["byes"]:
                clash_weeks[b].append(p["name"])

    def can_drop(p: dict) -> bool:
        left = [q for q in my_skill if q["id"] != p["id"] and not q.get("inactive")]
        cnt = defaultdict(int)
        for q in left:
            cnt[q["pos"]] += 1
        return all(cnt[k] >= v for k, v in LINEUP_MIN.items()) and len(left) >= 5

    drops = sorted([p for p in my_skill if can_drop(p)], key=lambda p: p["ros"]["value"])
    drop_rows = [{"player_id": p["id"], "name": p["name"], "pos": p["pos"], "ros": p["ros"]["value"],
                  "this_week": p["exp_pts"], "byes": p["ros"]["byes"],
                  "reason": "; ".join(f["text"] for f in p["flags"] if f["code"] in ("volume_risk", "inactive", "returns"))}
                 for p in drops[:3]]

    # ---- RB/WR/TE targets ----------------------------------------------------
    targets = []
    recent_cut = wk - 3
    for pid, sp in sps.items():
        pos = sp.get("position")
        if pos not in SKILL or pid in owned or not sp.get("team"):
            continue
        injured = sp.get("injury_status") in UNAVAILABLE or sp.get("status") != "Active"
        if injured and (ret is None or sp.get("injury_status") not in UNAVAILABLE):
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
            k = scale(m["base"], m["healthy"])
            this = {**(this or {}), "exp_pts": m["value"]}
        ros = ctx.skill_ros(prof, wk, k)
        ros, rnote = returns_adjust(ret, prof, ros, k, player_name(pid, sp), wk)
        if own:
            if (ros.get("p_back") or {}).get(PLAYOFF_WEEKS[0], 0.0) < STASH_MIN_PLAYOFF:
                continue
            this = {**(this or {}), "exp_pts": (this or {}).get("exp_pts", 0.0) * ros["p_back"].get(wk, 0.0)}
        targets.append((pid, sp, prof, ros, this, rnote, bool(own)))

    rows, demoted = [], []
    for pid, sp, prof, ros, this, rnote, stash in targets:
        drop = next((p for p in drops if p["ros"]["value"] < ros["value"]), None)
        gain = ros["value"] - drop["ros"]["value"] if drop else 0.0
        if drop is None or gain < MIN_GAIN:
            # Would he have been a target if nobody came back? Say why he isn't.
            before = ros.get("before_returns")
            d0 = next((p for p in drops if before is not None and p["ros"]["value"] < before), None)
            if rnote and d0 and before - d0["ros"]["value"] >= MIN_GAIN:
                demoted.append({"player_id": pid, "name": player_name(pid, sp), "pos": prof["pos"],
                                "team": prof["team"], "ros": ros["value"], "ros_before_returns": before,
                                "drop": d0["name"], "note": rnote})
            continue
        team = prof["team"]
        bye = ros["byes"][0] if ros["byes"] else None
        notes = []
        if rnote:
            notes.append(rnote)
        if stash:
            notes.append("Stash: he can go in the IR slot while he's out" if sp.get("injury_status") in ("IR", "PUP")
                         else "Stash: a bench spot while he's out")
        if bye and clash_weeks.get(bye):
            notes.append(f"Week {bye} bye adds to {', '.join(clash_weeks[bye])}")
        if drop["id"] in starters:
            fixed = [b for b in drop["ros"]["byes"] if len(clash_weeks.get(b, [])) >= 2]
            if fixed:
                notes.append(f"Dropping {drop['name']} clears the Week {fixed[0]} bye clash")
        po = [(w_, ctx.cur.games.get((team, w_))) for w_ in PLAYOFF_WEEKS]
        value_now = volume_value(ctx, ctx.cur, sp, prof["pos"], wk)
        rows.append({
            "player_id": pid, "name": player_name(pid, sp), "pos": prof["pos"], "team": team,
            "injury": sp.get("injury_status"),
            "share_l4": round(prof["role"]["share_l4"], 3),
            "this_week": this and round(this["exp_pts"], 1),
            "ros": ros["value"], "playoff_avg": ros["playoff_avg"], "bye": bye,
            "ros_before_returns": ros.get("before_returns"), "stash": stash,
            "playoff_opps": [{"week": w_, "opp": None if g is None else (g["opp"] if g["home"] else "@" + g["opp"])}
                             for w_, g in po],
            "drop": {"player_id": drop["id"], "name": drop["name"], "ros": drop["ros"]["value"]},
            "gain": round(gain, 1), "notes": notes,
            "availability": availability(ctx, team, pid, tx, tm, now),
            "bid": bids.suggest(prof["pos"], value_now, gain, my_left, avg_left_now, lefts),
            "trending_adds": inp.signals.get("trending", {}).get(pid),
            "replacement": replacement(ctx, inp.season, wk, sp, prof["pos"]),
            "experts": inp.signals.get("experts", {}).get(pid),
            "news_url": f"https://news.google.com/search?q={player_name(pid, sp).replace(' ', '+')}+NFL",
        })
    rows.sort(key=lambda r: -r["gain"])

    # ---- K and DEF: weekly stream and rest-of-season pivot ---------------------
    def kdef_block(pos: str) -> dict:
        mine_p = next((p for p in players if p["pos"] == pos), None)
        cands = []
        for pid, sp in sps.items():
            if (sp.get("position") != pos) or pid in owned or not sp.get("team"):
                continue
            if pos == "K" and sp.get("status") != "Active":
                continue
            team = nflverse_team(sp.get("team") if pos == "K" else pid)
            if pos == "K":
                this, ros = km.project(pid, sp, team, wk), km.ros(pid, sp, team, wk)
                # Only kickers who are their team's kicker this season.
                gsis = km._gsis(sp)
                if not gsis or not any(w_ >= wk - 3 for w_ in ctx.cur.rows.get(gsis, {})):
                    continue
            else:
                this, ros = dm.project(team, wk), dm.ros(team, wk)
            m = getattr(ctx, "matrix_values", {}).get(pid)
            if m and this is not None:
                from matrix import scale
                k = scale(m["base"], m["healthy"])
                this = m["value"]
                weekly = {w: (None if v is None else v * k) for w, v in ros["weekly"].items()}
                ros = {**ctx.ros(weekly), "weekly": weekly}
            cands.append({"player_id": pid, "name": player_name(pid, sp), "team": team,
                          "this_week": this and round(this, 1), "ros": ros["value"],
                          "playoff_avg": ros["playoff_avg"], "bye": ros["byes"][0] if ros["byes"] else None,
                          "opp": (ctx.cur.games.get((team, wk)) or {}).get("opp"),
                          "availability": availability(ctx, team, pid, tx, tm, now)})
        my_this = (mine_p or {}).get("exp_pts") or 0.0
        my_ros = ((mine_p or {}).get("ros") or {}).get("value") or 0.0
        stream = sorted([c for c in cands if c["this_week"] is not None], key=lambda c: -c["this_week"])[:5]
        pivot = sorted(cands, key=lambda c: -c["ros"])[:5]
        out = {"mine": mine_p and {"name": mine_p["name"], "this_week": my_this, "ros": my_ros,
                                   "playoff_avg": (mine_p.get("ros") or {}).get("playoff_avg"),
                                   "bye": mine_p["bye"]},
               "stream": stream, "pivot": pivot, "advice": []}
        if stream and stream[0]["this_week"] - my_this >= STREAM_GAIN:
            c = stream[0]
            out["advice"].append({"kind": "stream", "player_id": c["player_id"],
                                  "text": f"Stream {c['name']} this week: {c['this_week']} vs {my_this:.1f} projected"
                                          + (" (yours is on bye)" if mine_p and mine_p["bye"] else "")})
        if pivot and pivot[0]["ros"] - my_ros >= PIVOT_GAIN:
            c = pivot[0]
            out["advice"].append({"kind": "pivot", "player_id": c["player_id"],
                                  "text": f"Switch to {c['name']} for the rest of the season: "
                                          f"{c['ros']:.1f} vs {my_ros:.1f} a week (playoff weeks count 1.5x)"})
        if not out["advice"]:
            out["advice"].append({"kind": "hold", "text": f"Keep {mine_p['name'] if mine_p else 'yours'}: "
                                                          f"no free agent is clearly better"})
        rec = stream_record(pos)
        if rec:
            out["stream_record"] = rec  # shown on the Defense card; a weak season is a caution
        for c in stream + pivot:
            c.setdefault("bid", bids.suggest(pos, 0.0, max(c["this_week"] or 0, 0) - my_this,
                                             my_left, avg_left_now, lefts))
        return out

    return {
        "timing": tm,
        "faab_left": my_left, "budget": budget, "avg_faab_left": round(avg_left_now, 1),
        "league": league,
        "targets": rows[:10],
        # Targets on the old rest-of-season value that a returning first choice
        # (scripts/returns.py) takes off the list, with the reason.
        "returns_demoted": sorted(demoted, key=lambda r: -r["ros_before_returns"])[:5],
        "drop_candidates": drop_rows,
        "kicker": kdef_block("K"),
        "defense": kdef_block("DEF"),
        "bid_model": {"claims": bids.n, "seasons": sorted({r["season"] for r in bids.rows}),
                      "note": "Winning bids since 2023, as a share of the league's average FAAB left at the time; "
                              "nearest claims by role value at the same position, this season weighted most."},
    }
